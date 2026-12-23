import shutil
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser

from portal.demo.export import StatischerExport


class Command(BaseCommand):
    help = 'Exportiert die Demo als statische Seiten. Benötigt config.settings.demo.'

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument('ziel', type=Path, help='Zielordner; darf noch nicht existieren')

    def handle(self, *_args: Any, **options: Any) -> None:
        if not settings.DEMO_PFAD:
            raise CommandError('Bitte mit --settings=config.settings.demo aufrufen.')
        ziel: Path = options['ziel']
        if ziel.exists():
            raise CommandError(f'{ziel} existiert bereits.')

        call_command('migrate', verbosity=0)
        call_command('demo_data', verbosity=0, stdout=self.stderr)
        shutil.copytree(settings.BASE_DIR / 'static', ziel / 'static')
        seiten = StatischerExport(ziel, settings.DEMO_PFAD).exportiere()
        self.stdout.write(self.style.SUCCESS(f'{seiten} Seiten nach {ziel} exportiert.'))
