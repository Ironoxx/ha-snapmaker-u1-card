"""2.5: the prints as a Home Assistant calendar (option ``calendar``, off by default).

* past prints from the history (start → end, result, filament, cost),
* the running print (start → expected end),
* planned jobs with a start time (start → start + the file's estimated time).

Everything comes from data the integration keeps anyway (history, queue, running
print); the calendar asks neither the printer nor Spoolman. Without the option no
entity exists.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import U1ConfigEntry
from .const import CONF_CALENDAR
from .sensor import U1Entity

RESULT_DE = {"complete": "fertig", "cancelled": "abgebrochen", "error": "Fehler"}
RESULT_EN = {"complete": "finished", "cancelled": "cancelled", "error": "error"}
DEFAULT_PLAN_S = 3600  # a planned job without a file time is shown as one hour


async def async_setup_entry(
    hass: HomeAssistant, entry: U1ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the calendar when the option is on (an option change reloads the entry)."""
    if entry.runtime_data.options.get(CONF_CALENDAR):
        async_add_entities([PrintCalendar(entry.runtime_data)])


def _dt(ts: Any) -> datetime | None:
    return dt_util.utc_from_timestamp(ts) if isinstance(ts, (int, float)) and ts > 0 else None


class PrintCalendar(U1Entity, CalendarEntity):
    """Past, running and planned prints."""

    _attr_translation_key = "print_calendar"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "print_calendar")

    @property
    def available(self) -> bool:
        return self.coordinator.data is not None  # history and queue: also with the printer off

    def _events(self) -> list[CalendarEvent]:
        """All events the integration knows, oldest first."""
        de = self.hass.config.language.lower().startswith("de")
        data = self.coordinator.data
        out: list[CalendarEvent] = []
        for rec in (data.history if data else None) or []:
            start, end = _dt(rec.get("started")), _dt(rec.get("ended"))
            if start is None or end is None or end < start:
                continue
            word = (RESULT_DE if de else RESULT_EN).get(rec.get("result"), rec.get("result") or "")
            facts = [f"{round(rec['filament_g'])} g" if isinstance(rec.get("filament_g"), (int, float)) else None,
                     f"{rec['total_cost']:.2f}" if isinstance(rec.get("total_cost"), (int, float)) else None,
                     rec.get("error")]
            out.append(CalendarEvent(start=start, end=max(end, start + timedelta(minutes=1)),
                                     summary=f"{rec.get('name') or rec.get('file') or '?'} ({word})",
                                     description=" · ".join(str(f) for f in facts if f) or None,
                                     uid=f"print-{rec.get('started')}"))
        active = self.coordinator._print_state.get("active") or {}
        start = _dt(active.get("started"))
        if start is not None:
            eta = _dt(data.eta) if data and data.eta else None
            end = eta if eta and eta > start else dt_util.utcnow() + timedelta(minutes=1)
            out.append(CalendarEvent(start=start, end=end,
                                     summary=f"{active.get('name') or active.get('file') or '?'} ({'druckt' if de else 'printing'})",
                                     uid=f"print-{active.get('started')}"))
        files = {f.get("path"): f for f in self.coordinator._files}
        for job in (data.queue if data else None) or []:
            start = _dt(job.get("start_at"))
            if start is None:
                continue
            secs = (files.get(job.get("file")) or {}).get("time") or DEFAULT_PLAN_S
            out.append(CalendarEvent(start=start, end=start + timedelta(seconds=float(secs)),
                                     summary=f"{'Geplant' if de else 'Planned'}: {job.get('name') or job.get('file')}",
                                     uid=f"job-{job.get('id')}"))
        return sorted(out, key=lambda e: e.start)

    @property
    def event(self) -> CalendarEvent | None:
        """The running print, else the next planned one."""
        now = dt_util.utcnow()
        return next((e for e in self._events() if e.end > now), None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime,
                               end_date: datetime) -> list[CalendarEvent]:
        """Events overlapping the requested range."""
        return [e for e in self._events() if e.end > start_date and e.start < end_date]
