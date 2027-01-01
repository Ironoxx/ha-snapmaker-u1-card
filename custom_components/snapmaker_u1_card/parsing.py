"""Pure data processing without Home Assistant dependencies.

Everything here is deliberately free of HA imports so it can be tested in
isolation. The field names come from Snapmaker's published source code:

* ``print_task_config`` - u1-klipper/klippy/extras/print_task_config.py
  (DEFAULT_PRINT_TASK_CONFIG, get_status, SET_PRINT_TASK_PARAMETERS)
* file metadata - u1-moonraker/moonraker/components/file_manager/metadata.py
  (SUPPORTED_DATA, PrusaSlicer parser)
"""

from __future__ import annotations

import json
import posixpath
import re
from typing import Any

PHYSICAL_SLOTS = 4
LOGICAL_EXTRUDERS = 32
PRINTABLE_SUFFIXES = (".gcode", ".3mf")

_HEX6 = re.compile(r"^#?([0-9a-fA-F]{6})")


def _at(seq: Any, idx: int, default: Any = None) -> Any:
    if isinstance(seq, (list, tuple)) and 0 <= idx < len(seq):
        return seq[idx]
    return default


def _clean(value: Any) -> str | None:
    """Snapmaker uses 'NONE' as a placeholder for empty fields."""
    if value is None:
        return None
    text = str(value).strip().strip('"').strip()
    if not text or text.upper() == "NONE":
        return None
    return text


def normalize_color(value: Any) -> str | None:
    """'1B5E20FF', '#1b5e20' or 0xFF1B5E20 -> '#1B5E20'."""
    if value is None:
        return None
    if isinstance(value, int):
        return f"#{value & 0xFFFFFF:06X}"
    match = _HEX6.match(str(value).strip())
    return f"#{match.group(1).upper()}" if match else None


