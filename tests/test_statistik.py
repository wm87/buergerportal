import pytest
from django.urls import reverse
from django.utils import timezone

from portal.abfragen import _trend
from portal.models import Antrag, Entscheidung

pytestmark = pytest.mark.django_db


@pytest.fixture
def entschieden(antrag_neu, amt):
    def erzeuge(ergebnis, **angaben):
        antrag = antrag_neu(**angaben)
        Entscheidung.objects.create(
            antrag=antrag, amtstraeger=amt, ergebnis=ergebnis, begruendung='Test'
        )
        return antrag

    return erzeuge


def bericht(client):
    return client.get(reverse('portal:statistiken'))


def test_ohne_daten_keine_division_durch_null(client):
    response = bericht(client)
    kontext, jahr = response.context, timezone.localdate().year
    assert kontext['chart_data']['years'] == list(range(jahr - 9, jahr + 1))
    assert set(kontext['kpi'].values()) == {0}
    assert '0 erfassten Entscheidungsergebnissen' in response.content.decode()


def test_jahreswerte_und_quoten(client, entschieden):
    entschieden('genehmigt', status=Antrag.Status.ABGESCHLOSSEN)
    entschieden('abgelehnt', status=Antrag.Status.ABGELEHNT)
    kontext = bericht(client).context
    aktuell = kontext['jahres_daten'][-1]
    assert (aktuell['eingereicht'], aktuell['abgeschlossen']) == (2, 1)
    assert (aktuell['genehmigungsquote'], aktuell['abschlussquote']) == (50, 50)
    assert aktuell['trend'] == 'in_progress'
    kpi = kontext['kpi']
    assert (kpi['quote'], kpi['completion_rate'], kpi['rejection_rate']) == (50, 50, 50)
    assert kontext['jahres_daten'][0]['genehmigungsquote'] is None


def test_quote_beruecksichtigt_nur_eindeutige_ergebnisse(client, entschieden):
    for ergebnis in ('genehmigt', 'abgelehnt', 'teilgenehmigt', 'vertagt'):
        entschieden(ergebnis)
    kpi = bericht(client).context['kpi']
    assert (kpi['quote'], kpi['binary_decisions']) == (50, 2)
    assert (kpi['all_decisions'], kpi['other_decisions']) == (4, 2)


def test_interne_vorgaenge_fehlen_im_bericht(client, entschieden):
    entschieden('genehmigt', oeffentlich=False, kategorie='mangel')
    kontext = bericht(client).context
    assert (kontext['kpi']['total'], kontext['kpi']['all_decisions']) == (0, 0)
    assert sum(kontext['chart_data']['kategorie_werte']) == 0


@pytest.mark.parametrize(
    ('wert', 'vorjahr', 'trend'),
    [(3, None, 'unknown'), (3, 3, 'steady'), (4, 3, 'up'), (2, 3, 'down')],
)
def test_trend(wert, vorjahr, trend):
    assert _trend(wert, vorjahr) == trend
