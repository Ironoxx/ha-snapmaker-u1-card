# Troubleshooting

[← Back to the README](../README.md)

- **No temperatures, light or camera in the card**: the printer is not reachable or Klipper is not ready. Since 2.0 the values come from this integration (`sensor.…_printer_values`); the self test shows where it fails.
- **The integration cannot find the printer**: check the IP (`http://<IP>/server/info` in a browser must show JSON), port 80, printer switched on. After an IP change: *Devices & services → Snapmaker U1 Card → ⋮ → Reconfigure* (settings and history are kept). Better assign a fixed IP.
- **"401/403" from Moonraker** (modified firmware with authentication): enter the API key from the printer's web interface during setup.
- **Camera image freezes**: check whether a camera keepalive add-on or a second camera entity still accesses the printer. Test with `camera_mode: still`.
- **Card missing in the card picker or old card after an update**: the browser or the Companion app still has the old frontend cached. Reload the page; in the Companion app: *Settings → Companion app → Troubleshooting → Reset frontend cache*. From 1.3.0 the card shows a hint when its version differs from the integration.
- **"Card names collide" (repair notice, 2.4)**: another card also calls itself `custom:snapmaker-u1-card` (e.g. sergey08/snapmaker-u1-card or the integration kbaker827/ha-snapmaker-u1); whichever loads first owns the name. Use `type: custom:snapmaker-u1-card-ironoxx` for this card, or remove the other one. The notice disappears when the other card is gone.
- **"Custom element doesn't exist: snapmaker-u1-card"**: the page was loaded during a Home Assistant restart. Reload the page; if it persists, check that the resource `/snapmaker_u1_card/card/snapmaker-u1-card.js?v=…` exists under *Dashboards → Resources*.
- **Backed-up timelapses do not play**: the card gets the address through Home Assistant's media source. Without `default_config`, `media_source:` must be in `configuration.yaml`.
- **Dashboard or card picker loads forever**: Home Assistant speaks HTTP/1.1, also over HTTPS and Nabu Casa (the TLS connection is only passed through). The browser then opens at most 6 simultaneous connections to Home Assistant, for all tabs and windows together. Every hanging request occupies one; once all are taken, the frontend cannot load code anymore. The card avoids this: live stream only while visible and never in edit mode; timelapse previews come from Home Assistant itself (no request to the printer); videos are not requested while the printer is off. Set other live cameras (e.g. Frigate) to `camera_view: auto`. To check: F12 → Network; requests with status "pending"/"stalled" show what hangs.
- **"Print start refused"**: the text comes from the printer, e.g. "Printer is busy" or a nozzle conflict.
- **No icon under Devices & services**: Home Assistant shows custom icons from 2026.3. In the HACS list every custom integration currently shows a grey placeholder; this is a known HACS issue ([hacs/integration#5171](https://github.com/hacs/integration/issues/5171)) and will resolve itself with a HACS update.
- **Camera image stops after a while (stock firmware)**: the integration's own camera wakes the stock camera itself while someone watches. For notification images outside of that, turn on *Keep camera awake* in the integration options (`camera.start_monitor` every 10 s, like the Snapmaker app).
- **No notification**: check the service name (Developer tools → Actions → `notify.mobile_app_…`). Discord, Telegram and others are picked as a notify entity (e.g. `notify.printer_channel`), not as an action; the camera image comes with the Companion app, browsers, Discord and Telegram.
- **Diagnostics**: *Devices & services → Snapmaker U1 Card → ⋮ → Download diagnostics*. Contains options, state of the live subscription, raw printer status, errors and queue; address, API key, Spoolman address and notification targets are redacted.
- **Voice command not recognised**: test the sentence under *Developer tools → Assist*. If a different intent shows up, it collides with a built-in sentence; add your own sentences to the file (delete the first line, see above).
- **Spoolman not reachable**: use the IP address instead of `homeassistant.local` (Home Assistant often cannot resolve its own mDNS name) and the port Spoolman is published on; for the add-on see *Settings → Add-ons → Spoolman → Configuration → Network*. Check in a browser: `http://<IP>:<port>/api/v1/info` must return JSON with `version`. The self-test shows the address and the exact error.
- **Green, striped camera image in Edge or Chrome on Windows** (away from home, RTSP through Home Assistant): the browser's hardware decoder cannot handle the printer's H.264. Set *WebRTC hardware video decoding* to *Disabled* in `edge://flags` (or `chrome://flags`), or update the graphics driver. Phones are not affected. Card option `camera_ha_stream: off` goes back to MJPEG.
- **No files**: check under *Devices & services → Snapmaker U1 Card* whether the integration is connected. Then call the `refresh` service.
- **Database grows a lot**: the sensor *Printer values* changes about every second during a print, because the card reads its live values from it. Its history is not needed. Exclude it in `configuration.yaml` (use your own entity ID from *Developer tools → States*) and restart Home Assistant:

  ```yaml
  recorder:
    exclude:
      entities:
        - sensor.snapmaker_u1_card_printer_values
  ```
