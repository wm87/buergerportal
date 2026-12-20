import json
import re

from django.test import TestCase


class HomePageTests(TestCase):
    def test_homepage_renders_react_mount_and_serializable_page_data(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="home-root"')
        serialized_data = re.search(
            r'<script id="homepage-data" type="application/json">(.*?)</script>',
            response.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(serialized_data)

        homepage_data = json.loads(serialized_data.group(1))
        self.assertEqual(
            homepage_data['stats'],
            {
                'gesamt': 0,
                'in_bearbeitung': 0,
                'abgeschlossen': 0,
                'abstimmung': 0,
            },
        )
        self.assertEqual(homepage_data['requests'], [])
        self.assertFalse(homepage_data['authenticated'])
