"""Listen, Übersichten und Startseite."""

import json
import re
from datetime import datetime, timedelta
from html import unescape
from urllib.parse import parse_qs

import pytest
from django.urls import reverse
from django.utils import timezone

from portal.models import Abstimmung, Antrag, Benachrichtigung, Entscheidung, Kommentar

LISTE = 'portal:antraege_liste'
BEHOERDE = 'portal:behoerden_dashboard'


def startseitendaten(client):
    seite = client.get('/').content.decode()
    assert 'id="home-root"' in seite
    return json.loads(re.search(r'id="homepage-data"[^>]*>(.*?)</script>', seite, re.DOTALL)[1])


@pytest.mark.django_db
def test_leere_startseite(client):
    daten = startseitendaten(client)
    assert daten['stats'] == {
        'gesamt': 0,
        'in_bearbeitung': 0,
        'abgeschlossen': 0,
        'abstimmung': 0,
        'entschieden': 0,
    }
    assert daten['requests'] == []
    assert daten['authenticated'] is False
    assert (daten['cases'], daten['story'], daten['daysToDecision']) == ([], None, None)
    assert [schritt['days'] for schritt in daten['process']] == [0, 3, 14, 30, 7, 5, 3]


def test_startseite_zeigt_und_zaehlt_nur_oeffentliches(client, antrag_neu):
    antrag_neu(status=Antrag.Status.IN_BEARBEITUNG)
    antrag_neu(status=Antrag.Status.IN_BEARBEITUNG, oeffentlich=False)
    daten = startseitendaten(client)
    assert daten['stats']['in_bearbeitung'] == daten['stats']['gesamt'] == 1
    assert len(daten['requests']) == 1


def test_startseite_zeigt_laufende_vorgaenge_mit_ort(client, antrag_neu, amt, nachbarin):
    antrag_neu(titel='In Prüfung', status=Antrag.Status.IN_BEARBEITUNG)
    antrag_neu(titel='Erledigt', status=Antrag.Status.ABGESCHLOSSEN)
    antrag_neu(titel='Intern', abstimmung_aktiv=True, oeffentlich=False)
    antrag_neu(titel='Ohne Stimmen', abstimmung_aktiv=True)
    ende = timezone.localdate() + timedelta(days=9)
    beliebt = antrag_neu(
        titel='Radweg',
        abstimmung_aktiv=True,
        abstimmung_ende=ende,
        zugewiesen_an=amt,
        breitengrad=51.3397,
        laengengrad=12.3731,
    )
    Abstimmung.objects.create(antrag=beliebt, buerger=nachbarin, stimme='dafuer')

    faelle = startseitendaten(client)['cases']
    assert [fall['title'] for fall in faelle] == ['Radweg', 'Ohne Stimmen', 'In Prüfung']
    radweg, _, pruefung = faelle
    assert (radweg['department'], radweg['district']) == ('Bauamt', 'Mitte')
    assert radweg['point'] == [12.3731, 51.3397]
    assert radweg['voting'] == {'approval': 100, 'votes': 1}
    assert radweg['deadline'] == f'{ende:%d.%m.%Y}'
    assert radweg['currentStep'] == 2
    assert (pruefung['voting'], pruefung['point']) == (None, None)


@pytest.fixture
def erledigt(antrag_neu, amt, django_user_model):
    """Ein Anliegen in der Innenstadt, das alle Schritte durchlaufen hat."""

    def erzeuge(*, dafuer=8, dagegen=2, ergebnis='genehmigt', **angaben):
        ort = {'breitengrad': 51.3278, 'laengengrad': 12.3963}
        antrag = antrag_neu(**{**ort, 'status': 'abgeschlossen', 'zugewiesen_an': amt, **angaben})
        for nummer in range(dafuer + dagegen):
            name = f'{antrag.pk}-{nummer}'
            Abstimmung.objects.create(
                antrag=antrag,
                buerger=django_user_model.objects.create_user(name),
                stimme='dafuer' if nummer < dafuer else 'dagegen',
            )
        beginn = timezone.now() - timedelta(days=60)
        Antrag.objects.filter(pk=antrag.pk).update(erstellt_am=beginn)
        for schritt in antrag.workflow_schritte.all():
            schritt.status = 'abgeschlossen'
            schritt.abgeschlossen_am = beginn + timedelta(days=schritt.schritt_nr * 5)
            schritt.save()
        Entscheidung.objects.create(
            antrag=antrag, amtstraeger=amt, ergebnis=ergebnis, begruendung='x', massnahmen='y'
        )
        return antrag

    return erzeuge


