"""Machine controls without Home Assistant: flow, bed mesh, top cover, heads, G-code console.

Facts from Snapmaker's firmware sources (u1-klipper):

- Flow is Klipper's ``gcode_move.extrude_factor`` (1.0 = 100 %), set with ``M221 S<percent>``.
- ``bed_mesh.probed_matrix`` holds the probed points; rows run along Y
  (first row = ``mesh_min`` Y), columns along X.
- The top cover is the ``[purifier]`` object. It is always configured; whether
  the cover is plugged in is ``power_detected`` (ADC on its connector). Modes:
  0 idle, 1 cool chamber, 2 preheat chamber, 3 hot chamber. ``inner_fan_work_time``
  counts seconds of the circulation fan (filter wear). Fans are set with
  ``SET_PURIFIER FAN=exhaust|inner SPEED=0..1``; the firmware refuses a speed
  while no cover is detected. paxx12's firmware keeps the same status shape.
- Each head reports ``state`` from its park detector: ``PARKED`` or ``ACTIVATE``
  (anything else = unknown). ``T<n> A0`` switches to physical head n (without
  ``A0`` the firmware maps the logical tool first; ``T<n>`` is a classic
  G-code command, so Klipper only parses ``A0``, not ``A=0``); ``PARK_<extruder name>``
  parks the head on the carriage. Both home X/Y first if needed.
- Moonraker's gcode store records a script as one ``command`` entry per line,
  each carrying the whole script, followed by the ``response`` lines.
"""

from __future__ import annotations

import math
import re
from typing import Any

EXTRUDER_NAMES = ("extruder", "extruder1", "extruder2", "extruder3")

# ── Flow ───────────────────────────────────────────────────────────────────
FLOW_MIN = 50
FLOW_MAX = 150


def parse_flow(gcode_move: dict[str, Any] | None) -> float | None:
    """Flow in percent from gcode_move.extrude_factor; None if unknown."""
    factor = (gcode_move or {}).get("extrude_factor")
    if not isinstance(factor, (int, float)) or isinstance(factor, bool) or not math.isfinite(factor):
        return None
    return round(float(factor) * 100, 1)


def flow_gcode(percent: float) -> str:
    """M221 for a flow between FLOW_MIN and FLOW_MAX percent."""
    try:
        value = float(percent)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid flow {percent!r}") from err
    if not math.isfinite(value) or not FLOW_MIN <= value <= FLOW_MAX:
        raise ValueError(f"Flow must be between {FLOW_MIN} and {FLOW_MAX} %")
    return f"M221 S{round(value)}"


# ── Bed mesh ───────────────────────────────────────────────────────────────
def _point(value: Any) -> list[float] | None:
    if isinstance(value, (list, tuple)) and len(value) == 2 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in value):
        return [round(float(value[0]), 1), round(float(value[1]), 1)]
    return None


def parse_bed_mesh(bm: dict[str, Any] | None) -> dict[str, Any] | None:
    """Loaded bed mesh: probed points, extremes and spread; None without a mesh.

    Klipper reports ``[[]]`` while no mesh is loaded. Only a rectangular matrix
    of numbers counts.
    """
    if not isinstance(bm, dict):
        return None
    matrix = bm.get("probed_matrix")
    if not isinstance(matrix, list) or not matrix:
        return None
    cols = len(matrix[0]) if isinstance(matrix[0], list) else 0
    if cols < 2 or len(matrix) < 2:
        return None
    rows: list[list[float]] = []
    for row in matrix:
        if not isinstance(row, list) or len(row) != cols:
            return None
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in row):
            return None
        rows.append([round(float(v), 3) for v in row])
    flat = [v for row in rows for v in row]
    low, high = min(flat), max(flat)
    return {
        "profile": str(bm.get("profile_name") or "") or None,
        "mesh_min": _point(bm.get("mesh_min")),
        "mesh_max": _point(bm.get("mesh_max")),
        "rows": len(rows),
        "cols": cols,
        "matrix": rows,
        "min": low,
        "max": high,
        "range": round(high - low, 3),
        "mean": round(sum(flat) / len(flat), 3),
    }


