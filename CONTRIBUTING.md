# Mitwirken

1. Umgebung starten: `docker compose up --build`
2. Hooks einrichten: `uvx pre-commit install`
3. Änderung mit Test umsetzen
4. `make check` ausführen (die einzelnen Befehle stehen in der [README](README.md#entwicklung))

## Regeln

- **Fachregeln gehören in `portal/services.py`**, nicht in Views, Formulare oder Templates.
- **Jede Rechteprüfung nutzt `kann_verwalten`.** `ist_amtstraeger` sagt nur, welche Rolle ein Konto trägt, nicht ob es freigeschaltet ist.
- **Kein Inline-Code in Templates.** `style="…"`, `onclick="…"` und `<script>`-Blöcke blockiert die Content-Security-Policy. Ein Test prüft das.
- **Einen behobenen Fehler sichert ein Test ab**, der ohne die Korrektur fehlschlägt.
- **Migrationen** werden nach einer Veröffentlichung nicht mehr geändert.
- Fachbegriffe im Code sind deutsch, Begriffe der Frameworks bleiben englisch.
