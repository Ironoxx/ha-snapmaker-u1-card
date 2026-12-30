"""Statistics, maintenance, self test, firmware check and config backup."""

from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Any

import aiohttp
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .. import resource
from ..api import (
    MoonrakerError,
)
from ..archive import ARCHIVE_DIR, media_root
from ..backup import backup_config, list_snapshots
from ..browser_push import is_browser
from ..chat_push import is_chat
from ..const import (
    BACKUP_DIR,
    CONF_ARCHIVE,
    CONF_BACKUP,
    CONF_ENERGY_SENSOR,
    CONF_MAINTENANCE,
    CONF_MAINTENANCE_MONTHS,
    CONF_NOTIFY,
    CONF_NOTIFY2,
    CONF_POWER_SENSOR,
    CONF_POWER_SWITCH,
    DEFAULT_ARCHIVE,
    DEFAULT_BACKUP,
    DOMAIN,
    FIRMWARE_CHECK_S,
    FIRMWARE_REPOS,
    PAXX_REPO,
)
from ..i18n import tr
from ..stats import (
    MAINTENANCE_ITEMS,
    build_stats,
    maintenance_label,
    merge_material_years,
)

# 2.4.0b4 self test: free space counts as low below 2 GB or below 10 %
DISK_LOW_BYTES = 2e9
DISK_LOW_SHARE = 0.10
from .helpers import (
    latest_release,
    moonraker_entries_for,
    parse_firmware_config,
    version_tuple,
)

_LOGGER = logging.getLogger(__name__)


