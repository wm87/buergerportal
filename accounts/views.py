from typing import Any

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .forms import (
    AmtstraegerRegistrierungForm,
    BuergerRegistrierungForm,
    ProfilForm,
    UnifiedLoginForm,
)
from .models import CustomUser

_MODEL_BACKEND = 'django.contrib.auth.backends.ModelBackend'


def _registriere(form: Any) -> CustomUser | None:
    """Legt das Konto eines geprüften Formulars an.

    Belegt eine gleichzeitige Anfrage den Benutzernamen zuerst, ist das Ergebnis leer und
    das Formular trägt den passenden Eingabefehler.
    """
    try:
        with transaction.atomic():
            konto: CustomUser = form.save()
    except IntegrityError:
        form.full_clean()
        return None
    return konto


class AnmeldenView(LoginView):
    form_class = UnifiedLoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


class AbmeldenView(LogoutView):
    """Nur per POST erreichbar, damit fremde Seiten niemanden abmelden können."""

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().post(request, *args, **kwargs)
        messages.success(request, 'Sie wurden erfolgreich abgemeldet.')
        return response


class PasswortAendernView(PasswordChangeView):
    template_name = 'accounts/passwort.html'
    success_url = reverse_lazy('profil')

    def get_form(self, form_class: Any = None) -> Any:
        form = super().get_form(form_class)
        for feld in form.fields.values():
            feld.widget.attrs['class'] = 'input'
        return form

    def form_valid(self, form: Any) -> HttpResponse:
        messages.success(self.request, 'Ihr Passwort wurde geändert.')
        return super().form_valid(form)


def anmeldung_gesperrt(request: HttpRequest, *_args: Any) -> HttpResponse:
    """Antwort von django-axes nach zu vielen Fehlversuchen."""
    return render(request, 'accounts/gesperrt.html', status=429)


@sensitive_post_parameters('password1', 'password2')
@require_http_methods(['GET', 'POST'])
def buerger_registrieren(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('portal:dashboard')
    form = BuergerRegistrierungForm(request.POST or None)
    if form.is_valid() and (user := _registriere(form)):
        login(request, user, backend=_MODEL_BACKEND)
        messages.success(request, f'Willkommen, {user.vorname}! Ihr Konto wurde erstellt.')
        return redirect('portal:dashboard')
    return render(request, 'accounts/register_buerger.html', {'form': form})


@sensitive_post_parameters('password1', 'password2')
@require_http_methods(['GET', 'POST'])
def amtstraeger_registrieren(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('portal:dashboard')
    form = AmtstraegerRegistrierungForm(request.POST or None)
    if form.is_valid() and _registriere(form):
        messages.success(
            request, 'Registrierung erfolgreich. Ihr Konto wird nach Prüfung freigeschaltet.'
        )
        return redirect('login')
    return render(request, 'accounts/register_amtstraeger.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def profil(request: HttpRequest) -> HttpResponse:
    # Eigene Instanz: Ungültige Eingaben dürfen request.user und damit die Navigation nicht ändern.
    konto = get_object_or_404(CustomUser, username=request.user.get_username())
    form = ProfilForm(request.POST or None, request.FILES or None, instance=konto)
    if form.is_valid():
        form.save()
        messages.success(request, 'Profil gespeichert.')
        return redirect(reverse('profil'))
    return render(request, 'accounts/profil.html', {'form': form})
