"""Schreibt die Anwendung als statische Seiten, zum Beispiel für GitHub Pages.

Der Export ruft die echten Seiten auf und folgt allen internen Links. Jede Rolle
bekommt einen eigenen Pfad, sodass Besucher ohne Anmeldung zwischen den Ansichten
wechseln können. Ein toter Link bricht den Export ab.
"""

import re
from collections import deque
from dataclasses import dataclass, field
from html import escape, unescape
from pathlib import Path

from django.http import HttpResponseBase
from django.test import Client
from django.urls import set_script_prefix

from accounts.models import CustomUser

_LINK = re.compile(r'\shref="([^"#?]+)')
_CSRF = re.compile(r'<input type="hidden" name="csrfmiddlewaretoken"[^>]*>')
_UMLEITUNG = (
    '<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Weiterleitung</title>'
    '<meta http-equiv="refresh" content="0; url={ziel}"><a href="{ziel}">Weiter</a></html>'
)


class ExportFehler(Exception):
    """Eine Seite ließ sich nicht exportieren."""


@dataclass(frozen=True)
class Ansicht:
    pfad: str
    benutzername: str | None = None


ANSICHTEN = (Ansicht(''), Ansicht('buerger/', 'max.mueller'), Ansicht('verwaltung/', 'dr.fischer'))
# Nicht verlinkt, aber von Skripten abgerufen: in jeder Ansicht und nur für Angemeldete.
FUER_ALLE = ('portal/karte/texte.json', 'portal/karte/lichter.json', 'portal/suche.json')
FUER_ANGEMELDETE = ('portal/notifs/count/',)
NIE = ('admin/', 'static/', 'media/')


@dataclass
class StatischerExport:
    ziel: Path
    basis: str
    seiten: int = field(default=0, init=False)

    def exportiere(self) -> int:
        try:
            for ansicht in ANSICHTEN:
                self._exportiere_ansicht(ansicht)
        finally:
            set_script_prefix('/')
        (self.ziel / '.nojekyll').touch()
        return self.seiten

    def _exportiere_ansicht(self, ansicht: Ansicht) -> None:
        praefix = f'{self.basis}{ansicht.pfad}'
        set_script_prefix(praefix)
        client = Client(SCRIPT_NAME=praefix.rstrip('/'))
        offen = deque(['', *FUER_ALLE])
        if ansicht.benutzername:
            client.force_login(CustomUser.objects.get(username=ansicht.benutzername))
            offen.extend(FUER_ANGEMELDETE)

        ausgeschlossen = NIE + tuple(a.pfad for a in ANSICHTEN if a.pfad and not ansicht.pfad)
        bekannt = set(offen)
        while offen:
            pfad = offen.popleft()
            inhalt = self._lade(client, pfad)
            self._schreibe(ansicht.pfad + pfad, inhalt)
            for link in map(unescape, _LINK.findall(inhalt)):
                neu = link.removeprefix(praefix)
                if neu == link or neu in bekannt or neu.startswith(ausgeschlossen):
                    continue
                bekannt.add(neu)
                offen.append(neu)
        if not ansicht.pfad:
            self._fehlerseite(client)

    @staticmethod
    def _lade(client: Client, pfad: str) -> str:
        antwort: HttpResponseBase = client.get(f'/{pfad}')
        if antwort.status_code in {301, 302}:
            return _UMLEITUNG.format(ziel=escape(antwort.headers['Location']))
        if antwort.status_code != 200:  # noqa: PLR2004
            raise ExportFehler(f'/{pfad} antwortet mit Status {antwort.status_code}.')
        return _CSRF.sub('', antwort.getvalue().decode())

    def _fehlerseite(self, client: Client) -> None:
        inhalt = client.get('/gibt-es-nicht/').getvalue().decode()
        (self.ziel / '404.html').write_text(_CSRF.sub('', inhalt), encoding='utf-8')

    def _schreibe(self, pfad: str, inhalt: str) -> None:
        ist_seite = not Path(pfad).suffix
        datei = self.ziel / pfad / 'index.html' if ist_seite else self.ziel / pfad
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(inhalt, encoding='utf-8', newline='')
        self.seiten += ist_seite
