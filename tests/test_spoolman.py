"""Spool management with Spoolman: assignment, manual choice, usage per head."""

from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402

from conftest import parsing as p  # noqa: E402
from tests.test_init import API, DOMAIN, mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, _status, auto_enable  # noqa: E402,F401

SM = "custom_components.snapmaker_u1_card.api.SpoolmanClient"


def _spool(sid, name, material, color, vendor="Generic", remaining=500.0, used=100.0, archived=False, last_used=None):
    return {"id": sid, "remaining_weight": remaining, "initial_weight": 1000.0, "used_weight": used,
            "archived": archived, "last_used": last_used,
            "filament": {"name": name, "material": material, "color_hex": color, "weight": 1000,
                         "vendor": {"name": vendor}}}


# sample setup: PLA black/white, PLA Silk bronze/gold
SLOTS = p.parse_slots({
    "filament_vendor": ["Generic"] * 4, "filament_type": ["PLA"] * 4,
    "filament_sub_type": ["", "", "Silk", "Silk"],
    "filament_color_rgba": ["000000FF", "FFFFFFFF", "6F4C2FFF", "FEE5A5FF"],
    "filament_exist": [True] * 4,
})
SPOOLS = [
    _spool(1, "PLA Schwarz", "PLA", "000000", remaining=650),
    _spool(2, "PLA Weiss", "PLA", "FFFFFF", remaining=900, used=100),
    _spool(3, "PLA Weiss", "PLA", "FFFFFF", remaining=120, used=880, last_used="2026-10-10T08:00:00"),
    _spool(4, "PLA Silk Bronze", "PLA", "6F4C2F", remaining=400),
    _spool(5, "PLA Silk Gold", "PLA", "FEE5A5", remaining=980),
    _spool(6, "PETG Rot", "PETG", "D32F2F", vendor="Snapmaker", used=0),
    _spool(7, "PLA Schwarz alt", "PLA", "000000", remaining=10, archived=True),
]


# ── Pure logic ──────────────────────────────────────────────────────────────
def test_suggest_spools_matches_material_color_and_prefers_recent():
    spools = [p.compact_spool(s) for s in SPOOLS]
    assert p.suggest_spools(SLOTS, spools) == {0: 1, 1: 3, 2: 4, 3: 5}
    # manual is fixed, a spool is never assigned twice
    assert p.suggest_spools(SLOTS, spools, {1: 2})[1] == 2
    # no matching material -> no assignment instead of a wrong spool
    petg_only = [p.compact_spool(SPOOLS[5])]
    assert p.suggest_spools(SLOTS, petg_only) == {0: None, 1: None, 2: None, 3: None}
    # archived spools never
    assert 7 not in p.suggest_spools(SLOTS, spools).values()
    # Blue PLA, but only white/gold/black PLA spools: no wrong spool
    blue = [{**SLOTS[3], "color": "#1E88E5"}]
    assert p.suggest_spools(blue, spools) == {3: None}
    # spool without a colour: the material is enough
    nocolor = [p.compact_spool({**SPOOLS[0], "filament": {**SPOOLS[0]["filament"], "color_hex": None}})]
    assert p.suggest_spools([SLOTS[0]], nocolor) == {0: 1}


def test_grams_per_slot_uses_map_table_and_cancel_ratio():
    rec = {"result": "complete", "map_table": [2, 0] + [0] * 30,
           "filaments": [{"index": 0, "weight": 10.0}, {"index": 1, "weight": 4.0}]}
    assert p.grams_per_slot(rec) == {2: 10.0, 0: 4.0}
    # two logical filaments on the same head are added up
    rec2 = {**rec, "map_table": [1, 1]}
    assert p.grams_per_slot(rec2) == {1: 14.0}
    # cancelled halfway
    rec3 = {**rec, "result": "cancelled", "filament_used": 500.0, "filament_total": 1000.0}
    assert p.grams_per_slot(rec3) == {2: 5.0, 0: 2.0}
    assert p.grams_per_slot({"filaments": []}) == {}


# ── Integration ────────────────────────────────────────────────────────────
@pytest.fixture
def spoolman():
    state = {"spools": [dict(s) for s in SPOOLS if not s["archived"]], "used": [], "fail": False}

    async def spools(self):
        if state["fail"]:
            from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError
            raise MoonrakerConnectionError("Spoolman nicht erreichbar")
        return [dict(s) for s in state["spools"]]

    async def use_weight(self, spool_id, grams):
        if state["fail"]:
            from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError
            raise MoonrakerConnectionError("weg")
        state["used"].append((spool_id, grams))
        for s in state["spools"]:
            if s["id"] == spool_id:
                s["remaining_weight"] -= grams
        return {}

    async def set_remaining(self, spool_id, grams):
        state.setdefault("set", []).append((spool_id, grams))
        for s in state["spools"]:
            if s["id"] == spool_id:
                s["remaining_weight"] = grams
        return {}

    with patch(f"{SM}.spools", spools), patch(f"{SM}.use_weight", use_weight), \
         patch(f"{SM}.set_remaining", set_remaining), \
         patch(f"{SM}.info", AsyncMock(return_value={"version": "0.27.0"})):
        yield state


def _real_slots(mock_client):
    st = mock_client["query"].return_value
    st["print_task_config"] = {
        **st["print_task_config"],
        "filament_vendor": ["Generic"] * 4, "filament_type": ["PLA"] * 4,
        "filament_sub_type": ["", "", "Silk", "Silk"],
        "filament_color_rgba": ["000000FF", "FFFFFFFF", "6F4C2FFF", "FEE5A5FF"],
        "filament_exist": [True] * 4, "extruder_map_table": list(range(4)) + [0] * 28,
    }


async def test_without_url_nothing_appears(hass: HomeAssistant, mock_client) -> None:
    await _setup(hass)
    attrs = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes
    assert "spoolman" not in attrs
    assert "spool" not in hass.states.get("sensor.snapmaker_u1_card_slot_1").attributes


