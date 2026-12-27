# Android-App

Kasse oder Terminal als App: findet den Server von selbst, läuft immer im Vollbild und hält Kinder in der App. Der Laden selbst kommt weiter vom [Server](setup.md), die App ist nur sein Fenster.

**⬇️ [App herunterladen (APK)](https://github.com/Ayakashi97/kids-supermarket/raw/version-2/android/kinder-supermarkt.apk)**, für Android 8 oder neuer.

## Was sie besser macht als der Browser

| | Browser | App |
|---|---|---|
| Vollbild | nur mit [HTTPS](handbuch.md#https) | immer |
| Bildschirm bleibt an | nur mit HTTPS | immer, so lange wie am Server eingestellt |
| Adresse des Servers | eintippen | wird gefunden, auch wenn sie sich ändert |
| Kinder bleiben im Laden | von Hand anpinnen | pinnt sich selbst an |

Noch nicht dabei: Karten per NFC lesen. Dafür am Terminal-Handy weiter Chrome mit HTTPS nehmen, oder in der App die Karten antippen.

## Installieren

1. Am Tablet den Link oben öffnen und die Datei herunterladen.
2. Datei antippen. Android fragt, ob der Browser Apps installieren darf: **Einstellungen** öffnen, erlauben, zurück.
3. **Installieren** antippen. Warnt Google Play Protect vor einer unbekannten App, unter **Weitere Details** trotzdem installieren. Die App steht nicht im Play Store.

## Einrichten

Das Tablet muss im selben WLAN sein wie der Server.

| 1. Laden wählen | 2. Kasse oder Terminal | 3. PIN festlegen |
|---|---|---|
| ![Gefundener Laden als grüne Taste, darunter ein Feld für die Adresse](images/app-server.webp) | ![Auswahl zwischen Kasse und Terminal](images/app-rolle.webp) | ![Zahlenfeld für die PIN der App](images/app-pin.webp) |
| Gefundene Läden antippen. Sonst die Adresse eingeben, bei einem anderen Port mit Port: `192.168.1.50:8080`. | Tablet meist Kasse, Handy meist Terminal. | Vier Ziffern, nur für diese App. Die Eltern-PIN am Server ist eine andere. |

4. Android meldet sich beim ersten Mal zum Vollbild und dann mit „App ist auf dem Bildschirm fixiert“. Beides bestätigen, nicht **Nein danke**. Fixieren und Anpinnen ist dasselbe.

Fertig. Die App merkt sich Server und Rolle und öffnet beim nächsten Mal direkt den Laden.

Ein **Scanner** ist keine eigene Rolle: Er wird mit dem Kassen-Tablet verbunden und am Server unter **Einstellungen → Technik → Scanner** eingeschaltet, siehe [Scanner](handbuch.md#scanner).

![Kasse in der App im Vollbild](images/app-kasse.webp)

## Eltern-Menü

**Drei Sekunden oben links auf die Markise drücken**, dann die PIN der App eingeben.

<img src="images/app-menue.webp" alt="Eltern-Menü der App" width="500">

| Taste | Wirkung |
|---|---|
| **Zurück zum Laden** | weiterspielen |
| **Anderer Server** | neu suchen oder Adresse eingeben |
| **Kasse oder Terminal** | Gerät für etwas anderes benutzen |
| **Anpinnen ausschalten** | Home-Taste und Übersicht gehen wieder |
| **PIN ändern** | neue PIN für diese App |
| **App beenden** | löst das Anpinnen und schließt die App |

Nach fünf falschen PINs ist eine Minute Pause. Nach einer Minute ohne Auswahl geht es zurück zum Laden.

## Wie sicher ist das Anpinnen?

Home, Zurück und Übersicht gehen nicht mehr, auch die Benachrichtigungen bleiben zu. **Ein Weg hinaus bleibt immer:** Android löst das Anpinnen, wenn man vom unteren Rand nach oben wischt und hält, oder bei Geräten mit Tasten „Zurück“ und „Übersicht“ zusammen hält. Das kann keine App verhindern.

Damit das Kind dann nur am Sperrbildschirm landet:

1. Dem Tablet unter **Einstellungen → Sicherheit** eine Bildschirmsperre geben.
2. In den Einstellungen nach **Bildschirmfixierung** suchen (manchmal „App anpinnen“), einschalten und einstellen, dass vor dem Beenden nach der PIN gefragt wird. Die Namen sind je nach Hersteller etwas anders.

Wird die App gelöst oder neu geöffnet, pinnt sie sich wieder an und Android fragt noch einmal nach.

## Aktualisieren

Änderungen am Laden brauchen kein Update der App, sie kommen vom Server. Gibt es eine neue App: im Eltern-Menü **App beenden**, neue Datei herunterladen und darüber installieren. Alle Einstellungen bleiben.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Kein Laden gefunden | Läuft der Server? Ist das Tablet im selben WLAN, nicht im Gäste-WLAN? Sonst Adresse eingeben. Die Suche fragt Port 80 im Netz des Tablets ab, egal ob es mit 10., 172.16. bis 172.31. oder 192.168. beginnt. Steht der Server in einem anderen Netz, die Adresse eingeben. |
| Adresse stimmt, trotzdem „antwortet kein Laden“ | Bei HTTPS mit eigenem Zertifikat muss es am Tablet installiert sein, siehe [HTTPS](HTTPS_SETUP.md). Für die App ist HTTPS nicht nötig. |
| „Der Laden ist gerade zu“ | Der Server antwortet nicht. Die App versucht es von allein weiter und sucht auch nach einer neuen Adresse. Der Einkauf auf dem Band bleibt liegen. |
| PIN der App vergessen | Anpinnen mit der Geste oben lösen, dann in den Android-Einstellungen unter **Apps → Supermarkt → Speicher** die Daten löschen und neu einrichten. |
| Update lässt sich nicht installieren | App vorher im Eltern-Menü beenden. |
| Kasse dreht sich mit | Am Tablet die automatische Drehung ausschalten. |

---

## Selbst bauen

Der Quelltext liegt in [`android/`](../android). Er braucht Java 21 und Googles Android-Werkzeuge, Android Studio geht auch. Auf einem Mac mit [Homebrew](https://brew.sh):

```bash
brew install openjdk@21 && brew install --cask android-commandlinetools
```

```bash
export JAVA_HOME="$(brew --prefix openjdk@21)/libexec/openjdk.jdk/Contents/Home" ANDROID_HOME="$(brew --prefix)/share/android-commandlinetools"
```

```bash
sdkmanager --sdk_root="$ANDROID_HOME" "platform-tools" "platforms;android-36" "build-tools;36.0.0"
```

Test-App bauen, dazu laufen die Tests:

```bash
cd android && ./gradlew testDebugUnitTest assembleDebug
```

| Datei | Aufgabe |
|---|---|
| `MainActivity.kt` | Vollbild, Laden anzeigen, Anpinnen, Eltern-Menü, Verhalten ohne Verbindung |
| `Screens.kt` | Aussehen der eigenen Seiten |
| `ServerFinder.kt` | Suche im WLAN über `/api/health`, prüft eingegebene Adressen |
| `Settings.kt` | was auf dem Gerät gespeichert ist |

Die Seiten des Servers sprechen mit der App über `window.SupermarktApp`. Bisher gibt es `keepAwake(true/false)`.

### Neue Version veröffentlichen

1. In `android/app/build.gradle.kts` `versionCode` um eins erhöhen und `versionName` anpassen.
2. `./gradlew testDebugUnitTest lintRelease assembleRelease`
3. `app/build/outputs/apk/release/app-release.apk` nach `android/kinder-supermarkt.apk` kopieren und einchecken.

Der Schlüssel zum Unterschreiben liegt **nicht in Git**, sondern im Ordner `android-signatur` neben dem Projekt: `supermarkt.jks` und `keystore.properties` mit `file`, `alias` und `password`. Bitte sichern. Ohne ihn lässt sich eine installierte App nicht mehr aktualisieren, nur neu installieren.
