# Einstellungen

[← Zurück zum README](../../README.de.md)

**Inhalt:** [Einstellungen der Integration](#einstellungen-der-integration) · [Einstellungen in der Karte](#einstellungen-in-der-karte) · [Kartenoptionen](#kartenoptionen) · [Update](#update) · [Wie die Karte geladen wird](#wie-die-karte-geladen-wird) · [Moonraker-Integration (optional)](#moonraker-integration-optional)

## Einstellungen der Integration

Bei der Einrichtung wählst du nach der Adresse (2.4): **Schritt für Schritt** (Strom → Benachrichtigungen → Spoolman, jede Seite überspringbar, alles andere mit den Standardwerten; zum Schluss eine kurze Liste der nächsten Schritte) oder **alle Einstellungen auf einer Seite**. Später stehen sie unter *Geräte & Dienste → Snapmaker U1 Card → Konfigurieren*. Alle Felder sind freiwillig, die Karte übernimmt sie automatisch.

| Abschnitt | Felder |
|---|---|
| Strom und Verbrauch | Netzschalter, Leistungssensor (W), Energiezähler (kWh), Strompreis: Preis-Entität (EUR/kWh oder ct/kWh, dynamische Tarife) **oder** fester Preis je kWh; ist beides leer, gilt der Preis aus dem **Energie-Dashboard** von Home Assistant, vor dem Abschalten herunterfahren, Auto-Ein beim Druckstart, Auto-Aus nach dem Druck (Temperatur, Verzögerung), Ausschalten nach Leerlauf (Minuten, seit 2.5.2; vorher Stunden – wird umgerechnet); 2.6 (#36): *Rauchmelder* (Binärsensoren `smoke`/`heat`, leer = aus) – bei Alarm geht der Netzschalter **sofort** aus, ohne sauberes Herunterfahren (ein laufender Druck ist verloren), Einschalten ist gesperrt, solange der Alarm anhält (auch von Hand: er geht wieder aus), Gruppe 1 bekommt eine Benachrichtigung und das Ereignis `snapmaker_u1_card_smoke_off` wird ausgelöst; eine eigene Automation als zweite Absicherung schadet nicht; 2.5: *„Günstiger Strom“ unter* (Preisgrenze) und *PV-Überschuss-Sensor* / *Nötiger PV-Überschuss* für Aufträge, die bei günstigem Strom bzw. PV-Überschuss starten (leer = aus; **experimentell** – die ersten Starts selbst prüfen) |
| Benachrichtigungen & Kamera | `notify.mobile_app_…`-Dienste, Anlässe (fertig, abgebrochen, Fehler, pausiert, Meldung im Druck, erste Schicht fertig, gleich fertig, Filament reicht nicht), Vorwarnung „gleich fertig“ in Minuten (10), 2.4.2: Benachrichtigung „Letzte Schichten“ (Schichten vor dem Ende, 0 = aus), „Teil entnehmbar“ ab Betttemperatur (35 °C), Kamera für Bild und Ergebnisfoto, **Kamera wach halten** (aus / während eines Drucks / immer) |
| Benachrichtigungen – Gruppe 2 | 2.3: optionale zweite Gruppe mit eigenen `notify`-Diensten und Anlässen (Standard: Fehler, pausiert, Meldung im Druck, Spule wird leer), z. B. an eine andere Person oder mit anderem Ton. Jeder Dienst bekommt eine Meldung nur einmal. Unter Android nutzt Gruppe 2 den eigenen Benachrichtigungskanal *Snapmaker U1 2*: den Ton dafür in den Benachrichtigungseinstellungen des Handys wählen. Leer = aus |
| Filamentpreise | € je kg für PLA, PETG, ABS, ASA, TPU, PA und sonstige. `PLA-CF` nutzt den PLA-Preis. Mit Spoolman haben dessen Preise Vorrang: am Druckende der Preis der Spule im jeweiligen Kopf, sonst der Durchschnittspreis je kg deiner Spulen dieses Materials (Spulenpreis, sonst Filamentpreis, je Nettogewicht). Diese Felder gelten nur für Materialien ohne Preis in Spoolman |
| Zeitraffer sichern | Ein/aus, wie viele neueste auf dem Drucker bleiben (0 = nie löschen), wie viele im Medienordner bleiben (50, 0 = alle), Sicherungen nach x Tagen löschen (0 = nie) |
| Wartung | Intervall je Punkt in Druckstunden (0 = ausblenden). 2.4: **Fällige Wartung als Aufgabenliste** (aus): jeder fällige Punkt auf einer HA-Aufgabenliste *Wartung*, Abhaken markiert ihn als erledigt |
| Spoolman | Adresse (leer = aus), Verbrauch je Kopf abbuchen (an/aus), Warnschwelle in g. 2.3: Mit dem Spoolman von Moonraker, aber ohne SpoolLink bucht Moonraker nur seine aktive Spule ab; die übrigen Spulen bucht die Integration nach dem Druck. 2.4: **Einkaufsliste für knappe Spulen** (aus): Spulen unter der Warnschwelle auf einer eigenen Aufgabenliste *Filament-Einkaufsliste* – oder mit **In diese Aufgabenliste eintragen** in eine vorhandene Liste (z. B. `todo.shopping_list`; nur hinzufügen, nie löschen, keine Doppelten) |
| Dateien | Anzahl neuester Dateien, Drucker-Konfiguration sichern (an), 2.5: Drucke als Kalender (aus) |

## Einstellungen in der Karte

Admins finden in der Karte *System → Einstellungen* (2.5: auch in der Ansicht *Drucker ist aus*, neben *Einschalten*; nur die paxx12-Einstellungen brauchen den Drucker): die Einstellungen der Integration (Strom, Benachrichtigungen, Filamentpreise, Spoolman, Dateien, Zeitraffer-Sicherung, Wartung) nach Themen gegliedert, mit dem aktuellen Wert neben jeder gewählten Entität und dem Spoolman-Preis neben jedem Filamentpreis. Das ist dasselbe wie *Einstellungen → Geräte & Dienste → Snapmaker U1 Card → Konfigurieren*, mit denselben Prüfungen; gespeichert werden nur geänderte Bereiche, danach lädt die Integration kurz neu. Kartenoptionen (Layout, Kameradarstellung …) bleiben im Karten-Editor, weil sie zum Dashboard gehören.

2.4: **Dashboard-Vorlage** legt ein ganzes neues Dashboard aus Bereichs-Karten an – *Voll* (Kamera, Druckauftrag, Köpfe, Steuerung, Dateien), *Minimal* (Mini-Karte und Kamera) oder *Wartung & Diagnose* (Meldungen, Wartung, Bettnivellierung, System, Konsole) –, das du danach in Home Assistant wie jedes andere bearbeitest. Mit der paxx12 Extended Firmware zeigt **paxx12-Einstellungen** deren eigene Einstellungen (RTSP, SpoolLink, …) nur zum Ansehen; geändert wird weiter auf ihrer Seite `/firmware-config/`.

## Kartenoptionen

Alle Optionen sind freiwillig und bis auf Kopfnamen und Presets auch im visuellen Editor einstellbar.

| Option | Standard | Bedeutung |
|---|---|---|
| `layout` | `tabs` | `tabs` = Reiter, `scroll` = alle Bereiche untereinander (in der Reihenfolge von `show`), `tablet` = Kamera, Druckauftrag und Druckköpfe immer links sichtbar, Reiter rechts (Tablets, Wandmonitore; unter ca. 900 px untereinander), `bare` = nur die Bereiche aus `show`, ohne Kopf und Reiter (nutzt die Bereichs-Karte) |
| `show` | alle | 2.2: welche Bereiche, in dieser Reihenfolge (`stage`, `display`, `layer`, `job`, `queue`, `files`, `toolheads`, `climate`, `mesh`, `motion`, `console`, `system`, `maintenance`, `charts`, `stats`, `history`, `timelapse`, `spools`, `messages`); `hide` lässt stattdessen Bereiche weg |
| `layer_view` | `part` | Schichtansicht: `part` = auf das Teil vergrößert, `bed` = Draufsicht auf die ganze Platte mit geparkten Köpfen und Düsen-Marker. Auch direkt in der Schichtansicht umschaltbar (Raster-Knopf, merkt sich der Browser) |
| `bed_image` | – | eigenes Hintergrundbild für die Draufsicht, z. B. `/local/u1_oben.png` (Datei in `config/www`); ersetzt die gezeichnete Platte und die Köpfe |
| `bed_image_area` | `0, 0, 270, 270` | welche Druckerkoordinaten in mm das Bild abdeckt (x0, y0, x1, y1). Foto des ganzen Druckers: zwei Punkte ausmessen, z. B. `-40, -30, 310, 360` |
| `bed_image_opacity` / `bed_grid` | `1` / `false` | Deckkraft des Bildes, 10/50-mm-Raster darüber |
| `emergency_stop` | `show` | `show` = Button mit Rückfrage, `hold` = 1 s gedrückt halten (ohne Dialog), `hide` = kein Button in der Karte (die HA-Button-Entität bleibt) |
| `camera_direct` | `auto` | `auto` = Stream direkt vom Drucker (`camera_direct_url`, Standard `http://<Drucker>/webcam/?action=stream`): weniger Verzögerung, keine Last auf HA. Nicht auf https-Seiten (der Browser blockiert dort http-Streams); kommt binnen 4 s kein Bild (z. B. unterwegs), nimmt die Karte 10 min den HA-Proxy. `off` = immer über HA |
| `camera_direct_url` | – | eigene Adresse für den Direktstream |
| `camera_webrtc` | `auto` | paxx12 Extended Firmware: Kamera per WebRTC (weniger Verzögerung, viel weniger Daten als MJPEG). Die wenigen Signalisierungs-Nachrichten laufen über Home Assistant, das Video direkt zwischen Browser und Drucker – klappt zu Hause und per VPN; kommt in 8 s keine direkte Verbindung zustande, bleibt 10 min MJPEG. `off` = nur MJPEG |
| `camera_ha_stream` | `auto` | Unterwegs (keine direkte Verbindung, z. B. Nabu Casa): RTSP-Stream über Home Assistant statt MJPEG. Nur mit RTSP (paxx12). `off` = MJPEG |
| `display_place` | `overview` | 2.2: Druckerdisplay (Display-Spiegel von paxx12) in der Übersicht in echter Größe (`overview`), im eigenen Reiter (`tab`) oder gar nicht (`off`). Das ältere `display_tab: false` heißt weiter aus |
| `display_camera` | `false` | Druckerdisplay als weitere Stufe des Kamera-Umschalters auf dem Bild (Druckerkamera → USB-Kamera → Display) |
| `camera_zoom_reset` | `60` | Sekunden ohne Bedienung, bis der Kamera-Zoom auf 1× zurückgeht; `0` = nie. Seite verlassen, App wechseln oder Karte wegscrollen setzt ihn immer zurück |
| `accent_color` | – | eigene Akzentfarbe für Knöpfe, Regler und Hervorhebungen (`[255, 152, 0]` oder `"#ff9800"`); leer = Hauptfarbe deines Designs. Auch für die Mini-Karte |
| `camera_wake` | `true` | Solange die Karte sichtbar ist und das Bild steht (kein Stream, eingefrorenes Bild), lässt sie die Integration einmal `camera.start_monitor` senden (höchstens alle 10 s) |
| `camera_overlay` | `true` | Fortschritt auf dem Kamerabild; der Druckerstatus steht immer oben links (`hide_overlay: true` schaltet es ebenfalls ab) |
| `state_accent` | `true` | Rahmen in der Theme-Farbe des Zustands (druckt, pausiert, Fehler, fertig) |
| `camera_height` | automatisch | Höhe des Kamerabilds in px. Leer = Seitenverhältnis des Bildes, höchstens `camera_max_height`. 2.7: am Handy (bis 600 px Breite, `camera_fit: contain`) höchstens so hoch wie das Bild |
| `camera_max_height` | `520` | Obergrenze bei automatischer Höhe in px |
| `camera` | eigene Kamera | Kamera-Entität. Leer = eigene Kamera der Integration (siehe [Kamera](funktionen.md#kamera)); 2.5.0b3: nie die der Moonraker-Integration |
| `camera_mode` | `auto` | `auto` = die Kamera-Entität entscheidet (Livestream oder Standbilder), `stream` = Stream erzwingen, `still` = Einzelbilder (spart WLAN) |
| `refresh` | `2` | Sekunden zwischen Einzelbildern (`still` und Rückfall) |
| `camera_fit` | `contain` | `contain`, `cover`, `fill` |
| `show` | alle | Bereiche: `stage display layer job queue files toolheads climate mesh motion console system maintenance charts stats history timelapse spools` (`spools` = Reiter Spoolman, nur mit Spoolman; `display` = Druckerdisplay, nur mit dem Display-Spiegel von paxx12) |
| `hide` | – | Bereiche ausblenden (Gegenstück zu `show`, nutzt der Editor) |
| `controls_lock` | `60` | Sperre für Temperatur- und Lüfterregler, Schnellwahl, Heizungsschalter und Referenzfahrt: `off`, Sekunden (`30`, `60`, `120`, `300`) bis zur automatischen Sperre nach der letzten Bedienung, oder `manual` (offen, bis man wieder sperrt). Im Druck fragt die Karte vor jeder Änderung einer Solltemperatur nach. Alt: `unlock_controls: true` = `off` |
| `timelapse_limit` | `8` | angezeigte Zeitraffer |
| `files_limit` | `12` | angezeigte Dateien |
| `nozzle_presets` / `bed_presets` | `[0,210,240,260]` / `[0,55,65,85]` | Schnellwahl-Temperaturen |
| `speed_presets` / `flow_presets` | `[85,100,115]` / `[95,100,105]` | 2.2: Schnellwahl für Geschwindigkeit und Flussrate; der aktuelle Wert ist markiert |
| `mesh_values` | `true` | 2.2: Höhenwerte in den Kacheln der Bettnivellierung (bis 12 × 12 Messpunkte) |
| `exclude_objects` | `true` | 2.2.1: Objektliste und Umrisse zum Ausschließen in der Schichtansicht; `false` blendet beides aus (Drucke mit sehr vielen Teilen) |
| `clock` | `false` | 2.4: Uhr (Stunden:Minuten, Zeitformat von HA) ganz rechts in der Kopfzeile, die Status-Chips links daneben; auf schmalen Karten ausgeblendet |
| `buttons` | – | 2.4: bis zu 4 eigene Knöpfe neben *Licht*: `name`, `icon`, `show` (`idle` = vor, `printing` = während, `finished` = nach dem Druck; Standard alle), `tap_action`, `hold_action` (Aktionen von Home Assistant: navigate, perform-action, more-info, url …) |
| `light_entities` | – | 2.4: weitere Lampen/Schalter, die mit dem Licht-Knopf mitgehen, z. B. eine WLED-Leiste |
| `alerts` | mit `stage`/`job` | 2.2, Bereichs-Karte: Meldungen des Druckers oben (`true` immer, `false` nie). Der Bereich `messages` zeigt sie für sich |
| `toolheads` | – | Kopfnamen, z. B. `- name: Links` (Material und Farbe kommen vom Drucker) |
| `network_tracker` | – | `device_tracker` für einen WLAN-Chip im Kopf |
| `device` | erster Drucker | 2.4.1: welchen Drucker diese Karte zeigt (Geräte-ID). Bei mehreren U1 im Karten-Editor unter *Drucker* wählen (mit ihrer Adresse aufgelistet) |
| `camera`, `thumbnail`, `filaments_sensor`, `files_sensor` | automatisch | 2.5.0b3: `prefix` entfällt (in altem YAML ignoriert) |

> **Noch eine U1-Karte installiert?** Die Integration [kbaker827/ha-snapmaker-u1](https://github.com/kbaker827/ha-snapmaker-u1) bringt ebenfalls eine Karte `custom:snapmaker-u1-card` mit; wer zuerst lädt, bekommt den Namen. Diese Karte ist deshalb immer auch als `type: custom:snapmaker-u1-card-ironoxx` erreichbar, der Selbsttest weist darauf hin.

### Bereichs-Karte / Baukasten (2.2)

Einzelne Bereiche der Karte als eigene Karten, frei anzuordnen in einem *Abschnitte*-Dashboard: *Karte hinzufügen → Snapmaker U1 – Bereich*, dann im Editor die Bereiche wählen (die Reihenfolge zählt). Gleiche Optionen wie die große Karte.

```yaml
type: custom:snapmaker-u1-section-card
show: [mesh]          # z. B. [stage], [job, toolheads], [console] …
```

Mit einem Bereich ist der Kartenrahmen von Home Assistant selbst das Panel; mehrere stehen untereinander wie bei `layout: scroll`.

### Mini-Karte

```yaml
type: custom:snapmaker-u1-mini-card
navigation_path: /dashboard-drucker/0   # optional: beim Antippen dorthin, sonst Statusdialog
```

2.3.1: kompakt wie die Kachel-Karte von Home Assistant. Mit eingerichtetem Netzschalter schaltet ein Tipp auf das **Symbol** den Drucker ein oder aus (aus nur, wenn er nicht druckt, mit Rückfrage). Die Zeile unter dem Namen zeigt die aktuellen Infos **im Wechsel** alle 5 s (Zustand und Leistung, Fortschritt und Restzeit, Datei, Endzeit, Schicht, eine Druckermeldung zuerst) und kürzt mit „…“, wenn es nicht passt; alle stehen auch im Tooltip. Im Druck zeigen ein dünner Ring um das Symbol und ein Balken den Fortschritt. Mit „Bewegung reduzieren“ bewegt sich nichts.

| Option | Standard | Bedeutung |
|---|---|---|
| `printer_name` | `U1` | Anzeigename |
| `navigation_path` | – | Ziel beim Antippen |
| `hide_filaments` | `false` | Filamentreihe ausblenden |
| `device` | erster Drucker | 2.4.1: welcher Drucker (Karten-Editor: *Drucker*) |

## Update

Ordner `custom_components/snapmaker_u1_card` ersetzen (oder in HACS aktualisieren) und Home Assistant neu starten. Einstellungen, Historie, Warteschlange, Wartungsstände, Spulenzuordnung und gesicherte Zeitraffer bleiben erhalten:

| Was | Wo |
|---|---|
| Einstellungen | Konfigurationseintrag (`.storage/core.config_entries`) |
| Historie, Warteschlange, Wartung, Spoolman-Zuordnung, offene Buchungen | `.storage/snapmaker_u1_card.<eintrag>.print_switches` |
| Vorschaubilder, Schichtansicht (Zwischenspeicher, wird neu erzeugt) | `.storage/snapmaker_u1_card/` |
| Sicherungen der Drucker-Konfiguration | `snapmaker_u1_backup/` |
| Sätze für Assist (bei jedem Start aktualisiert) | `custom_sentences/de/…` und `custom_sentences/en/…` |
| gesicherte Zeitraffer | `<Medien>/snapmaker_u1/` |

Nicht die Integration löschen und neu hinzufügen: Das legt einen neuen Eintrag an, Einstellungen und Historie gehören dann zum alten.

## Wie die Karte geladen wird

Eine Ressource legst du nicht selbst an; die Integration lädt die Karte auf zwei Wegen:

1. über die Startseite von Home Assistant (`add_extra_js_url`),
2. als Dashboard-Ressource `/snapmaker_u1_card/card/snapmaker-u1-card.js?v=…`, die die Integration anlegt, aktuell hält und mit der Integration wieder entfernt. Unter *Dashboards → Ressourcen* bitte stehen lassen.

2.4: `v=` ist die Version plus ein kurzer Prüfwert der Datei. Die Karte wird mit langen Cache-Zeiten und – für Browser, die es können – als gzip-Kopie ausgeliefert (etwa 260 KB statt etwa 900 KB), Handy und Tablet laden sie also aus ihrem Cache; eine neue Datei bekommt eine neue Adresse und kommt sofort an. 2.4.0b3: In der Karte stecken nur Deutsch und Englisch; die anderen Sprachen sind Dateien unter `/snapmaker_u1_card/card/i18n/`, einmal geladen, wenn Home Assistant diese Sprache nutzt.

Beides kommt aus der Integration selbst; nach `/config/www` wird nichts kopiert. Bis 2.1.1 lag eine Kopie der Karte unter `/config/www/snapmaker_u1_card/`; seit 2.1.2 verlegt die Integration ihre Ressource auf den neuen Pfad und löscht nur diese alte Kopie ihrer eigenen Datei.

Wird eine Seite geladen, während Home Assistant noch startet (Tab oder App bei einem Neustart), kann bis zum Neuladen „Custom element doesn't exist: snapmaker-u1-card“ erscheinen.

## Moonraker-Integration (optional)

Seit 2.0 nicht mehr nötig: Die Karte bekommt alle Werte und Steuerungen von dieser Integration. Am besten verzichtest du auf die [Moonraker-Integration](https://github.com/marcolivierarsenault/moonraker-home-assistant) daneben: Sie fragt den Drucker ein zweites Mal ab und belastet ihn nur zusätzlich. 2.5.0b3 (#23): Die Karte liest sie gar nicht mehr – keine Werte, keine Kamera, kein Licht daraus, ein anderer Klipper-Drucker darin taucht so nie in der Karte auf. Der Selbsttest erwähnt nur einen Eintrag, der auf denselben U1 zeigt (er fragt den Drucker ein zweites Mal ab). Bei mehreren Druckern `device` setzen (Karten-Editor: *Drucker*).

**Mehrere Drucker (2.4.2):** je Drucker ein Eintrag. Das Gerät jedes Druckers heißt dann wie sein Eintrag (*Snapmaker U1 (192.168.1.50)*; benennst du den Eintrag um, z. B. in *Werkstatt*, folgt das Gerät); mit einem Drucker und dem vorgegebenen Titel bleibt es *Snapmaker U1 Card*. Ein Name, den du dem Gerät selbst gibst, hat immer Vorrang. Entitäts-IDs ändern sich mit dem Namen nie (`…snapmaker_u1_card_…`, der zweite Drucker `…_2`). Benachrichtigungstitel nennen bei mehreren Druckern den Drucker.