def test_startseite_erzaehlt_den_weg_eines_echten_anliegens(client, erledigt):
    antrag = erledigt(titel='Bänke im Park')
    geschichte = startseitendaten(client)['story']
    assert (geschichte['id'], geschichte['title']) == (antrag.pk, 'Bänke im Park')
    assert (geschichte['votes'], geschichte['approval']) == (10, 80)
    assert (geschichte['result'], geschichte['department']) == ('Genehmigt', 'Bauamt')
    assert [schritt['day'] for schritt in geschichte['steps']] == [0, 10, 15, 20, 25, 30, 35]
    assert geschichte['daysToDecision'] == 60


@pytest.mark.parametrize(
    'angaben',
    [
        {'oeffentlich': False},
        {'ergebnis': 'abgelehnt'},
        {'dafuer': 5, 'dagegen': 5},
        {'dafuer': 3, 'dagegen': 0},
        {'breitengrad': 51.40, 'laengengrad': 12.37},
        {'status': 'entschieden'},
    ],
    ids=['intern', 'abgelehnt', 'Patt', 'kaum Stimmen', 'am Stadtrand', 'nicht abgeschlossen'],
)
def test_ungeeignete_anliegen_werden_nicht_erzaehlt(client, erledigt, angaben):
    erledigt(**angaben)
    assert startseitendaten(client)['story'] is None


def test_lichter_und_suchverzeichnis_nur_oeffentlich(client, antrag_neu):
    ort = {'breitengrad': 51.3265, 'laengengrad': 12.3330}
    erstes = antrag_neu(titel='Mit Ort', standort='Kanal', **ort)
    zweites = antrag_neu(titel='Ohne Ort', abstimmung_aktiv=True)
    antrag_neu(titel='Intern', oeffentlich=False, **ort)
    jahr = timezone.localdate().year
    lichter = client.get(reverse('portal:lichter')).json()['lichter']
    assert lichter == [[erstes.pk, 'Mit Ort', 12.333, 51.3265, 'laufend', jahr]]
    zeilen = client.get(reverse('portal:suchverzeichnis')).json()['anliegen']
    assert [(z[0], z[1], z[5]) for z in zeilen] == [
        (zweites.pk, 'Ohne Ort', 'abstimmung'),
        (erstes.pk, 'Mit Ort', 'laufend'),
    ]
    assert zeilen[1][2:5] == ['Kanal', 'Südwest', erstes.aktenzeichen]


def test_startseite_nennt_mittlere_dauer_bis_zur_entscheidung(client, antrag_neu, amt):
    for tage, oeffentlich in ((10, True), (20, True), (90, False)):
        antrag = antrag_neu(oeffentlich=oeffentlich, status='abgeschlossen')
        beginn = timezone.now() - timedelta(days=tage)
        Antrag.objects.filter(pk=antrag.pk).update(erstellt_am=beginn)
        Entscheidung.objects.create(
            antrag=antrag, amtstraeger=amt, ergebnis='genehmigt', begruendung='x'
        )
    assert startseitendaten(client)['daysToDecision'] == 15


@pytest.mark.parametrize('kategorie', Antrag.Kategorie)
def test_karten_nennen_das_thema_kurz(client, antrag_neu, kategorie):
    antrag = antrag_neu(kategorie=kategorie)
    assert antrag.kategorie_kurz in kategorie.label or kategorie == 'vorschlag'
    assert '/' not in antrag.kategorie_kurz
    assert startseitendaten(client)['requests'][0]['categoryLabel'] == antrag.kategorie_kurz
    assert f'</svg>{antrag.kategorie_kurz}</span>' in re.sub(
        r'\s*\n\s*', '', client.get(reverse(LISTE)).content.decode()
    )


def test_startseite_maskiert_html(client, antrag_neu):
    antrag_neu(titel='</script><script>alert(1)</script>')
    assert '<script>alert(1)' not in client.get('/').content.decode()


def test_zaehler_vervielfachen_sich_nicht(client, antrag, buerger, nachbarin, amt):
    for person in (buerger, nachbarin, amt):
        Abstimmung.objects.create(antrag=antrag, buerger=person, stimme='dafuer')
    for sichtbar in (True, True, False):
        Kommentar.objects.create(antrag=antrag, autor=buerger, text='x', oeffentlich=sichtbar)
    eintrag = client.get(reverse(LISTE)).context['antraege'][0]
    assert (eintrag.kommentar_count, eintrag.stimmen_count) == (2, 3)


