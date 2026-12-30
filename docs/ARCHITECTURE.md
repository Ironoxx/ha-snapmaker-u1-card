# Architecture

This document explains how the integration and the card fit together. It is
meant for contributors; user documentation lives in the [README](../README.md) and the other files in this folder.

## Overview

```
 Snapmaker U1 (Moonraker + Klipper, Snapmaker firmware)
   │  HTTP (status, files, history)        WebSocket (live subscription, print start)
   ▼                                        ▼
 api.py  MoonrakerClient  ◄──────────────  live.py  LiveListener
   │                                        │ status diffs
   ▼                                        ▼
 coordinator/  U1Coordinator  (one per config entry, polls + live updates)
   │  U1Data snapshot
   ├─► sensor.py / binary_sensor.py / switch.py / update.py   (entities)
   ├─► layer_view.py, video.py, upload.py, webrtc_view.py,     (HTTP views for the card)
   │   screen_view.py
   └─► services (__init__.py), voice.py (Assist intents)
                                              ▲
 frontend/src  ──esbuild──►  custom_components/.../frontend/snapmaker-u1-card.js
                             (served by the integration, reads entities + views)
```

The browser never talks to the printer. Everything goes through the Home
Assistant connection, so the card works the same locally, over VPN and through
Nabu Casa.

## Backend (`custom_components/snapmaker_u1_card`)

| Module | Responsibility |
|---|---|
| `__init__.py` | Entry setup, static paths and views, service registration |
| `api.py` | `MoonrakerClient` (HTTP + JSON-RPC over WebSocket) and `SpoolmanClient` |
| `live.py` | WebSocket subscription to `print_stats`, `toolhead`, `virtual_sdcard`, `exception_manager` plus every object of `machine_status.subscription()`; CPU temperature from `notify_proc_stat_update` |
| `machine_status.py` | 2.0, HA-free: which printer objects to subscribe to, turning their status into the card's values (named like the Moonraker integration's entities) and the G-code for the controls |
| `machine_entities.py`, `button.py`, `light.py` | 2.0: entities for those values (temperatures, targets, fans, speed, light, buttons); `add_machine()` in `sensor.py` adds each one when its value first appears |
| `settings_ws.py` | 2.0: websocket commands `snapmaker_u1_card/settings/get` and `/set` for the settings in the card; fields, labels and validation come from the options flow |
| `spool_catalog.py`, `spoolman_ws.py` | 2.1: suggestions for a new spool – own Spoolman filaments plus the SpoolmanDB catalogue (`/api/v1/external/filament`, cached for a day), searched over the websocket commands `snapmaker_u1_card/spoolman/catalog` and `/suggest` |
| `coordinator/` | Polling, print tracking and all feature logic (see below) |
| `parsing.py` | Pure data processing (no HA imports): slots, files, mapping, cost, print tracking |
| `layers.py` | G-code parser: layer paths for the layer view and a time profile for remaining time |
| `jobs.py` | Job queue and "pause at layer" copies of a print file |
| `stats.py` | 12-month statistics from Moonraker's history, maintenance planner |
| `spools.py` | Spoolman state: assignment per head, booking usage |
| `archive.py` | Timelapse backup to the HA media folder |
| `backup.py` | Daily backup of the printer configuration |
| `errors.py` | Firmware exception codes to plain language (German/English; other languages in `errors_i18n.py`) |
| `i18n.py`, `texts.py` | 2.7.1: messages made in Python in the language of Home Assistant; `tr(hass, de, en, name=…)`, other languages in `texts.py` by the English text. `tests/test_i18n.py` fails if one is missing |
| `chat_push.py` | 2.7.1: notifications to notify entities (Discord, Telegram …) |
| `machine.py` | Machine controls without HA: flow, bed mesh, top cover (purifier), head pick/park, G-code console rules |
| `voice.py` | Assist intents and the sentence files they need (written when missing, replaced only while byte-identical to a shipped version, by SHA-256) |
| `resource.py` | Registers the card as a dashboard resource from the integration's static path `/snapmaker_u1_card/card/` (second loading path); nothing goes to `/config/www` |
| `i18n.py` | German/English choice for messages created in Python |
| `sensor.py`, `binary_sensor.py`, `switch.py`, `select.py`, `number.py`, `update.py` | Entities (top cover entities are added once a cover is detected) |
| `layer_view.py`, `video.py`, `upload.py` | Authenticated HTTP endpoints used by the card |
| `webrtc_view.py` | Relays the camera-streamer WebRTC signalling (request/answer/candidates) to the paxx12 camera; the video flows browser ↔ printer |
| `screen.py`, `screen_view.py` | display mirror (paxx12, Bespok3d): detection apart from the cameras (panel size from the PNG or JPEG), fresh picture and touch relay for the card's display tab (admin only, inside the panel, rate limited, configured printer only) |
| `whats_new.py` | One persistent notification with the highlights after an update to a new minor version (texts per version in the module) |
| `blueprints.py`, `blueprints/` | Copies the shipped automation blueprints (status light) to `config/blueprints/automation/snapmaker_u1_card/`; an existing file is only replaced while byte-identical to a shipped version (`SHIPPED` hashes) |
| `webcam.py` | Camera detection (`live` / `still` / `wake` / `none`), images, wake-up, stream fallback |
| `camera.py` | Own camera entity: MJPEG pass-through (`live`) or still images (HA builds the stream) |
| `config_flow.py`, `diagnostics.py` | Setup/options UI and the diagnostics download |

