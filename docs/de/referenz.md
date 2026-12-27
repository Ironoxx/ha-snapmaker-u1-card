# Entitäten und Dienste

[← Zurück zum README](../../README.de.md)

**Inhalt:** [Entitäten](#entitäten) · [Dienste](#dienste)

## Entitäten

| Entität | Inhalt |
|---|---|
| `sensor.…_filamente` | Anzahl geladener Slots, Attribut `slots` mit allen vier Köpfen, `preferences` |
| `sensor.…_slot_1` … `_slot_4` | Material des Slots oder `leer`, Farbe und Hersteller als Attribute – gut für Automationen |
| `sensor.…_druckdateien` | neueste Druckdateien mit Filamenten und Vorschaubild |
| `sensor.…_werkzeugwechsel` | Kopfwechsel gesamt (Firmware-Zähler), Attribut `heads` je Kopf mit `switches`, `retries`, `errors`, `since_maintenance` |
| `sensor.…_werkzeugwechsel_druck` | Wechsel im laufenden Druck, sonst im letzten; Attribute `in_progress`, `file`, `result`, `started`, `ended` |
| `switch.…_netzschalter` | sicherer Netzschalter (nur mit eingetragenem Schalter). **Automationen sollten diesen schalten, nicht die Steckdose direkt.** |
| `sensor.…_energie_druck` | kWh des laufenden bzw. letzten Drucks (nur mit Energiezähler) |
| `sensor.…_kosten_druck` | Stromkosten bisher bzw. Gesamtkosten des letzten Drucks; Attribute `energy_cost`, `filament_cost` |
| `sensor.…_druckhistorie` | Anzahl, Attribut `prints` mit den letzten 20 Drucken |
| `sensor.…_nachste_pause` | 2.6 (#34): wann die nächste geplante Pause kommt (Zeitstempel, auf die Minute gerundet), Attribute `layer`, `kind` (`pause` oder `filament`), `count` (noch kommende Pausen). Aus der Druckdatei, die die Integration ohnehin liest: Orcas/PrusaSlicers Markierungen `; PAUSE_PRINT` und `; COLOR_CHANGE` (egal, welchen Pause-G-Code das Profil schreibt), sonst `PAUSE`, `M601`, `M600`, `M0`/`M1` und die eigene „Pause bei Schicht“. Zeit = Restzeit × Anteil der Slicer-Restzeit (`M73 R`) vor der Pause. Die Karte zeigt sie im Kamerabild oben mittig („Pause in ca. 1 h 24 min · Schicht 57“) |
| `sensor.…_druckstart` / `sensor.…_druckzeit` | 2.6 (#33): Start des laufenden Drucks (Zeitstempel, HA zeigt „vor 2 Stunden“) und bisherige Druckzeit in ganzen Minuten (Klippers `print_duration`, ohne Pausen); außerhalb eines Drucks leer |
| `sensor.…_zeitraffer` | Anzahl, Attribut `videos`; mit Sicherung `archive` (gesicherte Videos, Status); 2.7: jedes Video hat `dl` (Kennung für `/api/snapmaker_u1_card/download/<entry>/tl|ar/<dl>`) |
| `sensor.…_warteschlange` | Anzahl Aufträge, Attribut `jobs` (id, Datei, Zuordnung, Optionen, Pause) |
| `sensor.…_druckstunden` | Druckstunden gesamt (Moonraker), Attribute `months`, `totals`, `top_files` |
| `sensor.…_druckerwerte` | 2.0: Zustand von Klipper, Attribute `values` (alle Druckerwerte für die Karte, benannt wie die Entitäten der Moonraker-Integration: `bed_temperature`, `extruder1_target`, `cavity_fan`, `led_cavity_led` …) und `attrs` (Einheit, Reglerbereich). Wird nicht aufgezeichnet |
| `sensor.…_betttemperatur`, `sensor.…_duse_1_temperatur` … `_4_…`, `sensor.…_innenraumtemperatur` | 2.0: Temperaturen |
| `sensor.…_aktive_duse_temperatur` | 2.6 (#28): Temperatur der Düse auf dem Schlitten (`toolhead.extruder`), Attribute `head` (1–4) und `target` |
| `sensor.…_fortschritt`, `sensor.…_druckstatus`, `sensor.…_schicht` | 2.0: Fortschritt in %, Druckzustand (`standby`, `printing`, `paused`, `complete`, `cancelled`, `error`), aktuelle Schicht (Attribut `total_layer`; 2.6: Name *Aktuelle Schicht*). 2.6 (#27): `sensor.…_verbleibende_schichten` – noch zu druckende Schichten, außerhalb eines Drucks leer |
| `sensor.…_maschinenstatus` | 2.2: was der Drucker gerade macht, auch außerhalb eines Drucks (Snapmakers `machine_state_manager`): `idle`, `printing`, `xyz_offset_calibrate`, `bed_leveling`, `flow_calibration`, `shaper_calibrate`, `upgrading`, `abnormal`, `screws_tilt_adjust`, `auto_load`, `auto_unload`, `manual_load`, `park_point_calibration`, `homing_origin_calibration`; Attribute `action` (aktueller Schritt, z. B. `wait_nozzle_cooling`), `head` (1–4), `needs_user` (das Display wartet auf eine Bestätigung) |
| `number.…_bett_solltemperatur`, `number.…_duse_1_solltemperatur` … `_4_…`, `number.…_bauteillufter`, `number.…_geschwindigkeit` | 2.0: Solltemperaturen, Bauteillüfter, Geschwindigkeit |
| `button.…_druck_pausieren`, `…_druck_fortsetzen`, `…_druck_abbrechen`, `…_not_halt`, `…_referenzfahrt_alle_achsen` | 2.0: Drucksteuerung und Referenzfahrt |
| `light.…_innenraumlicht` | 2.0: Innenraumlicht (und weitere `led`-Objekte des Druckers) |
| `sensor.…_wartung_fallig` | Anzahl fälliger Wartungspunkte, Attribut `items` |
| `sensor.…_druckermeldungen` | Anzahl offener Firmware-Meldungen, Attribut `errors` mit Text, Hinweis und Rohcode (2.3: Text auf de, en, es, fr, it, nl, pt, tr), Attribut `log` mit den letzten 15 Meldungen (Zeit, Text). 2.6.1 (#39): zählt, was die Karte zeigt – auch Einzugsfehler (Attribut `feeder_errors`: Kopf, Fehler, z. B. fehlgeschlagenes automatisches Laden) und `machine` (`abnormal` oder `needs_user`) |
| `sensor.…_wlan_signal`, `sensor.…_emmc_verschleiss` | 2.3, nur mit der paxx12 Extended Firmware: WLAN-Signal am Drucker in dBm und verbrauchte Lebensdauer des internen Speichers in % (Attribut `pre_eol`: `normal`, `warning`, `urgent`); Diagnose, alle 5 min |
| `switch.…_filament_automatisch_nachfullen`, `…_nachfullen_ohne_farbprufung`, `…_verhedderungs_erkennung`, `…_licht_aus_nach_dem_druck` | Firmware-Einstellungen (am Drucker gespeichert) |
| `select.…_empfindlichkeit_verhedderungs_erkennung` | `low`, `medium`, `high` |
| `switch.…_ki_kamera_erkennung`, `…_ki_erkennung_spaghetti`, `…_ki_erkennung_verschmutztes_bett`, `…_ki_erkennung_ruckstande` | 2.5.0b3 (#22): KI-Erkennung der Kamera – Spaghetti (im Druck), Fremdkörper auf dem Bett (vor dem Druck, bei Snapmaker „Fremdkörpererkennung“; Firmware-Schlüssel `clean_bed`), Rückstände im Druck (ab Werk aus). 2.6 (#30): Namen geändert (vorher „verschmutztes Bett“/„Rückstände“); Entitäts-IDs bestehender Installationen bleiben, neue bekommen `…_fremdkorper_auf_dem_bett` / `…_ruckstande_im_druck`. (Klipper-Objekt `defect_detection`, `DEFECT_DETECTION_CONFIG`), speichert der Drucker selbst wie am Touchscreen; nur bei Firmware, die sie hat. Nicht die Verhedderungs-Erkennung (die überwacht den Filamentweg). Die Düsenerkennung lässt sich per Befehl nicht schalten – nur Anzeige in der Karte |
| `select.…_ki_erkennung_<Art>_empfindlichkeit` | 2.5.0b3: `low`, `high` je Art |
| `number.…_ki_erkennung_<Art>_pruffenster` | 2.5.0b3: Kamerabilder 1–20, standardmäßig deaktiviert |
| `number.…_flussrate` | Flussrate in % (M221, 50–150), auch während des Drucks |
| `sensor.…_bettnivellierung_spanne` | höchster minus tiefster Messpunkt des geladenen Bed Mesh in mm; Attribute `matrix`, `min`, `max`, `mean`, `profile`, `mesh_min`, `mesh_max`; 2.7: `measured_at`, `measured_first`, `history` (Datum/Uhrzeit und Spanne der letzten 20 Messungen) |
| `sensor.…_top_cover`, `number.…_top_cover_abluftlufter`, `number.…_top_cover_umluftlufter` | erst wenn eine Top Cover erkannt wird: Kammermodus (`idle`, `cool`, `preheat`, `hot`), Attribute `exhaust`, `inner`, `inner_rpm`, `filter_hours`, `desired_temp`; Lüfter in % |
| `select.…_top_cover_modus`, `number.…_top_cover_kammer_soll` | Modus der Top Cover (`idle`, `cool`, `preheat`, `hot`) und ihr Kammer-Soll in °C |
| `select.…_leisemodus` | 2.6 (#32): `normal`, `reduced` (240 mm/s), `quiet` (170 mm/s) – begrenzt die Höchstgeschwindigkeit mit `SET_VELOCITY_LIMIT VELOCITY=…`: die lauten schnellen Leerfahrten werden langsamer, langsame Fahrten und die Druckgeschwindigkeit bleiben. Bleibt gewählt (auch nach einem Neustart des Druckers, wird dann neu gesetzt), bis wieder `normal` gewählt wird; das stellt das eingestellte `printer.max_velocity` wieder her. Attribute `max_velocity` (aktuell), `configured_velocity`. Die Geschwindigkeiten beim Kopfwechsel sind feste Konfiguration und zur Laufzeit nicht änderbar |

Das Attribut `head_states` von `sensor.…_filamente` sagt pro Kopf, ob er `parked` (im Dock) oder `active` (auf dem Schlitten) ist.

Die Slot-Sensoren tragen zusätzlich das Attribut `rfid` mit den Daten des Spulen-Chips.

2.4: **`todo.…_wartung`** und **`todo.…_filament_einkaufsliste`** – nur wenn in den Optionen eingeschaltet (standardmäßig aus). Wartung: fällige Punkte (2.5.0b2: die Beschreibung verlinkt Snapmakers [Wartungsanleitung](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), ebenso der Wartungsbereich der Karte und der Knopf *Anleitung* der Benachrichtigung *Wartung fällig*), Abhaken = `maintenance_done` (der Werkzeugwechsel-Zähler der Firmware wird am Drucker zurückgesetzt). Einkaufsliste: Spulen unter der Warnschwelle, Abhaken/Entfernen bleibt gemerkt, bis die Spule nicht mehr knapp ist. Mit *In diese Aufgabenliste eintragen* landen die Einträge stattdessen dort und die eigene Liste gibt es nicht.

2.5: **`calendar.…_drucke`** (Option *Drucke als Kalender*, Abschnitt Dateien, standardmäßig aus): vergangene Drucke aus der Historie (Start → Ende, Ergebnis, Filament, Kosten), der laufende Druck (Start → erwartetes Ende) und geplante Aufträge mit Startzeit (Start + Zeit der Datei). Aus Daten der Integration; keine zusätzlichen Abfragen.

2.4: **`event.…_druckereignis`** feuert bei jedem Anlass, den die Benachrichtigungen kennen – `complete`, `cancelled`, `error`, `paused`, `alert`, `first_layer`, `almost_done`, `last_layers` (2.4.2), `spool_low`, `spool_runout`, `bed_cool`, `maintenance`, `chamber_ready` – mit `name`, `file`, `message`, unabhängig davon, ob Benachrichtigungen eingerichtet sind. In einer Automation: Auslöser *Entität → Druckereignis*, Bedingung auf den Ereignistyp (oder Zustands-Auslöser mit Attribut `event_type`).

Ereignis `snapmaker_u1_card_print_finished` bei jedem Druckende, mit `file`, `name`, `result`, `duration_s`, `tool_changes`, `energy_kwh`, `energy_cost`, `filament_g`, `filament_cost`, `total_cost` – für eigene Automationen.

## Dienste

### `snapmaker_u1_card.start_print`

```yaml
action: snapmaker_u1_card.start_print
data:
  filename: Benchy_PLA.gcode
  mapping: {"0": 2, "1": 0}   # Filament 1 → Kopf 3, Filament 2 → Kopf 1; weglassen = automatisch
  bed_leveling: true
  flow_calibration: false
  timelapse: false
```

Ohne `mapping` nimmt der Dienst denselben Vorschlag wie die Karte. Mit `pause_layers: [12, 40]` hält der Drucker vor diesen Schichten an.

**Wie „Pause vor Schicht“ funktioniert.** Klipper und die U1-Firmware haben dafür keinen Befehl. Die Integration legt deshalb eine Kopie der Datei an (`<Name>.u1pause-12-40.gcode`), schreibt dort `PAUSE` vor den Schichtwechsel (`;LAYER_CHANGE` aus Orca/Snapmaker Orca, auch Cura-Markierungen) und druckt die Kopie. Die Firmware behandelt `PAUSE` in Dateien ausdrücklich. Die Kopie ist in der Dateiliste ausgeblendet und wird nach dem Druck gelöscht; die Historie zeigt die Originaldatei. Fortsetzen am Display oder mit dem Knopf in der Karte.

### Warteschlange

```yaml
action: snapmaker_u1_card.queue_add      # gleiche Felder wie start_print
data: {filename: Halter.gcode, mapping: {"0": 1}, pause_layers: [8]}
action: snapmaker_u1_card.queue_start    # ersten Auftrag starten (oder job_id)
action: snapmaker_u1_card.queue_move     # job_id, position (0 = vorne)
action: snapmaker_u1_card.queue_remove   # job_id
action: snapmaker_u1_card.queue_clear
```

Moonrakers eigene Warteschlange (`[job_queue]`) ist auf dem U1 nicht geladen und kennt keine Filamentzuordnung, deshalb führt die Integration die Liste selbst. Sie übersteht Neustarts. Nach einem Druck kommt eine Benachrichtigung „Nächster Auftrag wartet“ (an die eingetragenen Dienste).

2.4: **Startzeit.** `queue_add` mit `start_at` (Datum und Uhrzeit; ohne Zone in der Zeitzone von Home Assistant) plant den Auftrag; im Druckdialog: *Startzeit (Warteschlange)* → *Planen*. 2.5.0b2: Der Dialog hat eine eigene Auswahl – Schnellwahl (*In 1 Std.*, *Heute 20:00/22:00*, *Morgen 07:00*, *Direkt danach*), *Eigene Zeit* mit heute/morgen/übermorgen, Monatskalender und Zifferblatt (Stunden auf einem Doppelring, innen 0–11, außen 12–23, dann Minuten; Antippen = 5 min, Ziehen = minutengenau, Tastatur ±1/±5); eine Zeit in der Vergangenheit lässt sich nicht planen. Beim Planen nur eine Bett-Frage: *zur Startzeit fragen* (`confirm_bed: true`) oder *Druckbett ist jetzt leer* (`confirm_bed: false`). Die Benachrichtigungen sind kurz, z. B. *Box · 07:30: Druckbett frei?*. Zu dieser Zeit:
- `confirm_bed: true` (Standard): Eine Benachrichtigung (Gruppe 1) fragt *Bett frei – starten*; der Knopf startet den Auftrag, ebenso *Starten* am Auftrag in der Karte. Ohne Bestätigung wartet der Auftrag.
- `confirm_bed: false`: Der Auftrag startet selbst, sobald der Drucker frei ist (mit *automatisch einschalten* vorher eingeschaltet); druckt er noch, wartet der Auftrag bis zum Ende.
- Eine Zeit, die verstrichen ist, während Home Assistant nicht lief, wird nie nachgeholt: Der Auftrag wird als *verpasst* markiert und gemeldet. Ein abgelehnter Start bleibt am Auftrag stehen (*fehlgeschlagen: …*) und wird gemeldet, nicht wiederholt.
- 2.4.0b4: **Dazwischen ein Druck zu Ende gegangen** (auf dem Bett liegt ein Teil): Die Rückfrage kommt immer, auch mit `confirm_bed: false`. Nur ein Auftrag, dessen Drucker seit dem Planen unberührt blieb, startet selbst. Fällig, während ein anderer Druck läuft: Der Auftrag wartet auf dessen Ende (`wait`) und fragt dann. Nie zwei Aufträge gleichzeitig – einer nach dem anderen.
- 2.4.0b4: **Direkt danach** (`after_prev: true`, Druckdialog: *Direkt danach drucken*): ohne Startzeit; der Auftrag wartet auf den laufenden Druck bzw. den Auftrag davor und fragt dann immer nach dem Druckbett (mit Kamerabild, wenn eine Kamera eingerichtet ist).
- Der Druckdialog warnt, wenn sich eine Startzeit mit dem laufenden Druck oder einem anderen geplanten Auftrag (Start + Dateizeit) überschneidet.

- 2.7: **Fertig um ca.** Im Druckdialog kann die Zeit auch das gewünschte Ende sein (*Start um* / *Fertig um ca.*). Der Start ist das Ende minus der erwarteten Dauer: Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers + Startablauf (restlicher Ablauf, Bettnivellierung falls an, Flusskalibrierung je benutztem Kopf falls an). Die Anteile lernt die Integration aus den letzten fertigen Drucken (Maschinenstatus während des Startablaufs, Historienfeld `prep_phases`), bis dahin Startwerte (5 min, 7 min, 2 min je Kopf). Angeboten werden nur Enden, die noch erreichbar sind; der Dialog sagt dazu, dass die Zeit ungefähr ist und auf der Slicer-Zeit beruht. Geplant wird mit dem berechneten Start (`start_at`). Attribut `start_model` am Dateien-Sensor (`base_s`, `leveling_s`, `flow_head_s`, `factor`, `learned`).
- 2.5 (**experimentell**): **Starten, wenn …** (`start_when: cheap | pv`, Druckdialog: *Starten, wenn …*): Der Auftrag startet, sobald der Strompreis bei oder unter *„Günstiger Strom“ unter* liegt bzw. der PV-Überschuss-Sensor den Druck deckt (*Nötiger PV-Überschuss*, sonst die mittlere Leistung bisheriger Drucke) – jeweils 5 Minuten lang. Ein `start_at` ist dann der späteste Start. Danach dieselben Bett-Regeln wie oben. Verfolgt werden nur Zustandsänderungen der beiden Entitäten und nur, solange so ein Auftrag wartet; ein Festpreis ist nie „günstig“. In der Karte nur angeboten, wenn eingerichtet (Einstellungen → Strom).

```yaml
action: snapmaker_u1_card.queue_add
data: {filename: Halter.gcode, start_at: "2026-11-20 06:30:00", confirm_bed: true}
```

Attribut `sched` des Auftrags im Warteschlangen-Sensor: leer (wartet auf seine Zeit), `wait` (Drucker belegt oder ein früherer Auftrag zuerst, 2.4.0b4), `confirm`, `due`, `starting`, `missed`, `error` (mit `sched_error`). `bed_used: true` = seit dem Planen ist ein Druck zu Ende gegangen; `after_prev: true` = direkt danach.

### `snapmaker_u1_card.maintenance_done` / `backup_timelapses` / `backup_config`

`item: plate | nozzle | rails | belts | filter | carbon_rods | lead_screws | coupling | pogo` setzt den Wartungszähler zurück. `backup_timelapses` sichert sofort und räumt danach auf dem Drucker auf. `backup_config` sichert die Drucker-Konfiguration sofort und antwortet mit `status` (`saved`, `unchanged`, `empty`), Anzahl Dateien, übersprungenen Dateien und den vorhandenen Ständen.

### `snapmaker_u1_card.set_filament` / `set_preference`

```yaml
action: snapmaker_u1_card.set_filament   # Spule ohne RFID; nicht während eines Drucks
data:
  slot: 2            # Kopf 1–4
  type: PETG
  sub_type: HF       # optional
  vendor: Generic    # optional
  color: "#1B5E20"   # optional
  colors: ["#C0C0C0", "#FFD700"]   # optional: mehrfarbige Spule (bis 5), ersetzt color
  force: false       # true = auch eine offizielle Snapmaker-Spule überschreiben

action: snapmaker_u1_card.set_preference
data:
  preference: auto_replenish   # replenish_ignore_color | entangle_detect | end_led_off | entangle_sensitivity
                               # 2.5.0b3: defect_detection | defect_noodle | defect_clean_bed | defect_residue
                               #          defect_<Art>_sensitivity | defect_<Art>_window
  value: true                  # entangle_sensitivity: low | medium | high; defect_…_sensitivity: low | high; defect_…_window: 1–20
```

Beides geht an die Firmware (`SET_PRINT_FILAMENT_CONFIG`, `SET_PRINT_PREFERENCES` aus u1-klipper `print_task_config.py`). Der Drucker speichert die Werte selbst, das Display zeigt sie ebenfalls.

### `snapmaker_u1_card.send_gcode` / `tool_change`

```yaml
action: snapmaker_u1_card.send_gcode     # gibt die Antworten des Druckers zurück
data:
  script: |
    M105
    SET_GCODE_OFFSET Z_ADJUST=-0.02
response_variable: antwort               # {script, ok, error, responses}

action: snapmaker_u1_card.tool_change    # nicht während eines Drucks
data:
  head: 3          # 1–4
  action: pick     # pick = diesen Kopf aufnehmen, park = Kopf vom Schlitten ablegen
```

`send_gcode` nimmt höchstens 20 Zeilen. 2.7: nur für Administratoren (jeder G-Code ist möglich); Automationen laufen weiter, die Konsole in der Karte ist für andere Benutzer ausgeblendet. Während eines Drucks sind nur Feineinstellungen erlaubt: Temperaturen (`M104`, `M140`, `SET_HEATER_TEMPERATURE`), Lüfter (`M106`, `M107`, `SET_FAN_SPEED`), Geschwindigkeit und Flussrate (`M220`, `M221`), `SET_GCODE_OFFSET`, `SET_PRESSURE_ADVANCE`, `SET_VELOCITY_LIMIT`, `SET_RETRACTION`, `SET_LED`, `SET_PURIFIER`, Meldungen, `PAUSE`/`RESUME`/`CANCEL_PRINT`, `EXCLUDE_OBJECT`, `M112` und lesende `GET_…`/`QUERY_…`-Befehle. Alles, was fährt, referenziert, misst oder Köpfe wechselt, wird bis zum Druckende abgelehnt. Lehnt die Firmware einen Befehl ab, kommt das als `ok: false` mit der Meldung zurück. Die Antworten stammen aus dem G-Code-Speicher von Moonraker.

`tool_change` nutzt die Befehle der Firmware (`T<n> A0` nimmt den physischen Kopf n ohne Filamentzuordnung, `PARK_EXTRUDER…` legt den Kopf vom Schlitten ab). Bei Bedarf fährt der Drucker vorher X/Y an.

### `snapmaker_u1_card.filament`

2.1.3: Filament eines Kopfes laden oder entladen, so wie die Firmware selbst (auch die Knöpfe im Kopf-Dialog der Karte). Während eines Drucks gesperrt.

```yaml
action: snapmaker_u1_card.filament
data:
  head: 2           # 1–4
  action: unload    # unload, load oder stop
```

2.7: mehrere Köpfe nacheinander mit `heads` statt `head`:

```yaml
action: snapmaker_u1_card.filament
data:
  heads: [1, 2, 4]
  action: load
```

Das nutzt `AUTO_FEEDING_BATCH` der Firmware, das den nächsten Kopf schon vorheizt (ohne dieses Makro einzeln nacheinander). Köpfe, bei denen es gerade nicht geht, werden übersprungen; bleibt keiner übrig, wird der Aufruf abgelehnt. Ein Fehler beendet den Vorgang. `action: stop` hört nach dem aktuellen Kopf auf. Fortschritt: Attribut `filament_job` am Filament-Sensor (`action`, `running`, `stopping`, `error`, `heads` mit `head` 0–3, `state` waiting/running/done/skipped/error/stopped und `reason`).

Weiches Filament (TPU, PVA, PEBA; `print_task_config.filament_soft`) wird bei `unload` abgelehnt.

`unload` führt dieselben Schritte aus wie „Am Druckende entladen“ der Firmware: `AUTO_FEEDING EXTRUDER=<n> UNLOAD=1 STAGE=prepare` (zur Abwurfposition fahren, auf die Filamenttemperatur heizen) und danach `STAGE=doing` (zurückziehen, abschneiden, Heizung aus). `load` sendet `AUTO_FEEDING EXTRUDER=<n> LOAD=1`: Der Einzug zieht ein am Eingang wartendes Filament ein; ohne Filament oder mit ausgeschaltetem Automatik-Modus des Einzugs tut die Firmware nichts. Der Aufruf kehrt zurück, wenn der Drucker fertig ist (ein paar Minuten).

2.2: Der Dienst prüft vorher (Einzug und Sensor im Kopf): Laden braucht Filament am Einzug und keins im Kopf, Entladen Filament im Kopf; sonst lehnt er mit dem Grund ab. Danach prüft er das Ergebnis: Nach dem Laden muss der Sensor im Kopf Filament sehen, nach dem Entladen muss der Einzug es als fertig melden (2.7.0b6: Das Ende des Filaments bleibt am Sensor im Kopf, bis du es herausziehst). `tool_change` prüft ebenso, ob der Kopf wirklich aufgenommen bzw. abgelegt wurde.

### `snapmaker_u1_card.move`

2.3: Kopf von Hand verfahren (auch das Steuerkreuz *Verfahren* im Steuerungs-Reiter der Karte). Im Druck gesperrt und während der Drucker etwas anderes tut (Kalibrierung, Laden); braucht eine Referenzfahrt.

```yaml
action: snapmaker_u1_card.move
data:
  axis: x          # x, y oder z
  distance: -10    # mm, −100 … 100
```

```yaml
action: snapmaker_u1_card.move
data:
  position: front  # center (Mitte) oder front (vorne über der Platte)
```

Die Bewegung bleibt über der Platte (X 0–271, Y 0–270 – hinter Y 270 liegt der Dockbereich; Z mindestens 1 mm). Das Ziel ist absolut und auf diese Grenzen begrenzt; die Bewegung läuft in einem eigenen G-Code-Zustand (`SAVE_GCODE_STATE` … `RESTORE_GCODE_STATE`). Vor einer festen Position fährt die Düse auf 30 mm hoch, wenn sie tiefer steht. Steht der Kopf im Dockbereich, wird abgelehnt (erst referenzieren).

### `snapmaker_u1_card.machine_command`

2.0: Das, was die Bedienelemente der Karte senden, auch für Automationen. `action`: `pause`, `resume`, `cancel`, `emergency_stop`, `home` (`target`: `all`, `x`, `y`, `z`; im Druck gesperrt), `set` (`target`: `bed_target`, `extruder…_target`, `fan_speed`, `speed_factor`, `<lüfter>_speed`; `value`: Zahl) oder `switch` (`target`: `output_pin_<name>`, `led_<name>`; `value`: an/aus). Nur Objekte, die der Drucker meldet; Werte werden begrenzt (Bett 0–120 °C, Düse 0–300 °C, Geschwindigkeit 10–300 %).

```yaml
action: snapmaker_u1_card.machine_command
data: { action: set, target: bed_target, value: 60 }
```

### `snapmaker_u1_card.refresh`

Lädt Dateiliste, Zeitraffer und Filamente sofort neu.

### `snapmaker_u1_card.power_on` / `power_off`

Einschalten (optional `wait: true`: erst zurück, wenn Klipper bereit ist) bzw. sicher ausschalten: herunterfahren (`machine.shutdown`), warten bis der Drucker nicht mehr antwortet plus 10 s, dann Strom aus.

Abgelehnt bzw. abgebrochen wird das Ausschalten, wenn

- ein Druck läuft oder pausiert ist, auch wenn der Drucker gerade kurz nicht antwortet (WLAN-Aussetzer zählt nicht als „fertig“),
- der Drucker direkt vor dem Herunterfahren oder vor dem Abschalten meldet, dass er druckt oder eine Heizung einen Sollwert hat (z. B. Druck am Display gestartet),
- der Drucker gerade über Auto-Ein hochfährt.

Für einen abgestürzten Drucker, der noch als druckend erfasst ist: `force: true` (die Karte bietet das nur an, wenn der Drucker nicht antwortet). Während des Herunterfahrens nimmt `start_print` keine Drucke an.
