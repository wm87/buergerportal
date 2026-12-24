"""Lesende Abfragen für Startseite und Übersichten."""

from collections.abc import Callable
from datetime import date
from functools import lru_cache
from hashlib import sha256
from typing import TYPE_CHECKING, Any, cast

from django.core.cache import cache
from django.db.models import Count, Exists, F, Max, OuterRef, Q, QuerySet
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from . import geo, statistik
from .models import Antrag, Benachrichtigung, Entscheidung, WorkflowSchritt
from .workflow import WORKFLOW_TEMPLATE

if TYPE_CHECKING:
    from accounts.models import CustomUser

    from .models import AntragQuerySet

Status = Antrag.Status
# Zusätzlicher Statusfilter: Die Frist kann abgelaufen sein, bevor der Schritt abgeschlossen ist.
ABSTIMMUNG_LAEUFT = ('abstimmung', 'Abstimmung läuft')
# Zusätzlicher Bezirksfilter für Anliegen, die nur als Text oder gar nicht verortet sind
OHNE_KARTE = ('ohne', 'Nicht auf der Karte')


def filtere(
    antraege: AntragQuerySet,
    *,
    suche: str = '',
    suchfelder: tuple[str, ...] = ('titel', 'aktenzeichen'),
    status: str = '',
    stadtbezirk: str = '',
    **gleich: str,
) -> AntragQuerySet:
    """Wendet Suchbegriff und Auswahlfilter an; leere Werte werden ignoriert."""
    if suche:
        treffer = Q()
        for feld in suchfelder:
            treffer |= Q(**{f'{feld}__icontains': suche})
        antraege = antraege.filter(treffer)
    if status == ABSTIMMUNG_LAEUFT[0]:
        antraege = antraege.filter(_abstimmung_offen())
    elif status:
        antraege = antraege.filter(status=status)
    if stadtbezirk == OHNE_KARTE[0]:
        antraege = antraege.nicht_auf_der_karte()
    elif stadtbezirk:
        antraege = antraege.filter(stadtbezirk=stadtbezirk)
    return antraege.filter(**{feld: wert for feld, wert in gleich.items() if wert})


def _abstimmung_offen() -> Q:
    """Entspricht ``Antrag.abstimmung_offen``."""
    ohne_ablauf = Q(abstimmung_ende__isnull=True) | Q(abstimmung_ende__gte=timezone.localdate())
    return Q(abstimmung_aktiv=True) & ohne_ablauf


def zwischengespeichert[T](name: str, berechne: Callable[[], T], sekunden: int) -> T:
    """Merkt sich eine aufwendige Auswertung, bis sich ein öffentliches Anliegen ändert.

    Neue, geänderte, entschiedene und zurückgezogene Anliegen wirken dadurch sofort. Nur
    was den Vorgang selbst nicht berührt, etwa eine Stimme, kann ``sekunden`` alt sein.
    """
    stand = Antrag.objects.veroeffentlicht().aggregate(
        anzahl=Count('pk'), zuletzt=Max('aktualisiert_am')
    )
    kennung = f'{timezone.localdate()} {stand["anzahl"]} {stand["zuletzt"]}'
    schluessel = f'{name}-{sha256(kennung.encode()).hexdigest()}'
    return cast('T', cache.get_or_set(schluessel, berechne, sekunden))


# Ausschnitt um die Innenstadt, in dem das 3D-Modell der Startseite am dichtesten ist
INNENSTADT = {'breitengrad__range': (51.322, 51.358), 'laengengrad__range': (12.342, 12.408)}
LICHTER = 2000
SUCHVORSCHLAEGE = 3000


