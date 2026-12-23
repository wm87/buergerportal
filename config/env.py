"""Typisierter Zugriff auf Umgebungsvariablen.

Fehlende oder ungültige Werte brechen den Start sofort ab, statt später an
unerwarteter Stelle aufzufallen.
"""

import os

from django.core.exceptions import ImproperlyConfigured

_WAHR = frozenset({'1', 'true', 'yes', 'on', 'ja'})
_FALSCH = frozenset({'0', 'false', 'no', 'off', 'nein', ''})


def text(name: str, default: str | None = None) -> str:
    wert = os.environ.get(name, default)
    if wert is None:
        raise ImproperlyConfigured(f'Umgebungsvariable {name} ist nicht gesetzt.')
    return wert


def flag(name: str, *, default: bool) -> bool:
    roh = os.environ.get(name)
    if roh is None:
        return default
    wert = roh.strip().lower()
    if wert in _WAHR:
        return True
    if wert in _FALSCH:
        return False
    raise ImproperlyConfigured(f'{name} muss ein Wahrheitswert sein, nicht {roh!r}.')


def ganzzahl(name: str, default: int) -> int:
    # Leer gilt als nicht gesetzt; so reicht Docker Compose fehlende Werte durch.
    roh = os.environ.get(name) or str(default)
    try:
        return int(roh)
    except ValueError as exc:
        raise ImproperlyConfigured(f'{name} muss eine ganze Zahl sein, nicht {roh!r}.') from exc


def liste(name: str, default: str = '') -> list[str]:
    return [teil.strip() for teil in os.environ.get(name, default).split(',') if teil.strip()]
