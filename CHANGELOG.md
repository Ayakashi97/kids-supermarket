# Changelog

Alle wesentlichen Änderungen an **Kinder-Supermarkt** werden hier dokumentiert.

Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.0.0/).
Versionierung nach [Semantic Versioning](https://semver.org/).

## [2.1.0] — unveröffentlicht

Enthält auch alles aus [2.0.0 und 1.1.1](https://github.com/Ayakashi97/kids-supermarket/blob/main/CHANGELOG.md).

### ⚠️ Nach der Aktualisierung

- Kasse und Terminal einmal neu laden, sonst läuft dort noch die alte Version.
- Bezahlart prüfen: Wer sie nie selbst gewählt hat, steht jetzt auf „Ohne Karte“.
- Bondrucker prüfen: Wer „Nach dem Bezahlen“ nie selbst gewählt hat, druckt jetzt immer.

### ✨ Neu

#### Android-App
- **Kasse oder Terminal als App** für Android 8 oder neuer, mit fertiger APK und [Anleitung](docs/android.md).
- **Findet den Server** im WLAN, in jedem privaten Adressbereich und auch, wenn sich seine Adresse ändert. Von Hand eingeben geht auch.
- **Vollbild und Bildschirm-an ohne HTTPS.**
- **Pinnt sich an.** Ein Menü für Eltern öffnet sich nach drei Sekunden Druck oben links und einer PIN.
- Ist der Server weg, wartet die App und macht von allein weiter. Der Einkauf bleibt liegen.

#### iOS-App
- **Kasse oder Terminal als App** für iPad und iPhone ab iOS 17, als unsignierte IPA mit [Anleitung](docs/ios.md).
- Findet den Server, läuft im Vollbild, wartet ohne Verbindung und hat dasselbe Menü für Eltern wie die Android-App. Zum Sperren erklärt sie den Geführten Zugriff.

#### Scanner an der Kasse
- **Ware scannen**: Sie liegt danach auf dem Kassenband. Geht mit Kabel, Funk-Stecker oder Bluetooth und braucht kein HTTPS. Voreingestellt ist „Aus“.
- **Geführte Einrichtung** unter „Technik → Scanner“: Schritte zur gewählten Verbindung mit Koppeln und ein Test, der live zeigt, was ankommt.
- **Hilfe „Klappt nicht?“**: unter anderem Tastatur-Modus, Zahl beim Koppeln, falsche Zeichen und fehlende Bildschirmtastatur.
- **Echte Packungen**: Ihr Strichcode lässt sich an der Kasse oder direkt am Eltern-Gerät einlesen und einem Produkt zuordnen.
- **Gleiche Ware nochmal**: sofort, nach 1 s (voreingestellt) oder nach 2 s.
- **Unbekannter Code**: Fehlerton (voreingestellt) oder nichts tun. Ausgeblendete Produkte gelten als unbekannt.
- Während des Bezahlens zählt kein Scan. Beim grünen Haken schließt der nächste Scan ihn und beginnt den neuen Einkauf.

#### Aufkleber
- **Eigener Code für jedes Produkt**, ohne ihn einzutragen. Zu finden unter „Produkte → Aufkleber zum Scannen drucken“ oder im Produkt selbst.
- **Einstellbar**: QR-Code oder Strichcode, drei Größen, mit Name, Name und Preis oder ohne Text, bis zu 50 Stück je Produkt.
- Aufkleber gelten auch nach neuem Namen, Preis oder Foto und nach dem Wiederherstellen einer Sicherung.

#### Hinweise für Eltern
- **Terminal per QR-Code öffnen**: Der Code steht unter „Bezahlen“, sobald eine Bezahlart mit Karte gewählt ist, und immer unter „Technik → Terminal-Handy“.
- **Karten-Seite**: Sie sagt, wenn gerade ohne Karte bezahlt wird.
- **Erinnerung an die Sicherung** auf der Seite „Produkte“ nach 30 Tagen. Das Datum der letzten steht unter „Technik → Sicherung“.

### 🔄 Geändert

#### Einstellungen
- **Voreinstellung „Ohne Karte“**, damit eine neue Kasse ohne zweites Gerät funktioniert. „Danach“ (Geheimzahl, Unterschrift) erscheint nur noch bei einer Bezahlart mit Karte.
- **Sofort gespeichert**: Auswahlknöpfe beim Antippen, Textfelder beim Verlassen des Feldes. Einen Knopf haben nur noch Eltern-PIN, Kassenbon und HTTPS.
- „Hand-Scanner“ heißt jetzt „NFC am Terminal-Handy“ und steht bei „Scanner“. Die Einstellung bleibt erhalten.

#### Meldungen
- Sie stehen immer sichtbar unter der Kopfzeile. „Gespeichert“ verschwindet von selbst, Fehler bleiben bis zum Schließen.
- Die Meldungen zu HTTPS sind ohne Fachbegriffe und nennen den Befehl zum Neustart.

#### Kasse und Terminal
- Das Kassenband bewegt sich: Neue Ware kommt von links, und Band und Ware rücken zusammen einen Platz weiter. Gleiche Ware fällt auf ihren Stapel, das Band steht dabei still. Nach dem Bezahlen fährt der Einkauf weg.
- Die Anzahl steht schon ab zwei Stück am Stapel, vorher erst ab vier.
- Jedes Regal zeigt immer alle eingestellten Plätze, auch wenn einige leer sind. So ist die Ware in jedem Fach gleich groß. Die Einstellung heißt jetzt „Plätze im Regal“ und geht von 4 bis 20, voreingestellt sind 12. Die Kasse verteilt sie so, dass die Ware möglichst groß bleibt.
- Neues Regal: Jede Ware liegt auf einer weißen Kachel in der Farbe ihres Fachs, leere Plätze sind zart angedeutet. Das offene Fach und sein Regal sind ein Stück.
- Neue App-Symbole für Kasse, Terminal und Eltern-Bereich, passend zum Laden. Eine schon installierte App zeigt sie, wenn du sie neu zum Startbildschirm hinzufügst.
- Auf kleinen Tablets ist mehr Platz für Regal und Fächer, auf großen Bildschirmen sind Preise, Band und Tasten größer.
- Volle Regale: Der Pfeil zum Weiterblättern und die Größe der Ware bleiben auf jeder Seite gleich.
- Bei „Karte antippen“ zeigt die Kasse eine tippende Hand statt der Karte am Handy.
- Mit eingeschaltetem Bondrucker kommt der Bon jetzt von selbst („Immer drucken“). Den Druck-Knopf gibt es weiter unter „Nach dem Bezahlen“.
- Der Druck-Knopf für den Bon ist groß und steht unter dem Haken statt klein in der Ecke.
- Nach dem Bezahlen erklingt ein heller Doppelton wie an einem echten Kartenterminal. Bei „Ohne Karte“ überlagern sich die Töne nicht mehr.
- Das Terminal zeigt mit einem Pfeil, dass es weitere Kundenkarten gibt. Das Emoji eines Kunden steht nur noch im Bild, nicht noch einmal neben dem Namen.

#### Dokumentation
- Neu im Handbuch: Scanner, Aufkleber, App im Vollbild, Ein- und Ausschalten und mehr Hilfe bei Problemen.
- Schritte zum Koppeln eines Eyoyo-Scanners als Beispiel.
- Der Befehl zum Aktualisieren holt auf `version-2` jetzt wirklich neue Änderungen.

### 🐛 Behoben

- Das offene Fach stieß mit harten Kanten an das Regal, beim untersten blieb sogar eine Lücke.
- Die Rillen des Kassenbands hatten eine Lücke, die beim Bewegen mitwanderte.
- Beim Drucken der Aufkleber kam in Safari eine leere zweite Seite dazu.
- Beim Bearbeiten liefen Felder unten sichtbar unter die Knöpfe. Die Leiste reicht jetzt über die ganze Karte und hat eine Trennlinie.
- „Gespeichert“ und Fehlermeldungen in den Einstellungen lagen außerhalb des sichtbaren Bereichs.
- Ungespeicherte Eingaben gingen beim Verlassen einer Seite ohne Warnung verloren. Die App fragt jetzt nach, auch wenn das Speichern gescheitert ist.
- Ein Bondrucker ohne Papier legte den ganzen Server lahm. Jetzt gibt er nach 5 Sekunden auf, und alle anderen spielen weiter.
- Beim Bauen des Containers wurden private Dateien aus dem Projektordner mit hineinkopiert, zum Beispiel `.env`, Anmeldeschlüssel und Zertifikat.
- Nach einem Scan bekam die zuletzt angetippte Ware einen farbigen Rahmen.
- Nach einem Fehler beim Bondruck ließ sich der Druck-Knopf nicht noch einmal drücken.
- Das „Enter“ eines angeschlossenen Scanners legte die zuletzt angetippte Ware noch einmal aufs Band.

### 🔧 Technik

- **Automatische Tests** auf GitHub bei jeder Änderung: Server, Container, Android- und iOS-App.
- **Neue Versionen** baut GitHub selbst und stellt APK und IPA als Release bereit, siehe [Veröffentlichen](docs/veroeffentlichen.md).
- Alle Pakete sind auf dem neuesten Stand (24.12.2026): Python 3.15.3 im Container, Socket.IO im Browser 4.8.4, python-engineio 4.16.0. Alle übrigen waren schon aktuell.
- Der Container ist nur noch halb so groß (rund 380 statt 800 MB) und schneller gebaut. Er braucht ein 64-Bit-System, wie in der Anleitung beschrieben.
- Die Datenbank ändert sich nicht: Strichcodes stehen im vorhandenen Feld für NFC-Tags. Aufkleber tragen eine gültige EAN-13 aus dem Bereich für eigene Nummern (`2…`).
- Neues Socket-Ereignis `code_scanned`. `/api/products/by_nfc/<uid>` findet auch Strichcodes und Aufkleber.
- `POST /admin/settings` ohne `section` antwortet mit 204 oder mit 400 und der Fehlermeldung.

## [2.0.0] — in 2.1.0 enthalten

### ✨ Neu

- **Neue Kasse**: Regalböden mit Preisschildern, farbige Fächer und ein Kassenband, auf dem immer alles zu sehen ist. Bedienbar ohne Lesen.
- **Für Kinderhände**: Doppeltes Tippen auf die grüne Taste kauft nicht zweimal, und der grüne Haken schließt sich nicht durch denselben Tipp.
- **Terminal**: Es wird während einer Zahlung nicht dunkel, und das Zahlenfeld passt auch auf kleine Handys.
- **Einlesen**: Kommt eine Zahlung dazwischen, sagt der Eltern-Bereich Bescheid.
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

## [1.1.1] — in 2.1.0 enthalten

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
