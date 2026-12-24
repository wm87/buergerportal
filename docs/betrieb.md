# Betrieb

## Konfiguration

Alle Werte kommen aus Umgebungsvariablen oder `.env`. Fett gedruckte sind in Produktion Pflicht; fehlen sie, bricht der Start ab.

| Variable                     | Standard        | Bedeutung                                                             |
| ---------------------------- | --------------- | --------------------------------------------------------------------- |
| **`SECRET_KEY`**             | –               | Signaturschlüssel, mindestens 50 zufällige Zeichen                    |
| **`ALLOWED_HOSTS`**          | –               | Erlaubte Hostnamen, durch Komma getrennt; `*` ist nicht zulässig      |
| **`DB_PASSWORD`**            | –               | Passwort der Datenbank                                                |
| `DB_NAME`, `DB_USER`         | `buergerportal` | Datenbank und Benutzer                                                |
| `DB_POOL_MAX`                | `6`             | Verbindungen je Prozess; sollte über `WEB_THREADS` liegen             |
| `CSRF_TRUSTED_ORIGINS`       | leer            | Zum Beispiel `https://portal.example.org`                             |
| **`MAIL_HOST`**              | –               | Mailserver für Bestätigungen; nur beim Probelauf ohne TLS verzichtbar |
| **`MAIL_ABSENDER`**          | –               | Zum Beispiel `Bürger Portal Leipzig <portal@example.org>`             |
| `MAIL_USER`, `MAIL_PASSWORD` | leer            | Anmeldung am Mailserver                                               |
| `MAIL_VERSCHLUESSELUNG`      | `starttls`      | `starttls`, `tls` oder `keine`                                        |
| `MAIL_PORT`                  | je nach Art     | `587` für `starttls`, `465` für `tls`                                 |
| `HINTER_PROXY`               | `false`         | Wertet `X-Forwarded-Proto` und `X-Forwarded-For` aus                  |
| `PROXY_ANZAHL`               | `1`             | Eigene Proxys, die einen Eintrag an `X-Forwarded-For` anhängen        |
| `HTTPS_AKTIV`                | `true`          | HTTPS-Umleitung, sichere Cookies, HSTS; nur für lokale Probeläufe aus |
| `HSTS_SEKUNDEN`              | `31536000`      | Gültigkeit von HSTS                                                   |
| `HSTS_SUBDOMAINS`            | `false`         | HSTS auch für alle Subdomains                                         |
| `HSTS_PRELOAD`               | `false`         | Aufnahme in die Preload-Listen der Browser erlauben                   |
| `WEB_WORKERS`                | `2`             | Gunicorn-Prozesse                                                     |
| `WEB_THREADS`                | `4`             | Threads je Prozess                                                    |
| `LOG_LEVEL`                  | `INFO`          | Protokollstufe                                                        |
| `WEB_PORT`                   | `8000`          | Port auf `127.0.0.1`                                                  |

Einen Schlüssel erzeugen:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Starten

```bash
docker compose -f compose.prod.yaml up --build --wait
docker compose -f compose.prod.yaml run --rm web python manage.py createsuperuser
```

`migrate` läuft bei jedem Start einmal durch, bevor `web` Anfragen annimmt. Das neue Administrationskonto braucht im Admin zusätzlich die Rolle „Administrator“ und den Haken „Verifiziert“, um Vorgänge zu bearbeiten.

Ein Probelauf ohne TLS ist mit `HTTPS_AKTIV=false` und `ALLOWED_HOSTS=localhost` möglich. Ohne `MAIL_HOST` stehen die E-Mails dann im Protokoll: `docker compose -f compose.prod.yaml logs web`.

## Reverse Proxy

