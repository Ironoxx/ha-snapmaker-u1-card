"""Ongoing progress notification on Android (companion app) with a push budget.

The notification shows a progress bar and a countdown to the expected end.
The countdown runs on the phone (``chronometer`` + ``when``), so the remaining
time needs no pushes. Updates are only sent when something the user would
notice changes:

- the progress crosses a 10 % step (and 95 %),
- the expected end moves by more than max(5 min, 10 % of the remaining time),
- the print is paused or resumed.

2.7 (option): phones connected to Home Assistant directly (local push channel of
the companion app, e.g. "persistent connection" at home) get the updates over that
connection – every percent, at most once a minute, outside the daily budget and the
per-print limit. Away from home (no local channel) the limits above apply again.

Limits keep the companion app's daily push quota (about 500 per device via the
cloud relay) free for the important notifications: at most one update every
``MIN_GAP_S``, at most ``MAX_PER_PRINT`` per print and a daily budget
(option, counted per UTC day like the relay). Pause/resume ignore the gap.
End, error and pause notifications never go through this budget. At the end
the notification is removed (one more push, outside the budget).
"""

from __future__ import annotations

import logging
import math
import time
from datetime import UTC, datetime
from typing import Any

from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from ..const import (
    CONF_LIVE_BUDGET,
    CONF_LIVE_IMAGE,
    CONF_LIVE_LOCAL,
    CONF_NOTIFY,
    DEFAULT_LIVE_BUDGET,
    DEFAULT_LIVE_IMAGE,
    DEFAULT_LIVE_LOCAL,
    DOMAIN,
    LIVE_IMAGES,
)
from ..i18n import tr
from ..images import signed
from .helpers import pause_reason

_LOGGER = logging.getLogger(__name__)

MIN_GAP_S = 180
MAX_PER_PRINT = 25
STEP_PCT = 10
LAST_STEP_PCT = 95  # 2.7.1: one more step shortly before the end
DRIFT_MIN_S = 300
DRIFT_SHARE = 0.10
CHANNEL = "Snapmaker U1 Fortschritt"
# 2.7: the notification removes itself this long after the expected end (Android
# "timeout") – in case the clear message never reaches the phone
LIVE_TIMEOUT_EXTRA_S = 2 * 3600
LIVE_TIMEOUT_PAUSED_S = 12 * 3600
# 2.7: at the end the notification is replaced by a plain one that expires after this
LIVE_END_TIMEOUT_S = 5
# 2.7: local push (phone at home): every percent, at most once a minute
LOCAL_GAP_S = 60
LOCAL_STEP_PCT = 1


def utc_day() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


