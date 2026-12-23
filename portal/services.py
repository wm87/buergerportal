"""Fachliche Abläufe rund um Anliegen.

Jede Änderung an einem Vorgang läuft über dieses Modul. Hier liegen die Regeln,
die unabhängig von der Oberfläche gelten, sowie Transaktionen und Sperren.
"""

from datetime import date, timedelta
from typing import TYPE_CHECKING

from django.db import transaction
from django.utils import timezone
from django.utils.formats import date_format

from .models import (
    Abstimmung,
    Antrag,
    Benachrichtigung,
    Entscheidung,
    Kommentar,
    WorkflowSchritt,
)
from .workflow import SCHRITT_BETEILIGUNG, SCHRITT_VORPRUEFUNG, WORKFLOW_TEMPLATE

if TYPE_CHECKING:
    from accounts.models import CustomUser

_STATUS_JE_SCHRITT = {
    2: Antrag.Status.VORPRUEFUNG,
    3: Antrag.Status.IN_BEARBEITUNG,
    4: Antrag.Status.BETEILIGUNG,
    5: Antrag.Status.ENTSCHEIDUNG,
    6: Antrag.Status.ENTSCHEIDUNG,
    7: Antrag.Status.ENTSCHIEDEN,
}


class VorgangsFehler(Exception):
    """Eine Fachregel verbietet die Aktion. Der Text ist für die Anzeige bestimmt."""


def _gesperrt(antrag: Antrag) -> Antrag:
    """Lädt den Antrag mit Zeilensperre, damit parallele Aktionen nacheinander laufen."""
    return Antrag.objects.select_for_update().get(pk=antrag.pk)


@transaction.atomic
def reiche_ein(antrag: Antrag, ersteller: CustomUser) -> Antrag:
    antrag.ersteller = ersteller
    antrag.save()
    erstelle_workflow(antrag)
    return antrag


@transaction.atomic
def erstelle_workflow(antrag: Antrag) -> None:
    """Legt die sieben Schritte an; die Einreichung selbst ist damit bereits erledigt."""
    deadline = timezone.localdate()
    schritte = []
    for vorlage in WORKFLOW_TEMPLATE:
        deadline += timedelta(days=vorlage['tage'])
        erledigt = vorlage['nr'] < SCHRITT_VORPRUEFUNG
        if erledigt:
            status = WorkflowSchritt.Status.ABGESCHLOSSEN
        elif vorlage['nr'] == SCHRITT_VORPRUEFUNG:
            status = WorkflowSchritt.Status.AKTIV
        else:
            status = WorkflowSchritt.Status.AUSSTEHEND
        schritte.append(
            WorkflowSchritt(
                antrag=antrag,
                schritt_nr=vorlage['nr'],
                bezeichnung=vorlage['bezeichnung'],
                beschreibung=vorlage['beschreibung'],
                rolle_label=vorlage['rolle_label'],
                deadline=deadline,
                dauer_tage=vorlage['tage'],
                status=status,
                abgeschlossen_am=timezone.now() if erledigt else None,
            )
        )
    WorkflowSchritt.objects.bulk_create(schritte)
    antrag.gesamtdeadline = deadline
    antrag.save(update_fields=['gesamtdeadline', 'aktualisiert_am'])


@transaction.atomic
def kommentiere(antrag: Antrag, autor: CustomUser, text: str) -> Kommentar:
    kommentar = Kommentar.objects.create(
        antrag=antrag, autor=autor, text=text, ist_behoerden_kommentar=autor.kann_verwalten
    )
    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.KOMMENTAR,
        f'Neuer Kommentar zu Antrag {antrag.aktenzeichen}',
        ausser=autor,
    )
    return kommentar


@transaction.atomic
def stimme_ab(antrag: Antrag, buerger: CustomUser, stimme: str) -> Abstimmung:
    antrag = _gesperrt(antrag)
    if not buerger.ist_buerger:
        raise VorgangsFehler('Nur Bürgerinnen und Bürger können abstimmen.')
    if not antrag.abstimmung_offen:
        raise VorgangsFehler('Für dieses Anliegen läuft derzeit keine Abstimmung.')
    if stimme not in Abstimmung.Stimme:
        raise VorgangsFehler('Diese Auswahl ist nicht möglich.')
    abgabe, _ = Abstimmung.objects.update_or_create(
        antrag=antrag, buerger=buerger, defaults={'stimme': stimme}
    )
    return abgabe


