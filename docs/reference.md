# Entities and services

[← Back to the README](../README.md)

**Contents:** [Entities](#entities) · [Services](#services)

## Entities

Entity IDs follow the Home Assistant language at setup time; the English names are:

| Entity | Content |
|---|---|
| `sensor.…_filaments` | number of loaded slots, attribute `slots` with all four heads, `preferences` |
| `sensor.…_slot_1` … `_slot_4` | material of the slot or empty, colour and vendor as attributes, handy for automations |
| `sensor.…_print_files` | newest print files with filaments and thumbnail |
| `sensor.…_tool_changes` | total head changes (firmware counter), attribute `heads` per head with `switches`, `retries`, `errors`, `since_maintenance` |
| `sensor.…_tool_changes_print` | changes in the running print, otherwise the last one; attributes `in_progress`, `file`, `result`, `started`, `ended` |
| `switch.…_power` | safe power switch (only with a configured switch). **Automations should switch this one, not the plug directly.** |
| `sensor.…_energy_print` | kWh of the running or last print (only with an energy meter) |
| `sensor.…_cost_print` | energy cost so far or total cost of the last print; attributes `energy_cost`, `filament_cost` |
| `sensor.…_print_history` | count, attribute `prints` with the last 20 prints |
| `sensor.…_timelapses` | count, attribute `videos`; with backup also `archive` (backed-up videos, status); 2.7: every video has `dl` (id for `/api/snapmaker_u1_card/download/<entry>/tl|ar/<dl>`) |
| `sensor.…_queue` | number of jobs, attribute `jobs` (id, file, mapping, options, pauses) |
| `sensor.…_print_hours` | total print hours (Moonraker), attributes `months`, `totals`, `top_files` |
| `sensor.…_maintenance_due` | number of maintenance items due, attribute `items` |
| `sensor.…_printer_messages` | number of open firmware messages, attribute `errors` with text, hint and raw code (2.3: text in de, en, es, fr, it, nl, pt, tr), attribute `log` with the last 15 messages (time, text). 2.6.1 (#39): counts what the card shows – also feeder errors (attribute `feeder_errors`: head, error, e.g. a failed auto load) and `machine` (`abnormal` or `needs_user`) |
| `sensor.…_wlan_signal`, `sensor.…_emmc_wear` | 2.3, only with the paxx12 Extended Firmware: WLAN signal at the printer in dBm and used lifetime of the internal storage in % (attribute `pre_eol`: `normal`, `warning`, `urgent`); diagnostic, every 5 min |
| `sensor.…_time_remaining` / `sensor.…_finish_time` | remaining time and expected end of the running print |
| `sensor.…_next_pause` | 2.6 (#34): when the next planned pause comes (timestamp, rounded to the minute), attributes `layer`, `kind` (`pause` or `filament`), `count` (pauses still to come). From the print file the integration reads anyway: Orca's/PrusaSlicer's tags `; PAUSE_PRINT` and `; COLOR_CHANGE` (whatever the profile's pause G-code is), otherwise `PAUSE`, `M601`, `M600`, `M0`/`M1`, and the own "pause at layer". Time = remaining time × the share of the slicer's remaining time (`M73 R`) before the pause. The card shows it on the camera, top centre ("Pause in approx. 1 h 24 min · Layer 57") |
| `sensor.…_print_started` / `sensor.…_print_time` | 2.6 (#33): start of the running print (timestamp, HA shows "2 hours ago") and print time so far in whole minutes (Klipper's `print_duration`, without pauses); empty outside a print |
| `binary_sensor.…_live_connection` | live subscription to Moonraker up or not |
| `sensor.…_printer_values` | 2.0: state of Klipper, attributes `values` (all printer values for the card, named like the Moonraker integration's entities: `bed_temperature`, `extruder1_target`, `cavity_fan`, `led_cavity_led` …) and `attrs` (unit, slider range). Not recorded |
| `sensor.…_bed_temperature`, `sensor.…_nozzle_1_temperature` … `_4_…`, `sensor.…_chamber_temperature` | 2.0: temperatures |
| `sensor.…_active_nozzle_temperature` | 2.6 (#28): temperature of the nozzle on the carriage (`toolhead.extruder`), attributes `head` (1–4) and `target` |
| `sensor.…_progress`, `sensor.…_print_state`, `sensor.…_layer` | 2.0: progress in % (2.3: within the G-code only, without the slicer's header with its thumbnails and the config block at the end, like Mainsail/Fluidd), print state (`standby`, `printing`, `paused`, `complete`, `cancelled`, `error`), current layer (attribute `total_layer`; 2.6: named *Current layer*). 2.6 (#27): `sensor.…_remaining_layers` – layers still to print, empty outside a print |
| `sensor.…_machine_state` | 2.2: what the printer is doing, also outside a print (Snapmaker's `machine_state_manager`): `idle`, `printing`, `xyz_offset_calibrate`, `bed_leveling`, `flow_calibration`, `shaper_calibrate`, `upgrading`, `abnormal`, `screws_tilt_adjust`, `auto_load`, `auto_unload`, `manual_load`, `park_point_calibration`, `homing_origin_calibration`; attributes `action` (current step, e.g. `wait_nozzle_cooling`), `head` (1–4), `needs_user` (the display waits for a confirmation) |
| `number.…_bed_target`, `number.…_nozzle_1_target` … `_4_…`, `number.…_part_cooling_fan`, `number.…_speed_factor` | 2.0: target temperatures, part fan, speed |
| `button.…_pause_print`, `…_resume_print`, `…_cancel_print`, `…_emergency_stop`, `…_home_all_axes` | 2.0: print controls and homing |
| `light.…_chamber_light` | 2.0: chamber light (and further `led` objects of the printer) |
| `update.…_firmware` | installed and latest firmware |
| `switch.…_auto_replenish_filament`, `…_replenish_ignoring_colour`, `…_filament_entangle_detection`, `…_light_off_after_print` | firmware preferences (stored on the printer) |
| `select.…_entangle_detection_sensitivity` | `low`, `medium`, `high` |
| `switch.…_ai_camera_detection`, `…_ai_detection_spaghetti`, `…_ai_detection_dirty_bed`, `…_ai_detection_residue` | 2.5.0b3 (#22): the camera's AI detection – spaghetti (during the print), foreign objects on the bed (before the print, Snapmaker's "foreign object detection"; firmware key `clean_bed`), residue during print (off by default). 2.6 (#30): names changed from "dirty bed"/"residue"; entity IDs of existing installs stay, new installs get `…_foreign_objects_on_the_bed` / `…_residue_during_print`. (Klipper object `defect_detection`, `DEFECT_DETECTION_CONFIG`), stored by the printer like on the touchscreen; only on firmware that has it. Not the entangle detection (that one watches the filament path). The nozzle check cannot be switched by command – shown in the card only |
| `select.…_ai_detection_<kind>_sensitivity` | 2.5.0b3: `low`, `high` per kind |
| `number.…_ai_detection_<kind>_check_window` | 2.5.0b3: camera frames 1–20, disabled by default |
| `number.…_flow` | flow in % (M221, 50–150), also during a print |
| `sensor.…_bed_mesh_spread` | highest minus lowest probed point of the loaded bed mesh in mm; attributes `matrix`, `min`, `max`, `mean`, `profile`, `mesh_min`, `mesh_max`; 2.7: `measured_at`, `measured_first`, `history` (date/time and spread of the last 20 measurements) |
| `sensor.…_top_cover`, `number.…_top_cover_exhaust_fan`, `number.…_top_cover_circulation_fan` | only once a top cover is detected: chamber mode (`idle`, `cool`, `preheat`, `hot`), attributes `exhaust`, `inner`, `inner_rpm`, `filter_hours`, `desired_temp`; fans in % |
| `select.…_top_cover_mode`, `number.…_top_cover_chamber_target` | top cover mode (`idle`, `cool`, `preheat`, `hot`) and its chamber target in °C |
| `select.…_quiet_mode` | 2.6 (#32): `normal`, `reduced` (240 mm/s), `quiet` (170 mm/s) – limits the top speed with `SET_VELOCITY_LIMIT VELOCITY=…`, so the loud fast travel moves get slower while slow moves and the print speed stay; stays chosen (also after a printer restart, it is applied again) until set back to `normal`, which restores the configured `printer.max_velocity`. Attributes `max_velocity` (now), `configured_velocity`. The tool change speeds are fixed configuration and cannot be changed at runtime |

The attribute `head_states` of `sensor.…_filaments` says per head whether it is `parked` or `active` (on the carriage).

2.4: **`todo.…_maintenance`** and **`todo.…_filament_shopping_list`** – only when switched on in the options (off by default). Maintenance: due items (2.5.0b2: the description links Snapmaker's [maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), as do the card's maintenance panel and the *Guide* button of the *Maintenance due* notification), ticking one off = `maintenance_done` (the firmware's tool changer counter is reset on the printer). Shopping list: spools below the warning threshold, ticking off/removing is remembered until the spool is no longer low. With *Add to this to-do list* the items go to that list instead and the own list does not exist.

2.5: **`calendar.…_prints`** (option *Prints as a calendar*, Files section, off by default): past prints from the history (start → end, result, filament, cost), the running print (start → expected end) and planned jobs with a start time (start + the file's time). Built from data the integration has; no extra requests.

2.4: **`event.…_print_event`** fires for every event the notifications know – `complete`, `cancelled`, `error`, `paused`, `alert`, `first_layer`, `almost_done`, `last_layers` (2.4.2), `spool_low`, `spool_runout`, `bed_cool`, `maintenance`, `chamber_ready` – with `name`, `file`, `message`, independent of whether notifications are set up. In an automation: trigger *Entity → Print event*, condition on the event type (or a state trigger with attribute `event_type`).

The event `snapmaker_u1_card_print_finished` fires at every print end with `file`, `name`, `result`, `duration_s`, `tool_changes`, `energy_kwh`, `energy_cost`, `filament_g`, `filament_cost`, `total_cost`, for your own automations.

## Services

### `snapmaker_u1_card.start_print`

```yaml
action: snapmaker_u1_card.start_print
data:
  filename: Benchy_PLA.gcode
  mapping: {"0": 2, "1": 0}   # filament 1 → head 3, filament 2 → head 1; omit = automatic
  bed_leveling: true
  flow_calibration: false
  timelapse: false
```

Without `mapping` the service uses the same suggestion as the card. With `pause_layers: [12, 40]` the printer pauses before these layers.

**How "pause at layer" works.** Neither Klipper nor the U1 firmware has a command for it. The integration therefore creates a copy of the file (`<name>.u1pause-12-40.gcode`), writes `PAUSE` before the layer change (`;LAYER_CHANGE` from Orca/Snapmaker Orca, Cura markers too) and prints the copy. The firmware handles `PAUSE` in files explicitly. The copy is hidden in the file list and deleted after the print; the history shows the original file. Resume on the display or with the button in the card.

### Queue

```yaml
action: snapmaker_u1_card.queue_add      # same fields as start_print
data: {filename: Holder.gcode, mapping: {"0": 1}, pause_layers: [8]}
action: snapmaker_u1_card.queue_start    # start the first job (or job_id)
action: snapmaker_u1_card.queue_move     # job_id, position (0 = front)
action: snapmaker_u1_card.queue_remove   # job_id
action: snapmaker_u1_card.queue_clear
```

Moonraker's own queue (`[job_queue]`) is not loaded on the U1 and knows nothing about filament mapping, so the integration keeps its own list. It survives restarts. After a print a "Next job waiting" notification is sent (to the configured services).

2.4: **Start time.** `queue_add` with `start_at` (date and time; without a zone in Home Assistant's time zone) plans the job; in the print dialog: *Start time (queue)* → *Schedule*. 2.5.0b2: the dialog has its own picker – quick picks (*In 1 h*, *Today 20:00/22:00*, *Tomorrow 07:00*, *Right after*), *Own time* with today/tomorrow/the day after, a month calendar and a clock face (hours on a double ring, inside 0–11, outside 12–23, then minutes; tap = 5 min, drag = exact, keys ±1/±5); a time in the past cannot be planned. One bed question when planning: *ask at the start time* (`confirm_bed: true`) or *the bed is empty now* (`confirm_bed: false`). Notifications are short, e.g. *Box · 07:30: bed clear?*. At that time:
- `confirm_bed: true` (default): a notification (group 1) asks *Bed clear – start*; the button starts the job, so does *Start* on the job in the card. Without a confirmation the job waits.
- `confirm_bed: false`: the job starts on its own as soon as the printer is free (switched on first with *auto on*); still printing = it waits for the end.
- A time that passed while Home Assistant was not running is never made up for: the job is marked *missed* and announced. A refused start is kept on the job (*failed: …*) and announced, not retried.
- 2.4.0b4: **a print ended in between** (the bed has a part on it): the question is always asked, also with `confirm_bed: false`. Only a job whose printer stayed untouched since it was planned starts on its own. Due while another print runs: the job waits for its end (`wait`), then asks. Never two jobs at once – one after the other.
- 2.4.0b4: **right after** (`after_prev: true`, print dialog: *Print right after*): no start time; the job waits for the running print or the job before it and then always asks about the bed (with a camera image when a camera is set up).
- The print dialog warns when a start time overlaps the running print or another planned job (start + file time).

- 2.7: **Done at approx.** In the print dialog the time can also be the wanted end (*Start at* / *Done at approx.*). The start is the end minus the expected duration: slicer time × this printer's speed factor + the start sequence (rest of the sequence, bed leveling if on, flow calibration per head used if on). The parts are learned from the last finished prints (machine state during the start sequence, history field `prep_phases`), until then start values (5 min, 7 min, 2 min per head). Only ends that can still be reached are offered; the dialog says that the time is approximate and based on the slicer time. The job is planned with the computed start (`start_at`). Files sensor attribute `start_model` (`base_s`, `leveling_s`, `flow_head_s`, `factor`, `learned`).
- 2.5 (**experimental**): **start when** (`start_when: cheap | pv`, print dialog: *Start when …*): the job starts once the energy price is at or below *“Cheap power” below*, or the PV surplus sensor covers the print (*PV surplus needed*, else the average power of past prints) – each held for 5 minutes. A `start_at` is then the latest start. Then the same bed rules as above. Only state changes of the two entities are followed, and only while such a job waits; a fixed price is never "cheap". Offered in the card only when set up (Settings → Power).

```yaml
action: snapmaker_u1_card.queue_add
data: {filename: Holder.gcode, start_at: "2026-11-20 06:30:00", confirm_bed: true}
```

The job's attribute `sched` in the queue sensor: empty (waiting for its time), `wait` (printer busy or an earlier job first, 2.4.0b4), `confirm`, `due`, `starting`, `missed`, `error` (with `sched_error`). `bed_used: true` = a print ended since the job was planned; `after_prev: true` = right after.

### `snapmaker_u1_card.maintenance_done` / `backup_timelapses` / `backup_config`

`item: plate | nozzle | rails | belts | filter | carbon_rods | lead_screws | coupling | pogo` resets the maintenance counter. `backup_timelapses` backs up right away and then cleans up the printer. `backup_config` backs up the printer configuration right away and responds with `status` (`saved`, `unchanged`, `empty`), the number of files, skipped files and the existing snapshots.

### `snapmaker_u1_card.set_filament` / `set_preference`

```yaml
action: snapmaker_u1_card.set_filament   # spool without RFID tag; not during a print
data:
  slot: 2            # head 1–4
  type: PETG
  sub_type: HF       # optional
  vendor: Generic    # optional
  color: "#1B5E20"   # optional
  colors: ["#C0C0C0", "#FFD700"]   # optional: multi-colour spool (up to 5), replaces color
  force: false       # true = also overwrite an official Snapmaker spool

action: snapmaker_u1_card.set_preference
data:
  preference: auto_replenish   # replenish_ignore_color | entangle_detect | end_led_off | entangle_sensitivity
                               # 2.5.0b3: defect_detection | defect_noodle | defect_clean_bed | defect_residue
                               #          defect_<kind>_sensitivity | defect_<kind>_window
  value: true                  # entangle_sensitivity: low | medium | high; defect_…_sensitivity: low | high; defect_…_window: 1–20
```

Both go to the firmware (`SET_PRINT_FILAMENT_CONFIG`, `SET_PRINT_PREFERENCES` from u1-klipper `print_task_config.py`). The printer stores the values itself, the display shows them too.

### `snapmaker_u1_card.send_gcode` / `tool_change`

```yaml
action: snapmaker_u1_card.send_gcode     # returns the printer's answers
data:
  script: |
    M105
    SET_GCODE_OFFSET Z_ADJUST=-0.02
response_variable: answer                # {script, ok, error, responses}

action: snapmaker_u1_card.tool_change    # not during a print
data:
  head: 3          # 1–4
  action: pick     # pick = take this head, park = put the head on the carriage back
```

`send_gcode` takes at most 20 lines. 2.7: administrators only (any G-code is possible); automations keep working, the console in the card is hidden for other users. While a print runs only tuning is allowed: temperatures (`M104`, `M140`, `SET_HEATER_TEMPERATURE`), fans (`M106`, `M107`, `SET_FAN_SPEED`), speed and flow (`M220`, `M221`), `SET_GCODE_OFFSET`, `SET_PRESSURE_ADVANCE`, `SET_VELOCITY_LIMIT`, `SET_RETRACTION`, `SET_LED`, `SET_PURIFIER`, messages, `PAUSE`/`RESUME`/`CANCEL_PRINT`, `EXCLUDE_OBJECT`, `M112` and read-only `GET_…`/`QUERY_…` commands. Everything that moves, homes, probes or changes heads is refused until the print is over. A refusal by the firmware comes back as `ok: false` with the message. The answers are read from Moonraker's gcode store.

`tool_change` uses the firmware's own commands (`T<n> A0` takes physical head n without filament mapping, `PARK_EXTRUDER…` parks the head on the carriage). The printer homes X/Y first if needed.

### `snapmaker_u1_card.filament`

2.1.3: load or unload a head's filament, the firmware's own way (also the buttons in the card's head dialog). Locked during a print.

```yaml
action: snapmaker_u1_card.filament
data:
  head: 2           # 1–4
  action: unload    # unload, load or stop
```

2.7: several heads one after the other with `heads` instead of `head`:

```yaml
action: snapmaker_u1_card.filament
data:
  heads: [1, 2, 4]
  action: load
```

This uses the firmware's `AUTO_FEEDING_BATCH`, which preheats the next head meanwhile (without that macro the heads run one by one). Heads that cannot do it right now are skipped; if none is left, the call is refused. An error ends the job. `action: stop` stops after the current head. Progress: attribute `filament_job` of the filaments sensor (`action`, `running`, `stopping`, `error`, `heads` with `head` 0–3, `state` waiting/running/done/skipped/error/stopped and `reason`).

Soft filament (TPU, PVA, PEBA; `print_task_config.filament_soft`) is refused for `unload`.

`unload` runs the same steps as the firmware's "unload at the end of the print": `AUTO_FEEDING EXTRUDER=<n> UNLOAD=1 STAGE=prepare` (move to the discard position, heat to the filament's temperature) and then `STAGE=doing` (pull back, cut, heater off). `load` sends `AUTO_FEEDING EXTRUDER=<n> LOAD=1`: the feeder pulls in a filament waiting at its inlet; without filament, or with the feeder's auto mode off, the firmware does nothing. The call returns when the printer is done (a few minutes).

2.2: the service checks first (feeder and head sensor): loading needs filament waiting at the feeder and none in the head, unloading needs filament in the head; otherwise it refuses with the reason. Afterwards it checks the result: after loading the head sensor must see filament; after unloading the feeder must report it as done (2.7.0b6: the end of the filament stays at the head sensor until you pull it out). `tool_change` likewise checks that the head really was picked or parked.

### `snapmaker_u1_card.move`

2.3: move the head by hand (also the *Move* pad in the card's control tab). Locked during a print and while the printer runs something else (calibration, loading); needs homed axes.

```yaml
action: snapmaker_u1_card.move
data:
  axis: x          # x, y or z
  distance: -10    # mm, −100 … 100
```

```yaml
action: snapmaker_u1_card.move
data:
  position: front  # center or front of the plate
```

Moves stay over the plate (X 0–271, Y 0–270 – behind Y 270 is the dock zone; Z at least 1 mm). The target is absolute and clamped to these limits; the move runs in its own G-code state (`SAVE_GCODE_STATE` … `RESTORE_GCODE_STATE`). Before a fixed position the nozzle goes up to 30 mm if it is lower. A head standing in the dock zone is refused (home first).

### `snapmaker_u1_card.machine_command`

2.0: what the card's controls send, usable in automations too. `action`: `pause`, `resume`, `cancel`, `emergency_stop`, `home` (`target`: `all`, `x`, `y`, `z`; locked during a print), `set` (`target`: `bed_target`, `extruder…_target`, `fan_speed`, `speed_factor`, `<fan>_speed`; `value`: number) or `switch` (`target`: `output_pin_<name>`, `led_<name>`; `value`: on/off). Only objects the printer reports are accepted, values are clamped (bed 0–120 °C, nozzle 0–300 °C, speed 10–300 %).

```yaml
action: snapmaker_u1_card.machine_command
data: { action: set, target: bed_target, value: 60 }
```

### `snapmaker_u1_card.refresh`

Reloads file list, timelapses and filaments right away.

### `snapmaker_u1_card.power_on` / `power_off`

Switch on (optionally `wait: true`: only return once Klipper is ready) or switch off safely: shut down (`machine.shutdown`), wait until the printer stops answering plus 10 s, then cut the power.

Switching off is refused or aborted when

- a print is running or paused, even if the printer briefly does not answer (a WiFi dropout does not count as "finished"),
- the printer reports right before the shutdown or before cutting power that it is printing or a heater has a target (e.g. a print started on the display),
- the printer is booting via auto-on.

For a crashed printer that is still recorded as printing: `force: true` (the card only offers this when the printer does not answer). While shutting down, `start_print` accepts no prints.
