# Fehlersuche

[← Zurück zum README](../../README.de.md)

- **Karte zeigt keine Temperaturen, kein Licht, keine Kamera**: Drucker nicht erreichbar oder Klipper nicht bereit. Seit 2.0 kommen die Werte von dieser Integration (`sensor.…_druckerwerte`); der Selbsttest zeigt, woran es hängt.
- **Integration findet den Drucker nicht**: IP prüfen (`http://<IP>/server/info` im Browser muss JSON zeigen), Port 80, Drucker eingeschaltet. Nach einem IP-Wechsel: *Geräte & Dienste → Snapmaker U1 Card → ⋮ → Neu konfigurieren* (Einstellungen und Historie bleiben). Besser eine feste IP vergeben.
- **„401/403“ von Moonraker** (geänderte Firmware mit Anmeldung): API-Schlüssel aus der Weboberfläche des Druckers bei der Einrichtung eintragen.
- **Kamerabild friert ein**: Prüf, ob noch ein Kamera-Keepalive-Add-on oder eine zweite Kamera-Entität auf den Drucker zugreift. Mit `camera_mode: still` testen.
- **Karte fehlt in der Kartenauswahl oder alte Karte nach einem Update**: Browser oder Companion App haben noch das alte Frontend im Cache. Seite neu laden; in der Companion App: *Einstellungen → Companion App → Fehlerbehebung → Frontend-Cache zurücksetzen*. Ab 1.3.0 zeigt die Karte einen Hinweis, wenn ihre Version nicht zur Integration passt.
- **„Kartennamen kollidieren“ (Reparatur-Hinweis, 2.4)**: Eine andere Karte heißt ebenfalls `custom:snapmaker-u1-card` (z. B. sergey08/snapmaker-u1-card oder die Integration kbaker827/ha-snapmaker-u1); welche zuerst lädt, bekommt den Namen. Für diese Karte `type: custom:snapmaker-u1-card-ironoxx` verwenden oder die andere entfernen. Der Hinweis verschwindet, sobald die andere Karte weg ist.
- **„Custom element doesn't exist: snapmaker-u1-card“**: Die Seite wurde während eines Neustarts von Home Assistant geladen. Seite neu laden; bleibt es, prüfen, ob die Ressource `/snapmaker_u1_card/card/snapmaker-u1-card.js?v=…` unter *Dashboards → Ressourcen* existiert.
- **Zeitraffer aus der Sicherung spielen nicht ab**: Die Karte holt die Adresse über die Medienquelle von Home Assistant. Ohne `default_config` muss `media_source:` in der `configuration.yaml` stehen.
- **Dashboard oder Karten-Auswahl lädt endlos**: Home Assistant spricht HTTP/1.1, auch über HTTPS und Nabu Casa (dort wird die TLS-Verbindung nur durchgereicht). Der Browser öffnet dann höchstens 6 gleichzeitige Verbindungen zu Home Assistant, für alle Tabs und Fenster zusammen. Jede hängende Anfrage belegt eine davon; sind alle belegt, kann das Frontend keinen Code mehr nachladen. Die Karte vermeidet das: Livestream nur, solange sie sichtbar ist und nie im Bearbeitungsmodus; Zeitraffer-Vorschaubilder kommen aus Home Assistant selbst (keine Anfrage an den Drucker); Videos werden bei ausgeschaltetem Drucker gar nicht erst angefragt. Andere Live-Kameras (z. B. Frigate) auf `camera_view: auto` stellen. Prüfen: F12 → Netzwerk; Anfragen mit Status „pending“/„stalled“ zeigen, was hängt.
- **„Druckstart abgelehnt“**: Den Text liefert der Drucker, z. B. „Printer is busy“ oder einen Düsenkonflikt.
- **Kein Icon unter Geräte & Dienste**: Eigene Icons zeigt Home Assistant ab 2026.3. In der HACS-Liste zeigen derzeit alle eigenen Integrationen einen grauen Platzhalter; das ist ein bekannter HACS-Fehler ([hacs/integration#5171](https://github.com/hacs/integration/issues/5171)) und erledigt sich mit einem HACS-Update.
- **Kamerabild bleibt nach einer Weile stehen (Stock-Firmware)**: Die eigene Kamera der Integration weckt die Stock-Kamera selbst, solange jemand zuschaut. Für Benachrichtigungsbilder außerhalb davon in den Optionen *Kamera wach halten* einschalten (`camera.start_monitor` alle 10 s, wie die Snapmaker-App).
- **Keine Benachrichtigung**: Dienstname prüfen (Entwicklerwerkzeuge → Aktionen → `notify.mobile_app_…`). Discord, Telegram und andere wählt man als Notify-Entität (z. B. `notify.drucker_kanal`), nicht als Aktion; das Kamerabild gibt es mit der Companion-App, im Browser, bei Discord und Telegram.
- **Diagnose**: *Geräte & Dienste → Snapmaker U1 Card → ⋮ → Diagnose herunterladen*. Enthält Optionen, Zustand des Live-Abos, Rohstatus des Druckers, Fehler und Warteschlange; Adresse, API-Schlüssel, Spoolman-Adresse und Benachrichtigungsziele sind geschwärzt.
- **Sprachbefehl wird nicht erkannt**: Unter *Entwicklerwerkzeuge → Assist* den Satz testen. Steht dort eine andere Absicht, kollidiert er mit einem eingebauten Satz; dann eigene Sätze in der Datei ergänzen (erste Zeile löschen, siehe oben).
- **Spoolman nicht erreichbar**: IP-Adresse statt `homeassistant.local` eintragen (Home Assistant löst den eigenen mDNS-Namen oft nicht auf) und den Port, unter dem Spoolman erreichbar ist; beim Add-on unter *Einstellungen → Add-ons → Spoolman → Konfiguration → Netzwerk*. Prüfen im Browser: `http://<IP>:<Port>/api/v1/info` muss JSON mit `version` liefern. Der Selbsttest zeigt Adresse und genauen Fehler.
- **Grünes, streifiges Kamerabild in Edge oder Chrome unter Windows** (unterwegs, RTSP über Home Assistant): Der Hardware-Decoder des Browsers verträgt das H.264 des Druckers nicht. In `edge://flags` (bzw. `chrome://flags`) *WebRTC hardware video decoding* auf *Disabled* stellen oder den Grafiktreiber aktualisieren. Handys sind nicht betroffen. Kartenoption `camera_ha_stream: off` schaltet zurück auf MJPEG.
- **Keine Dateien**: Unter *Geräte & Dienste → Snapmaker U1 Card* prüfen, ob die Integration verbunden ist. Danach den Dienst `refresh` aufrufen.
- **Datenbank wächst stark**: Der Sensor *Druckerwerte* ändert sich im Druck etwa jede Sekunde, weil die Karte daraus ihre Livewerte liest. Seinen Verlauf braucht sie nicht. In der `configuration.yaml` ausschließen (eigene Entitäts-ID einsetzen, sie steht unter *Entwicklerwerkzeuge → Zustände*) und Home Assistant neu starten:

  ```yaml
  recorder:
    exclude:
      entities:
        - sensor.snapmaker_u1_card_printer_values
  ```
