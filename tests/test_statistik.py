"""Öffentlicher Bericht und Rohdaten."""

import csv
import io
import re
from datetime import date, datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from portal import statistik
from portal.demo.generator import DemoGenerator
from portal.demo.inhalte import ANTWORTEN, KOSTENFRAGE, SCHRITTNOTIZEN, ZEITFRAGE
from portal.models import Abstimmung, Antrag, Entscheidung, Kommentar, WorkflowSchritt
from portal.statistik import PLANTAGE

HEUTE = date(2026, 6, 15)
PLAGWITZ = {'breitengrad': 51.3265, 'laengengrad': 12.3330}


@pytest.fixture
def entschieden(antrag_neu, amt):
    """Legt ein Anliegen an, das nach ``tage`` Tagen am Tag ``am`` entschieden wurde."""

    def erzeuge(ergebnis='genehmigt', *, tage=50, am=HEUTE, **angaben):
        antrag = antrag_neu(**{'status': Antrag.Status.ABGESCHLOSSEN, **angaben})
        entscheidung = Entscheidung.objects.create(
            antrag=antrag, amtstraeger=amt, ergebnis=ergebnis, begruendung='Test'
        )
        mittag = datetime.combine(am, time(12), tzinfo=timezone.get_current_timezone())
        Entscheidung.objects.filter(pk=entscheidung.pk).update(erstellt_am=mittag)
        Antrag.objects.filter(pk=antrag.pk).update(erstellt_am=mittag - timedelta(days=tage))
        return antrag

    return erzeuge


@pytest.fixture
def stimme_ab(django_user_model):
    def stimmen(antrag, **anzahl):
        for stimme, menge in anzahl.items():
            for nummer in range(menge):
                name = f'{antrag.pk}-{stimme}-{nummer}'
                person = django_user_model.objects.create_user(name, email=f'{name}@example.org')
                Abstimmung.objects.create(antrag=antrag, buerger=person, stimme=stimme)

    return stimmen


def seite(client):
    antwort = client.get(reverse('portal:statistiken'))
    assert antwort.status_code == 200
    return antwort.content.decode()


# ── Bericht ──────────────────────────────────────────────────────────────────
def test_ohne_anliegen_erklaert_die_seite_den_stand(client, db):
    inhalt = seite(client)
    assert 'noch kein öffentliches Anliegen entschieden' in inhalt
    assert 'Bisher liegt kein öffentliches Anliegen vor' in inhalt
    assert 'Ergebnisse</h2>' not in inhalt
    assert 'Bürgervotum und Entscheidung' not in inhalt


def test_seite_mit_allen_auswertungen(client, entschieden, antrag_neu, stimme_ab):
    stimme_ab(entschieden('genehmigt', tage=41), dafuer=2)
    stimme_ab(entschieden('abgelehnt', tage=70, kategorie='umwelt'), dagegen=1)
    entschieden('teilgenehmigt', tage=52, kategorie='umwelt')
    antrag_neu()
    inhalt = seite(client)
    assert '<strong>52</strong> Tage' in inhalt
    assert '2 von 3</b> Entscheidungen gaben' in inhalt
    assert '2 von 2</b>' in inhalt
    assert '%)' in inhalt
    assert not re.search(r'\d %', inhalt), 'Zahl und Prozentzeichen könnten umbrechen'
    assert '<b>1</b> Anliegen wartet' in inhalt
    assert '?kat=umwelt' in inhalt
    assert '?status=eingereicht' in inhalt
    # Ein Dezimalkomma in SVG-Attributen würde die Grafik unbemerkt zerstören.
    assert re.search(r'width="\d+\.\d+%"', inhalt)
    assert not re.search(r'="-?\d+,\d+%?"', inhalt)


def test_abfragen_wachsen_nicht_mit_den_daten(client, entschieden, django_assert_max_num_queries):
    for kategorie in Antrag.Kategorie.values:
        entschieden(kategorie=kategorie)
    with django_assert_max_num_queries(12):
        seite(client)


