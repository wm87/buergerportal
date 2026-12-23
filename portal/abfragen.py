"""Lesende Abfragen für Startseite und Übersichten."""

from typing import TYPE_CHECKING, Any

from django.db.models import Count, F, Q, QuerySet
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from . import geo, statistik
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
        'cases': _laufende_faelle(),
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
        'mapTiles': static('karte/leipzig.pmtiles'),
        'links': {
            'createRequest': reverse('portal:antrag_erstellen'),
            'requestList': reverse('portal:antraege_liste'),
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


# ── Karte ────────────────────────────────────────────────────────────────────
def kartendaten() -> list[dict[str, Any]]:
    """Alle öffentlichen Anliegen mit Ort. Vertrag: ``frontend/src/karte/daten.ts``."""
    antraege = Antrag.objects.veroeffentlicht().auf_der_karte().mit_zaehlern()
    return [_kartenpunkt(antrag) for antrag in antraege.order_by('-erstellt_am')]


def _kartenpunkt(antrag: Any) -> dict[str, Any]:
    stimmen = antrag.stimmen_count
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
        'jahr': timezone.localtime(antrag.erstellt_am).year,
        'datum': date_format(antrag.erstellt_am, 'j. F Y'),
        'stimmen': stimmen,
        'dafuer': statistik.anteil(antrag.dafuer_count, stimmen),
        'ende': date_format(antrag.abstimmung_ende, 'j. F')
        if antrag.abstimmung_offen and antrag.abstimmung_ende
        else None,
        'url': reverse('portal:antrag_detail', args=[antrag.pk]),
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
