"""Watching a running print: layer view, printer messages, print events and the live subscription."""

from __future__ import annotations

import hashlib
import logging
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from homeassistant.util import dt as dt_util

from ..const import (
    CONF_ALMOST_DONE,
    CONF_BED_COOL,
    CONF_LAST_LAYERS,
    DEFAULT_ALMOST_DONE,
    DEFAULT_BED_COOL,
    DEFAULT_LAST_LAYERS,
    DOMAIN,
    ERROR_LOG_MAX,
    LIVE_INTERVAL,
    RUNOUT_WARN_MIN,
    UPDATE_INTERVAL,
)
from ..errors import error_text
from ..layers import (
    estimate_remaining,
    next_pause,
    parse_layers,
    slicer_left,
    timeline_at,
)
from ..machine_status import machine_state
from ..parsing import (
    ACTIVE_PRINT_STATES,
    exclude_state,
    grams_per_slot,
    parse_slots,
)
from .helpers import (
    _position,
    _takeover,
    head_index,
    remaining_seconds,
)

_LOGGER = logging.getLogger(__name__)

# 2.7.2: an exception this much older than the pause is not its reason (finishing the running
# moves and parking the head takes a while after the firmware has set it)
PAUSE_EXCEPTION_S = 120
PREVIEW_KEEP = 3

# 2.7: phases of the start sequence (machine_state.action) the planner counts separately
PREP_PHASES = {"bed_leveling": "leveling", "bed_preheating": "leveling", "bed_prescanning": "leveling",
               "flow_calibrating": "flow"}
# Start values until this printer has learned its own (Thomas' U1, 16.12.2026:
# 11:51 min to the first layer, of which 6:45 bed leveling, PETG, one head, bed warm);
# flow calibration per head is an estimate until a print with it has been measured
PREP_DEFAULTS = {"base_s": 305, "leveling_s": 405, "flow_head_s": 120}


