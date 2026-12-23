"""Kontextprozessoren."""

from typing import Any

from django.conf import settings
from django.http import HttpRequest


def demo(request: HttpRequest) -> dict[str, Any]:
    """Angaben für die Hinweisleiste der statischen Demo."""
    basis = settings.DEMO_PFAD
    aktuell = f'{request.META.get("SCRIPT_NAME", "")}/'
    ansichten = (
        ('Gast', basis, basis),
        ('Bürger', f'{basis}buerger/', f'{basis}buerger/portal/'),
        ('Verwaltung', f'{basis}verwaltung/', f'{basis}verwaltung/portal/behoerden/'),
    )
    return {
        'demo': {
            'url': settings.DEMO_URL,
            'start': basis,
            'quelle': settings.DEMO_QUELLE,
            'ansichten': [
                {'name': name, 'url': start, 'aktiv': wurzel == aktuell}
                for name, wurzel, start in ansichten
            ],
        }
    }
