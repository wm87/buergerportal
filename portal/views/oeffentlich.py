"""Ohne Anmeldung erreichbare Seiten."""

import csv

from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from portal import abfragen, statistik
from portal.models import Antrag

from .vorgang import detailseite
from .zugriff import sichtbarer_antrag


@require_safe
def home(request: HttpRequest) -> HttpResponse:
    daten = abfragen.startseite(angemeldet=request.user.is_authenticated)
    return render(request, 'home.html', {'homepage_data': daten})


@require_safe
def antraege_liste(request: HttpRequest) -> HttpResponse:
    suche = request.GET.get('q', '').strip()
    kategorie = request.GET.get('kat', '')
    status = request.GET.get('status', '')
    antraege = abfragen.filtere(
        Antrag.objects.veroeffentlicht().mit_zaehlern(),
        suche=suche,
        suchfelder=('titel', 'beschreibung', 'standort', 'aktenzeichen'),
        kategorie=kategorie,
        status=status,
    ).order_by('-erstellt_am')
    return render(
        request,
        'portal/antraege_liste.html',
        {
            'antraege': Paginator(antraege, settings.ANLIEGEN_JE_SEITE).get_page(
                request.GET.get('page')
            ),
            'suche': suche,
            'kategorie': kategorie,
            'status_filter': status,
            'kategorie_choices': Antrag.Kategorie.choices,
            'status_choices': Antrag.Status.choices,
        },
    )


@require_safe
def antrag_detail(request: HttpRequest, pk: int) -> HttpResponse:
    return detailseite(request, sichtbarer_antrag(request, pk))


@require_safe
def statistiken(request: HttpRequest) -> HttpResponse:
    return render(request, 'portal/statistiken.html', statistik.bericht(timezone.localdate()))


@require_safe
def statistik_csv(_request: HttpRequest) -> HttpResponse:
    """Alle öffentlichen Anliegen als Tabelle, lesbar für Excel (Strichpunkt, BOM)."""
    name = f'buergerportal-anliegen-{timezone.localdate():%Y-%m-%d}.csv'
    antwort = HttpResponse(
        '\ufeff',
        content_type='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{name}"'},
    )
    csv.writer(antwort, delimiter=';').writerows(statistik.rohdaten())
    return antwort