def parse_slots(ptc: dict[str, Any] | None, detect: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """print_task_config -> a list of four slots."""
    ptc = ptc or {}
    slots = []
    for i in range(PHYSICAL_SLOTS):
        multi = _at(ptc.get("filament_color_multi"), i) or {}
        colors = [c for c in (normalize_color(x) for x in multi.get("colors", []) or []) if c]
        nums = multi.get("nums") or len(colors) or 1
        color = normalize_color(_at(ptc.get("filament_color_rgba"), i))
        if color is None:
            color = normalize_color(_at(ptc.get("filament_color"), i))
        if not colors and color:
            colors = [color]
        ftype = _clean(_at(ptc.get("filament_type"), i))
        slots.append(
            {
                "index": i,
                "loaded": bool(_at(ptc.get("filament_exist"), i, False)),
                "type": ftype,
                "sub_type": _clean(_at(ptc.get("filament_sub_type"), i)),
                "vendor": _clean(_at(ptc.get("filament_vendor"), i)),
                "color": color or (colors[0] if colors else None),
                "colors": colors[: max(1, int(nums))],
                "official": bool(_at(ptc.get("filament_official"), i, False)),
                # 2.7: soft filament (TPU, PVA, PEBA) – the printer cannot unload it by itself
                "soft": bool(_at(ptc.get("filament_soft"), i, False)),
                "rfid": parse_rfid(_at((detect or {}).get("info"), i)),
            }
        )
    return slots


# Firmware preferences that can be changed at any time, also during a print
# (u1-klipper print_task_config.py, cmd_SET_PRINT_PREFERENCES): our key ->
# (print_task_config key, SET_PRINT_PREFERENCES parameter).
PRINTER_PREFERENCES: dict[str, tuple[str, str]] = {
    "auto_replenish": ("auto_replenish_filament", "AUTO_REPLENISH_FILAMENT"),
    "replenish_ignore_color": ("replenish_ignore_color", "REPLENISH_IGNORE_COLOR"),
    "entangle_detect": ("filament_entangle_detect", "FILAMENT_ENTANGLE_DETECT"),
    "end_led_off": ("end_led_turn_off", "END_LED_TURN_OFF"),
}
ENTANGLE_SENSITIVITIES = ("low", "medium", "high")

# 2.5.0b3 (#22): the camera's AI detection (u1-klipper klippy/extras/defect_detection.py).
# get_status() = {"main_enable", "clean_bed"|"noodle"|"residue": {"enable", "check_window",
# "sensitivity"}, "nozzle": {"enable", "sensitivity"}}. Set with DEFECT_DETECTION_CONFIG
# (MAIN_ENABLE, <KIND>_ENABLE, <KIND>_SENSITIVITY=low|high, <KIND>_CHECK_WINDOW=1..20); the
# printer stores it itself (defect_detection.json), like the touchscreen. The nozzle check
# cannot be switched by command – shown only. Our flat keys live in the preferences dict.
DEFECT_KINDS: dict[str, str] = {"noodle": "NOODLE", "clean_bed": "CLEAN_BED", "residue": "RESIDUE"}
DEFECT_SENSITIVITIES = ("low", "high")
DEFECT_WINDOW = (1, 20)
DEFECT_SWITCHES = ("defect_detection", *(f"defect_{k}" for k in DEFECT_KINDS))
DEFECT_SELECTS = tuple(f"defect_{k}_sensitivity" for k in DEFECT_KINDS)
DEFECT_NUMBERS = tuple(f"defect_{k}_window" for k in DEFECT_KINDS)


def parse_defect_detection(dd: Any) -> dict[str, Any]:
    """defect_detection -> flat preference keys; all None when the firmware has no such object."""
    out: dict[str, Any] = dict.fromkeys((*DEFECT_SWITCHES, *DEFECT_SELECTS, *DEFECT_NUMBERS, "defect_nozzle"))
    if not isinstance(dd, dict) or "main_enable" not in dd:
        return out
    out["defect_detection"] = bool(dd.get("main_enable"))
    for kind in DEFECT_KINDS:
        sec = dd.get(kind) if isinstance(dd.get(kind), dict) else {}
        if "enable" in sec:
            out[f"defect_{kind}"] = bool(sec["enable"])
        if sec.get("sensitivity") in DEFECT_SENSITIVITIES:
            out[f"defect_{kind}_sensitivity"] = sec["sensitivity"]
        win = sec.get("check_window")
        if isinstance(win, int) and not isinstance(win, bool) and DEFECT_WINDOW[0] <= win <= DEFECT_WINDOW[1]:
            out[f"defect_{kind}_window"] = win
    nozzle = dd.get("nozzle") if isinstance(dd.get("nozzle"), dict) else {}
    if "enable" in nozzle:
        out["defect_nozzle"] = bool(nozzle["enable"])  # read only
    return out


def parse_preferences(ptc: dict[str, Any] | None, defect: Any = None) -> dict[str, Any]:
    """Print options and firmware preferences currently set on the printer.

    Firmware preferences the printer does not report stay None (older firmware).
    2.5.0b3: plus the camera's AI detection (``defect`` = the defect_detection object).
    """
    ptc = ptc or {}
    prefs: dict[str, Any] = {
        "bed_leveling": bool(ptc.get("auto_bed_leveling", False)),
        "flow_calibration": bool(ptc.get("flow_calibrate", False)),
        "timelapse": bool(ptc.get("time_lapse_camera", False)),
    }
    for key, (field, _param) in PRINTER_PREFERENCES.items():
        prefs[key] = bool(ptc[field]) if field in ptc else None
    sen = ptc.get("filament_entangle_sen")
    prefs["entangle_sensitivity"] = sen if sen in ENTANGLE_SENSITIVITIES else None
    prefs.update(parse_defect_detection(defect))
    return prefs


def defect_gcode(key: str, value: Any) -> str:
    """2.5.0b3 (#22): DEFECT_DETECTION_CONFIG for one AI-detection key (validated)."""
    if key == "defect_detection":
        if not isinstance(value, bool):
            raise ValueError("value: true | false")
        return f"DEFECT_DETECTION_CONFIG MAIN_ENABLE={int(value)}"
    for kind, param in DEFECT_KINDS.items():
        if key == f"defect_{kind}":
            if not isinstance(value, bool):
                raise ValueError("value: true | false")
            return f"DEFECT_DETECTION_CONFIG {param}_ENABLE={int(value)}"
        if key == f"defect_{kind}_sensitivity":
            if value not in DEFECT_SENSITIVITIES:
                raise ValueError(f"Invalid sensitivity: {value} (low | high)")
            return f"DEFECT_DETECTION_CONFIG {param}_SENSITIVITY={value}"
        if key == f"defect_{kind}_window":
            if isinstance(value, bool) or not isinstance(value, int) or not DEFECT_WINDOW[0] <= value <= DEFECT_WINDOW[1]:
                raise ValueError(f"Invalid check window: {value} (1–20)")
            return f"DEFECT_DETECTION_CONFIG {param}_CHECK_WINDOW={value}"
    raise ValueError(f"Unknown preference: {key}")


def preference_gcode(key: str, value: Any) -> str:
    """G-code for one firmware preference (validated)."""
    if key.startswith("defect_"):
        return defect_gcode(key, value)
    if key == "entangle_sensitivity":
        if value not in ENTANGLE_SENSITIVITIES:
            raise ValueError(f"Invalid sensitivity: {value}")
        return f"SET_PRINT_PREFERENCES FILAMENT_ENTANGLE_SEN={value}"
    if key not in PRINTER_PREFERENCES:
        raise ValueError(f"Unknown preference: {key}")
    return f"SET_PRINT_PREFERENCES {PRINTER_PREFERENCES[key][1]}={1 if value else 0}"


def _tag_number(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def parse_rfid(info: Any) -> dict[str, Any] | None:
    """Data read from a spool's RFID tag (filament_detect.info), None without a tag.

    Field layout: u1-klipper filament_protocol.FILAMENT_INFO_STRUCT. The tag
    stores the diameter in 1/100 mm, weight in g, length in m, drying time in h.
    """
    if not isinstance(info, dict):
        return None
    vendor = _clean(info.get("VENDOR"))
    if not vendor and not info.get("OFFICIAL"):
        return None
    diameter = _tag_number(info.get("DIAMETER"))
    date = str(info.get("MF_DATE") or "")
    nozzle = (_tag_number(info.get("HOTEND_MIN_TEMP")), _tag_number(info.get("HOTEND_MAX_TEMP")))
    return {
        "official": bool(info.get("OFFICIAL")),
        # a physical tag was read (SpoolLink marks spools from Spoolman as official without one)
        "tag": bool(isinstance(info.get("CARD_UID"), list) and any(info.get("CARD_UID"))),
        "vendor": vendor,
        "manufacturer": _clean(info.get("MANUFACTURER")),
        "sku": _tag_number(info.get("SKU")),
        "weight_g": _tag_number(info.get("WEIGHT")),
        "length_m": _tag_number(info.get("LENGTH")),
        "diameter_mm": round(diameter / 100, 2) if diameter else None,
        "nozzle_temp": [t for t in nozzle] if any(nozzle) else None,
        "first_layer_temp": _tag_number(info.get("FIRST_LAYER_TEMP")),
        "other_layer_temp": _tag_number(info.get("OTHER_LAYER_TEMP")),
        "bed_temp": _tag_number(info.get("BED_TEMP")),
        "drying_temp": _tag_number(info.get("DRYING_TEMP")),
        "drying_time_h": _tag_number(info.get("DRYING_TIME")),
        "manufactured": f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) == 8 and date != "19700101" else None,
    }


FILAMENT_COLORS_MAX = 5  # print_task_config.FILAMENT_COLOR_NUMS_MAX


def filament_gcode(slot: int, ftype: str, sub_type: str, vendor: str,
                   color: str | None = None, force: bool = False, colors: list[str] | None = None) -> str:
    """SET_PRINT_FILAMENT_CONFIG for a slot (0-3), e.g. a spool without RFID tag.

    The firmware wants vendor, type and sub type together and refuses a slot
    with an official spool unless FORCE=1 (print_task_config.py). Klipper cuts
    a command at '#', '*' or ';', and quotes may not appear inside a value.
    """
    def quote(text: str) -> str:
        value = str(text or "").strip() or "NONE"
        if any(c in value for c in "\"'#*;\n\r"):
            raise ValueError(f"Invalid character in {value!r}")
        return f'"{value}"'

    if not 0 <= slot < PHYSICAL_SLOTS:
        raise ValueError(f"Invalid slot {slot + 1}")
    if not str(ftype or "").strip():
        raise ValueError("Filament type missing")
    parts = ["SET_PRINT_FILAMENT_CONFIG", f"CONFIG_EXTRUDER={slot}", f"VENDOR={quote(vendor)}",
             f"FILAMENT_TYPE={quote(str(ftype).upper())}", f"FILAMENT_SUBTYPE={quote(sub_type)}"]
    multi = [normalize_color(c) for c in colors or []]
    if any(c is None for c in multi):
        raise ValueError(f"Invalid colour in {colors!r}")
    if len(multi) > 1:
        # Multi-colour spool (silk dual/tri, rainbow): the firmware takes up to 5
        multi = multi[:FILAMENT_COLORS_MAX]
        parts.append(f"COLOR_NUMS={len(multi)} COLORS={','.join(c.lstrip('#') for c in multi)} MULTI_MODE=0")
    elif color or multi:
        rgb = normalize_color(color or multi[0])
        if rgb is None:
            raise ValueError(f"Invalid colour {color!r}")
        parts.append(f"FILAMENT_COLOR_RGBA={rgb.lstrip('#')}FF")
    if force:
        parts.append("FORCE=1")
    return " ".join(parts)


def _split(value: Any) -> list[str]:
    """Slicer list value (list or "a;b;c") -> list of strings."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return [part.strip() for part in str(value).split(";")]


def parse_file_filaments(meta: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Logical filaments of a print file (T0, T1, ...)."""
    meta = meta or {}
    types = _split(meta.get("filament_type"))
    colors = _split(meta.get("filament_colour"))
    names = _split(meta.get("filament_name"))
    weights = meta.get("filament_weight")
    used_mm = meta.get("filament_used_mm")
    # Snapmaker Moonraker: nozzle_diameter_list per filament (Orca), else one value for all
    nozzles = meta.get("nozzle_diameter_list")
    if not isinstance(nozzles, list):
        single = meta.get("nozzle_diameter")
        nozzles = [single] if isinstance(single, (int, float)) else []
    count = max(len(types), len(colors), len(names),
                len(weights) if isinstance(weights, list) else 0)
    count = min(count, LOGICAL_EXTRUDERS)

    result = []
    for i in range(count):
        weight = _at(weights, i)
        length = _at(used_mm, i)
        known = isinstance(weights, list) or isinstance(used_mm, list)
        used = True
        if known:
            used = bool((weight or 0) > 0 or (length or 0) > 0)
        result.append(
            {
                "index": i,
                "type": _clean(_at(types, i)),
                "color": normalize_color(_at(colors, i)),
                "name": _clean(_at(names, i)),
                "weight": round(float(weight), 2) if weight is not None else None,
                "used": used,
                "nozzle": _nozzle(nozzles, i),
            }
        )
    return result


def _nozzle(nozzles: list[Any], i: int) -> float | None:
    """Nozzle diameter for logical filament i; a single value applies to all."""
    if not nozzles:
        return None
    value = nozzles[i] if i < len(nozzles) else (nozzles[0] if len(nozzles) == 1 else None)
    return round(float(value), 2) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _rgb(color: str | None) -> tuple[int, int, int] | None:
    if not color:
        return None
    hex6 = color.lstrip("#")
    return int(hex6[0:2], 16), int(hex6[2:4], 16), int(hex6[4:6], 16)


def color_distance(a: str | None, b: str | None) -> float:
    """Weighted RGB distance ('redmean'), 0 = identical. Unknown = large."""
    ra, rb = _rgb(a), _rgb(b)
    if ra is None or rb is None:
        return 765.0
    rmean = (ra[0] + rb[0]) / 2
    dr, dg, db = ra[0] - rb[0], ra[1] - rb[1], ra[2] - rb[2]
    return ((2 + rmean / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rmean) / 256) * db * db) ** 0.5


