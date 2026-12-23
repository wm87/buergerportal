"""Auslieferung hochgeladener Dateien mit Rechteprüfung."""

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404, HttpRequest
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe

from portal.models import Antrag


def _darf_lesen(request: HttpRequest, pfad: str) -> bool:
    user = request.user
    if pfad.startswith('antraege/'):
        return Antrag.objects.sichtbar_fuer(user).filter(bild=pfad).exists()
    if pfad.startswith('profilbilder/') and user.is_authenticated:
        profile = get_user_model().objects.filter(profilbild=pfad)
        return (profile if user.kann_verwalten else profile.filter(pk=user.pk)).exists()
    return False


@require_safe
@cache_control(private=True, max_age=3600)
def medien(request: HttpRequest, pfad: str) -> FileResponse:
    """Liefert nur Dateien aus, die zu einem für die Person sichtbaren Datensatz gehören."""
    if not _darf_lesen(request, pfad) or not default_storage.exists(pfad):
        raise Http404
    antwort = FileResponse(default_storage.open(pfad))
    # Selbst eine als Bild getarnte HTML-Datei könnte so nichts ausführen.
    antwort.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"
    return antwort
