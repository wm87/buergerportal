from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect

from .forms import UnifiedLoginForm, BuergerRegistrierungForm, AmtstraegerRegistrierungForm, ProfilForm


class AnmeldenView(LoginView):
    form_class = UnifiedLoginForm
    template_name = 'accounts/login.html'

    def form_valid(self, form):
        user = form.get_user()
        if user.ist_amtstraeger and not user.verifiziert:
            messages.error(self.request,
                           'Ihr Amtsträger-Konto wurde noch nicht freigeschalten. '
                           'Bitte warten Sie auf die Bestätigung durch den Administrator.')
            return redirect('login')
        return super().form_valid(form)

    def get_success_url(self):
        user = self.request.user
        if user.ist_amtstraeger:
            return '/portal/behoerden/'
        return '/portal/'


def abmelden(request):
    logout(request)
    messages.success(request, 'Sie wurden erfolgreich abgemeldet.')
    return redirect('home')


def buerger_registrieren(request):
    if request.user.is_authenticated:
        return redirect('portal:dashboard')
    if request.method == 'POST':
        form = BuergerRegistrierungForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Willkommen, {user.vorname}! Ihr Konto wurde erstellt.')
            return redirect('portal:dashboard')
    else:
        form = BuergerRegistrierungForm()
    return render(request, 'accounts/register_buerger.html', {'form': form})


def amtstraeger_registrieren(request):
    if request.user.is_authenticated:
        return redirect('portal:dashboard')
    if request.method == 'POST':
        form = AmtstraegerRegistrierungForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request,
                             'Registrierung erfolgreich. Ihr Konto wird nach Prüfung freigeschaltet.')
            return redirect('login')
    else:
        form = AmtstraegerRegistrierungForm()
    return render(request, 'accounts/register_amtstraeger.html', {'form': form})


@login_required
def profil(request):
    if request.method == 'POST':
        form = ProfilForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            u = form.save(commit=False)
            u.first_name = u.vorname
            u.last_name = u.nachname
            u.save()
            messages.success(request, 'Profil gespeichert.')
            return redirect('profil')
    else:
        form = ProfilForm(instance=request.user)
    return render(request, 'accounts/profil.html', {'form': form})