async def test_assignment_manual_override_and_reset(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["online"] is True and sm["url"] == "http://spoolman.local:7912"
    assert {k: (v or {}).get("id") for k, v in sm["slots"].items()} == {"0": 1, "1": 3, "2": 4, "3": 5}
    assert hass.states.get("sensor.snapmaker_u1_card_slot_2").attributes["spool_remaining"] == 120

    # manual: head 2 gets spool 2
    await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 2}, blocking=True)
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["slots"]["1"]["id"] == 2 and sm["slots"]["1"]["manual"] is True
    # stays stable over further polls
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]["slots"]["1"]["id"] == 2

    # unknown spool is refused
    with pytest.raises(HomeAssistantError, match="Spool 99"):
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 99}, blocking=True)

    # different filament in head 2 -> manual assignment expires, automatic again
    mock_client["query"].return_value["print_task_config"]["filament_color_rgba"][1] = "000000FF"
    await _refresh(hass, entry)
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["slots"]["1"] is None or sm["slots"]["1"]["manual"] is False

    # back to automatic
    await hass.services.async_call(DOMAIN, "set_spool", {"slot": 3}, blocking=True)
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]["slots"]["2"]["id"] == 4


async def test_print_books_usage_per_head_and_retries(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    # file: two filaments; the print maps T0 -> head 3 (bronze), T1 -> head 1 (black)
    meta = {"filament_type": "PLA;PLA", "filament_colour": "#6F4C2F;#000000",
            "filament_weight": [12.0, 3.5], "filament_total": 5000.0}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        st = _status(mock_client, "printing", "nuss.gcode")
        st["print_task_config"]["extruder_map_table"] = [2, 0] + [0] * 30
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        # Spoolman fails at the print end: the booking stays pending
        spoolman["fail"] = True
        _status(mock_client, "complete", "nuss.gcode")
        await _refresh(hass, entry)
    assert spoolman["used"] == []
    assert len(coord.spools.queue) == 2
    last = hass.states.get("sensor.snapmaker_u1_card_print_history").attributes["prints"][0] \
        if hass.states.get("sensor.snapmaker_u1_card_print_history") else coord.data.history[0]
    assert {(s["slot"], s["spool_id"], s["grams"]) for s in last["spools"]} == {(2, 4, 12.0), (0, 1, 3.5)}

    # back again: booked later, exactly once
    spoolman["fail"] = False
    coord.spools.force()
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    assert sorted(spoolman["used"]) == [(1, 3.5), (4, 12.0)]
    assert coord.spools.queue == []
    assert all(sp["booked"] is True for sp in coord.data.history[0]["spools"]), "in der Historie als gebucht markiert"
    # before/after per spool: head 3 started with 400 g, Spoolman has 388 g left afterwards
    coord.spools.force()
    await _refresh(hass, entry)
    spools = {sp["spool_id"]: sp for sp in coord.data.history[0]["spools"]}
    assert spools[4]["before"] == 400.0 and spools[4]["after"] == 388.0
    assert coord.data.history[0]["spools_final"] is True
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["slots"]["2"]["remaining_weight"] == 388.0


async def test_no_booking_when_disabled(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912", spoolman_deduct=False)
    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [5.0]}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        _status(mock_client, "complete", "a.gcode")
        await _refresh(hass, entry)
    entry.runtime_data.spools.force()
    await _refresh(hass, entry)
    assert spoolman["used"] == []


async def test_queue_survives_restart(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [5.0]}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        spoolman["fail"] = True
        _status(mock_client, "complete", "a.gcode")
        await _refresh(hass, entry)
    assert len(coord.spools.queue) == 1
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(entry.runtime_data.spools.queue) == 1
    spoolman["fail"] = False
    entry.runtime_data.spools.force()
    await _refresh(hass, entry)
    assert spoolman["used"] == [(1, 5.0)]


async def test_options_validate_spoolman_url(hass: HomeAssistant, mock_client) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    entry = await _setup(hass)
    base = {"power": {"shutdown_host": True, "auto_on": False, "auto_off": False,
                      "auto_off_temp": 50, "auto_off_delay": 5},
            "notify": {"notify_events": ["complete"]}, "notify_2": {"notify_events_2": ["error"]}, "filament": {}, "files": {"files_limit": 24},
            "timelapse": {"timelapse_archive": False, "timelapse_keep": 5},
            "maintenance": {"maint_plate": 30, "maint_nozzle": 100, "maint_rails": 300, "maint_belts": 500, "maint_filter": 0}}
    with patch(f"{SM}.info", AsyncMock(side_effect=MoonrakerConnectionError("nein"))):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {**base, "spoolman": {"spoolman_url": "http://falsch:7912",
                                                     "spoolman_deduct": True, "spoolman_low": 100}})
    assert result["errors"] == {"base": "spoolman_unreachable"}
    with patch(f"{SM}.info", AsyncMock(return_value={"version": "0.27.0"})), \
         patch(f"{SM}.spools", AsyncMock(return_value=[])):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {**base, "spoolman": {"spoolman_url": "192.168.0.10:7912/",
                                                     "spoolman_deduct": True, "spoolman_low": 150}})
        await hass.async_block_till_done()
    assert result["type"] == "create_entry"
    assert entry.options["spoolman_url"] == "192.168.0.10:7912/"
    assert entry.options["spoolman_low"] == 150
    assert entry.runtime_data.spools.client.url == "http://192.168.0.10:7912"


