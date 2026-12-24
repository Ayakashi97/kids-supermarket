# 🛒 Kinder-Supermarkt

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-SocketIO-000000.svg)](https://flask.palletsprojects.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)

Ein vollständiges **Spiel-Supermarktsystem** für Kinder ab 3 Jahren — mit echter Tablet-Kasse, NFC-Zahlungsterminal auf einem alten Smartphone, USB-Thermodrucker und einem vollständigen Admin-Panel für Eltern.

![Kasse mit Fächern, Regal und Kassenband](docs/images/kasse.webp)

**📖 [Zum Handbuch](docs/handbuch.md)**: alles mit Bildern erklärt, vom ersten Einkauf bis zu jeder Einstellung.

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

---

## ✨ Features

### 🛒 Kasse (Tablet, quer)
- Bedienbar ohne Lesen: Fächer links, Ware auf Regalböden, Kassenband unten, ein grüner Knopf zum Bezahlen
- Eigene Produktfotos mit entferntem Hintergrund, sonst Emojis
- Das Kassenband zeigt immer alles: gleiche Ware als Stapel, ab vier Stück mit Zahl. Antippen nimmt eins weg
- Kein Scrollen: bei vielen Produkten (Anzahl einstellbar) und Fächern erscheint ein Pfeil zum Weiterblättern
- Änderungen der Eltern erscheinen sofort, ohne Neuladen

### 📲 Terminal (Smartphone, hoch)
- **Android Chrome**: liest NFC-Karten direkt (Web NFC, braucht HTTPS)
- **iPhone und alle anderen**: zeigt die Kundenkarten zum Antippen
- **Bezahlen**: ohne Karte, Karte antippen oder Karte ans Handy halten
- **Danach** auf Wunsch: irgendeine Geheimzahl, die eigene Geheimzahl oder eine Unterschrift
- **Hand-Scanner**: Produkte mit NFC-Tag ans Handy halten, dann liegen sie auf dem Kassenband
- Findet nach Neuladen oder Verbindungsabbruch in die laufende Zahlung zurück

### 🧾 Kassenbons & Drucken
- **Visueller Drag & Drop Bon-Builder** im Admin — Blöcke per Drag verschieben, aktivieren/deaktivieren
  - Block-Typen: Shop-Name, Text, Trennlinie (gestrichelt/voll/leer), Metadaten (Bon-Nr / Datum / Zeit), Kunde, Artikelliste, Unterschrift, QR-Code
  - Live-Vorschau (thermopapier-genau) direkt neben dem Builder
- **PDF-Bon**: Jeder Bon als PDF im Browser druckbar — ohne Drucker (`/receipt/<id>`)
- **Muster-Bon** zum Testen der Layout-Einstellungen (`/receipt/preview`)
- **USB-Thermodrucker** (Epson ESC/POS, `python-escpos`) — optional, via Docker device mapping
- Konfigurierbares Papierformat: 58 mm / 80 mm
- Druckmodus: Immer / Nachfragen / Nie — mit Rate-Limiting

### 🔐 Eltern-Bereich (`/admin`)
- Anmeldung mit PIN (voreingestellt `1234`), gemacht fürs Handy
- **Produkte**: Fächer mit Name, Foto oder Emoji und beliebiger Farbe; Produkte mit Foto, Preis und NFC-Tag; ausblenden und sortieren
- **Fotos**: Der Browser entfernt den Hintergrund mit Vorschau und Regler. Am besten auf einem bunten Blatt Papier fotografieren. Schon freigestellte Bilder bleiben unverändert
- **Karten**: Kundenkarten mit Foto und Geheimzahl, NFC-Karte per Terminal-Handy einlesen, geht auch ohne echte Karte
- **Einkäufe**: Umsatz der letzten Spieltage, Beliebtes, Stammkunden, alle Kassenbons
- **Einstellungen**: Name, Farbe, Währung, Töne, Größe der Produkte, Bezahlart, Eltern-PIN; unter „Technik“ Terminal, Drucker, Kassenbon, HTTPS und Simulator

### 🔌 REST API
| Endpunkt | Methode | Beschreibung |
|---|---|---|
| `/api/health` | GET | Service-Health-Check |
| `/api/products` | GET | Alle aktiven Produkte als JSON |
| `/api/products/by_nfc/<uid>` | GET | Produkt per NFC-UID suchen |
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
git switch version-2   # solange Version 2 noch nicht in main liegt

# 2. Umgebungsdatei erstellen und FLASK_SECRET_KEY darin ändern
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
| [docs/setup.md](./docs/setup.md) | Raspberry Pi, Smartphone & Tablet einrichten |
| [docs/HTTPS_SETUP.md](./docs/HTTPS_SETUP.md) | SSL-Zertifikat für Web NFC (Android Chrome) |
| [docs/DEV_MODE.md](./docs/DEV_MODE.md) | Simulator, lokal starten, Tests |
| [CHANGELOG.md](./CHANGELOG.md) | Versionshistorie |

---

## 📄 Lizenz

MIT — Viel Spaß beim Spielen! 🛒✨