def _same_type(a: str | None, b: str | None) -> bool:
    return bool(a and b and a.strip().upper() == b.strip().upper())


def suggest_mapping(
    filaments: list[dict[str, Any]], slots: list[dict[str, Any]]
) -> dict[int, int]:
    """Suggest logical -> physical mapping, similar to Snapmaker Orca.

    Criteria in order: loaded slot, same material type, similar colour, slot
    not yet taken. Without loaded slots T<n> stays on slot n (firmware
    default).
    """
    loaded = [s for s in slots if s.get("loaded")]
    taken: set[int] = set()
    mapping: dict[int, int] = {}
    for fil in (f for f in filaments if f.get("used")):
        idx = fil["index"]
        if not loaded:
            mapping[idx] = idx % PHYSICAL_SLOTS
            continue

        def score(slot: dict[str, Any], fil: dict[str, Any] = fil) -> tuple[int, float, int]:
            return (
                0 if _same_type(fil.get("type"), slot.get("type")) else 1,
                color_distance(fil.get("color"), slot.get("color")),
                1 if slot["index"] in taken else 0,
            )

        best = min(loaded, key=score)
        mapping[idx] = best["index"]
        taken.add(best["index"])
    return mapping


def map_table_option(mapping: dict[int, int]) -> str:
    """Format for MAP_TABLE: Python literal [[logical, physical], ...]."""
    pairs = sorted((int(k), int(v)) for k, v in mapping.items())
    for logical, physical in pairs:
        if not 0 <= logical < LOGICAL_EXTRUDERS or not 0 <= physical < PHYSICAL_SLOTS:
            raise ValueError(f"Invalid mapping T{logical} -> slot {physical + 1}")
    return "[" + ", ".join(f"[{a}, {b}]" for a, b in pairs) + "]"


def pick_thumbnail(meta: dict[str, Any] | None, target_width: int = 300) -> str | None:
    """Pick the relative path of the best-fitting thumbnail."""
    thumbs = [t for t in (meta or {}).get("thumbnails") or [] if t.get("relative_path")]
    if not thumbs:
        return None
    larger = [t for t in thumbs if (t.get("width") or 0) >= target_width]
    pool = larger or thumbs

    def width(t: dict[str, Any]) -> int:
        return t.get("width") or 0

    chosen = min(pool, key=width) if larger else max(pool, key=width)
    return chosen["relative_path"]


def thumbnail_source(file_path: str, relative: str) -> str:
    """Path below /server/files/gcodes/ for a thumbnail."""
    folder = posixpath.dirname(file_path)
    return posixpath.normpath(posixpath.join(folder, relative)).lstrip("/")


def describe_file(path: str, entry: dict[str, Any], meta: dict[str, Any] | None) -> dict[str, Any]:
    """File list entry for the card: name, times, weight, filaments."""
    meta = meta or {}
    name = posixpath.basename(path)
    for suffix in PRINTABLE_SUFFIXES:
        if name.lower().endswith(suffix):
            name = name[: -len(suffix)]
            break
    filament_mm = meta.get("filament_total")
    return {
        "path": path,
        "name": name,
        "modified": entry.get("modified"),
        "size": entry.get("size"),
        "time": meta.get("estimated_time"),
        "layers": meta.get("layer_count"),
        "filament": round(filament_mm / 1000, 2) if isinstance(filament_mm, (int, float)) else None,
        "weight": meta.get("filament_weight_total"),
        "filaments": parse_file_filaments(meta),
        "thumb": None,
    }


# ── Slicer settings (file inspector) ─────────────────────────────────────────
# Orca/Snapmaker Orca write all settings as "; key = value" into a config block
# at the end of the G-code; PrusaSlicer does the same with other key names.
# Only the tail of the file is read (SETTINGS_TAIL_BYTES).
SETTINGS_TAIL_BYTES = 256 * 1024
_SETTING_LINE = re.compile(r"^;\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$")
# Orca curr_bed_type -> key of the bed temperature for that plate
_PLATE_TEMP_KEYS = {
    "cool plate": "cool_plate_temp", "engineering plate": "eng_plate_temp",
    "high temp plate": "hot_plate_temp", "smooth pei plate": "hot_plate_temp",
    "textured pei plate": "textured_plate_temp", "supertack plate": "supertack_plate_temp",
    "textured cool plate": "textured_cool_plate_temp",
}


