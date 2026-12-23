"""Zugriffsregeln der Views."""

from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Concatenate, cast

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404

from portal.models import Antrag

if TYPE_CHECKING:
    from accounts.models import CustomUser


def konto(request: HttpRequest) -> CustomUser:
    """Angemeldetes Konto; nur hinter ``login_required`` verwenden."""
    return cast('CustomUser', request.user)


def sichtbarer_antrag(request: HttpRequest, pk: int) -> Antrag:
    """Lädt ein Anliegen oder antwortet mit 404.

    Interne Vorgänge sind von nicht vorhandenen bewusst nicht zu unterscheiden.
    """
    antraege = Antrag.objects.sichtbar_fuer(request.user).select_related(
        'ersteller', 'zugewiesen_an', 'entscheidung__amtstraeger'
    )
    return get_object_or_404(antraege, pk=pk)


def nur_verwaltung[**P](
    view: Callable[Concatenate[HttpRequest, P], HttpResponse],
) -> Callable[Concatenate[HttpRequest, P], HttpResponse]:
    """Lässt nur freigeschaltete Verwaltungskonten zu."""

    @wraps(view)
    def geprueft(request: HttpRequest, *args: P.args, **kwargs: P.kwargs) -> HttpResponse:
        if not konto(request).kann_verwalten:
            raise PermissionDenied('Dieser Bereich ist der Verwaltung vorbehalten.')
        return view(request, *args, **kwargs)

    return cast('Callable[Concatenate[HttpRequest, P], HttpResponse]', login_required(geprueft))
