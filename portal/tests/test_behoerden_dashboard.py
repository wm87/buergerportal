import re
from html import unescape
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from portal.models import Antrag, WorkflowSchritt


class BehoerdenDashboardTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.amtstraeger = user_model.objects.create_user(
            username='dashboard-official',
            rolle='amtstraeger',
            verifiziert=True,
        )
        self.buerger = user_model.objects.create_user(username='dashboard-citizen')
        self.client.force_login(self.amtstraeger)

    def test_filters_are_retained_and_pagination_preserves_them(self):
        for index in range(21):
            Antrag.objects.create(
                titel=f'Vorgang {index}',
                beschreibung='Test',
                ersteller=self.buerger,
                zugewiesen_an=self.amtstraeger,
                aktenzeichen=f'BP-TEST-{index:05}',
                kategorie='mangel',
                status='in_bearbeitung',
                prioritaet='hoch',
            )

        response = self.client.get(reverse('portal:behoerden_dashboard'), {
            'status': 'in_bearbeitung',
            'kat': 'mangel',
            'prio': 'hoch',
            'assigned': 'me',
            'q': 'Vorgang',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['antraege'].paginator.count, 21)
        self.assertEqual(response.context['assigned_f'], 'me')
        pagination_link = re.search(
            r'href="([^"]*page=2[^"]*)"',
            response.content.decode(),
        )
        self.assertIsNotNone(pagination_link)
        self.assertEqual(
            unescape(pagination_link.group(1)),
            '?page=2&status=in_bearbeitung&kat=mangel&prio=hoch&assigned=me&q=Vorgang',
        )
        self.assertContains(
            response,
            '<option value="in_bearbeitung" selected>In Bearbeitung</option>',
            html=True,
        )
        self.assertContains(
            response,
            '<option value="mangel" selected>Mangel / Infrastruktur</option>',
            html=True,
        )
        self.assertContains(
            response,
            '<option value="hoch" selected>Hoch</option>',
            html=True,
        )
        self.assertContains(
            response,
            '<option value="me" selected>Mir zugewiesen</option>',
            html=True,
        )

    def test_overdue_deadline_is_shown_as_date(self):
        antrag = Antrag.objects.create(
            titel='Überfälliger Vorgang',
            beschreibung='Test',
            ersteller=self.buerger,
        )
        deadline = timezone.localdate() - timedelta(days=5)
        WorkflowSchritt.objects.create(
            antrag=antrag,
            schritt_nr=2,
            bezeichnung='Fachliche Prüfung',
            beschreibung='Prüfung',
            rolle_label='Sachbearbeiter',
            status='aktiv',
            deadline=deadline,
        )

        response = self.client.get(reverse('portal:behoerden_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Frist ' + deadline.strftime('%d.%m.%Y'))
        self.assertContains(response, 'Überfällig')
        self.assertNotContains(response, '+0 Minuten')
