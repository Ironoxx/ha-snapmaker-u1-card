"""Power switch: switching on, clean shutdown, auto-off and idle-off."""

from __future__ import annotations

import asyncio
import logging
import time

from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event

from ..api import (
    MoonrakerConnectionError,
    MoonrakerError,
)
from ..const import (
    AUTO_OFF_TEMP_MIN,
    CONF_AUTO_OFF,
    CONF_AUTO_OFF_DELAY,
    CONF_AUTO_OFF_TEMP,
    CONF_SHUTDOWN_HOST,
    CONF_SMOKE,
    COOL_STALL_S,
    COOL_STEP,
    DEFAULT_AUTO_OFF_DELAY,
    DEFAULT_AUTO_OFF_TEMP,
    DEFAULT_SHUTDOWN_HOST,
    DOMAIN,
    IDLE_WARN_S,
    POWER_ON_TIMEOUT_S,
    SHUTDOWN_MAX_S,
    SHUTDOWN_SETTLE_S,
    idle_off_minutes,
)
from ..i18n import tr
from ..parsing import (
    ACTIVE_PRINT_STATES,
    EXTRUDER_OBJECTS,
)
from .data import U1Data
from .helpers import (
    BOOT_POLL_S,
    POLL_S,
)

_LOGGER = logging.getLogger(__name__)


