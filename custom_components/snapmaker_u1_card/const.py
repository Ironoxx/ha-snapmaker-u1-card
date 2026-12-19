"""Constants shared across the integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "snapmaker_u1_card"
VERSION = "2.7.0b2"

CONF_API_KEY = "api_key"
CONF_FILES_LIMIT = "files_limit"
CONF_POWER_SWITCH = "power_switch"
CONF_POWER_SENSOR = "power_sensor"
CONF_ENERGY_SENSOR = "energy_sensor"
CONF_ENERGY_PRICE_FIXED = "energy_price_fixed"  # fixed price per kWh (without price entity)
CONF_ENERGY_PRICE = "energy_price"  # Price entity (sensor/input_number)
CONF_AUTO_ON = "auto_on"
CONF_NOTIFY = "notify_targets"
CONF_NOTIFY_EVENTS = "notify_events"
# 2.3 (#15): second group with its own targets, events and Android channel
CONF_NOTIFY2 = "notify_targets_2"
CONF_NOTIFY2_EVENTS = "notify_events_2"
NOTIFY2_CHANNEL = "Snapmaker U1 2"
CONF_CAMERA = "camera"
CONF_SPOOLMAN_URL = "spoolman_url"
CONF_SPOOLMAN_DEDUCT = "spoolman_deduct"
CONF_SPOOLMAN_LOW = "spoolman_low"
CONF_SPOOL_RESTORE = "spool_restore"  # last spool after reloading a head: ask | auto | off
CONF_FILAMENT_PRICES = "filament_prices"  # {"PLA": 20.0, ...} per kg
CONF_SHUTDOWN_HOST = "shutdown_host"
CONF_AUTO_OFF = "auto_off"
CONF_AUTO_OFF_TEMP = "auto_off_temp"
CONF_AUTO_OFF_DELAY = "auto_off_delay"
CONF_ARCHIVE = "timelapse_archive"      # Back up timelapses to /media
CONF_ARCHIVE_KEEP = "timelapse_keep"    # keep this many newest on the printer (0 = never delete)
# Limits for the backup in the media folder (0 = no limit)
CONF_ARCHIVE_MAX = "timelapse_archive_max"    # newest videos kept
CONF_ARCHIVE_DAYS = "timelapse_archive_days"  # delete backups older than this
CONF_MAINTENANCE = "maintenance"        # {"plate": 30, ...} intervals in print hours
# 2.4: HA to-do lists, both off by default (no entity, no work while off)
CONF_CALENDAR = "calendar"  # 2.5: prints as a calendar (history, running, planned); off by default
CONF_TODO_MAINT = "todo_maintenance"      # due maintenance items, ticking one off = done
CONF_TODO_SHOPPING = "todo_shopping"      # spools below the low-stock threshold
CONF_SHOPPING_TARGET = "shopping_target"  # existing to-do list to add to; empty = own list
CONF_MAINTENANCE_MONTHS = "maintenance_months"  # {"rails": 1, ...} intervals in calendar months

DEFAULT_PORT = 80
DEFAULT_FILES_LIMIT = 24
DEFAULT_SHUTDOWN_HOST = True
DEFAULT_AUTO_OFF = False
DEFAULT_AUTO_OFF_TEMP = 50
DEFAULT_AUTO_OFF_DELAY = 5  # minutes
# 2.6: below this the inside of a closed U1 (electronics) often stays warm -> auto-off never fired
AUTO_OFF_TEMP_MIN = 35
# 2.6: cooling has stalled (hottest heater no longer drops by COOL_STEP within COOL_STALL_S)
# -> counts as cooled down, also in a warm room or in summer
COOL_STALL_S = 1800
COOL_STEP = 1.0
DEFAULT_AUTO_ON = False
NOTIFY_EVENTS = ("complete", "cancelled", "error", "paused", "alert", "first_layer", "almost_done", "last_layers",
                 "spool_low", "spool_runout", "bed_cool", "maintenance", "chamber_ready")
DEFAULT_NOTIFY_EVENTS = ["complete", "error", "paused", "alert", "spool_low", "spool_runout", "maintenance"]
# Group 2 is meant for what needs someone at the printer (other person or sound)
DEFAULT_NOTIFY2_EVENTS = ["error", "paused", "alert", "spool_runout"]
CONF_BED_COOL = "bed_cool_temp"
DEFAULT_BED_COOL = 35  # °C: the PEI plate releases the part
# 2.5.2: idle shutdown in minutes (also right after switching on when no print starts);
# the old hours option is still read until the options are saved once
CONF_IDLE_OFF = "idle_off_minutes"
CONF_IDLE_OFF_HOURS = "idle_off_hours"  # before 2.5.2
# 2.6 (#36): smoke detectors – on an alarm the power switch goes off at once
CONF_SMOKE = "smoke_sensors"
DEFAULT_IDLE_OFF = 0  # 0 = off
IDLE_WARN_S = 300  # push notification this many seconds before the idle shutdown


def idle_off_minutes(options: dict) -> float:
    """Idle shutdown in minutes; falls back to the old hours option (before 2.5.2)."""
    if CONF_IDLE_OFF in options:
        return float(options.get(CONF_IDLE_OFF) or 0)
    return float(options.get(CONF_IDLE_OFF_HOURS) or 0) * 60
RUNOUT_WARN_MIN = 30  # Spool runs out in less than x min -> push notification
EVENT_NOTIFY_ACTION = "mobile_app_notification_action"
# Snapmaker publishes the firmware sources with commits "Release firmware version x.y.z"
FIRMWARE_REPOS = ("Snapmaker/u1-moonraker", "Snapmaker/u1-klipper")
# 2.2: paxx12 Extended Firmware (releases "2.0.0-paxx12-24"); the old repo name redirects
PAXX_REPO = "paxx12-snapmaker-u1/SnapmakerU1-Extended-Firmware"
FIRMWARE_CHECK_S = 24 * 3600
CONF_ALMOST_DONE = "almost_done_minutes"
DEFAULT_ALMOST_DONE = 10  # minutes before the end
# 2.4.2 (#20): notify in the last N layers (event last_layers); 0 = off. The time estimate drifts,
# the layer count does not – N = 1 is the final layer.
CONF_LAST_LAYERS = "last_layers"
DEFAULT_LAST_LAYERS = 0
# 2.5: queued jobs that start when power is cheap or the sun delivers enough (``start_when``).
# Off until set: a price limit (currency/kWh, against the energy price the integration uses)
# and/or a sensor of the PV surplus (W or kW, positive = surplus / grid export).
CONF_PRICE_CHEAP = "price_cheap"
CONF_PV_SURPLUS = "pv_surplus_sensor"
CONF_PV_MIN_W = "pv_min_w"  # 0 = automatic: average power of the past prints
START_WHEN = ("cheap", "pv")
COND_HOLD_S = 300  # the condition has to hold this long (clouds, a short price dip)
PV_NEED_DEFAULT_W = 150  # before the first measured print
CONF_BACKUP = "config_backup"
DEFAULT_BACKUP = True
BACKUP_KEEP = 5
BACKUP_MAX_BYTES = 2 * 1024**2
BACKUP_DIR = "snapmaker_u1_backup"
HISTORY_SIZE = 20
DEFAULT_SPOOLMAN_DEDUCT = True
DEFAULT_SPOOLMAN_LOW = 100  # g
SPOOL_RESTORE_MODES = ("ask", "auto", "off")
DEFAULT_SPOOL_RESTORE = "ask"
SPOOLMAN_INTERVAL_S = 60
DEFAULT_ARCHIVE = False
DEFAULT_ARCHIVE_KEEP = 5
DEFAULT_ARCHIVE_MAX = 50
DEFAULT_ARCHIVE_DAYS = 0
STATS_INTERVAL_S = 900
UPLOAD_MAX_BYTES = 2 * 1024**3
TIMELAPSE_INTERVAL_S = 300
# Switch-on until Moonraker/Klipper are ready (the U1 boots in about 1-2 min).
POWER_ON_TIMEOUT_S = 240

# After machine.shutdown: wait until the printer stops answering
# (at most SHUTDOWN_MAX_S), then another SHUTDOWN_SETTLE_S for the
# file system, then power off.
SHUTDOWN_MAX_S = 60
SHUTDOWN_SETTLE_S = 10

EVENT_PRINT_FINISHED = f"{DOMAIN}_print_finished"

UPDATE_INTERVAL = timedelta(seconds=10)
# Live subscription is up: polling only as a consistency check (live.py)
LIVE_INTERVAL = timedelta(seconds=30)
FILES_INTERVAL = timedelta(seconds=60)

# The integration serves the card and the thumbnails itself. The paths
# must not be nested: a static path would otherwise swallow all
# sub-paths and the thumbnails would return 404.
CARD_URL = f"/{DOMAIN}/card"
CARD_FILENAME = "snapmaker-u1-card.js"
THUMB_URL = f"/{DOMAIN}/thumbs"

SERVICE_START_PRINT = "start_print"
SERVICE_REFRESH = "refresh"
SERVICE_POWER_ON = "power_on"
SERVICE_POWER_OFF = "power_off"
SERVICE_SET_SPOOL = "set_spool"
SERVICE_SET_PREFERENCE = "set_preference"
SERVICE_SET_FILAMENT = "set_filament"
SERVICE_QUEUE_ADD = "queue_add"
SERVICE_QUEUE_REMOVE = "queue_remove"
SERVICE_QUEUE_MOVE = "queue_move"
SERVICE_QUEUE_START = "queue_start"
SERVICE_QUEUE_CLEAR = "queue_clear"
SERVICE_MAINTENANCE_DONE = "maintenance_done"
SERVICE_BACKUP_CONFIG = "backup_config"
SERVICE_BACKUP_TIMELAPSES = "backup_timelapses"

# Timelapses go through an authenticated proxy of the integration
# (Range requests for the video player, no printer IP in the browser).
VIDEO_URL = f"/api/{DOMAIN}/video"
GCODE_URL = f"/api/{DOMAIN}/gcode"
DOWNLOAD_URL = f"/api/{DOMAIN}/download"  # 2.7: video downloads
MESH_URL = f"/api/{DOMAIN}/mesh"  # 2.7: bed mesh history as CSV/JSON
UPLOAD_URL = f"/api/{DOMAIN}/upload"

# Keep Snapmaker's camera service streaming (camera.start_monitor): off | printing | always.
# Stock firmware stops the camera after a while; modified firmware usually does not need it.
CONF_LIVE_BUDGET = "live_notify_budget"
CONF_LIVE_IMAGE = "live_notify_image"
# camera | thumbnail (slicer preview of the model) | off; older versions stored True/False
DEFAULT_LIVE_IMAGE = "camera"
LIVE_IMAGES = ("camera", "thumbnail", "off")
# 2.7: progress notification more often while the phone is connected locally (local push,
# companion app persistent connection) – not over the cloud relay, so outside the budget
CONF_LIVE_LOCAL = "live_notify_local"
DEFAULT_LIVE_LOCAL = False
# 2.7: progress, layer, end, temperatures, head and next pause written into the camera image
CONF_PUSH_INFO = "notify_image_info"
DEFAULT_PUSH_INFO = False
PUSH_IMAGE_URL = f"/api/{DOMAIN}/push_image"
# Tapping a notification opens this path/URL (e.g. /dashboard-drucker/0)
CONF_NOTIFY_URL = "notify_click_url"
DEFAULT_LIVE_BUDGET = 150  # progress updates per day and device
CONF_CAMERA_WAKE = "camera_wake"
CAMERA_WAKE_MODES = ("off", "printing", "always")
DEFAULT_CAMERA_WAKE = "off"
CAMERA_WAKE_S = 10

# 2.3: firmware messages kept for the system tab
ERROR_LOG_MAX = 15


def maint_guide_url(language: str | None) -> str:
    """2.5.0b2: Snapmaker's U1 maintenance guide (only linked); the Chinese page for zh."""
    lang = "zh" if str(language or "").lower().startswith("zh") else "en"
    return f"https://wiki.snapmaker.com/{lang}/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide"
