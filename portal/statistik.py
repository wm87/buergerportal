"""Auswertungen für den öffentlichen Bericht und den Rohdatenexport.

Alle Zahlen beziehen sich auf veröffentlichte Anliegen. Lagen und Größen der
Grafiken sind Prozentangaben als Text, damit die Vorlage sie ohne Skript und
unabhängig von der Spracheinstellung in SVG-Attribute schreiben kann.
"""

import json
import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import count
from statistics import median
from typing import Any

from django.db.models import Count, F, Q
from django.db.models.functions import ExtractYear
from django.utils import timezone

from . import geo
from .models import Abstimmung, Antrag, Entscheidung, Kommentar, WorkflowSchritt
from .workflow import SCHRITT_ENTSCHEIDUNG, WORKFLOW_TEMPLATE

BERICHTSJAHRE = 10
PLANTAGE = sum(s['tage'] for s in WORKFLOW_TEMPLATE if s['nr'] <= SCHRITT_ENTSCHEIDUNG)

# Klassen der Dauer in Tagen: fein, solange höchstens zwölf nebeneinander stehen.
KLASSENBREITEN = (5, 10)
HOECHSTENS_KLASSEN = 12
# Was den Plan noch weiter überschreitet, landet gemeinsam in der letzten Klasse.
UEBER_PLAN_TAGE = 60
# Oberer Rand der Grafik, in dem die Beschriftung der Planlinie steht.
KOPFRAUM = 14
# Hinter dem längsten Balken bleibt Platz für die Zahl.
LAENGSTER_BALKEN = 86
# Stufen der eingefärbten Bezirkskarte
FARBSTUFEN = 5

E = Entscheidung.Ergebnis
S = Antrag.Status

# Ergebnisse, wie der Bericht sie zusammenfasst, von Zustimmung bis Ablehnung.
AUSGAENGE = {
    'genehmigt': 'Genehmigt',
    'teilweise': 'Teilweise genehmigt',
    'vertagt': 'Vertagt oder weitergeleitet',
    'abgelehnt': 'Abgelehnt',
}
AUSGANG = {
    E.GENEHMIGT: 'genehmigt',
    E.TEILGENEHMIGT: 'teilweise',
    E.VERTAGT: 'vertagt',
    E.WEITERGELEITET: 'vertagt',
    E.ABGELEHNT: 'abgelehnt',
}
POSITIV = {'genehmigt', 'teilweise'}


@dataclass(frozen=True, slots=True)
class Fall:
    """Ein entschiedenes Anliegen."""

    antrag: int
    kategorie: str
    bezirk: str
    ausgang: str
    jahr: int
    tage: int

    @property
    def positiv(self) -> bool:
        return self.ausgang in POSITIV

    @property
    def im_plan(self) -> bool:
        return self.tage <= PLANTAGE


@dataclass(frozen=True, slots=True)
class Abschnitt:
    """Teil eines gestapelten Balkens."""

    art: str
    name: str
    anzahl: int
    prozent: int
    x: str
    breite: str
    tipp: str


@dataclass(frozen=True, slots=True)
class Strich:
    """Hilfslinie mit Achsenwert."""

    wert: int
    y: str


@dataclass(frozen=True, slots=True)
class Saeule:
    art: str
    y: str
    hoehe: str


@dataclass(frozen=True, slots=True)
class Gruppe:
    """Eine oder mehrere Säulen über derselben Beschriftung."""

    name: str
    x: str
    breite: str
    mitte: str
    saeulen: list[Saeule]
    tipp: str
    anzahl: int = 0
    x_links: str = ''
    x_rechts: str = ''
    saeulenbreite: str = ''


@dataclass(frozen=True, slots=True)
class Klasse:
    """Entscheidungen mit ähnlicher Dauer."""

    name: str
    im_plan: bool
    anzahl: int


# ── Bericht ──────────────────────────────────────────────────────────────────
def bericht(stichtag: date) -> dict[str, Any]:
    faelle = entschiedene()
    jahre = _jahre(faelle, stichtag.year)
    return {
        'stichtag': stichtag,
        'plantage': PLANTAGE,
        'ausgaenge': AUSGAENGE,
        'anliegen': Antrag.objects.veroeffentlicht().count(),
        'entschieden': len(faelle),
        'dauer': _dauer(faelle) if faelle else None,
        'ergebnis': aufteilung(faelle),
        'positiv': sum(fall.positiv for fall in faelle),
        'themen': _themen(faelle),
        'bezirke': _bezirke(faelle),
        'ohne_ort': Antrag.objects.veroeffentlicht().nicht_auf_der_karte().count(),
        'jahre': jahre,
        'jahresbild': _jahresbild(jahre),
        'offen': _offene(stichtag),
        'votum': _votum(faelle),
    }