# ── Startseite ───────────────────────────────────────────────────────────────
def startseite(*, angemeldet: bool) -> dict[str, Any]:
    """Daten der React-Startseite. Vertrag: ``frontend/src/home/types.ts``."""
    oeffentlich = Antrag.objects.veroeffentlicht()
    neueste = oeffentlich.mit_zaehlern().order_by('-erstellt_am')[:6]
    return {
        'stats': oeffentlich.aggregate(
            gesamt=Count('pk'),
            in_bearbeitung=Count('pk', filter=Q(status=Status.IN_BEARBEITUNG)),
            abgeschlossen=Count('pk', filter=Q(status=Status.ABGESCHLOSSEN)),
            abstimmung=Count('pk', filter=_abstimmung_offen()),
            entschieden=Count('pk', filter=~Q(status__in=Antrag.OFFEN)),
        ),
        'daysToDecision': zwischengespeichert(
            'dauer', lambda: statistik.mittlere_dauer(statistik.entschiedene()), 3600
        ),
        'cases': _laufende_faelle(),
        'story': zwischengespeichert('geschichte', _geschichte, 3600),
        'process': [
            {
                'number': schritt['nr'],
                'name': schritt['kurzname'],
                'text': schritt['fuer_buerger'],
                'days': schritt['tage'],
            }
            for schritt in WORKFLOW_TEMPLATE
        ],
        'requests': [_karte(antrag) for antrag in neueste],
        'authenticated': angemeldet,
        'iconSprite': static('img/icons.svg'),
        'cityModel': static('karte/stadt.bin'),
        'links': {
            'lights': reverse('portal:lichter'),
            'createRequest': reverse('portal:antrag_erstellen'),
            'requestList': reverse('portal:antraege_liste'),
            'request': reverse('portal:antrag_detail', args=[0]),
            'map': reverse('portal:karte'),
            'registerCitizen': reverse('register_buerger'),
            'registerOfficial': reverse('register_amtstraeger'),
        },
    }


def _laufende_faelle() -> list[dict[str, Any]]:
    """Laufende Vorgänge für die Karte der Startseite, die größten Abstimmungen zuerst."""
    in_arbeit = (
        Antrag.objects.veroeffentlicht()
        .filter(status__in=Antrag.OFFEN, abstimmung_aktiv=False)
        .mit_zaehlern()
        .order_by('-erstellt_am')
    )
    antraege: list[Any] = []
    for auswahl, anzahl in ((laufende_abstimmungen(), 5), (in_arbeit, 4)):
        antraege += auswahl.select_related('zugewiesen_an').prefetch_related('workflow_schritte')[
            :anzahl
        ]
    return [fall for antrag in antraege if (fall := _fall(antrag))]


def _geschichte() -> dict[str, Any] | None:
    """Ein echtes Anliegen, an dem die Startseite den Ablauf erzählt.

    Gesucht ist das jüngste, das alle Schritte durchlaufen hat und dem die Mehrheit
    zugestimmt hat. Es muss in der Innenstadt liegen, wo das Stadtmodell viel zeigt.
    """
    ergebnis = Entscheidung.Ergebnis
    mehrheit = Q(stimmen_count__gte=10, stimmen_count__lt=F('dafuer_count') * 2)
    antraege = (
        Antrag.objects.veroeffentlicht()
        .filter(
            status=Status.ABGESCHLOSSEN,
            entscheidung__ergebnis__in=(ergebnis.GENEHMIGT, ergebnis.TEILGENEHMIGT),
            **INNENSTADT,
        )
        .mit_zaehlern()
        .filter(mehrheit)
        .select_related('entscheidung', 'zugewiesen_an')
        .prefetch_related('workflow_schritte')
        .order_by('-entscheidung__erstellt_am')
    )
    fertig = WorkflowSchritt.Status.ABGESCHLOSSEN
    for antrag in antraege[:10]:
        schritte = list(antrag.workflow_schritte.all())
        if schritte and all(s.status == fertig and s.abgeschlossen_am for s in schritte):
            return _erzaehle(antrag, schritte)
    return None


def _erzaehle(antrag: Any, schritte: list[WorkflowSchritt]) -> dict[str, Any]:
    beginn = timezone.localdate(antrag.erstellt_am)
    tage = [timezone.localdate(s.abgeschlossen_am) for s in schritte]
    tage[0] = beginn
    entscheidung = antrag.entscheidung
    return {
        'id': antrag.pk,
        'title': antrag.titel,
        'description': antrag.beschreibung,
        'reference': antrag.aktenzeichen,
        'location': antrag.standort,
        'district': antrag.stadtbezirk,
        'point': [antrag.laengengrad, antrag.breitengrad],
        'department': antrag.zugewiesen_an.abteilung if antrag.zugewiesen_an else '',
        'votes': antrag.stimmen_count,
        'approval': statistik.anteil(antrag.dafuer_count, antrag.stimmen_count),
        'result': entscheidung.get_ergebnis_display(),
        'reason': entscheidung.begruendung,
        'measures': entscheidung.massnahmen,
        'daysToDecision': (timezone.localdate(entscheidung.erstellt_am) - beginn).days,
        'steps': [
            {'date': date_format(tag, 'j. F Y'), 'day': max(0, (tag - beginn).days)} for tag in tage
        ],
        'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
    }


