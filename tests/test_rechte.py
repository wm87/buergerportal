"""Wer darf was sehen und tun? Jede Zeile der Matrix ist eine eigene Prüfung."""

import pytest
from django.urls import reverse

from portal.models import Antrag, Entscheidung

VERWALTUNG_POST = ['entscheiden', 'vorgang_aktualisieren', 'schritt_abschliessen']


def pfad(name, antrag):
    args = [antrag.pk]
    if name == 'schritt_abschliessen':
        args.append(antrag.workflow_schritte.get(schritt_nr=2).pk)
    return reverse(f'portal:{name}', args=args)


@pytest.mark.parametrize('name', VERWALTUNG_POST)
@pytest.mark.parametrize('rolle', ['buerger', 'nachbarin', 'unverifiziert'])
def test_verwaltungsaktionen_ohne_freigabe_verboten(request, als, antrag, name, rolle):
    client = als(request.getfixturevalue(rolle))
    daten = {'ergebnis': 'genehmigt', 'begruendung': 'x', 'status': 'abgeschlossen'}
    assert client.post(pfad(name, antrag), daten).status_code == 403
    antrag.refresh_from_db()
    assert antrag.status == Antrag.Status.EINGEREICHT
    assert not Entscheidung.objects.exists()


@pytest.mark.parametrize('name', [*VERWALTUNG_POST, 'kommentieren', 'abstimmen'])
def test_aktionen_erfordern_anmeldung_und_post(client, als, amt, antrag, name):
    ziel = pfad(name, antrag)
    assert client.post(ziel).url == f'{reverse("login")}?next={ziel}'
    # Die Anmeldung ruft die Adresse danach mit GET auf; sie führt zurück zum Anliegen.
    antwort = als(amt).get(ziel, follow=True)
    assert antwort.redirect_chain == [(pfad('antrag_detail', antrag), 302)]
    assert 'noch einmal ab' in antwort.content.decode()


@pytest.mark.parametrize(
    ('rolle', 'status'),
    [('buerger', 200), ('amt', 200), ('nachbarin', 404), ('unverifiziert', 404)],
)
def test_interne_anliegen_nur_fuer_beteiligte(request, als, antrag_neu, rolle, status):
    antrag = antrag_neu(oeffentlich=False)
    client = als(request.getfixturevalue(rolle))
    assert client.get(pfad('antrag_detail', antrag)).status_code == status


def test_interne_anliegen_fuer_gaeste_unsichtbar(client, antrag_neu):
    antrag = antrag_neu(oeffentlich=False)
    assert client.get(pfad('antrag_detail', antrag)).status_code == 404
    assert antrag.titel not in client.get(reverse('portal:antraege_liste')).content.decode()


def test_entzogene_freigabe_wirkt_in_laufender_sitzung(als, amt):
    client = als(amt)
    ziel = reverse('portal:behoerden_dashboard')
    assert client.get(ziel).status_code == 200
    type(amt).objects.filter(pk=amt.pk).update(verifiziert=False)
    assert client.get(ziel).status_code == 403


def test_verwaltungsformulare_nur_fuer_verwaltung_sichtbar(client, als, amt, buerger, antrag):
    ziel = pfad('antrag_detail', antrag)
    seite = als(amt).get(ziel).content.decode()
    assert 'Behörden-Aktionen' in seite
    assert 'for="id_stand"' not in seite, 'Verstecktes Feld trägt eine Beschriftung'
    for ohne_recht in (client, als(buerger)):
        assert 'Behörden-Aktionen' not in ohne_recht.get(ziel).content.decode()


def test_weiterleitung_je_nach_rolle(client, als, amt, buerger):
    ziel = reverse('portal:dashboard')
    assert client.get(ziel).status_code == 302
    assert als(amt).get(ziel).url == reverse('portal:behoerden_dashboard')
    assert als(buerger).get(ziel).status_code == 200
