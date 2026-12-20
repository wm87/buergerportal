from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from portal.models import Antrag, Entscheidung


class StatisticsPageTests(TestCase):
    def test_empty_data_has_zero_safe_rates_and_ten_years(self):
        response = self.client.get('/portal/statistiken/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="statistics-data"')
        self.assertEqual(len(response.context['chart_data']['years']), 10)
        self.assertEqual(response.context['report_date'], timezone.localdate())
        self.assertEqual(response.context['report_year_start'], timezone.localdate().year - 9)
        self.assertEqual(response.context['report_year_end'], timezone.localdate().year)
        self.assertEqual(response.context['kpi']['quote'], 0)
        self.assertEqual(response.context['kpi']['completion_rate'], 0)
        self.assertEqual(response.context['kpi']['rejection_rate'], 0)
        self.assertEqual(response.context['kpi']['all_decisions'], 0)
        self.assertContains(response, '0 erfassten Entscheidungsergebnissen')
        self.assertNotContains(response, 'Daten aktuell')

    def test_yearly_charts_and_rates_match_recorded_decisions(self):
        user = get_user_model().objects.create_user(username='statistics-user')
        approved = Antrag.objects.create(
            titel='Genehmigter Antrag',
            beschreibung='Test',
            ersteller=user,
            status='abgeschlossen',
        )
        rejected = Antrag.objects.create(
            titel='Abgelehnter Antrag',
            beschreibung='Test',
            ersteller=user,
            status='abgelehnt',
        )
        Entscheidung.objects.create(
            antrag=approved,
            amtstraeger=user,
            ergebnis='genehmigt',
            begruendung='Genehmigt',
        )
        Entscheidung.objects.create(
            antrag=rejected,
            amtstraeger=user,
            ergebnis='abgelehnt',
            begruendung='Abgelehnt',
        )

        response = self.client.get('/portal/statistiken/')
        chart_data = response.context['chart_data']
        current_year_index = chart_data['years'].index(timezone.localdate().year)

        self.assertEqual(chart_data['eingereicht'][current_year_index], 2)
        self.assertEqual(chart_data['abgeschlossen'][current_year_index], 1)
        self.assertEqual(chart_data['genehmigt'][current_year_index], 1)
        self.assertEqual(chart_data['abgelehnt'][current_year_index], 1)
        self.assertEqual(response.context['kpi']['quote'], 50)
        self.assertEqual(response.context['kpi']['completion_rate'], 50)
        self.assertEqual(response.context['kpi']['rejection_rate'], 50)
        self.assertEqual(response.context['jahres_daten'][-1]['trend'], 'in_progress')

    def test_decision_rates_explain_and_exclude_non_binary_outcomes(self):
        user = get_user_model().objects.create_user(username='outcome-statistics-user')
        for index, result in enumerate(
            ['genehmigt', 'abgelehnt', 'teilgenehmigt', 'vertagt']
        ):
            antrag = Antrag.objects.create(
                titel=f'Entscheidung {index}',
                beschreibung='Test',
                ersteller=user,
            )
            Entscheidung.objects.create(
                antrag=antrag,
                amtstraeger=user,
                ergebnis=result,
                begruendung='Testentscheidung',
            )

        response = self.client.get('/portal/statistiken/')

        self.assertEqual(response.context['kpi']['quote'], 50)
        self.assertEqual(response.context['kpi']['rejection_rate'], 50)
        self.assertEqual(response.context['kpi']['binary_decisions'], 2)
        self.assertEqual(response.context['kpi']['all_decisions'], 4)
        self.assertEqual(response.context['kpi']['other_decisions'], 2)

    def test_private_requests_and_decisions_are_excluded_from_public_statistics(self):
        user = get_user_model().objects.create_user(username='private-statistics-user')
        private_antrag = Antrag.objects.create(
            titel='Nicht öffentlich',
            beschreibung='Test',
            ersteller=user,
            oeffentlich=False,
            kategorie='mangel',
        )
        Entscheidung.objects.create(
            antrag=private_antrag,
            amtstraeger=user,
            ergebnis='genehmigt',
            begruendung='Testentscheidung',
        )

        response = self.client.get('/portal/statistiken/')

        self.assertEqual(response.context['kpi']['total'], 0)
        self.assertEqual(response.context['kpi']['all_decisions'], 0)
        self.assertEqual(sum(response.context['chart_data']['kategorie_werte']), 0)
