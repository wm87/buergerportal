"""Überall verfügbare Tags, siehe ``builtins`` in den Einstellungen."""

from django import template
from django.conf import settings
from django.utils.formats import number_format

register = template.Library()


@register.filter
def kilometer(meter: int) -> str:
    """Entfernung in Kilometern mit einer Nachkommastelle, zum Beispiel „1,4“."""
    # number_format schneidet ab, deshalb vorher runden.
    return number_format(round(meter / 1000, 1), 1)


@register.simple_tag
def portal_name() -> str:
    """Name des Portals. Als Tag funktioniert er auch auf Fehlerseiten ohne Kontext."""
    return str(settings.PORTAL_NAME)
