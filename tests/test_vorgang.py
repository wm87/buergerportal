"""Fachregeln der Vorgangsbearbeitung über die HTTP-Schnittstelle."""

from datetime import timedelta

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from portal import services
from portal.forms import VorgangForm
from portal.models import Abstimmung, Antrag, Benachrichtigung, Entscheidung, WorkflowSchritt

S = WorkflowSchritt.Status
ENTSCHEIDUNG = {'ergebnis': 'genehmigt', 'begruendung': 'Im öffentlichen Interesse.'}


def url(name, antrag, *args):
    return reverse(f'portal:{name}', args=[antrag.pk, *args])


# ── Einreichen und Bearbeiten ────────────────────────────────────────────────
EINGABE = {
    'titel': 'Defekte Laterne am Parkweg',
    'beschreibung': 'Die Laterne ist seit drei Wochen ausgefallen.',
    'kategorie': 'mangel',
    'prioritaet': 'mittel',
    'oeffentlich': 'on',
}


def test_einreichen_legt_ablauf_an(als, buerger):
    response = als(buerger).post(reverse('portal:antrag_erstellen'), EINGABE)
    antrag = Antrag.objects.get()
    assert response.url == url('antrag_detail', antrag)
    assert antrag.ersteller == buerger
    assert antrag.aktenzeichen.startswith(f'BP-{timezone.localdate().year}-')
    assert [s.status for s in antrag.workflow_schritte.all()] == [
        S.ABGESCHLOSSEN,
        S.AKTIV,
        *[S.AUSSTEHEND] * 5,
    ]
    assert antrag.gesamtdeadline == timezone.localdate() + timedelta(days=62)


@pytest.mark.parametrize(
    ('feld', 'wert'), [('titel', 'zu kurz'), ('beschreibung', 'auch zu kurz'), ('kategorie', 'x')]
)
def test_einreichen_lehnt_ungueltige_angaben_ab(als, buerger, feld, wert):
    response = als(buerger).post(reverse('portal:antrag_erstellen'), EINGABE | {feld: wert})
    assert feld in response.context['form'].errors
    assert 'aria-invalid="true"' in response.content.decode()
    assert not Antrag.objects.exists()


def test_eigenes_anliegen_vor_der_pruefung_aenderbar(als, buerger, antrag):
    client = als(buerger)
    assert client.get(url('antrag_bearbeiten', antrag)).context['form'].instance == antrag
    client.post(url('antrag_bearbeiten', antrag), EINGABE)
    antrag.refresh_from_db()
    assert antrag.titel == EINGABE['titel']


def test_bearbeiten_nach_beginn_der_pruefung_gesperrt(als, buerger, antrag_neu):
    antrag = antrag_neu(status=Antrag.Status.IN_BEARBEITUNG)
    als(buerger).post(url('antrag_bearbeiten', antrag), EINGABE)
    antrag.refresh_from_db()
    assert antrag.titel != EINGABE['titel']


def test_bearbeiten_laesst_angaben_der_verwaltung_stehen(buerger, amt, antrag):
    """Beide haben dasselbe Anliegen geladen, die Verwaltung speichert zuerst."""
    Antrag.objects.filter(pk=antrag.pk).update(zugewiesen_an=amt, prioritaet='hoch')
    antrag.titel = 'Neuer Titel des Anliegens'
    services.aendere_anliegen(antrag, ['titel'])
    antrag.refresh_from_db()
    assert (antrag.titel, antrag.zugewiesen_an) == ('Neuer Titel des Anliegens', amt)
    assert antrag.prioritaet == 'hoch'

    Antrag.objects.filter(pk=antrag.pk).update(status=Antrag.Status.IN_BEARBEITUNG)
    with pytest.raises(services.VorgangsFehler, match='bereits begonnen'):
        services.aendere_anliegen(antrag, ['titel'])


def test_fremdes_anliegen_nicht_bearbeitbar(als, nachbarin, antrag):
    assert als(nachbarin).get(url('antrag_bearbeiten', antrag)).status_code == 404


# ── Abstimmung ───────────────────────────────────────────────────────────────
def test_abstimmung_ohne_stimmen_wird_angezeigt(client, antrag_neu):
    assert client.get(url('antrag_detail', antrag_neu(abstimmung_aktiv=True))).status_code == 200