Der Stack lauscht nur auf `127.0.0.1` und erwartet davor einen Proxy, der TLS beendet. Der Proxy muss die `X-Forwarded-*`-Header selbst setzen, sonst könnten Clients ihre Adresse fälschen und die Anmeldesperre umgehen. Bei mehreren Proxys hintereinander nennt `PROXY_ANZAHL` ihre Zahl; die Anwendung verwendet dann den Eintrag des äußersten. Beispiel für nginx mit `HINTER_PROXY=true`:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Request-ID $request_id;
    client_max_body_size 12m;
}
```

Ohne `HINTER_PROXY=true` sieht die Anwendung jede Anfrage unter der Adresse des Proxys und leitet endlos auf HTTPS um.

## E-Mail

Neue Konten können sich erst anmelden, wenn jemand den Link in der Bestätigung geöffnet hat; dasselbe gilt für eine geänderte Adresse. Der Link gilt drei Tage. Registrierungen ohne Bestätigung löscht die Anwendung nach sieben Tagen, jeweils bei der nächsten Anmeldung oder Registrierung.

- Der Mailserver muss für die Domain von `MAIL_ABSENDER` senden dürfen (SPF, DKIM), sonst landen die Nachrichten im Spam.
- Hat jemand keinen Zugriff auf sein Postfach, trägt die Administration die Adresse im Admin unter „E-Mail-Adresse“ ein. Damit gilt sie als bestätigt.
- Schlägt der Versand fehl, steht der Grund im Protokoll. Betroffene können die E-Mail nach dem Anmelden mit ihrem Passwort erneut anfordern.
- „Passwort vergessen“ verschickt einen Link, der eine Stunde gilt. Gibt es zu der Adresse kein Konto, steht das in der E-Mail und nicht auf der Seite.
- An dieselbe Adresse gehen je Prozess höchstens fünf angeforderte E-Mails pro Stunde.

## Überwachung

| Pfad            | Prüft                            | Verwendung            |
| --------------- | -------------------------------- | --------------------- |
| `/health/live`  | Prozess antwortet                | Neustart bei Ausfall  |
| `/health/ready` | zusätzlich Zugriff auf Datenbank | Aufnahme von Anfragen |

Beide antworten unabhängig vom Hostnamen und ohne HTTPS-Umleitung. In Produktion schreibt die Anwendung eine JSON-Zeile je Ereignis nach stdout. Jede Antwort trägt eine `X-Request-ID`, die auch in den Protokollen steht.

## Datensicherung

Zu sichern sind die Datenbank und das Volume `media`.

```bash
docker compose -f compose.prod.yaml exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > portal.dump
docker compose -f compose.prod.yaml exec -T web tar -C /app -cf - media > media.tar
```

Datenbank wiederherstellen, **überschreibt den aktuellen Stand**:

```bash
docker compose -f compose.prod.yaml exec -T db sh -c 'pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < portal.dump
```

## Karte

Die Karte kommt ohne fremden Dienst aus. Zwei Dateien unter `static/karte/` genügen:

| Datei               | Inhalt                                                                  |
| ------------------- | ----------------------------------------------------------------------- |
| `leipzig.pmtiles`   | Vektorkacheln für Zoomstufe 8 bis 14, etwa 11 MB                        |
| `stadtbezirke.json` | Grenzen der zehn Stadtbezirke; auch der Server ordnet Anliegen damit zu |

Browser laden aus `leipzig.pmtiles` nur die Bereiche, die sie anzeigen. Gunicorn mit WhiteNoise beherrscht das. Ein vorgeschalteter Server muss den Header `Range` durchreichen und mit Status 206 antworten:

```bash
curl -sI -r 0-126 https://portal.example.org/static/karte/leipzig.pmtiles | head -1
```

Neue Straßen kommen mit einem aktuellen Stand von OpenStreetMap hinzu, ein- bis zweimal im Jahr reicht:

```bash
uv run werkzeuge/karte_bauen.py
```

Die Daten stehen unter der [ODbL](https://www.openstreetmap.org/copyright). Die Quellenangabe auf der Karte ist Pflicht und darf nicht entfernt werden.

Für eine andere Stadt ändern Sie im Skript Gemeindeschlüssel und Kartenrand, in `portal/models.py` die Stadtbezirke und in `frontend/src/karte/grundkarte.ts` den Ausschnitt.

### Stadtmodell

Die Startseite lädt `static/karte/stadt.bin` (1,4 MB): Gebäude, Straßen, Gewässer und Grünflächen im Umkreis der Innenstadt. Ein neuer Stand entsteht so:

1. Beim [Landesamt für Geobasisinformation Sachsen (GeoSN)](https://www.landesvermessung.sachsen.de/download-offene-geodaten-und-testdaten-8647.html) die Kacheln `lod2_33…_2_sn_citygml.zip` für Leipzig in einen Ordner laden.
2. `uv run werkzeuge/stadt_bauen.py <ordner>`

Die Gebäudedaten stehen unter der [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0). Der Hinweis „GeoSN, bearbeitet“ am unteren Rand der Startseite ist deshalb Pflicht. Straßen und Flächen stammen aus `leipzig.pmtiles`.

## Umstieg von Version 1 (PostgreSQL 17)

PostgreSQL 19 kann die Dateien von Version 17 nicht lesen. Version 2 verwendet deshalb ein neues Volume, `postgres19_data`. Das alte Volume `postgres_data` bleibt unverändert liegen und dient als Rückweg.

1. Mit der alten Version und laufender Datenbank sichern:

    ```bash
    docker compose exec -T db pg_dump -Fc -U postgres buergerportal > v1.dump
    docker compose down
    ```

2. Auf Version 2 wechseln, nur die Datenbank starten und einspielen:

    ```bash
    docker compose up -d --wait db
    docker compose exec -T db pg_restore --no-owner -U postgres -d buergerportal < v1.dump
    docker compose up --build --wait
    ```

    Fehlende Migrationen laufen beim Start automatisch.

3. Den Ordner `media/` übernehmen.

Unter PowerShell beschädigt die Umleitung mit `>` und `<` Binärdateien in Versionen vor 7.4. Dort Git Bash verwenden.

## Aktualisieren

```bash
docker compose run --rm --no-deps web uv lock --upgrade
npm update
docker compose up --build --wait
```

Danach alle Prüfungen ausführen. Dependabot schlägt Aktualisierungen wöchentlich vor.

TypeScript bleibt vorerst bei Version 6: `typescript-eslint` unterstützt Version 7 noch nicht.
