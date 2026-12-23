"""Fachliche Abläufe rund um Anliegen.

Jede Änderung an einem Vorgang läuft über dieses Modul. Hier liegen die Regeln,
die unabhängig von der Oberfläche gelten, sowie Transaktionen und Sperren.
"""

from dataclasses import dataclass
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
from .workflow import (
    SCHRITT_BETEILIGUNG,
    SCHRITT_ENTSCHEIDUNG,
    SCHRITT_VORPRUEFUNG,
    WORKFLOW_TEMPLATE,
)

if TYPE_CHECKING:
    from accounts.models import CustomUser

_STATUS_JE_SCHRITT = {
    3: Antrag.Status.IN_BEARBEITUNG,
    4: Antrag.Status.BETEILIGUNG,
    5: Antrag.Status.ENTSCHEIDUNG,
    6: Antrag.Status.ENTSCHEIDUNG,
    7: Antrag.Status.ENTSCHIEDEN,
}


NICHT_MEHR_AENDERBAR = 'Die Prüfung hat bereits begonnen. Das Anliegen ist nicht mehr änderbar.'


class VorgangsFehler(Exception):
    """Eine Fachregel verbietet die Aktion. Der Text ist für die Anzeige bestimmt."""


@dataclass(frozen=True, slots=True)
class Vorgangsangaben:
    """Was die Verwaltung außerhalb des Ablaufs festlegt.

    ``stand`` ist der Zeitpunkt der letzten Änderung, den das Formular angezeigt hat.
    """

    stand: str
    prioritaet: str
    zugewiesen_an: CustomUser | None = None
    abstimmung_ende: date | None = None
    zurueckgezogen: bool = False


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
def aendere_anliegen(antrag: Antrag, felder: list[str]) -> Antrag:
    """Speichert Änderungen des Erstellers, solange die Prüfung nicht begonnen hat.

    Geschrieben werden nur die genannten Felder. Sonst ginge verloren, was die
    Verwaltung während der Bearbeitung eingetragen hat.
    """
    if not _gesperrt(antrag).bearbeitbar:
        raise VorgangsFehler(NICHT_MEHR_AENDERBAR)
    antrag.save(update_fields=[*felder, 'stadtbezirk', 'aktualisiert_am'])
    return antrag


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
    if schritt.schritt_nr == SCHRITT_ENTSCHEIDUNG:
        raise VorgangsFehler('Dieser Schritt endet, sobald die Entscheidung eingetragen ist.')

    schritt.bearbeiter = bearbeiter or schritt.bearbeiter or akteur
    schritt.notiz = notiz or schritt.notiz
    schritt.deadline = deadline or schritt.deadline
    schritt.status = WorkflowSchritt.Status.ABGESCHLOSSEN
    schritt.abgeschlossen_am = timezone.now()
    schritt.save()

    naechster = antrag.workflow_schritte.filter(schritt_nr=schritt.schritt_nr + 1).first()
    if naechster is None:
        antrag.status = _endstatus(antrag)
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


def _endstatus(antrag: Antrag) -> Antrag.Status:
    """Abgelehnte Anliegen bleiben auch nach dem letzten Schritt als solche erkennbar."""
    entscheidung = Entscheidung.objects.filter(antrag=antrag).first()
    if entscheidung and entscheidung.ergebnis == Entscheidung.Ergebnis.ABGELEHNT:
        return Antrag.Status.ABGELEHNT
    return Antrag.Status.ABGESCHLOSSEN


def _schalte_abstimmung(antrag: Antrag, aktiver_schritt: WorkflowSchritt | None) -> None:
    """Koppelt die Abstimmung an den Beteiligungsschritt des Ablaufs."""
    if aktiver_schritt is None or aktiver_schritt.schritt_nr != SCHRITT_BETEILIGUNG:
        antrag.abstimmung_aktiv = False
        return
    if not antrag.oeffentlich:
        return
    antrag.abstimmung_aktiv = True
    volle_dauer = timezone.localdate() + timedelta(days=aktiver_schritt.dauer_tage)
    ende = max(aktiver_schritt.deadline, volle_dauer)
    _setze_abstimmungsende(antrag, ende)
    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.ABSTIMMUNG,
        f'Abstimmung zu {antrag.aktenzeichen} läuft bis {date_format(ende, "d.m.Y")}',
    )


def _setze_abstimmungsende(antrag: Antrag, ende: date) -> None:
    """Verschiebt mit der Abstimmung auch alle späteren Fristen.

    Sonst gälte ein Vorgang als überfällig, während die Abstimmung noch läuft.
    """
    schritte = list(antrag.workflow_schritte.filter(schritt_nr__gte=SCHRITT_BETEILIGUNG))
    beteiligung = next(s for s in schritte if s.schritt_nr == SCHRITT_BETEILIGUNG)
    verschiebung = ende - beteiligung.deadline
    for schritt in schritte:
        schritt.deadline += verschiebung
    WorkflowSchritt.objects.bulk_update(schritte, ['deadline'])
    antrag.abstimmung_ende = ende
    if antrag.gesamtdeadline:
        antrag.gesamtdeadline += verschiebung


