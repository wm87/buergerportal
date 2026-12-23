"""Angaben zur Verbindung."""

from ipaddress import ip_address

from django.conf import settings
from django.http import HttpRequest


def besucheradresse(request: HttpRequest) -> str:
    """IP-Adresse der anfragenden Person, auch hinter Reverse Proxys.

    Jeder Proxy hängt an ``X-Forwarded-For`` die Adresse an, von der er die Anfrage bekam.
    Verlässlich ist deshalb nur der Eintrag, den der äußerste eigene Proxy geschrieben hat;
    alles links davon kann erfunden sein.
    """
    direkt = str(request.META.get('REMOTE_ADDR', ''))
    if not settings.PROXY_ANZAHL:
        return direkt
    kette = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')
    try:
        return str(ip_address(kette[-settings.PROXY_ANZAHL].strip()))
    except IndexError, ValueError:
        return direkt
