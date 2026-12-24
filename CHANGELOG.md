# Änderungen

Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionierung [SemVer](https://semver.org/lang/de/).

## [Unveröffentlicht]

### Vor dem Umstieg beachten

- Migration `portal.0004` ergänzt Koordinaten und Stadtbezirk. Bestehende Anliegen behalten ihre Ortsangabe, erscheinen aber erst auf der Karte, wenn sie Koordinaten haben.
- Die Anwendung braucht jetzt einen Mailserver: `MAIL_HOST` und `MAIL_ABSENDER` sind in Produktion Pflicht, siehe [docs/betrieb.md](docs/betrieb.md#e-mail).
- Migration `accounts.0005` macht E-Mail-Adressen eindeutig. Teilen sich Konten eine Adresse, bricht sie ab und nennt die Benutzernamen. Bestehende Adressen gelten als bestätigt.
- Migration `portal.0006` bringt Status, Schritte und Abstimmung älterer Vorgänge in Einklang. Vertagte Vorgänge sind danach wieder offen.
- Den Status ändert nur noch der Ablauf. Im Django-Admin sind Status, Schritte und Entscheidungen schreibgeschützt.
- Ein vorgeschalteter Server oder Zwischenspeicher muss für `/static/karte/leipzig.pmtiles` Teilabrufe (`Range`) durchreichen, siehe [docs/betrieb.md](docs/betrieb.md#karte).

### Neu

- Karte von Leipzig mit OpenLayers: Anliegen filtern, gruppieren und auswählen, Stadtbezirke vergleichen, Jahre einzeln ansehen oder abspielen, eigenen Standort anzeigen
- Eigene Kartendaten aus OpenStreetMap im Design des Portals; kein fremder Kartendienst, keine Weitergabe von Adressen der Besucher
- Ort beim Einreichen auf der Karte markieren, mit Vorschlag der nächsten Straße
- Fallakte mit Lagekarte und Anliegen in der Nähe, die Abstimmung steht jetzt oben
- Stadtbezirke in Liste, Statistik und CSV
- Browsertests mit Playwright und axe prüfen die Demo vor jeder Veröffentlichung, in der CI in Chrome, Firefox und WebKit
- Bestätigung der E-Mail-Adresse per Link, bei der Registrierung und nach einer Änderung im Profil
- „Passwort vergessen“: Link per E-Mail, eine Stunde gültig; ein neues Passwort beendet andere Anmeldungen und hebt die Anmeldesperre auf
- E-Mail bei jeder Änderung des Passworts
- Die Entwicklungsumgebung fängt alle E-Mails in einem eigenen Postfach ab (Mailpit)
- Seite „Nachrichten“ mit allen Benachrichtigungen, auch den gelesenen
- Verwaltung: Filter für überschrittene Fristen, Rückzug eines Anliegens und Verlängern einer laufenden Abstimmung
- Liste zeigt auf Wunsch nur Anliegen, deren Abstimmung gerade läuft
- Statistikseite von Grund auf neu: Dauer bis zur Entscheidung mit Verteilung, Ergebnisse nach Thema, Eingang und Entscheidung je Jahr, offene Anliegen und Vergleich mit dem Bürgervotum
- Alle öffentlichen Anliegen als CSV zum Nachrechnen, ohne Namen und Freitext
- Startseite als 3D-Modell von Leipzig bei Nacht: 24.000 Gebäude aus amtlichen Daten, jedes öffentliche Anliegen ist ein Licht an seinem echten Ort. Beim Scrollen fliegt die Kamera zu einem entschiedenen Anliegen und erzählt seinen Weg durch die sieben Schritte. Die Animation lässt sich anhalten; ohne WebGL oder im Datensparmodus erscheint ein Standbild, bei reduzierter Bewegung wechseln die Bilder ohne Flug
- Schnellsuche auf jeder Seite mit Strg+K oder /: findet Anliegen und Seiten beim Tippen, auch ohne Umlaute und ganz mit der Tastatur
- Fließende Seitenwechsel: Beim Öffnen eines Anliegens wandert sein Titel aus der Liste an die neue Stelle
- Startseite mit Suche, laufendem Vorgang samt Frist und Abstimmungsstand und mittlerer Dauer bis zur Entscheidung
- Eigenes Zeichen mit Neuem Rathaus und City-Hochhaus statt des Buchstabens „B“, in Kopf- und Fußbereich und als Symbol im Browser; bewusst nicht das Stadtwappen, das der Stadt vorbehalten ist
- Einheitliche Symbole statt Emojis, neuer Fußbereich, gemeinsames Gerüst für Anmelden und Registrieren
- Verwaltungsübersicht zeigt ungelesene Benachrichtigungen; bisher war dort nur ihre Anzahl zu sehen
- Demo-Daten enthalten Benachrichtigungen, die zu Kommentaren, Schritten und Abstimmungen der Vorgänge passen
- Demo-Daten: Antworten der Behörde und Notizen im Bearbeitungsablauf passen zum Schritt und zu den Beiträgen davor

### Geändert

- Der Name lautet jetzt „Bürger Portal Leipzig“ und steht an einer Stelle in den Einstellungen (`PORTAL_NAME`)
- Demo mit 129 verschiedenen Anliegen an echten Leipziger Orten statt wiederkehrender Beispiele aus Musterstadt
- Übersichten für Bürger und Verwaltung ruhiger gestaltet, Arbeitsliste ohne abgeschnittene Spalte
- Demo mit 80 zusätzlichen Stimmberechtigten und zur Kategorie passenden Zuständigkeiten; Dauer, Fristen und Ergebnisse hängen glaubwürdig zusammen
- Mittlere Dauer ist jetzt überall der Median statt des Durchschnitts
- Entscheidungen zählen in der Statistik im Jahr der Entscheidung statt im Jahr der Einreichung
- Eine Vertagung ist vorläufig und lässt eine endgültige Entscheidung zu; abgelehnte Anliegen behalten den Status „Abgelehnt“
- Die E-Mail-Adresse ändert man auf einer eigenen Seite und mit dem aktuellen Passwort
- Registrierung und Profil verraten nicht mehr, dass eine E-Mail-Adresse schon verwendet wird; das erfährt nur der Inhaber per E-Mail
- Das Kennzeichen „Verifiziert“ entfällt bei Bürgerkonten, weil sie niemand prüft
- Karte und Statistik nennen Anliegen, die nicht auf der Karte markiert sind; die Liste zeigt sie über den Bezirksfilter
- Die Suche der Karte findet auch Wörter aus der Beschreibung
- Lange Diskussionen werden geblättert, Kartendaten zwischengespeichert
- Filterlisten laden erst auf Knopfdruck neu, damit sie sich mit der Tastatur bedienen lassen
- Die Diagramme kommen fertig vom Server und funktionieren ohne Skript; Chart.js entfällt

### Behoben

- Ablauf: Nach einer frühen Entscheidung setzten spätere Schritte den Status zurück und öffneten die Abstimmung erneut
- Ablauf: Vorgänge ließen sich ohne Entscheidung abschließen; zurückgezogene blieben überfällig und zur Abstimmung offen
- Ablauf: Eine veraltete Seite überschrieb neuere Angaben zu Status, Zuständigkeit und Abstimmung
- Ablauf: Während einer verspätet begonnenen Abstimmung galt der Vorgang als überfällig
- Anmeldesperre hinter einem Proxy: Fünf Fehlversuche sperrten ein Konto für alle, weil jede Anfrage dieselbe Adresse hatte
- Fotos mancher Smartphones (JPEG mit mehreren Bildern) führten zu einem Serverfehler, ebenso ein Nullzeichen in der Adresse und gleichzeitige Registrierungen
- Nach einer abgelaufenen Sitzung endeten Abstimmen und Kommentieren auf einer leeren Fehlerseite, und eingegebene Texte gingen verloren
- „Alle gelesen“ verwarf Nachrichten, die niemand sehen konnte
- Daten zwischen Mitternacht und ein Uhr zeigten auf Startseite und Karte den Vortag
- Statistik: Säulen für Eingang und Entscheidung lagen übereinander; auf Touchgeräten verschwanden die Werte beim Loslassen
- Karte: Auf dem Handy blieb die Auswahl außerhalb des Bildes, Anliegen am selben Ort ließen sich nicht öffnen, Eingaben während des Ladens gingen verloren
- Ohne JavaScript und im Druck blieben Anliegen unsichtbar; Farben mit Bedeutung fehlten im Kontrastmodus
- `DB_POOL_MAX`, `HSTS_SUBDOMAINS` und `HSTS_PRELOAD` wirkten im Produktions-Stack nicht
- „Mein Bereich“ zeigte nur die acht neuesten eigenen Anliegen; ältere waren dort nicht erreichbar
- Die Zahl der laufenden Abstimmungen in „Mein Bereich“ blieb bei fünf stehen
- Unter Windows bemerkte der Entwicklungsserver Änderungen am Frontend erst nach einem Neustart
- Navigation, Verwaltungsfilter und Karten liefen bei mittleren Bildschirmbreiten über den Rand

## [2.0.0] – 2026-12-23

### Vor dem Umstieg beachten

- PostgreSQL 19 ersetzt 17 und verwendet ein neues Volume, siehe [docs/betrieb.md](docs/betrieb.md#umstieg-von-version-1-postgresql-17).
- `docker-compose.yml` heißt jetzt `compose.yaml`; `requirements.txt` und `entrypoint.sh` entfallen.
- `DJANGO_SETTINGS_MODULE` ist `config.settings.development` oder `config.settings.production`.
- Neue Passwörter brauchen mindestens 12 Zeichen. Bestehende bleiben gültig.

### Behoben

- Detailseite stürzte ab, wenn eine Abstimmung lief und noch niemand abgestimmt hatte.
- Stimmen wurden auch ohne laufende Abstimmung und nach Fristende angenommen.
- Nicht freigeschaltete Amtsträger konnten Vorgänge bearbeiten, wenn sie eine Sitzung hatten.
- Eine zweite Entscheidung zu einem Anliegen führte zu einem Serverfehler.
- Beliebige statt nur aktive Schritte ließen sich abschließen; ohne neue Frist scheiterte das Abschließen ohne Hinweis.
- Kommentar- und Stimmenzahlen in Listen vervielfachten sich gegenseitig.
- Enthaltungen fehlten in der Anzeige.
- Startseite zählte interne Anliegen mit.
- Abmelden und „Alle gelesen“ waren per GET und damit von fremden Seiten auslösbar.
- „Bearbeiten“ öffnete ein leeres Formular statt des eigenen Anliegens.
- Der Dienstausweis wurde bei der Registrierung abgefragt, aber verworfen.
- Mehrere Seiten waren auf Smartphones breiter als der Bildschirm; in der Statistik fehlten die Balken der Kategorien.
- Jeder Start mit `make up` legte die Demo-Daten erneut an.

### Neu

- [Live-Demo](https://wm87.github.io/buergerportal/) auf GitHub Pages mit Ansichten für Gäste, Bürger und Verwaltung, automatisch aus `main` erzeugt
- Eigene Anliegen bearbeiten, Passwort ändern, Benachrichtigung bei Zuweisung und Statuswechsel
- Abstimmung öffnet und schließt mit dem Beteiligungsschritt
- Anmeldesperre, Content-Security-Policy, geschützte Auslieferung von Uploads, Entfernen von Bildmetadaten
- Zustandsprüfungen, JSON-Protokolle mit Request-ID, gehärteter Produktions-Stack
- Testsuite mit Abdeckungsgrenze, strikte Typprüfung, CI

### Geändert

- Alle Abhängigkeiten auf dem neuesten verträglichen Stand; psycopg 3 ersetzt psycopg2
- Schriften und Chart.js kommen vom eigenen Server statt von Google und cdnjs
- Demo-Daten spielen in der fiktiven Stadt Musterstadt statt in einer echten Kommune
- Interne Anliegen antworten Unbefugten mit 404 statt mit einem Hinweis auf ihre Existenz

### Entfernt

- `django-crispy-forms`, `crispy-bootstrap5` (ungenutzt) und `django-widget-tweaks`

[Unveröffentlicht]: https://github.com/wm87/buergerportal/compare/v2.0.0...main
[2.0.0]: https://github.com/wm87/buergerportal/releases/tag/v2.0.0