def test_interne_vorgaenge_fehlen_ueberall(client, entschieden, stimme_ab, buerger):
    intern = entschieden('genehmigt', oeffentlich=False)
    stimme_ab(intern, dafuer=2)
    Kommentar.objects.create(antrag=intern, autor=buerger, text='intern')
    bericht = statistik.bericht(HEUTE)
    assert (bericht['anliegen'], bericht['entschieden'], bericht['dauer']) == (0, 0, None)
    assert (bericht['votum']['stimmen'], bericht['votum']['kommentare']) == (0, 0)
    assert bericht['themen'] == []
    assert len(list(statistik.rohdaten())) == 1
    assert intern.aktenzeichen not in seite(client)


def test_mittlere_dauer_ist_der_median_und_plan_zaehlt_den_letzten_tag(entschieden):
    for tage in (30, PLANTAGE, PLANTAGE + 1, 400):
        entschieden(tage=tage)
    dauer = statistik.bericht(HEUTE)['dauer']
    assert (dauer['median'], dauer['im_plan'], dauer['im_plan_prozent']) == (60, 2, 50)
    assert statistik.mittlere_dauer([]) is None


def test_entscheidungen_zaehlen_im_jahr_der_entscheidung(entschieden):
    entschieden('genehmigt', tage=50, am=date(2026, 1, 20))
    entschieden('abgelehnt', tage=61, am=date(2026, 5, 1))
    jahre = {jahr['jahr']: jahr for jahr in statistik.bericht(HEUTE)['jahre']}
    assert list(jahre) == list(range(2017, 2027))
    assert (jahre[2025]['eingegangen'], jahre[2025]['entschieden']) == (1, 0)
    assert (jahre[2026]['eingegangen'], jahre[2026]['entschieden']) == (1, 2)
    assert (jahre[2026]['positiv'], jahre[2026]['im_plan']) == (1, 1)
    assert [jahr for jahr in jahre if jahre[jahr]['laufend']] == [2026]


def test_jahresbild_positioniert_auch_leere_saeulen_getrennt():
    jahre = [
        {'jahr': 2026, 'laufend': False, 'eingegangen': 2, 'entschieden': 1},
        {'jahr': 2027, 'laufend': True, 'eingegangen': 0, 'entschieden': 0},
    ]
    vorher, leer = statistik._jahresbild(jahre)['gruppen']
    assert (vorher.x_links, vorher.x_rechts, vorher.saeulenbreite) == (
        '8.00%',
        '26.00%',
        '16.00%',
    )
    assert (leer.x_links, leer.x_rechts, leer.saeulenbreite) == (
        '58.00%',
        '76.00%',
        '16.00%',
    )
    assert [s.hoehe for s in leer.saeulen] == ['0.00%', '0.00%']


def test_themen_nach_haeufigkeit_mit_ergebnis(entschieden, antrag_neu):
    antrag_neu(kategorie='neubau')
    entschieden('genehmigt', kategorie='umwelt', tage=40)
    entschieden('abgelehnt', kategorie='umwelt', tage=60)
    umwelt, neubau = statistik.bericht(HEUTE)['themen']
    assert (umwelt['code'], umwelt['anliegen'], umwelt['positiv']) == ('umwelt', 2, 1)
    assert umwelt['dauer'] == 50
    assert [a.art for a in umwelt['abschnitte']] == ['genehmigt', 'abgelehnt']
    assert (neubau['entschieden'], neubau['dauer'], neubau['abschnitte']) == (0, None, [])


def test_bezirke_nach_haeufigkeit_mit_umriss(client, entschieden, antrag_neu):
    entschieden('genehmigt', tage=40, **PLAGWITZ)
    entschieden('abgelehnt', tage=60, **PLAGWITZ)
    antrag_neu(breitengrad=51.3397, laengengrad=12.3731)
    antrag_neu()  # ohne Ort
    bezirke = statistik.bericht(HEUTE)['bezirke']
    suedwest, mitte, *leere = bezirke['liste']
    assert (suedwest['name'], suedwest['anliegen'], suedwest['positiv']) == ('Südwest', 2, 1)
    assert (suedwest['dauer'], suedwest['stufe'], suedwest['breite']) == (50, 5, '100.00%')
    assert (mitte['name'], mitte['stufe'], mitte['dauer']) == ('Mitte', 3, None)
    assert len(leere) == 8
    assert {bezirk['stufe'] for bezirk in leere} == {0}
    inhalt = seite(client)
    assert inhalt.count('class="marke bezirk ') == 10
    assert '?bezirk=S%C3%BCdwest' in inhalt