def test_stimme_laesst_sich_aendern_aber_nicht_doppeln(als, nachbarin, antrag_neu):
    antrag = antrag_neu(abstimmung_aktiv=True)
    client = als(nachbarin)
    client.post(url('abstimmen', antrag), {'stimme': 'dafuer'})
    client.post(url('abstimmen', antrag), {'stimme': 'dagegen'})
    assert list(Abstimmung.objects.values_list('stimme', flat=True)) == ['dagegen']


@pytest.mark.parametrize(
    'zustand',
    [
        {'abstimmung_aktiv': False},
        {'abstimmung_aktiv': True, 'abstimmung_ende': timezone.localdate() - timedelta(days=1)},
    ],
    ids=['nicht gestartet', 'Frist abgelaufen'],
)
def test_keine_stimme_ausserhalb_der_abstimmung(als, nachbarin, antrag_neu, zustand):
    als(nachbarin).post(url('abstimmen', antrag_neu(**zustand)), {'stimme': 'dafuer'})
    assert not Abstimmung.objects.exists()


def test_keine_stimme_durch_verwaltung_oder_mit_ungueltigem_wert(als, amt, nachbarin, antrag_neu):
    antrag = antrag_neu(abstimmung_aktiv=True)
    als(amt).post(url('abstimmen', antrag), {'stimme': 'dafuer'})
    als(nachbarin).post(url('abstimmen', antrag), {'stimme': 'vielleicht'})
    assert not Abstimmung.objects.exists()


def test_stimmenbild_zaehlt_enthaltungen(nachbarin, amt, buerger, antrag):
    for person, stimme in ((nachbarin, 'enthalten'), (amt, 'dafuer'), (buerger, 'dafuer')):
        Abstimmung.objects.create(antrag=antrag, buerger=person, stimme=stimme)
    bild = antrag.stimmenbild
    assert (bild.dafuer, bild.dagegen, bild.enthalten, bild.gesamt) == (2, 0, 1, 3)
    assert (bild.dafuer_prozent, bild.dagegen_prozent, bild.bis_enthalten) == (67, 0, 100)


# ── Ablauf ───────────────────────────────────────────────────────────────────
def schliesse_ab(client, antrag, nr, **daten):
    schritt = antrag.workflow_schritte.get(schritt_nr=nr)
    response = client.post(url('schritt_abschliessen', antrag, schritt.pk), daten)
    schritt.refresh_from_db()
    antrag.refresh_from_db()
    return response, schritt


def test_schritt_abschliessen_behaelt_frist_und_aktiviert_naechsten(als, amt, antrag):
    frist = antrag.workflow_schritte.get(schritt_nr=2).deadline
    _, schritt = schliesse_ab(als(amt), antrag, 2, notiz='Vollständig.')
    assert (schritt.status, schritt.deadline) == (S.ABGESCHLOSSEN, frist)
    assert (schritt.bearbeiter, schritt.notiz) == (amt, 'Vollständig.')
    assert antrag.workflow_schritte.get(schritt_nr=3).status == S.AKTIV
    assert antrag.status == Antrag.Status.IN_BEARBEITUNG


def test_nur_der_aktive_schritt_ist_abschliessbar(als, amt, antrag):
    _, schritt = schliesse_ab(als(amt), antrag, 7)
    assert schritt.status == S.AUSSTEHEND


def test_ungueltige_frist_zeigt_fehler_statt_still_zu_scheitern(als, amt, antrag):
    response, schritt = schliesse_ab(als(amt), antrag, 2, deadline='gestern')
    assert response.status_code == 422
    assert 'deadline' in response.context['schritt_form'].errors
    assert schritt.status == S.AKTIV


def test_kompletter_ablauf_oeffnet_und_schliesst_die_abstimmung(als, amt, antrag):
    client = als(amt)
    schliesse_ab(client, antrag, 2)
    schliesse_ab(client, antrag, 3)
    assert antrag.status == Antrag.Status.BETEILIGUNG
    assert antrag.abstimmung_offen
    assert antrag.abstimmung_ende >= timezone.localdate() + timedelta(days=30)

    schliesse_ab(client, antrag, 4)
    assert not antrag.abstimmung_aktiv
    schliesse_ab(client, antrag, 5)
    client.post(url('entscheiden', antrag), ENTSCHEIDUNG)
    schliesse_ab(client, antrag, 7)
    assert antrag.status == Antrag.Status.ABGESCHLOSSEN
    assert antrag.fortschritt_prozent == 100


