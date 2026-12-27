# 🛠️ Setup Guide — Kinder-Supermarkt

Schritt-für-Schritt-Anleitung für die vollständige Einrichtung des Systems auf einem **Raspberry Pi**, **Tablet** und **Smartphone**.

Wie man spielt und alles anpasst, steht im **[Handbuch](handbuch.md)**.

---

## Inhaltsverzeichnis

1. [Übersicht & Hardware](#übersicht--hardware)
2. [Raspberry Pi einrichten](#1-raspberry-pi-einrichten)
3. [App deployen](#2-app-deployen)
4. [Erstkonfiguration (Admin-Panel)](#3-erstkonfiguration-admin-panel)
5. [Tablet einrichten (Kasse)](#4-tablet-einrichten-kasse)
6. [Smartphone einrichten (Terminal)](#5-smartphone-einrichten-terminal)
7. [USB-Thermodrucker anschließen](#6-usb-thermodrucker-anschließen-optional)
8. [Scanner](#7-scanner-optional)
9. [HTTPS einrichten](#8-https-einrichten-für-web-nfc)
10. [Umgebungsvariablen](#9-umgebungsvariablen)

---

## Übersicht & Hardware

| Gerät | Rolle | Zugriff |
|---|---|---|
| **Raspberry Pi** | Server (Flask + Docker) | — |
| **Tablet** | Kassen-UI | `http://<pi-ip>` |
| **Smartphone** | NFC-Terminal | `http://<pi-ip>/terminal` |
| **USB-Drucker** | Thermobon-Druck | per USB am Pi |
| **Scanner** | Ware scannen | Kabel, Funk-Stecker oder Bluetooth am Tablet |

Alle Geräte müssen im **selben WLAN** sein.

---

## 1. Raspberry Pi einrichten

### 1.1 OS flashen

1. **Raspberry Pi Imager** herunterladen und öffnen
2. OS wählen: **Raspberry Pi OS Lite (64-bit)** — kein Desktop nötig
3. Zahnrad-Icon ⚙️ klicken (OS-Anpassung):
   - Hostname: `supermarket-server`
   - SSH aktivieren (Passwort oder Public Key)
   - WLAN und Zugangsdaten eintragen
   - Timezone: `Europe/Berlin`
4. SD-Karte flashen und in den Pi einlegen

### 1.2 Dateisystem erweitern

Nach dem ersten Start den kompletten SD-Karten-Speicher freischalten:

```bash
sudo raspi-config nonint do_expand_rootfs && sudo reboot
```

Nach dem Neustart prüfen:
```bash
df -h /
```
Unter `Size` sollte die volle SD-Karten-Größe erscheinen.

### 1.3 Docker installieren

Per SSH am Pi anmelden (`ssh pi@supermarket-server.local`) und ausführen:

```bash
sudo apt update && sudo apt upgrade -y
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
sudo apt install -y git
sudo reboot
```

---

## 2. App deployen

Nach dem Neustart wieder per SSH anmelden:

```bash
git clone https://github.com/Ayakashi97/kids-supermarket.git
cd kids-supermarket

# Version 2, solange sie noch nicht in main liegt
git switch version-2

# .env anlegen (muss da sein, ändern musst du nichts)
cp .env.example .env

# Starten
docker compose up -d
```

Das System ist jetzt erreichbar:

| URL | Was |
|---|---|
| `http://<pi-ip>` | Kassen-Tablet |
| `http://<pi-ip>/terminal` | Smartphone-Terminal |
| `http://<pi-ip>/admin` | Admin-Panel (Standard-PIN: `1234`) |
| `http://<pi-ip>/receipt/preview` | Muster-Bon (PDF-Test) |

> Die Adresse des Pi zeigt `hostname -I` im Pi-Terminal oder der Router.  
> Alternativ funktioniert `http://supermarket-server.local` wenn mDNS aktiv ist.

---

## 3. Erstkonfiguration (Admin-Panel)

1. `http://<pi-ip>/admin` im Browser öffnen — PIN `1234` eingeben
2. **PIN ändern**: Einstellungen → Eltern-PIN
3. **Namen setzen**: Einstellungen → Laden → Name (z. B. *Emmis Kaufladen*)
4. **Bezahlart wählen**: Einstellungen → Bezahlen. Voreingestellt ist „Ohne Karte“, dafür braucht es kein Terminal. „Karte antippen“ geht mit jedem Handy, der Code zum Öffnen steht direkt darunter
5. **Server-URL setzen**: Einstellungen → Technik → HTTPS → Adresse des Servers (z. B. `http://192.168.1.50`) — wichtig für QR-Codes auf Bons
6. **Kundenkarten anlegen**: Karten → `+` → Name eingeben → Speichern. Für echte NFC-Karten auf *Einlesen* tippen und die Karte an das Terminal-Handy halten
7. **Simulator ausschalten**: Einstellungen → Technik → Simulator → Aus *(für den echten Spielbetrieb)*

---

## 4. Tablet einrichten (Kasse)

> **Android-Tablet?** Einfacher geht es mit der [Android-App](android.md): Sie findet den Server und läuft ohne HTTPS im Vollbild. Für iPad und iPhone gibt es die [iOS-App](ios.md).

1. Tablet mit dem WLAN verbinden
2. Browser (Chrome oder Safari) öffnen → `http://<pi-ip>` aufrufen
3. **Als PWA installieren**:
   - Chrome: Menü `⋮` → *Zum Startbildschirm hinzufügen* oder *App installieren*
   - Safari: Teilen-Button 📤 → *Zum Home-Bildschirm*
4. **Supermarkt Kasse** vom Startbildschirm öffnen — startet im Vollbild im Querformat (Android nur über HTTPS)

> Falls der Browser eine Quer-/Hochformat-Warnung zeigt: Tablet ins Querformat drehen.

---

## 5. Smartphone einrichten (Terminal)

### Android (mit NFC — empfohlen)

> ⚠️ Android Chrome benötigt **HTTPS** für Web NFC. Zuerst [HTTPS einrichten](#8-https-einrichten-für-web-nfc).

1. Smartphone mit WLAN verbinden
2. **Google Chrome** öffnen → `https://<pi-ip>/terminal` aufrufen
3. **NFC einschalten** antippen → *Erlauben* antippen
   - *Chrome merkt sich die Erlaubnis, der Knopf verschwindet danach.*
4. Chrome-Menü `⋮` → *Zum Startbildschirm hinzufügen*
5. **Terminal** vom Startbildschirm öffnen — Vollbild, kein Browser-Chrome

Dazu in den Einstellungen unter *Bezahlen* „Karte ans Handy halten“ wählen. Karten bezahlen: NFC-Sticker/Karte von hinten an das Smartphone halten.

### iPhone (ohne NFC — Touchscreen-Modus)

1. iPhone mit WLAN verbinden
2. **Safari** öffnen → `http://<pi-ip>/terminal` aufrufen *(HTTP reicht für iOS)*
3. Teilen-Button 📤 → *Zum Home-Bildschirm*
4. In den Einstellungen unter *Bezahlen* „Karte antippen“ wählen
5. **Terminal** öffnen — Kinder tippen auf ihr Kartenbild

---

## 6. USB-Thermodrucker anschließen (optional)

1. Epson-Thermodrucker per USB am Raspberry Pi anschließen
2. Gerät prüfen:
   ```bash
   ls -l /dev/usb/lp*
   ```
   Gibt normalerweise `/dev/usb/lp0` aus.

3. `docker-compose.yml` bearbeiten — den auskommentierten `devices:`-Block aktivieren:
   ```yaml
   services:
     web:
       devices:
         - "/dev/usb/lp0:/dev/usb/lp0"
   ```

4. Container neu starten:
   ```bash
   docker compose down && docker compose up -d
   ```

5. Im Admin-Panel unter **Einstellungen → Technik → Bondrucker** den *USB-Drucker* einschalten, *Papierbreite* wählen und den *Gerätepfad* prüfen (`/dev/usb/lp0`). Danach kommt der Bon nach jedem Einkauf von selbst, ändern lässt sich das unter *Nach dem Bezahlen*

---

## 7. Scanner (optional)

Ein Barcode-Scanner mit Tastatur-Modus („HID“) wird mit dem **Tablet** verbunden, nicht mit dem Pi. HTTPS ist dafür nicht nötig.

1. Im Admin-Panel **Einstellungen → Technik → Scanner** öffnen und *Kabel*, *Funk-Stecker* oder *Bluetooth* wählen
2. Den angezeigten Schritten folgen, bei Bluetooth einmal am Tablet koppeln
3. Direkt dort testen
4. **Produkte → Aufkleber zum Scannen drucken**, oder echte Packungen im Produkt unter *Scannen* einlesen

Alles Weitere, auch das Scannen mit NFC am Terminal-Handy: [Handbuch](handbuch.md#scanner)

---

## 8. HTTPS einrichten (für Web NFC)

Android Chrome erlaubt Web NFC **nur über HTTPS**. Für den iOS-Touchscreen-Modus ist HTTPS optional.

### Option A: Direkt im Admin-Panel (empfohlen)

1. Einstellungen → Technik → **HTTPS**
2. Zertifikat (`.pem`) und privaten Schlüssel hochladen, falls nötig auch die Zertifikatskette
3. *Adresse des Servers* mit `https://` eintragen → Speichern
4. Neu starten: `docker compose restart`

Danach läuft HTTPS auf Port 443, und HTTP wird dorthin weitergeleitet.

### Option B: Externe Anleitung

Für selbstsignierte Zertifikate mit eigenem Root-CA (empfohlen für lokale Netzwerke):
→ **[docs/HTTPS_SETUP.md](./HTTPS_SETUP.md)**

---

## 9. Umgebungsvariablen

Alle Werte in der `.env`-Datei (aus `.env.example` kopieren):

| Variable | Standard | Beschreibung |
|---|---|---|
| `HTTP_PORT` | `80` | HTTP-Port des Servers |
| `HTTPS_PORT` | `443` | HTTPS-Port (nur wenn Zertifikat vorhanden) |
| `FLASK_SECRET_KEY` | wird beim ersten Start erzeugt | Schlüssel für die Anmeldung im Eltern-Bereich, liegt in `app/data/secret_key` |
| `ADMIN_PIN` | `1234` | Standard-Admin-PIN (überschreibbar im Admin-Panel) |
| `SHOP_NAME` | `Kinder-Supermarkt` | Shop-Name (überschreibbar im Admin-Panel) |
| `PRINTER_DEVICE` | `/dev/usb/lp0` | USB-Pfad des Thermodruckers |
| `DEV_MODE` | `false` | Simulator anzeigen (gilt nur beim ersten Start) |
| `FLASK_DEBUG` | `false` | Flask-Debugger, nur auf dem eigenen Rechner |
| `UPLOAD_FOLDER` | `app/static/images` | Ordner für hochgeladene Fotos |
| `TZ` | `Europe/Berlin` | Zeitzone für Bons und Statistik |
| `DATABASE_URL` | `app/data/supermarkt.db` im Projekt | Datenbank-Pfad (nicht ändern) |

> `ADMIN_PIN`, `SHOP_NAME`, `PRINTER_DEVICE` und `DEV_MODE` gelten nur beim ersten Start, danach zählt **Admin-Panel → Einstellungen**. Die übrigen Werte stehen nur hier. Alle Einstellungen erklärt das [Handbuch](handbuch.md#alle-einstellungen).