@transaction.atomic
def entscheide(antrag: Antrag, akteur: CustomUser, entscheidung: Entscheidung) -> Entscheidung:
    """Speichert die offizielle Entscheidung und führt den Ablauf entsprechend weiter.

    Entschieden werden darf auch vorzeitig; ausgelassene Schritte gelten dann als
    übersprungen. Eine Vertagung ist vorläufig: Der Entscheidungsschritt bleibt offen, bis
    eine endgültige Entscheidung sie ersetzt.
    """
    _pruefe_verwaltung(akteur)
    antrag = _gesperrt(antrag)
    vertagt = Entscheidung.Ergebnis.VERTAGT
    bisherige = Entscheidung.objects.filter(antrag=antrag).first()
    if bisherige and bisherige.ergebnis != vertagt:
        raise VorgangsFehler('Zu diesem Anliegen liegt bereits eine Entscheidung vor.')
    if antrag.status not in Antrag.OFFEN:
        raise VorgangsFehler('Dieser Vorgang ist bereits beendet.')
    if bisherige:
        bisherige.delete()
    entscheidung.antrag = antrag
    entscheidung.amtstraeger = akteur
    entscheidung.save()

    schritte, stand = antrag.workflow_schritte, WorkflowSchritt.Status
    schritte.filter(schritt_nr__lt=SCHRITT_ENTSCHEIDUNG).exclude(status=stand.ABGESCHLOSSEN).update(
        status=stand.UEBERSPRUNGEN
    )
    entscheidungsschritt = schritte.filter(schritt_nr=SCHRITT_ENTSCHEIDUNG)
    if entscheidung.ergebnis == vertagt:
        entscheidungsschritt.update(status=stand.AKTIV)
        antrag.status = Antrag.Status.ENTSCHEIDUNG
    else:
        entscheidungsschritt.update(
            status=stand.ABGESCHLOSSEN, abgeschlossen_am=timezone.now(), bearbeiter=akteur
        )
        schritte.filter(schritt_nr=SCHRITT_ENTSCHEIDUNG + 1).update(status=stand.AKTIV)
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
def aktualisiere_vorgang(antrag: Antrag, akteur: CustomUser, angaben: Vorgangsangaben) -> Antrag:
    """Übernimmt Verwaltungsangaben und informiert die Beteiligten.

    Hat seit dem Aufruf des Formulars jemand anderes gespeichert, bleiben dessen Angaben
    erhalten. Mit der ersten Zuweisung beginnt die Vorprüfung.
    """
    _pruefe_verwaltung(akteur)
    antrag = _gesperrt(antrag)
    if angaben.stand != antrag.aktualisiert_am.isoformat():
        raise VorgangsFehler(
            'Der Vorgang wurde inzwischen geändert. Bitte prüfen Sie den neuen Stand '
            'und speichern Sie noch einmal.'
        )
    vorher, zustaendig = antrag.zugewiesen_an, angaben.zugewiesen_an
    antrag.prioritaet = angaben.prioritaet
    antrag.zugewiesen_an = zustaendig
    if angaben.abstimmung_ende and antrag.abstimmung_offen:
        _setze_abstimmungsende(antrag, angaben.abstimmung_ende)
    if angaben.zurueckgezogen and antrag.status in Antrag.OFFEN:
        _ziehe_zurueck(antrag, akteur)
    elif zustaendig and antrag.status == Antrag.Status.EINGEREICHT:
        _beginne_vorpruefung(antrag, akteur)
    antrag.save()
    if zustaendig and zustaendig not in {vorher, akteur}:
        Benachrichtigung.objects.create(
            empfaenger=zustaendig,
            typ=Benachrichtigung.Typ.ZUWEISUNG,
            antrag=antrag,
            text=f'Ihnen wurde Antrag {antrag.aktenzeichen} zugewiesen',
        )
    return antrag


def _beginne_vorpruefung(antrag: Antrag, akteur: CustomUser) -> None:
    antrag.status = Antrag.Status.VORPRUEFUNG
    if antrag.ersteller != akteur:
        Benachrichtigung.objects.create(
            empfaenger=antrag.ersteller,
            typ=Benachrichtigung.Typ.STATUS,
            antrag=antrag,
            text=f'Die Prüfung von Antrag {antrag.aktenzeichen} hat begonnen',
        )


def _ziehe_zurueck(antrag: Antrag, akteur: CustomUser) -> None:
    """Beendet den Ablauf: Offene Schritte entfallen, eine laufende Abstimmung schließt."""
    fertig = WorkflowSchritt.Status.ABGESCHLOSSEN
    antrag.workflow_schritte.exclude(status=fertig).update(
        status=WorkflowSchritt.Status.UEBERSPRUNGEN
    )
    antrag.status = Antrag.Status.ZURUECKGEZOGEN
    antrag.abstimmung_aktiv = False
    _benachrichtige(
        antrag,
        Benachrichtigung.Typ.STATUS,
        f'Antrag {antrag.aktenzeichen} wurde zurückgezogen',
        ausser=akteur,
    )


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
