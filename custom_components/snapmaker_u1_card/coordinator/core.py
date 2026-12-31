"""The coordinator: one instance per printer (config entry)."""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from ..api import (
    MoonrakerClient,
    MoonrakerError,
    SpoolmanClient,
)
from ..archive import ARCHIVE_DIR, TimelapseArchive, list_archive, media_root
from ..const import (
    CONF_ARCHIVE,
    CONF_CAMERA,
    CONF_ENERGY_PRICE,
    CONF_ENERGY_PRICE_FIXED,
    CONF_ENERGY_SENSOR,
    CONF_FILAMENT_PRICES,
    CONF_POWER_SWITCH,
    CONF_SPOOLMAN_DEDUCT,
    CONF_SPOOLMAN_URL,
    DEFAULT_ARCHIVE,
    DEFAULT_SPOOLMAN_DEDUCT,
    DOMAIN,
    ERROR_LOG_MAX,
    EVENT_NOTIFY_ACTION,
    FILES_INTERVAL,
    SPOOLMAN_INTERVAL_S,
    STATS_INTERVAL_S,
    TIMELAPSE_INTERVAL_S,
    UPDATE_INTERVAL,
)
from ..errors import collect_errors
from ..images import ImageTokens
from ..jobs import (
    JobQueue,
)
from ..live import LiveListener
from ..machine import (
    MESH_LOG_MAX,
    find_chamber_heater,
    heater_limits,
    parse_bed_mesh,
    parse_chamber,
    parse_flow,
    parse_head_states,
    parse_nozzles,
    parse_purifier,
)
from ..machine_status import build as machine_build
from ..machine_status import subscription as machine_subscription
from ..parsing import (
    ACTIVE_PRINT_STATES,
    EXTRUDER_OBJECTS,
    SWITCH_FIELDS,
    energy_dashboard_price,
    energy_kwh,
    material_prices,
    migrate_print_state,
    parse_preferences,
    parse_slots,
    parse_tool_changes,
    price_per_kwh,
    print_progress,
    track_print,
)
from ..screen import ScreenMirror
from ..spools import SpoolManager
from ..stats import Maintenance
from ..webcam import Webcam
from .data import U1Data
from .helpers import (
    FILES_PRINTING_S,
    STORE_VERSION,
    head_index,
    parse_paxx_health,
)
from .jobs import PrintJobMixin
from .machine import MachineMixin
from .media import MediaMixin
from .monitor import PrintMonitorMixin
from .notify import NotifyMixin
from .power import PowerMixin
from .printer import PrinterSettingsMixin
from .progress import ProgressNotifyMixin
from .spools import SpoolMixin
from .upkeep import UpkeepMixin

_LOGGER = logging.getLogger(__name__)

# 2.7: one-time queries after switching on, and the pause before a failed one is repeated
BOOT_STEPS = ("firmware", "cpu", "velocity", "components", "objects", "bespok3d")
BOOT_RETRY_S = (30, 60, 120, 300, 600)
BOOT_TRIES = 8




