"""Aktionen an einzelnen Anliegen."""

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from portal import abfragen, services
from portal.forms import (
    AntragForm,
    EntscheidungForm,
    KommentarForm,
    VorgangForm,
    WorkflowSchrittForm,
)
from portal.models import Abstimmung, Antrag, WorkflowSchritt
from portal.workflow import SCHRITT_ENTSCHEIDUNG

from .zugriff import fallaktion, konto, nur_verwaltung, sichtbarer_antrag


def detailseite(request: HttpRequest, antrag: Antrag, **formulare: Any) -> HttpResponse:
    """Rendert die Fallakte. Übergebene Formulare zeigen ihre Eingabefehler an."""
    user = request.user
    schritte = list(antrag.workflow_schritte.select_related('bearbeiter'))
    aktiv = WorkflowSchritt.Status.AKTIV
    kommentare = antrag.kommentare.filter(oeffentlich=True).select_related('autor')
    entscheidung = getattr(antrag, 'entscheidung', None)
    kontext: dict[str, Any] = {
        'antrag': antrag,
        'kommentare': Paginator(kommentare, settings.KOMMENTARE_JE_SEITE).get_page(
            request.GET.get('page')
        ),
        'workflow_schritte': schritte,
        'schritt_entscheidung': SCHRITT_ENTSCHEIDUNG,
        'aktiver_schritt': next((s for s in schritte if s.status == aktiv), None),
        'entscheidung': entscheidung,
        'user_stimme': None,
        'in_der_naehe': abfragen.in_der_naehe(antrag),
    }
    if user.is_authenticated:
        kontext['kommentar_form'] = KommentarForm()
        kontext['user_stimme'] = (
            Abstimmung.objects.filter(antrag=antrag, buerger=user)
            .values_list('stimme', flat=True)
            .first()
        )
        if user.kann_verwalten:
            kontext['schritt_form'] = WorkflowSchrittForm()
            kontext['vorgang_form'] = VorgangForm(antrag=antrag)
            if antrag.status in Antrag.OFFEN:
                kontext['entscheidung_form'] = EntscheidungForm()
    kontext |= formulare
    status = 422 if formulare else 200
    return render(request, 'portal/antrag_detail.html', kontext, status=status)


@login_required
@require_http_methods(['GET', 'POST'])
def antrag_erstellen(request: HttpRequest) -> HttpResponse:
    form = AntragForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        antrag = services.reiche_ein(form.save(commit=False), konto(request))
        messages.success(request, f'Antrag {antrag.aktenzeichen} erfolgreich eingereicht.')
        return redirect('portal:antrag_detail', pk=antrag.pk)
    return render(request, 'portal/antrag_formular.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def antrag_bearbeiten(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = get_object_or_404(Antrag, pk=pk, ersteller=konto(request))
    if not antrag.bearbeitbar:
        messages.error(request, services.NICHT_MEHR_AENDERBAR)
        return redirect('portal:antrag_detail', pk=pk)
    form = AntragForm(request.POST or None, request.FILES or None, instance=antrag)
    if form.is_valid():
        try:
            services.aendere_anliegen(form.save(commit=False), list(form.fields))
        except services.VorgangsFehler as fehler:
            messages.error(request, str(fehler))
        else:
            messages.success(request, 'Ihre Änderungen wurden gespeichert.')
        return redirect('portal:antrag_detail', pk=pk)
    return render(request, 'portal/antrag_formular.html', {'form': form, 'antrag': antrag})


@login_required
@fallaktion
def kommentieren(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    form = KommentarForm(request.POST)
    if not form.is_valid():
        return detailseite(request, antrag, kommentar_form=form)
    services.kommentiere(antrag, konto(request), form.cleaned_data['text'])
    messages.success(request, 'Kommentar hinzugefügt.')
    kommentare = antrag.kommentare.filter(oeffentlich=True)
    letzte = Paginator(kommentare, settings.KOMMENTARE_JE_SEITE).num_pages
    ziel = reverse('portal:antrag_detail', args=[pk])
    return redirect(f'{ziel}?page={letzte}#diskussion' if letzte > 1 else ziel)


@login_required
@fallaktion
def abstimmen(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    try:
        services.stimme_ab(antrag, konto(request), request.POST.get('stimme', ''))
    except services.VorgangsFehler as fehler:
        messages.error(request, str(fehler))
    else:
        messages.success(request, 'Ihre Stimme wurde gezählt.')
    return redirect('portal:antrag_detail', pk=pk)


@nur_verwaltung
@fallaktion
def schritt_abschliessen(request: HttpRequest, pk: int, schritt_pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    schritt = get_object_or_404(WorkflowSchritt, pk=schritt_pk, antrag=antrag)
    form = WorkflowSchrittForm(request.POST)
    if not form.is_valid():
        return detailseite(request, antrag, schritt_form=form)
    try:
        services.schliesse_schritt_ab(schritt, konto(request), **form.cleaned_data)
    except services.VorgangsFehler as fehler:
        messages.error(request, str(fehler))
    else:
        messages.success(request, f'Schritt {schritt.schritt_nr} erfolgreich abgeschlossen.')
    return redirect('portal:antrag_detail', pk=pk)


@nur_verwaltung
@fallaktion
def entscheiden(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    form = EntscheidungForm(request.POST)
    if not form.is_valid():
        return detailseite(request, antrag, entscheidung_form=form)
    try:
        services.entscheide(antrag, konto(request), form.save(commit=False))
    except services.VorgangsFehler as fehler:
        messages.error(request, str(fehler))
    else:
        messages.success(request, 'Entscheidung gespeichert.')
    return redirect('portal:antrag_detail', pk=pk)


@nur_verwaltung
@fallaktion
def vorgang_aktualisieren(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    form = VorgangForm(request.POST, antrag=antrag)
    if not form.is_valid():
        return detailseite(request, antrag, vorgang_form=form)
    angaben = services.Vorgangsangaben(**form.cleaned_data)
    try:
        services.aktualisiere_vorgang(antrag, konto(request), angaben)
    except services.VorgangsFehler as fehler:
        messages.error(request, str(fehler))
    else:
        messages.success(request, 'Vorgang aktualisiert.')
    return redirect('portal:antrag_detail', pk=pk)