def read_settings_block(text: str) -> dict[str, str]:
    """All "; key = value" comment lines (last one wins), e.g. Orca's CONFIG_BLOCK."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = _SETTING_LINE.match(line)
        if m and len(m.group(2)) < 2000:
            out[m.group(1)] = m.group(2)
    return out


def _num(value: Any) -> float | None:
    try:
        return float(str(value).strip().rstrip("%").strip())
    except (TypeError, ValueError):
        return None


def _list(value: Any) -> list[str]:
    return [v.strip() for v in re.split(r"[,;]", str(value or "")) if v.strip()] if value is not None else []


def _flag(value: Any) -> bool | None:
    v = str(value).strip().lower() if value is not None else ""
    if v in ("1", "true", "yes"):
        return True
    if v in ("0", "false", "no"):
        return False
    return None


def parse_slicer_settings(raw: dict[str, str], used: list[int] | None = None) -> dict[str, Any] | None:
    """Readable slicer settings from a G-code config block; None if nothing is known.

    ``used``: filament indices the print uses (temperatures only for those).
    """
    g = raw.get
    if not raw:
        return None
    def per_filament(*keys: str) -> list[float | None]:
        for key in keys:
            vals = [_num(v) for v in _list(g(key))]
            if vals:
                idx = used if used else range(len(vals))
                return [vals[i] if i < len(vals) else None for i in idx]
        return []
    plate = g("curr_bed_type")
    plate_key = _PLATE_TEMP_KEYS.get(str(plate or "").strip().lower())
    bed = per_filament(*(k for k in (plate_key, "bed_temperature") if k))
    bed_first = per_filament(*(k for k in (f"{plate_key}_initial_layer" if plate_key else None,
                                           "first_layer_bed_temperature") if k))
    density = g("sparse_infill_density") or g("fill_density")
    dens = _num(density)
    if dens is not None and "%" not in str(density) and dens <= 1:
        dens *= 100  # PrusaSlicer may write 0.15
    support = _flag(g("enable_support") if g("enable_support") is not None else g("support_material"))
    brim = g("brim_type")
    brim_w = _num(g("brim_width"))
    out = {
        "slicer": g("slicer") or None,
        "profile": (g("print_settings_id") or "").strip('"') or None,
        "printer_profile": (g("printer_settings_id") or "").strip('"') or None,
        "layer_height": _num(g("layer_height")),
        "first_layer_height": _num(g("initial_layer_print_height") or g("first_layer_height")),
        "walls": _num(g("wall_loops") or g("perimeters")),
        "top_layers": _num(g("top_shell_layers") or g("top_solid_layers")),
        "bottom_layers": _num(g("bottom_shell_layers") or g("bottom_solid_layers")),
        "infill": dens,
        "infill_pattern": g("sparse_infill_pattern") or g("fill_pattern") or None,
        "support": support,
        "support_type": (g("support_type") or g("support_material_style")) if support else None,
        "support_build_plate_only": _flag(g("support_on_build_plate_only") or g("support_material_buildplate_only")) if support else None,
        "brim": (brim if brim and brim != "no_brim" else None) or (f"{brim_w:g} mm" if brim is None and brim_w else None),
        "brim_width": brim_w if brim and brim != "no_brim" else None,
        "prime_tower": _flag(g("enable_prime_tower") or g("wipe_tower")),
        "ironing": (g("ironing_type") if g("ironing_type") not in (None, "no ironing") else None),
        "seam": g("seam_position") or None,
        "plate": plate or None,
        "nozzle_temp": per_filament("nozzle_temperature", "temperature"),
        "nozzle_temp_first": per_filament("nozzle_temperature_initial_layer", "first_layer_temperature"),
        "bed_temp": bed,
        "bed_temp_first": bed_first,
        "speed_outer_wall": _num(g("outer_wall_speed") or g("external_perimeter_speed")),
        "speed_inner_wall": _num(g("inner_wall_speed") or g("perimeter_speed")),
        "speed_infill": _num(g("sparse_infill_speed") or g("infill_speed")),
    }
    if all(v in (None, [], "") for v in out.values()):
        return None
    return out


# ── Tool changes ────────────────────────────────────────────────────────────
# The firmware permanently counts every successful head change per head
# (u1-klipper/klippy/kinematics/extruder.py, ExtruderSwitchRecorder,
# fields switch_count, retry_count, error_count, last_maintenance_count in
# the status of extruder ... extruder3). There is no per-print counter;
# track_print_switches derives it as a difference.

EXTRUDER_OBJECTS = ("extruder", "extruder1", "extruder2", "extruder3")
SWITCH_FIELDS = ("switch_count", "retry_count", "error_count", "last_maintenance_count")
# Firmware default (individual_maintenance_threshold in [extruder]).
MAINTENANCE_THRESHOLD = 25100
ACTIVE_PRINT_STATES = ("printing", "paused")
# Right after a print started by us, print_stats briefly still reports the
# old state (standby/complete). The counter waits this long for "printing".
START_GRACE_S = 120


def parse_tool_changes(status: dict[str, Any] | None) -> dict[str, Any] | None:
    """Counters of all heads; None if the firmware does not provide any."""
    status = status or {}
    heads = []
    for i, name in enumerate(EXTRUDER_OBJECTS):
        ext = status.get(name) or {}
        if not isinstance(ext.get("switch_count"), int):
            continue
        switches = ext["switch_count"]
        heads.append(
            {
                "index": i,
                "switches": switches,
                "retries": int(ext.get("retry_count") or 0),
                "errors": int(ext.get("error_count") or 0),
                "since_maintenance": max(0, switches - int(ext.get("last_maintenance_count") or 0)),
            }
        )
    if not heads:
        return None
    return {
        "total": sum(h["switches"] for h in heads),
        "heads": heads,
        "maintenance_threshold": MAINTENANCE_THRESHOLD,
    }


def _delta(start: float | None, end: float | None) -> float | None:
    if start is None or end is None:
        return None
    return max(0.0, end - start)


# Fields of the running print that move into the record when it finishes.
_CARRY = ("name", "thumb", "filaments", "filament_total", "filament_used", "print_duration",
          "map_table", "spool_ids", "spool_start", "spool_changes", "moonraker_spools", "source", "mapping", "options",
          "pause_layers", "begin_s",
          "slicer_print_s", "prep_phases")


def _close(active: dict[str, Any], counters: dict[str, float | None],
           result: str | None, now: float) -> dict[str, Any]:
    """Turn the active print into a finished record with its consumption."""
    base = active.get("start") or {}
    last: dict[str, Any] = {
        "file": active.get("file"),
        "result": result,
        "started": active.get("started"),
        "ended": now,
    }
    for key, value in counters.items():
        d = _delta(base.get(key), value)
        last[key] = None if d is None else (int(d) if key == "switches" else round(d, 4))
    for key in _CARRY:
        if active.get(key) is not None:
            last[key] = active[key]
    if active.get("energy_cost") is not None:
        last["energy_cost"] = round(active["energy_cost"], 4)
    return last


def migrate_print_state(state: dict[str, Any] | None) -> dict[str, Any]:
    """Bring stored state from older versions into the current format."""
    state = dict(state or {})
    active = state.get("active")
    if isinstance(active, dict) and "start_total" in active:
        active = {k: v for k, v in active.items() if k != "start_total"}
        active["start"] = {"switches": state["active"]["start_total"]}
    history = [h for h in state.get("history") or [] if isinstance(h, dict)]
    last = state.get("last") if isinstance(state.get("last"), dict) else None
    if last and not history:
        history = [last]
    return {
        "active": active if isinstance(active, dict) else None,
        "last": last,
        "history": history,
        "files": [f for f in state.get("files") or [] if isinstance(f, dict)],
        "timelapses": [v for v in state.get("timelapses") or [] if isinstance(v, dict)],
        # 2.5: yearly material tables (long-term statistics, stats.merge_material_years)
        "material_years": state["material_years"] if isinstance(state.get("material_years"), dict) else {},
        # 2.6 (#32): chosen quiet mode (kept until set back to normal)
        "silent_mode": state["silent_mode"] if state.get("silent_mode") in ("reduced", "quiet") else None,
    }


def _accumulate_cost(active: dict[str, Any], energy: float | None, price: float | None) -> dict[str, Any]:
    """Accumulate energy cost continuously: delta kWh x price at that moment.

    This handles dynamic tariffs (hourly prices) correctly instead of
    applying the price at the end of the print to the whole print.
    """
    if energy is None:
        return active
    prev = active.get("energy_prev")
    if prev is not None and price is None:
        # Price briefly unknown: keep the base; the delta is charged at the
        # next known price instead of being lost.
        return active
    out = {**active, "energy_prev": energy}
    if prev is not None and price is not None and energy >= prev:
        out["energy_cost"] = (active.get("energy_cost") or 0.0) + (energy - prev) * price
    return out


def track_print(
    state: dict[str, Any],
    print_state: str | None,
    filename: str | None,
    counters: dict[str, float | None],
    now: float,
    *,
    pending: bool = False,
    price: float | None = None,
    stats: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None, bool]:
    """Advance the running or last print.

    ``counters`` are monotonically increasing counters (tool changes, kWh);
    their difference between start and end of a print is its consumption.
    ``price`` is the current energy price per kWh, ``stats`` are
    print_duration and filament_used from print_stats.
    Returns the new state, the print that just finished (or None) and whether
    the structure changed (save immediately). ``pending=True`` registers a
    start that was just triggered by the integration itself.
    """
    rest = {k: v for k, v in state.items() if k not in ("active", "last")}
    active = state.get("active")
    last = state.get("last")
    running = print_state in ACTIVE_PRINT_STATES
    finished = None
    changed = False
    energy = counters.get("energy")

    def begin(pend: bool) -> dict[str, Any]:
        new: dict[str, Any] = {"file": filename, "started": now, "start": dict(counters)}
        if energy is not None:
            new["energy_prev"] = energy
            new["energy_cost"] = 0.0 if price is not None else None
        if pend:
            new["pending"] = True
        return new

    def out() -> dict[str, Any]:
        return {**rest, "active": active, "last": last}

    if pending:
        if active and not active.get("pending"):
            active = _accumulate_cost(active, energy, price)
            last = finished = _close(active, counters, "unknown", now)
        active = begin(True)
        return out(), finished, True

    if active and active.get("pending"):
        if running:
            active = {k: v for k, v in active.items() if k != "pending"}
            changed = True
        elif now - float(active.get("started") or now) > START_GRACE_S:
            # The print never got going: record nothing.
            active = None
            return out(), None, True
        else:
            return state, None, False

    if active:
        active = _accumulate_cost(active, energy, price)
        if running and stats:
            for key in ("print_duration", "filament_used"):
                if isinstance(stats.get(key), (int, float)):
                    active[key] = stats[key]

    # Print finished, or the next one already started between two polls.
    if active and (not running or (filename and filename != active.get("file"))):
        last = finished = _close(active, counters, print_state if not running else "unknown", now)
        active = None
        changed = True

    if running and not active:
        active = begin(False)
        changed = True

    if active:
        # Counter reset or only known now: move the base along.
        base = dict(active.get("start") or {})
        for key, value in counters.items():
            if value is None:
                continue
            if base.get(key) is None or value < base[key]:
                base[key] = value
        if base != (active.get("start") or {}):
            active = {**active, "start": base}
            changed = True

    return out(), finished, changed


def print_progress(state: dict[str, Any], counters: dict[str, float | None]) -> dict[str, Any]:
    """Consumption of the running print per counter (None without a running print)."""
    active = state.get("active")
    if not active or active.get("pending"):
        return {key: None for key in (*counters, "energy_cost")}
    base = active.get("start") or {}
    result: dict[str, Any] = {}
    for key, value in counters.items():
        d = _delta(base.get(key), value)
        result[key] = None if d is None else (int(d) if key == "switches" else round(d, 4))
    cost = active.get("energy_cost")
    result["energy_cost"] = None if cost is None else round(cost, 4)
    return result


# ── Filament usage and cost per print ───────────────────────────────────────
FILAMENT_PRICE_KEYS = ("PLA", "PETG", "ABS", "ASA", "TPU", "PA")


def filament_price_for(ftype: str | None, prices: dict[str, float | None]) -> float | None:
    """Price per kg for a material type; 'PLA-CF' falls back to 'PLA'."""
    key = (ftype or "").upper()
    for cand in (key, key.split("-")[0].split(" ")[0]):
        if prices.get(cand) is not None:
            return prices[cand]
    return prices.get("OTHER")


def average_kw(history: list[dict[str, Any]]) -> float | None:
    """Average printer power from finished prints (kWh / hours, prints of 10 min and more)."""
    kwh = hours = 0.0
    for item in history:
        energy, duration = item.get("energy"), item.get("duration")
        if isinstance(energy, (int, float)) and isinstance(duration, (int, float)) and energy > 0 and duration >= 600:
            kwh += energy
            hours += duration / 3600
    return round(kwh / hours, 4) if hours else None


def estimate_cost(
    file: dict[str, Any], prices: dict[str, float | None], kwh_price: float | None, avg_kw: float | None
) -> dict[str, float] | None:
    """Cost before printing: slicer weight x material price + print time x average power x energy price."""
    out: dict[str, float] = {}
    fils = [f for f in file.get("filaments") or [] if f.get("used") is not False and f.get("weight")]
    if fils:
        costs = [filament_price_for(f.get("type"), prices) for f in fils]
        if all(c is not None for c in costs):
            out["filament"] = round(sum(f["weight"] * c / 1000 for f, c in zip(fils, costs, strict=True)), 2)
    elif file.get("weight") and prices.get("OTHER") is not None:
        out["filament"] = round(file["weight"] * prices["OTHER"] / 1000, 2)
    est = file.get("time")
    if isinstance(est, (int, float)) and est > 0 and kwh_price is not None and avg_kw:
        out["energy_kwh"] = round(est / 3600 * avg_kw, 3)
        out["energy"] = round(out["energy_kwh"] * kwh_price, 2)
    if not out:
        return None
    out["total"] = round(out.get("filament", 0) + out.get("energy", 0), 2)
    return out


def summarize_print(record: dict[str, Any], prices: dict[str, float | None],
                    slot_prices: dict[int, float] | None = None) -> dict[str, Any]:
    """Add weight, filament cost and total cost to a finished print.

    ``slot_prices``: price per kg of the spool in each head (Spoolman); beats the
    price per material for the filaments printed from that head.

    The weight comes from the slicer. For cancelled prints it is reduced by
    the ratio of actually extruded to planned length
    (print_stats.filament_used / filament_total from the file metadata).
    """
    out = dict(record)
    fils = [f for f in record.get("filaments") or [] if f.get("weight")]
    scale = 1.0
    used, total = record.get("filament_used"), record.get("filament_total")
    if record.get("result") != "complete" and used and total:
        scale = max(0.0, min(1.0, used / total))
    if fils:
        grams = sum(f["weight"] for f in fils) * scale
        out["filament_g"] = round(grams, 1)
        table = record.get("map_table") or []

        def price(pos: int, f: dict[str, Any]) -> float | None:
            logical = f.get("index", pos)
            slot = table[logical] if isinstance(logical, int) and 0 <= logical < len(table) else logical
            own = (slot_prices or {}).get(slot) if isinstance(slot, int) else None
            return own if own is not None else filament_price_for(f.get("type"), prices)

        costs = [price(pos, f) for pos, f in enumerate(fils)]
        if all(c is not None for c in costs):
            out["filament_cost"] = round(
                sum(f["weight"] * scale * c / 1000 for f, c in zip(fils, costs, strict=True)), 2
            )
    elif isinstance(used, (int, float)) and used > 0:
        out["filament_m"] = round(used / 1000, 2)
    parts = [out.get("energy_cost"), out.get("filament_cost")]
    if any(p is not None for p in parts):
        out["total_cost"] = round(sum(p for p in parts if p is not None), 2)
    if out.get("energy_cost") is not None:
        out["energy_cost"] = round(out["energy_cost"], 2)
    started, ended = record.get("started"), record.get("ended")
    out["duration"] = record.get("print_duration") or (
        round(ended - started) if started and ended else None
    )
    out.pop("filaments", None)
    out["materials"] = sorted({f.get("type") for f in fils if f.get("type")})
    return out


def _grid_connections(prefs: dict[str, Any]) -> list[dict[str, Any]]:
    """Grid connections in the energy dashboard's settings, in the form of any Home Assistant version.

    Up to 2026.12: ``energy_sources`` with ``type: grid``. From 2027.1 (2.7.3, #52):
    ``sources``, each with a ``resource``; the grid is the electricity meter. Gas, water
    and heat are meters too, solar is ``production`` and the whole home ``home``.
    """
    if "sources" in prefs:
        return [s for s in prefs["sources"] or []
                if isinstance(s, dict) and s.get("resource") == "electricity" and s.get("type") == "meter"]
    return [s for s in prefs.get("energy_sources") or [] if isinstance(s, dict) and s.get("type") == "grid"]


def energy_dashboard_price(prefs: Any, states: Any) -> tuple[float | None, str | None]:
    """Grid price from Home Assistant's energy dashboard: (price per kWh, source).

    The first grid import (flow_from) with a price entity or a fixed price is
    used; ``states`` is ``hass.states``. Newer schemas without flow_from are
    read the same way from the grid source itself.
    """
    if not isinstance(prefs, dict):
        return None, None
    for src in _grid_connections(prefs):
        for flow in src.get("flow_from") or [src]:
            entity = flow.get("entity_energy_price")
            if entity:
                st = states.get(entity)
                price = price_per_kwh(st.state, st.attributes.get("unit_of_measurement")) if st else None
                if price is not None:
                    return price, entity
            number = flow.get("number_energy_price")
            if isinstance(number, (int, float)) and not isinstance(number, bool):
                return float(number), "fixed"
    return None, None


# Short symbols for the currency set in Home Assistant (Settings > System > General).
# Others are shown with their ISO code, which is always unambiguous.
CURRENCY_SYMBOLS = {
    "EUR": "€", "USD": "$", "GBP": "£", "TRY": "₺", "JPY": "¥", "CNY": "¥",
    "INR": "₹", "KRW": "₩", "PLN": "zł", "UAH": "₴",
}


def currency_symbol(code: str | None) -> str:
    """Display symbol for an ISO currency code; € if Home Assistant has none."""
    code = (code or "EUR").upper()
    return CURRENCY_SYMBOLS.get(code, code)


def price_per_kwh(state: str | None, unit: str | None) -> float | None:
    """Price entity in currency per kWh; ct/kWh and per MWh are converted."""
    try:
        value = float(state)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    u = (unit or "").replace(" ", "").lower()
    if u.startswith(("ct", "cent", "c/")):
        value /= 100
    if u.endswith("/mwh"):
        value /= 1000
    elif u.endswith("/wh"):
        value *= 1000
    return value


ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}


def energy_kwh(state: str | None, unit: str | None) -> float | None:
    """State of an energy meter in kWh; None if unusable."""
    factor = ENERGY_FACTORS.get(unit or "kWh")
    if factor is None:
        return None
    try:
        return float(state) * factor  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


# ── Timelapses ──────────────────────────────────────────────────────────────
# The U1 stores timelapses through a closed Snapmaker service. With stock
# firmware Moonraker shows them in the "camera" folder (/oem/printer_data/
# camera); Fluidd timelapse uses "timelapse". All folders are searched
# except config and logs.
VIDEO_SUFFIXES = (".mp4", ".webm", ".mkv")
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png")
TIMELAPSE_SKIP_ROOTS = ("config", "logs", "config_examples", "docs")


# Stock firmware: <print name>_<YYYYMMDDHHMMSS>.mp4 plus _cover.jpg (large) and
# .jpg (thumbnail) with the same stem.
_STAMP = re.compile(r"^(?P<name>.*?)_(?P<ts>\d{14})$")


def dedupe_timelapses(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Newest first, each video once.

    paxx12 firmware can expose the same timelapse folder under two Moonraker
    roots (e.g. ``camera`` and ``timelapse``); the same file then shows up twice
    with identical name, size and time. The first root (sorted before) wins.
    """
    seen: set[tuple[str, Any, Any]] = set()
    out = []
    for v in sorted(videos, key=lambda v: v.get("modified") or 0, reverse=True):
        key = (posixpath.basename(str(v.get("path", ""))).lower(), v.get("size"), round(float(v.get("modified") or 0)))
        if key in seen:
            continue
        seen.add(key)
        out.append(v)
    return out


def pick_timelapses(root: str, entries: list[dict[str, Any]], limit: int = 20) -> list[dict[str, Any]]:
    """Videos of a folder, newest first, with the matching preview image."""
    images: dict[str, str] = {}
    by_dir: dict[str, str] = {}
    for e in entries:
        path = str(e.get("path", ""))
        low = path.lower()
        if low.endswith(IMAGE_SUFFIXES):
            if posixpath.basename(low) == "monitor.jpg":
                continue  # stock firmware's live camera image, not a timelapse preview
            images[posixpath.splitext(low)[0]] = path
            by_dir.setdefault(posixpath.dirname(low), path)
    videos = []
    for e in entries:
        path = str(e.get("path", ""))
        if not path.lower().endswith(VIDEO_SUFFIXES) or posixpath.basename(path).startswith("."):
            continue
        stem = posixpath.splitext(path.lower())[0]
        folder = posixpath.dirname(path.lower())
        # Cover before thumbnail, otherwise the first image in the same subfolder.
        poster = (images.get(f"{stem}_cover") or images.get(stem)
                  or (by_dir.get(folder) if folder else None))
        base = posixpath.splitext(posixpath.basename(path))[0]
        match = _STAMP.match(base)
        recorded = None
        if match:
            ts = match["ts"]
            recorded = f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]}T{ts[8:10]}:{ts[10:12]}:{ts[12:14]}"
        videos.append(
            {
                "root": root,
                "path": path,
                "name": (match["name"] if match else base).replace("_", " "),
                "recorded": recorded,
                "size": e.get("size"),
                "modified": e.get("modified"),
                "poster": poster,
                # small preview image (U1: <name>.jpg), if present
                "thumb": images.get(stem) if images.get(stem) != poster else None,
            }
        )
    videos.sort(key=lambda v: v.get("modified") or 0, reverse=True)
    return videos[:limit]


