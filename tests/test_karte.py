"""Orte, Stadtbezirke und Kartendaten."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from portal import abfragen, geo
from portal.models import Abstimmung, Antrag

MARKT = {'breitengrad': 51.3404, 'laengengrad': 12.3747}
CONNEWITZ = {'breitengrad': 51.3090, 'laengengrad': 12.3735}
HALLE = {'breitengrad': 51.4825, 'laengengrad': 11.9697}


@pytest.mark.parametrize(
    ('breite', 'laenge', 'bezirk'),
    [
        (51.3404, 12.3747, 'Mitte'),
        (51.3090, 12.3735, 'Süd'),
        (51.3150, 12.2830, 'West'),
        (51.3960, 12.3730, 'Nord'),
        (51.4825, 11.9697, ''),
        (0, 0, ''),
    ],
)
def test_stadtbezirk_aus_koordinaten(breite, laenge, bezirk):
    assert geo.stadtbezirk(breite, laenge) == bezirk


def test_bezirke_im_modell_und_in_den_kartendaten_stimmen_ueberein():
    hoehe, umrisse = geo.umrisse()
    assert {umriss.name for umriss in umrisse} == set(Antrag.Stadtbezirk.values)
    assert 500 < hoehe < 900
    for umriss in umrisse:
        assert 0 <= float(umriss.x) <= 600
        assert 0 <= float(umriss.y) <= hoehe
        assert umriss.pfad.startswith('M')


def test_entfernung_in_metern():
    markt, connewitz = tuple(MARKT.values()), tuple(CONNEWITZ.values())
    assert geo.entfernung(markt, markt) == 0
    assert geo.entfernung(markt, connewitz) == pytest.approx(3496, abs=20)


def test_bezirk_folgt_den_koordinaten(antrag_neu):
    antrag = antrag_neu(**MARKT)
    assert antrag.stadtbezirk == 'Mitte'
    antrag.breitengrad, antrag.laengengrad = CONNEWITZ.values()
    antrag.save()
    assert Antrag.objects.get(pk=antrag.pk).stadtbezirk == 'Süd'
    antrag.breitengrad = None
    antrag.save()
    assert Antrag.objects.get(pk=antrag.pk).stadtbezirk == ''


# ── Kartenseite ──────────────────────────────────────────────────────────────
def test_kartenseite_verweist_auf_eigene_daten(client, db):
    inhalt = client.get(reverse('portal:karte')).content.decode()
    assert 'data-kacheln="/static/karte/leipzig.pmtiles"' in inhalt
    assert f'href="{reverse("portal:kartendaten")}"' in inhalt
    assert '<option value="Südwest">Südwest</option>' in inhalt


def test_kartendaten_nur_oeffentlich_und_mit_ort(client, antrag_neu, buerger, nachbarin):
    morgen = timezone.localdate() + timedelta(days=1)
    abstimmung = antrag_neu(titel='Brunnen', abstimmung_aktiv=True, abstimmung_ende=morgen, **MARKT)
    Abstimmung.objects.create(antrag=abstimmung, buerger=buerger, stimme='dafuer')
    Abstimmung.objects.create(antrag=abstimmung, buerger=nachbarin, stimme='dagegen')
    antrag_neu(titel='Erledigt', status=Antrag.Status.ABGESCHLOSSEN, **CONNEWITZ)
    antrag_neu(titel='Intern', oeffentlich=False, **MARKT)
    antrag_neu(titel='Ohne Ort')

    daten = client.get(reverse('portal:kartendaten')).json()['anliegen']
    erledigt, brunnen = daten
    assert (erledigt['titel'], erledigt['stand'], erledigt['bezirk']) == (
        'Erledigt',
        'entschieden',
        'Süd',
    )
    assert (brunnen['titel'], brunnen['stand']) == ('Brunnen', 'abstimmung')
    assert (brunnen['stimmen'], brunnen['dafuer']) == (2, 50)
    assert brunnen['punkt'] == [12.3747, 51.3404]
    assert brunnen['ende']
    assert brunnen['url'] == reverse('portal:antrag_detail', args=[abstimmung.pk])


def test_kartendaten_werden_zwischengespeichert(client, antrag_neu, django_assert_num_queries):
    antraege = [antrag_neu(**MARKT) for _ in range(3)]
    ziel = reverse('portal:kartendaten')
    with django_assert_num_queries(2):
        antwort = client.get(ziel)
    with django_assert_num_queries(1):
        assert client.get(ziel).content == antwort.content
    unveraendert = client.get(ziel, headers={'if-none-match': antwort.headers['ETag']})
    assert (unveraendert.status_code, unveraendert.content) == (304, b'')

    # Was nicht mehr öffentlich ist, verschwindet ohne Verzögerung.
    antraege[0].oeffentlich = False
    antraege[0].save()
    assert len(client.get(ziel).json()['anliegen']) == 2


def test_karte_und_statistik_nennen_anliegen_ohne_ort(client, antrag_neu):
    antrag_neu(titel='Auf der Karte', **MARKT)
    seiten = [reverse(f'portal:{name}') for name in ('karte', 'statistiken')]
    for ziel in seiten:
        assert '?bezirk=ohne' not in client.get(ziel).content.decode()
    antrag_neu(titel='Nur als Text', standort='Irgendwo im Süden')
    antrag_neu(titel='Intern', oeffentlich=False)
    for ziel in seiten:
        inhalt = client.get(ziel).content.decode()
        assert 'Ein Anliegen ist nicht auf der Karte markiert' in inhalt
        assert f'{reverse("portal:antraege_liste")}?bezirk=ohne' in inhalt
    liste = client.get(reverse('portal:antraege_liste'), {'bezirk': 'ohne'})
    assert [a.titel for a in liste.context['antraege']] == ['Nur als Text']


def test_beschreibungen_fuer_die_kartensuche(client, antrag_neu):
    antrag = antrag_neu(beschreibung='Der Brunnen am Markt ist undicht.', **MARKT)
    antrag_neu(beschreibung='Vertraulich', oeffentlich=False, **MARKT)
    antrag_neu(beschreibung='Ohne Punkt')
    texte = client.get(reverse('portal:kartentexte')).json()['texte']
    assert texte == {str(antrag.pk): 'Der Brunnen am Markt ist undicht.'}
    assert (
        f'data-texte="{reverse("portal:kartentexte")}"'
        in client.get(reverse('portal:karte')).content.decode()
    )


def test_liste_nach_stadtbezirk(client, antrag_neu):
    antrag_neu(titel='Am Markt', **MARKT)
    antrag_neu(titel='Am Kreuz', **CONNEWITZ)
    treffer = client.get(reverse('portal:antraege_liste'), {'bezirk': 'Süd'}).context['antraege']
    assert [antrag.titel for antrag in treffer] == ['Am Kreuz']


# ── Fallakte ─────────────────────────────────────────────────────────────────
def test_in_der_naehe_nach_entfernung_ohne_internes(client, antrag_neu):
    hier = antrag_neu(titel='Hier', **MARKT)
    antrag_neu(titel='Weit weg', **CONNEWITZ)
    antrag_neu(titel='Nebenan', breitengrad=51.3410, laengengrad=12.3760)
    antrag_neu(titel='Geheim nebenan', oeffentlich=False, **MARKT)
    antrag_neu(titel='Ohne Ort')
    assert [n.titel for n, _ in abfragen.in_der_naehe(hier)] == ['Nebenan', 'Weit weg']

    inhalt = client.get(reverse('portal:antrag_detail', args=[hier.pk])).content.decode()
    assert 'data-punkt="12.3747 51.3404"' in inhalt
    assert '3,5 km entfernt' in inhalt
    assert 'Geheim' not in inhalt


def test_fallakte_ohne_ort_zeigt_keine_karte(client, antrag):
    inhalt = client.get(reverse('portal:antrag_detail', args=[antrag.pk])).content.decode()
    assert 'data-kleine-karte' not in inhalt
    assert 'In der Nähe' not in inhalt


# ── Formular ─────────────────────────────────────────────────────────────────
ANGABEN = {
    'titel': 'Trinkbrunnen am Markt',
    'beschreibung': 'Im Sommer fehlt hier kostenloses Trinkwasser für alle.',
    'kategorie': 'vorschlag',
    'prioritaet': 'mittel',
    'oeffentlich': 'on',
}


@pytest.mark.parametrize(
    ('ort', 'bezirk'), [(MARKT, 'Mitte'), ({}, ''), ({'breitengrad': 51.34, 'laengengrad': ''}, '')]
)
def test_ort_ist_freiwillig(als, buerger, ort, bezirk):
    antwort = als(buerger).post(reverse('portal:antrag_erstellen'), {**ANGABEN, **ort})
    assert antwort.status_code == 302
    antrag = Antrag.objects.get()
    assert (antrag.stadtbezirk, antrag.punkt is None) == (bezirk, not bezirk)


def test_ort_ausserhalb_wird_abgelehnt(als, buerger):
    antwort = als(buerger).post(reverse('portal:antrag_erstellen'), {**ANGABEN, **HALLE})
    assert 'Bitte markieren Sie auf der Karte einen Ort in Leipzig.' in antwort.content.decode()
    assert not Antrag.objects.exists()
