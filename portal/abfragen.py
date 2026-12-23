"""Lesende Abfragen für Startseite und Übersichten."""

from typing import TYPE_CHECKING, Any

from django.db.models import Count, F, Q, QuerySet
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from . import statistik
from .models import Antrag, Benachrichtigung, WorkflowSchritt
from .workflow import WORKFLOW_TEMPLATE

if TYPE_CHECKING:
    from accounts.models import CustomUser

    from .models import AntragQuerySet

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
        'daysToDecision': statistik.mittlere_dauer(statistik.entschiedene()),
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