@transaction.atomic
def schliesse_schritt_ab(
    schritt: WorkflowSchritt,
    akteur: CustomUser,
    *,
    bearbeiter: CustomUser | None = None,
    notiz: str = '',
    deadline: date | None = None,
) -> WorkflowSchritt:
    """Erledigt den aktiven Schritt und aktiviert den nächsten."""
    _pruefe_verwaltung(akteur)
    antrag = _gesperrt(schritt.antrag)
    schritt = antrag.workflow_schritte.get(pk=schritt.pk)
    if schritt.status != WorkflowSchritt.Status.AKTIV:
        raise VorgangsFehler('Nur der aktive Schritt kann abgeschlossen werden.')

    schritt.bearbeiter = bearbeiter or schritt.bearbeiter or akteur
    schritt.notiz = notiz or schritt.notiz
    schritt.deadline = deadline or schritt.deadline
    schritt.status = WorkflowSchritt.Status.ABGESCHLOSSEN
    schritt.abgeschlossen_am = timezone.now()
    schritt.save()

    naechster = antrag.workflow_schritte.filter(schritt_nr=schritt.schritt_nr + 1).first()
    if naechster is None:
        antrag.status = Antrag.Status.ABGESCHLOSSEN
    else:
        naechster.status = WorkflowSchritt.Status.AKTIV
        naechster.save(update_fields=['status'])
        antrag.status = _STATUS_JE_SCHRITT[naechster.schritt_nr]
    _schalte_abstimmung(antrag, naechster)
    antrag.save()

    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.STATUS,
        f'Schritt {schritt.schritt_nr} abgeschlossen: {schritt.bezeichnung}',
        ausser=akteur,
    )
    return schritt


def _schalte_abstimmung(antrag: Antrag, aktiver_schritt: WorkflowSchritt | None) -> None:
    """Koppelt die Abstimmung an den Beteiligungsschritt des Ablaufs."""
    if aktiver_schritt is None or aktiver_schritt.schritt_nr != SCHRITT_BETEILIGUNG:
        antrag.abstimmung_aktiv = False
        return
    if not antrag.oeffentlich:
        return
    antrag.abstimmung_aktiv = True
    antrag.abstimmung_ende = max(
        aktiver_schritt.deadline,
        timezone.localdate() + timedelta(days=aktiver_schritt.dauer_tage),
    )
    ende = date_format(antrag.abstimmung_ende, 'd.m.Y')
    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.ABSTIMMUNG,
        f'Abstimmung zu {antrag.aktenzeichen} läuft bis {ende}',
    )


@transaction.atomic
def entscheide(antrag: Antrag, akteur: CustomUser, entscheidung: Entscheidung) -> Entscheidung:
    """Speichert die offizielle Entscheidung. Je Vorgang ist genau eine möglich."""
    _pruefe_verwaltung(akteur)
    antrag = _gesperrt(antrag)
    if Entscheidung.objects.filter(antrag=antrag).exists():
        raise VorgangsFehler('Zu diesem Anliegen liegt bereits eine Entscheidung vor.')
    entscheidung.antrag = antrag
    entscheidung.amtstraeger = akteur
    entscheidung.save()
    antrag.status = Antrag.Status.ENTSCHIEDEN
    antrag.abstimmung_aktiv = False
    antrag.save(update_fields=['status', 'abstimmung_aktiv', 'aktualisiert_am'])
    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.ENTSCHEIDUNG,
        f'Entscheidung zu Antrag {antrag.aktenzeichen}: {entscheidung.get_ergebnis_display()}',
        ausser=akteur,
    )
    return entscheidung


@transaction.atomic
def aktualisiere_vorgang(antrag: Antrag, akteur: CustomUser) -> Antrag:
    """Übernimmt geänderte Verwaltungsangaben und informiert die Beteiligten."""
    _pruefe_verwaltung(akteur)
    vorher = _gesperrt(antrag)
    antrag.save(
        update_fields=[
            'status',
            'prioritaet',
            'zugewiesen_an',
            'abstimmung_aktiv',
            'abstimmung_ende',
            'aktualisiert_am',
        ]
    )
    neu_zustaendig = antrag.zugewiesen_an
    if neu_zustaendig and neu_zustaendig not in {vorher.zugewiesen_an, akteur}:
        Benachrichtigung.objects.create(
            empfaenger=neu_zustaendig,
            typ=Benachrichtigung.Typ.ZUWEISUNG,
            antrag=antrag,
            text=f'Ihnen wurde Antrag {antrag.aktenzeichen} zugewiesen',
        )
    if antrag.status != vorher.status:
        _benachrichtige(
            antrag,
            Benachrichtigung.Typ.STATUS,
            f'Neuer Status für {antrag.aktenzeichen}: {antrag.get_status_display()}',
            ausser=akteur,
        )
    return antrag


def _pruefe_verwaltung(akteur: CustomUser) -> None:
    # Zweite Verteidigungslinie: Die Views prüfen bereits, Skripte und Shell nicht.
    if not akteur.kann_verwalten:
        raise VorgangsFehler('Dafür ist ein freigeschaltetes Verwaltungskonto erforderlich.')


def _benachrichtige(
    antrag: Antrag, typ: Benachrichtigung.Typ, text: str, *, ausser: CustomUser | None = None
) -> None:
    """Informiert Ersteller und Zuständige, aber nie die auslösende Person selbst."""
    empfaenger = {antrag.ersteller, antrag.zugewiesen_an} - {None, ausser}
    Benachrichtigung.objects.bulk_create(
        Benachrichtigung(empfaenger=person, typ=typ, antrag=antrag, text=text)
        for person in empfaenger
        if person is not None
    )