class ProgressNotifyMixin:
    """Ongoing progress notification with push budget."""

    # ── State (persisted: enabled flag and today's count) ───────────────────
    def _live_image(self) -> str | None:
        """Image of the progress notification: camera (refreshed every update) or the model preview."""
        mode = self.options.get(CONF_LIVE_IMAGE, DEFAULT_LIVE_IMAGE)
        if mode is True:
            mode = "camera"
        elif mode is False or mode not in LIVE_IMAGES:
            mode = "off"
        if mode == "thumbnail":
            thumb = (self._print_state.get("active") or {}).get("thumb")
            if thumb:
                return signed(self.hass, str(thumb))  # 2.7: signed, no longer open to everyone
            mode = "camera"  # no preview in the file: camera instead
        if mode == "camera":
            camera = self.camera_entity()
            return f"/api/camera_proxy/{camera}?ts={int(time.time())}" if camera else None
        return None

    def _live_init(self, stored: dict[str, Any] | None) -> None:
        saved = (stored or {}).get("live_notify") or {}
        self.live_notify_on = bool(saved.get("enabled"))
        self._ln_day = saved.get("day") or utc_day()
        self._ln_count = int(saved.get("count") or 0)
        # The running print's notification survives a restart of Home Assistant
        # (e.g. an update during a print), otherwise it would never be removed.
        current = saved.get("current")
        self._ln: dict[str, Any] = dict(current) if isinstance(current, dict) and current.get("key") else {}

    def _live_stored(self) -> dict[str, Any]:
        local = self._ln.get("local") or {}
        current = {k: self._ln[k] for k in ("key", "name", "sent", "step", "eta", "state", "local") if k in self._ln} \
            if self._ln.get("sent") or local.get("sent") else None
        return {"enabled": self.live_notify_on, "day": self._ln_day, "count": self._ln_count, "current": current}

    @property
    def live_budget(self) -> int:
        return int(self.options.get(CONF_LIVE_BUDGET, DEFAULT_LIVE_BUDGET) or 0)

    def live_sent_today(self) -> int:
        if self._ln_day != utc_day():
            self._ln_day, self._ln_count = utc_day(), 0
        return self._ln_count

    def live_status(self) -> dict[str, Any]:
        targets = self._live_targets()
        return {
            "sent_today": self.live_sent_today(),
            "budget": self.live_budget,
            "sent_this_print": self._ln.get("sent", 0),
            "targets": [f"notify.{t}" for t in targets],
            # 2.7: phones reached over the local connection right now (option live_notify_local)
            "local": [f"notify.{t}" for t in targets if self._local_push(t)] if self._live_local_on() else [],
            "sent_local": (self._ln.get("local") or {}).get("sent", 0),
        }

    # ── 2.7: local push (phone connected directly) ─────────────────────────
    def _live_local_on(self) -> bool:
        return bool(self.options.get(CONF_LIVE_LOCAL, DEFAULT_LIVE_LOCAL))

    def _local_push(self, service: str) -> bool:
        """True if the companion app of ``notify.<service>`` is connected locally right now.

        mobile_app keeps one push channel per webhook while the app holds its
        WebSocket open; its notify service then sends over it instead of the relay.
        """
        channels = (self.hass.data.get("mobile_app") or {}).get("push_channel")
        if not isinstance(channels, dict) or not channels:
            return False
        for entry in self.hass.config_entries.async_entries("mobile_app"):
            name = entry.data.get("device_name")
            if name and f"mobile_app_{slugify(name)}" == service:
                return entry.data.get("webhook_id") in channels
        return False

    async def async_set_live_notify(self, on: bool) -> None:
        self.live_notify_on = on
        if not on and (self._ln.get("sent") or (self._ln.get("local") or {}).get("sent")):
            self._live_clear()
        self._save()
        self.async_update_listeners()

    # ── Targets: Android devices among the notification targets ─────────────
    def _live_targets(self) -> list[str]:
        """mobile_app services from the notification targets that belong to Android devices.

        iOS has no chronometer/progress in notifications (it uses Live
        Activities), and other notify services know none of these fields.
        """
        android = {}
        for entry in self.hass.config_entries.async_entries("mobile_app"):
            name = entry.data.get("device_name")
            if name:
                android[f"mobile_app_{slugify(name)}"] = str(entry.data.get("os_name", "")).lower()
        out = []
        for target in self.options.get(CONF_NOTIFY) or []:
            service = str(target).removeprefix("notify.")
            if not service.startswith("mobile_app_"):
                continue
            if android.get(service, "android") != "android":
                continue
            out.append(service)
        return out

    # ── Called on every poll ────────────────────────────────────────────────
    def _live_tick(self, print_state: str | None, active: dict[str, Any] | None,
                   progress: float | None, remaining: float | None,
                   layer: int | None, total_layers: int | None) -> None:
        running = print_state in ("printing", "paused") and active
        key = f"{(active or {}).get('file')}|{(active or {}).get('started')}" if active else None
        if self._ln.get("key") and self._ln.get("key") != key:
            # print over (or a new one started): remove the ongoing notification
            if self._ln.get("sent") or (self._ln.get("local") or {}).get("sent"):
                self._live_clear()
            self._ln = {}
        if not running or not self.live_notify_on:
            return
        targets = self._live_targets()
        if not targets:
            return
        ln = self._ln
        if not ln:
            ln.update(key=key, sent=0, step=-1, eta=None, state=None, at=0.0)
        ln["name"] = str((active or {}).get("name") or (active or {}).get("file") or "Snapmaker U1")
        ln.setdefault("at", 0.0)
        # Wait for the start sequence to finish: before that the end time is vague
        if print_state == "printing" and ln["sent"] == 0 and remaining is None:
            return
        if print_state == "printing" and ln["sent"] == 0 and "begin_s" not in (active or {}):
            return
        now = time.monotonic()
        # round first: 0.29 * 100 = 28.999… would show 28 %
        pct = max(0, min(100, int(round((progress or 0) * 100, 6))))
        eta = time.time() + remaining if remaining is not None else None
        # 2.7: phones connected locally get their own, finer updates (no budget)
        local = [t for t in targets if self._local_push(t)] if self._live_local_on() else []
        remote = [t for t in targets if t not in local]
        if local:
            lst = ln.setdefault("local", {"sent": 0, "step": -1, "eta": None, "state": None, "at": 0.0})
            if self._live_due(lst, print_state, pct // LOCAL_STEP_PCT, eta, remaining, now, LOCAL_GAP_S, None):
                self._live_send(local, active or {}, print_state, pct, eta, layer, total_layers)
                lst.update(sent=lst["sent"] + 1, step=pct // LOCAL_STEP_PCT, eta=eta, state=print_state, at=now)
                self._save(30)
        if not remote or self.live_sent_today() >= self.live_budget:
            return
        step = pct // STEP_PCT + (0.5 if pct >= LAST_STEP_PCT and pct < 100 else 0)
        if not self._live_due(ln, print_state, step, eta, remaining, now, MIN_GAP_S, MAX_PER_PRINT):
            return
        self._live_send(remote, active or {}, print_state, pct, eta, layer, total_layers, relay=True)
        ln.update(sent=ln["sent"] + 1, step=step, eta=eta, state=print_state, at=now)
        self._ln_count += 1
        self._save(30)

    @staticmethod
    def _live_due(st: dict[str, Any], print_state: str | None, step: int, eta: float | None,
                  remaining: float | None, now: float, gap: float, cap: int | None) -> bool:
        """Is an update due for this state (sent, step, eta, state, at)?

        First update, pause/resume at once; while printing a new step or a moved
        end time, at most every ``gap`` seconds and ``cap`` times per print (None = no cap).
        """
        state_changed = st["state"] is not None and st["state"] != print_state
        reason = None
        if st["sent"] == 0 or state_changed:
            reason = "state" if state_changed else "start"
        elif print_state == "printing":
            if step > st["step"]:
                reason = "step"
            elif (eta is not None and st["eta"] is not None and remaining is not None
                  and abs(eta - st["eta"]) > max(DRIFT_MIN_S, DRIFT_SHARE * remaining)):
                reason = "drift"
        if reason is None:
            return False
        if reason not in ("start", "state") and now - st.get("at", 0.0) < gap:
            return False
        return not (cap is not None and st["sent"] >= cap and reason != "state")

    # ── Sending ─────────────────────────────────────────────────────────────
    def _live_tag(self) -> str:
        return f"{DOMAIN}_live_{self.config_entry.entry_id}"

    def _live_send(self, targets: list[str], active: dict[str, Any], print_state: str | None,
                   pct: int, eta: float | None, layer: int | None, total_layers: int | None,
                   relay: bool = False) -> None:
        hass = self.hass
        name = str(active.get("name") or active.get("file") or "Snapmaker U1")
        parts = [f"{pct} %"]
        if isinstance(layer, int) and isinstance(total_layers, int) and total_layers > 0:
            parts.append(f"{tr(hass, 'Schicht', 'Layer')} {layer}/{total_layers}")
        paused = print_state == "paused"
        if paused:
            # 2.7: with the reason, e.g. "Pausiert – Fremdkörper auf dem Bett"
            reason = pause_reason(self.pause_msg, hass)
            word = tr(hass, "Pausiert", "Paused")
            parts.append(f"{word} – {reason}" if reason else word)
        elif eta is not None:
            local = dt_util.as_local(dt_util.utc_from_timestamp(eta))  # 2.7: time zone of HA
            parts.append(f"{tr(hass, 'fertig ~', 'done ~')}{local:%H:%M}")
        data: dict[str, Any] = {
            "tag": self._live_tag(),
            # 2.7: own group – Android 16 puts ungrouped notifications of an app into
            # one automatic group, and clear_notification then often leaves the last
            # one standing (companion app / Android bug, workaround: set a group)
            "group": self._live_tag(),
            "channel": CHANNEL,
            "importance": "low",
            "alert_once": True,
            "sticky": True,
            "notification_icon": "mdi:printer-3d-nozzle",
            "progress": pct,
            "progress_max": 100,
            "live_update": True,
            "critical_text": f"{pct}%",
        }
        if relay:
            # 2.7.1: delivered at once like the event pushes. With normal priority Android held the
            # updates back while the phone was idle (Thomas' Pixel 9: 70 % shown, 80 and 90 % sent
            # long before). Still silent (importance low, alert_once) and only ~12 per print.
            data["priority"] = "high"
            data["ttl"] = 0
        # Larger view: camera image when the notification is expanded (refreshed
        # with every update, no extra push); tap opens the configured dashboard.
        image = self._live_image()
        if image:
            data["image"] = image
        data.update(self._click_data())
        if eta is not None and not paused:
            data["chronometer"] = True
            data["when"] = math.ceil(eta)
            data["when_relative"] = False
        # 2.7: safety net – every update sets it anew. If the clear at the end is lost
        # (Thomas' Pixel 9: still there a day later), Android removes it by itself.
        data["timeout"] = (int(max(0.0, eta - time.time())) + LIVE_TIMEOUT_EXTRA_S
                           if eta is not None and not paused else LIVE_TIMEOUT_PAUSED_S)
        # 2.7: with notify_image_info the camera image carries the figures of this poll
        camera = self.camera_entity() if image and image.startswith("/api/camera_proxy/") else None
        figures = {"progress": pct / 100, "layer": layer, "total_layers": total_layers,
                   "remaining": eta - time.time() if eta is not None else None, "eta": eta,
                   "active_head": (self.data.active_head if self.data else None),
                   "next_pause": (self.data.next_pause if self.data else None), "state": print_state}
        self._send_notify([(service, {"title": name, "message": " · ".join(parts), "data": data})
                           for service in targets], camera, figures)

    def _live_end(self) -> None:
        """Print over: remove the ongoing notification right away (before the result push)."""
        # Also when nothing is known about it (e.g. after a restart with an older version):
        # clearing a notification that does not exist is harmless.
        if self._ln.get("sent") or (self._ln.get("local") or {}).get("sent") or self.live_notify_on:
            self._live_clear()
        self._ln = {}
        self._save(5)

    def _live_clear(self) -> None:
        """Remove the ongoing notification: replace it by a plain, expiring one, then clear it.

        2.7: ``clear_notification`` alone is not reliable for a live update. In a group
        the companion app only cancels the group summary and leaves the rest to Android;
        without a group Android 16 has its own automatic group with the same effect. On
        Thomas' Pixel 9 (Android 17) the notification stayed and the chronometer counted
        up. Replacing by tag works (every update does it): no live update, chronometer or
        progress any more, no group, and Android removes it by its ``timeout``.
        """
        name = str(self._ln.get("name") or "Snapmaker U1")
        word = tr(self.hass, "Fortschritt beendet", "Progress ended")
        # delivered at once like the event pushes (2.5.2): without priority high /
        # ttl 0, FCM holds messages back in Doze
        now = {"tag": self._live_tag(), "priority": "high", "ttl": 0}
        end = {**now, "channel": CHANNEL, "importance": "low", "alert_once": True,
               "notification_icon": "mdi:printer-3d-nozzle", "timeout": LIVE_END_TIMEOUT_S, **self._click_data()}
        messages = [{"title": name, "message": word, "data": end}, {"message": "clear_notification", "data": now}]
        if not (self._ln.get("sent") or (self._ln.get("local") or {}).get("sent")):
            messages.pop(0)  # none known (e.g. cancelled before the first layer): do not show a new one
        for service in self._live_targets():
            self.hass.async_create_task(
                self._live_remove(service, *messages),
                f"{DOMAIN} progress clear {service}",
            )

    async def _live_remove(self, service: str, *messages: dict[str, Any]) -> None:
        """Send the messages one after the other (the order matters); a failed one does not stop the next."""
        for message in messages:
            try:
                await self.hass.services.async_call("notify", service, message, blocking=True)
            except Exception as err:  # noqa: BLE001 - phone or relay unreachable: nothing more to do
                _LOGGER.debug("Progress notification for %s not removed: %s", service, err)