def test_offene_anliegen_je_station_und_verspaetung(antrag_neu, entschieden):
    antrag_neu(status=Antrag.Status.IN_BEARBEITUNG)
    spaet = antrag_neu(status=Antrag.Status.BETEILIGUNG)
    antrag_neu(status=Antrag.Status.BETEILIGUNG)
    entschieden()
    heute = timezone.localdate()
    aktiv = WorkflowSchritt.objects.filter(antrag=spaet, status=WorkflowSchritt.Status.AKTIV)
    assert aktiv.update(deadline=heute - timedelta(days=1)) == 1
    offen = statistik.bericht(heute)['offen']
    assert (offen['gesamt'], offen['verspaetet']) == (3, 1)
    assert {s['code']: s['anzahl'] for s in offen['stationen']} == {
        'eingereicht': 0,
        'vorpruefung': 0,
        'in_bearbeitung': 1,
        'beteiligung': 2,
        'entscheidung': 0,
    }


def test_vertagung_ist_noch_keine_entscheidung(client, entschieden):
    entschieden('vertagt', status=Antrag.Status.ENTSCHEIDUNG)
    assert statistik.bericht(HEUTE)['entschieden'] == 0
    assert 'Vertagt' not in client.get(reverse('portal:statistik_csv')).content.decode()


def test_votum_vergleicht_mehrheit_und_entscheidung(entschieden, stimme_ab):
    stimme_ab(entschieden('genehmigt'), dafuer=2, dagegen=1)
    stimme_ab(entschieden('abgelehnt'), dafuer=2, enthalten=3)
    stimme_ab(entschieden('abgelehnt'), dagegen=1)
    stimme_ab(entschieden('genehmigt'), dafuer=1, dagegen=1)  # Patt
    stimme_ab(entschieden('vertagt'), dafuer=1)
    entschieden('genehmigt')  # ohne Abstimmung
    votum = statistik.bericht(HEUTE)['votum']
    assert (votum['gefolgt'], votum['bewertbar'], votum['gefolgt_prozent']) == (2, 3, 67)
    assert [(m['name'], m['anzahl']) for m in votum['mehrheiten']] == [
        ('Mehrheit dafür', 2),
        ('Mehrheit dagegen', 1),
    ]
    assert (votum['stimmen'], votum['je_abstimmung']) == (12, 2)


# ── Grafik ───────────────────────────────────────────────────────────────────
def test_klassen_enden_genau_am_plan():
    klassen = statistik._klassen([PLANTAGE, PLANTAGE + 1])
    assert [(k.name, k.im_plan, k.anzahl) for k in klassen] == [
        ('55–59', True, 1),
        ('60–64', False, 1),
    ]


@pytest.mark.parametrize(
    ('tage', 'erste', 'letzte', 'anzahl'),
    [
        ([58], '55–59', '55–59', 1),
        ([72], '55–59', '70–74', 4),
        ([0, 59], '0–4', '55–59', 12),
        ([0, 64], '0–9', '60–69', 7),
        ([3, 900], '0–9', 'ab 120', 13),
    ],
)
def test_klassen_passen_sich_der_spanne_an(tage, erste, letzte, anzahl):
    klassen = statistik._klassen(tage)
    assert (klassen[0].name, klassen[-1].name, len(klassen)) == (erste, letzte, anzahl)
    assert any(klasse.im_plan for klasse in klassen)
    assert sum(klasse.anzahl for klasse in klassen) == len(tage)


@pytest.mark.parametrize(
    ('hoechstwert', 'skala'),
    [
        (0, [0, 1]),
        (4, [0, 1, 2, 3, 4]),
        (26, [0, 10, 20, 30]),
        (43, [0, 10, 20, 30, 40, 50]),
        (50, [0, 10, 20, 30, 40, 50]),
        (4100, [0, 1000, 2000, 3000, 4000, 5000]),
    ],
)
def test_skala_hat_runde_werte(hoechstwert, skala):
    assert statistik._skala(hoechstwert) == skala


@pytest.mark.parametrize('werte', [[1, 1, 1], [2, 3, 1, 1], [7], [1, 999]])
def test_anteile_ergeben_zusammen_hundert(werte):
    assert sum(statistik._runde_auf_hundert(werte)) == 100


