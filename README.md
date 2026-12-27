<img src="custom_components/snapmaker_u1_card/brand/icon.png" width="96" align="right" alt="" />

# Snapmaker U1 Card for Home Assistant

**English** | [Deutsch](README.de.md)

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Release](https://img.shields.io/github/v/release/Ironoxx/ha-snapmaker-u1-card)](https://github.com/Ironoxx/ha-snapmaker-u1-card/releases/latest) [![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/ironoxx)

One integration for the Snapmaker U1 in Home Assistant, with its own dashboard card. It talks to the printer directly and covers everything: live values and controls, camera, filament and Spoolman, notifications, energy and cost. No Moonraker integration, no extra cards, no add-ons.

![Overview while printing: camera, running job, layer view and the print heads with their spools](docs/screenshots/uebersicht.png)

## What it does

**Printing**
- Start prints with the filament mapping of Snapmaker Orca, including a cost estimate, the file's slicer settings and a warning when a spool will not last
- Queue with start times or "right after" and a "bed clear?" question with camera image, pause at a layer, reprint from the history, exclude objects during a print
- Layer view in the colours of the loaded spools with sliders for layer and progress, G-code preview of any file before printing, remaining time calibrated on the real print, the next planned pause on the camera image

**Printer**
- All values live from the printer: temperatures, fans, light, axes, MCU and CPU load
- Full control: pause, cancel, emergency stop, homing, temperatures, fans, speed, flow, quiet mode for night prints
- Temperature chart for heads, bed, chamber, stepper drivers and CPU
- Bed mesh heatmap, G-code console, pick and park heads, load or unload several heads in one go, top cover mode and chamber heater

**Camera**
- WebRTC at home, RTSP through Home Assistant when away (Nabu Casa), MJPEG or still images as fallback, including the stock firmware camera
- Zoom, fullscreen, second (USB) camera, timelapse player with backup to the media folder (one list of backed-up and printer videos)

**Filament and Spoolman**
- Material, vendor and colour per head from the firmware and RFID tags, editable for spools without a tag
- [Spoolman](https://github.com/Donkie/Spoolman): own tab with the stock – edit, archive, delete, QR labels, sort and group by location, put a spool in a head; your own Spoolman fields; new spools with suggestions from Spoolman's catalogue; spool per head, usage booked per spool (split when a spool changes mid-print), a spare spool suggested when one runs short, prices from Spoolman, SpoolLink support

**Around the printer**
- Phone notifications with camera image and buttons, live progress notification on Android
- Power switch with clean shutdown, auto-on and auto-off, switch-off after idle, smoke detectors that cut the power, energy and cost per print
- History with print details (photo, spools, cost, timelapse), statistics per material, maintenance planner, firmware check, self test, configuration backup, voice commands via Assist
- Print event entity for your own automations; to-do lists for due maintenance and low spools (optional)

**Dashboard**
- Guided setup step by step; dashboard templates (full, minimal, maintenance & diagnostics) with one tap
- Full card, mini card and section cards to arrange freely; clock and up to four own buttons with Home Assistant actions
- Several printers: each card shows the printer you pick
- Settings right in the card; the card follows your theme and language (English, German, Spanish, French, Italian, Dutch, Portuguese, Turkish or Simplified Chinese) and loads fast on phones

It works the same locally, over VPN and through Nabu Casa.

## Screenshots

The screenshots show the German interface; the card and the integration follow the language of Home Assistant.

| Control: bed mesh, flow, temperatures, console | History and statistics |
|---|---|
| ![Control](docs/screenshots/steuerung.png) | ![History](docs/screenshots/verlauf.png) |
| **Files with thumbnails** | **System, maintenance and diagnostics** |
| ![Files](docs/screenshots/dateien.png) | ![System](docs/screenshots/system.png) |
| **Spoolman stock** | **Print head: spool, weighing, load/unload** |
| ![Spoolman](docs/screenshots/spoolman.png) | ![Print head](docs/screenshots/kopf.png) |
| **Print details from the history** | **Self test** |
| ![Print details](docs/screenshots/druckdetail.png) | ![Self test](docs/screenshots/selbsttest.png) |
| **Exclude an object during the print** | **Timelapse player** |
| ![Exclude object](docs/screenshots/objekte.png) | ![Timelapse](docs/screenshots/zeitraffer.png) |
| **Print start: slicer settings, filament mapping, options** | **G-code preview before printing** |
| ![Print start](docs/screenshots/druckstart.png) | ![G-code preview](docs/screenshots/gcode-vorschau.png) |
| **Start time: quick picks, days and a clock face** | **Spool labels with QR code** |
| ![Start time](docs/screenshots/startzeit.png) | ![Spool labels](docs/screenshots/etiketten.png) |

<details>
<summary>Mini card and section cards, spools, queue, statistics, settings, notifications, phone</summary>

<p>
<img src="docs/screenshots/mini.png" width="230" alt="Mini card while printing" />
<img src="docs/screenshots/mini-filament.png" width="216" alt="Mini card with the loaded filaments" />
<img src="docs/screenshots/baustein.png" width="215" alt="Section card: running print" />
</p>

| Spool in Spoolman | New spool with catalogue suggestions |
|---|---|
| ![Spool](docs/screenshots/spule.png) | ![New spool](docs/screenshots/neue-spule.png) |

![Queue with a planned start](docs/screenshots/warteschlange.png)

![Statistics: prints, time, filament, tool changes](docs/screenshots/statistik.png)

![Settings in the card](docs/screenshots/einstellungen.png)

![Result photo of a finished print](docs/screenshots/ergebnisfoto.png)

![Notifications on Android: first layer, print finished with result photo, live progress](docs/screenshots/benachrichtigungen.png)

![Phone: layer view of the whole bed and zoomed to the part](docs/screenshots/handy.png)

</details>

## Requirements

- Home Assistant 2025.3 or newer, [HACS](https://hacs.xyz) recommended
- Snapmaker U1 on the network with a fixed IP address
- Firmware: Snapmaker stock, Extended Firmware (paxx12) or stock with Bespok3d
- Optional: Companion app (notifications), a smart plug and energy meter (power, energy, cost), [Spoolman](https://github.com/Donkie/Spoolman)

The integration talks to Moonraker on the printer (port 80); the stock firmware needs no API key.

## Installation

**1. Download**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ironoxx&repository=ha-snapmaker-u1-card&category=integration)

Search for **Snapmaker U1 Card** in HACS (Home Assistant 2026.11 and newer: *Settings → Marketplace*), download it and restart Home Assistant.

<details>
<summary>Other ways: custom repository, manual</summary>

- **Custom repository** (if the search does not find it yet): HACS → ⋮ → *Custom repositories* → `https://github.com/Ironoxx/ha-snapmaker-u1-card`, type *Integration*.
- **Without HACS:** copy `custom_components/snapmaker_u1_card` from the [latest release](https://github.com/Ironoxx/ha-snapmaker-u1-card/releases/latest) to `/config/custom_components/` and restart.

</details>

**2. Set up**

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=snapmaker_u1_card)

*Settings → Devices & services → Add integration → Snapmaker U1 Card*, enter the printer's IP address. Then choose *step by step* (power, notifications, Spoolman) or all settings on one page; everything is optional and can be changed later. Several printers: add one entry per printer.

**3. Add the card**

*Add card → Snapmaker U1* (or *Snapmaker U1 Mini*, or the section cards), or in YAML:

```yaml
type: custom:snapmaker-u1-card
```

It works best in a *Panel* view or a full-width *Sections* view. No resource needed, the integration registers the card itself. A ready-made dashboard: in the card *Settings → Dashboard templates*.

**4. Self test**

In the card under *System → Self test*: checks printer, camera, power entities and notifications.

**Updating:** update in HACS and restart Home Assistant. Settings, history and spool assignments are kept. Do not delete and re-add the integration, that starts a new entry without your history.

**Moonraker integration:** not needed since 2.0, and best left out. It queries the printer on top of this integration, which only adds load on the printer for values the card already has. If you have it installed, disable or remove it; it is not required, and since 2.5.0b3 the card no longer reads it at all (another Klipper printer in it can never show up in the card).

## Documentation

- [Configuration](docs/configuration.md): integration settings, settings in the card, card options, mini card
- [Features in detail](docs/features.md): filament mapping, camera, notifications, remaining time, Spoolman, energy and cost, maintenance and more
- [Entities and services](docs/reference.md): all entities, services and events for your own automations
- [Troubleshooting](docs/troubleshooting.md)
- [Architecture](docs/ARCHITECTURE.md) and [contributing](CONTRIBUTING.md) for developers

## Feedback and support

Bugs and ideas are welcome as an [issue](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues), ideally with the diagnostics file (*Devices & services → Snapmaker U1 Card → ⋮ → Download diagnostics*) and your firmware version.

The integration is free. A star on GitHub helps, and if you like, buy me a coffee:

[![Support on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/ironoxx)

## License

MIT, see [LICENSE](LICENSE). No warranty, use at your own risk. Not an official Snapmaker product and not affiliated with Snapmaker; "Snapmaker" and "U1" are trademarks of their owners.