def test_ohne_entscheidung_endet_kein_vorgang(als, amt, antrag):
    client = als(amt)
    for nr in (2, 3, 4, 5):
        schliesse_ab(client, antrag, nr)
    assert 'Schritt abschließen' not in client.get(url('antrag_detail', antrag)).content.decode()
    _, schritt = schliesse_ab(client, antrag, 6)
    assert (schritt.status, antrag.status) == (S.AKTIV, Antrag.Status.ENTSCHEIDUNG)


def test_fristen_folgen_einer_spaeter_begonnenen_abstimmung(als, amt, antrag):
    """Sonst gälte der Vorgang als überfällig, während noch abgestimmt wird."""
    vor = timedelta(days=40)
    for schritt in antrag.workflow_schritte.all():
        WorkflowSchritt.objects.filter(pk=schritt.pk).update(deadline=schritt.deadline - vor)
    Antrag.objects.filter(pk=antrag.pk).update(gesamtdeadline=antrag.gesamtdeadline - vor)
    for nr in (2, 3):
        schliesse_ab(als(amt), antrag, nr)
    fristen = {s.schritt_nr: s.deadline for s in antrag.workflow_schritte.all()}
    assert antrag.abstimmung_ende == fristen[4] == timezone.localdate() + timedelta(days=30)
    assert fristen[4] < fristen[5] < fristen[6] < fristen[7] == antrag.gesamtdeadline


def test_interne_anliegen_erhalten_keine_oeffentliche_abstimmung(als, amt, antrag_neu):
    antrag = antrag_neu(oeffentlich=False)
    for nr in (2, 3):
        schliesse_ab(als(amt), antrag, nr)
    assert not antrag.abstimmung_aktiv


# ── Entscheidung ─────────────────────────────────────────────────────────────
def test_entscheidung_nur_einmal_moeglich(als, amt, antrag):
    client = als(amt)
    client.post(url('entscheiden', antrag), ENTSCHEIDUNG)
    zweite = client.post(url('entscheiden', antrag), ENTSCHEIDUNG | {'ergebnis': 'abgelehnt'})
    assert zweite.status_code == 302
    assert Entscheidung.objects.get().ergebnis == 'genehmigt'
    antrag.refresh_from_db()
    assert antrag.status == Antrag.Status.ENTSCHIEDEN
    assert 'Im öffentlichen Interesse.' in client.get(zweite.url).content.decode()


def test_fruehe_entscheidung_ueberspringt_offene_schritte(als, amt, antrag):
    """Danach darf kein Schritt den Status zurücksetzen oder die Abstimmung öffnen."""
    client = als(amt)
    client.post(url('entscheiden', antrag), ENTSCHEIDUNG)
    stand = [s.status for s in antrag.workflow_schritte.all()]
    assert stand == [S.ABGESCHLOSSEN, *[S.UEBERSPRUNGEN] * 4, S.ABGESCHLOSSEN, S.AKTIV]
    for nr in (2, 3):
        schliesse_ab(client, antrag, nr)
    assert (antrag.status, antrag.abstimmung_aktiv) == (Antrag.Status.ENTSCHIEDEN, False)
    schliesse_ab(client, antrag, 7)
    assert (antrag.status, antrag.fortschritt_prozent) == (Antrag.Status.ABGESCHLOSSEN, 100)
    assert 'Entfallen' in client.get(url('antrag_detail', antrag)).content.decode()


def test_ablehnung_bleibt_am_status_erkennbar(als, amt, antrag):
    client = als(amt)
    client.post(url('entscheiden', antrag), ENTSCHEIDUNG | {'ergebnis': 'abgelehnt'})
    schliesse_ab(client, antrag, 7)
    assert antrag.status == Antrag.Status.ABGELEHNT


