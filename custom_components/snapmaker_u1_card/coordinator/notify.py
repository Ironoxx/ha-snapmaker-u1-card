"""Print end, notifications with actions and the result photo."""

from __future__ import annotations

import asyncio
import logging
import secrets
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import voluptuous as vol
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .. import chat_push, naming
from ..api import (
    MoonrakerError,
)
from ..browser_push import absolute_signed, html5_call, is_browser
from ..const import (
    CONF_AUTO_OFF,
    CONF_NOTIFY,
    CONF_NOTIFY2,
    CONF_NOTIFY2_EVENTS,
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_URL,
    CONF_PUSH_INFO,
    DEFAULT_NOTIFY2_EVENTS,
    DEFAULT_NOTIFY_EVENTS,
    DEFAULT_PUSH_INFO,
    DOMAIN,
    EVENT_PRINT_FINISHED,
    HISTORY_SIZE,
    NOTIFY2_CHANNEL,
    PUSH_IMAGE_URL,
    THUMB_URL,
    maint_guide_url,
)
from ..errors import error_text
from ..i18n import lang_code, tr
from ..images import signed
from ..jobs import (
    is_pause_copy,
    original_file,
)
from ..parsing import (
    ACTIVE_PRINT_STATES,
    currency_symbol,
    summarize_print,
)
from ..push_image import KEEP as PUSH_IMAGES_KEEP
from ..push_image import overlay_lines, render_overlay
from .helpers import (
    AUTO_OFF_RESULTS,
    EARLY_PHOTO_DELAY_S,
    NOTIFY_ICON,
    PHOTO_BED_DROP_MM,
    PHOTO_MARGIN_MM,
    PHOTO_NOTIFY_WAIT_S,
    PHOTO_WAIT_S,
    RESULT_EVENTS,
    RESULT_TEXT,
    _position,
    _prune_dir,
    _write,
    event_title,
    notify_message,
    pause_reason,
    short_name,
)

_LOGGER = logging.getLogger(__name__)

# 2.7: a pause reason that arrives this late still goes into the notification
PAUSE_REASON_LATE_S = 90


