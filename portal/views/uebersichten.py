"""Persönlicher Bereich und Arbeitsplatz der Verwaltung."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from portal import abfragen
from portal.models import Antrag, Benachrichtigung

from .zugriff import konto, nur_verwaltung


@login_required
@require_safe
def dashboard(request: HttpRequest) -> HttpResponse:
    user = konto(request)
    if user.kann_verwalten:
        return redirect('portal:behoerden_dashboard')
    eigene = Antrag.objects.filter(ersteller=user).mit_fortschritt().order_by('-erstellt_am')
    abstimmungen = abfragen.laufende_abstimmungen()
    stats = abfragen.kennzahlen_buerger(user)
    seiten = Paginator(eigene, settings.EIGENE_JE_SEITE)
    # Die Gesamtzahl ist schon bekannt und muss nicht noch einmal gezählt werden.
    seiten.count = stats['total']
    return render(
        request,
        'portal/dashboard.html',
        {
            'meine_antraege': seiten.get_page(request.GET.get('page')),
            'abstimmungen': abstimmungen[:5],
            'abstimmungen_gesamt': abstimmungen.count(),
            'notifs': abfragen.ungelesene(user).select_related('antrag')[:8],
            'stats': stats,
        },
    )


@nur_verwaltung
@require_safe
def behoerden_dashboard(request: HttpRequest) -> HttpResponse:
    user = konto(request)
    filter_werte = {
        'status_f': request.GET.get('status', ''),
        'kat_f': request.GET.get('kat', ''),
        'prio_f': request.GET.get('prio', ''),
        'assigned_f': request.GET.get('assigned', ''),
        'frist_f': request.GET.get('frist', ''),
        'q': request.GET.get('q', '').strip(),
    }
    antraege = abfragen.filtere(
        Antrag.objects.select_related('zugewiesen_an').mit_fortschritt(),
        suche=filter_werte['q'],
        status=filter_werte['status_f'],
        kategorie=filter_werte['kat_f'],
        prioritaet=filter_werte['prio_f'],
    ).order_by('-erstellt_am')
    if filter_werte['assigned_f'] == 'me':
        antraege = antraege.filter(zugewiesen_an=user)
    if filter_werte['frist_f'] == 'ueberschritten':
        antraege = antraege.filter(abfragen.frist_ueberschritten())
    return render(
        request,
        'portal/behoerden_dashboard.html',
        {
            **filter_werte,
            'antraege': Paginator(
                antraege.annotate(ueberfaellig=abfragen.frist_ueberschritten()),
                settings.VORGAENGE_JE_SEITE,
            ).get_page(request.GET.get('page')),
            'stats': abfragen.kennzahlen_verwaltung(user),
            'overdue': abfragen.ueberfaellige_schritte()[:10],
            'notifs': abfragen.ungelesene(user).select_related('antrag')[:5],
            'status_choices': Antrag.Status.choices,
            'kategorie_choices': Antrag.Kategorie.choices,
            'prioritaet_choices': Antrag.Prioritaet.choices,
        },
    )


@login_required
@require_safe
def benachrichtigungen(request: HttpRequest) -> HttpResponse:
    """Alle Nachrichten, auch die gelesenen."""
    user = konto(request)
    alle = Benachrichtigung.objects.filter(empfaenger=user).select_related('antrag')
    seite = Paginator(alle, settings.NACHRICHTEN_JE_SEITE).get_page(request.GET.get('page'))
    kontext = {'nachrichten': seite, 'ungelesen': abfragen.ungelesene(user).count()}
    return render(request, 'portal/benachrichtigungen.html', kontext)


@login_required
@require_http_methods(['GET', 'POST'])
def notifs_gelesen(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        abfragen.ungelesene(konto(request)).update(gelesen=True)
    ziel = 'benachrichtigungen' if request.POST.get('von') == 'liste' else 'dashboard'
    return redirect(f'portal:{ziel}')


@login_required
@require_safe
def notifs_count(request: HttpRequest) -> JsonResponse:
    return JsonResponse({'count': abfragen.ungelesene(konto(request)).count()})