def _fall(antrag: Any) -> dict[str, Any] | None:
    aktiv = WorkflowSchritt.Status.AKTIV
    schritt = next((s for s in antrag.workflow_schritte.all() if s.status == aktiv), None)
    if schritt is None:
        return None
    offen = antrag.abstimmung_offen
    frist = antrag.abstimmung_ende if offen else schritt.deadline
    return {
        'id': antrag.pk,
        'title': antrag.titel,
        'reference': antrag.aktenzeichen,
        'icon': antrag.kategorie_icon,
        'location': antrag.standort,
        'district': antrag.stadtbezirk,
        'point': [antrag.laengengrad, antrag.breitengrad] if antrag.punkt else None,
        'department': antrag.zugewiesen_an.abteilung if antrag.zugewiesen_an else '',
        'statusLabel': antrag.get_status_display(),
        'statusClass': antrag.get_status_css(),
        'currentStep': schritt.schritt_nr,
        'deadline': date_format(frist, 'd.m.Y') if frist else None,
        'voting': {
            'approval': statistik.anteil(antrag.dafuer_count, antrag.stimmen_count),
            'votes': antrag.stimmen_count,
        }
        if offen
        else None,
        'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
    }


def _karte(antrag: Any) -> dict[str, Any]:
    return {
        'id': antrag.pk,
        'title': antrag.titel,
        'description': antrag.beschreibung,
        'icon': antrag.kategorie_icon,
        'categoryLabel': antrag.kategorie_kurz,
        'statusLabel': antrag.get_status_display(),
        'statusClass': antrag.get_status_css(),
        'location': antrag.standort,
        'commentCount': antrag.kommentar_count,
        'votingActive': antrag.abstimmung_offen,
        'voteCount': antrag.stimmen_count,
        'createdAt': date_format(timezone.localdate(antrag.erstellt_am), 'd.m.Y'),
        'imageUrl': antrag.bild.url if antrag.bild else None,
        'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
    }


# ── Karte ────────────────────────────────────────────────────────────────────
def kartendaten() -> list[dict[str, Any]]:
    """Alle öffentlichen Anliegen mit Ort. Vertrag: ``frontend/src/karte/daten.ts``."""
    antraege = Antrag.objects.veroeffentlicht().auf_der_karte().mit_zaehlern()
    # Die Adresse je Anliegen aufzulösen, kostete bei tausenden Punkten die meiste Zeit.
    fallakte = reverse('portal:antrag_detail', args=[0]).removesuffix('0/')
    return [_kartenpunkt(antrag, fallakte) for antrag in antraege.order_by('-erstellt_am')]


@lru_cache(maxsize=4096)
def _langes_datum(tag: date) -> str:
    return date_format(tag, 'j. F Y')


def lichter() -> list[list[Any]]:
    """Die jüngsten Anliegen als Lichter der Startseite, das älteste zuerst.

    Je Anliegen Nummer, Titel, Länge, Breite, Stand und Jahr. Vertrag:
    ``frontend/src/stadt/lichter.ts``.
    """
    antraege = Antrag.objects.veroeffentlicht().auf_der_karte().order_by('-erstellt_am')[:LICHTER]
    return [
        [
            antrag.pk,
            antrag.titel,
            antrag.laengengrad,
            antrag.breitengrad,
            antrag.karten_stand,
            timezone.localdate(antrag.erstellt_am).year,
        ]
        for antrag in reversed(antraege)
    ]


def suchverzeichnis() -> list[list[Any]]:
    """Die jüngsten Anliegen für die Schnellsuche. Vertrag: ``frontend/src/site/schnellsuche.ts``.

    Vollständig sucht die Liste; hier zählt, dass Vorschläge ohne Wartezeit erscheinen.
    """
    antraege = Antrag.objects.veroeffentlicht().order_by('-erstellt_am')[:SUCHVORSCHLAEGE]
    return [
        [
            antrag.pk,
            antrag.titel,
            antrag.standort,
            antrag.stadtbezirk,
            antrag.aktenzeichen,
            antrag.karten_stand,
            antrag.get_status_display(),
        ]
        for antrag in antraege
    ]