@pytest.mark.parametrize(
    ('anfrage', 'erwartet'),
    [
        ({'q': 'spielplatz'}, ['Spielplatz']),
        ({'q': 'Parkweg'}, ['Laterne']),
        ({'kat': 'umwelt'}, ['Spielplatz']),
        ({'status': 'vorpruefung'}, ['Laterne']),
        ({'kat': 'umwelt', 'status': 'vorpruefung'}, []),
        ({'status': 'abstimmung'}, ['Spielplatz']),
        ({'page': '999'}, ['Laterne', 'Spielplatz']),
    ],
)
def test_liste_filtern(client, antrag_neu, anfrage, erwartet):
    gestern = timezone.localdate() - timedelta(days=1)
    abgelaufen = {'abstimmung_aktiv': True, 'abstimmung_ende': gestern}
    antrag_neu(titel='Laterne', standort='Parkweg 3', status='vorpruefung', **abgelaufen)
    antrag_neu(titel='Spielplatz', kategorie='umwelt', abstimmung_aktiv=True)
    treffer = client.get(reverse(LISTE), anfrage).context['antraege']
    assert sorted(a.titel for a in treffer) == erwartet


def test_listen_brauchen_konstant_viele_abfragen(
    client, als, amt, buerger, antrag_neu, django_assert_max_num_queries
):
    for _ in range(12):
        antrag_neu(zugewiesen_an=amt)
    with django_assert_max_num_queries(3):
        client.get(reverse(LISTE))
    verwaltung = als(amt)
    with django_assert_max_num_queries(10):
        verwaltung.get(reverse(BEHOERDE))
    person = als(buerger)
    with django_assert_max_num_queries(8):
        person.get(reverse('portal:dashboard'))


def test_blaettern_behaelt_filter(als, amt, antrag_neu):
    for index in range(21):
        antrag_neu(
            titel=f'Vorgang {index}',
            kategorie='mangel',
            status='in_bearbeitung',
            prioritaet='hoch',
            zugewiesen_an=amt,
        )
    filter_werte = {
        'status': 'in_bearbeitung',
        'kat': 'mangel',
        'prio': 'hoch',
        'assigned': 'me',
        'q': 'Vorgang',
    }
    response = als(amt).get(reverse(BEHOERDE), filter_werte)
    assert response.context['antraege'].paginator.count == 21
    seite = response.content.decode()
    ziel = unescape(re.search(r'href="\?([^"]*page=2[^"]*)"', seite)[1])
    assert parse_qs(ziel) == {k: [v] for k, v in filter_werte.items()} | {'page': ['2']}
    for option in ('in_bearbeitung', 'mangel', 'hoch', 'me'):
        assert f'<option value="{option}" selected>' in seite


def test_datum_gilt_in_ortszeit(client, antrag_neu):
    """Kurz nach Mitternacht ist in der Datenbank (UTC) noch der Vortag."""
    antrag = antrag_neu(breitengrad=51.3265, laengengrad=12.3330)
    neujahr = datetime(2026, 1, 1, 0, 30, tzinfo=timezone.get_default_timezone())
    Antrag.objects.filter(pk=antrag.pk).update(erstellt_am=neujahr)
    assert startseitendaten(client)['requests'][0]['createdAt'] == '01.01.2026'
    punkt = client.get(reverse('portal:kartendaten')).json()['anliegen'][0]
    assert (punkt['datum'], punkt['jahr']) == ('1. Januar 2026', 2026)


def test_ueberfaellige_schritte_mit_datum(als, amt, antrag_neu):
    antrag = antrag_neu(zugewiesen_an=amt)
    antrag_neu(titel='Pünktlich')
    frist = timezone.localdate() - timedelta(days=5)
    antrag.workflow_schritte.filter(schritt_nr=2).update(deadline=frist)
    response = als(amt).get(reverse(BEHOERDE))
    assert response.context['stats']['overdue'] == 1
    seite = response.content.decode()
    assert f'Frist {frist:%d.%m.%Y}' in seite
    assert f'Zuständig: {amt.display_name}' in seite
    gefiltert = als(amt).get(reverse(BEHOERDE), {'frist': 'ueberschritten'})
    assert list(gefiltert.context['antraege']) == [antrag]