# ── Choosing a spool loads its filament into the printer (1.6.0b2) ──────────
def test_spool_filament_mapping():
    to_fw = p.spool_filament
    assert to_fw(p.compact_spool(_spool(1, "PLA Matte Black", "PLA", "1C1C1C", vendor="GEEETECH"))) == {
        "type": "PLA", "sub_type": "Matte", "vendor": "GEEETECH", "color": "#1C1C1C", "colors": []}
    assert to_fw(p.compact_spool(_spool(2, "CR-PETG Black", "petg", "000000", vendor="Creality")))["sub_type"] == ""
    assert to_fw(p.compact_spool(_spool(3, "Seide", "PLA Silk", "FEE5A5")))["sub_type"] == "Silk"
    # characters Klipper would cut the command at are dropped
    assert to_fw(p.compact_spool(_spool(4, "x", "PLA", "FFFFFF", vendor='Bad"Vendor;#')))["vendor"] == "BadVendor"
    assert to_fw(p.compact_spool(_spool(5, "no material", "", "FFFFFF"))) is None
    assert to_fw(None) is None
    # multi-colour spool: colours go along (max 5)
    multi = _spool(6, "Silk Dual", "PLA Silk", None)
    multi["filament"]["multi_color_hexes"] = "C0C0C0,FFD700"
    assert to_fw(p.compact_spool(multi))["colors"] == ["#C0C0C0", "#FFD700"]


def test_filament_gcode_multi_colour():
    assert p.filament_gcode(1, "PLA", "Silk", "Generic", None, colors=["#c0c0c0", "#FFD700"]) == (
        'SET_PRINT_FILAMENT_CONFIG CONFIG_EXTRUDER=1 VENDOR="Generic" FILAMENT_TYPE="PLA" '
        'FILAMENT_SUBTYPE="Silk" COLOR_NUMS=2 COLORS=C0C0C0,FFD700 MULTI_MODE=0')
    six = ["#111111", "#222222", "#333333", "#444444", "#555555", "#666666"]
    assert "COLOR_NUMS=5 COLORS=111111,222222,333333,444444,555555 " in p.filament_gcode(0, "PLA", "", "", colors=six)
    # one colour: as before
    assert p.filament_gcode(0, "PLA", "", "", colors=["#FF0000"]).endswith("FILAMENT_COLOR_RGBA=FF0000FF")
    with pytest.raises(ValueError):
        p.filament_gcode(0, "PLA", "", "", colors=["#FF0000", "kaputt"])


async def test_choosing_spool_writes_filament(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_official"] = [False] * 4  # spools without RFID tag, like Thomas' heads
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        # Head 1 shows the stock "PLA Generic black", the spool is red PETG from Snapmaker
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 6}, blocking=True)
        gcode.assert_awaited_with('SET_PRINT_FILAMENT_CONFIG CONFIG_EXTRUDER=0 VENDOR="Snapmaker" '
                                  'FILAMENT_TYPE="PETG" FILAMENT_SUBTYPE="NONE" FILAMENT_COLOR_RGBA=D32F2FFF')
        # The printer reports the new filament: the manual choice must survive the changed fingerprint
        ptc["filament_vendor"][0], ptc["filament_type"][0], ptc["filament_color_rgba"][0] = "Snapmaker", "PETG", "D32F2FFF"
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
        assert sm["slots"]["0"]["id"] == 6 and sm["slots"]["0"]["manual"] is True
        assert hass.states.get("sensor.snapmaker_u1_card_slot_1").state.startswith("PETG")

        # Same filament already loaded: nothing written
        calls = gcode.await_count
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 6}, blocking=True)
        assert gcode.await_count == calls

        # Official RFID spool: the tag wins, only the assignment changes
        entry.runtime_data.data.slots[1]["official"] = True
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 1}, blocking=True)
        assert gcode.await_count == calls

        # During a print: assignment yes, filament only afterwards (2.7, #43: see test_filament_follows_after_print)
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 3, "spool_id": 2}, blocking=True)
        assert gcode.await_count == calls
        sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
        assert sm["slots"]["2"]["id"] == 2



async def test_filament_follows_after_print(hass: HomeAssistant, mock_client, spoolman) -> None:
    """2.7 (#43): a spool chosen during a print – the printer gets its filament when the print is over."""
    from custom_components.snapmaker_u1_card.api import MoonrakerError
    _real_slots(mock_client)
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_official"] = [False] * 4
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    mgr = entry.runtime_data.spools
    sm = lambda: hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]  # noqa: E731
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        for state in ("printing", "paused"):  # a pause is still the print (runout: new spool on the same head)
            _status(mock_client, state, "a.gcode")
            await _refresh(hass, entry)
            await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 6}, blocking=True)
            await _refresh(hass, entry)
            assert gcode.await_count == 0 and sm()["later"] == [0] and sm()["slots"]["0"]["id"] == 6
        assert mgr.as_stored()["spool_later"] == {"0": 6}, "survives a restart of Home Assistant"
        _status(mock_client, "complete", "a.gcode")
        await _refresh(hass, entry)
        await _refresh(hass, entry)  # without the live connection the state counts from the next poll on
        assert gcode.await_count == 1 and 'CONFIG_EXTRUDER=0 VENDOR="Snapmaker" FILAMENT_TYPE="PETG"' in gcode.await_args.args[0]
        assert sm()["later"] == []
        # the new filament belongs to this choice: the assignment stays
        ptc["filament_vendor"][0], ptc["filament_type"][0], ptc["filament_color_rgba"][0] = "Snapmaker", "PETG", "D32F2FFF"
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        assert sm()["slots"]["0"]["id"] == 6 and gcode.await_count == 1

        # changed again before the end: only the last choice counts; released: nothing is written
        _status(mock_client, "printing", "b.gcode")
        await _refresh(hass, entry)
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 1}, blocking=True)
        assert mgr.later == {"0": 1}
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 0}, blocking=True)
        assert mgr.later == {}
        # other filament was loaded meanwhile (assignment gone): dropped
        mgr.later = {"1": 6}
        _status(mock_client, "complete", "b.gcode")
        await _refresh(hass, entry)
        await _refresh(hass, entry)  # without the live connection the state counts from the next poll on
        assert gcode.await_count == 1 and mgr.later == {}

        # the printer refuses: a warning, no retry and no broken update
        _status(mock_client, "printing", "c.gcode")
        await _refresh(hass, entry)
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 1}, blocking=True)
        gcode.side_effect = MoonrakerError("no")
        _status(mock_client, "complete", "c.gcode")
        await _refresh(hass, entry)
        await _refresh(hass, entry)  # without the live connection the state counts from the next poll on
        assert entry.runtime_data.last_update_success and mgr.later == {}


