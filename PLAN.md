# Plan: Kinderkasse 2.0

> Umgesetzt auf dem Branch `version-2`. Offen sind die Prüfungen mit echter Hardware, unter Docker und der Test mit einem Kind.
> Danach dazugekommen: weitere Einstellungen und das [Handbuch](docs/handbuch.md), siehe [CHANGELOG](CHANGELOG.md).

Stand 24.12.2026. Grundlage: alle Bezahlwege liefen lokal gegen eine Test-Datenbank. PIN und Unterschrift wurden dabei simuliert, nicht am Tastenfeld eingegeben.
Entwurf der neuen Kasse zum Antippen: [docs/entwurf-kasse.html](docs/entwurf-kasse.html)

## Ziel

Ein Kind, das nicht lesen kann, kauft ohne Hilfe ein: Bild antippen, Ware liegt auf dem Band, grüne Taste, Karte, Haken.
Eltern ändern am Handy Name, Foto und Preis in unter einer Minute.

Python, Flask und einfaches HTML/CSS/JS bleiben. Die bestehende Datenbank bleibt erhalten.

## Was heute da ist und was fehlt

| Bereich | Vorhanden | Fehlt oder ist kaputt |
|---|---|---|
| Produkte | anlegen, Preis, Emoji, Foto, Kategorie, NFC-Tag, ausblenden | Reihenfolge, Foto entfernen, Foto auf dem Kassenband |
| Fotos | Upload für Produkte und Karten | Gleicher Dateiname überschreibt fremdes Foto, keine Prüfung, keine Verkleinerung |
| Kategorien | anlegen, Emoji, Reihenfolge, ausblenden | Farbe; Produkte einer ausgeblendeten Kategorie bleiben unter „Alle“ sichtbar |
| Aussehen | Ladenname | Farbe des Ladens, Namen und Preise ein- oder ausblenden |
| Bezahlen | ohne Karte, NFC, Karte antippen, PIN, Unterschrift | siehe Fehlerliste |
| Bon | Baukasten, PDF, Thermodrucker | nichts, bleibt wie es ist |
| Offline | Server läuft lokal | Socket.IO kommt aus dem Internet, ohne Netz geht kein Bezahlen |

## Nachgewiesene Fehler

1. **Fotos gehen verloren.** Zwei Uploads namens `image.jpg` landen in derselben Datei. Löscht man ein Produkt, ist auch das Foto des anderen weg.
2. **Kasse hängt nach Abbruch am Terminal.** Sie zeigt weiter „Karte hinhalten“. Bei einer Unterschrift ebenso.
3. **Terminal verpasst Zahlungen.** Verbindet sich das Handy erst während einer Zahlung, zeigt es den Leerlauf.
4. **NFC-Webhook bucht nicht.** `/api/nfc_tap` meldet Erfolg, es passiert nichts.
5. **Modus „Hardware“ hat keinen Code.** Der Ordner `nfc_reader/` existiert nicht.
6. **iPhone im NFC-Modus ist eine Sackgasse.** Es kann kein Web NFC und bekommt trotzdem nur „Karte anhalten“ (aus dem Code, nicht am Gerät geprüft).
7. **Einstellungen am Handy abgeschnitten.** Schalter ragen aus dem Bild, der 🧪-Knopf verdeckt das Menü.
8. **„Alle Einkäufe löschen“ lässt die Positionen liegen.** Die Statistik zählt sie weiter.
9. **Ungültiger Preis** führt zu Fehler 500.
10. **Karten-PINs sind ohne Login abrufbar** (`/api/cards`).
11. **Entwicklermodus ist standardmäßig an.**

## Die neue Kasse

| Heute | Neu |
|---|---|
| Kategorien mit 14-px-Text | Farbige Fächer nur mit Bild, ab dem 6. eine Pfeiltaste; das Regal hat die Farbe des Fachs |
| „Alle“, „Seite 1/2“, „Zurück“, „Weiter“ | Ein Fach nach dem anderen, bis zu 8 große Bilder, bei mehr eine Pfeiltaste. Ware steht auf Regalböden, der Preis hängt an der Kante |
| Liste „Einkaufskorb“ mit kleinen +/− | Kassenband: bis drei Stück als Stapel, ab vier mit Zahl; Antippen nimmt eins weg. Alles bleibt sichtbar, bei Bedarf in zwei Reihen statt Scrollen |
| „Leeren“ | entfällt; Ware auf dem Band wegtippen |
| „Summe:“ | Kassendisplay mit Zahl |
| „Bezahlen“ | Große grüne Taste mit Karte |
| „Karte hinhalten! Halte deine …“ | Animation: Karte bewegt sich zum Handy |
| Rotes ❌ nach erfolgreicher Zahlung | Grüner Haken im ganzen Bild, schließt von selbst |
| „Hoppla! … Neuer Versuch in 3 Sek“ | Karte wackelt, Fehlerton, dann von vorn |

Beschriftungen bleiben für Vorlesefunktionen im Code. Namen lassen sich für ältere Kinder einschalten.

**Aussehen:** Markise, Regal, Band, Tasten, die sich eindrücken. Volle Farben statt Verläufen, Glas-Effekten und Schatten.
Emojis nur noch als Ersatz, solange ein Produkt kein Foto hat. Bediensymbole werden gezeichnete Icons.

## Etappen

