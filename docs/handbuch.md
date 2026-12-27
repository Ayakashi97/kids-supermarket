# Handbuch Kinder-Supermarkt

Alles, was du zum Einrichten, Spielen und Anpassen brauchst. Die Bilder zeigen die mitgelieferten Beispielprodukte.

**Zum Spielen:** [So funktioniert es](#so-funktioniert-es) · [Als App im Vollbild](#als-app-im-vollbild) · [Die Kasse](#die-kasse) · [Das Terminal](#das-terminal) · [Bezahlarten](#bezahlarten)

**Für Eltern:** [Anmelden](#der-eltern-bereich) · [Produkte und Fächer](#produkte-und-fächer) · [Fotos](#fotos) · [Kundenkarten](#kundenkarten) · [Einkäufe und Bons](#einkäufe-und-bons) · [Alle Einstellungen](#alle-einstellungen)

**Technik:** [Scanner](#scanner) · [Aufkleber](#aufkleber) · [Bondrucker](#bondrucker) · [HTTPS](#https) · [Simulator](#simulator) · [Fremde Lesegeräte](#fremde-lesegeräte) · [Sichern](#sichern-und-wiederherstellen) · [Ein- und Ausschalten](#ein--und-ausschalten) · [Aktualisieren](#aktualisieren) · [`.env`](#werte-in-der-env) · [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt)

---

## So funktioniert es

| Gerät | Aufgabe | Adresse |
|---|---|---|
| Raspberry Pi oder anderer Computer | Server, läuft im Hintergrund | |
| Tablet, quer | Kasse | `http://<adresse>/` |
| Handy, hoch | Bezahl-Terminal | `http://<adresse>/terminal` |
| Dein Handy oder Computer | Eltern-Bereich | `http://<adresse>/admin` |

Alle Geräte müssen im selben WLAN sein. Internet braucht das Spiel nicht.

Nur die Kasse ist Pflicht. Das Terminal brauchst du erst, wenn mit [Karte](#bezahlarten) bezahlt werden soll.

### Der schnellste Weg zum ersten Einkauf

1. Server nach der [Einrichtung](setup.md) starten.
2. Auf dem Tablet `http://<adresse>/` öffnen. Es sind schon zwölf Produkte da.
3. Im Eltern-Bereich `http://<adresse>/admin` anmelden, PIN `1234`.
4. Unter **Einstellungen → Eltern-PIN** eine eigene PIN vergeben.
5. Losspielen: Ware antippen, grüne Taste, bezahlt.
6. Sollen Kinder mit Karte bezahlen? Unter **Einstellungen → Bezahlen** „Karte antippen“ wählen und den angezeigten Code mit einem Handy scannen. Es ist dann das Terminal.

### Als App im Vollbild

**Android: Am besten die [Android-App](android.md) nehmen.** Sie findet den Server, läuft ohne HTTPS im Vollbild und pinnt sich selbst an. Für iPad und iPhone gibt es die [iOS-App](ios.md), sie muss man selbst signieren.

Ohne App geht es über den Browser. Kasse, Terminal und Eltern-Bereich haben je ein eigenes Symbol für den Startbildschirm. Seite am jeweiligen Gerät öffnen, dann:

| Gerät | So geht es |
|---|---|
| iPad, iPhone (Safari) | Teilen-Knopf → **Zum Home-Bildschirm** |
| Android (Chrome) | Menü `⋮` → **Zum Startbildschirm hinzufügen** oder **App installieren** |

Android zeigt das Vollbild nur über [HTTPS](#https). Mit HTTP öffnet das Symbol die Seite im Browser, spielen lässt sich trotzdem.

**Damit Kinder in der Kasse bleiben:** Am iPad den „Geführten Zugriff“ einschalten (Einstellungen → Bedienungshilfen), bei Android die App anpinnen (oft unter Einstellungen → Sicherheit).

---

## Die Kasse

![Kasse mit Fächern links, Regal in der Mitte und Kassenband unten](images/kasse.webp)

Kinder müssen dafür nicht lesen können:

1. **Links** ein Fach antippen. Es verbindet sich mit dem Regal, und das Regal bekommt seine Farbe.
2. **In der Mitte** Ware antippen. Sie kommt links aufs Kassenband, und das Band rückt einen Platz weiter Richtung Kasse. Der Preis stimmt sofort.
3. **Unten** liegt der Einkauf. Gleiche Ware stapelt sich, ab zwei Stück steht die Zahl daneben. Antippen nimmt ein Stück wieder weg.
4. **Die grüne Taste** startet das Bezahlen.

Passt nicht alles auf den Bildschirm, erscheint ein großer Pfeil zum Weiterblättern. Er steht auf jeder Seite an derselben Stelle, nach der letzten geht es wieder von vorn los. Fächer ohne Produkte zeigt die Kasse nicht.

- Ist die grüne Taste blass, liegt noch nichts auf dem Band.
- Kinder müssen nicht auf die Bewegung warten. Tippen, Scannen und Bezahlen gehen sofort.
- Nach dem Bezahlen fährt der Einkauf vom Band.
- Stören die Bewegungen, am Tablet in den Bedienungshilfen „Bewegung reduzieren“ (iPad) oder „Animationen entfernen“ (Android) einschalten. Dann liegt alles sofort da.
- Nach einem Neuladen liegt der Einkauf noch da.
- Vorgesehen sind eine Kasse und ein Terminal. Mehrere offene Kassen teilen sich eine Zahlung.

| Warten auf die Karte | Bezahlt | Das hat nicht geklappt |
|---|---|---|
| ![Karte bewegt sich zum Handy](images/kasse-karte.webp) | ![Grüner Haken mit Unterschrift](images/kasse-bezahlt.webp) | ![Karte mit rotem Kreuz](images/kasse-fehler.webp) |
| Das rote Kreuz bricht ab, die Ware bleibt auf dem Band. | Schließt von selbst oder beim Antippen. Das Band ist dann leer. | Zum Beispiel eine unbekannte Karte. Danach geht es von allein weiter. |

---

## Das Terminal

Das Terminal zeigt immer den passenden Schritt. Es findet auch nach einem Neuladen in die laufende Zahlung zurück.

| Karte antippen | Karte ans Handy halten | Geheimzahl | Unterschrift |
|---|---|---|---|
| ![Kundenkarten zum Antippen](images/terminal-antippen.webp) | ![Karte bewegt sich zum Handy](images/terminal-halten.webp) | ![Zahlenfeld](images/terminal-pin.webp) | ![Unterschriftenfeld](images/terminal-unterschrift.webp) |

- **Rotes Kreuz unten:** bricht das Bezahlen ab, die Ware bleibt auf dem Band.
- **Falsche Geheimzahl:** Kurz erscheint die Karte mit rotem Kreuz, dann geht es nochmal, beliebig oft.
- **Unterschrift:** Der runde Pfeil fängt neu an, der grüne Haken ist fertig.

Danach erscheint der grüne Haken mit dem Bild des Kunden:

<img src="images/terminal-bezahlt.webp" alt="Grüner Haken mit Kundenbild" width="220">

Passen nicht alle Kundenkarten auf den Bildschirm, zeigt ein Pfeil nach unten, dass es weitergeht.

Im Leerlauf wird das Terminal dunkel und zeigt einen Mond. Antippen oder eine neue Zahlung weckt es.

---

## Bezahlarten

Einstellen unter **Einstellungen → Bezahlen**. Wirkt sofort, ohne Neuladen. Voreingestellt ist „Ohne Karte“.

| So wird bezahlt | Was passiert | Was du brauchst |
|---|---|---|
| **Ohne Karte** | Die grüne Taste bezahlt sofort. Der Kunde heißt auf dem Bon „Gast“. | nur die Kasse |
| **Karte antippen** | Das Terminal zeigt alle Kundenkarten, das Kind tippt auf seine. | beliebiges Handy |
| **Karte ans Handy halten** | Echte NFC-Karte ans Terminal halten. | Android mit NFC und Chrome, [HTTPS](#https), NFC-Karten |

**Terminal öffnen:** Sobald eine Bezahlart mit Karte gewählt ist, steht darunter ein QR-Code. Mit dem Handy scannen und die Seite offen lassen. Ohne offenes Terminal wartet die Kasse, bis das rote Kreuz getippt wird.

Bei „Karte ans Handy halten“ zeigen Handys ohne NFC, auch iPhones, von selbst die Karten zum Antippen.

| Danach | Was passiert |
|---|---|
| **Sofort fertig** | Karte genügt. |
| **Irgendeine Geheimzahl** | Vier beliebige Ziffern. Gut für Kinder, die noch keine Zahl behalten. |
| **Eigene Geheimzahl** | Nur die Zahl der Karte gilt. Ohne eigene Zahl gilt `1234`. |
| **Unterschrift** | Mit dem Finger unterschreiben. Die Unterschrift steht auf dem PDF-Bon. |

---

## Der Eltern-Bereich

<img src="images/eltern-anmelden.webp" alt="Anmeldung mit PIN" width="260">

`http://<adresse>/admin` öffnen und die PIN eingeben. Voreingestellt ist `1234`.

Es gibt vier Seiten: **Produkte**, **Karten**, **Einkäufe** und **Einstellungen**. Was du speicherst, sehen Kasse und Terminal sofort. Verlässt du eine Seite mit ungespeicherten Eingaben, fragt die App nach. **Abmelden** steht ganz unten in den Einstellungen.

Nach fünf falschen PINs ist die Anmeldung für alle eine Minute gesperrt.

> Der Server gehört nur ins eigene WLAN, nicht ins Internet.

---

## Produkte und Fächer

| Übersicht | Sortieren | Produkt | Fach |
|---|---|---|---|
| ![Produkte nach Fächern](images/eltern-produkte.webp) | ![Pfeile zum Sortieren](images/eltern-sortieren.webp) | ![Produkt bearbeiten](images/eltern-produkt.webp) | ![Fach bearbeiten](images/eltern-fach.webp) |

### Produkt anlegen oder ändern

Im Fach auf **+** tippen oder ein Produkt antippen.

| Feld | Bedeutung |
|---|---|
| Foto | siehe [Fotos](#fotos) |
| Name | bis 100 Zeichen. Steht auf dem Bon, am Regal nur auf Wunsch |
| Preis | zum Beispiel `1,50` |
| Fach | in welchem Fach die Ware liegt |
| Im Regal zeigen | aus: Das Produkt verschwindet von der Kasse, bleibt aber gespeichert |
| Bild ohne Foto | Emoji, das ohne Foto erscheint. Es lässt sich auch ein eigenes eintippen |
| Scannen | Strichcode einer echten Packung oder NFC-Tag, siehe [Scanner](#scanner) |

Wechselt ein Produkt das Fach, steht es dort am Ende.

**Produkt löschen** steht unter dem Formular. Alte Bons behalten Name und Preis.

### Fächer

**Bearbeiten** neben dem Namen des Fachs. Ein Fach hat Name, Foto oder Emoji und eine Farbe: acht zur Auswahl oder mit **+** eine eigene. Neue Fächer legst du unten auf der Seite an.

- **An der Kasse zeigen** aus: Das Fach verschwindet mit allen Produkten von der Kasse.
- Löschen geht erst, wenn das Fach leer ist.

### Reihenfolge

Oben auf **Sortieren** tippen, mit den Pfeilen verschieben, dann **Fertig**.

> **Restaurant oder Eisdiele statt Supermarkt?** Laden umbenennen, Fächer wie „Pizza“ und „Getränke“ anlegen, Gerichte als Produkte mit Foto eintragen.

---

## Fotos

<img src="images/eltern-foto.webp" alt="Foto mit entferntem Hintergrund und Regler" width="300">

1. Produkt auf ein **buntes Blatt Papier** legen, das sich farblich deutlich abhebt.
2. Gleichmäßiges Licht, wenig Schatten, das Produkt ganz im Bild.
3. Auf **Foto hinzufügen** tippen. Der Hintergrund verschwindet von selbst.
4. Fehlt etwas vom Produkt, den Regler nach links schieben. Ist noch Hintergrund da, nach rechts. Ganz links bleibt das Foto, wie es ist.
5. **Speichern**.

| Gelingt gut | Gelingt schlecht |
|---|---|
| Banane auf blauem Papier | Ei auf weißem Teller |
| Milchpackung auf rotem Papier | Brot auf einem Holztisch |

- Bilder mit durchsichtigem Hintergrund bleiben unverändert, zum Beispiel ein in der iPhone-Fotos-App ausgeschnittenes Motiv.
- Auch Fächer und Kundenkarten können ein Foto haben. Bei Kundenkarten bleibt der Hintergrund.
- **Foto entfernen** und speichern: Das Emoji erscheint wieder.
- Erlaubt sind JPEG, PNG und WebP bis 16 MB. Die App dreht sie richtig und verkleinert sie auf höchstens 800 Pixel.
- Das Freistellen passiert im Browser. Das Foto geht nur an deinen eigenen Server.

---

## Kundenkarten

| Übersicht | Karte bearbeiten |
|---|---|
| ![Kundenkarten](images/eltern-karten.webp) | ![Karte bearbeiten](images/eltern-karte.webp) |

Auf **+** tippen, Name und am besten ein Foto eintragen, speichern. Damit lässt sich die Karte schon antippen, sobald eine [Bezahlart](#bezahlarten) mit Karte gewählt ist. Ohne Foto zeigt sie das Emoji aus dem Namen, zum Beispiel bei „Oma 👵“, sonst den ersten Buchstaben.

**Mit echter NFC-Karte:** Auf **Einlesen** tippen und die Karte an das Terminal-Handy halten. Das Terminal zeigt dabei ein Plus:

<img src="images/terminal-einlesen.webp" alt="Terminal wartet auf eine neue Karte" width="220">

Während an der Kasse bezahlt wird, geht das Einlesen nicht. Jede Karte lässt sich nur einmal vergeben. Hast du den Eltern-Bereich über HTTPS auf einem Android-Handy mit NFC offen, kannst du die Karte auch an dieses Handy halten.

- **Geheimzahl**: vier Ziffern, gilt nur bei „Eigene Geheimzahl“.
- **Karte funktioniert** aus: Die Karte wird abgelehnt und steht nicht mehr zum Antippen da.
- **Karte löschen**: Die Einkäufe bleiben, der Kunde heißt dort dann „Gast“.
- „Lena“ und „Papa“ sind Beispiele und lassen sich ändern oder löschen. Sind gar keine Karten mehr da, legt der nächste Start die beiden wieder an.

---

## Einkäufe und Bons

| Einkäufe | Kassenbon |
|---|---|
| ![Statistik und Liste der Kassenbons](images/eltern-einkaeufe.webp) | ![Kassenbon mit Unterschrift](images/bon.webp) |

- Die Seite zeigt Umsatz, die letzten sieben Spieltage, Beliebtes, Stammkunden und die letzten 50 Bons.
- Ein Bon öffnet sich beim Antippen. **Drucken oder als PDF speichern** geht mit jedem Drucker, den dein Gerät kennt.
- Der QR-Code auf dem Bon öffnet ihn am Handy, solange es im selben WLAN ist.
- **Löschen** entfernt einen Bon, **Alle Einkäufe löschen** setzt die Statistik zurück. Beides ist endgültig.

---

## Alle Einstellungen

Änderungen speichern sich selbst, oben erscheint kurz „Gespeichert“. Textfelder speichern, sobald du woanders hintippst. Nur Eltern-PIN, Kassenbon und HTTPS haben einen eigenen Knopf.

Alles wirkt sofort an Kasse und Terminal, nur die HTTPS-Verbindung braucht einen Neustart.

### Laden

<img src="images/einstellungen-laden.webp" alt="Einstellungen für den Laden" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Name** | bis 60 Zeichen | Kinder-Supermarkt | auf dem Bon, im Eltern-Bereich und im Titel |
| **Farbe der Markise** | neun Farben oder eine eigene | Rot | Markise an Kasse, Terminal und im Eltern-Bereich |
| **Währung** | bis 8 Zeichen, auch leer | € | hinter dem Preis am Terminal, auf dem Bon und bei den Einkäufen. „Taler“ und „Muscheln“ gehen auch |
| **Preise am Regal** | An, Aus | An | Preisschilder an der Kasse |
| **Namen am Regal** | An, Aus | Aus | Produktnamen an der Kasse, für Kinder, die schon lesen |
| **Plätze im Regal** | 4, 6, 8, 10, 12, 14, 16, 18, 20 | 12 | Jedes Fach zeigt gleich viele Plätze, auch wenn einige leer sind. Weniger Plätze sind größer. Der Rest kommt über den Pfeil |
| **Töne** | Normal, Leise, Aus | Normal | Töne an Kasse und Terminal |
| **Bildschirm bleibt an** | 10 min, 30 min, 1 Stunde, immer | 10 min | so lange nach der letzten Berührung oder Zahlung. Der Browser erlaubt das nur über [HTTPS](#https), sonst gilt die Einstellung des Geräts |

So sieht die Kasse mit eigener Farbe, Namen und vier Plätzen aus:

![Kasse mit lila Markise, Namen und Pfeil](images/kasse-angepasst.webp)

### Bezahlen

<img src="images/einstellungen-bezahlen.webp" alt="Einstellungen zum Bezahlen" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **So wird bezahlt** | Ohne Karte, Karte antippen, Karte ans Handy halten | Ohne Karte | siehe [Bezahlarten](#bezahlarten) |
| **Danach** | Sofort fertig, Irgendeine Geheimzahl, Eigene Geheimzahl, Unterschrift | Sofort fertig | erscheint nur bei einer Bezahlart mit Karte |
| **Grüner Haken bleibt** | 3 s, 6 s, 10 s, 20 s | 6 s | an Kasse und Terminal. Antippen schließt ihn an der Kasse früher |

### Eltern-PIN

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Neue PIN** | 4 bis 8 Ziffern | 1234 | Anmeldung im Eltern-Bereich |

### Technik: Scanner

<img src="images/technik-scanner.webp" alt="Scanner einrichten und testen" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Scanner an der Kasse** | Aus, Kabel, Funk-Stecker, Bluetooth | Aus | schaltet ihn ein und zeigt die passende Anleitung, siehe [Scanner](#scanner) |
| **Gleiche Ware nochmal** | sofort, nach 1 s, nach 2 s | nach 1 s | so lange zählt derselbe Code nicht noch einmal |
| **Unbekannter Code** | Fehlerton, Nichts tun | Fehlerton | wenn kein Produkt zu dem Code gehört |
| **NFC am Terminal-Handy** | An, Aus | Aus | siehe [Scannen mit NFC](#scannen-mit-nfc) |

### Produkte: Aufkleber

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Code** | QR-Code, Strichcode | QR-Code | einfache Scanner lesen nur Strichcodes |
| **Größe** | Klein, Mittel, Groß | Mittel | QR-Code 20, 28 oder 40 mm breit, Strichcode 32, 40 oder 56 mm |
| **Unter dem Bild** | Nichts, Name, Name und Preis | Name | Text auf dem Aufkleber |

Siehe [Aufkleber](#aufkleber). Die Auswahl wird sofort gespeichert.

### Technik: Terminal-Handy

<img src="images/technik-terminal.webp" alt="Einstellungen für das Terminal" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Terminal öffnen** | QR-Code | | mit dem Handy scannen, dann ist es das Terminal |
| **Im Leerlauf dunkel nach** | 15 s, 30 s, 1 min, 2 min, 5 min, nie | 30 s | schwarzes Bild mit Mond, nicht während einer Zahlung |

### Technik: Bondrucker

<img src="images/technik-printer.webp" alt="Einstellungen für den Drucker" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **USB-Drucker** | An, Aus | Aus | schaltet den Druck ein, siehe [Bondrucker](#bondrucker) |
| **Nach dem Bezahlen** | Immer drucken, Druck-Knopf zeigen, Nur PDF | Immer drucken | wann gedruckt wird |
| **Papierbreite** | 58 mm, 80 mm | 58 mm | Breite von gedrucktem Bon und PDF |
| **Höchstens Bons pro Stunde** | 1 bis 500 | 20 | Schutz für die Papierrolle |
| **Gerätepfad** | beginnt mit `/` | `/dev/usb/lp0` | wo der Server den Drucker findet |

### Technik: Kassenbon gestalten

![Baukasten für den Kassenbon mit Vorschau](images/technik-bon.webp)

Der Bon besteht aus Blöcken. Rechts siehst du sofort das Ergebnis.

- **Auge** blendet einen Block aus, **Pfeile** oder Ziehen verschieben ihn, das **Zahnrad** öffnet seine Optionen, der **Papierkorb** entfernt ihn.
- Unten kommen neue Blöcke dazu. „Einkauf und Summe“ lässt sich nur ausblenden.
- **Muster-Bon** zeigt den zuletzt gespeicherten Bon. **Zurücksetzen** holt den ursprünglichen Aufbau zurück, gültig nach dem Speichern.

| Block | Optionen |
|---|---|
| Ladenname | Zeichen links und rechts (nur PDF), Ausrichtung |
| Text | Text, Ausrichtung |
| Linie | gestrichelt, durchgezogen oder nur Abstand |
| Nummer und Datum | Bon-Nummer, Datum und Uhrzeit einzeln an oder aus |
| Kunde | keine |
| Einkauf und Summe | Wort vor der Summe |
| Unterschrift | Überschrift |
| QR-Code | Text darunter |

Thermodrucker können keine Emojis drucken. Sie fehlen auf dem gedruckten Bon, im PDF sind sie da.

### Technik: HTTPS

<img src="images/technik-https.webp" alt="Einstellungen für HTTPS" width="320">

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Verbindung** | HTTP, HTTPS | HTTP | gilt nach einem Neustart, siehe [HTTPS](#https) |
| **Adresse des Servers** | `http://…`, `https://…` oder leer | leer | steht im QR-Code auf dem Bon. Leer: die Adresse, unter der die Kasse gerade geöffnet ist |
| Zertifikat, Privater Schlüssel, Zertifikatskette | Dateien | keine | Zertifikat und Schlüssel immer zusammen hochladen. Die Kette nur, wenn eine Zwischenstelle das Zertifikat ausgestellt hat |

Ist ein Zertifikat da, steht darunter, für welche Adressen und bis wann es gilt. Eine leere Adresse füllt die App dann mit dem Namen aus dem Zertifikat.

### Technik: Sicherung

Alles in einer Datei sichern und zurückholen, siehe [Sichern und wiederherstellen](#sichern-und-wiederherstellen).

### Technik: Simulator

| Einstellung | Werte | Voreingestellt | Wirkung |
|---|---|---|---|
| **Simulator an Kasse und Terminal** | An, Aus | Aus | siehe [Simulator](#simulator) |

---

## Scanner

Ware scannen, es piept, und sie liegt auf dem Kassenband. Antippen geht weiterhin. Der Scanner wird mit dem **Kassen-Tablet** verbunden und braucht kein HTTPS.

### Welcher Scanner passt?

- **„2D“ oder „QR“**: liest QR-Codes und Strichcodes. Geräte mit „1D“ lesen nur Strichcodes, das geht auch.
- **„HID“ oder „Tastatur-Modus“**: Er meldet sich am Tablet wie eine Tastatur. Prüfe vor dem Kauf, ob er zu deinem Tablet passt.
- **LED statt Laser** als Ziellicht, weil Kinder auch mal ins Licht schauen.

| Verbindung | Vorteil | Nachteil |
|---|---|---|
| **Kabel** | einstecken, fertig, kein Akku | belegt die Ladebuchse, oft mit USB-C-Adapter (OTG) |
| **Funk-Stecker** | ohne Kabel und ohne Koppeln | belegt die Ladebuchse, Akku laden |
| **Bluetooth** | Buchse bleibt frei | einmal koppeln, Akku laden |

### Verbinden

Im Eltern-Bereich **Einstellungen → Technik → Scanner** öffnen und die Verbindung antippen. Die passende Anleitung erscheint darunter.

**Kabel oder Funk-Stecker:** Einschalten und ins Kassen-Tablet stecken.

**Bluetooth koppeln:**

1. Scanner laden und einschalten.
2. Im Heft des Scanners den Code für „Bluetooth HID“ oder „Bluetooth-Tastatur“ suchen und scannen. Bei manchen reicht es, die Scan-Taste etwa 10 Sekunden zu halten. Meist blinkt er dann blau.
3. Am Kassen-Tablet die Bluetooth-Einstellungen öffnen, den Scanner antippen und koppeln.
4. Zeigt das Tablet eine Zahl, die am Scanner einzugeben ist: Im Heft stehen dafür Codes für die Ziffern.

Das ist nur einmal nötig. Danach verbindet er sich beim Einschalten von selbst. Koppeln kann nur das Tablet, nicht die Kasse im Browser.

**Beispiel: Eyoyo EY-015P.** Andere kleine Eyoyo-Modelle gehen meist ähnlich, es gilt das Heft im Karton. Laut [Anleitung des Herstellers](https://m.media-amazon.com/images/I/C1iPRVYduUL.pdf) (französisch):

- **Einschalten:** Scan-Taste 2 Sekunden halten.
- **Koppeln:** Scan-Taste 8 bis 10 Sekunden halten, bis es piept und blau blinkt. Am Tablet **EY-015P** antippen. Leuchtet er dauerhaft blau, ist er verbunden. „Bluetooth HID“ und „Enter“ sind schon voreingestellt.
- **Kabel:** Mit dem Ladekabel scannt er auch, vorgesehen ist das für Computer. Am Tablet mit Adapter ausprobieren.
- **Bildschirmtastatur am iPad:** Scan-Taste zweimal schnell drücken.
- **Schläft zu früh ein:** Code „Ne Jamais Dormir“ (nie schlafen) oder eine längere Zeit scannen (in dieser Anleitung Seite 28).
- **Etwas verstellt:** Code „Restaurer Valeurs par Défaut“ (zurücksetzen) scannen (Seite 15).

**Testen:** Kasse am Tablet öffnen und den Code auf der Einstellungsseite oder eine Packung scannen. Sobald etwas ankommt, wird das Feld grün und nennt das Produkt oder den Code. Fertig.

### Echte Packungen

Leere Packungen aus der Küche gehen mit ihrem eigenen Strichcode:

1. Produkt öffnen, **Scannen** aufklappen, auf **Einlesen** tippen.
2. Packung an der Kasse scannen.
3. **Speichern**.

Der Scanner kann dafür auch an dem Gerät hängen, auf dem du das Produkt offen hast. Dann einfach scannen, ohne „Einlesen“.

Ein Produkt kann einen Strichcode oder einen NFC-Tag haben. Sein eigener [Aufkleber](#aufkleber) gilt immer zusätzlich.

### Gut zu wissen

- Während des Bezahlens zählt kein Scan. Beim grünen Haken schon: Er schließt sich, und der nächste Einkauf beginnt.
- Ausgeblendete Produkte gelten beim Scannen als unbekannt.
- **Tastatur fehlt am Tablet?** Solange der Scanner verbunden ist, blenden viele Tablets die Bildschirmtastatur aus. Den Eltern-Bereich dann am Handy öffnen oder den Scanner kurz ausschalten. Am iPad holt oft ein schneller Doppeldruck auf die Scan-Taste sie zurück. Android hat dafür oft einen Schalter bei der „physischen Tastatur“.
- **Akku leer?** Die Kasse merkt nicht, ob der Scanner verbunden ist. Antippen geht immer.

### Scannen mit NFC

<img src="images/terminal-scanner.webp" alt="Terminal zeigt die gescannte Banane" width="220">

Ohne Scanner geht es auch mit dem Terminal-Handy: Ware mit NFC-Tag ans Handy halten. Du brauchst Android mit Chrome, [HTTPS](#https) und NFC-Aufkleber.

1. **Einstellungen → Technik → Scanner → NFC am Terminal-Handy** auf An.
2. Produkt öffnen, **Scannen** aufklappen, auf **Einlesen** tippen, Tag ans Terminal-Handy halten, speichern.

Während einer Zahlung liest das Terminal nur Kundenkarten.

---

## Aufkleber

![Aufkleber mit Bild, QR-Code und Name](images/eltern-aufkleber.webp)

Jedes Produkt hat von selbst einen Code. Du musst ihn nur drucken und aufkleben.

1. Unter **Produkte** ganz unten auf **Aufkleber zum Scannen drucken** tippen.
2. Aussehen wählen. Mit **−** und **+** stellst du ein, wie viele du von jedem brauchst. **Keine** setzt alle auf 0, **Alle** auf 1. Mehr als 50 von einem gehen nicht auf einmal.
3. **Drucken** und ausschneiden. Im Druckfenster A4 und 100 % wählen.

Für ein einzelnes Produkt: Produkt öffnen, **Scannen**, **Aufkleber drucken**.

- Ausgeblendete Produkte fehlen in der Übersicht. Einzeln lassen sich ihre Aufkleber drucken.
- Am besten auf mattem Papier. Klebefilm darüber kann spiegeln.
- Neuer Name, Preis oder neues Foto: Alte Aufkleber gelten weiter, nur der Aufdruck ist alt.
- Nach dem [Wiederherstellen einer Sicherung](#sichern-und-wiederherstellen) gelten die Aufkleber weiter.
- Produkt gelöscht? Aufkleber wegwerfen. Ein neues Produkt kann seine Nummer bekommen.

---

## Bondrucker

Vorgesehen sind USB-Thermodrucker mit ESC/POS, zum Beispiel von Epson. Ohne Drucker gibt es jeden Bon als PDF.

1. Drucker am Server anschließen und den Pfad nachsehen:

   ```bash
   ls -l /dev/usb/lp*
   ```

2. In `docker-compose.yml` unter `web` freigeben:

   ```yaml
       devices:
         - "/dev/usb/lp0:/dev/usb/lp0"
   ```

3. Neu starten:

   ```bash
   docker compose up -d
   ```

4. Unter **Einstellungen → Technik → Bondrucker** den USB-Drucker einschalten und die Papierbreite wählen.

Der Bon kommt nach jedem Einkauf von selbst, höchstens 20 pro Stunde. Beides lässt sich dort ändern. Klappt der Druck nicht, zeigt die Kasse das nicht an, den Bon gibt es dann unter **Einkäufe** als PDF.

Bei „Druck-Knopf zeigen“ erscheint der Knopf nach dem Bezahlen groß unter dem Haken. Er ist so lange da wie der Haken. Grün heißt gedruckt, Rot heißt: nicht geklappt. Nochmal tippen versucht es erneut, sonst siehe [unten](#wenn-etwas-nicht-klappt).

<img src="images/kasse-bon.webp" alt="Grüner Haken mit großem Druck-Knopf darunter" width="500">

Zum Unterschreiben lässt der gedruckte Bon eine Zeile frei.

---

## HTTPS

Android liest NFC-Karten nur über eine verschlüsselte Verbindung. Auch „Bildschirm bleibt an“ braucht sie. Für alles andere reicht HTTP.

1. Zertifikat erstellen und auf den Geräten installieren: [HTTPS_SETUP.md](HTTPS_SETUP.md).
2. Unter **Einstellungen → Technik → HTTPS** Zertifikat und Schlüssel hochladen. HTTPS ist damit eingeschaltet.
3. Neu starten:

   ```bash
   docker compose restart
   ```

4. Am Terminal-Handy `https://<adresse>/terminal` öffnen, **NFC einschalten** antippen und erlauben.

**Zertifikat löschen** schaltet nach einem Neustart zurück auf HTTP.

---

## Simulator

![Kasse mit geöffnetem Simulator](images/simulator.webp)

Testet Karten, Geheimzahl und Terminal ohne NFC. Karten und Geheimzahl wirken nur mit einer [Bezahlart](#bezahlarten) mit Karte. Einschalten unter **Einstellungen → Technik → Simulator**, vor dem Spielen wieder ausschalten. Was jeder Knopf tut, steht in [DEV_MODE.md](DEV_MODE.md).

---

## Fremde Lesegeräte

Andere Geräte melden eine Karte über eine Adresse, zum Beispiel iOS-Kurzbefehle, Home Assistant oder ein PN532-Leser:

```bash
curl "http://<adresse>/api/nfc_tap?uid=04:A1:B2:C3"
```

Das wirkt genauso, als hieltest du die Karte ans Terminal. In der Antwort steht unter `result`, was passiert ist:

| `result` | Bedeutung |
|---|---|
| `paid` | bezahlt |
| `needs_pin`, `needs_signature` | am Terminal geht es weiter |
| `product_scanned` | Produkt liegt auf dem Band („NFC am Terminal-Handy“ an) |
| `captured` | Karte wurde im Eltern-Bereich eingelesen |
| `rejected` | Karte unbekannt oder ausgeschaltet |
| `ignored` | gerade nichts zu tun |

Diese Adresse braucht keine Anmeldung. Weitere Adressen stehen in der [README](../README.md#-rest-api).

---

## Sichern und wiederherstellen

<img src="images/technik-sicherung.webp" alt="Sicherung herunterladen und wiederherstellen" width="320">

Unter **Einstellungen → Technik → Sicherung**. Die Sicherung ist eine einzelne ZIP-Datei auf deinem Handy oder Computer.

**Sichern:** Auf **Sicherung herunterladen** tippen. Am besten nach jedem größeren Umbau und vor jeder Aktualisierung. Ist die letzte Sicherung älter als 30 Tage, erinnert dich die Seite **Produkte** daran.

**Wiederherstellen:** ZIP-Datei auswählen, auf **Wiederherstellen** tippen und bestätigen. Kasse und Terminal zeigen den alten Stand sofort. Das geht auch auf einem neuen Raspberry Pi.

| In der Datei | Nicht in der Datei |
|---|---|
| Produkte, Fächer und Fotos | Eltern-PIN |
| Kundenkarten mit Geheimzahl | Zertifikat, HTTPS und Adresse des Servers |
| Einkäufe und Unterschriften | Schlüssel für die Anmeldung |
| alle übrigen Einstellungen | Werte aus der `.env` |

- Was nicht in der Datei steht, bleibt beim Wiederherstellen so, wie es gerade ist. Auf einem neuen Gerät gilt also die PIN, mit der du dich dort angemeldet hast.
- **Falsche Datei erwischt?** Der Stand vor dem letzten Wiederherstellen steht darunter zum Herunterladen. Damit kommst du zurück.
- Ist die Datei beschädigt oder keine Sicherung, wird nichts geändert.
- Die ZIP-Datei enthält Fotos und Namen, also nicht öffentlich ablegen. Sie darf höchstens 500 MB groß sein.

> `docker compose down -v` löscht die Datenbank. Ohne `-v` bleibt sie erhalten.

### Version 1 sichern

Version 1 hat diese Seite noch nicht. Vor dem Umstieg im Projektordner:

```bash
mkdir -p sicherung && docker compose stop
```

```bash
docker cp supermarket_web:/app_root/app/data sicherung/data
```

```bash
cp -R app/static/images sicherung/
```

```bash
docker compose start
```

**Zurückspielen.** Das ersetzt den jetzigen Stand und geht auch mit Version 2. Fehlen beim Kopieren der Fotos Rechte, `sudo` davorsetzen:

```bash
docker compose stop
```

```bash
docker cp sicherung/data/. supermarket_web:/app_root/app/data
```

```bash
cp -R sicherung/images/. app/static/images/
```

```bash
docker compose start
```

Dieser Ordner enthält auch private Schlüssel, also nicht weitergeben. Unter **Sicherung wiederherstellen** lässt er sich nicht hochladen.

---

## Ein- und Ausschalten

Kasse und Terminal brauchst du nicht herunterfahren, Bildschirm aus genügt.

**Raspberry Pi ausschalten:** Nicht einfach den Stecker ziehen, das kann die Speicherkarte beschädigen. Erst diesen Befehl, dann kurz warten:

```bash
sudo poweroff
```

**Einschalten:** Strom anschließen. Der Supermarkt startet von selbst, Kasse und Terminal verbinden sich wieder.

**Neu starten**, zum Beispiel nach einer Änderung bei HTTPS, im Projektordner:

```bash
docker compose restart
```

---

## Aktualisieren

Vorher [sichern](#sichern-und-wiederherstellen), dann:

```bash
git pull
```

> **Version 2 liegt noch nicht in `main`.** Bis dahin statt `git pull` diesen Befehl nehmen, danach reicht wieder `git pull`:
>
> ```bash
> git fetch && git switch version-2 && git pull
> ```

Meldet Git Änderungen an `docker-compose.yml`, zum Beispiel wegen des Druckers: vorher `git stash`, danach `git stash pop`.

```bash
docker compose up -d --build
```

Danach Kasse und Terminal einmal neu laden, sonst läuft dort noch die alte Version.

**Von Version 1 auf 2:** Produkte, Karten, Einkäufe, Fotos und Einstellungen bleiben. Die Datenbank wird beim ersten Start ergänzt, Version 1 kann sie danach weiter benutzen. Drei Dinge prüfen:

- Der Simulator bleibt an, wenn der Entwicklermodus an war. Ausschalten unter **Einstellungen → Technik → Simulator**.
- Voreingestellt ist jetzt „Ohne Karte“. Hast du die Bezahlart nie gewählt, stelle sie unter **Einstellungen → Bezahlen** ein.
- Der alte Modus „Hardware“ hatte nie eine Funktion und wird zu „Karte ans Handy halten“.

---

## Werte in der `.env`

Diese Werte braucht der Server, bevor er die Datenbank lesen kann. Deshalb stehen sie nicht im Eltern-Bereich. Nach einer Änderung `docker compose up -d` ausführen.

| Wert | Voreingestellt | Bedeutung |
|---|---|---|
| `FLASK_SECRET_KEY` | wird beim ersten Start erzeugt | schützt die Anmeldung. Du musst nichts eintragen |
| `HTTP_PORT` | `80` | Port nach außen |
| `HTTPS_PORT` | `443` | Port nach außen. Die Weiterleitung von HTTP auf HTTPS geht nur mit `443` |
| `TZ` | `Europe/Berlin` | Zeitzone für Bons und Statistik |
| `DATABASE_URL`, `UPLOAD_FOLDER`, `DATA_FOLDER` | im Projekt | Speicherorte, nur für [Tests ohne Docker](DEV_MODE.md#lokal-starten) ändern |
| `FLASK_DEBUG` | `false` | nur zum Programmieren, nie beim Spielen |

`SHOP_NAME`, `ADMIN_PIN`, `PRINTER_DEVICE` und `DEV_MODE` gelten nur beim allerersten Start. Danach zählt der Eltern-Bereich.

**Fest eingebaut** sind technische Grenzen: fünf PIN-Versuche, 99 Stück je Produkt, 16 MB je Foto, 800 Pixel Bildgröße, 50 Bons in der Liste.

---

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Kasse oder Terminal zeigt ein Verbindungssymbol | Server oder WLAN ist weg. Die Seite verbindet sich von selbst wieder. |
| Terminal zeigt Karten zum Antippen statt „halten“ | Adresse muss mit `https://` beginnen, Handy muss Android mit Chrome und eingeschaltetem NFC sein. **NFC einschalten** antippen. |
| „NFC einschalten“ kommt immer wieder | In den Chrome-Einstellungen der Seite NFC erlauben. |
| „Zu oft falsch“ beim Anmelden | Eine Minute warten. Ein Neustart hebt die Sperre auch auf. |
| Karte mit rotem Kreuz beim Bezahlen | Karte ist nicht angelegt oder ausgeschaltet. Unter **Karten** nachsehen. |
| Kasse zeigt nur ein Handy und es geht nicht weiter | Sie wartet auf das Terminal. Öffnen über den Code unter **Einstellungen → Bezahlen**, oder dort „Ohne Karte“ wählen. |
| „Noch keine Karten“ am Terminal | Im Eltern-Bereich unter **Karten** eine anlegen. |
| Scanner piept, aber nichts landet auf dem Band | **Einstellungen → Technik → Scanner** öffnen, Verbindung wählen und testen. Kasse muss im Vordergrund sein, einmal auf den Bildschirm tippen. Nach einer Aktualisierung die Kasse neu laden. |
| Test zeigt Buchstaben oder falsche Zeichen | Im Heft des Scanners den Code für das deutsche oder US-Tastatur-Layout scannen, danach echte Packungen neu einlesen. |
| Scanner lässt sich nicht koppeln | Er merkt sich oft das alte Gerät: Kopplung dort löschen, im Heft den Code zum Zurücksetzen scannen, neu koppeln. |
| Scanner reagiert erst beim zweiten Mal | Er war eingeschlafen. Die Schlafzeit steht oft im Heft und lässt sich verlängern. |
| Bildschirmtastatur am Tablet fehlt | Der Scanner gilt als Tastatur, siehe [Gut zu wissen](#gut-zu-wissen). |
| Scanner macht nur den Fehlerton | Kein Produkt gehört zu dem Code, oder es ist ausgeblendet. Packung [einlesen](#echte-packungen). |
| „Dieser Tag oder Code gehört schon zu …“ | Dort zuerst das Feld unter **Scannen** leeren und speichern, dann hier nochmal. |
| „An der Kasse wird gerade bezahlt“ beim Einlesen | Zahlung beenden oder mit dem roten Kreuz abbrechen, dann nochmal **Einlesen**. |
| Fach fehlt an der Kasse | Es ist leer, alle Produkte sind ausgeblendet oder „An der Kasse zeigen“ ist aus. |
| Kein Ton | Einmal auf den Bildschirm tippen, Browser erlauben Töne erst danach. Sonst Lautstärke und **Töne** prüfen. |
| Bildschirm geht aus | „Bildschirm bleibt an“ braucht HTTPS oder die App für [Android](android.md) oder [iOS](ios.md). Sonst die Zeit in den Einstellungen des Geräts erhöhen. |
| QR-Code öffnet nichts | **Adresse des Servers** eintragen. `localhost` geht nur auf dem Server selbst. |
| Drucker druckt nicht | Eingeschaltet unter **Bondrucker**? Gerätepfad richtig und in `docker-compose.yml` freigegeben? Papier drin? Grenze pro Stunde erreicht? |
| Druck-Knopf wird rot | Der Bon kam nicht aus dem Drucker, siehe die Zeile darüber. Unter **Einkäufe** gibt es ihn als PDF. |
| „Fast alles ist weg“ oder „Hintergrund nicht erkannt“ beim Foto | Regler verschieben, sonst auf buntem Papier neu fotografieren. |
| „Die Datei ist zu groß“ | Fotos dürfen 16 MB haben, Sicherungen 500 MB. |
| Foto lässt sich nicht lesen | Als JPEG oder PNG speichern. iPhone: Einstellungen → Kamera → Formate → Maximale Kompatibilität. |
| „Das ist keine Sicherung“ | Die ZIP-Datei so nehmen, wie sie heruntergeladen wurde. Nicht entpacken und neu packen. |
| „Der private Schlüssel gehört nicht zu diesem Zertifikat“ | Zertifikat und Schlüssel müssen zusammen erstellt worden sein. |
| Browser warnt vor der Verbindung | Das Zertifikat fehlt auf dem Gerät, ist abgelaufen oder gilt für eine andere Adresse. Unter **Technik → HTTPS** steht, wofür und wie lange es gilt. |
| Seite nach HTTPS nicht erreichbar | Zertifikat und Namen prüfen: [HTTPS_SETUP.md](HTTPS_SETUP.md). |

**Eltern-PIN vergessen?** Dieser Befehl setzt sie auf `1234` zurück:

```bash
docker compose exec web python -c "from app import create_app; from app.settings import set_setting; create_app().app_context().push(); set_setting('admin_pin', '1234')"
```

**Meldungen des Servers ansehen:**

```bash
docker compose logs --tail 50 web
```