class U1Coordinator(MachineMixin, ProgressNotifyMixin, SpoolMixin, PrintMonitorMixin, PrintJobMixin, UpkeepMixin, MediaMixin, NotifyMixin, PowerMixin, PrinterSettingsMixin, DataUpdateCoordinator[U1Data]):
    """Central data hub: polls the printer, tracks prints, power, files and media.

    Polling runs every 10 s (30 s while the live subscription is up), the file
    list every 60 s and timelapses every 5 min. Feature logic lives in the
    mixins; this class owns the state, persistence and the poll loop.
    """

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: MoonrakerClient,
        thumb_dir: Path,
        files_limit: int,
    ) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry,
            name=f"{DOMAIN} {client.host}", update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        self.thumb_dir = thumb_dir
        self.images = ImageTokens()  # 2.7: access to the stored images
        self.files_limit = files_limit
        # (path, modified) -> prepared file entry; metadata and thumbnail
        # are fetched only once per file version.
        self._file_cache: dict[tuple[str, float], dict[str, Any]] = {}
        self._files: list[dict[str, Any]] = []
        self._all_files: list[dict[str, Any]] = []
        self._pinned: set[str] = set()
        self._files_at = 0.0
        self._force_files = True
        self._timelapses: list[dict[str, Any]] = []
        self._timelapses_at = 0.0
        self._force_timelapses = True
        self._store: Store[dict[str, Any]] = Store(
            hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}.print_switches"
        )
        self._print_state: dict[str, Any] = migrate_print_state(None)
        self._counters: dict[str, float | None] = {"switches": None, "energy": None}
        self._prev: U1Data = U1Data()
        self._last_state: str | None = None
        # 2.7: why the firmware paused (print_stats.message, only if new with the pause)
        self.pause_msg: str | None = None
        self._msg_running: str | None = None
        self._pause_sent: tuple[float, dict[str, Any]] | None = None  # sent without a reason
        # Auto-off: time of the print end from which switching off is allowed.
        self.auto_off_armed: float | None = None
        # 2.6: auto-off – (hottest heater, since) of the cooling, wait reason logged
        self._cool: tuple[float, float] | None = None
        self._auto_off_logged = False
        self.shutting_down = False
        self.powering_on = False
        self.spools = SpoolManager(None, None, DEFAULT_SPOOLMAN_DEDUCT)
        # Result of the last shutdown: clean | refused: <reason> | skipped
        self.last_shutdown: str | None = None
        self._shutdown_warned = False  # 2.5.1: "machine.shutdown refused" warned once per run
        self._power_task: asyncio.Task | None = None
        self.queue = JobQueue(None)
        self.maintenance = Maintenance(None)
        self.archive: TimelapseArchive | None = None
        self._archive_task: asyncio.Task | None = None
        self._archive_list: list[dict[str, Any]] = []
        self._archive_running = False
        self._stats: dict[str, Any] | None = None
        self._stats_at = 0.0
        self._force_stats = True
        self._print_hours: float | None = None
        self._errors: list[dict[str, Any]] = []
        # 2.7.2 (#51): print_stats.exception and when it (and the pause) was first seen
        self._exc_seen: tuple[Any, float] = (None, 0.0)
        self._paused_at: float | None = None
        self._error_logged: dict[str, float] = {}
        self._error_keys: set[str] = set()
        self._starting = False
        self._cpu_count: int | None = None
        # 2.7: one-time queries after switching on that are still open, retried with a pause
        self._boot_todo: set[str] = set(BOOT_STEPS)
        self._boot_at = 0.0
        self._boot_tries = 0
        # 2.6 (#32): configured top speed (printer.max_velocity), read once per power-on
        self.velocity_config: float | None = None
        self._silent_at = 0.0
        # 2.0: Klipper objects of this printer and the last polled status (machine values)
        self._objects: list[str] | None = None
        self._poll_status: dict[str, Any] = {}
        self._machine_extras: dict[str, Any] = {}      # values outside Klipper's objects (totals, file data)
        self._machine_slow: dict[str, Any] = {}        # memory, job queue, CPU: refreshed once a minute
        self._machine_slow_at = -1e9
        self._paxx_health_at = -1e9
        # 2.7: firmware-config answered 502/timeout – ask again later (monotonic time, 0 = no)
        self._paxx_retry_at = 0.0
        self._paxx_retries = 0
        # 2.7: the last bed meshes with date/time (newest first), for the download
        self.mesh_log: list[dict[str, Any]] = []
        self._paxx_health: dict[str, Any] = {}
        self._machine_timer: Any = None                # throttles live publishing to once a second
        self._job_totals: dict[str, Any] = {}
        # Firmware: installed (from the printer), latest (GitHub, daily)
        self.firmware: dict[str, Any] = {"installed": None, "latest": None}
        self._fw_task: asyncio.Task | None = None
        # Layer view of the running file (layers.py)
        self.layer_view: dict[str, Any] = {"key": None, "status": "none"}
        self._layer_task: asyncio.Task | None = None
        # 2.1: G-code preview of any file (print dialog), key -> state; a few kept on disk
        self._previews: dict[str, dict[str, Any]] = {}
        # history thumbnails already looked for this session (files that no longer have one)
        self._thumb_repair_tried: set[str] = set()
        # Live subscription (live.py) and once-per-print events (first layer, almost done)
        self.live = LiveListener(client, self._on_live, self._on_live_state, self.power_is_off)
        self._event_key: Any = None
        self._events_sent: set[str] = set()
        self._last_layer: int | None = None
        self._backup: dict[str, Any] = {}
        self._early_photo: dict[str, Any] | None = None  # photo after the last extrusion
        self._photo_task: Any = None  # task storing the current result photo
        self._cool_watch: float | None = None  # print ended "complete": watch the bed temperature
        self._chamber_notified: tuple[str, float] | None = None  # (device, target) already reported warm
        self._chamber_primed = False  # first look done (no message for a chamber already warm at start)
        self._idle_since: float | None = None  # idle shutdown
        self._idle_warned = False  # 2.5.2: warning before the idle shutdown already sent
        self._unsub_action = None
        self._unsub_smoke = None  # 2.6 (#36)
        self.smoke_alarm: str | None = None  # entity that reports smoke right now
        self._backup_task: asyncio.Task | None = None
        self._unsub_wake: Any = None  # camera wake-up timer (printer.py)
        self._wake_busy = False
        self._wake_last = 0.0  # monotonic time of the last card-requested wake
        self._live_init(None)
        self.webcam = Webcam(client)
        self.webcam2 = Webcam(client, second=True)  # paxx12 USB camera (/webcam2/)
        self.screen = ScreenMirror(client)  # display mirror of paxx12 or Bespok3d (/screen/)
        self._webcam_task: Any = None
        self._energy_manager: Any = None  # energy dashboard prefs (price fallback)
        self._maint_notified: list[str] = []  # maintenance items already announced as due
        self.error_log: list[dict[str, Any]] = []  # 2.3: the last firmware messages, newest first
        # 2.4 shopping list: {"state": {spool_id: "done"|"hidden"}, "sent": [spool_id]} (todo.py)
        self.shopping: dict[str, Any] = {"state": {}, "sent": []}
        self.chamber_heater: dict[str, Any] | None = None  # Panda Breath / DragonBreath (machine.py)
        self._heater_limits: dict[str, tuple[float, float]] = {}  # 2.7: from the printer's configuration
        # 2.7: loading/unloading several heads: {"action", "heads": [{"head", "state", "reason"}], "running" …}
        self.filament_job: dict[str, Any] | None = None
        self._filament_task: asyncio.Task | None = None

    # ── Options ─────────────────────────────────────────────────────────────
    @property
    def options(self) -> dict[str, Any]:
        return dict(self.config_entry.options)

    @property
    def power_switch(self) -> str | None:
        return self.options.get(CONF_POWER_SWITCH) or None

    @property
    def energy_price(self) -> float | None:
        """Current energy price per kWh (see energy_price_source)."""
        return self.energy_price_source[0]

    @property
    def energy_price_source(self) -> tuple[float | None, str | None]:
        """(price per kWh, source): own price entity, else fixed price, else the energy dashboard."""
        entity = self.options.get(CONF_ENERGY_PRICE)
        if isinstance(entity, str) and entity:
            st = self.hass.states.get(entity)
            price = price_per_kwh(st.state, st.attributes.get(ATTR_UNIT_OF_MEASUREMENT)) if st else None
            return price, entity
        fixed = self.options.get(CONF_ENERGY_PRICE_FIXED)
        if isinstance(fixed, (int, float)) and fixed > 0:
            return float(fixed), "fixed"
        manager = self._energy_manager
        if manager is not None:
            price, source = energy_dashboard_price(manager.data, self.hass.states)
            if source:
                return price, f"energy:{source}"
        return None, None

    @property
    def filament_prices(self) -> dict[str, float | None]:
        """Price per kg per material: Spoolman average first, own setting for materials without one."""
        own = {k: v for k, v in (self.options.get(CONF_FILAMENT_PRICES) or {}).items() if v is not None}
        return {**own, **material_prices(self.spools.spools if self.spools.enabled else [])}

    def spool_prices(self) -> dict[int, float]:
        """Price per kg of the Spoolman spool in each head (if it has a price)."""
        if not self.spools.enabled:
            return {}
        out: dict[int, float] = {}
        for idx, sid in self.spools.assigned().items():
            sp = self.spools.spool(sid) if sid else None
            if sp and isinstance(sp.get("price_kg"), (int, float)):
                out[idx] = sp["price_kg"]
        return out

    def power_is_off(self) -> bool:
        if not self.power_switch:
            return False
        state = self.hass.states.get(self.power_switch)
        return state is not None and state.state != STATE_ON and state.state not in ("unavailable", "unknown")

    # ── Lifecycle ───────────────────────────────────────────────────────────
    async def _async_setup(self) -> None:
        """Load persisted state and set up Spoolman, queue, maintenance and archive."""
        stored = await self._store.async_load()
        self._print_state = migrate_print_state(stored)
        url = self.options.get(CONF_SPOOLMAN_URL)
        self.spools = SpoolManager(
            SpoolmanClient(async_get_clientsession(self.hass), url) if url else None,
            stored if isinstance(stored, dict) else None,
            bool(self.options.get(CONF_SPOOLMAN_DEDUCT, DEFAULT_SPOOLMAN_DEDUCT)),
        )
        if self.spools.enabled:
            await self.spools.async_refresh()
        extra = stored if isinstance(stored, dict) else {}
        self._live_init(extra)
        self.mesh_log = [e for e in extra.get("mesh_log") or []
                         if isinstance(e, dict) and isinstance(e.get("matrix"), list)][:MESH_LOG_MAX]
        self.queue = JobQueue(extra.get("queue"))
        self.schedule_jobs(startup=True)  # 2.4: timers for jobs with a start time
        # 2.4: after every update (new data in place) a due job may start; listener, not inside the update
        self._jobs_unsub = self.async_add_listener(self.try_due_jobs)
        self.maintenance = Maintenance(extra.get("maintenance"))
        self._print_hours = extra.get("print_hours")
        self._backup = dict(extra.get("backup") or {})
        self._maint_notified = [k for k in extra.get("maint_notified") or [] if isinstance(k, str)]
        self.error_log = [e for e in extra.get("error_log") or [] if isinstance(e, dict)][:ERROR_LOG_MAX]
        shop = extra.get("shopping") if isinstance(extra.get("shopping"), dict) else {}
        self.shopping = {
            "state": {str(k): v for k, v in (shop.get("state") or {}).items() if v in ("done", "hidden")},
            "sent": [int(i) for i in shop.get("sent") or [] if isinstance(i, int)],
        }
        self.firmware["latest"] = extra.get("firmware_latest")
        if self.options.get(CONF_ARCHIVE, DEFAULT_ARCHIVE):
            folder = media_root(dict(self.hass.config.media_dirs), self.hass.config.config_dir) / ARCHIVE_DIR
            self.archive = TimelapseArchive(self.client, folder, extra.get("archive"))
            self._archive_list = await self.hass.async_add_executor_job(list_archive, folder)
        # Last file list: show something even with the printer switched off.
        self._files = list(self._print_state.get("files") or [])
        self._timelapses = list(self._print_state.get("timelapses") or [])
        # 2.4 (#17): last known heads, so the card (and its Spoolman tab) is complete
        # after a restart with the printer switched off
        last = extra.get("last_slots") if isinstance(extra.get("last_slots"), dict) else {}
        if isinstance(last.get("slots"), list):
            self._prev = U1Data(slots=last["slots"], preferences=last.get("preferences") or {},
                                map_table=last.get("map_table") or [])
        self._prev = self._offline()
        self._unsub_action = self.hass.bus.async_listen(EVENT_NOTIFY_ACTION, self._on_notify_action)
        # 2.7: buttons of browser notifications (HTML5 integration, dispatcher signal "html5")
        self._unsub_html5 = async_dispatcher_connect(self.hass, "html5", self._on_html5_callback)
        self._start_smoke_watch()
        self._start_camera_wake()
        try:  # energy dashboard as a price source (optional component)
            from homeassistant.components.energy.data import async_get_manager

            self._energy_manager = await async_get_manager(self.hass)
        except Exception as err:  # noqa: BLE001 - energy is optional
            _LOGGER.debug("Energy dashboard not available: %s", err)

    def _with_machine_fields(self, fields: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
        """Add the objects of the card's machine values (2.0) to a poll, fields merged."""
        if self._objects is None:
            return fields
        out = dict(fields)
        for obj, wanted in machine_subscription(self._objects).items():
            out[obj] = tuple(sorted(set(out.get(obj, ())) | set(wanted or ())))
        return out

    def _build_machine(self) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
        """Machine values from the last poll, overlaid with the fresher live data."""
        status = {k: dict(v) if isinstance(v, dict) else v for k, v in self._poll_status.items()}
        if self.live.connected:
            for obj, fields in self.live.status.items():
                if isinstance(fields, dict):
                    status.setdefault(obj, {}).update(fields)
        extras = dict(self._machine_extras)
        if self.live.connected and self.live.cpu_temp is not None:
            extras["cpu_temp"] = (self.live.cpu_temp, {"unit_of_measurement": "°C"})
        # 2.3: progress within the G-code (without the slicer's header and config block)
        if (self._print_state.get("active") or {}).get("gcode_bytes"):
            progress = self._file_progress(status.get("virtual_sdcard") or {})
            if isinstance(progress, (int, float)):
                extras["progress"] = (round(progress * 100, 1), {"unit_of_measurement": "%"})
        return machine_build(status, extras)

    async def _update_machine_extras(self, print_state: str | None) -> None:
        """Values outside Klipper's objects: memory, job queue, totals, file data."""
        extras: dict[str, Any] = {}
        # memory and queue change slowly: once a minute is enough
        now = time.monotonic()
        if now - self._machine_slow_at >= 60:
            self._machine_slow_at = now
            slow: dict[str, Any] = {}
            try:
                proc = await self.client.proc_stats()
                mem = proc.get("system_memory") or {}
                if isinstance(proc.get("cpu_temp"), (int, float)):
                    slow["cpu_temp"] = (round(float(proc["cpu_temp"]), 1), {"unit_of_measurement": "°C"})
                if isinstance(mem.get("total"), (int, float)) and mem["total"] > 0 and isinstance(mem.get("used"), (int, float)):
                    slow["memory_used"] = (round(mem["used"] / mem["total"] * 100, 1), {"unit_of_measurement": "%"})
            except MoonrakerError:
                pass
            # 2.7: the firmware-config check failed temporarily – try again (backoff, see _detect_paxx)
            if self._paxx_retry_at and now >= self._paxx_retry_at:
                await self._detect_paxx()
            # 2.3: paxx12 – WLAN signal and eMMC wear, every 5 minutes
            if self.firmware.get("variant") == "paxx12" and not (self.firmware.get("paxx") or {}).get("note") \
                    and now - self._paxx_health_at >= 300:
                self._paxx_health_at = now
                try:
                    code, fwc = await self.client.firmware_config()
                    if code == 200:
                        self._paxx_health = parse_paxx_health(fwc)
                except MoonrakerError:
                    pass
            for key, value in self._paxx_health.items():
                unit = {"wifi_signal": "dBm", "emmc_life_used": "%"}.get(key)
                slow[key] = (value, {"unit_of_measurement": unit}) if unit else value
            try:
                state = await self.client.job_queue_state()
                if state:
                    slow["queue_state"] = state
            except MoonrakerError:
                pass
            self._machine_slow = slow
        extras.update(self._machine_slow)
        t = self._job_totals
        if isinstance(t.get("total_jobs"), (int, float)):
            extras["totals_jobs"] = int(t["total_jobs"])
        if isinstance(t.get("total_print_time"), (int, float)):
            extras["totals_print_time"] = f"{round(t['total_print_time'] / 3600)} h"
        if isinstance(t.get("longest_print"), (int, float)):
            mins = round(t["longest_print"] / 60)
            extras["longest_print"] = f"{mins // 60} h {mins % 60} min" if mins >= 60 else f"{mins} min"
        if isinstance(t.get("total_filament_used"), (int, float)):
            extras["totals_filament_used"] = (round(t["total_filament_used"] / 1000, 1), {"unit_of_measurement": "m"})
        active = self._print_state.get("active") or {}
        if print_state in ACTIVE_PRINT_STATES and active:
            if isinstance(active.get("object_height"), (int, float)):
                extras["object_height"] = (active["object_height"], {"unit_of_measurement": "mm"})
            est = active.get("estimated_time")
            dur = (self._poll_status.get("print_stats") or {}).get("print_duration")
            if isinstance(est, (int, float)) and isinstance(dur, (int, float)):
                extras["slicer_print_time_left_estimate"] = (round(max(0.0, est - dur) / 60, 1), {"unit_of_measurement": "min"})
            if active.get("thumb"):
                extras["thumbnail"] = ("idle", {"entity_picture": active["thumb"]})
        self._machine_extras = extras

    def machine_soon(self) -> None:
        """Live change of a machine value: publish it within a second (throttled)."""
        if self._machine_timer is None and self.data is not None and self.data.online:
            self._machine_timer = self.hass.loop.call_later(1.0, self._publish_machine)

    def _publish_machine(self) -> None:
        self._machine_timer = None
        if self.data is None or not self.data.online:
            return
        machine, attrs = self._build_machine()
        if machine != self.data.machine or attrs != self.data.machine_attrs:
            self.data.machine, self.data.machine_attrs = machine, attrs
            self.async_update_listeners()

    async def async_shutdown(self) -> None:
        """Cancel background tasks, stop the live subscription and save state."""
        # Flush the delayed save now; otherwise reloading the integration
        # in the middle of a print would lose the baseline.
        await super().async_shutdown()
        self.cancel_job_timers()
        if getattr(self, "_jobs_unsub", None):
            self._jobs_unsub()
            self._jobs_unsub = None
        if self._machine_timer is not None:
            self._machine_timer.cancel()
            self._machine_timer = None
        if self._power_task and not self._power_task.done():
            self._power_task.cancel()
        if self._filament_task and not self._filament_task.done():
            # waits until the end of the firmware's batch is on its way (_run_filament_batch)
            self._filament_task.cancel()
            await asyncio.wait([self._filament_task], timeout=5)
        if self._archive_task and not self._archive_task.done():
            self._archive_task.cancel()
        if self._webcam_task and not self._webcam_task.done():
            self._webcam_task.cancel()
        if self._layer_task and not self._layer_task.done():
            self._layer_task.cancel()
        if self._fw_task and not self._fw_task.done():
            self._fw_task.cancel()
        if self._backup_task and not self._backup_task.done():
            self._backup_task.cancel()
        await self.live.stop()
        if self._unsub_wake:
            self._unsub_wake()
            self._unsub_wake = None
        if self._unsub_action:
            self._unsub_action()
            self._unsub_action = None
        if getattr(self, "_unsub_html5", None):
            self._unsub_html5()
            self._unsub_html5 = None
        if self._unsub_smoke:
            self._unsub_smoke()
            self._unsub_smoke = None
        await self._store.async_save(self._stored())

    def _webcam_check(self) -> None:
        """Detect the cameras and the display mirror in the background (online again, images failing, nothing found yet)."""
        due = [cam for cam in (self.webcam, self.webcam2) if cam.due()]
        screen_due = self.screen.due()
        if not (due or screen_due) or (self._webcam_task and not self._webcam_task.done()):
            return

        async def run() -> None:
            changed = False
            for cam in due:
                before = (cam.mode, cam.rtsp_url)
                await cam.detect()
                changed = changed or (cam.mode, cam.rtsp_url) != before
            if screen_due:
                before = self.screen.size
                changed = changed or await self.screen.detect() != before
            if changed:
                self.async_update_listeners()

        self._webcam_task = self.hass.async_create_background_task(run(), "snapmaker_u1_card camera detection")

    def camera_entity(self) -> str | None:
        """Camera for notification images and the result photo: option, else the own entity."""
        if self.options.get(CONF_CAMERA):
            return self.options[CONF_CAMERA]
        if self.webcam.mode == "none":
            return None
        from homeassistant.helpers import entity_registry as er

        return er.async_get(self.hass).async_get_entity_id(
            "camera", DOMAIN, f"{self.config_entry.entry_id}_camera")

    def _save(self, delay: float = 1) -> None:
        self._saved_at = time.monotonic()
        self._store.async_delay_save(self._stored, delay)

    def _stored(self) -> dict[str, Any]:
        """Everything that is persisted in the entry's store."""
        return {
            **self._print_state, **self.spools.as_stored(),
            "queue": self.queue.as_stored(),
            "maintenance": self.maintenance.as_stored(),
            "print_hours": self._print_hours,
            "backup": self._backup,
            "maint_notified": self._maint_notified,
            "error_log": self.error_log,
            "shopping": self.shopping,
            "last_slots": {"slots": self._prev.slots, "preferences": self._prev.preferences,
                           "map_table": self._prev.map_table} if self._prev.slots else None,
            "firmware_latest": self.firmware.get("latest"),
            "live_notify": self._live_stored(),
            "mesh_log": self.mesh_log,
            **({"archive": self.archive.as_stored()} if self.archive else {}),
        }

    def _save_periodic(self) -> None:
        """Save running cost/duration roughly once a minute.

        async_delay_save debounces: calling it every 10 s with a 60 s delay
        postpones writing until the print ends. So only trigger it when the
        last save is long enough ago.
        """
        if time.monotonic() - getattr(self, "_saved_at", 0.0) >= 60:
            self._save()

    def request_files_refresh(self) -> None:
        self._force_files = True
        self._force_timelapses = True

    def note_print_started(self, filename: str) -> None:
        """Set the baseline right when we start a print, not at the next poll.

        Counters do not change while idle, so the last values are current.
        """
        self.auto_off_armed = None
        self._print_state, finished, changed = track_print(
            self._print_state, None, filename, self._read_counters(), time.time(),
            pending=True, price=self.energy_price,
        )
        if finished:
            self._finished(finished)
        if changed:
            self._save()

    # ── Polling ─────────────────────────────────────────────────────────────
    def _read_counters(self, switches: int | None = None) -> dict[str, float | None]:
        """Current tool change and energy meter readings."""
        counters = dict(self._counters)
        if switches is not None:
            counters["switches"] = switches
        sensor = self.options.get(CONF_ENERGY_SENSOR)
        st = self.hass.states.get(sensor) if sensor else None
        counters["energy"] = (
            energy_kwh(st.state, st.attributes.get(ATTR_UNIT_OF_MEASUREMENT)) if st else None
        )
        return counters

    async def _refresh_spools_offline(self) -> None:
        """2.4 (#17): Spoolman does not depend on the printer – keep it current while it is off."""
        if self.spools.enabled and self.spools.due(SPOOLMAN_INTERVAL_S):
            await self.spools.async_refresh()

    async def _read_boot_info(self) -> None:
        """Queries that are needed once per switching on: versions, cores, object list …

        2.7: one that fails is asked again (after 30 s, 1, 2, 5, then every 10 min).
        Before, a single hiccup in the first poll left out the machine values, the
        chamber heater and the pause reason until the printer had been off again.
        Everything but the object list is given up after BOOT_TRIES attempts (an
        older firmware may simply not offer it).
        """
        first = self._boot_tries == 0
        for step in [s for s in BOOT_STEPS if s in self._boot_todo]:
            try:
                if step == "firmware":
                    self.firmware["installed"] = await self.client.firmware_version()
                elif step == "cpu":
                    self._cpu_count = await self.client.cpu_count()
                elif step == "velocity":
                    await self._read_velocity_config()
                elif step == "components":
                    # Moonraker's own [spoolman] (paxx12 SpoolLink or by hand) books usage itself
                    comps = set(await self.client.components())
                    self.spools.components = comps
                    self.spools.external_booking = "spoolman" in comps
                elif step == "objects":
                    objects = await self.client.object_list()
                    self.chamber_heater = find_chamber_heater(objects, self._heater_limits)
                    if objects != self._objects:
                        self._objects = objects
                        self.live.extra = machine_subscription(objects)
                        self.hass.async_create_task(self.live.resubscribe(), f"{DOMAIN} resubscribe")
                elif step == "bespok3d":
                    # 2.7: its plugins live in a folder of the printer's configuration; its own
                    # service (port 4269) would need an approved token
                    self.firmware["bespok3d"] = "bespok3d" in await self.client.folders("config")
            except MoonrakerError as err:
                _LOGGER.debug("Query %s after switching on failed, again later: %s", step, err)
                continue
            self._boot_todo.discard(step)
        if first:
            await self._detect_paxx()  # has its own retry
        self._boot_tries += 1
        if self._boot_tries >= BOOT_TRIES:
            self._boot_todo &= {"objects"}
        self._boot_at = time.monotonic() + BOOT_RETRY_S[min(self._boot_tries, len(BOOT_RETRY_S)) - 1]

    async def _read_velocity_config(self) -> None:
        """2.6 (#32): the configured top speed – what quiet mode "normal" restores.

        2.7: the same answer has the limits of the chamber heater.
        """
        st = await self.client.query_objects("configfile", fields={"configfile": ("settings",)})
        settings = (st.get("configfile") or {}).get("settings") or {}
        self._heater_limits = heater_limits(settings)
        if self.chamber_heater and self._objects:  # read later than the object list (a retry)
            self.chamber_heater = find_chamber_heater(self._objects, self._heater_limits)
        vel = (settings.get("printer") or {}).get("max_velocity")
        if isinstance(vel, (int, float)) and vel > 0:
            self.velocity_config = float(vel)

    def _offline(self) -> U1Data:
        """Data snapshot while the printer is off: keep the last known values."""
        # Re-read firmware/cores after switching on (update on the printer)
        self._boot_todo = set(BOOT_STEPS)
        self._boot_at, self._boot_tries = 0.0, 0
        self._cpu_count = None
        prev = self._prev
        return U1Data(
            online=False, slots=prev.slots, preferences=prev.preferences,
            map_table=prev.map_table, files=prev.files or self._files,
            files_updated=prev.files_updated, tool_changes=None, print_state=None,
            prints=self._prints(), history=self._history(),
            timelapses=prev.timelapses or self._timelapses,
            spoolman=self._spoolman_data(prev.slots),
            queue=list(self.queue.jobs), stats=self._stats,
            maintenance=self._maintenance_status(None), print_hours=self._print_hours,
            archive=self._archive_data(), backup=self._backup_data(),
        )

    def _history(self) -> list[dict[str, Any]]:
        return list(self._print_state.get("history") or [])

    def _prints(self) -> dict[str, Any]:
        """Running, active and last print for entities and the card."""
        return {
            "current": print_progress(self._print_state, self._counters),
            "active": self._print_state.get("active"),
            "last": self._print_state.get("last"),
        }

    async def _async_update_data(self) -> U1Data:
        """One poll: printer status, print tracking and all periodic side tasks.

        Order matters: the print is tracked before files, timelapses and
        statistics are refreshed, so a print end is booked with the counters
        of this very poll.
        """
        # Switched off: do not even ask, otherwise every round hangs in a timeout.
        if self.power_is_off():
            self.auto_off_armed = None
            # 2.4.2 (#21): the idle clock only counts while the printer is online – switched on
            # again (plug button, app, power cut) it must not still hold the time from before
            self._reset_idle()
            self.webcam.reset()
            self.webcam2.reset()
            self.screen.reset()
            await self._refresh_spools_offline()
            self._prev = self._offline()
            return self._prev
        try:
            heater = self.chamber_heater
            status = await self.client.query_objects(
                # 2.5.0b3 (#22): defect_detection rides along in the same query (no extra request)
                "print_task_config", "purifier", "defect_detection",
                fields=self._with_machine_fields({
                    **({f"heater_generic {heater['name']}": ("temperature", "target", "power")} if heater else {}),
                    **({f"output_pin {heater['filter']}": ("value",)} if heater and heater.get("filter") else {}),
                    "filament_detect": ("info",),
                    "print_stats": ("state", "filename", "print_duration", "filament_used", "exception", "info"),
                    "exception_manager": ("exceptions",),
                    "toolhead": ("extruder",),
                    "virtual_sdcard": ("progress", "file_position"),
                    "heater_bed": ("temperature", "target"),
                    "gcode_move": ("extrude_factor",),
                    "bed_mesh": ("profile_name", "mesh_min", "mesh_max", "probed_matrix"),
                    **{name: (*SWITCH_FIELDS, "temperature", "target", "state", "nozzle_diameter", "nozzle_volume_type")
                       for name in EXTRUDER_OBJECTS},
                }),
            )
        except MoonrakerError as err:
            # Offline is not an integration error: the power switch must remain
            # usable while the printer is off.
            _LOGGER.debug("Printer not reachable: %s", err)
            self._reset_idle()  # 2.4.2 (#21): unreachable is not "idle", see above
            self.webcam.reset()
            self.webcam2.reset()
            self.screen.reset()
            await self._refresh_spools_offline()
            self._prev = self._offline()
            return self._prev

        ptc = status.get("print_task_config") or {}
        stats = status.get("print_stats") or {}
        print_state = stats.get("state")
        if self.live.connected and print_state:
            # Consistency check: do not leave a missed live update standing
            self.live.status.setdefault("print_stats", {})["state"] = print_state
        tool_changes = parse_tool_changes(status)
        self._counters = self._read_counters(tool_changes["total"] if tool_changes else None)

        self._print_state, finished, changed = track_print(
            self._print_state, print_state, stats.get("filename") or None,
            self._counters, time.time(), price=self.energy_price, stats=stats,
        )
        active = self._print_state.get("active")
        if active and not active.get("meta_done"):
            await self._enrich_active(active)
            self._check_spools(active, list(ptc.get("extruder_map_table") or []))
            changed = True
        if finished:
            self._finished(finished)
        if changed or finished:
            self._save()
        elif active:
            self._save_periodic()
        errors = collect_errors(status, stale=self._stale_exception(stats))
        self._update_errors(errors)
        paused = self._notify_transition(print_state, stats.get("filename"),
                                         self._pause_message(stats, print_state))
        self._alert_new(errors, print_state, skip=paused)
        vsd = status.get("virtual_sdcard") or {}
        self._print_events(stats, vsd)
        if print_state in ACTIVE_PRINT_STATES:
            # Time profile for remaining time and filament demand: once per print
            self.request_layers(print_state)

        temps = [
            float(t) for t in (
                (status.get(name) or {}).get("temperature")
                for name in (*EXTRUDER_OBJECTS, "heater_bed")
            ) if isinstance(t, (int, float))
        ]

        targets = [
            float(t) for t in (
                (status.get(name) or {}).get("target")
                for name in (*EXTRUDER_OBJECTS, "heater_bed")
            ) if isinstance(t, (int, float))
        ]

        slots = parse_slots(ptc, status.get("filament_detect"))
        nozzles = parse_nozzles(status)
        for slot in slots:
            idx = slot.get("index")
            slot["nozzle"] = nozzles[idx] if isinstance(idx, int) and idx < len(nozzles) else None
        data = U1Data(
            online=True,
            targets=targets,
            slots=slots,
            preferences=parse_preferences(ptc, status.get("defect_detection")),
            map_table=list(ptc.get("extruder_map_table") or [])[:8],
            tool_changes=tool_changes,
            print_state=print_state,
            temperatures=temps,
            prints=self._prints(),
            history=self._history(),
            errors=self._errors,
            queue=list(self.queue.jobs),
            active_head=head_index((status.get("toolhead") or {}).get("extruder")),
            progress=self._file_progress(status.get("virtual_sdcard") or {}),
            print_duration=stats.get("print_duration"),
            layer=(stats.get("info") or {}).get("current_layer") if isinstance(stats.get("info"), dict) else None,
            total_layers=(stats.get("info") or {}).get("total_layer") if isinstance(stats.get("info"), dict) else None,
            flow=parse_flow(status.get("gcode_move")),
            bed_mesh=parse_bed_mesh(status.get("bed_mesh")),
            purifier=parse_purifier(status.get("purifier")),
            head_states=parse_head_states(status),
            chamber=parse_chamber(status, self.chamber_heater),
        )
        self._poll_status = status
        self._track_mesh(data)
        await self._update_machine_extras(print_state)
        data.machine, data.machine_attrs = self._build_machine()
        if print_state in ACTIVE_PRINT_STATES:
            data.remaining = self._remaining(stats, vsd)
            if data.remaining is not None:
                data.eta = time.time() + data.remaining
                data.next_pause = self._next_pause(vsd, data.remaining)
            if print_state == "printing":
                data.runout = self._check_runout(vsd, data.remaining, ptc)
        self._live_tick(print_state, self._print_state.get("active"), data.progress, data.remaining,
                        data.layer, data.total_layers)
        self._webcam_check()
        self._check_bed_cool((status.get("heater_bed") or {}).get("temperature"), print_state)
        self._check_chamber_ready(data.chamber, data.purifier, data.machine.get("cavity_temp"))

        now = time.monotonic()
        # During a print nothing changes in timelapses and history
        # (both arrive with the print end, which triggers a poll anyway),
        # and new files usually come through the card (which reloads right away).
        # So ask rarely: the printer has more important things to do meanwhile.
        printing = print_state in ACTIVE_PRINT_STATES
        files_every = FILES_PRINTING_S if printing else FILES_INTERVAL.total_seconds()
        if self._force_files or now - self._files_at >= files_every:
            try:
                files = await self._load_files()
                if files != self._files:
                    self._print_state["files"] = files
                    self._save(30)
                self._files = files
                self._files_at = now
                self._force_files = False
                if not printing:
                    await self._repair_history_thumbs()
            except MoonrakerError as err:
                # The file list is secondary: keep the old state.
                _LOGGER.debug("File list not updated: %s", err)
        if self._force_timelapses or (not printing and now - self._timelapses_at >= TIMELAPSE_INTERVAL_S):
            try:
                timelapses = await self._load_timelapses()
                if timelapses != self._timelapses:
                    self._print_state["timelapses"] = timelapses
                    self._save(30)
                self._timelapses = timelapses
                self._timelapses_at = now
                self._force_timelapses = False
                self._start_archive(print_state)
            except MoonrakerError as err:
                _LOGGER.debug("Timelapses not updated: %s", err)
        await self._update_spools(data, ptc)
        await self._check_open_batch()
        data.files = self._files
        data.all_files = self._all_files
        data.files_updated = time.time() if self._files_at else None
        data.timelapses = self._timelapses
        if self._force_stats or (not printing and now - self._stats_at >= STATS_INTERVAL_S):
            await self._update_stats()
        if self._boot_todo and now >= self._boot_at:
            await self._read_boot_info()
        data.cpu_count = self._cpu_count
        data.stats = self._stats
        data.print_hours = self._print_hours
        data.maintenance = self._maintenance_status(data.tool_changes, data.purifier)
        self._check_maintenance_due(data.maintenance, printing)
        data.archive = self._archive_data()
        if not printing:
            self._start_backup()
            self._start_firmware_check()
        data.backup = self._backup_data()
        self._prev = data
        self._check_auto_off(data)
        self._check_idle_off(data)
        self._check_silent_mode(data)
        return data