# ── Spoolman ────────────────────────────────────────────────────────────────
# Spoolman (github.com/Donkie/Spoolman, API v1): GET /api/v1/spool returns
# spools with filament{name, material, color_hex, vendor{name}},
# remaining_weight, initial_weight, last_used, archived. Usage is booked with
# PUT /api/v1/spool/{id}/use {"use_weight": g}.
# Moonraker only knows ONE active spool; for four heads the integration
# therefore assigns spools itself and books usage per head.


def compact_spool(spool: dict[str, Any]) -> dict[str, Any]:
    """Reduce a Spoolman spool to the fields the card needs."""
    fil = spool.get("filament") or {}
    vendor = (fil.get("vendor") or {}).get("name")
    color = normalize_color(fil.get("color_hex"))
    multi = [c for c in (normalize_color(x) for x in str(fil.get("multi_color_hexes") or "").split(",")) if c]
    return {
        "id": spool.get("id"),
        "name": fil.get("name") or fil.get("material") or f"Spule {spool.get('id')}",
        "vendor": vendor,
        "material": fil.get("material"),
        "color": color or (multi[0] if multi else None),
        "colors": multi or ([color] if color else []),
        "remaining_weight": _round(spool.get("remaining_weight")),
        "initial_weight": _round(spool.get("initial_weight") or fil.get("weight")),
        # empty spool: spool, else filament, else vendor default
        "spool_weight": _round(spool.get("spool_weight") or fil.get("spool_weight")
                               or (fil.get("vendor") or {}).get("empty_spool_weight")),
        "location": spool.get("location"),
        "last_used": spool.get("last_used"),
        "used_weight": _round(spool.get("used_weight")),
        "archived": bool(spool.get("archived")),
        "price_kg": _price_kg(spool),
        # 2.4: spool details and labels in the card
        "extruder_temp": fil.get("settings_extruder_temp"),
        "bed_temp": fil.get("settings_bed_temp"),
        "lot_nr": spool.get("lot_nr") or None,
    }


