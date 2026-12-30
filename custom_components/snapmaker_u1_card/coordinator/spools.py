"""Spoolman spools: sync, assignment, consumption and run-out warnings."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.exceptions import HomeAssistantError

from ..api import (
    MoonrakerError,
)
from ..const import (
    CONF_SHOPPING_TARGET,
    CONF_SPOOL_RESTORE,
    CONF_SPOOLMAN_LOW,
    CONF_TODO_SHOPPING,
    DEFAULT_SPOOL_RESTORE,
    DEFAULT_SPOOLMAN_LOW,
    SPOOLMAN_INTERVAL_S,
)
from ..i18n import tr
from ..jobs import (
    original_file,
)
from ..machine_status import HELPER_MACROS, helper_spool_ids
from ..parsing import (
    ACTIVE_PRINT_STATES,
    describe_file,
    encode_extra,
    find_or_build_filament,
    normalize_color,
    parse_file_filaments,
    spool_filament,
)
from ..spool_catalog import external_body
from .data import U1Data

_LOGGER = logging.getLogger(__name__)


class SpoolMixin:
    """Spoolman spools: sync, assignment, consumption and run-out warnings."""

    # ── Spoolman ────────────────────────────────────────────────────────────
    async def _update_spools(self, data: U1Data, ptc: dict[str, Any]) -> None:
        """Refresh Spoolman and keep the spool-per-head assignment current."""
        mgr = self.spools
        ids = ptc.get("filament_spool_id")
        mgr.printer_ids = [int(x) if isinstance(x, (int, float)) else 0 for x in ids] if isinstance(ids, list) else None
        # 2.7: Bespok3d's Spoolman plugin; its macros are part of the same poll
        mgr.helper_ids = helper_spool_ids(self._poll_status)
        mgr.helper_wait = (mgr.helper_ids is None and not mgr.spoollink and "spoolman_proxy" in (mgr.components or ())
                           and set(self._objects or ()).issuperset(HELPER_MACROS))
        mgr.keep_last = self._restore_mode() != "off"
        if mgr.enabled:
            if mgr.due(SPOOLMAN_INTERVAL_S):
                changed = await mgr.async_refresh()
                if changed:
                    self._mark_booked()
                if mgr.online and self._fill_spool_after(data.print_state):
                    changed = True
                if changed:
                    self._save()
            if mgr.assign(data.slots):
                self._save()
            if mgr.to_push and data.print_state not in ACTIVE_PRINT_STATES:
                await self._push_spoollink()
            # 2.7 (#43): current_print_state() too, a new print may have started since this poll
            if (mgr.later and mgr.online and data.online and data.print_state
                    and data.print_state not in ACTIVE_PRINT_STATES
                    and self.current_print_state() not in ACTIVE_PRINT_STATES):
                await self._load_later(data.slots)
            if mgr.online and self._restore_mode() == "auto" and data.print_state not in ACTIVE_PRINT_STATES:
                await self._restore_spools(data.slots)
        # What the running print needs to book usage per head later:
        # map table logical->head and the spool per head.
        active = self._print_state.get("active")
        if active and not active.get("pending") and data.print_state in ACTIVE_PRINT_STATES:
            active["map_table"] = list(ptc.get("extruder_map_table") or [])
            if mgr.enabled:
                active["spool_ids"] = self._track_spool_changes(active, {str(k): v for k, v in mgr.assigned().items()},
                                                                data.progress)
                # Remaining weight per head at the start, for "550 g -> 460 g" in the history
                start = active.setdefault("spool_start", {})
                for key, sid in active["spool_ids"].items():
                    if key not in start and sid:
                        start[key] = mgr.remaining(sid)
                # 2.3: which spools Moonraker books itself (its active spool), without SpoolLink
                if mgr.external_booking and not mgr.printer_keeps:
                    await self._note_moonraker_spool(active)
        data.spoolman = self._spoolman_data(data.slots)

    @staticmethod
    def _track_spool_changes(active: dict[str, Any], now_ids: dict[str, Any], progress: Any) -> dict[str, Any]:
        """2.4.0b4: spool per head during the print, with changes in the middle of it.

        Typical case: a spool runs empty, the printer pauses and the same head is
        refilled with another spool (e.g. Sunlu instead of Creality PETG). Before,
        the head's whole usage was booked on whatever spool was assigned at the end
        – or on none if the head had none then. Now:
        - a head that loses its spool (unloaded) keeps the last known one,
        - a change to another spool is noted with the file progress at that moment
          (``spool_changes``: head -> [{"spool_id", "until"}]); ``SpoolManager.book``
          splits the head's usage by it.
        """
        prev = active.get("spool_ids") or {}
        frac = float(progress) if isinstance(progress, (int, float)) and not isinstance(progress, bool) else None
        changes = active.setdefault("spool_changes", {})
        merged: dict[str, Any] = {}
        for key in sorted(set(prev) | set(now_ids)):
            old, new = prev.get(key), now_ids.get(key)
            if not new and old:
                merged[key] = old  # unloaded during the pause: still the spool of this head
                continue
            if old and new and new != old and frac is not None:
                done = [c["until"] for c in changes.get(key, [])]
                changes.setdefault(key, []).append({"spool_id": old, "until": round(max([frac, *done]), 4)})
                _LOGGER.info("Head %s: spool %s -> %s at %.0f %% of the print", int(key) + 1, old, new, frac * 100)
            merged[key] = new
        return merged

    async def _note_moonraker_spool(self, active: dict[str, Any]) -> None:
        """Remember every spool Moonraker had active during the print (it books those itself)."""
        try:
            status = await self.client.spoolman_status()
        except MoonrakerError:
            return
        seen = active.setdefault("moonraker_spools", [])
        sid = status.get("spool_id")
        if isinstance(sid, int) and not isinstance(sid, bool) and sid not in seen:
            seen.append(sid)
            _LOGGER.debug("Moonraker books spool %s itself", sid)

    def _restore_mode(self) -> str:
        return str(self.options.get(CONF_SPOOL_RESTORE, DEFAULT_SPOOL_RESTORE))

    async def _restore_spools(self, slots: list[dict[str, Any]]) -> None:
        """Option "auto": a head loaded again gets its last spool without asking."""
        for idx, spool in self.spools.restorable(slots).items():
            try:
                await self.async_set_spool(idx, spool["id"], False)
                _LOGGER.info("Spool %s restored on head %s after reloading", spool["id"], idx + 1)
            except HomeAssistantError as err:
                _LOGGER.warning("Spool %s for head %s not restored: %s", spool["id"], idx + 1, err)
                self.spools.forget_last(idx)

    def _mark_booked(self) -> None:
        """Mark booked amounts in the history as booked."""
        done = {(str(i["key"]).split("|")[0], i["slot"]) for i in self.spools.just_booked}
        self.spools.just_booked.clear()
        if not done:
            return
        history = []
        for rec in self._history():
            if rec.get("spools"):
                rec = {**rec, "spools": [
                    {**sp, "booked": True} if (str(rec.get("started")), sp.get("slot")) in done else sp
                    for sp in rec["spools"]
                ]}
            history.append(rec)
        self._set_history(history)

    def _set_history(self, history: list[dict[str, Any]]) -> None:
        self._print_state = {**self._print_state, "history": history,
                             "last": history[0] if history else self._print_state.get("last")}

    def _fill_spool_after(self, print_state: str | None) -> bool:
        """Real remaining weight after the latest print, read back from Spoolman once.

        Only for the newest print and only while no other print runs, otherwise the
        value would already include the next print. Our own booking must be done;
        Moonraker (SpoolLink) books while printing, so its value is final at the end.
        """
        history = self._history()
        if not history or print_state in ACTIVE_PRINT_STATES:
            return False
        rec = history[0]
        spools = rec.get("spools") or []
        if not spools or rec.get("spools_final"):
            return False
        if any(sp.get("booked") is False for sp in spools):
            return False  # still queued
        filled = []
        for sp in spools:
            rest = self.spools.remaining(sp.get("spool_id"))
            filled.append({**sp, "after": rest} if rest is not None and sp.get("booked") is not None else sp)
        self._set_history([{**rec, "spools": filled, "spools_final": True}, *history[1:]])
        return True

    # ── 2.4: shopping list ─────────────────────────────────────────────────
    def shopping_spools(self) -> list[dict[str, Any]]:
        """Active spools below the low-stock threshold (option spoolman_low, 0 = off), by ID."""
        mgr = self.spools
        low = float(self.options.get(CONF_SPOOLMAN_LOW, DEFAULT_SPOOLMAN_LOW))
        if not mgr.enabled or not mgr.online or low <= 0:
            return []
        return sorted((s for s in mgr.spools if not s.get("archived")
                       and isinstance(s.get("remaining_weight"), (int, float)) and s["remaining_weight"] < low),
                      key=lambda s: s["id"])

    def shopping_text(self, spool: dict[str, Any]) -> str:
        """Item text: what to buy (vendor, material, name), no IDs."""
        name = spool.get("name") or ""
        parts = [spool.get("vendor"), spool.get("material") if spool.get("material") not in name else None, name]
        return " ".join(str(p) for p in parts if p) or f"Spool {spool.get('id')}"

    def _shopping_check(self) -> None:
        """Keep the shopping memory in step with the spools; feed an external list.

        Runs with every Spoolman refresh, costs nothing with the option off. A spool
        that is no longer low (refilled, archived, deleted) is forgotten, so it can
        come back later. With ``shopping_target`` each newly low spool is added
        once to that list (todo.add_item); the integration never removes anything
        there.
        """
        if not self.options.get(CONF_TODO_SHOPPING):
            return
        low_ids = {s["id"] for s in self.shopping_spools()}
        if not self.spools.online:
            return  # do not forget anything while Spoolman is away
        state = {k: v for k, v in self.shopping["state"].items() if int(k) in low_ids}
        sent = [i for i in self.shopping["sent"] if i in low_ids]
        changed = state != self.shopping["state"] or sent != self.shopping["sent"]
        target = self.options.get(CONF_SHOPPING_TARGET)
        new = [s for s in self.shopping_spools() if s["id"] not in sent] if target else []
        if new:
            sent.extend(s["id"] for s in new)
            changed = True
            self.hass.async_create_task(self._shopping_add(target, new), "snapmaker_u1_card shopping list")
        if changed:
            self.shopping = {"state": state, "sent": sent}
            self._save(10)

    async def _shopping_add(self, target: str, spools: list[dict[str, Any]]) -> None:
        """Add items to an existing to-do list; skips texts that are already on it (not done)."""
        try:
            res = await self.hass.services.async_call("todo", "get_items", {"status": ["needs_action"]},
                                                      target={"entity_id": target}, blocking=True,
                                                      return_response=True)
            existing = {str(i.get("summary") or "").casefold()
                        for i in ((res or {}).get(target) or {}).get("items") or []}
        except Exception as err:  # noqa: BLE001 - list gone or no get_items: still try to add
            _LOGGER.debug("Shopping list %s not readable: %s", target, err)
            existing = set()
        for spool in spools:
            text = self.shopping_text(spool)
            if text.casefold() in existing:
                continue
            try:
                await self.hass.services.async_call("todo", "add_item", {"item": text},
                                                    target={"entity_id": target}, blocking=True)
                existing.add(text.casefold())
            except Exception as err:  # noqa: BLE001 - a broken target must not break the update
                _LOGGER.warning("Shopping list %s: could not add %s: %s", target, text, err)

    def set_shopping_state(self, spool_id: int, state: str | None) -> None:
        """Own shopping list: remember ticked off ("done") or removed ("hidden") items."""
        if state is None:
            self.shopping["state"].pop(str(spool_id), None)
        else:
            self.shopping["state"][str(spool_id)] = state
        self._save(5)
        self.async_update_listeners()

    def _spoolman_data(self, slots: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Spoolman status for the card (None if not configured)."""
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            return None
        self._shopping_check()
        return {
            "online": mgr.online,
            "error": mgr.error,
            "url": mgr.client.url,
            "low": float(self.options.get(CONF_SPOOLMAN_LOW, DEFAULT_SPOOLMAN_LOW)),
            "deduct": mgr.deduct,
            # who books usage and who keeps the spool per head
            "books": mgr.books,
            "external_booking": mgr.external_booking,
            "spoollink": mgr.spoollink,
            # 2.7: Bespok3d's Spoolman plugin keeps the spool per head
            "helper": mgr.helper,
            "pending": [dict(q) for q in mgr.queue],
            "slots": {str(s["index"]): mgr.slot_info(s["index"]) for s in slots},
            # 2.7 (#43): heads whose filament is written after the print
            "later": sorted(int(k) for k in mgr.later),
            # head loaded again without a spool: offer the one it had before (option spool_restore)
            "restore": {} if self._restore_mode() == "off" else {
                str(k): {"id": v["id"], "name": v.get("name"), "vendor": v.get("vendor"), "material": v.get("material"),
                         "color": v.get("color")}
                for k, v in mgr.restorable(slots).items()},
            "spools": mgr.spools,
        }

    async def async_set_spool(self, slot_index: int, spool_id: int | None, automatic: bool) -> None:
        """Service: assign a spool to a head manually or go back to automatic."""
        if not self.spools.enabled:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        if self.spools.printer_keeps:
            await self._set_spool_printer(slot_index, spool_id, automatic)
            self.spools.forget_last(slot_index)
            return
        slots = (self.data or self._prev).slots
        slot = next((s for s in slots if s["index"] == slot_index), None)
        if slot is None:
            raise HomeAssistantError(tr(self.hass, "Kopf {head} unbekannt.", "Unknown head {head}.", head=slot_index + 1))
        if spool_id and self.spools.spool(spool_id) is None:
            await self.spools.async_refresh()
            if self.spools.spool(spool_id) is None:
                raise HomeAssistantError(tr(
                    self.hass, "Spule {spool_id} gibt es in Spoolman nicht (oder sie ist archiviert).",
                    "Spool {spool_id} does not exist in Spoolman (or is archived).", spool_id=spool_id))
        if spool_id and not automatic:
            # A spool sits in only one head: set elsewhere -> release it there
            for key, entry in list(self.spools.mapping.items()):
                if key != str(slot_index) and entry.get("spool_id") == spool_id:
                    self.spools.mapping[key] = {**entry, "spool_id": None, "manual": True}
        self.spools.set_manual(slot, spool_id, automatic)
        self.spools.assign(slots)
        self._save()
        if self.data is not None:
            self.data.spoolman = self._spoolman_data(slots)
            self.async_update_listeners()
        if spool_id and not automatic:
            await self._load_spool_filament(slot, self.spools.spool(spool_id))

    async def _push_spoollink(self) -> None:
        """Hand spools chosen before SpoolLink (or Bespok3d's plugin) was enabled to the printer, once each."""
        mgr = self.spools
        for idx, sid in sorted(mgr.to_push.items()):
            try:
                await self.client.gcode(self._spool_gcode(idx, sid))
                _LOGGER.info("Spool %s handed to the printer for head %s", sid, idx + 1)
                # show it right away; the printer confirms with filament_spool_id
                mgr.mapping[str(idx)] = {**(mgr.mapping.get(str(idx)) or {}), "spool_id": sid, "manual": True,
                                         "source": "printer"}
                mgr.hold(idx)
            except MoonrakerError as err:
                _LOGGER.warning("Printer refused spool %s for head %s: %s", sid, idx + 1, err)
                mgr.mapping[str(idx)] = {"spool_id": None, "manual": True, "source": "printer"}
        mgr.to_push.clear()
        self._save()

    def _spool_gcode(self, slot_index: int, spool_id: int | None) -> str:
        """Tell the printer the spool of a head (0-3); None = no spool."""
        if self.spools.helper:
            # Bespok3d's plugin watches this variable (Fluidd's own way to choose a spool)
            return f"SET_GCODE_VARIABLE MACRO=T{int(slot_index)} VARIABLE=spool_id VALUE={int(spool_id) if spool_id else None}"
        return f"SET_SPOOL_ID CHANNEL={int(slot_index)} SPOOL_ID={int(spool_id or 0)}"

    async def _set_spool_printer(self, slot_index: int, spool_id: int | None, automatic: bool) -> None:
        """SpoolLink / Bespok3d: the printer keeps the spool per head and applies its filament itself."""
        helper = self.spools.helper
        if automatic and helper:
            raise HomeAssistantError(tr(
                self.hass, "Mit dem Spoolman-Plugin von Bespok3d legt der Drucker die Spule fest – bitte eine Spule wählen oder „Keine Spule“.",
                "With Bespok3d's Spoolman plugin the printer keeps the spool – choose a spool or \"No spool\"."))
        if automatic:
            raise HomeAssistantError(tr(
                self.hass, "Mit SpoolLink legt der Drucker die Spule fest – bitte eine Spule wählen oder „Keine Spule“.",
                "With SpoolLink the printer keeps the spool – choose a spool or \"No spool\"."))
        # Bespok3d's plugin takes a change during a print too (it writes the filament afterwards)
        if spool_id and not helper and self.current_print_state() in ACTIVE_PRINT_STATES:
            raise HomeAssistantError(tr(
                self.hass, "Spule kann während eines Drucks nicht gewechselt werden.",
                "The spool cannot be changed during a print."))
        if helper and spool_id:
            # A spool sits in only one head: release it elsewhere first
            for idx, sid in self.spools.assigned().items():
                if idx != slot_index and sid == spool_id:
                    await self._run_gcode(self._spool_gcode(idx, None))
                    self.spools.mapping[str(idx)] = {**self.spools.mapping[str(idx)], "spool_id": None}
                    self.spools.hold(idx)
        await self._run_gcode(self._spool_gcode(slot_index, spool_id))
        # Show the choice right away; the printer confirms it with the next poll
        self.spools.mapping[str(slot_index)] = {**(self.spools.mapping.get(str(slot_index)) or {}),
                                                "spool_id": spool_id or None, "manual": True, "source": "printer"}
        self.spools.hold(slot_index)
        if self.data is not None:
            self.data.spoolman = self._spoolman_data(self.data.slots)
            self.async_update_listeners()

    async def async_weigh_spool(self, slot_index: int | None, spool_id: int | None,
                                weight: float, gross: bool = True) -> dict[str, Any]:
        """Set a spool's remaining weight in Spoolman from the scale.

        ``gross``: weighed with the empty spool; its weight comes from Spoolman.
        Either the spool of a head or a spool ID.
        """
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        if spool_id is None and slot_index is not None:
            spool_id = (mgr.assigned() or {}).get(slot_index)
        if not spool_id:
            raise HomeAssistantError(tr(self.hass, "Diesem Kopf ist keine Spule zugeordnet.",
                                        "No spool is assigned to this head."))
        if mgr.spool(spool_id) is None:
            await mgr.async_refresh()
        if mgr.spool(spool_id) is None:
            raise HomeAssistantError(tr(self.hass, "Spule {spool_id} gibt es in Spoolman nicht.",
                                        "Spool {spool_id} does not exist in Spoolman.", spool_id=spool_id))
        try:
            rest = mgr.gross_to_remaining(spool_id, weight) if gross else max(0.0, round(float(weight), 1))
        except ValueError as err:
            raise HomeAssistantError(tr(
                self.hass, "Spule {spool_id}: Leergewicht der Spule fehlt in Spoolman – Nettogewicht eingeben oder dort ergänzen.",
                "Spool {spool_id}: empty spool weight missing in Spoolman – enter the net weight or add it there.", spool_id=spool_id)) from err
        before = mgr.remaining(spool_id)
        try:
            await mgr.client.set_remaining(spool_id, rest)
        except MoonrakerError as err:
            raise HomeAssistantError(tr(self.hass, "Spoolman lehnt ab: {err}", "Spoolman refused: {err}", err=err)) from err
        mgr.force()
        await mgr.async_refresh()
        if self.data is not None:
            self.data.spoolman = self._spoolman_data(self.data.slots)
            self.async_update_listeners()
        _LOGGER.info("Spool %s weighed: %s g left (was %s g)", spool_id, rest, before)
        return {"spool_id": spool_id, "remaining_weight": rest, "before": before}

    def _spool_head(self, spool_id: int) -> int | None:
        """2.4: head (0-3) that holds this spool right now, by our assignment or SpoolLink; None = free."""
        mgr = self.spools
        for idx, sid in mgr.assigned().items():
            if sid == spool_id:
                return idx
        for idx, sid in enumerate((mgr.helper_ids if mgr.helper else mgr.printer_ids) or []):
            if sid == spool_id:
                return idx
        return None

    async def async_archive_spool(self, spool_id: int, archived: bool = True) -> dict[str, Any]:
        """2.4 service: archive a spool in Spoolman (or restore it with ``archived=False``).

        Archiving is Spoolman's own "put away": the spool leaves every list but keeps
        its usage history and can be brought back. A spool that sits in a head is
        refused, otherwise its usage would have nowhere to go.
        """
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        if archived and (head := self._spool_head(spool_id)) is not None:
            raise HomeAssistantError(tr(
                self.hass, "Spule {spool_id} steckt in Kopf {head} – erst die Zuordnung lösen.",
                "Spool {spool_id} is in head {head} – release it there first.", spool_id=spool_id, head=head + 1))
        try:
            await mgr.client.set_archived(spool_id, archived)
        except MoonrakerError as err:
            raise HomeAssistantError(tr(self.hass, "Spoolman lehnt ab: {err}", "Spoolman refused: {err}", err=err)) from err
        _LOGGER.info("Spoolman: spool %s %s", spool_id, "archived" if archived else "restored")
        await self._spools_changed()
        return {"spool_id": spool_id, "archived": archived}

    async def async_delete_spool(self, spool_id: int) -> dict[str, Any]:
        """2.4 service: delete a spool in Spoolman for good (admin only, see __init__).

        Same head check as archiving. Bookings still queued for the spool are
        dropped: Spoolman would answer 404 for them anyway.
        """
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        if (head := self._spool_head(spool_id)) is not None:
            raise HomeAssistantError(tr(
                self.hass, "Spule {spool_id} steckt in Kopf {head} – erst die Zuordnung lösen.",
                "Spool {spool_id} is in head {head} – release it there first.", spool_id=spool_id, head=head + 1))
        try:
            await mgr.client.delete_spool(spool_id)
        except MoonrakerError as err:
            raise HomeAssistantError(tr(self.hass, "Spoolman lehnt ab: {err}", "Spoolman refused: {err}", err=err)) from err
        dropped = [q for q in mgr.queue if q.get("spool_id") == spool_id]
        for item in dropped:
            mgr.queue.remove(item)
        _LOGGER.info("Spoolman: spool %s deleted%s", spool_id,
                     f", {len(dropped)} pending booking(s) dropped" if dropped else "")
        self._save()
        await self._spools_changed()
        return {"spool_id": spool_id, "deleted": True}

    async def async_update_spool(self, spool_id: int, spool: dict[str, Any], filament: dict[str, Any]) -> dict[str, Any]:
        """2.4.0b3 service update_spool: change a spool and (optionally) its filament in Spoolman.

        Only the given fields are sent. ``extra``/``filament.extra`` are merged into
        the current extra fields (Spoolman replaces the whole dict). Filament values
        apply to every spool of that filament – the card says so before saving.
        """
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        client = mgr.client
        try:
            current = await client.spool(spool_id)
            body: dict[str, Any] = {}
            for key, target in (("remaining", "remaining_weight"), ("initial_weight", "initial_weight"),
                                ("spool_weight", "spool_weight"), ("price", "price")):
                if key in spool:
                    body[target] = None if spool[key] is None else round(float(spool[key]), 2)
            for key in ("location", "lot_nr", "comment"):
                if key in spool:
                    body[key] = str(spool[key] or "").strip() or None
            if "extra" in spool:
                body["extra"] = encode_extra(spool["extra"], current.get("extra"))
            fil_body: dict[str, Any] = {}
            fil = current.get("filament") or {}
            for key, target in (("name", "name"), ("material", "material"), ("article_number", "article_number")):
                if key in filament:
                    fil_body[target] = str(filament[key] or "").strip() or None
            for key, target in (("density", "density"), ("diameter", "diameter")):
                if filament.get(key):
                    fil_body[target] = round(float(filament[key]), 3)
            for key, target in (("extruder_temp", "settings_extruder_temp"), ("bed_temp", "settings_bed_temp")):
                if key in filament:
                    fil_body[target] = int(filament[key]) if filament[key] else None
            if filament.get("color"):
                fil_body["color_hex"] = (normalize_color(filament["color"]) or "").lstrip("#").lower() or None
            if str(filament.get("vendor") or "").strip():
                name = str(filament["vendor"]).strip()
                v = next((x for x in await client.vendors()
                          if str(x.get("name") or "").strip().casefold() == name.casefold()), None)
                fil_body["vendor_id"] = v["id"] if v else (await client.create("vendor", {"name": name}))["id"]
            if "extra" in filament:
                fil_body["extra"] = encode_extra(filament["extra"], fil.get("extra"))
            if fil_body and fil.get("id"):
                await client.update("filament", fil["id"], fil_body)
            if body:
                await client.update("spool", spool_id, body)
        except MoonrakerError as err:
            raise HomeAssistantError(tr(self.hass, "Spoolman lehnt ab: {err}", "Spoolman refused: {err}", err=err)) from err
        _LOGGER.info("Spoolman: spool %s updated (%s), filament %s (%s)", spool_id, sorted(body), fil.get("id"),
                     sorted(fil_body))
        await self._spools_changed()
        return {"spool_id": spool_id, "filament_id": fil.get("id"), "spool_fields": sorted(body),
                "filament_fields": sorted(fil_body)}

    async def _spools_changed(self) -> None:
        """Reload the spool list right away and push it to the card."""
        self.spools.force()
        await self.spools.async_refresh()
        if self.data is not None:
            self.data.spoolman = self._spoolman_data(self.data.slots)
            self.async_update_listeners()

    async def async_create_spool(self, slot_index: int | None, material: str, vendor: str, name: str | None,
                                 color: str | None, weight: float, spool_weight: float | None = None,
                                 price: float | None = None, remaining: float | None = None,
                                 filament_id: int | None = None, external_id: str | None = None,
                                 location: str | None = None,
                                 extra: dict[str, Any] | None = None) -> dict[str, Any]:
        """Create a spool in Spoolman (vendor and filament reused or created) and assign it to a head.

        ``filament_id`` takes an existing Spoolman filament as it is; ``external_id``
        imports a SpoolmanDB filament (vendor created if needed, reused if already
        imported). Otherwise vendor and filament are found or built from the fields.

        ``extra`` (2.4): extruder_temp, bed_temp, density, diameter, article_number
        go into a *new* filament (an existing one is never changed behind the user's
        back; entered temperatures win over the RFID tag); lot_nr and comment
        belong to the spool and always apply.
        """
        extra = extra or {}
        mgr = self.spools
        if not mgr.enabled or mgr.client is None:
            raise HomeAssistantError(tr(self.hass, "Spoolman ist nicht eingerichtet.", "Spoolman is not set up."))
        vendor = (vendor or "").strip() or "Generic"
        material = (material or "").strip().upper()
        if not material and filament_id is None and not external_id:
            raise HomeAssistantError(tr(self.hass, "Material fehlt.", "Material missing."))
        name = (name or "").strip() or material
        slot = None
        if slot_index is not None:
            slot = next((s for s in (self.data or self._prev).slots if s["index"] == slot_index), None)
        rfid = (slot or {}).get("rfid") or {}
        temps = (extra.get("extruder_temp")
                 or ((rfid.get("nozzle_temp") or [None])[0] if isinstance(rfid.get("nozzle_temp"), list) else None),
                 extra.get("bed_temp") or rfid.get("bed_temp"))
        fil_extra = {k: extra[k] for k in ("density", "diameter", "article_number") if extra.get(k)}
        client = mgr.client
        try:
            vendor_id: int | None = None
            fil_id, body = None, {}
            filaments = await client.filaments()
            ext = None
            if filament_id is not None:
                fil = next((f for f in filaments if f.get("id") == filament_id), None)
                if fil is None:
                    raise HomeAssistantError(tr(self.hass, "Filament {filament_id} gibt es in Spoolman nicht.",
                                                "Filament {filament_id} does not exist in Spoolman.", filament_id=filament_id))
                fil_id, vendor_id = filament_id, (fil.get("vendor") or {}).get("id")
            elif external_id:
                await mgr.catalog.external(client)
                ext = mgr.catalog.find_external(external_id)
                if ext is None:
                    raise HomeAssistantError(tr(self.hass, "Filament nicht im Spoolman-Katalog gefunden.",
                                                "Filament not found in the Spoolman catalogue."))
                vendor = ext["vendor"] or vendor
                fil_id = next((f["id"] for f in filaments if f.get("external_id") == external_id), None)
            if fil_id is None:
                v = next((x for x in await client.vendors()
                          if str(x.get("name") or "").strip().casefold() == vendor.casefold()), None)
                vendor_id = v["id"] if v else (await client.create("vendor", {"name": vendor}))["id"]
                if ext is not None:
                    body = external_body(ext, vendor_id)
                    # catalogue values stay, only what the catalogue lacks is filled in
                    for key, value in (("settings_extruder_temp", extra.get("extruder_temp")),
                                       ("settings_bed_temp", extra.get("bed_temp")),
                                       ("article_number", extra.get("article_number"))):
                        if value and not body.get(key):
                            body[key] = value
                else:
                    fil_id, body = find_or_build_filament(filaments, vendor_id, material, name,
                                                          color, weight, spool_weight, temps, fil_extra)
            new_filament = fil_id is None
            if new_filament and extra.get("filament_extra"):
                body["extra"] = encode_extra(extra["filament_extra"])  # 2.4.0b3: own Spoolman fields
            if new_filament:
                try:
                    fil_id = (await client.create("filament", body))["id"]
                except MoonrakerError:
                    if "external_id" not in body:
                        raise
                    # Spoolman before 0.18 does not know external_id
                    body.pop("external_id")
                    fil_id = (await client.create("filament", body))["id"]
            spool_body: dict[str, Any] = {"filament_id": fil_id, "initial_weight": round(float(weight), 1)}
            if location:
                spool_body["location"] = location.strip()[:64]
            if spool_weight:
                spool_body["spool_weight"] = round(float(spool_weight), 1)
            if price is not None:
                spool_body["price"] = round(float(price), 2)
            if remaining is not None:
                spool_body["remaining_weight"] = round(min(float(remaining), float(weight)), 1)
            for key in ("lot_nr", "comment"):
                if str(extra.get(key) or "").strip():
                    spool_body[key] = str(extra[key]).strip()
            if extra.get("extra"):
                spool_body["extra"] = encode_extra(extra["extra"])
            spool = await client.create("spool", spool_body)
        except MoonrakerError as err:
            raise HomeAssistantError(tr(self.hass, "Spoolman lehnt ab: {err}", "Spoolman refused: {err}", err=err)) from err
        _LOGGER.info("Spoolman: spool %s created (%s %s %s, filament %s%s)", spool["id"], vendor, material,
                     name, fil_id, " new" if new_filament else "")
        mgr.force()
        await mgr.async_refresh()
        if slot_index is not None:
            await self.async_set_spool(slot_index, spool["id"], False)
        elif self.data is not None:
            self.data.spoolman = self._spoolman_data(self.data.slots)
            self.async_update_listeners()
        return {"spool_id": spool["id"], "filament_id": fil_id, "vendor_id": vendor_id, "new_filament": new_filament}

    async def _load_spool_filament(self, slot: dict[str, Any], spool: dict[str, Any] | None) -> None:
        """Write material, vendor and colour of a chosen Spoolman spool into the printer's slot.

        Without this the head keeps showing what the firmware has (stock: PLA for
        every slot without RFID tag). Skipped for official RFID spools (the tag is
        the truth) and when nothing changes. During a print it waits until the print
        is over (2.7, #43): the firmware would take it, but resets the head's pressure
        advance with it (FLOW_RESET_K), which could show in the running print.
        """
        fil = spool_filament(spool)
        if fil is None or slot.get("official"):
            return
        same = ((slot.get("type") or "").upper() == fil["type"]
                and (slot.get("sub_type") or "").upper() == fil["sub_type"].upper()
                and (slot.get("vendor") or "").upper() == fil["vendor"].upper()
                and (not fil["color"] or (slot.get("color") or "").upper() == fil["color"].upper())
                and (not fil["colors"] or [c.upper() for c in slot.get("colors") or []] == [c.upper() for c in fil["colors"]]))
        if same:
            return
        if self.current_print_state() in ACTIVE_PRINT_STATES:
            self.spools.later[str(slot["index"])] = int(spool["id"])
            self._save()
            _LOGGER.info("Spool %s chosen during a print: filament of head %s follows after the print",
                         spool["id"], slot["index"] + 1)
            return
        self.spools.expect_filament_change(slot["index"])
        self._save()
        await self.async_set_filament(slot["index"], fil["type"], fil["sub_type"], fil["vendor"], fil["color"],
                                      colors=fil["colors"] or None)

    async def _load_later(self, slots: list[dict[str, Any]]) -> None:
        """2.7 (#43): print over – write the filament of spools that were chosen during it.

        Only if the same spool is still assigned to the head and filament is loaded;
        otherwise the choice is outdated and dropped. One try: if the printer refuses,
        the head keeps its filament and it can be set by hand.
        """
        waiting, self.spools.later = self.spools.later, {}
        self._save()
        assigned = self.spools.assigned()
        for slot in slots:
            sid = waiting.get(str(slot["index"]))
            if not sid or assigned.get(slot["index"]) != sid or not slot.get("loaded"):
                continue
            try:
                await self._load_spool_filament(slot, self.spools.spool(sid))
            except HomeAssistantError as err:
                _LOGGER.warning("Filament of spool %s not written to head %s: %s", sid, slot["index"] + 1, err)

    async def _enrich_active(self, active: dict[str, Any]) -> None:
        """Remember the slicer data of the running file (filaments, weight, image)."""
        path = active.get("file")
        active["meta_done"] = True
        if not path:
            return
        # Pause copy: name and thumbnail of the original file
        info = next((f for f in self._files if f.get("path") == original_file(path)), None)
        try:
            meta = await self.client.file_metadata(path)
        except MoonrakerError:
            meta = {}
        fils = parse_file_filaments(meta)
        active["filaments"] = [
            {"index": f["index"], "type": f["type"], "color": f["color"], "weight": f["weight"]}
            for f in fils if f.get("used") and f.get("weight")
        ]
        # 2.3: where the G-code starts and ends (progress without header/config block)
        start, end = meta.get("gcode_start_byte"), meta.get("gcode_end_byte")
        if all(isinstance(b, int) and not isinstance(b, bool) for b in (start, end)) and end > start >= 0:
            active["gcode_bytes"] = [start, end]
        total = meta.get("filament_total")
        if isinstance(total, (int, float)):
            active["filament_total"] = total
        if isinstance(meta.get("estimated_time"), (int, float)):
            active["estimated_time"] = meta["estimated_time"]
        if isinstance(meta.get("object_height"), (int, float)):
            active["object_height"] = meta["object_height"]
        active["name"] = (info or {}).get("name") or describe_file(original_file(path), {}, meta)["name"]
        if info and info.get("thumb"):
            active["thumb"] = info["thumb"]
        else:
            # not in the cached list yet (uploaded and started from the slicer, or older than the list)
            thumb = await self.async_thumb_for(path, meta)
            if thumb:
                active["thumb"] = thumb
