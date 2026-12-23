"""Lesende Abfragen für Übersichten und Auswertungen."""

from datetime import date
from typing import TYPE_CHECKING, Any, TypedDict

from django.db.models import Avg, Count, F, Q, QuerySet
from django.db.models.functions import ExtractYear
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from .models import Antrag, Benachrichtigung, Entscheidung, WorkflowSchritt
from .workflow import WORKFLOW_TEMPLATE

if TYPE_CHECKING:
    from accounts.models import CustomUser

    from .models import AntragQuerySet

BERICHTSJAHRE = 10
Status = Antrag.Status


def filtere(
    antraege: AntragQuerySet,
    *,
    suche: str = '',
    suchfelder: tuple[str, ...] = ('titel', 'aktenzeichen'),
    **gleich: str,
) -> AntragQuerySet:
    """Wendet Suchbegriff und Auswahlfilter an; leere Werte werden ignoriert."""
    if suche:
        treffer = Q()
        for feld in suchfelder:
            treffer |= Q(**{f'{feld}__icontains': suche})
        antraege = antraege.filter(treffer)
    return antraege.filter(**{feld: wert for feld, wert in gleich.items() if wert})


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
            abstimmung=Count('pk', filter=Q(status=Status.BETEILIGUNG)),
        ),
        'daysToDecision': _tage_bis_entscheidung(),
        'example': _fallbeispiel(),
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
        'links': {
            'createRequest': reverse('portal:antrag_erstellen'),
            'requestList': reverse('portal:antraege_liste'),
            'registerCitizen': reverse('register_buerger'),
            'registerOfficial': reverse('register_amtstraeger'),
        },
    }


def _tage_bis_entscheidung() -> int | None:
    """Mittlere Dauer von der Einreichung bis zur Entscheidung in Tagen."""
    dauer = Entscheidung.objects.filter(antrag__oeffentlich=True).aggregate(
        mittel=Avg(F('erstellt_am') - F('antrag__erstellt_am'))
    )['mittel']
    return None if dauer is None else round(dauer.total_seconds() / 86_400)


def _fallbeispiel() -> dict[str, Any] | None:
    """Ein laufender Vorgang, an dem die Startseite zeigt, was Bürger verfolgen können."""
    in_arbeit = [Status.VORPRUEFUNG, Status.IN_BEARBEITUNG, Status.ENTSCHEIDUNG]
    antrag = (
        laufende_abstimmungen().select_related('zugewiesen_an').first()
        or Antrag.objects.veroeffentlicht()
        .filter(status__in=in_arbeit)
        .select_related('zugewiesen_an')
        .order_by('-erstellt_am')
        .first()
    )
    if antrag is None:
        return None
    schritte = list(antrag.workflow_schritte.all())
    aktiv = next((s for s in schritte if s.status == WorkflowSchritt.Status.AKTIV), None)
    if aktiv is None:
        return None
    frist = antrag.abstimmung_ende if antrag.abstimmung_offen else aktiv.deadline
    return {
        'title': antrag.titel,
        'reference': antrag.aktenzeichen,
        'location': antrag.standort,
        'department': antrag.zugewiesen_an.abteilung if antrag.zugewiesen_an else '',
        'statusLabel': antrag.get_status_display(),
        'statusClass': antrag.get_status_css(),
        'currentStep': aktiv.schritt_nr,
        'deadline': date_format(frist, 'd.m.Y') if frist else None,
        'voting': {
            'approval': antrag.stimmenbild.dafuer_prozent,
            'votes': antrag.stimmenbild.gesamt,
        }
        if antrag.abstimmung_offen
        else None,
        'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
    }


def _karte(antrag: Any) -> dict[str, Any]:
    return {
        'id': antrag.pk,
        'title': antrag.titel,
        'description': antrag.beschreibung,
        'icon': antrag.kategorie_icon,
        'categoryLabel': antrag.get_kategorie_display(),
        'statusLabel': antrag.get_status_display(),
        'statusClass': antrag.get_status_css(),
        'location': antrag.standort,
        'commentCount': antrag.kommentar_count,
        'votingActive': antrag.abstimmung_offen,
        'voteCount': antrag.stimmen_count,
        'createdAt': date_format(antrag.erstellt_am, 'd.m.Y'),
        'imageUrl': antrag.bild.url if antrag.bild else None,
        'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
    }


# ── Persönliche Übersicht ────────────────────────────────────────────────────
def laufende_abstimmungen() -> AntragQuerySet:
    heute = timezone.localdate()
    return (
        Antrag.objects.veroeffentlicht()
        .filter(abstimmung_aktiv=True)
        .filter(Q(abstimmung_ende__isnull=True) | Q(abstimmung_ende__gte=heute))
        .mit_zaehlern()
        .order_by(F('stimmen_count').desc(), '-erstellt_am')
    )


