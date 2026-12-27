"""Snapmaker U1 Card: loaded filaments, files and starting prints with filament mapping.

The integration ships the Lovelace card itself and registers it with the
frontend, so no manual dashboard resource is needed.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from . import blueprints, naming, resource, settings_ws, spoolman_ws, whats_new
from .api import MoonrakerClient
from .const import (
    CARD_FILENAME,
    CARD_URL,
    CONF_API_KEY,
    CONF_AUTO_ON,
    CONF_FILES_LIMIT,
    DEFAULT_FILES_LIMIT,
    DEFAULT_PORT,
    DOMAIN,
    SERVICE_BACKUP_CONFIG,
    SERVICE_BACKUP_TIMELAPSES,
    SERVICE_MAINTENANCE_DONE,
    SERVICE_POWER_OFF,
    SERVICE_POWER_ON,
    SERVICE_QUEUE_ADD,
    SERVICE_QUEUE_CLEAR,
    SERVICE_QUEUE_MOVE,
    SERVICE_QUEUE_REMOVE,
    SERVICE_QUEUE_START,
    SERVICE_REFRESH,
    SERVICE_SET_FILAMENT,
    SERVICE_SET_PREFERENCE,
    SERVICE_SET_SPOOL,
    SERVICE_START_PRINT,
    START_WHEN,
)
from .coordinator import U1Coordinator
from .i18n import tr
from .images import ThumbView
from .layer_view import LayerView, TempsView
from .parsing import (
    DEFECT_NUMBERS,
    DEFECT_SELECTS,
    DEFECT_SENSITIVITIES,
    DEFECT_SWITCHES,
    DEFECT_WINDOW,
    ENTANGLE_SENSITIVITIES,
    PRINTER_PREFERENCES,
)
from .screen_view import ScreenSnapshotView, ScreenTouchView
from .stats import MAINTENANCE_ITEMS
from .upload import UploadView
from .video import DownloadView, GcodeView, MeshView, PushImageView, TimelapseView
from .voice import async_setup_voice
from .webrtc_view import WebrtcView

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.CALENDAR, Platform.CAMERA, Platform.EVENT, Platform.LIGHT, Platform.NUMBER, Platform.SELECT,
             Platform.SENSOR, Platform.SWITCH, Platform.TODO, Platform.UPDATE]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type U1ConfigEntry = ConfigEntry[U1Coordinator]

ATTR_ENTRY = "config_entry_id"

PRINT_FIELDS = {
    vol.Required("filename"): cv.string,
    vol.Optional("mapping"): vol.Schema(
        {vol.Coerce(int): vol.All(vol.Coerce(int), vol.Range(min=0, max=3))}
    ),
    vol.Optional("bed_leveling"): cv.boolean,
    vol.Optional("flow_calibration"): cv.boolean,
    vol.Optional("timelapse"): cv.boolean,
    vol.Optional("plate", default=1): vol.All(vol.Coerce(int), vol.Range(min=1)),
    # Pause before these layers (1 = first), e.g. to insert magnets or nuts
    vol.Optional("pause_layers"): vol.All(
        cv.ensure_list, [vol.All(vol.Coerce(int), vol.Range(min=1, max=100000))]
    ),
}
START_PRINT_SCHEMA = vol.Schema({**PRINT_FIELDS, vol.Optional(ATTR_ENTRY): cv.string})
QUEUE_ADD_SCHEMA = vol.Schema({
    **PRINT_FIELDS,
    # 2.4: start time (local time if no zone is given) and the "bed is clear" question at that time
    vol.Optional("start_at"): cv.datetime,
    vol.Optional("confirm_bed", default=True): cv.boolean,
    # 2.4.0b4: start right after the running/earlier job (always with the bed question)
    vol.Optional("after_prev", default=False): cv.boolean,
    # 2.5: start when power is cheap / PV surplus is enough; start_at is then the latest start
    vol.Optional("start_when"): vol.In(START_WHEN),
    vol.Optional(ATTR_ENTRY): cv.string,
})
JOB_SCHEMA = vol.Schema({vol.Required("job_id"): cv.string, vol.Optional(ATTR_ENTRY): cv.string})
QUEUE_MOVE_SCHEMA = vol.Schema({
    vol.Required("job_id"): cv.string,
    vol.Required("position"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional(ATTR_ENTRY): cv.string,
})
QUEUE_START_SCHEMA = vol.Schema({vol.Optional("job_id"): cv.string, vol.Optional(ATTR_ENTRY): cv.string})
MAINTENANCE_SCHEMA = vol.Schema({
    vol.Required("item"): vol.In(list(MAINTENANCE_ITEMS)), vol.Optional(ATTR_ENTRY): cv.string,
})
REFRESH_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY): cv.string})
SELF_TEST_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY): cv.string, vol.Optional("language"): cv.string})
EXCLUDE_SCHEMA = vol.Schema({vol.Required("name"): cv.string, vol.Optional(ATTR_ENTRY): cv.string})
PATH_SCHEMA = vol.Schema({vol.Required("path"): cv.string, vol.Optional(ATTR_ENTRY): cv.string})
MOVE_SCHEMA = vol.Schema({vol.Required("source"): cv.string, vol.Required("dest"): cv.string,
                          vol.Optional(ATTR_ENTRY): cv.string})
SET_SPOOL_SCHEMA = vol.Schema(
    {
        vol.Required("slot"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
        # Spoolman spool ID; 0 = deliberately no spool. Omitted = automatic.
        vol.Optional("spool_id"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(ATTR_ENTRY): cv.string,
    }
)
SET_PREFERENCE_SCHEMA = vol.Schema(
    {
        vol.Required("preference"): vol.In([*PRINTER_PREFERENCES, "entangle_sensitivity",
                                            *DEFECT_SWITCHES, *DEFECT_SELECTS, *DEFECT_NUMBERS]),
        # bool for switches, low | medium | high for entangle_sensitivity, low | high for the
        # AI detection, 1–20 for its check windows – checked per key in the handler
        vol.Required("value"): vol.Any(bool, int, str),
        vol.Optional(ATTR_ENTRY): cv.string,
    }
)
SET_FILAMENT_SCHEMA = vol.Schema(
    {
        vol.Required("slot"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
        vol.Required("type"): cv.string,
        vol.Optional("sub_type", default=""): cv.string,
        vol.Optional("vendor", default="Generic"): cv.string,
        vol.Optional("color"): cv.string,
        # Multi-colour spool: up to 5 hex colours
        vol.Optional("colors"): vol.All(cv.ensure_list, [cv.string], vol.Length(max=5)),
        # Overwrite an official Snapmaker spool (RFID data)
        vol.Optional("force", default=False): cv.boolean,
        vol.Optional(ATTR_ENTRY): cv.string,
    }
)
WEIGH_SPOOL_SCHEMA = vol.All(vol.Schema({
    vol.Optional("slot"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
    vol.Optional("spool_id"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Required("weight"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
    # True = weighed with the empty spool (its weight comes from Spoolman)
    vol.Optional("gross", default=True): cv.boolean,
    vol.Optional(ATTR_ENTRY): cv.string,
}), cv.has_at_least_one_key("slot", "spool_id"))
CREATE_SPOOL_SCHEMA = vol.Schema({
    vol.Optional("slot"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
    # material is needed unless an existing filament or a catalogue entry is given
    vol.Optional("material", default=""): vol.All(cv.string, vol.Length(max=32)),
    vol.Optional("filament_id"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Optional("external_id"): vol.All(cv.string, vol.Length(min=1, max=200)),
    vol.Optional("location"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("vendor", default="Generic"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("name"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("color"): vol.Match(r"^#?[0-9a-fA-F]{6}$"),
    vol.Optional("weight", default=1000): vol.All(vol.Coerce(float), vol.Range(min=1, max=10000)),
    vol.Optional("spool_weight"): vol.All(vol.Coerce(float), vol.Range(min=0, max=2000)),
    vol.Optional("price"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
    vol.Optional("remaining"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
    # 2.4: the other Spoolman fields worth keeping (filament part only for a new filament)
    vol.Optional("extruder_temp"): vol.All(vol.Coerce(int), vol.Range(min=150, max=350)),
    vol.Optional("bed_temp"): vol.All(vol.Coerce(int), vol.Range(min=0, max=150)),
    vol.Optional("density"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=3)),
    vol.Optional("diameter"): vol.All(vol.Coerce(float), vol.Range(min=1, max=3)),
    vol.Optional("article_number"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("lot_nr"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("comment"): vol.All(cv.string, vol.Length(max=1024)),
    # 2.4.0b3: the user's own Spoolman fields {key: value}
    vol.Optional("extra"): vol.Schema({cv.string: vol.Any(str, int, float, bool, list, None)}),
    vol.Optional("filament_extra"): vol.Schema({cv.string: vol.Any(str, int, float, bool, list, None)}),
    vol.Optional(ATTR_ENTRY): cv.string,
})
# 2.4: optional create_spool fields handed on as they are (see async_create_spool)
CREATE_SPOOL_EXTRA = ("extruder_temp", "bed_temp", "density", "diameter", "article_number", "lot_nr", "comment",
                      "extra", "filament_extra")
# 2.4.0b3: update_spool – spool fields and filament fields (filament_*), only what is given is changed
EXTRA_VALUES = vol.Schema({cv.string: vol.Any(str, int, float, bool, list, None)})
UPDATE_SPOOL_SCHEMA = vol.Schema({
    vol.Required("spool_id"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Optional("remaining"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=10000))),
    vol.Optional("initial_weight"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=10000))),
    vol.Optional("spool_weight"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=2000))),
    vol.Optional("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=10000))),
    vol.Optional("location"): vol.Any(None, vol.All(cv.string, vol.Length(max=64))),
    vol.Optional("lot_nr"): vol.Any(None, vol.All(cv.string, vol.Length(max=64))),
    vol.Optional("comment"): vol.Any(None, vol.All(cv.string, vol.Length(max=1024))),
    vol.Optional("extra"): EXTRA_VALUES,
    vol.Optional("filament_name"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("filament_vendor"): vol.All(cv.string, vol.Length(max=64)),
    vol.Optional("filament_material"): vol.All(cv.string, vol.Length(max=32)),
    vol.Optional("filament_color"): vol.Match(r"^#?[0-9a-fA-F]{6}$"),
    vol.Optional("filament_density"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=3)),
    vol.Optional("filament_diameter"): vol.All(vol.Coerce(float), vol.Range(min=1, max=3)),
    vol.Optional("filament_extruder_temp"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=150, max=350))),
    vol.Optional("filament_bed_temp"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=150))),
    vol.Optional("filament_article_number"): vol.Any(None, vol.All(cv.string, vol.Length(max=64))),
    vol.Optional("filament_extra"): EXTRA_VALUES,
    vol.Optional(ATTR_ENTRY): cv.string,
})
# 2.4: archive / restore / delete a spool from the card's Spoolman tab
SPOOL_ARCHIVE_SCHEMA = vol.Schema({
    vol.Required("spool_id"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Optional("archived", default=True): cv.boolean,
    vol.Optional(ATTR_ENTRY): cv.string,
})
SPOOL_DELETE_SCHEMA = vol.Schema({
    vol.Required("spool_id"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Optional(ATTR_ENTRY): cv.string,
})
SEND_GCODE_SCHEMA = vol.Schema({vol.Required("script"): cv.string, vol.Optional(ATTR_ENTRY): cv.string})
TOOL_CHANGE_SCHEMA = vol.Schema({
    vol.Required("head"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
    vol.Optional("action", default="pick"): vol.In(["pick", "park"]),
    vol.Optional(ATTR_ENTRY): cv.string,
})
FILAMENT_SCHEMA = vol.Schema({
    vol.Exclusive("head", "which"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
    # 2.7: several heads one after the other
    vol.Exclusive("heads", "which"): vol.All(
        cv.ensure_list, vol.Length(min=1), [vol.All(vol.Coerce(int), vol.Range(min=1, max=4))]),
    # stop: after the head that is being worked on (needs no head)
    vol.Required("action"): vol.In(["load", "unload", "stop"]),
    vol.Optional(ATTR_ENTRY): cv.string,
})
HEAD_MOVE_SCHEMA = vol.All(vol.Schema({
    vol.Optional("axis"): vol.In(["x", "y", "z"]),
    vol.Optional("distance"): vol.All(vol.Coerce(float), vol.Range(min=-100, max=100)),
    vol.Optional("position"): vol.In(["center", "front"]),
    vol.Optional(ATTR_ENTRY): cv.string,
}), cv.has_at_least_one_key("position", "axis"))
POWER_OFF_SCHEMA = vol.Schema(
    {vol.Optional("force", default=False): cv.boolean, vol.Optional(ATTR_ENTRY): cv.string}
)
POWER_ON_SCHEMA = vol.Schema(
    {vol.Optional("wait", default=False): cv.boolean, vol.Optional(ATTR_ENTRY): cv.string}
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card and register the services (once per Home Assistant start)."""
    frontend_dir = Path(__file__).parent / "frontend"
    thumb_dir = Path(hass.config.path(".storage", DOMAIN, "thumbs"))
    await hass.async_add_executor_job(lambda: thumb_dir.mkdir(parents=True, exist_ok=True))

    await hass.http.async_register_static_paths(
        [
            # 2.4: cached (31 days) – the URL changes with every new file, see resource.card_tag
            StaticPathConfig(CARD_URL, str(frontend_dir), cache_headers=True),
        ]
    )
    hass.http.register_view(ThumbView())  # 2.7: images only with login, signed link or token
    hass.http.register_view(TimelapseView())
    settings_ws.async_register(hass)
    spoolman_ws.async_register(hass)
    hass.http.register_view(GcodeView())
    hass.http.register_view(DownloadView())
    hass.http.register_view(MeshView())
    hass.http.register_view(PushImageView())
    hass.http.register_view(UploadView())
    hass.http.register_view(LayerView())
    hass.http.register_view(TempsView())
    hass.http.register_view(WebrtcView())
    hass.http.register_view(ScreenSnapshotView())
    hass.http.register_view(ScreenTouchView())
    # The version parameter (version + file hash, 2.4) forces browsers to reload the card
    # after an update; with it the card may be cached for long (cache_headers above).
    tag = await hass.async_add_executor_job(resource.card_tag, frontend_dir)
    add_extra_js_url(hass, f"{CARD_URL}/{CARD_FILENAME}?v={tag}")
    # Second loading path, independent of when the integration starts (see resource.py).
    await resource.async_install(hass)
    await resource.async_check_conflict(hass)
    await blueprints.async_install(hass)
    hass.data[DOMAIN] = {"thumb_dir": thumb_dir}
    await async_setup_voice(hass)

    async def start_print(call: ServiceCall) -> dict[str, Any]:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        try:
            return await coordinator.async_start_print(
                call.data["filename"], call.data.get("mapping"),
                bed_leveling=call.data.get("bed_leveling"),
                flow_calibration=call.data.get("flow_calibration"),
                timelapse=call.data.get("timelapse"),
                plate=call.data["plate"],
                pause_layers=call.data.get("pause_layers"),
                auto_on=bool(coordinator.options.get(CONF_AUTO_ON)),
            )
        except ValueError as err:  # invalid mapping
            raise ServiceValidationError(str(err)) from err

    async def refresh(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        coordinator.request_files_refresh()
        await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN, SERVICE_START_PRINT, start_print,
        schema=START_PRINT_SCHEMA, supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_REFRESH, refresh, schema=REFRESH_SCHEMA)

    async def set_spool(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        automatic = "spool_id" not in call.data
        spool_id = call.data.get("spool_id") or None
        await coordinator.async_set_spool(call.data["slot"] - 1, spool_id, automatic)

    hass.services.async_register(DOMAIN, SERVICE_SET_SPOOL, set_spool, schema=SET_SPOOL_SCHEMA)

    async def weigh_spool(call: ServiceCall) -> ServiceResponse:
        slot = call.data.get("slot")
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_weigh_spool(
            slot - 1 if slot else None, call.data.get("spool_id"), call.data["weight"], call.data["gross"])

    hass.services.async_register(DOMAIN, "weigh_spool", weigh_spool, schema=WEIGH_SPOOL_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)

    async def create_spool(call: ServiceCall) -> ServiceResponse:
        d = call.data
        slot = d.get("slot")
        return await _coordinator(hass, d.get(ATTR_ENTRY)).async_create_spool(
            slot - 1 if slot else None, d["material"], d.get("vendor", "Generic"), d.get("name"),
            d.get("color"), d["weight"], d.get("spool_weight"), d.get("price"), d.get("remaining"),
            d.get("filament_id"), d.get("external_id"), d.get("location"),
            extra={k: d[k] for k in CREATE_SPOOL_EXTRA if k in d})

    hass.services.async_register(DOMAIN, "create_spool", create_spool, schema=CREATE_SPOOL_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)

    async def update_spool(call: ServiceCall) -> ServiceResponse:
        d = call.data
        spool = {k: d[k] for k in ("remaining", "initial_weight", "spool_weight", "price", "location", "lot_nr",
                                   "comment", "extra") if k in d}
        filament = {k.removeprefix("filament_"): v for k, v in d.items() if k.startswith("filament_")}
        return await _coordinator(hass, d.get(ATTR_ENTRY)).async_update_spool(d["spool_id"], spool, filament)

    hass.services.async_register(DOMAIN, "update_spool", update_spool, schema=UPDATE_SPOOL_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)

    async def spool_archive(call: ServiceCall) -> ServiceResponse:
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_archive_spool(
            call.data["spool_id"], call.data["archived"])

    async def spool_delete(call: ServiceCall) -> ServiceResponse:
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_delete_spool(call.data["spool_id"])

    hass.services.async_register(DOMAIN, "spool_archive", spool_archive, schema=SPOOL_ARCHIVE_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    # Deleting cannot be undone (Spoolman drops the usage history too): admins only
    async_register_admin_service(hass, DOMAIN, "spool_delete", spool_delete, schema=SPOOL_DELETE_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)

    async def set_preference(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        key, value = call.data["preference"], call.data["value"]
        if key == "entangle_sensitivity":
            if value not in ENTANGLE_SENSITIVITIES:
                raise ServiceValidationError("value: low | medium | high")
        elif key in DEFECT_SELECTS:
            if value not in DEFECT_SENSITIVITIES:
                raise ServiceValidationError("value: low | high")
        elif key in DEFECT_NUMBERS:
            # 2.5.0b3: check window 1–20 (a text field may send "10")
            try:
                value = int(value) if not isinstance(value, bool) else None
            except (TypeError, ValueError):
                value = None
            if value is None or not DEFECT_WINDOW[0] <= value <= DEFECT_WINDOW[1]:
                raise ServiceValidationError("value: 1–20")
        else:
            try:
                value = cv.boolean(value)
            except vol.Invalid as err:
                raise ServiceValidationError("value: true | false") from err
        await coordinator.async_set_preference(key, value)

    async def set_filament(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_set_filament(
            call.data["slot"] - 1, call.data["type"], call.data.get("sub_type"),
            call.data.get("vendor"), call.data.get("color"), call.data["force"],
            colors=call.data.get("colors"),
        )

    hass.services.async_register(DOMAIN, SERVICE_SET_PREFERENCE, set_preference, schema=SET_PREFERENCE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SET_FILAMENT, set_filament, schema=SET_FILAMENT_SCHEMA)

    async def power_on(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_power_on(wait=call.data["wait"])

    async def power_off(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        # Validate right away (error goes to the caller), shut down in the background.
        force = call.data["force"]
        coordinator.check_power_off(force)
        hass.async_create_task(coordinator.async_power_off(force=force), f"{DOMAIN} power off")

    hass.services.async_register(DOMAIN, SERVICE_POWER_ON, power_on, schema=POWER_ON_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_POWER_OFF, power_off, schema=POWER_OFF_SCHEMA)

    async def queue_add(call: ServiceCall) -> dict[str, Any]:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        job = {k: v for k, v in call.data.items() if k not in (ATTR_ENTRY, "filename")}
        job["file"] = call.data["filename"].lstrip("/")
        if "mapping" in job:
            job["mapping"] = {str(k): v for k, v in job["mapping"].items()}
        if not job.get("after_prev"):
            job.pop("after_prev", None)
        if job.get("after_prev"):
            job.pop("start_at", None)
            job.pop("start_when", None)
        elif job.get("start_at") is not None:
            job["start_at"] = dt_util.as_utc(job["start_at"]).timestamp()
        elif not job.get("start_when"):
            job.pop("confirm_bed", None)  # only means something with a start time or condition
        return {"job": coordinator.queue_add(job)}

    async def queue_remove(call: ServiceCall) -> None:
        _coordinator(hass, call.data.get(ATTR_ENTRY)).queue_remove(call.data["job_id"])

    async def queue_move(call: ServiceCall) -> None:
        _coordinator(hass, call.data.get(ATTR_ENTRY)).queue_move(call.data["job_id"], call.data["position"])

    async def queue_start(call: ServiceCall) -> dict[str, Any]:
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY))
        try:
            return await coordinator.queue_start(call.data.get("job_id"))
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err

    async def queue_clear(call: ServiceCall) -> None:
        _coordinator(hass, call.data.get(ATTR_ENTRY)).queue_clear()

    async def maintenance_done(call: ServiceCall) -> None:
        _coordinator(hass, call.data.get(ATTR_ENTRY)).mark_maintenance(call.data["item"])

    async def backup_timelapses(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_backup_timelapses()

    hass.services.async_register(DOMAIN, SERVICE_QUEUE_ADD, queue_add, schema=QUEUE_ADD_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, SERVICE_QUEUE_REMOVE, queue_remove, schema=JOB_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_QUEUE_MOVE, queue_move, schema=QUEUE_MOVE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_QUEUE_START, queue_start, schema=QUEUE_START_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, SERVICE_QUEUE_CLEAR, queue_clear, schema=REFRESH_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_MAINTENANCE_DONE, maintenance_done, schema=MAINTENANCE_SCHEMA)
    async def backup_config_service(call: ServiceCall) -> ServiceResponse:
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_backup_config()

    hass.services.async_register(DOMAIN, SERVICE_BACKUP_CONFIG, backup_config_service, schema=REFRESH_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    async def file_details(call: ServiceCall) -> ServiceResponse:
        coord = _coordinator(hass, call.data.get(ATTR_ENTRY))
        return {"file": coord.images.add(await coord.async_file_details(call.data["path"]))}

    async def machine_command(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_machine_command(
            call.data["action"], call.data.get("target"), call.data.get("value"))

    hass.services.async_register(DOMAIN, "machine_command", machine_command, schema=vol.Schema({
        vol.Required("action"): vol.In(["pause", "resume", "cancel", "emergency_stop", "home", "set", "switch"]),
        vol.Optional("target"): cv.string,
        vol.Optional("value"): vol.Any(vol.Coerce(float), cv.boolean),
        vol.Optional(ATTR_ENTRY): cv.string,
    }))

    async def file_settings(call: ServiceCall) -> ServiceResponse:
        coord = _coordinator(hass, call.data.get(ATTR_ENTRY))
        return {"settings": await coord.async_file_settings(call.data["path"])}

    async def delete_file(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_delete_file(call.data["path"])

    async def move_file(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_move_file(call.data["source"], call.data["dest"])

    async def self_test(call: ServiceCall) -> ServiceResponse:
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_self_test(call.data.get("language"))

    hass.services.async_register(DOMAIN, "file_details", file_details, schema=PATH_SCHEMA,
                                 supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, "file_settings", file_settings, schema=PATH_SCHEMA,
                                 supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, "delete_file", delete_file, schema=PATH_SCHEMA)
    hass.services.async_register(DOMAIN, "move_file", move_file, schema=MOVE_SCHEMA)
    hass.services.async_register(DOMAIN, "self_test", self_test, schema=SELF_TEST_SCHEMA,
                                 supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, SERVICE_BACKUP_TIMELAPSES, backup_timelapses, schema=REFRESH_SCHEMA)

    async def exclude_object(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_exclude_object(call.data["name"])

    hass.services.async_register(DOMAIN, "exclude_object", exclude_object, schema=EXCLUDE_SCHEMA)

    async def send_gcode(call: ServiceCall) -> ServiceResponse:
        return await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_console(call.data["script"])

    async def tool_change(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_tool_change(
            call.data["head"] - 1, call.data["action"])

    # 2.7: any G-code, so admins only. Automations have no user and keep working.
    async_register_admin_service(hass, DOMAIN, "send_gcode", send_gcode, schema=SEND_GCODE_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "tool_change", tool_change, schema=TOOL_CHANGE_SCHEMA)

    async def filament(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data.get(ATTR_ENTRY))
        action = call.data["action"]
        if action == "stop":
            coord.stop_filament_batch()
        elif "heads" in call.data:
            await coord.async_filament_batch([h - 1 for h in call.data["heads"]], action)
        elif "head" in call.data:
            await coord.async_filament(call.data["head"] - 1, action)
        else:
            raise ServiceValidationError("head / heads: 1-4")

    hass.services.async_register(DOMAIN, "filament", filament, schema=FILAMENT_SCHEMA)

    async def move(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data.get(ATTR_ENTRY))
        if call.data.get("position"):
            await coord.async_move(preset=call.data["position"])
        else:
            await coord.async_move(call.data.get("axis"), call.data.get("distance"))

    hass.services.async_register(DOMAIN, "move", move, schema=HEAD_MOVE_SCHEMA)

    async def camera_wake(call: ServiceCall) -> None:
        await _coordinator(hass, call.data.get(ATTR_ENTRY)).async_camera_wake_once()

    hass.services.async_register(DOMAIN, "camera_wake", camera_wake, schema=REFRESH_SCHEMA)
    return True


def _coordinator(hass: HomeAssistant, entry_id: str | None) -> U1Coordinator:
    """Resolve the coordinator for a service call (optional config_entry_id)."""
    entries = [
        e for e in hass.config_entries.async_loaded_entries(DOMAIN)
        if entry_id in (None, e.entry_id)
    ]
    if not entries:
        raise ServiceValidationError(tr(hass, "Kein eingerichteter Snapmaker U1 gefunden.", "No configured Snapmaker U1 found."))
    if entry_id is None and len(entries) > 1:
        raise ServiceValidationError(tr(
            hass, "Mehrere Drucker eingerichtet – bitte config_entry_id angeben.",
            "Several printers configured - please pass config_entry_id.",
        ))
    return entries[0].runtime_data


async def async_setup_entry(hass: HomeAssistant, entry: U1ConfigEntry) -> bool:
    """Set up one printer: client, coordinator, platforms and live subscription."""
    client = MoonrakerClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
        entry.data.get(CONF_API_KEY) or None,
    )
    coordinator = U1Coordinator(
        hass, entry, client, hass.data[DOMAIN]["thumb_dir"],
        entry.options.get(CONF_FILES_LIMIT, DEFAULT_FILES_LIMIT),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    coordinator.start_live()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    # 2.4.2: a second printer renames the first one's device (naming.py)
    naming.async_refresh_device_names(hass)
    # After an update to a new minor version: one notification with the highlights
    if not hass.data[DOMAIN].get("whats_new_checked"):
        hass.data[DOMAIN]["whats_new_checked"] = True
        await whats_new.async_show(hass, getattr(entry, "created_at", None))
    return True


async def _reload(hass: HomeAssistant, entry: U1ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: U1ConfigEntry) -> bool:
    """Unload one printer and stop its background tasks."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: U1ConfigEntry) -> None:
    """Last printer removed: clean up the dashboard resource and the copy under /local."""
    if not [e for e in hass.config_entries.async_entries(DOMAIN) if e.entry_id != entry.entry_id]:
        await resource.async_uninstall(hass)
