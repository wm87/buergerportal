<div align="center">

<img src="static/img/signet.svg" width="88" height="88" alt="Signet des Bürger Portals Leipzig">

# Bürger Portal Leipzig

**Digitale Bürgerbeteiligung für Leipzig – vom ersten Anliegen bis zur nachvollziehbaren Entscheidung.**

Interaktive Stadtkarte · Bürgerdialog und Abstimmungen · Verwaltungsworkflows · Transparenzberichte

[![CI](https://github.com/wm87/buergerportal/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wm87/buergerportal/actions/workflows/ci.yml)
[![Demo-Deployment](https://github.com/wm87/buergerportal/actions/workflows/demo.yml/badge.svg?branch=main)](https://github.com/wm87/buergerportal/actions/workflows/demo.yml)
[![Release](https://img.shields.io/github/v/release/wm87/buergerportal?label=Release&color=2563eb)](https://github.com/wm87/buergerportal/releases/latest)
[![Lizenz: nur privates Testen](https://img.shields.io/badge/Lizenz-nur_privates_Testen-64748B)](#lizenz)

[![Python 3.15](https://img.shields.io/badge/Python-3.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Django 6.1](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)](https://docs.djangoproject.com/en/6.1/)
[![React 19](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)](https://react.dev/)
[![PostgreSQL 19](https://img.shields.io/badge/PostgreSQL-19-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](compose.yaml)

### [▶ Live-Demo öffnen](https://wm87.github.io/buergerportal/)

[Stadtkarte](https://wm87.github.io/buergerportal/portal/karte/) · [Bürgeransicht](https://wm87.github.io/buergerportal/buerger/portal/) · [Verwaltungsansicht](https://wm87.github.io/buergerportal/verwaltung/portal/behoerden/) · [Statistik](https://wm87.github.io/buergerportal/portal/statistiken/)

[Lokaler Schnellstart](#schnellstart) · [Aktuelles Release](https://github.com/wm87/buergerportal/releases/latest) · [Betriebsdokumentation](docs/betrieb.md)

[![Startseite des Bürger Portals Leipzig: 3D-Modell der Stadt bei Nacht, jedes Licht ist ein Anliegen](docs/showcase/startseite.webp)](https://wm87.github.io/buergerportal/)

</div>

**Bürger Portal Leipzig** ist eine unabhängige Civic-Tech- und E-Participation-Referenzanwendung. Bürgerinnen und Bürger können Anliegen auf einer Stadtkarte erfassen, diskutieren, abstimmen und ihren Bearbeitungsstand verfolgen. Die Verwaltung arbeitet mit einem fest modellierten Ablauf aus sieben Schritten inklusive Fristen und Zuständigkeiten. Eine öffentliche Statistik macht Dauer, Ergebnisse und den Bezug zum Bürgervotum nachvollziehbar; die zugrunde liegenden Daten sind als CSV verfügbar.

> [!IMPORTANT]
> Dieses Projekt ist **kein offizielles Angebot der Stadt Leipzig**, kein rechtsverbindliches Beteiligungsverfahren und keine zertifizierte Behördensoftware. Die öffentliche [Live-Demo](#live-demo) verwendet ausschließlich fiktive Vorgänge und Personen. Der veröffentlichte Quellcode steht unter einer [Lizenz ausschließlich für privates, nicht kommerzielles Testen](#lizenz). Anforderungen vor einem realen Einsatz sind unter [Grenzen](#grenzen) dokumentiert.

## Inhalt

[Live-Demo](#live-demo) · [Funktionen](#funktionen) · [Schnellstart](#schnellstart) · [Architektur](#architektur) · [Entwicklung](#entwicklung) · [Betrieb](#betrieb) · [Sicherheit](#sicherheit) · [Projektressourcen](#projektressourcen) · [Grenzen](#grenzen) · [Lizenz](#lizenz)

## Live-Demo

**<https://wm87.github.io/buergerportal/>**

Die Demo zeigt rund 130 erfundene Anliegen an echten Leipziger Orten. Personen, Zustände und Entscheidungen sind frei erfunden. Über die Leiste am oberen Rand wechseln Sie ohne Anmeldung zwischen drei Ansichten:

| Ansicht                                                                              | Zeigt                                                             |
| ------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| [Gast](https://wm87.github.io/buergerportal/)                                        | Karte, Suche, Fallakten, Statistik                                |
| [Bürger](https://wm87.github.io/buergerportal/buerger/portal/)                       | eigene Anliegen, Benachrichtigungen, laufende Abstimmungen        |
| [Verwaltung](https://wm87.github.io/buergerportal/verwaltung/portal/behoerden/)      | Arbeitsliste, überfällige Fristen, Formulare zur Bearbeitung      |

Die Live-Demo ist ein statischer, automatisch aus dem aktuellen Quellcode erzeugter Export auf GitHub Pages. Karte, Suche und Filter funktionieren ohne Backend; Anmeldung, das Erstellen eigener Anliegen und dauerhaftes Speichern sind dagegen nicht verfügbar. Für den vollständigen Funktionsumfang einschließlich der Datenbank steht der [lokale Schnellstart](#schnellstart) bereit. Der [Demo-Workflow](https://github.com/wm87/buergerportal/actions/workflows/demo.yml) baut und prüft den Export vor der Veröffentlichung.

## Funktionen

**Leipzig bei Nacht**

Die Startseite zeigt die Innenstadt als 3D-Modell mit 24.000 Gebäuden aus amtlichen Vermessungsdaten. Jedes Licht ist ein Anliegen an seinem echten Ort. Beim Scrollen fliegt die Kamera zu einem entschiedenen Anliegen und erzählt seinen Weg von der Einreichung bis zur Bekanntmachung. Der Renderer nutzt WebGL 2 ohne 3D-Bibliothek. Die Animation lässt sich anhalten; ohne geeignete Grafikunterstützung oder im Datensparmodus erscheint ein Standbild, bei reduzierter Bewegung entfällt der Kameraflug.

[![Eine Lichtsäule steht über dem Friedenspark, daneben die Beschreibung des Anliegens](docs/showcase/flug.webp)](https://wm87.github.io/buergerportal/)

**Karte von Leipzig**

Alle Anliegen auf einen Blick: nach Thema, Stand und Stadtbezirk filtern, einzelne Jahre wählen oder die Entwicklung seit 2017 abspielen. Beim Einreichen markiert ein Klick den Ort und schlägt die nächste Straße vor. Die Karte ist mit OpenLayers gebaut und lädt ihre Daten vom eigenen Server, ein fremder Kartendienst ist nicht beteiligt.

[![Karte von Leipzig mit gruppierten Anliegen, Filtern und Zeitleiste](docs/showcase/karte.webp)](https://wm87.github.io/buergerportal/portal/karte/)

<table>
<tr>
<td width="50%" valign="top">

**Fallakte mit Ablauf**

Jedes Anliegen zeigt Abstimmung, Lage, Fristen, Zuständige und den Fortschritt in sieben Schritten.

<img src="docs/showcase/fallakte.webp" alt="Fallakte mit Abstimmung, Lagekarte und Bearbeitungsablauf">

</td>
<td width="50%" valign="top">

**Arbeitsplatz der Verwaltung**

Kennzahlen, überfällige Schritte und eine filterbare Arbeitsliste.

<img src="docs/showcase/verwaltung.webp" alt="Verwaltungsübersicht mit Kennzahlen und überfälligen Schritten">

</td>
</tr>
<tr>
<td width="50%" valign="top">

**Suche und Filter**

Öffentliche Anliegen nach Stichwort, Kategorie und Status durchsuchen.

<img src="docs/showcase/anliegenliste.webp" alt="Anliegenliste mit Suchfeld und Filtern">

</td>
<td width="50%" valign="top">

**Transparenzbericht**

Dauer, Ergebnisse und offene Anliegen, mit allen Daten zum Herunterladen.

<img src="docs/showcase/statistik.webp" alt="Statistikseite mit mittlerer Dauer bis zur Entscheidung und ihrer Verteilung">

</td>
</tr>
</table>

- **Abstimmung** öffnet und schließt automatisch mit dem Beteiligungsschritt
- **Entscheidung** mit Begründung, Maßnahmen, Frist und Rechtsmittelbelehrung
- **Benachrichtigungen** bei Kommentaren, Statuswechsel, Zuweisung und Entscheidung, auch gelesene bleiben nachlesbar
- **Freischaltung** von Amtsträger-Konten durch die Administration
- **Schnellsuche** über Anliegen und Seiten per `Strg+K` oder `/`, mit Tastaturbedienung und Suche ohne Umlaute

## Schnellstart

Voraussetzungen: Git und Docker mit Compose v2. Für den Einstieg ist weder eine eigene Domain noch ein externer Dienst erforderlich.

```bash
git clone https://github.com/wm87/buergerportal.git
cd buergerportal
docker compose up --build
```

Danach ist das Portal unter <http://localhost:8000> erreichbar. E-Mails verlassen den Rechner nicht, sie landen im Postfach unter <http://localhost:8025>. Beim ersten Start entstehen rund 130 Demo-Anliegen und diese Konten:

| Rolle         | Benutzername  | Passwort    |
| ------------- | ------------- | ----------- |
| Bürger/in     | `max.mueller` | `demo1234`  |
| Amtsträger/in | `dr.fischer`  | `demo1234`  |
| Administrator | `admin`       | `admin1234` |

> [!WARNING]
> Die Zugangsdaten sind ausschließlich für die lokale Entwicklungs- und Testumgebung bestimmt. Demo-Konten lassen sich nur mit den Entwicklungseinstellungen anlegen. Niemals diese Passwörter oder Entwicklungsdaten auf einem öffentlich erreichbaren Server verwenden.

> [!TIP]
> Ist ein Port belegt, kopieren Sie `.env.example` nach `.env` und ändern `WEB_PORT`, `VITE_PORT` oder `MAILPIT_PORT`.

## Architektur

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| P[Reverse Proxy]
    P --> G

    subgraph Stack [Docker Compose]
        G[Gunicorn + Django] --> D[(PostgreSQL 19)]
        G --> M[/Uploads/]
    end

    subgraph Django
        direction TB
        V[views<br>Rechte und Eingaben] --> S[services<br>Fachregeln, Transaktionen]
        V --> A[abfragen, statistik<br>Listen und Auswertungen]
        S --> O[models]
        A --> O
    end

    G -.- V
```

Views prüfen Rechte und Eingaben und rufen dann `services` auf. Fachregeln stehen nur dort, damit sie auch für Skripte und die Shell gelten.

| Bereich   | Eingesetzt                                                          |
| --------- | ------------------------------------------------------------------- |
| Backend   | Python 3.15, Django 6.1, psycopg 3 mit Verbindungspool              |
| Datenbank | PostgreSQL 19                                                       |
| Frontend  | Django-Templates, React 19, TypeScript 6, Vite 8                    |
| Karte     | OpenLayers 10, eigene Vektorkacheln (PMTiles) aus OpenStreetMap     |
| 3D-Stadt  | WebGL 2, LoD2-Gebäudemodell des GeoSN                               |
| Betrieb   | Docker, Gunicorn, WhiteNoise                                        |
| Qualität  | pytest, Vitest, Playwright, axe, Ruff, mypy (strict), ESLint        |
| Pakete    | uv (`uv.lock`) und npm (`package-lock.json`), beide mit Prüfsummen  |

<details>
<summary><b>Projektstruktur</b></summary>

```text
accounts/     Konten, Rollen, Anmeldung, Registrierung
config/       URLs und Einstellungen je Umgebung
core/         Middleware, Protokollierung, Bildprüfung, Formulardarstellung
portal/
  models.py     Datenmodell
  workflow.py   Vorlage der sieben Schritte
  services.py   alle schreibenden Abläufe mit Fachregeln, Transaktionen und Sperren
  abfragen.py   lesende Abfragen für Startseite, Listen und Übersichten
  statistik.py  Auswertungen des öffentlichen Berichts und Rohdaten
  geo.py        Stadtbezirke, Entfernungen und Umrisse
  views/        HTTP-Schicht: öffentlich, Vorgang, Übersichten, Medien
  demo/         Demo-Daten und statischer Export
frontend/src/
  site/         Verhalten aller Seiten (Menüs, Schnellsuche, Benachrichtigungen)
  home/         React-Startseite
  stadt/        3D-Modell von Leipzig: Lesen, Zeichnen und Kameraflug (WebGL 2)
  karte/        Kartenseite, Lagekarte, Ortswahl und Kartenstil
  statistik/    Anzeige der Werte in den Diagrammen
  demo/         Ersatz für Serverfunktionen in der Live-Demo
templates/    Seiten und Bausteine
tests/        Backend-Tests
e2e/          Browsertests gegen die exportierte Demo
werkzeuge/    Skripte für Karte und Stadtmodell
```

</details>

<details>
<summary><b>Rollen und Rechte</b></summary>

| Aktion                                   | Gast |         Bürger/in          | Amtsträger/in, freigeschaltet |
| ---------------------------------------- | :--: | :------------------------: | :---------------------------: |
| Öffentliche Anliegen und Statistik sehen |  ✓   |             ✓              |               ✓               |
| Interne Anliegen sehen                   |      |           eigene           |               ✓               |
| Einreichen und kommentieren              |      |             ✓              |               ✓               |
| Eigenes Anliegen ändern                  |      | bis zum Beginn der Prüfung |            ebenso             |
| Abstimmen                                |      |             ✓              |                               |
| Schritte abschließen und entscheiden     |      |                            |               ✓               |

Maßgeblich ist `CustomUser.kann_verwalten`. Eine entzogene Freigabe wirkt sofort, auch in laufenden Sitzungen.

</details>

<details>
<summary><b>Ablauf eines Anliegens</b></summary>

```mermaid
flowchart LR
    1[1 Einreichung] --> 2[2 Vorprüfung] --> 3[3 Fachliche Prüfung] --> 4[4 Bürgerbeteiligung] --> 5[5 Entscheidungs-<br>vorbereitung] --> 6[6 Entscheidung] --> 7[7 Bekanntmachung]
```

Nur der jeweils aktive Schritt lässt sich abschließen, und der Status folgt immer dem Ablauf. Mit der ersten Zuweisung beginnt die Vorprüfung, danach kann der Text nicht mehr geändert werden. Mit Schritt 4 öffnet sich bei öffentlichen Anliegen die Abstimmung für 30 Tage; spätere Fristen verschieben sich mit ihrem Ende. Sie schließt, sobald der Schritt endet oder eine Entscheidung fällt.

Schritt 6 endet nur mit einer Entscheidung. Fällt sie früher, gelten die offenen Schritte davor als übersprungen. Eine Vertagung ist vorläufig: Der Vorgang bleibt offen, bis eine endgültige Entscheidung sie ersetzt.

</details>

## Entwicklung

Der Quelltext ist in die Container eingebunden: Änderungen an Python, Templates und Frontend wirken ohne neuen Build. Nur nach Änderungen an Abhängigkeiten ist `docker compose up --build` nötig.

| Aufgabe                          | Befehl                                                       |
| -------------------------------- | ------------------------------------------------------------ |
| Backend-Tests                    | `docker compose run --rm --no-deps web pytest -n auto --cov` |
| Stil und Fehler (Python)         | `docker compose run --rm --no-deps web ruff check .`         |
| Typen (Python)                   | `docker compose run --rm --no-deps web mypy .`               |
| Frontend: alle Prüfungen         | `npm ci && npm run check`                                    |
| Migration erstellen              | `docker compose exec web python manage.py makemigrations`    |
| Demo-Daten neu, **löscht alles** | `docker compose exec web python manage.py demo_data --clear` |

Die Browsertests öffnen jede Seitenart der exportierten Demo in Chrome, in der CI auch in Firefox und WebKit, der Engine von Safari. Sie prüfen Karte, Filter und Statistik, zehn Bildschirmbreiten sowie automatisiert ausgewählte Barrierefreiheitskriterien nach WCAG 2.2 AA mit axe. Diese automatisierten Prüfungen ersetzen keine vollständige Barrierefreiheitsprüfung. In der CI laufen sie vor jeder Veröffentlichung der Demo:

```bash
DEMO_URL=https://wm87.github.io/buergerportal/ npm run build
docker compose run --rm --no-deps -e DJANGO_SETTINGS_MODULE=config.settings.demo -v "$PWD/demo:/demo" web python manage.py demo_export /demo/seite
DEMO_ORDNER=demo/seite npm run test:e2e
```

Die Backend-Befehle setzen eine laufende Umgebung voraus. Mit `make` geht es kürzer: `make help` zeigt alle Ziele, `make check` führt dieselben Prüfungen aus wie die CI.

Die Live-Demo erzeugt [ein Workflow](.github/workflows/demo.yml) bei jeder Änderung an `main` und einmal pro Woche neu. Regeln für Beiträge stehen in [CONTRIBUTING.md](CONTRIBUTING.md), Änderungen im [CHANGELOG.md](CHANGELOG.md).

## Betrieb

Für einen privaten Test des Produktions-Stacks zunächst die verpflichtenden Umgebungsvariablen gemäß der [Betriebsanleitung](docs/betrieb.md#konfiguration) setzen. Echte Zugangsdaten und Geheimnisse niemals in Git speichern.

```bash
docker compose -f compose.prod.yaml up --build --wait
```

Mit fehlendem oder unsicherem `SECRET_KEY`, `ALLOWED_HOSTS` oder `DB_PASSWORD` startet die Anwendung nicht. [docs/betrieb.md](docs/betrieb.md) beschreibt Konfiguration, Reverse Proxy, Datensicherung, Überwachung und den Umstieg von PostgreSQL 17.

## Sicherheit

- Content-Security-Policy ohne `unsafe-inline`; keine Verbindung zu fremden Servern, auch nicht für Schriften
- Anmeldesperre nach fünf Fehlversuchen für 15 Minuten
- Konten erst nach Bestätigung der E-Mail-Adresse aktiv; ob eine Adresse schon ein Konto hat, erfährt nur ihr Inhaber
- „Passwort vergessen“ mit Link, der eine Stunde und nur einmal gilt; jede Änderung wird per E-Mail gemeldet
- Hochgeladene Bilder werden geprüft und neu kodiert, GPS- und Gerätedaten gehen dabei verloren
- Uploads werden nur nach Rechteprüfung ausgeliefert
- Container laufen ohne Root-Rechte, mit schreibgeschütztem Dateisystem und ohne Capabilities

Schwachstellen bitte wie in [SECURITY.md](SECURITY.md) beschrieben melden.

## Projektressourcen

| Ressource | Inhalt |
| --- | --- |
| [Releases](https://github.com/wm87/buergerportal/releases) | Versionierte Veröffentlichungen und Hinweise für den Umstieg |
| [CHANGELOG.md](CHANGELOG.md) | Änderungen, Korrekturen und technische Weiterentwicklung |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Arbeitsweise für Beiträge und Qualitätsprüfungen |
| [SECURITY.md](SECURITY.md) | Verantwortungsvolle Meldung von Schwachstellen |
| [Betriebsanleitung](docs/betrieb.md) | Konfiguration, HTTPS, E-Mail, Überwachung und Datensicherung |
| [GitHub Actions](https://github.com/wm87/buergerportal/actions) | Status automatisierter Tests und Veröffentlichungen |

## Grenzen

Vor einem echten Einsatz fehlen mindestens:

- **Rechtstexte:** Datenschutz, Impressum und Barrierefreiheit sind Vorlagen mit Platzhaltern.
- **Identitätsprüfung:** Jedes Konto braucht eine bestätigte E-Mail-Adresse, und jede Adresse gilt für ein Konto. Wer mehrere Postfächer hat, kann trotzdem mehrfach abstimmen.
- **E-Mail-Versand:** Die Anwendung verschickt nur E-Mails zum Konto, also Bestätigungen und neue Passwörter. Benachrichtigungen zu Anliegen erscheinen im Portal.
- **Löschkonzept:** Aufbewahrungsfristen und das Löschen von Konten durch die Nutzer sind nicht umgesetzt.
- **Prüfungen:** Penetrationstest, Lasttest und eine Prüfung nach BITV 2.0 stehen aus.

## Lizenz

Eigene, nicht standardisierte **Private Testing License**: Das Projekt ist öffentlich einsehbar, aber keine Open-Source-Software im lizenzrechtlichen Sinne. Erlaubt ist nur das **private, nicht kommerzielle Testen**. Produktivbetrieb, öffentliche Bereitstellung und Weitergabe sind ohne Zustimmung des Rechteinhabers untersagt. Maßgeblich ist der Text in [LICENSE](LICENSE).

Für die mitgelieferten Geodaten gelten eigene Bedingungen: Karte © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright) (ODbL), Gebäude der 3D-Stadt [GeoSN](https://www.geodaten.sachsen.de), [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0), bearbeitet.
