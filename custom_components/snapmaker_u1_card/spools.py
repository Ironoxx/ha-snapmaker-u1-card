"""Spool management with Spoolman: assignment per head and usage booking per print.

Without a Spoolman URL the module is inactive; card and sensors then show
nothing of it.

State (persisted by the coordinator, see ``as_stored``):
  spool_map:   {"<head>": {"spool_id": int|None, "manual": bool, "fp": str|None}}
  spool_queue: [{"key", "spool_id", "grams", "file", "slot"}]  not booked yet
"""

from __future__ import annotations

import contextlib
import logging
import time
from typing import Any

from .api import MoonrakerError, SpoolmanClient
from .parsing import (
    compact_spool,
    grams_per_slot,
    slot_fingerprint,
    spool_fits_slot,
    suggest_spools,
)
from .spool_catalog import SpoolCatalog

_LOGGER = logging.getLogger(__name__)



class SpoolManager:
    """Spoolman state: spool list, assignment per head and pending bookings."""
    def __init__(self, client: SpoolmanClient | None, stored: dict[str, Any] | None, deduct: bool) -> None:
        self.client = client
        # suggestions for new spools (own filaments + SpoolmanDB)
        self.catalog = SpoolCatalog()
        stored = stored or {}
        self._map: dict[str, dict[str, Any]] = {
            str(k): dict(v) for k, v in (stored.get("spool_map") or {}).items() if isinstance(v, dict)
        }
        self._queue: list[dict[str, Any]] = [
            dict(q) for q in stored.get("spool_queue") or [] if isinstance(q, dict) and q.get("spool_id")
        ]
        # head -> spool it held before the filament was unloaded (offered again on reload)
        self._last: dict[str, int] = {
            str(k): int(v) for k, v in (stored.get("spool_last") or {}).items() if isinstance(v, int) and v > 0
        }
        self.deduct = deduct
        # option spool_restore != "off": remember and offer the last spool per head
        self.keep_last = True
        self.spools: list[dict[str, Any]] = []
        self.online = False
        self.error: str | None = None
        self._fetched = float("-inf")  # 2.4: due right away, also shortly after the host booted
        self.just_booked: list[dict[str, Any]] = []  # for the history, picked up by the coordinator
        # paxx12 SpoolLink: spool per head from print_task_config.filament_spool_id (None = not present)
        self.printer_ids: list[int] | None = None
        # 2.7: the same from Bespok3d's Spoolman plugin (macros T0-T3); None = not present
        self.helper_ids: list[int] | None = None
        # its macros exist but were not read yet: do not guess a spool meanwhile
        self.helper_wait = False
        # Moonraker's own [spoolman] component books usage while printing (SpoolLink or by hand)
        self.external_booking = False
        # Moonraker components (``spoollink`` = paxx12 SpoolLink is enabled); None = not read yet
        self.components: set[str] | None = None
        # Spools chosen in the card before SpoolLink was on: handed to the printer once
        self.to_push: dict[int, int] = {}
        # head -> time until which a just sent SET_SPOOL_ID is shown although the printer
        # still reports the old spool (SpoolLink resolves it asynchronously)
        self._held: dict[int, float] = {}
        # 2.7 (#43): head -> spool chosen during a print; its filament is written afterwards
        self.later: dict[str, int] = {
            str(k): int(v) for k, v in (stored.get("spool_later") or {}).items() if isinstance(v, int) and v > 0
        }

    @property
    def enabled(self) -> bool:
        return self.client is not None

    @property
    def mapping(self) -> dict[str, dict[str, Any]]:
        return self._map

    @property
    def queue(self) -> list[dict[str, Any]]:
        return self._queue

    def as_stored(self) -> dict[str, Any]:
        return {"spool_map": self._map, "spool_queue": self._queue, "spool_last": self._last,
                "spool_later": self.later}

    def due(self, interval: float) -> bool:
        return self.enabled and time.monotonic() - self._fetched >= interval

    def force(self) -> None:
        self._fetched = float("-inf")

    async def async_refresh(self) -> bool:
        """Fetch spools and retry pending bookings. True = state changed."""
        if self.client is None:
            return False
        self._fetched = time.monotonic()
        try:
            self.spools = [compact_spool(s) for s in await self.client.spools()]
            self.online, self.error = True, None
        except MoonrakerError as err:
            self.online, self.error = False, str(err)
            _LOGGER.debug("Spoolman: %s", err)
            return False
        return await self._flush_queue()

    @property
    def spoollink(self) -> bool:
        """The printer keeps the spool per head itself (paxx12 SpoolLink).

        paxx12's RFID patch adds ``filament_spool_id`` even with Spoolman switched
        off, so the Moonraker component ``spoollink`` must be loaded as well.
        """
        return self.printer_ids is not None and self.components is not None and "spoollink" in self.components

    @property
    def helper(self) -> bool:
        """2.7: the printer keeps the spool per head with Bespok3d's Spoolman plugin.

        It brings the Moonraker component ``spoolman_proxy``, keeps the spool of each head
        in the variable ``spool_id`` of the macros T0-T3 (read from the tag or chosen in
        Fluidd) and makes the spool of the printing head Moonraker's active one.
        """
        return (not self.spoollink and self.helper_ids is not None
                and self.components is not None and "spoolman_proxy" in self.components)

    @property
    def printer_keeps(self) -> bool:
        """The printer is the source of truth for the spool per head (SpoolLink or Bespok3d)."""
        return self.spoollink or self.helper

    @property
    def books(self) -> bool:
        """Does this integration book usage? Not if Moonraker already does (no double booking)."""
        return self.deduct and not self.external_booking

    def moonraker_books(self, spool_id: Any, seen: list[Any] | None) -> bool:
        """2.3: does Moonraker book this spool itself (live, every 5 s)?

        Moonraker's [spoolman] books only its one active spool. SpoolLink makes the
        spool of the printing head active, so with it Moonraker books every head
        (2.7: Bespok3d's Spoolman plugin does the same).
        Without SpoolLink only the spools that were active during the print
        (``seen``, from /server/spoolman/status); None = not known (older records):
        as before, Moonraker is assumed to book.
        """
        if not self.external_booking:
            return False
        if self.printer_keeps or seen is None:
            return True
        return spool_id in seen

    def assign(self, slots: list[dict[str, Any]]) -> bool:
        """Update the assignment per head. True = changed (save)."""
        if not self.enabled or not self.online:
            return False
        if self.helper_wait:
            return False
        printer_ids = self.printer_ids if self.spoollink else self.helper_ids
        if self.printer_keeps and printer_ids is not None:
            # SpoolLink / Bespok3d: the printer is the source of truth, no own guessing
            known = {s["id"] for s in self.spools}
            changed = False
            for slot in slots:
                idx = slot["index"]
                sid = printer_ids[idx] if idx < len(printer_ids) else 0
                old = self.mapping.get(str(idx)) or {}
                if self._held.get(idx, 0) > time.monotonic() and sid != old.get("spool_id"):
                    continue  # printer has not taken over our SET_SPOOL_ID yet
                self._held.pop(idx, None)
                if (not sid and old.get("manual") and old.get("source") != "printer"
                        and old.get("spool_id") in known and slot.get("loaded")):
                    # chosen in the card before SpoolLink was on: give it to the printer
                    # (otherwise nobody books this head's usage)
                    self.to_push[idx] = old["spool_id"]
                    continue
                if old.get("source") == "printer" and old.get("spool_id") and sid != old.get("spool_id"):
                    # The printer dropped the spool (unloading clears filament_spool_id)
                    self._remember(idx, old["spool_id"], sid)
                entry = {"spool_id": sid or None, "manual": True, "fp": slot_fingerprint(slot), "source": "printer"}
                if old != entry:
                    self.mapping[str(idx)] = entry
                    changed = True
            return changed
        known = {s["id"] for s in self.spools}
        fixed: dict[int, int | None] = {}
        changed = False
        for slot in slots:
            key = str(slot["index"])
            entry = self.mapping.get(key)
            fp = slot_fingerprint(slot)
            if entry is None:
                continue
            # Different filament loaded or spool archived/deleted:
            # determine the assignment again, even a manual one.
            if entry.get("fp") != fp and entry.get("manual") and entry.get("sync_until", 0) > time.time():
                # We just wrote the spool's filament to the printer: the new
                # fingerprint belongs to this assignment.
                entry["fp"] = fp
                entry.pop("sync_until", None)
                changed = True
            if entry.get("fp") != fp or (entry.get("spool_id") and entry["spool_id"] not in known):
                if entry.get("spool_id") and entry["spool_id"] in known and entry.get("manual"):
                    self._remember(slot["index"], entry["spool_id"], None)
                del self.mapping[key]
                changed = True
                continue
            # Manual and found assignments stay stable as long as the
            # filament is the same. Automatic empty ones are searched again (e.g.
            # when a matching spool has been added to Spoolman in the meantime).
            if entry.get("manual") or entry.get("spool_id") is not None:
                fixed[slot["index"]] = entry.get("spool_id")
        # 2.4.0b4: a remembered spool that does not fit what is loaded now is forgotten,
        # so the head gets a matching spool suggested instead of waiting for the old one
        for slot in slots:
            last = self.spool(self._last.get(str(slot["index"])))
            if last is not None and slot.get("loaded") and not spool_fits_slot(slot, last):
                self._last.pop(str(slot["index"]), None)
                changed = True
        proposal = suggest_spools(slots, self.spools, fixed)
        # A head that is waiting for its previous spool gets no other one guessed
        waiting = {k for k, v in self._last.items() if v in known} if self.keep_last else set()
        for slot in slots:
            key = str(slot["index"])
            if key in waiting:
                proposal.pop(slot["index"], None)
            entry = self.mapping.get(key)
            if entry is not None:
                if not entry.get("manual") and entry.get("spool_id") is None and proposal.get(slot["index"]):
                    entry["spool_id"] = proposal[slot["index"]]
                    changed = True
                continue
            self.mapping[key] = {
                "spool_id": proposal.get(slot["index"]),
                "manual": False,
                "fp": slot_fingerprint(slot),
            }
            changed = True
        return changed

    def _remember(self, index: int, old: int, new: int | None) -> None:
        if not self.keep_last:
            self._last.clear()
            return
        if not new:
            self._last[str(index)] = int(old)
        else:
            self._last.pop(str(index), None)

    def forget_last(self, index: int) -> None:
        """A spool was chosen for this head (or explicitly none): nothing to offer."""
        self._last.pop(str(index), None)

    def restorable(self, slots: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
        """Heads loaded again without a spool whose last spool still exists and is free."""
        assigned = {v.get("spool_id") for v in self.mapping.values() if v.get("spool_id")}
        out: dict[int, dict[str, Any]] = {}
        for slot in slots:
            idx = slot["index"]
            sid = self._last.get(str(idx)) if self.keep_last else None
            if not sid or not slot.get("loaded"):
                continue
            if (self.mapping.get(str(idx)) or {}).get("spool_id"):
                continue  # has a spool again
            spool = self.spool(sid)
            if spool is None or sid in assigned or not spool_fits_slot(slot, spool):
                continue  # 2.4.0b4: other filament loaded (e.g. Sunlu instead of Creality PETG)
            out[idx] = spool
        return out

    def set_manual(self, slot: dict[str, Any], spool_id: int | None, automatic: bool) -> None:
        """Pin a spool to a head (or release the head with None)."""
        key = str(slot["index"])
        self.forget_last(slot["index"])
        self.later.pop(key, None)  # a new choice replaces the one that was waiting
        if automatic:
            self.mapping.pop(key, None)
            return
        self.mapping[key] = {"spool_id": spool_id, "manual": True, "fp": slot_fingerprint(slot)}

    def expect_filament_change(self, index: int, seconds: float = 180) -> None:
        """The printer is about to report other filament for this head because we set it."""
        entry = self.mapping.get(str(index))
        if entry is not None:
            entry["sync_until"] = time.time() + seconds

    def hold(self, index: int, seconds: float = 20) -> None:
        self._held[index] = time.monotonic() + seconds

    def assigned(self) -> dict[int, int | None]:
        return {int(k): v.get("spool_id") for k, v in self.mapping.items()}

    def spool(self, spool_id: int | None) -> dict[str, Any] | None:
        return next((s for s in self.spools if s["id"] == spool_id), None) if spool_id else None

    def slot_info(self, index: int) -> dict[str, Any] | None:
        """Assigned spool of a head with the manual flag, or None."""
        entry = self.mapping.get(str(index)) or {}
        spool = self.spool(entry.get("spool_id"))
        if spool is None:
            return None
        return {**spool, "manual": bool(entry.get("manual")), "source": entry.get("source", "integration")}

    def book(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        """Schedule the usage of a finished print; returns data for the history."""
        if not self.enabled:
            return []
        spool_ids: dict[str, Any] = record.get("spool_ids") or {}
        start: dict[str, Any] = record.get("spool_start") or {}
        booked = []
        for slot, total in sorted(grams_per_slot(record).items()):
            for spool_id, grams, part in self._split(record, slot, total, spool_ids.get(str(slot))):
                entry = self._book_part(record, slot, spool_id, grams, start, part)
                if entry is not None:
                    booked.append(entry)
        return booked

    @staticmethod
    def _split(record: dict[str, Any], slot: int, total: float, last: Any) -> list[tuple[Any, float, int]]:
        """2.4.0b4: a head's usage split over the spools it had during the print.

        ``spool_changes`` (see SpoolMixin._track_spool_changes) holds each earlier
        spool with the file progress until which it was used; the rest goes to
        the spool at the end. Split by file progress – close enough, the slicer
        does not tell how much of a head's filament falls before a given point.
        Returns (spool_id, grams, part index); part 0 keeps the old booking key.
        """
        changes = (record.get("spool_changes") or {}).get(str(slot)) or []
        progress = 1.0 if record.get("result") == "complete" else None
        used, whole = record.get("filament_used"), record.get("filament_total")
        if progress is None:
            progress = max(0.0, min(1.0, used / whole)) if used and whole else 1.0
        parts: list[tuple[Any, float, int]] = []
        since = 0.0
        for i, ch in enumerate(changes):
            until = min(float(ch.get("until") or 0.0), progress)
            share = (until - since) / progress if progress > 0 else 0.0
            parts.append((ch.get("spool_id"), round(total * max(0.0, share), 2), i))
            since = max(since, until)
        rest = (progress - since) / progress if progress > 0 else 1.0
        parts.append((last, round(total * max(0.0, rest), 2), len(changes)))
        return parts

    def _book_part(self, record: dict[str, Any], slot: int, spool_id: Any, grams: float,
                   start: dict[str, Any], part: int) -> dict[str, Any] | None:
        """Queue one spool's share of a head (and return its history entry).

        Part 0 keeps the booking key of before 2.4.0b4 (no double booking of old
        pending items); later parts (spool changed during the print) get "|n".
        """
        if not spool_id or grams <= 0:
            return None
        key = f"{record.get('started')}|{slot}" + (f"|{part}" if part else "")
        item = {"key": key, "spool_id": spool_id, "grams": round(grams, 2), "file": record.get("file"), "slot": slot}
        # remaining at the start is known for the head's first spool; a later one: as Spoolman has it now
        before = start.get(str(slot)) if part == 0 else self.remaining(spool_id)
        # 2.3: per spool – Moonraker without SpoolLink books only its active spool,
        # the others are booked by the integration (before: nobody booked them)
        moonraker = self.moonraker_books(spool_id, record.get("moonraker_spools"))
        ours = self.deduct and not moonraker
        entry: dict[str, Any] = {
            "slot": slot, "spool_id": spool_id, "grams": item["grams"],
            # True/False = booked by us (done/pending), "moonraker" = Moonraker books, None = off
            "booked": False if ours else ("moonraker" if moonraker else None),
            "before": before,
            # expected; replaced by Spoolman's value after the booking
            "after": round(before - item["grams"], 1) if isinstance(before, (int, float)) else None,
        }
        if ours and not any(q["key"] == item["key"] for q in self.queue):
            self.queue.append(item)
        return entry

    def remaining(self, spool_id: Any) -> float | None:
        spool = self.spool(spool_id) if isinstance(spool_id, int) else None
        value = (spool or {}).get("remaining_weight")
        return float(value) if isinstance(value, (int, float)) else None

    def gross_to_remaining(self, spool_id: int, gross: float) -> float:
        """Weighed spool (with the empty spool) -> filament left."""
        spool = self.spool(spool_id) or {}
        empty = spool.get("spool_weight")
        if not isinstance(empty, (int, float)) or empty <= 0:
            raise ValueError("no empty spool weight in Spoolman")
        return max(0.0, round(float(gross) - float(empty), 1))

    async def _flush_queue(self) -> bool:
        """Book pending usage in Spoolman; failures stay queued."""
        if not self.queue or self.client is None:
            return False
        done = []
        for item in list(self.queue):
            try:
                await self.client.use_weight(item["spool_id"], item["grams"])
            except MoonrakerError as err:
                if "404" in str(err):  # spool deleted: do not retry forever
                    _LOGGER.warning("Spoolman: spool %s no longer exists, %s g discarded",
                                    item["spool_id"], item["grams"])
                    done.append(item)
                    continue
                _LOGGER.debug("Spoolman booking postponed: %s", err)
                break
            _LOGGER.info("Spoolman: %s g booked from spool %s (%s, head %s)",
                         item["grams"], item["spool_id"], item.get("file"), item["slot"] + 1)
            done.append(item)
        for item in done:
            self.queue.remove(item)
        self.just_booked.extend(done)
        if done:
            # update remaining weights right away
            with contextlib.suppress(MoonrakerError):
                self.spools = [compact_spool(s) for s in await self.client.spools()]
        return bool(done)