def entschiedene() -> list[Fall]:
    # Eine Vertagung ist vorläufig, der Vorgang bleibt bis zur Entscheidung offen.
    endgueltig = Entscheidung.objects.filter(antrag__oeffentlich=True).exclude(
        antrag__status__in=Antrag.OFFEN
    )
    zeilen = endgueltig.values_list(
        'antrag',
        'antrag__kategorie',
        'antrag__stadtbezirk',
        'ergebnis',
        'erstellt_am',
        'antrag__erstellt_am',
    )
    faelle = []
    for antrag, kategorie, bezirk, ergebnis, entschieden_am, eingegangen_am in zeilen:
        tag = timezone.localdate(entschieden_am)
        tage = (tag - timezone.localdate(eingegangen_am)).days
        faelle.append(Fall(antrag, kategorie, bezirk, AUSGANG[E(ergebnis)], tag.year, tage))
    return faelle


def mittlere_dauer(faelle: Iterable[Fall]) -> int | None:
    """Median der Tage bis zur Entscheidung; einzelne Ausreißer verzerren ihn nicht."""
    tage = [fall.tage for fall in faelle]
    return round(median(tage)) if tage else None


def anteil(teil: int, gesamt: int) -> int:
    return round(teil / gesamt * 100) if gesamt else 0


# ── Dauer ────────────────────────────────────────────────────────────────────
def _dauer(faelle: list[Fall]) -> dict[str, Any]:
    klassen = _klassen([fall.tage for fall in faelle])
    skala = _skala(max(klasse.anzahl for klasse in klassen))
    breite = 100 / len(klassen)
    im_plan = sum(fall.im_plan for fall in faelle)
    planlinie = sum(klasse.im_plan for klasse in klassen) * breite
    gruppen = []
    for stelle, klasse in enumerate(klassen):
        art = 'plan' if klasse.im_plan else 'spaeter'
        gruppen.append(
            Gruppe(
                name=klasse.name,
                x=_prozent(stelle * breite),
                breite=_prozent(breite),
                mitte=_prozent((stelle + 0.5) * breite),
                saeulen=[_saeule(art, klasse.anzahl, skala[-1])],
                tipp=_tipp(
                    f'{klasse.name} Tage', [(klasse.anzahl, _entscheidungen(klasse.anzahl), art)]
                ),
                anzahl=klasse.anzahl,
            )
        )
    return {
        'median': mittlere_dauer(faelle),
        'im_plan': im_plan,
        'im_plan_prozent': anteil(im_plan, len(faelle)),
        'skala': _striche(skala),
        'klassen': gruppen,
        'planlinie': _prozent(planlinie),
        'planlinie_rechts': planlinie > 50,  # noqa: PLR2004
    }