def test_persoenliche_uebersicht_zaehlt_alle_ungelesenen(als, buerger, antrag_neu):
    laufend = antrag_neu(abstimmung_aktiv=True)
    antrag_neu(abstimmung_aktiv=True, abstimmung_ende=timezone.localdate() - timedelta(days=1))
    Benachrichtigung.objects.bulk_create(
        Benachrichtigung(empfaenger=buerger, typ='status', text='x', antrag=laufend)
        for _ in range(11)
    )
    kontext = als(buerger).get(reverse('portal:dashboard')).context
    assert kontext['stats']['ungelesen'] == 11
    assert len(kontext['notifs']) == 8
    assert list(kontext['abstimmungen']) == [laufend]


def test_verwaltung_liest_eigene_benachrichtigungen_in_der_uebersicht(als, amt, buerger, antrag):
    client, ziel = als(amt), reverse(BEHOERDE)
    assert 'benachrichtigungen-titel' not in client.get(ziel).content.decode()

    Benachrichtigung.objects.create(empfaenger=buerger, typ='status', text='Für Max', antrag=antrag)
    Benachrichtigung.objects.bulk_create(
        Benachrichtigung(empfaenger=amt, typ='zuweisung', text=f'Meldung {nr}', antrag=antrag)
        for nr in range(7)
    )
    seite = client.get(ziel).content.decode()
    assert seite.count('class="notif-item"') == 5
    assert 'Alle Nachrichten (7 ungelesen)' in seite
    assert f'{antrag.titel} →' in seite
    assert 'Für Max' not in seite

    client.post(reverse('portal:notifs_gelesen'))
    assert 'benachrichtigungen-titel' not in client.get(ziel).content.decode()


def test_benachrichtigungen_zaehlen_und_nur_per_post_lesen(als, buerger, nachbarin):
    for person in (buerger, buerger, nachbarin):
        Benachrichtigung.objects.create(empfaenger=person, typ='status', text='x')
    client = als(buerger)
    anzahl, gelesen = reverse('portal:notifs_count'), reverse('portal:notifs_gelesen')
    client.get(gelesen)
    assert client.get(anzahl).json() == {'count': 2}
    assert client.post(gelesen).url == reverse('portal:dashboard')
    assert client.get(anzahl).json() == {'count': 0}
    assert Benachrichtigung.objects.filter(gelesen=False).get().empfaenger == nachbarin


def test_alle_nachrichten_bleiben_nachlesbar(als, buerger, nachbarin, antrag, settings):
    settings.NACHRICHTEN_JE_SEITE = 3
    Benachrichtigung.objects.create(empfaenger=nachbarin, typ='status', text='Für Anna')
    for nummer in range(4):
        Benachrichtigung.objects.create(
            empfaenger=buerger, typ='status', text=f'Meldung {nummer}', antrag=antrag
        )
    client, ziel = als(buerger), reverse('portal:benachrichtigungen')
    assert '4 ungelesen' in client.get(ziel).content.decode()
    assert client.post(reverse('portal:notifs_gelesen'), {'von': 'liste'}).url == ziel
    seiten = [client.get(ziel, {'page': nr}).content.decode() for nr in (1, 2)]
    assert [re.findall(r'Meldung \d', seite) for seite in seiten] == [
        ['Meldung 3', 'Meldung 2', 'Meldung 1'],
        ['Meldung 0'],
    ]
    assert 'Alles gelesen' in seiten[0]
    assert 'Für Anna' not in ''.join(seiten)


def test_alle_eigenen_anliegen_sind_erreichbar(als, buerger, nachbarin, antrag_neu, settings):
    settings.EIGENE_JE_SEITE = 2
    for nummer in range(5):
        antrag_neu(titel=f'Eigenes Anliegen {nummer}')
    antrag_neu(titel='Fremdes Anliegen', ersteller=nachbarin)
    client, adresse, gefunden = als(buerger), reverse('portal:dashboard'), []
    while adresse:
        seite = client.get(adresse).content.decode()
        gefunden += re.findall(r'Eigenes Anliegen \d', seite)
        weiter = re.search(r'href="(\?page=\d+)#meine-anliegen" rel="next"', seite)
        adresse = reverse('portal:dashboard') + weiter[1] if weiter else None
    assert gefunden == [f'Eigenes Anliegen {nummer}' for nummer in (4, 3, 2, 1, 0)]
    assert '5 bis 5 von 5' in seite
    assert 'Fremdes' not in seite


def test_kennzahl_zaehlt_alle_laufenden_abstimmungen(als, buerger, nachbarin, antrag_neu):
    for _ in range(7):
        antrag_neu(abstimmung_aktiv=True, ersteller=nachbarin)
    kontext = als(buerger).get(reverse('portal:dashboard')).context
    assert (len(kontext['abstimmungen']), kontext['abstimmungen_gesamt']) == (5, 7)