# ── Bed mesh history (2.7) ─────────────────────────────────────────────────
MESH_LOG_MAX = 20
MESH_FIELDS = ("profile", "mesh_min", "mesh_max", "rows", "cols", "matrix", "min", "max", "range", "mean")


def mesh_log_add(log: list[dict[str, Any]], mesh: dict[str, Any] | None, at: str) -> bool:
    """Put a newly probed mesh at the front of ``log`` (newest first); True if added.

    A measurement is a matrix not yet in the log. The same mesh again (HA restart,
    Klipper loading the saved profile after a boot – also an older one) is no new
    measurement. ``first`` marks the first mesh ever seen: when it was probed is not known.
    """
    if not mesh or not mesh.get("matrix"):
        return False
    if any(e.get("matrix") == mesh["matrix"] for e in log):
        return False
    entry = {"at": at, **{k: mesh.get(k) for k in MESH_FIELDS}}
    if not log:
        entry["first"] = True
    log.insert(0, entry)
    del log[MESH_LOG_MAX:]
    return True


def _axis(lo: float | None, hi: float | None, n: int, i: int) -> float | None:
    if lo is None or hi is None or n < 2:
        return None
    return round(lo + (hi - lo) * i / (n - 1), 2)


def mesh_csv(log: list[dict[str, Any]]) -> str:
    """All measurements as CSV, one row per point (spreadsheets read this directly).

    Columns: date/time (ISO, local time of HA), profile, X/Y index from the front
    left, X/Y position in mm (from mesh_min/mesh_max) and the height in mm.
    """
    lines = ["measured_at,profile,x_index,y_index,x_mm,y_mm,z_mm"]
    for entry in log:
        lo, hi = entry.get("mesh_min") or [None, None], entry.get("mesh_max") or [None, None]
        rows = entry.get("matrix") or []
        for yi, row in enumerate(rows):
            for xi, z in enumerate(row):
                x, y = _axis(lo[0], hi[0], len(row), xi), _axis(lo[1], hi[1], len(rows), yi)
                profile = str(entry.get("profile") or "").replace('"', "'")
                lines.append(",".join([
                    str(entry.get("at") or ""), f'"{profile}"', str(xi + 1), str(yi + 1),
                    "" if x is None else str(x), "" if y is None else str(y), f"{z:.3f}",
                ]))
    return "\n".join(lines) + "\n"


# ── Top cover (purifier) ───────────────────────────────────────────────────
PURIFIER_MODES = {0: "idle", 1: "cool", 2: "preheat", 3: "hot"}
PURIFIER_FANS = ("exhaust", "inner")


def _percent(fan: Any) -> float | None:
    speed = fan.get("speed") if isinstance(fan, dict) else None
    if not isinstance(speed, (int, float)) or isinstance(speed, bool):
        return None
    return round(max(0.0, min(1.0, float(speed))) * 100)


def _number(value: Any, digits: int = 1) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return round(float(value), digits)
    return None


def parse_purifier(p: dict[str, Any] | None) -> dict[str, Any] | None:
    """Top cover status; None if the firmware has no purifier object."""
    if not isinstance(p, dict) or not p:
        return None
    mode = p.get("mode")
    work = _number(p.get("inner_fan_work_time"), 0)
    desired = _number(p.get("desired_chamber_temp"))
    rpm = p.get("inner_fan_rpm")
    return {
        "present": bool(p.get("power_detected")),
        "mode": PURIFIER_MODES.get(mode, "unknown") if isinstance(mode, int) else None,
        "exhaust": _percent(p.get("exhaust_fan")),
        "inner": _percent(p.get("inner_fan")),
        "inner_rpm": round(rpm) if isinstance(rpm, (int, float)) and math.isfinite(rpm) else None,
        "filter_hours": round(work / 3600, 1) if work is not None else None,
        # 0 = no target (idle / plain cool mode)
        "desired_temp": desired if desired else None,
    }


def purifier_gcode(fan: str, percent: float) -> str:
    """SET_PURIFIER for the exhaust or the inner (circulation) fan."""
    if fan not in PURIFIER_FANS:
        raise ValueError(f"Unknown fan {fan!r}")
    try:
        value = float(percent)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid speed {percent!r}") from err
    if not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError("Speed must be between 0 and 100 %")
    return f"SET_PURIFIER FAN={fan} SPEED={value / 100:.2f}"