class PrintMonitorMixin:
    """Watching a running print: layer view, printer messages, print events and the live subscription."""

    # ── Layer view ─────────────────────────────────────────────────────────
    @property
    def layer_store(self) -> Path:
        return self.thumb_dir.parent / "layers" / f"{self.config_entry.entry_id}.jsonl"

    def request_layers(self, print_state: str | None = None) -> None:
        """Download and split the print file once per print (layer view, time profile)."""
        data = self.data or self._prev
        active = self._print_state.get("active") or {}
        print_state, filename = print_state or data.print_state, active.get("file")
        if print_state not in ACTIVE_PRINT_STATES or not filename:
            return
        key = f"{filename}|{active.get('started')}"
        if self.layer_view.get("key") == key or (self._layer_task and not self._layer_task.done()):
            return
        self.layer_view = {"key": key, "status": "parsing", "file": filename}
        self._layer_task = self.hass.async_create_background_task(
            self._parse_layers(key, filename), f"{DOMAIN} layers"
        )

    async def _parse_layers(self, key: str, filename: str) -> None:
        """Download the print file and build the layer index (background task)."""
        store = self.layer_store
        # Create and clean up the temp folder in the executor (it would block the event loop)
        tmp = Path(await self.hass.async_add_executor_job(tempfile.mkdtemp, None, "u1layers"))
        try:
            src = tmp / "print.gcode"
            await self.client.download_to("gcodes", filename, src, self.hass)
            part = tmp / "layers.jsonl"
            meta = await self.hass.async_add_executor_job(parse_layers, src, part)

            def _move() -> None:
                store.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(part), str(store))

            await self.hass.async_add_executor_job(_move)
        except Exception as err:  # noqa: BLE001 - the view is an extra and must never interfere
            _LOGGER.info("Layer view for %s not possible: %s", filename, err)
            if self.layer_view.get("key") == key:
                self.layer_view = {"key": key, "status": "error", "file": filename, "error": str(err)}
            return
        finally:
            await self.hass.async_add_executor_job(shutil.rmtree, tmp, True)
        if self.layer_view.get("key") == key:
            self.layer_view = {"key": key, "status": "ready", "file": filename, "meta": meta}
            _LOGGER.debug("Layer view %s: %s layers", filename, meta["total"])

    # ── G-code preview of any file (2.1) ───────────────────────────────────
    def request_preview(self, filename: str) -> dict[str, Any]:
        """State of the preview of ``filename``: parsing | ready (meta, store) | error.

        The file is downloaded and split like the running print's (same store
        format), once per file version; the running print's own data is reused.
        The last PREVIEW_KEEP previews stay on disk.
        """
        active = self._print_state.get("active") or {}
        if active.get("file") == filename and self.layer_view.get("status") == "ready":
            return {"status": "ready", "file": filename, "meta": self.layer_view["meta"], "store": self.layer_store}
        info = next((f for f in self._all_files or self._files if f.get("path") == filename), None)
        key = f"{filename}|{(info or {}).get('modified')}"
        state = self._previews.get(key)
        if state is None:
            store = self.layer_store.parent / (
                f"{self.config_entry.entry_id}-preview-{hashlib.sha1(key.encode()).hexdigest()[:12]}.jsonl")
            state = self._previews[key] = {"status": "parsing", "file": filename, "store": store}
            self.hass.async_create_background_task(self._parse_preview(key, filename, state), f"{DOMAIN} preview")
            self._drop_old_previews()
        else:
            # least recently used first: move the key to the end (dict order, no clock –
            # time.time() can tie or step back between two quick requests)
            self._previews[key] = self._previews.pop(key)
        return state

    def _drop_old_previews(self) -> None:
        done = [k for k, v in self._previews.items() if v["status"] != "parsing"]
        for k in done[:max(0, len(self._previews) - PREVIEW_KEEP)]:
            store = self._previews.pop(k)["store"]
            self.hass.async_add_executor_job(store.unlink, True)

    async def _parse_preview(self, key: str, filename: str, state: dict[str, Any]) -> None:
        tmp = Path(await self.hass.async_add_executor_job(tempfile.mkdtemp, None, "u1preview"))
        try:
            src = tmp / "file.gcode"
            await self.client.download_to("gcodes", filename, src, self.hass)
            part = tmp / "layers.jsonl"
            meta = await self.hass.async_add_executor_job(parse_layers, src, part)

            def _move() -> None:
                state["store"].parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(part), str(state["store"]))

            await self.hass.async_add_executor_job(_move)
            state.update(status="ready", meta=meta)
        except Exception as err:  # noqa: BLE001 - a preview must never interfere
            _LOGGER.info("Preview of %s not possible: %s", filename, err)
            state.update(status="error", error=str(err))
        finally:
            await self.hass.async_add_executor_job(shutil.rmtree, tmp, True)

    def preview_colors(self, filename: str) -> dict[str, Any]:
        """File colours per logical filament; no mapping yet (that is chosen in the print dialog)."""
        info = next((f for f in self._all_files or self._files if f.get("path") == filename), None)
        fils = {str(f["index"]): f.get("color") for f in (info or {}).get("filaments") or [] if "index" in f}
        return {"file": fils, "map_table": []}

    def layer_colors(self) -> dict[str, Any]:
        """Colours per logical filament (from the file) and mapping to the heads."""
        active = self._print_state.get("active") or {}
        fils = {str(f["index"]): f.get("color") for f in active.get("filaments") or [] if "index" in f}
        data = self.data or self._prev
        return {"file": fils, "map_table": list(active.get("map_table") or data.map_table or [])}

    # ── Printer messages in plain language ─────────────────────────────────
    def _stale_exception(self, stats: dict[str, Any]) -> bool:
        """2.7.2 (#51): is print_stats.exception older than the pause, i.e. not its reason?

        The firmware sets it a moment before it pauses and clears it on resume. One that was
        there long before (a warning while printing) says nothing about a pause by hand.
        """
        now = time.monotonic()
        exc = stats.get("exception")
        key = (exc.get("id"), exc.get("index"), exc.get("code")) if isinstance(exc, dict) and exc else None
        if key != self._exc_seen[0]:
            self._exc_seen = (key, now)
        if stats.get("state") != "paused":
            self._paused_at = None
            return False
        if self._paused_at is None:
            self._paused_at = now
        return key is not None and self._paused_at - self._exc_seen[1] > PAUSE_EXCEPTION_S

    def _pause_message(self, stats: dict[str, Any], print_state: str | None) -> str | None:
        """print_stats.message; while paused without one, the text of the exception (#51)."""
        message = str(stats.get("message") or "").strip()
        if message or print_state != "paused" or self._stale_exception(stats):
            return message or None
        exc = stats.get("exception")
        if not isinstance(exc, dict) or (exc.get("id") == 522 and not exc.get("code")):
            return None  # 522/0: the firmware's "no exception"
        return str(exc.get("message") or "").strip() or None

    def _update_errors(self, errors: list[dict[str, Any]]) -> None:
        """Translate open firmware exceptions and remember them for the card."""
        keys = {e["key"] for e in errors}
        self._new_errors = [e for e in errors if e["key"] not in self._error_keys]
        for err in self._new_errors:
            _LOGGER.info("Printer reports: %s (%s, %s)", err["text"]["de"], err["key"], err["message"])
        if self._new_errors:
            # 2.3: history for the system tab (texts without hints, kept small)
            now = dt_util.utcnow().isoformat(timespec="seconds")
            # 2.7.2: once per event – exception_manager reports it, a moment later print_stats has it
            mono = time.monotonic()
            fresh = [e for e in self._new_errors
                     if mono - self._error_logged.get(e["key"], -PAUSE_EXCEPTION_S) >= PAUSE_EXCEPTION_S]
            self._error_logged.update({e["key"]: mono for e in self._new_errors})
            self.error_log = [{"time": now, "key": e["key"], "level": e["level"], "message": e["message"],
                               "known": e["known"], "text": e["text"]} for e in fresh] + self.error_log
            self.error_log = self.error_log[:ERROR_LOG_MAX]
            self._save()
        self._errors, self._error_keys = errors, keys

    def _alert_new(self, errors: list[dict[str, Any]], print_state: str | None, skip: bool) -> None:
        """Push new firmware messages during a print (a pause reports itself)."""
        new = getattr(self, "_new_errors", [])
        if not new or skip or print_state not in ACTIVE_PRINT_STATES:
            return
        active = self._print_state.get("active") or {}
        lang = self.hass.config.language
        self._notify("alert", {"name": active.get("name"), "file": active.get("file"),
                               "text": "\n".join(error_text(e, lang) for e in new)})

    # ── Events during a print ──────────────────────────────────────────────
    def _print_events(self, stats: dict[str, Any], vsd: dict[str, Any]) -> None:
        """First layer done, "almost done" and (2.4.2) "last layers", once per print."""
        active = self._print_state.get("active")
        if not active:
            self._event_key, self._last_layer = None, None
            return
        key = (active.get("file"), active.get("started"))
        if key != self._event_key:
            self._event_key, self._events_sent, self._last_layer = key, set(), None
        if stats.get("state") != "printing":
            return
        self._maybe_early_photo(active, stats, vsd)
        info = stats.get("info") if isinstance(stats.get("info"), dict) else {}
        layer = info.get("current_layer")
        if isinstance(layer, int):
            # Only report the change 1 -> 2, not joining in the middle of a print.
            if self._last_layer == 1 and layer >= 2 and "first_layer" not in self._events_sent:
                self._events_sent.add("first_layer")
                self._notify("first_layer", {"name": active.get("name"), "file": active.get("file")})
            self._last_layers_event(active, info, layer)
            self._last_layer = layer
        left = self._remaining(stats, vsd)
        minutes = float(self.options.get(CONF_ALMOST_DONE, DEFAULT_ALMOST_DONE) or 0)
        if left is not None and minutes > 0 and left <= minutes * 60 and "almost_done" not in self._events_sent:
            self._events_sent.add("almost_done")
            self._notify("almost_done", {"name": active.get("name"), "file": active.get("file"),
                                         "left_min": max(1, round(left / 60))})

    def _last_layers_event(self, active: dict[str, Any], info: dict[str, Any], layer: int) -> None:
        """2.4.2 (#20): the print entered its last N layers (option ``last_layers``, 0 = off).

        Fires on the step into the window (``current_layer > total − N``), once per print, so
        joining in the middle of the last layers (Home Assistant restarted) does not report it
        late. Total from Klipper (``total_layer``, set by the slicer), else from the file list
        (``layer_count`` of the metadata); without a total nothing happens.
        """
        n = int(self.options.get(CONF_LAST_LAYERS, DEFAULT_LAST_LAYERS) or 0)
        if n <= 0 or "last_layers" in self._events_sent or self._last_layer is None:
            return
        total = info.get("total_layer")
        if not isinstance(total, int) or total <= 0:
            meta = next((f for f in self._files if f.get("path") == active.get("file")), None) or {}
            total = meta.get("layers")
        if not isinstance(total, int) or total <= 0:
            return
        start = total - n  # last layer before the window
        if self._last_layer <= start < layer:
            self._events_sent.add("last_layers")
            self._notify("last_layers", {"name": active.get("name"), "file": active.get("file"),
                                         "layer": layer, "total": total})

    def _remaining(self, stats: dict[str, Any], vsd: dict[str, Any]) -> float | None:
        """Remaining time: slicer marks / time profile calibrated from the first layer on, else duration x rest/progress."""
        active = self._print_state.get("active") or {}
        meta = self._profile(active)
        pos = _position(vsd, meta)
        duration = stats.get("print_duration")
        self._track_prep(active)
        self._mark_begin(active, meta, pos, duration)
        factor, prep = self._speed_prior()
        left = estimate_remaining(meta, pos, duration, active.get("estimated_time"),
                                  begin_duration=active.get("begin_s"), factor=factor, prep_s=prep)
        if left is None:
            left = remaining_seconds(stats.get("print_duration"), vsd.get("progress"))
        return left

    def _next_pause(self, vsd: dict[str, Any], remaining: float) -> dict[str, Any] | None:
        """2.6 (#34): next planned pause of the running print (from the parsed file, no polling)."""
        active = self._print_state.get("active") or {}
        meta = self._profile(active)
        nxt = next_pause(meta, _position(vsd, meta), remaining)
        if nxt is not None:
            nxt["at"] = time.time() + nxt["in_s"]
        return nxt

    def _mark_begin(self, active: dict[str, Any], meta: dict[str, Any] | None, pos: int | None,
                    duration: Any) -> None:
        """Remember the print duration when the first layer starts (end of the start sequence).

        Stored in the active print (survives restarts) together with the slicer
        time from there; at the end both give the start duration and the speed
        factor of this printer (``_speed_prior``).
        """
        if not active or "begin_s" in active or not meta or meta.get("begin") is None:
            return
        if pos is None or not isinstance(duration, (int, float)) or pos < meta["begin"]:
            return
        # Joined late (HA restart, layer view parsed late): no clean reference point
        late = slicer_left(meta, pos)
        at_begin = slicer_left(meta, meta["begin"])
        if late is not None and at_begin is not None:
            behind = at_begin - late
        else:
            a, b = timeline_at(meta, pos), timeline_at(meta, meta["begin"])
            behind = (a["t"] - b["t"]) if a and b else 0.0
        if behind > 120:
            active["begin_s"] = None
            return
        active["begin_s"] = round(float(duration), 1)
        if at_begin is not None:
            active["slicer_print_s"] = round(at_begin)
        self._save()

    def _track_prep(self, active: dict[str, Any]) -> None:
        """2.7: seconds of the start sequence in bed leveling and flow calibration (per head).

        From machine_state.action of the normal poll, until the first layer (``begin_s``).
        The time between two polls (at most 5 min, longer is a gap) counts for the phase
        of the earlier one. Stored in
        the active print; at the end it goes into the history (``start_model``).
        """
        tick = getattr(self, "_prep_tick", None)
        if not active or "begin_s" in active:
            self._prep_tick = None
            return
        ms = machine_state(self._poll_status or {}) or {}
        now = time.monotonic()
        self._prep_tick = (now, PREP_PHASES.get(ms.get("action") or ""), ms.get("head"))
        if tick is None or not tick[1]:
            return
        phases = active.setdefault("prep_phases", {})
        phases[tick[1]] = round(phases.get(tick[1], 0.0) + min(now - tick[0], 300.0), 1)
        if tick[1] == "flow" and isinstance(tick[2], int):
            heads = phases.setdefault("flow_heads", [])
            if tick[2] not in heads:
                heads.append(tick[2])

    def start_model(self) -> dict[str, Any]:
        """2.7: what a print start costs before the first layer, for planning by end time.

        Learned from the last finished prints (median): the rest of the start sequence
        (``base_s``), bed leveling (``leveling_s``) and flow calibration per head
        (``flow_head_s``), plus the speed factor actual / slicer. Defaults until learned.
        """
        rows = [h for h in self._history()[:12]
                if h.get("result") == "complete" and isinstance(h.get("prep_s"), (int, float))]
        med = (lambda v: sorted(v)[len(v) // 2] if v else None)
        lev, flow, base = [], [], []
        for h in rows:
            ph = h.get("prep_phases") if isinstance(h.get("prep_phases"), dict) else None
            if ph is None:
                opts = h.get("options") or {}
                if not opts.get("bed_leveling") and not opts.get("flow_calibration"):
                    base.append(h["prep_s"])
                continue
            if ph.get("leveling", 0) > 30:
                lev.append(ph["leveling"])
            if ph.get("flow", 0) > 10 and ph.get("flow_heads"):
                flow.append(ph["flow"] / len(ph["flow_heads"]))
            base.append(max(0.0, h["prep_s"] - ph.get("leveling", 0) - ph.get("flow", 0)))
        factor, _ = self._speed_prior()
        values = {"base_s": med(base), "leveling_s": med(lev), "flow_head_s": med(flow)}
        return {
            **{k: round(v if v is not None else PREP_DEFAULTS[k]) for k, v in values.items()},
            "factor": factor or 1.0,
            # which values come from this printer (False = start value)
            "learned": {k: v is not None for k, v in values.items()},
        }

    def _speed_prior(self) -> tuple[float | None, float | None]:
        """Median speed factor and start duration of the last finished prints with slicer marks."""
        rows = [h for h in self._history()[:12] if h.get("result") == "complete"]
        factors = sorted(h["speed_factor"] for h in rows if isinstance(h.get("speed_factor"), (int, float)))
        preps = sorted(h["prep_s"] for h in rows if isinstance(h.get("prep_s"), (int, float)))
        med = (lambda v: v[len(v) // 2] if v else None)
        return med(factors), med(preps)

    def _file_progress(self, vsd: dict[str, Any], fallback: Any = None) -> Any:
        """2.3: progress within the G-code only, like Mainsail/Fluidd ("file relative").

        Klipper's ``virtual_sdcard.progress`` is position / file size, so the
        slicer's header with its thumbnails counts as printed right at the start
        (a print began at ~1 %) and the config block at the end makes the last
        percent jump. Moonraker's metadata give where the G-code starts and ends.
        """
        progress = vsd.get("progress", fallback)
        span = (self._print_state.get("active") or {}).get("gcode_bytes")
        pos = vsd.get("file_position")
        if not span or not isinstance(pos, (int, float)) or isinstance(pos, bool):
            return progress
        start, end = span
        return max(0.0, min(1.0, (pos - start) / (end - start)))

    def _profile(self, active: dict[str, Any]) -> dict[str, Any] | None:
        view = self.layer_view
        if view.get("status") == "ready" and active.get("file") and view.get("file") == active.get("file"):
            return view.get("meta")
        return None

    def _check_runout(self, vsd: dict[str, Any], remaining: float | None, ptc: dict[str, Any]) -> dict[int, dict[str, Any]]:
        """Will a spool run out during the print? Time from the profile and Spoolman remainder.

        With auto-replenish (print_task_config.auto_replenish_filament) the
        firmware continues from a head with the same material; if there is
        one, it is named in the message.
        """
        active = self._print_state.get("active") or {}
        meta = self._profile(active)
        if not self.spools.enabled or meta is None:
            return {}
        at = timeline_at(meta, _position(vsd, meta))
        if at is None or not at["t_total"]:
            return {}
        rows = meta["timeline"]
        table = list(active.get("map_table") or ptc.get("extruder_map_table") or [0, 1, 2, 3])
        gpmm: dict[int, float] = {}
        for fil in active.get("filaments") or []:
            idx = fil.get("index")
            if isinstance(idx, int) and 0 <= idx < 8 and at["e_total"][idx] > 0 and fil.get("weight"):
                gpmm[idx] = fil["weight"] / at["e_total"][idx]
        heads: dict[int, list[int]] = {}
        for logical in gpmm:
            head = table[logical] if logical < len(table) else logical
            if isinstance(head, int) and 0 <= head < 4:
                heads.setdefault(head, []).append(logical)
        left = at["t_total"] - at["t"]
        factor = (remaining / left) if remaining and left > 0 else 1.0
        slots = parse_slots(ptc)
        out: dict[int, dict[str, Any]] = {}
        # 2.2.2: a spool Moonraker books during the print (SpoolLink, or its active spool)
        # already lacks what was used so far in Spoolman; add it back to get the
        # remainder at the start of the print. Booked at the end: as it is.
        seen = active.get("moonraker_spools") if "moonraker_spools" in active else None
        for head, logicals in heads.items():
            info = self.spools.slot_info(head) or {}
            rest = info.get("remaining_weight")
            if not isinstance(rest, (int, float)):
                continue
            live = self.spools.moonraker_books(info.get("id"), seen)
            used = sum(at["e"][t] * gpmm[t] for t in logicals)
            start = rest + used if live else rest
            total = sum(at["e_total"][t] * gpmm[t] for t in logicals)
            if total <= start:
                continue
            t_run = next((row[1] for row in rows if sum(row[2 + t] * gpmm[t] for t in logicals) >= start), None)
            # still printing past the computed point: the Spoolman weight is off, no forecast
            if t_run is None or t_run <= at["t"]:
                continue
            minutes = max(1.0, (t_run - at["t"]) * factor / 60)
            out[head] = {"minutes": round(minutes), "takeover": _takeover(slots, head, ptc)}
            key = f"runout{head}"
            if minutes <= RUNOUT_WARN_MIN and key not in self._events_sent:
                self._events_sent.add(key)
                self._notify("spool_runout", {
                    "name": active.get("name"), "file": active.get("file"),
                    "runout": {"head": head + 1, "minutes": max(1, round(minutes)),
                               "takeover": (out[head]["takeover"] + 1) if out[head]["takeover"] is not None else None},
                })
        return out

    def _check_bed_cool(self, bed: Any, print_state: str | None) -> None:
        """After "complete": notify as soon as the bed is cool enough to remove the part."""
        if self._cool_watch is None:
            return
        if print_state in ACTIVE_PRINT_STATES or time.time() - self._cool_watch > 3 * 3600:
            self._cool_watch = None
            return
        limit = float(self.options.get(CONF_BED_COOL, DEFAULT_BED_COOL) or DEFAULT_BED_COOL)
        if isinstance(bed, (int, float)) and bed <= limit:
            self._cool_watch = None
            last = self._print_state.get("last") or {}
            self._notify("bed_cool", {"name": last.get("name"), "file": last.get("file"),
                                      "bed": round(bed)})

    def _check_chamber_ready(self, chamber: dict[str, Any] | None, cover: dict[str, Any] | None,
                             cavity: Any) -> None:
        """Notify once when the chamber has reached its target (e.g. preheating for ABS).

        Chamber heater (Panda Breath / DragonBreath): its own sensor against its target.
        Top cover in preheat or hot mode: the chamber sensor against the mode's target.
        A new target arms the message again; no target disarms it. A chamber that is
        already warm at the first look after a restart is not reported.
        """
        source: tuple[str, float, float] | None = None   # device, temperature, target
        if chamber and chamber.get("target") and isinstance(chamber.get("temperature"), (int, float)):
            source = (chamber.get("label") or "Chamber heater", chamber["temperature"], chamber["target"])
        elif (cover and cover.get("present") and cover.get("mode") in ("preheat", "hot")
              and cover.get("desired_temp") and isinstance(cavity, (int, float))):
            source = ("Top Cover", cavity, cover["desired_temp"])
        first_look = not self._chamber_primed
        self._chamber_primed = True
        if source is None:
            self._chamber_notified = None
            return
        device, temp, target = source
        if temp < target - 1 or self._chamber_notified == (device, target):
            return
        self._chamber_notified = (device, target)
        if not first_look:
            self._notify("chamber_ready", {"chamber": {"device": device, "temp": round(temp), "target": round(target)},
                                           "no_image": True})

    def _check_spools(self, active: dict[str, Any], table: list[int]) -> None:
        """At print start: is the spool per head (Spoolman remainder) enough for the file?"""
        if not self.spools.enabled:
            return
        need = grams_per_slot({**active, "result": "complete",
                               "map_table": active.get("map_table") or table})
        short = []
        for slot, grams in sorted(need.items()):
            info = self.spools.slot_info(slot)
            rest = (info or {}).get("remaining_weight")
            if isinstance(rest, (int, float)) and rest < grams:
                short.append({"head": slot + 1, "need": round(grams), "rest": round(rest),
                              "name": (info or {}).get("name")})
        active["spool_short"] = short
        if short:
            self._notify("spool_low", {"name": active.get("name"), "file": active.get("file"), "short": short})

    # ── Live subscription ──────────────────────────────────────────────────
    def start_live(self) -> None:
        self.live.start(self.hass)

    def _on_live_state(self, connected: bool) -> None:
        self.update_interval = LIVE_INTERVAL if connected else UPDATE_INTERVAL
        _LOGGER.debug("Live subscription %s", "steht" if connected else "getrennt")
        if self.data is not None:
            self.async_update_listeners()

    def _on_live(self, diff: dict[str, Any]) -> None:
        """Change from the printer: important things now, the rest at the next poll."""
        ps = diff.get("print_stats") or {}
        refresh = "state" in ps or "filename" in ps or "exception_manager" in diff
        if self.data is None or self._starting:
            return
        if "state" in ps and ps["state"] != self.data.print_state:
            # Visible right away (card, voice commands); the poll follows debounced.
            self.data.print_state = ps["state"]
            self.async_update_listeners()
        head = diff.get("toolhead", {}).get("extruder") if isinstance(diff.get("toolhead"), dict) else None
        if head is not None and head_index(head) != self.data.active_head:
            self.data.active_head = head_index(head)
            if not refresh:
                self.async_update_listeners()
        status = self.live.status
        if "print_stats" in diff or "virtual_sdcard" in diff:
            # Keep current for voice answers etc. (without redrawing)
            ps_all = status.get("print_stats") or {}
            info = ps_all.get("info") if isinstance(ps_all.get("info"), dict) else {}
            self.data.progress = self._file_progress(status.get("virtual_sdcard") or {}, self.data.progress)
            self.data.print_duration = ps_all.get("print_duration", self.data.print_duration)
            self.data.layer = info.get("current_layer", self.data.layer)
            self._print_events(status.get("print_stats") or {}, status.get("virtual_sdcard") or {})
        if refresh:
            self.hass.async_create_task(self.async_request_refresh(), f"{DOMAIN} live refresh")
        elif diff:
            # temperatures, fans, LEDs, position …: to the card within a second
            self.machine_soon()

    def current_print_state(self) -> str | None:
        """Print state, as fresh as possible (live subscription before the last poll)."""
        if self.live.connected:
            state = (self.live.status.get("print_stats") or {}).get("state")
            if state:
                return state
        return (self.data or self._prev).print_state

    def live_position(self) -> dict[str, Any] | None:
        """File position, layer and head from the live subscription (None = not connected)."""
        if not self.live.connected:
            return None
        st = self.live.status
        info = (st.get("print_stats") or {}).get("info") or {}
        return {
            "position": (st.get("virtual_sdcard") or {}).get("file_position"),
            "layer": info.get("current_layer") if isinstance(info, dict) else None,
            "active_head": head_index((st.get("toolhead") or {}).get("extruder")),
            "exclude": exclude_state(st.get("exclude_object")),
        }