class NotifyMixin:
    """Print end, notifications with actions and the result photo."""

    # ── Print end and notification ──────────────────────────────────────────
    def _finished(self, record: dict[str, Any]) -> None:
        """A print ended: book it, notify, deduct spools and arm auto-off."""
        self._live_end()
        if is_pause_copy(record.get("file")):
            copy = record["file"]
            record = {**record, "file": record.get("source") or original_file(copy)}
            self.hass.async_create_task(self._delete_copy(copy), f"{DOMAIN} delete pause copy")
        if record.get("result") == "error" and self._errors:
            record = {**record, "error": error_text(self._errors[0], self.hass.config.language)}
        summary = summarize_print(record, self.filament_prices, self.spool_prices())
        # Learn for the next remaining-time estimate: start duration and
        # actual / slicer time of the print itself (from the first layer on)
        begin, slicer_s = record.get("begin_s"), record.get("slicer_print_s")
        total = record.get("print_duration")
        if (record.get("result") == "complete" and isinstance(begin, (int, float))
                and isinstance(slicer_s, (int, float)) and slicer_s > 0
                and isinstance(total, (int, float)) and total > begin):
            factor = (total - begin) / slicer_s
            if 0.3 < factor < 3:
                summary["speed_factor"] = round(factor, 3)
                summary["prep_s"] = round(begin)
                # 2.7: of which bed leveling / flow calibration (start_model)
                if isinstance(record.get("prep_phases"), dict):
                    summary["prep_phases"] = record["prep_phases"]
        self.note_print_ended_for_jobs()  # 2.4.0b4: scheduled jobs now find a used bed
        booked = self.spools.book(record)
        if booked:
            summary["spools"] = booked
            self.spools.force()  # book at the next poll
        history = [summary, *self._history()][:HISTORY_SIZE]
        self._print_state = {**self._print_state, "last": summary, "history": history}
        self._force_timelapses = True
        self.hass.bus.async_fire(
            EVENT_PRINT_FINISHED,
            {
                "config_entry_id": self.config_entry.entry_id,
                "file": summary.get("file"),
                "name": summary.get("name"),
                "result": summary.get("result"),
                "duration_s": summary.get("duration"),
                "tool_changes": summary.get("switches"),
                "energy_kwh": summary.get("energy"),
                "energy_cost": summary.get("energy_cost"),
                "filament_g": summary.get("filament_g"),
                "filament_cost": summary.get("filament_cost"),
                "total_cost": summary.get("total_cost"),
            },
        )
        if summary.get("result") == "complete":
            self._cool_watch = time.time()
        photo = self._result_photo_url(summary)
        if photo:
            summary["photo"] = photo
        if summary.get("result") in RESULT_TEXT:
            task = self._photo_task
            if photo and task is not None and not task.done():
                # Attach the result photo, not a live image: by the time the print
                # counts as finished the bed is already lowered.
                self.hass.async_create_background_task(
                    self._notify_after_photo(summary["result"], summary, task), f"{DOMAIN} notify with photo")
            else:
                self._notify(summary["result"], summary)
        self._force_stats = True
        if self.queue.jobs and summary.get("result") in ("complete", "cancelled", "error"):
            nxt = self.queue.jobs[0]
            # 2.4.0b4: a scheduled job asks itself (with the start button), no second message
            if not (nxt.get("start_at") or nxt.get("after_prev")):
                self._notify("queue", {"name": nxt.get("name") or nxt.get("file"), "queue": len(self.queue.jobs)})
        if (
            self.options.get(CONF_AUTO_OFF)
            and self.power_switch
            and summary.get("result") in AUTO_OFF_RESULTS
        ):
            self._disarm_auto_off()  # 2.6: fresh cooling reference and wait log
            self.auto_off_armed = time.time()
            _LOGGER.info("Auto-off armed after %s", summary.get("file"))

    async def _notify_after_photo(self, event: str, info: dict[str, Any], task: Any) -> None:
        """Send the notification once the result photo is stored (at most PHOTO_NOTIFY_WAIT_S)."""
        try:
            await asyncio.wait_for(asyncio.shield(task), PHOTO_NOTIFY_WAIT_S)
        except (TimeoutError, asyncio.CancelledError, Exception) as err:  # noqa: BLE001 - notify anyway
            _LOGGER.debug("Result photo not ready for the notification: %s", err)
        self._notify(event, info)

    def _notify_transition(self, state: str | None, filename: str | None, message: str | None = None) -> bool:
        """Report a pause (e.g. filament runout). End/error go through _finished.

        2.7: with the reason the firmware gives (print_stats.message, e.g. "detected
        dirty bed" after the bed check at the start) – before, the push only said
        "paused".
        """
        prev, self._last_state = self._last_state, state
        msg = str(message or "").strip() or None
        if state == "printing":
            # a message that was there while printing is no reason for a later pause
            self._msg_running, self.pause_msg = msg, None
        elif state == "paused":
            # new with the pause (it may come one poll later); after a restart of HA
            # during a pause (prev None) the message counts too
            if msg and msg != self._msg_running and (self.pause_msg is None or prev is None):
                self.pause_msg = msg
                sent, self._pause_sent = self._pause_sent, None
                if prev == "paused" and sent and time.monotonic() - sent[0] < PAUSE_REASON_LATE_S:
                    # reason came after the notification: replace it silently
                    self._notify("paused", {**sent[1], "reason": msg, "update": True})
        else:
            self.pause_msg = self._msg_running = None
        if state == "paused" and prev == "printing":
            active = self._print_state.get("active") or {}
            info: dict[str, Any] = {"file": filename, "name": active.get("name")}
            if self.pause_msg:
                info["reason"] = self.pause_msg
            self._pause_sent = None if self.pause_msg else (time.monotonic(), info)
            self._notify("paused", info)
            return True
        return False

    def _notify_targets(self, event: str) -> list[tuple[str, str | None]]:
        """(service, Android channel) for ``event`` over both groups, each target once.

        Group 1 as before (job queue, the cancel question, – 2.5.2 – the warning
        before the idle shutdown and – 2.6 – the smoke alarm always); group 2 (2.3,
        #15) with its own events and its own Android channel, so it can ring with
        another sound even on the same phone. The cancel question goes to group 2
        when it gets "paused" (that is where the Cancel button was).
        """
        groups = [
            (self.options.get(CONF_NOTIFY) or [], self.options.get(CONF_NOTIFY_EVENTS, DEFAULT_NOTIFY_EVENTS),
             ("queue", "cancel_confirm", "idle_off", "smoke"), None),
            (self.options.get(CONF_NOTIFY2) or [], self.options.get(CONF_NOTIFY2_EVENTS, DEFAULT_NOTIFY2_EVENTS),
             (), NOTIFY2_CHANNEL),
        ]
        out: list[tuple[str, str | None]] = []
        done: set[str] = set()
        for targets, events, always, channel in groups:
            wanted = event in events or event in always or (event == "cancel_confirm" and "paused" in events)
            if not wanted:
                continue
            for target in targets:
                service = str(target).removeprefix("notify.")
                if service not in done:
                    done.add(service)
                    out.append((service, channel))
        return out

    def add_event_listener(self, listener: Any) -> Any:
        """2.4: the event entity listens to every print event; returns the remove callback."""
        listeners = self.__dict__.setdefault("_event_listeners", [])
        listeners.append(listener)
        return lambda: listeners.remove(listener) if listener in listeners else None

    def _notify(self, event: str, info: dict[str, Any]) -> None:
        """Send a notification for ``event`` to the groups that have it enabled."""
        lang = self.hass.config.language
        # 2.4.2: with several printers the title says which one (its device name)
        who = naming.device_name(self.hass, self.config_entry) if naming.several_printers(self.hass) else "Snapmaker U1"
        title = f"{who}: {event_title(event, lang)}"
        message = notify_message(info, lang, currency_symbol(self.hass.config.currency))
        # 2.4: event entity for own automations, whether or not notifications are set up
        attrs = {k: info[k] for k in ("name", "file", "result", "reason") if info.get(k) is not None}
        reason = pause_reason(info.get("reason"), lang) if event == "paused" else None
        if reason:
            # 2.7: why it paused – in the title, the name stays in the text
            attrs["reason_text"] = reason
            result = event_title(event, lang)
            title = f"{who}: {result} – {reason}" if naming.several_printers(self.hass) else f"{result}: {reason}"
        attrs["message"] = message
        if event in RESULT_EVENTS and (info.get("name") or info.get("file")):
            # 2.7 (#41, dshokouhi): with an image Android shows only two lines of text.
            # The name moves into the title (shortened), the text keeps the figures.
            # The event entity keeps the full message (automations may read it).
            result = event_title(event, lang)
            name = short_name(str(info.get("name") or info.get("file")))
            title = f"{who}: {result} – {name}" if naming.several_printers(self.hass) else f"{result}: {name}"
            message = notify_message({**info, "name_in_title": True}, lang, currency_symbol(self.hass.config.currency))
        update = bool(info.get("update"))  # 2.7: same event again, only the text is better
        if not update:
            for listener in list(self.__dict__.get("_event_listeners", [])):
                listener(event, attrs)
        targets = self._notify_targets(event)
        if not targets:
            return
        data: dict[str, Any] = {"tag": f"{DOMAIN}_{self.config_entry.entry_id}", "group": DOMAIN}
        camera = None if info.get("no_image") else self.camera_entity()
        info_camera = None
        if info.get("photo"):
            # Result photo (stored by the integration, served by HA)
            data["image"] = signed(self.hass, str(info["photo"]))  # 2.7: signed link
        elif camera:
            # The companion app loads the image with its own authentication.
            data["image"] = f"/api/camera_proxy/{camera}"
            info_camera = camera
        data.update(self._click_data())
        actions = self._actions(event, lang, info)
        if actions:
            data["actions"] = actions
        if event in ("error", "paused") and self._errors:
            err = self._errors[0]
            text = error_text(err, lang)
            if reason and err["text"][lang_code(lang)] == reason:
                text = err["hint"].get(lang_code(lang), "")  # 2.7.2: the title already says it
            message = f"{text}\n{message}" if text else message
        # 2.5.2: every event notification is delivered at once. Without priority high /
        # ttl 0, Android (FCM) holds normal messages back in Doze until the phone is
        # picked up or HA is opened. 2.7.1: the live progress (progress.py) does the same.
        data["priority"] = "high"
        data["ttl"] = 0
        # 2.7 (#41, dshokouhi): printer symbol in the Android status bar instead of the
        # HA logo – the same as the progress notification
        data["notification_icon"] = NOTIFY_ICON
        if update:
            data["alert_once"] = True  # replaces the one on the phone without a second sound
        if event in ("error", "paused", "alert", "spool_low", "spool_runout", "cancel_confirm",
                     "queue", "idle_off", "smoke"):
            # iOS: breaks through focus modes – only for what needs someone soon
            data["push"] = {"interruption-level": "time-sensitive"}
        calls = [(service, {"title": title, "message": message,
                            "data": {**data, "channel": channel} if channel else data})
                 for service, channel in targets]
        self._send_notify(calls, info_camera)

    # ── 2.7: camera image with the print's figures (option notify_image_info) ──
    def _send_notify(self, calls: list[tuple[str, dict[str, Any]]], camera: str | None,
                     figures: dict[str, Any] | None = None) -> None:
        """Send notify calls; with the option on and a camera image, the image with info first.

        ``figures`` overrides the print figures (the progress notification passes
        the values of the running poll); otherwise those of the last poll.
        2.7: browsers (HTML5 notify entities) get their own call, see browser_push.
        """
        browsers = [(s, p) for s, p in calls if is_browser(self.hass, s)]
        if browsers:
            calls = [c for c in calls if c not in browsers]
            self.hass.async_create_task(self._send_browsers(browsers, camera, figures),
                                        f"{DOMAIN} browser notification")
        # 2.7.1 (#47): Discord, Telegram and other notify entities
        chats = [(s, p) for s, p in calls if chat_push.is_chat(self.hass, s)]
        if chats:
            calls = [c for c in calls if c not in chats]
            self.hass.async_create_task(self._send_chats(chats, camera, figures), f"{DOMAIN} chat notification")
        if not calls:
            return
        if camera and self.options.get(CONF_PUSH_INFO, DEFAULT_PUSH_INFO):
            self.hass.async_create_task(self._send_with_info(calls, camera, figures),
                                        f"{DOMAIN} notify with image info")
            return
        for service, payload in calls:
            self.hass.async_create_task(
                self.hass.services.async_call("notify", service, payload, blocking=False),
                f"{DOMAIN} notify {service}",
            )

    async def _send_with_info(self, calls: list[tuple[str, dict[str, Any]]], camera: str,
                              figures: dict[str, Any] | None) -> None:
        url = await self._info_image(camera, figures)
        for service, payload in calls:
            if url:
                payload = {**payload, "data": {**payload["data"], "image": url}}
            try:
                await self.hass.services.async_call("notify", service, payload, blocking=False)
            except HomeAssistantError as err:
                _LOGGER.warning("Notification to %s failed: %s", service, err)

    async def _send_browsers(self, calls: list[tuple[str, dict[str, Any]]], camera: str | None,
                             figures: dict[str, Any] | None) -> None:
        """2.7: html5.send_message per browser; the picture as an absolute, signed link.

        The camera image is taken once now (with the figures if notify_image_info is
        on) – a browser cannot load /api/camera_proxy without a login. The result
        photo of "print finished" is sent as it is (signed).
        """
        snapshot: str | None = None
        taken = False
        for service, payload in calls:
            img = (payload.get("data") or {}).get("image")
            path = None
            if img and not str(img).startswith("/api/camera_proxy/"):
                path = str(img)  # result photo or thumbnail of the integration
            elif img and camera:
                if not taken:
                    snapshot = await self._info_image(camera, figures, plain=True,
                                                      overlay=bool(self.options.get(CONF_PUSH_INFO, DEFAULT_PUSH_INFO)))
                    taken = True
                path = snapshot
            call = html5_call(f"notify.{service}", payload, absolute_signed(self.hass, path))
            try:
                await self.hass.services.async_call("html5", "send_message", call, blocking=False)
            except (HomeAssistantError, ValueError, vol.Invalid) as err:
                _LOGGER.warning("Browser notification to notify.%s failed: %s", service, err)

    async def _send_chats(self, calls: list[tuple[str, dict[str, Any]]], camera: str | None,
                          figures: dict[str, Any] | None) -> None:
        """2.7.1 (#47): title and text to notify entities; Discord and Telegram with the picture."""
        picture: bytes | None = None
        if any(chat_push.wants_picture(self.hass, service) for service, _ in calls):
            img = str((calls[0][1].get("data") or {}).get("image") or "").split("?")[0]
            try:
                if "/results/" in img:  # result photo, stored by the integration
                    file = self._own_dir / "results" / Path(img).name
                    picture = await self.hass.async_add_executor_job(file.read_bytes)
                elif img and camera:
                    url = await self._info_image(camera, figures, plain=True,
                                                 overlay=bool(self.options.get(CONF_PUSH_INFO, DEFAULT_PUSH_INFO)))
                    picture = self.__dict__.get("push_images", {}).get(Path(url).stem) if url else None
            except OSError as err:
                _LOGGER.debug("No picture for the chat notification: %s", err)
        await chat_push.send(self.hass, calls, picture)

    @callback
    def _on_html5_callback(self, target: str, event_type: str, payload: dict[str, Any]) -> None:
        """2.7: a button in a browser notification (HTML5 integration's callback)."""
        if event_type != "clicked" or not (payload or {}).get("action"):
            return
        self.hass.async_create_task(
            self._on_notify_action(SimpleNamespace(data={"action": payload["action"]})),
            f"{DOMAIN} browser action")

    def _push_figures(self) -> dict[str, Any]:
        d = self.data
        if d is None:
            return {}
        return {"progress": d.progress, "layer": d.layer, "total_layers": d.total_layers,
                "remaining": d.remaining, "eta": d.eta, "active_head": d.active_head,
                "next_pause": d.next_pause, "state": d.print_state}

    async def _info_image(self, camera: str, figures: dict[str, Any] | None, *,
                          overlay: bool = True, plain: bool = False) -> str | None:
        """Camera image with the figures as a URL of PushImageView; None = keep the plain one.

        2.7: ``plain`` – also without figures (or with ``overlay`` off) keep a snapshot:
        browsers cannot load the camera proxy themselves.
        """
        lines = overlay_lines(self._poll_status or {}, figures if figures is not None else self._push_figures(),
                              self.hass.config.language) \
            if overlay else []
        if not lines and not plain:
            return None
        from homeassistant.components.camera import async_get_image

        try:
            image = await async_get_image(self.hass, camera, timeout=10)
            jpeg = await self.hass.async_add_executor_job(render_overlay, image.content, lines) \
                if lines else image.content
        except (HomeAssistantError, OSError, ValueError, TimeoutError) as err:
            _LOGGER.debug("Image with info not possible, plain camera image: %s", err)
            return None
        kind = "p" if figures is not None else "e"  # progress or event, see push_image.KEEP
        token = kind + secrets.token_hex(8)
        images: dict[str, bytes] = self.__dict__.setdefault("push_images", {})
        images[token] = jpeg
        for old in [t for t in images if t[0] == kind][:-PUSH_IMAGES_KEEP[kind]]:
            del images[old]
        return f"{PUSH_IMAGE_URL}/{self.config_entry.entry_id}/{token}.jpg"

    def _click_data(self) -> dict[str, str]:
        """Tap on a notification opens this dashboard path or URL (Android clickAction, iOS url)."""
        url = str(self.options.get(CONF_NOTIFY_URL) or "").strip()
        return {"clickAction": url, "url": url} if url else {}

    # ── Notification actions (companion app) ───────────────────────────────
    def _action_id(self, name: str) -> str:
        return f"SU1_{name}_{self.config_entry.entry_id}"

    def _actions(self, event: str, lang: str, info: dict[str, Any] | None = None) -> list[dict[str, str]]:
        """Companion app action buttons for an event."""
        def t(de: str, en: str) -> str:
            return tr(lang, de, en)

        if event == "queue" and (info or {}).get("job_id"):
            # 2.4: scheduled job waiting for "bed is clear"
            return [{"action": self._action_id(f"QSTART:{info['job_id']}"), "title": t("Bett frei – starten", "Bed clear – start")}]
        if event in ("first_layer", "almost_done", "last_layers", "alert", "spool_low", "spool_runout"):
            return [{"action": self._action_id("PAUSE"), "title": t("Pausieren", "Pause")},
                    {"action": self._action_id("LIGHT"), "title": t("Licht", "Light")}]
        if event == "paused":
            return [{"action": self._action_id("RESUME"), "title": t("Fortsetzen", "Resume")},
                    {"action": self._action_id("CANCEL"), "title": t("Abbrechen …", "Cancel …")}]
        if event == "maintenance":
            # 2.5.0b2: opens Snapmaker's maintenance guide (companion app "URI" action)
            return [{"action": "URI", "title": t("Anleitung", "Guide"),
                     "uri": maint_guide_url(self.hass.config.language)}]
        if event == "idle_off":
            # 2.5.2: postpone the idle shutdown
            return [{"action": self._action_id("KEEPON"), "title": t("Anlassen", "Keep on")}]
        if event == "cancel_confirm":
            return [{"action": self._action_id("CANCEL_CONFIRM"), "title": t("Ja, abbrechen", "Yes, cancel"),
                     "destructive": "true"}]
        return []

    async def _on_notify_action(self, event: Any) -> None:
        """Handle a tapped notification button (pause, resume, cancel, light)."""
        action = str((event.data or {}).get("action") or "")
        suffix = f"_{self.config_entry.entry_id}"
        if not action.startswith("SU1_") or not action.endswith(suffix):
            return
        name = action[4:-len(suffix)]
        state = self.current_print_state()
        try:
            if name == "PAUSE" and state == "printing":
                await self.client.print_action("pause")
            elif name == "RESUME" and state == "paused":
                await self.client.print_action("resume")
            elif name == "CANCEL" and state in ACTIVE_PRINT_STATES:
                # Two steps: ask first
                active = self._print_state.get("active") or {}
                self._notify("cancel_confirm", {"name": active.get("name"), "file": active.get("file")})
                return
            elif name == "CANCEL_CONFIRM" and state in ACTIVE_PRINT_STATES:
                await self.client.print_action("cancel")
            elif name.startswith("QSTART:"):
                # 2.4: confirmation of a scheduled job from the notification
                job = self.queue.get(name.split(":", 1)[1])
                if job is None or job.get("sched") != "confirm":
                    return
                await self.confirm_job(job["id"])
                return
            elif name == "KEEPON":
                # 2.5.2: from the warning before the idle shutdown
                self.keep_on()
                return
            elif name == "LIGHT":
                light = self._light_entity()
                if light:
                    await self.hass.services.async_call("light", "toggle", {ATTR_ENTITY_ID: light}, blocking=True)
            else:
                return
        except MoonrakerError as err:
            _LOGGER.warning("Notification action %s failed: %s", name, err)
            return
        _LOGGER.info("Action from the notification: %s", name)
        await self.async_request_refresh()

    def _light_entity(self) -> str | None:
        """Chamber light: the integration's own entity (2.5.0b3: never the Moonraker integration's)."""
        from homeassistant.helpers import entity_registry as er

        reg = er.async_get(self.hass)
        mine = [e.entity_id for e in reg.entities.values()
                if e.platform == DOMAIN and e.config_entry_id == self.config_entry.entry_id
                and e.translation_key == "chamber_light"]
        return mine[0] if mine else None

    # ── Result photo ───────────────────────────────────────────────────────
    def _maybe_early_photo(self, active: dict[str, Any], stats: dict[str, Any], vsd: dict[str, Any]) -> None:
        """Result photo right after the last extrusion, before the end G-code lowers the bed.

        With a time profile: as soon as the file position reaches the last
        extrusion (live subscription, 250 ms). Without a profile: in the last
        layer from 99.5 %.
        """
        camera = self.camera_entity()
        started = active.get("started")
        if not camera or (self._early_photo or {}).get("started") == started:
            return
        meta = self._profile(active)
        pos = _position(vsd, meta)
        if meta and meta.get("last_extrude"):
            due = pos is not None and pos >= meta["last_extrude"]
        else:
            info = stats.get("info") if isinstance(stats.get("info"), dict) else {}
            total, layer = info.get("total_layer"), info.get("current_layer")
            progress = vsd.get("progress")
            due = (isinstance(total, int) and total > 0 and layer == total
                   and isinstance(progress, (int, float)) and progress >= 0.995)
        if not due:
            return
        url, target = self._photo_target()
        self._early_photo = {"started": started, "url": url}
        _LOGGER.debug("Result photo after the last extrusion: %s", target.name)
        box = None
        if meta:
            objs = meta.get("objects") or []
            box = ([min(o[0] for o in objs), min(o[1] for o in objs), max(o[2] for o in objs), max(o[3] for o in objs)]
                   if objs else meta.get("bbox"))
        self._photo_task = self.hass.async_create_background_task(
            self._photo_when_clear(camera, target, box), f"{DOMAIN} result photo")

    async def _photo_when_clear(self, camera: str, target: Path, box: list[float] | None) -> None:
        """Take the result photo once the head has left the part, before the bed goes down.

        The end sequence (PRINT_END) parks the head and lowers the bed within
        ~10-15 s. The head position is polled (motion_report) for at most
        PHOTO_WAIT_S: the photo is taken as soon as the head is PHOTO_MARGIN_MM
        outside the parts' outline, or the bed has already dropped noticeably.
        Without an outline or position: after EARLY_PHOTO_DELAY_S as before.
        The chamber light is switched on for the photo and back off afterwards.
        """
        light = self._light_entity()
        light_was_off = bool(light and (st := self.hass.states.get(light)) and st.state == "off")
        if light_was_off:
            await self.hass.services.async_call("light", "turn_on", {ATTR_ENTITY_ID: light}, blocking=False)
        await asyncio.sleep(EARLY_PHOTO_DELAY_S)
        if box:
            deadline = time.monotonic() + PHOTO_WAIT_S
            z0 = None
            misses = 0
            while time.monotonic() < deadline and misses < 2:
                try:
                    st = await self.client.query_objects("motion_report", fields={"motion_report": ("live_position",)})
                    pos = (st.get("motion_report") or {}).get("live_position") or []
                except MoonrakerError:
                    pos = []
                if len(pos) < 3:
                    misses += 1  # no motion_report: do not wait for nothing
                else:
                    x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
                    z0 = z if z0 is None else z0
                    outside = (x < box[0] - PHOTO_MARGIN_MM or x > box[2] + PHOTO_MARGIN_MM
                               or y < box[1] - PHOTO_MARGIN_MM or y > box[3] + PHOTO_MARGIN_MM)
                    if outside or z - z0 > PHOTO_BED_DROP_MM:
                        break
                await asyncio.sleep(0.5)
        await self._save_photo(camera, target)
        if light_was_off:
            await self.hass.services.async_call("light", "turn_off", {ATTR_ENTITY_ID: light}, blocking=False)

    def _photo_target(self) -> tuple[str, Path]:
        stamp = dt_util.now().strftime("%Y%m%d_%H%M%S")
        return (f"{THUMB_URL}/{self.config_entry.entry_id}/results/{stamp}.jpg",
                self._own_dir / "results" / f"{stamp}.jpg")

    def _result_photo_url(self, summary: dict[str, Any]) -> str | None:
        """Result photo: the one taken after the last extrusion, else now (cancel, error)."""
        camera = self.camera_entity()
        early, self._early_photo = self._early_photo, None
        if early and early.get("started") == summary.get("started") and summary.get("result") == "complete":
            return early["url"]
        self._photo_task = None
        if not camera or summary.get("result") not in ("complete", "cancelled", "error"):
            return None
        url, target = self._photo_target()
        self._photo_task = self.hass.async_create_background_task(
            self._save_photo(camera, target), f"{DOMAIN} result photo")
        return url

    async def _save_photo(self, camera: str, target: Path, delay: float = 0) -> None:
        """Save a camera snapshot to ``target`` after an optional delay."""
        if delay:
            await asyncio.sleep(delay)
        try:
            from homeassistant.components.camera import async_get_image

            image = await async_get_image(self.hass, camera, timeout=15)
        except (HomeAssistantError, ImportError) as err:
            _LOGGER.info("Result photo not possible: %s", err)
            return
        keep = {Path(str(h.get("photo"))).name for h in self._history() if h.get("photo")} | {target.name}

        def _store() -> None:
            _write(target, image.content)
            _prune_dir(target.parent, keep)

        await self.hass.async_add_executor_job(_store)