PURIFIER_MODE_IDS = {name: mode for mode, name in PURIFIER_MODES.items()}
PURIFIER_TEMP_MAX = 70  # chamber target of the top cover modes (firmware default for "cool": 42 °C)


def purifier_mode_gcode(mode: str, target: float | None = None) -> str:
    """SET_PURIFIER_MODE for idle, cool, preheat or hot; ``target`` = chamber temperature (DESIRE_TEMP).

    Idle takes no temperature. Without ``target`` the firmware uses its default
    (42 °C for cool, none for preheat/hot).
    """
    if mode not in PURIFIER_MODE_IDS:
        raise ValueError(f"Unknown top cover mode {mode!r}")
    script = f"SET_PURIFIER_MODE MODE={PURIFIER_MODE_IDS[mode]}"
    if mode == "idle" or target is None:
        return script
    try:
        value = float(target)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid temperature {target!r}") from err
    if not math.isfinite(value) or not 0 <= value <= PURIFIER_TEMP_MAX:
        raise ValueError(f"Chamber temperature: 0-{PURIFIER_TEMP_MAX} °C")
    return f"{script} DESIRE_TEMP={round(value)}"


# ── Chamber heater (paxx12 or Bespok3d: BIQU Panda Breath / DragonBreath firmware) ─────
# Both are a Klipper ``heater_generic`` (standard status: temperature, target,
# power); DragonBreath adds ``output_pin dragonbreath_filter``. Limits from
# paxx12's heater configs (min_temp/max_temp), used until the printer's own are read.
CHAMBER_HEATERS: dict[str, dict[str, Any]] = {
    "dragonbreath": {"label": "DragonBreath", "min": 0, "max": 75, "filter": "dragonbreath_filter"},
    "panda_breath": {"label": "Panda Breath", "min": 15, "max": 80, "filter": None},
}


def heater_limits(settings: dict[str, Any] | None) -> dict[str, tuple[float, float]]:
    """2.7: min_temp/max_temp of the known chamber heaters from Klipper's configuration.

    They differ per firmware: paxx12's Panda Breath allows 80 °C, Bespok3d's plugin 60 °C.
    """
    out: dict[str, tuple[float, float]] = {}
    for name in CHAMBER_HEATERS:
        conf = (settings or {}).get(f"heater_generic {name}")
        low, high = (_number(conf.get(k)) for k in ("min_temp", "max_temp")) if isinstance(conf, dict) else (None, None)
        if low is not None and high is not None and high > max(low, 0):
            # whole degrees, as Klipper's configs have them (nicer in messages than 60.0)
            out[name] = (math.ceil(max(low, 0)), math.floor(high))
    return out


def find_chamber_heater(objects: list[str] | None,
                        limits: dict[str, tuple[float, float]] | None = None) -> dict[str, Any] | None:
    """Chamber heater from Klipper's object list; None without one.

    ``limits``: from ``heater_limits``, else the table above.
    """
    names = set(objects or [])
    for name, spec in CHAMBER_HEATERS.items():
        if f"heater_generic {name}" in names:
            filt = spec["filter"] if spec["filter"] and f"output_pin {spec['filter']}" in names else None
            low, high = (limits or {}).get(name) or (spec["min"], spec["max"])
            return {"name": name, **spec, "min": low, "max": high, "filter": filt}
    return None


def parse_chamber(status: dict[str, Any] | None, heater: dict[str, Any] | None) -> dict[str, Any] | None:
    """Temperature, target, heater power and filter of the chamber heater."""
    if not heater:
        return None
    obj = (status or {}).get(f"heater_generic {heater['name']}")
    if not isinstance(obj, dict):
        return None
    power = _number(obj.get("power"), 3)
    out: dict[str, Any] = {
        "name": heater["name"], "label": heater["label"], "min": heater["min"], "max": heater["max"],
        "temperature": _number(obj.get("temperature")),
        "target": _number(obj.get("target")),
        "power": round(power * 100) if power is not None else None,
        "filter": None,
    }
    if heater.get("filter"):
        value = ((status or {}).get(f"output_pin {heater['filter']}") or {}).get("value")
        out["filter"] = bool(value) if isinstance(value, (int, float)) else None
    return out