Jede Etappe endet mit einem lauffähigen Stand, neuen Tests und einem Durchlauf im Browser.
Bei jeder CSS- oder JS-Änderung steigen `SW_VERSION` und die `?v=`-Nummern, sonst zeigt das Tablet die alte Kasse aus dem Cache.

### 1. Fundament und Fotos
- Eine gemeinsame Foto-Funktion für alle vier Upload-Stellen: echte Bildprüfung, richtige Drehung, höchstens 800 px, eindeutiger Name, altes Foto beim Ersetzen löschen, Foto entfernen.
- **Hintergrund entfernen** im Browser der Eltern, mit Vorschau und Regler wie im Entwurf („Foto testen“). Der Pi muss nichts rechnen, es geht ohne Internet. Der Server speichert das Ergebnis mit Transparenz.
- Schon freigestellte Bilder bleiben unverändert, zum Beispiel ein in der iPhone-Fotos-App ausgeschnittenes Motiv.
- Grenze: braucht einen ruhigen Hintergrund, am besten buntes Papier. Weißes auf Weiß und Holz gelingen nicht sauber. Reicht das nicht, kommt ein KI-Modell dazu (zusätzlicher Download).
- iPhone-Fotos: Das Upload-Feld fordert JPEG/PNG/WebP an; nicht lesbare Formate ergeben eine klare Meldung.
- Neue Spalten nach dem vorhandenen Migrationsmuster: `products.sort_order`, `categories.color`.
- Socket.IO lokal ausliefern (`socket.io.min.js` 4.7.4). Statt Outfit wird die Systemschrift benutzt, das spart einen Download.
- Fehler 8 bis 11. Zu 11: Flask-Debug wird vom Entwicklermodus getrennt. In der bestehenden Datenbank ist der Modus gespeichert und muss einmal im Admin ausgeschaltet werden.
- Eigener Bilderordner für Testläufe (über das ungenutzte `Config.UPLOAD_FOLDER`), damit Tests nie echte Fotos ersetzen oder löschen.
- **Prüfung:** zwei Fotos mit gleichem Namen bleiben getrennt, Transparenz bleibt erhalten, Kopie der echten Datenbank startet ohne Verlust, Bezahlen klappt ohne Internet.

### 2. Neue Kasse
- `cashier.html`, `cashier.js` und `main.css` nach dem Entwurf, Fotos im Regal und auf dem Band.
- „Alle“, „Mehr“-Fenster und Mengenknöpfe entfallen. Leere Fächer werden nicht angezeigt.
- **Prüfung:** kompletter Einkauf bei 1180×820 und 1024×768, mit 10 Fächern, mit 1, 8 und 20 Produkten im Fach und 12 verschiedenen Waren auf dem Band. Jede Tastfläche mindestens 80 px.

### 3. Terminal und Bezahlen
- Eine Funktion auf dem Server für „Karte erkannt“. Handy, Webhook und spätere Lesegeräte rufen dieselbe auf. Das ist die Erweiterungsstelle, ein Plugin-System braucht es nicht.
- Drei Bezahlarten: Karte halten, Karte antippen, ohne Karte. Handys ohne NFC zeigen automatisch die Kartenauswahl. „Hardware“ entfällt und läuft über den Webhook.
- Kasse und Terminal zeigen immer denselben Stand, auch nach Neuladen oder Abbruch (Fehler 2 bis 6).
- Terminal im Stil der Kasse, mit Kundenfotos statt Text.
- **Prüfung:** jede Bezahlart mal PIN, Unterschrift, Abbruch, unbekannte Karte und Neuladen mitten in der Zahlung.

### 4. Eltern-Bereich
- Produkte als Fotoraster. Antippen öffnet genau ein Formular: Foto, Name, Preis, Fach. NFC-Tag darunter eingeklappt.
- Heute braucht die Liste am Handy 6 Bildschirme für 12 Produkte; Ziel sind höchstens 2.
- Reihenfolge mit Pfeilen, wie im Bon-Baukasten.
- Einstellungen in zwei Teilen: **Laden** (Name, Farbe, Namen/Preise zeigen, Bezahlart) und **Technik** (HTTPS, Drucker, Bon, Entwicklermodus); behebt Fehler 7.
- Löschen nur noch per Formular statt per Link.
- README, Changelog und `GEMINI.md` nachziehen.
- **Prüfung:** Produkt mit Foto anlegen, ändern, sortieren und löschen bei 390 px Breite; danach kurzer Test mit Kind.

## Lokal testen

```bash
cd kids-supermarket
.venv/bin/python -m unittest discover -s tests
```

Der Server startet über `.claude/launch.json` auf <http://localhost:5050> und nutzt `app/data/test.db`. Die echte `supermarkt.db` bleibt unberührt.
Hochgeladene Fotos landen bis Etappe 1 noch im normalen Bilderordner.

**Nur an echten Geräten prüfbar:** Karte am Android-Handy lesen (braucht HTTPS), iPhone-Foto hochladen und freistellen, Thermodrucker.

## Bewusst nicht dabei

- Gerichte aus Zutaten zusammenbauen. „Gerichte“ sind hier Produkte mit Foto und Preis; ein Restaurant entsteht über Ladenname und Fächer.
- Guthaben auf Karten, Wechselgeld, mehrere Kassen gleichzeitig.
