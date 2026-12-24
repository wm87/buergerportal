"""Ohne Anmeldung erreichbare Seiten."""

import csv

from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import get_script_prefix
from django.utils import timezone
from django.views.decorators.http import conditional_page, require_safe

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
    bezirk = request.GET.get('bezirk', '')
    antraege = abfragen.filtere(
        Antrag.objects.veroeffentlicht().mit_zaehlern(),
        suche=suche,
        suchfelder=('titel', 'beschreibung', 'standort', 'aktenzeichen', 'stadtbezirk'),
        kategorie=kategorie,
        status=status,
        stadtbezirk=bezirk,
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
            'bezirk': bezirk,
            'kategorie_choices': Antrag.Kategorie.choices,
            'status_choices': [abfragen.ABSTIMMUNG_LAEUFT, *Antrag.Status.choices],
            'bezirk_choices': [*Antrag.Stadtbezirk.choices, abfragen.OHNE_KARTE],
        },
    )


@require_safe
def karte(request: HttpRequest) -> HttpResponse:
    kontext = {
        'kategorien': [(k.value, k.label, Antrag.KATEGORIE_ICONS[k]) for k in Antrag.Kategorie],
        'bezirke': Antrag.Stadtbezirk.choices,
        'ohne_ort': Antrag.objects.veroeffentlicht().nicht_auf_der_karte().count(),
    }
    return render(request, 'portal/karte.html', kontext)


@require_safe
@conditional_page
def kartendaten(_request: HttpRequest) -> HttpResponse:
    """Für alle gleich und bei vielen Anliegen groß, deshalb zwischengespeichert."""
    daten = abfragen.zwischengespeichert(
        f'karte-{get_script_prefix()}',
        lambda: JsonResponse({'anliegen': abfragen.kartendaten()}).content,
        sekunden=60,
    )
    return HttpResponse(daten, content_type='application/json')


@require_safe
@conditional_page
def lichter(_request: HttpRequest) -> HttpResponse:
    daten = abfragen.zwischengespeichert(
        'lichter', lambda: JsonResponse({'lichter': abfragen.lichter()}).content, sekunden=60
    )
    return HttpResponse(daten, content_type='application/json')


@require_safe
@conditional_page
def suchverzeichnis(_request: HttpRequest) -> HttpResponse:
    daten = abfragen.zwischengespeichert(
        'suche', lambda: JsonResponse({'anliegen': abfragen.suchverzeichnis()}).content, sekunden=60
    )
    return HttpResponse(daten, content_type='application/json')


@require_safe
@conditional_page
def kartentexte(_request: HttpRequest) -> HttpResponse:
    daten = abfragen.zwischengespeichert(
        'kartentexte', lambda: JsonResponse({'texte': abfragen.kartentexte()}).content, sekunden=60
    )
    return HttpResponse(daten, content_type='application/json')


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