class UpkeepMixin:
    """Statistics, maintenance, self test, firmware check and config backup."""

    # ── Statistics and maintenance ─────────────────────────────────────────
    async def _update_stats(self) -> None:
        """Rebuild statistics and print hours from Moonraker's history."""
        self._stats_at = time.monotonic()
        self._force_stats = False
        try:
            jobs = await self.client.history()
            totals = await self.client.history_totals()
            self._job_totals = totals
        except MoonrakerError as err:
            _LOGGER.debug("Print history not readable: %s", err)
            return
        hist = [{**h, "ended": h.get("ended")} for h in self._history()]
        self._stats = build_stats(jobs, hist, time.time(), dt_util.get_default_time_zone(),
                                  prices=self.filament_prices)
        # 2.5: yearly material tables survive a cleared printer history (stored with the state)
        stored = self._print_state.get("material_years")
        merged = merge_material_years(self._stats.get("material_years") or {}, stored)
        self._stats["material_years"] = merged
        if merged != stored:
            self._print_state = {**self._print_state, "material_years": merged}
            self._save()
        seconds = totals.get("total_print_time")
        if isinstance(seconds, (int, float)):
            self._print_hours = round(float(seconds) / 3600, 2)
            self._stats["totals"]["hours_total"] = self._print_hours
            if self.maintenance.baseline(self._print_hours, time.time()):
                self._save()

    def _maintenance_status(self, tool_changes: dict[str, Any] | None,
                            cover: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Maintenance items plus the firmware's tool changer counter.

        The air filter item only appears once a top cover was seen (it has the filter).
        """
        filter_hours = None
        if cover and cover.get("present"):
            self._cover_seen = True
            filter_hours = cover.get("filter_hours")
            if self.maintenance.baseline(None, time.time(), filter_hours):
                self._save()
        items = self.maintenance.status(self._print_hours, self.options.get(CONF_MAINTENANCE) or {},
                                        self.options.get(CONF_MAINTENANCE_MONTHS) or {}, time.time(),
                                        has_filter=getattr(self, "_cover_seen", False), filter_hours=filter_hours)
        if tool_changes:
            worst = max((h.get("since_maintenance") or 0 for h in tool_changes.get("heads") or []), default=0)
            limit = tool_changes.get("maintenance_threshold") or 0
            if limit:
                items.append({
                    "key": "tool_changer", "interval": limit, "used": worst,
                    "remaining": limit - worst, "progress": round(min(worst / limit, 9.99) * 100),
                    "due": worst >= limit, "firmware": True,
                })
        return items

    def _check_maintenance_due(self, items: list[dict[str, Any]], printing: bool) -> None:
        """Push once when maintenance items become due; not in the middle of a print.

        Remembered across restarts (``maint_notified``); an item that is done
        again (not due any more) can notify again next time.
        """
        due = {m["key"] for m in items if m.get("due")}
        notified = set(self._maint_notified)
        if notified - due:
            self._maint_notified = sorted(notified & due)
            self._save(30)
        new = sorted(due - notified)
        if not new or printing:
            return
        labels = [maintenance_label(k, self.hass.config.language) for k in new]
        self._notify("maintenance", {"name": "Snapmaker U1", "text": "\n".join(labels), "no_image": True})
        self._maint_notified = sorted(notified | set(new))
        self._save(30)

    def mark_maintenance(self, key: str) -> None:
        """Service: mark a maintenance item as done now."""
        if key not in MAINTENANCE_ITEMS:
            raise HomeAssistantError(tr(self.hass, "Unbekannter Wartungspunkt: {key}", "Unknown maintenance item: {key}", key=key))
        cover = (self.data or self._prev).purifier or {}
        self.maintenance.mark_done(key, self._print_hours, time.time(),
                                   cover.get("filter_hours") if cover.get("present") else None)
        self._save()
        if self.data is not None:
            self.data.maintenance = self._maintenance_status(self.data.tool_changes, self.data.purifier)
            self.async_update_listeners()


    # ── Self test ──────────────────────────────────────────────────────────
    async def async_self_test(self, language: str | None = None) -> dict[str, Any]:
        """Check everything the integration needs; returns a list of results.

        ok: True = fine, False = error, None = note (optional/missing).
        """
        lang = language or self.hass.config.language

        def t(de: str, en: str, **values: Any) -> str:
            return tr(lang, de, en, **values)

        paxx = self.firmware.get("variant") == "paxx12"
        checks: list[dict[str, Any]] = []

        def add(key: str, ok: bool | None, detail: str) -> None:
            checks.append({"key": key, "ok": ok, "detail": detail})

        # printer and Klipper
        try:
            ready = await self.client.klippy_ready()
            add("printer", ready, t("Moonraker erreichbar, Klipper bereit", "Moonraker reachable, Klipper ready")
                if ready else t("Moonraker erreichbar, Klipper nicht bereit", "Moonraker reachable, Klipper not ready"))
        except MoonrakerError as err:
            off = self.power_is_off()
            add("printer", None if off else False,
                t("Drucker ist ausgeschaltet", "Printer is switched off") if off else str(err))
        add("live", True if self.live.connected else None,
            t("Live-Verbindung steht", "Live connection up") if self.live.connected
            else t("Live-Verbindung getrennt, Abfrage alle 10 s", "Live connection down, polling every 10 s"))
        ver = self.firmware.get("installed")
        latest = (self.firmware.get("latest") or {}).get("version")
        add("firmware", None if latest and ver and version_tuple(latest) > version_tuple(ver) else (True if ver else None),
            f"{t('Installiert', 'Installed')} {ver or '?'}"
            + (f", {t('neueste', 'latest')} {latest}" if latest else ""))
        # 2.2: which firmware (paxx12 Extended Firmware or stock)
        if self.firmware.get("variant") == "paxx12":
            paxx = self.firmware.get("paxx") or {}
            note = {"login": t("Version unbekannt: Firmware-Config braucht eine Anmeldung (Fluidd)",
                               "Version unknown: Firmware Config needs a login (Fluidd)"),
                    "service_off": t("Version unbekannt: Firmware-Config-Dienst aus (Advanced Mode einschalten)",
                                     "Version unknown: Firmware Config service off (enable Advanced Mode)")}.get(paxx.get("note"))
            add("paxx12", True, t("paxx12 Extended Firmware erkannt", "paxx12 Extended Firmware detected")
                + (f": {paxx['version']}" if paxx.get("version") else "")
                + (f" ({t('Basis', 'base')} {paxx['base']})" if paxx.get("base") else "")
                + (f" – {note}" if note else ""))
        elif self.firmware.get("variant") == "stock":
            add("paxx12", None, t("Snapmaker-Firmware (Stock), keine paxx12 Extended Firmware",
                                  "Snapmaker firmware (stock), no paxx12 Extended Firmware"))
        # 2.7: Bespok3d runs next to the stock firmware; name what the integration uses of it
        if self.firmware.get("bespok3d"):
            used = [name for name, there in (
                (t("Display", "screen"), self.screen.size), ("Spoolman", self.spools.helper),
                (t("Kammerheizung", "chamber heater"), self.chamber_heater)) if there]
            add("bespok3d", True, t("Bespok3d erkannt", "Bespok3d detected")
                + (t(", genutzt: {used}", ", in use: {used}", used=', '.join(used)) if used else ""))
        try:
            space = await self.client.rpc("server.files.get_userdata_space", response_timeout=10)
            free = (space or {}).get("free_space")
            if isinstance(free, (int, float)):
                add("storage", free >= 500, t("{free} MiB frei", "{free} MiB free", free=f"{free:.0f}"))
        except MoonrakerError:
            pass
        # Printer values come only from the integration (2.0). 2.5.0b3 (#23): the Moonraker
        # integration is no longer read at all; only an entry for THIS printer (same address)
        # is mentioned – it polls the U1 a second time. Other Klipper printers in it never count.
        own = bool(self.data and self.data.machine)
        same = moonraker_entries_for(self.hass, self.client.host)
        if not own:
            add("moonraker_integration", False,
                t("Keine Druckerwerte: Drucker nicht erreichbar", "No printer values: printer not reachable"))
        elif same:
            add("moonraker_integration", None, t(
                "Werte direkt vom Drucker. Die Moonraker-Integration fragt diesen U1 zusätzlich ab – für die "
                "Karte nicht nötig; nur entfernen, wenn du ihre Entitäten nicht selbst nutzt",
                "Values straight from the printer. The Moonraker integration polls this U1 as well – not "
                "needed for the card; only remove it if you do not use its entities yourself"))
        else:
            add("moonraker_integration", True, t("Werte direkt vom Drucker – Moonraker-Integration nicht nötig",
                                                 "Values straight from the printer – Moonraker integration not needed"))
        # 2.4: other cards called "snapmaker-u1-card" (kbaker827's integration, sergey08's card)
        foreign = await resource.async_check_conflict(self.hass)
        if foreign:
            names = ", ".join(foreign)
            add("card_conflict", False, t(
                "Kartennamen kollidieren mit {names}: beide heißen custom:snapmaker-u1-card. "
                "Für diese Karte type: {card_type} verwenden.",
                "Card names collide with {names}: both are called custom:snapmaker-u1-card. "
                "Use type: {card_type} for this card.", names=names, card_type=resource.OWN_CARD_TYPE))
        # camera: detection of the own camera entity, then an image from the camera in use
        mode = self.webcam.mode
        mode_text = {
            "live": t("Livestream", "live stream"),
            "still": t("Standbilder (Snapshot)", "still images (snapshot)"),
            "wake": t("Standbilder, Stock-Firmware (wird geweckt)", "still images, stock firmware (woken up)"),
            "none": t("keine Kamera gefunden", "no camera found"),
        }.get(mode, t("noch nicht erkannt", "not detected yet"))
        why = f" – Stream: {self.webcam.stream_error}" if mode != "live" and self.webcam.stream_error else ""
        add("camera_detect", mode in ("live", "still", "wake") or (None if mode == "unknown" else False),
            t("Kamera erkannt: {mode_text}{why}", "Camera detected: {mode_text}{why}", mode_text=mode_text, why=why))
        rtsp = self.webcam.rtsp_url
        add("camera_rtsp", True if rtsp else None,
            t("RTSP: {rtsp} (Home Assistant streamt H.264 selbst)", "RTSP: {rtsp} (Home Assistant streams H.264 itself)", rtsp=rtsp)
            if rtsp else (t("RTSP aus (in /firmware-config/ einschaltbar)", "RTSP off (can be enabled in /firmware-config/)")
                          if paxx else t("RTSP aus (gibt es mit der paxx12 Extended Firmware)",
                                         "RTSP off (available with the paxx12 Extended Firmware)")))
        if self.webcam2.mode in ("live", "still"):
            add("camera2", True, t("Zweite Kamera (USB) gefunden", "Second camera (USB) found")
                + (f", RTSP {self.webcam2.rtsp_url}" if self.webcam2.rtsp_url else ""))
        camera = self.camera_entity()
        if not camera:
            add("camera", None, t("Keine Kamera (Bild in Push und Ergebnisfoto fehlen)",
                                  "No camera (no image in push and no result photo)"))
        else:
            try:
                from homeassistant.components.camera import async_get_image

                img = await async_get_image(self.hass, camera, timeout=10)
                add("camera", True, t("{camera}: Bild {kb} kB", "{camera}: image {kb} kB", camera=camera, kb=len(img.content) // 1024))
            except (HomeAssistantError, ImportError) as err:
                add("camera", False, f"{camera}: {err}")
        # power
        for key, conf, label in (("power_switch", CONF_POWER_SWITCH, t("Netzschalter", "Power switch")),
                                 ("energy", CONF_ENERGY_SENSOR, t("Energiezähler", "Energy meter"))):
            entity = self.options.get(conf)
            if not entity:
                add(key, None, t("{label}: nicht eingerichtet", "{label}: not set up", label=label))
                continue
            st = self.hass.states.get(entity)
            good = st is not None and st.state not in ("unavailable", "unknown")
            add(key, good, f"{label}: {entity} = {st.state if st else t('fehlt', 'missing')}")
        price, source = self.energy_price_source
        label = t("Strompreis", "Energy price")
        if source is None:
            add("price", None, t("{label}: nicht eingerichtet (Entität, fester Preis oder Energie-Dashboard)",
                                 "{label}: not set up (entity, fixed price or energy dashboard)", label=label))
        else:
            fixed = t("fester Preis", "fixed price")
            if source.startswith("energy:"):
                inner = source.removeprefix("energy:")
                where = t("Energie-Dashboard", "energy dashboard") + f" ({fixed if inner == 'fixed' else inner})"
            else:
                where = fixed if source == "fixed" else source
            value = f"{price:.4f}".rstrip("0").rstrip(".") + "/kWh" if price is not None else t("fehlt", "missing")
            add("price", price is not None, f"{label}: {where} = {value}")
        # notifications
        targets = list(self.options.get(CONF_NOTIFY) or [])
        targets += [x for x in self.options.get(CONF_NOTIFY2) or [] if x not in targets]
        if not targets:
            add("notify", None, t("Keine Benachrichtigung eingerichtet", "No notifications set up"))
        for target in targets:
            name = str(target).removeprefix("notify.")
            # 2.7: a browser (HTML5 notify entity) is no notify service of its own
            browser = is_browser(self.hass, name)
            there = browser or is_chat(self.hass, name) or self.hass.services.has_service("notify", name)
            add("notify", there, f"notify.{name}" + (t(" (Browser)", " (browser)") if browser else "")
                + ("" if there else t(" fehlt", " missing")))
        # Spoolman
        if self.spools.enabled:
            await self.spools.async_refresh()
            okay = self.spools.online  # async_refresh returns "state changed", not reachability
            add("spoolman", okay, t("Spoolman: {count} Spulen", "Spoolman: {count} spools", count=len(self.spools.spools))
                if okay else t("Spoolman nicht erreichbar ({url}): {err}",
                               "Spoolman unreachable ({url}): {err}", url=self.spools.client.url, err=self.spools.error or '?'))
            mgr = self.spools
            if mgr.external_booking and not mgr.printer_keeps:
                detail = t("Moonraker hat Spoolman, aber ohne SpoolLink: Moonraker bucht nur seine aktive Spule ab, "
                           "die übrigen Spulen bucht die Integration nach dem Druck",
                           "Moonraker has Spoolman but no SpoolLink: it only books its active spool, the integration "
                           "books the other spools after the print")
                if not mgr.deduct:
                    detail += t(" (Abbuchen ist in den Einstellungen aus)", " (booking is off in the settings)")
                detail += (t(". Für Live-Abbuchung aller Köpfe SpoolLink in /firmware-config/ einschalten",
                             ". For live booking of all heads enable SpoolLink in /firmware-config/") if paxx
                           else t(". Live-Abbuchung aller Köpfe gibt es mit SpoolLink der paxx12 Extended Firmware "
                                  "oder dem Spoolman-Plugin von Bespok3d",
                                  ". Live booking of all heads comes with SpoolLink of the paxx12 Extended Firmware "
                                  "or Bespok3d's Spoolman plugin"))
            elif mgr.external_booking:
                detail = t("Verbrauch bucht Moonraker (Spoolman im Drucker aktiv), die Integration bucht nicht doppelt",
                           "Moonraker books usage (Spoolman on the printer), the integration does not book twice")
            elif mgr.deduct:
                detail = t("Verbrauch bucht die Integration nach jedem Druck",
                           "The integration books usage after every print")
            else:
                detail = t("Verbrauch wird nicht abgebucht", "Usage is not booked")
            if mgr.spoollink:
                detail += t("; Spule je Kopf vom Drucker (SpoolLink)", "; spool per head from the printer (SpoolLink)")
            elif mgr.helper:
                detail += t("; Spule je Kopf vom Drucker (Spoolman-Plugin von Bespok3d)",
                            "; spool per head from the printer (Bespok3d's Spoolman plugin)")
            add("spoolman_booking", True if (mgr.external_booking or mgr.deduct) else None, detail)
        # Assist
        sentences = Path(self.hass.config.path("custom_sentences", "de", f"{DOMAIN}.yaml"))
        exists = await self.hass.async_add_executor_job(sentences.exists)
        add("assist", True if exists else None, t("Sätze für Assist vorhanden", "Assist sentences present") if exists
            else t("Keine Sätze für Assist (wird beim nächsten Start angelegt)", "No Assist sentences (created on next start)"))
        # timelapse backup
        if self.archive is not None:
            folder = self.archive.folder

            def _writable() -> bool:
                folder.mkdir(parents=True, exist_ok=True)
                probe = folder / ".su1_probe"
                probe.write_text("ok")
                probe.unlink()
                return True

            try:
                await self.hass.async_add_executor_job(_writable)
                add("media", True, t("Medienordner beschreibbar: {folder}", "Media folder writable: {folder}", folder=folder))
            except OSError as err:
                add("media", False, f"{folder}: {err}")
        await self._self_test_more(add, t, paxx)
        ok = all(c["ok"] is not False for c in checks)
        return {"ok": ok, "time": dt_util.now().isoformat(), "checks": checks}

    async def _self_test_more(self, add: Any, t: Any, paxx: bool) -> None:
        """2.4: power meter, Spoolman per head, paxx12 health, printer clock,
        maintenance due, status light blueprint."""
        # power meter (the power switch is checked once above, with "not set up")
        meter = self.options.get(CONF_POWER_SENSOR)
        if meter:
            st = self.hass.states.get(meter)
            try:
                value = float(st.state) if st else None
            except ValueError:
                value = None
            add("power_meter", True if value is not None else None,
                t("Leistungsmesser {meter} fehlt", "Power meter {meter} missing", meter=meter) if st is None
                else t("Leistungsmesser {meter}: {state}", "Power meter {meter}: {state}", meter=meter,
                       state=f"{st.state} {st.attributes.get('unit_of_measurement', '')}".strip()) if value is not None
                else t("Leistungsmesser {meter} liefert keinen Wert ({state})",
                       "Power meter {meter} has no value ({state})", meter=meter, state=st.state))
        # Spoolman per head: a spool on every loaded head, material matching
        if self.spools.enabled and self.spools.online and self.data:
            missing, wrong = [], []
            for slot in self.data.slots or []:
                if not slot.get("loaded"):
                    continue
                info = self.spools.slot_info(slot["index"])
                if not info:
                    missing.append(str(slot["index"] + 1))
                    continue
                mat = str(info.get("material") or "").upper()
                typ = str(slot.get("type") or "").upper()
                if mat and typ and not (mat.startswith(typ) or typ.startswith(mat)):
                    wrong.append(f"{slot['index'] + 1} ({typ} ≠ {mat})")
            if missing or wrong:
                notes = []
                if missing:
                    notes.append(t("Ohne Spule: Kopf {heads}.", "No spool: head {heads}.", heads=", ".join(missing)))
                if wrong:
                    notes.append(t("Material passt nicht: Kopf {heads}", "Material differs: head {heads}",
                                   heads=", ".join(wrong)))
                add("spoolman_heads", None, " ".join(notes))
            else:
                add("spoolman_heads", True, t("Jeder geladene Kopf hat eine passende Spule",
                                              "Every loaded head has a matching spool"))
        # paxx12: WLAN signal and eMMC wear
        if paxx and self.data:
            m = self.data.machine or {}
            wifi, wear, eol = m.get("wifi_signal"), m.get("emmc_life_used"), m.get("emmc_pre_eol")
            if wifi is not None or wear is not None:
                weak = isinstance(wifi, (int, float)) and wifi < -75
                worn = eol in ("warning", "urgent") or (isinstance(wear, (int, float)) and wear >= 80)
                parts = []
                if wifi is not None:
                    parts.append(f"WLAN {wifi} dBm" + (t(" (schwach)", " (weak)") if weak else ""))
                if wear is not None:
                    parts.append(t("eMMC {wear} % verbraucht", "eMMC {wear} % used", wear=wear)
                                 + (t(" – Speicher altert", " – storage is wearing out") if worn else ""))
                add("paxx12_health", False if eol == "urgent" else (None if weak or worn else True), " · ".join(parts))
        # printer clock against Home Assistant (end times, history)
        try:
            when = await self.client.server_time()
        except MoonrakerError:
            when = None
        if when is not None:
            diff = abs((dt_util.utcnow() - when).total_seconds())
            add("clock", True if diff < 120 else None,
                t("Uhr des Druckers weicht {s} s von Home Assistant ab", "Printer clock differs by {s} s from Home Assistant", s=round(diff))
                if diff >= 120 else t("Uhr des Druckers stimmt mit Home Assistant überein", "Printer clock matches Home Assistant"))
        # maintenance due
        due = [i for i in (self.data.maintenance if self.data else None) or [] if i.get("due")]
        if due:
            add("maintenance", None, t("Wartung fällig: {items}",
                                       "Maintenance due: {items}", items=', '.join(str(i.get('label') or i.get('key')) for i in due)))
        # status light blueprint: installed, used?
        from homeassistant.components.automation import automations_with_blueprint

        path = f"{DOMAIN}/status_light.yaml"
        installed = await self.hass.async_add_executor_job(
            Path(self.hass.config.path("blueprints", "automation", path)).exists)
        used = automations_with_blueprint(self.hass, path) if installed else []
        add("blueprint", True if used else None,
            t("Status-Licht-Blueprint in {count} Automation(en) genutzt", "Status light blueprint used in {count} automation(s)", count=len(used))
            if used else t("Status-Licht-Blueprint installiert, noch keine Automation daraus", "Status light blueprint installed, no automation from it yet")
            if installed else t("Status-Licht-Blueprint nicht installiert", "Status light blueprint not installed"))
        await self._self_test_disk(add, t)

    async def _self_test_disk(self, add: Any, t: Any) -> None:
        """2.4.0b4: free space – Home Assistant's media folder (timelapse backup) and the printer.

        Asked only here (self test), not on every update. Low = less than 2 GB or
        less than 10 % free; the backup and new prints then fail sooner or later.
        """
        def low(free: float, total: float) -> bool:
            return free < DISK_LOW_BYTES or (total > 0 and free / total < DISK_LOW_SHARE)

        def gb(value: float) -> str:
            return f"{value / 1e9:.1f} GB"

        if self.options.get(CONF_ARCHIVE, DEFAULT_ARCHIVE):
            folder = media_root(dict(self.hass.config.media_dirs), self.hass.config.config_dir) / ARCHIVE_DIR

            def usage() -> Any:
                path = folder
                while not path.exists() and path != path.parent:
                    path = path.parent  # the backup folder may not exist yet
                return shutil.disk_usage(path)

            try:
                du = await self.hass.async_add_executor_job(usage)
                bad = low(du.free, du.total)
                add("disk_media", not bad,
                    t("Medienordner: {free} frei von {total}", "Media folder: {free} free of {total}",
                      free=gb(du.free), total=gb(du.total))
                    + (t(" – knapp für Zeitraffer-Sicherungen", " – low for timelapse backups") if bad else ""))
            except OSError as err:
                add("disk_media", None, t("Medienordner nicht prüfbar: {err}", "Media folder not checkable: {err}", err=err))
        if self.data is not None and self.data.online:
            try:
                du = await self.client.disk_usage("gcodes")
            except MoonrakerError:
                du = {}
            free, total = du.get("free"), du.get("total")
            if isinstance(free, (int, float)) and isinstance(total, (int, float)):
                bad = low(free, total)
                add("disk_printer", not bad,
                    t("Speicher im Drucker: {free} frei von {total}", "Printer storage: {free} free of {total}",
                      free=gb(free), total=gb(total))
                    + (t(" – bitte alte Dateien/Zeitraffer löschen", " – please delete old files/timelapses") if bad else ""))


    # ── paxx12 Extended Firmware (2.2) ─────────────────────────────────────
    async def _detect_paxx(self) -> None:
        """Which firmware runs: paxx12 Extended Firmware (its /firmware-config/) or stock.

        Stores ``firmware["variant"]`` (paxx12 | stock) and, with paxx12, its version,
        Snapmaker base, profile and active slot. Runs once per connection.

        2.7: a 502/503/504 or a timeout is often only temporary (the service is still
        starting after a boot, paxx12 #981). Then the known version stays and the check
        runs again later (1, 2, 5, 10, then every 15 minutes) instead of stopping with
        "service off" until the next restart.
        """
        try:
            code, status = await self.client.firmware_config()
        except MoonrakerError as err:
            _LOGGER.debug("paxx12 check: %s", err)
            code, status = None, None
        if code == 200 and isinstance(status, dict):
            info = parse_firmware_config(status)
            self._paxx_retry_at, self._paxx_retries = 0.0, 0
        elif code in (401, 403):
            # the page exists, but needs a login
            info = {"variant": "paxx12", "note": "login"}
            self._paxx_retry_at, self._paxx_retries = 0.0, 0
        elif code is None or code in (502, 503, 504):
            delays = (60, 120, 300, 600, 900)
            self._paxx_retry_at = time.monotonic() + delays[min(self._paxx_retries, len(delays) - 1)]
            self._paxx_retries += 1
            if code is None:
                # not reachable: leave everything as it is
                return
            if self.firmware.get("variant") == "paxx12" and (self.firmware.get("paxx") or {}).get("version"):
                _LOGGER.debug("paxx12 check: HTTP %s, keeping %s, again later", code, self.firmware["paxx"]["version"])
                return
            # the page exists, its service does not answer (yet) – advanced mode off or still starting
            info = {"variant": "paxx12", "note": "service_off"}
        else:
            info = {"variant": "stock"}
            self._paxx_retry_at, self._paxx_retries = 0.0, 0
        changed = info.get("variant") != self.firmware.get("variant") or info.get("version") != self.firmware.get("paxx", {}).get("version")
        self.firmware["variant"] = info.pop("variant")
        self.firmware["paxx"] = info if self.firmware["variant"] == "paxx12" else {}
        if changed:
            _LOGGER.info("Firmware: %s %s", self.firmware["variant"], self.firmware["paxx"].get("version") or "")
            # a different firmware: look up its latest release right away
            self.firmware.setdefault("latest", {})
            if isinstance(self.firmware.get("latest"), dict):
                self.firmware["latest"]["checked"] = 0

    # ── Firmware check ─────────────────────────────────────────────────────
    def _start_firmware_check(self) -> None:
        """Check for new firmware in the background, at most once a day."""
        latest = self.firmware.get("latest") or {}
        if self._fw_task and not self._fw_task.done():
            return
        if time.time() - float(latest.get("checked") or 0) < FIRMWARE_CHECK_S:
            return
        self._fw_task = self.hass.async_create_background_task(
            self.async_check_firmware(), f"{DOMAIN} firmware check"
        )

    async def async_check_firmware(self) -> dict[str, Any] | None:
        """Latest firmware from Snapmaker's release commits (GitHub, no login).

        2.2: with paxx12 also its latest release (GitHub releases of the extended firmware).
        """
        session = async_get_clientsession(self.hass)
        if self.firmware.get("variant") == "paxx12":
            try:
                async with session.get(
                    f"https://api.github.com/repos/{PAXX_REPO}/releases/latest",
                    headers={"Accept": "application/vnd.github+json"}, timeout=aiohttp.ClientTimeout(total=20),
                ) as resp:
                    rel = await resp.json() if resp.status == 200 else None
                if isinstance(rel, dict) and rel.get("tag_name"):
                    self.firmware["paxx_latest"] = {
                        "version": str(rel["tag_name"]).lstrip("v"), "url": rel.get("html_url"),
                        "date": rel.get("published_at")}
            except Exception as err:  # noqa: BLE001 - the check is an extra
                _LOGGER.debug("paxx12 release check: %s", err)
        best: dict[str, Any] | None = None
        for repo in FIRMWARE_REPOS:
            try:
                async with session.get(
                    f"https://api.github.com/repos/{repo}/commits", params={"per_page": "50"},
                    headers={"Accept": "application/vnd.github+json"}, timeout=aiohttp.ClientTimeout(total=20),
                ) as resp:
                    if resp.status != 200:
                        continue
                    commits = await resp.json()
            except Exception as err:  # noqa: BLE001 - the check is an extra
                _LOGGER.debug("Firmware check %s: %s", repo, err)
                continue
            found = latest_release(commits)
            if found and (best is None or version_tuple(found["version"]) > version_tuple(best["version"])):
                best = found
        prev = self.firmware.get("latest") or {}
        # Without a result (offline, rate limit) retry in an hour
        checked = time.time() if best else time.time() - FIRMWARE_CHECK_S + 3600
        self.firmware["latest"] = {**(best or {k: prev.get(k) for k in ("version", "url", "date")}),
                                   "checked": checked}
        self._save()
        self.async_update_listeners()
        return best

    # ── Config backup (backup.py) ──────────────────────────────────────────
    @property
    def backup_folder(self) -> Path:
        return Path(self.hass.config.path(BACKUP_DIR)) / self.client.host.replace(":", "_")

    def _backup_data(self) -> dict[str, Any] | None:
        """Config backup status for the card (None if never enabled)."""
        if not self.options.get(CONF_BACKUP, DEFAULT_BACKUP) and not self._backup:
            return None
        return {"enabled": bool(self.options.get(CONF_BACKUP, DEFAULT_BACKUP)),
                **{k: self._backup.get(k) for k in ("snapshot", "saved_at", "checked_at", "status", "files")},
                "folder": f"{BACKUP_DIR}/{self.backup_folder.name}"}

    def _start_backup(self) -> None:
        """Start the daily config backup in the background when due."""
        if not self.options.get(CONF_BACKUP, DEFAULT_BACKUP):
            return
        if self._backup_task and not self._backup_task.done():
            return
        if time.time() - float(self._backup.get("checked_at") or 0) < 86400:
            return
        self._backup_task = self.hass.async_create_background_task(
            self.async_backup_config(), f"{DOMAIN} config backup"
        )

    async def async_backup_config(self) -> dict[str, Any]:
        """Service: back up the printer configuration now."""
        try:
            result = await backup_config(self.hass, self.client, self.backup_folder, self._backup.get("digest"))
        except MoonrakerError as err:
            _LOGGER.debug("Config backup failed: %s", err)
            self._backup = {**self._backup, "checked_at": time.time() - 86400 + 3600, "status": "error"}
            raise HomeAssistantError(tr(self.hass, "Konfig-Sicherung fehlgeschlagen: {err}", "Config backup failed: {err}", err=err)) from err
        now = time.time()
        self._backup = {**self._backup, "digest": result.get("digest"), "checked_at": now,
                        "status": result["status"], "files": result.get("files")}
        if result["status"] == "saved":
            self._backup.update(snapshot=result["snapshot"], saved_at=now)
        self._save()
        if self.data is not None:
            self.data.backup = self._backup_data()
            self.async_update_listeners()
        snaps = await self.hass.async_add_executor_job(list_snapshots, self.backup_folder)
        return {**{k: v for k, v in result.items() if k != "digest"}, "snapshots": snaps}
