"""Projektweite Middleware für Betrieb und Sicherheit."""

import logging
import re
import uuid
from collections.abc import Callable

from django.core.exceptions import BadRequest
from django.db import DatabaseError, connection
from django.http import HttpRequest, HttpResponse, JsonResponse

from .protokoll import request_id_var

logger = logging.getLogger(__name__)

type GetResponse = Callable[[HttpRequest], HttpResponse]

_REQUEST_ID = re.compile(r'[A-Za-z0-9._-]{8,64}')


class HealthCheckMiddleware:
    """Beantwortet ``/health/live`` und ``/health/ready``.

    ``live`` meldet nur, dass der Prozess antwortet. ``ready`` prüft zusätzlich
    die Datenbank, damit ein Load Balancer die Instanz bei Störungen herausnimmt.
    """

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path == '/health/live':
            return JsonResponse({'status': 'ok'})
        if request.path == '/health/ready':
            return self._ready()
        return self.get_response(request)

    @staticmethod
    def _ready() -> HttpResponse:
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
        except DatabaseError:
            logger.exception('Bereitschaftsprüfung: Datenbank nicht erreichbar')
            return JsonResponse({'status': 'fehler', 'datenbank': False}, status=503)
        finally:
            # Diese Middleware liegt außerhalb des normalen Anfragezyklus.
            if not connection.in_atomic_block:
                connection.close()
        return JsonResponse({'status': 'ok', 'datenbank': True})


class RequestIdMiddleware:
    """Übernimmt oder erzeugt ``X-Request-ID`` und gibt sie in der Antwort zurück."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        eingehend = request.headers.get('X-Request-ID', '')
        # Nur unverdächtige Werte übernehmen, sonst ließen sich Logzeilen fälschen.
        request_id = eingehend if _REQUEST_ID.fullmatch(eingehend) else uuid.uuid4().hex
        request.request_id = request_id  # type: ignore[attr-defined]
        token = request_id_var.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            request_id_var.reset(token)
        response.headers['X-Request-ID'] = request_id
        return response


class NullzeichenMiddleware:
    """Weist Adressen mit Nullzeichen ab.

    PostgreSQL kann sie nicht speichern oder vergleichen. Ohne diese Prüfung endete jede
    Suche danach als Serverfehler.
    """

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if '\0' in request.path or '%00' in request.META.get('QUERY_STRING', ''):
            raise BadRequest('Die Adresse enthält ein Nullzeichen.')
        return self.get_response(request)


class PermissionsPolicyMiddleware:
    """Schaltet Browserfunktionen ab, die das Portal nicht benötigt.

    Den Standort fragt nur die Karte ab, und erst nach einem Klick.
    """

    WERT = 'camera=(), geolocation=(self), microphone=(), payment=(), usb=()'

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response.headers.setdefault('Permissions-Policy', self.WERT)
        return response
