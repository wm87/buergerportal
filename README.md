# BürgerPortal

**Digitale Bürgerbeteiligung mit nachvollziehbarem Workflow – von der Einreichung bis zur offiziellen Entscheidung.**

BürgerPortal ist eine vollständige lokale Webanwendung für öffentliche Anliegen und verwaltungsseitige Bearbeitung. Bürgerinnen und Bürger können Vorgänge einreichen, erkunden, kommentieren und bewerten. Amtsträgerinnen und Amtsträger erhalten eine strukturierte Arbeitsoberfläche mit Status-, Zuständigkeits-, Fristen- und Entscheidungslogik.

Das Projekt dient als **demonstrations- und entwicklungsfähige Referenzanwendung**. Es ist kein rechtsverbindliches Verfahren, keine zertifizierte Behördensoftware und keine produktionsreife Betriebsumgebung. Rechte Wirksamkeit, Datenschutzanforderungen und behördliche Prozesse müssen vor einem realen Einsatz gesondert geprüft und implementiert werden.

---

## Inhalt

- [Produktziel](#produktziel)
- [Kernfunktionen](#kernfunktionen)
- [Technologie-Stack](#technologie-stack)
- [Architektur](#architektur)
- [Projektstruktur](#projektstruktur)
- [Schnellstart mit Docker](#schnellstart-mit-docker)
- [Lokaler Zugriff und Demo-Zugänge](#lokaler-zugriff-und-demo-zugänge)
- [Konfiguration](#konfiguration)
- [Entwicklung](#entwicklung)
- [Qualität und Tests](#qualität-und-tests)
- [Datenbank und Seed-Daten](#datenbank-und-seed-daten)
- [Oberflächenübersicht](#oberflächenübersicht)
- [Betrieb und Wartung](#betrieb-und-wartung)
- [Sicherheit und Produktionsgrenzen](#sicherheit-und-produktionsgrenzen)
- [Fehlerdiagnose](#fehlerdiagnose)
- [Lizenz](#lizenz)

---

## Produktziel

BürgerPortal bildet den Zweck eines modernen Beteiligungsportals ab:

1. **Ein Anliegen sichtbar machen:** Eine Person dokumentiert ein Thema mit Beschreibung, Kategorie, Standort und optionalem Bild.
2. **Den Vorgang strukturieren:** Das Anliegen erhält ein Aktenzeichen und einen standardisierten Workflow.
3. **Aufgaben transparent zuordnen:** Verantwortliche Rollen und Bearbeitungsstände sind nachvollziehbar.
4. **Beteiligung ermöglichen:** Bürgerinnen und Bürger können veröffentliche Vorgänge kommentieren und abstimmen.
5. **Entscheidungen dokumentieren:** Ergebnis, Begründung, Maßnahmen und Rechtsmittel können zugeordnet werden.
6. **Verantwortung nachweisen:** Statistiken, Statusverläufe und Benachrichtigungen machen den Bearbeitungsstand ersichtlich.

Die Anwendung verbindet damit drei Perspektiven:

| Perspektive | Ziel |
| --- | --- |
| Bürgerkonto | Anliegen einreichen, eigene Vorgänge verwalten, Beteiligung nutzen |
| Verwaltungskonto | Anliegen prüfen, bearbeiten, zuweisen und entscheiden |
| Öffentliche Ansicht | Anliegen suchen, Status und Statistiken transparent darstellen |

---

## Kernfunktionen

### Öffentliche Oberfläche

- Startseite mit Kennzahlen und neuesten öffentlichen Anliegen
- Listenansicht mit Kategorie- und Statusfiltern sowie Suchfunktion
- Detailansicht mit Beschreibung, Standort, Bild, Workflow und Beteiligung
- Statistikseite mit Gesamtzahlen, Statusverteilung und Jahresübersicht
- Zugang zu Anmeldung, Bürgerregistrierung und Verwaltungsregistrierung

### Anliegenverwaltung

- Kategorien für Mangel, Neubau, Anfrage, Beschwerde, Verbesserung, Umwelt und Sonstiges
- Statusmodell von der Einreichung bis zur Entscheidung oder Ablehnung
- Prioritäten und optionales Gesamtfälligkeitsdatum
- Öffentliches bzw. internes Sichtbarkeitsmerkmal
- Automatische Erzeugung eines siebenstufigen Workflows
- Eindeutiges Aktenzeichen im Format `BP-JAHR-ZUFALLSNUMMER`

### Beteiligung und Entscheidungen

- Öffentliche Kommentare und behördliche Kommentare
- Abstimmung je Bürger und Vorgang
- Einmalige Abstimmung pro Bürger durch Datenbank-`unique_together`
- Entscheidungsergebnis, Begründung, Maßnahmen, Frist und Rechtsmittelbelehrung
- Benachrichtigungen für Status, Kommentare, Abstimmungen, Entscheidungen und Zuweisungen

### Benutzer- und Rollenmodell

- Benutzerprofil mit Kontaktdaten, Adresse, Profilbild und Verwaltungsinformationen
- Rollen: Bürger/in, Amtsträger/in und Administrator
- Django-basierte Authentifizierung
- Separate Registrierungswege für Bürger und Amtsträger
- Geschützter persönlicher Bereich und Verwaltungs-Dashboard

---

## Technologie-Stack

| Ebene | Technologie | Einsatz |
| --- | --- | --- |
| Backend | Python 3.14, Django 6.1 | Routing, Views, ORM, Authentifizierung, Formular- und Sessionverwaltung |
| Datenbank | PostgreSQL 17 | Persistente Anwendungsdaten |
| Frontend | React 19, TypeScript 5.9 | Interaktive Startseite |
| Build-System | Vite 8 | Entwicklung und Produktions-Build der React-Oberfläche |
| Templates | Django Templates, HTML, CSS | Servergerenderte Portal-, Konto- und Verwaltungsseiten |
| CSS | Eigenes Corporate-Design-System | Gemeinsame Komponenten- und Responsive-Regeln |
| Static Assets | WhiteNoise | Komprimierte Auslieferung statischer Dateien |
| Application Server | Gunicorn | WSGI-Betrieb im Web-Container |
| Container | Docker, Docker Compose | Reproduzierbare lokale Laufzeit |
| Frontend-Test | Vitest, Testing Library, jsdom | Komponenten- und Renderingtests |
| Frontend-Qualität | ESLint, TypeScript Compiler | Linting und statische Typprüfung |
| Backend-Test | Django Test Runner | Model-, View- und Workflowtests |

React bildet derzeit gezielt die Startseite ab. Die Mehrzahl der Produktbereiche läuft als servergerenderte Django-Seiten. Änderungen sollten daher beide Integrationswege berücksichtigen.

---

## Architektur

```mermaid
flowchart LR
    Browser[Browser]

    subgraph Compose["Docker Compose"]
        Vite["Vite Dev Server\nPort 5173"]
        Web["Django + Gunicorn\nPort 8000 intern"]
        DB[("PostgreSQL 17\nPort 5432")]
    end

    Browser -->|"HTTP /static/dist"| Vite
    Browser -->|"HTTP :WEB_PORT"| Web
    Web -->|"ORM / psycopg"| DB
    Web -->|"Django-Vite\nEntwicklung oder Build"| Vite
```

### Laufzeitfluss

1. Der Browser ruft Django über den konfigurierten Host-Port auf.
2. Django verarbeitet Routing, Authentication, Views, Formularlogik und ORM-Abfragen.
3. PostgreSQL hält Benutzer, Anliegen, Workflow-Schritte, Kommentare, Abstimmungen und Benachrichtigungen.
4. Die React-Startseite erhält ihre Daten aus Django und wird über Vite beziehungsweise den gebauten Manifest-Output eingebunden.
5. Django-Templates verwenden dasselbe zentrale CSS-Designsystem und ergänzen serverseitige Portal- und Kontofunktionen.

---

## Projektstruktur

```text
buergerportal/
├── accounts/                 # Benutzer, Rollen, Anmeldung und Registrierung
├── config/                   # Django-Projektkonfiguration und globale URLs
├── docs/
│   └── showcase/             # UI-Referenzbilder
├── frontend/
│   ├── src/                  # React-Startseite, Types und Tests
│   └── vite.config.ts        # Vite-Konfiguration
├── portal/                   # Anliegen, Workflow, Beteiligung und Statistiken
│   ├── management/commands/  # Demo-Daten und Wartungsbefehle
│   └── tests/                # Django-Testfälle
├── static/
│   ├── css/                  # Gemeinsames Oberflächen-Design
│   └── js/                   # Progressive Enhancements
├── templates/
│   ├── accounts/             # Login, Registrierung und Profil
│   └── portal/               # Dashboard, Listen, Detail- und Statistikseiten
├── docker-compose.yml        # Lokale Datenbank-, Web- und Vite-Dienste
├── Dockerfile                # Mehrstufiger Frontend-/Backend-Build
├── entrypoint.sh             # Migration, Static Collection und Demo-Seeding
├── Makefile                  # Komfortbefehle für Docker und Django
├── package.json              # Frontend-Abhängigkeiten und Skripte
├── requirements.txt          # Python-Abhängigkeiten
└── manage.py                 # Django-CLI-Einstieg
```

---

## Schnellstart mit Docker

### Voraussetzungen

- Linux mit Bash
- Docker Engine und Docker Compose v2 (`docker compose`)
- Git
- Mindestens 4 GB verfügbarer Arbeitsspeicher für Docker wird empfohlen

### 1. Repository öffnen

```bash
cd /path/to/buergerportal
```

### 2. Lokale Konfiguration erstellen

```bash
cp .env.example .env
```

Passen Sie `.env` vor dem ersten Start an. Entwicklungswerte sind als lokale Platzhalter vorgesehen.

### 3. Anwendung bauen und starten

```bash
docker compose up --build
```

Für einen Start im Hintergrund:

```bash
docker compose up --build -d
```

Beim Start führt der Web-Container automatisch aus:

1. Datenbankverfügbarkeit prüfen
2. Django-Migrationen anwenden
3. Statische Dateien sammeln
4. Demo-Daten einspielen, sofern keine Benutzer existieren
5. Gunicorn starten

### 4. Anwendung öffnen

Standardmäßig:

```text
http://127.0.0.1:8000/
```

Falls `WEB_PORT` in `.env` geändert wurde, verwenden Sie diesen Port:

```text
http://127.0.0.1:<WEB_PORT>/
```

Die aktuell ausgeführten Container können jederzeit geprüft werden:

```bash
docker compose ps
docker compose logs -f web vite
```

---

## Lokaler Zugriff und Demo-Zugänge

Die Demo-Daten werden nur eingespielt, wenn noch keine Benutzer vorhanden sind. Die Zugangsdaten dienen ausschließlich lokalen Tests.

| Rolle | Benutzername | Passwort |
| --- | --- | --- |
| Bürger/in | `max.mueller` | `demo1234` |
| Amtsträger/in | `dr.fischer` | `demo1234` |
| Administrator | `admin` | `admin1234` |

Weitere Demo-Konten sind über das Datenbank-Seeding vorgesehen.

Wichtige Routen:

| Bereich | Route |
| --- | --- |
| Startseite | `/` |
| Anliegenliste | `/portal/antraege/` |
| Neues Anliegen | `/portal/antraege/neu/` |
| Vorgangsdetail | `/portal/antraege/<id>/` |
| Persönliches Dashboard | `/portal/` |
| Verwaltungs-Dashboard | `/portal/behoerden/` |
| Statistiken | `/portal/statistiken/` |
| Anmeldung | `/accounts/login/` |
| Bürgerregistrierung | `/accounts/registrieren/buerger/` |
| Verwaltungsregistrierung | `/accounts/registrieren/amtstraeger/` |
| Profil | `/accounts/profil/` |
| Django-Administration | `/admin/` |

---

## Konfiguration

Die zentrale Umgebungsvariablenvorlage ist `.env.example`.

| Variable | Standard | Beschreibung |
| --- | --- | --- |
| `SECRET_KEY` | Entwicklungsplatzhalter | Signierungsschlüssel für Django; in jeder Umgebung geheim halten |
| `DEBUG` | `True` | Django-Debugmodus; in Produktion zwingend deaktivieren |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Kommagetrennte Liste erlaubter Hostnamen |
| `WEB_PORT` | `8000` | Vom Host erreichbarer Port der Webanwendung |
| `DB_NAME` | `buergerportal` | Datenbankname |
| `DB_USER` | `postgres` | PostgreSQL-Benutzer |
| `DB_PASSWORD` | `postgres` | PostgreSQL-Passwort |
| `DB_HOST` | `db` | Datenbankhost innerhalb der Compose-Netzwerkumgebung |
| `DB_PORT` | `5432` | PostgreSQL-Port |
| `CREATE_SUPERUSER` | `True` | Dokumentierte Beispielvariable; das aktuelle Entrypoint-Seeding verwendet den Demo-Admin |

Beispiel für eine lokale `.env`:

```dotenv
SECRET_KEY=lokaler-entwicklungswert-mindestmassig-lang-und-eindeutig
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
WEB_PORT=8000

DB_NAME=buergerportal
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

CREATE_SUPERUSER=True
```

`.env` darf nicht versioniert werden und ist über `.gitignore` ausgeschlossen.

---

## Entwicklung

### Empfohlener Docker-Workflow

Container neu bauen:

```bash
docker compose build
```

Alle Dienste starten:

```bash
docker compose up -d
```

Logs verfolgen:

```bash
docker compose logs -f web vite
```

Container stoppen:

```bash
docker compose down
```

Container und Datenbankvolumen löschen — **alle lokalen Daten werden unwiderruflich entfernt**:

```bash
docker compose down -v --remove-orphans
```

Django-Shell öffnen:

```bash
docker compose exec web python manage.py shell
```

Shell im Web-Container:

```bash
docker compose exec web bash
```

Migrationen erstellen und anwenden:

```bash
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
```

Demo-Daten neu einspielen:

```bash
docker compose exec web python manage.py demo_data
```

Demo-Daten vollständig zurücksetzen und neu erzeugen:

```bash
docker compose exec web python manage.py demo_data --clear
```

> Der `--clear`-Parameter löscht vorhandene Anträge, Beziehungen und nicht-superuser Konten.

### Frontend ausschließlich lokal

Voraussetzungen:

- Node.js ab Version 22.12
- npm
- Eine erreichbare PostgreSQL-Datenbank für servergerenderte Seiten

```bash
npm ci
npm run dev
```

Vite lauscht standardmäßig unter `http://127.0.0.1:5173/`. Für den vollständigen Gesamtbetrieb ist Docker Compose der empfohlene Weg, da dort Datenbank, Vite und Django gemeinsam konfiguriert werden.

---

## Qualität und Tests

### Frontend-Prüfungen

```bash
npm run lint
npm run typecheck
npm test
npm run build
```

Die Buildprüfung führt zuerst die TypeScript-Typprüfung und anschließend den Vite-Produktionsbuild aus.

### Django-Tests

```bash
docker compose exec web python manage.py test
```

Migrationen strukturell validieren:

```bash
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py migrate --check
```

### Gesamtlauf

Mit vorhandener Make-Umgebung:

```bash
make test
```

Der Make-Task führt Backend- und Frontend-Tests innerhalb der Compose-Umgebung aus.

Vor einem Merge sollten mindestens folgende Prüfungen erfolgreich sein:

- Frontend-Lint
- Frontend-Typprüfung
- Frontend-Tests
- Frontend-Produktionsbuild
- Django-Tests
- Migrationen ohne nicht erzeugte Änderungen

---

## Datenbank und Seed-Daten

PostgreSQL 17 läuft als eigener Compose-Dienst. Das persistente Datenvolumen heißt `postgres_data`.

Start, Migration und Demodaten werden durch `entrypoint.sh` koordiniert:

```text
Datenbank erreichbar
    -> migrate
    -> collectstatic
    -> Benutzer prüfen
    -> bei leerer Datenbank demo_data ausführen
    -> Gunicorn starten
```

Der Seed erzeugt realistische historische und aktuelle Testdaten:

- Bürgerkonten
- Amtsträgerkonten
- Einen Admin
- Anliegen über mehrere Kategorien
- Workflow-Schritte
- Kommentare
- Abstimmungen
- Entscheidungen
- Benachrichtigungen

Die Demo-Daten sind keine echten Bürgerdaten. Derzeit werden Münchner Beispieladressen und neutrale Beispieltexte verwendet.

---

## Oberflächenübersicht

Die Screenshots zeigen die lokale Demo-Anwendung. Angezeigte Kennzahlen, Vorgänge, Namen, Orte, Kommentare und Termine stammen aus Beispieldaten; sie dokumentieren weder reale Verwaltungsfälle noch einen produktiven Betrieb. Die Bilder illustrieren die Oberfläche und belegen keine rechtliche Wirksamkeit, Barrierefreiheit oder tatsächliche Berechtigungsprüfung.

### Öffentliche Ansichten

**Startseite** – Einstieg, Kennzahlen und kompakte Vorschau des Beteiligungsablaufs.

<p align="center">
  <img src="docs/showcase/01-startseite.png" alt="BürgerPortal-Startseite" width="100%">
</p>

**Anliegenliste** – Suche, Kategorie- und Statusfilter sowie Beispielkarten mit Vorgangsstatus.

<p align="center">
  <img src="docs/showcase/02-anliegenliste.png" alt="Öffentliche Anliegenliste mit Suche und Statusfiltern" width="100%">
</p>

**Statistikbericht** – Kennzahlen, Diagramme und Jahrgangsübersicht des Demo-Datenbestands.

<p align="center">
  <img src="docs/showcase/03-statistiken.png" alt="Statistikseite mit Kennzahlen, Diagrammen und Jahresübersicht" width="100%">
</p>

### Anmeldung und Registrierung

**Anmeldung** – Leeres Anmeldeformular mit Eingabehinweisen.

<p align="center">
  <img src="docs/showcase/04-anmeldung.png" alt="Anmeldeseite" width="100%">
</p>

**Bürgerregistrierung** – Formularfelder für Konto- und Kontaktdaten sowie Datenschutzeinwilligung.

<p align="center">
  <img src="docs/showcase/09-buergerregistrierung.png" alt="Registrierungsformular für ein Bürgerkonto" width="100%">
</p>

**Registrierung für Amtsträgerinnen und Amtsträger** – Behörden- und Dienstangaben mit Hinweis auf die vorgesehene Freischaltung.

<p align="center">
  <img src="docs/showcase/10-behoerdenregistrierung.png" alt="Registrierungsformular für ein Verwaltungskonto" width="100%">
</p>

Die folgenden beiden Bilder sind zusätzliche Aufnahmen derselben Registrierungsformulare, keine weiteren Registrierungsfunktionen.

<p align="center">
  <img src="docs/showcase/05-buergerkonto.png" alt="Zusätzliche Aufnahme des Formulars für die Bürgerregistrierung" width="100%">
</p>

<p align="center">
  <img src="docs/showcase/06-verwaltungskonto.png" alt="Zusätzliche Aufnahme des Formulars für die Amtsträgerregistrierung" width="100%">
</p>

### Beispielvorgang und Bearbeitungsablauf

**Beispielvorgang** – Detailansicht eines Demo-Anliegens mit Status, Beschreibung, Frist, Abstimmung und Kommentaren.

<p align="center">
  <img src="docs/showcase/08-beispielanliegen.png" alt="Demo-Anliegen mit Status, Beschreibung, Metadaten, Abstimmung und Kommentaren" width="100%">
</p>

**Siebenstufiger Workflow** – Zuständigkeiten, Fristen und Status vom Eingang bis zur Bekanntmachung; der Screenshot zeigt den Workflow-Ausschnitt der Vorgangsseite.

<p align="center">
  <img src="docs/showcase/11-workflow.png" alt="Siebenstufiger Bearbeitungsworkflow eines Beispielanliegens" width="100%">
</p>

**Kompakte Vorgangsansicht** – Eine weitere Aufnahme eines Demo-Vorgangs mit Kennung, Fortschritt und dem Beginn des Workflows.

<p align="center">
  <img src="docs/showcase/07-fallakte-workflow.png" alt="Demo-Vorgang mit Beispieldaten und sichtbarem Beginn des Bearbeitungsworkflows" width="100%">
</p>

---

## Betrieb und Wartung

### Container verwalten

```bash
docker compose ps
docker compose start
docker compose stop
docker compose restart web
docker compose logs --tail=200 web
```

### Datenbankwartung

PostgreSQL-Datenbankzugriff prüfen:

```bash
docker compose exec db pg_isready -U postgres
```

PostgreSQL-Shell öffnen:

```bash
docker compose exec db psql -U postgres -d buergerportal
```

### Updates nach Codeänderungen

Für Änderungen am Frontend oder Docker-Build:

```bash
docker compose build vite web
docker compose up -d --force-recreate vite web
```

Für reine Django-Änderungen:

```bash
docker compose restart web
docker compose exec web python manage.py migrate
```

### Sicherungskopie

Lokalen PostgreSQL-Dump erstellen:

```bash
docker compose exec -T db pg_dump -U postgres buergerportal > buergerportal.dump
```

Dump wiederherstellen:

```bash
docker compose exec -T db psql -U postgres -d buergerportal < buergerportal.dump
```

Vor Wiederherstellungen ist ein zusätzliches Backup der vorhandenen Datenbank erforderlich.

---

## Sicherheit und Produktionsgrenzen

Dieses Repository enthält einen lokalen Entwicklungsstand und benötigt vor einem öffentlichen Einsatz weitere Maßnahmen.

### Vor produktiver Nutzung prüfen

- Einen starken, eindeutigen `SECRET_KEY` bereitstellen
- `DEBUG=False` setzen
- `ALLOWED_HOSTS` auf konkrete Domains begrenzen
- Sichere Datenbankpasswörter und Secret-Management verwenden
- HTTPS/TLS und sichere Header konfigurieren
- CSRF-, Session-, Cookie- und Passwortsicherheitsregeln prüfen
- Upload-Typen, Dateigröße und Malware-Schutz validieren
- Rollenberechtigungen serverseitig konsistent absichern
- Rate Limits gegen Anmeldung, Registrierung und Abstimmungen ergänzen
- Logging, Monitoring und Fehlertracing einrichten
- Backup-, Restore- und Disaster-Recovery-Verfahren testen
- Datenspeicherung, Löschung und Aufbewahrung DSGVO-konform planen
- Barrierefreiheit, Datenschutztexte und Impressum fachlich prüfen
- Security-Headers, Dependency-Scanning und Secret-Scanning automatisieren
- Staging- und Produktionsumgebungen von lokalen Demo-Daten trennen

### Bekannte Architekturgrenzen

- Demo-Zugangsdaten sind absichtlich einfach und dürfen nicht produktiv verwendet werden
- Die gesetzten Anwendungsgrenzen sind kein Ersatz für behördliche Betriebs- und Freigabeprozesse
- Die Demo-Inhalte sind keine realen Vorgänge oder Beweisdaten
- Das Projekt weist keine produktionsgeprüfte High-Availability- oder Skalierungsarchitektur nach
- Externe E-Mail-, Identitäts-, Datenschutz- oder Signaturdienste sind nicht Teil des lokalen Stacks

---

## Fehlerdiagnose

### Port ist bereits belegt

```bash
WEB_PORT=8002 docker compose up -d
```

Alternativ `WEB_PORT=8002` in `.env` setzen und die Container neu starten.

### Datenbank startet nicht

```bash
docker compose ps
docker compose logs db
docker compose exec db pg_isready -U postgres
```

Bei einer beschädigten lokalen Datenbank kann die Datenbank mit allen Demo-Daten zurückgesetzt werden:

```bash
docker compose down -v
docker compose up --build
```

### Migration oder Staticfiles fehlen

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py collectstatic --noinput
docker compose restart web
```

### Vite oder React zeigt keinen aktualisierten Stand

```bash
docker compose restart vite
docker compose logs -f vite
docker compose exec vite npm run build
```

Bei Build-Problemen im Container:

```bash
docker compose build --no-cache vite web
docker compose up -d --force-recreate vite web
```

### npm-Pakete neu installieren

Wenn ein Installations- oder Buildfehler auf fehlende Pakete oder Abweichungen zur `package-lock.json` hinweist, installiere die festgelegten Abhängigkeiten neu und wiederhole den Build:

```bash
npm ci
npm run build
```

---

## Lizenz

Dieses Projekt steht unter der projektspezifischen [Private Testing License](LICENSE). Der Quellcode kann aus dem offiziellen öffentlichen Repository bezogen und ausschließlich privat sowie nicht-kommerziell geprüft und getestet werden. Änderungen sind nur für diesen privaten Testzweck gestattet.

Kommerzielle oder geschäftliche Nutzung, Produktiveinsatz, öffentlicher Betrieb sowie Weitergabe, erneute Veröffentlichung und Unterlizenzierung sind nicht gestattet. Die Lizenz ist eine individuelle, nicht standardisierte Lizenz und keine Open-Source-Lizenz. Drittanbieterkomponenten können eigenen Lizenzbedingungen unterliegen.