class PowerMixin:
    """Power switch: switching on, clean shutdown, auto-off and idle-off."""

    @staticmethod
    def _klipper_busy(data: U1Data) -> bool:
        """Klipper is executing G-code outside a print (calibration, homing, a macro).

        idle_timeout reports "Printing" while commands run, also when print_stats
        stays standby; calibrations have phases without any heater target (e.g.
        waiting for a nozzle to cool), so the targets alone do not show them.
        """
        machine = data.machine or {}
        # 2.2: Snapmaker's machine state names it directly (calibration, loading, update …)
        if machine.get("machine_state") not in (None, "idle"):
            return True
        return str(machine.get("idle_timeout_state") or "").lower() == "printing"

    def _check_idle_off(self, data: U1Data) -> None:
        """Idle shutdown: x minutes without a print and without heating -> shut down, power off.

        The firmware only knows idle_timeout (heaters/motors off) but never
        powers off. Any heater with a target > 0 (e.g. preheating on the
        display) and any print resets the clock. 2.5.2: in minutes, so it also
        covers "switched on, but nothing was started"; IDLE_WARN_S before the
        shutdown a push notification with a "Keep on" button goes out (once).
        """
        minutes = idle_off_minutes(self.options)
        now = time.time()
        if minutes <= 0 or not self.power_switch or not data.online:
            self._reset_idle()
            return
        busy = (data.print_state in ACTIVE_PRINT_STATES or self._print_state.get("active")
                or any(t > 0 for t in data.targets) or self._klipper_busy(data)
                or self.filament_running  # 2.7: between two heads of a batch the printer is idle for a moment
                or self.shutting_down or self.powering_on)
        if busy or self._idle_since is None:
            self._reset_idle(now)
            return
        limit = minutes * 60
        idle = now - self._idle_since
        if idle >= limit:
            self._reset_idle()
            _LOGGER.info("Idle for %.0f min: switching the printer off", minutes)
            self.hass.async_create_task(self.async_power_off(reason="idle"), f"{DOMAIN} idle off")
            return
        # Warn only when the limit is clearly longer than the warning time itself
        if not self._idle_warned and limit > 2 * IDLE_WARN_S and idle >= limit - IDLE_WARN_S:
            self._idle_warned = True
            self._notify_idle_off(round(idle / 60), round((limit - idle) / 60))

    def _reset_idle(self, since: float | None = None) -> None:
        """Restart (or stop) the idle clock; a new warning may go out afterwards."""
        self._idle_since = since
        self._idle_warned = False

    def keep_on(self) -> None:
        """2.5.2: "Keep on" from the warning notification: the idle clock starts again."""
        if self._idle_since is not None:
            self._reset_idle(time.time())
            _LOGGER.info("Idle shutdown postponed from the notification")

    def _notify_idle_off(self, idle_min: int, left_min: int) -> None:
        """Push notification before the idle shutdown."""
        de = self.hass.config.language.lower().startswith("de")
        text = (f"Seit {idle_min} min kein Druck – Ausschalten in {left_min} min." if de
                else f"No print for {idle_min} min – switching off in {left_min} min.")
        self._notify("idle_off", {"text": text, "named": True, "no_image": True})

    def _check_auto_off(self, data: U1Data) -> None:
        """Auto-off after a print: wait for the delay and for all heaters to cool down.

        2.6: the limit is at least AUTO_OFF_TEMP_MIN (a stored 30 °C counts as 35 °C),
        and a cooling that has stalled for COOL_STALL_S counts as done – in a closed U1
        the nozzles can stay around 30 °C for hours. What it waits for is logged once.
        """
        if self.auto_off_armed is None or self.shutting_down:
            return
        if (
            data.print_state in ACTIVE_PRINT_STATES
            or self._print_state.get("active")
            or not self.options.get(CONF_AUTO_OFF)
        ):
            self._disarm_auto_off()
            return
        # A target > 0 means somebody is heating up (e.g. a start on the display
        # while print_stats still reports the old state).
        if any(t > 0 for t in data.targets):
            self._cool = None
            return
        # Calibration or a macro after the print: the delay starts again once it is done
        if self._klipper_busy(data) or self.filament_running:
            self.auto_off_armed = time.time()
            self._cool = None
            return
        delay = float(self.options.get(CONF_AUTO_OFF_DELAY, DEFAULT_AUTO_OFF_DELAY)) * 60
        limit = max(float(self.options.get(CONF_AUTO_OFF_TEMP, DEFAULT_AUTO_OFF_TEMP)), AUTO_OFF_TEMP_MIN)
        now = time.time()
        if now - self.auto_off_armed < delay:
            return
        if not data.temperatures:
            return
        hottest = max(data.temperatures)
        if hottest >= limit:
            if not self._cooling_stalled(hottest, now):
                self._log_auto_off_wait(f"heaters at {hottest:.0f} °C, limit {limit:.0f} °C")
                return
            _LOGGER.info("Auto-off: print finished, cooling stalled at %.0f °C (limit %.0f °C) for %d min",
                         hottest, limit, COOL_STALL_S // 60)
        else:
            _LOGGER.info("Auto-off: print finished, all heaters below %s °C", limit)
        self._disarm_auto_off()
        self.hass.async_create_task(self.async_power_off(reason="auto"))

    def _cooling_stalled(self, hottest: float, now: float) -> bool:
        """True once the hottest heater has not dropped by COOL_STEP for COOL_STALL_S."""
        if self._cool is None or hottest <= self._cool[0] - COOL_STEP:
            self._cool = (hottest, now)  # still cooling: new reference point
            return False
        return now - self._cool[1] >= COOL_STALL_S

    def _log_auto_off_wait(self, reason: str) -> None:
        """Log once per print what auto-off is waiting for (nothing was visible before)."""
        if not self._auto_off_logged:
            self._auto_off_logged = True
            _LOGGER.info("Auto-off waits: %s", reason)

    def _disarm_auto_off(self) -> None:
        self.auto_off_armed = None
        self._cool = None
        self._auto_off_logged = False

    # ── 2.6 (#36): smoke detectors ─────────────────────────────────────────
    def _start_smoke_watch(self) -> None:
        """Listen to the smoke detectors and the power switch (state changes, no polling)."""
        smoke = list(self.options.get(CONF_SMOKE) or [])
        if not smoke or not self.power_switch:
            return
        self._unsub_smoke = async_track_state_change_event(
            self.hass, [*smoke, self.power_switch], self._on_smoke_change)
        self._check_smoke()  # an alarm that is already on at start

    @callback
    def _on_smoke_change(self, _event: Event) -> None:
        self._check_smoke()

    def _check_smoke(self) -> None:
        """Alarm: switch the power off at once and keep it off while the alarm lasts.

        No clean shutdown first – with smoke every second counts, a running print is
        lost on purpose. The power switch is checked too: switched on during the alarm
        (by hand, an automation, auto-on) it goes off again.
        """
        alarm = next((e for e in self.options.get(CONF_SMOKE) or []
                      if (st := self.hass.states.get(e)) is not None and st.state == STATE_ON), None)
        new = alarm is not None and alarm != self.smoke_alarm
        self.smoke_alarm = alarm
        if alarm is None:
            return
        plug = self.hass.states.get(self.power_switch)
        if plug is not None and plug.state == STATE_OFF and not new:
            return
        if new:
            _LOGGER.warning("Smoke alarm from %s: switching the printer off", alarm)
            name = (st.name if (st := self.hass.states.get(alarm)) else alarm)
            de = self.hass.config.language.lower().startswith("de")
            self._notify("smoke", {"text": (f"Rauchmelder {name}: Drucker wurde sofort ausgeschaltet." if de
                                            else f"Smoke detector {name}: the printer was switched off at once."),
                                   "named": True, "no_image": True})
            self.hass.bus.async_fire(f"{DOMAIN}_smoke_off", {"entry_id": self.config_entry.entry_id, "sensor": alarm})
        if plug is None or plug.state != STATE_OFF:
            self.hass.async_create_task(self.hass.services.async_call(
                "homeassistant", "turn_off", {ATTR_ENTITY_ID: self.power_switch}, blocking=False),
                f"{DOMAIN} smoke off")
        self.async_update_listeners()

    # ── Power ───────────────────────────────────────────────────────────────
    async def async_power_on(self, wait: bool = False) -> None:
        """Switch on; with ``wait`` block until Klipper is ready."""
        if not self.power_switch:
            raise HomeAssistantError(tr(self.hass, "Kein Netzschalter eingerichtet.", "No power switch configured."))
        if self.shutting_down:
            raise HomeAssistantError(tr(self.hass, "Der Drucker fährt gerade herunter.", "The printer is shutting down."))
        if self.smoke_alarm:
            raise HomeAssistantError(tr(self.hass, "Rauchmelder-Alarm: Einschalten gesperrt.", "Smoke alarm: switching on is blocked."))
        await self.hass.services.async_call(
            "homeassistant", "turn_on", {ATTR_ENTITY_ID: self.power_switch}, blocking=True
        )
        self.async_update_listeners()
        if not wait:
            return
        self.powering_on = True
        self.async_update_listeners()
        try:
            async with asyncio.timeout(POWER_ON_TIMEOUT_S):
                while True:
                    try:
                        if await self.client.klippy_ready():
                            break
                    except MoonrakerError:
                        pass
                    await asyncio.sleep(BOOT_POLL_S)
        except TimeoutError as err:
            raise HomeAssistantError(tr(
                self.hass,
                f"Drucker nach {POWER_ON_TIMEOUT_S // 60} min noch nicht bereit.",
                f"Printer still not ready after {POWER_ON_TIMEOUT_S // 60} min.",
            )) from err
        finally:
            self.powering_on = False
        self.request_files_refresh()
        await self.async_refresh()

    def check_power_off(self, force: bool = False) -> None:
        """Refuse to switch off during a print.

        A running print also counts when the printer briefly does not answer
        (WiFi dropout): the last known state is what matters. ``force``
        overrides this for a crashed printer.
        """
        if not self.power_switch:
            raise HomeAssistantError(tr(self.hass, "Kein Netzschalter eingerichtet.", "No power switch configured."))
        if self.powering_on:
            raise HomeAssistantError(tr(self.hass, "Der Drucker startet gerade. Bitte warten.", "The printer is booting. Please wait."))
        data = self.data
        # Firmware update running: never cut the power, not even with force
        if data is not None and (data.machine or {}).get("machine_state") == "upgrading":
            raise HomeAssistantError(tr(
                self.hass, "Der Drucker installiert gerade ein Firmware-Update. Nicht ausschalten.",
                "The printer is installing a firmware update. Do not switch it off."))
        if force:
            return
        printing = (
            (data is not None and data.print_state in ACTIVE_PRINT_STATES)
            or self._last_state in ACTIVE_PRINT_STATES
            or bool(self._print_state.get("active"))
        )
        if printing:
            raise HomeAssistantError(tr(
                self.hass,
                "Der Drucker druckt gerade oder ein Druck wird gestartet. Druck erst beenden "
                "oder abbrechen. Bei einem abgestürzten Drucker: Dienst power_off mit force: true.",
                "The printer is printing or a print is starting. Finish or cancel the print "
                "first. For a crashed printer: service power_off with force: true.",
            ))

    async def async_power_off(self, reason: str = "user", force: bool = False) -> None:
        """Shut down cleanly first, then cut the power. Runs in the background."""
        self.check_power_off(force)
        if self.shutting_down:
            return
        self.shutting_down = True
        self.auto_off_armed = None
        self.async_update_listeners()
        self._power_task = asyncio.current_task()
        try:
            online = bool(self.data and self.data.online)
            # Ask before shutting down: machine.shutdown would otherwise also end a
            # print that was just started (e.g. on the display).
            if not force and online and await self._printing_now():
                self.last_shutdown = "aborted: print started"
                _LOGGER.warning("Switch-off aborted: the printer is printing or heating")
                return
            if online and self.options.get(CONF_SHUTDOWN_HOST, DEFAULT_SHUTDOWN_HOST):
                await self._shutdown_host()
            else:
                self.last_shutdown = "skipped"
            if not force and await self._printing_now():
                self.last_shutdown = "aborted: print started"
                _LOGGER.warning("Switch-off aborted: the printer is printing")
                return
            await self.hass.services.async_call(
                "homeassistant", "turn_off", {ATTR_ENTITY_ID: self.power_switch}, blocking=True
            )
            _LOGGER.info("Printer switched off (%s)", reason)
        finally:
            self.shutting_down = False
            self.async_update_listeners()

    async def _printing_now(self) -> bool:
        """Last safety check before switching off: printing, heating or running G-code?"""
        try:
            status = await self.client.query_objects(
                fields={"print_stats": ("state",), "idle_timeout": ("state",),
                        "machine_state_manager": ("main_state",), "heater_bed": ("target",),
                        **{name: ("target",) for name in EXTRUDER_OBJECTS}},
            )
        except MoonrakerError:
            return False  # shut down or unreachable
        if (status.get("print_stats") or {}).get("state") in ACTIVE_PRINT_STATES:
            return True
        if str((status.get("idle_timeout") or {}).get("state") or "").lower() == "printing":
            return True  # calibration or macro running
        main = (status.get("machine_state_manager") or {}).get("main_state")
        if isinstance(main, (int, float)) and not isinstance(main, bool) and main != 0:
            return True  # calibration, loading, firmware update …
        return any(
            isinstance(t, (int, float)) and t > 0
            for t in ((status.get(n) or {}).get("target") for n in (*EXTRUDER_OBJECTS, "heater_bed"))
        )

    async def _shutdown_host(self) -> None:
        """Send machine.shutdown and wait until the printer stops answering."""
        try:
            await self.client.rpc("machine.shutdown", response_timeout=10)
        except MoonrakerConnectionError:
            pass  # Connection dropped during shutdown: counts as accepted.
        except MoonrakerError as err:
            # Stock firmware: Moonraker calls "sudo systemctl poweroff". If that is
            # missing on the device, power is cut as with the rocker switch.
            # 2.5.1: expected on some firmware (e.g. paxx12) – warn once per run, then debug,
            # so every auto-off does not add a warning to the log. The self test shows it too.
            log = _LOGGER.debug if self._shutdown_warned else _LOGGER.warning
            self._shutdown_warned = True
            log("machine.shutdown refused (%s), switching off after %s s", err, SHUTDOWN_SETTLE_S)
            self.last_shutdown = f"refused: {err}"[:200]
            await asyncio.sleep(SHUTDOWN_SETTLE_S)
            return
        self.last_shutdown = "clean"
        deadline = time.monotonic() + SHUTDOWN_MAX_S
        while time.monotonic() < deadline:
            await asyncio.sleep(POLL_S)
            try:
                await self.client.klippy_ready()
            except MoonrakerError:
                break  # network is gone: the system is shutting down
        # The OS ends after the network; give the file system some time.
        await asyncio.sleep(SHUTDOWN_SETTLE_S)