def _price_kg(spool: dict[str, Any]) -> float | None:
    """Price per kg of a Spoolman spool: spool price, else filament price, per its net weight."""
    fil = spool.get("filament") or {}
    price = spool.get("price")
    if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
        price = fil.get("price")
    weight = spool.get("initial_weight") or fil.get("weight")
    if not isinstance(price, (int, float)) or price <= 0 or not isinstance(weight, (int, float)) or weight <= 0:
        return None
    return round(price / weight * 1000, 2)


def material_prices(spools: list[dict[str, Any]]) -> dict[str, float]:
    """Average price per kg per material over the Spoolman spools with a price."""
    sums: dict[str, list[float]] = {}
    for s in spools:
        mat = str(s.get("material") or "").strip().upper()
        if mat and isinstance(s.get("price_kg"), (int, float)):
            sums.setdefault(mat, []).append(s["price_kg"])
    return {m: round(sum(v) / len(v), 2) for m, v in sums.items()}


# Typical densities (g/cm³) for new Spoolman filaments; Spoolman requires one.
DENSITY = {"PLA": 1.24, "PLA-CF": 1.29, "PETG": 1.27, "PETG-CF": 1.30, "ABS": 1.04, "ASA": 1.07,
           "TPU": 1.21, "PA": 1.14, "PA-CF": 1.20, "PC": 1.20, "PVA": 1.23, "HIPS": 1.04}


