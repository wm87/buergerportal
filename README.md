# BürgerPortal

**Digitale Bürgerbeteiligung – transparent, nachvollziehbar und wirksam.** BürgerPortal verbindet öffentliche Anliegen, Beteiligung und Verwaltungsabläufe in einer Webanwendung. Bürgerinnen und Bürger können Vorgänge verfolgen; Verwaltungsteams erhalten eine Arbeitsoberfläche für Prüfung, Zuständigkeiten und Status.

Das Repository enthält die Anwendung und eine lokale Entwicklungsumgebung. Es ist keine Aussage über den Einsatz bei einer konkreten Behörde, die rechtliche Wirksamkeit eines Verfahrens oder eine zertifizierte beziehungsweise produktionsreife Betriebsumgebung.

> **Technischer Überblick:** Django mit PostgreSQL, servergerenderte Portal- und Kontoseiten sowie eine React-/TypeScript-Startseite, die mit Vite entwickelt und gebaut wird.

## Inhalt

- [Produkt und Arbeitsablauf](#produkt-und-arbeitsablauf)
- [Oberflächen-Showcase](#oberflächen-showcase)
- [Technologie und Architektur](#technologie-und-architektur)
- [Schnellstart](#schnellstart)
- [Entwicklung und Tests](#entwicklung-und-tests)
- [Projektstruktur](#projektstruktur)
- [Betriebsstatus und Grenzen](#betriebsstatus-und-grenzen)
- [Lizenz und Nutzung](#lizenz-und-nutzung)

## Produkt und Arbeitsablauf

BürgerPortal bildet einen nachvollziehbaren Ablauf für Anliegen ab:

1. **Einreichen:** Eine Person beschreibt ein Anliegen und übermittelt es über das Portal.
2. **Eingang und Vorprüfung:** Das Anliegen wird erfasst und kann auf Vollständigkeit geprüft werden.
3. **Fachliche Prüfung:** Eine zuständige Stelle bearbeitet und dokumentiert den Vorgang.
4. **Beteiligung:** Öffentliche Ansichten können Diskussion und Abstimmung zu einem Anliegen darstellen.
5. **Entscheidung vorbereiten:** Ergebnisse und Bearbeitungsstand werden im Ablauf zusammengeführt.
6. **Entscheiden:** Der Workflow sieht einen abschließenden Entscheidungsschritt vor.
7. **Bekanntmachen und umsetzen:** Der Abschluss kann im Vorgang dokumentiert werden.

Die konkreten Rechte, Zuständigkeiten und Statusübergänge richten sich nach der Anwendungskonfiguration. Die Software allein gewährleistet weder die rechtliche Gültigkeit eines Verwaltungsverfahrens noch, dass eine Behörde einen bestimmten Schritt oder ein bestimmtes Ergebnis liefert.

### Bereiche und Einstiegspunkte

| Bereich | Route | Zweck |
| --- | --- | --- |
| Startseite | `/` | Produktüberblick und Einstieg |
| Öffentliche Anliegen | `/portal/antraege/` | Anliegen ansehen und durchsuchen |
| Anliegen einreichen | `/portal/antraege/neu/` | Formular für neue Anliegen |
| Vorgangsdetail | `/portal/antraege/<id>/` | Beschreibung, Bearbeitungsablauf und Beteiligung |
| Statistiken | `/portal/statistiken/` | Kennzahlen, Diagramme und Jahresübersicht |
| Bürgerbereich | `/portal/` | Persönlicher Bereich für Bürgerkonten |
| Verwaltungsbereich | `/portal/behoerden/` | Arbeitsübersicht für Verwaltungskonten |
| Anmeldung | `/accounts/login/` | Bestehende Konten anmelden |
| Bürgerregistrierung | `/accounts/registrieren/buerger/` | Bürgerkonto registrieren |
| Verwaltungsregistrierung | `/accounts/registrieren/amtstraeger/` | Registrierung eines Verwaltungskontos |
| Profil | `/accounts/profil/` | Kontoprofil ansehen und bearbeiten |

Die Routen sind relative Pfade der lokalen Anwendung. Zugriff und verfügbare Aktionen können eine Anmeldung oder passende Berechtigungen voraussetzen.

## Oberflächen-Showcase

Die Galerie zeigt aktuelle öffentliche Oberflächen und Kontoeinstiege aus der lokalen Anwendung. Für die Listen- und Vorgangsaufnahmen wurden dynamische Titel, Beschreibungen, Standorte sowie Identitäts- und Kommentartexte im Browser durch neutrale Beispieldaten ersetzt; die Anwendungs- und Datenbankdaten wurden dabei nicht verändert. Screenshots dokumentieren die Oberfläche, nicht externe Integrationen oder produktive Betriebszusagen.

### Öffentliche Produktoberflächen

**Startseite** — Produktüberblick, Kennzahlen und Einstieg in den Beteiligungsprozess.

<p align="center">
  <img src="docs/showcase/01-startseite.png" alt="BürgerPortal-Startseite mit Einstieg und Kennzahlen" width="100%">
</p>

**Öffentliche Anliegenliste** — Suche, Filter und nachvollziehbare Statusinformationen.

<p align="center">
  <img src="docs/showcase/02-anliegenliste.png" alt="Öffentliche Liste der Anliegen mit Suche und Statusfiltern" width="100%">
</p>

<details>
  <summary>Vollständigen Statistikbericht mit Kennzahlen und Diagrammen öffnen</summary>
  <br>
  <img src="docs/showcase/03-statistiken.png" alt="Vollständige Statistikseite mit Kennzahlen, Diagrammen und Jahrgangsübersicht" width="100%">
</details>

### Vorgang und Bearbeitungsablauf

<details>
  <summary>Anonymisierte Vorgangsansicht öffnen</summary>
  <br>
  Aktueller Auszug einer öffentlichen Vorgangsansicht mit Status, Fortschritt und Workflow-Schritten. Inhalte und Kennung sind für die Aufnahme anonymisiert.
  <br><br>
  <img src="docs/showcase/07-fallakte-workflow.png" alt="Anonymisierte Vorgangsansicht mit Bearbeitungsfortschritt und Workflow" width="100%">
</details>

### Anmeldung und Kontoeinstiege

<table>
  <tr>
    <td width="50%"><strong>Anmeldung</strong><br>Zugang für bestehende Konten.<br><img src="docs/showcase/04-anmeldung.png" alt="Aktuelle Anmeldeseite" width="100%"></td>
    <td width="50%"><strong>Bürgerregistrierung</strong><br>Registrierungsformular für Bürgerkonten.<br><img src="docs/showcase/05-buergerkonto.png" alt="Aktuelles Registrierungsformular für ein Bürgerkonto" width="100%"></td>
  </tr>
  <tr>
    <td colspan="2">
      <p align="center"><strong>Verwaltungsregistrierung</strong><br>Registrierung mit administrativer Prüfung.<br><img src="docs/showcase/06-verwaltungskonto.png" alt="Aktuelles Registrierungsformular für ein Verwaltungskonto" width="50%"></p>
    </td>
  </tr>
</table>

> **Zugriffsgeschützte Ansichten:** Bürger- und Verwaltungs-Dashboards sowie das Formular zum Einreichen eines Anliegens sind in dieser Galerie nicht abgebildet. Diese Bereiche erfordern eine Anmeldung; für die Aufnahmen wurde keine authentifizierte Sitzung verwendet. Die zugehörigen Routen und Funktionen sind in der Übersicht dokumentiert.

## Technologie und Architektur

| Ebene | Technologie | Verantwortung |
| --- | --- | --- |
| Serveranwendung | Python, Django | Routing, Authentifizierung, Datenmodell, Geschäftslogik und servergerenderte Seiten |
| Datenbank | PostgreSQL | Persistente Anwendungsdaten |
| Startseite | React, TypeScript, Vite | Frontend-Entwicklung und Build der React-Startseite |
| Weitere Seiten | Django Templates, HTML/CSS | Portal-, Statistik-, Formular- und Kontoseiten |
| Gemeinsames Corporate Design | Gemeinsames CSS-Designsystem (`static/css/main.css`) | Farb-, Typografie-, Komponenten- und Responsive-Regeln für React- und Django-Oberflächen |
| Laufzeit für Entwicklung | Docker Compose | Lokale Web-, Datenbank- und Frontend-Dienste |
| Frontend-Prüfungen | ESLint, TypeScript, Vitest | Linting, Typprüfung und JavaScript-/TypeScript-Tests |
| Backend-Prüfungen | Django Test Runner | Tests für Django-Anwendungen und Geschäftslogik |

```text
Browser
  ├── React-/TypeScript-Startseite (Vite-Build)
  └── Django-gerenderte Portal-, Statistik- und Kontoseiten
           ├── Django-Views, Authentifizierung und Geschäftslogik
           └── PostgreSQL
```

React ist derzeit nicht die Implementierung sämtlicher Seiten: Der Großteil des Portals wird serverseitig durch Django gerendert. Das ist bei Änderungen an UI oder Architektur zu berücksichtigen.

## Schnellstart

Der empfohlene Einstieg ist Docker Compose. Dafür werden Docker Desktop mit Compose-Unterstützung und Git benötigt.

```powershell
git clone <repository-url>
cd buergerportal
Copy-Item .env.example .env
docker compose up --build
```

Öffne anschließend standardmäßig `http://127.0.0.1:8000/`. Der lokale Port lässt sich über `WEB_PORT` in `.env` ändern; maßgeblich ist die Compose-Konfiguration deiner Arbeitskopie.

Vor einem produktiven oder öffentlich erreichbaren Einsatz:

- `.env` mit eigenen, ausreichend starken Werten konfigurieren und niemals committen.
- Sicherstellen, dass `DEBUG` deaktiviert und `ALLOWED_HOSTS` korrekt gesetzt ist.
- Datenbank, statische Dateien, Medien, E-Mail, Backups, Logs und Monitoring für den Zielbetrieb konfigurieren.
- Sicherheits- und Datenschutzanforderungen eigenständig prüfen; siehe [Betriebsstatus und Grenzen](#betriebsstatus-und-grenzen).

### Ohne Docker entwickeln

Für lokale Frontend-Arbeit kann das npm-Projekt separat installiert und gestartet werden:

```powershell
npm ci
npm run dev
```

Für die Django-Seiten werden zusätzlich eine passende Python-Umgebung, die in den Projektabhängigkeiten aufgeführten Pakete und eine erreichbare PostgreSQL-Datenbank benötigt. Die Compose-Umgebung ist der reproduzierbare Standardweg, wenn kein lokaler Backend-Stack eingerichtet ist.

## Entwicklung und Tests

Verfügbare npm-Skripte stehen in `package.json`. Die üblichen Prüfungen lassen sich aus dem Projektverzeichnis ausführen:

```powershell
npm run lint
npm run typecheck
npm test
npm run build
```

Die Django-Tests laufen in der Compose-Webanwendung:

```powershell
docker compose exec -T web python manage.py test
```

Für Änderungen an Migrationen zusätzlich prüfen:

```powershell
docker compose exec -T web python manage.py makemigrations --check --dry-run
```

Vor einem Pull Request sollten die zum Änderungsbereich passenden Frontend- und Backend-Prüfungen ausgeführt werden. Ein erfolgreicher lokaler Testlauf ersetzt keine Prüfung von Deployment-Konfiguration, Datenmigrationen oder realen Berechtigungsmodellen.

## Projektstruktur

```text
.
├── accounts/                 # Konten, Anmeldung und Registrierung
├── config/                   # Django-Projektkonfiguration und URL-Routing
├── docs/
│   └── showcase/             # Anonymisierte UI-Screenshots für diese README
├── portal/                   # Portalmodelle, Views, Tests und Geschäftslogik
├── frontend/
│   ├── src/                   # React-/TypeScript-Startseite und Tests
│   └── vite.config.ts         # Vite-Konfiguration
├── static/                    # CSS, JavaScript und statische Assets
├── templates/                 # Django-Templates für Portal und Konten
├── docker-compose.yml         # Lokale Dienste
├── Dockerfile                 # Container-Build
├── package.json               # npm-Skripte und Frontend-Abhängigkeiten
├── requirements.txt           # Python-Abhängigkeiten
└── README.md
```

Die tatsächliche Struktur kann sich mit der Weiterentwicklung ändern. Neue Funktionalität sollte in der passenden Django-App beziehungsweise im bestehenden React-Einstieg ergänzt werden, statt parallele Implementierungen derselben Funktion einzuführen.

## Betriebsstatus und Grenzen

BürgerPortal ist als entwickelbare Webanwendung mit lokalen Compose-Diensten und Beispieldaten dokumentiert. Diese README behauptet keine unabhängige Sicherheitsprüfung, Zertifizierung oder produktionsreife Bereitstellung.

- Aussagen zu Hosting, Verfügbarkeit, Reaktionszeiten, Support, Datenschutzkonformität, Barrierefreiheit oder Sicherheitsstandards müssen vor einer externen Zusicherung technisch und organisatorisch geprüft werden.
- Rechtliche Platzhalter oder Links in der Oberfläche sind kein Ersatz für vollständige, geprüfte Rechtstexte.
- Demo-Daten und Screenshots veranschaulichen die Oberfläche und sind keine realen Verwaltungsfälle.
- Vor einem Einsatz mit echten personenbezogenen Daten sind unter anderem Berechtigungen, Aufbewahrung und Löschung, Protokollierung, Zugriffsschutz, Backups, Wiederherstellung und geltende rechtliche Pflichten zu prüfen.

## Lizenz und Nutzung

**Proprietäre Software. Kommerzielle Nutzung ist nicht gestattet. Derzeit wird keine kommerzielle Lizenz angeboten.**

Das Repository gewährt keine allgemeine Nutzungserlaubnis, auch keine pauschale nicht-kommerzielle Lizenz. Alle Rechte verbleiben beim Rechteinhaber, soweit sie nicht zwingend gesetzlich eingeschränkt sind. Eine Nutzung, Vervielfältigung, Veränderung, Verbreitung, öffentliche Bereitstellung oder Einbindung in eigene Dienste erfordert eine ausdrückliche schriftliche Genehmigung, soweit sie nicht bereits gesetzlich erlaubt ist.

- **Rechteinhaber:** wm87
- **Kontakt:** [mwf102.m@gmail.com](mailto:mwf102.m@gmail.com)
- **Lizenztext:** [LICENSE](LICENSE)

Abhängigkeiten Dritter können eigenen Lizenzen unterliegen; diese werden durch den proprietären Lizenzhinweis des Projekts nicht ersetzt.
