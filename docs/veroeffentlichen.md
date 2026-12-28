# Testen und veröffentlichen

Beides läuft auf GitHub, zu sehen unter [Actions](https://github.com/Ayakashi97/kids-supermarket/actions).

## Tests

Bei jedem Pull Request und jeder Änderung an `main` ([`ci.yml`](../.github/workflows/ci.yml)):

| Teil | Was geprüft wird |
|---|---|
| Server | alle Tests, dann ob der Container startet und antwortet. Auf ARM wie beim Raspberry Pi |
| Android | Tests, Codeprüfung, ob sich die App bauen lässt |
| iOS | Tests im Simulator, ob sich die IPA bauen lässt |

Einmal im Monat schlägt Dependabot neue Paketversionen als Pull Request vor. Sind die Tests grün, kann er übernommen werden.

## Neue Version veröffentlichen

1. In `CHANGELOG.md` beim Abschnitt der Version das Datum eintragen, zum Beispiel `## [2.1.0] — 2026-12-28`. Der Abschnitt wird zum Text des Releases. Nach `main` bringen.
2. Tag setzen:

```bash
git switch main && git pull && git tag v2.1.0 && git push origin v2.1.0
```

[`release.yml`](../.github/workflows/release.yml) führt dann alle Tests aus, baut APK und IPA mit dieser Versionsnummer und veröffentlicht beide als Release. Schlägt etwas fehl, erscheint nichts.

Zum Ausprobieren einen Tag wie `v2.1.0-rc.1` nehmen. Er wird als Vorabversion markiert, und das Datum im Changelog darf noch fehlen.

Ob eine Datei wirklich von hier stammt, zeigt:

```bash
gh attestation verify kinder-supermarkt.apk --repo Ayakashi97/kids-supermarket
```

## Schlüssel für Android hinterlegen

Einmalig, im Projektordner auf dem Computer mit dem Ordner `android-signatur`:

```bash
base64 -i ../android-signatur/supermarkt.jks | gh secret set ANDROID_KEYSTORE --env release
```

```bash
gh secret set ANDROID_KEYSTORE_PROPERTIES --env release < ../android-signatur/keystore.properties
```

Die Secrets liegen in der Umgebung `release`. Nur Tags, die mit `v` beginnen, kommen an sie heran, Pull Requests nicht. Vor dem Veröffentlichen wird geprüft, ob die APK wirklich mit diesem Schlüssel unterschrieben ist.