def _klassen(tage: list[int]) -> list[Klasse]:
    """Teilt die Dauer in gleich breite Klassen, von denen eine genau am Planende aufhört."""
    danach = PLANTAGE + 1
    klassen: list[Klasse] = []
    for breite in KLASSENBREITEN:
        letzte = UEBER_PLAN_TAGE // breite
        anzahl = Counter(min((tag - danach) // breite, letzte) for tag in tage)
        # Die letzte Klasse im Plan ist immer dabei, damit die Planlinie im Bild liegt.
        klassen = [
            Klasse(
                name=f'ab {danach + nummer * breite}'
                if nummer == letzte
                else f'{max(0, danach + nummer * breite)}–{danach + (nummer + 1) * breite - 1}',
                im_plan=nummer < 0,
                anzahl=anzahl[nummer],
            )
            for nummer in range(min(*anzahl, -1), max(*anzahl, -1) + 1)
        ]
        if len(klassen) <= HOECHSTENS_KLASSEN:
            break
    return klassen


# ── Ergebnisse ───────────────────────────────────────────────────────────────
def aufteilung(faelle: Sequence[Fall]) -> list[Abschnitt]:
    """Anteile der Ergebnisse als aneinanderliegende Abschnitte."""
    anzahl = Counter(fall.ausgang for fall in faelle)
    arten = [art for art in AUSGAENGE if anzahl[art]]
    prozente = _runde_auf_hundert([anzahl[art] for art in arten])
    abschnitte, x = [], 0.0
    for art, prozent in zip(arten, prozente, strict=True):
        breite = anzahl[art] / len(faelle) * 100
        text = f'von {len(faelle)} {_entscheidungen(len(faelle))} ({prozent}\N{NO-BREAK SPACE}%)'
        abschnitte.append(
            Abschnitt(
                art=art,
                name=AUSGAENGE[art],
                anzahl=anzahl[art],
                prozent=prozent,
                x=_prozent(x),
                breite=_prozent(breite),
                tipp=_tipp(AUSGAENGE[art], [(anzahl[art], text, art)]),
            )
        )
        x += breite
    return abschnitte


def _themen(faelle: list[Fall]) -> list[dict[str, Any]]:
    """Kategorien mit Eingang, Ergebnis und Dauer; die häufigste zuerst."""
    eingang = dict(
        Antrag.objects.veroeffentlicht()
        .order_by()
        .values('kategorie')
        .annotate(n=Count('pk'))
        .values_list('kategorie', 'n')
    )
    nach_thema: dict[str, list[Fall]] = defaultdict(list)
    for fall in faelle:
        nach_thema[fall.kategorie].append(fall)
    themen = [
        {
            'code': kategorie.value,
            'name': str(kategorie.label),
            'symbol': Antrag.KATEGORIE_ICONS[kategorie],
            'anliegen': eingang[kategorie],
            'entschieden': len(nach_thema[kategorie]),
            'positiv': sum(fall.positiv for fall in nach_thema[kategorie]),
            'abschnitte': aufteilung(nach_thema[kategorie]),
            'dauer': mittlere_dauer(nach_thema[kategorie]),
        }
        for kategorie in Antrag.Kategorie
        if eingang.get(kategorie)
    ]
    return sorted(themen, key=lambda thema: -thema['anliegen'])


def _bezirke(faelle: list[Fall]) -> dict[str, Any]:
    """Anliegen je Stadtbezirk als eingefärbte Karte und als Rangliste."""
    anliegen = dict(
        Antrag.objects.veroeffentlicht()
        .exclude(stadtbezirk='')
        .order_by()
        .values('stadtbezirk')
        .annotate(n=Count('pk'))
        .values_list('stadtbezirk', 'n')
    )
    hoechstwert = max(anliegen.values(), default=0)
    hoehe, umrisse = geo.umrisse()
    bezirke = []
    for umriss in sorted(umrisse, key=lambda umriss: -anliegen.get(umriss.name, 0)):
        anzahl = anliegen.get(umriss.name, 0)
        dort = [fall for fall in faelle if fall.bezirk == umriss.name]
        bezirke.append(
            {
                'name': umriss.name,
                'umriss': umriss,
                'anliegen': anzahl,
                'stufe': _stufe(anzahl, hoechstwert),
                'breite': _prozent(anzahl / hoechstwert * 100 if hoechstwert else 0),
                'entschieden': len(dort),
                'positiv': sum(fall.positiv for fall in dort),
                'dauer': mittlere_dauer(dort),
                'tipp': _tipp(f'Stadtbezirk {umriss.name}', [(anzahl, 'Anliegen', 'bezirk')]),
            }
        )
    return {'hoehe': hoehe, 'liste': bezirke if hoechstwert else [], 'hoechstwert': hoechstwert}


def _stufe(wert: int, hoechstwert: int) -> int:
    """Helligkeitsstufe 0 bis 5 für die Einfärbung."""
    return math.ceil(wert / hoechstwert * FARBSTUFEN) if hoechstwert else 0


# ── Jahre ────────────────────────────────────────────────────────────────────
def _jahre(faelle: list[Fall], aktuelles_jahr: int) -> list[dict[str, Any]]:
    """Eingang nach Einreichungsjahr, Entscheidungen nach dem Jahr der Entscheidung."""
    eingang = dict(
        Antrag.objects.veroeffentlicht()
        .order_by()
        .annotate(jahr=ExtractYear('erstellt_am'))
        .values('jahr')
        .annotate(n=Count('pk'))
        .values_list('jahr', 'n')
    )
    nach_jahr: dict[int, list[Fall]] = defaultdict(list)
    for fall in faelle:
        nach_jahr[fall.jahr].append(fall)
    return [
        {
            'jahr': jahr,
            'laufend': jahr == aktuelles_jahr,
            'eingegangen': eingang.get(jahr, 0),
            'entschieden': len(nach_jahr[jahr]),
            'positiv': sum(fall.positiv for fall in nach_jahr[jahr]),
            'im_plan': sum(fall.im_plan for fall in nach_jahr[jahr]),
            'dauer': mittlere_dauer(nach_jahr[jahr]),
        }
        for jahr in range(aktuelles_jahr - BERICHTSJAHRE + 1, aktuelles_jahr + 1)
    ]


def _jahresbild(jahre: list[dict[str, Any]]) -> dict[str, Any]:
    reihen = ('eingegangen', 'entschieden')
    skala = _skala(max(jahr[reihe] for jahr in jahre for reihe in reihen))
    breite = 100 / len(jahre)
    return {
        'skala': _striche(skala),
        'gruppen': [
            Gruppe(
                name=str(jahr['jahr']),
                x=_prozent(stelle * breite),
                breite=_prozent(breite),
                mitte=_prozent((stelle + 0.5) * breite),
                # SVG-Attribute statt CSS-Transformation: auch Nullwerte behalten ihre Lage.
                x_links=_prozent((stelle + 0.16) * breite),
                x_rechts=_prozent((stelle + 0.52) * breite),
                saeulenbreite=_prozent(0.32 * breite),
                saeulen=[_saeule(reihe, jahr[reihe], skala[-1]) for reihe in reihen],
                tipp=_tipp(
                    f'{jahr["jahr"]} (bis heute)' if jahr['laufend'] else str(jahr['jahr']),
                    [(jahr[reihe], reihe, reihe) for reihe in reihen],
                ),
            )
            for stelle, jahr in enumerate(jahre)
        ],
    }


# ── Offene Anliegen ──────────────────────────────────────────────────────────
def _offene(stichtag: date) -> dict[str, Any]:
    offen = Antrag.objects.veroeffentlicht().filter(status__in=Antrag.OFFEN)
    anzahl = dict(
        offen.order_by().values('status').annotate(n=Count('pk')).values_list('status', 'n')
    )
    hoechstwert = max(anzahl.values(), default=0)
    return {
        'gesamt': sum(anzahl.values()),
        'verspaetet': WorkflowSchritt.objects.filter(
            antrag__in=offen, status=WorkflowSchritt.Status.AKTIV, deadline__lt=stichtag
        ).count(),
        'stationen': [
            {
                'code': status.value,
                'name': str(status.label),
                'anzahl': anzahl.get(status, 0),
                'breite': _prozent(anzahl.get(status, 0) / hoechstwert * LAENGSTER_BALKEN),
            }
            for status in Antrag.OFFEN
        ]
        if hoechstwert
        else [],
    }


# ── Bürgervotum ──────────────────────────────────────────────────────────────
def _votum(faelle: list[Fall]) -> dict[str, Any]:
    """Vergleicht die Mehrheit der Abstimmung mit der späteren Entscheidung."""
    stimmen = Abstimmung.objects.filter(antrag__oeffentlich=True)
    salden = dict(
        stimmen.order_by()
        .values('antrag')
        .annotate(
            saldo=Count('pk', filter=Q(stimme=Abstimmung.Stimme.DAFUER))
            - Count('pk', filter=Q(stimme=Abstimmung.Stimme.DAGEGEN))
        )
        .values_list('antrag', 'saldo')
    )
    # Vertagte Fälle und ein Patt lassen keine Aussage zu.
    bewertbar = [f for f in faelle if f.ausgang != 'vertagt' and salden.get(f.antrag)]
    dafuer = [fall for fall in bewertbar if salden[fall.antrag] > 0]
    dagegen = [fall for fall in bewertbar if salden[fall.antrag] < 0]
    gefolgt = sum(f.positiv for f in dafuer) + sum(not f.positiv for f in dagegen)
    abgegeben = stimmen.count()
    return {
        'bewertbar': len(bewertbar),
        'gefolgt': gefolgt,
        'gefolgt_prozent': anteil(gefolgt, len(bewertbar)),
        'mehrheiten': [
            {'name': name, 'anzahl': len(gruppe), 'abschnitte': aufteilung(gruppe)}
            for name, gruppe in (('Mehrheit dafür', dafuer), ('Mehrheit dagegen', dagegen))
            if gruppe
        ],
        'stimmen': abgegeben,
        'je_abstimmung': round(abgegeben / len(salden)) if salden else 0,
        'kommentare': Kommentar.objects.filter(
            oeffentlich=True, ist_behoerden_kommentar=False, antrag__oeffentlich=True
        ).count(),
    }


# ── Rohdaten ─────────────────────────────────────────────────────────────────
ROHDATEN_SPALTEN = (
    'Aktenzeichen',
    'Eingegangen am',
    'Thema',
    'Stadtbezirk',
    'Status',
    'Entschieden am',
    'Ergebnis',
    'Tage bis zur Entscheidung',
    'Stimmen dafür',
    'Stimmen dagegen',
    'Enthaltungen',
)


def rohdaten() -> Iterator[tuple[str | int, ...]]:
    """Eine Zeile je Anliegen. Freitext bleibt außen vor, er steht in der Fallakte."""
    yield ROHDATEN_SPALTEN
    antraege = (
        Antrag.objects.veroeffentlicht()
        .annotate(
            ergebnis=F('entscheidung__ergebnis'),
            entschieden_am=F('entscheidung__erstellt_am'),
            **{
                stimme.value: Count('abstimmungen', filter=Q(abstimmungen__stimme=stimme))
                for stimme in Abstimmung.Stimme
            },
        )
        .order_by('erstellt_am', 'pk')
    )
    for antrag in antraege.values(
        'aktenzeichen',
        'erstellt_am',
        'kategorie',
        'stadtbezirk',
        'status',
        'ergebnis',
        'entschieden_am',
        *Abstimmung.Stimme.values,
    ):
        eingang = timezone.localdate(antrag['erstellt_am'])
        entscheidung: tuple[str | int, ...] = ('', '', '')
        if antrag['entschieden_am'] and antrag['status'] not in Antrag.OFFEN:
            tag = timezone.localdate(antrag['entschieden_am'])
            entscheidung = (
                tag.isoformat(),
                str(E(antrag['ergebnis']).label),
                (tag - eingang).days,
            )
        yield (
            antrag['aktenzeichen'],
            eingang.isoformat(),
            str(Antrag.Kategorie(antrag['kategorie']).label),
            antrag['stadtbezirk'],
            str(S(antrag['status']).label),
            *entscheidung,
            *(antrag[stimme] for stimme in Abstimmung.Stimme.values),
        )


# ── Geometrie ────────────────────────────────────────────────────────────────
def _prozent(wert: float) -> str:
    return f'{wert:.2f}%'


def _hoehe(wert: int, achsenende: int) -> float:
    return wert / achsenende * (100 - KOPFRAUM)


def _saeule(art: str, wert: int, achsenende: int) -> Saeule:
    hoehe = _hoehe(wert, achsenende)
    # Die Säule reicht unter die Grundlinie und wird dort abgeschnitten: unten bleibt sie eckig.
    return Saeule(art, _prozent(100 - hoehe), _prozent(hoehe + KOPFRAUM if wert else 0))


def _striche(skala: list[int]) -> list[Strich]:
    return [Strich(wert, _prozent(100 - _hoehe(wert, skala[-1]))) for wert in skala]


def _skala(hoechstwert: int) -> list[int]:
    """Runde Achsenwerte ab 0, die den Höchstwert mit höchstens fünf Schritten erreichen."""
    ende = max(1, hoechstwert)
    schritte = (faktor * 10**stelle for stelle in count() for faktor in (1, 2, 5))
    schritt = next(schritt for schritt in schritte if schritt * 5 >= ende)
    return list(range(0, ende + schritt, schritt))


def _runde_auf_hundert(werte: list[int]) -> list[int]:
    """Rundet Anteile so, dass sie zusammen 100 ergeben (größte Reste zuerst)."""
    gesamt = sum(werte)
    genau = [wert / gesamt * 100 for wert in werte]
    gerundet = [int(wert) for wert in genau]
    nach_rest = sorted(range(len(werte)), key=lambda i: gerundet[i] - genau[i])
    for i in nach_rest[: 100 - sum(gerundet)] if werte else []:
        gerundet[i] += 1
    return gerundet


def _entscheidungen(anzahl: int) -> str:
    return 'Entscheidung' if anzahl == 1 else 'Entscheidungen'


def _tipp(titel: str, werte: list[tuple[int, str, str]]) -> str:
    """Vertrag mit ``frontend/src/statistik/tipp.ts``."""
    zeilen = [{'wert': wert, 'name': name, 'art': art} for wert, name, art in werte]
    return json.dumps({'titel': titel, 'zeilen': zeilen}, ensure_ascii=False)
