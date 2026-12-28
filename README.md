# 🛒 Kinder-Supermarkt

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/Ayakashi97/kids-supermarket/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Ayakashi97/kids-supermarket/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.15-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-SocketIO-000000.svg)](https://flask.palletsprojects.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)

Ein vollständiges **Spiel-Supermarktsystem** für Kinder ab 3 Jahren — mit echter Tablet-Kasse, Barcode-Scanner, NFC-Zahlungsterminal auf einem alten Smartphone, USB-Thermodrucker und einem vollständigen Admin-Panel für Eltern.

![Kasse mit Fächern, Regal und Kassenband](docs/images/kasse.webp)

**📖 [Zum Handbuch](docs/handbuch.md)**: alles mit Bildern erklärt, vom ersten Einkauf bis zu jeder Einstellung.

**📱 Apps für [Android](docs/android.md) und [iOS](docs/ios.md)**: Kasse oder Terminal im Vollbild, finden den Server von selbst.

---

## 📐 Hardware-Architektur

```
[Tablet (Kasse)] ◄──WebSocket──► [Raspberry Pi — Flask Server] ◄──WebSocket──► [Smartphone (Terminal + NFC)]
                                              │
                                   [USB Thermodrucker]
```

| Gerät | Rolle | App-Name |
|---|---|---|
| **Raspberry Pi** | Server (Flask, SQLite, Docker) | — |
| **Tablet** | Kassen-UI (Landscape PWA) | Supermarkt Kasse 🛒 |
| **Smartphone** | NFC-Terminal (Portrait PWA) | Supermarkt Terminal 💳 |
| **Scanner** (optional) | Kabel, Funk-Stecker oder Bluetooth am Tablet, meldet sich als Tastatur | — |

---

## ✨ Features

### 🛒 Kasse (Tablet, quer)
- Bedienbar ohne Lesen: Fächer links, Ware auf großen Kacheln, Kassenband unten, ein grüner Knopf zum Bezahlen
- Eigene Produktfotos mit entferntem Hintergrund, sonst Emojis
- Das Kassenband rückt mit der Ware weiter und zeigt immer alles: gleiche Ware als Stapel, ab zwei Stück mit Zahl. Antippen nimmt eins weg
- Kein Scrollen: 4 bis 20 Plätze im Regal, bei mehr Produkten oder vielen Fächern erscheint ein Pfeil zum Weiterblättern
- **Scanner**: Aufkleber mit QR-Code oder Strichcode und echte Packungen scannen, dann liegen sie auf dem Kassenband. Mit Anleitung zum Koppeln und Live-Test
- Änderungen der Eltern erscheinen sofort, ohne Neuladen

### 📱 Apps für Android und iOS (optional)
- Finden den Server im WLAN, oder Adresse von Hand
- Vollbild und Bildschirm-an ohne HTTPS
- Android pinnt sich an, hinaus geht es nur mit PIN oder der Android-Geste. Auf iPad und iPhone hilft der Geführte Zugriff

### 📲 Terminal (Smartphone, hoch)
- **Android Chrome**: liest NFC-Karten direkt (Web NFC, braucht HTTPS)
- **iPhone und alle anderen**: zeigt die Kundenkarten zum Antippen
- **Bezahlen**: ohne Karte, Karte antippen oder Karte ans Handy halten
- **Danach** auf Wunsch: irgendeine Geheimzahl, die eigene Geheimzahl oder eine Unterschrift
- **Scannen mit NFC**: Produkte mit NFC-Tag ans Handy halten, dann liegen sie auf dem Kassenband
- Findet nach Neuladen oder Verbindungsabbruch in die laufende Zahlung zurück

### 🧾 Kassenbons & Drucken
- **Visueller Drag & Drop Bon-Builder** im Admin — Blöcke per Drag verschieben, aktivieren/deaktivieren
  - Block-Typen: Shop-Name, Text, Trennlinie (gestrichelt/voll/leer), Metadaten (Bon-Nr / Datum / Zeit), Kunde, Artikelliste, Unterschrift, QR-Code
  - Live-Vorschau (thermopapier-genau) direkt neben dem Builder
- **PDF-Bon**: Jeder Bon als PDF im Browser druckbar — ohne Drucker (`/receipt/<id>`)
- **Muster-Bon** zum Testen der Layout-Einstellungen (`/receipt/preview`)
- **USB-Thermodrucker** (Epson ESC/POS, `python-escpos`) — optional, via Docker device mapping
- Konfigurierbares Papierformat: 58 mm / 80 mm
- Nach dem Bezahlen: Immer drucken (voreingestellt), Druck-Knopf zeigen oder Nur PDF — mit Grenze pro Stunde

### 🔐 Eltern-Bereich (`/admin`)
- Anmeldung mit PIN (voreingestellt `1234`), gemacht fürs Handy
- **Produkte**: Fächer mit Name, Foto oder Emoji und beliebiger Farbe; Produkte mit Foto, Preis, Strichcode oder NFC-Tag; ausblenden und sortieren
- **Aufkleber**: zum Ausdrucken, mit QR-Code oder Strichcode, drei Größen, Stückzahl je Produkt
- **Fotos**: Der Browser entfernt den Hintergrund mit Vorschau und Regler. Am besten auf einem bunten Blatt Papier fotografieren. Schon freigestellte Bilder bleiben unverändert
- **Karten**: Kundenkarten mit Foto und Geheimzahl, NFC-Karte per Terminal-Handy einlesen, geht auch ohne echte Karte
- **Einkäufe**: Umsatz der letzten Spieltage, Beliebtes, Stammkunden, alle Kassenbons
- **Einstellungen**: Name, Farbe, Währung, Töne, Größe der Produkte, Bezahlart, Eltern-PIN; unter „Technik“ Scanner, Terminal, Drucker, Kassenbon, HTTPS, Simulator und Sicherung

### 🔌 REST API
| Endpunkt | Methode | Beschreibung |
|---|---|---|
| `/api/health` | GET | Service-Health-Check mit Name des Ladens |
| `/api/products` | GET | Alle aktiven Produkte als JSON |
| `/api/products/by_nfc/<uid>` | GET | Produkt per NFC-UID, Strichcode oder Aufkleber suchen |
| `/api/cards` | GET | Alle aktiven Kunden-Karten (ohne Geheimzahl) |
| `/api/catalog` | GET | Fächer und Produkte, wie die Kasse sie zeigt |
| `/api/nfc_tap` | GET/POST | Karte oder Tag eines fremden Lesegeräts melden (iOS Shortcuts, Home Assistant, PN532). `result` sagt, was passiert ist: `paid`, `needs_pin`, `needs_signature`, `product_scanned`, `captured`, `rejected`, `ignored` |
| `/api/print_receipt/<tx_id>` | POST | Thermaldruck eines Bons auslösen |

### 🧪 Simulator
Testet Karten, PIN und Terminal ohne NFC. Einschalten unter *Einstellungen → Technik → Simulator*, beim Spielen ausschalten. Mehr in [docs/DEV_MODE.md](./docs/DEV_MODE.md).

---

## 🚀 Schnellstart

```bash
# 1. Repository klonen
git clone https://github.com/Ayakashi97/kids-supermarket.git
cd kids-supermarket

# 2. Umgebungsdatei erstellen
cp .env.example .env

# 3. Docker Container starten
docker compose up -d
```

Danach erreichbar unter:

| URL | Was |
|---|---|
| `http://localhost` | Kassen-Tablet |
| `http://localhost/terminal` | Terminal (Smartphone) |
| `http://localhost/admin` | Eltern-Bereich (PIN: `1234`) |
| `http://localhost/receipt/preview` | Muster-Bon (PDF) |

---

## 📚 Dokumentation

| Datei | Inhalt |
|---|---|
| [docs/handbuch.md](./docs/handbuch.md) | **Handbuch mit Bildern**: spielen, anpassen, alle Einstellungen, sichern, Fehler beheben |
| [docs/android.md](./docs/android.md) | **Android-App**: herunterladen, einrichten, anpinnen, selbst bauen |
| [docs/ios.md](./docs/ios.md) | **iOS-App** für iPad und iPhone: herunterladen, einrichten, selbst bauen |
| [docs/setup.md](./docs/setup.md) | Raspberry Pi, Smartphone & Tablet einrichten |
| [docs/HTTPS_SETUP.md](./docs/HTTPS_SETUP.md) | SSL-Zertifikat für Web NFC (Android Chrome) |
| [docs/DEV_MODE.md](./docs/DEV_MODE.md) | Simulator, lokal starten, Tests |
| [docs/veroeffentlichen.md](./docs/veroeffentlichen.md) | Automatische Tests und neue Versionen veröffentlichen |
| [CHANGELOG.md](./CHANGELOG.md) | Versionshistorie |

---

## 📄 Lizenz

MIT — Viel Spaß beim Spielen! 🛒✨