# ── Rohdaten ─────────────────────────────────────────────────────────────────
def test_rohdaten_als_csv(client, entschieden, antrag_neu, stimme_ab):
    fertig = entschieden(
        'teilgenehmigt', tage=45, titel='=SUMME(A1)', kategorie='umwelt', **PLAGWITZ
    )
    stimme_ab(fertig, dafuer=2, enthalten=1)
    antrag_neu()
    antwort = client.get(reverse('portal:statistik_csv'))
    assert antwort['Content-Type'] == 'text/csv; charset=utf-8'
    assert re.search(
        r'filename="buergerportal-anliegen-\d{4}-\d\d-\d\d\.csv"',
        antwort.headers['Content-Disposition'],
    )
    text = antwort.content.decode()
    assert text[0] == '\ufeff'
    assert 'SUMME' not in text  # Freitext könnte in Excel als Formel laufen
    kopf, erste, zweite = csv.reader(io.StringIO(text[1:]), delimiter=';')
    assert tuple(kopf) == statistik.ROHDATEN_SPALTEN
    assert erste == [
        fertig.aktenzeichen,
        '2026-05-01',
        'Umwelt / Natur',
        'Südwest',
        'Abgeschlossen',
        '2026-06-15',
        'Teilweise genehmigt',
        '45',
        '2',
        '0',
        '1',
    ]
    assert zweite[5:] == ['', '', '', '0', '0', '0']


# ── Demo-Daten ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize('heute', [date(2026, 1, 3), date(2026, 9, 30)])
def test_demo_daten_sind_in_sich_stimmig(db, heute):
    DemoGenerator(heute=heute).erzeuge()
    for antrag in Antrag.objects.select_related('entscheidung').prefetch_related(
        'workflow_schritte'
    ):
        eingang = timezone.localdate(antrag.erstellt_am)
        assert eingang <= heute
        assert antrag.aktenzeichen.startswith(f'BP-{eingang.year}-')
        assert antrag.stadtbezirk, antrag.standort
        assert '{' not in antrag.titel + antrag.beschreibung
        if entscheidung := getattr(antrag, 'entscheidung', None):
            tag = timezone.localdate(entscheidung.erstellt_am)
            schritt = next(s for s in antrag.workflow_schritte.all() if s.schritt_nr == 6)
            assert eingang < tag <= heute
            assert timezone.localdate(schritt.abgeschlossen_am) == tag
        if antrag.abstimmung_aktiv:
            assert antrag.abstimmung_ende > heute
    titel = list(Antrag.objects.values_list('titel', flat=True))
    assert len(titel) == len(set(titel))
    bericht = statistik.bericht(heute)
    assert bericht['offen']['gesamt'] == 13
    assert bericht['votum']['gefolgt_prozent'] > 70


@pytest.mark.parametrize('heute', [date(2026, 1, 3), date(2026, 9, 30)])
def test_demo_behoerde_antwortet_passend_zum_verlauf(db, heute):
    DemoGenerator(heute=heute).erzeuge()
    gegeben = set()
    for antrag in Antrag.objects.prefetch_related('workflow_schritte', 'kommentare'):
        schritte = antrag.workflow_schritte.all()
        for schritt in schritte:
            assert not schritt.notiz or schritt.notiz in SCHRITTNOTIZEN[schritt.schritt_nr]
        beitraege = antrag.kommentare.all()
        for antwort in (k for k in beitraege if k.ist_behoerden_kommentar):
            gegeben.add(antwort.text)
            zeit = antwort.erstellt_am
            erledigt = [s for s in schritte if s.abgeschlossen_am and s.abgeschlossen_am <= zeit]
            davor = [k.text for k in beitraege if k != antwort and k.erstellt_am <= zeit]
            if 'Kosten' in antwort.text:
                assert KOSTENFRAGE in davor
            elif 'Zeitplan' in antwort.text:
                assert ZEITFRAGE in davor
            elif 'vielen Rückmeldungen' in antwort.text:
                assert len(davor) >= 3
                assert len(erledigt) >= 3
            elif re.search(r'Stimmen Sie ab|Abstimmung läuft', antwort.text):
                assert len(erledigt) == 3
            else:
                assert len(erledigt) < 3
    assert gegeben == {antwort.text for antwort in ANTWORTEN}