async def test_choosing_multi_colour_spool(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    mock_client["query"].return_value["print_task_config"]["filament_official"] = [False] * 4
    multi = _spool(8, "Silk Dual", "PLA Silk", None, vendor="Eryone")
    multi["filament"]["multi_color_hexes"] = "C0C0C0,FFD700"
    spoolman["spools"].append(multi)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 8}, blocking=True)
        assert "COLOR_NUMS=2 COLORS=C0C0C0,FFD700" in gcode.await_args.args[0]
        # by hand through the service
        await hass.services.async_call(DOMAIN, "set_filament", {"slot": 2, "type": "PLA", "colors": ["#FF0000", "#00FF00", "#0000FF"]},
                                       blocking=True)
        assert "COLOR_NUMS=3 COLORS=FF0000,00FF00,0000FF" in gcode.await_args.args[0]


async def test_moonraker_books_itself(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Moonraker has [spoolman] (paxx12 SpoolLink): no own booking, but before/after in the history."""
    _real_slots(mock_client)
    mock_client["components"].return_value = ["file_manager", "spoolman", "spoollink"]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_spool_id"] = [5, 0, 0, 0]  # SpoolLink: head 1 holds spool 5
    await _refresh(hass, entry)
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["external_booking"] is True and sm["books"] is False and sm["spoollink"] is True
    assert sm["slots"]["0"]["id"] == 5 and sm["slots"]["0"]["source"] == "printer"
    assert sm["slots"]["1"] is None, "no own guessing with SpoolLink"

    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [20.0]}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        st = _status(mock_client, "printing", "a.gcode")
        st["print_task_config"]["extruder_map_table"] = [0] * 32
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        # Moonraker books while printing
        for s in spoolman["spools"]:
            if s["id"] == 5:
                s["remaining_weight"] -= 20.0
        _status(mock_client, "complete", "a.gcode")
        await _refresh(hass, entry)
    coord.spools.force()
    await _refresh(hass, entry)
    assert spoolman["used"] == [], "never booked twice"
    sp = coord.data.history[0]["spools"][0]
    assert sp["booked"] == "moonraker" and sp["before"] == 980.0 and sp["after"] == 960.0

    # choosing a spool goes through SpoolLink's own command
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 3}, blocking=True)
        gcode.assert_awaited_with("SET_SPOOL_ID CHANNEL=1 SPOOL_ID=3")
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 0}, blocking=True)
        gcode.assert_awaited_with("SET_SPOOL_ID CHANNEL=1 SPOOL_ID=0")
        with pytest.raises(HomeAssistantError, match="SpoolLink"):
            await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2}, blocking=True)


async def test_weigh_spool(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    for s in spoolman["spools"]:
        s["spool_weight"] = 200.0 if s["id"] == 1 else None
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    # head 1 has spool 1 (automatic); scale shows 742 g with the spool
    res = await hass.services.async_call(DOMAIN, "weigh_spool", {"slot": 1, "weight": 742},
                                         blocking=True, return_response=True)
    assert res["spool_id"] == 1 and res["remaining_weight"] == 542.0 and res["before"] == 650.0
    assert spoolman["set"] == [(1, 542.0)]
    # net weight, by ID
    await hass.services.async_call(DOMAIN, "weigh_spool", {"spool_id": 2, "weight": 300, "gross": False},
                                   blocking=True, return_response=True)
    assert spoolman["set"][-1] == (2, 300.0)
    # no empty spool weight known: gross refused with a hint
    with pytest.raises(HomeAssistantError, match="empty spool"):
        await hass.services.async_call(DOMAIN, "weigh_spool", {"spool_id": 2, "weight": 900},
                                       blocking=True, return_response=True)


async def test_bespok3d_spoolman_plugin(hass: HomeAssistant, mock_client, spoolman) -> None:
    """2.7: Bespok3d's plugin keeps the spool per head and lets Moonraker book: no guessing, no second booking."""
    from custom_components.snapmaker_u1_card.machine_status import HELPER_MACROS
    _real_slots(mock_client)
    mock_client["components"].return_value = ["file_manager", "spoolman", "spoolman_proxy"]
    mock_client["objects"].return_value = ["print_task_config", *(f"gcode_macro T{i}" for i in range(4)), *HELPER_MACROS]
    mock_client["folders"].return_value = ["bespok3d", "extended"]
    q = mock_client["query"].return_value
    for i, sid in enumerate((5, 0, "", None)):
        q[f"gcode_macro T{i}"] = {"spool_id": sid}
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    sm = lambda: hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]  # noqa: E731
    assert sm()["helper"] is True and sm()["spoollink"] is False and sm()["books"] is False
    assert sm()["slots"]["0"]["id"] == 5 and sm()["slots"]["1"] is None, "head 1 would be guessed as spool 1"

    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [20.0]}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        st = _status(mock_client, "printing", "a.gcode")
        st["print_task_config"]["extruder_map_table"] = [0] * 32
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        # a change during the print is the plugin's business, it is not refused
        with patch(f"{API}.gcode", AsyncMock()) as gcode:
            await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 3}, blocking=True)
            gcode.assert_awaited_once_with("SET_GCODE_VARIABLE MACRO=T1 VARIABLE=spool_id VALUE=3")
        _status(mock_client, "complete", "a.gcode")
        await _refresh(hass, entry)
    coord.spools.force()
    await _refresh(hass, entry)
    assert spoolman["used"] == [], "never booked twice"
    assert coord.data.history[0]["spools"][0]["booked"] == "moonraker"

    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        # spool 5 moves from head 1 to head 3: released there first
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 3, "spool_id": 5}, blocking=True)
        assert [c.args[0] for c in gcode.await_args_list] == [
            "SET_GCODE_VARIABLE MACRO=T0 VARIABLE=spool_id VALUE=None",
            "SET_GCODE_VARIABLE MACRO=T2 VARIABLE=spool_id VALUE=5"]
        assert sm()["slots"]["2"]["id"] == 5 and sm()["slots"]["0"] is None
        with pytest.raises(HomeAssistantError, match="Bespok3d"):
            await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2}, blocking=True)
    # self test and firmware entity name it
    assert hass.states.get("update.snapmaker_u1_card_firmware").attributes["bespok3d"] is True
    checks = {c["key"]: c for c in (await coord.async_self_test())["checks"]}
    assert "Spoolman" in checks["bespok3d"]["detail"] and "Bespok3d" in checks["spoolman_booking"]["detail"]


