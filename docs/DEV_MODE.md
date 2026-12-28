# Simulator und lokales Testen

Der Simulator testet das ganze System auf einem Computer, ohne Raspberry Pi, Handy oder NFC.

## Einschalten

Im Eltern-Bereich unter *Einstellungen → Technik → Simulator*. Vor dem ersten Start geht es auch mit `DEV_MODE=true` in der `.env`, danach gilt nur noch die Einstellung.

Auf Kasse und Terminal erscheint dann ohne Neuladen oben rechts „Simulator“:

| Knopf | Wirkung |
|---|---|
| Lena, Papa | hält die Testkarte `TEST_LENA_123` oder `TEST_PAPA_456` hin |
| Unbekannte Karte | löst die Fehleranzeige aus |
| NFC-UID, Halten | hält eine beliebige Karte oder einen Produkt-Tag hin |
| PIN 1234 | gibt die Geheimzahl am Terminal ein |
| Letzter Bon, Terminal, Eltern | öffnet die Seite in einem neuen Tab |

> Karten und PIN wirken nur, wenn unter *Einstellungen → Bezahlen* eine Bezahlart mit Karte gewählt ist.

> Beim Spielen ausschalten, sonst tippen Kinder darauf.

## Lokal starten

Mit eigener Datenbank und eigenem Fotoordner, damit die echten Daten unberührt bleiben:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r app/requirements.txt
```

```bash
DATABASE_URL="sqlite:///$PWD/app/data/test.db" UPLOAD_FOLDER="$PWD/app/data/test-uploads" DATA_FOLDER="$PWD/app/data/test-data" HTTP_PORT=5050 DEV_MODE=true .venv/bin/python -m app.run
```

Kasse: <http://localhost:5050>, Terminal: <http://localhost:5050/terminal>, Eltern: <http://localhost:5050/admin>.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

## Fehlersuche

`FLASK_DEBUG=true` schaltet den Debugger von Flask ein. Nur auf dem eigenen Rechner verwenden: Er erlaubt es, über den Browser Code auszuführen.