def test_vertagung_laesst_eine_endgueltige_entscheidung_zu(als, amt, antrag):
    client = als(amt)
    vertagt = {'ergebnis': 'vertagt', 'begruendung': 'Ein Gutachten fehlt.'}
    client.post(url('entscheiden', antrag), vertagt)
    antrag.refresh_from_db()
    assert antrag.status == Antrag.Status.ENTSCHEIDUNG
    assert antrag.workflow_schritte.get(schritt_nr=6).status == S.AKTIV
    seite = client.get(url('antrag_detail', antrag)).content.decode()
    assert 'Ein Gutachten fehlt.' in seite
    assert 'Entscheidung treffen' in seite

    client.post(url('entscheiden', antrag), ENTSCHEIDUNG)
    antrag.refresh_from_db()
    assert (Entscheidung.objects.get().ergebnis, antrag.status) == ('genehmigt', 'entschieden')


def test_entscheidung_ohne_begruendung_zeigt_fehler(als, amt, antrag):
    response = als(amt).post(url('entscheiden', antrag), {'ergebnis': 'genehmigt'})
    assert response.status_code == 422
    assert 'begruendung' in response.context['entscheidung_form'].errors


# ── Verwaltungsangaben und Benachrichtigungen ────────────────────────────────
@pytest.fixture
def speichere(als, amt):
    """Sendet das Vorgangsformular, vorbelegt mit dem aktuellen Stand."""

    def sende(antrag, **daten):
        antrag.refresh_from_db()
        form = VorgangForm(antrag=antrag)
        werte = {feld.name: feld.value() for feld in form if feld.value() is not None} | daten
        antwort = als(amt).post(url('vorgang_aktualisieren', antrag), werte)
        antrag.refresh_from_db()
        return antwort

    return sende


def test_zuweisung_beginnt_die_pruefung_und_benachrichtigt(speichere, amt, antrag):
    kollege = type(amt).objects.create_user('klein', rolle='amtstraeger', verifiziert=True)
    speichere(antrag, prioritaet='hoch', zugewiesen_an=kollege.pk)
    assert (antrag.zugewiesen_an, antrag.prioritaet) == (kollege, 'hoch')
    assert antrag.status == Antrag.Status.VORPRUEFUNG
    gesendet = set(Benachrichtigung.objects.values_list('empfaenger__username', 'typ'))
    assert gesendet == {('klein', 'zuweisung'), ('max', 'status')}


def test_veraltetes_formular_ueberschreibt_nichts(speichere, als, amt, antrag):
    client = als(amt)
    seite = client.get(url('antrag_detail', antrag)).context['vorgang_form']['stand'].value()
    for nr in (2, 3, 4):
        schliesse_ab(client, antrag, nr)
    antwort = speichere(antrag, stand=seite, prioritaet='kritisch')
    assert 'inzwischen geändert' in str(*get_messages(antwort.wsgi_request))
    assert (antrag.prioritaet, antrag.status) == ('mittel', Antrag.Status.ENTSCHEIDUNG)
    assert not antrag.abstimmung_aktiv


def test_zurueckgezogenes_anliegen_ist_ganz_beendet(speichere, als, amt, nachbarin, antrag):
    for nr in (2, 3):
        schliesse_ab(als(amt), antrag, nr)
    assert antrag.abstimmung_offen
    speichere(antrag, zurueckgezogen='on')
    assert antrag.status == Antrag.Status.ZURUECKGEZOGEN
    als(nachbarin).post(url('abstimmen', antrag), {'stimme': 'dafuer'})
    assert not Abstimmung.objects.exists()
    assert not antrag.workflow_schritte.filter(status__in=[S.AKTIV, S.AUSSTEHEND]).exists()
    als(amt).post(url('entscheiden', antrag), ENTSCHEIDUNG)
    assert not Entscheidung.objects.exists()


def test_abstimmung_verlaengern_verschiebt_spaetere_fristen(speichere, als, amt, antrag):
    for nr in (2, 3):
        schliesse_ab(als(amt), antrag, nr)
    vorher, ende = antrag.gesamtdeadline, antrag.abstimmung_ende + timedelta(days=14)
    speichere(antrag, abstimmung_ende=ende.isoformat())
    assert (antrag.abstimmung_ende, antrag.gesamtdeadline) == (ende, vorher + timedelta(days=14))
    assert antrag.workflow_schritte.get(schritt_nr=4).deadline == ende

    gestern = timezone.localdate() - timedelta(days=1)
    antwort = speichere(antrag, abstimmung_ende=gestern.isoformat())
    assert 'abstimmung_ende' in antwort.context['vorgang_form'].errors
    assert antrag.abstimmung_ende == ende