def kennzahlen_buerger(user: CustomUser) -> dict[str, int]:
    return {
        **Antrag.objects.filter(ersteller=user).aggregate(
            total=Count('pk'),
            in_bearbeitung=Count('pk', filter=Q(status=Status.IN_BEARBEITUNG)),
            abgeschlossen=Count('pk', filter=Q(status=Status.ABGESCHLOSSEN)),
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
        .select_related('antrag', 'bearbeiter')
        .order_by('deadline')
    )


def kennzahlen_verwaltung(user: CustomUser) -> dict[str, int]:
    erledigt = [Status.ENTSCHIEDEN, Status.ABGESCHLOSSEN]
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


# ── Öffentliche Statistik ────────────────────────────────────────────────────
class Jahrgang(TypedDict):
    year: int
    eingereicht: int
    abgeschlossen: int
    genehmigt: int
    abgelehnt: int
    genehmigungsquote: int | None
    abschlussquote: int | None
    trend: str
    is_current_year: bool


def prozent(teil: int, gesamt: int) -> int:
    return round(teil / gesamt * 100) if gesamt else 0


def statistik(stichtag: date) -> dict[str, Any]:
    """Transparenzbericht über die letzten zehn Kalenderjahre."""
    oeffentlich = Antrag.objects.veroeffentlicht()
    jahrgaenge = _jahrgaenge(oeffentlich, stichtag.year)
    nach_kategorie = _verteilung(oeffentlich, 'kategorie', Antrag.Kategorie.choices)
    nach_prioritaet = _verteilung(oeffentlich, 'prioritaet', Antrag.Prioritaet.choices)
    nach_status = {
        label: anzahl
        for label, anzahl in _verteilung(oeffentlich, 'status', Status.choices).items()
        if anzahl
    }
    return {
        'chart_data': {
            'years': [j['year'] for j in jahrgaenge],
            'eingereicht': [j['eingereicht'] for j in jahrgaenge],
            'abgeschlossen': [j['abgeschlossen'] for j in jahrgaenge],
            'genehmigt': [j['genehmigt'] for j in jahrgaenge],
            'abgelehnt': [j['abgelehnt'] for j in jahrgaenge],
            'kategorie_labels': list(nach_kategorie),
            'kategorie_werte': list(nach_kategorie.values()),
            'status_labels': list(nach_status),
            'status_werte': list(nach_status.values()),
            'prioritaet_labels': list(nach_prioritaet),
            'prioritaet_werte': list(nach_prioritaet.values()),
        },
        'jahres_daten': jahrgaenge,
        'report_date': stichtag,
        'report_year_start': jahrgaenge[0]['year'],
        'report_year_end': jahrgaenge[-1]['year'],
        'kpi': _kennzahlen(oeffentlich),
    }


def _verteilung(
    antraege: AntragQuerySet, feld: str, auswahl: list[tuple[str, str]]
) -> dict[str, int]:
    zeilen = antraege.order_by().values(feld).annotate(n=Count('pk')).values_list(feld, 'n')
    anzahl = dict(zeilen)
    return {str(label): anzahl.get(code, 0) for code, label in auswahl}


def _jahrgaenge(antraege: AntragQuerySet, aktuelles_jahr: int) -> list[Jahrgang]:
    jahre = range(aktuelles_jahr - BERICHTSJAHRE + 1, aktuelles_jahr + 1)
    ergebnis = Entscheidung.Ergebnis
    zeilen = (
        antraege.order_by()
        .annotate(year=ExtractYear('erstellt_am'))
        .filter(year__gte=jahre[0], year__lte=jahre[-1])
        .values('year')
        .annotate(
            eingereicht=Count('pk'),
            abgeschlossen=Count('pk', filter=Q(status=Status.ABGESCHLOSSEN)),
            genehmigt=Count('pk', filter=Q(entscheidung__ergebnis=ergebnis.GENEHMIGT)),
            abgelehnt=Count('pk', filter=Q(entscheidung__ergebnis=ergebnis.ABGELEHNT)),
        )
    )
    nach_jahr: dict[int, dict[str, Any]] = {zeile['year']: dict(zeile) for zeile in zeilen}

    jahrgaenge: list[Jahrgang] = []
    vorjahr: int | None = None
    for jahr in jahre:
        zeile = nach_jahr.get(jahr, {})
        eingereicht = zeile.get('eingereicht', 0)
        abgeschlossen = zeile.get('abgeschlossen', 0)
        genehmigt, abgelehnt = zeile.get('genehmigt', 0), zeile.get('abgelehnt', 0)
        eindeutig = genehmigt + abgelehnt
        laufend = jahr == aktuelles_jahr
        jahrgaenge.append(
            Jahrgang(
                year=jahr,
                eingereicht=eingereicht,
                abgeschlossen=abgeschlossen,
                genehmigt=genehmigt,
                abgelehnt=abgelehnt,
                genehmigungsquote=prozent(genehmigt, eindeutig) if eindeutig else None,
                abschlussquote=prozent(abgeschlossen, eingereicht) if eingereicht else None,
                trend='in_progress' if laufend else _trend(eingereicht, vorjahr),
                is_current_year=laufend,
            )
        )
        vorjahr = eingereicht
    return jahrgaenge


def _trend(wert: int, vorjahr: int | None) -> str:
    if vorjahr is None:
        return 'unknown'
    if wert == vorjahr:
        return 'steady'
    return 'up' if wert > vorjahr else 'down'


def _kennzahlen(antraege: AntragQuerySet) -> dict[str, int]:
    ergebnis = Entscheidung.Ergebnis
    bestand = antraege.aggregate(
        total=Count('pk'),
        abgeschlossen=Count('pk', filter=Q(status=Status.ABGESCHLOSSEN)),
    )
    urteile = Entscheidung.objects.filter(antrag__oeffentlich=True).aggregate(
        total=Count('pk'),
        genehmigt=Count('pk', filter=Q(ergebnis=ergebnis.GENEHMIGT)),
        abgelehnt=Count('pk', filter=Q(ergebnis=ergebnis.ABGELEHNT)),
    )
    eindeutig = urteile['genehmigt'] + urteile['abgelehnt']
    return {
        **bestand,
        'genehmigt': urteile['genehmigt'],
        'abgelehnt': urteile['abgelehnt'],
        'binary_decisions': eindeutig,
        'all_decisions': urteile['total'],
        'other_decisions': urteile['total'] - eindeutig,
        'quote': prozent(urteile['genehmigt'], eindeutig),
        'completion_rate': prozent(bestand['abgeschlossen'], bestand['total']),
        'rejection_rate': prozent(urteile['abgelehnt'], eindeutig),
    }
