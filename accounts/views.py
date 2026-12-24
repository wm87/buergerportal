from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
)
from django.core.exceptions import NON_FIELD_ERRORS
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_safe

from . import bestaetigung, passwort
from .forms import (
    PASSWORT_REGELN,
    UNBESTAETIGT,
    AdresseForm,
    AmtstraegerRegistrierungForm,
    BuergerRegistrierungForm,
    EmailAendernForm,
    ProfilForm,
    UnifiedLoginForm,
)
from .models import CustomUser

VERSAND_GESTOERT = (
    'Die E-Mail ließ sich gerade nicht verschicken. Bitte versuchen Sie es in einigen Minuten '
    'noch einmal.'
)
# Schlüssel in der Sitzung: das gerade registrierte Konto, dessen Adresse noch unbestätigt ist
_OFFENES_KONTO = 'offenes_konto'


def _lege_an(form: Any) -> CustomUser | None:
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


def _verschicke_link(request: HttpRequest, konto: CustomUser) -> bool:
    verschickt = bestaetigung.verschicke_link(request, konto)
    if not verschickt:
        messages.error(request, VERSAND_GESTOERT)
    return verschickt


class AnmeldenView(LoginView):
    form_class = UnifiedLoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        bestaetigung.raeume_auf()
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form: Any) -> HttpResponse:
        if form.has_error(NON_FIELD_ERRORS, UNBESTAETIGT):
            # Das Passwort stimmt, es fehlt nur die Bestätigung.
            self.request.session[_OFFENES_KONTO] = form.get_user().pk
            return redirect('bestaetigung')
        return super().form_invalid(form)


class AbmeldenView(LogoutView):
    """Nur per POST erreichbar, damit fremde Seiten niemanden abmelden können."""

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().post(request, *args, **kwargs)
        messages.success(request, 'Sie wurden erfolgreich abgemeldet.')
        return response


class _PasswortFelder:
    """Gestaltung der Passwortformulare aus Django."""

    def get_form(self, form_class: Any = None) -> Any:
        form = super().get_form(form_class)  # type: ignore[misc]
        for feld in form.fields.values():
            feld.widget.attrs['class'] = 'input'
        form.fields['new_password1'].help_text = PASSWORT_REGELN
        form.fields['new_password2'].help_text = ''
        return form


class PasswortAendernView(_PasswortFelder, PasswordChangeView):
    template_name = 'accounts/passwort.html'
    success_url = reverse_lazy('profil')

    def form_valid(self, form: Any) -> HttpResponse:
        antwort = super().form_valid(form)
        passwort.nach_aenderung(self.request, form.user)
        messages.success(self.request, 'Ihr Passwort wurde geändert.')
        return antwort


@require_http_methods(['GET', 'POST'])
def passwort_vergessen(request: HttpRequest) -> HttpResponse:
    start = {'email': request.user.email} if request.user.is_authenticated else {}
    form = AdresseForm(request.POST or None, initial=start)
    if form.is_valid():
        if passwort.verschicke_link(request, form.cleaned_data['email']):
            return redirect('passwort_verschickt')
        messages.error(request, VERSAND_GESTOERT)
    return render(request, 'accounts/passwort_vergessen.html', {'form': form})


@require_safe
def passwort_verschickt(request: HttpRequest) -> HttpResponse:
    return render(request, 'accounts/passwort_verschickt.html')


class PasswortNeuView(_PasswortFelder, PasswordResetConfirmView):
    """Ziel des Links. Django merkt sich den Schlüssel in der Sitzung und kürzt die Adresse."""

    template_name = 'accounts/passwort_neu.html'
    token_generator = passwort.links
    success_url = reverse_lazy('login')

    def render_to_response(self, context: dict[str, Any], **kwargs: Any) -> HttpResponse:
        if not context['validlink']:
            vorlage = 'accounts/link_ungueltig.html'
            return render(self.request, vorlage, {'art': 'passwort'}, status=410)
        return super().render_to_response(context | {'konto': self.user}, **kwargs)

    def form_valid(self, form: Any) -> HttpResponse:
        antwort = super().form_valid(form)
        passwort.nach_aenderung(self.request, form.user)
        messages.success(
            self.request, 'Ihr neues Passwort ist gespeichert. Sie können sich jetzt anmelden.'
        )
        return antwort


def anmeldung_gesperrt(request: HttpRequest, *_args: Any) -> HttpResponse:
    """Antwort von django-axes nach zu vielen Fehlversuchen."""
    return render(request, 'accounts/gesperrt.html', status=429)