def chamber_gcode(heater: dict[str, Any], target: float) -> str:
    """SET_HEATER_TEMPERATURE for the chamber; 0 = off, else within the heater's limits."""
    try:
        value = float(target)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid temperature {target!r}") from err
    if not math.isfinite(value) or value < 0 or value > heater["max"] or (0 < value < heater["min"]):
        raise ValueError(f"Chamber target: 0 (off) or {heater['min']}-{heater['max']} °C")
    return f"SET_HEATER_TEMPERATURE HEATER={heater['name']} TARGET={round(value)}"


def chamber_filter_gcode(heater: dict[str, Any], on: bool) -> str:
    if not heater.get("filter"):
        raise ValueError("This chamber heater has no filter fan")
    return f"SET_PIN PIN={heater['filter']} VALUE={1 if on else 0}"


# ── Heads ──────────────────────────────────────────────────────────────────
def parse_head_states(status: dict[str, Any] | None) -> list[str | None]:
    """Per head: "parked" | "active" | "unknown"; None if the firmware does not report it."""
    out: list[str | None] = []
    for name in EXTRUDER_NAMES:
        state = ((status or {}).get(name) or {}).get("state")
        if not isinstance(state, str) or not state:
            out.append(None)
        elif state.upper() == "PARKED":
            out.append("parked")
        elif state.upper() == "ACTIVATE":
            out.append("active")
        else:
            out.append("unknown")
    return out


def pick_gcode(head: int) -> str:
    """Take physical head 0-3 (parks the current one first)."""
    if not isinstance(head, int) or not 0 <= head < len(EXTRUDER_NAMES):
        raise ValueError(f"Invalid head {head!r}")
    return f"T{head} A0"


def park_gcode(head: int) -> str:
    """Put the head on the carriage (0-3) back into its dock."""
    if not isinstance(head, int) or not 0 <= head < len(EXTRUDER_NAMES):
        raise ValueError(f"Invalid head {head!r}")
    return f"PARK_{EXTRUDER_NAMES[head].upper()}"


def filament_gcode(head: int, action: str) -> list[str]:
    """Load or unload the filament of physical head 0-3, the firmware's own way.

    ``unload`` is what the firmware runs after a print with "unload at the end"
    (SM_PRINT_END_AUTO_UNLOAD_FILAMENT): ``prepare`` heats to the filament's
    temperature at the discard position, ``doing`` pulls it back. ``load`` feeds a
    filament waiting in the feeder (the feeder needs auto mode; without filament
    the firmware does nothing). One script per step, each runs until it is done.
    """
    if not isinstance(head, int) or not 0 <= head < len(EXTRUDER_NAMES):
        raise ValueError(f"Invalid head {head!r}")
    if action == "unload":
        return [f"AUTO_FEEDING EXTRUDER={head} UNLOAD=1 STAGE=prepare",
                f"AUTO_FEEDING EXTRUDER={head} UNLOAD=1 STAGE=doing"]
    if action == "load":
        return [f"AUTO_FEEDING EXTRUDER={head} LOAD=1"]
    raise ValueError(f"Invalid action {action!r}")


# 2.7: the firmware's own macro for several heads (the display's multi-select uses it)
BATCH_MACRO = "gcode_macro AUTO_FEEDING_BATCH"
BATCH_START = "AUTO_FEEDING_BATCH ACTION=START"
# Heaters off and the macro's "doing" back to False. While it is True the firmware refuses
# to start a print (PRINT_PRESTART_CHECK) and to resume one, so this has to run in any case.
BATCH_END = "AUTO_FEEDING_BATCH ACTION=END"


def filament_batch_gcode(head: int, following: int | None, action: str) -> str:
    """One head of a batch (0-3); ``following`` is already preheated meanwhile."""
    for value in (head, following if following is not None else 0):
        if not isinstance(value, int) or not 0 <= value < len(EXTRUDER_NAMES):
            raise ValueError(f"Invalid head {value!r}")
    if action not in ("load", "unload"):
        raise ValueError(f"Invalid action {action!r}")
    ahead = f" NEXT_EXTRUDER={following}" if following is not None else ""
    return f"AUTO_FEEDING_BATCH ACTION=DOING EXTRUDER={head}{ahead} {action.upper()}=1"


