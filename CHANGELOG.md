# Changelog

Each `## x.y.z` section becomes the text of the GitHub release, which HACS shows
in the update dialog. Newest first. After updating: restart Home Assistant and
reload the dashboard (the card shows a hint if the browser still has the old one).

## 2.7.3

Bugfix release for 2.7 – everything from 2.7.2, 2.7.1 and 2.7.0 is below.

**Fixed in 2.7.3**
- **Electricity price with Home Assistant 2027.1** (#52, thanks Rustam751 for finding it): Home Assistant 2027.1 stores the settings of the energy dashboard in a new form, so the card no longer found the price in them and the energy cost of a print stayed empty. Both forms are read now. Only affected if neither a price entity nor a fixed price is set in the card's settings.
- All tests also pass on the beta of Home Assistant 2027.1.

**Fixed in 2.7.2**
- **Reason for a pause was missing** (#51, thanks dodgepong): when the AI detection paused a print for spaghetti, Home Assistant only said "paused". The firmware names the reason in a place that was only read for errors. It now shows in the card, the notification and the printer messages. Filament runout and tangle pauses use the same way and are covered too.
- **New printer message**: "Filament wrapped around the print head", which the camera can detect as well, in all nine languages.

**New and fixed in 2.7.1**
- **Progress notification lagged behind** (Android): the updates at 80 and 90 % were sent on time, but the phone could hold them back while idle. They now go out with high priority, still silent, plus one more at 95 %.
- **Discord, Telegram and other services as notification targets** (#47, thanks Arighaii): everything with a notify entity can be picked in the settings (Discord: Home Assistant 2026.12 or newer). Discord and Telegram also get the picture. No buttons there. Built from Home Assistant's source code and not tried with real accounts yet – feedback is welcome.
- **All texts in all nine languages**: notifications, self test, calendar, to-do lists and error messages now also come in Spanish, French, Italian, Dutch, Portuguese, Turkish and Simplified Chinese instead of English. Chinese is new for settings, entities, actions, printer messages and Assist. Corrections from native speakers are welcome.
- **Fewer database entries** (#49, thanks dr-apple): the nozzle, bed, chamber and CPU temperature sensors no longer write every wobble. From 0.5 °C on at once, smaller changes at most every 30 s. The card stays exact and live. How to exclude the *Printer values* sensor from the recorder is in the troubleshooting guide.

**2.7.0**

Load or unload several heads in one go, scan spool labels, plan a print by its end time, notifications in the browser and with the reason for a pause, bed mesh measurements to download, and support for Bespok3d next to paxx12. New options are off by default and nothing polls the printer more often. Includes the security fix of 2.6.2. Tested with Home Assistant 2026.2, 2026.10 and 2026.12.

🎉 **Thank you for 2026!** To everyone who uses the card, tests, reports bugs, sends ideas, translates, contributes or buys a coffee. Here's to many successful prints in 2027! For 2.7 special thanks to bggsolar (#43), svenvdmeer (#44) and dshokouhi (#41).

**Note when updating**
- **G-code only for administrators**: the action `send_gcode` needs an administrator, and the console in the card is hidden for other users. Automations keep working.
- **TPU is no longer offered for unloading**: the printer cannot unload soft filament (TPU, PVA, PEBA) automatically. Loading works as before.
- Coming from 2.6.1 or older: image addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead (see 2.6.2).

**Loading and unloading**
- **Several heads in one go**: *Load* and *Unload* above the heads open a list of all four heads, like on the printer's display. What works now is preselected, the rest is greyed with the reason. The next head already heats up while the current one is done. Progress per head, *Stop after this head*, and it goes on if you close the dialog. If something goes wrong at a head, the remaining ones are not touched. Not during a print. Service `filament`: `heads: [1, 3]` and `action: stop`.
- **"Unloading did not work" although it did**: the end of the filament stays at the sensor in the head until you pull it out. Now the printer's own result counts.
- **Loading was greyed** although the filament was only inserted, or unloaded and not pulled out yet.

**Spoolman**
- **Scan a spool label** (#43, idea and concept by bggsolar): *Scan spool* on each head and in the *Spoolman* tab opens the scanner of the Home Assistant app and puts the spool in the head. The card asks first if the head already has a spool, the spool is in another head, a print is running, the head is empty or its RFID tag reports another material. Cards have no official access to the scanner; choosing from the list always works.
- **Spool chosen during a print** (#43): the printer gets its material and colour after the print, if the spool is still assigned to that head. With SpoolLink nothing changes.

**Planning**
- **By end time** (print dialog, queue): *Done at approx.* – the start is the end minus the slicer time × this printer's speed factor plus the start sequence (bed leveling, flow calibration per head used), learned from your last prints. The time is approximate.

**Notifications**
- **In the browser** (Home Assistant 2026.12 or newer): browsers registered with the **HTML5** integration can be picked as targets, with camera image and buttons, also with the dashboard closed.
- **Why it paused**: e.g. *Print paused: Foreign object on the bed*, spaghetti, filament ran out. Also in the pause overlay of the camera image and in the event entity (`reason`, `reason_text`).
- **Figures in the camera image** (option): progress, layer, remaining time and end, active head, bed and next pause in a band at the bottom.
- **Progress more often at home** (option): every percent, at most once a minute, outside the daily budget – for phones connected to Home Assistant directly.
- **Printer symbol** in the Android status bar and the print's name in the title (thanks to dshokouhi, #41).
- **Progress notification that stayed after the print and counted up**: at the end it is now replaced by a plain one that disappears after a few seconds.

**Bed mesh**
- **With date and time**: every new measurement is noted (the last 20) with its spread, download as **CSV** (one row per point) or **JSON**. New attributes `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in the card** (#44) with the plugin *Remote Screen*.
- **Spoolman plugin**: the spool per head comes from the printer, as with SpoolLink, and the usage is not booked on a second spool as well.
- **Chamber heater**: the limits come from the printer's configuration (Panda Breath: 60 °C with Bespok3d, 80 °C with paxx12).
- Shown under *System → Firmware* and in the self test; the documentation has an overview of what works with which firmware. The touchscreen is confirmed on a printer; the Spoolman plugin and the chamber heater are built from the plugins' source code and not tested on one yet – feedback is welcome.

**Camera**
- **Back on WebRTC sooner** after a short drop (10 s, 30 s, 2 min instead of 10 minutes on MJPEG). *System → Camera picture* shows how the picture arrives.
- **No black bars on the phone** with a fixed camera height (`camera_height`).

**Fixed**
- **File search** works like a file explorer: every word must appear somewhere in the name or folder; case, accents and `_ - .` do not matter.
- **Timelapse and G-code download on Android** ("download failed").
- **Print dialog stuck at the end of the card** after *Print again* on the phone.
- **paxx12**: if `/firmware-config/` answers 502 after a boot, the known version stays and the check runs again later.
- Queries that run once after switching on are repeated if they fail; before, machine values or the chamber heater could be missing until the printer had been off again.

### Deutsch

Fehlerbehebungen für 2.7 – alles aus 2.7.2, 2.7.1 und 2.7.0 steht darunter.

**Behoben in 2.7.3**
- **Strompreis mit Home Assistant 2027.1** (#52, danke Rustam751 fürs Finden): Home Assistant 2027.1 speichert die Einstellungen des Energie-Dashboards in neuer Form. Die Karte fand den Preis darin nicht mehr, und die Stromkosten eines Drucks blieben leer. Jetzt werden beide Formen gelesen. Betroffen ist nur, wer in den Einstellungen der Karte weder eine Preis-Entität noch einen Festpreis eingetragen hat.
- Alle Tests laufen auch auf der Beta von Home Assistant 2027.1.

**Behoben in 2.7.2**
- **Pausengrund fehlte** (#51, danke dodgepong): Hat die KI-Erkennung den Druck wegen Spaghetti pausiert, stand in Home Assistant nur „pausiert“. Die Firmware nennt den Grund an einer Stelle, die wir nur bei Fehlern gelesen haben. Er steht jetzt in der Karte, in der Benachrichtigung und in den Druckermeldungen. „Filament leer“ und „Filament verheddert“ laufen über denselben Weg und sind mit abgedeckt.
- **Neue Druckermeldung**: „Filament um den Druckkopf gewickelt“, das erkennt die Kamera ebenfalls, in allen neun Sprachen.

**Neu und behoben in 2.7.1**
- **Fortschritts-Benachrichtigung hinkte nach** (Android): Die Updates bei 80 und 90 % wurden pünktlich gesendet, das Handy konnte sie im Ruhezustand aber zurückhalten. Sie gehen jetzt mit hoher Priorität raus, weiterhin lautlos, dazu eins bei 95 %.
- **Discord, Telegram und andere Dienste als Benachrichtigungsziel** (#47, danke Arighaii): Alles mit einer Notify-Entität lässt sich in den Einstellungen auswählen (Discord: ab Home Assistant 2026.12). Discord und Telegram bekommen auch das Bild. Knöpfe gibt es dort nicht. Nach dem Quelltext von Home Assistant gebaut und noch nicht mit echten Konten ausprobiert – Rückmeldungen sind willkommen.
- **Alle Texte in allen neun Sprachen**: Benachrichtigungen, Selbsttest, Kalender, Aufgabenlisten und Fehlermeldungen kommen jetzt auch auf Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch, Türkisch und vereinfachtem Chinesisch statt auf Englisch. Chinesisch ist neu bei Einstellungen, Entitäten, Aktionen, Druckermeldungen und Assist. Korrekturen von Muttersprachlern sind willkommen.
- **Weniger Datenbank-Einträge** (#49, danke dr-apple): Die Temperatur-Sensoren für Düsen, Bett, Kammer und CPU schreiben nicht mehr jedes Zittern. Ab 0,5 °C sofort, kleinere Änderungen höchstens alle 30 s. Die Karte bleibt genau und live. Wie man den Sensor *Druckerwerte* vom Recorder ausschließt, steht in der Fehlersuche.

**2.7.0**

Mehrere Köpfe auf einmal laden oder entladen, Spulenetiketten scannen, einen Druck nach der Endzeit planen, Benachrichtigungen im Browser und mit Pausengrund, Bettmessungen zum Herunterladen und Unterstützung für Bespok3d neben paxx12. Neue Optionen sind standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Sicherheits-Korrektur aus 2.6.2. Getestet mit Home Assistant 2026.2, 2026.10 und 2026.12.

🎉 **Danke für 2026!** An alle, die die Karte nutzen, testen, Fehler melden, Ideen schicken, übersetzen, mitbauen oder einen Kaffee ausgeben. Auf viele erfolgreiche Drucke 2027! Für 2.7 besonderer Dank an bggsolar (#43), svenvdmeer (#44) und dshokouhi (#41).

**Hinweise zum Update**
- **G-Code nur für Administratoren**: Die Aktion `send_gcode` braucht einen Administrator, und die Konsole der Karte ist für andere Benutzer ausgeblendet. Automationen laufen weiter.
- **TPU wird beim Entladen nicht mehr angeboten**: Weiches Filament (TPU, PVA, PEBA) kann der Drucker nicht automatisch entladen. Laden geht wie bisher.
- Beim Update von 2.6.1 oder älter: Aus einem Attribut kopierte Bildadressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen (siehe 2.6.2).

**Laden und Entladen**
- **Mehrere Köpfe auf einmal**: *Laden* und *Entladen* über den Köpfen öffnen eine Liste mit allen vier Köpfen, wie am Display des Druckers. Was gerade geht, ist vorausgewählt, der Rest ist grau mit dem Grund. Der nächste Kopf heizt schon vor, während der aktuelle dran ist. Fortschritt je Kopf, *Nach diesem Kopf aufhören*, und es läuft weiter, wenn du den Dialog schließt. Klappt es an einem Kopf nicht, werden die übrigen nicht mehr angefasst. Nicht während eines Drucks. Dienst `filament`: `heads: [1, 3]` und `action: stop`.
- **„Entladen hat nicht geklappt“, obwohl es geklappt hat**: Das Ende des Filaments bleibt am Sensor im Kopf, bis du es herausziehst. Jetzt zählt das Ergebnis, das der Drucker selbst meldet.
- **Laden war grau**, obwohl das Filament nur eingesteckt oder schon entladen und noch nicht herausgezogen war.

**Spoolman**
- **Spulenetikett scannen** (#43, Idee und Konzept von bggsolar): *Spule scannen* an jedem Kopf und im Reiter *Spoolman* öffnet den Scanner der Home-Assistant-App und ordnet die Spule dem Kopf zu. Die Karte fragt vorher nach, wenn der Kopf schon eine Spule hat, die Spule in einem anderen Kopf steckt, ein Druck läuft, der Kopf leer ist oder sein RFID-Tag ein anderes Material meldet. Karten haben keinen offiziellen Zugriff auf den Scanner; die Auswahl aus der Liste geht immer.
- **Spule während des Drucks gewählt** (#43): Der Drucker bekommt Material und Farbe nach dem Druck, wenn die Spule dann noch diesem Kopf zugeordnet ist. Mit SpoolLink ändert sich nichts.

**Planen**
- **Nach Endzeit** (Druckdialog, Warteschlange): *Fertig um ca.* – der Start ist das Ende minus Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers plus Startablauf (Bettnivellierung, Flusskalibrierung je benutztem Kopf), gelernt aus deinen letzten Drucken. Die Zeit ist ungefähr.

**Benachrichtigungen**
- **Im Browser** (ab Home Assistant 2026.12): Browser, die bei der **HTML5**-Integration angemeldet sind, lassen sich als Ziel wählen, mit Kamerabild und Knöpfen, auch bei geschlossenem Dashboard.
- **Warum pausiert**: z. B. *Druck pausiert: Fremdkörper auf dem Bett*, Spaghetti, Filament leer. Auch im Pausen-Overlay des Kamerabilds und in der Ereignis-Entität (`reason`, `reason_text`).
- **Infos im Kamerabild** (Option): Fortschritt, Schicht, Restzeit und Ende, aktiver Kopf, Bett und nächste Pause in einem Streifen unten.
- **Fortschritt im Heimnetz öfter** (Option): jedes Prozent, höchstens einmal pro Minute, außerhalb des Tageslimits – für Handys, die direkt mit Home Assistant verbunden sind.
- **Drucker-Symbol** in der Android-Statusleiste und der Name des Drucks im Titel (danke an dshokouhi, #41).
- **Fortschritts-Benachrichtigung, die nach dem Druck stehen blieb und hochzählte**: Am Ende wird sie jetzt durch eine einfache ersetzt, die nach wenigen Sekunden verschwindet.

**Bettnivellierung**
- **Mit Datum und Uhrzeit**: Jede neue Messung wird mit ihrer Spanne vermerkt (die letzten 20), Download als **CSV** (eine Zeile je Punkt) oder **JSON**. Neue Attribute `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in der Karte** (#44) mit dem Plugin *Remote Screen*.
- **Spoolman-Plugin**: Die Spule je Kopf kommt vom Drucker, wie bei SpoolLink, und der Verbrauch wird nicht zusätzlich auf eine zweite Spule gebucht.
- **Kammerheizung**: Die Grenzen kommen aus der Konfiguration des Druckers (Panda Breath: 60 °C mit Bespok3d, 80 °C mit paxx12).
- Wird unter *System → Firmware* und im Selbsttest angezeigt; in der Dokumentation steht eine Übersicht, was mit welcher Firmware geht. Der Touchscreen ist an einem Drucker bestätigt; Spoolman-Plugin und Kammerheizung sind nach dem Quelltext der Plugins gebaut und noch nicht an einem getestet – Rückmeldungen sind willkommen.

**Kamera**
- **Schneller zurück auf WebRTC** nach einem kurzen Abriss (10 s, 30 s, 2 min statt 10 Minuten auf MJPEG). *System → Kamerabild* zeigt, wie das Bild ankommt.
- **Keine schwarzen Balken am Handy** bei fester Kamerahöhe (`camera_height`).

**Behoben**
- **Dateisuche** funktioniert wie im Explorer: Jedes Wort muss irgendwo im Namen oder Ordner vorkommen; Groß-/Kleinschreibung, Akzente und `_ - .` spielen keine Rolle.
- **Download von Zeitraffer und G-Code unter Android** („Fehler bei Download“).
- **Druckdialog hing am Ende der Karte** nach *Nochmal drucken* am Handy.
- **paxx12**: Antwortet `/firmware-config/` nach dem Start mit 502, bleibt die bekannte Version, und die Prüfung läuft später erneut.
- Abfragen, die einmal nach dem Einschalten laufen, werden bei einem Fehler wiederholt; vorher konnten Maschinenwerte oder Kammerheizung fehlen, bis der Drucker wieder aus war.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.2

Bugfix release for 2.7 – everything from 2.7.1 and 2.7.0 is below.

**Fixed in 2.7.2**
- **Reason for a pause was missing** (#51, thanks dodgepong): when the AI detection paused a print for spaghetti, Home Assistant only said "paused". The firmware names the reason in a place that was only read for errors. It now shows in the card, the notification and the printer messages. Filament runout and tangle pauses use the same way and are covered too.
- **New printer message**: "Filament wrapped around the print head", which the camera can detect as well, in all nine languages.

**New and fixed in 2.7.1**
- **Progress notification lagged behind** (Android): the updates at 80 and 90 % were sent on time, but the phone could hold them back while idle. They now go out with high priority, still silent, plus one more at 95 %.
- **Discord, Telegram and other services as notification targets** (#47, thanks Arighaii): everything with a notify entity can be picked in the settings (Discord: Home Assistant 2026.12 or newer). Discord and Telegram also get the picture. No buttons there. Built from Home Assistant's source code and not tried with real accounts yet – feedback is welcome.
- **All texts in all nine languages**: notifications, self test, calendar, to-do lists and error messages now also come in Spanish, French, Italian, Dutch, Portuguese, Turkish and Simplified Chinese instead of English. Chinese is new for settings, entities, actions, printer messages and Assist. Corrections from native speakers are welcome.
- **Fewer database entries** (#49, thanks dr-apple): the nozzle, bed, chamber and CPU temperature sensors no longer write every wobble. From 0.5 °C on at once, smaller changes at most every 30 s. The card stays exact and live. How to exclude the *Printer values* sensor from the recorder is in the troubleshooting guide.

**2.7.0**

Load or unload several heads in one go, scan spool labels, plan a print by its end time, notifications in the browser and with the reason for a pause, bed mesh measurements to download, and support for Bespok3d next to paxx12. New options are off by default and nothing polls the printer more often. Includes the security fix of 2.6.2. Tested with Home Assistant 2026.2, 2026.10 and 2026.12.

🎉 **Thank you for 2026!** To everyone who uses the card, tests, reports bugs, sends ideas, translates, contributes or buys a coffee. Here's to many successful prints in 2027! For 2.7 special thanks to bggsolar (#43), svenvdmeer (#44) and dshokouhi (#41).

**Note when updating**
- **G-code only for administrators**: the action `send_gcode` needs an administrator, and the console in the card is hidden for other users. Automations keep working.
- **TPU is no longer offered for unloading**: the printer cannot unload soft filament (TPU, PVA, PEBA) automatically. Loading works as before.
- Coming from 2.6.1 or older: image addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead (see 2.6.2).

**Loading and unloading**
- **Several heads in one go**: *Load* and *Unload* above the heads open a list of all four heads, like on the printer's display. What works now is preselected, the rest is greyed with the reason. The next head already heats up while the current one is done. Progress per head, *Stop after this head*, and it goes on if you close the dialog. If something goes wrong at a head, the remaining ones are not touched. Not during a print. Service `filament`: `heads: [1, 3]` and `action: stop`.
- **"Unloading did not work" although it did**: the end of the filament stays at the sensor in the head until you pull it out. Now the printer's own result counts.
- **Loading was greyed** although the filament was only inserted, or unloaded and not pulled out yet.

**Spoolman**
- **Scan a spool label** (#43, idea and concept by bggsolar): *Scan spool* on each head and in the *Spoolman* tab opens the scanner of the Home Assistant app and puts the spool in the head. The card asks first if the head already has a spool, the spool is in another head, a print is running, the head is empty or its RFID tag reports another material. Cards have no official access to the scanner; choosing from the list always works.
- **Spool chosen during a print** (#43): the printer gets its material and colour after the print, if the spool is still assigned to that head. With SpoolLink nothing changes.

**Planning**
- **By end time** (print dialog, queue): *Done at approx.* – the start is the end minus the slicer time × this printer's speed factor plus the start sequence (bed leveling, flow calibration per head used), learned from your last prints. The time is approximate.

**Notifications**
- **In the browser** (Home Assistant 2026.12 or newer): browsers registered with the **HTML5** integration can be picked as targets, with camera image and buttons, also with the dashboard closed.
- **Why it paused**: e.g. *Print paused: Foreign object on the bed*, spaghetti, filament ran out. Also in the pause overlay of the camera image and in the event entity (`reason`, `reason_text`).
- **Figures in the camera image** (option): progress, layer, remaining time and end, active head, bed and next pause in a band at the bottom.
- **Progress more often at home** (option): every percent, at most once a minute, outside the daily budget – for phones connected to Home Assistant directly.
- **Printer symbol** in the Android status bar and the print's name in the title (thanks to dshokouhi, #41).
- **Progress notification that stayed after the print and counted up**: at the end it is now replaced by a plain one that disappears after a few seconds.

**Bed mesh**
- **With date and time**: every new measurement is noted (the last 20) with its spread, download as **CSV** (one row per point) or **JSON**. New attributes `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in the card** (#44) with the plugin *Remote Screen*.
- **Spoolman plugin**: the spool per head comes from the printer, as with SpoolLink, and the usage is not booked on a second spool as well.
- **Chamber heater**: the limits come from the printer's configuration (Panda Breath: 60 °C with Bespok3d, 80 °C with paxx12).
- Shown under *System → Firmware* and in the self test; the documentation has an overview of what works with which firmware. The touchscreen is confirmed on a printer; the Spoolman plugin and the chamber heater are built from the plugins' source code and not tested on one yet – feedback is welcome.

**Camera**
- **Back on WebRTC sooner** after a short drop (10 s, 30 s, 2 min instead of 10 minutes on MJPEG). *System → Camera picture* shows how the picture arrives.
- **No black bars on the phone** with a fixed camera height (`camera_height`).

**Fixed**
- **File search** works like a file explorer: every word must appear somewhere in the name or folder; case, accents and `_ - .` do not matter.
- **Timelapse and G-code download on Android** ("download failed").
- **Print dialog stuck at the end of the card** after *Print again* on the phone.
- **paxx12**: if `/firmware-config/` answers 502 after a boot, the known version stays and the check runs again later.
- Queries that run once after switching on are repeated if they fail; before, machine values or the chamber heater could be missing until the printer had been off again.

### Deutsch

Fehlerbehebungen für 2.7 – alles aus 2.7.1 und 2.7.0 steht darunter.

**Behoben in 2.7.2**
- **Pausengrund fehlte** (#51, danke dodgepong): Hat die KI-Erkennung den Druck wegen Spaghetti pausiert, stand in Home Assistant nur „pausiert“. Die Firmware nennt den Grund an einer Stelle, die wir nur bei Fehlern gelesen haben. Er steht jetzt in der Karte, in der Benachrichtigung und in den Druckermeldungen. „Filament leer“ und „Filament verheddert“ laufen über denselben Weg und sind mit abgedeckt.
- **Neue Druckermeldung**: „Filament um den Druckkopf gewickelt“, das erkennt die Kamera ebenfalls, in allen neun Sprachen.

**Neu und behoben in 2.7.1**
- **Fortschritts-Benachrichtigung hinkte nach** (Android): Die Updates bei 80 und 90 % wurden pünktlich gesendet, das Handy konnte sie im Ruhezustand aber zurückhalten. Sie gehen jetzt mit hoher Priorität raus, weiterhin lautlos, dazu eins bei 95 %.
- **Discord, Telegram und andere Dienste als Benachrichtigungsziel** (#47, danke Arighaii): Alles mit einer Notify-Entität lässt sich in den Einstellungen auswählen (Discord: ab Home Assistant 2026.12). Discord und Telegram bekommen auch das Bild. Knöpfe gibt es dort nicht. Nach dem Quelltext von Home Assistant gebaut und noch nicht mit echten Konten ausprobiert – Rückmeldungen sind willkommen.
- **Alle Texte in allen neun Sprachen**: Benachrichtigungen, Selbsttest, Kalender, Aufgabenlisten und Fehlermeldungen kommen jetzt auch auf Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch, Türkisch und vereinfachtem Chinesisch statt auf Englisch. Chinesisch ist neu bei Einstellungen, Entitäten, Aktionen, Druckermeldungen und Assist. Korrekturen von Muttersprachlern sind willkommen.
- **Weniger Datenbank-Einträge** (#49, danke dr-apple): Die Temperatur-Sensoren für Düsen, Bett, Kammer und CPU schreiben nicht mehr jedes Zittern. Ab 0,5 °C sofort, kleinere Änderungen höchstens alle 30 s. Die Karte bleibt genau und live. Wie man den Sensor *Druckerwerte* vom Recorder ausschließt, steht in der Fehlersuche.

**2.7.0**

Mehrere Köpfe auf einmal laden oder entladen, Spulenetiketten scannen, einen Druck nach der Endzeit planen, Benachrichtigungen im Browser und mit Pausengrund, Bettmessungen zum Herunterladen und Unterstützung für Bespok3d neben paxx12. Neue Optionen sind standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Sicherheits-Korrektur aus 2.6.2. Getestet mit Home Assistant 2026.2, 2026.10 und 2026.12.

🎉 **Danke für 2026!** An alle, die die Karte nutzen, testen, Fehler melden, Ideen schicken, übersetzen, mitbauen oder einen Kaffee ausgeben. Auf viele erfolgreiche Drucke 2027! Für 2.7 besonderer Dank an bggsolar (#43), svenvdmeer (#44) und dshokouhi (#41).

**Hinweise zum Update**
- **G-Code nur für Administratoren**: Die Aktion `send_gcode` braucht einen Administrator, und die Konsole der Karte ist für andere Benutzer ausgeblendet. Automationen laufen weiter.
- **TPU wird beim Entladen nicht mehr angeboten**: Weiches Filament (TPU, PVA, PEBA) kann der Drucker nicht automatisch entladen. Laden geht wie bisher.
- Beim Update von 2.6.1 oder älter: Aus einem Attribut kopierte Bildadressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen (siehe 2.6.2).

**Laden und Entladen**
- **Mehrere Köpfe auf einmal**: *Laden* und *Entladen* über den Köpfen öffnen eine Liste mit allen vier Köpfen, wie am Display des Druckers. Was gerade geht, ist vorausgewählt, der Rest ist grau mit dem Grund. Der nächste Kopf heizt schon vor, während der aktuelle dran ist. Fortschritt je Kopf, *Nach diesem Kopf aufhören*, und es läuft weiter, wenn du den Dialog schließt. Klappt es an einem Kopf nicht, werden die übrigen nicht mehr angefasst. Nicht während eines Drucks. Dienst `filament`: `heads: [1, 3]` und `action: stop`.
- **„Entladen hat nicht geklappt“, obwohl es geklappt hat**: Das Ende des Filaments bleibt am Sensor im Kopf, bis du es herausziehst. Jetzt zählt das Ergebnis, das der Drucker selbst meldet.
- **Laden war grau**, obwohl das Filament nur eingesteckt oder schon entladen und noch nicht herausgezogen war.

**Spoolman**
- **Spulenetikett scannen** (#43, Idee und Konzept von bggsolar): *Spule scannen* an jedem Kopf und im Reiter *Spoolman* öffnet den Scanner der Home-Assistant-App und ordnet die Spule dem Kopf zu. Die Karte fragt vorher nach, wenn der Kopf schon eine Spule hat, die Spule in einem anderen Kopf steckt, ein Druck läuft, der Kopf leer ist oder sein RFID-Tag ein anderes Material meldet. Karten haben keinen offiziellen Zugriff auf den Scanner; die Auswahl aus der Liste geht immer.
- **Spule während des Drucks gewählt** (#43): Der Drucker bekommt Material und Farbe nach dem Druck, wenn die Spule dann noch diesem Kopf zugeordnet ist. Mit SpoolLink ändert sich nichts.

**Planen**
- **Nach Endzeit** (Druckdialog, Warteschlange): *Fertig um ca.* – der Start ist das Ende minus Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers plus Startablauf (Bettnivellierung, Flusskalibrierung je benutztem Kopf), gelernt aus deinen letzten Drucken. Die Zeit ist ungefähr.

**Benachrichtigungen**
- **Im Browser** (ab Home Assistant 2026.12): Browser, die bei der **HTML5**-Integration angemeldet sind, lassen sich als Ziel wählen, mit Kamerabild und Knöpfen, auch bei geschlossenem Dashboard.
- **Warum pausiert**: z. B. *Druck pausiert: Fremdkörper auf dem Bett*, Spaghetti, Filament leer. Auch im Pausen-Overlay des Kamerabilds und in der Ereignis-Entität (`reason`, `reason_text`).
- **Infos im Kamerabild** (Option): Fortschritt, Schicht, Restzeit und Ende, aktiver Kopf, Bett und nächste Pause in einem Streifen unten.
- **Fortschritt im Heimnetz öfter** (Option): jedes Prozent, höchstens einmal pro Minute, außerhalb des Tageslimits – für Handys, die direkt mit Home Assistant verbunden sind.
- **Drucker-Symbol** in der Android-Statusleiste und der Name des Drucks im Titel (danke an dshokouhi, #41).
- **Fortschritts-Benachrichtigung, die nach dem Druck stehen blieb und hochzählte**: Am Ende wird sie jetzt durch eine einfache ersetzt, die nach wenigen Sekunden verschwindet.

**Bettnivellierung**
- **Mit Datum und Uhrzeit**: Jede neue Messung wird mit ihrer Spanne vermerkt (die letzten 20), Download als **CSV** (eine Zeile je Punkt) oder **JSON**. Neue Attribute `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in der Karte** (#44) mit dem Plugin *Remote Screen*.
- **Spoolman-Plugin**: Die Spule je Kopf kommt vom Drucker, wie bei SpoolLink, und der Verbrauch wird nicht zusätzlich auf eine zweite Spule gebucht.
- **Kammerheizung**: Die Grenzen kommen aus der Konfiguration des Druckers (Panda Breath: 60 °C mit Bespok3d, 80 °C mit paxx12).
- Wird unter *System → Firmware* und im Selbsttest angezeigt; in der Dokumentation steht eine Übersicht, was mit welcher Firmware geht. Der Touchscreen ist an einem Drucker bestätigt; Spoolman-Plugin und Kammerheizung sind nach dem Quelltext der Plugins gebaut und noch nicht an einem getestet – Rückmeldungen sind willkommen.

**Kamera**
- **Schneller zurück auf WebRTC** nach einem kurzen Abriss (10 s, 30 s, 2 min statt 10 Minuten auf MJPEG). *System → Kamerabild* zeigt, wie das Bild ankommt.
- **Keine schwarzen Balken am Handy** bei fester Kamerahöhe (`camera_height`).

**Behoben**
- **Dateisuche** funktioniert wie im Explorer: Jedes Wort muss irgendwo im Namen oder Ordner vorkommen; Groß-/Kleinschreibung, Akzente und `_ - .` spielen keine Rolle.
- **Download von Zeitraffer und G-Code unter Android** („Fehler bei Download“).
- **Druckdialog hing am Ende der Karte** nach *Nochmal drucken* am Handy.
- **paxx12**: Antwortet `/firmware-config/` nach dem Start mit 502, bleibt die bekannte Version, und die Prüfung läuft später erneut.
- Abfragen, die einmal nach dem Einschalten laufen, werden bei einem Fehler wiederholt; vorher konnten Maschinenwerte oder Kammerheizung fehlen, bis der Drucker wieder aus war.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.1

Bugfix release for 2.7 – everything from 2.7.0 is below.

**New and fixed in 2.7.1**
- **Progress notification lagged behind** (Android): the updates at 80 and 90 % were sent on time, but the phone could hold them back while idle. They now go out with high priority, still silent, plus one more at 95 %.
- **Discord, Telegram and other services as notification targets** (#47, thanks Arighaii): everything with a notify entity can be picked in the settings (Discord: Home Assistant 2026.12 or newer). Discord and Telegram also get the picture. No buttons there. Built from Home Assistant's source code and not tried with real accounts yet – feedback is welcome.
- **All texts in all nine languages**: notifications, self test, calendar, to-do lists and error messages now also come in Spanish, French, Italian, Dutch, Portuguese, Turkish and Simplified Chinese instead of English. Chinese is new for settings, entities, actions, printer messages and Assist. Corrections from native speakers are welcome.
- **Fewer database entries** (#49, thanks dr-apple): the nozzle, bed, chamber and CPU temperature sensors no longer write every wobble. From 0.5 °C on at once, smaller changes at most every 30 s. The card stays exact and live. How to exclude the *Printer values* sensor from the recorder is in the troubleshooting guide.

**2.7.0**

Load or unload several heads in one go, scan spool labels, plan a print by its end time, notifications in the browser and with the reason for a pause, bed mesh measurements to download, and support for Bespok3d next to paxx12. New options are off by default and nothing polls the printer more often. Includes the security fix of 2.6.2. Tested with Home Assistant 2026.2, 2026.10 and 2026.12.

🎉 **Thank you for 2026!** To everyone who uses the card, tests, reports bugs, sends ideas, translates, contributes or buys a coffee. Here's to many successful prints in 2027! For 2.7 special thanks to bggsolar (#43), svenvdmeer (#44) and dshokouhi (#41).

**Note when updating**
- **G-code only for administrators**: the action `send_gcode` needs an administrator, and the console in the card is hidden for other users. Automations keep working.
- **TPU is no longer offered for unloading**: the printer cannot unload soft filament (TPU, PVA, PEBA) automatically. Loading works as before.
- Coming from 2.6.1 or older: image addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead (see 2.6.2).

**Loading and unloading**
- **Several heads in one go**: *Load* and *Unload* above the heads open a list of all four heads, like on the printer's display. What works now is preselected, the rest is greyed with the reason. The next head already heats up while the current one is done. Progress per head, *Stop after this head*, and it goes on if you close the dialog. If something goes wrong at a head, the remaining ones are not touched. Not during a print. Service `filament`: `heads: [1, 3]` and `action: stop`.
- **"Unloading did not work" although it did**: the end of the filament stays at the sensor in the head until you pull it out. Now the printer's own result counts.
- **Loading was greyed** although the filament was only inserted, or unloaded and not pulled out yet.

**Spoolman**
- **Scan a spool label** (#43, idea and concept by bggsolar): *Scan spool* on each head and in the *Spoolman* tab opens the scanner of the Home Assistant app and puts the spool in the head. The card asks first if the head already has a spool, the spool is in another head, a print is running, the head is empty or its RFID tag reports another material. Cards have no official access to the scanner; choosing from the list always works.
- **Spool chosen during a print** (#43): the printer gets its material and colour after the print, if the spool is still assigned to that head. With SpoolLink nothing changes.

**Planning**
- **By end time** (print dialog, queue): *Done at approx.* – the start is the end minus the slicer time × this printer's speed factor plus the start sequence (bed leveling, flow calibration per head used), learned from your last prints. The time is approximate.

**Notifications**
- **In the browser** (Home Assistant 2026.12 or newer): browsers registered with the **HTML5** integration can be picked as targets, with camera image and buttons, also with the dashboard closed.
- **Why it paused**: e.g. *Print paused: Foreign object on the bed*, spaghetti, filament ran out. Also in the pause overlay of the camera image and in the event entity (`reason`, `reason_text`).
- **Figures in the camera image** (option): progress, layer, remaining time and end, active head, bed and next pause in a band at the bottom.
- **Progress more often at home** (option): every percent, at most once a minute, outside the daily budget – for phones connected to Home Assistant directly.
- **Printer symbol** in the Android status bar and the print's name in the title (thanks to dshokouhi, #41).
- **Progress notification that stayed after the print and counted up**: at the end it is now replaced by a plain one that disappears after a few seconds.

**Bed mesh**
- **With date and time**: every new measurement is noted (the last 20) with its spread, download as **CSV** (one row per point) or **JSON**. New attributes `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in the card** (#44) with the plugin *Remote Screen*.
- **Spoolman plugin**: the spool per head comes from the printer, as with SpoolLink, and the usage is not booked on a second spool as well.
- **Chamber heater**: the limits come from the printer's configuration (Panda Breath: 60 °C with Bespok3d, 80 °C with paxx12).
- Shown under *System → Firmware* and in the self test; the documentation has an overview of what works with which firmware. The touchscreen is confirmed on a printer; the Spoolman plugin and the chamber heater are built from the plugins' source code and not tested on one yet – feedback is welcome.

**Camera**
- **Back on WebRTC sooner** after a short drop (10 s, 30 s, 2 min instead of 10 minutes on MJPEG). *System → Camera picture* shows how the picture arrives.
- **No black bars on the phone** with a fixed camera height (`camera_height`).

**Fixed**
- **File search** works like a file explorer: every word must appear somewhere in the name or folder; case, accents and `_ - .` do not matter.
- **Timelapse and G-code download on Android** ("download failed").
- **Print dialog stuck at the end of the card** after *Print again* on the phone.
- **paxx12**: if `/firmware-config/` answers 502 after a boot, the known version stays and the check runs again later.
- Queries that run once after switching on are repeated if they fail; before, machine values or the chamber heater could be missing until the printer had been off again.

### Deutsch

Fehlerbehebungen für 2.7 – alles aus 2.7.0 steht darunter.

**Neu und behoben in 2.7.1**
- **Fortschritts-Benachrichtigung hinkte nach** (Android): Die Updates bei 80 und 90 % wurden pünktlich gesendet, das Handy konnte sie im Ruhezustand aber zurückhalten. Sie gehen jetzt mit hoher Priorität raus, weiterhin lautlos, dazu eins bei 95 %.
- **Discord, Telegram und andere Dienste als Benachrichtigungsziel** (#47, danke Arighaii): Alles mit einer Notify-Entität lässt sich in den Einstellungen auswählen (Discord: ab Home Assistant 2026.12). Discord und Telegram bekommen auch das Bild. Knöpfe gibt es dort nicht. Nach dem Quelltext von Home Assistant gebaut und noch nicht mit echten Konten ausprobiert – Rückmeldungen sind willkommen.
- **Alle Texte in allen neun Sprachen**: Benachrichtigungen, Selbsttest, Kalender, Aufgabenlisten und Fehlermeldungen kommen jetzt auch auf Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch, Türkisch und vereinfachtem Chinesisch statt auf Englisch. Chinesisch ist neu bei Einstellungen, Entitäten, Aktionen, Druckermeldungen und Assist. Korrekturen von Muttersprachlern sind willkommen.
- **Weniger Datenbank-Einträge** (#49, danke dr-apple): Die Temperatur-Sensoren für Düsen, Bett, Kammer und CPU schreiben nicht mehr jedes Zittern. Ab 0,5 °C sofort, kleinere Änderungen höchstens alle 30 s. Die Karte bleibt genau und live. Wie man den Sensor *Druckerwerte* vom Recorder ausschließt, steht in der Fehlersuche.

**2.7.0**

Mehrere Köpfe auf einmal laden oder entladen, Spulenetiketten scannen, einen Druck nach der Endzeit planen, Benachrichtigungen im Browser und mit Pausengrund, Bettmessungen zum Herunterladen und Unterstützung für Bespok3d neben paxx12. Neue Optionen sind standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Sicherheits-Korrektur aus 2.6.2. Getestet mit Home Assistant 2026.2, 2026.10 und 2026.12.

🎉 **Danke für 2026!** An alle, die die Karte nutzen, testen, Fehler melden, Ideen schicken, übersetzen, mitbauen oder einen Kaffee ausgeben. Auf viele erfolgreiche Drucke 2027! Für 2.7 besonderer Dank an bggsolar (#43), svenvdmeer (#44) und dshokouhi (#41).

**Hinweise zum Update**
- **G-Code nur für Administratoren**: Die Aktion `send_gcode` braucht einen Administrator, und die Konsole der Karte ist für andere Benutzer ausgeblendet. Automationen laufen weiter.
- **TPU wird beim Entladen nicht mehr angeboten**: Weiches Filament (TPU, PVA, PEBA) kann der Drucker nicht automatisch entladen. Laden geht wie bisher.
- Beim Update von 2.6.1 oder älter: Aus einem Attribut kopierte Bildadressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen (siehe 2.6.2).

**Laden und Entladen**
- **Mehrere Köpfe auf einmal**: *Laden* und *Entladen* über den Köpfen öffnen eine Liste mit allen vier Köpfen, wie am Display des Druckers. Was gerade geht, ist vorausgewählt, der Rest ist grau mit dem Grund. Der nächste Kopf heizt schon vor, während der aktuelle dran ist. Fortschritt je Kopf, *Nach diesem Kopf aufhören*, und es läuft weiter, wenn du den Dialog schließt. Klappt es an einem Kopf nicht, werden die übrigen nicht mehr angefasst. Nicht während eines Drucks. Dienst `filament`: `heads: [1, 3]` und `action: stop`.
- **„Entladen hat nicht geklappt“, obwohl es geklappt hat**: Das Ende des Filaments bleibt am Sensor im Kopf, bis du es herausziehst. Jetzt zählt das Ergebnis, das der Drucker selbst meldet.
- **Laden war grau**, obwohl das Filament nur eingesteckt oder schon entladen und noch nicht herausgezogen war.

**Spoolman**
- **Spulenetikett scannen** (#43, Idee und Konzept von bggsolar): *Spule scannen* an jedem Kopf und im Reiter *Spoolman* öffnet den Scanner der Home-Assistant-App und ordnet die Spule dem Kopf zu. Die Karte fragt vorher nach, wenn der Kopf schon eine Spule hat, die Spule in einem anderen Kopf steckt, ein Druck läuft, der Kopf leer ist oder sein RFID-Tag ein anderes Material meldet. Karten haben keinen offiziellen Zugriff auf den Scanner; die Auswahl aus der Liste geht immer.
- **Spule während des Drucks gewählt** (#43): Der Drucker bekommt Material und Farbe nach dem Druck, wenn die Spule dann noch diesem Kopf zugeordnet ist. Mit SpoolLink ändert sich nichts.

**Planen**
- **Nach Endzeit** (Druckdialog, Warteschlange): *Fertig um ca.* – der Start ist das Ende minus Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers plus Startablauf (Bettnivellierung, Flusskalibrierung je benutztem Kopf), gelernt aus deinen letzten Drucken. Die Zeit ist ungefähr.

**Benachrichtigungen**
- **Im Browser** (ab Home Assistant 2026.12): Browser, die bei der **HTML5**-Integration angemeldet sind, lassen sich als Ziel wählen, mit Kamerabild und Knöpfen, auch bei geschlossenem Dashboard.
- **Warum pausiert**: z. B. *Druck pausiert: Fremdkörper auf dem Bett*, Spaghetti, Filament leer. Auch im Pausen-Overlay des Kamerabilds und in der Ereignis-Entität (`reason`, `reason_text`).
- **Infos im Kamerabild** (Option): Fortschritt, Schicht, Restzeit und Ende, aktiver Kopf, Bett und nächste Pause in einem Streifen unten.
- **Fortschritt im Heimnetz öfter** (Option): jedes Prozent, höchstens einmal pro Minute, außerhalb des Tageslimits – für Handys, die direkt mit Home Assistant verbunden sind.
- **Drucker-Symbol** in der Android-Statusleiste und der Name des Drucks im Titel (danke an dshokouhi, #41).
- **Fortschritts-Benachrichtigung, die nach dem Druck stehen blieb und hochzählte**: Am Ende wird sie jetzt durch eine einfache ersetzt, die nach wenigen Sekunden verschwindet.

**Bettnivellierung**
- **Mit Datum und Uhrzeit**: Jede neue Messung wird mit ihrer Spanne vermerkt (die letzten 20), Download als **CSV** (eine Zeile je Punkt) oder **JSON**. Neue Attribute `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in der Karte** (#44) mit dem Plugin *Remote Screen*.
- **Spoolman-Plugin**: Die Spule je Kopf kommt vom Drucker, wie bei SpoolLink, und der Verbrauch wird nicht zusätzlich auf eine zweite Spule gebucht.
- **Kammerheizung**: Die Grenzen kommen aus der Konfiguration des Druckers (Panda Breath: 60 °C mit Bespok3d, 80 °C mit paxx12).
- Wird unter *System → Firmware* und im Selbsttest angezeigt; in der Dokumentation steht eine Übersicht, was mit welcher Firmware geht. Der Touchscreen ist an einem Drucker bestätigt; Spoolman-Plugin und Kammerheizung sind nach dem Quelltext der Plugins gebaut und noch nicht an einem getestet – Rückmeldungen sind willkommen.

**Kamera**
- **Schneller zurück auf WebRTC** nach einem kurzen Abriss (10 s, 30 s, 2 min statt 10 Minuten auf MJPEG). *System → Kamerabild* zeigt, wie das Bild ankommt.
- **Keine schwarzen Balken am Handy** bei fester Kamerahöhe (`camera_height`).

**Behoben**
- **Dateisuche** funktioniert wie im Explorer: Jedes Wort muss irgendwo im Namen oder Ordner vorkommen; Groß-/Kleinschreibung, Akzente und `_ - .` spielen keine Rolle.
- **Download von Zeitraffer und G-Code unter Android** („Fehler bei Download“).
- **Druckdialog hing am Ende der Karte** nach *Nochmal drucken* am Handy.
- **paxx12**: Antwortet `/firmware-config/` nach dem Start mit 502, bleibt die bekannte Version, und die Prüfung läuft später erneut.
- Abfragen, die einmal nach dem Einschalten laufen, werden bei einem Fehler wiederholt; vorher konnten Maschinenwerte oder Kammerheizung fehlen, bis der Drucker wieder aus war.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0

Load or unload several heads in one go, scan spool labels, plan a print by its end time, notifications in the browser and with the reason for a pause, bed mesh measurements to download, and support for Bespok3d next to paxx12. New options are off by default and nothing polls the printer more often. Includes the security fix of 2.6.2. Tested with Home Assistant 2026.2, 2026.10 and 2026.12.

🎉 **Thank you for 2026!** To everyone who uses the card, tests, reports bugs, sends ideas, translates, contributes or buys a coffee. Here's to many successful prints in 2027! For 2.7 special thanks to bggsolar (#43), svenvdmeer (#44) and dshokouhi (#41).

**Note when updating**
- **G-code only for administrators**: the action `send_gcode` needs an administrator, and the console in the card is hidden for other users. Automations keep working.
- **TPU is no longer offered for unloading**: the printer cannot unload soft filament (TPU, PVA, PEBA) automatically. Loading works as before.
- Coming from 2.6.1 or older: image addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead (see 2.6.2).

**Loading and unloading**
- **Several heads in one go**: *Load* and *Unload* above the heads open a list of all four heads, like on the printer's display. What works now is preselected, the rest is greyed with the reason. The next head already heats up while the current one is done. Progress per head, *Stop after this head*, and it goes on if you close the dialog. If something goes wrong at a head, the remaining ones are not touched. Not during a print. Service `filament`: `heads: [1, 3]` and `action: stop`.
- **"Unloading did not work" although it did**: the end of the filament stays at the sensor in the head until you pull it out. Now the printer's own result counts.
- **Loading was greyed** although the filament was only inserted, or unloaded and not pulled out yet.

**Spoolman**
- **Scan a spool label** (#43, idea and concept by bggsolar): *Scan spool* on each head and in the *Spoolman* tab opens the scanner of the Home Assistant app and puts the spool in the head. The card asks first if the head already has a spool, the spool is in another head, a print is running, the head is empty or its RFID tag reports another material. Cards have no official access to the scanner; choosing from the list always works.
- **Spool chosen during a print** (#43): the printer gets its material and colour after the print, if the spool is still assigned to that head. With SpoolLink nothing changes.

**Planning**
- **By end time** (print dialog, queue): *Done at approx.* – the start is the end minus the slicer time × this printer's speed factor plus the start sequence (bed leveling, flow calibration per head used), learned from your last prints. The time is approximate.

**Notifications**
- **In the browser** (Home Assistant 2026.12 or newer): browsers registered with the **HTML5** integration can be picked as targets, with camera image and buttons, also with the dashboard closed.
- **Why it paused**: e.g. *Print paused: Foreign object on the bed*, spaghetti, filament ran out. Also in the pause overlay of the camera image and in the event entity (`reason`, `reason_text`).
- **Figures in the camera image** (option): progress, layer, remaining time and end, active head, bed and next pause in a band at the bottom.
- **Progress more often at home** (option): every percent, at most once a minute, outside the daily budget – for phones connected to Home Assistant directly.
- **Printer symbol** in the Android status bar and the print's name in the title (thanks to dshokouhi, #41).
- **Progress notification that stayed after the print and counted up**: at the end it is now replaced by a plain one that disappears after a few seconds.

**Bed mesh**
- **With date and time**: every new measurement is noted (the last 20) with its spread, download as **CSV** (one row per point) or **JSON**. New attributes `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in the card** (#44) with the plugin *Remote Screen*.
- **Spoolman plugin**: the spool per head comes from the printer, as with SpoolLink, and the usage is not booked on a second spool as well.
- **Chamber heater**: the limits come from the printer's configuration (Panda Breath: 60 °C with Bespok3d, 80 °C with paxx12).
- Shown under *System → Firmware* and in the self test; the documentation has an overview of what works with which firmware. The touchscreen is confirmed on a printer; the Spoolman plugin and the chamber heater are built from the plugins' source code and not tested on one yet – feedback is welcome.

**Camera**
- **Back on WebRTC sooner** after a short drop (10 s, 30 s, 2 min instead of 10 minutes on MJPEG). *System → Camera picture* shows how the picture arrives.
- **No black bars on the phone** with a fixed camera height (`camera_height`).

**Fixed**
- **File search** works like a file explorer: every word must appear somewhere in the name or folder; case, accents and `_ - .` do not matter.
- **Timelapse and G-code download on Android** ("download failed").
- **Print dialog stuck at the end of the card** after *Print again* on the phone.
- **paxx12**: if `/firmware-config/` answers 502 after a boot, the known version stays and the check runs again later.
- Queries that run once after switching on are repeated if they fail; before, machine values or the chamber heater could be missing until the printer had been off again.

### Deutsch

Mehrere Köpfe auf einmal laden oder entladen, Spulenetiketten scannen, einen Druck nach der Endzeit planen, Benachrichtigungen im Browser und mit Pausengrund, Bettmessungen zum Herunterladen und Unterstützung für Bespok3d neben paxx12. Neue Optionen sind standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Sicherheits-Korrektur aus 2.6.2. Getestet mit Home Assistant 2026.2, 2026.10 und 2026.12.

🎉 **Danke für 2026!** An alle, die die Karte nutzen, testen, Fehler melden, Ideen schicken, übersetzen, mitbauen oder einen Kaffee ausgeben. Auf viele erfolgreiche Drucke 2027! Für 2.7 besonderer Dank an bggsolar (#43), svenvdmeer (#44) und dshokouhi (#41).

**Hinweise zum Update**
- **G-Code nur für Administratoren**: Die Aktion `send_gcode` braucht einen Administrator, und die Konsole der Karte ist für andere Benutzer ausgeblendet. Automationen laufen weiter.
- **TPU wird beim Entladen nicht mehr angeboten**: Weiches Filament (TPU, PVA, PEBA) kann der Drucker nicht automatisch entladen. Laden geht wie bisher.
- Beim Update von 2.6.1 oder älter: Aus einem Attribut kopierte Bildadressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen (siehe 2.6.2).

**Laden und Entladen**
- **Mehrere Köpfe auf einmal**: *Laden* und *Entladen* über den Köpfen öffnen eine Liste mit allen vier Köpfen, wie am Display des Druckers. Was gerade geht, ist vorausgewählt, der Rest ist grau mit dem Grund. Der nächste Kopf heizt schon vor, während der aktuelle dran ist. Fortschritt je Kopf, *Nach diesem Kopf aufhören*, und es läuft weiter, wenn du den Dialog schließt. Klappt es an einem Kopf nicht, werden die übrigen nicht mehr angefasst. Nicht während eines Drucks. Dienst `filament`: `heads: [1, 3]` und `action: stop`.
- **„Entladen hat nicht geklappt“, obwohl es geklappt hat**: Das Ende des Filaments bleibt am Sensor im Kopf, bis du es herausziehst. Jetzt zählt das Ergebnis, das der Drucker selbst meldet.
- **Laden war grau**, obwohl das Filament nur eingesteckt oder schon entladen und noch nicht herausgezogen war.

**Spoolman**
- **Spulenetikett scannen** (#43, Idee und Konzept von bggsolar): *Spule scannen* an jedem Kopf und im Reiter *Spoolman* öffnet den Scanner der Home-Assistant-App und ordnet die Spule dem Kopf zu. Die Karte fragt vorher nach, wenn der Kopf schon eine Spule hat, die Spule in einem anderen Kopf steckt, ein Druck läuft, der Kopf leer ist oder sein RFID-Tag ein anderes Material meldet. Karten haben keinen offiziellen Zugriff auf den Scanner; die Auswahl aus der Liste geht immer.
- **Spule während des Drucks gewählt** (#43): Der Drucker bekommt Material und Farbe nach dem Druck, wenn die Spule dann noch diesem Kopf zugeordnet ist. Mit SpoolLink ändert sich nichts.

**Planen**
- **Nach Endzeit** (Druckdialog, Warteschlange): *Fertig um ca.* – der Start ist das Ende minus Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers plus Startablauf (Bettnivellierung, Flusskalibrierung je benutztem Kopf), gelernt aus deinen letzten Drucken. Die Zeit ist ungefähr.

**Benachrichtigungen**
- **Im Browser** (ab Home Assistant 2026.12): Browser, die bei der **HTML5**-Integration angemeldet sind, lassen sich als Ziel wählen, mit Kamerabild und Knöpfen, auch bei geschlossenem Dashboard.
- **Warum pausiert**: z. B. *Druck pausiert: Fremdkörper auf dem Bett*, Spaghetti, Filament leer. Auch im Pausen-Overlay des Kamerabilds und in der Ereignis-Entität (`reason`, `reason_text`).
- **Infos im Kamerabild** (Option): Fortschritt, Schicht, Restzeit und Ende, aktiver Kopf, Bett und nächste Pause in einem Streifen unten.
- **Fortschritt im Heimnetz öfter** (Option): jedes Prozent, höchstens einmal pro Minute, außerhalb des Tageslimits – für Handys, die direkt mit Home Assistant verbunden sind.
- **Drucker-Symbol** in der Android-Statusleiste und der Name des Drucks im Titel (danke an dshokouhi, #41).
- **Fortschritts-Benachrichtigung, die nach dem Druck stehen blieb und hochzählte**: Am Ende wird sie jetzt durch eine einfache ersetzt, die nach wenigen Sekunden verschwindet.

**Bettnivellierung**
- **Mit Datum und Uhrzeit**: Jede neue Messung wird mit ihrer Spanne vermerkt (die letzten 20), Download als **CSV** (eine Zeile je Punkt) oder **JSON**. Neue Attribute `measured_at`, `history`.

**Bespok3d**
- **Touchscreen in der Karte** (#44) mit dem Plugin *Remote Screen*.
- **Spoolman-Plugin**: Die Spule je Kopf kommt vom Drucker, wie bei SpoolLink, und der Verbrauch wird nicht zusätzlich auf eine zweite Spule gebucht.
- **Kammerheizung**: Die Grenzen kommen aus der Konfiguration des Druckers (Panda Breath: 60 °C mit Bespok3d, 80 °C mit paxx12).
- Wird unter *System → Firmware* und im Selbsttest angezeigt; in der Dokumentation steht eine Übersicht, was mit welcher Firmware geht. Der Touchscreen ist an einem Drucker bestätigt; Spoolman-Plugin und Kammerheizung sind nach dem Quelltext der Plugins gebaut und noch nicht an einem getestet – Rückmeldungen sind willkommen.

**Kamera**
- **Schneller zurück auf WebRTC** nach einem kurzen Abriss (10 s, 30 s, 2 min statt 10 Minuten auf MJPEG). *System → Kamerabild* zeigt, wie das Bild ankommt.
- **Keine schwarzen Balken am Handy** bei fester Kamerahöhe (`camera_height`).

**Behoben**
- **Dateisuche** funktioniert wie im Explorer: Jedes Wort muss irgendwo im Namen oder Ordner vorkommen; Groß-/Kleinschreibung, Akzente und `_ - .` spielen keine Rolle.
- **Download von Zeitraffer und G-Code unter Android** („Fehler bei Download“).
- **Druckdialog hing am Ende der Karte** nach *Nochmal drucken* am Handy.
- **paxx12**: Antwortet `/firmware-config/` nach dem Start mit 502, bleibt die bekannte Version, und die Prüfung läuft später erneut.
- Abfragen, die einmal nach dem Einschalten laufen, werden bei einem Fehler wiederholt; vorher konnten Maschinenwerte oder Kammerheizung fehlen, bis der Drucker wieder aus war.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b6

Beta. Fixes for loading and unloading (2.7.0b5).

- **"Unloading did not work, the filament is still in the head" although it did**: the printer only pulls the filament out of the nozzle, its end stays at the sensor in the head until you pull it out. The integration took that for an error and did not unload the remaining heads. Now the printer's own result counts. The single button in the head dialog had the same wrong message.
- **Loading was greyed ("There is already filament in the head")** although the filament was only inserted, or unloaded and not pulled out yet. It works now.
- A head that is already unloaded says so and is not unloaded a second time.

### Deutsch

Beta. Korrekturen für das Laden und Entladen (2.7.0b5).

- **„Entladen hat nicht geklappt, Filament steckt noch im Kopf“, obwohl es geklappt hat**: Der Drucker zieht das Filament nur aus der Düse, das Ende bleibt am Sensor im Kopf, bis du es herausziehst. Die Integration hielt das für einen Fehler und entlud die übrigen Köpfe nicht mehr. Jetzt zählt das Ergebnis, das der Drucker selbst meldet. Die Einzeltaste im Kopf-Dialog hatte dieselbe falsche Meldung.
- **Laden war grau („Im Kopf ist schon Filament“)**, obwohl das Filament nur eingesteckt oder schon entladen und noch nicht herausgezogen war. Das geht jetzt.
- Ein schon entladener Kopf wird als solcher angezeigt und nicht noch einmal entladen.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b5

Beta. Load or unload several heads in one go, and better support for Bespok3d next to paxx12. Nothing polls the printer more often.

**Loading and unloading**
- **Several heads in one go**: *Load* and *Unload* above the heads open a list of all four heads, like on the printer's display. What works now is preselected, the rest is greyed with the reason. The next head already heats up while the current one is done. Progress per head, *Stop after this head*, and it goes on if you close the dialog. If something goes wrong at a head, the remaining ones are not touched. Not during a print.
- **TPU is no longer offered for unloading**: the printer cannot unload soft filament (TPU, PVA, PEBA) automatically, but the card's button in the head dialog let you try. Loading works as before.
- Service `filament`: `heads: [1, 3]` for several heads and `action: stop`.

**Bespok3d**
- **Its Spoolman plugin is recognised**: the spool per head comes from the printer, as with SpoolLink. Before, the integration made its own guess, and if that differed, the usage was booked on a second spool as well.
- **Panda Breath**: the limits come from the printer's configuration (60 °C with Bespok3d, 80 °C with paxx12). Before, the card offered up to 80 °C everywhere.
- Shown under *System → Firmware* and in the self test. The documentation has an overview of what works with which firmware.
- Built from the plugins' source code, not tested on a printer with Bespok3d yet. Nothing changes with paxx12.

Please check: unloading and loading two or more heads, one of them with TPU; with Bespok3d the spool per head, its booking and the chamber heater.

### Deutsch

Beta. Mehrere Köpfe auf einmal laden oder entladen und bessere Unterstützung für Bespok3d neben paxx12. Nichts fragt den Drucker öfter ab.

**Laden und Entladen**
- **Mehrere Köpfe auf einmal**: *Laden* und *Entladen* über den Köpfen öffnen eine Liste mit allen vier Köpfen, wie am Display des Druckers. Was gerade geht, ist vorausgewählt, der Rest ist grau mit dem Grund. Der nächste Kopf heizt schon vor, während der aktuelle dran ist. Fortschritt je Kopf, *Nach diesem Kopf aufhören*, und es läuft weiter, wenn du den Dialog schließt. Klappt es an einem Kopf nicht, werden die übrigen nicht mehr angefasst. Nicht während eines Drucks.
- **TPU wird beim Entladen nicht mehr angeboten**: Weiches Filament (TPU, PVA, PEBA) kann der Drucker nicht automatisch entladen, der Knopf im Kopf-Dialog der Karte ließ es trotzdem zu. Laden geht wie bisher.
- Dienst `filament`: `heads: [1, 3]` für mehrere Köpfe und `action: stop`.

**Bespok3d**
- **Sein Spoolman-Plugin wird erkannt**: Die Spule je Kopf kommt vom Drucker, wie bei SpoolLink. Vorher riet die Integration selbst, und wenn das abwich, wurde der Verbrauch zusätzlich auf eine zweite Spule gebucht.
- **Panda Breath**: Die Grenzen kommen aus der Konfiguration des Druckers (60 °C mit Bespok3d, 80 °C mit paxx12). Vorher bot die Karte überall bis 80 °C an.
- Wird unter *System → Firmware* und im Selbsttest angezeigt. In der Dokumentation steht eine Übersicht, was mit welcher Firmware geht.
- Nach dem Quelltext der Plugins gebaut, noch nicht an einem Drucker mit Bespok3d getestet. Mit paxx12 ändert sich nichts.

Bitte prüfen: zwei oder mehr Köpfe entladen und laden, einer davon mit TPU; mit Bespok3d die Spule je Kopf, die Buchung und die Kammerheizung.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b4

Beta. Scan spool labels with the Home Assistant app, the touchscreen with Bespok3d, and another fix for the progress notification that stayed after the print. Nothing polls the printer more often.

**Spoolman**
- **Scan a spool label** (#43, idea and concept by bggsolar): *Scan spool* on each head and in the *Spoolman* tab opens the scanner of the Home Assistant app and puts the spool in the head. The card asks first if the head already has a spool, the spool is in another head, a print is running, the head is empty or its RFID tag reports another material. Cards have no official access to the scanner; choosing from the list always works.
- **Spool chosen during a print** (#43): the printer gets its material and colour after the print, if the spool is still assigned to that head. Before, the display kept the old filament. With SpoolLink nothing changes.

**Touchscreen**
- **Works with Bespok3d too** (#44): the plugin *Remote Screen* on the stock firmware is found now. Before, only paxx12's Extended Firmware was.

**Notifications**
- **Progress notification stayed after the print and counted up**: its own group (b3) was not enough. At the end it is now replaced by a plain one without countdown that disappears after a few seconds.

**Camera**
- **Back on WebRTC sooner**: if the connection drops for a moment, the card tries again after 10 s, 30 s and 2 min. Before, it stayed on the less smooth MJPEG for 10 minutes.
- *System → Camera picture* shows how the picture arrives on this device and how often WebRTC dropped.
- **No black bars on the phone** with a fixed camera height (`camera_height`): there it is at most as high as the picture.

Please check: the progress notification disappears after the print; scanning a label on Android and iPhone; the touchscreen with Bespok3d.

### Deutsch

Beta. Spulenetiketten mit der Home-Assistant-App scannen, der Touchscreen mit Bespok3d und eine weitere Korrektur für die Fortschritts-Benachrichtigung, die nach dem Druck stehen blieb. Nichts fragt den Drucker öfter ab.

**Spoolman**
- **Spulenetikett scannen** (#43, Idee und Konzept von bggsolar): *Spule scannen* an jedem Kopf und im Reiter *Spoolman* öffnet den Scanner der Home-Assistant-App und ordnet die Spule dem Kopf zu. Die Karte fragt vorher nach, wenn der Kopf schon eine Spule hat, die Spule in einem anderen Kopf steckt, ein Druck läuft, der Kopf leer ist oder sein RFID-Tag ein anderes Material meldet. Karten haben keinen offiziellen Zugriff auf den Scanner; die Auswahl aus der Liste geht immer.
- **Spule während des Drucks gewählt** (#43): Der Drucker bekommt Material und Farbe nach dem Druck, wenn die Spule dann noch diesem Kopf zugeordnet ist. Vorher zeigte das Display weiter das alte Filament. Mit SpoolLink ändert sich nichts.

**Touchscreen**
- **Auch mit Bespok3d** (#44): Das Plugin *Remote Screen* auf der Original-Firmware wird jetzt gefunden. Vorher ging es nur mit paxx12s Extended Firmware.

**Benachrichtigungen**
- **Fortschritts-Benachrichtigung blieb nach dem Druck stehen und zählte hoch**: Die eigene Gruppe (b3) reichte nicht. Am Ende wird sie jetzt durch eine einfache ohne Countdown ersetzt, die nach wenigen Sekunden verschwindet.

**Kamera**
- **Schneller zurück auf WebRTC**: Reißt die Verbindung kurz ab, versucht es die Karte nach 10 s, 30 s und 2 min erneut. Vorher blieb sie 10 Minuten beim weniger flüssigen MJPEG.
- *System → Kamerabild* zeigt, wie das Bild auf diesem Gerät ankommt und wie oft WebRTC abgerissen ist.
- **Keine schwarzen Balken am Handy** bei fester Kamerahöhe (`camera_height`): Dort ist sie höchstens so hoch wie das Bild.

Bitte prüfen: Die Fortschritts-Benachrichtigung verschwindet nach dem Druck; Etikett scannen unter Android und auf dem iPhone; der Touchscreen mit Bespok3d.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b3

Beta. Stored images need a login now (also in 2.6.2), the progress notification really goes away after the print, and fixes from a full review of the integration. Nothing polls the printer more often.

**Stored images needed no login** (same fix as 2.6.2)
- Result photos (camera images), file thumbnails and timelapse previews could be opened by anyone who had the full address, also over Home Assistant Cloud. The address contains a long random ID and cannot be guessed or listed. Now every image needs a login, a signed link (notifications, valid for 24 hours) or the access token in the address from the sensor attributes, which changes daily and with a restart of Home Assistant.
- Addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead.

**Notifications**
- **Progress notification stayed after the print**: high priority (b2) was not enough – on Android 16 the app could not remove it while it was in the app's automatic group. It has its own group now.
- **Pause reason that comes late**: if the printer sends the reason up to 90 seconds after the pause, the notification on the phone is updated without a second sound. In b2 it stayed without a reason.
- **Images of events** are kept separately from those of the progress notification. Before, progress updates pushed them out after a few minutes, so a phone or browser that loaded the picture later got none.
- The end time in the progress notification uses Home Assistant's time zone.

**Printer**
- Queries that run once after switching on (firmware, components, object list …) are repeated if they fail. Before, one hiccup at that moment left out machine values, the chamber heater and the pause reason until the printer had been off again.
- **G-code only for administrators**: the action `send_gcode` needs an administrator, and the console in the card is hidden for other users. Automations keep working.

Please check: images in the card, the history and the notifications; the progress notification disappears after the print; a pause by the bed check – if it happens.

### Deutsch

Beta. Gespeicherte Bilder brauchen jetzt eine Anmeldung (auch in 2.6.2), die Fortschritts-Benachrichtigung verschwindet nach dem Druck wirklich, dazu Korrekturen aus einer Durchsicht der gesamten Integration. Nichts fragt den Drucker öfter ab.

**Gespeicherte Bilder brauchten keine Anmeldung** (dieselbe Korrektur wie 2.6.2)
- Ergebnisfotos (Kamerabilder), Vorschaubilder der Dateien und Zeitraffer-Vorschauen konnte jeder öffnen, der die vollständige Adresse hatte, auch über Home Assistant Cloud. Die Adresse enthält eine lange zufällige Kennung und lässt sich weder erraten noch auflisten. Jetzt braucht jedes Bild eine Anmeldung, einen signierten Link (Benachrichtigungen, 24 Stunden gültig) oder den Zugriffsschlüssel in der Adresse aus den Sensor-Attributen, der täglich und mit jedem Neustart von Home Assistant wechselt.
- Aus einem Attribut kopierte Adressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen.

**Benachrichtigungen**
- **Fortschritts-Benachrichtigung blieb nach dem Druck stehen**: Die hohe Priorität (b2) reichte nicht – unter Android 16 konnte die App sie nicht entfernen, solange sie in der automatischen Gruppe der App lag. Sie hat jetzt eine eigene Gruppe.
- **Später Pausengrund**: Schickt der Drucker den Grund bis zu 90 Sekunden nach der Pause, wird die Benachrichtigung auf dem Handy ohne zweiten Ton ergänzt. In b2 blieb sie ohne Grund.
- **Bilder der Ereignisse** werden getrennt von denen der Fortschritts-Benachrichtigung aufbewahrt. Vorher verdrängten die Fortschritts-Updates sie nach wenigen Minuten, und ein Handy oder Browser, der das Bild später lud, bekam keins.
- Die Endzeit in der Fortschritts-Benachrichtigung nutzt die Zeitzone von Home Assistant.

**Drucker**
- Abfragen, die einmal nach dem Einschalten laufen (Firmware, Komponenten, Objektliste …), werden wiederholt, wenn sie fehlschlagen. Vorher fehlten nach einem einzigen Aussetzer in diesem Moment Maschinenwerte, Bauraumheizung und Pausengrund, bis der Drucker wieder aus war.
- **G-Code nur für Administratoren**: Die Aktion `send_gcode` braucht einen Administrator, und die Konsole der Karte ist für andere Benutzer ausgeblendet. Automationen laufen weiter.

Bitte prüfen: Bilder in Karte, Verlauf und Benachrichtigungen; die Fortschritts-Benachrichtigung verschwindet nach dem Druck; eine Pause durch die Bettprüfung – falls sie vorkommt.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b2

Beta. Notifications: browsers as a target, why a print paused, a progress notification that no longer stays after the print, and a printer symbol with the name in the title. New options are off by default, nothing polls the printer more often.

**Browser notifications** (Home Assistant 2026.12 or newer)
- Browsers registered with Home Assistant's **HTML5** integration (Web Push, needs HTTPS) can be picked as notification targets (`notify.<browser>`) and get the same event notifications as the phone – also with the dashboard closed, as long as the browser runs.
- The camera image is taken when the notification goes out and sent as a signed link: as the small picture next to the text and, where the browser shows one, as the large image (with the figures if *Figures in the camera image* is on); *print finished* carries the result photo.
- Buttons (pause, resume, cancel, light, …) work as in the app; notifications with buttons stay until answered. No progress notification in browsers.

**Why it paused**
- If the firmware pauses on its own, the notification says why in the title – e.g. *Print paused: Foreign object on the bed* ("detected dirty bed" after the bed check at the start), spaghetti, residue, filament ran out or tangled; unknown messages as the printer writes them. Only a message that is new with the pause counts, so a pause by hand after an earlier one shows no old reason.
- The card shows the reason in the pause overlay of the camera image, the progress notification says *Paused – …*, the event entity has `reason` and `reason_text`.

**Progress notification stayed after the print**
- The message that removes it went out with normal priority and Android held it back (still there a day later). It now goes out with high priority like the event pushes, and every update sets a timeout: the notification removes itself 2 hours after the expected end (12 hours while paused) should the removal still not arrive.

**Symbol and title** (thanks to dshokouhi, #41)
- All notifications show a printer symbol in the Android status bar instead of the Home Assistant logo.
- With an image Android shows only two lines of text: for *finished*, *cancelled* and *error* the print's name is now in the title (shortened to 40 characters) and the text keeps the figures. With one printer the title no longer starts with "Snapmaker U1:". The event entity keeps the full message.

**Also**
- Development tools updated (eslint 10.17, jsdom 31.3).

Please check: a pause (by hand and – if it happens – by the bed check); a finished print (symbol, title, the progress notification disappears); with HTML5 set up: a browser as target, picture and buttons.

### Deutsch

Beta. Benachrichtigungen: Browser als Ziel, warum ein Druck pausiert, eine Fortschritts-Benachrichtigung, die nach dem Druck nicht mehr stehen bleibt, und ein Drucker-Symbol mit dem Namen im Titel. Neue Optionen sind standardmäßig aus, nichts fragt den Drucker öfter ab.

**Browser-Benachrichtigungen** (ab Home Assistant 2026.12)
- Browser, die bei der **HTML5**-Integration von Home Assistant angemeldet sind (Web-Push, braucht HTTPS), lassen sich als Benachrichtigungsziel wählen (`notify.<browser>`) und bekommen dieselben Ereignis-Benachrichtigungen wie das Handy – auch bei geschlossenem Dashboard, solange der Browser läuft.
- Das Kamerabild wird beim Senden aufgenommen und als signierter Link geschickt: als kleines Bild neben dem Text und, wo der Browser eins zeigt, als großes Bild (mit den Infos, wenn *Infos im Kamerabild* an ist); *Druck fertig* trägt das Ergebnisfoto.
- Knöpfe (Pausieren, Fortsetzen, Abbrechen, Licht, …) funktionieren wie in der App; Benachrichtigungen mit Knöpfen bleiben stehen, bis sie beantwortet sind. Keine Fortschritts-Benachrichtigung im Browser.

**Warum pausiert**
- Pausiert die Firmware selbst, steht der Grund im Titel – z. B. *Druck pausiert: Fremdkörper auf dem Bett* („detected dirty bed“ nach der Bettprüfung am Start), Spaghetti, Rückstände, Filament leer oder verheddert; unbekannte Meldungen so, wie der Drucker sie schreibt. Es zählt nur eine Meldung, die mit der Pause neu kommt – eine Pause per Hand nach einer früheren zeigt keinen alten Grund.
- Die Karte zeigt den Grund im Pausen-Overlay des Kamerabilds, die Fortschritts-Benachrichtigung *Pausiert – …*, die Ereignis-Entität hat `reason` und `reason_text`.

**Fortschritts-Benachrichtigung blieb nach dem Druck stehen**
- Die Nachricht zum Entfernen ging mit normaler Priorität raus, und Android hielt sie zurück (am nächsten Tag noch da). Jetzt geht sie wie die Ereignis-Pushes mit hoher Priorität raus, und jedes Update setzt einen Timeout: Die Benachrichtigung verschwindet von selbst 2 Stunden nach dem erwarteten Ende (12 Stunden bei Pause), falls das Entfernen trotzdem nicht ankommt.

**Symbol und Titel** (danke an dshokouhi, #41)
- Alle Benachrichtigungen zeigen in der Android-Statusleiste ein Drucker-Symbol statt des Home-Assistant-Logos.
- Mit Bild zeigt Android nur zwei Zeilen Text: Bei *fertig*, *abgebrochen* und *Fehler* steht der Name des Drucks jetzt im Titel (gekürzt auf 40 Zeichen), im Text bleiben die Zahlen. Bei einem Drucker beginnt der Titel nicht mehr mit „Snapmaker U1:“. Die Ereignis-Entität behält die vollständige Meldung.

**Außerdem**
- Entwicklungswerkzeuge aktualisiert (eslint 10.17, jsdom 31.3).

Bitte testen: eine Pause (per Hand und – falls es vorkommt – durch die Bettprüfung); ein fertiger Druck (Symbol, Titel, die Fortschritts-Benachrichtigung verschwindet); mit eingerichtetem HTML5: ein Browser als Ziel, Bild und Knöpfe.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.7.0b1

Beta. Three fixes – file search, timelapse download on the phone, a print dialog that stayed on the card – and five new things: bed mesh measurements with date and time to download, planning by end time, more frequent progress at home, figures in the camera image of notifications and a paxx12 check that no longer gives up after one 502. Every new option is off by default and nothing polls the printer more often.

**Fixed**
- **File search** found nothing: the tiles were hidden by an attribute that the button style overrode. Now it works like a file explorer: every word must appear somewhere in the name or the folder (`klein halter` finds `halter/Klein.gcode`), case, accents and `_ - .` do not matter, older matches appear as tiles below, with the number of matches and an × to clear; the cursor stays in the field while typing.
- **Timelapse download on Android** ("<Unnamed> – download failed"): the download now has its own link with a short id instead of the file name and comes as an attachment with its name, absolute and signed – what the companion app's download manager needs. With the printer off, a backed-up copy comes from the media folder. The G-code download link is absolute too.
- **Print dialog stuck at the end of the card** (history → *Print again* → close on the phone): Home Assistant moves cards around (relayout, app back in the foreground, back gesture); a dialog taken out of the page that way lost its modal state but stayed open – inline below the card. Such dialogs are now closed when the card comes back; one that is sending a print right now is shown again.

**Bed mesh measurements with date and time**
- Every newly probed mesh is noted with date and time (the last 20; a mesh loaded again after a boot is no new measurement). The panel shows *Measured …*, the earlier measurements with their spread and the buttons **CSV** (one row per point with X/Y in mm, for a spreadsheet) and **JSON** (all measurements). New attributes `measured_at`, `history`.

**Plan by end time** (print dialog, queue)
- *Start at* / *Done at approx.*: pick when the print should be done; the start is the end minus the expected duration – slicer time × this printer's speed factor plus the start sequence (rest of the sequence, bed leveling if on, flow calibration per head used if on). Only ends that can still be reached are offered, and the dialog says that the time is approximate and based on the slicer time.
- The parts of the start sequence are learned from the machine state of the last prints (start values: 5 min sequence and 7 min bed leveling from a measured print, 2 min flow calibration per head estimated).

**Progress notification more often at home** (option, off)
- Phones connected to Home Assistant directly (companion app with persistent connection, local push) get the progress every percent, at most once a minute, outside the daily budget. Away from home the normal limits apply.

**Figures in the camera image** (option, off)
- Notifications with a camera image show progress, layer, remaining time and end, the active head with its temperature, the bed and the next pause in a band at the bottom. The image is only prepared when a notification goes out.

**paxx12**
- If `/firmware-config/` answers 502 (service still starting after a boot, paxx12 #981), the known version stays and the check runs again later (1, 2, 5, 10, then every 15 minutes) instead of showing *service off* until the next restart.

**Also**
- Progress percent in the notification is rounded first (0.29 showed 28 %).

Please check: file search with several words; downloading a timelapse and a backed-up video on the phone; history → *Print again* → close; a print with bed leveling (afterwards *Measured …* and the CSV); *Done at approx.* with and without bed leveling/flow calibration; with the new options: progress at home and the camera image of a notification.

### Deutsch

Beta. Drei Korrekturen – Dateisuche, Zeitraffer-Download am Handy, ein Druckdialog, der an der Karte hängen blieb – und fünf neue Dinge: Messungen der Bettnivellierung mit Datum und Uhrzeit zum Herunterladen, Planen nach Endzeit, Fortschritt im Heimnetz öfter, Infos im Kamerabild der Benachrichtigungen und eine paxx12-Prüfung, die nach einem 502 nicht mehr aufgibt. Jede neue Option ist standardmäßig aus, und nichts fragt den Drucker öfter ab.

**Behoben**
- **Dateisuche** fand nichts: Die Kacheln wurden über ein Attribut ausgeblendet, das der Button-Stil überschrieb. Jetzt funktioniert sie wie im Explorer: Jedes Wort muss irgendwo im Namen oder Ordner vorkommen (`klein halter` findet `halter/Klein.gcode`), Groß-/Kleinschreibung, Akzente und `_ - .` spielen keine Rolle, ältere Treffer stehen als Kacheln darunter, mit Trefferzahl und × zum Leeren; der Cursor bleibt beim Tippen im Feld.
- **Zeitraffer-Download unter Android** („<Unbenannt> – Fehler bei Download“): Der Download hat jetzt einen eigenen Link mit kurzer Kennung statt des Dateinamens und kommt als Anhang mit seinem Namen, absolut und signiert – das braucht der Download-Manager der Companion App. Bei ausgeschaltetem Drucker kommt eine gesicherte Kopie aus dem Medienordner. Auch der G-Code-Download-Link ist jetzt absolut.
- **Druckdialog hing am Ende der Karte** (Verlauf → *Nochmal drucken* → am Handy schließen): Home Assistant verschiebt Karten (Neuaufbau, App wieder im Vordergrund, Zurück-Geste); ein so aus der Seite genommener Dialog verlor seinen modalen Zustand, blieb aber offen – unter der Karte. Solche Dialoge werden jetzt geschlossen, wenn die Karte zurückkommt; einer, der gerade einen Druck sendet, wird wieder angezeigt.

**Bettnivellierung mit Datum und Uhrzeit**
- Jedes neu gemessene Höhenprofil wird mit Datum und Uhrzeit vermerkt (die letzten 20; ein nach einem Neustart wieder geladenes Profil ist keine neue Messung). Das Panel zeigt *Gemessen …*, die früheren Messungen mit ihrer Spanne und die Knöpfe **CSV** (eine Zeile je Punkt mit X/Y in mm, für die Tabellenkalkulation) und **JSON** (alle Messungen). Neue Attribute `measured_at`, `history`.

**Nach Endzeit planen** (Druckdialog, Warteschlange)
- *Start um* / *Fertig um ca.*: wählen, wann der Druck fertig sein soll; der Start ist das Ende minus der erwarteten Dauer – Slicer-Zeit × Geschwindigkeitsfaktor dieses Druckers plus Startablauf (restlicher Ablauf, Bettnivellierung falls an, Flusskalibrierung je benutztem Kopf falls an). Angeboten werden nur Enden, die noch erreichbar sind, und der Dialog sagt dazu, dass die Zeit ungefähr ist und auf der Slicer-Zeit beruht.
- Die Anteile des Startablaufs lernt die Integration aus dem Maschinenstatus der letzten Drucke (Startwerte: 5 min Ablauf und 7 min Bettnivellierung aus einem gemessenen Druck, 2 min Flusskalibrierung je Kopf geschätzt).

**Fortschritt im Heimnetz öfter** (Option, aus)
- Handys, die direkt mit Home Assistant verbunden sind (Companion App mit dauerhafter Verbindung, lokaler Push), bekommen den Fortschritt jedes Prozent, höchstens einmal pro Minute, außerhalb des Tageslimits. Unterwegs gelten die normalen Grenzen.

**Infos im Kamerabild** (Option, aus)
- Benachrichtigungen mit Kamerabild zeigen Fortschritt, Schicht, Restzeit und Ende, den aktiven Kopf mit Temperatur, das Bett und die nächste Pause in einem Streifen unten. Das Bild entsteht nur, wenn eine Benachrichtigung rausgeht.

**paxx12**
- Antwortet `/firmware-config/` mit 502 (Dienst startet nach einem Neustart noch, paxx12 #981), bleibt die bekannte Version, und die Prüfung läuft später erneut (1, 2, 5, 10, dann alle 15 Minuten), statt bis zum nächsten Neustart *Dienst aus* zu zeigen.

**Außerdem**
- Die Prozentzahl in der Benachrichtigung wird zuerst gerundet (0,29 zeigte 28 %).

Bitte testen: Dateisuche mit mehreren Wörtern; einen Zeitraffer und ein gesichertes Video am Handy herunterladen; Verlauf → *Nochmal drucken* → schließen; einen Druck mit Bettnivellierung (danach *Gemessen …* und die CSV); *Fertig um ca.* mit und ohne Bettnivellierung/Flusskalibrierung; mit den neuen Optionen: Fortschritt im Heimnetz und das Kamerabild einer Benachrichtigung.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.2

Security fix for 2.6 – please update. Everything from 2.6.1 and 2.6.0 is below.

**Fixed in 2.6.2**
- **Stored images needed no login**: result photos (camera images), file thumbnails and timelapse previews could be opened by anyone who had the full address, also over Home Assistant Cloud. The address contains a long random ID and cannot be guessed or listed; live camera, videos and downloads were always protected. Now every image needs a login, a signed link (notifications, valid for 24 hours) or the access token in the address from the sensor attributes, which changes daily and with a restart of Home Assistant.
- Addresses copied from an attribute into your own cards stop working within two days at the latest – read them from the attribute with a template instead.

**Fixed in 2.6.1**
- **Printer messages sensor** (#39, thanks donjo3): a feeder error such as a failed filament auto load was shown in the card but counted nowhere – the sensor stayed at 0. It now counts the same messages as the card (firmware messages, feeder errors, a machine fault or a step to confirm at the printer), with the new attributes `feeder_errors` and `machine`; the machine state sensor got `feeder_errors` too.
- **Pause hint on the camera** (#40, thanks donjo3): on a narrow camera it slid below the state pill into the picture. Now it sits in one row with the state pill at the top (measured on the camera, not the card); on a narrow camera the layer is left out.


A quiet mode for night prints, the next planned pause on the camera, smoke detectors that cut the power, new sensors (active nozzle, print start and time, next pause, remaining layers), a more reliable auto-off and clearer names for the AI detection. Every new option is off by default and nothing polls the printer more often. Includes the fixes of 2.5.1 and 2.5.2 (switch-off after idle in minutes with a warning, notifications delivered at once). Tested with Home Assistant 2026.10 and 2026.12. Thanks donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) and cyrilphoenix71 (#37).

**Note when updating**
- The layer sensor is now named *Current layer* and the AI detection kinds *Foreign objects on the bed* / *Residue during print* – only the names change, entity IDs of existing installs stay.
- The auto-off limit is at least **35 °C** now; a stored 30 °C counts as 35 °C.

**Quiet mode** (#32)
- Select *Quiet mode*: **Normal**, **Reduced** (240 mm/s), **Quiet** (170 mm/s). It limits the top speed (`SET_VELOCITY_LIMIT VELOCITY=…`): the loud fast travel moves get slower, slow moves and the print speed stay. It stays chosen until set back to *Normal* – also after a printer restart or when a G-code raises the limit again (then it is set again, at most every 30 s). *Normal* restores the printer's configured `max_velocity` (read once at power-on). Tool change speeds are fixed firmware configuration and cannot be changed at runtime.

**Next planned pause** (#34)
- The card shows an upcoming pause on the camera, top centre: *Pause in approx. 1 h 24 min · Layer 57* (or *Filament change in …*). New sensor *Next pause* (timestamp, attributes `layer`, `kind`, `count`).
- Taken from the print file the integration reads anyway: the slicer's tags `; PAUSE_PRINT` / `; COLOR_CHANGE` (whatever pause G-code the profile writes), otherwise `PAUSE`, `M601`, `M600`, `M0`/`M1` and the own *pause at layer*. The time gets the same correction as the remaining time.

**Smoke detectors** (#36)
- Option under *Power*: one or more smoke or heat detectors (empty = off). On an alarm the power switch goes off **at once** – no clean shutdown, a running print is lost on purpose. While the alarm lasts it cannot be switched on (switched on by hand it goes off again), group 1 gets *Smoke alarm* and the event `snapmaker_u1_card_smoke_off` fires. Only state changes are followed. Also in the card's settings (checkboxes).

**New sensors**
- *Active nozzle temperature* (#28, attributes `head`, `target`), *Print started* (timestamp) and *Print time* (whole minutes, without pauses) (#33), *Next pause* (#34), *Remaining layers* (#27). At most one new state per minute for the time sensors.

**Power**
- **Auto-off after a print**: in a closed U1 the nozzles can stay around 30 °C for hours, so a low limit never switched off. Now the limit is at least 35 °C, and if the hottest heater has not dropped by 1 °C for 30 minutes the cooling counts as done anyway. What auto-off waits for is logged once.
- From 2.5.2: *Switch off after idle* in minutes (also right after switching on), with a notification and *Keep on* 5 minutes before; every event notification goes out with high priority (Android Doze).

**AI detection names** (#30)
- *Dirty bed* is now **Foreign objects on the bed** (Snapmaker's "foreign object detection", before the print), *Residue* is **Residue during print**; card, entities and the pause message, all languages.

**Card**
- Narrow containers (#35): the single column uses `minmax(0, 1fr)` and panels may shrink, so the card no longer grows past a pop-up or swipe card that reports a wrong width.
- A display building block without paxx12's mirror (#37) shows a hint instead of an empty card.
- Fixed before the release: the smoke detector field in the card's settings took only one entity as text (now checkboxes, smoke and heat); the display building block hint did not show (b4); a stored auto-off limit of 30 °C made later saves of the settings fail.

### Deutsch

Sicherheits-Korrektur für 2.6 – bitte aktualisieren. Alles aus 2.6.1 und 2.6.0 steht unten.

**Behoben in 2.6.2**
- **Gespeicherte Bilder brauchten keine Anmeldung**: Ergebnisfotos (Kamerabilder), Vorschaubilder der Dateien und Zeitraffer-Vorschauen konnte jeder öffnen, der die vollständige Adresse hatte, auch über Home Assistant Cloud. Die Adresse enthält eine lange zufällige Kennung und lässt sich weder erraten noch auflisten; Live-Kamera, Videos und Downloads waren immer geschützt. Jetzt braucht jedes Bild eine Anmeldung, einen signierten Link (Benachrichtigungen, 24 Stunden gültig) oder den Zugriffsschlüssel in der Adresse aus den Sensor-Attributen, der täglich und mit jedem Neustart von Home Assistant wechselt.
- Aus einem Attribut kopierte Adressen in eigenen Karten funktionieren nach spätestens zwei Tagen nicht mehr – stattdessen per Template aus dem Attribut lesen.

**Behoben in 2.6.1**
- **Sensor Druckermeldungen** (#39, danke donjo3): Ein Fehler am Einzug wie ein fehlgeschlagenes automatisches Laden stand in der Karte, wurde aber nirgends gezählt – der Sensor blieb bei 0. Jetzt zählt er dieselben Meldungen wie die Karte (Firmware-Meldungen, Einzugsfehler, eine Störung oder ein Schritt, der am Drucker bestätigt werden muss), mit den neuen Attributen `feeder_errors` und `machine`; der Maschinenstatus-Sensor hat ebenfalls `feeder_errors`.
- **Pausen-Hinweis im Kamerabild** (#40, danke donjo3): Bei einem schmalen Kamerabild rutschte er unter die Statusanzeige ins Bild. Jetzt steht er in einer Zeile mit der Statusanzeige oben (gemessen am Kamerabild, nicht an der Karte); bei schmalem Bild entfällt die Schicht.

Ein Leisemodus für Drucke über Nacht, die nächste geplante Pause im Kamerabild, Rauchmelder, die den Strom abschalten, neue Sensoren (aktive Düse, Druckstart und -zeit, nächste Pause, verbleibende Schichten), ein zuverlässigeres Auto-Aus und klarere Namen für die KI-Erkennung. Jede neue Option ist standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Korrekturen aus 2.5.1 und 2.5.2 (Ausschalten nach Leerlauf in Minuten mit Warnung, Benachrichtigungen kommen sofort an). Getestet mit Home Assistant 2026.10 und 2026.12. Danke donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) und cyrilphoenix71 (#37).

**Hinweis zum Update**
- Der Schicht-Sensor heißt jetzt *Aktuelle Schicht*, die Arten der KI-Erkennung *Fremdkörper auf dem Bett* / *Rückstände im Druck* – nur die Namen ändern sich, Entitäts-IDs bestehender Installationen bleiben.
- Die Grenze für Auto-Aus ist jetzt mindestens **35 °C**; gespeicherte 30 °C zählen als 35 °C.

**Leisemodus** (#32)
- Auswahl *Leisemodus*: **Normal**, **Reduziert** (240 mm/s), **Leise** (170 mm/s). Begrenzt die Höchstgeschwindigkeit (`SET_VELOCITY_LIMIT VELOCITY=…`): Die lauten schnellen Leerfahrten werden langsamer, langsame Fahrten und die Druckgeschwindigkeit bleiben. Bleibt gewählt, bis wieder *Normal* gewählt wird – auch nach einem Neustart des Druckers oder wenn ein G-Code das Limit wieder hochsetzt (dann wird es neu gesetzt, höchstens alle 30 s). *Normal* stellt das eingestellte `max_velocity` des Druckers wieder her (einmal beim Einschalten gelesen). Die Geschwindigkeiten beim Kopfwechsel sind feste Firmware-Konfiguration und zur Laufzeit nicht änderbar.

**Nächste geplante Pause** (#34)
- Die Karte zeigt eine anstehende Pause im Kamerabild oben mittig: *Pause in ca. 1 h 24 min · Schicht 57* (oder *Filamentwechsel in …*). Neuer Sensor *Nächste Pause* (Zeitstempel, Attribute `layer`, `kind`, `count`).
- Aus der Druckdatei, die die Integration ohnehin liest: die Markierungen des Slicers `; PAUSE_PRINT` / `; COLOR_CHANGE` (egal, welchen Pause-G-Code das Profil schreibt), sonst `PAUSE`, `M601`, `M600`, `M0`/`M1` und die eigene *Pause bei Schicht*. Die Zeit bekommt dieselbe Korrektur wie die Restzeit.

**Rauchmelder** (#36)
- Option unter *Strom*: ein oder mehrere Rauch- oder Hitzemelder (leer = aus). Bei Alarm geht der Netzschalter **sofort** aus – ohne sauberes Herunterfahren, ein laufender Druck ist bewusst verloren. Solange der Alarm anhält, lässt er sich nicht einschalten (von Hand eingeschaltet geht er wieder aus), Gruppe 1 bekommt *Rauchmelder-Alarm*, und das Ereignis `snapmaker_u1_card_smoke_off` wird ausgelöst. Nur Zustandsänderungen werden verfolgt. Auch in den Einstellungen der Karte (Ankreuzfelder).

**Neue Sensoren**
- *Aktive Düse Temperatur* (#28, Attribute `head`, `target`), *Druckstart* (Zeitstempel) und *Druckzeit* (ganze Minuten, ohne Pausen) (#33), *Nächste Pause* (#34), *Verbleibende Schichten* (#27). Die Zeit-Sensoren ändern sich höchstens einmal pro Minute.

**Strom**
- **Auto-Aus nach dem Druck**: Im geschlossenen U1 bleiben die Düsen oft stundenlang bei etwa 30 °C, eine niedrige Grenze schaltete deshalb nie aus. Jetzt ist die Grenze mindestens 35 °C, und fällt die heißeste Heizung 30 Minuten lang nicht mehr um 1 °C, gilt die Abkühlung trotzdem als fertig. Worauf Auto-Aus wartet, steht einmal im Log.
- Aus 2.5.2: *Ausschalten nach Leerlauf* in Minuten (auch direkt nach dem Einschalten), mit Benachrichtigung und *Anlassen* 5 Minuten vorher; alle Ereignis-Benachrichtigungen gehen mit hoher Priorität raus (Android Doze).

**Namen der KI-Erkennung** (#30)
- *Verschmutztes Bett* heißt jetzt **Fremdkörper auf dem Bett** (Snapmakers „Fremdkörpererkennung“ vor dem Druck), *Rückstände* heißt **Rückstände im Druck**; Karte, Entitäten und Pausen-Meldung, alle Sprachen.

**Karte**
- Schmale Container (#35): Die einzelne Spalte nutzt `minmax(0, 1fr)`, Panels dürfen schrumpfen – die Karte wird nicht mehr breiter als ein Pop-up oder eine Swipe-Card mit falsch gemessener Breite.
- Ein Display-Baustein ohne paxx12-Spiegel (#37) zeigt einen Hinweis statt einer leeren Karte.
- Vor dem Release behoben: Das Rauchmelder-Feld in den Einstellungen der Karte nahm nur eine Entität als Text (jetzt Ankreuzfelder, Rauch und Hitze); der Hinweis im Display-Baustein erschien nicht (b4); eine gespeicherte Auto-Aus-Grenze von 30 °C ließ spätere Speichervorgänge der Einstellungen scheitern.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.1

Bugfix release for 2.6 – everything from 2.6.0 below.

**Fixed in 2.6.1**
- **Printer messages sensor** (#39, thanks donjo3): a feeder error such as a failed filament auto load was shown in the card but counted nowhere – the sensor stayed at 0. It now counts the same messages as the card (firmware messages, feeder errors, a machine fault or a step to confirm at the printer), with the new attributes `feeder_errors` and `machine`; the machine state sensor got `feeder_errors` too.
- **Pause hint on the camera** (#40, thanks donjo3): on a narrow camera it slid below the state pill into the picture. Now it sits in one row with the state pill at the top (measured on the camera, not the card); on a narrow camera the layer is left out.


A quiet mode for night prints, the next planned pause on the camera, smoke detectors that cut the power, new sensors (active nozzle, print start and time, next pause, remaining layers), a more reliable auto-off and clearer names for the AI detection. Every new option is off by default and nothing polls the printer more often. Includes the fixes of 2.5.1 and 2.5.2 (switch-off after idle in minutes with a warning, notifications delivered at once). Tested with Home Assistant 2026.10 and 2026.12. Thanks donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) and cyrilphoenix71 (#37).

**Note when updating**
- The layer sensor is now named *Current layer* and the AI detection kinds *Foreign objects on the bed* / *Residue during print* – only the names change, entity IDs of existing installs stay.
- The auto-off limit is at least **35 °C** now; a stored 30 °C counts as 35 °C.

**Quiet mode** (#32)
- Select *Quiet mode*: **Normal**, **Reduced** (240 mm/s), **Quiet** (170 mm/s). It limits the top speed (`SET_VELOCITY_LIMIT VELOCITY=…`): the loud fast travel moves get slower, slow moves and the print speed stay. It stays chosen until set back to *Normal* – also after a printer restart or when a G-code raises the limit again (then it is set again, at most every 30 s). *Normal* restores the printer's configured `max_velocity` (read once at power-on). Tool change speeds are fixed firmware configuration and cannot be changed at runtime.

**Next planned pause** (#34)
- The card shows an upcoming pause on the camera, top centre: *Pause in approx. 1 h 24 min · Layer 57* (or *Filament change in …*). New sensor *Next pause* (timestamp, attributes `layer`, `kind`, `count`).
- Taken from the print file the integration reads anyway: the slicer's tags `; PAUSE_PRINT` / `; COLOR_CHANGE` (whatever pause G-code the profile writes), otherwise `PAUSE`, `M601`, `M600`, `M0`/`M1` and the own *pause at layer*. The time gets the same correction as the remaining time.

**Smoke detectors** (#36)
- Option under *Power*: one or more smoke or heat detectors (empty = off). On an alarm the power switch goes off **at once** – no clean shutdown, a running print is lost on purpose. While the alarm lasts it cannot be switched on (switched on by hand it goes off again), group 1 gets *Smoke alarm* and the event `snapmaker_u1_card_smoke_off` fires. Only state changes are followed. Also in the card's settings (checkboxes).

**New sensors**
- *Active nozzle temperature* (#28, attributes `head`, `target`), *Print started* (timestamp) and *Print time* (whole minutes, without pauses) (#33), *Next pause* (#34), *Remaining layers* (#27). At most one new state per minute for the time sensors.

**Power**
- **Auto-off after a print**: in a closed U1 the nozzles can stay around 30 °C for hours, so a low limit never switched off. Now the limit is at least 35 °C, and if the hottest heater has not dropped by 1 °C for 30 minutes the cooling counts as done anyway. What auto-off waits for is logged once.
- From 2.5.2: *Switch off after idle* in minutes (also right after switching on), with a notification and *Keep on* 5 minutes before; every event notification goes out with high priority (Android Doze).

**AI detection names** (#30)
- *Dirty bed* is now **Foreign objects on the bed** (Snapmaker's "foreign object detection", before the print), *Residue* is **Residue during print**; card, entities and the pause message, all languages.

**Card**
- Narrow containers (#35): the single column uses `minmax(0, 1fr)` and panels may shrink, so the card no longer grows past a pop-up or swipe card that reports a wrong width.
- A display building block without paxx12's mirror (#37) shows a hint instead of an empty card.
- Fixed before the release: the smoke detector field in the card's settings took only one entity as text (now checkboxes, smoke and heat); the display building block hint did not show (b4); a stored auto-off limit of 30 °C made later saves of the settings fail.

### Deutsch

Bugfix-Version für 2.6 – alles aus 2.6.0 steht unten.

**Behoben in 2.6.1**
- **Sensor Druckermeldungen** (#39, danke donjo3): Ein Fehler am Einzug wie ein fehlgeschlagenes automatisches Laden stand in der Karte, wurde aber nirgends gezählt – der Sensor blieb bei 0. Jetzt zählt er dieselben Meldungen wie die Karte (Firmware-Meldungen, Einzugsfehler, eine Störung oder ein Schritt, der am Drucker bestätigt werden muss), mit den neuen Attributen `feeder_errors` und `machine`; der Maschinenstatus-Sensor hat ebenfalls `feeder_errors`.
- **Pausen-Hinweis im Kamerabild** (#40, danke donjo3): Bei einem schmalen Kamerabild rutschte er unter die Statusanzeige ins Bild. Jetzt steht er in einer Zeile mit der Statusanzeige oben (gemessen am Kamerabild, nicht an der Karte); bei schmalem Bild entfällt die Schicht.

Ein Leisemodus für Drucke über Nacht, die nächste geplante Pause im Kamerabild, Rauchmelder, die den Strom abschalten, neue Sensoren (aktive Düse, Druckstart und -zeit, nächste Pause, verbleibende Schichten), ein zuverlässigeres Auto-Aus und klarere Namen für die KI-Erkennung. Jede neue Option ist standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Korrekturen aus 2.5.1 und 2.5.2 (Ausschalten nach Leerlauf in Minuten mit Warnung, Benachrichtigungen kommen sofort an). Getestet mit Home Assistant 2026.10 und 2026.12. Danke donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) und cyrilphoenix71 (#37).

**Hinweis zum Update**
- Der Schicht-Sensor heißt jetzt *Aktuelle Schicht*, die Arten der KI-Erkennung *Fremdkörper auf dem Bett* / *Rückstände im Druck* – nur die Namen ändern sich, Entitäts-IDs bestehender Installationen bleiben.
- Die Grenze für Auto-Aus ist jetzt mindestens **35 °C**; gespeicherte 30 °C zählen als 35 °C.

**Leisemodus** (#32)
- Auswahl *Leisemodus*: **Normal**, **Reduziert** (240 mm/s), **Leise** (170 mm/s). Begrenzt die Höchstgeschwindigkeit (`SET_VELOCITY_LIMIT VELOCITY=…`): Die lauten schnellen Leerfahrten werden langsamer, langsame Fahrten und die Druckgeschwindigkeit bleiben. Bleibt gewählt, bis wieder *Normal* gewählt wird – auch nach einem Neustart des Druckers oder wenn ein G-Code das Limit wieder hochsetzt (dann wird es neu gesetzt, höchstens alle 30 s). *Normal* stellt das eingestellte `max_velocity` des Druckers wieder her (einmal beim Einschalten gelesen). Die Geschwindigkeiten beim Kopfwechsel sind feste Firmware-Konfiguration und zur Laufzeit nicht änderbar.

**Nächste geplante Pause** (#34)
- Die Karte zeigt eine anstehende Pause im Kamerabild oben mittig: *Pause in ca. 1 h 24 min · Schicht 57* (oder *Filamentwechsel in …*). Neuer Sensor *Nächste Pause* (Zeitstempel, Attribute `layer`, `kind`, `count`).
- Aus der Druckdatei, die die Integration ohnehin liest: die Markierungen des Slicers `; PAUSE_PRINT` / `; COLOR_CHANGE` (egal, welchen Pause-G-Code das Profil schreibt), sonst `PAUSE`, `M601`, `M600`, `M0`/`M1` und die eigene *Pause bei Schicht*. Die Zeit bekommt dieselbe Korrektur wie die Restzeit.

**Rauchmelder** (#36)
- Option unter *Strom*: ein oder mehrere Rauch- oder Hitzemelder (leer = aus). Bei Alarm geht der Netzschalter **sofort** aus – ohne sauberes Herunterfahren, ein laufender Druck ist bewusst verloren. Solange der Alarm anhält, lässt er sich nicht einschalten (von Hand eingeschaltet geht er wieder aus), Gruppe 1 bekommt *Rauchmelder-Alarm*, und das Ereignis `snapmaker_u1_card_smoke_off` wird ausgelöst. Nur Zustandsänderungen werden verfolgt. Auch in den Einstellungen der Karte (Ankreuzfelder).

**Neue Sensoren**
- *Aktive Düse Temperatur* (#28, Attribute `head`, `target`), *Druckstart* (Zeitstempel) und *Druckzeit* (ganze Minuten, ohne Pausen) (#33), *Nächste Pause* (#34), *Verbleibende Schichten* (#27). Die Zeit-Sensoren ändern sich höchstens einmal pro Minute.

**Strom**
- **Auto-Aus nach dem Druck**: Im geschlossenen U1 bleiben die Düsen oft stundenlang bei etwa 30 °C, eine niedrige Grenze schaltete deshalb nie aus. Jetzt ist die Grenze mindestens 35 °C, und fällt die heißeste Heizung 30 Minuten lang nicht mehr um 1 °C, gilt die Abkühlung trotzdem als fertig. Worauf Auto-Aus wartet, steht einmal im Log.
- Aus 2.5.2: *Ausschalten nach Leerlauf* in Minuten (auch direkt nach dem Einschalten), mit Benachrichtigung und *Anlassen* 5 Minuten vorher; alle Ereignis-Benachrichtigungen gehen mit hoher Priorität raus (Android Doze).

**Namen der KI-Erkennung** (#30)
- *Verschmutztes Bett* heißt jetzt **Fremdkörper auf dem Bett** (Snapmakers „Fremdkörpererkennung“ vor dem Druck), *Rückstände* heißt **Rückstände im Druck**; Karte, Entitäten und Pausen-Meldung, alle Sprachen.

**Karte**
- Schmale Container (#35): Die einzelne Spalte nutzt `minmax(0, 1fr)`, Panels dürfen schrumpfen – die Karte wird nicht mehr breiter als ein Pop-up oder eine Swipe-Card mit falsch gemessener Breite.
- Ein Display-Baustein ohne paxx12-Spiegel (#37) zeigt einen Hinweis statt einer leeren Karte.
- Vor dem Release behoben: Das Rauchmelder-Feld in den Einstellungen der Karte nahm nur eine Entität als Text (jetzt Ankreuzfelder, Rauch und Hitze); der Hinweis im Display-Baustein erschien nicht (b4); eine gespeicherte Auto-Aus-Grenze von 30 °C ließ spätere Speichervorgänge der Einstellungen scheitern.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.0

A quiet mode for night prints, the next planned pause on the camera, smoke detectors that cut the power, new sensors (active nozzle, print start and time, next pause, remaining layers), a more reliable auto-off and clearer names for the AI detection. Every new option is off by default and nothing polls the printer more often. Includes the fixes of 2.5.1 and 2.5.2 (switch-off after idle in minutes with a warning, notifications delivered at once). Tested with Home Assistant 2026.10 and 2026.12. Thanks donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) and cyrilphoenix71 (#37).

**Note when updating**
- The layer sensor is now named *Current layer* and the AI detection kinds *Foreign objects on the bed* / *Residue during print* – only the names change, entity IDs of existing installs stay.
- The auto-off limit is at least **35 °C** now; a stored 30 °C counts as 35 °C.

**Quiet mode** (#32)
- Select *Quiet mode*: **Normal**, **Reduced** (240 mm/s), **Quiet** (170 mm/s). It limits the top speed (`SET_VELOCITY_LIMIT VELOCITY=…`): the loud fast travel moves get slower, slow moves and the print speed stay. It stays chosen until set back to *Normal* – also after a printer restart or when a G-code raises the limit again (then it is set again, at most every 30 s). *Normal* restores the printer's configured `max_velocity` (read once at power-on). Tool change speeds are fixed firmware configuration and cannot be changed at runtime.

**Next planned pause** (#34)
- The card shows an upcoming pause on the camera, top centre: *Pause in approx. 1 h 24 min · Layer 57* (or *Filament change in …*). New sensor *Next pause* (timestamp, attributes `layer`, `kind`, `count`).
- Taken from the print file the integration reads anyway: the slicer's tags `; PAUSE_PRINT` / `; COLOR_CHANGE` (whatever pause G-code the profile writes), otherwise `PAUSE`, `M601`, `M600`, `M0`/`M1` and the own *pause at layer*. The time gets the same correction as the remaining time.

**Smoke detectors** (#36)
- Option under *Power*: one or more smoke or heat detectors (empty = off). On an alarm the power switch goes off **at once** – no clean shutdown, a running print is lost on purpose. While the alarm lasts it cannot be switched on (switched on by hand it goes off again), group 1 gets *Smoke alarm* and the event `snapmaker_u1_card_smoke_off` fires. Only state changes are followed. Also in the card's settings (checkboxes).

**New sensors**
- *Active nozzle temperature* (#28, attributes `head`, `target`), *Print started* (timestamp) and *Print time* (whole minutes, without pauses) (#33), *Next pause* (#34), *Remaining layers* (#27). At most one new state per minute for the time sensors.

**Power**
- **Auto-off after a print**: in a closed U1 the nozzles can stay around 30 °C for hours, so a low limit never switched off. Now the limit is at least 35 °C, and if the hottest heater has not dropped by 1 °C for 30 minutes the cooling counts as done anyway. What auto-off waits for is logged once.
- From 2.5.2: *Switch off after idle* in minutes (also right after switching on), with a notification and *Keep on* 5 minutes before; every event notification goes out with high priority (Android Doze).

**AI detection names** (#30)
- *Dirty bed* is now **Foreign objects on the bed** (Snapmaker's "foreign object detection", before the print), *Residue* is **Residue during print**; card, entities and the pause message, all languages.

**Card**
- Narrow containers (#35): the single column uses `minmax(0, 1fr)` and panels may shrink, so the card no longer grows past a pop-up or swipe card that reports a wrong width.
- A display building block without paxx12's mirror (#37) shows a hint instead of an empty card.
- Fixed before the release: the smoke detector field in the card's settings took only one entity as text (now checkboxes, smoke and heat); the display building block hint did not show (b4); a stored auto-off limit of 30 °C made later saves of the settings fail.

### Deutsch

Ein Leisemodus für Drucke über Nacht, die nächste geplante Pause im Kamerabild, Rauchmelder, die den Strom abschalten, neue Sensoren (aktive Düse, Druckstart und -zeit, nächste Pause, verbleibende Schichten), ein zuverlässigeres Auto-Aus und klarere Namen für die KI-Erkennung. Jede neue Option ist standardmäßig aus, und nichts fragt den Drucker öfter ab. Enthält die Korrekturen aus 2.5.1 und 2.5.2 (Ausschalten nach Leerlauf in Minuten mit Warnung, Benachrichtigungen kommen sofort an). Getestet mit Home Assistant 2026.10 und 2026.12. Danke donjo3 (#30, #32, #34), lp55 (#27, #28, #33), dr-apple (#35, #36) und cyrilphoenix71 (#37).

**Hinweis zum Update**
- Der Schicht-Sensor heißt jetzt *Aktuelle Schicht*, die Arten der KI-Erkennung *Fremdkörper auf dem Bett* / *Rückstände im Druck* – nur die Namen ändern sich, Entitäts-IDs bestehender Installationen bleiben.
- Die Grenze für Auto-Aus ist jetzt mindestens **35 °C**; gespeicherte 30 °C zählen als 35 °C.

**Leisemodus** (#32)
- Auswahl *Leisemodus*: **Normal**, **Reduziert** (240 mm/s), **Leise** (170 mm/s). Begrenzt die Höchstgeschwindigkeit (`SET_VELOCITY_LIMIT VELOCITY=…`): Die lauten schnellen Leerfahrten werden langsamer, langsame Fahrten und die Druckgeschwindigkeit bleiben. Bleibt gewählt, bis wieder *Normal* gewählt wird – auch nach einem Neustart des Druckers oder wenn ein G-Code das Limit wieder hochsetzt (dann wird es neu gesetzt, höchstens alle 30 s). *Normal* stellt das eingestellte `max_velocity` des Druckers wieder her (einmal beim Einschalten gelesen). Die Geschwindigkeiten beim Kopfwechsel sind feste Firmware-Konfiguration und zur Laufzeit nicht änderbar.

**Nächste geplante Pause** (#34)
- Die Karte zeigt eine anstehende Pause im Kamerabild oben mittig: *Pause in ca. 1 h 24 min · Schicht 57* (oder *Filamentwechsel in …*). Neuer Sensor *Nächste Pause* (Zeitstempel, Attribute `layer`, `kind`, `count`).
- Aus der Druckdatei, die die Integration ohnehin liest: die Markierungen des Slicers `; PAUSE_PRINT` / `; COLOR_CHANGE` (egal, welchen Pause-G-Code das Profil schreibt), sonst `PAUSE`, `M601`, `M600`, `M0`/`M1` und die eigene *Pause bei Schicht*. Die Zeit bekommt dieselbe Korrektur wie die Restzeit.

**Rauchmelder** (#36)
- Option unter *Strom*: ein oder mehrere Rauch- oder Hitzemelder (leer = aus). Bei Alarm geht der Netzschalter **sofort** aus – ohne sauberes Herunterfahren, ein laufender Druck ist bewusst verloren. Solange der Alarm anhält, lässt er sich nicht einschalten (von Hand eingeschaltet geht er wieder aus), Gruppe 1 bekommt *Rauchmelder-Alarm*, und das Ereignis `snapmaker_u1_card_smoke_off` wird ausgelöst. Nur Zustandsänderungen werden verfolgt. Auch in den Einstellungen der Karte (Ankreuzfelder).

**Neue Sensoren**
- *Aktive Düse Temperatur* (#28, Attribute `head`, `target`), *Druckstart* (Zeitstempel) und *Druckzeit* (ganze Minuten, ohne Pausen) (#33), *Nächste Pause* (#34), *Verbleibende Schichten* (#27). Die Zeit-Sensoren ändern sich höchstens einmal pro Minute.

**Strom**
- **Auto-Aus nach dem Druck**: Im geschlossenen U1 bleiben die Düsen oft stundenlang bei etwa 30 °C, eine niedrige Grenze schaltete deshalb nie aus. Jetzt ist die Grenze mindestens 35 °C, und fällt die heißeste Heizung 30 Minuten lang nicht mehr um 1 °C, gilt die Abkühlung trotzdem als fertig. Worauf Auto-Aus wartet, steht einmal im Log.
- Aus 2.5.2: *Ausschalten nach Leerlauf* in Minuten (auch direkt nach dem Einschalten), mit Benachrichtigung und *Anlassen* 5 Minuten vorher; alle Ereignis-Benachrichtigungen gehen mit hoher Priorität raus (Android Doze).

**Namen der KI-Erkennung** (#30)
- *Verschmutztes Bett* heißt jetzt **Fremdkörper auf dem Bett** (Snapmakers „Fremdkörpererkennung“ vor dem Druck), *Rückstände* heißt **Rückstände im Druck**; Karte, Entitäten und Pausen-Meldung, alle Sprachen.

**Karte**
- Schmale Container (#35): Die einzelne Spalte nutzt `minmax(0, 1fr)`, Panels dürfen schrumpfen – die Karte wird nicht mehr breiter als ein Pop-up oder eine Swipe-Card mit falsch gemessener Breite.
- Ein Display-Baustein ohne paxx12-Spiegel (#37) zeigt einen Hinweis statt einer leeren Karte.
- Vor dem Release behoben: Das Rauchmelder-Feld in den Einstellungen der Karte nahm nur eine Entität als Text (jetzt Ankreuzfelder, Rauch und Hitze); der Hinweis im Display-Baustein erschien nicht (b4); eine gespeicherte Auto-Aus-Grenze von 30 °C ließ spätere Speichervorgänge der Einstellungen scheitern.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.0b4

Beta. Smoke detector shutdown, remaining layers, a sturdier card layout in narrow containers and a hint for the display without mirror. Includes everything from 2.6.0b3, b2 and b1 below.

**Smoke detectors** (#36, thanks dr-apple)
- New option in *Power*: one or more smoke (or heat) detectors, empty by default. On an alarm the power switch goes off **at once** – no clean shutdown, a running print is lost on purpose. While the alarm lasts it cannot be switched on (switched on by hand it goes off again), group 1 gets a notification *Smoke alarm* and the event `snapmaker_u1_card_smoke_off` fires. Listens to state changes only, no polling.

**Remaining layers** (#27, thanks lp55)
- New sensor *Remaining layers* (total minus current, empty outside a print); the layer sensor is now named *Current layer* (entity IDs stay).

**Card**
- Narrow containers (#35, thanks dr-apple): the single-column layout uses `minmax(0, 1fr)` and the panels may shrink, so a nowrap row or a long file name cannot widen the card past its container (pop-ups, swipe cards that report a wrong width).
- Display building block without a mirror (#37, thanks cyrilphoenix71): instead of an empty card it says that the touchscreen needs paxx12's Extended Firmware.

Please check: the card in a narrow pop-up on a phone; a smoke detector (test button or a template binary sensor) with the plug on.

### Deutsch

Beta. Rauchmelder-Abschaltung, verbleibende Schichten, ein robusteres Karten-Layout in schmalen Containern und ein Hinweis beim Display ohne Spiegel. Enthält alles aus 2.6.0b3, b2 und b1 unten.

**Rauchmelder** (#36, danke dr-apple)
- Neue Option unter *Strom*: ein oder mehrere Rauch- (oder Hitze-)melder, standardmäßig leer. Bei Alarm geht der Netzschalter **sofort** aus – ohne sauberes Herunterfahren, ein laufender Druck ist bewusst verloren. Solange der Alarm anhält, lässt er sich nicht einschalten (von Hand eingeschaltet geht er wieder aus), Gruppe 1 bekommt die Benachrichtigung *Rauchmelder-Alarm*, und das Ereignis `snapmaker_u1_card_smoke_off` wird ausgelöst. Reagiert nur auf Zustandsänderungen, keine Abfrage.

**Verbleibende Schichten** (#27, danke lp55)
- Neuer Sensor *Verbleibende Schichten* (gesamt minus aktuell, außerhalb eines Drucks leer); der Schicht-Sensor heißt jetzt *Aktuelle Schicht* (Entitäts-IDs bleiben).

**Karte**
- Schmale Container (#35, danke dr-apple): Das einspaltige Layout nutzt `minmax(0, 1fr)`, die Panels dürfen schrumpfen – eine Zeile ohne Umbruch oder ein langer Dateiname macht die Karte nicht mehr breiter als ihren Container (Pop-ups, Swipe-Cards mit falsch gemessener Breite).
- Display-Baustein ohne Spiegel (#37, danke cyrilphoenix71): statt einer leeren Karte steht dort, dass der Touchscreen paxx12s Extended Firmware braucht.

Bitte testen: die Karte in einem schmalen Pop-up am Handy; einen Rauchmelder (Testknopf oder Template-Binärsensor) bei eingeschalteter Steckdose.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.0b3

Beta. Shows when the next planned pause comes. Includes everything from 2.6.0b2 and 2.6.0b1 below.

**Next planned pause** (#34, thanks donjo3)
- The card shows an upcoming pause on the camera, top centre: **"Pause in approx. 1 h 24 min · Layer 57"** (or *Filament change in …*) – e.g. to have the magnets ready.
- New sensor **Next pause** (timestamp, attributes `layer`, `kind`, `count`) for own automations.
- From the print file the integration reads anyway (layer view, remaining time) – no extra polling. Found are the slicer's tags `; PAUSE_PRINT` / `; COLOR_CHANGE` (Orca, Snapmaker Orca, PrusaSlicer – whatever pause G-code the profile writes), otherwise `PAUSE`, `M601`, `M600`, `M0`/`M1`, and the own *pause at layer*. The time uses the same correction as the remaining time.

Please check: a print with a pause from the slicer – the hint on the camera and the sensor.

### Deutsch

Beta. Zeigt, wann die nächste geplante Pause kommt. Enthält alles aus 2.6.0b2 und 2.6.0b1 unten.

**Nächste geplante Pause** (#34, danke donjo3)
- Die Karte zeigt eine anstehende Pause im Kamerabild oben mittig: **„Pause in ca. 1 h 24 min · Schicht 57“** (oder *Filamentwechsel in …*) – z. B. um die Magnete bereitzulegen.
- Neuer Sensor **Nächste Pause** (Zeitstempel, Attribute `layer`, `kind`, `count`) für eigene Automationen.
- Aus der Druckdatei, die die Integration ohnehin liest (Schicht-Ansicht, Restzeit) – keine zusätzliche Abfrage. Erkannt werden die Markierungen des Slicers `; PAUSE_PRINT` / `; COLOR_CHANGE` (Orca, Snapmaker Orca, PrusaSlicer – egal, welchen Pause-G-Code das Profil schreibt), sonst `PAUSE`, `M601`, `M600`, `M0`/`M1` und die eigene *Pause bei Schicht*. Die Zeit bekommt dieselbe Korrektur wie die Restzeit.

Bitte testen: ein Druck mit Pause aus dem Slicer – der Hinweis im Kamerabild und der Sensor.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.0b2

Beta. Clearer names for the AI detection. Includes everything from 2.6.0b1 below (quiet mode, active nozzle and print time sensors, more reliable auto-off).

**AI detection names** (#30, thanks donjo3)
- *Dirty bed* is now **Foreign objects on the bed** (Snapmaker's "foreign object detection", checked before the print), *Residue* is **Residue during print**; *Spaghetti* stays – in the card, the entities and the pause message, in all languages.
- Entity IDs of existing installs stay; new installs get `…_foreign_objects_on_the_bed` / `…_residue_during_print`.

### Deutsch

Beta. Klarere Namen für die KI-Erkennung. Enthält alles aus 2.6.0b1 unten (Leisemodus, Sensoren für aktive Düse und Druckzeit, zuverlässigeres Auto-Aus).

**Namen der KI-Erkennung** (#30, danke donjo3)
- *Verschmutztes Bett* heißt jetzt **Fremdkörper auf dem Bett** (Snapmakers „Fremdkörpererkennung“, geprüft vor dem Druck), *Rückstände* heißt **Rückstände im Druck**; *Spaghetti* bleibt – in der Karte, den Entitäten und der Pausen-Meldung, in allen Sprachen.
- Entitäts-IDs bestehender Installationen bleiben; neue Installationen bekommen `…_fremdkorper_auf_dem_bett` / `…_ruckstande_im_druck`.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.6.0b1

Beta. Quiet mode, sensors for the active nozzle and the print time, and a more reliable auto-off after a print. Includes everything from 2.5.2. The quiet mode is *Normal* by default and nothing of it adds requests to the printer (one read of the configuration at power-on).

**Quiet mode** (#32, thanks donjo3)
- New select *Quiet mode*: **Normal**, **Reduced** (240 mm/s), **Quiet** (170 mm/s). It limits the top speed (`SET_VELOCITY_LIMIT VELOCITY=…`): the loud fast travel moves get slower, slow moves and the print speed stay, so a print takes only a little longer.
- Stays chosen until set back to *Normal*, also after a printer restart or when a G-code raises the limit again (then it is set again, at most every 30 s). *Normal* restores the printer's configured `max_velocity`.
- The tool change speeds are fixed configuration of the firmware and cannot be changed at runtime.

**New sensors**
- **Active nozzle temperature** (#28, thanks lp55): temperature of the nozzle on the carriage, attributes `head` and `target`.
- **Print started** and **Print time** (#33, thanks lp55): start of the running print as a timestamp (HA shows "2 hours ago") and the print time so far in whole minutes (without pauses). Both empty outside a print, at most one new state per minute.

**Auto-off after a print**
- Inside a closed U1 the nozzles often stay around 30 °C for hours – with a limit of 30 °C the printer never switched off. Now the limit is at least **35 °C** (a stored 30 °C counts as 35 °C), and if the hottest heater has not dropped by 1 °C for **30 minutes**, the cooling counts as done anyway.
- What auto-off waits for is logged once (info).

Please check: *Quiet mode* during a print (travel moves audibly slower, attribute `max_velocity`), back to *Normal*; the new sensors during a print; auto-off with a low limit.

### Deutsch

Beta. Leisemodus, Sensoren für die aktive Düse und die Druckzeit und ein zuverlässigeres Auto-Aus nach dem Druck. Enthält alles aus 2.5.2. Der Leisemodus steht standardmäßig auf *Normal*, und nichts davon fragt den Drucker zusätzlich ab (einmal die Konfiguration beim Einschalten).

**Leisemodus** (#32, danke donjo3)
- Neue Auswahl *Leisemodus*: **Normal**, **Reduziert** (240 mm/s), **Leise** (170 mm/s). Begrenzt die Höchstgeschwindigkeit (`SET_VELOCITY_LIMIT VELOCITY=…`): Die lauten schnellen Leerfahrten werden langsamer, langsame Fahrten und die Druckgeschwindigkeit bleiben, der Druck dauert also nur wenig länger.
- Bleibt gewählt, bis wieder *Normal* gewählt wird – auch nach einem Neustart des Druckers oder wenn ein G-Code das Limit wieder hochsetzt (dann wird es neu gesetzt, höchstens alle 30 s). *Normal* stellt das eingestellte `max_velocity` des Druckers wieder her.
- Die Geschwindigkeiten beim Kopfwechsel sind feste Konfiguration der Firmware und zur Laufzeit nicht änderbar.

**Neue Sensoren**
- **Aktive Düse Temperatur** (#28, danke lp55): Temperatur der Düse auf dem Schlitten, Attribute `head` und `target`.
- **Druckstart** und **Druckzeit** (#33, danke lp55): Start des laufenden Drucks als Zeitstempel (HA zeigt „vor 2 Stunden“) und bisherige Druckzeit in ganzen Minuten (ohne Pausen). Außerhalb eines Drucks leer, höchstens ein neuer Zustand pro Minute.

**Auto-Aus nach dem Druck**
- Im geschlossenen U1 bleiben die Düsen oft stundenlang bei etwa 30 °C – mit 30 °C als Grenze schaltete der Drucker nie aus. Jetzt ist die Grenze mindestens **35 °C** (gespeicherte 30 °C zählen als 35 °C), und fällt die heißeste Heizung **30 Minuten** lang nicht mehr um 1 °C, gilt die Abkühlung trotzdem als fertig.
- Worauf Auto-Aus wartet, steht einmal im Log (info).

Bitte testen: *Leisemodus* während eines Drucks (Leerfahrten hörbar langsamer, Attribut `max_velocity`), zurück auf *Normal*; die neuen Sensoren im Druck; Auto-Aus mit niedriger Grenze.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.2

Bugfix release for 2.5 – everything from 2.5.0 below.

**Fixed in 2.5.2**
- **Printer switched on but nothing started stayed on**: *Switch off after idle* is now set in **minutes** (before: hours, a stored value is converted, e.g. 2 h → 120 min), so a short time such as 30 min also catches "switched on, but no print". 5 minutes before switching off the notification **Switching off soon** comes with the button **Keep on** (restarts the time); it goes to group 1 regardless of the chosen events, only with more than 10 minutes of idle time.
- **Notifications arrived late** (often only when picking up the phone or opening HA): only error, pause and a few others were sent with high priority – Android held the rest back in Doze. Now every event notification goes out with `priority: high` and `ttl: 0`; iOS *time sensitive* additionally for the queue question and the switch-off warning. The live progress notification stays normal. Tip in the docs: battery optimisation of the companion app.

**Fixed in 2.5.1**
- Switching off with *Shut the printer down before cutting power* on firmware that refuses `machine.shutdown` (e.g. paxx12) wrote a warning to the log at every auto-off; now once per Home Assistant run, then only at debug level. The self test still shows the last result.
- Security update of a development tool (minimatch, only used by the linter – nothing that ships to Home Assistant).
- Tests now run against Home Assistant 2026.10 with Python 3.14 (before: 2026.2); the release workflow no longer reports a failure on the beta branch when a final goes out.

**2.5 – what's new**

**Note when updating**
- The card **no longer reads the Moonraker integration** (#23): values, controls, camera and light come only from this integration (as since 2.0). The card option `prefix` is gone and is ignored in old YAML. If you used the Moonraker integration's camera in the card, set it with `camera:`. You only need the Moonraker integration for its own entities – it polls the printer a second time; the self test now only mentions an entry for the same U1.

**AI camera detection and Moonraker (#22, #23)**
- **AI camera detection** (#22): main switch and the three kinds *spaghetti*, *dirty bed* and *residue*, each with sensitivity *low/high*, in the card's printer settings right below the entangle detection (with a note that the camera checks the print, not the filament path), plus entities: switches, one select per kind and the check windows (1–20 frames, disabled by default). Read in the same printer query as before (no extra request); set with `DEFECT_DETECTION_CONFIG`, stored by the printer like on its touchscreen. Only on firmware that reports `defect_detection` (stock 2.1.2 does). The nozzle check cannot be switched by command – shown only. Service `set_preference` takes the new keys too.
- **The Moonraker integration is no longer read** (#23): the card took a "prefix" from the first Moonraker printer – with another Klipper printer in it (e.g. an Elegoo Neptune), a switched-off U1 could show that printer's state and values, and *Klipper* in the system panel opened its entity. Now values, controls, camera and light come only from this integration; a U1 that is off is simply offline. The card option `prefix` is gone (ignored in old YAML).
- **Self test**: the Moonraker check only looks at entries with the same address as the U1 – such an entry is a note (it polls the printer a second time), others never count.

**Planning and notifications**
- **Start-time picker** instead of the browser's date field (its "Clear" button and small calendar are gone): quick picks *In 1 h · Today 20:00 · Today 22:00 · Tomorrow 07:00 · Right after*, then *Own time* with *today / tomorrow / the day after*, a month calendar and a **clock face like Android's alarm** – hours on a double ring (inside 0–11, outside 12–23), then the minutes; a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5. Above it one line *Start: tomorrow 07:30 (in 9 h 36 min)* with ✕. A time in the past cannot be planned.
- **One bed question when planning**: *Ask at the start time whether the bed is clear* (default) or *The bed is empty now – start at the start time without asking*. The checkbox *Bed is empty and the printer free* is only shown for printing now. A print that ends before the start still leaves its part on the bed – then it asks anyway.
- **Shorter notifications** for planned jobs, e.g. *Box · 07:30: bed clear?*, *Box · 07:30: previous print done – clear the bed*, *Box: start 07:30 missed – start it in the card* (the name is no longer repeated in a second line).
- **Cheap power / PV surplus is experimental**: marked in the options (with a warning), in the print dialog and in the queue. Please check the first starts yourself and best set a latest start.
- **Snapmaker's maintenance guide** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), Chinese page for zh) linked per maintenance item in the card, as the button *Guide* in the *Maintenance due* notification (companion app) and in the description of the to-do list. Only links, nothing copied.

**Start on cheap power or PV surplus (experimental)**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**Notifications per printer (from 2.4.2b1)**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

**Fixed (already in 2.4.2)**
- **Idle shutdown** (#21, thanks Beenay25): a printer switched on outside the card (plug button, app, scene, after a power cut) was switched off again about 15 seconds later with *Switch off after idle* set. The idle clock now only counts while the printer is online.

**Also**
- Compatible with Home Assistant 2026.12: device lookup without the deprecated `async_get_device(identifiers=…)`, short RPC calls without websocket heartbeat (aiohttp 3.14), layer previews dropped strictly least recently used.
- Self test lists the power switch once.
- Clean-up: unused constants and functions, 12 unused card translations, editor label of the old `unlock_controls`; the card editor's *Advanced* section had no English label.

### Deutsch

Bugfix-Version für 2.5 – alles aus 2.5.0 steht unten.

**Behoben in 2.5.2**
- **Eingeschaltet, aber nichts gestartet – der Drucker blieb an**: *Ausschalten nach Leerlauf* wird jetzt in **Minuten** eingestellt (vorher Stunden, ein gespeicherter Wert wird umgerechnet, z. B. 2 h → 120 min), damit fängt eine kurze Zeit wie 30 min auch „eingeschaltet, aber kein Druck“ ab. 5 Minuten vor dem Ausschalten kommt die Benachrichtigung **Wird gleich ausgeschaltet** mit dem Knopf **Anlassen** (startet die Zeit neu); sie geht an Gruppe 1, unabhängig von den gewählten Anlässen, und nur bei mehr als 10 Minuten Leerlaufzeit.
- **Benachrichtigungen kamen spät** (oft erst beim In-die-Hand-Nehmen des Handys oder Öffnen von HA): Nur Fehler, Pause und wenige andere gingen mit hoher Priorität raus – den Rest hielt Android im Doze-Modus zurück. Jetzt gehen alle Ereignis-Benachrichtigungen mit `priority: high` und `ttl: 0` raus; iOS *zeitkritisch* zusätzlich für die Warteschlangen-Frage und die Ausschalt-Warnung. Die Live-Fortschrittsanzeige bleibt normal. Tipp in der Doku: Akku-Optimierung der Companion-App.

**Behoben in 2.5.1**
- Ausschalten mit *Drucker vor dem Abschalten herunterfahren* bei Firmware, die `machine.shutdown` ablehnt (z. B. paxx12), schrieb bei jedem automatischen Ausschalten eine Warnung ins Log; jetzt einmal je Home-Assistant-Lauf, danach nur noch auf Debug-Ebene. Der Selbsttest zeigt das letzte Ergebnis weiterhin.
- Sicherheitsupdate eines Entwicklungswerkzeugs (minimatch, nur vom Linter genutzt – nichts davon landet in Home Assistant).
- Die Tests laufen jetzt gegen Home Assistant 2026.10 mit Python 3.14 (vorher 2026.2); der Release-Ablauf meldet beim Final keinen Fehler mehr auf dem Beta-Zweig.

**2.5 – das ist neu**

**Hinweis beim Update**
- Die Karte **liest die Moonraker-Integration nicht mehr** (#23): Werte, Steuerung, Kamera und Licht kommen nur noch aus dieser Integration (wie seit 2.0). Die Kartenoption `prefix` entfällt und wird in altem YAML ignoriert. Wer die Kamera der Moonraker-Integration in der Karte genutzt hat, setzt sie mit `camera:`. Die Moonraker-Integration brauchst du nur noch für ihre eigenen Entitäten – sie fragt den Drucker ein zweites Mal ab; der Selbsttest erwähnt nur noch einen Eintrag für denselben U1.

**KI-Kamera-Erkennung und Moonraker (#22, #23)**
- **KI-Kamera-Erkennung** (#22): Hauptschalter und die drei Arten *Spaghetti*, *verschmutztes Bett* und *Rückstände*, je mit Empfindlichkeit *niedrig/hoch*, in den Druckereinstellungen der Karte direkt unter der Verhedderungs-Erkennung (mit Hinweis, dass die Kamera den Druck prüft, nicht den Filamentweg), dazu Entitäten: Schalter, je Art eine Auswahl und die Prüffenster (1–20 Bilder, standardmäßig deaktiviert). Gelesen in derselben Druckerabfrage wie bisher (keine zusätzliche Anfrage); gesetzt mit `DEFECT_DETECTION_CONFIG`, der Drucker speichert sie wie am Touchscreen. Nur bei Firmware, die `defect_detection` meldet (Stock 2.1.2 tut das). Die Düsenerkennung lässt sich per Befehl nicht schalten – nur Anzeige. Der Dienst `set_preference` kennt die neuen Schlüssel ebenfalls.
- **Die Moonraker-Integration wird nicht mehr gelesen** (#23): Die Karte nahm einen „Präfix“ vom ersten Moonraker-Drucker – mit einem anderen Klipper-Drucker darin (z. B. Elegoo Neptune) konnte ein ausgeschalteter U1 dessen Zustand und Werte zeigen, und *Klipper* im Systembereich öffnete dessen Entität. Jetzt kommen Werte, Steuerung, Kamera und Licht nur noch aus dieser Integration; ein ausgeschalteter U1 ist einfach offline. Die Kartenoption `prefix` entfällt (in altem YAML ignoriert).
- **Selbsttest**: Die Moonraker-Prüfung betrachtet nur Einträge mit derselben Adresse wie der U1 – so ein Eintrag ist ein Hinweis (er fragt den Drucker ein zweites Mal ab), andere zählen nie.

**Planen und Benachrichtigungen**
- **Startzeit-Auswahl** statt des Datumsfelds des Browsers (kein „Leeren“ und kein kleiner Kalender mehr): Schnellwahl *In 1 Std. · Heute 20:00 · Heute 22:00 · Morgen 07:00 · Direkt danach*, dann *Eigene Zeit* mit *heute / morgen / übermorgen*, einem Monatskalender und einem **Zifferblatt wie beim Android-Wecker** – Stunden auf einem Doppelring (innen 0–11, außen 12–23), danach die Minuten; Antippen rastet auf 5 Minuten, Ziehen ist minutengenau, Tastatur ±1 / ±5. Darüber eine Zeile *Start: morgen 07:30 (in 9 h 36 min)* mit ✕. Eine Zeit in der Vergangenheit lässt sich nicht planen.
- **Nur eine Bett-Frage beim Planen**: *Zur Startzeit fragen, ob das Druckbett frei ist* (Standard) oder *Druckbett ist jetzt leer – zur Startzeit ohne Rückfrage starten*. Das Häkchen *Druckbett ist leer und der Drucker frei* gibt es nur noch beim direkten Drucken. Endet vor dem Start ein anderer Druck, liegt sein Teil noch auf dem Bett – dann wird trotzdem gefragt.
- **Kürzere Benachrichtigungen** für geplante Aufträge, z. B. *Box · 07:30: Druckbett frei?*, *Box · 07:30: Vorheriger Druck fertig – Bett räumen*, *Box: Start 07:30 verpasst – in der Karte starten* (der Name steht nicht mehr doppelt in einer zweiten Zeile).
- **Günstiger Strom / PV-Überschuss ist experimentell**: markiert in den Optionen (mit Warnung), im Druckdialog und in der Warteschlange. Bitte die ersten Starts selbst prüfen und am besten einen spätesten Start setzen.
- **Snapmakers Wartungsanleitung** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), für zh die chinesische Seite) verlinkt je Wartungspunkt in der Karte, als Knopf *Anleitung* in der Benachrichtigung *Wartung fällig* (Companion-App) und in der Beschreibung der Aufgabenliste. Nur Links, nichts kopiert.

**Starten bei günstigem Strom oder PV-Überschuss (experimentell)**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Benachrichtigungen je Drucker (aus 2.4.2b1)**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

**Behoben (schon in 2.4.2)**
- **Abschalten bei Leerlauf** (#21, danke Beenay25): Ein außerhalb der Karte eingeschalteter Drucker (Knopf am Zwischenstecker, App, Szene, nach Stromausfall) wurde mit *Ausschalten nach Leerlauf* nach etwa 15 Sekunden wieder ausgeschaltet. Die Leerlauf-Uhr zählt jetzt nur, solange der Drucker online ist.

**Außerdem**
- Kompatibel mit Home Assistant 2026.12: Gerätesuche ohne das veraltete `async_get_device(identifiers=…)`, kurze RPC-Aufrufe ohne Websocket-Heartbeat (aiohttp 3.14), Ebenenvorschauen werden streng nach letzter Nutzung verworfen.
- Der Selbsttest zeigt den Netzschalter nur noch einmal.
- Aufgeräumt: ungenutzte Konstanten und Funktionen, 12 ungenutzte Übersetzungen der Karte, Editor-Beschriftung des alten `unlock_controls`; dem Bereich *Erweitert* im Karten-Editor fehlte die englische Beschriftung.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.1

Bugfix release for 2.5 – everything from 2.5.0 below.

**Fixed in 2.5.1**
- Switching off with *Shut the printer down before cutting power* on firmware that refuses `machine.shutdown` (e.g. paxx12) wrote a warning to the log at every auto-off; now once per Home Assistant run, then only at debug level. The self test still shows the last result.
- Security update of a development tool (minimatch, only used by the linter – nothing that ships to Home Assistant).
- Tests now run against Home Assistant 2026.10 with Python 3.14 (before: 2026.2); the release workflow no longer reports a failure on the beta branch when a final goes out.

**2.5 – what's new**

**Note when updating**
- The card **no longer reads the Moonraker integration** (#23): values, controls, camera and light come only from this integration (as since 2.0). The card option `prefix` is gone and is ignored in old YAML. If you used the Moonraker integration's camera in the card, set it with `camera:`. You only need the Moonraker integration for its own entities – it polls the printer a second time; the self test now only mentions an entry for the same U1.

**AI camera detection and Moonraker (#22, #23)**
- **AI camera detection** (#22): main switch and the three kinds *spaghetti*, *dirty bed* and *residue*, each with sensitivity *low/high*, in the card's printer settings right below the entangle detection (with a note that the camera checks the print, not the filament path), plus entities: switches, one select per kind and the check windows (1–20 frames, disabled by default). Read in the same printer query as before (no extra request); set with `DEFECT_DETECTION_CONFIG`, stored by the printer like on its touchscreen. Only on firmware that reports `defect_detection` (stock 2.1.2 does). The nozzle check cannot be switched by command – shown only. Service `set_preference` takes the new keys too.
- **The Moonraker integration is no longer read** (#23): the card took a "prefix" from the first Moonraker printer – with another Klipper printer in it (e.g. an Elegoo Neptune), a switched-off U1 could show that printer's state and values, and *Klipper* in the system panel opened its entity. Now values, controls, camera and light come only from this integration; a U1 that is off is simply offline. The card option `prefix` is gone (ignored in old YAML).
- **Self test**: the Moonraker check only looks at entries with the same address as the U1 – such an entry is a note (it polls the printer a second time), others never count.

**Planning and notifications**
- **Start-time picker** instead of the browser's date field (its "Clear" button and small calendar are gone): quick picks *In 1 h · Today 20:00 · Today 22:00 · Tomorrow 07:00 · Right after*, then *Own time* with *today / tomorrow / the day after*, a month calendar and a **clock face like Android's alarm** – hours on a double ring (inside 0–11, outside 12–23), then the minutes; a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5. Above it one line *Start: tomorrow 07:30 (in 9 h 36 min)* with ✕. A time in the past cannot be planned.
- **One bed question when planning**: *Ask at the start time whether the bed is clear* (default) or *The bed is empty now – start at the start time without asking*. The checkbox *Bed is empty and the printer free* is only shown for printing now. A print that ends before the start still leaves its part on the bed – then it asks anyway.
- **Shorter notifications** for planned jobs, e.g. *Box · 07:30: bed clear?*, *Box · 07:30: previous print done – clear the bed*, *Box: start 07:30 missed – start it in the card* (the name is no longer repeated in a second line).
- **Cheap power / PV surplus is experimental**: marked in the options (with a warning), in the print dialog and in the queue. Please check the first starts yourself and best set a latest start.
- **Snapmaker's maintenance guide** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), Chinese page for zh) linked per maintenance item in the card, as the button *Guide* in the *Maintenance due* notification (companion app) and in the description of the to-do list. Only links, nothing copied.

**Start on cheap power or PV surplus (experimental)**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**Notifications per printer (from 2.4.2b1)**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

**Fixed (already in 2.4.2)**
- **Idle shutdown** (#21, thanks Beenay25): a printer switched on outside the card (plug button, app, scene, after a power cut) was switched off again about 15 seconds later with *Switch off after idle* set. The idle clock now only counts while the printer is online.

**Also**
- Compatible with Home Assistant 2026.12: device lookup without the deprecated `async_get_device(identifiers=…)`, short RPC calls without websocket heartbeat (aiohttp 3.14), layer previews dropped strictly least recently used.
- Self test lists the power switch once.
- Clean-up: unused constants and functions, 12 unused card translations, editor label of the old `unlock_controls`; the card editor's *Advanced* section had no English label.

### Deutsch

Bugfix-Version für 2.5 – alles aus 2.5.0 steht unten.

**Behoben in 2.5.1**
- Ausschalten mit *Drucker vor dem Abschalten herunterfahren* bei Firmware, die `machine.shutdown` ablehnt (z. B. paxx12), schrieb bei jedem automatischen Ausschalten eine Warnung ins Log; jetzt einmal je Home-Assistant-Lauf, danach nur noch auf Debug-Ebene. Der Selbsttest zeigt das letzte Ergebnis weiterhin.
- Sicherheitsupdate eines Entwicklungswerkzeugs (minimatch, nur vom Linter genutzt – nichts davon landet in Home Assistant).
- Die Tests laufen jetzt gegen Home Assistant 2026.10 mit Python 3.14 (vorher 2026.2); der Release-Ablauf meldet beim Final keinen Fehler mehr auf dem Beta-Zweig.

**2.5 – das ist neu**

**Hinweis beim Update**
- Die Karte **liest die Moonraker-Integration nicht mehr** (#23): Werte, Steuerung, Kamera und Licht kommen nur noch aus dieser Integration (wie seit 2.0). Die Kartenoption `prefix` entfällt und wird in altem YAML ignoriert. Wer die Kamera der Moonraker-Integration in der Karte genutzt hat, setzt sie mit `camera:`. Die Moonraker-Integration brauchst du nur noch für ihre eigenen Entitäten – sie fragt den Drucker ein zweites Mal ab; der Selbsttest erwähnt nur noch einen Eintrag für denselben U1.

**KI-Kamera-Erkennung und Moonraker (#22, #23)**
- **KI-Kamera-Erkennung** (#22): Hauptschalter und die drei Arten *Spaghetti*, *verschmutztes Bett* und *Rückstände*, je mit Empfindlichkeit *niedrig/hoch*, in den Druckereinstellungen der Karte direkt unter der Verhedderungs-Erkennung (mit Hinweis, dass die Kamera den Druck prüft, nicht den Filamentweg), dazu Entitäten: Schalter, je Art eine Auswahl und die Prüffenster (1–20 Bilder, standardmäßig deaktiviert). Gelesen in derselben Druckerabfrage wie bisher (keine zusätzliche Anfrage); gesetzt mit `DEFECT_DETECTION_CONFIG`, der Drucker speichert sie wie am Touchscreen. Nur bei Firmware, die `defect_detection` meldet (Stock 2.1.2 tut das). Die Düsenerkennung lässt sich per Befehl nicht schalten – nur Anzeige. Der Dienst `set_preference` kennt die neuen Schlüssel ebenfalls.
- **Die Moonraker-Integration wird nicht mehr gelesen** (#23): Die Karte nahm einen „Präfix“ vom ersten Moonraker-Drucker – mit einem anderen Klipper-Drucker darin (z. B. Elegoo Neptune) konnte ein ausgeschalteter U1 dessen Zustand und Werte zeigen, und *Klipper* im Systembereich öffnete dessen Entität. Jetzt kommen Werte, Steuerung, Kamera und Licht nur noch aus dieser Integration; ein ausgeschalteter U1 ist einfach offline. Die Kartenoption `prefix` entfällt (in altem YAML ignoriert).
- **Selbsttest**: Die Moonraker-Prüfung betrachtet nur Einträge mit derselben Adresse wie der U1 – so ein Eintrag ist ein Hinweis (er fragt den Drucker ein zweites Mal ab), andere zählen nie.

**Planen und Benachrichtigungen**
- **Startzeit-Auswahl** statt des Datumsfelds des Browsers (kein „Leeren“ und kein kleiner Kalender mehr): Schnellwahl *In 1 Std. · Heute 20:00 · Heute 22:00 · Morgen 07:00 · Direkt danach*, dann *Eigene Zeit* mit *heute / morgen / übermorgen*, einem Monatskalender und einem **Zifferblatt wie beim Android-Wecker** – Stunden auf einem Doppelring (innen 0–11, außen 12–23), danach die Minuten; Antippen rastet auf 5 Minuten, Ziehen ist minutengenau, Tastatur ±1 / ±5. Darüber eine Zeile *Start: morgen 07:30 (in 9 h 36 min)* mit ✕. Eine Zeit in der Vergangenheit lässt sich nicht planen.
- **Nur eine Bett-Frage beim Planen**: *Zur Startzeit fragen, ob das Druckbett frei ist* (Standard) oder *Druckbett ist jetzt leer – zur Startzeit ohne Rückfrage starten*. Das Häkchen *Druckbett ist leer und der Drucker frei* gibt es nur noch beim direkten Drucken. Endet vor dem Start ein anderer Druck, liegt sein Teil noch auf dem Bett – dann wird trotzdem gefragt.
- **Kürzere Benachrichtigungen** für geplante Aufträge, z. B. *Box · 07:30: Druckbett frei?*, *Box · 07:30: Vorheriger Druck fertig – Bett räumen*, *Box: Start 07:30 verpasst – in der Karte starten* (der Name steht nicht mehr doppelt in einer zweiten Zeile).
- **Günstiger Strom / PV-Überschuss ist experimentell**: markiert in den Optionen (mit Warnung), im Druckdialog und in der Warteschlange. Bitte die ersten Starts selbst prüfen und am besten einen spätesten Start setzen.
- **Snapmakers Wartungsanleitung** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), für zh die chinesische Seite) verlinkt je Wartungspunkt in der Karte, als Knopf *Anleitung* in der Benachrichtigung *Wartung fällig* (Companion-App) und in der Beschreibung der Aufgabenliste. Nur Links, nichts kopiert.

**Starten bei günstigem Strom oder PV-Überschuss (experimentell)**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Benachrichtigungen je Drucker (aus 2.4.2b1)**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

**Behoben (schon in 2.4.2)**
- **Abschalten bei Leerlauf** (#21, danke Beenay25): Ein außerhalb der Karte eingeschalteter Drucker (Knopf am Zwischenstecker, App, Szene, nach Stromausfall) wurde mit *Ausschalten nach Leerlauf* nach etwa 15 Sekunden wieder ausgeschaltet. Die Leerlauf-Uhr zählt jetzt nur, solange der Drucker online ist.

**Außerdem**
- Kompatibel mit Home Assistant 2026.12: Gerätesuche ohne das veraltete `async_get_device(identifiers=…)`, kurze RPC-Aufrufe ohne Websocket-Heartbeat (aiohttp 3.14), Ebenenvorschauen werden streng nach letzter Nutzung verworfen.
- Der Selbsttest zeigt den Netzschalter nur noch einmal.
- Aufgeräumt: ungenutzte Konstanten und Funktionen, 12 ungenutzte Übersetzungen der Karte, Editor-Beschriftung des alten `unlock_controls`; dem Bereich *Erweitert* im Karten-Editor fehlte die englische Beschriftung.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.0

Planning a print gets its own start-time picker and can wait for cheap power or PV surplus (experimental), Assist answers more questions, prints show up in a calendar, the material statistics per year, the camera's AI detection can be switched in the card – and the card no longer reads the Moonraker integration. Every new option is off by default and nothing polls the printer more often. Tested with Home Assistant 2026.12. Thanks bggsolar (#22, #23), Beenay25 (#21) and bemble (#20) for the reports.

**Note when updating**
- The card **no longer reads the Moonraker integration** (#23): values, controls, camera and light come only from this integration (as since 2.0). The card option `prefix` is gone and is ignored in old YAML. If you used the Moonraker integration's camera in the card, set it with `camera:`. You only need the Moonraker integration for its own entities – it polls the printer a second time; the self test now only mentions an entry for the same U1.

**AI camera detection and Moonraker (#22, #23)**
- **AI camera detection** (#22): main switch and the three kinds *spaghetti*, *dirty bed* and *residue*, each with sensitivity *low/high*, in the card's printer settings right below the entangle detection (with a note that the camera checks the print, not the filament path), plus entities: switches, one select per kind and the check windows (1–20 frames, disabled by default). Read in the same printer query as before (no extra request); set with `DEFECT_DETECTION_CONFIG`, stored by the printer like on its touchscreen. Only on firmware that reports `defect_detection` (stock 2.1.2 does). The nozzle check cannot be switched by command – shown only. Service `set_preference` takes the new keys too.
- **The Moonraker integration is no longer read** (#23): the card took a "prefix" from the first Moonraker printer – with another Klipper printer in it (e.g. an Elegoo Neptune), a switched-off U1 could show that printer's state and values, and *Klipper* in the system panel opened its entity. Now values, controls, camera and light come only from this integration; a U1 that is off is simply offline. The card option `prefix` is gone (ignored in old YAML).
- **Self test**: the Moonraker check only looks at entries with the same address as the U1 – such an entry is a note (it polls the printer a second time), others never count.

**Planning and notifications**
- **Start-time picker** instead of the browser's date field (its "Clear" button and small calendar are gone): quick picks *In 1 h · Today 20:00 · Today 22:00 · Tomorrow 07:00 · Right after*, then *Own time* with *today / tomorrow / the day after*, a month calendar and a **clock face like Android's alarm** – hours on a double ring (inside 0–11, outside 12–23), then the minutes; a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5. Above it one line *Start: tomorrow 07:30 (in 9 h 36 min)* with ✕. A time in the past cannot be planned.
- **One bed question when planning**: *Ask at the start time whether the bed is clear* (default) or *The bed is empty now – start at the start time without asking*. The checkbox *Bed is empty and the printer free* is only shown for printing now. A print that ends before the start still leaves its part on the bed – then it asks anyway.
- **Shorter notifications** for planned jobs, e.g. *Box · 07:30: bed clear?*, *Box · 07:30: previous print done – clear the bed*, *Box: start 07:30 missed – start it in the card* (the name is no longer repeated in a second line).
- **Cheap power / PV surplus is experimental**: marked in the options (with a warning), in the print dialog and in the queue. Please check the first starts yourself and best set a latest start.
- **Snapmaker's maintenance guide** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), Chinese page for zh) linked per maintenance item in the card, as the button *Guide* in the *Maintenance due* notification (companion app) and in the description of the to-do list. Only links, nothing copied.

**Start on cheap power or PV surplus (experimental)**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**Notifications per printer (from 2.4.2b1)**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

**Fixed (already in 2.4.2)**
- **Idle shutdown** (#21, thanks Beenay25): a printer switched on outside the card (plug button, app, scene, after a power cut) was switched off again about 15 seconds later with *Switch off after idle* set. The idle clock now only counts while the printer is online.

**Also**
- Compatible with Home Assistant 2026.12: device lookup without the deprecated `async_get_device(identifiers=…)`, short RPC calls without websocket heartbeat (aiohttp 3.14), layer previews dropped strictly least recently used.
- Self test lists the power switch once.
- Clean-up: unused constants and functions, 12 unused card translations, editor label of the old `unlock_controls`; the card editor's *Advanced* section had no English label.

### Deutsch

Das Planen eines Drucks bekommt eine eigene Startzeit-Auswahl und kann auf günstigen Strom oder PV-Überschuss warten (experimentell), Assist beantwortet mehr Fragen, Drucke erscheinen im Kalender, die Materialstatistik gibt es je Jahr, die KI-Erkennung der Kamera lässt sich in der Karte schalten – und die Karte liest die Moonraker-Integration nicht mehr. Jede neue Option ist standardmäßig aus, und nichts fragt den Drucker öfter ab. Getestet mit Home Assistant 2026.12. Danke an bggsolar (#22, #23), Beenay25 (#21) und bemble (#20) für die Meldungen.

**Hinweis beim Update**
- Die Karte **liest die Moonraker-Integration nicht mehr** (#23): Werte, Steuerung, Kamera und Licht kommen nur noch aus dieser Integration (wie seit 2.0). Die Kartenoption `prefix` entfällt und wird in altem YAML ignoriert. Wer die Kamera der Moonraker-Integration in der Karte genutzt hat, setzt sie mit `camera:`. Die Moonraker-Integration brauchst du nur noch für ihre eigenen Entitäten – sie fragt den Drucker ein zweites Mal ab; der Selbsttest erwähnt nur noch einen Eintrag für denselben U1.

**KI-Kamera-Erkennung und Moonraker (#22, #23)**
- **KI-Kamera-Erkennung** (#22): Hauptschalter und die drei Arten *Spaghetti*, *verschmutztes Bett* und *Rückstände*, je mit Empfindlichkeit *niedrig/hoch*, in den Druckereinstellungen der Karte direkt unter der Verhedderungs-Erkennung (mit Hinweis, dass die Kamera den Druck prüft, nicht den Filamentweg), dazu Entitäten: Schalter, je Art eine Auswahl und die Prüffenster (1–20 Bilder, standardmäßig deaktiviert). Gelesen in derselben Druckerabfrage wie bisher (keine zusätzliche Anfrage); gesetzt mit `DEFECT_DETECTION_CONFIG`, der Drucker speichert sie wie am Touchscreen. Nur bei Firmware, die `defect_detection` meldet (Stock 2.1.2 tut das). Die Düsenerkennung lässt sich per Befehl nicht schalten – nur Anzeige. Der Dienst `set_preference` kennt die neuen Schlüssel ebenfalls.
- **Die Moonraker-Integration wird nicht mehr gelesen** (#23): Die Karte nahm einen „Präfix“ vom ersten Moonraker-Drucker – mit einem anderen Klipper-Drucker darin (z. B. Elegoo Neptune) konnte ein ausgeschalteter U1 dessen Zustand und Werte zeigen, und *Klipper* im Systembereich öffnete dessen Entität. Jetzt kommen Werte, Steuerung, Kamera und Licht nur noch aus dieser Integration; ein ausgeschalteter U1 ist einfach offline. Die Kartenoption `prefix` entfällt (in altem YAML ignoriert).
- **Selbsttest**: Die Moonraker-Prüfung betrachtet nur Einträge mit derselben Adresse wie der U1 – so ein Eintrag ist ein Hinweis (er fragt den Drucker ein zweites Mal ab), andere zählen nie.

**Planen und Benachrichtigungen**
- **Startzeit-Auswahl** statt des Datumsfelds des Browsers (kein „Leeren“ und kein kleiner Kalender mehr): Schnellwahl *In 1 Std. · Heute 20:00 · Heute 22:00 · Morgen 07:00 · Direkt danach*, dann *Eigene Zeit* mit *heute / morgen / übermorgen*, einem Monatskalender und einem **Zifferblatt wie beim Android-Wecker** – Stunden auf einem Doppelring (innen 0–11, außen 12–23), danach die Minuten; Antippen rastet auf 5 Minuten, Ziehen ist minutengenau, Tastatur ±1 / ±5. Darüber eine Zeile *Start: morgen 07:30 (in 9 h 36 min)* mit ✕. Eine Zeit in der Vergangenheit lässt sich nicht planen.
- **Nur eine Bett-Frage beim Planen**: *Zur Startzeit fragen, ob das Druckbett frei ist* (Standard) oder *Druckbett ist jetzt leer – zur Startzeit ohne Rückfrage starten*. Das Häkchen *Druckbett ist leer und der Drucker frei* gibt es nur noch beim direkten Drucken. Endet vor dem Start ein anderer Druck, liegt sein Teil noch auf dem Bett – dann wird trotzdem gefragt.
- **Kürzere Benachrichtigungen** für geplante Aufträge, z. B. *Box · 07:30: Druckbett frei?*, *Box · 07:30: Vorheriger Druck fertig – Bett räumen*, *Box: Start 07:30 verpasst – in der Karte starten* (der Name steht nicht mehr doppelt in einer zweiten Zeile).
- **Günstiger Strom / PV-Überschuss ist experimentell**: markiert in den Optionen (mit Warnung), im Druckdialog und in der Warteschlange. Bitte die ersten Starts selbst prüfen und am besten einen spätesten Start setzen.
- **Snapmakers Wartungsanleitung** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), für zh die chinesische Seite) verlinkt je Wartungspunkt in der Karte, als Knopf *Anleitung* in der Benachrichtigung *Wartung fällig* (Companion-App) und in der Beschreibung der Aufgabenliste. Nur Links, nichts kopiert.

**Starten bei günstigem Strom oder PV-Überschuss (experimentell)**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Benachrichtigungen je Drucker (aus 2.4.2b1)**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

**Behoben (schon in 2.4.2)**
- **Abschalten bei Leerlauf** (#21, danke Beenay25): Ein außerhalb der Karte eingeschalteter Drucker (Knopf am Zwischenstecker, App, Szene, nach Stromausfall) wurde mit *Ausschalten nach Leerlauf* nach etwa 15 Sekunden wieder ausgeschaltet. Die Leerlauf-Uhr zählt jetzt nur, solange der Drucker online ist.

**Außerdem**
- Kompatibel mit Home Assistant 2026.12: Gerätesuche ohne das veraltete `async_get_device(identifiers=…)`, kurze RPC-Aufrufe ohne Websocket-Heartbeat (aiohttp 3.14), Ebenenvorschauen werden streng nach letzter Nutzung verworfen.
- Der Selbsttest zeigt den Netzschalter nur noch einmal.
- Aufgeräumt: ungenutzte Konstanten und Funktionen, 12 ungenutzte Übersetzungen der Karte, Editor-Beschriftung des alten `unlock_controls`; dem Bereich *Erweitert* im Karten-Editor fehlte die englische Beschriftung.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.0b3

Beta. Two issues: the camera's AI detection in the card (#22) and no more mix-up with another Klipper printer in the Moonraker integration (#23, the card no longer reads that integration at all). Includes 2.5.0b2, 2.5.0b1, 2.4.2b1 and the fix from 2.4.2. Thanks bggsolar for both reports.

**New in 2.5.0b3**
- **AI camera detection** (#22): main switch and the three kinds *spaghetti*, *dirty bed* and *residue*, each with sensitivity *low/high*, in the card's printer settings right below the entangle detection (with a note that the camera checks the print, not the filament path), plus entities: switches, one select per kind and the check windows (1–20 frames, disabled by default). Read in the same printer query as before (no extra request); set with `DEFECT_DETECTION_CONFIG`, stored by the printer like on its touchscreen. Only on firmware that reports `defect_detection` (stock 2.1.2 does). The nozzle check cannot be switched by command – shown only. Service `set_preference` takes the new keys too.
- **The Moonraker integration is no longer read** (#23): the card took a "prefix" from the first Moonraker printer – with another Klipper printer in it (e.g. an Elegoo Neptune), a switched-off U1 could show that printer's state and values, and *Klipper* in the system panel opened its entity. Now values, controls, camera and light come only from this integration; a U1 that is off is simply offline. The card option `prefix` is gone (ignored in old YAML).
- **Self test**: the Moonraker check only looks at entries with the same address as the U1 – such an entry is a note (it polls the printer a second time), others never count.

**New in 2.5.0b2**
- **Start-time picker** instead of the browser's date field (its "Clear" button and small calendar are gone): quick picks *In 1 h · Today 20:00 · Today 22:00 · Tomorrow 07:00 · Right after*, then *Own time* with *today / tomorrow / the day after*, a month calendar and a **clock face like Android's alarm** – hours on a double ring (inside 0–11, outside 12–23), then the minutes; a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5. Above it one line *Start: tomorrow 07:30 (in 9 h 36 min)* with ✕. A time in the past cannot be planned.
- **One bed question when planning**: *Ask at the start time whether the bed is clear* (default) or *The bed is empty now – start at the start time without asking*. The checkbox *Bed is empty and the printer free* is only shown for printing now. A print that ends before the start still leaves its part on the bed – then it asks anyway.
- **Shorter notifications** for planned jobs, e.g. *Box · 07:30: bed clear?*, *Box · 07:30: previous print done – clear the bed*, *Box: start 07:30 missed – start it in the card* (the name is no longer repeated in a second line).
- **Cheap power / PV surplus is experimental**: marked in the options (with a warning), in the print dialog and in the queue. Please check the first starts yourself and best set a latest start.
- **Snapmaker's maintenance guide** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), Chinese page for zh) linked per maintenance item in the card, as the button *Guide* in the *Maintenance due* notification (companion app) and in the description of the to-do list. Only links, nothing copied.

**Start on cheap power or PV surplus (experimental)**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**From 2.4.2b1**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

**Fixed in 2.4.2**
- **Idle shutdown** (#21, thanks Beenay25): a printer switched on outside the card (plug button, app, scene, after a power cut) was switched off again about 15 seconds later with *Switch off after idle* set. The idle clock now only counts while the printer is online.

Please check: AI detection in the card (switch, kinds, sensitivity) against the touchscreen; card with the U1 switched off and another printer in the Moonraker integration; self test. From 2.5.0b2: start-time picker, bed question, push texts, guide links.

### Deutsch

Beta. Zwei Issues: die KI-Erkennung der Kamera in der Karte (#22) und keine Verwechslung mehr mit einem anderen Klipper-Drucker in der Moonraker-Integration (#23, die Karte liest diese Integration gar nicht mehr). Enthält 2.5.0b2, 2.5.0b1, 2.4.2b1 und den Fix aus 2.4.2. Danke an bggsolar für beide Meldungen.

**Neu in 2.5.0b3**
- **KI-Kamera-Erkennung** (#22): Hauptschalter und die drei Arten *Spaghetti*, *verschmutztes Bett* und *Rückstände*, je mit Empfindlichkeit *niedrig/hoch*, in den Druckereinstellungen der Karte direkt unter der Verhedderungs-Erkennung (mit Hinweis, dass die Kamera den Druck prüft, nicht den Filamentweg), dazu Entitäten: Schalter, je Art eine Auswahl und die Prüffenster (1–20 Bilder, standardmäßig deaktiviert). Gelesen in derselben Druckerabfrage wie bisher (keine zusätzliche Anfrage); gesetzt mit `DEFECT_DETECTION_CONFIG`, der Drucker speichert sie wie am Touchscreen. Nur bei Firmware, die `defect_detection` meldet (Stock 2.1.2 tut das). Die Düsenerkennung lässt sich per Befehl nicht schalten – nur Anzeige. Der Dienst `set_preference` kennt die neuen Schlüssel ebenfalls.
- **Die Moonraker-Integration wird nicht mehr gelesen** (#23): Die Karte nahm einen „Präfix“ vom ersten Moonraker-Drucker – mit einem anderen Klipper-Drucker darin (z. B. Elegoo Neptune) konnte ein ausgeschalteter U1 dessen Zustand und Werte zeigen, und *Klipper* im Systembereich öffnete dessen Entität. Jetzt kommen Werte, Steuerung, Kamera und Licht nur noch aus dieser Integration; ein ausgeschalteter U1 ist einfach offline. Die Kartenoption `prefix` entfällt (in altem YAML ignoriert).
- **Selbsttest**: Die Moonraker-Prüfung betrachtet nur Einträge mit derselben Adresse wie der U1 – so ein Eintrag ist ein Hinweis (er fragt den Drucker ein zweites Mal ab), andere zählen nie.

**Neu in 2.5.0b2**
- **Startzeit-Auswahl** statt des Datumsfelds des Browsers (kein „Leeren“ und kein kleiner Kalender mehr): Schnellwahl *In 1 Std. · Heute 20:00 · Heute 22:00 · Morgen 07:00 · Direkt danach*, dann *Eigene Zeit* mit *heute / morgen / übermorgen*, einem Monatskalender und einem **Zifferblatt wie beim Android-Wecker** – Stunden auf einem Doppelring (innen 0–11, außen 12–23), danach die Minuten; Antippen rastet auf 5 Minuten, Ziehen ist minutengenau, Tastatur ±1 / ±5. Darüber eine Zeile *Start: morgen 07:30 (in 9 h 36 min)* mit ✕. Eine Zeit in der Vergangenheit lässt sich nicht planen.
- **Nur eine Bett-Frage beim Planen**: *Zur Startzeit fragen, ob das Druckbett frei ist* (Standard) oder *Druckbett ist jetzt leer – zur Startzeit ohne Rückfrage starten*. Das Häkchen *Druckbett ist leer und der Drucker frei* gibt es nur noch beim direkten Drucken. Endet vor dem Start ein anderer Druck, liegt sein Teil noch auf dem Bett – dann wird trotzdem gefragt.
- **Kürzere Benachrichtigungen** für geplante Aufträge, z. B. *Box · 07:30: Druckbett frei?*, *Box · 07:30: Vorheriger Druck fertig – Bett räumen*, *Box: Start 07:30 verpasst – in der Karte starten* (der Name steht nicht mehr doppelt in einer zweiten Zeile).
- **Günstiger Strom / PV-Überschuss ist experimentell**: markiert in den Optionen (mit Warnung), im Druckdialog und in der Warteschlange. Bitte die ersten Starts selbst prüfen und am besten einen spätesten Start setzen.
- **Snapmakers Wartungsanleitung** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), für zh die chinesische Seite) verlinkt je Wartungspunkt in der Karte, als Knopf *Anleitung* in der Benachrichtigung *Wartung fällig* (Companion-App) und in der Beschreibung der Aufgabenliste. Nur Links, nichts kopiert.

**Starten bei günstigem Strom oder PV-Überschuss (experimentell)**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Aus 2.4.2b1**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

**Behoben in 2.4.2**
- **Abschalten bei Leerlauf** (#21, danke Beenay25): Ein außerhalb der Karte eingeschalteter Drucker (Knopf am Zwischenstecker, App, Szene, nach Stromausfall) wurde mit *Ausschalten nach Leerlauf* nach etwa 15 Sekunden wieder ausgeschaltet. Die Leerlauf-Uhr zählt jetzt nur, solange der Drucker online ist.

Bitte prüfen: KI-Erkennung in der Karte (Schalter, Arten, Empfindlichkeit) gegen den Touchscreen; Karte bei ausgeschaltetem U1 mit einem anderen Drucker in der Moonraker-Integration; Selbsttest. Aus 2.5.0b2: Startzeit-Auswahl, Bett-Frage, Push-Texte, Anleitungs-Links.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.0b2

Beta. A new start-time picker, one bed question when planning, shorter queue notifications, cheap power / PV surplus marked as experimental and Snapmaker's maintenance guide linked. Includes 2.5.0b1, 2.4.2b1 and the fix from 2.4.2. Every new option is off by default and none of it adds requests to the printer.

**New in 2.5.0b2**
- **Start-time picker** instead of the browser's date field (its "Clear" button and small calendar are gone): quick picks *In 1 h · Today 20:00 · Today 22:00 · Tomorrow 07:00 · Right after*, then *Own time* with *today / tomorrow / the day after*, a month calendar and a **clock face like Android's alarm** – hours on a double ring (inside 0–11, outside 12–23), then the minutes; a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5. Above it one line *Start: tomorrow 07:30 (in 9 h 36 min)* with ✕. A time in the past cannot be planned.
- **One bed question when planning**: *Ask at the start time whether the bed is clear* (default) or *The bed is empty now – start at the start time without asking*. The checkbox *Bed is empty and the printer free* is only shown for printing now. A print that ends before the start still leaves its part on the bed – then it asks anyway.
- **Shorter notifications** for planned jobs, e.g. *Box · 07:30: bed clear?*, *Box · 07:30: previous print done – clear the bed*, *Box: start 07:30 missed – start it in the card* (the name is no longer repeated in a second line).
- **Cheap power / PV surplus is experimental**: marked in the options (with a warning), in the print dialog and in the queue. Please check the first starts yourself and best set a latest start.
- **Snapmaker's maintenance guide** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), Chinese page for zh) linked per maintenance item in the card, as the button *Guide* in the *Maintenance due* notification (companion app) and in the description of the to-do list. Only links, nothing copied.

**Start on cheap power or PV surplus (experimental)**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**From 2.4.2b1**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

**Fixed in 2.4.2**
- **Idle shutdown** (#21, thanks Beenay25): a printer switched on outside the card (plug button, app, scene, after a power cut) was switched off again about 15 seconds later with *Switch off after idle* set. The idle clock now only counts while the printer is online.

Please check: plan a job with the quick picks and with *Own time* (clock face by tap and by drag, month calendar); both bed choices; the push texts of a planned job; the guide links in the maintenance panel, the notification and the to-do list. From 2.5.0b1: cheap power / PV surplus, Assist, calendar, material chips, settings with the printer off.

### Deutsch

Beta. Neue Startzeit-Auswahl, nur noch eine Bett-Frage beim Planen, kürzere Warteschlangen-Benachrichtigungen, günstiger Strom / PV-Überschuss als experimentell markiert und Snapmakers Wartungsanleitung verlinkt. Enthält 2.5.0b1, 2.4.2b1 und den Fix aus 2.4.2. Jede neue Option ist standardmäßig aus, und nichts davon fragt den Drucker zusätzlich ab.

**Neu in 2.5.0b2**
- **Startzeit-Auswahl** statt des Datumsfelds des Browsers (kein „Leeren“ und kein kleiner Kalender mehr): Schnellwahl *In 1 Std. · Heute 20:00 · Heute 22:00 · Morgen 07:00 · Direkt danach*, dann *Eigene Zeit* mit *heute / morgen / übermorgen*, einem Monatskalender und einem **Zifferblatt wie beim Android-Wecker** – Stunden auf einem Doppelring (innen 0–11, außen 12–23), danach die Minuten; Antippen rastet auf 5 Minuten, Ziehen ist minutengenau, Tastatur ±1 / ±5. Darüber eine Zeile *Start: morgen 07:30 (in 9 h 36 min)* mit ✕. Eine Zeit in der Vergangenheit lässt sich nicht planen.
- **Nur eine Bett-Frage beim Planen**: *Zur Startzeit fragen, ob das Druckbett frei ist* (Standard) oder *Druckbett ist jetzt leer – zur Startzeit ohne Rückfrage starten*. Das Häkchen *Druckbett ist leer und der Drucker frei* gibt es nur noch beim direkten Drucken. Endet vor dem Start ein anderer Druck, liegt sein Teil noch auf dem Bett – dann wird trotzdem gefragt.
- **Kürzere Benachrichtigungen** für geplante Aufträge, z. B. *Box · 07:30: Druckbett frei?*, *Box · 07:30: Vorheriger Druck fertig – Bett räumen*, *Box: Start 07:30 verpasst – in der Karte starten* (der Name steht nicht mehr doppelt in einer zweiten Zeile).
- **Günstiger Strom / PV-Überschuss ist experimentell**: markiert in den Optionen (mit Warnung), im Druckdialog und in der Warteschlange. Bitte die ersten Starts selbst prüfen und am besten einen spätesten Start setzen.
- **Snapmakers Wartungsanleitung** ([U1 core components maintenance guide](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide), für zh die chinesische Seite) verlinkt je Wartungspunkt in der Karte, als Knopf *Anleitung* in der Benachrichtigung *Wartung fällig* (Companion-App) und in der Beschreibung der Aufgabenliste. Nur Links, nichts kopiert.

**Starten bei günstigem Strom oder PV-Überschuss (experimentell)**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Aus 2.4.2b1**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

**Behoben in 2.4.2**
- **Abschalten bei Leerlauf** (#21, danke Beenay25): Ein außerhalb der Karte eingeschalteter Drucker (Knopf am Zwischenstecker, App, Szene, nach Stromausfall) wurde mit *Ausschalten nach Leerlauf* nach etwa 15 Sekunden wieder ausgeschaltet. Die Leerlauf-Uhr zählt jetzt nur, solange der Drucker online ist.

Bitte prüfen: einen Auftrag per Schnellwahl und per *Eigene Zeit* planen (Zifferblatt per Antippen und Ziehen, Monatskalender); beide Bett-Varianten; die Push-Texte eines geplanten Auftrags; die Anleitungs-Links im Wartungsbereich, in der Benachrichtigung und in der Aufgabenliste. Aus 2.5.0b1: günstiger Strom / PV-Überschuss, Assist, Kalender, Material-Chips, Einstellungen bei ausgeschaltetem Drucker.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.5.0b1

Beta. Queued jobs that start on cheap power or PV surplus, Assist that knows more and speaks more languages, prints as a calendar, material statistics per year and settings with the printer off. Includes 2.4.2b1 (last layers notification, a name per printer) and everything from 2.4.1. Every new option is off by default and none of it adds requests to the printer.

**Start on cheap power or PV surplus**
- In the print dialog: *Start when … power is cheap / PV surplus is enough*. The job starts once the energy price is at or below your limit, or the PV surplus covers a print – each for 5 minutes, so a short dip or a gap in the clouds does not start it. An optional *latest start* starts it anyway. Then the same bed rules as for a start time (question with camera image; never onto a part left on the bed).
- Set up under Settings → Power: *“Cheap power” below* (against the price the integration already uses: price entity or energy dashboard) and/or *PV surplus sensor* with *PV surplus needed* (empty = the average power of your past prints). The card offers only what is set up and shows the current price/surplus.
- Only the state changes of these two entities are followed, and only while such a job waits – no polling. Service `queue_add`: `start_when: cheap | pv`.

**Assist**
- New: "Which filament is in head 2?" (material, vendor, Spoolman spool and rest), "What is in the queue?", "Is maintenance due?", "How hot is the bed / chamber / nozzle?"; the status also says when the print will be done.
- Sentences and answers now also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (before: German, English).
- With several printers every printer answers with its name. Answers come from data the integration has; cancelling, starting and switching off stay off-limits by voice.

**Calendar**
- Option *Prints as a calendar* (Files section): past prints (result, filament, cost), the running print and planned jobs in a Home Assistant calendar.

**Statistics**
- **Material table per year** (chips *All · 2026 · 2025 …*). The integration keeps each year's table, so past years survive a cleared printer history; *All* adds them up.

**Card**
- **Settings with the printer off**: *Settings* next to *Switch on* on the "printer is off" screen (admins). paxx12's own settings show "printer off" instead of waiting for the printer.

**From 2.4.2b1**
- **Last layers** notification (#20, thanks bemble): option *“Last layers” notification*, 1 = the final layer, its own event next to *Almost done*.
- **A name per printer**: with several printers or a renamed entry the device is named after its entry; entity IDs never change; notifications name the printer.

Please check: a job with *Start when power is cheap* (set the limit just above/below the current price) and one with PV surplus; Assist in your language (filament, queue, temperature); the calendar; the material chips in the history; *Settings* with the printer off.

### Deutsch

Beta. Aufträge, die bei günstigem Strom oder PV-Überschuss starten, Assist weiß mehr und spricht mehr Sprachen, Drucke als Kalender, Materialstatistik je Jahr und Einstellungen bei ausgeschaltetem Drucker. Enthält 2.4.2b1 (Benachrichtigung „Letzte Schichten“, ein Name je Drucker) und alles aus 2.4.1. Jede neue Option ist standardmäßig aus, und nichts davon fragt den Drucker zusätzlich ab.

**Starten bei günstigem Strom oder PV-Überschuss**
- Im Druckdialog: *Starten, wenn … Strom günstig ist / PV-Überschuss reicht*. Der Auftrag startet, sobald der Strompreis bei oder unter deiner Grenze liegt oder der PV-Überschuss einen Druck deckt – jeweils 5 Minuten lang, damit ein kurzer Ausreißer oder eine Wolkenlücke nicht startet. Ein optionaler *spätester Start* startet ihn trotzdem. Danach dieselben Bett-Regeln wie bei einer Startzeit (Rückfrage mit Kamerabild; nie auf ein liegengebliebenes Teil).
- Einrichten unter Einstellungen → Strom: *„Günstiger Strom“ unter* (gegen den Preis, den die Integration ohnehin nutzt: Preis-Entität oder Energie-Dashboard) und/oder *PV-Überschuss-Sensor* mit *Nötiger PV-Überschuss* (leer = mittlere Leistung deiner bisherigen Drucke). Die Karte bietet nur an, was eingerichtet ist, und zeigt den aktuellen Preis bzw. Überschuss.
- Verfolgt werden nur Zustandsänderungen dieser beiden Entitäten, und nur, solange so ein Auftrag wartet – kein Abfragen im Takt. Dienst `queue_add`: `start_when: cheap | pv`.

**Assist**
- Neu: „Welches Filament ist in Kopf 2?“ (Material, Hersteller, Spoolman-Spule und Rest), „Was steht in der Warteschlange?“, „Ist Wartung fällig?“, „Wie warm ist das Bett / die Kammer / die Düse?“; der Status sagt auch, wann der Druck fertig ist.
- Sätze und Antworten jetzt auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (bisher Deutsch, Englisch).
- Bei mehreren Druckern antwortet jeder mit seinem Namen. Die Antworten kommen aus Daten der Integration; Abbrechen, Starten und Ausschalten bleiben per Sprache tabu.

**Kalender**
- Option *Drucke als Kalender* (Abschnitt Dateien): vergangene Drucke (Ergebnis, Filament, Kosten), der laufende Druck und geplante Aufträge in einem Home-Assistant-Kalender.

**Statistik**
- **Materialtabelle je Jahr** (Chips *Gesamt · 2026 · 2025 …*). Die Integration hebt die Tabelle jedes Jahres auf, vergangene Jahre überstehen also eine gelöschte Druckhistorie am Drucker; *Gesamt* zählt sie zusammen.

**Karte**
- **Einstellungen bei ausgeschaltetem Drucker**: *Einstellungen* neben *Einschalten* in der Ansicht „Drucker ist aus“ (Admins). Die paxx12-Einstellungen zeigen „Drucker aus“, statt auf den Drucker zu warten.

**Aus 2.4.2b1**
- Benachrichtigung **Letzte Schichten** (#20, danke bemble): Option *Benachrichtigung „Letzte Schichten“*, 1 = die letzte Schicht, eigener Anlass neben *Gleich fertig*.
- **Ein Name je Drucker**: Mit mehreren Druckern oder umbenanntem Eintrag heißt das Gerät wie sein Eintrag; Entitäts-IDs ändern sich nie; Benachrichtigungen nennen den Drucker.

Bitte prüfen: ein Auftrag mit *Starten, wenn Strom günstig ist* (Grenze knapp über/unter den aktuellen Preis setzen) und einer mit PV-Überschuss; Assist in deiner Sprache (Filament, Warteschlange, Temperatur); der Kalender; die Material-Chips in der Historie; *Einstellungen* bei ausgeschaltetem Drucker.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.2

Fix: idle shutdown right after switching the printer on outside the card. Includes everything from 2.4.1 and 2.4.0.

**Fixed in 2.4.2**
- **Idle shutdown** (#21, thanks Beenay25): with *Switch off after idle* set, a printer switched on outside the card – the plug's button, its app, a scene, after a power cut – was switched off again about 15 seconds later. While the plug was off (or the printer unreachable) the idle clock kept the time from before, so the first poll counted the whole time off as idle. It now only counts while the printer is online.

**Fixed in 2.4.1**
- **Several printers** (#19, thanks jingshengtop): with more than one U1 the card always showed the first one, and `prefix` did not help since 2.0. New option **Printer** in the card editor (full, mini and section card; listed with their address, YAML `device`): each card shows one printer and sends its actions to it. A card never mixes entities of two printers. Without the option everything stays as before (the first printer).

**Everything new in 2.4:**

Guided setup, dashboard templates, clock and own buttons, a print event entity, a full Spoolman tab (edit, archive, labels, sort, put in head), start times and "right after" for queued jobs, print details in the history, one timelapse list, to-do lists, and a card that loads much faster.

**Setup and dashboards**
- **Guided setup:** after the address, choose *step by step* (power → notifications → Spoolman, each page can be skipped, a list of next steps at the end) or all settings on one page as before.
- **Dashboard templates** in the card's settings: *Full*, *Minimal* or *Maintenance & diagnostics* creates a new sections dashboard, editable in Home Assistant afterwards (admins).
- **paxx12 settings** (RTSP, SpoolLink, …) to view in the card's settings.

**Card**
- **Clock** on the far right of the header (#16, thanks donjo3), option `clock`, off by default.
- **Own buttons** (#16): up to 4 next to *Light*, with Home Assistant's actions (`tap_action`/`hold_action`), each shown before, during and/or after the print. Option `buttons`, set up in the card editor.
- **Light button** switches further lights along (option `light_entities`, e.g. WLED).
- **Mini card** compact like Home Assistant's tile card: tap the icon to switch the printer on/off, one line cycling through the infos, progress ring.
- **Clearer controls:** pressed chips highlighted everywhere, folding sections with an arrow, rows that open details with a chevron; header buttons wrap on phones.
- **Loads much faster:** long cache headers and a gzip copy, and only German and English in the card – other languages are loaded once when used. Phones download about 150 KB instead of about 900 KB, afterwards from the cache.

**Spoolman tab**
- **Tap a spool** for its details: *Edit*, *Label*, *Put in head*, *Archive* and – for admins – *Delete*. Empty spools offer *empty · archive* right in the list; chip *Archived* shows archived spools to restore them.
- **Edit** spool and filament (only changed fields are saved; the form says how many spools share the filament). **Your own Spoolman fields** appear in *New spool* and *Edit*.
- **New spool** with more fields: temperatures, density, diameter, remaining, article and lot number, comment.
- **QR labels** (62 × 29 mm, link to the spool in Spoolman) as a preview in the card, then *Print* or *Save as file*.
- **Sort** by material, remaining, last used or ID, **group by location**.
- **Spare spool** in the print dialog when a spool is too short (same material, close colour, enough left).
- **Spool changed during a print:** usage is split between old and new spool. A spool loaded at the printer that does not match the remembered one is no longer offered as "previous spool".
- New services `update_spool`, `spool_archive`, `spool_delete`; `create_spool` takes more fields.

**Queue**
- **Start time** for queued jobs and **Print right after**. At the start the job asks *Bed clear – start* (notification with camera image, or the card); without the question it starts on its own only if no print ended since it was planned. Due while another print runs = waits for its end; jobs run one after the other; a time missed while Home Assistant was off is never made up for. The dialog warns about overlaps. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**History and timelapses**
- **Print details:** tap a print for photo or preview, spools with grams, cost, options – with *Print again*, *Timelapse* and *Photo*.
- **Timelapses** as one list of backups and videos only on the printer (marked, playable only while it is on).

**Automations and to-do lists**
- New **print event entity** (finished, cancelled, error, paused, message, first layer, almost done, spool low/runs out, part removable, maintenance, chamber warm) for your own automations.
- **To-do lists** (options, off by default): due maintenance (tick off = done) and a shopping list for low spools, own list or an existing one.

**Self test and repairs**
- **Colliding card names** (another `custom:snapmaker-u1-card`) show up under Repairs, with how to use `custom:snapmaker-u1-card-ironoxx`.
- The self test also checks: power switch and meter, a matching spool on every head, paxx12 WLAN and eMMC, the printer's clock, maintenance due, the status light blueprint, an old card in the browser, and free space in the media folder and on the printer.
- The print dialog shows **due maintenance** as a hint.

**Fixed**
- Spoolman tab missing after a Home Assistant restart while the printer was off (#17, thanks donjo3).
- Spoolman refreshed right away after a host restart.

After updating: restart Home Assistant and reload the dashboard once.

### Deutsch

Korrektur: Leerlauf-Abschaltung direkt nach dem Einschalten außerhalb der Karte. Enthält alles aus 2.4.1 und 2.4.0.

**Behoben in 2.4.2**
- **Ausschalten nach Leerlauf** (#21, danke Beenay25): Mit *Ausschalten nach Leerlauf* wurde ein Drucker, der außerhalb der Karte eingeschaltet wurde – Knopf an der Steckdose, ihre App, eine Szene, nach einem Stromausfall –, etwa 15 Sekunden später wieder abgeschaltet. Solange die Steckdose aus (oder der Drucker nicht erreichbar) war, behielt die Leerlauf-Uhr die Zeit von vorher, und der erste Abruf zählte die ganze Aus-Zeit als Leerlauf. Jetzt zählt sie nur, solange der Drucker erreichbar ist.

**Behoben in 2.4.1**
- **Mehrere Drucker** (#19, danke jingshengtop): Mit mehr als einem U1 zeigte die Karte immer den ersten, und `prefix` half seit 2.0 nicht mehr. Neue Option **Drucker** im Karten-Editor (große, Mini- und Bereichs-Karte; mit ihrer Adresse aufgelistet, YAML `device`): Jede Karte zeigt einen Drucker und schickt ihre Aktionen an ihn. Eine Karte mischt nie Entitäten zweier Drucker. Ohne die Option bleibt alles wie bisher (der erste Drucker).

**Alles Neue in 2.4:**

Geführte Einrichtung, Dashboard-Vorlagen, Uhr und eigene Knöpfe, eine Druckereignis-Entität, ein vollständiger Spoolman-Reiter (bearbeiten, archivieren, Etiketten, sortieren, in Kopf legen), Startzeit und „direkt danach“ für Aufträge, Druckdetails in der Historie, eine Zeitraffer-Liste, Aufgabenlisten und eine Karte, die viel schneller lädt.

**Einrichtung und Dashboards**
- **Geführte Einrichtung:** Nach der Adresse *Schritt für Schritt* (Strom → Benachrichtigungen → Spoolman, jede Seite überspringbar, zum Schluss die nächsten Schritte) oder wie bisher alle Einstellungen auf einer Seite.
- **Dashboard-Vorlagen** in den Einstellungen der Karte: *Voll*, *Minimal* oder *Wartung & Diagnose* legt ein neues Abschnitte-Dashboard an, danach in Home Assistant bearbeitbar (Admins).
- **paxx12-Einstellungen** (RTSP, SpoolLink, …) zum Ansehen in den Einstellungen der Karte.

**Karte**
- **Uhr** ganz rechts in der Kopfzeile (#16, danke donjo3), Option `clock`, standardmäßig aus.
- **Eigene Knöpfe** (#16): bis zu 4 neben *Licht*, mit den Aktionen von Home Assistant (`tap_action`/`hold_action`), jeweils vor, während und/oder nach dem Druck sichtbar. Option `buttons`, im Karten-Editor einstellbar.
- **Licht-Knopf** schaltet weitere Lampen mit (Option `light_entities`, z. B. WLED).
- **Mini-Karte** kompakt wie die Kachel-Karte: Tipp aufs Symbol schaltet den Drucker ein/aus, eine wechselnde Infozeile, Fortschrittsring.
- **Klarere Bedienung:** gedrückte Chips überall hinterlegt, aufklappbare Bereiche mit Pfeil, Zeilen mit Details mit Winkel; Kopf-Knöpfe brechen am Handy um.
- **Lädt viel schneller:** lange Cache-Zeiten und eine gzip-Kopie, und nur Deutsch und Englisch in der Karte – andere Sprachen werden einmal bei Bedarf geladen. Handys laden etwa 150 KB statt etwa 900 KB, danach aus dem Cache.

**Spoolman-Reiter**
- **Spule antippen** für die Details: *Bearbeiten*, *Etikett*, *In Kopf legen*, *Archivieren* und – für Admins – *Löschen*. Leere Spulen bieten *leer · archivieren* direkt in der Liste; der Chip *Archiviert* zeigt archivierte Spulen zum Wiederherstellen.
- Spule und Filament **bearbeiten** (gespeichert wird nur Geändertes; das Formular sagt, wie viele Spulen sich das Filament teilen). **Eigene Spoolman-Felder** erscheinen in *Neue Spule* und *Bearbeiten*.
- **Neue Spule** mit mehr Feldern: Temperaturen, Dichte, Durchmesser, Rest, Artikelnummer, Charge, Kommentar.
- **QR-Etiketten** (62 × 29 mm, Link zur Spule in Spoolman) als Vorschau in der Karte, dann *Drucken* oder *Als Datei speichern*.
- **Sortieren** nach Material, Rest, zuletzt benutzt oder ID, **nach Lagerort gruppieren**.
- **Ersatzspule** im Druckdialog, wenn eine Spule nicht reicht (gleiches Material, ähnliche Farbe, genug Rest).
- **Spule im Druck gewechselt:** Der Verbrauch wird auf alte und neue Spule aufgeteilt. Eine am Drucker eingelegte Spule, die nicht zur gemerkten passt, wird nicht mehr als „vorherige Spule“ angeboten.
- Neue Dienste `update_spool`, `spool_archive`, `spool_delete`; `create_spool` nimmt mehr Felder.

**Warteschlange**
- **Startzeit** für Aufträge und **Direkt danach drucken**. Zum Start fragt der Auftrag *Bett frei – starten* (Benachrichtigung mit Kamerabild oder in der Karte); ohne Rückfrage startet er nur selbst, wenn seit dem Planen kein Druck zu Ende ging. Fällig während eines anderen Drucks = wartet auf dessen Ende; Aufträge laufen nacheinander; eine verpasste Zeit, während Home Assistant aus war, wird nie nachgeholt. Der Dialog warnt bei Überschneidungen. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**Historie und Zeitraffer**
- **Druckdetails:** Druck antippen für Foto oder Vorschau, Spulen mit Gramm, Kosten, Optionen – mit *Nochmal drucken*, *Zeitraffer* und *Foto*.
- **Zeitraffer** als eine Liste aus Sicherungen und Videos nur auf dem Drucker (markiert, nur bei eingeschaltetem Drucker abspielbar).

**Automationen und Aufgabenlisten**
- Neue **Druckereignis-Entität** (fertig, abgebrochen, Fehler, Pause, Meldung, erste Schicht, gleich fertig, Spule knapp/wird leer, Teil entnehmbar, Wartung, Kammer warm) für eigene Automationen.
- **Aufgabenlisten** (Optionen, standardmäßig aus): fällige Wartung (abhaken = erledigt) und eine Einkaufsliste für knappe Spulen, eigene Liste oder eine vorhandene.

**Selbsttest und Reparaturen**
- **Kollidierende Kartennamen** (eine andere `custom:snapmaker-u1-card`) erscheinen unter Reparaturen, mit dem Weg über `custom:snapmaker-u1-card-ironoxx`.
- Der Selbsttest prüft zusätzlich: Netzschalter und Leistungsmesser, eine passende Spule an jedem Kopf, paxx12-WLAN und eMMC, die Uhr des Druckers, fällige Wartung, den Status-Licht-Blueprint, eine alte Karte im Browser sowie freien Platz im Medienordner und am Drucker.
- Der Druckdialog zeigt **fällige Wartung** als Hinweis.

**Behoben**
- Spoolman-Reiter fehlte nach einem Neustart von Home Assistant bei ausgeschaltetem Drucker (#17, danke donjo3).
- Spoolman wird nach einem Neustart des Rechners sofort abgefragt.

Nach dem Update: Home Assistant neu starten und das Dashboard einmal neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.2b1

Beta. A notification for the last layers and a name per printer. Includes everything from 2.4.1.

**Notifications**
- **Last layers** (#20, thanks bemble): new option *“Last layers” notification* (Notifications, 0 = off, default off). The print notifies once when it enters its last N layers – `1` = the final layer. Its own event *Last layers* next to *Almost done*, so you can pick either or both; with camera image and the Pause/Light buttons, also on the print event entity. The layer count is a steadier signal near the end than the time estimate. Total from the slicer, else from the file; files without a layer count never trigger it, and joining inside the window (Home Assistant restarted) does not report it late.

**Several printers**
- **Each printer's device is named after its entry** (*Snapmaker U1 (192.168.1.50)*, or what you rename the entry to, e.g. *Workshop*). With one printer and the default title it stays *Snapmaker U1 Card*. A name you give the device yourself always wins.
- **Entity IDs do not change** – neither for existing nor for new entities (`…snapmaker_u1_card_…`, the second printer `…_2` as before).
- Notification titles name the printer when there are several; the card's printer choice shows the names.

Please check: a print with *Last layers* = 1 (and 2–3) and the event selected; with two printers the device names (rename an entry) and that entity IDs stay.

### Deutsch

Beta. Eine Benachrichtigung für die letzten Schichten und ein Name je Drucker. Enthält alles aus 2.4.1.

**Benachrichtigungen**
- **Letzte Schichten** (#20, danke bemble): neue Option *Benachrichtigung „Letzte Schichten“* (Benachrichtigungen, 0 = aus, standardmäßig aus). Der Druck meldet sich einmal, wenn er seine letzten N Schichten erreicht – `1` = die letzte Schicht. Eigener Anlass *Letzte Schichten* neben *Gleich fertig*, also einzeln oder beide wählbar; mit Kamerabild und den Knöpfen Pause/Licht, auch auf der Druckereignis-Entität. Zum Ende hin ist die Schichtzahl ein ruhigeres Signal als die geschätzte Zeit. Gesamtzahl vom Slicer, sonst aus der Datei; Dateien ohne Schichtzahl lösen nie aus, und wer innerhalb des Bereichs dazukommt (Home Assistant neu gestartet), bekommt keine verspätete Meldung.

**Mehrere Drucker**
- **Das Gerät jedes Druckers heißt wie sein Eintrag** (*Snapmaker U1 (192.168.1.50)* oder wie du den Eintrag umbenennst, z. B. *Werkstatt*). Mit einem Drucker und dem vorgegebenen Titel bleibt es *Snapmaker U1 Card*. Ein Name, den du dem Gerät selbst gibst, hat immer Vorrang.
- **Entitäts-IDs ändern sich nicht** – weder bei bestehenden noch bei neuen Entitäten (`…snapmaker_u1_card_…`, der zweite Drucker wie bisher `…_2`).
- Benachrichtigungstitel nennen bei mehreren Druckern den Drucker; die Druckerauswahl der Karte zeigt die Namen.

Bitte prüfen: ein Druck mit *Letzte Schichten* = 1 (und 2–3) und gewähltem Anlass; mit zwei Druckern die Gerätenamen (einen Eintrag umbenennen) und dass die Entitäts-IDs bleiben.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.1

Fix for several printers: choose which U1 a card shows. Includes everything from 2.4.0.

**Fixed in 2.4.1**
- **Several printers** (#19, thanks jingshengtop): with more than one U1 the card always showed the first one, and `prefix` did not help since 2.0. New option **Printer** in the card editor (full, mini and section card; listed with their address, YAML `device`): each card shows one printer and sends its actions to it. A card never mixes entities of two printers. Without the option everything stays as before (the first printer).

**Everything new in 2.4:**

Guided setup, dashboard templates, clock and own buttons, a print event entity, a full Spoolman tab (edit, archive, labels, sort, put in head), start times and "right after" for queued jobs, print details in the history, one timelapse list, to-do lists, and a card that loads much faster.

**Setup and dashboards**
- **Guided setup:** after the address, choose *step by step* (power → notifications → Spoolman, each page can be skipped, a list of next steps at the end) or all settings on one page as before.
- **Dashboard templates** in the card's settings: *Full*, *Minimal* or *Maintenance & diagnostics* creates a new sections dashboard, editable in Home Assistant afterwards (admins).
- **paxx12 settings** (RTSP, SpoolLink, …) to view in the card's settings.

**Card**
- **Clock** on the far right of the header (#16, thanks donjo3), option `clock`, off by default.
- **Own buttons** (#16): up to 4 next to *Light*, with Home Assistant's actions (`tap_action`/`hold_action`), each shown before, during and/or after the print. Option `buttons`, set up in the card editor.
- **Light button** switches further lights along (option `light_entities`, e.g. WLED).
- **Mini card** compact like Home Assistant's tile card: tap the icon to switch the printer on/off, one line cycling through the infos, progress ring.
- **Clearer controls:** pressed chips highlighted everywhere, folding sections with an arrow, rows that open details with a chevron; header buttons wrap on phones.
- **Loads much faster:** long cache headers and a gzip copy, and only German and English in the card – other languages are loaded once when used. Phones download about 150 KB instead of about 900 KB, afterwards from the cache.

**Spoolman tab**
- **Tap a spool** for its details: *Edit*, *Label*, *Put in head*, *Archive* and – for admins – *Delete*. Empty spools offer *empty · archive* right in the list; chip *Archived* shows archived spools to restore them.
- **Edit** spool and filament (only changed fields are saved; the form says how many spools share the filament). **Your own Spoolman fields** appear in *New spool* and *Edit*.
- **New spool** with more fields: temperatures, density, diameter, remaining, article and lot number, comment.
- **QR labels** (62 × 29 mm, link to the spool in Spoolman) as a preview in the card, then *Print* or *Save as file*.
- **Sort** by material, remaining, last used or ID, **group by location**.
- **Spare spool** in the print dialog when a spool is too short (same material, close colour, enough left).
- **Spool changed during a print:** usage is split between old and new spool. A spool loaded at the printer that does not match the remembered one is no longer offered as "previous spool".
- New services `update_spool`, `spool_archive`, `spool_delete`; `create_spool` takes more fields.

**Queue**
- **Start time** for queued jobs and **Print right after**. At the start the job asks *Bed clear – start* (notification with camera image, or the card); without the question it starts on its own only if no print ended since it was planned. Due while another print runs = waits for its end; jobs run one after the other; a time missed while Home Assistant was off is never made up for. The dialog warns about overlaps. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**History and timelapses**
- **Print details:** tap a print for photo or preview, spools with grams, cost, options – with *Print again*, *Timelapse* and *Photo*.
- **Timelapses** as one list of backups and videos only on the printer (marked, playable only while it is on).

**Automations and to-do lists**
- New **print event entity** (finished, cancelled, error, paused, message, first layer, almost done, spool low/runs out, part removable, maintenance, chamber warm) for your own automations.
- **To-do lists** (options, off by default): due maintenance (tick off = done) and a shopping list for low spools, own list or an existing one.

**Self test and repairs**
- **Colliding card names** (another `custom:snapmaker-u1-card`) show up under Repairs, with how to use `custom:snapmaker-u1-card-ironoxx`.
- The self test also checks: power switch and meter, a matching spool on every head, paxx12 WLAN and eMMC, the printer's clock, maintenance due, the status light blueprint, an old card in the browser, and free space in the media folder and on the printer.
- The print dialog shows **due maintenance** as a hint.

**Fixed**
- Spoolman tab missing after a Home Assistant restart while the printer was off (#17, thanks donjo3).
- Spoolman refreshed right away after a host restart.

After updating: restart Home Assistant and reload the dashboard once.

### Deutsch

Korrektur für mehrere Drucker: wählen, welchen U1 eine Karte zeigt. Enthält alles aus 2.4.0.

**Behoben in 2.4.1**
- **Mehrere Drucker** (#19, danke jingshengtop): Mit mehr als einem U1 zeigte die Karte immer den ersten, und `prefix` half seit 2.0 nicht mehr. Neue Option **Drucker** im Karten-Editor (große, Mini- und Bereichs-Karte; mit ihrer Adresse aufgelistet, YAML `device`): Jede Karte zeigt einen Drucker und schickt ihre Aktionen an ihn. Eine Karte mischt nie Entitäten zweier Drucker. Ohne die Option bleibt alles wie bisher (der erste Drucker).

**Alles Neue in 2.4:**

Geführte Einrichtung, Dashboard-Vorlagen, Uhr und eigene Knöpfe, eine Druckereignis-Entität, ein vollständiger Spoolman-Reiter (bearbeiten, archivieren, Etiketten, sortieren, in Kopf legen), Startzeit und „direkt danach“ für Aufträge, Druckdetails in der Historie, eine Zeitraffer-Liste, Aufgabenlisten und eine Karte, die viel schneller lädt.

**Einrichtung und Dashboards**
- **Geführte Einrichtung:** Nach der Adresse *Schritt für Schritt* (Strom → Benachrichtigungen → Spoolman, jede Seite überspringbar, zum Schluss die nächsten Schritte) oder wie bisher alle Einstellungen auf einer Seite.
- **Dashboard-Vorlagen** in den Einstellungen der Karte: *Voll*, *Minimal* oder *Wartung & Diagnose* legt ein neues Abschnitte-Dashboard an, danach in Home Assistant bearbeitbar (Admins).
- **paxx12-Einstellungen** (RTSP, SpoolLink, …) zum Ansehen in den Einstellungen der Karte.

**Karte**
- **Uhr** ganz rechts in der Kopfzeile (#16, danke donjo3), Option `clock`, standardmäßig aus.
- **Eigene Knöpfe** (#16): bis zu 4 neben *Licht*, mit den Aktionen von Home Assistant (`tap_action`/`hold_action`), jeweils vor, während und/oder nach dem Druck sichtbar. Option `buttons`, im Karten-Editor einstellbar.
- **Licht-Knopf** schaltet weitere Lampen mit (Option `light_entities`, z. B. WLED).
- **Mini-Karte** kompakt wie die Kachel-Karte: Tipp aufs Symbol schaltet den Drucker ein/aus, eine wechselnde Infozeile, Fortschrittsring.
- **Klarere Bedienung:** gedrückte Chips überall hinterlegt, aufklappbare Bereiche mit Pfeil, Zeilen mit Details mit Winkel; Kopf-Knöpfe brechen am Handy um.
- **Lädt viel schneller:** lange Cache-Zeiten und eine gzip-Kopie, und nur Deutsch und Englisch in der Karte – andere Sprachen werden einmal bei Bedarf geladen. Handys laden etwa 150 KB statt etwa 900 KB, danach aus dem Cache.

**Spoolman-Reiter**
- **Spule antippen** für die Details: *Bearbeiten*, *Etikett*, *In Kopf legen*, *Archivieren* und – für Admins – *Löschen*. Leere Spulen bieten *leer · archivieren* direkt in der Liste; der Chip *Archiviert* zeigt archivierte Spulen zum Wiederherstellen.
- Spule und Filament **bearbeiten** (gespeichert wird nur Geändertes; das Formular sagt, wie viele Spulen sich das Filament teilen). **Eigene Spoolman-Felder** erscheinen in *Neue Spule* und *Bearbeiten*.
- **Neue Spule** mit mehr Feldern: Temperaturen, Dichte, Durchmesser, Rest, Artikelnummer, Charge, Kommentar.
- **QR-Etiketten** (62 × 29 mm, Link zur Spule in Spoolman) als Vorschau in der Karte, dann *Drucken* oder *Als Datei speichern*.
- **Sortieren** nach Material, Rest, zuletzt benutzt oder ID, **nach Lagerort gruppieren**.
- **Ersatzspule** im Druckdialog, wenn eine Spule nicht reicht (gleiches Material, ähnliche Farbe, genug Rest).
- **Spule im Druck gewechselt:** Der Verbrauch wird auf alte und neue Spule aufgeteilt. Eine am Drucker eingelegte Spule, die nicht zur gemerkten passt, wird nicht mehr als „vorherige Spule“ angeboten.
- Neue Dienste `update_spool`, `spool_archive`, `spool_delete`; `create_spool` nimmt mehr Felder.

**Warteschlange**
- **Startzeit** für Aufträge und **Direkt danach drucken**. Zum Start fragt der Auftrag *Bett frei – starten* (Benachrichtigung mit Kamerabild oder in der Karte); ohne Rückfrage startet er nur selbst, wenn seit dem Planen kein Druck zu Ende ging. Fällig während eines anderen Drucks = wartet auf dessen Ende; Aufträge laufen nacheinander; eine verpasste Zeit, während Home Assistant aus war, wird nie nachgeholt. Der Dialog warnt bei Überschneidungen. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**Historie und Zeitraffer**
- **Druckdetails:** Druck antippen für Foto oder Vorschau, Spulen mit Gramm, Kosten, Optionen – mit *Nochmal drucken*, *Zeitraffer* und *Foto*.
- **Zeitraffer** als eine Liste aus Sicherungen und Videos nur auf dem Drucker (markiert, nur bei eingeschaltetem Drucker abspielbar).

**Automationen und Aufgabenlisten**
- Neue **Druckereignis-Entität** (fertig, abgebrochen, Fehler, Pause, Meldung, erste Schicht, gleich fertig, Spule knapp/wird leer, Teil entnehmbar, Wartung, Kammer warm) für eigene Automationen.
- **Aufgabenlisten** (Optionen, standardmäßig aus): fällige Wartung (abhaken = erledigt) und eine Einkaufsliste für knappe Spulen, eigene Liste oder eine vorhandene.

**Selbsttest und Reparaturen**
- **Kollidierende Kartennamen** (eine andere `custom:snapmaker-u1-card`) erscheinen unter Reparaturen, mit dem Weg über `custom:snapmaker-u1-card-ironoxx`.
- Der Selbsttest prüft zusätzlich: Netzschalter und Leistungsmesser, eine passende Spule an jedem Kopf, paxx12-WLAN und eMMC, die Uhr des Druckers, fällige Wartung, den Status-Licht-Blueprint, eine alte Karte im Browser sowie freien Platz im Medienordner und am Drucker.
- Der Druckdialog zeigt **fällige Wartung** als Hinweis.

**Behoben**
- Spoolman-Reiter fehlte nach einem Neustart von Home Assistant bei ausgeschaltetem Drucker (#17, danke donjo3).
- Spoolman wird nach einem Neustart des Rechners sofort abgefragt.

Nach dem Update: Home Assistant neu starten und das Dashboard einmal neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.0

Guided setup, dashboard templates, clock and own buttons, a print event entity, a full Spoolman tab (edit, archive, labels, sort, put in head), start times and "right after" for queued jobs, print details in the history, one timelapse list, to-do lists, and a card that loads much faster.

**Setup and dashboards**
- **Guided setup:** after the address, choose *step by step* (power → notifications → Spoolman, each page can be skipped, a list of next steps at the end) or all settings on one page as before.
- **Dashboard templates** in the card's settings: *Full*, *Minimal* or *Maintenance & diagnostics* creates a new sections dashboard, editable in Home Assistant afterwards (admins).
- **paxx12 settings** (RTSP, SpoolLink, …) to view in the card's settings.

**Card**
- **Clock** on the far right of the header (#16, thanks donjo3), option `clock`, off by default.
- **Own buttons** (#16): up to 4 next to *Light*, with Home Assistant's actions (`tap_action`/`hold_action`), each shown before, during and/or after the print. Option `buttons`, set up in the card editor.
- **Light button** switches further lights along (option `light_entities`, e.g. WLED).
- **Mini card** compact like Home Assistant's tile card: tap the icon to switch the printer on/off, one line cycling through the infos, progress ring.
- **Clearer controls:** pressed chips highlighted everywhere, folding sections with an arrow, rows that open details with a chevron; header buttons wrap on phones.
- **Loads much faster:** long cache headers and a gzip copy, and only German and English in the card – other languages are loaded once when used. Phones download about 150 KB instead of about 900 KB, afterwards from the cache.

**Spoolman tab**
- **Tap a spool** for its details: *Edit*, *Label*, *Put in head*, *Archive* and – for admins – *Delete*. Empty spools offer *empty · archive* right in the list; chip *Archived* shows archived spools to restore them.
- **Edit** spool and filament (only changed fields are saved; the form says how many spools share the filament). **Your own Spoolman fields** appear in *New spool* and *Edit*.
- **New spool** with more fields: temperatures, density, diameter, remaining, article and lot number, comment.
- **QR labels** (62 × 29 mm, link to the spool in Spoolman) as a preview in the card, then *Print* or *Save as file*.
- **Sort** by material, remaining, last used or ID, **group by location**.
- **Spare spool** in the print dialog when a spool is too short (same material, close colour, enough left).
- **Spool changed during a print:** usage is split between old and new spool. A spool loaded at the printer that does not match the remembered one is no longer offered as "previous spool".
- New services `update_spool`, `spool_archive`, `spool_delete`; `create_spool` takes more fields.

**Queue**
- **Start time** for queued jobs and **Print right after**. At the start the job asks *Bed clear – start* (notification with camera image, or the card); without the question it starts on its own only if no print ended since it was planned. Due while another print runs = waits for its end; jobs run one after the other; a time missed while Home Assistant was off is never made up for. The dialog warns about overlaps. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**History and timelapses**
- **Print details:** tap a print for photo or preview, spools with grams, cost, options – with *Print again*, *Timelapse* and *Photo*.
- **Timelapses** as one list of backups and videos only on the printer (marked, playable only while it is on).

**Automations and to-do lists**
- New **print event entity** (finished, cancelled, error, paused, message, first layer, almost done, spool low/runs out, part removable, maintenance, chamber warm) for your own automations.
- **To-do lists** (options, off by default): due maintenance (tick off = done) and a shopping list for low spools, own list or an existing one.

**Self test and repairs**
- **Colliding card names** (another `custom:snapmaker-u1-card`) show up under Repairs, with how to use `custom:snapmaker-u1-card-ironoxx`.
- The self test also checks: power switch and meter, a matching spool on every head, paxx12 WLAN and eMMC, the printer's clock, maintenance due, the status light blueprint, an old card in the browser, and free space in the media folder and on the printer.
- The print dialog shows **due maintenance** as a hint.

**Fixed**
- Spoolman tab missing after a Home Assistant restart while the printer was off (#17, thanks donjo3).
- Spoolman refreshed right away after a host restart.

After updating: restart Home Assistant and reload the dashboard once.

### Deutsch

Geführte Einrichtung, Dashboard-Vorlagen, Uhr und eigene Knöpfe, eine Druckereignis-Entität, ein vollständiger Spoolman-Reiter (bearbeiten, archivieren, Etiketten, sortieren, in Kopf legen), Startzeit und „direkt danach“ für Aufträge, Druckdetails in der Historie, eine Zeitraffer-Liste, Aufgabenlisten und eine Karte, die viel schneller lädt.

**Einrichtung und Dashboards**
- **Geführte Einrichtung:** Nach der Adresse *Schritt für Schritt* (Strom → Benachrichtigungen → Spoolman, jede Seite überspringbar, zum Schluss die nächsten Schritte) oder wie bisher alle Einstellungen auf einer Seite.
- **Dashboard-Vorlagen** in den Einstellungen der Karte: *Voll*, *Minimal* oder *Wartung & Diagnose* legt ein neues Abschnitte-Dashboard an, danach in Home Assistant bearbeitbar (Admins).
- **paxx12-Einstellungen** (RTSP, SpoolLink, …) zum Ansehen in den Einstellungen der Karte.

**Karte**
- **Uhr** ganz rechts in der Kopfzeile (#16, danke donjo3), Option `clock`, standardmäßig aus.
- **Eigene Knöpfe** (#16): bis zu 4 neben *Licht*, mit den Aktionen von Home Assistant (`tap_action`/`hold_action`), jeweils vor, während und/oder nach dem Druck sichtbar. Option `buttons`, im Karten-Editor einstellbar.
- **Licht-Knopf** schaltet weitere Lampen mit (Option `light_entities`, z. B. WLED).
- **Mini-Karte** kompakt wie die Kachel-Karte: Tipp aufs Symbol schaltet den Drucker ein/aus, eine wechselnde Infozeile, Fortschrittsring.
- **Klarere Bedienung:** gedrückte Chips überall hinterlegt, aufklappbare Bereiche mit Pfeil, Zeilen mit Details mit Winkel; Kopf-Knöpfe brechen am Handy um.
- **Lädt viel schneller:** lange Cache-Zeiten und eine gzip-Kopie, und nur Deutsch und Englisch in der Karte – andere Sprachen werden einmal bei Bedarf geladen. Handys laden etwa 150 KB statt etwa 900 KB, danach aus dem Cache.

**Spoolman-Reiter**
- **Spule antippen** für die Details: *Bearbeiten*, *Etikett*, *In Kopf legen*, *Archivieren* und – für Admins – *Löschen*. Leere Spulen bieten *leer · archivieren* direkt in der Liste; der Chip *Archiviert* zeigt archivierte Spulen zum Wiederherstellen.
- Spule und Filament **bearbeiten** (gespeichert wird nur Geändertes; das Formular sagt, wie viele Spulen sich das Filament teilen). **Eigene Spoolman-Felder** erscheinen in *Neue Spule* und *Bearbeiten*.
- **Neue Spule** mit mehr Feldern: Temperaturen, Dichte, Durchmesser, Rest, Artikelnummer, Charge, Kommentar.
- **QR-Etiketten** (62 × 29 mm, Link zur Spule in Spoolman) als Vorschau in der Karte, dann *Drucken* oder *Als Datei speichern*.
- **Sortieren** nach Material, Rest, zuletzt benutzt oder ID, **nach Lagerort gruppieren**.
- **Ersatzspule** im Druckdialog, wenn eine Spule nicht reicht (gleiches Material, ähnliche Farbe, genug Rest).
- **Spule im Druck gewechselt:** Der Verbrauch wird auf alte und neue Spule aufgeteilt. Eine am Drucker eingelegte Spule, die nicht zur gemerkten passt, wird nicht mehr als „vorherige Spule“ angeboten.
- Neue Dienste `update_spool`, `spool_archive`, `spool_delete`; `create_spool` nimmt mehr Felder.

**Warteschlange**
- **Startzeit** für Aufträge und **Direkt danach drucken**. Zum Start fragt der Auftrag *Bett frei – starten* (Benachrichtigung mit Kamerabild oder in der Karte); ohne Rückfrage startet er nur selbst, wenn seit dem Planen kein Druck zu Ende ging. Fällig während eines anderen Drucks = wartet auf dessen Ende; Aufträge laufen nacheinander; eine verpasste Zeit, während Home Assistant aus war, wird nie nachgeholt. Der Dialog warnt bei Überschneidungen. `queue_add`: `start_at`, `confirm_bed`, `after_prev`.

**Historie und Zeitraffer**
- **Druckdetails:** Druck antippen für Foto oder Vorschau, Spulen mit Gramm, Kosten, Optionen – mit *Nochmal drucken*, *Zeitraffer* und *Foto*.
- **Zeitraffer** als eine Liste aus Sicherungen und Videos nur auf dem Drucker (markiert, nur bei eingeschaltetem Drucker abspielbar).

**Automationen und Aufgabenlisten**
- Neue **Druckereignis-Entität** (fertig, abgebrochen, Fehler, Pause, Meldung, erste Schicht, gleich fertig, Spule knapp/wird leer, Teil entnehmbar, Wartung, Kammer warm) für eigene Automationen.
- **Aufgabenlisten** (Optionen, standardmäßig aus): fällige Wartung (abhaken = erledigt) und eine Einkaufsliste für knappe Spulen, eigene Liste oder eine vorhandene.

**Selbsttest und Reparaturen**
- **Kollidierende Kartennamen** (eine andere `custom:snapmaker-u1-card`) erscheinen unter Reparaturen, mit dem Weg über `custom:snapmaker-u1-card-ironoxx`.
- Der Selbsttest prüft zusätzlich: Netzschalter und Leistungsmesser, eine passende Spule an jedem Kopf, paxx12-WLAN und eMMC, die Uhr des Druckers, fällige Wartung, den Status-Licht-Blueprint, eine alte Karte im Browser sowie freien Platz im Medienordner und am Drucker.
- Der Druckdialog zeigt **fällige Wartung** als Hinweis.

**Behoben**
- Spoolman-Reiter fehlte nach einem Neustart von Home Assistant bei ausgeschaltetem Drucker (#17, danke donjo3).
- Spoolman wird nach einem Neustart des Rechners sofort abgefragt.

Nach dem Update: Home Assistant neu starten und das Dashboard einmal neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.0b4

Beta. Safer planned jobs, "right after", print details in the history, one timelapse list, and more help with spools. Includes everything from 2.4.0b3, 2.4.0b2 and 2.4.0b1.

**Important fix: planned jobs (from 2.4.0b2)**
- Two planned jobs whose times overlap no longer collide: a job that becomes due while another print runs now **waits for its end** instead of failing, and jobs run one after the other.
- A job planned *without* the bed question no longer starts onto a part left on the bed: if a print ended after the job was planned, it **always asks** first. Only a job whose printer stayed untouched starts on its own.
- The bed question comes with a fresh **camera image** (camera woken once, when set up).

**Planning**
- **Print right after** in the print dialog (also `queue_add` with `after_prev: true`): no clock time, the job waits for the running print or the job before it, then asks about the bed.
- The dialog **warns when a start time overlaps** the running print or another planned job (start + file time).
- The queue shows the new states: *waits until the printer is free*, *bed used – clear it, then start*.

**History**
- **Tap a print** for its details: result photo or file preview, result and message, end, duration, filament with spools and grams, energy, cost, tool changes, options – with *Print again*, *Timelapse* (if one matches) and *Photo* (download).

**Timelapses**
- With backup on: **one list** of backed-up videos and those only on the printer, newest first, no more duplicates. Videos not yet backed up are marked *only on the printer* and only play while it is on.

**Spoolman**
- **Sort** the stock by material, remaining, last used or ID, and **group by location** (remembered in this browser).
- **Put in head** in a spool's details (head printing right now is locked).
- **Spare spool** in the print dialog when a spool is too short: same material, close colour, enough left – in another head = one tap to remap, otherwise a hint which spool to load.
- **Spool changed during a print** (e.g. runout refill with another spool): the usage is split between the old and the new spool by progress.
- A spool loaded at the printer (material, colour, vendor reported) that does not match the remembered one is **no longer offered as "previous spool"**.

**Clearer controls**
- Pressed chips (filters, *Archived*) are clearly highlighted everywhere; folding sections (*Filament*, *More details*, slicer settings, G-code preview, settings) show an arrow; rows that open details show a chevron. On phones the Spoolman header buttons wrap below the title instead of over it.

**Self test**
- **Free space** in Home Assistant's media folder (timelapse backup) and the printer's G-code storage: warning below 2 GB or 10 %.

Please check: two planned jobs with overlapping times; a planned job without the bed question after another print; *Print right after*; a history entry's details; the timelapse list with the printer on and off; sorting/grouping; *Put in head*; a print where a spool is too short.

### Deutsch

Beta. Sicherere geplante Aufträge, „direkt danach“, Druckdetails in der Historie, eine Zeitraffer-Liste und mehr Hilfe bei Spulen. Enthält alles aus 2.4.0b3, 2.4.0b2 und 2.4.0b1.

**Wichtige Korrektur: geplante Aufträge (seit 2.4.0b2)**
- Zwei geplante Aufträge mit überlappenden Zeiten kommen sich nicht mehr in die Quere: Ein Auftrag, der fällig wird, während ein anderer Druck läuft, **wartet jetzt auf dessen Ende** statt zu scheitern, und die Aufträge laufen nacheinander.
- Ein Auftrag *ohne* Rückfrage startet nicht mehr auf ein liegengebliebenes Teil: Ist nach dem Planen ein Druck zu Ende gegangen, **fragt er immer** zuerst. Nur ein Auftrag, dessen Drucker unberührt blieb, startet selbst.
- Die Rückfrage kommt mit frischem **Kamerabild** (Kamera einmal geweckt, wenn eingerichtet).

**Planen**
- **Direkt danach drucken** im Druckdialog (auch `queue_add` mit `after_prev: true`): ohne Uhrzeit, der Auftrag wartet auf den laufenden Druck bzw. den Auftrag davor und fragt dann nach dem Druckbett.
- Der Dialog **warnt, wenn sich eine Startzeit überschneidet** – mit dem laufenden Druck oder einem anderen geplanten Auftrag (Start + Dateizeit).
- Die Warteschlange zeigt die neuen Zustände: *wartet, bis der Drucker frei ist*, *Druckbett benutzt – räumen, dann starten*.

**Historie**
- **Druck antippen** für seine Details: Ergebnisfoto oder Vorschaubild, Ergebnis und Meldung, Ende, Dauer, Filament mit Spulen und Gramm, Strom, Kosten, Werkzeugwechsel, Optionen – mit *Nochmal drucken*, *Zeitraffer* (falls einer passt) und *Foto* (herunterladen).

**Zeitraffer**
- Mit Sicherung: **eine Liste** aus gesicherten Videos und denen nur auf dem Drucker, neueste zuerst, keine Doppelten mehr. Noch nicht gesicherte Videos sind mit *nur auf dem Drucker* markiert und spielen nur bei eingeschaltetem Drucker.

**Spoolman**
- Bestand **sortieren** nach Material, Rest, zuletzt benutzt oder ID, und **nach Lagerort gruppieren** (im Browser gemerkt).
- **In Kopf legen** in den Details einer Spule (der gerade druckende Kopf ist gesperrt).
- **Ersatzspule** im Druckdialog, wenn eine Spule nicht reicht: gleiches Material, ähnliche Farbe, genug Rest – in einem anderen Kopf = ein Tipp zum Umlegen, sonst ein Hinweis, welche Spule einzulegen ist.
- **Spule im Druck gewechselt** (z. B. Nachladen nach Filamentende mit einer anderen Spule): Der Verbrauch wird nach Fortschritt auf alte und neue Spule aufgeteilt.
- Eine am Drucker eingelegte Spule (Material, Farbe, Hersteller gemeldet), die nicht zur gemerkten passt, wird **nicht mehr als „vorherige Spule“ angeboten**.

**Klarere Bedienung**
- Gedrückte Chips (Filter, *Archiviert*) sind überall deutlich hinterlegt; aufklappbare Bereiche (*Filament*, *Weitere Angaben*, Slicer-Einstellungen, G-Code-Vorschau, Einstellungen) zeigen einen Pfeil; Zeilen, die Details öffnen, einen Winkel. Am Handy rutschen die Knöpfe im Spoolman-Kopf unter den Titel statt darüber.

**Selbsttest**
- **Freier Speicher** im Medienordner von Home Assistant (Zeitraffer-Sicherung) und im G-Code-Speicher des Druckers: Warnung unter 2 GB oder 10 %.

Bitte prüfen: zwei geplante Aufträge mit überlappenden Zeiten; ein geplanter Auftrag ohne Rückfrage nach einem anderen Druck; *Direkt danach drucken*; die Details eines Historieneintrags; die Zeitraffer-Liste mit Drucker an und aus; Sortieren/Gruppieren; *In Kopf legen*; ein Druck, bei dem eine Spule nicht reicht.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.4.0b3

Beta. Edit spools, your own Spoolman fields in the card, labels as a pop-up, and the card loads only its own language. Includes everything from 2.4.0b2 and 2.4.0b1.

**Spoolman tab**
- **Edit** in a spool's details: remaining, net weight, empty spool, price, location, lot number, comment – and, folded below, the filament (name, vendor, material, colour, density, diameter, nozzle and bed temperature, article number). The form says how many spools share the filament, because its values apply to all of them. Only what you changed is saved; an emptied field is cleared in Spoolman.
- **Your own Spoolman fields** (Spoolman → Settings → Extra fields) appear in *New spool* (under *More details*) and in *Edit*: text, number, range, yes/no, choice (also multiple) and date. Fields the card does not touch, e.g. SpoolLink's `card_uids`, are kept.
- New service `update_spool`; `create_spool` takes `extra` and `filament_extra`.

**Fixed**
- **Labels** open as a pop-up in the card (preview, *Print*, *Save as file*, close with ✕ or *Back*) instead of a new window. The Home Assistant app passed that window to the phone's browser: the labels appeared full screen without a way back, or the browser showed the page it had open last.

**Faster loading**
- The card carries only German and English; Spanish, French, Italian, Dutch, Portuguese, Turkish and Chinese come as separate files, loaded once when Home Assistant uses that language (cached like the card). The card is now about 140 KB compressed instead of about 265 KB.

Please check: edit a spool (spool values and one filament value), an own Spoolman field in *New spool* and *Edit*, a label in the app (pop-up, ✕), the card in another language (e.g. English → Spanish in your profile).

### Deutsch

Beta. Spulen bearbeiten, deine eigenen Spoolman-Felder in der Karte, Etiketten als Pop-up, und die Karte lädt nur noch ihre eigene Sprache. Enthält alles aus 2.4.0b2 und 2.4.0b1.

**Spoolman-Reiter**
- **Bearbeiten** in den Details einer Spule: Rest, Nettogewicht, Leerspule, Preis, Ort, Charge, Kommentar – und eingeklappt darunter das Filament (Name, Hersteller, Material, Farbe, Dichte, Durchmesser, Düsen- und Betttemperatur, Artikelnummer). Das Formular sagt, wie viele Spulen sich das Filament teilen, denn dessen Werte gelten für alle. Gespeichert wird nur, was du geändert hast; ein geleertes Feld wird in Spoolman gelöscht.
- **Deine eigenen Spoolman-Felder** (Spoolman → Einstellungen → Zusatzfelder) erscheinen in *Neue Spule* (unter *Weitere Angaben*) und in *Bearbeiten*: Text, Zahl, Bereich, Ja/Nein, Auswahl (auch mehrfach) und Datum. Felder, die die Karte nicht anfasst, etwa `card_uids` von SpoolLink, bleiben erhalten.
- Neuer Dienst `update_spool`; `create_spool` nimmt `extra` und `filament_extra`.

**Behoben**
- **Etiketten** öffnen als Pop-up in der Karte (Vorschau, *Drucken*, *Als Datei speichern*, schließen mit ✕ oder *Zurück*) statt in einem neuen Fenster. Die Home-Assistant-App hat dieses Fenster an den Browser des Handys gegeben: Die Etiketten erschienen bildschirmfüllend ohne Weg zurück, oder der Browser zeigte die zuletzt offene Seite.

**Schneller laden**
- Die Karte enthält nur noch Deutsch und Englisch; Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch, Türkisch und Chinesisch kommen als eigene Dateien, einmal geladen, wenn Home Assistant diese Sprache nutzt (zwischengespeichert wie die Karte). Die Karte ist jetzt komprimiert etwa 140 KB statt etwa 265 KB groß.

Bitte prüfen: eine Spule bearbeiten (Spulenwerte und ein Filamentwert), ein eigenes Spoolman-Feld in *Neue Spule* und *Bearbeiten*, ein Etikett in der App (Pop-up, ✕), die Karte in einer anderen Sprache (z. B. im Profil Englisch → Spanisch).

## 2.4.0b2

Beta. Spoolman tab with archive, delete and QR labels, more fields for new spools, start times for queued jobs, to-do lists for maintenance and shopping, and a card that loads faster on phones. Includes everything from 2.4.0b1 (guided setup, dashboard templates, clock and own buttons, print event entity, mini card, broader self test, card name conflict).

**Spoolman tab**
- **Tap a spool** for its details (vendor, material, remaining, empty spool, temperatures, location, lot, price, last used, head) and the actions *Label*, *Archive* and – for admins – *Delete*.
- **Archive** is Spoolman's own "put away": the spool leaves every list, its usage history stays and it can be restored. **Delete** removes it for good (with a second confirmation). Both are refused for a spool that sits in a head – release it there first.
- **Empty spools** (0 g left, in no head) offer *empty · archive* right in the list.
- Chip **Archived** shows the archived spools (loaded only when you switch it on) to restore them.
- **QR labels:** per spool or for all spools on show (*Labels*), 62 × 29 mm with QR code (link to the spool in Spoolman), ID, name, vendor, material, temperatures and colour. Shown as a preview in the dialog, then *Print* (browser print dialog) or *Save as file*.
- New services `spool_archive` (also restores) and `spool_delete` (admins only).

**New spool: more fields**
- Collapsed *More details* in the form: nozzle and bed temperature, density, diameter, remaining weight, article number, lot number and comment. Temperatures, density, diameter and article number belong to the filament and are only used when it is created new; a picked filament fills them in, a spool created for a head takes the temperatures from its RFID tag.
- Service `create_spool`: new fields `extruder_temp`, `bed_temp`, `density`, `diameter`, `article_number`, `lot_nr`, `comment`.

**Start time for queued jobs**
- In the print dialog, *Start time (queue)* plans a job instead of printing now (button *Schedule*).
- At the start time, by default a notification asks *Bed clear – start* (also on the job in the card); without a confirmation the job waits. Switched off, the job starts on its own as soon as the printer is free (switched on first with *auto on*).
- A start time that passed while Home Assistant was not running is never made up for blindly: the job is marked *missed* and announced. One timer per job, no polling.
- Service `queue_add`: new fields `start_at` and `confirm_bed`.

**To-do lists (options, both off by default)**
- **Maintenance** (section *Maintenance*): every due item; ticking it off marks it done.
- **Shopping list** (section *Spoolman*): spools below *Warn below*. Own list *Filament shopping list*, or – with *Add to this to-do list* – items go to an existing list such as your shopping list (only added, never removed, no duplicates).
- Both are built from data the integration already has, no extra requests.

**Print dialog**
- **Due maintenance** shows up as a hint; printing stays possible.

**Faster loading**
- The card file is now served with long cache headers and a gzip copy: phones and tablets download about 260 KB instead of about 900 KB, and afterwards load it from their cache. The address changes with every new file, so an update still arrives right away.

**Fixed (already on beta since b1)**
- Spoolman tab missing after a Home Assistant restart while the printer was off (#17, thanks donjo3): last known heads are kept, Spoolman is refreshed while the printer is off.
- Clock on the far right of the header, the state chips to its left.

Please check: archive/restore/delete a test spool, a label (print preview is enough), a new spool with temperatures, a queued job with a start time a few minutes ahead (with and without the bed question), the two to-do lists, the print dialog with due maintenance.

### Deutsch

Beta. Spoolman-Reiter mit Archivieren, Löschen und QR-Etiketten, mehr Felder für neue Spulen, Startzeiten für Aufträge in der Warteschlange, Aufgabenlisten für Wartung und Einkauf und eine Karte, die auf dem Handy schneller lädt. Enthält alles aus 2.4.0b1 (geführte Einrichtung, Dashboard-Vorlagen, Uhr und eigene Knöpfe, Druckereignis-Entität, Mini-Karte, breiterer Selbsttest, Kartennamen-Konflikt).

**Spoolman-Reiter**
- **Tipp auf eine Spule** zeigt die Details (Hersteller, Material, Rest, Leerspule, Temperaturen, Ort, Charge, Preis, zuletzt benutzt, Kopf) und die Aktionen *Etikett*, *Archivieren* und – für Admins – *Löschen*.
- **Archivieren** ist das „Wegräumen“ von Spoolman: Die Spule verschwindet aus allen Listen, ihr Verbrauch bleibt erhalten, sie lässt sich wiederherstellen. **Löschen** entfernt sie endgültig (mit zweiter Rückfrage). Beides geht nicht für eine Spule, die in einem Kopf steckt – dort erst die Zuordnung lösen.
- **Leere Spulen** (0 g Rest, in keinem Kopf) bieten *leer · archivieren* direkt in der Liste an.
- Chip **Archiviert** zeigt die archivierten Spulen (erst beim Einschalten geladen) zum Wiederherstellen.
- **QR-Etiketten:** je Spule oder für alle angezeigten Spulen (*Etiketten*), 62 × 29 mm mit QR-Code (Link zur Spule in Spoolman), ID, Name, Hersteller, Material, Temperaturen und Farbe. Als Vorschau im Dialog, dann *Drucken* (Druckdialog des Browsers) oder *Als Datei speichern*.
- Neue Dienste `spool_archive` (auch Wiederherstellen) und `spool_delete` (nur Admins).

**Neue Spule: mehr Felder**
- Eingeklappt *Weitere Angaben* im Formular: Düsen- und Betttemperatur, Dichte, Durchmesser, Restgewicht, Artikelnummer, Charge und Kommentar. Temperaturen, Dichte, Durchmesser und Artikelnummer gehören zum Filament und zählen nur, wenn es neu angelegt wird; ein gewähltes Filament füllt sie aus, eine Spule für einen Kopf übernimmt die Temperaturen von dessen RFID-Tag.
- Dienst `create_spool`: neue Felder `extruder_temp`, `bed_temp`, `density`, `diameter`, `article_number`, `lot_nr`, `comment`.

**Startzeit für Aufträge in der Warteschlange**
- Im Druckdialog plant *Startzeit (Warteschlange)* einen Auftrag, statt sofort zu drucken (Knopf *Planen*).
- Zur Startzeit fragt standardmäßig eine Benachrichtigung *Bett frei – starten* (auch am Auftrag in der Karte); ohne Bestätigung wartet der Auftrag. Ausgeschaltet startet er selbst, sobald der Drucker frei ist (mit *automatisch einschalten* vorher eingeschaltet).
- Eine Startzeit, die verstrichen ist, während Home Assistant nicht lief, wird nie blind nachgeholt: Der Auftrag wird als *verpasst* markiert und gemeldet. Ein Zeitgeber je Auftrag, keine Abfragen.
- Dienst `queue_add`: neue Felder `start_at` und `confirm_bed`.

**Aufgabenlisten (Optionen, beide standardmäßig aus)**
- **Wartung** (Abschnitt *Wartung*): jeder fällige Punkt; Abhaken markiert ihn als erledigt.
- **Einkaufsliste** (Abschnitt *Spoolman*): Spulen unter *Warnen unter*. Eigene Liste *Filament-Einkaufsliste* oder – mit *In diese Aufgabenliste eintragen* – Einträge in eine vorhandene Liste wie deine Einkaufsliste (nur hinzufügen, nie löschen, keine Doppelten).
- Beide entstehen aus Daten, die die Integration ohnehin hat, ohne zusätzliche Abfragen.

**Druckdialog**
- **Fällige Wartung** erscheint als Hinweis; Drucken bleibt möglich.

**Schneller laden**
- Die Kartendatei kommt jetzt mit langen Cache-Zeiten und als gzip-Kopie: Handy und Tablet laden etwa 260 KB statt etwa 900 KB und danach aus ihrem Cache. Die Adresse ändert sich mit jeder neuen Datei, ein Update kommt also trotzdem sofort an.

**Behoben (seit b1 schon auf beta)**
- Spoolman-Reiter fehlte nach einem Neustart von Home Assistant bei ausgeschaltetem Drucker (#17, danke donjo3): Die letzten Köpfe bleiben erhalten, Spoolman wird auch bei ausgeschaltetem Drucker abgefragt.
- Uhr ganz rechts in der Kopfzeile, die Status-Chips links daneben.

Bitte prüfen: eine Test-Spule archivieren/wiederherstellen/löschen, ein Etikett (Druckvorschau reicht), eine neue Spule mit Temperaturen, ein Auftrag mit Startzeit ein paar Minuten voraus (mit und ohne Bett-Rückfrage), die beiden Aufgabenlisten, den Druckdialog mit fälliger Wartung.

## 2.4.0b1

Beta. Guided setup, dashboard templates, clock and own buttons, a print event entity, the compact mini card and a broader self test.

**Setup and dashboards**
- **Guided setup:** after the address, choose *step by step* (power → notifications → Spoolman, each page can be skipped, everything else with its defaults, a list of next steps at the end) or all settings on one page as before.
- **Dashboard templates** in the card's settings: *Full*, *Minimal* or *Maintenance & diagnostics* creates a new sections dashboard from section cards, editable in Home Assistant afterwards (admins).
- **paxx12 settings** (RTSP, SpoolLink, …) to view in the card's settings; changing them stays on paxx12's `/firmware-config/`.

**Card**
- **Clock** on the far right of the header, the state chips to its left (#16, thanks donjo3): hours and minutes in your HA time format, hidden on narrow cards. Option `clock`, off by default.
- **Own buttons** (#16): up to 4 next to *Light*, with Home Assistant's actions (`tap_action`/`hold_action`: navigate, perform action/script, more-info, URL), each shown before, during and/or after the print. Option `buttons`, none by default; set up in the card editor.
- **Light button** switches further lights along (option `light_entities`, e.g. a WLED strip).
- **Mini card** compact like Home Assistant's tile card: tap the icon to switch the printer on/off, one line cycling through the infos every 5 s, progress ring.

**Automations**
- New **print event entity**: fires on finished, cancelled, error, paused, message, first layer, almost done, spool low / runs out, part removable, maintenance, chamber warm – with name, file and message, also without notifications set up. Trigger your own automations on it (WLED, announcements …).

**Self test and repairs**
- **Colliding card names:** when another card also calls itself `custom:snapmaker-u1-card` (sergey08/snapmaker-u1-card, kbaker827/ha-snapmaker-u1), a repair notice says so and how to use `custom:snapmaker-u1-card-ironoxx`; the mini and section cards show it too.
- The self test also checks: power switch and power meter, a matching spool on every loaded head, paxx12 WLAN signal and eMMC wear, the printer's clock against Home Assistant, maintenance due, the status light blueprint, and whether the browser still runs an old card.

**Also**
- Spoolman is refreshed right away after a host restart (before, it could wait up to the refresh interval when the host had only just booted).

Please check: guided setup (e.g. a second test entry), a dashboard template, clock and a button with `navigate` on the tablet, the print event in an automation, the self test.

### Deutsch

Beta. Geführte Einrichtung, Dashboard-Vorlagen, Uhr und eigene Knöpfe, eine Druckereignis-Entität, die kompakte Mini-Karte und ein breiterer Selbsttest.

**Einrichtung und Dashboards**
- **Geführte Einrichtung:** Nach der Adresse wählst du *Schritt für Schritt* (Strom → Benachrichtigungen → Spoolman, jede Seite überspringbar, alles andere mit Standardwerten, zum Schluss eine Liste der nächsten Schritte) oder wie bisher alle Einstellungen auf einer Seite.
- **Dashboard-Vorlagen** in den Einstellungen der Karte: *Voll*, *Minimal* oder *Wartung & Diagnose* legt ein neues Abschnitte-Dashboard aus Bereichs-Karten an, danach in Home Assistant bearbeitbar (Admins).
- **paxx12-Einstellungen** (RTSP, SpoolLink, …) zum Ansehen in den Einstellungen der Karte; geändert wird weiter auf `/firmware-config/` von paxx12.

**Karte**
- **Uhr** ganz rechts in der Kopfzeile, die Status-Chips links daneben (#16, danke donjo3): Stunden und Minuten im Zeitformat deines HA, auf schmalen Karten ausgeblendet. Option `clock`, standardmäßig aus.
- **Eigene Knöpfe** (#16): bis zu 4 neben *Licht*, mit den Aktionen von Home Assistant (`tap_action`/`hold_action`: navigieren, Aktion/Skript, Details, URL), jeweils vor, während und/oder nach dem Druck sichtbar. Option `buttons`, standardmäßig keine; im Karten-Editor einstellbar.
- **Licht-Knopf** schaltet weitere Lampen mit (Option `light_entities`, z. B. eine WLED-Leiste).
- **Mini-Karte** kompakt wie die Kachel-Karte von Home Assistant: Tipp aufs Symbol schaltet den Drucker ein/aus, eine Zeile wechselt alle 5 s durch die Infos, Fortschrittsring.

**Automationen**
- Neue **Druckereignis-Entität**: feuert bei fertig, abgebrochen, Fehler, Pause, Meldung, erste Schicht, gleich fertig, Spule knapp / wird leer, Teil entnehmbar, Wartung, Kammer warm – mit Name, Datei und Meldung, auch ohne eingerichtete Benachrichtigungen. Darauf lassen sich eigene Automationen auslösen (WLED, Ansagen …).

**Selbsttest und Reparaturen**
- **Kollidierende Kartennamen:** Heißt eine andere Karte ebenfalls `custom:snapmaker-u1-card` (sergey08/snapmaker-u1-card, kbaker827/ha-snapmaker-u1), sagt ein Reparatur-Hinweis das und wie man `custom:snapmaker-u1-card-ironoxx` nutzt; Mini- und Bereichs-Karten zeigen es ebenfalls.
- Der Selbsttest prüft zusätzlich: Netzschalter und Leistungsmesser, eine passende Spule an jedem geladenen Kopf, paxx12-WLAN-Signal und eMMC-Verschleiß, die Uhr des Druckers gegen Home Assistant, fällige Wartung, den Status-Licht-Blueprint und ob im Browser noch eine alte Karte läuft.

**Außerdem**
- Spoolman wird nach einem Neustart sofort abgefragt (vorher konnte es kurz nach dem Hochfahren des Rechners bis zum Abfrage-Intervall dauern).

Bitte prüfen: geführte Einrichtung (z. B. ein zweiter Test-Eintrag), eine Dashboard-Vorlage, Uhr und ein Knopf mit `navigate` auf dem Tablet, das Druckereignis in einer Automation, den Selbsttest.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.3.1b1

Beta. The mini card is compact now, like Home Assistant's tile card.

- **Tap the icon** to switch the printer on or off (with a power switch; off only when it is not printing, with a confirmation, as before).
- **One line under the name, cycling every 5 s:** state and power, progress and remaining time, file, end time, layer – a printer message comes first. Cut with "…" when it does not fit, all infos in the tooltip; the next one slides in gently (nothing moves with "reduce motion").
- While printing a thin **ring around the icon** and a bar show the progress; the icon takes the colour of the state (on, printing, paused, error, starting/shutting down pulses softly).
- Smaller spools in the filament row; less padding overall.

Please check: the mini card on the phone and in a sections dashboard next to a tile card, switching on/off via the icon, the cycling line during a print.

### Deutsch

Beta. Die Mini-Karte ist jetzt kompakt wie die Kachel-Karte von Home Assistant.

- **Tipp auf das Symbol** schaltet den Drucker ein oder aus (mit Netzschalter; aus nur, wenn er nicht druckt, mit Rückfrage wie bisher).
- **Eine Zeile unter dem Namen, im Wechsel alle 5 s:** Zustand und Leistung, Fortschritt und Restzeit, Datei, Endzeit, Schicht – eine Druckermeldung kommt zuerst. Mit „…“ gekürzt, wenn es nicht passt, alle Infos im Tooltip; die nächste gleitet sanft herein (mit „Bewegung reduzieren“ bewegt sich nichts).
- Im Druck zeigen ein dünner **Ring um das Symbol** und ein Balken den Fortschritt; das Symbol nimmt die Farbe des Zustands an (an, druckt, Pause, Fehler, Starten/Herunterfahren pulsiert leicht).
- Kleinere Spulen in der Filamentreihe, insgesamt weniger Rand.

Bitte prüfen: die Mini-Karte auf dem Handy und in einem Abschnitte-Dashboard neben einer Kachel-Karte, Ein-/Ausschalten über das Symbol, die wechselnde Zeile im Druck.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.3.0

Moving the head by hand, a second notification group, progress without the slicer's header, Spoolman booking per spool, printer messages in more languages, Simplified Chinese.

**Move the head**
- New pad *Move* in the control tab: X/Y/Z with 0.1 / 1 / 10 / 50 mm steps, *Head to the front* and *Center*. Only after homing, never during a print or while the printer runs something else; moves stay over the plate (X 0–271, Y 0–270, Z ≥ 1 mm), before a fixed position the nozzle goes up to 30 mm. New service `snapmaker_u1_card.move`.

**Notifications**
- **Second notification group** (#15, thanks marcopaganini): own `notify` services and own events, e.g. errors and pauses to another person. On Android group 2 uses its own notification channel *Snapmaker U1 2*, so it can ring with another sound even on the same phone. Each service gets a message once. Empty = no change.

**Progress and Spoolman**
- **Progress counts the G-code only**, like Mainsail/Fluidd: Klipper's value includes the slicer's header with its thumbnails, so a print started at ~1 % and the last percent jumped. Now from Moonraker's `gcode_start_byte`/`gcode_end_byte`.
- **Spoolman booking per spool:** Moonraker's own Spoolman books only its active spool. Without SpoolLink the integration now notes which spool that was and books the other spools itself after the print (before, nobody booked them). The run-out forecast uses the same knowledge.

**Printer messages**
- Firmware messages and hints also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (card and push).
- **History** of the last 15 messages in the system tab (folded), also as attribute `log` of the printer messages sensor.

**Also**
- **Simplified Chinese** for the card (#14, thanks HYYYQZ).
- **Status light blueprint version 4:** optional pulse of the lights and a sound on speakers when the print is done.
- **paxx12:** WLAN signal and eMMC wear as diagnostic sensors (and in the system tab); hints to `/firmware-config/` (RTSP, SpoolLink) only when paxx12 runs.
- Spool fill level also in the mini card and in the print dialog.

### Deutsch

Kopf von Hand verfahren, zweite Benachrichtigungsgruppe, Fortschritt ohne Slicer-Kopf, Spoolman-Abbuchung je Spule, Druckermeldungen in mehr Sprachen, vereinfachtes Chinesisch.

**Kopf verfahren**
- Neues Steuerkreuz *Verfahren* im Steuerungs-Reiter: X/Y/Z in Schritten von 0,1 / 1 / 10 / 50 mm, *Kopf nach vorne* und *Mitte*. Nur nach einer Referenzfahrt, nie während eines Drucks oder während der Drucker etwas anderes tut; die Bewegungen bleiben über der Platte (X 0–271, Y 0–270, Z ≥ 1 mm), vor einer festen Position fährt die Düse auf 30 mm hoch. Neuer Dienst `snapmaker_u1_card.move`.

**Benachrichtigungen**
- **Zweite Benachrichtigungsgruppe** (#15, danke marcopaganini): eigene `notify`-Dienste und eigene Anlässe, z. B. Fehler und Pausen an eine andere Person. Unter Android nutzt Gruppe 2 den eigenen Benachrichtigungskanal *Snapmaker U1 2* und kann so auch auf demselben Handy mit anderem Ton klingeln. Jeder Dienst bekommt eine Meldung nur einmal. Leer = keine Änderung.

**Fortschritt und Spoolman**
- **Der Fortschritt zählt nur den G-Code**, wie in Mainsail/Fluidd: Klippers Wert enthält den Kopf des Slicers mit den Vorschaubildern, dadurch begann ein Druck bei ~1 % und das letzte Prozent sprang. Jetzt aus `gcode_start_byte`/`gcode_end_byte` von Moonraker.
- **Spoolman-Abbuchung je Spule:** Der Spoolman von Moonraker bucht nur seine aktive Spule ab. Ohne SpoolLink merkt sich die Integration jetzt, welche Spule das war, und bucht die übrigen Spulen nach dem Druck selbst ab (bisher hat sie niemand gebucht). Die Leer-Vorhersage nutzt dasselbe Wissen.

**Druckermeldungen**
- Firmware-Meldungen und Hinweise auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (Karte und Push).
- **Verlauf** der letzten 15 Meldungen im System-Reiter (eingeklappt), auch als Attribut `log` des Druckermeldungen-Sensors.

**Außerdem**
- **Vereinfachtes Chinesisch** für die Karte (#14, danke HYYYQZ).
- **Status-Licht-Blueprint Version 4:** auf Wunsch Pulsieren der Lampen und ein Ton über Lautsprecher am Druckende.
- **paxx12:** WLAN-Signal und eMMC-Verschleiß als Diagnose-Sensoren (und im System-Reiter); Hinweise auf `/firmware-config/` (RTSP, SpoolLink) nur, wenn paxx12 läuft.
- Füllstand der Spulen auch in der Mini-Karte und im Druckdialog.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.3.0b1

Beta. Moving the head by hand, a second notification group, progress without the slicer's header, Spoolman booking per spool, printer messages in more languages, Simplified Chinese.

**Move the head**
- New pad *Move* in the control tab: X/Y/Z with 0.1 / 1 / 10 / 50 mm steps, *Head to the front* and *Center*. Only after homing, never during a print or while the printer runs something else; moves stay over the plate (X 0–271, Y 0–270, Z ≥ 1 mm), before a fixed position the nozzle goes up to 30 mm. New service `snapmaker_u1_card.move`.

**Notifications**
- **Second notification group** (#15, thanks marcopaganini): own `notify` services and own events, e.g. errors and pauses to another person. On Android group 2 uses its own notification channel *Snapmaker U1 2*, so it can ring with another sound even on the same phone. Each service gets a message once. Empty = no change.

**Progress and Spoolman**
- **Progress counts the G-code only**, like Mainsail/Fluidd: Klipper's value includes the slicer's header with its thumbnails, so a print started at ~1 % and the last percent jumped. Now from Moonraker's `gcode_start_byte`/`gcode_end_byte`.
- **Spoolman booking per spool:** Moonraker's own Spoolman books only its active spool. Without SpoolLink the integration now notes which spool that was and books the other spools itself after the print (before, nobody booked them). The run-out forecast uses the same knowledge.

**Printer messages**
- Firmware messages and hints also in **Spanish, French, Italian, Dutch, Portuguese and Turkish** (card and push).
- **History** of the last 15 messages in the system tab (folded), also as attribute `log` of the printer messages sensor.

**Also**
- **Simplified Chinese** for the card (#14, thanks HYYYQZ).
- **Status light blueprint version 4:** optional pulse of the lights and a sound on speakers when the print is done.
- **paxx12:** WLAN signal and eMMC wear as diagnostic sensors (and in the system tab); hints to `/firmware-config/` (RTSP, SpoolLink) only when paxx12 runs.
- Spool fill level also in the mini card and in the print dialog.

Please check: the *Move* pad (steps, front/center) after homing, group 2 with a second phone or channel, progress at the start of a print, a print with the Moonraker Spoolman but without SpoolLink if you have that, a firmware message in another language.

### Deutsch

Beta. Kopf von Hand verfahren, zweite Benachrichtigungsgruppe, Fortschritt ohne Slicer-Kopf, Spoolman-Abbuchung je Spule, Druckermeldungen in mehr Sprachen, vereinfachtes Chinesisch.

**Kopf verfahren**
- Neues Steuerkreuz *Verfahren* im Steuerungs-Reiter: X/Y/Z in Schritten von 0,1 / 1 / 10 / 50 mm, *Kopf nach vorne* und *Mitte*. Nur nach einer Referenzfahrt, nie während eines Drucks oder während der Drucker etwas anderes tut; die Bewegungen bleiben über der Platte (X 0–271, Y 0–270, Z ≥ 1 mm), vor einer festen Position fährt die Düse auf 30 mm hoch. Neuer Dienst `snapmaker_u1_card.move`.

**Benachrichtigungen**
- **Zweite Benachrichtigungsgruppe** (#15, danke marcopaganini): eigene `notify`-Dienste und eigene Anlässe, z. B. Fehler und Pausen an eine andere Person. Unter Android nutzt Gruppe 2 den eigenen Benachrichtigungskanal *Snapmaker U1 2* und kann so auch auf demselben Handy mit anderem Ton klingeln. Jeder Dienst bekommt eine Meldung nur einmal. Leer = keine Änderung.

**Fortschritt und Spoolman**
- **Der Fortschritt zählt nur den G-Code**, wie in Mainsail/Fluidd: Klippers Wert enthält den Kopf des Slicers mit den Vorschaubildern, dadurch begann ein Druck bei ~1 % und das letzte Prozent sprang. Jetzt aus `gcode_start_byte`/`gcode_end_byte` von Moonraker.
- **Spoolman-Abbuchung je Spule:** Der Spoolman von Moonraker bucht nur seine aktive Spule ab. Ohne SpoolLink merkt sich die Integration jetzt, welche Spule das war, und bucht die übrigen Spulen nach dem Druck selbst ab (bisher hat sie niemand gebucht). Die Leer-Vorhersage nutzt dasselbe Wissen.

**Druckermeldungen**
- Firmware-Meldungen und Hinweise auch auf **Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch und Türkisch** (Karte und Push).
- **Verlauf** der letzten 15 Meldungen im System-Reiter (eingeklappt), auch als Attribut `log` des Druckermeldungen-Sensors.

**Außerdem**
- **Vereinfachtes Chinesisch** für die Karte (#14, danke HYYYQZ).
- **Status-Licht-Blueprint Version 4:** auf Wunsch Pulsieren der Lampen und ein Ton über Lautsprecher am Druckende.
- **paxx12:** WLAN-Signal und eMMC-Verschleiß als Diagnose-Sensoren (und im System-Reiter); Hinweise auf `/firmware-config/` (RTSP, SpoolLink) nur, wenn paxx12 läuft.
- Füllstand der Spulen auch in der Mini-Karte und im Druckdialog.

Bitte prüfen: das Steuerkreuz *Verfahren* (Schritte, vorne/Mitte) nach einer Referenzfahrt, Gruppe 2 mit einem zweiten Handy oder Kanal, den Fortschritt am Druckstart, falls vorhanden einen Druck mit Moonraker-Spoolman ohne SpoolLink, eine Firmware-Meldung in einer anderen Sprache.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.2

Fix for the spool run-out forecast, plus the fixes of 2.2.1 and everything new in 2.2.

**Fixed in 2.2.2**
- **"Empty in ~0 min" while the spool is enough:** with SpoolLink (paxx12) or Moonraker's Spoolman the spool is booked during the print, so Spoolman's remainder already lacks what was used so far. The forecast compared it with the filament of the whole print and warned too early. It now adds back what was used, warns only when the rest of the print needs more than is left, and never shows "0 min" for a point that has already passed.

**Fixed in 2.2.1**
- **Layer view with many objects no longer breaks the card** (#12, thanks GeeBee93): long object names are cut with "…" (full name on hover), an open object list scrolls inside itself instead of growing, and it can never make its column wider – in Safari it squeezed the camera column. New option `exclude_objects: false` (also in the editor) hides the object list and the outlines completely.
- Status without repetition: "Resonance test" instead of "Resonance test · Measuring resonance" (same for flow, bed mesh, loading/unloading …).
- No "Printer is ready" under the status on the camera while a calibration or another machine state runs.
- System tab: a long firmware value (paxx12) wraps instead of cutting the name to "Firmw…".

**New in 2.2**

**Building blocks**
- New card *Snapmaker U1 – Section* (`custom:snapmaker-u1-section-card`): single sections of the card – camera, print job, heads, bed mesh, console, maintenance, messages … – as cards of their own, to arrange freely in a *Sections* dashboard. Pick the sections in the editor (each with a short description); their order counts. With one section the Home Assistant card frame is the panel itself.
- `show:` now also sets the order (`layout: scroll` and the section card); new `layout: bare` (only the sections, no head, no tabs).

**What the printer is doing**
- New sensor *Machine state* from Snapmaker's own `machine_state_manager`: calibration (XYZ, bed, flow, resonance), loading/unloading, firmware update, fault … with the current step and head as attributes. The card shows it in the status outside a print, e.g. "XYZ calibration · Nozzle cooling down (Head 2)".
- **Auto-off and idle-off no longer switch off during a calibration** (thanks to TheKlonko on Reddit): anything Klipper does outside a print counts as busy; the after-print delay starts again afterwards. During a firmware update the power is never cut, not even with `force`.
- New section *Messages*: firmware errors, a fault state, a step waiting for a confirmation on the display ("Confirm at the printer") and feeder faults – or "No messages".

**Load / unload with checks**
- *Load* only when filament waits at the feeder and none is in the head, *Unload* only with filament in the head; otherwise the button is off and says why. The new service `snapmaker_u1_card.filament` refuses the same way.
- Afterwards the head sensor is checked; picking and parking a head is checked too. Errors show as a short message in the card instead of a pop-up.

**paxx12 Extended Firmware**
- Detected via its `/firmware-config/`: the system tab shows "paxx12 2.0.0-paxx12-24 · up to date (base 2.0.0.205)", the self test has its own line, the firmware update entity compares with paxx12's releases (with a note not to use the stock update).

**Overview**
- **Printer display on the overview** at its real size, no empty frame (paxx12). Option `display_place`: `overview` (default), `tab` or `off`.
- **Slicer preview in the running print** next to file name and progress.
- **Spools show their fill level** from Spoolman, larger and with a light edge so black filament stands out; the spool of the printing head turns slowly (off with "reduce motion").
- **Usage of the last print per head** as bars in the spool colours; tap for the details (Spoolman spool, before → after).

**Controls and look**
- Speed quick buttons **85 / 100 / 115 %**, flow 95 / 100 / 105 %; current value marked. Own values with `speed_presets` / `flow_presets`.
- **Bed mesh** uses the panel width with heights in every cell (up to 12 × 12 points); off with `mesh_values: false`.
- **Bigger buttons** for touch: lock, display touch, zoom and quick buttons.
- One font with even digit widths (monospace only in the G-code console), fewer font sizes.
- Layer view: the object list for excluding is folded by default.

### Deutsch

Korrektur der Vorhersage „Spule wird leer“, dazu die Korrekturen aus 2.2.1 und alles Neue aus 2.2.

**Behoben in 2.2.2**
- **„leer in ~0 min“, obwohl die Spule reicht:** Mit SpoolLink (paxx12) oder dem Spoolman von Moonraker wird schon während des Drucks abgebucht, der Rest in Spoolman ist also bereits um das Verbrauchte kleiner. Die Vorhersage hat ihn mit dem Filament des ganzen Drucks verglichen und zu früh gewarnt. Jetzt wird das Verbrauchte wieder dazugerechnet, gewarnt wird nur, wenn der restliche Druck mehr braucht, als noch da ist, und ein schon vergangener Zeitpunkt erscheint nie als „0 min“.

**Behoben in 2.2.1**
- **Schichtansicht mit vielen Objekten zerlegt die Karte nicht mehr** (#12, danke GeeBee93): lange Objektnamen werden mit „…“ gekürzt (voller Name beim Darüberfahren), eine geöffnete Objektliste scrollt in sich, statt zu wachsen, und kann ihre Spalte nie breiter machen – in Safari hat sie die Kameraspalte zusammengedrückt. Neue Option `exclude_objects: false` (auch im Editor) blendet Objektliste und Umrisse ganz aus.
- Status ohne Wiederholung: „Resonanzmessung“ statt „Resonanzmessung · Resonanz wird gemessen“ (ebenso Fluss, Bettnivellierung, Laden/Entladen …).
- Kein „Printer is ready“ mehr unter dem Status auf der Kamera, während eine Kalibrierung oder ein anderer Maschinenzustand läuft.
- System-Reiter: Ein langer Firmware-Wert (paxx12) bricht um, statt den Namen auf „Firmw…“ zu kürzen.

**Neu in 2.2**

**Bausteine**
- Neue Karte *Snapmaker U1 – Bereich* (`custom:snapmaker-u1-section-card`): einzelne Bereiche der Karte – Kamera, Druckauftrag, Köpfe, Bettnivellierung, Konsole, Wartung, Meldungen … – als eigene Karten, frei anzuordnen in einem *Abschnitte*-Dashboard. Bereiche im Editor wählen (jeder mit kurzer Beschreibung); die Reihenfolge zählt. Mit einem Bereich ist der Kartenrahmen von Home Assistant selbst das Panel.
- `show:` legt jetzt auch die Reihenfolge fest (`layout: scroll` und die Bereichs-Karte); neu `layout: bare` (nur die Bereiche, ohne Kopf und Reiter).

**Was der Drucker gerade macht**
- Neuer Sensor *Maschinenstatus* aus Snapmakers eigenem `machine_state_manager`: Kalibrierung (XYZ, Bett, Fluss, Resonanz), Laden/Entladen, Firmware-Update, Störung … mit aktuellem Schritt und Kopf als Attribute. Die Karte zeigt das außerhalb eines Drucks im Status, z. B. „XYZ-Kalibrierung · Düse kühlt ab (Kopf 2)“.
- **Auto-Aus und Leerlauf-Aus schalten nicht mehr während einer Kalibrierung ab** (danke an TheKlonko auf Reddit): alles, was Klipper außerhalb eines Drucks tut, zählt als beschäftigt; die Wartezeit nach dem Druck beginnt danach neu. Während eines Firmware-Updates wird nie abgeschaltet, auch nicht mit `force`.
- Neuer Bereich *Meldungen*: Firmware-Fehler, ein Störungszustand, ein Schritt, der am Display auf Bestätigung wartet („Am Drucker bestätigen“), und Störungen am Einzug – oder „Keine Meldungen“.

**Laden / Entladen mit Prüfung**
- *Laden* nur, wenn Filament am Einzug wartet und keins im Kopf ist, *Entladen* nur mit Filament im Kopf; sonst ist der Knopf aus und sagt warum. Der neue Dienst `snapmaker_u1_card.filament` lehnt genauso ab.
- Danach wird der Sensor im Kopf geprüft; Kopf aufnehmen und ablegen wird ebenso geprüft. Fehler erscheinen als kurze Meldung in der Karte statt als Pop-up.

**paxx12 Extended Firmware**
- Erkannt über ihre `/firmware-config/`: Der System-Reiter zeigt „paxx12 2.0.0-paxx12-24 · aktuell (Basis 2.0.0.205)“, der Selbsttest hat eine eigene Zeile, die Firmware-Update-Entität vergleicht mit den paxx12-Releases (mit dem Hinweis, nicht das Stock-Update zu nehmen).

**Übersicht**
- **Druckerdisplay in der Übersicht** in echter Größe, ohne leeren Rahmen (paxx12). Option `display_place`: `overview` (Standard), `tab` oder `off`.
- **Vorschaubild des Slicers im laufenden Druck** neben Dateiname und Fortschritt.
- **Spulen zeigen ihren Füllstand** aus Spoolman, größer und mit hellem Rand, damit schwarzes Filament sichtbar bleibt; die Spule des druckenden Kopfs dreht sich langsam (aus bei „Bewegung reduzieren“).
- **Verbrauch des letzten Drucks je Kopf** als Balken in den Spulenfarben; antippen zeigt die Details (Spoolman-Spule, vorher → nachher).

**Bedienung und Aussehen**
- Schnellwahl Geschwindigkeit **85 / 100 / 115 %**, Flussrate 95 / 100 / 105 %; aktueller Wert markiert. Eigene Werte mit `speed_presets` / `flow_presets`.
- **Bettnivellierung** nutzt die Panelbreite, mit Höhenwerten in jeder Kachel (bis 12 × 12 Punkte); abschaltbar mit `mesh_values: false`.
- **Größere Knöpfe** zum Antippen: Sperre, Display-Touch, Zoom und Schnellwahl.
- Eine Schrift mit gleich breiten Ziffern (Monospace nur in der G-Code-Konsole), weniger Schriftgrößen.
- Schichtansicht: Die Objektliste zum Ausschließen ist standardmäßig eingeklappt.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.2b1

Beta. Fix for the spool run-out forecast.

- **"Empty in ~0 min" while the spool is enough:** with SpoolLink (paxx12) or Moonraker's Spoolman the spool is booked during the print, so Spoolman's remainder already lacks what was used so far. The forecast compared it with the filament of the whole print and warned too early. It now adds back what was used, warns only when the rest of the print needs more than is left, and never shows "0 min" for a point that has already passed.

Please check: a print where a spool is low but enough (no warning), and one where it really runs short.

### Deutsch

Beta. Korrektur der Vorhersage „Spule wird leer“.

- **„leer in ~0 min“, obwohl die Spule reicht:** Mit SpoolLink (paxx12) oder dem Spoolman von Moonraker wird schon während des Drucks abgebucht, der Rest in Spoolman ist also bereits um das Verbrauchte kleiner. Die Vorhersage hat ihn mit dem Filament des ganzen Drucks verglichen und zu früh gewarnt. Jetzt wird das Verbrauchte wieder dazugerechnet, gewarnt wird nur, wenn der restliche Druck mehr braucht, als noch da ist, und ein schon vergangener Zeitpunkt erscheint nie als „0 min“.

Bitte prüfen: ein Druck, bei dem eine Spule knapp ist, aber reicht (keine Warnung), und einer, bei dem sie wirklich zu wenig hat.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.1

Fixes for 2.2.0, plus everything new in 2.2.

**Fixed in 2.2.1**
- **Layer view with many objects no longer breaks the card** (#12, thanks GeeBee93): long object names are cut with "…" (full name on hover), an open object list scrolls inside itself instead of growing, and it can never make its column wider – in Safari it squeezed the camera column. New option `exclude_objects: false` (also in the editor) hides the object list and the outlines completely.
- Status without repetition: "Resonance test" instead of "Resonance test · Measuring resonance" (same for flow, bed mesh, loading/unloading …).
- No "Printer is ready" under the status on the camera while a calibration or another machine state runs.
- System tab: a long firmware value (paxx12) wraps instead of cutting the name to "Firmw…".

**New in 2.2**

**Building blocks**
- New card *Snapmaker U1 – Section* (`custom:snapmaker-u1-section-card`): single sections of the card – camera, print job, heads, bed mesh, console, maintenance, messages … – as cards of their own, to arrange freely in a *Sections* dashboard. Pick the sections in the editor (each with a short description); their order counts. With one section the Home Assistant card frame is the panel itself.
- `show:` now also sets the order (`layout: scroll` and the section card); new `layout: bare` (only the sections, no head, no tabs).

**What the printer is doing**
- New sensor *Machine state* from Snapmaker's own `machine_state_manager`: calibration (XYZ, bed, flow, resonance), loading/unloading, firmware update, fault … with the current step and head as attributes. The card shows it in the status outside a print, e.g. "XYZ calibration · Nozzle cooling down (Head 2)".
- **Auto-off and idle-off no longer switch off during a calibration** (thanks to TheKlonko on Reddit): anything Klipper does outside a print counts as busy; the after-print delay starts again afterwards. During a firmware update the power is never cut, not even with `force`.
- New section *Messages*: firmware errors, a fault state, a step waiting for a confirmation on the display ("Confirm at the printer") and feeder faults – or "No messages".

**Load / unload with checks**
- *Load* only when filament waits at the feeder and none is in the head, *Unload* only with filament in the head; otherwise the button is off and says why. The new service `snapmaker_u1_card.filament` refuses the same way.
- Afterwards the head sensor is checked; picking and parking a head is checked too. Errors show as a short message in the card instead of a pop-up.

**paxx12 Extended Firmware**
- Detected via its `/firmware-config/`: the system tab shows "paxx12 2.0.0-paxx12-24 · up to date (base 2.0.0.205)", the self test has its own line, the firmware update entity compares with paxx12's releases (with a note not to use the stock update).

**Overview**
- **Printer display on the overview** at its real size, no empty frame (paxx12). Option `display_place`: `overview` (default), `tab` or `off`.
- **Slicer preview in the running print** next to file name and progress.
- **Spools show their fill level** from Spoolman, larger and with a light edge so black filament stands out; the spool of the printing head turns slowly (off with "reduce motion").
- **Usage of the last print per head** as bars in the spool colours; tap for the details (Spoolman spool, before → after).

**Controls and look**
- Speed quick buttons **85 / 100 / 115 %**, flow 95 / 100 / 105 %; current value marked. Own values with `speed_presets` / `flow_presets`.
- **Bed mesh** uses the panel width with heights in every cell (up to 12 × 12 points); off with `mesh_values: false`.
- **Bigger buttons** for touch: lock, display touch, zoom and quick buttons.
- One font with even digit widths (monospace only in the G-code console), fewer font sizes.
- Layer view: the object list for excluding is folded by default.

### Deutsch

Korrekturen für 2.2.0, dazu alles Neue aus 2.2.

**Behoben in 2.2.1**
- **Schichtansicht mit vielen Objekten zerlegt die Karte nicht mehr** (#12, danke GeeBee93): lange Objektnamen werden mit „…“ gekürzt (voller Name beim Darüberfahren), eine geöffnete Objektliste scrollt in sich, statt zu wachsen, und kann ihre Spalte nie breiter machen – in Safari hat sie die Kameraspalte zusammengedrückt. Neue Option `exclude_objects: false` (auch im Editor) blendet Objektliste und Umrisse ganz aus.
- Status ohne Wiederholung: „Resonanzmessung“ statt „Resonanzmessung · Resonanz wird gemessen“ (ebenso Fluss, Bettnivellierung, Laden/Entladen …).
- Kein „Printer is ready“ mehr unter dem Status auf der Kamera, während eine Kalibrierung oder ein anderer Maschinenzustand läuft.
- System-Reiter: Ein langer Firmware-Wert (paxx12) bricht um, statt den Namen auf „Firmw…“ zu kürzen.

**Neu in 2.2**

**Bausteine**
- Neue Karte *Snapmaker U1 – Bereich* (`custom:snapmaker-u1-section-card`): einzelne Bereiche der Karte – Kamera, Druckauftrag, Köpfe, Bettnivellierung, Konsole, Wartung, Meldungen … – als eigene Karten, frei anzuordnen in einem *Abschnitte*-Dashboard. Bereiche im Editor wählen (jeder mit kurzer Beschreibung); die Reihenfolge zählt. Mit einem Bereich ist der Kartenrahmen von Home Assistant selbst das Panel.
- `show:` legt jetzt auch die Reihenfolge fest (`layout: scroll` und die Bereichs-Karte); neu `layout: bare` (nur die Bereiche, ohne Kopf und Reiter).

**Was der Drucker gerade macht**
- Neuer Sensor *Maschinenstatus* aus Snapmakers eigenem `machine_state_manager`: Kalibrierung (XYZ, Bett, Fluss, Resonanz), Laden/Entladen, Firmware-Update, Störung … mit aktuellem Schritt und Kopf als Attribute. Die Karte zeigt das außerhalb eines Drucks im Status, z. B. „XYZ-Kalibrierung · Düse kühlt ab (Kopf 2)“.
- **Auto-Aus und Leerlauf-Aus schalten nicht mehr während einer Kalibrierung ab** (danke an TheKlonko auf Reddit): alles, was Klipper außerhalb eines Drucks tut, zählt als beschäftigt; die Wartezeit nach dem Druck beginnt danach neu. Während eines Firmware-Updates wird nie abgeschaltet, auch nicht mit `force`.
- Neuer Bereich *Meldungen*: Firmware-Fehler, ein Störungszustand, ein Schritt, der am Display auf Bestätigung wartet („Am Drucker bestätigen“), und Störungen am Einzug – oder „Keine Meldungen“.

**Laden / Entladen mit Prüfung**
- *Laden* nur, wenn Filament am Einzug wartet und keins im Kopf ist, *Entladen* nur mit Filament im Kopf; sonst ist der Knopf aus und sagt warum. Der neue Dienst `snapmaker_u1_card.filament` lehnt genauso ab.
- Danach wird der Sensor im Kopf geprüft; Kopf aufnehmen und ablegen wird ebenso geprüft. Fehler erscheinen als kurze Meldung in der Karte statt als Pop-up.

**paxx12 Extended Firmware**
- Erkannt über ihre `/firmware-config/`: Der System-Reiter zeigt „paxx12 2.0.0-paxx12-24 · aktuell (Basis 2.0.0.205)“, der Selbsttest hat eine eigene Zeile, die Firmware-Update-Entität vergleicht mit den paxx12-Releases (mit dem Hinweis, nicht das Stock-Update zu nehmen).

**Übersicht**
- **Druckerdisplay in der Übersicht** in echter Größe, ohne leeren Rahmen (paxx12). Option `display_place`: `overview` (Standard), `tab` oder `off`.
- **Vorschaubild des Slicers im laufenden Druck** neben Dateiname und Fortschritt.
- **Spulen zeigen ihren Füllstand** aus Spoolman, größer und mit hellem Rand, damit schwarzes Filament sichtbar bleibt; die Spule des druckenden Kopfs dreht sich langsam (aus bei „Bewegung reduzieren“).
- **Verbrauch des letzten Drucks je Kopf** als Balken in den Spulenfarben; antippen zeigt die Details (Spoolman-Spule, vorher → nachher).

**Bedienung und Aussehen**
- Schnellwahl Geschwindigkeit **85 / 100 / 115 %**, Flussrate 95 / 100 / 105 %; aktueller Wert markiert. Eigene Werte mit `speed_presets` / `flow_presets`.
- **Bettnivellierung** nutzt die Panelbreite, mit Höhenwerten in jeder Kachel (bis 12 × 12 Punkte); abschaltbar mit `mesh_values: false`.
- **Größere Knöpfe** zum Antippen: Sperre, Display-Touch, Zoom und Schnellwahl.
- Eine Schrift mit gleich breiten Ziffern (Monospace nur in der G-Code-Konsole), weniger Schriftgrößen.
- Schichtansicht: Die Objektliste zum Ausschließen ist standardmäßig eingeklappt.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.1b1

Beta. Fixes for 2.2.0.

- **Layer view with many objects no longer breaks the card** (#12, thanks GeeBee93): long object names are cut with "…" (full name on hover), an open object list scrolls inside itself instead of growing, and it can never make its column wider – in Safari it squeezed the camera column. New option `exclude_objects: false` (also in the editor) hides the object list and the outlines completely.
- Status without repetition: "Resonance test" instead of "Resonance test · Measuring resonance" (same for flow, bed mesh, loading/unloading …).
- No "Printer is ready" under the status on the camera while a calibration or another machine state runs.
- System tab: a long firmware value (paxx12) wraps instead of cutting the name to "Firmw…".

Please check: layer view with a print of many parts (list open and closed, `exclude_objects: false`), the status text during a calibration, the firmware line on the phone.

### Deutsch

Beta. Korrekturen für 2.2.0.

- **Schichtansicht mit vielen Objekten zerlegt die Karte nicht mehr** (#12, danke GeeBee93): lange Objektnamen werden mit „…“ gekürzt (voller Name beim Darüberfahren), eine geöffnete Objektliste scrollt in sich, statt zu wachsen, und kann ihre Spalte nie breiter machen – in Safari hat sie die Kameraspalte zusammengedrückt. Neue Option `exclude_objects: false` (auch im Editor) blendet Objektliste und Umrisse ganz aus.
- Status ohne Wiederholung: „Resonanzmessung“ statt „Resonanzmessung · Resonanz wird gemessen“ (ebenso Fluss, Bettnivellierung, Laden/Entladen …).
- Kein „Printer is ready“ mehr unter dem Status auf der Kamera, während eine Kalibrierung oder ein anderer Maschinenzustand läuft.
- System-Reiter: Ein langer Firmware-Wert (paxx12) bricht um, statt den Namen auf „Firmw…“ zu kürzen.

Bitte prüfen: Schichtansicht bei einem Druck mit vielen Teilen (Liste offen und zu, `exclude_objects: false`), den Statustext während einer Kalibrierung, die Firmware-Zeile auf dem Handy.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.0

Building blocks for your own dashboard, a printer that tells what it is doing, loading/unloading with checks and paxx12 detection.

**Building blocks**
- New card *Snapmaker U1 – Section* (`custom:snapmaker-u1-section-card`): single sections of the card – camera, print job, heads, bed mesh, console, maintenance, messages … – as cards of their own, to arrange freely in a *Sections* dashboard. Pick the sections in the editor (each with a short description); their order counts. With one section the Home Assistant card frame is the panel itself.
- `show:` now also sets the order (`layout: scroll` and the section card); new `layout: bare` (only the sections, no head, no tabs).

**What the printer is doing**
- New sensor *Machine state* from Snapmaker's own `machine_state_manager`: calibration (XYZ, bed, flow, resonance), loading/unloading, firmware update, fault … with the current step and head as attributes. The card shows it in the status outside a print, e.g. "XYZ calibration · Nozzle cooling down (Head 2)".
- **Auto-off and idle-off no longer switch off during a calibration** (thanks to TheKlonko on Reddit): anything Klipper does outside a print counts as busy; the after-print delay starts again afterwards. During a firmware update the power is never cut, not even with `force`.
- New section *Messages*: firmware errors, a fault state, a step waiting for a confirmation on the display ("Confirm at the printer") and feeder faults – or "No messages".

**Load / unload with checks**
- *Load* only when filament waits at the feeder and none is in the head, *Unload* only with filament in the head; otherwise the button is off and says why. The new service `snapmaker_u1_card.filament` refuses the same way.
- Afterwards the head sensor is checked; picking and parking a head is checked too. Errors show as a short message in the card instead of a pop-up.

**paxx12 Extended Firmware**
- Detected via its `/firmware-config/`: the system tab shows "paxx12 2.0.0-paxx12-24 · up to date (base 2.0.0.205)", the self test has its own line, the firmware update entity compares with paxx12's releases (with a note not to use the stock update).

**Overview**
- **Printer display on the overview** at its real size, no empty frame (paxx12). Option `display_place`: `overview` (default), `tab` or `off`.
- **Slicer preview in the running print** next to file name and progress.
- **Spools show their fill level** from Spoolman, larger and with a light edge so black filament stands out; the spool of the printing head turns slowly (off with "reduce motion").
- **Usage of the last print per head** as bars in the spool colours; tap for the details (Spoolman spool, before → after).

**Controls and look**
- Speed quick buttons **85 / 100 / 115 %**, flow 95 / 100 / 105 %; current value marked. Own values with `speed_presets` / `flow_presets`.
- **Bed mesh** uses the panel width with heights in every cell (up to 12 × 12 points); off with `mesh_values: false`.
- **Bigger buttons** for touch: lock, display touch, zoom and quick buttons.
- One font with even digit widths (monospace only in the G-code console), fewer font sizes.
- Layer view: the object list for excluding is folded by default.

### Deutsch

Bausteine für das eigene Dashboard, ein Drucker, der sagt, was er gerade macht, Laden/Entladen mit Prüfung und paxx12-Erkennung.

**Bausteine**
- Neue Karte *Snapmaker U1 – Bereich* (`custom:snapmaker-u1-section-card`): einzelne Bereiche der Karte – Kamera, Druckauftrag, Köpfe, Bettnivellierung, Konsole, Wartung, Meldungen … – als eigene Karten, frei anzuordnen in einem *Abschnitte*-Dashboard. Bereiche im Editor wählen (jeder mit kurzer Beschreibung); die Reihenfolge zählt. Mit einem Bereich ist der Kartenrahmen von Home Assistant selbst das Panel.
- `show:` legt jetzt auch die Reihenfolge fest (`layout: scroll` und die Bereichs-Karte); neu `layout: bare` (nur die Bereiche, ohne Kopf und Reiter).

**Was der Drucker gerade macht**
- Neuer Sensor *Maschinenstatus* aus Snapmakers eigenem `machine_state_manager`: Kalibrierung (XYZ, Bett, Fluss, Resonanz), Laden/Entladen, Firmware-Update, Störung … mit aktuellem Schritt und Kopf als Attribute. Die Karte zeigt das außerhalb eines Drucks im Status, z. B. „XYZ-Kalibrierung · Düse kühlt ab (Kopf 2)“.
- **Auto-Aus und Leerlauf-Aus schalten nicht mehr während einer Kalibrierung ab** (danke an TheKlonko auf Reddit): alles, was Klipper außerhalb eines Drucks tut, zählt als beschäftigt; die Wartezeit nach dem Druck beginnt danach neu. Während eines Firmware-Updates wird nie abgeschaltet, auch nicht mit `force`.
- Neuer Bereich *Meldungen*: Firmware-Fehler, ein Störungszustand, ein Schritt, der am Display auf Bestätigung wartet („Am Drucker bestätigen“), und Störungen am Einzug – oder „Keine Meldungen“.

**Laden / Entladen mit Prüfung**
- *Laden* nur, wenn Filament am Einzug wartet und keins im Kopf ist, *Entladen* nur mit Filament im Kopf; sonst ist der Knopf aus und sagt warum. Der neue Dienst `snapmaker_u1_card.filament` lehnt genauso ab.
- Danach wird der Sensor im Kopf geprüft; Kopf aufnehmen und ablegen wird ebenso geprüft. Fehler erscheinen als kurze Meldung in der Karte statt als Pop-up.

**paxx12 Extended Firmware**
- Erkannt über ihre `/firmware-config/`: Der System-Reiter zeigt „paxx12 2.0.0-paxx12-24 · aktuell (Basis 2.0.0.205)“, der Selbsttest hat eine eigene Zeile, die Firmware-Update-Entität vergleicht mit den paxx12-Releases (mit dem Hinweis, nicht das Stock-Update zu nehmen).

**Übersicht**
- **Druckerdisplay in der Übersicht** in echter Größe, ohne leeren Rahmen (paxx12). Option `display_place`: `overview` (Standard), `tab` oder `off`.
- **Vorschaubild des Slicers im laufenden Druck** neben Dateiname und Fortschritt.
- **Spulen zeigen ihren Füllstand** aus Spoolman, größer und mit hellem Rand, damit schwarzes Filament sichtbar bleibt; die Spule des druckenden Kopfs dreht sich langsam (aus bei „Bewegung reduzieren“).
- **Verbrauch des letzten Drucks je Kopf** als Balken in den Spulenfarben; antippen zeigt die Details (Spoolman-Spule, vorher → nachher).

**Bedienung und Aussehen**
- Schnellwahl Geschwindigkeit **85 / 100 / 115 %**, Flussrate 95 / 100 / 105 %; aktueller Wert markiert. Eigene Werte mit `speed_presets` / `flow_presets`.
- **Bettnivellierung** nutzt die Panelbreite, mit Höhenwerten in jeder Kachel (bis 12 × 12 Punkte); abschaltbar mit `mesh_values: false`.
- **Größere Knöpfe** zum Antippen: Sperre, Display-Touch, Zoom und Schnellwahl.
- Eine Schrift mit gleich breiten Ziffern (Monospace nur in der G-Code-Konsole), weniger Schriftgrößen.
- Schichtansicht: Die Objektliste zum Ausschließen ist standardmäßig eingeklappt.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.0b2

Beta. The printer tells more: what it is doing, what went wrong, which firmware runs – and loading/unloading only when it can work.

**What the printer is doing**
- New sensor *Machine state* from Snapmaker's own `machine_state_manager`: calibration (XYZ, bed, flow, resonance), loading/unloading, firmware update, fault … with the current step (e.g. *nozzle cooling down*) and head as attributes. The card shows it in the status outside a print, e.g. "XYZ calibration · Nozzle cooling down (Head 2)".
- **Auto-off and idle-off no longer switch off during a calibration** (thanks to TheKlonko on Reddit for the report): anything the printer does outside a print counts as busy; the after-print delay starts again afterwards. During a firmware update the power is never cut, not even with `force`.

**Messages**
- New section *Messages* for the building block card: firmware errors, a fault state, a step waiting for a confirmation on the display ("Confirm at the printer") and feeder faults – or "No messages". Section cards with camera or job show them on top as before; option `alerts` for the others.

**Load / unload with checks**
- The buttons know the feeders: *Load* only when filament waits at the feeder and none is in the head, *Unload* only with filament in the head; otherwise the button is off and says why. The service `filament` refuses the same way.
- Afterwards the integration checks the head sensor and reports when the filament did not come out or in. Picking and parking a head is checked too. Errors show as a short message in the card instead of a pop-up.

**paxx12 Extended Firmware**
- Detected via its `/firmware-config/`: the card's system tab shows "paxx12 2.0.0-paxx12-24 · up to date (base 2.0.0)", the self test has its own line, the firmware update entity compares with paxx12's releases (with a note not to use the stock update). Without a login or with the config service off it is still detected, only the version is unknown.

**Also**
- Spools easier to see: larger, with a light edge so black (and on light themes white) filament stands out; same for the colour dots and the usage bars.
- Section editor: every section with a short description.
- Layer view: the object list for excluding is folded by default.

Please check: a calibration (status text, no switch-off), load/unload buttons with an empty and a loaded head, the *Messages* section, firmware line in the system tab and the self test.

### Deutsch

Beta. Der Drucker erzählt mehr: was er gerade macht, was schiefging, welche Firmware läuft – und Laden/Entladen nur, wenn es klappen kann.

**Was der Drucker gerade macht**
- Neuer Sensor *Maschinenstatus* aus Snapmakers eigenem `machine_state_manager`: Kalibrierung (XYZ, Bett, Fluss, Resonanz), Laden/Entladen, Firmware-Update, Störung … mit dem aktuellen Schritt (z. B. *Düse kühlt ab*) und Kopf als Attribute. Die Karte zeigt das außerhalb eines Drucks im Status, z. B. „XYZ-Kalibrierung · Düse kühlt ab (Kopf 2)“.
- **Auto-Aus und Leerlauf-Aus schalten nicht mehr während einer Kalibrierung ab** (danke an TheKlonko auf Reddit für die Meldung): alles, was der Drucker außerhalb eines Drucks tut, zählt als beschäftigt; die Wartezeit nach dem Druck beginnt danach neu. Während eines Firmware-Updates wird nie abgeschaltet, auch nicht mit `force`.

**Meldungen**
- Neuer Bereich *Meldungen* für die Bereichs-Karte: Firmware-Fehler, ein Störungszustand, ein Schritt, der am Display auf eine Bestätigung wartet („Am Drucker bestätigen“), und Störungen am Einzug – oder „Keine Meldungen“. Bereichs-Karten mit Kamera oder Druckauftrag zeigen sie wie bisher oben; für die anderen gibt es die Option `alerts`.

**Laden / Entladen mit Prüfung**
- Die Knöpfe kennen die Einzüge: *Laden* nur, wenn Filament am Einzug wartet und keins im Kopf ist, *Entladen* nur mit Filament im Kopf; sonst ist der Knopf aus und sagt warum. Der Dienst `filament` lehnt genauso ab.
- Danach prüft die Integration den Sensor im Kopf und meldet, wenn das Filament nicht raus- bzw. reingekommen ist. Kopf aufnehmen und ablegen wird ebenso geprüft. Fehler erscheinen als kurze Meldung in der Karte statt als Pop-up.

**paxx12 Extended Firmware**
- Erkannt über ihre `/firmware-config/`: Der System-Reiter zeigt „paxx12 2.0.0-paxx12-24 · aktuell (Basis 2.0.0)“, der Selbsttest hat eine eigene Zeile, die Firmware-Update-Entität vergleicht mit den paxx12-Releases (mit dem Hinweis, nicht das Stock-Update zu nehmen). Ohne Anmeldung oder mit ausgeschaltetem Config-Dienst wird paxx12 trotzdem erkannt, nur die Version fehlt.

**Außerdem**
- Spulen besser zu erkennen: größer und mit hellem Rand, damit schwarzes (und bei hellem Design weißes) Filament sichtbar bleibt; ebenso die Farbpunkte und die Verbrauchsbalken.
- Bereichs-Editor: jeder Bereich mit kurzer Beschreibung.
- Schichtansicht: Die Objektliste zum Ausschließen ist standardmäßig eingeklappt.

Bitte prüfen: eine Kalibrierung (Statustext, kein Abschalten), Laden/Entladen mit leerem und geladenem Kopf, den Bereich *Meldungen*, die Firmware-Zeile im System-Reiter und den Selbsttest.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.2.0b1

Beta. First part of 2.2: building blocks for your own dashboard and a lot of polish from user ideas.

**Building blocks**
- New card *Snapmaker U1 – Section* (`custom:snapmaker-u1-section-card`): single sections of the card – camera, print job, heads, bed mesh, console, maintenance … – as cards of their own, to arrange freely in a *Sections* dashboard. Pick the sections in the editor; their order counts. With one section the Home Assistant card frame is the panel itself.
- `show:` now also sets the order (`layout: scroll` and the section card); new `layout: bare` (only the sections, no head, no tabs).

**Overview**
- **Printer display on the overview** at its real size, no empty frame around it (paxx12). New option `display_place`: `overview` (default), `tab` (own tab as before) or `off`. On the overview the picture refreshes every 2 s, with touch on as fast as before.
- **Slicer preview in the running print** next to the file name and progress; the small preview on the camera image is left out when the card shows the job panel.
- **Spools show their fill level** from Spoolman (remaining / net weight, roughly: 10 % left is a thin ring), and the spool of the printing head turns slowly (off with "reduce motion").
- **Usage of the last print per head** as bars in the spool colours; tap for the details (Spoolman spool, before → after).

**Controls**
- Speed quick buttons **85 / 100 / 115 %** (was 50 / 100 / 150), flow 95 / 100 / 105 %; the current value is marked. Own values with `speed_presets` / `flow_presets`.
- **Bed mesh** uses the width of the panel with readable heights in every cell, up to 12 × 12 points; switch the numbers off with `mesh_values: false`.
- **Bigger buttons** for touch: lock, display touch, zoom buttons and quick buttons.

**Look**
- One font: numbers in the card font with even digit widths instead of monospace (monospace only in the G-code console), fewer font sizes, calmer progress figure.

Please check: section card in a sections dashboard, display on the overview, spool levels and the turning spool during a print, the usage chart after a print.

### Deutsch

Beta. Erster Teil von 2.2: Baukasten für das eigene Dashboard und viel Feinschliff aus Ideen der Nutzer.

**Baukasten**
- Neue Karte *Snapmaker U1 – Bereich* (`custom:snapmaker-u1-section-card`): einzelne Bereiche der Karte – Kamera, Druckauftrag, Köpfe, Bettnivellierung, Konsole, Wartung … – als eigene Karten, frei anzuordnen in einem *Abschnitte*-Dashboard. Bereiche im Editor wählen; die Reihenfolge zählt. Mit einem Bereich ist der Kartenrahmen von Home Assistant selbst das Panel.
- `show:` legt jetzt auch die Reihenfolge fest (`layout: scroll` und die Bereichs-Karte); neu `layout: bare` (nur die Bereiche, ohne Kopf und Reiter).

**Übersicht**
- **Druckerdisplay in der Übersicht** in echter Größe, ohne leeren Rahmen drumherum (paxx12). Neue Option `display_place`: `overview` (Standard), `tab` (eigener Reiter wie bisher) oder `off`. In der Übersicht kommt alle 2 s ein neues Bild, mit eingeschaltetem Touch so schnell wie bisher.
- **Vorschaubild des Slicers im laufenden Druck** neben Dateiname und Fortschritt; das kleine Vorschaubild auf dem Kamerabild entfällt, wenn die Karte das Druckauftrags-Panel zeigt.
- **Spulen zeigen ihren Füllstand** aus Spoolman (Rest / Nettogewicht, grob: 10 % Rest ist ein dünner Ring), und die Spule des druckenden Kopfs dreht sich langsam (aus bei „Bewegung reduzieren“).
- **Verbrauch des letzten Drucks je Kopf** als Balken in den Spulenfarben; antippen zeigt die Details (Spoolman-Spule, vorher → nachher).

**Bedienung**
- Schnellwahl Geschwindigkeit **85 / 100 / 115 %** (bisher 50 / 100 / 150), Flussrate 95 / 100 / 105 %; der aktuelle Wert ist markiert. Eigene Werte mit `speed_presets` / `flow_presets`.
- **Bettnivellierung** nutzt die Breite des Panels, mit gut lesbaren Höhenwerten in jeder Kachel bis 12 × 12 Messpunkte; die Zahlen lassen sich mit `mesh_values: false` abschalten.
- **Größere Knöpfe** zum Antippen: Sperre, Display-Touch, Zoom-Knöpfe und Schnellwahl.

**Aussehen**
- Eine Schrift: Zahlen in der Kartenschrift mit gleich breiten Ziffern statt Monospace (Monospace nur noch in der G-Code-Konsole), weniger Schriftgrößen, ruhigere Fortschrittsanzeige.

Bitte prüfen: Bereichs-Karte in einem Abschnitte-Dashboard, Display in der Übersicht, Füllstand der Spulen und die drehende Spule im Druck, die Verbrauchsgrafik nach einem Druck.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.4

Bugfix, tested as 2.1.4b1.

**Fixed in 2.1.4**
- **Printer "offline" in Home Assistant after a while with the camera in live mode** ([#11](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues/11), thanks to [@goldsam328](https://github.com/goldsam328) for the report and analysis). The camera entity's MJPEG stream never closed its connection to the printer, so every view of the camera left one open until Home Assistant had no free connection to the printer left and the status poll timed out. The connection is now closed when the viewer leaves, and the stream itself is passed through correctly.
- README: installation as clear steps with *Open in HACS* and *Add integration* buttons.

**Snapmaker U1 Card is officially in HACS!** 🎉 It is now part of the HACS default list: search for *Snapmaker U1 Card* in HACS (on Home Assistant 2026.11 and newer under *Settings → Marketplace*); no custom repository needed any more. Thanks to everyone who tested, reported bugs and contributed!

**From 2.1.3**
- **Printer display in the card (paxx12 Extended Firmware).** paxx12 mirrors the touchscreen at `/screen/`; the integration finds it by itself and the card shows it in a new tab *Display*, at most at its real size and fitted to the phone. Admins can use it from the card: hand button on, then taps and swipes go to the touchscreen; touch switches off again after a while without input. Options `display_tab` (on) and `display_camera` (off: the display as one more step of the camera switch). Thanks to [@xPlayniac](https://github.com/xPlayniac) for the pull request!
- **Camera 2 is a real camera again:** the display mirror used to show up as Camera 2.
- **Load / unload filament** from the head dialog, the firmware's own procedure (as "unload at the end of the print"): unloading asks first, moves to the discard position, heats to the filament's temperature, pulls back and cuts; loading feeds a filament waiting in the feeder. Locked during a print. New service `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`).
- **Copy from the G-code console:** *Copy* in the console head copies the whole log, the copy icon next to a command copies that command with its answer.
- One-time notification in Home Assistant about the HACS listing (not on a fresh install). README: install through the HACS search first, with an "Open in HACS" button; the custom repository stays as a fallback.
- Build and test tools updated (esbuild, eslint 10, globals, jsdom 30); `minimatch` pinned to a fixed version (security advisory in a dev dependency only).

**From 2.1.2**
- **Card no longer copied to `/config/www`.** The dashboard resource now points to the integration's own path `/snapmaker_u1_card/card/snapmaker-u1-card.js`. On the first start after the update the old `/local/snapmaker_u1_card/…` resource is moved to it, and the old copy of the card file under `/config/www/snapmaker_u1_card/` is removed (only that file; the folder only if it is empty then). Nothing else in `/config/www` is touched.
- **Your edits are kept.** The status-light blueprint and the Assist sentence files are only written when they are missing, or replaced when they are exactly a version the integration shipped earlier. A file you changed is never overwritten, even with the old `managed` line still in it.
- **Config backup:** pruning old backups in `/config/snapmaker_u1_backup/` only removes the integration's own snapshot folders, never folders you put there.

If the card shows "Custom element doesn't exist" right after a restart, reload the page once.

**From 2.1.1**
- Amounts in the card (cost estimate, history, statistics, Spoolman stock, energy and cost) use the currency set in Home Assistant (*Settings → System → General*) and the format of your language, e.g. `0,47 €`, `€0.47`, `₺700,00`. The price fields in the settings and in the card's settings dialog show the matching unit (`₺/kg`, `$/kWh` …), push notifications too.
- Price limits raised for every currency: filament up to 100 000 per kg, fixed energy price up to 1 000 per kWh (was 500 and 5).
- Turkish for the card and the integration.
- Fixed: the HACS zip contained `__pycache__` files from subfolders.

**Everything in 2.1**

**Spoolman**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold). Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`. Picking a spool for a head stays under the print heads.
- New spool with suggestions: typing in *Search filament* shows your own Spoolman filaments first, then Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the suggestions Spoolman itself uses; 1.75 mm only). A pick fills vendor, material, name, colour, net weight and empty spool weight; a catalogue entry is imported into Spoolman once and reused afterwards. Vendor and material fields suggest known names; new fields for location and, from the tab, the head to assign.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`. The catalogue needs Spoolman 0.18 or newer with internet access.

**G-code preview**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. Parsed once in the background; the last three previews are kept.

**Top cover and chamber heater**
- Top cover mode in the card and as `select.…_top_cover_mode` (idle, cool, preheat, hot), chamber target as a slider and as `number.…_top_cover_chamber_target` (`SET_PURIFIER_MODE`).
- Notification *Chamber is warm* (event `chamber_ready`, off by default) when the chamber heater (Panda Breath / DragonBreath) or the top cover reaches its target.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover; the temperature chart shows the chamber heater with its target.
- Built from the firmware without the hardware at hand: feedback from owners is welcome, ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Languages**
- Card and integration now also in Spanish, French, Italian, Portuguese and Dutch, following Home Assistant's language (regional variants use the base language, other languages get English). Push notifications, firmware messages and the self test stay German or English for now. Corrections from native speakers are welcome: `frontend/src/i18n/<language>.js` and `custom_components/snapmaker_u1_card/translations/<language>.json`.

**Fixed**
- Camera away from home (Nabu Casa): the stream through Home Assistant restarted every time the card rebuilt; the camera frame now stays in place. `debug_camera: true` logs what caused a rebuild.
- History thumbnails: a file uploaded and started straight from the slicer got no image, and images of files that dropped out of the file list were deleted. Now fetched at print start, kept while the history uses them, missing ones repaired from the file if it still exists; otherwise the printer icon instead of a broken image.
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

Update in HACS, restart Home Assistant and reload the dashboard.

### Deutsch

Bugfix, getestet als 2.1.4b1.

**Behoben in 2.1.4**
- **Drucker in Home Assistant nach einer Weile „offline“, wenn die Kamera im Live-Modus läuft** ([#11](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues/11), danke an [@goldsam328](https://github.com/goldsam328) für Meldung und Analyse). Der MJPEG-Stream der Kamera-Entität schloss seine Verbindung zum Drucker nie; jede Ansicht der Kamera ließ eine offen, bis Home Assistant keine freie Verbindung zum Drucker mehr hatte und die Statusabfrage ins Leere lief. Jetzt wird die Verbindung geschlossen, sobald die Ansicht weg ist, und der Stream selbst wird richtig durchgereicht.
- README: Installation in klaren Schritten mit Knöpfen *Open in HACS* und *Add integration*.

**Snapmaker U1 Card ist offiziell in HACS!** 🎉 Sie steht jetzt in der Standardliste von HACS: in HACS nach *Snapmaker U1 Card* suchen (ab Home Assistant 2026.11 unter *Einstellungen → Marketplace*), ein benutzerdefiniertes Repository ist nicht mehr nötig. Danke an alle, die getestet, Fehler gemeldet und mitgebaut haben!

**Aus 2.1.3**
- **Druckerdisplay in der Karte (paxx12 Extended Firmware).** paxx12 spiegelt den Touchscreen unter `/screen/`; die Integration findet das selbst, und die Karte zeigt es in einem neuen Reiter *Display*, höchstens in Originalgröße und auf dem Handy passend. Admins können es aus der Karte bedienen: Hand-Knopf an, dann gehen Tippen und Wischen an den Touchscreen; ohne Eingabe schaltet sich Touch nach einer Weile wieder aus. Optionen `display_tab` (an) und `display_camera` (aus: das Display als weiterer Schritt am Kamera-Wechselknopf). Danke an [@xPlayniac](https://github.com/xPlayniac) für den Pull Request!
- **Kamera 2 ist wieder eine echte Kamera:** Der Display-Spiegel tauchte bisher als Kamera 2 auf.
- **Filament laden / entladen** im Kopf-Dialog, mit dem Ablauf der Firmware (wie „am Druckende entladen“): Entladen fragt vorher, fährt zur Abwurfposition, heizt auf die Filamenttemperatur, zieht zurück und schneidet ab; Laden zieht ein im Einzug wartendes Filament ein. Während eines Drucks gesperrt. Neuer Dienst `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`).
- **Kopieren aus der G-Code-Konsole:** *Kopieren* im Kopf der Konsole kopiert den ganzen Verlauf, das Kopier-Symbol neben einem Befehl diesen Befehl samt Antwort.
- Einmalige Benachrichtigung in Home Assistant zur Aufnahme in HACS (nicht bei Neuinstallation). README: Installation zuerst über die HACS-Suche, mit „Open in HACS“-Knopf; das benutzerdefinierte Repository bleibt als Ausweg.
- Werkzeuge zum Bauen und Testen aktualisiert (esbuild, eslint 10, globals, jsdom 30); `minimatch` auf eine behobene Version festgelegt (Sicherheitsmeldung nur in einer Entwicklungs-Abhängigkeit).

**Aus 2.1.2**
- **Karte wird nicht mehr nach `/config/www` kopiert.** Die Dashboard-Ressource zeigt jetzt auf den eigenen Pfad der Integration `/snapmaker_u1_card/card/snapmaker-u1-card.js`. Beim ersten Start nach dem Update wird die alte Ressource `/local/snapmaker_u1_card/…` darauf umgestellt und die alte Kopie der Kartendatei unter `/config/www/snapmaker_u1_card/` gelöscht (nur diese Datei, den Ordner nur, wenn er danach leer ist). Sonst wird in `/config/www` nichts angefasst.
- **Deine Änderungen bleiben.** Der Status-Licht-Blueprint und die Assist-Satzdateien werden nur geschrieben, wenn sie fehlen, oder ersetzt, wenn sie genau einer früher ausgelieferten Version entsprechen. Eine geänderte Datei wird nie überschrieben, auch nicht mit der alten `managed`-Zeile darin.
- **Konfigurationssicherung:** Beim Aufräumen alter Sicherungen in `/config/snapmaker_u1_backup/` werden nur noch die eigenen Sicherungsordner gelöscht, nie Ordner, die du dort abgelegt hast.

Zeigt die Karte direkt nach einem Neustart „Custom element doesn't exist“, die Seite einmal neu laden.

**Aus 2.1.1**
- Beträge in der Karte (Kostenschätzung, Verlauf, Statistik, Spoolman-Bestand, Strom und Kosten) nutzen die Währung aus Home Assistant (*Einstellungen → System → Allgemein*) im Format deiner Sprache, z. B. `0,47 €`, `€0.47`, `₺700,00`. Die Preisfelder in den Einstellungen und im Einstellungsdialog der Karte zeigen die passende Einheit (`₺/kg`, `$/kWh` …), Push-Nachrichten ebenso.
- Preisgrenzen für jede Währung angehoben: Filament bis 100 000 pro kg, fester Strompreis bis 1 000 pro kWh (bisher 500 und 5).
- Türkisch für Karte und Integration.
- Behoben: Das HACS-Zip enthielt `__pycache__`-Dateien aus Unterordnern.

**Alles aus 2.1**

**Spoolman**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle). Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`. Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Neue Spule mit Vorschlägen: Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann der Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm). Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule; ein Katalog-Eintrag wird einmal in Spoolman übernommen und danach wiederverwendet. Hersteller und Material schlagen bekannte Namen vor; neu sind Ort und, im Reiter, der Kopf zum Zuordnen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`. Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang.

**G-Code-Vorschau**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Top Cover und Kammerheizung**
- Top-Cover-Modus in der Karte und als `select.…_top_cover_modus` (Leerlauf, kühlen, vorheizen, heiß), Kammer-Soll als Regler und als `number.…_top_cover_kammer_soll` (`SET_PURIFIER_MODE`).
- Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus), wenn Kammerheizung (Panda Breath / DragonBreath) oder Top Cover ihr Soll erreichen.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover; der Temperaturverlauf zeigt die Kammerheizung mit Soll.
- Nach der Firmware gebaut, ohne die Hardware selbst zu haben: Rückmeldung von Besitzern ist willkommen, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Sprachen**
- Karte und Integration jetzt auch auf Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant (regionale Varianten nutzen die Grundsprache, andere Sprachen bekommen Englisch). Push-Benachrichtigungen, Firmware-Meldungen und der Selbsttest bleiben vorerst Deutsch oder Englisch. Korrekturen von Muttersprachlern gern: `frontend/src/i18n/<sprache>.js` und `custom_components/snapmaker_u1_card/translations/<sprache>.json`.

**Behoben**
- Kamera unterwegs (Nabu Casa): Der Stream über Home Assistant startete bei jedem Neuaufbau der Karte neu; der Kamerarahmen bleibt jetzt stehen. `debug_camera: true` zeigt, was einen Neuaufbau ausgelöst hat.
- Vorschaubilder der Historie: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde, bekam kein Bild, und Bilder von Dateien, die aus der Dateiliste fielen, wurden gelöscht. Jetzt beim Druckstart geholt, behalten, solange die Historie sie nutzt, fehlende aus der Datei nachgeholt, wenn es sie noch gibt; sonst das Drucker-Symbol statt eines kaputten Bilds.
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

In HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.4b1

Beta. Fix for the live camera.

- **Fixed: printer "offline" in Home Assistant after a while with the camera in live mode** ([#11](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues/11), thanks to [@goldsam328](https://github.com/goldsam328) for the report and analysis). The camera entity's MJPEG stream never closed its connection to the printer, so every view of the camera left one open until Home Assistant had no free connection to the printer left and the status poll timed out. The connection is now closed when the viewer leaves, and the stream itself is passed through correctly.
- README: installation as clear steps with *Open in HACS* and *Add integration* buttons.

Please check: open and close the dashboard with the camera many times (and the camera entity's dialog); the printer stays online.

### Deutsch

Beta. Fix für die Live-Kamera.

- **Behoben: Drucker in Home Assistant nach einer Weile „offline“, wenn die Kamera im Live-Modus läuft** ([#11](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues/11), danke an [@goldsam328](https://github.com/goldsam328) für Meldung und Analyse). Der MJPEG-Stream der Kamera-Entität schloss seine Verbindung zum Drucker nie; jede Ansicht der Kamera ließ eine offen, bis Home Assistant keine freie Verbindung zum Drucker mehr hatte und die Statusabfrage ins Leere lief. Jetzt wird die Verbindung geschlossen, sobald die Ansicht weg ist, und der Stream selbst wird richtig durchgereicht.
- README: Installation in klaren Schritten mit Knöpfen *Open in HACS* und *Add integration*.

Bitte prüfen: Dashboard mit Kamera (und den Dialog der Kamera-Entität) oft öffnen und schließen; der Drucker bleibt online.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.3

**Snapmaker U1 Card is officially in HACS!** 🎉 It is now part of the HACS default list: search for *Snapmaker U1 Card* in HACS (on Home Assistant 2026.11 and newer under *Settings → Marketplace*); no custom repository needed any more. Thanks to everyone who tested, reported bugs and contributed! Tested as 2.1.3b1–b3.

**New in 2.1.3**
- **Printer display in the card (paxx12 Extended Firmware).** paxx12 mirrors the touchscreen at `/screen/`; the integration finds it by itself and the card shows it in a new tab *Display*, at most at its real size and fitted to the phone. Admins can use it from the card: hand button on, then taps and swipes go to the touchscreen; touch switches off again after a while without input. Options `display_tab` (on) and `display_camera` (off: the display as one more step of the camera switch). Thanks to [@xPlayniac](https://github.com/xPlayniac) for the pull request!
- **Camera 2 is a real camera again:** the display mirror used to show up as Camera 2.
- **Load / unload filament** from the head dialog, the firmware's own procedure (as "unload at the end of the print"): unloading asks first, moves to the discard position, heats to the filament's temperature, pulls back and cuts; loading feeds a filament waiting in the feeder. Locked during a print. New service `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`).
- **Copy from the G-code console:** *Copy* in the console head copies the whole log, the copy icon next to a command copies that command with its answer.
- One-time notification in Home Assistant about the HACS listing (not on a fresh install). README: install through the HACS search first, with an "Open in HACS" button; the custom repository stays as a fallback.
- Build and test tools updated (esbuild, eslint 10, globals, jsdom 30); `minimatch` pinned to a fixed version (security advisory in a dev dependency only).

**From 2.1.2**
- **Card no longer copied to `/config/www`.** The dashboard resource now points to the integration's own path `/snapmaker_u1_card/card/snapmaker-u1-card.js`. On the first start after the update the old `/local/snapmaker_u1_card/…` resource is moved to it, and the old copy of the card file under `/config/www/snapmaker_u1_card/` is removed (only that file; the folder only if it is empty then). Nothing else in `/config/www` is touched.
- **Your edits are kept.** The status-light blueprint and the Assist sentence files are only written when they are missing, or replaced when they are exactly a version the integration shipped earlier. A file you changed is never overwritten, even with the old `managed` line still in it.
- **Config backup:** pruning old backups in `/config/snapmaker_u1_backup/` only removes the integration's own snapshot folders, never folders you put there.

If the card shows "Custom element doesn't exist" right after a restart, reload the page once.

**From 2.1.1**
- Amounts in the card (cost estimate, history, statistics, Spoolman stock, energy and cost) use the currency set in Home Assistant (*Settings → System → General*) and the format of your language, e.g. `0,47 €`, `€0.47`, `₺700,00`. The price fields in the settings and in the card's settings dialog show the matching unit (`₺/kg`, `$/kWh` …), push notifications too.
- Price limits raised for every currency: filament up to 100 000 per kg, fixed energy price up to 1 000 per kWh (was 500 and 5).
- Turkish for the card and the integration.
- Fixed: the HACS zip contained `__pycache__` files from subfolders.

**Everything in 2.1**

**Spoolman**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold). Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`. Picking a spool for a head stays under the print heads.
- New spool with suggestions: typing in *Search filament* shows your own Spoolman filaments first, then Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the suggestions Spoolman itself uses; 1.75 mm only). A pick fills vendor, material, name, colour, net weight and empty spool weight; a catalogue entry is imported into Spoolman once and reused afterwards. Vendor and material fields suggest known names; new fields for location and, from the tab, the head to assign.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`. The catalogue needs Spoolman 0.18 or newer with internet access.

**G-code preview**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. Parsed once in the background; the last three previews are kept.

**Top cover and chamber heater**
- Top cover mode in the card and as `select.…_top_cover_mode` (idle, cool, preheat, hot), chamber target as a slider and as `number.…_top_cover_chamber_target` (`SET_PURIFIER_MODE`).
- Notification *Chamber is warm* (event `chamber_ready`, off by default) when the chamber heater (Panda Breath / DragonBreath) or the top cover reaches its target.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover; the temperature chart shows the chamber heater with its target.
- Built from the firmware without the hardware at hand: feedback from owners is welcome, ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Languages**
- Card and integration now also in Spanish, French, Italian, Portuguese and Dutch, following Home Assistant's language (regional variants use the base language, other languages get English). Push notifications, firmware messages and the self test stay German or English for now. Corrections from native speakers are welcome: `frontend/src/i18n/<language>.js` and `custom_components/snapmaker_u1_card/translations/<language>.json`.

**Fixed**
- Camera away from home (Nabu Casa): the stream through Home Assistant restarted every time the card rebuilt; the camera frame now stays in place. `debug_camera: true` logs what caused a rebuild.
- History thumbnails: a file uploaded and started straight from the slicer got no image, and images of files that dropped out of the file list were deleted. Now fetched at print start, kept while the history uses them, missing ones repaired from the file if it still exists; otherwise the printer icon instead of a broken image.
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

Update in HACS, restart Home Assistant and reload the dashboard.

### Deutsch

**Snapmaker U1 Card ist offiziell in HACS!** 🎉 Sie steht jetzt in der Standardliste von HACS: in HACS nach *Snapmaker U1 Card* suchen (ab Home Assistant 2026.11 unter *Einstellungen → Marketplace*), ein benutzerdefiniertes Repository ist nicht mehr nötig. Danke an alle, die getestet, Fehler gemeldet und mitgebaut haben! Getestet als 2.1.3b1–b3.

**Neu in 2.1.3**
- **Druckerdisplay in der Karte (paxx12 Extended Firmware).** paxx12 spiegelt den Touchscreen unter `/screen/`; die Integration findet das selbst, und die Karte zeigt es in einem neuen Reiter *Display*, höchstens in Originalgröße und auf dem Handy passend. Admins können es aus der Karte bedienen: Hand-Knopf an, dann gehen Tippen und Wischen an den Touchscreen; ohne Eingabe schaltet sich Touch nach einer Weile wieder aus. Optionen `display_tab` (an) und `display_camera` (aus: das Display als weiterer Schritt am Kamera-Wechselknopf). Danke an [@xPlayniac](https://github.com/xPlayniac) für den Pull Request!
- **Kamera 2 ist wieder eine echte Kamera:** Der Display-Spiegel tauchte bisher als Kamera 2 auf.
- **Filament laden / entladen** im Kopf-Dialog, mit dem Ablauf der Firmware (wie „am Druckende entladen“): Entladen fragt vorher, fährt zur Abwurfposition, heizt auf die Filamenttemperatur, zieht zurück und schneidet ab; Laden zieht ein im Einzug wartendes Filament ein. Während eines Drucks gesperrt. Neuer Dienst `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`).
- **Kopieren aus der G-Code-Konsole:** *Kopieren* im Kopf der Konsole kopiert den ganzen Verlauf, das Kopier-Symbol neben einem Befehl diesen Befehl samt Antwort.
- Einmalige Benachrichtigung in Home Assistant zur Aufnahme in HACS (nicht bei Neuinstallation). README: Installation zuerst über die HACS-Suche, mit „Open in HACS“-Knopf; das benutzerdefinierte Repository bleibt als Ausweg.
- Werkzeuge zum Bauen und Testen aktualisiert (esbuild, eslint 10, globals, jsdom 30); `minimatch` auf eine behobene Version festgelegt (Sicherheitsmeldung nur in einer Entwicklungs-Abhängigkeit).

**Aus 2.1.2**
- **Karte wird nicht mehr nach `/config/www` kopiert.** Die Dashboard-Ressource zeigt jetzt auf den eigenen Pfad der Integration `/snapmaker_u1_card/card/snapmaker-u1-card.js`. Beim ersten Start nach dem Update wird die alte Ressource `/local/snapmaker_u1_card/…` darauf umgestellt und die alte Kopie der Kartendatei unter `/config/www/snapmaker_u1_card/` gelöscht (nur diese Datei, den Ordner nur, wenn er danach leer ist). Sonst wird in `/config/www` nichts angefasst.
- **Deine Änderungen bleiben.** Der Status-Licht-Blueprint und die Assist-Satzdateien werden nur geschrieben, wenn sie fehlen, oder ersetzt, wenn sie genau einer früher ausgelieferten Version entsprechen. Eine geänderte Datei wird nie überschrieben, auch nicht mit der alten `managed`-Zeile darin.
- **Konfigurationssicherung:** Beim Aufräumen alter Sicherungen in `/config/snapmaker_u1_backup/` werden nur noch die eigenen Sicherungsordner gelöscht, nie Ordner, die du dort abgelegt hast.

Zeigt die Karte direkt nach einem Neustart „Custom element doesn't exist“, die Seite einmal neu laden.

**Aus 2.1.1**
- Beträge in der Karte (Kostenschätzung, Verlauf, Statistik, Spoolman-Bestand, Strom und Kosten) nutzen die Währung aus Home Assistant (*Einstellungen → System → Allgemein*) im Format deiner Sprache, z. B. `0,47 €`, `€0.47`, `₺700,00`. Die Preisfelder in den Einstellungen und im Einstellungsdialog der Karte zeigen die passende Einheit (`₺/kg`, `$/kWh` …), Push-Nachrichten ebenso.
- Preisgrenzen für jede Währung angehoben: Filament bis 100 000 pro kg, fester Strompreis bis 1 000 pro kWh (bisher 500 und 5).
- Türkisch für Karte und Integration.
- Behoben: Das HACS-Zip enthielt `__pycache__`-Dateien aus Unterordnern.

**Alles aus 2.1**

**Spoolman**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle). Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`. Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Neue Spule mit Vorschlägen: Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann der Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm). Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule; ein Katalog-Eintrag wird einmal in Spoolman übernommen und danach wiederverwendet. Hersteller und Material schlagen bekannte Namen vor; neu sind Ort und, im Reiter, der Kopf zum Zuordnen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`. Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang.

**G-Code-Vorschau**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Top Cover und Kammerheizung**
- Top-Cover-Modus in der Karte und als `select.…_top_cover_modus` (Leerlauf, kühlen, vorheizen, heiß), Kammer-Soll als Regler und als `number.…_top_cover_kammer_soll` (`SET_PURIFIER_MODE`).
- Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus), wenn Kammerheizung (Panda Breath / DragonBreath) oder Top Cover ihr Soll erreichen.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover; der Temperaturverlauf zeigt die Kammerheizung mit Soll.
- Nach der Firmware gebaut, ohne die Hardware selbst zu haben: Rückmeldung von Besitzern ist willkommen, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Sprachen**
- Karte und Integration jetzt auch auf Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant (regionale Varianten nutzen die Grundsprache, andere Sprachen bekommen Englisch). Push-Benachrichtigungen, Firmware-Meldungen und der Selbsttest bleiben vorerst Deutsch oder Englisch. Korrekturen von Muttersprachlern gern: `frontend/src/i18n/<sprache>.js` und `custom_components/snapmaker_u1_card/translations/<sprache>.json`.

**Behoben**
- Kamera unterwegs (Nabu Casa): Der Stream über Home Assistant startete bei jedem Neuaufbau der Karte neu; der Kamerarahmen bleibt jetzt stehen. `debug_camera: true` zeigt, was einen Neuaufbau ausgelöst hat.
- Vorschaubilder der Historie: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde, bekam kein Bild, und Bilder von Dateien, die aus der Dateiliste fielen, wurden gelöscht. Jetzt beim Druckstart geholt, behalten, solange die Historie sie nutzt, fehlende aus der Datei nachgeholt, wenn es sie noch gibt; sonst das Drucker-Symbol statt eines kaputten Bilds.
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

In HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.3b3

Beta. **Snapmaker U1 Card is officially in HACS!** 🎉 Plus loading and unloading filament from the card.

**In the HACS default list**
- The integration has been accepted into the HACS default list. New users find it by searching for *Snapmaker U1 Card* in HACS (on Home Assistant 2026.11 and newer under *Settings → Marketplace*); the custom repository is only a fallback now. README updated, with a one-click "Open in HACS" button.
- After the update Home Assistant shows this news once as a notification (not on a fresh install).

**Load / unload filament**
- Head dialog: new buttons *Load* and *Unload*. Unloading asks first, then runs the firmware's own procedure (the same as "unload at the end of the print"): move to the discard position, heat to the filament's temperature, pull back, cut. Loading feeds a filament waiting in the feeder. Progress as short messages; locked during a print.
- New service `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`) for automations.

Please check: unload one head, then load it again (with the feeder in auto mode).

### Deutsch

Beta. **Snapmaker U1 Card ist offiziell in HACS!** 🎉 Dazu Filament laden und entladen aus der Karte.

**In der Standardliste von HACS**
- Die Integration wurde in die Standardliste von HACS aufgenommen. Neue Nutzer finden sie über die Suche nach *Snapmaker U1 Card* in HACS (ab Home Assistant 2026.11 unter *Einstellungen → Marketplace*); das benutzerdefinierte Repository ist nur noch der Ausweg. README angepasst, mit „Open in HACS“-Knopf.
- Nach dem Update zeigt Home Assistant diese Nachricht einmal als Benachrichtigung (nicht bei einer Neuinstallation).

**Filament laden / entladen**
- Kopf-Dialog: neue Knöpfe *Laden* und *Entladen*. Entladen fragt vorher nach und führt dann den Ablauf der Firmware aus (derselbe wie „am Druckende entladen“): zur Abwurfposition fahren, auf die Filamenttemperatur heizen, zurückziehen, abschneiden. Laden zieht ein im Einzug wartendes Filament ein. Fortschritt als kurze Meldungen; während eines Drucks gesperrt.
- Neuer Dienst `snapmaker_u1_card.filament` (`head` 1–4, `action` `load`/`unload`) für Automationen.

Bitte prüfen: einen Kopf entladen, danach wieder laden (Einzug im Automatik-Modus).

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.3b2

Beta. Display size, copying from the console.

- **Printer display at most its real size:** on a wide dashboard the display no longer gets blown up; it shows at most at its own resolution (e.g. 480 × 320) and shrinks on a phone to the card width. Fullscreen still fills the screen.
- **Copy from the G-code console:** *Copy* in the console head copies the whole log, the small copy icon next to a command copies that command with its answer. The text can also be selected by hand.
- Test tools: jsdom 30 (Dependabot); the camera rebuild no longer relies on a `:scope` selector.

Please check: display size on PC and phone, copying in the console (over https and, if you use it, over plain http on the LAN).

### Deutsch

Beta. Displaygröße, Kopieren aus der Konsole.

- **Druckerdisplay höchstens in Originalgröße:** Auf breiten Dashboards wird das Display nicht mehr aufgeblasen; es erscheint höchstens in seiner eigenen Auflösung (z. B. 480 × 320) und passt sich auf dem Handy der Kartenbreite an. Vollbild füllt weiterhin den Bildschirm.
- **Kopieren aus der G-Code-Konsole:** *Kopieren* im Kopf der Konsole kopiert den ganzen Verlauf, das kleine Kopier-Symbol neben einem Befehl kopiert diesen Befehl samt Antwort. Der Text lässt sich auch von Hand markieren.
- Test-Werkzeuge: jsdom 30 (Dependabot); der Neuaufbau um die Kamera braucht keinen `:scope`-Selektor mehr.

Bitte prüfen: Displaygröße am PC und auf dem Handy, Kopieren in der Konsole (über https und, falls du es nutzt, über reines http im Heimnetz).

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.3b1

Beta. The printer display in the card. Thanks to [@xPlayniac](https://github.com/xPlayniac) for the pull request!

**Printer display (paxx12 Extended Firmware)**
- paxx12 mirrors the printer's touchscreen at `/screen/`. The integration detects it on its own and the card shows it in a new tab *Display*, fresh through Home Assistant (also over https and Nabu Casa).
- Admins can use the display from the card: tap the hand button, then taps and swipes on the picture go to the touchscreen. Touch switches itself off again after the control lock time without input (60 s if the lock is off). The integration only accepts touches from admins, inside the panel, to the configured printer and at most about 20 per second.
- **Camera 2 is a real camera again:** the display mirror used to show up as Camera 2; it is now never taken as a camera.
- New card options: `display_tab` (default on) and `display_camera` (default off: the display as one more step of the camera switch button). Without the mirror (stock firmware) nothing changes.
- When the display is dimmed, the first tap only wakes it (firmware behaviour).

**Also**
- Build tools updated (esbuild, eslint 10, globals); `minimatch` pinned to a fixed version (security advisory in a dev dependency only).

Please check: the tab *Display* shows up, Camera 2 is your USB camera (or gone without one), touch works with the hand button and switches off after a while.

### Deutsch

Beta. Das Druckerdisplay in der Karte. Danke an [@xPlayniac](https://github.com/xPlayniac) für den Pull Request!

**Druckerdisplay (paxx12 Extended Firmware)**
- paxx12 spiegelt den Touchscreen des Druckers unter `/screen/`. Die Integration erkennt das selbst, und die Karte zeigt es in einem neuen Reiter *Display*, frisch über Home Assistant (auch über https und Nabu Casa).
- Admins können das Display aus der Karte bedienen: Hand-Knopf antippen, dann gehen Tippen und Wischen auf dem Bild an den Touchscreen. Nach der Zeit der Bediensperre ohne Eingabe schaltet sich Touch wieder aus (60 s, wenn die Sperre aus ist). Die Integration nimmt Berührungen nur von Admins, innerhalb des Displays, an den eingerichteten Drucker und höchstens etwa 20 pro Sekunde an.
- **Kamera 2 ist wieder eine echte Kamera:** Der Display-Spiegel tauchte bisher als Kamera 2 auf; er wird jetzt nie als Kamera genommen.
- Neue Kartenoptionen: `display_tab` (Standard an) und `display_camera` (Standard aus: das Display als weiterer Schritt am Kamera-Wechselknopf). Ohne den Spiegel (Stock-Firmware) ändert sich nichts.
- Ist das Display gedimmt, weckt der erste Tipp es nur auf (Verhalten der Firmware).

**Außerdem**
- Werkzeuge zum Bauen aktualisiert (esbuild, eslint 10, globals); `minimatch` auf eine behobene Version festgelegt (Sicherheitsmeldung nur in einer Entwicklungs-Abhängigkeit).

Bitte prüfen: Der Reiter *Display* erscheint, Kamera 2 ist deine USB-Kamera (oder ohne USB-Kamera weg), Touch geht per Hand-Knopf und schaltet sich nach einer Weile wieder aus.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.2

Changes from the review for the HACS / Home Assistant Marketplace catalogue (thanks to frenck), tested as 2.1.2b1.

**New in 2.1.2**
- **Card no longer copied to `/config/www`.** The dashboard resource now points to the integration's own path `/snapmaker_u1_card/card/snapmaker-u1-card.js`. On the first start after the update the old `/local/snapmaker_u1_card/…` resource is moved to it, and the old copy of the card file under `/config/www/snapmaker_u1_card/` is removed (only that file; the folder only if it is empty then). Nothing else in `/config/www` is touched.
- **Your edits are kept.** The status-light blueprint and the Assist sentence files are only written when they are missing, or replaced when they are exactly a version the integration shipped earlier. A file you changed is never overwritten, even with the old `managed` line still in it.
- **Config backup:** pruning old backups in `/config/snapmaker_u1_backup/` only removes the integration's own snapshot folders, never folders you put there.

If the card shows "Custom element doesn't exist" right after a restart, reload the page once.

**From 2.1.1**
- Amounts in the card (cost estimate, history, statistics, Spoolman stock, energy and cost) use the currency set in Home Assistant (*Settings → System → General*) and the format of your language, e.g. `0,47 €`, `€0.47`, `₺700,00`. The price fields in the settings and in the card's settings dialog show the matching unit (`₺/kg`, `$/kWh` …), push notifications too.
- Price limits raised for every currency: filament up to 100 000 per kg, fixed energy price up to 1 000 per kWh (was 500 and 5).
- Turkish for the card and the integration.
- Fixed: the HACS zip contained `__pycache__` files from subfolders.

**Everything in 2.1**

**Spoolman**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold). Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`. Picking a spool for a head stays under the print heads.
- New spool with suggestions: typing in *Search filament* shows your own Spoolman filaments first, then Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the suggestions Spoolman itself uses; 1.75 mm only). A pick fills vendor, material, name, colour, net weight and empty spool weight; a catalogue entry is imported into Spoolman once and reused afterwards. Vendor and material fields suggest known names; new fields for location and, from the tab, the head to assign.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`. The catalogue needs Spoolman 0.18 or newer with internet access.

**G-code preview**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. Parsed once in the background; the last three previews are kept.

**Top cover and chamber heater**
- Top cover mode in the card and as `select.…_top_cover_mode` (idle, cool, preheat, hot), chamber target as a slider and as `number.…_top_cover_chamber_target` (`SET_PURIFIER_MODE`).
- Notification *Chamber is warm* (event `chamber_ready`, off by default) when the chamber heater (Panda Breath / DragonBreath) or the top cover reaches its target.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover; the temperature chart shows the chamber heater with its target.
- Built from the firmware without the hardware at hand: feedback from owners is welcome, ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Languages**
- Card and integration now also in Spanish, French, Italian, Portuguese and Dutch, following Home Assistant's language (regional variants use the base language, other languages get English). Push notifications, firmware messages and the self test stay German or English for now. Corrections from native speakers are welcome: `frontend/src/i18n/<language>.js` and `custom_components/snapmaker_u1_card/translations/<language>.json`.

**Fixed**
- Camera away from home (Nabu Casa): the stream through Home Assistant restarted every time the card rebuilt; the camera frame now stays in place. `debug_camera: true` logs what caused a rebuild.
- History thumbnails: a file uploaded and started straight from the slicer got no image, and images of files that dropped out of the file list were deleted. Now fetched at print start, kept while the history uses them, missing ones repaired from the file if it still exists; otherwise the printer icon instead of a broken image.
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

Update in HACS, restart Home Assistant and reload the dashboard.

### Deutsch

Änderungen aus der Prüfung für den Katalog von HACS / Home Assistant Marketplace (danke an frenck), getestet als 2.1.2b1.

**Neu in 2.1.2**
- **Karte wird nicht mehr nach `/config/www` kopiert.** Die Dashboard-Ressource zeigt jetzt auf den eigenen Pfad der Integration `/snapmaker_u1_card/card/snapmaker-u1-card.js`. Beim ersten Start nach dem Update wird die alte Ressource `/local/snapmaker_u1_card/…` darauf umgestellt und die alte Kopie der Kartendatei unter `/config/www/snapmaker_u1_card/` gelöscht (nur diese Datei, den Ordner nur, wenn er danach leer ist). Sonst wird in `/config/www` nichts angefasst.
- **Deine Änderungen bleiben.** Der Status-Licht-Blueprint und die Assist-Satzdateien werden nur geschrieben, wenn sie fehlen, oder ersetzt, wenn sie genau einer früher ausgelieferten Version entsprechen. Eine geänderte Datei wird nie überschrieben, auch nicht mit der alten `managed`-Zeile darin.
- **Konfigurationssicherung:** Beim Aufräumen alter Sicherungen in `/config/snapmaker_u1_backup/` werden nur noch die eigenen Sicherungsordner gelöscht, nie Ordner, die du dort abgelegt hast.

Zeigt die Karte direkt nach einem Neustart „Custom element doesn't exist“, die Seite einmal neu laden.

**Aus 2.1.1**
- Beträge in der Karte (Kostenschätzung, Verlauf, Statistik, Spoolman-Bestand, Strom und Kosten) nutzen die Währung aus Home Assistant (*Einstellungen → System → Allgemein*) im Format deiner Sprache, z. B. `0,47 €`, `€0.47`, `₺700,00`. Die Preisfelder in den Einstellungen und im Einstellungsdialog der Karte zeigen die passende Einheit (`₺/kg`, `$/kWh` …), Push-Nachrichten ebenso.
- Preisgrenzen für jede Währung angehoben: Filament bis 100 000 pro kg, fester Strompreis bis 1 000 pro kWh (bisher 500 und 5).
- Türkisch für Karte und Integration.
- Behoben: Das HACS-Zip enthielt `__pycache__`-Dateien aus Unterordnern.

**Alles aus 2.1**

**Spoolman**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle). Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`. Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Neue Spule mit Vorschlägen: Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann der Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm). Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule; ein Katalog-Eintrag wird einmal in Spoolman übernommen und danach wiederverwendet. Hersteller und Material schlagen bekannte Namen vor; neu sind Ort und, im Reiter, der Kopf zum Zuordnen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`. Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang.

**G-Code-Vorschau**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Top Cover und Kammerheizung**
- Top-Cover-Modus in der Karte und als `select.…_top_cover_modus` (Leerlauf, kühlen, vorheizen, heiß), Kammer-Soll als Regler und als `number.…_top_cover_kammer_soll` (`SET_PURIFIER_MODE`).
- Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus), wenn Kammerheizung (Panda Breath / DragonBreath) oder Top Cover ihr Soll erreichen.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover; der Temperaturverlauf zeigt die Kammerheizung mit Soll.
- Nach der Firmware gebaut, ohne die Hardware selbst zu haben: Rückmeldung von Besitzern ist willkommen, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Sprachen**
- Karte und Integration jetzt auch auf Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant (regionale Varianten nutzen die Grundsprache, andere Sprachen bekommen Englisch). Push-Benachrichtigungen, Firmware-Meldungen und der Selbsttest bleiben vorerst Deutsch oder Englisch. Korrekturen von Muttersprachlern gern: `frontend/src/i18n/<sprache>.js` und `custom_components/snapmaker_u1_card/translations/<sprache>.json`.

**Behoben**
- Kamera unterwegs (Nabu Casa): Der Stream über Home Assistant startete bei jedem Neuaufbau der Karte neu; der Kamerarahmen bleibt jetzt stehen. `debug_camera: true` zeigt, was einen Neuaufbau ausgelöst hat.
- Vorschaubilder der Historie: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde, bekam kein Bild, und Bilder von Dateien, die aus der Dateiliste fielen, wurden gelöscht. Jetzt beim Druckstart geholt, behalten, solange die Historie sie nutzt, fehlende aus der Datei nachgeholt, wenn es sie noch gibt; sonst das Drucker-Symbol statt eines kaputten Bilds.
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

In HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.2b1

Beta. Changes from the review for the HACS / Home Assistant Marketplace catalogue (thanks to frenck).

- **Card no longer copied to `/config/www`.** The dashboard resource now points to the integration's own path `/snapmaker_u1_card/card/snapmaker-u1-card.js`. On the first start after the update the old `/local/snapmaker_u1_card/…` resource is moved to it, and the old copy of the card file under `/config/www/snapmaker_u1_card/` is removed (only that file; the folder only if it is empty then). Nothing else in `/config/www` is touched.
- **Your edits are kept.** The status-light blueprint and the Assist sentence files are only written when they are missing, or replaced when they are exactly a version the integration shipped earlier. A file you changed is never overwritten, even with the old `managed` line still in it.

Please check after updating and restarting Home Assistant: the card loads, *Dashboards → Resources* lists only `/snapmaker_u1_card/card/…`, and `/config/www/snapmaker_u1_card/` is gone.

### Deutsch

Beta. Änderungen aus der Prüfung für den Katalog von HACS / Home Assistant Marketplace (danke an frenck).

- **Karte wird nicht mehr nach `/config/www` kopiert.** Die Dashboard-Ressource zeigt jetzt auf den eigenen Pfad der Integration `/snapmaker_u1_card/card/snapmaker-u1-card.js`. Beim ersten Start nach dem Update wird die alte Ressource `/local/snapmaker_u1_card/…` darauf umgestellt und die alte Kopie der Kartendatei unter `/config/www/snapmaker_u1_card/` gelöscht (nur diese Datei, den Ordner nur, wenn er danach leer ist). Sonst wird in `/config/www` nichts angefasst.
- **Deine Änderungen bleiben.** Der Status-Licht-Blueprint und die Assist-Satzdateien werden nur geschrieben, wenn sie fehlen, oder ersetzt, wenn sie genau einer früher ausgelieferten Version entsprechen. Eine geänderte Datei wird nie überschrieben, auch nicht mit der alten `managed`-Zeile darin.

Bitte nach Update und Neustart von Home Assistant prüfen: Die Karte lädt, unter *Dashboards → Ressourcen* steht nur `/snapmaker_u1_card/card/…`, und `/config/www/snapmaker_u1_card/` ist weg.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.1

Your currency instead of a fixed €, higher price limits and Turkish. Thanks to [@anilgunduzz](https://github.com/anilgunduzz) for the pull request!

**New in 2.1.1**
- Amounts in the card (cost estimate, history, statistics, Spoolman stock, energy and cost) use the currency set in Home Assistant (*Settings → System → General*) and the format of your language, e.g. `0,47 €`, `€0.47`, `₺700,00`. The price fields in the settings and in the card's settings dialog show the matching unit (`₺/kg`, `$/kWh` …), push notifications too.
- Price limits raised for every currency: filament up to 100 000 per kg, fixed energy price up to 1 000 per kWh (was 500 and 5).
- Turkish for the card and the integration.
- Fixed: the HACS zip contained `__pycache__` files from subfolders.

Note for English: amounts in euro now read `€0.47` instead of `0.47 €`.

**Everything in 2.1**

**Spoolman**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold). Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`. Picking a spool for a head stays under the print heads.
- New spool with suggestions: typing in *Search filament* shows your own Spoolman filaments first, then Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the suggestions Spoolman itself uses; 1.75 mm only). A pick fills vendor, material, name, colour, net weight and empty spool weight; a catalogue entry is imported into Spoolman once and reused afterwards. Vendor and material fields suggest known names; new fields for location and, from the tab, the head to assign.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`. The catalogue needs Spoolman 0.18 or newer with internet access.

**G-code preview**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. Parsed once in the background; the last three previews are kept.

**Top cover and chamber heater**
- Top cover mode in the card and as `select.…_top_cover_mode` (idle, cool, preheat, hot), chamber target as a slider and as `number.…_top_cover_chamber_target` (`SET_PURIFIER_MODE`).
- Notification *Chamber is warm* (event `chamber_ready`, off by default) when the chamber heater (Panda Breath / DragonBreath) or the top cover reaches its target.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover; the temperature chart shows the chamber heater with its target.
- Built from the firmware without the hardware at hand: feedback from owners is welcome, ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Languages**
- Card and integration now also in Spanish, French, Italian, Portuguese and Dutch, following Home Assistant's language (regional variants use the base language, other languages get English). Push notifications, firmware messages and the self test stay German or English for now. Corrections from native speakers are welcome: `frontend/src/i18n/<language>.js` and `custom_components/snapmaker_u1_card/translations/<language>.json`.

**Fixed**
- Camera away from home (Nabu Casa): the stream through Home Assistant restarted every time the card rebuilt; the camera frame now stays in place. `debug_camera: true` logs what caused a rebuild.
- History thumbnails: a file uploaded and started straight from the slicer got no image, and images of files that dropped out of the file list were deleted. Now fetched at print start, kept while the history uses them, missing ones repaired from the file if it still exists; otherwise the printer icon instead of a broken image.
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

Update in HACS, restart Home Assistant and reload the dashboard.

### Deutsch

Deine Währung statt fest €, höhere Preisgrenzen und Türkisch. Danke an [@anilgunduzz](https://github.com/anilgunduzz) für den Pull Request!

**Neu in 2.1.1**
- Beträge in der Karte (Kostenschätzung, Verlauf, Statistik, Spoolman-Bestand, Strom und Kosten) nutzen die Währung aus Home Assistant (*Einstellungen → System → Allgemein*) im Format deiner Sprache, z. B. `0,47 €`, `€0.47`, `₺700,00`. Die Preisfelder in den Einstellungen und im Einstellungsdialog der Karte zeigen die passende Einheit (`₺/kg`, `$/kWh` …), Push-Nachrichten ebenso.
- Preisgrenzen für jede Währung angehoben: Filament bis 100 000 pro kg, fester Strompreis bis 1 000 pro kWh (bisher 500 und 5).
- Türkisch für Karte und Integration.
- Behoben: Das HACS-Zip enthielt `__pycache__`-Dateien aus Unterordnern.

**Alles aus 2.1**

**Spoolman**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle). Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`. Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Neue Spule mit Vorschlägen: Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann der Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm). Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule; ein Katalog-Eintrag wird einmal in Spoolman übernommen und danach wiederverwendet. Hersteller und Material schlagen bekannte Namen vor; neu sind Ort und, im Reiter, der Kopf zum Zuordnen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`. Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang.

**G-Code-Vorschau**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Top Cover und Kammerheizung**
- Top-Cover-Modus in der Karte und als `select.…_top_cover_modus` (Leerlauf, kühlen, vorheizen, heiß), Kammer-Soll als Regler und als `number.…_top_cover_kammer_soll` (`SET_PURIFIER_MODE`).
- Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus), wenn Kammerheizung (Panda Breath / DragonBreath) oder Top Cover ihr Soll erreichen.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover; der Temperaturverlauf zeigt die Kammerheizung mit Soll.
- Nach der Firmware gebaut, ohne die Hardware selbst zu haben: Rückmeldung von Besitzern ist willkommen, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Sprachen**
- Karte und Integration jetzt auch auf Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant (regionale Varianten nutzen die Grundsprache, andere Sprachen bekommen Englisch). Push-Benachrichtigungen, Firmware-Meldungen und der Selbsttest bleiben vorerst Deutsch oder Englisch. Korrekturen von Muttersprachlern gern: `frontend/src/i18n/<sprache>.js` und `custom_components/snapmaker_u1_card/translations/<sprache>.json`.

**Behoben**
- Kamera unterwegs (Nabu Casa): Der Stream über Home Assistant startete bei jedem Neuaufbau der Karte neu; der Kamerarahmen bleibt jetzt stehen. `debug_camera: true` zeigt, was einen Neuaufbau ausgelöst hat.
- Vorschaubilder der Historie: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde, bekam kein Bild, und Bilder von Dateien, die aus der Dateiliste fielen, wurden gelöscht. Jetzt beim Druckstart geholt, behalten, solange die Historie sie nutzt, fehlende aus der Datei nachgeholt, wenn es sie noch gibt; sonst das Drucker-Symbol statt eines kaputten Bilds.
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

In HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.0

Spoolman in its own tab, a G-code preview with sliders, the top cover controlled from the card and five more languages. Thanks to everyone who tested the betas!

**Spoolman**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold). Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`. Picking a spool for a head stays under the print heads.
- New spool with suggestions: typing in *Search filament* shows your own Spoolman filaments first, then Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the suggestions Spoolman itself uses; 1.75 mm only). A pick fills vendor, material, name, colour, net weight and empty spool weight; a catalogue entry is imported into Spoolman once and reused afterwards. Vendor and material fields suggest known names; new fields for location and, from the tab, the head to assign.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`. The catalogue needs Spoolman 0.18 or newer with internet access.

**G-code preview**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. Parsed once in the background; the last three previews are kept.

**Top cover and chamber heater**
- Top cover mode in the card and as `select.…_top_cover_mode` (idle, cool, preheat, hot), chamber target as a slider and as `number.…_top_cover_chamber_target` (`SET_PURIFIER_MODE`).
- Notification *Chamber is warm* (event `chamber_ready`, off by default) when the chamber heater (Panda Breath / DragonBreath) or the top cover reaches its target.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover; the temperature chart shows the chamber heater with its target.
- Built from the firmware without the hardware at hand: feedback from owners is welcome, ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Languages**
- Card and integration now also in Spanish, French, Italian, Portuguese and Dutch, following Home Assistant's language (regional variants use the base language, other languages get English). Push notifications, firmware messages and the self test stay German or English for now. Corrections from native speakers are welcome: `frontend/src/i18n/<language>.js` and `custom_components/snapmaker_u1_card/translations/<language>.json`.

**Fixed**
- Camera away from home (Nabu Casa): the stream through Home Assistant restarted every time the card rebuilt; the camera frame now stays in place. `debug_camera: true` logs what caused a rebuild.
- History thumbnails: a file uploaded and started straight from the slicer got no image, and images of files that dropped out of the file list were deleted. Now fetched at print start, kept while the history uses them, missing ones repaired from the file if it still exists; otherwise the printer icon instead of a broken image.
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

Update in HACS, restart Home Assistant and reload the dashboard.

### Deutsch

Spoolman im eigenen Reiter, eine G-Code-Vorschau mit Schiebereglern, die Top Cover aus der Karte steuern und fünf weitere Sprachen. Danke an alle, die die Betas getestet haben!

**Spoolman**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle). Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`. Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Neue Spule mit Vorschlägen: Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann der Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm). Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule; ein Katalog-Eintrag wird einmal in Spoolman übernommen und danach wiederverwendet. Hersteller und Material schlagen bekannte Namen vor; neu sind Ort und, im Reiter, der Kopf zum Zuordnen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`. Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang.

**G-Code-Vorschau**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Top Cover und Kammerheizung**
- Top-Cover-Modus in der Karte und als `select.…_top_cover_modus` (Leerlauf, kühlen, vorheizen, heiß), Kammer-Soll als Regler und als `number.…_top_cover_kammer_soll` (`SET_PURIFIER_MODE`).
- Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus), wenn Kammerheizung (Panda Breath / DragonBreath) oder Top Cover ihr Soll erreichen.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover; der Temperaturverlauf zeigt die Kammerheizung mit Soll.
- Nach der Firmware gebaut, ohne die Hardware selbst zu haben: Rückmeldung von Besitzern ist willkommen, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Sprachen**
- Karte und Integration jetzt auch auf Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant (regionale Varianten nutzen die Grundsprache, andere Sprachen bekommen Englisch). Push-Benachrichtigungen, Firmware-Meldungen und der Selbsttest bleiben vorerst Deutsch oder Englisch. Korrekturen von Muttersprachlern gern: `frontend/src/i18n/<sprache>.js` und `custom_components/snapmaker_u1_card/translations/<sprache>.json`.

**Behoben**
- Kamera unterwegs (Nabu Casa): Der Stream über Home Assistant startete bei jedem Neuaufbau der Karte neu; der Kamerarahmen bleibt jetzt stehen. `debug_camera: true` zeigt, was einen Neuaufbau ausgelöst hat.
- Vorschaubilder der Historie: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde, bekam kein Bild, und Bilder von Dateien, die aus der Dateiliste fielen, wurden gelöscht. Jetzt beim Druckstart geholt, behalten, solange die Historie sie nutzt, fehlende aus der Datei nachgeholt, wenn es sie noch gibt; sonst das Drucker-Symbol statt eines kaputten Bilds.
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

In HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.0b3

Beta. Five more languages. Includes everything from 2.1.0b1 and 2.1.0b2.

**Languages**
- The card and the integration (setup, settings, entities, services, notification events) now also speak Spanish, French, Italian, Portuguese and Dutch, following the language of Home Assistant. Regional variants use the base language (e.g. pt-BR → Portuguese, nl-BE → Dutch); other languages get English.
- Push notifications, firmware messages and the self test text stay German or English for now.
- Corrections from native speakers are welcome as an issue or pull request: `frontend/src/i18n/<language>.js` (card) and `custom_components/snapmaker_u1_card/translations/<language>.json` (integration).

**Fixed**
- Home Assistant's validation (hassfest) failed on a service description with angle brackets.

### Deutsch

Beta. Fünf weitere Sprachen. Enthält alles aus 2.1.0b1 und 2.1.0b2.

**Sprachen**
- Karte und Integration (Einrichtung, Einstellungen, Entitäten, Dienste, Benachrichtigungsereignisse) sprechen jetzt auch Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch, passend zur Sprache von Home Assistant. Regionale Varianten nutzen die Grundsprache (z. B. pt-BR → Portugiesisch, nl-BE → Niederländisch); andere Sprachen bekommen Englisch.
- Push-Benachrichtigungen, Firmware-Meldungen und der Text des Selbsttests bleiben vorerst Deutsch oder Englisch.
- Korrekturen von Muttersprachlern gern als Issue oder Pull Request: `frontend/src/i18n/<sprache>.js` (Karte) und `custom_components/snapmaker_u1_card/translations/<sprache>.json` (Integration).

**Behoben**
- Die Prüfung von Home Assistant (hassfest) scheiterte an einer Dienstbeschreibung mit spitzen Klammern.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.0b2

Beta. Spoolman tab, suggestions for new spools and a G-code preview with sliders. Includes everything from 2.1.0b1 (top cover mode and chamber target, chamber-warm notification, real filter hours, chamber heater in the chart, camera keeps running when the card rebuilds).

**Spoolman stock**
- New tab *Spoolman* (only with Spoolman set up): every active spool with colour, vendor, material, location, the head it is in and the remaining weight as a bar (orange below the warning threshold).
- Totals on top (spools, kg left, value from the spool prices), filter by material, search by name, vendor, location or `#ID`.

**New spool with suggestions**
- Typing in *Search filament* shows your own Spoolman filaments first, then matches from Spoolman's catalogue [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (the same suggestions Spoolman's own interface uses; 1.75 mm only, fetched once a day).
- A pick fills vendor, material, name, colour, net weight and empty spool weight. An own filament is used as it is; a catalogue entry is imported into Spoolman once (with colour, density and temperatures) and reused afterwards.
- Vendor and material fields suggest the known names. New fields: location, and in the *Spoolman* tab the head to assign (or none). Picking a spool for a head stays under the print heads.
- Service `create_spool`: new fields `filament_id`, `external_id` and `location`; `material` is optional with either ID.
- The catalogue needs Spoolman 0.18 or newer with internet access; otherwise only your own filaments are suggested.

**G-code preview with sliders**
- Layer view during a print: slider *Layer* browses the whole file (earlier layers printed, later ones pending), *Live* goes back; slider *Progress* plays the layer path by path, in the bed view with the nozzle.
- Print dialog: *G-code preview* shows any file before printing, layer by layer with the same sliders, in the colours of the heads chosen in the dialog. The file is parsed once in the background; the last three previews are kept.

**Fixed**
- History without a thumbnail: a file uploaded and started straight from the slicer (not in the file list yet) got no image, and images of files that dropped out of the list were deleted although the history still showed them. Now the image is fetched at print start, kept while the history uses it, and missing ones are taken from the file again if it still exists. Without the file the card shows the printer icon instead of a broken image.

### Deutsch

Beta. Reiter Spoolman, Vorschläge für neue Spulen und G-Code-Vorschau mit Schiebereglern. Enthält alles aus 2.1.0b1 (Top-Cover-Modus und Kammer-Soll, Meldung „Kammer ist warm“, echte Filterstunden, Kammerheizung im Verlauf, Kamera läuft beim Neuaufbau der Karte weiter).

**Spoolman-Bestand**
- Neuer Reiter *Spoolman* (nur mit eingerichtetem Spoolman): alle aktiven Spulen mit Farbe, Hersteller, Material, Ort, dem Kopf, in dem sie steckt, und dem Restgewicht als Balken (orange unter der Warnschwelle).
- Oben die Summen (Spulen, kg übrig, Wert aus den Spulenpreisen), Filter nach Material, Suche nach Name, Hersteller, Ort oder `#ID`.

**Neue Spule mit Vorschlägen**
- Beim Tippen in *Filament suchen* erscheinen zuerst deine Spoolman-Filamente, dann Treffer aus dem Spoolman-Katalog [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (dieselben Vorschläge wie in Spoolman selbst; nur 1,75 mm, einmal am Tag geladen).
- Ein Treffer füllt Hersteller, Material, Name, Farbe, Nettogewicht und Leerspule. Ein eigenes Filament wird so genommen; ein Katalog-Eintrag wird einmal in Spoolman übernommen (mit Farbe, Dichte und Temperaturen) und danach wiederverwendet.
- Hersteller und Material schlagen bekannte Namen vor. Neu: Ort, und im Reiter *Spoolman* der Kopf zum Zuordnen (oder keiner). Die Spulenwahl je Kopf bleibt unter den Druckköpfen.
- Dienst `create_spool`: neue Felder `filament_id`, `external_id` und `location`; `material` ist mit einer der IDs optional.
- Der Katalog braucht Spoolman 0.18 oder neuer mit Internetzugang; sonst werden nur deine eigenen Filamente vorgeschlagen.

**G-Code-Vorschau mit Schiebereglern**
- Schichtansicht im Druck: Regler *Schicht* blättert durch die ganze Datei (frühere Schichten gedruckt, spätere folgen), *Live* springt zurück; Regler *Fortschritt* spielt die Schicht Bahn für Bahn ab, in der Bettansicht mit Düse.
- Druckdialog: *G-Code-Vorschau* zeigt jede Datei vor dem Druck, Schicht für Schicht mit denselben Reglern, in den Farben der im Dialog gewählten Köpfe. Die Datei wird einmal im Hintergrund zerlegt; die letzten drei Vorschauen bleiben gespeichert.

**Behoben**
- Historie ohne Vorschaubild: Eine Datei, die direkt aus dem Slicer hochgeladen und gestartet wurde (noch nicht in der Dateiliste), bekam kein Bild, und Bilder von Dateien, die aus der Liste fielen, wurden gelöscht, obwohl die Historie sie noch zeigte. Jetzt wird das Bild beim Druckstart geholt, bleibt erhalten, solange die Historie es nutzt, und fehlende werden aus der Datei nachgeholt, wenn es sie noch gibt. Ohne Datei zeigt die Karte das Drucker-Symbol statt eines kaputten Bilds.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.1.0b1

Beta. Top cover and chamber heater features, and a smoother camera away from home.

**Testers wanted:** I built the top cover and Panda Breath / DragonBreath parts from the firmware without owning the hardware. If you have one, please try it and report back in an [issue](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues), ideally with the diagnostics file. Without a top cover or chamber heater nothing of this shows up.

**Top cover**
- Mode right in the card (chips on the top cover panel) and as `select.…_top_cover_mode`: idle, cool, preheat, hot (`SET_PURIFIER_MODE`).
- Chamber target as a slider (presets 35/45/55 °C, up to 70 °C) and as `number.…_top_cover_chamber_target`.
- The maintenance item *Replace the air filter* counts the real filter hours of the top cover instead of print hours.

**Chamber heater and notifications**
- New notification *Chamber is warm* (event `chamber_ready`, off by default): once when the chamber heater (Panda Breath / DragonBreath) or the top cover in preheat/hot reaches its target. A new target arms it again; no message after a restart.
- The temperature chart shows the chamber heater with its target.

**Camera**
- Away from home (Nabu Casa) the stream through Home Assistant restarted every time the card rebuilt (pause, Spoolman weight, maintenance progress and so on): HA's player closes its connection when it leaves the page. The camera frame now stays in place during a rebuild. With `debug_camera: true` the browser console shows what caused a rebuild.

### Deutsch

Beta. Funktionen für Top Cover und Kammerheizung, und eine ruhigere Kamera unterwegs.

**Tester gesucht:** Top Cover und Panda Breath / DragonBreath habe ich nach der Firmware gebaut, ohne die Hardware selbst zu haben. Wer eins hat: bitte ausprobieren und als [Issue](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues) melden, am besten mit Diagnose-Datei. Ohne Top Cover oder Kammerheizung taucht davon nichts auf.

**Top Cover**
- Modus direkt in der Karte (Chips im Top-Cover-Bereich) und als `select.…_top_cover_modus`: Leerlauf, Kammer kühlen, vorheizen, heiß (`SET_PURIFIER_MODE`).
- Kammer-Soll als Regler (Schnellwerte 35/45/55 °C, bis 70 °C) und als `number.…_top_cover_kammer_soll`.
- Der Wartungspunkt *Luftfilter wechseln* zählt die echten Filterstunden der Top Cover statt Druckstunden.

**Kammerheizung und Benachrichtigungen**
- Neue Benachrichtigung *Kammer ist warm* (Ereignis `chamber_ready`, standardmäßig aus): einmal, wenn die Kammerheizung (Panda Breath / DragonBreath) oder die Top Cover beim Vorheizen/Heiß ihr Soll erreicht. Ein neues Soll schaltet sie wieder scharf; nach einem Neustart keine Meldung.
- Der Temperaturverlauf zeigt die Kammerheizung mit ihrem Soll.

**Kamera**
- Unterwegs (Nabu Casa) startete der Stream über Home Assistant bei jedem Neuaufbau der Karte neu (Pause, Spoolman-Gewicht, Wartungsfortschritt usw.): Der Player von HA baut seine Verbindung ab, sobald er die Seite verlässt. Der Kamerarahmen bleibt beim Neuaufbau jetzt stehen. Mit `debug_camera: true` zeigt die Browser-Konsole, was einen Neuaufbau ausgelöst hat.

⭐ [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0

**No Moonraker integration needed any more.** The card used to need a second integration for temperatures, fans, light, axes, layer and most controls. Since 2.0 the Snapmaker U1 Card integration talks to the printer itself for all of it. One integration, one setup, and everything reacts faster: values arrive over the live connection within about a second instead of every 30 s. Thanks to everyone who tested the seven betas!

**Straight from the printer**
- All printer values: temperatures (bed, four nozzles, chamber, stepper drivers), targets and heater power, fans, light, outputs, filament sensors, axis position, speed, layer, progress, MCU load, CPU temperature and load, memory, job queue and print totals. The objects come from the printer's object list, so modified configurations work too.
- All controls: pause, resume, cancel, emergency stop, homing (locked during a print), target temperatures, part and chamber fan, speed, chamber light and switches. New service `machine_command` for automations; only objects the printer reports are accepted and values are clamped.
- New entities: temperatures, progress, print state, layer, targets, part fan, speed, buttons, chamber light and the diagnostic sensors *Printer values* and *CPU temperature*.
- An existing Moonraker integration may stay as a fallback, or be disabled or removed.

**Settings in the card**
- *System → Settings* (admins): the same settings as *Configure* in Home Assistant, grouped, with the current value next to each chosen entity and the Spoolman price next to each filament price. Same checks as in Home Assistant; only changed sections are saved.

**Camera**
- Away from home (Nabu Casa) the card plays the RTSP stream through Home Assistant instead of MJPEG through the proxy: H.264, far less data, smooth. At home the direct WebRTC stays. Without RTSP (stock firmware) nothing changes. Option `camera_ha_stream`.
- The zoom goes back after 60 s without interaction and whenever you leave the page (option `camera_zoom_reset`).

**Temperature chart**
- Besides heads and bed: chamber, X/Y stepper drivers (while the motors run), CPU and any further temperature sensor of the printer configuration. Tap an entry in the legend to hide or show its line.

**Spoolman**
- Create a spool right from the card, prefilled with the head's filament; vendor and filament are reused or created. Service `create_spool`.
- Filament prices from Spoolman: the spool in each head counts at the end of a print, otherwise the Spoolman average per material; your own prices fill the gaps.

**Fixes since 1.6.3**
- "Second camera found" without a USB camera (paxx12 lists the built-in camera twice).
- Stepper temperatures now appear in the card once the motors are on.

**Good to know when updating**
- Restart Home Assistant and reload the dashboard.
- Best do without the Moonraker integration now: it queries the printer a second time and only adds load. *Settings → Devices & services → Moonraker → ⋮ → Disable* (or remove it). Your own automations with its entities need the new entities instead.
- The README is shorter now; details moved to the [docs](https://github.com/Ironoxx/ha-snapmaker-u1-card/tree/main/docs).

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Keine Moonraker-Integration mehr nötig.** Bisher brauchte die Karte für Temperaturen, Lüfter, Licht, Achsen, Schicht und die meisten Steuerungen eine zweite Integration. Seit 2.0 spricht die Integration Snapmaker U1 Card dafür selbst mit dem Drucker. Eine Integration, eine Einrichtung, und alles reagiert schneller: Werte kommen über die Live-Verbindung innerhalb etwa einer Sekunde statt alle 30 s. Danke an alle, die die sieben Betas getestet haben!

**Direkt vom Drucker**
- Alle Druckerwerte: Temperaturen (Bett, vier Düsen, Innenraum, Schrittmotortreiber), Sollwerte und Heizleistung, Lüfter, Licht, Ausgänge, Filamentsensoren, Achsposition, Geschwindigkeit, Schicht, Fortschritt, MCU-Last, CPU-Temperatur und -Last, Speicher, Warteschlange und Druckstatistik. Die Objekte kommen aus der Objektliste des Druckers, geänderte Konfigurationen funktionieren also auch.
- Alle Steuerungen: Pause, Fortsetzen, Abbrechen, Not-Halt, Referenzfahrt (im Druck gesperrt), Solltemperaturen, Bauteil- und Innenraumlüfter, Geschwindigkeit, Innenraumlicht und Schalter. Neuer Dienst `machine_command` für Automationen; nur Objekte, die der Drucker meldet, Werte werden begrenzt.
- Neue Entitäten: Temperaturen, Fortschritt, Druckstatus, Schicht, Sollwerte, Bauteillüfter, Geschwindigkeit, Knöpfe, Innenraumlicht und die Diagnose-Sensoren *Druckerwerte* und *CPU-Temperatur*.
- Eine vorhandene Moonraker-Integration darf als Rückfall bleiben oder deaktiviert bzw. entfernt werden.

**Einstellungen in der Karte**
- *System → Einstellungen* (Admins): dieselben Einstellungen wie *Konfigurieren* in Home Assistant, gegliedert, mit dem aktuellen Wert neben jeder gewählten Entität und dem Spoolman-Preis neben jedem Filamentpreis. Dieselben Prüfungen wie in Home Assistant; gespeichert werden nur geänderte Bereiche.

**Kamera**
- Unterwegs (Nabu Casa) spielt die Karte den RTSP-Stream über Home Assistant ab statt MJPEG über den Proxy: H.264, viel weniger Daten, flüssig. Zu Hause bleibt das direkte WebRTC. Ohne RTSP (Stock-Firmware) ändert sich nichts. Option `camera_ha_stream`.
- Der Zoom geht nach 60 s ohne Bedienung und beim Verlassen der Seite zurück (Option `camera_zoom_reset`).

**Temperaturverlauf**
- Neben Köpfen und Bett: Innenraum, Schrittmotortreiber X/Y (solange die Motoren laufen), CPU und jeder weitere Temperatursensor der Druckerkonfiguration. Ein Tipp auf einen Eintrag der Legende blendet die Linie aus oder ein.

**Spoolman**
- Neue Spule direkt aus der Karte anlegen, vorausgefüllt mit dem Filament des Kopfs; Hersteller und Filament werden wiederverwendet oder angelegt. Dienst `create_spool`.
- Filamentpreise aus Spoolman: Am Druckende zählt die Spule im jeweiligen Kopf, sonst der Spoolman-Durchschnitt je Material; eigene Preise füllen die Lücken.

**Behoben seit 1.6.3**
- „Zweite Kamera gefunden“ ohne USB-Kamera (paxx12 listet die eingebaute Kamera doppelt).
- Stepper-Temperaturen erscheinen jetzt in der Karte, sobald die Motoren laufen.

**Gut zu wissen beim Update**
- Home Assistant neu starten und das Dashboard neu laden.
- Am besten verzichtest du jetzt auf die Moonraker-Integration: Sie fragt den Drucker ein zweites Mal ab und belastet ihn nur zusätzlich. *Einstellungen → Geräte & Dienste → Moonraker → ⋮ → Deaktivieren* (oder entfernen). Eigene Automationen mit deren Entitäten brauchen dann die neuen Entitäten.
- Das README ist jetzt kürzer; die Details stehen in den [Docs](https://github.com/Ironoxx/ha-snapmaker-u1-card/tree/main/docs/de).

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b7

**Seventh beta of 2.0.** Installs only with *Show beta versions* turned on for this repository in HACS. Everything from b1–b6 is included (details below).

**New**
- **Smooth camera away from home:** over Nabu Casa (or another way without a direct path to the printer) the card used to fall back to MJPEG through the HA proxy – choppy, like the stock firmware. With RTSP enabled (paxx12) it now plays the RTSP stream through Home Assistant's own streaming (WebRTC via HA with Nabu Casa's relay servers, else HLS): H.264, far less data, smooth. With Nabu Casa it no longer waits 8 s for a direct WebRTC attempt that cannot work. At home the direct WebRTC stays (fastest). Without RTSP (stock firmware) nothing changes. Card option `camera_ha_stream: off` turns it off.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Siebte Beta von 2.0.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus b1–b6 ist enthalten (Details unten).

**Neu**
- **Flüssige Kamera unterwegs:** Über Nabu Casa (oder einen anderen Weg ohne direkte Verbindung zum Drucker) fiel die Karte bisher auf MJPEG über den HA-Proxy zurück – ruckelig wie bei der Original-Firmware. Mit eingeschaltetem RTSP (paxx12) spielt sie jetzt den RTSP-Stream über das eigene Streaming von Home Assistant ab (WebRTC über HA mit den Vermittlungsservern von Nabu Casa, sonst HLS): H.264, viel weniger Daten, flüssig. Bei Nabu Casa wartet sie nicht mehr 8 s auf einen direkten WebRTC-Versuch, der dort nicht klappen kann. Zu Hause bleibt das direkte WebRTC (am schnellsten). Ohne RTSP (Stock-Firmware) ändert sich nichts. Kartenoption `camera_ha_stream: off` schaltet es ab.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b6

**Sixth beta of 2.0.** Installs only with *Show beta versions* turned on for this repository in HACS. Everything from b1–b5 is included (details below).

**New**
- **CPU temperature of the printer's computer:** Moonraker sends it once a second; the integration records it for the temperature chart (last 20 minutes, can be hidden via the legend like every line), shows it in the *System* tab and offers it as a diagnostic sensor *CPU temperature*. Useful in a closed enclosure with ABS/ASA.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Sechste Beta von 2.0.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus b1–b5 ist enthalten (Details unten).

**Neu**
- **CPU-Temperatur des Rechners im Drucker:** Moonraker sendet sie jede Sekunde; die Integration zeichnet sie für den Temperaturverlauf auf (letzte 20 Minuten, wie jede Linie über die Legende ausblendbar), zeigt sie im Reiter *System* und bietet sie als Diagnose-Sensor *CPU-Temperatur* an. Nützlich im geschlossenen Gehäuse mit ABS/ASA.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b5

**Fifth beta of 2.0.** Installs only with *Show beta versions* turned on for this repository in HACS. Everything from b1–b4 is included (details below).

**New**
- **Temperature chart with chamber and stepper drivers:** besides the heads and the bed, the chart in the *Control* tab now shows the chamber air and the X/Y stepper drivers (while the motors are on – gaps when they are off). Further temperature sensors in the printer configuration (e.g. added by a mod) show up automatically. Tap an entry in the legend to hide or show its line; the choice is remembered per browser.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Fünfte Beta von 2.0.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus b1–b4 ist enthalten (Details unten).

**Neu**
- **Temperaturverlauf mit Innenraum und Schrittmotortreibern:** Neben Köpfen und Bett zeigt das Diagramm im Reiter *Steuerung* jetzt auch die Innenraumluft und die Treiber X/Y (solange die Motoren an sind – Lücken, wenn sie aus sind). Weitere Temperatursensoren aus der Druckerkonfiguration (z. B. durch einen Mod) erscheinen automatisch. Ein Tipp auf einen Eintrag der Legende blendet die Linie aus oder ein; die Wahl merkt sich der Browser.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b4

**Fourth beta of 2.0 – fixes from testing b3.** Installs only with *Show beta versions* turned on for this repository in HACS. Everything from b1–b3 is included (details below).

**Fixed**
- Chamber temperature, part fan and speed stayed *unavailable*: these values only arrive once the printer's object list is known, and their entities were only created at the very first update. Each entity is now created as soon as its value shows up; existing entries are taken over.
- Stepper temperatures (X/Y) never appeared in the card: Klipper only reports the driver temperature while the motors are on, and the rows were only built at the first render. They now appear after homing or during a print and disappear when the motors switch off.

**Improved**
- Settings in the card: long lists of notify services fold away (chosen ones first), long names wrap, correct singular ("1 target", "1 material").
- Diagnostics include the printer values, the object list and the subscription.
- README: screenshot of the settings in the card.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Vierte Beta von 2.0 – Korrekturen aus dem Test von b3.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus b1–b3 ist enthalten (Details unten).

**Behoben**
- Innenraumtemperatur, Bauteillüfter und Geschwindigkeit blieben *nicht verfügbar*: Diese Werte kommen erst, wenn die Objektliste des Druckers bekannt ist, und ihre Entitäten wurden nur beim allerersten Abruf angelegt. Jetzt entsteht jede Entität, sobald ihr Wert auftaucht; vorhandene Einträge werden übernommen.
- Stepper-Temperaturen (X/Y) erschienen nie in der Karte: Klipper meldet die Treibertemperatur nur bei eingeschalteten Motoren, und die Zeilen wurden nur beim ersten Aufbau angelegt. Jetzt erscheinen sie nach der Referenzfahrt oder im Druck und verschwinden, wenn die Motoren abschalten.

**Verbessert**
- Einstellungen in der Karte: lange Listen von Benachrichtigungsdiensten werden eingeklappt (gewählte zuerst), lange Namen brechen um, richtige Einzahl („1 Ziel“, „1 Material“).
- Die Diagnose enthält die Druckerwerte, die Objektliste und das Abo.
- README: Screenshot der Einstellungen in der Karte.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b3

**Third beta of 2.0 – the last one before 2.0.0.** Installs only with *Show beta versions* turned on for this repository in HACS. Everything from b1 and b2 is included: the card no longer needs the Moonraker integration (details below).

**New**
- **Settings right in the card:** *System → Settings* (admins only). The same options as *Configure* in Home Assistant, but grouped with a short summary per section, the current value next to each chosen entity (e.g. "Thomi 3D: on", "85 W") and the Spoolman price next to each filament price. Only changed sections are saved, with the same checks as in Home Assistant; the integration then reloads briefly.
- **Filament prices from Spoolman:** at the end of a print the price of the spool in each head counts, otherwise the average price per kg of your spools of that material. Your own prices only apply to materials without a price in Spoolman. The print cost sensor now also exists with Spoolman alone.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Dritte Beta von 2.0 – die letzte vor 2.0.0.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus b1 und b2 ist enthalten: Die Karte braucht keine Moonraker-Integration mehr (Details unten).

**Neu**
- **Einstellungen direkt in der Karte:** *System → Einstellungen* (nur für Admins). Dieselben Optionen wie *Konfigurieren* in Home Assistant, aber gegliedert mit kurzer Zusammenfassung je Bereich, dem aktuellen Wert neben jeder gewählten Entität (z. B. „Thomi 3D: an“, „85 W“) und dem Spoolman-Preis neben jedem Filamentpreis. Gespeichert werden nur geänderte Bereiche, mit denselben Prüfungen wie in Home Assistant; die Integration lädt danach kurz neu.
- **Filamentpreise aus Spoolman:** Am Druckende zählt der Preis der Spule im jeweiligen Kopf, sonst der Durchschnittspreis je kg deiner Spulen dieses Materials. Eigene Preise gelten nur für Materialien ohne Preis in Spoolman. Der Sensor für die Druckkosten entsteht jetzt auch mit Spoolman allein.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b2

**Second beta of 2.0** – thanks for testing b1! Installs only with *Show beta versions* turned on for this repository in HACS. Everything from 2.0.0b1 is included: the card no longer needs the Moonraker integration (details below at 2.0.0b1).

**New**
- **Create a spool in Spoolman from the card:** the spool picker has *Create new spool*, prefilled with the head's material, vendor and colour (RFID data if there is a tag). Vendor and filament are reused if they exist, otherwise created; the new spool is assigned to the head right away (with SpoolLink via `SET_SPOOL_ID`). Also as service `snapmaker_u1_card.create_spool`.
- **Camera zoom goes back by itself:** after 60 s without interaction and always when you leave the page, switch apps or scroll the card away. Card option `camera_zoom_reset` (seconds, `0` = never).

**Fixed**
- "Second camera (USB) found" without a USB camera: paxx12 lists the built-in camera twice (MJPEG and WebRTC). Only a webcam in another folder (`/webcam2/`) now counts as a second camera. The entity *Camera 2* then becomes unavailable and can be deleted.
- Self test: disabled Moonraker integration entities are no longer counted.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Zweite Beta von 2.0** – danke fürs Testen von b1! Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist. Alles aus 2.0.0b1 ist enthalten: Die Karte braucht keine Moonraker-Integration mehr (Details unten bei 2.0.0b1).

**Neu**
- **Spule in Spoolman direkt aus der Karte anlegen:** In der Spulenauswahl gibt es *Neue Spule anlegen*, vorausgefüllt mit Material, Hersteller und Farbe des Kopfs (RFID-Daten, wenn ein Tag da ist). Hersteller und Filament werden wiederverwendet, wenn es sie gibt, sonst angelegt; die neue Spule wird dem Kopf sofort zugeordnet (mit SpoolLink per `SET_SPOOL_ID`). Auch als Dienst `snapmaker_u1_card.create_spool`.
- **Kamera-Zoom geht von selbst zurück:** nach 60 s ohne Bedienung und immer, wenn man die Seite verlässt, die App wechselt oder die Karte wegscrollt. Kartenoption `camera_zoom_reset` (Sekunden, `0` = nie).

**Behoben**
- „Zweite Kamera (USB) gefunden“ ohne USB-Kamera: paxx12 listet die eingebaute Kamera doppelt (MJPEG und WebRTC). Als zweite Kamera zählt jetzt nur eine Webcam in einem anderen Ordner (`/webcam2/`). Die Entität *Kamera 2* wird dann nicht verfügbar und kann gelöscht werden.
- Selbsttest: Deaktivierte Entitäten der Moonraker-Integration werden nicht mehr mitgezählt.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 2.0.0b1

**Beta of 2.0 – please test and report back.** Installs only if you turn on *Show beta versions* for this repository in HACS (in the redownload dialog). Everything from 1.6.3 is included.

**No Moonraker integration needed any more.** The card used to need a second integration for temperatures, fans, light, axes, layer and the controls. Since 2.0 the Snapmaker U1 Card integration talks to the printer for all of it itself – over the live subscription it already had, so values arrive within a second instead of every 30 s.

**What's new**
- **All printer values from the integration:** temperatures (bed, all four nozzles, chamber, stepper drivers), target temperatures and heater power, fans (part, chamber, nozzle fans), light, output pins, filament sensors, axes position, speed, layer, progress, MCU load and awake time, system load, memory, job queue and print totals. Objects are taken from the printer's object list, so other configs work too.
- **All controls through the integration:** pause, resume, cancel, emergency stop, homing (all/X/Y/Z, locked during a print), target temperatures, part fan, chamber fan, speed, chamber light and switches. New service `snapmaker_u1_card.machine_command` for automations – only objects the printer reports are accepted, values are clamped.
- **New entities:** printer values (one diagnostic sensor the card reads), bed/nozzle/chamber temperature, progress, print state, layer, target temperatures, part fan, speed, buttons for pause/resume/cancel/emergency stop/homing and the chamber light.
- **Fallback:** an existing Moonraker integration can stay. The card prefers the integration's values and only falls back to the Moonraker entities when its own are missing (e.g. an older backend).
- **Status-light blueprint** also accepts the integration's *Print state* sensor.
- **Self test:** "Values straight from the printer – Moonraker integration not needed" instead of a warning when it is missing.
- Notification button *Light* and the light for the result photo use the integration's own light.

**Good to know**
- Restart Home Assistant and reload the dashboard.
- The Moonraker integration's camera is no longer needed either: the integration has had its own camera since 1.5.
- If you set `prefix` in the card for several printers, keep it: it still selects the printer.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Beta von 2.0 – bitte testen und Rückmeldung geben.** Wird nur installiert, wenn in HACS für dieses Repository *Betaversionen anzeigen* eingeschaltet ist (im Dialog „Erneut herunterladen“). Alles aus 1.6.3 ist enthalten.

**Keine Moonraker-Integration mehr nötig.** Bisher brauchte die Karte für Temperaturen, Lüfter, Licht, Achsen, Schicht und die Steuerung eine zweite Integration. Seit 2.0 spricht die Integration Snapmaker U1 Card dafür selbst mit dem Drucker – über das Live-Abo, das sie ohnehin hatte. Werte kommen dadurch innerhalb einer Sekunde statt alle 30 s.

**Neu**
- **Alle Druckerwerte von der Integration:** Temperaturen (Bett, alle vier Düsen, Innenraum, Schrittmotortreiber), Solltemperaturen und Heizleistung, Lüfter (Bauteil, Innenraum, Düsenlüfter), Licht, Ausgänge, Filamentsensoren, Achsposition, Geschwindigkeit, Schicht, Fortschritt, MCU-Last und Wachzeit, Systemlast, Speicher, Warteschlange und Druckstatistik. Die Objekte kommen aus der Objektliste des Druckers, andere Konfigurationen funktionieren also auch.
- **Alle Steuerungen über die Integration:** Pause, Fortsetzen, Abbrechen, Not-Halt, Referenzfahrt (alle/X/Y/Z, im Druck gesperrt), Solltemperaturen, Bauteillüfter, Innenraumlüfter, Geschwindigkeit, Innenraumlicht und Schalter. Neuer Dienst `snapmaker_u1_card.machine_command` für Automationen – nur Objekte, die der Drucker meldet, Werte werden begrenzt.
- **Neue Entitäten:** Druckerwerte (ein Diagnose-Sensor, den die Karte liest), Bett-/Düsen-/Innenraumtemperatur, Fortschritt, Druckstatus, Schicht, Solltemperaturen, Bauteillüfter, Geschwindigkeit, Knöpfe für Pause/Fortsetzen/Abbrechen/Not-Halt/Referenzfahrt und das Innenraumlicht.
- **Rückfall:** Eine vorhandene Moonraker-Integration kann bleiben. Die Karte nimmt bevorzugt die Werte der Integration und greift nur auf die Moonraker-Entitäten zurück, wenn eigene fehlen (z. B. älteres Backend).
- **Blueprint Status-Licht** nimmt auch den Sensor *Druckstatus* der Integration.
- **Selbsttest:** „Werte direkt vom Drucker – Moonraker-Integration nicht nötig“ statt einer Warnung, wenn sie fehlt.
- Benachrichtigungsknopf *Licht* und das Licht fürs Ergebnisfoto nutzen das eigene Licht der Integration.

**Gut zu wissen**
- Home Assistant neu starten und das Dashboard neu laden.
- Die Kamera der Moonraker-Integration wird ebenfalls nicht mehr gebraucht: Die Integration hat seit 1.5 eine eigene.
- Wer in der Karte bei mehreren Druckern `prefix` gesetzt hat, lässt ihn so: Er wählt weiterhin den Drucker.

⭐ Gefällt dir das? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Kauf mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 1.6.3

Bug fix release on top of the big 1.6 update – the full list of what's new in 1.6 is below.

**Fixed in 1.6.3**
- Camera with WebRTC: the image frame took the format of the MJPEG stream (e.g. 4:3) while the WebRTC video is 16:9 – black bars above and below. The playing video now sets the format.
- Spools from Spoolman via SpoolLink showed an "RFID" badge although the spool has no tag; they now show "Spoolman". A real tag stays "RFID".
- Timelapses showed up twice when the firmware lists the same folder under two Moonraker roots.
- "Print finished": energy and cost use the language's decimal separator (0,04 kWh); a single head pick is no longer listed as a tool change (also in the history).
- Fullscreen camera on a large screen: progress, state and buttons grow with the screen.
- Tablet layout: the print heads now sit on the left under the job (always visible), the layer view uses the full right column, and there is no empty overview tab while idle.

**Fixed in 1.6.2 / 1.6.1**
- Maintenance: text and bar follow whichever of hours and months comes first; *Replace the air filter* only with a top cover.
- After an update to a new minor version, Home Assistant shows a notification with the highlights once.

**The big one.** 1.6 is the largest update so far: machine control, a much smarter Spoolman, WebRTC camera, slicer settings before printing, a status-light blueprint and lots of small things that make the card feel faster. Everything below is new since 1.5.2. Thanks to everyone who tested the betas!

**Control the machine**
- **Flow** (M221) slider next to the speed, also during a print.
- **Bed mesh heatmap** of the probed points with spread, lowest and highest point.
- **G-code console** with the printer's answers; during a print only safe tuning commands are accepted.
- **Pick and park heads** from the head details (service `tool_change`), locked during a print.
- **Top cover** support (chamber mode, exhaust/circulation fan, filter runtime) and **chamber heaters** BIQU Panda Breath / DragonBreath (paxx12 firmware) – their entities only appear when the hardware is there.
- **Nozzle per head**: diameter and high flow in the head details; the print dialog warns when a file was sliced for another nozzle.

**Instant feedback**
- Pause, resume and cancel show "Pausing …" / "Resuming …" / "Cancelling …" right after the tap, the light toggles immediately, switches pulse until confirmed.
- The print state comes from the integration's live connection – a pause shows up seconds earlier.

**Camera**
- **WebRTC in the card** (paxx12 Extended Firmware): less delay and far less data than MJPEG, MJPEG stays as fallback (option `camera_webrtc`).
- paxx12 2.x stream detected correctly, **RTSP** offered to Home Assistant automatically, **second camera** (USB) with a switch button.

**Spoolman**
- **paxx12 SpoolLink** detected automatically: no double booking, spool per head comes from the printer, choosing a spool sends `SET_SPOOL_ID`.
- Choosing a spool **loads its filament** into the head (material, sub type, vendor, colour) – **multi-colour spools** with all their colours.
- **Before → after per print** in the history (`#5 550 g → 460 g`).
- **Weigh a spool** in the head details – Spoolman is only needed to add new spools.
- **Unload and reload a head:** it offers its previous spool ("Use #5 … again?"), one tap restores it. Option: offer, set automatically or off.

**Files and printing**
- **Slicer settings in the print dialog:** layer height, walls, infill, supports, brim, plate, speeds and temperatures per filament (service `file_settings`).

**Notifications and maintenance**
- **Maintenance in calendar months** (Snapmaker's U1 maintenance guide) next to print hours, with a *Maintenance due* push.
- Progress notification: camera image or model preview; it now disappears reliably when the print is finished, also after a restart during the print.

**Look and automations**
- **Status light blueprint** installed with the integration: colours WLED or any colour light by the print state.
- **Own accent colour** for the card and the mini card.
- The card is also available as `custom:snapmaker-u1-card-ironoxx` (another integration ships a card with the same name; the self test tells you).

**Good to know when updating**
- Restart Home Assistant and reload the dashboard.
- Card sections `mesh` and `console` are new; if you list sections with `show:`, add them.
- With SpoolLink the integration no longer books usage itself – Moonraker does.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

Bugfix-Version auf dem großen 1.6-Update – die komplette Liste der Neuerungen in 1.6 steht darunter.

**Behoben in 1.6.3**
- Kamera mit WebRTC: Der Bildrahmen übernahm das Format des MJPEG-Streams (z. B. 4:3), das WebRTC-Video ist aber 16:9 – schwarze Balken oben und unten. Jetzt bestimmt das laufende Video das Format.
- Spulen aus Spoolman über SpoolLink zeigten ein „RFID“-Abzeichen, obwohl die Spule keinen Tag hat; jetzt steht dort „Spoolman“. Ein echter Tag bleibt „RFID“.
- Zeitraffer erschienen doppelt, wenn die Firmware denselben Ordner unter zwei Moonraker-Wurzeln anbietet.
- „Druck fertig“: Energie und Kosten mit dem Dezimaltrennzeichen der Sprache (0,04 kWh); einmaliges Aufnehmen des einzigen Kopfes zählt nicht mehr als Kopfwechsel (auch in der Historie).
- Vollbild-Kamera auf großen Bildschirmen: Fortschritt, Status und Knöpfe wachsen mit.
- Tablet-Layout: Die Druckköpfe stehen jetzt links unter dem Druckauftrag (immer sichtbar), die Schichtansicht nutzt die volle rechte Spalte, und im Leerlauf gibt es keinen leeren Übersicht-Reiter.

**Behoben in 1.6.2 / 1.6.1**
- Wartung: Text und Balken folgen dem, was zuerst fällig ist (Stunden oder Monate); *Luftfilter wechseln* nur mit Top Cover.
- Nach einem Update auf eine neue Unterversion zeigt Home Assistant einmal eine Benachrichtigung mit den Neuerungen.

**Das große Update.** 1.6 ist die bisher größte Version: Maschinensteuerung, ein deutlich schlaueres Spoolman, WebRTC-Kamera, Slicer-Einstellungen vor dem Druck, ein Blueprint fürs Status-Licht und viele Kleinigkeiten, durch die sich die Karte schneller anfühlt. Alles hier ist neu seit 1.5.2. Danke an alle, die die Betas getestet haben!

**Maschine steuern**
- **Flussrate** (M221) als Regler neben der Geschwindigkeit, auch im Druck.
- **Bed-Mesh-Heatmap** der Messpunkte mit Spanne, tiefstem und höchstem Punkt.
- **G-Code-Konsole** mit den Antworten des Druckers; im Druck nur sichere Feineinstellungen.
- **Köpfe aufnehmen und ablegen** in den Kopfdetails (Dienst `tool_change`), im Druck gesperrt.
- **Top Cover** (Kammermodus, Abluft-/Umluftlüfter, Filter-Laufzeit) und **Kammerheizungen** BIQU Panda Breath / DragonBreath (paxx12-Firmware) – die Entitäten erscheinen nur, wenn die Hardware da ist.
- **Düse je Kopf**: Durchmesser und High Flow in den Kopfdetails; der Druckdialog warnt, wenn die Datei für eine andere Düse geslict wurde.

**Sofortige Rückmeldung**
- Pause, Fortsetzen und Abbrechen zeigen direkt nach dem Tippen „Pausiere …“ / „Setze fort …“ / „Breche ab …“, das Licht schaltet sofort um, Schalter pulsieren bis zur Bestätigung.
- Der Druckzustand kommt aus der Live-Verbindung der Integration – eine Pause erscheint Sekunden früher.

**Kamera**
- **WebRTC in der Karte** (paxx12 Extended Firmware): weniger Verzögerung und viel weniger Daten als MJPEG, MJPEG bleibt als Rückfall (Option `camera_webrtc`).
- Stream von paxx12 2.x wird richtig erkannt, **RTSP** automatisch an Home Assistant übergeben, **zweite Kamera** (USB) mit Umschalter.

**Spoolman**
- **paxx12 SpoolLink** wird automatisch erkannt: kein doppeltes Abbuchen, die Spule je Kopf kommt vom Drucker, die Spulenwahl schickt `SET_SPOOL_ID`.
- Eine gewählte Spule **lädt ihr Filament** in den Kopf (Material, Unterart, Hersteller, Farbe) – **mehrfarbige Spulen** mit allen Farben.
- **Vorher → nachher je Druck** in der Historie (`#5 550 g → 460 g`).
- **Spule wiegen** in den Kopfdetails – Spoolman selbst brauchst du nur noch zum Anlegen neuer Spulen.
- **Kopf entladen und neu einlegen:** Er bietet seine vorherige Spule an („Wieder #5 …?“), ein Tipp übernimmt sie. Option: vorschlagen, automatisch setzen oder aus.

**Dateien und Drucken**
- **Slicer-Einstellungen im Druckdialog:** Schichthöhe, Wände, Infill, Stützen, Brim, Druckplatte, Geschwindigkeiten und Temperaturen je Filament (Dienst `file_settings`).

**Benachrichtigungen und Wartung**
- **Wartung in Kalendermonaten** (Snapmakers U1-Wartungsanleitung) neben Druckstunden, mit Push *Wartung fällig*.
- Fortschritts-Benachrichtigung: Kamerabild oder Modellvorschau; sie verschwindet jetzt zuverlässig bei Druckende, auch nach einem Neustart während des Drucks.

**Aussehen und Automationen**
- **Blueprint Status-Licht** wird mit installiert: färbt WLED oder jede Farblampe nach dem Druckzustand.
- **Eigene Akzentfarbe** für Karte und Mini-Karte.
- Die Karte gibt es zusätzlich als `custom:snapmaker-u1-card-ironoxx` (eine andere Integration bringt eine Karte mit gleichem Namen mit; der Selbsttest weist darauf hin).

**Gut zu wissen beim Update**
- Home Assistant neu starten und das Dashboard neu laden.
- Die Kartenbereiche `mesh` und `console` sind neu; wer Bereiche per `show:` aufzählt, ergänzt sie.
- Mit SpoolLink bucht die Integration den Verbrauch nicht mehr selbst ab – das macht Moonraker.

⭐ Gefällt dir die Karte? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Spendier mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 1.6.2

Bug fix release on top of the big 1.6 update – the full list of what's new in 1.6 is below.

**Fixed in 1.6.2**
- Maintenance: for items counted in hours and months (linear shafts, belts) the text showed the remaining hours while the bar followed the months. Text and bar now both follow whichever comes first ("14 days left").
- Maintenance: *Replace the air filter* only appears once a top cover was detected – the U1 has no air filter without it.
- 1.6.1: after an update to a new minor version, Home Assistant shows a notification with the highlights once.

**The big one.** 1.6 is the largest update so far: machine control, a much smarter Spoolman, WebRTC camera, slicer settings before printing, a status-light blueprint and lots of small things that make the card feel faster. Everything below is new since 1.5.2. Thanks to everyone who tested the betas!

**Control the machine**
- **Flow** (M221) slider next to the speed, also during a print.
- **Bed mesh heatmap** of the probed points with spread, lowest and highest point.
- **G-code console** with the printer's answers; during a print only safe tuning commands are accepted.
- **Pick and park heads** from the head details (service `tool_change`), locked during a print.
- **Top cover** support (chamber mode, exhaust/circulation fan, filter runtime) and **chamber heaters** BIQU Panda Breath / DragonBreath (paxx12 firmware) – their entities only appear when the hardware is there.
- **Nozzle per head**: diameter and high flow in the head details; the print dialog warns when a file was sliced for another nozzle.

**Instant feedback**
- Pause, resume and cancel show "Pausing …" / "Resuming …" / "Cancelling …" right after the tap, the light toggles immediately, switches pulse until confirmed.
- The print state comes from the integration's live connection – a pause shows up seconds earlier.

**Camera**
- **WebRTC in the card** (paxx12 Extended Firmware): less delay and far less data than MJPEG, MJPEG stays as fallback (option `camera_webrtc`).
- paxx12 2.x stream detected correctly, **RTSP** offered to Home Assistant automatically, **second camera** (USB) with a switch button.

**Spoolman**
- **paxx12 SpoolLink** detected automatically: no double booking, spool per head comes from the printer, choosing a spool sends `SET_SPOOL_ID`.
- Choosing a spool **loads its filament** into the head (material, sub type, vendor, colour) – **multi-colour spools** with all their colours.
- **Before → after per print** in the history (`#5 550 g → 460 g`).
- **Weigh a spool** in the head details – Spoolman is only needed to add new spools.
- **Unload and reload a head:** it offers its previous spool ("Use #5 … again?"), one tap restores it. Option: offer, set automatically or off.

**Files and printing**
- **Slicer settings in the print dialog:** layer height, walls, infill, supports, brim, plate, speeds and temperatures per filament (service `file_settings`).

**Notifications and maintenance**
- **Maintenance in calendar months** (Snapmaker's U1 maintenance guide) next to print hours, with a *Maintenance due* push.
- Progress notification: camera image or model preview; it now disappears reliably when the print is finished, also after a restart during the print.

**Look and automations**
- **Status light blueprint** installed with the integration: colours WLED or any colour light by the print state.
- **Own accent colour** for the card and the mini card.
- The card is also available as `custom:snapmaker-u1-card-ironoxx` (another integration ships a card with the same name; the self test tells you).

**Good to know when updating**
- Restart Home Assistant and reload the dashboard.
- Card sections `mesh` and `console` are new; if you list sections with `show:`, add them.
- With SpoolLink the integration no longer books usage itself – Moonraker does.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

Bugfix-Version auf dem großen 1.6-Update – die komplette Liste der Neuerungen in 1.6 steht darunter.

**Behoben in 1.6.2**
- Wartung: Bei Punkten, die nach Stunden und Monaten zählen (Linearführungen, Riemen), zeigte der Text die restlichen Stunden, der Balken aber die Monate. Text und Balken folgen jetzt beide dem, was zuerst fällig ist („noch 14 Tage“).
- Wartung: *Luftfilter wechseln* erscheint nur noch, wenn eine Top Cover erkannt wurde – ohne sie hat der U1 keinen Luftfilter.
- 1.6.1: Nach einem Update auf eine neue Unterversion zeigt Home Assistant einmal eine Benachrichtigung mit den Neuerungen.


**Das große Update.** 1.6 ist die bisher größte Version: Maschinensteuerung, ein deutlich schlaueres Spoolman, WebRTC-Kamera, Slicer-Einstellungen vor dem Druck, ein Blueprint fürs Status-Licht und viele Kleinigkeiten, durch die sich die Karte schneller anfühlt. Alles hier ist neu seit 1.5.2. Danke an alle, die die Betas getestet haben!

**Maschine steuern**
- **Flussrate** (M221) als Regler neben der Geschwindigkeit, auch im Druck.
- **Bed-Mesh-Heatmap** der Messpunkte mit Spanne, tiefstem und höchstem Punkt.
- **G-Code-Konsole** mit den Antworten des Druckers; im Druck nur sichere Feineinstellungen.
- **Köpfe aufnehmen und ablegen** in den Kopfdetails (Dienst `tool_change`), im Druck gesperrt.
- **Top Cover** (Kammermodus, Abluft-/Umluftlüfter, Filter-Laufzeit) und **Kammerheizungen** BIQU Panda Breath / DragonBreath (paxx12-Firmware) – die Entitäten erscheinen nur, wenn die Hardware da ist.
- **Düse je Kopf**: Durchmesser und High Flow in den Kopfdetails; der Druckdialog warnt, wenn die Datei für eine andere Düse geslict wurde.

**Sofortige Rückmeldung**
- Pause, Fortsetzen und Abbrechen zeigen direkt nach dem Tippen „Pausiere …“ / „Setze fort …“ / „Breche ab …“, das Licht schaltet sofort um, Schalter pulsieren bis zur Bestätigung.
- Der Druckzustand kommt aus der Live-Verbindung der Integration – eine Pause erscheint Sekunden früher.

**Kamera**
- **WebRTC in der Karte** (paxx12 Extended Firmware): weniger Verzögerung und viel weniger Daten als MJPEG, MJPEG bleibt als Rückfall (Option `camera_webrtc`).
- Stream von paxx12 2.x wird richtig erkannt, **RTSP** automatisch an Home Assistant übergeben, **zweite Kamera** (USB) mit Umschalter.

**Spoolman**
- **paxx12 SpoolLink** wird automatisch erkannt: kein doppeltes Abbuchen, die Spule je Kopf kommt vom Drucker, die Spulenwahl schickt `SET_SPOOL_ID`.
- Eine gewählte Spule **lädt ihr Filament** in den Kopf (Material, Unterart, Hersteller, Farbe) – **mehrfarbige Spulen** mit allen Farben.
- **Vorher → nachher je Druck** in der Historie (`#5 550 g → 460 g`).
- **Spule wiegen** in den Kopfdetails – Spoolman selbst brauchst du nur noch zum Anlegen neuer Spulen.
- **Kopf entladen und neu einlegen:** Er bietet seine vorherige Spule an („Wieder #5 …?“), ein Tipp übernimmt sie. Option: vorschlagen, automatisch setzen oder aus.

**Dateien und Drucken**
- **Slicer-Einstellungen im Druckdialog:** Schichthöhe, Wände, Infill, Stützen, Brim, Druckplatte, Geschwindigkeiten und Temperaturen je Filament (Dienst `file_settings`).

**Benachrichtigungen und Wartung**
- **Wartung in Kalendermonaten** (Snapmakers U1-Wartungsanleitung) neben Druckstunden, mit Push *Wartung fällig*.
- Fortschritts-Benachrichtigung: Kamerabild oder Modellvorschau; sie verschwindet jetzt zuverlässig bei Druckende, auch nach einem Neustart während des Drucks.

**Aussehen und Automationen**
- **Blueprint Status-Licht** wird mit installiert: färbt WLED oder jede Farblampe nach dem Druckzustand.
- **Eigene Akzentfarbe** für Karte und Mini-Karte.
- Die Karte gibt es zusätzlich als `custom:snapmaker-u1-card-ironoxx` (eine andere Integration bringt eine Karte mit gleichem Namen mit; der Selbsttest weist darauf hin).

**Gut zu wissen beim Update**
- Home Assistant neu starten und das Dashboard neu laden.
- Die Kartenbereiche `mesh` und `console` sind neu; wer Bereiche per `show:` aufzählt, ergänzt sie.
- Mit SpoolLink bucht die Integration den Verbrauch nicht mehr selbst ab – das macht Moonraker.

⭐ Gefällt dir die Karte? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Spendier mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 1.6.1

**New**
- After an update to a new minor version, Home Assistant shows a notification with the highlights once (not on a fresh install). Many setups only showed a link to the release notes. Coming from 1.5.x: everything new in 1.6 is listed under 1.6.0 below.

---
**Deutsch**
- Neu: Nach einem Update auf eine neue Unterversion zeigt Home Assistant einmal eine Benachrichtigung mit den Neuerungen (nicht bei einer Neuinstallation). Bei vielen war im Update-Dialog nur ein Link zu den Versionshinweisen zu sehen. Von 1.5.x kommend: alles Neue in 1.6 steht unten bei 1.6.0.

## 1.6.0

**The big one.** 1.6.0 is the largest update so far: machine control, a much smarter Spoolman, WebRTC camera, slicer settings before printing, a status-light blueprint and lots of small things that make the card feel faster. Everything below is new since 1.5.2. Thanks to everyone who tested the betas!

**Control the machine**
- **Flow** (M221) slider next to the speed, also during a print.
- **Bed mesh heatmap** of the probed points with spread, lowest and highest point.
- **G-code console** with the printer's answers; during a print only safe tuning commands are accepted.
- **Pick and park heads** from the head details (service `tool_change`), locked during a print.
- **Top cover** support (chamber mode, exhaust/circulation fan, filter runtime) and **chamber heaters** BIQU Panda Breath / DragonBreath (paxx12 firmware) – their entities only appear when the hardware is there.
- **Nozzle per head**: diameter and high flow in the head details; the print dialog warns when a file was sliced for another nozzle.

**Instant feedback**
- Pause, resume and cancel show "Pausing …" / "Resuming …" / "Cancelling …" right after the tap, the light toggles immediately, switches pulse until confirmed.
- The print state comes from the integration's live connection – a pause shows up seconds earlier.

**Camera**
- **WebRTC in the card** (paxx12 Extended Firmware): less delay and far less data than MJPEG, MJPEG stays as fallback (option `camera_webrtc`).
- paxx12 2.x stream detected correctly, **RTSP** offered to Home Assistant automatically, **second camera** (USB) with a switch button.

**Spoolman**
- **paxx12 SpoolLink** detected automatically: no double booking, spool per head comes from the printer, choosing a spool sends `SET_SPOOL_ID`.
- Choosing a spool **loads its filament** into the head (material, sub type, vendor, colour) – **multi-colour spools** with all their colours.
- **Before → after per print** in the history (`#5 550 g → 460 g`).
- **Weigh a spool** in the head details – Spoolman is only needed to add new spools.
- **Unload and reload a head:** it offers its previous spool ("Use #5 … again?"), one tap restores it. Option: offer, set automatically or off.

**Files and printing**
- **Slicer settings in the print dialog:** layer height, walls, infill, supports, brim, plate, speeds and temperatures per filament (service `file_settings`).

**Notifications and maintenance**
- **Maintenance in calendar months** (Snapmaker's U1 maintenance guide) next to print hours, with a *Maintenance due* push.
- Progress notification: camera image or model preview; it now disappears reliably when the print is finished, also after a restart during the print.

**Look and automations**
- **Status light blueprint** installed with the integration: colours WLED or any colour light by the print state.
- **Own accent colour** for the card and the mini card.
- The card is also available as `custom:snapmaker-u1-card-ironoxx` (another integration ships a card with the same name; the self test tells you).

**Good to know when updating**
- Restart Home Assistant and reload the dashboard.
- Card sections `mesh` and `console` are new; if you list sections with `show:`, add them.
- With SpoolLink the integration no longer books usage itself – Moonraker does.

⭐ Like it? Star the project on [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/ironoxx)

---
**Deutsch**

**Das große Update.** 1.6.0 ist die bisher größte Version: Maschinensteuerung, ein deutlich schlaueres Spoolman, WebRTC-Kamera, Slicer-Einstellungen vor dem Druck, ein Blueprint fürs Status-Licht und viele Kleinigkeiten, durch die sich die Karte schneller anfühlt. Alles hier ist neu seit 1.5.2. Danke an alle, die die Betas getestet haben!

**Maschine steuern**
- **Flussrate** (M221) als Regler neben der Geschwindigkeit, auch im Druck.
- **Bed-Mesh-Heatmap** der Messpunkte mit Spanne, tiefstem und höchstem Punkt.
- **G-Code-Konsole** mit den Antworten des Druckers; im Druck nur sichere Feineinstellungen.
- **Köpfe aufnehmen und ablegen** in den Kopfdetails (Dienst `tool_change`), im Druck gesperrt.
- **Top Cover** (Kammermodus, Abluft-/Umluftlüfter, Filter-Laufzeit) und **Kammerheizungen** BIQU Panda Breath / DragonBreath (paxx12-Firmware) – die Entitäten erscheinen nur, wenn die Hardware da ist.
- **Düse je Kopf**: Durchmesser und High Flow in den Kopfdetails; der Druckdialog warnt, wenn die Datei für eine andere Düse geslict wurde.

**Sofortige Rückmeldung**
- Pause, Fortsetzen und Abbrechen zeigen direkt nach dem Tippen „Pausiere …“ / „Setze fort …“ / „Breche ab …“, das Licht schaltet sofort um, Schalter pulsieren bis zur Bestätigung.
- Der Druckzustand kommt aus der Live-Verbindung der Integration – eine Pause erscheint Sekunden früher.

**Kamera**
- **WebRTC in der Karte** (paxx12 Extended Firmware): weniger Verzögerung und viel weniger Daten als MJPEG, MJPEG bleibt als Rückfall (Option `camera_webrtc`).
- Stream von paxx12 2.x wird richtig erkannt, **RTSP** automatisch an Home Assistant übergeben, **zweite Kamera** (USB) mit Umschalter.

**Spoolman**
- **paxx12 SpoolLink** wird automatisch erkannt: kein doppeltes Abbuchen, die Spule je Kopf kommt vom Drucker, die Spulenwahl schickt `SET_SPOOL_ID`.
- Eine gewählte Spule **lädt ihr Filament** in den Kopf (Material, Unterart, Hersteller, Farbe) – **mehrfarbige Spulen** mit allen Farben.
- **Vorher → nachher je Druck** in der Historie (`#5 550 g → 460 g`).
- **Spule wiegen** in den Kopfdetails – Spoolman selbst brauchst du nur noch zum Anlegen neuer Spulen.
- **Kopf entladen und neu einlegen:** Er bietet seine vorherige Spule an („Wieder #5 …?“), ein Tipp übernimmt sie. Option: vorschlagen, automatisch setzen oder aus.

**Dateien und Drucken**
- **Slicer-Einstellungen im Druckdialog:** Schichthöhe, Wände, Infill, Stützen, Brim, Druckplatte, Geschwindigkeiten und Temperaturen je Filament (Dienst `file_settings`).

**Benachrichtigungen und Wartung**
- **Wartung in Kalendermonaten** (Snapmakers U1-Wartungsanleitung) neben Druckstunden, mit Push *Wartung fällig*.
- Fortschritts-Benachrichtigung: Kamerabild oder Modellvorschau; sie verschwindet jetzt zuverlässig bei Druckende, auch nach einem Neustart während des Drucks.

**Aussehen und Automationen**
- **Blueprint Status-Licht** wird mit installiert: färbt WLED oder jede Farblampe nach dem Druckzustand.
- **Eigene Akzentfarbe** für Karte und Mini-Karte.
- Die Karte gibt es zusätzlich als `custom:snapmaker-u1-card-ironoxx` (eine andere Integration bringt eine Karte mit gleichem Namen mit; der Selbsttest weist darauf hin).

**Gut zu wissen beim Update**
- Home Assistant neu starten und das Dashboard neu laden.
- Die Kartenbereiche `mesh` und `console` sind neu; wer Bereiche per `show:` aufzählt, ergänzt sie.
- Mit SpoolLink bucht die Integration den Verbrauch nicht mehr selbst ab – das macht Moonraker.

⭐ Gefällt dir die Karte? Gib dem Projekt einen Stern auf [GitHub](https://github.com/Ironoxx/ha-snapmaker-u1-card) · ☕ [Spendier mir einen Kaffee auf Ko-fi](https://ko-fi.com/ironoxx)

## 1.5.2

**New**
- Notifications: new option *Open when tapped* (`notify_click_url`) – tapping a notification of the integration (also the progress notification) opens this dashboard, e.g. `/dashboard-printer/0`.
- Progress notification: shows the camera image when expanded (option *Progress notification: camera image*, on by default; refreshed with each progress update, no extra pushes).

**Fixed**
- The "print finished" notification attached a live camera image taken when the print already counted as finished – the bed was lowered by then. It now shows the result photo (taken once the head has left the part) and waits up to 20 s for it.

---
**Deutsch**
- Neu: Option *Beim Antippen öffnen* (`notify_click_url`) – ein Tipp auf eine Benachrichtigung der Integration (auch die Fortschritts-Benachrichtigung) öffnet dieses Dashboard, z. B. `/dashboard-drucker/0`.
- Neu: Die Fortschritts-Benachrichtigung zeigt aufgeklappt das Kamerabild (Option *Fortschritts-Benachrichtigung: Kamerabild*, standardmäßig an; aktualisiert mit jedem Fortschritts-Update, keine zusätzlichen Pushes).
- Behoben: Die „Druck fertig“-Meldung hängte ein Live-Bild an, das erst entstand, als der Druck schon als fertig galt – da war das Bett bereits abgesenkt. Jetzt kommt das Ergebnisfoto (aufgenommen, sobald der Kopf vom Teil weg ist); die Meldung wartet bis zu 20 s darauf.

## 1.5.1

**Fixed**
- Camera: a live stream could be detected as "still images" when its first frame took longer than 3 s (camera starting up, busy WiFi), and it then stayed on still images for a day. The detection now waits up to 8 s, tries twice, and in still mode checks the stream again every 5 minutes. If the stream check fails, the self test and the camera attribute `stream_error` say why.

---
**Deutsch**
- Behoben: Kamera – ein Livestream konnte als „Standbilder“ erkannt werden, wenn sein erstes Bild länger als 3 s brauchte (Kamera startet, WLAN ausgelastet), und blieb dann einen Tag bei Standbildern. Die Erkennung wartet jetzt bis zu 8 s, versucht es zweimal und prüft den Stream im Standbild-Modus alle 5 Minuten erneut. Scheitert die Prüfung, nennen Selbsttest und das Kamera-Attribut `stream_error` den Grund.

## 1.5.0

Same as the beta 1.5.0b1, now for everyone. Coming from an older version: also see 1.4.0–1.4.4 below (remaining time, progress notification, exclude objects, top view, and the fix for the remaining time shown 60× too high).

**New**
- Own camera entity that works with stock and modified firmware alike. The integration finds out by itself how to get an image: live MJPEG stream (e.g. paxx12 Extended firmware), snapshot images, or the stock camera, which it wakes with `camera.start_monitor` as needed. Shown as attribute `mode` (`live` / `still` / `wake` / `none`), in the self test and the diagnostics. A failing stream falls back to still images and is retried after 5 minutes.
- The card uses this camera automatically (`camera_mode: auto`, new default); notification images and the result photo use it when no camera is set in the options. Without any camera the card shows a short hint instead of a black area.

**Fixed**
- `monitor.jpg` of the stock firmware can never show up as a timelapse preview.

---
**Deutsch**
- Neu: Eigene Kamera-Entität, die mit Stock- und angepasster Firmware funktioniert. Die Integration erkennt selbst, wie sie an ein Bild kommt: MJPEG-Livestream (z. B. paxx12 Extended Firmware), Snapshot-Bilder oder die Stock-Kamera, die sie bei Bedarf per `camera.start_monitor` weckt. Sichtbar als Attribut `mode` (`live` / `still` / `wake` / `none`), im Selbsttest und in der Diagnose. Fällt der Stream aus, gibt es Standbilder, nach 5 Minuten neuer Versuch.
- Neu: Die Karte nutzt diese Kamera automatisch (`camera_mode: auto`, neuer Standard); Benachrichtigungsbild und Ergebnisfoto nutzen sie, wenn in den Optionen keine Kamera gewählt ist. Ganz ohne Kamera zeigt die Karte einen kurzen Hinweis statt einer schwarzen Fläche.
- Behoben: `monitor.jpg` der Stock-Firmware kann nicht mehr als Zeitraffer-Vorschau auftauchen.

## 1.5.0b1

Beta – only offered with "show beta versions" in HACS.

**New**
- Own camera entity that works with stock and modified firmware alike. The integration finds out by itself how to get an image: live MJPEG stream (e.g. paxx12 Extended firmware), snapshot images, or the stock camera, which it wakes with `camera.start_monitor` as needed. Shown as attribute `mode` (`live` / `still` / `wake` / `none`), in the self test and the diagnostics. A failing stream falls back to still images and is retried after 5 minutes.
- The card uses this camera automatically (`camera_mode: auto`, new default); notification images and the result photo use it when no camera is set in the options. Without any camera the card shows a short hint instead of a black area.

**Fixed**
- `monitor.jpg` of the stock firmware can never show up as a timelapse preview.

---
**Deutsch**
- Neu: Eigene Kamera-Entität, die mit Stock- und angepasster Firmware funktioniert. Die Integration erkennt selbst, wie sie an ein Bild kommt: MJPEG-Livestream (z. B. paxx12 Extended Firmware), Snapshot-Bilder oder die Stock-Kamera, die sie bei Bedarf per `camera.start_monitor` weckt. Sichtbar als Attribut `mode` (`live` / `still` / `wake` / `none`), im Selbsttest und in der Diagnose. Fällt der Stream aus, gibt es Standbilder, nach 5 Minuten neuer Versuch.
- Neu: Die Karte nutzt diese Kamera automatisch (`camera_mode: auto`, neuer Standard); Benachrichtigungsbild und Ergebnisfoto nutzen sie, wenn in den Optionen keine Kamera gewählt ist. Ganz ohne Kamera zeigt die Karte einen kurzen Hinweis statt einer schwarzen Fläche.
- Behoben: `monitor.jpg` der Stock-Firmware kann nicht mehr als Zeitraffer-Vorschau auftauchen.

## 1.4.4

**Fixed**
- Remaining time in the card was 60 times too high when the integration's own *Time remaining* sensor was used (e.g. "80 h" instead of 80 min). The card now reads the unit of every duration sensor (h, min, s), so a display unit changed by the user is handled too. The finish time and the calculation itself were not affected.

---
**Deutsch**
- Behoben: Die Restzeit in der Karte war mit dem eigenen Sensor *Restzeit* 60-mal zu hoch (z. B. „80 h“ statt 80 min). Die Karte liest jetzt die Einheit jedes Zeit-Sensors (h, min, s), auch wenn die Anzeigeeinheit geändert wurde. „Fertig um“ und die Berechnung selbst waren nicht betroffen.

## 1.4.3

**New**
- Top view: the nozzle moves smoothly along the paths of the current layer, with a gantry bar across the plate. The printer reports its position every few seconds; the card plays the way in between. Turned off with "reduce motion" in the system settings.
- Own background image for the top view: `bed_image` (e.g. `/local/u1_top.png`) with `bed_image_area` (printer coordinates the image covers in mm, default the plate `0, 0, 270, 270`), `bed_image_opacity` and `bed_grid`. Good for a photo of your own printer taken from above. Also in the card editor under "Top view".

---
**Deutsch**
- Neu: In der Draufsicht fährt die Düse flüssig die Bahnen der aktuellen Schicht ab, mit Querbrücke über der Platte. Der Drucker meldet seine Position alle paar Sekunden, die Karte spielt den Weg dazwischen ab. Aus bei „Bewegung reduzieren“ in den Systemeinstellungen.
- Neu: Eigenes Hintergrundbild für die Draufsicht: `bed_image` (z. B. `/local/u1_oben.png`) mit `bed_image_area` (welche Druckerkoordinaten das Bild abdeckt, Standard die Platte `0, 0, 270, 270`), `bed_image_opacity` und `bed_grid`. Passt z. B. für ein Foto des eigenen Druckers von oben. Auch im Karteneditor unter „Draufsicht“.

## 1.4.2

**New**
- Layer view as a top view of the whole printer (option `layer_view: bed`, or the grid button in the layer view; the choice is remembered per browser): the 270 × 270 mm plate to scale with a 10/50 mm grid, the four heads parked behind it in their filament colours (the active one outlined, shown as "away" while printing) and a nozzle marker where the printer is right now. The zoomed part view stays the default.

---
**Deutsch**
- Neu: Schichtansicht als Draufsicht auf den ganzen Drucker (Option `layer_view: bed` oder Raster-Knopf in der Schichtansicht; die Wahl merkt sich der Browser): Druckplatte 270 × 270 mm im Maßstab mit 10/50-mm-Raster, dahinter die vier geparkten Köpfe in Filamentfarbe (aktiver umrandet, beim Druck als „unterwegs“) und ein Düsen-Marker an der aktuellen Druckstelle. Standard bleibt die vergrößerte Teilansicht.

## 1.4.1

**New**
- Exclude objects during a print: the layer view shows the outline of every object (from `EXCLUDE_OBJECT_DEFINE`). Tap an outline or the object chip below, confirm, and the printer skips that object from now on (Klipper `EXCLUDE_OBJECT`); the rest keeps printing. The object being printed is highlighted, excluded ones are struck through and faded. The last remaining object cannot be excluded. Also available as service `snapmaker_u1_card.exclude_object`.

---
**Deutsch**
- Neu: Objekte während des Drucks ausschließen. Die Schichtansicht zeigt die Umrisse aller Objekte; Umriss oder Objekt-Chip antippen, bestätigen – der Drucker lässt das Objekt ab sofort aus (Klipper `EXCLUDE_OBJECT`), der Rest läuft weiter. Das gerade gedruckte Objekt ist hervorgehoben, ausgeschlossene sind durchgestrichen und blass. Das letzte verbleibende Objekt lässt sich nicht ausschließen. Auch als Dienst `snapmaker_u1_card.exclude_object`.

## 1.4.0

**New**
- Progress notification for Android: ongoing notification with progress bar and a countdown to the expected end. Switch in the card (System tab) and as an entity, off by default. Uses very few pushes: the countdown runs on the phone, updates only every 10 % or when the end time moves noticeably (about 12–15 per print), with a daily budget per phone (option, default 150). End/error/pause notifications are not affected.
- Download the G-code from the print dialog (through Home Assistant, also works remotely).

**Improved**
- Much more accurate remaining time: uses the slicer's own remaining time from the file (Orca `M73`), corrected by the measured speed from the first layer on. The start sequence (leveling, calibration) no longer distorts it, and the integration learns start duration and speed from your previous prints.
- Result photo: taken once the head has moved away from the part (head position from the printer), with the chamber light on, instead of a fixed 2 s after the last line.

---
**Deutsch**
- Neu: Fortschritts-Benachrichtigung für Android mit Balken und Countdown bis zum Ende. Schalter in der Karte (System-Reiter) und als Entität, standardmäßig aus. Sehr sparsam: Der Countdown läuft auf dem Handy, Updates nur alle 10 % oder wenn sich das Ende deutlich verschiebt (etwa 12–15 je Druck), mit Tagesbudget je Handy (Option, Standard 150). Fertig-, Fehler- und Pause-Meldungen sind nicht betroffen.
- Neu: G-Code im Druckdialog herunterladen (über Home Assistant, auch unterwegs).
- Verbessert: Deutlich genauere Restzeit – nutzt die Slicer-Restzeit aus der Datei (Orca `M73`), korrigiert mit der gemessenen Geschwindigkeit ab der ersten Schicht. Die Startsequenz (Leveling, Kalibrierung) verfälscht sie nicht mehr, Startdauer und Tempo lernt die Integration aus deinen bisherigen Drucken.
- Verbessert: Ergebnisfoto entsteht, sobald der Kopf vom Teil weggefahren ist (Kopfposition vom Drucker), mit eingeschaltetem Licht – statt fest 2 s nach der letzten Zeile.

## 1.3.2

**Fixed**
- Diagnostics download: the Spoolman address is now redacted (it was visible in the Spoolman block). Please don't post older diagnostics files publicly without checking.

**Improved**
- Diagnostics include the installed and the latest firmware version.

---
**Deutsch**
- Behoben: Diagnose-Download schwärzt jetzt die Spoolman-Adresse (stand vorher im Spoolman-Abschnitt im Klartext).
- Verbessert: Diagnose enthält die installierte und die neueste Firmware-Version.

## 1.3.1

**New**
- Faster camera: the card loads the stream directly from the printer (`camera_direct: auto`, default) instead of through Home Assistant – less delay, no load on HA. Works when HA is opened via `http://` in your home network; on `https://` or away from home the card automatically uses the HA proxy as before. Own stream address: `camera_direct_url`. Turn off with `camera_direct: off`.

**Improved**
- If the HA camera stream delivers nothing, the card switches to still images after 6 s instead of 10 s.

---
**Deutsch**
- Neu: Schnellere Kamera – Stream direkt vom Drucker statt über HA (`camera_direct: auto`, Standard). Greift, wenn HA im Heimnetz per `http://` geöffnet ist; bei `https://` oder unterwegs nimmt die Karte automatisch den Weg über HA. Eigene Adresse: `camera_direct_url`, abschalten mit `camera_direct: off`.
- Verbessert: Liefert der HA-Stream nichts, wechselt die Karte nach 6 s statt 10 s auf Einzelbilder.

## 1.3.0

**New**
- Emergency stop option `emergency_stop`: `show` (with confirmation), `hold` (hold the button for 1 s) or `hide`. The HA button entity always stays.
- Own confirmation dialog for emergency stop and cancel print (instead of the browser popup).
- Tablet / wall monitor layout (`layout: tablet`): camera and current job on the left, tabs on the right.
- Camera wake-up (`camera_wake`, on by default): if the image freezes on stock firmware, the card asks the printer to restart the camera (new service `snapmaker_u1_card.camera_wake`).
- Notice when the browser still runs an old card after an update, with a reload button.

---
**Deutsch**
- Neu: Not-Halt anzeigen / gesichert (1 s halten) / ausblenden · eigener Bestätigungsdialog · Tablet-/Monitor-Layout · Kamera wecken bei stehendem Bild (Stock-Firmware) · Hinweis bei veralteter Karte im Browser-Cache.

## 1.2.3

- Camera: printer state as a small badge in the corner instead of a dimmed overlay while idle.
- Toolheads: visible "Filament" button to edit the loaded filament.

## 1.2.2

- Electricity price from a price entity, a fixed price or the Energy dashboard.
- Self test: Spoolman check fixed.

## 1.2.1

- Timelapse archive limits (number and age), five config backups.

## 1.2.0

- Printer settings (auto replenish, tangle detection, LED off at the end) as switches and in the card.
- RFID spool data and filament editing per toolhead.
- Option to keep the camera awake on stock firmware.