async def test_bespok3d_plugin_waits_for_the_macros(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Between knowing the plugin and reading its macros no spool is guessed."""
    from custom_components.snapmaker_u1_card.machine_status import HELPER_MACROS
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    coord.spools.mapping.clear()
    coord.spools.components = {"spoolman", "spoolman_proxy"}
    coord._objects = list(HELPER_MACROS)
    await _refresh(hass, entry)
    assert coord.spools.helper_wait and not coord.spools.mapping


async def test_spool_id_field_without_spoollink(hass: HomeAssistant, mock_client, spoolman) -> None:
    """paxx12's RFID patch adds filament_spool_id even with Spoolman off: own assignment then."""
    _real_slots(mock_client)
    mock_client["query"].return_value["print_task_config"]["filament_spool_id"] = [0, 0, 0, 0]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
    assert sm["spoollink"] is False and sm["books"] is True
    assert sm["slots"]["0"]["id"] == 1, "automatic assignment as before"


async def test_spoollink_takes_over_earlier_choice(hass: HomeAssistant, mock_client, spoolman) -> None:
    """A spool chosen in the card before SpoolLink was on is handed to the printer once."""
    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    with patch(f"{API}.gcode", AsyncMock()):
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 2}, blocking=True)
    # SpoolLink switched on in the firmware: printer knows no spool yet
    mock_client["components"].return_value = ["file_manager", "spoolman", "spoollink"]
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    coord = entry.runtime_data
    coord._boot_todo, coord._boot_at = {"components"}, 0.0  # components are read again after reconnecting
    coord._cpu_count = None
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        gcode.assert_any_await("SET_SPOOL_ID CHANNEL=1 SPOOL_ID=2")
        assert gcode.await_count == 1, "only the manual choice, only once"
        sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
        assert sm["slots"]["1"]["id"] == 2, "shown while the printer takes it over"
        # printer confirms
        ptc["filament_spool_id"] = [0, 2, 0, 0]
        await _refresh(hass, entry)
        assert gcode.await_count == 1
        assert hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]["slots"]["1"]["id"] == 2


async def test_spoollink_choice_shown_right_away(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    mock_client["components"].return_value = ["spoolman", "spoollink"]
    mock_client["query"].return_value["print_task_config"]["filament_spool_id"] = [0, 0, 0, 0]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    with patch(f"{API}.gcode", AsyncMock()):
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 3, "spool_id": 1}, blocking=True)
        sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
        assert sm["slots"]["2"]["id"] == 1
        await _refresh(hass, entry)  # printer still reports 0 a moment later: keep showing it
        assert hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]["slots"]["2"]["id"] == 1