### The coordinator package

`U1Coordinator` (`coordinator/core.py`) owns all state, persistence and the
poll loop. Feature logic lives in mixins that only add methods:

| Mixin | Topic |
|---|---|
| `SpoolMixin` (`spools.py`) | Spoolman sync and spool assignment |
| `PrintMonitorMixin` (`monitor.py`) | Layer view, firmware messages, print events, run-out checks, live updates |
| `PrintJobMixin` (`jobs.py`) | Starting prints, pause copies, the queue |
| `UpkeepMixin` (`upkeep.py`) | Statistics, maintenance, self test, firmware check, config backup |
| `MediaMixin` (`media.py`) | Timelapses, file list, file management, thumbnails |
| `NotifyMixin` (`notify.py`) | Print end, notifications with actions, result photo |
| `PowerMixin` (`power.py`) | Power switch, clean shutdown, auto-off, idle-off |
| `PrinterSettingsMixin` (`printer.py`) | Firmware preferences, setting a slot's filament, camera wake-up |
| `ProgressNotifyMixin` (`progress.py`) | Ongoing Android progress notification with push budget |
| `MachineMixin` (`machine.py`) | Flow, top cover fans, picking/parking heads, G-code console, `machine_command` (pause, homing, setpoints, switches) |

`data.py` holds the `U1Data` snapshot handed to entities; `helpers.py` holds
constants and pure helper functions.

### Data flow of one poll

1. Ask Moonraker for the printer objects (skipped while the power switch is off).
2. Track the print (`parsing.track_print`): start/end detection, energy and
   tool change deltas, cost. A finished print goes to `NotifyMixin._finished`.
3. Side tasks on their own intervals: file list (60 s, rarely while printing),
   timelapses (5 min), statistics, Spoolman, firmware check, backups.
4. Publish a new `U1Data`; entities and the card update.

The live subscription delivers changes immediately (`PrintMonitorMixin._on_live`);
while it is up, polling slows down to a 30 s consistency check.

### Persistence

Everything that must survive a restart (running print baseline, history,
queue, Spoolman bookings, maintenance, archive state) is stored with
`homeassistant.helpers.storage.Store` per config entry
(`.storage/snapmaker_u1_card.<entry_id>.print_switches`).

## Frontend (`frontend/src`)

The card is plain web components without a framework. Sources are ES modules,
bundled by esbuild into the single file the integration ships:

