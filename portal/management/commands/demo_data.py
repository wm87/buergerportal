from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from accounts.models import CustomUser
from portal.demo.generator import PASSWORT_ADMIN, PASSWORT_DEMO, DemoGenerator
from portal.models import Antrag


class Command(BaseCommand):
    help = 'Erstellt Demo-Konten und rund 130 Anliegen aus zehn Jahren (nur lokal).'

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Löscht zuvor ALLE Anliegen und alle Konten ohne Superuser-Rechte',
        )
        parser.add_argument('--startwert', type=int, default=2026, help='Startwert des Zufalls')

    @transaction.atomic
    def handle(self, *_args: Any, **options: Any) -> None:
        if not settings.DEMO_DATEN_ERLAUBT:
            raise CommandError(
                'Demo-Konten haben öffentlich bekannte Passwörter und sind '
                'in dieser Umgebung gesperrt.'
            )
        if options['clear']:
            Antrag.objects.all().delete()
            CustomUser.objects.filter(is_superuser=False).delete()
        elif Antrag.objects.exists():
            self.stdout.write('Es sind bereits Anliegen vorhanden, es wurde nichts geändert.')
            return

        DemoGenerator(startwert=options['startwert']).erzeuge()
        self.stdout.write(
            self.style.SUCCESS(
                f'{Antrag.objects.count()} Anliegen und {CustomUser.objects.count()} Konten.\n'
                f'  Bürger:     max.mueller / {PASSWORT_DEMO}\n'
                f'  Amtsträger: dr.fischer  / {PASSWORT_DEMO}\n'
                f'  Admin:      admin       / {PASSWORT_ADMIN}'
            )
        )