def test_zuweisung_nur_an_freigeschaltete_konten(speichere, unverifiziert, antrag):
    antwort = speichere(antrag, zugewiesen_an=unverifiziert.pk)
    assert antwort.status_code == 422
    assert 'zugewiesen_an' in antwort.context['vorgang_form'].errors


def test_kommentar_benachrichtigt_nur_andere(als, buerger, nachbarin, amt, antrag):
    als(buerger).post(url('kommentieren', antrag), {'text': 'Gibt es Neuigkeiten?'})
    assert not Benachrichtigung.objects.exists()
    als(nachbarin).post(url('kommentieren', antrag), {'text': 'Ich bin auch betroffen.'})
    als(amt).post(url('kommentieren', antrag), {'text': 'Wir prüfen das.'})
    assert Benachrichtigung.objects.filter(empfaenger=buerger).count() == 2
    offiziell = antrag.kommentare.values_list('ist_behoerden_kommentar', flat=True)
    assert list(offiziell) == [False, False, True]


def test_lange_diskussion_wird_geblaettert(als, buerger, antrag, settings):
    settings.KOMMENTARE_JE_SEITE = 2
    client = als(buerger)
    for nummer in range(5):
        antwort = client.post(url('kommentieren', antrag), {'text': f'Beitrag {nummer}'})
    assert antwort.url == url('antrag_detail', antrag) + '?page=3#diskussion'
    letzte = client.get(antwort.url).content.decode()
    assert 'Beitrag 4' in letzte
    assert 'Beitrag 3' not in letzte
    assert 'Diskussion <span>5</span>' in letzte


def test_leerer_kommentar_zeigt_fehler(als, buerger, antrag):
    response = als(buerger).post(url('kommentieren', antrag), {'text': '  '})
    assert response.status_code == 422
    assert 'text' in response.context['kommentar_form'].errors


# ── Regeln unterhalb der Oberfläche ──────────────────────────────────────────
def test_dienste_pruefen_rechte_selbst(unverifiziert, antrag):
    with pytest.raises(services.VorgangsFehler, match='freigeschaltet'):
        services.entscheide(antrag, unverifiziert, Entscheidung(**ENTSCHEIDUNG))


def test_aktenzeichen_weicht_belegten_nummern_aus(monkeypatch, antrag_neu):
    nummern = iter([1, 1, 2])
    monkeypatch.setattr('portal.models.secrets.randbelow', lambda _: next(nummern))
    jahr = timezone.localdate().year
    assert [antrag_neu().aktenzeichen, antrag_neu().aktenzeichen] == [
        f'BP-{jahr}-10001',
        f'BP-{jahr}-10002',
    ]


def test_aktenzeichen_meldet_erschoepften_nummernkreis(monkeypatch, antrag_neu):
    monkeypatch.setattr('portal.models.secrets.randbelow', lambda _: 1)
    antrag_neu()
    with pytest.raises(RuntimeError, match='Kein freies Aktenzeichen'):
        antrag_neu()


def test_fristanzeige_der_schritte():
    heute = timezone.localdate()
    ueberfaellig = WorkflowSchritt(status=S.AKTIV, deadline=heute - timedelta(days=5))
    assert (ueberfaellig.ist_ueberfaellig, ueberfaellig.tage_ueberfaellig) == (True, 5)
    assert ueberfaellig.get_status_css() == 'step-overdue'
    bald = WorkflowSchritt(status=S.AKTIV, deadline=heute + timedelta(days=3))
    assert (bald.bald_faellig, bald.ist_ueberfaellig) == (True, False)
    erledigt = WorkflowSchritt(status=S.ABGESCHLOSSEN, deadline=heute - timedelta(days=9))
    assert (erledigt.tage_bis_deadline, erledigt.ist_ueberfaellig) == (None, False)