| File | Content |
|---|---|
| `index.js` | Entry point: registers both cards and the card picker entries |
| `const.js`, `i18n.js`, `format.js`, `color.js`, `styles.js`, `editor.js` | Shared constants, translations, formatting, colour helpers, CSS, visual editor |
| `card/card.js` | `SnapmakerU1Card`: lifecycle (config, hass, timers), composed from mixins |
| `card/*.js` | One mixin per topic: state, controls, tabs (overview, files, control, system, history, timelapse), layer view, layout, rendering, zoom, print dialog, camera, machine controls (bed mesh, top cover, console, head change), settings dialog, WebRTC, scanning spool labels with the HA app (`scan.js`, listens in on the frontend's app messages), loading/unloading several heads (`filament.js`), the RTSP stream through HA and the printer display (`display.js`) |
| `card/state.js` `_st()` | 2.0: answers `<domain>.<MACHINE_NS>_<key>` (`u1m`) from the integration's printer values; 2.5.0b3 (#23): only from there – no fallback to real HA states (Moonraker integration), a missing value is unknown |
| `card/mini.js` | `SnapmakerU1MiniCard`, a subclass without camera |

Rendering rules that matter:

- A full rebuild only happens when the structure changes (`RenderMixin._render`).
  Values are patched in place, so the camera `<img>` keeps its MJPEG connection.
- The camera stream only runs while the card is visible and not in edit mode;
  browsers allow only six connections per host over HTTP/1.1.
- UI texts are German in the source and translated with `tr()`; English lives
  in `EN` in `i18n.js`, Spanish, French, Italian, Dutch, Portuguese and Turkish in
  `i18n/<lang>.js` (missing entries fall back to English). Amounts use Home
  Assistant's currency (`hass.config.currency`) via `fmtMoney()` in `format.js`.

## Snapmaker specifics

Facts taken from Snapmaker's published firmware sources (u1-klipper, u1-moonraker):

- Prints with filament mapping can only be started over the WebSocket
  (`server.files.start_local_print`), not over HTTP.
- There is no "pause at layer" command; `PAUSE` is inserted into a copy of the file.
- The `camera` root is read-only; deleting timelapses goes through Snapmaker's
  internal camera service with undocumented parameters (probed once).
- Klipper semantics apply to G-code parsing: `G90` does not reset relative
  extrusion set by `M83` (Orca writes both).
- `virtual_sdcard.file_position` runs about 1-2 s ahead of the motion.
- Firmware preferences are changed with `SET_PRINT_PREFERENCES`, a slot's filament with
  `SET_PRINT_FILAMENT_CONFIG` (refused for official spools without `FORCE=1`); both in
  u1-klipper `print_task_config.py`. RFID tag data comes from `filament_detect.info`.
- Flow is `gcode_move.extrude_factor` (`M221`). The bed mesh is `bed_mesh.probed_matrix`
  (rows along Y, first row = `mesh_min` Y).
- The top cover is the `[purifier]` object (always configured); `power_detected` says whether
  one is plugged in. `SET_PURIFIER FAN=exhaust|inner SPEED=0..1`; modes 0 idle, 1 cool,
  2 preheat, 3 hot (u1-klipper `purifier.py`).
- Each head reports `state` (`PARKED` / `ACTIVATE`) from its park detector. `T<n> A0` switches to
  physical head n (without `A0` the filament mapping applies first; classic G-code command, so
  `A0`, not `A=0`), `PARK_<extruder>` parks the
  head on the carriage (u1-klipper `kinematics/extruder.py`).
- paxx12 SpoolLink keeps the spool per head in `print_task_config.filament_spool_id` and sets it with
  the macro `SET_SPOOL_ID CHANNEL=<n> SPOOL_ID=<id>`; Moonraker's `spoolman` component then books
  usage itself (`/server/info` components), so the integration does not.
- Bespok3d's Spoolman plugin (Moonraker component `spoolman_proxy`) keeps the spool per head in the
  variable `spool_id` of the macros `T0`–`T3`, set with `SET_GCODE_VARIABLE`; Moonraker books as with SpoolLink.
  Bespok3d itself: folder `bespok3d` in the config root.
- `AUTO_FEEDING_BATCH ACTION=START|DOING|END` loads/unloads several heads. While its variable `doing` is
  true the firmware refuses to start or resume a print, so END must always run (`_close_batch`, repeated
  after a restart of HA). `filament_soft` marks filament the printer does not unload by itself.
- Chamber heaters (paxx12, Bespok3d) are `heater_generic panda_breath` / `heater_generic dragonbreath`
  (+ `output_pin dragonbreath_filter`), found via `/printer/objects/list`.
- Nozzle per head: `extruder*.nozzle_diameter` / `nozzle_volume_type`; per file Snapmaker's
  Moonraker reports `nozzle_diameter_list`.
- display mirror: paxx12 lists it as webcam (`/screen/snapshot`, PNG in panel pixels, page `/screen/`); Bespok3d's *Remote Screen* uses the same addresses with a JPEG;
  `POST /screen/touch?a=down|move|up&x=&y=` injects a touch in the same pixels, without auth.
- paxx12 camera service (v4l2-mpp): `/webcam/stream.mjpg`, `/webcam/snapshot.jpg`, WebRTC page
  `/webcam/webrtc`; USB camera under `/webcam2/`; optional RTSP on ports 8554/8555.
- The stock camera stops after a while; `camera.start_monitor` (WebSocket, proxied by
  u1-moonraker `repeater.py` to the closed camera service) keeps it running.