def _registrieren(request: HttpRequest, formular: type[Any], vorlage: str) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('portal:dashboard')
    if request.method == 'POST':
        bestaetigung.raeume_auf()
    form = formular(request.POST or None)
    if form.is_valid() and (konto := _lege_an(form)):
        _verschicke_link(request, konto)
        request.session[_OFFENES_KONTO] = konto.pk
        return redirect('bestaetigung')
    return render(request, vorlage, {'form': form})


@sensitive_post_parameters('password1', 'password2')
@require_http_methods(['GET', 'POST'])
def buerger_registrieren(request: HttpRequest) -> HttpResponse:
    return _registrieren(request, BuergerRegistrierungForm, 'accounts/register_buerger.html')


@sensitive_post_parameters('password1', 'password2')
@require_http_methods(['GET', 'POST'])
def amtstraeger_registrieren(request: HttpRequest) -> HttpResponse:
    return _registrieren(
        request, AmtstraegerRegistrierungForm, 'accounts/register_amtstraeger.html'
    )


def _unbestaetigtes_konto(request: HttpRequest) -> CustomUser | None:
    """Das eigene Konto, sofern dessen neue Adresse noch auf die Bestätigung wartet."""
    if request.user.is_authenticated:
        return CustomUser.objects.filter(pk=request.user.pk).exclude(neue_email='').first()
    pk = request.session.get(_OFFENES_KONTO)
    konto = CustomUser.objects.filter(pk=pk).first() if pk else None
    return konto if konto and konto.wartet_auf_bestaetigung else None


@require_http_methods(['GET', 'POST'])
def bestaetigung_anfordern(request: HttpRequest) -> HttpResponse:
    """Hinweis auf die verschickte E-Mail; hier lässt sie sich erneut anfordern.

    Nach der Registrierung kann man dabei die Adresse berichtigen. Wer angemeldet ist, ändert
    sie nur mit Passwort, siehe ``email_aendern``.
    """
    konto = _unbestaetigtes_konto(request)
    if konto is None:
        return redirect('profil' if request.user.is_authenticated else 'login')
    if 'abbrechen' in request.POST and request.user.is_authenticated:
        bestaetigung.beantrage(konto, konto.email)
        messages.success(request, 'Ihre bisherige E-Mail-Adresse bleibt.')
        return redirect('profil')
    form = AdresseForm(request.POST or None, initial={'email': konto.neue_email})
    form.fields['email'].disabled = request.user.is_authenticated
    if form.is_valid():
        bestaetigung.beantrage(konto, form.cleaned_data['email'])
        if _verschicke_link(request, konto):
            messages.success(request, 'Die E-Mail ist unterwegs.')
        return redirect('bestaetigung')
    return render(request, 'accounts/bestaetigung.html', {'form': form, 'konto': konto})


@never_cache
@require_http_methods(['GET', 'POST'])
def bestaetigen(request: HttpRequest, pk: int, token: str) -> HttpResponse:
    """Ziel des Links. Erst der Knopf bestätigt, denn Virenscanner rufen Links vorab auf."""
    konto = CustomUser.objects.filter(pk=pk).exclude(neue_email='').first()
    if konto is None or not bestaetigung.links.check_token(konto, token):
        return render(request, 'accounts/link_ungueltig.html', status=410)
    if request.method == 'GET':
        return render(request, 'accounts/bestaetigen.html', {'konto': konto})
    if not bestaetigung.bestaetige(request, konto):
        return render(request, 'accounts/link_ungueltig.html', {'vergeben': True}, status=409)
    if konto.ist_amtstraeger and not konto.verifiziert:
        text = 'Danke, Ihre E-Mail-Adresse ist bestätigt. Die Administration prüft jetzt Ihr Konto.'
    elif request.user.is_authenticated:
        text = 'Ihre neue E-Mail-Adresse ist bestätigt.'
    else:
        text = 'Danke, Ihre E-Mail-Adresse ist bestätigt. Sie können sich jetzt anmelden.'
    messages.success(request, text)
    return redirect('profil' if request.user.is_authenticated else 'login')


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


@login_required
@require_http_methods(['GET', 'POST'])
def email_aendern(request: HttpRequest) -> HttpResponse:
    konto = get_object_or_404(CustomUser, pk=request.user.pk)
    form = EmailAendernForm(request.POST or None, konto=konto)
    if form.is_valid():
        bestaetigung.beantrage(konto, form.cleaned_data['email'])
        if not konto.neue_email:
            messages.info(request, 'Das ist bereits Ihre E-Mail-Adresse.')
            return redirect('profil')
        _verschicke_link(request, konto)
        return redirect('bestaetigung')
    return render(request, 'accounts/email.html', {'form': form, 'konto': konto})
