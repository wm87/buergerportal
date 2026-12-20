from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm

from .models import CustomUser


class UnifiedLoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Benutzername',
        widget=forms.TextInput(attrs={'placeholder': 'benutzername', 'autocomplete': 'username'})
    )
    password = forms.CharField(
        label='Passwort',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••', 'autocomplete': 'current-password'})
    )


class BuergerRegistrierungForm(UserCreationForm):
    email = forms.EmailField(required=True)
    vorname = forms.CharField(max_length=100, required=True)
    nachname = forms.CharField(max_length=100, required=True)
    strasse = forms.CharField(max_length=200, required=False)
    plz = forms.CharField(max_length=10, required=False)
    ort = forms.CharField(max_length=100, required=False)
    telefon = forms.CharField(max_length=30, required=False)
    datenschutz = forms.BooleanField(required=True)

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'vorname', 'nachname', 'strasse', 'plz', 'ort', 'telefon', 'password1',
                  'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        for f in ['email', 'vorname', 'nachname', 'strasse', 'plz', 'ort', 'telefon']:
            setattr(user, f, self.cleaned_data.get(f, ''))
        user.rolle = 'buerger'
        user.verifiziert = True
        user.first_name = user.vorname
        user.last_name = user.nachname
        if commit:
            user.save()
        return user


class AmtstraegerRegistrierungForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Dienst-E-Mail')
    vorname = forms.CharField(max_length=100, required=True)
    nachname = forms.CharField(max_length=100, required=True)
    behoerde = forms.CharField(max_length=200, required=True, label='Behörde')
    abteilung = forms.CharField(max_length=200, required=True, label='Abteilung')
    dienstbezeichnung = forms.CharField(max_length=200, required=True, label='Dienstbezeichnung')
    dienstausweis = forms.CharField(max_length=50, required=True, label='Dienstausweis-Nr.')

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'vorname', 'nachname', 'behoerde', 'abteilung', 'dienstbezeichnung', 'password1',
                  'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        for f in ['email', 'vorname', 'nachname', 'behoerde', 'abteilung', 'dienstbezeichnung']:
            setattr(user, f, self.cleaned_data.get(f, ''))
        user.rolle = 'amtstraeger'
        user.verifiziert = False
        user.first_name = user.vorname
        user.last_name = user.nachname
        if commit:
            user.save()
        return user


class ProfilForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['vorname', 'nachname', 'email', 'telefon', 'strasse', 'plz', 'ort', 'bio', 'profilbild']
