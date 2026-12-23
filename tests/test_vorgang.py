"""Fachregeln der Vorgangsbearbeitung über die HTTP-Schnittstelle."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from portal import services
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
    assert (bild.dafuer_prozent, bild.dagegen_prozent, bild.enthalten_prozent) == (67, 0, 33)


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
    for nr in (5, 6, 7):
        schliesse_ab(client, antrag, nr)
    assert antrag.status == Antrag.Status.ABGESCHLOSSEN
    assert antrag.fortschritt_prozent == 100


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


def test_entscheidung_ohne_begruendung_zeigt_fehler(als, amt, antrag):
    response = als(amt).post(url('entscheiden', antrag), {'ergebnis': 'genehmigt'})
    assert response.status_code == 422
    assert 'begruendung' in response.context['entscheidung_form'].errors


# ── Verwaltungsangaben und Benachrichtigungen ────────────────────────────────
def test_zuweisung_und_status_benachrichtigen_beteiligte(als, amt, buerger, antrag):
    kollege = type(amt).objects.create_user('klein', rolle='amtstraeger', verifiziert=True)
    daten = {'status': 'in_bearbeitung', 'prioritaet': 'hoch', 'zugewiesen_an': kollege.pk}
    als(amt).post(url('vorgang_aktualisieren', antrag), daten)
    antrag.refresh_from_db()
    assert (antrag.zugewiesen_an, antrag.prioritaet) == (kollege, 'hoch')
    gesendet = set(Benachrichtigung.objects.values_list('empfaenger__username', 'typ'))
    assert gesendet == {('klein', 'zuweisung'), ('klein', 'status'), ('max', 'status')}


def test_ungueltiger_status_wird_nicht_als_stand_angezeigt(als, amt, antrag):
    response = als(amt).post(url('vorgang_aktualisieren', antrag), {'status': 'unsinn'})
    assert response.status_code == 422
    assert response.context['antrag'].status == Antrag.Status.EINGEREICHT


def test_zuweisung_nur_an_freigeschaltete_konten(als, amt, unverifiziert, antrag):
    daten = {'status': 'vorpruefung', 'prioritaet': 'mittel', 'zugewiesen_an': unverifiziert.pk}
    response = als(amt).post(url('vorgang_aktualisieren', antrag), daten)
    assert 'zugewiesen_an' in response.context['status_form'].errors


def test_kommentar_benachrichtigt_nur_andere(als, buerger, nachbarin, amt, antrag):
    als(buerger).post(url('kommentieren', antrag), {'text': 'Gibt es Neuigkeiten?'})
    assert not Benachrichtigung.objects.exists()
    als(nachbarin).post(url('kommentieren', antrag), {'text': 'Ich bin auch betroffen.'})
    als(amt).post(url('kommentieren', antrag), {'text': 'Wir prüfen das.'})
    assert Benachrichtigung.objects.filter(empfaenger=buerger).count() == 2
    offiziell = antrag.kommentare.values_list('ist_behoerden_kommentar', flat=True)
    assert list(offiziell) == [False, False, True]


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