async def test_spoollink_offers_last_spool_after_reload(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Unloading clears filament_spool_id: the head offers its previous spool, one tap restores it."""
    _real_slots(mock_client)
    mock_client["components"].return_value = ["spoolman", "spoollink"]
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_spool_id"] = [5, 0, 0, 0]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    sm = lambda: hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]  # noqa: E731
    assert sm()["slots"]["0"]["id"] == 5 and sm()["restore"] == {}
    # unload: the firmware clears filament and spool id
    ptc["filament_exist"][0] = False
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    await _refresh(hass, entry)
    assert sm()["restore"] == {}, "nothing to offer while empty"
    # reload (no RFID tag): offered, not set on its own
    ptc["filament_exist"][0] = True
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await _refresh(hass, entry)
        assert sm()["restore"]["0"]["id"] == 5 and sm()["slots"]["0"] is None
        gcode.assert_not_awaited()
        # one tap
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 5}, blocking=True)
        gcode.assert_awaited_with("SET_SPOOL_ID CHANNEL=0 SPOOL_ID=5")
    assert sm()["restore"] == {} and sm()["slots"]["0"]["id"] == 5
    # survives a restart
    ptc["filament_spool_id"] = [5, 0, 0, 0]
    await _refresh(hass, entry)
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    await _refresh(hass, entry)
    assert entry.runtime_data.spools.as_stored()["spool_last"] == {"0": 5}
    # choosing "no spool" explicitly: no more offer
    with patch(f"{API}.gcode", AsyncMock()):
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 1, "spool_id": 0}, blocking=True)
    await _refresh(hass, entry)
    assert sm()["restore"] == {}


async def test_spool_restored_automatically_with_option(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    mock_client["components"].return_value = ["spoolman", "spoollink"]
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_spool_id"] = [0, 3, 0, 0]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912", spool_restore="auto")
    await _refresh(hass, entry)
    ptc["filament_exist"][1] = False
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    await _refresh(hass, entry)
    ptc["filament_exist"][1] = True
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await _refresh(hass, entry)
        gcode.assert_awaited_once_with("SET_SPOOL_ID CHANNEL=1 SPOOL_ID=3")
        await _refresh(hass, entry)  # printer has not confirmed yet: not sent twice
        assert gcode.await_count == 1
    # not during a print
    ptc["filament_spool_id"] = [0, 3, 0, 0]
    await _refresh(hass, entry)
    ptc["filament_exist"][1] = False
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    await _refresh(hass, entry)
    ptc["filament_exist"][1] = True
    _status(mock_client, "printing", "a.gcode")
    with patch(f"{API}.gcode", AsyncMock()) as gcode, \
         patch(f"{API}.file_metadata", AsyncMock(return_value={})):
        await _refresh(hass, entry)
        gcode.assert_not_awaited()


async def test_offer_last_spool_without_spoollink(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Own assignment: the manual choice expires on unload and is offered again on reload."""
    _real_slots(mock_client)
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_official"] = [False] * 4
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    await _refresh(hass, entry)
    with patch(f"{API}.gcode", AsyncMock()):
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 6}, blocking=True)
    ptc["filament_vendor"][1], ptc["filament_type"][1], ptc["filament_color_rgba"][1] = "Snapmaker", "PETG", "D32F2FFF"
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    sm = lambda: hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]  # noqa: E731
    assert sm()["slots"]["1"]["id"] == 6
    # unload and reload: stock firmware reports "PLA Generic" again (no tag)
    ptc["filament_exist"][1] = False
    await _refresh(hass, entry)
    ptc["filament_exist"][1] = True
    ptc["filament_vendor"][1], ptc["filament_type"][1], ptc["filament_color_rgba"][1] = "Generic", "PLA", "00000000"
    await _refresh(hass, entry)
    assert sm()["slots"]["1"] is None and sm()["restore"]["1"]["id"] == 6
    # black PLA would match spool 1 automatically: the head waits for its own spool instead
    ptc["filament_color_rgba"][1] = "000000FF"
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    assert sm()["slots"]["1"] is None and sm()["restore"]["1"]["id"] == 6
    # one tap writes the spool's filament again
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call(DOMAIN, "set_spool", {"slot": 2, "spool_id": 6}, blocking=True)
        assert "PETG" in gcode.await_args.args[0]
    assert sm()["slots"]["1"]["id"] == 6 and sm()["restore"] == {}


async def test_spool_restore_off(hass: HomeAssistant, mock_client, spoolman) -> None:
    _real_slots(mock_client)
    mock_client["components"].return_value = ["spoolman", "spoollink"]
    ptc = mock_client["query"].return_value["print_task_config"]
    ptc["filament_spool_id"] = [5, 0, 0, 0]
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912", spool_restore="off")
    await _refresh(hass, entry)
    ptc["filament_exist"][0] = False
    ptc["filament_spool_id"] = [0, 0, 0, 0]
    await _refresh(hass, entry)
    ptc["filament_exist"][0] = True
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]["restore"] == {}


def test_find_or_build_filament():
    fils = [{"id": 4, "name": "PLA Matte", "material": "PLA", "color_hex": "1a1a1a", "vendor": {"id": 2}}]
    assert p.find_or_build_filament(fils, 2, "pla", "pla matte", "#1A1A1A", 1000, None) == (4, {})
    fid, body = p.find_or_build_filament(fils, 3, "PETG-CF", "PETG CF", "#ff0000", 750, 180, (250, 80))
    assert fid is None
    assert body == {"name": "PETG CF", "vendor_id": 3, "material": "PETG-CF", "density": 1.30, "diameter": 1.75,
                    "weight": 750.0, "color_hex": "ff0000", "spool_weight": 180.0,
                    "settings_extruder_temp": 250, "settings_bed_temp": 80}
    assert p.find_or_build_filament([], 1, "XYZ", "X", None, 1000, None)[1]["density"] == 1.24