def find_or_build_filament(filaments: list[dict[str, Any]], vendor_id: int, material: str, name: str,
                           color: str | None, weight: float, spool_weight: float | None,
                           temps: tuple[int | None, int | None] = (None, None),
                           extra: dict[str, Any] | None = None) -> tuple[int | None, dict[str, Any]]:
    """Existing Spoolman filament (same vendor, material, name and colour) or the body for a new one.

    Returns ``(id, {})`` for a match, ``(None, body)`` otherwise. ``extra`` (2.4):
    density, diameter and article_number entered in the card replace the defaults
    of a new filament (density by material table, 1.75 mm).
    """
    hexcol = (normalize_color(color) or "").lstrip("#").lower() or None
    mat = material.strip().upper()
    for f in filaments:
        if ((f.get("vendor") or {}).get("id") == vendor_id
                and str(f.get("material") or "").strip().upper() == mat
                and str(f.get("name") or "").strip().casefold() == name.strip().casefold()
                and (str(f.get("color_hex") or "").lower() or None) == hexcol):
            return f["id"], {}
    body: dict[str, Any] = {
        "name": name.strip(), "vendor_id": vendor_id, "material": mat,
        "density": DENSITY.get(mat, DENSITY.get(mat.split("-")[0], 1.24)), "diameter": 1.75,
        "weight": round(float(weight), 1),
    }
    if hexcol:
        body["color_hex"] = hexcol
    if spool_weight:
        body["spool_weight"] = round(float(spool_weight), 1)
    if temps[0]:
        body["settings_extruder_temp"] = int(temps[0])
    if temps[1]:
        body["settings_bed_temp"] = int(temps[1])
    for key in ("density", "diameter"):
        if (extra or {}).get(key):
            body[key] = round(float(extra[key]), 3)
    if str((extra or {}).get("article_number") or "").strip():
        body["article_number"] = str(extra["article_number"]).strip()
    return None, body


# Sub types the firmware/Snapmaker Orca know, found in a Spoolman filament name or material.
SPOOL_SUBTYPES = ("Matte", "Silk", "HF", "Basic", "Glow", "Marble", "Wood", "Sparkle", "Galaxy", "Metal",
                  "Translucent", "Tough", "Rapid")
_FW_FORBIDDEN = "\"'#*;\n\r"


def spool_filament(spool: dict[str, Any] | None) -> dict[str, Any] | None:
    """Firmware filament (type, sub type, vendor, colour) for a Spoolman spool; None without material.

    Spoolman keeps the material free-form ("PLA", "PLA Matte", "petg"); the
    firmware wants type and sub type separately. Characters Klipper would cut
    a command at are dropped.
    """
    if not spool:
        return None
    def clean(text: Any) -> str:
        return "".join(c for c in str(text or "") if c not in _FW_FORBIDDEN).strip()
    material = clean(spool.get("material"))
    if not material:
        return None
    parts = material.split()
    ftype = parts[0].upper()
    words = " ".join([*parts[1:], clean(spool.get("name"))]).lower().split()
    sub = next((s for s in SPOOL_SUBTYPES if s.lower() in words), "")
    if not sub and len(parts) > 1:
        sub = parts[1].capitalize()
    colors = [c for c in (normalize_color(x) for x in spool.get("colors") or []) if c]
    return {"type": ftype, "sub_type": sub, "vendor": clean(spool.get("vendor")) or "Generic",
            "color": normalize_color(spool.get("color")),
            "colors": colors[:FILAMENT_COLORS_MAX] if len(colors) > 1 else []}


def _round(value: Any) -> float | None:
    return round(float(value), 1) if isinstance(value, (int, float)) else None


def slot_fingerprint(slot: dict[str, Any]) -> str | None:
    """Fingerprint of the loaded filament; if it changes, the mapping is no longer valid."""
    if not slot.get("loaded"):
        return None
    return "|".join(str(slot.get(k) or "").upper() for k in ("type", "sub_type", "vendor", "color"))


def _spool_score(slot: dict[str, Any], spool: dict[str, Any]) -> tuple:
    """Sort key for how well a spool matches a slot (lower is better)."""
    stype, sub = (slot.get("type") or "").upper(), (slot.get("sub_type") or "").upper()
    material = (spool.get("material") or "").upper()
    name = (spool.get("name") or "").upper()
    vendor_ok = bool(slot.get("vendor") and spool.get("vendor")
                     and slot["vendor"].strip().upper() == spool["vendor"].strip().upper())
    return (
        0 if stype and (material == stype or material.split("-")[0] == stype) else 1,
        # Colour in steps so that nearly identical colours count as equal
        round(color_distance(slot.get("color"), spool.get("color")) / 40),
        0 if not sub or sub in name or sub in material else 1,
        0 if vendor_ok else 1,
        # opened, most recently used spool first
        0 if spool.get("used_weight") else 1,
        "\uffff" if not spool.get("last_used") else _neg(spool["last_used"]),
        spool.get("remaining_weight") if spool.get("remaining_weight") is not None else 1e9,
    )


def _neg(text: str) -> str:
    """Sort key for 'newest first' with ISO timestamps."""
    return "".join(chr(255 - ord(c)) if c.isdigit() else c for c in text)


# The same colour family stays below ~100 in redmean distance (black/almost
# black 84, cream/white 55), different colours are above ~180 (white/silver 189).
SPOOL_COLOR_LIMIT = 150


def _color_close(slot: dict[str, Any], spool: dict[str, Any]) -> bool:
    if not slot.get("color") or not spool.get("color"):
        return True  # without a colour the material decides
    return color_distance(slot["color"], spool["color"]) <= SPOOL_COLOR_LIMIT


GENERIC_VENDORS = {"", "GENERIC", "SNAPMAKER"}  # what the display sets without RFID: says nothing