# ── Moving the head by hand (2.3) ──────────────────────────────────────────
# Klipper config of the U1: X 0–271, Y 0–335, Z -6–275 (Z homes at the top). Above
# Y 270 begins the dock zone behind the plate: hand moves stay over the plate. Z
# keeps 1 mm off the plate; before a fixed position the nozzle goes up to 30 mm.
MOVE_LIMITS = {"x": (0.0, 271.0), "y": (0.0, 270.0), "z": (1.0, 275.0)}
MOVE_FEED = {"x": 6000, "y": 6000, "z": 600}
MOVE_CLEAR_Z = 30.0
# front = low Y (the docks are at the back, behind Y 270)
MOVE_PRESETS = {"center": (135.0, 135.0), "front": (135.0, 20.0)}


def move_gcode(position: Any, homed: Any, axis: str | None = None, distance: float | None = None,
               preset: str | None = None) -> str:
    """G-code for a hand move: ``axis`` by ``distance`` mm, or to ``preset``.

    Absolute target clamped to the limits, in its own G-code state (the print's
    G90/G91 and feed rate stay as they were). ValueError with a reason key:
    not_homed, dock, limit, invalid.
    """
    if not isinstance(position, (list, tuple)) or len(position) < 3:
        raise ValueError("not_homed")
    homed = str(homed or "").lower()
    x, y, z = (float(v) for v in position[:3])
    lines: list[str] = []
    if preset is not None:
        if preset not in MOVE_PRESETS:
            raise ValueError("invalid")
        if not all(a in homed for a in "xyz"):
            raise ValueError("not_homed")
        if y > MOVE_LIMITS["y"][1] + 0.5:
            raise ValueError("dock")
        tx, ty = MOVE_PRESETS[preset]
        if z < MOVE_CLEAR_Z:
            lines.append(f"G1 Z{MOVE_CLEAR_Z:.2f} F{MOVE_FEED['z']}")
        lines.append(f"G1 X{tx:.2f} Y{ty:.2f} F{MOVE_FEED['x']}")
    else:
        if axis not in MOVE_LIMITS or not isinstance(distance, (int, float)) or isinstance(distance, bool) or not distance:
            raise ValueError("invalid")
        if axis not in homed:
            raise ValueError("not_homed")
        cur = {"x": x, "y": y, "z": z}[axis]
        if axis in "xy" and y > MOVE_LIMITS["y"][1] + 0.5:
            raise ValueError("dock")
        lo, hi = MOVE_LIMITS[axis]
        target = max(lo, min(hi, cur + float(distance)))
        if abs(target - cur) < 0.005:
            raise ValueError("limit")
        lines.append(f"G1 {axis.upper()}{target:.2f} F{MOVE_FEED[axis]}")
    return "\n".join(["SAVE_GCODE_STATE NAME=SU1_MOVE", "G90", *lines, "RESTORE_GCODE_STATE NAME=SU1_MOVE"])


# ── Nozzles ────────────────────────────────────────────────────────────────
def parse_nozzles(status: dict[str, Any] | None) -> list[dict[str, Any] | None]:
    """Per head: {"diameter": 0.4, "type": "standard" | "high_flow" | ...}; None if not reported.

    The firmware keeps the nozzle per head in its persistent config
    (``extruder.nozzle_diameter`` / ``nozzle_volume_type``), set on the display
    when a hotend is changed.
    """
    out: list[dict[str, Any] | None] = []
    for name in EXTRUDER_NAMES:
        ext = (status or {}).get(name) or {}
        dia = ext.get("nozzle_diameter")
        if not isinstance(dia, (int, float)) or isinstance(dia, bool) or dia <= 0:
            out.append(None)
            continue
        vtype = ext.get("nozzle_volume_type")
        out.append({"diameter": round(float(dia), 2), "type": vtype if isinstance(vtype, str) and vtype else None})
    return out


