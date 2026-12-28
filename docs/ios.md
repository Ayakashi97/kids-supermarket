# iOS-App

Kasse oder Terminal als App für iPad und iPhone, nach dem Vorbild der [Android-App](android.md): findet den Server von selbst und läuft im Vollbild. Der Laden selbst kommt weiter vom [Server](setup.md), die App ist nur sein Fenster.

**⬇️ [App herunterladen (IPA)](https://github.com/Ayakashi97/kids-supermarket/releases/latest/download/kinder-supermarkt.ipa)**, für iOS und iPadOS 17 oder neuer.

> Die Datei ist **nicht signiert**. Zum Installieren muss sie mit der eigenen Apple-ID unterschrieben werden, zum Beispiel mit AltStore oder Sideloadly, oder du [baust sie mit Xcode](#selbst-bauen). Mit einer kostenlosen Apple-ID gilt das jeweils sieben Tage, danach neu unterschreiben. Die Einstellungen der App bleiben dabei erhalten.

Ohne App geht es auch: Seite in Safari öffnen, **Teilen → Zum Home-Bildschirm**, siehe [Handbuch](handbuch.md#als-app-im-vollbild).

## Einrichten

Das Gerät muss im selben WLAN sein wie der Server. Beim ersten Start fragt iOS, ob die App **Geräte im lokalen Netzwerk** finden darf. Bitte **Erlauben**, sonst findet sie den Laden nicht.

| 1. Laden wählen | 2. Kasse oder Terminal | 3. PIN festlegen |
|---|---|---|
| ![Gefundener Laden als grüne Taste, darunter ein Feld für die Adresse](images/ios-server.webp) | ![Auswahl zwischen Kasse und Terminal](images/ios-rolle.webp) | ![Zahlenfeld für die PIN der App](images/ios-pin.webp) |
| Gefundene Läden antippen. Sonst die Adresse eingeben, bei einem anderen Port mit Port: `192.168.1.50:8080`. | iPad meist Kasse, iPhone meist Terminal. | Vier Ziffern, nur für diese App. Die Eltern-PIN am Server ist eine andere. |

Server und Rolle merkt sich die App. Beim nächsten Mal öffnet sie direkt den Laden. Bekommt der Server eine neue Adresse, findet sie ihn wieder.

![Kasse in der App im Vollbild](images/ios-kasse.webp)

Ein **Scanner** ist keine eigene Rolle: Er wird mit dem Kassen-iPad verbunden und am Server unter **Einstellungen → Technik → Scanner** eingeschaltet, siehe [Scanner](handbuch.md#scanner).

## Kinder in der App halten

Eine App darf iPad und iPhone nicht selbst sperren. Das macht iOS mit dem **Geführten Zugriff**:

1. **Einstellungen → Bedienungshilfen → Geführter Zugriff** einschalten und unter **Codeeinstellungen** einen Code festlegen.
2. Im Laden die obere Taste (oder die Home-Taste) **dreimal schnell drücken** und **Starten** antippen.
3. Zum Beenden wieder dreimal drücken und den Code eingeben.

Geht der Bildschirm dabei aus, beim Geführten Zugriff die **Automatische Sperre** auf „Nie“ stellen. Ohne Geführten Zugriff führt Wischen vom unteren Rand hinaus, in der App braucht es dafür zwei Versuche.

## Eltern-Menü

**Drei Sekunden oben links auf die Markise drücken**, dann die PIN der App eingeben.

<img src="images/ios-menue.webp" alt="Eltern-Menü der App" width="500">

| Taste | Wirkung |
|---|---|
| **Zurück zum Laden** | weiterspielen |
| **Anderer Server** | neu suchen oder Adresse eingeben |
| **Kasse oder Terminal** | Gerät für etwas anderes benutzen |
| **Kind in der App halten** | Anleitung zum Geführten Zugriff, zeigt auch, ob er läuft |
| **PIN ändern** | neue PIN für diese App |

Nach fünf falschen PINs ist eine Minute Pause. Nach einer Minute ohne Auswahl geht es zurück zum Laden.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Kein Laden gefunden | Läuft der Server? Selbes WLAN, nicht das Gäste-WLAN? Darf die App ins lokale Netzwerk (**Einstellungen → Datenschutz & Sicherheit → Lokales Netzwerk**)? Sonst Adresse eingeben. |
| „Der Laden ist gerade zu“ | Der Server antwortet nicht. Die App versucht es von allein weiter und sucht auch nach einer neuen Adresse. |
| App öffnet sich nicht mehr | Die Unterschrift ist abgelaufen. App neu signieren und darüber installieren. |
| Eltern-Menü öffnet sich nicht | Oben links in der Ecke drücken und drei Sekunden halten. Das Menü gibt es nur in der App, nicht in Safari. In Version 1.0 brach es ab, wenn der Finger etwas wanderte: neue IPA installieren. |
| PIN der App vergessen | App löschen und neu installieren. |
| Kein Ton | Stummschalter und Lautstärke prüfen, dann **Töne** am Server. |
| Karten per NFC | Kann die App nicht lesen. Die Kunden werden am Terminal angetippt. |

---

## Selbst bauen

Der Quelltext liegt in [`ios/`](../ios). Er braucht einen Mac mit Xcode 16 oder neuer und keine weiteren Pakete.

1. `ios/Supermarkt.xcodeproj` öffnen.
2. Unter **Signing & Capabilities** das eigene Team wählen und bei Bedarf die **Bundle Identifier** ändern.
3. Gerät anschließen, auswählen und **Run** drücken.

Tests:

```bash
xcodebuild -project ios/Supermarkt.xcodeproj -scheme Supermarkt -destination 'platform=iOS Simulator,name=iPad (A16)' test
```

| Datei | Aufgabe |
|---|---|
| `Shop.swift` | was gespeichert ist, Laden anzeigen, Verhalten ohne Verbindung, PIN |
| `App.swift` | Fenster, Vollbild, Ausrichtung, Druck oben links, reicht Eingaben des Scanners weiter |
| `Screens.swift` | die eigenen Seiten |
| `ServerFinder.swift` | Suche im Netz über `/api/health`, prüft eingegebene Adressen |

Die Seiten des Servers sprechen mit der App wie bei Android über `window.SupermarktApp.keepAwake(true/false)`.

### Neue IPA erzeugen

Für ein Release macht das GitHub, siehe [Veröffentlichen](veroeffentlichen.md). Von Hand:

```bash
ios/build-ipa.sh
```

Das Ergebnis liegt in `ios/kinder-supermarkt.ipa`.
