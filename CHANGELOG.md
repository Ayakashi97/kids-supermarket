# Changelog

Alle wesentlichen Änderungen an **Kinder-Supermarkt** werden hier dokumentiert.

Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.0.0/).
Versionierung nach [Semantic Versioning](https://semver.org/).

## [2.1.0] — unveröffentlicht

### ✨ Neu

- **Scanner an der Kasse**: Kabel, Funk-Stecker oder Bluetooth. Ware scannen, dann liegt sie auf dem Kassenband. Braucht kein HTTPS.
- **Geführte Einrichtung** unter „Technik → Scanner“: Anleitung zur gewählten Verbindung mit Koppeln und ein Test, der live zeigt, was ankommt.
- **Aufkleber**: Jedes Produkt hat einen eigenen QR-Code oder Strichcode zum Ausdrucken, in drei Größen und beliebiger Stückzahl.
- **Echte Packungen**: Ihr Strichcode lässt sich an der Kasse einlesen und einem Produkt zuordnen.
- **Einstellbar**: Pause bei gleicher Ware und was bei unbekannten Codes passiert.

- **Terminal per QR-Code öffnen**: Der Code erscheint, sobald eine Bezahlart mit Karte gewählt ist.
- **Erinnerung an die Sicherung**, wenn die letzte älter als 30 Tage ist.

### 🔄 Geändert

- Voreingestellt ist „Ohne Karte“, damit eine neue Kasse ohne zweites Gerät funktioniert. Wer die Bezahlart nie gewählt hat, stellt sie nach der Aktualisierung einmal ein.
- Einstellungen speichern sich selbst. Vor dem Verlust ungespeicherter Eingaben fragt die App nach.
- Meldungen erscheinen immer sichtbar unter der Kopfzeile, die zu HTTPS sind einfacher formuliert.
- Bei „Karte antippen“ zeigt die Kasse eine tippende Hand, und das Terminal zeigt mit einem Pfeil, dass es mehr Karten gibt.
- „Hand-Scanner“ heißt jetzt „NFC am Terminal-Handy“ und steht bei „Scanner“. Die Einstellung bleibt erhalten, die Datenbank ändert sich nicht.

### 🐛 Behoben

- Nach einem Fehler beim Bondruck ließ sich der Druck-Knopf nicht noch einmal drücken.
- Das „Enter“ eines angeschlossenen Scanners legte die zuletzt angetippte Ware noch einmal aufs Band.

## [2.0.0] — unveröffentlicht

### ✨ Neu

- **Neue Kasse**: Regalböden mit Preisschildern, farbige Fächer und ein Kassenband, auf dem immer alles zu sehen ist. Bedienbar ohne Lesen.
- **Fotos ohne Hintergrund**: Der Hintergrund wird beim Hochladen im Browser entfernt, mit Vorschau und Regler. Fotos werden geprüft, gedreht und verkleinert.
- **Neuer Eltern-Bereich** fürs Handy: Fächer und Produkte auf einer Seite, Farben, Sortieren, Fotos entfernen, Preise und Namen am Regal ein- und ausblenden.
- **Ruhigere Meldungen**: runder grüner Haken und Karte mit rotem Kreuz statt ganzer grüner und roter Bildschirme.
- **Sicherere Anmeldung**: Die App erzeugt ihren Schlüssel selbst, der alte Platzhalter war öffentlich. Nach fünf falschen PINs ist eine Minute Pause.
- **Änderungen sofort sichtbar**: Kasse und Terminal übernehmen Änderungen der Eltern ohne Neuladen.
- **Mehr Einstellungen**: Währung, Produkte auf einmal, Töne, wie lange der Bildschirm anbleibt und wie lange der grüne Haken bleibt. Fächer dürfen ein Foto und jede Farbe haben, auch die Markise.
- **Sicherung**: Produkte, Fotos, Karten, Einkäufe und Einstellungen als eine ZIP-Datei herunterladen und wiederherstellen. Vorher wird der jetzige Stand gesichert.
- **Einheitliches Aussehen**: Bon-Seite, Knöpfe, Regler, Pfeile und Kundenkarten passen zum Rest. Fehler zeigen eine verständliche Seite auf Deutsch.
- **Kassenbon**: Jeder Block lässt sich mehrfach einfügen und hat eigene Optionen.
- **[Handbuch](docs/handbuch.md)** mit Bildern. Ein Test stellt sicher, dass jede Einstellung dort erklärt ist.
- **Kundenkarten ohne NFC**: für alle, die am Terminal nur antippen.
- **Fremde Lesegeräte** können über `/api/nfc_tap` wirklich bezahlen und erfahren das Ergebnis.
- **Ohne Internet**: Socket.IO liegt jetzt im Projekt, Schriften und QR-Codes brauchen keine fremden Server mehr.

### 🔄 Geändert

- Die Datenbank wird beim ersten Start automatisch ergänzt. Version 1 kann sie danach weiter benutzen.
- Der Modus „Hardware“ hatte nie eine Funktion und wird zu „Karte ans Handy halten“.
- `DEV_MODE` ist ohne Angabe aus. Der Flask-Debugger hängt jetzt an `FLASK_DEBUG`.
- Die Paketversionen sind festgelegt, damit ein Neubau nichts Ungetestetes holt.
- Übersicht und Einkäufe sind eine Seite. Löschen geht nur noch über Formulare statt über Links.

### 🐛 Behoben

- Fotos mit gleichem Namen überschrieben sich, und beim Löschen verschwand das Foto eines anderen Produkts.
- Als Foto ließen sich beliebige Dateien hochladen, auch HTML.
- Die Kasse hing nach einem Abbruch am Terminal und während der Unterschrift.
- Ein Terminal, das sich während einer Zahlung verband, zeigte „Bereit“.
- `/api/cards` gab die Geheimzahlen ohne Anmeldung heraus.
- Ungültige Preise führten zu einem Serverfehler.
- „Alle Einkäufe löschen“ ließ die Artikel in der Datenbank zurück.
- Produkte ausgeblendeter Fächer blieben sichtbar.
- Der Drucker beachtete die Papierbreite, die große Schrift und mehrere Optionen der Bon-Blöcke nicht. Emojis wurden als Fragezeichen gedruckt.
- Farbe des Ladens und Simulator änderten sich auf offenen Bildschirmen erst nach einem Neuladen.
- Nach dem Hochladen eines Zertifikats blieb HTTPS aus, obwohl „aktiviert“ gemeldet wurde. Die Zertifikatskette wurde nie benutzt.
- Ein anderer `HTTP_PORT` in der `.env` machte den Server unter Docker unerreichbar.

## [1.1.1] — unveröffentlicht

### 🐛 Behoben

- **Terminal hängt nach unbekannter Karte**: Nach dem Countdown blieb der Bildschirm „Hoppla!“ dauerhaft stehen. Das Terminal kehrt jetzt zur Kartenabfrage zurück.
- **Uhrzeit auf Bons und im Admin**: Zeiten wurden in UTC statt in Ortszeit angezeigt. `docker-compose.yml` setzt dafür `TZ` (Standard `Europe/Berlin`).

## [1.1.0] — 2026-12-20

### ✨ Hinzugefügt

#### Bezahlen ohne Karte
- **Neuer NFC-Modus „💸 Direkt“** unter *Admin → Einstellungen → NFC-Lesegerät Modus*: Der Bezahlen-Knopf an der Kasse schließt die Zahlung sofort ab — kein Karten-Scan, keine PIN, keine Unterschrift.
- Zahlungen ohne Karte werden als **Gast** gespeichert (Bon, Druck, Dashboard und Transaktionsliste zeigen „Gast“). Keine Datenbank-Migration nötig.
- Umschalten auf Web NFC, Touchscreen oder Hardware stellt den bisherigen Ablauf wieder her.

### 🐛 Behoben

#### Tests
- **Tests löschen keine echten Daten mehr**: Die Tests stellten die In-Memory-Datenbank erst nach `create_app()` ein, wodurch `drop_all` die Tabellen der echten `supermarkt.db` leerte. Die Tests starten die App jetzt mit einer eigenen Test-Config und brechen ab, falls sie doch mit einer echten Datenbank verbunden sind.
- Neuer Test für die Zahlung ohne Karte.

---

## [1.0.1] — 2026-07-28

### 🐛 Behoben

#### Terminal-Smartphone & NFC-Anlernen
- **Modus-Wechsel im Scan-Modus**: Das Terminal wechselt beim Starten einer Tag- oder Kundenkarten-Erfassung im Admin-Bereich jetzt automatisch in den visuellen **Scan-Modus** (mit dynamischem Titel, Untertitel und animiertem Halo-Ring 💳 / 🏷️).
- **Vollbild-Verschachtelung korrigiert**: Das `<div id="stateRegistration">` lag fälschlicherweise innerhalb von `stateScannerIdle`, wodurch der Bildschirm beim Anlernen schwarz blieb. Das Element wurde entverschachtelt.
- **Kundenkarten-Erfassung im Admin**: `cards.html` hörte bisher nur auf das Event `card_tapped` anstelle von `card_captured`. Das Event wurde hinzugefügt, sodass gescannte UIDs sofort im Kundenkarten-Formular eingefügt werden.
- **Abbrechen-Handler**: Das Schließen der Admin-Modals sendet jetzt ein `cancel_registration`-Event, damit das Terminal direkt zum Leerlauf-Bildschirm zurückkehrt.
- **Hilfetext im Admin**: Hilfetext unter dem NFC-UID-Feld in der Kundenkarten-Registrierung hinzugefügt.

---

## [1.0.0] — 2026-07-28

> 🎉 **Erstes stabiles Release**

### ✨ Hinzugefügt

#### Kassen-Tablet (Landscape PWA)
- Kind-gerechte Produktkacheln mit Emoji oder Foto, Kategorien-Seitenleiste, Pagination ohne Scrollen
- Echtzeit-Warenkorb, Summe, Mengen-Buttons
- Web Audio API Sounds: Scan-Piep, Fanfare, Fehlerbuzz
- Vollbild-Zahlungsoverlay mit Kundenphoto, Unterschrift und 8-s-Countdown
- Landscape-Enforcement mit Warn-Overlay
- NFC-Scanner-Banner (Hand-Scanner Modus)
- Installierbar als PWA (`manifest.json`)

#### Terminal-Smartphone (Portrait PWA)
- Web NFC via `window.NDEFReader` (Android Chrome)
- Touchscreen-Kartenwahl (iOS / Fallback)
- Dauerhafte NFC-Berechtigung via `localStorage`
- 4 Zahlungsmodi: Direkt / Spielgeld-PIN / Exakter PIN / Unterschrift-Canvas
- Hand-Scanner-Modus: NFC-Produkt-Tags im Leerlauf scannen → Artikel direkt in Tablet-Warenkorb
- Konfigurierbarer Standby-Timeout
- Installierbar als PWA (`manifest-terminal.json`)

#### Bon-System
- Visueller Drag & Drop Bon-Builder (Blöcke: Shop-Name, Text, Trennlinie, Metadaten, Kunde, Artikel, Unterschrift, QR-Code)
- Live-Vorschau (thermopapier-genau) im Admin
- PDF-Bon im Browser (`/receipt/<id>`)
- Muster-Bon zum Testen (`/receipt/preview`)
- USB-Thermodrucker via `python-escpos`
- Papierformat 58 mm / 80 mm
- Druckmodus: Immer / Nachfragen / Nie + Rate-Limit

#### Admin-Panel (`/admin`)
- Touchscreen-PIN-Pad (Standard: `1234`)
- Dashboard: KPI-Kacheln, 7-Tage-Umsatzchart, Top-Produkte, Top-Kunden, letzte Transaktionen
- Produkt-CRUD: Bild, Emoji-Picker, Preis, Kategorie, NFC-UID (live scannen)
- Kategorie-CRUD: Emoji-Picker, Sortierung, Aktiv/Inaktiv
- Karten-CRUD: NFC-Registrierung per Tap, Foto, PIN
- Transaktionshistorie mit Einzellöschung und Reset
- Einstellungen: Shop-Name, PIN, NFC-Modus, Hand-Scanner, Timeout, Debug, Bon-Builder, Drucker
- SSL/HTTPS-Verwaltung direkt im Browser (Zertifikat, Key, CA-Kette hochladen)
- Installierbar als PWA (`manifest-admin.json`)

#### Backend & Infrastruktur
- Flask + Flask-SocketIO WebSocket-Kommunikation (Tablet ↔ Terminal)
- SQLite via SQLAlchemy, automatische Schema-Migrationen beim Start
- Docker Compose Single-Container auf Port 80/443
- PWA Service Worker: Cache-First für Static Assets
- Offline-First: kein Internet nötig
- Lokaler QR-Code-Generator (`qrcode`-Library, kein externer Dienst)

#### REST API
- `GET /api/health`, `/api/products`, `/api/cards`, `/api/products/by_nfc/<uid>`
- `GET/POST /api/nfc_tap` — Webhook für externe Automatisierung
- `POST /api/print_receipt/<tx_id>` — Thermodruck per API

#### Dev-Simulator
- 🧪-Drawer auf der Kassenseite (nur bei `DEV_MODE=true`)
- Schnell-Testkarten, Custom NFC-UID, PIN-Simulation, Schnelllinks

---

[1.0.1]: https://github.com/Ayakashi97/kids-supermarket/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Ayakashi97/kids-supermarket/releases/tag/v1.0.0
