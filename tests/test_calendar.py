"""2.5: prints as a calendar – off by default, history + running + planned, no extra requests."""

import time
from datetime import timedelta

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.util import dt as dt_util  # noqa: E402

from tests.test_init import DOMAIN, mock_client  # noqa: E402,F401
from tests.test_jobs_ha import transfer  # noqa: E402,F401
from tests.test_power import _setup, auto_enable, notifications  # noqa: E402,F401

CAL = "calendar.snapmaker_u1_card_prints"


async def test_calendar_off_by_default(hass: HomeAssistant, mock_client, notifications) -> None:
    await _setup(hass)
    assert hass.states.get(CAL) is None


async def test_calendar_events(hass: HomeAssistant, mock_client, transfer, notifications) -> None:
    entry = await _setup(hass, calendar=True)
    coord = entry.runtime_data
    now = time.time()
    coord._print_state["history"] = [{"name": "Box", "file": "box.gcode", "result": "complete",
                                      "started": now - 7200, "ended": now - 3600, "filament_g": 21.4, "total_cost": 0.45}]
    coord._files = [{"path": "old.gcode", "name": "old", "time": 1800}]
    await hass.services.async_call(DOMAIN, "queue_add", {"filename": "old.gcode",
                                                         "start_at": (dt_util.utcnow() + timedelta(hours=2)).isoformat()},
                                   blocking=True)
    await coord.async_refresh()
    await hass.async_block_till_done()
    cal = next(e for e in hass.data["entity_components"]["calendar"].entities if e.entity_id == CAL)
    events = await cal.async_get_events(hass, dt_util.utcnow() - timedelta(days=1), dt_util.utcnow() + timedelta(days=1))
    assert [e.summary for e in events] == ["Box (finished)", "Planned: old"]
    assert events[0].description == "21 g · 0.45"
    assert (events[1].end - events[1].start).total_seconds() == 1800, "planned job lasts the file's time"
    assert cal.event.summary == "Planned: old", "next event"
