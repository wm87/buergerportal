"""Aktionen an einzelnen Anliegen."""

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from portal import abfragen, services
from portal.forms import (
    AntragForm,
    AntragStatusForm,
    EntscheidungForm,
    KommentarForm,
    WorkflowSchrittForm,
)
from portal.models import Abstimmung, Antrag, WorkflowSchritt

from .zugriff import konto, nur_verwaltung, sichtbarer_antrag


def detailseite(request: HttpRequest, antrag: Antrag, **formulare: Any) -> HttpResponse:
    """Rendert die Fallakte. Übergebene Formulare zeigen ihre Eingabefehler an."""
    user = request.user
    schritte = list(antrag.workflow_schritte.select_related('bearbeiter'))
    aktiv = WorkflowSchritt.Status.AKTIV
    kontext: dict[str, Any] = {
        'antrag': antrag,
        'kommentare': antrag.kommentare.filter(oeffentlich=True).select_related('autor'),
        'workflow_schritte': schritte,
        'aktiver_schritt': next((s for s in schritte if s.status == aktiv), None),
        'entscheidung': getattr(antrag, 'entscheidung', None),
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
            kontext['status_form'] = AntragStatusForm(instance=antrag)
            if kontext['entscheidung'] is None:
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
        messages.error(
            request, 'Die Prüfung hat bereits begonnen. Das Anliegen ist nicht mehr änderbar.'
        )
        return redirect('portal:antrag_detail', pk=pk)
    form = AntragForm(request.POST or None, request.FILES or None, instance=antrag)
    if form.is_valid():
        form.save()
        messages.success(request, 'Ihre Änderungen wurden gespeichert.')
        return redirect('portal:antrag_detail', pk=pk)
    return render(request, 'portal/antrag_formular.html', {'form': form, 'antrag': antrag})


@login_required
@require_POST
def kommentieren(request: HttpRequest, pk: int) -> HttpResponse:
    antrag = sichtbarer_antrag(request, pk)
    form = KommentarForm(request.POST)
    if not form.is_valid():
        return detailseite(request, antrag, kommentar_form=form)
    services.kommentiere(antrag, konto(request), form.cleaned_data['text'])
    messages.success(request, 'Kommentar hinzugefügt.')
    return redirect('portal:antrag_detail', pk=pk)


@login_required
@require_POST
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
@require_POST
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
@require_POST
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
@require_POST
def vorgang_aktualisieren(request: HttpRequest, pk: int) -> HttpResponse:
    form = AntragStatusForm(request.POST, instance=sichtbarer_antrag(request, pk))
    if not form.is_valid():
        # Frisch laden, damit ungültige Eingaben nicht als aktueller Stand erscheinen.
        return detailseite(request, sichtbarer_antrag(request, pk), status_form=form)
    services.aktualisiere_vorgang(form.save(commit=False), konto(request))
    messages.success(request, 'Vorgang aktualisiert.')
    return redirect('portal:antrag_detail', pk=pk)
