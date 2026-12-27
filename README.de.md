<img src="custom_components/snapmaker_u1_card/brand/icon.png" width="96" align="right" alt="" />

# Snapmaker U1 Card für Home Assistant

[English](README.md) | **Deutsch**

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Release](https://img.shields.io/github/v/release/Ironoxx/ha-snapmaker-u1-card)](https://github.com/Ironoxx/ha-snapmaker-u1-card/releases/latest) [![Ko-fi](https://img.shields.io/badge/Ko--fi-Kaffee%20spendieren-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/ironoxx)

Eine Integration für den Snapmaker U1 in Home Assistant, mit eigener Dashboard-Karte. Sie spricht direkt mit dem Drucker und deckt alles ab: Live-Werte und Steuerung, Kamera, Filament und Spoolman, Benachrichtigungen, Strom und Kosten. Keine Moonraker-Integration, keine weiteren Karten, keine Add-ons.

![Übersicht beim Drucken: Kamera, laufender Auftrag, Schichtansicht und die Druckköpfe mit ihren Spulen](docs/screenshots/uebersicht.png)

## Was sie kann

**Drucken**
- Druckstart mit Filamentzuordnung wie in Snapmaker Orca, mit Kostenschätzung, Slicer-Einstellungen der Datei und Warnung, wenn eine Spule nicht reicht
- Warteschlange mit Startzeit oder „direkt danach“ und Rückfrage „Druckbett frei?“ mit Kamerabild, Pause bei Schicht, Nachdruck aus dem Verlauf, Objekte im Druck auslassen
- Schichtansicht in den Farben der geladenen Spulen mit Reglern für Schicht und Fortschritt, G-Code-Vorschau jeder Datei vor dem Druck, Restzeit am echten Druck kalibriert, die nächste geplante Pause im Kamerabild

**Drucker**
- Alle Werte live vom Drucker: Temperaturen, Lüfter, Licht, Achsen, MCU- und CPU-Last
- Volle Steuerung: Pause, Abbrechen, Not-Halt, Referenzfahrt, Temperaturen, Lüfter, Geschwindigkeit, Flussrate, Leisemodus für Drucke über Nacht
- Temperaturverlauf für Köpfe, Bett, Innenraum, Schrittmotortreiber und CPU
- Bed-Mesh-Heatmap, G-Code-Konsole, Köpfe aufnehmen und ablegen, mehrere Köpfe auf einmal laden oder entladen, Top-Cover-Modus und Kammerheizung

**Kamera**
- Zu Hause WebRTC, unterwegs (Nabu Casa) RTSP über Home Assistant, sonst MJPEG oder Standbilder, auch mit der Kamera der Stock-Firmware
- Zoom, Vollbild, zweite Kamera (USB), Zeitraffer-Player mit Sicherung in den Medienordner (eine Liste aus gesicherten und Drucker-Videos)

**Filament und Spoolman**
- Material, Hersteller und Farbe je Kopf aus Firmware und RFID-Tag, für Spulen ohne Tag von Hand änderbar
- [Spoolman](https://github.com/Donkie/Spoolman): eigener Reiter mit dem Bestand – bearbeiten, archivieren, löschen, QR-Etiketten, sortieren und nach Lagerort gruppieren, Spule in einen Kopf legen; eigene Spoolman-Felder; neue Spulen mit Vorschlägen aus dem Spoolman-Katalog; Spule je Kopf, Verbrauch je Spule gebucht (aufgeteilt, wenn die Spule im Druck wechselt), Ersatzspule, wenn eine nicht reicht, Preise aus Spoolman, SpoolLink

**Rund um den Drucker**
- Benachrichtigungen aufs Handy mit Kamerabild und Knöpfen, laufende Fortschrittsanzeige unter Android
- Netzschalter mit sauberem Herunterfahren, Auto-Ein und Auto-Aus, Ausschalten nach Leerlauf, Rauchmelder, die den Strom abschalten, Strom und Kosten je Druck
- Verlauf mit Druckdetails (Foto, Spulen, Kosten, Zeitraffer), Statistik je Material, Wartungsplaner, Firmware-Prüfung, Selbsttest, Sicherung der Druckerkonfiguration, Sprachbefehle über Assist
- Druckereignis-Entität für eigene Automationen; Aufgabenlisten für fällige Wartung und knappe Spulen (optional)

**Dashboard**
- Geführte Einrichtung Schritt für Schritt; Dashboard-Vorlagen (Voll, Minimal, Wartung & Diagnose) per Knopf
- Große Karte, Mini-Karte und frei anordenbare Bereichs-Karten; Uhr und bis zu vier eigene Knöpfe mit Home-Assistant-Aktionen
- Mehrere Drucker: Jede Karte zeigt den Drucker, den du wählst
- Einstellungen direkt in der Karte; die Karte folgt deinem Theme und deiner Sprache (Deutsch, Englisch, Spanisch, Französisch, Italienisch, Niederländisch, Portugiesisch, Türkisch oder vereinfachtes Chinesisch) und lädt am Handy schnell

Das funktioniert lokal, über VPN und über Nabu Casa gleich.

## Screenshots

| Steuerung: Bed Mesh, Flussrate, Temperaturen, Konsole | Verlauf und Statistik |
|---|---|
| ![Steuerung](docs/screenshots/steuerung.png) | ![Verlauf](docs/screenshots/verlauf.png) |
| **Dateien mit Vorschaubildern** | **System, Wartung und Diagnose** |
| ![Dateien](docs/screenshots/dateien.png) | ![System](docs/screenshots/system.png) |
| **Spoolman-Bestand** | **Druckkopf: Spule, Wiegen, Laden/Entladen** |
| ![Spoolman](docs/screenshots/spoolman.png) | ![Druckkopf](docs/screenshots/kopf.png) |
| **Druckdetails aus dem Verlauf** | **Selbsttest** |
| ![Druckdetails](docs/screenshots/druckdetail.png) | ![Selbsttest](docs/screenshots/selbsttest.png) |
| **Objekt im Druck auslassen** | **Zeitraffer-Player** |
| ![Objekt auslassen](docs/screenshots/objekte.png) | ![Zeitraffer](docs/screenshots/zeitraffer.png) |
| **Druckstart: Slicer-Einstellungen, Filamentzuordnung, Optionen** | **G-Code-Vorschau vor dem Druck** |
| ![Druckstart](docs/screenshots/druckstart.png) | ![G-Code-Vorschau](docs/screenshots/gcode-vorschau.png) |
| **Startzeit: Schnellwahl, Tage und Zifferblatt** | **Spulen-Etiketten mit QR-Code** |
| ![Startzeit](docs/screenshots/startzeit.png) | ![Etiketten](docs/screenshots/etiketten.png) |

<details>
<summary>Mini-Karte und Bausteine, Spulen, Warteschlange, Statistik, Einstellungen, Benachrichtigungen, Handy</summary>

<p>
<img src="docs/screenshots/mini.png" width="230" alt="Mini-Karte beim Drucken" />
<img src="docs/screenshots/mini-filament.png" width="216" alt="Mini-Karte mit den geladenen Filamenten" />
<img src="docs/screenshots/baustein.png" width="215" alt="Baustein-Karte: laufender Druck" />
</p>

| Spule in Spoolman | Neue Spule mit Vorschlägen aus dem Katalog |
|---|---|
| ![Spule](docs/screenshots/spule.png) | ![Neue Spule](docs/screenshots/neue-spule.png) |

![Warteschlange mit geplantem Start](docs/screenshots/warteschlange.png)

![Statistik: Drucke, Zeit, Filament, Werkzeugwechsel](docs/screenshots/statistik.png)

![Einstellungen in der Karte](docs/screenshots/einstellungen.png)

![Ergebnisfoto eines fertigen Drucks](docs/screenshots/ergebnisfoto.png)

![Benachrichtigungen unter Android: erste Schicht, Druck fertig mit Ergebnisfoto, laufender Fortschritt](docs/screenshots/benachrichtigungen.png)

![Handy: Schichtansicht des ganzen Betts und auf das Teil vergrößert](docs/screenshots/handy.png)

</details>

## Voraussetzungen

- Home Assistant 2025.3 oder neuer, [HACS](https://hacs.xyz) empfohlen
- Snapmaker U1 im Netzwerk mit fester IP-Adresse
- Firmware: Snapmaker-Stock, Extended Firmware (paxx12) oder Stock mit Bespok3d
- Optional: Companion-App (Benachrichtigungen), Steckdose mit Energiezähler (Netzschalter, Strom, Kosten), [Spoolman](https://github.com/Donkie/Spoolman)

Die Integration spricht mit Moonraker auf dem Drucker (Port 80); die Stock-Firmware braucht keinen API-Schlüssel.

## Installation

**1. Herunterladen**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ironoxx&repository=ha-snapmaker-u1-card&category=integration)

In HACS (ab Home Assistant 2026.11: *Einstellungen → Marketplace*) nach **Snapmaker U1 Card** suchen, herunterladen und Home Assistant neu starten.

<details>
<summary>Andere Wege: benutzerdefiniertes Repository, von Hand</summary>

- **Benutzerdefiniertes Repository** (falls die Suche sie noch nicht findet): HACS → ⋮ → *Benutzerdefinierte Repositories* → `https://github.com/Ironoxx/ha-snapmaker-u1-card`, Typ *Integration*.
- **Ohne HACS:** `custom_components/snapmaker_u1_card` aus dem [neuesten Release](https://github.com/Ironoxx/ha-snapmaker-u1-card/releases/latest) nach `/config/custom_components/` kopieren und neu starten.

</details>

**2. Einrichten**

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=snapmaker_u1_card)

*Einstellungen → Geräte & Dienste → Integration hinzufügen → Snapmaker U1 Card*, IP-Adresse des Druckers eingeben. Dann *Schritt für Schritt* (Strom, Benachrichtigungen, Spoolman) oder alle Einstellungen auf einer Seite; alles ist optional und später änderbar. Mehrere Drucker: je Drucker ein Eintrag.

**3. Karte hinzufügen**

*Karte hinzufügen → Snapmaker U1* (oder *Snapmaker U1 Mini* bzw. die Bereichs-Karten), oder in YAML:

```yaml
type: custom:snapmaker-u1-card
```

Am besten in einer *Panel*-Ansicht oder in *Abschnitte* mit voller Breite. Eine Ressource musst du nicht anlegen, das macht die Integration selbst. Ein fertiges Dashboard: in der Karte *Einstellungen → Dashboard-Vorlagen*.

**4. Selbsttest**

In der Karte unter *System → Selbsttest*: prüft Drucker, Kamera, Strom-Entitäten und Benachrichtigungen.

**Update:** in HACS aktualisieren und Home Assistant neu starten. Einstellungen, Verlauf und Spulenzuordnung bleiben erhalten. Die Integration nicht löschen und neu hinzufügen, das legt einen neuen Eintrag ohne deinen Verlauf an.

**Moonraker-Integration:** seit 2.0 nicht mehr nötig, und am besten verzichtest du darauf. Sie fragt den Drucker zusätzlich zu dieser Integration ab und belastet ihn damit nur für Werte, die die Karte ohnehin schon hat. Ist sie installiert, deaktiviere oder entferne sie; seit 2.5.0b3 liest die Karte sie gar nicht mehr (ein anderer Klipper-Drucker darin taucht so nie in der Karte auf).

## Dokumentation

- [Einstellungen](docs/de/einstellungen.md): Einstellungen der Integration, Einstellungen in der Karte, Kartenoptionen, Mini-Karte
- [Funktionen im Detail](docs/de/funktionen.md): Filamentzuordnung, Kamera, Benachrichtigungen, Restzeit, Spoolman, Strom und Kosten, Wartung und mehr
- [Entitäten und Dienste](docs/de/referenz.md): alle Entitäten, Dienste und Ereignisse für eigene Automationen
- [Fehlersuche](docs/de/fehlersuche.md)
- [Architektur](docs/ARCHITECTURE.md) und [Mitmachen](CONTRIBUTING.md) für Entwickler (Englisch)

## Rückmeldung und Unterstützung

Fehler und Ideen gern als [Issue](https://github.com/Ironoxx/ha-snapmaker-u1-card/issues), am besten mit der Diagnose-Datei (*Geräte & Dienste → Snapmaker U1 Card → ⋮ → Diagnose herunterladen*) und der Firmware-Version.

Die Integration ist kostenlos. Ein Stern auf GitHub hilft, und wer mag, spendiert einen Kaffee:

[![Auf Ko-fi unterstützen](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/ironoxx)

## Lizenz

MIT, siehe [LICENSE](LICENSE). Ohne Gewähr, Nutzung auf eigenes Risiko. Kein offizielles Produkt von Snapmaker und nicht mit Snapmaker verbunden; „Snapmaker“ und „U1“ sind Marken ihrer Inhaber.