async def test_create_spool(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Unknown spool: vendor and filament reused or created, spool created and assigned to the head."""
    _real_slots(mock_client)
    created = []
    vendors = [{"id": 1, "name": "Generic"}]
    filaments = [{"id": 9, "name": "PLA Silk", "material": "PLA", "color_hex": "6f4c2f", "vendor": {"id": 1}}]

    async def create(self, kind, data):
        new_id = 100 + len(created)
        created.append((kind, data))
        if kind == "spool":
            spoolman["spools"].append({"id": new_id, "archived": False, "remaining_weight": data["initial_weight"],
                                       "initial_weight": data["initial_weight"], "filament": {
                                           "id": data["filament_id"], "name": "PLA Silk", "material": "PLA",
                                           "color_hex": "6f4c2f", "vendor": {"id": 1, "name": "Generic"}}})
        return {"id": new_id}

    with patch(f"{SM}.vendors", AsyncMock(return_value=vendors)), \
         patch(f"{SM}.filaments", AsyncMock(return_value=filaments)), \
         patch(f"{SM}.create", create):
        entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
        await _refresh(hass, entry)
        # existing vendor and filament: only the spool is created
        res = await hass.services.async_call(DOMAIN, "create_spool", {
            "slot": 3, "material": "pla", "vendor": "generic", "name": "PLA Silk", "color": "#6F4C2F",
            "weight": 1000, "price": 19.99}, blocking=True, return_response=True)
        assert res == {"spool_id": 100, "filament_id": 9, "vendor_id": 1, "new_filament": False}
        assert created == [("spool", {"filament_id": 9, "initial_weight": 1000.0, "price": 19.99})]
        sm = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["spoolman"]
        assert sm["slots"]["2"]["id"] == 100, "assigned to head 3"
        # new vendor and filament
        created.clear()
        res = await hass.services.async_call(DOMAIN, "create_spool", {
            "material": "PETG", "vendor": "Sunlu", "color": "00ff00", "weight": 1000, "spool_weight": 150,
            "remaining": 1200}, blocking=True, return_response=True)
        assert [k for k, _ in created] == ["vendor", "filament", "spool"]
        assert created[0][1] == {"name": "Sunlu"}
        assert created[1][1]["name"] == "PETG" and created[1][1]["vendor_id"] == 100
        assert created[2][1] == {"filament_id": 101, "initial_weight": 1000.0, "spool_weight": 150.0,
                                 "remaining_weight": 1000.0}
        assert res["new_filament"] is True


def test_spoolman_prices():
    sp = {**SPOOLS[0], "price": 25.0}
    assert p.compact_spool(sp)["price_kg"] == 25.0
    # filament price, 750 g spool
    sp2 = {**SPOOLS[5], "initial_weight": 750.0, "filament": {**SPOOLS[5]["filament"], "price": 21.0}}
    assert p.compact_spool(sp2)["price_kg"] == 28.0
    assert p.compact_spool(SPOOLS[1])["price_kg"] is None
    spools = [p.compact_spool(s) for s in (sp, sp2, {**SPOOLS[1], "price": 15.0}, SPOOLS[2])]
    assert p.material_prices(spools) == {"PLA": 20.0, "PETG": 28.0}
    # the spool in the head beats the material price; logical filament 1 printed from head 2
    rec = {"result": "complete", "map_table": [0, 2],
           "filaments": [{"index": 0, "type": "PLA", "weight": 100.0}, {"index": 1, "type": "PLA", "weight": 50.0}]}
    assert p.summarize_print(rec, {"PLA": 20.0}, {2: 40.0})["filament_cost"] == 4.0  # 2.0 + 2.0
    # head 2 without spool price and no material price: no cost rather than half of it
    assert "filament_cost" not in p.summarize_print(rec, {}, {0: 10.0})


async def test_prices_from_spoolman(hass: HomeAssistant, mock_client, spoolman) -> None:
    """Spoolman average per material first, own price only where Spoolman has none."""
    _real_slots(mock_client)
    for s in spoolman["spools"]:
        s["price"] = 18.0 if s["filament"]["material"] == "PLA" else None
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912", filament_prices={"PLA": 30.0, "PETG": 25.0})
    await _refresh(hass, entry)
    coord = entry.runtime_data
    assert coord.filament_prices == {"PLA": 18.0, "PETG": 25.0}, "Spoolman beats own PLA price, own PETG fills the gap"
    assert coord.spool_prices()[0] == 18.0
    assert any(s.entity_id.endswith("cost_print") or "kosten" in s.entity_id for s in hass.states.async_all("sensor"))


EXTERNAL = [
    {"id": "polymaker_pla_black_1000_175", "manufacturer": "Polymaker", "name": "PolyTerra PLA Charcoal Black",
     "material": "PLA", "density": 1.31, "weight": 1000, "spool_weight": 140, "diameter": 1.75,
     "color_hex": "1A1A1A", "extruder_temp": 210, "bed_temp": 60},
    {"id": "esun_petg_multi_1000_175", "manufacturer": "eSUN", "name": "PETG Rainbow", "material": "PETG",
     "density": 1.27, "weight": 1000, "diameter": 1.75, "color_hexes": ["FF0000", "00FF00"]},
    {"id": "big_285", "manufacturer": "Polymaker", "name": "PLA 2.85", "material": "PLA", "density": 1.24,
     "weight": 750, "diameter": 2.85},
]


def test_spool_catalog_search():
    from custom_components.snapmaker_u1_card import spool_catalog as sc

    own = [sc.compact_own({"id": 9, "name": "PLA Silk", "material": "pla", "color_hex": "6f4c2f",
                           "vendor": {"id": 1, "name": "Polymaker"}, "weight": 1000})]
    ext = [sc.compact_external(f) for f in EXTERNAL[:2]]
    assert [c.lower() for c in ext[1]["colors"]] == ["#ff0000", "#00ff00"] and ext[0]["spool_weight"] == 140
    # every word must match; own filaments first
    hits = sc.search(own + ext, "polymaker pla")
    assert [h["key"] for h in hits] == ["f:9", "x:polymaker_pla_black_1000_175"]
    assert [h["key"] for h in sc.search(own + ext, "rainbow")] == ["x:esun_petg_multi_1000_175"]
    assert sc.search(own + ext, "", vendor="esun")[0]["vendor"] == "eSUN"
    body = sc.external_body(ext[1], 5)
    assert body["multi_color_hexes"] == "ff0000,00ff00" and "color_hex" not in body
    assert body["vendor_id"] == 5 and body["external_id"] == "esun_petg_multi_1000_175"
    body = sc.external_body(ext[0], 5)
    assert body["color_hex"] == "1a1a1a" and body["settings_extruder_temp"] == 210 and body["spool_weight"] == 140


async def test_create_spool_from_catalog(hass: HomeAssistant, mock_client, spoolman, hass_ws_client) -> None:
    """Suggestions over the websocket; a catalogue pick imports the filament once, an own one is reused."""
    _real_slots(mock_client)
    created = []
    vendors = [{"id": 1, "name": "Generic"}]
    filaments = [{"id": 9, "name": "PLA Silk", "material": "PLA", "color_hex": "6f4c2f",
                  "vendor": {"id": 1, "name": "Generic"}}]

    async def create(self, kind, data):
        new_id = 100 + len(created)
        created.append((kind, data))
        return {"id": new_id}

    with patch(f"{SM}.vendors", AsyncMock(return_value=vendors)), \
         patch(f"{SM}.filaments", AsyncMock(return_value=filaments)), \
         patch(f"{SM}.external_filaments", AsyncMock(return_value=EXTERNAL)), \
         patch(f"{SM}.create", create):
        entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
        await _refresh(hass, entry)
        ws = await hass_ws_client(hass)
        await ws.send_json({"id": 1, "type": f"{DOMAIN}/spoolman/catalog"})
        cat = (await ws.receive_json())["result"]
        assert cat["vendors"] == ["Generic", "eSUN", "Polymaker"], "own vendors first"
        assert "PETG" in cat["materials"] and cat["catalog"] == 2, "2.85 mm left out"
        await ws.send_json({"id": 2, "type": f"{DOMAIN}/spoolman/suggest", "query": "pla"})
        items = (await ws.receive_json())["result"]["items"]
        assert [i["source"] for i in items] == ["own", "db"]

        res = await hass.services.async_call(DOMAIN, "create_spool", {
            "external_id": "polymaker_pla_black_1000_175", "weight": 1000, "location": "Regal 2"},
            blocking=True, return_response=True)
        assert [k for k, _ in created] == ["vendor", "filament", "spool"]
        assert created[0][1] == {"name": "Polymaker"}
        assert created[1][1]["external_id"] == "polymaker_pla_black_1000_175"
        assert created[1][1]["name"] == "PolyTerra PLA Charcoal Black"
        assert created[2][1] == {"filament_id": 101, "initial_weight": 1000.0, "location": "Regal 2"}
        assert res["new_filament"] is True

        # imported before: reuse the filament with that external_id
        created.clear()
        filaments.append({"id": 101, "name": "PolyTerra PLA Charcoal Black", "material": "PLA",
                          "external_id": "polymaker_pla_black_1000_175", "vendor": {"id": 100, "name": "Polymaker"}})
        await hass.services.async_call(DOMAIN, "create_spool", {
            "external_id": "polymaker_pla_black_1000_175", "weight": 1000}, blocking=True, return_response=True)
        assert [k for k, _ in created] == ["spool"]

        # own filament by ID
        created.clear()
        res = await hass.services.async_call(DOMAIN, "create_spool", {"filament_id": 9, "weight": 750},
                                             blocking=True, return_response=True)
        assert created == [("spool", {"filament_id": 9, "initial_weight": 750.0})]
        assert res["filament_id"] == 9 and res["new_filament"] is False

        # neither material nor a filament
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "create_spool", {"weight": 1000}, blocking=True,
                                           return_response=True)


async def test_moonraker_without_spoollink_books_only_its_active_spool(hass: HomeAssistant, mock_client, spoolman) -> None:
    """2.3: Moonraker's [spoolman] without SpoolLink books its one active spool; the
    integration books the others (before 2.3 nobody booked them)."""
    _real_slots(mock_client)
    mock_client["components"].return_value = ["file_manager", "spoolman"]
    mock_client["spoolman_status"].return_value = {"spoolman_connected": True, "spool_id": 1}
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    await _refresh(hass, entry)
    mgr = coord.spools
    assert mgr.external_booking and not mgr.spoollink
    # the running print notes Moonraker's active spool
    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [20.0]}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        await _refresh(hass, entry)
    assert coord._print_state["active"]["moonraker_spools"] == [1]
    record = {"started": 1, "file": "a.gcode", "result": "complete", "map_table": [0, 2],
              "filaments": [{"index": 0, "weight": 3.5}, {"index": 1, "weight": 12.0}],
              "spool_ids": {"0": 1, "2": 4}, "moonraker_spools": [1]}
    queued = len(mgr.queue)
    booked = {b["spool_id"]: b["booked"] for b in mgr.book(record)}
    assert booked == {1: "moonraker", 4: False}
    assert [(q["spool_id"], q["grams"]) for q in mgr.queue[queued:]] == [(4, 12.0)]
    # older record without the list: Moonraker is assumed to book everything (as before)
    old = {**record, "started": 2}
    del old["moonraker_spools"]
    assert {b["booked"] for b in mgr.book(old)} == {"moonraker"}


def test_due_right_after_boot() -> None:
    """2.4: time.monotonic() counts from the host's boot – right after it, Spoolman is still due
    (this made a test fail now and then on a freshly started machine)."""
    from unittest.mock import MagicMock

    from custom_components.snapmaker_u1_card.spools import SpoolManager

    mgr = SpoolManager.__new__(SpoolManager)
    mgr.client = MagicMock()
    mgr._fetched = float("-inf")
    with patch("custom_components.snapmaker_u1_card.spools.time.monotonic", return_value=12.0):
        assert mgr.due(300)
        mgr.force()
        assert mgr.due(300)


async def test_spoolman_tab_with_printer_off_after_restart(hass: HomeAssistant, mock_client, spoolman) -> None:
    """2.4 (#17): HA restart with the printer off – the filaments sensor (and so the card's
    Spoolman tab) is there, with the last known heads; Spoolman keeps being refreshed."""
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    _real_slots(mock_client)
    entry = await _setup(hass, spoolman_url="http://spoolman.local:7912")
    coord = entry.runtime_data
    await _refresh(hass, entry)
    stored = coord._stored()
    assert stored["last_slots"]["slots"] and len(stored["last_slots"]["slots"]) == 4
    # restart: printer off, only the store is left
    mock_client["query"].side_effect = MoonrakerConnectionError("aus")
    with patch("homeassistant.helpers.storage.Store.async_load", AsyncMock(return_value=stored)):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    coord = entry.runtime_data
    assert coord.data.online is False and len(coord.data.slots) == 4, "last known heads"
    st = hass.states.get("sensor.snapmaker_u1_card_filaments")
    assert st.state != "unavailable" and st.attributes["spoolman"]["online"] is True
    # Spoolman refreshed while the printer stays off
    coord.spools.force()
    with patch.object(type(coord.spools), "async_refresh", AsyncMock(return_value=False)) as refresh:
        await _refresh(hass, entry)
    refresh.assert_awaited()
    # first start ever (nothing stored): available anyway because Spoolman is set up
    coord._prev = type(coord._prev)()
    coord.async_set_updated_data(coord._offline())
    await hass.async_block_till_done()
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").state != "unavailable"