# ── G-code console ─────────────────────────────────────────────────────────
CONSOLE_MAX_CHARS = 2000
CONSOLE_MAX_LINES = 20

# Allowed while a print runs: tuning, fans, light, top cover, queries and the
# print actions. Anything that moves axes, homes, probes, switches heads,
# restarts or loads/unloads filament stays locked until the print is over.
PRINT_SAFE_COMMANDS = frozenset({
    "M104", "M140", "M106", "M107", "M220", "M221", "M117", "M118", "M105", "M114", "M115", "M112",
    "SET_FAN_SPEED", "SET_PRESSURE_ADVANCE", "SET_VELOCITY_LIMIT", "SET_HEATER_TEMPERATURE",
    "SET_LED", "SET_PURIFIER", "SET_RETRACTION", "SET_GCODE_OFFSET",
    "RESPOND", "STATUS", "HELP",
    "PAUSE", "RESUME", "CANCEL_PRINT", "EXCLUDE_OBJECT",
})
PRINT_SAFE_PREFIXES = ("GET_", "QUERY_")

_WORD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*")


def console_lines(script: str) -> list[str]:
    """Non-empty lines of a console script without comment-only lines."""
    if not isinstance(script, str) or not script.strip():
        raise ValueError("G-code missing")
    if len(script) > CONSOLE_MAX_CHARS:
        raise ValueError(f"At most {CONSOLE_MAX_CHARS} characters")
    lines = [line.strip() for line in script.replace("\r", "\n").split("\n")]
    lines = [line for line in lines if line and not line.startswith(";")]
    if not lines:
        raise ValueError("G-code missing")
    if len(lines) > CONSOLE_MAX_LINES:
        raise ValueError(f"At most {CONSOLE_MAX_LINES} lines")
    return lines


def command_word(line: str) -> str:
    """Command of a G-code line in upper case ("G1", "SET_FAN_SPEED"); "" if none."""
    m = _WORD.match(line.strip())
    return m.group(0).upper() if m else ""


def blocked_while_printing(lines: list[str]) -> list[str]:
    """Commands of ``lines`` that are not allowed during a print (in order, unique)."""
    out: list[str] = []
    for line in lines:
        word = command_word(line)
        if word in PRINT_SAFE_COMMANDS or word.startswith(PRINT_SAFE_PREFIXES):
            continue
        if word not in out:
            out.append(word or line[:20])
    return out


def console_responses(store: list[dict[str, Any]] | None, script: str, limit: int = 50) -> list[str]:
    """Printer responses to ``script`` from Moonraker's gcode store.

    The last ``command`` entry carrying exactly this script marks the start; the
    responses after it belong to it until another command shows up. Clock
    independent, unlike filtering by time.
    """
    entries = [e for e in (store or []) if isinstance(e, dict)]
    start = None
    for i in range(len(entries) - 1, -1, -1):
        e = entries[i]
        if e.get("type") == "command" and str(e.get("message", "")).strip() == script.strip():
            start = i
            break
    if start is None:
        return []
    out: list[str] = []
    for e in entries[start + 1:]:
        if e.get("type") == "command":
            if str(e.get("message", "")).strip() == script.strip():
                continue  # same script, one entry per line
            break
        if e.get("type") == "response":
            out.append(str(e.get("message", "")))
    return out[-limit:]


# 2.6 (#32): quiet mode – limits the top speed (SET_VELOCITY_LIMIT VELOCITY=…); the loud
# part are the fast travel moves, slow moves and the print speed itself stay as they are.
# Values from donjo3's tests (#32). Normal = the printer's configured max_velocity.
SILENT_MODES = ("normal", "reduced", "quiet")
SILENT_VELOCITY = {"reduced": 240, "quiet": 170}


def silent_velocity(mode: str, configured: float | None) -> float | None:
    """Top speed for a quiet-mode level; None = unknown (normal without the configured value)."""
    if mode == "normal":
        return configured
    level = SILENT_VELOCITY[mode]
    return min(level, configured) if configured else level


def silent_gcode(velocity: float) -> str:
    return f"SET_VELOCITY_LIMIT VELOCITY={velocity:.0f}"