def kartentexte() -> dict[int, str]:
    """Beschreibungen für die Suche. Die Karte lädt sie erst, wenn jemand sucht."""
    antraege = Antrag.objects.veroeffentlicht().auf_der_karte().order_by('pk')
    return dict(antraege.values_list('pk', 'beschreibung'))


def _kartenpunkt(antrag: Any, fallakte: str) -> dict[str, Any]:
    stimmen = antrag.stimmen_count
    eingang = timezone.localdate(antrag.erstellt_am)
    return {
        'id': antrag.pk,
        'titel': antrag.titel,
        'aktenzeichen': antrag.aktenzeichen,
        'kategorie': antrag.kategorie,
        'symbol': antrag.kategorie_icon,
        'stand': antrag.karten_stand,
        'status': antrag.get_status_display(),
        'statusKlasse': antrag.get_status_css(),
        'ort': antrag.standort,
        'bezirk': antrag.stadtbezirk,
        'punkt': [antrag.laengengrad, antrag.breitengrad],
        'jahr': eingang.year,
        'datum': _langes_datum(eingang),
        'stimmen': stimmen,
        'dafuer': statistik.anteil(antrag.dafuer_count, stimmen),
        'ende': date_format(antrag.abstimmung_ende, 'j. F')
        if antrag.abstimmung_offen and antrag.abstimmung_ende
        else None,
        'url': f'{fallakte}{antrag.pk}/',
    }


def in_der_naehe(antrag: Antrag, anzahl: int = 3) -> list[tuple[Antrag, int]]:
    """Die nächstgelegenen öffentlichen Anliegen mit ihrer Entfernung in Metern."""
    if antrag.punkt is None:
        return []
    breite, laenge = antrag.punkt
    nord = F('breitengrad') - breite
    # Ein Längengrad misst in Leipzig nur etwa 62 Prozent eines Breitengrads.
    ost = (F('laengengrad') - laenge) * 0.62
    nachbarn = (
        Antrag.objects.veroeffentlicht()
        .auf_der_karte()
        .exclude(pk=antrag.pk)
        .order_by(nord * nord + ost * ost)[:anzahl]
    )
    return [(n, geo.entfernung(antrag.punkt, n.punkt)) for n in nachbarn if n.punkt]


# ── Persönliche Übersicht ────────────────────────────────────────────────────
def laufende_abstimmungen() -> AntragQuerySet:
    return (
        Antrag.objects.veroeffentlicht()
        .filter(_abstimmung_offen())
        .mit_zaehlern()
        .order_by(F('stimmen_count').desc(), '-erstellt_am')
    )


def kennzahlen_buerger(user: CustomUser) -> dict[str, int]:
    return {
        **Antrag.objects.filter(ersteller=user).aggregate(
            total=Count('pk'),
            laufend=Count('pk', filter=Q(status__in=Antrag.OFFEN)),
        ),
        'ungelesen': ungelesene(user).count(),
    }


def ungelesene(user: CustomUser) -> QuerySet[Benachrichtigung]:
    return Benachrichtigung.objects.filter(empfaenger=user, gelesen=False)


# ── Verwaltungsübersicht ─────────────────────────────────────────────────────
def ueberfaellige_schritte() -> QuerySet[WorkflowSchritt]:
    return (
        WorkflowSchritt.objects.filter(
            status=WorkflowSchritt.Status.AKTIV, deadline__lt=timezone.localdate()
        )
        .select_related('antrag__zugewiesen_an')
        .order_by('deadline')
    )


def frist_ueberschritten() -> Exists:
    """Bedingung für Anliegen, deren aktiver Schritt seine Frist überschritten hat."""
    return Exists(ueberfaellige_schritte().order_by().filter(antrag=OuterRef('pk')))


def kennzahlen_verwaltung(user: CustomUser) -> dict[str, int]:
    erledigt = [Status.ENTSCHIEDEN, Status.ABGESCHLOSSEN, Status.ABGELEHNT]
    return {
        **Antrag.objects.aggregate(
            gesamt=Count('pk'),
            neu=Count('pk', filter=Q(status=Status.EINGEREICHT)),
            in_bearbeitung=Count('pk', filter=Q(status=Status.IN_BEARBEITUNG)),
            entschieden=Count('pk', filter=Q(status__in=erledigt)),
            mir_zugewiesen=Count('pk', filter=Q(zugewiesen_an=user)),
        ),
        'overdue': ueberfaellige_schritte().count(),
        'ungelesen': ungelesene(user).count(),
    }