def spool_fits_slot(slot: dict[str, Any], spool: dict[str, Any]) -> bool:
    """2.4.0b4: is the loaded filament plausibly still this spool (offer it again)?

    Same material, a close colour and – only when the printer reports a real
    vendor (RFID or chosen on the display) – the same vendor. A head reloaded
    with Sunlu PETG must not be offered the Creality spool it had before.

    The stock firmware reports "PLA Generic" for every spool without a tag after
    loading (its default, not what is loaded): that says nothing, so the old
    spool is still offered then (the card also offers "choose another spool").
    """
    vendor = (slot.get("vendor") or "").strip().upper()
    if (slot.get("type") or "PLA").strip().upper() == "PLA" and vendor in GENERIC_VENDORS:
        return True  # firmware default after loading – unknown, keep offering
    if _spool_score(slot, spool)[0] != 0 or not _color_close(slot, spool):
        return False
    if vendor not in GENERIC_VENDORS and spool.get("vendor"):
        return vendor == str(spool["vendor"]).strip().upper()
    return True


def suggest_spools(
    slots: list[dict[str, Any]],
    spools: list[dict[str, Any]],
    fixed: dict[int, int | None] | None = None,
) -> dict[int, int | None]:
    """Assign spools to the loaded heads; ``fixed`` (manual) entries are left alone.

    A spool can physically only sit in one head: each is assigned at most
    once. If the material does not match, nothing is assigned.
    """
    fixed = dict(fixed or {})
    taken = {sid for sid in fixed.values() if sid}
    result: dict[int, int | None] = {}
    for slot in slots:
        idx = slot["index"]
        if idx in fixed:
            result[idx] = fixed[idx]
            continue
        if not slot.get("loaded"):
            result[idx] = None
            continue
        pool = [s for s in spools if not s.get("archived") and s["id"] not in taken]
        best = min(pool, key=lambda s: _spool_score(slot, s), default=None)
        if best is None or _spool_score(slot, best)[0] != 0 or not _color_close(slot, best):
            # Better no assignment than a wrong spool that usage is then booked from.
            result[idx] = None
            continue
        result[idx] = best["id"]
        taken.add(best["id"])
    return result


def grams_per_slot(record: dict[str, Any]) -> dict[int, float]:
    """Consumption of a print per physical head.

    Weight per logical filament (slicer) x share when cancelled, distributed
    to the heads via the print's map table (print_task_config.extruder_map_table:
    position = logical, value = head).
    """
    fils = [f for f in record.get("filaments") or [] if f.get("weight")]
    if not fils:
        return {}
    scale = 1.0
    used, total = record.get("filament_used"), record.get("filament_total")
    if record.get("result") != "complete" and used and total:
        scale = max(0.0, min(1.0, used / total))
    table = record.get("map_table") or []
    out: dict[int, float] = {}
    for pos, fil in enumerate(fils):
        logical = fil.get("index", pos)
        slot = table[logical] if isinstance(logical, int) and 0 <= logical < len(table) else logical
        if not isinstance(slot, int) or not 0 <= slot < PHYSICAL_SLOTS:
            continue
        out[slot] = round(out.get(slot, 0.0) + fil["weight"] * scale, 2)
    return out


_OBJ_SUFFIX = re.compile(r"_id_(\d+)_copy_(\d+)$")


def object_label(name: str, names: list[str]) -> str:
    """Readable object name: Orca's ``Teil_id_0_copy_1`` -> ``Teil (2)`` when there are copies."""
    m = _OBJ_SUFFIX.search(name)
    if not m:
        return name
    base = name[: m.start()]
    same = [n for n in names if n.startswith(base) and _OBJ_SUFFIX.search(n)]
    return f"{base} ({int(m.group(2)) + 1})" if len(same) > 1 else base


def exclude_state(eo: dict[str, Any] | None) -> dict[str, Any]:
    """Klipper's exclude_object status reduced for the card."""
    eo = eo if isinstance(eo, dict) else {}
    objects = [o for o in eo.get("objects") or [] if isinstance(o, dict) and o.get("name")]
    names = [str(o["name"]) for o in objects]
    return {
        "objects": [
            {"name": str(o["name"]), "label": object_label(str(o["name"]), names),
             "center": o.get("center"), "polygon": o.get("polygon")}
            for o in objects
        ],
        "excluded": [str(n) for n in eo.get("excluded_objects") or []],
        "current": eo.get("current_object"),
    }


# ── 2.4.0b3: Spoolman extra fields and the edit form ──────────────────────
EXTRA_TYPES = ("text", "integer", "integer_range", "float", "float_range", "datetime", "boolean", "choice")


def decode_extra(extra: Any) -> dict[str, Any]:
    """Spoolman keeps every extra value JSON-encoded as a string; give the values back."""
    out: dict[str, Any] = {}
    for key, raw in (extra or {}).items() if isinstance(extra, dict) else []:
        try:
            out[str(key)] = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            out[str(key)] = raw  # written by hand as plain text
    return out


def encode_extra(values: dict[str, Any] | None, current: dict[str, Any] | None = None) -> dict[str, str]:
    """Card values -> Spoolman's ``extra`` (JSON strings), merged into the current ones.

    Spoolman replaces the whole ``extra`` on a PATCH, so fields the form did not
    send (other tools' fields such as SpoolLink's ``card_uids``) are kept from
    ``current``. None, "" or [] removes a field.
    """
    out = {str(k): v if isinstance(v, str) else json.dumps(v) for k, v in (current or {}).items()}
    for key, value in (values or {}).items():
        if value is None or value == "" or value == []:
            out.pop(str(key), None)
        else:
            out[str(key)] = json.dumps(value, ensure_ascii=False)
    return out


def compact_fields(fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Spoolman field definitions for the card form, in Spoolman's order; unknown types left out."""
    out = []
    for f in sorted((x for x in fields if isinstance(x, dict) and x.get("key")), key=lambda x: (x.get("order") or 0)):
        if f.get("field_type") not in EXTRA_TYPES:
            continue
        default = f.get("default_value")
        try:
            default = json.loads(default) if isinstance(default, str) else default
        except ValueError:
            pass
        out.append({"key": f["key"], "name": f.get("name") or f["key"], "type": f["field_type"],
                    "unit": f.get("unit") or None, "default": default,
                    "choices": list(f.get("choices") or []), "multi": bool(f.get("multi_choice"))})
    return out


def edit_spool_view(spool: dict[str, Any]) -> dict[str, Any]:
    """A Spoolman spool shaped for the card's edit form (spool part and filament part)."""
    fil = spool.get("filament") or {}
    multi = [c for c in (normalize_color(x) for x in str(fil.get("multi_color_hexes") or "").split(",")) if c]
    return {
        "id": spool.get("id"), "archived": bool(spool.get("archived")),
        "remaining_weight": _round(spool.get("remaining_weight")), "initial_weight": _round(spool.get("initial_weight")),
        "spool_weight": _round(spool.get("spool_weight")), "price": spool.get("price"),
        "location": spool.get("location") or "", "lot_nr": spool.get("lot_nr") or "", "comment": spool.get("comment") or "",
        "extra": decode_extra(spool.get("extra")),
        "filament": {
            "id": fil.get("id"), "name": fil.get("name") or "", "material": fil.get("material") or "",
            "vendor": (fil.get("vendor") or {}).get("name") or "",
            "color": normalize_color(fil.get("color_hex")) or (multi[0] if multi else None), "multi": len(multi) > 1,
            "density": fil.get("density"), "diameter": fil.get("diameter"),
            "extruder_temp": fil.get("settings_extruder_temp"), "bed_temp": fil.get("settings_bed_temp"),
            "article_number": fil.get("article_number") or "", "price": fil.get("price"), "weight": fil.get("weight"),
            "extra": decode_extra(fil.get("extra")),
        },
    }
