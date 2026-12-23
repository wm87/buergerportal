from typing import Any

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from core.bilder import bereinige_bild
from core.formulare import GestaltungMixin

from .models import CustomUser


class UnifiedLoginForm(GestaltungMixin, AuthenticationForm):
    username = forms.CharField(
        label='Benutzername',
        widget=forms.TextInput(attrs={'autocomplete': 'username', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Passwort',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )

    def confirm_login_allowed(self, user: Any) -> None:
        super().confirm_login_allowed(user)
        if user.ist_amtstraeger and not user.verifiziert:
            raise ValidationError(
                'Ihr Amtsträger-Konto wurde noch nicht freigeschaltet. '
                'Bitte warten Sie auf die Bestätigung durch die Administration.',
                code='nicht_freigeschaltet',
            )


class RegistrierungForm(GestaltungMixin, UserCreationForm):
    """Gemeinsame Felder und Regeln beider Registrierungswege."""

    rolle: CustomUser.Rolle
    sofort_verifiziert: bool

    email = forms.EmailField(label='E-Mail', widget=forms.EmailInput({'autocomplete': 'email'}))
    vorname = forms.CharField(
        max_length=100, widget=forms.TextInput({'autocomplete': 'given-name'})
    )
    nachname = forms.CharField(
        max_length=100, widget=forms.TextInput({'autocomplete': 'family-name'})
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = 'Buchstaben, Ziffern und die Zeichen . - _ @ +'
        self.fields[
            'password1'
        ].help_text = 'Mindestens 12 Zeichen, nicht nur Ziffern und kein gängiges Passwort'
        self.fields['password2'].help_text = ''
        # Der Cursor gehört ins erste Feld, nicht zum Benutzernamen in der Mitte.
        self.fields['username'].widget.attrs.pop('autofocus', None)
        self.fields['vorname'].widget.attrs['autofocus'] = True

    def clean_email(self) -> str:
        email: str = self.cleaned_data['email']
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                'Mit dieser E-Mail-Adresse besteht bereits ein Konto.', code='doppelt'
            )
        return email

    def save(self, commit: bool = True) -> CustomUser:
        user: CustomUser = super().save(commit=False)
        user.rolle = self.rolle
        user.verifiziert = self.sofort_verifiziert
        if commit:
            user.save()
        return user


class BuergerRegistrierungForm(RegistrierungForm):
    rolle = CustomUser.Rolle.BUERGER
    sofort_verifiziert = True

    datenschutz = forms.BooleanField(
        label='Ich habe die Datenschutzhinweise gelesen und stimme der Verarbeitung zu.'
    )

    class Meta:
        model = CustomUser
        fields = [
            'username',
            'email',
            'vorname',
            'nachname',
            'strasse',
            'plz',
            'ort',
            'telefon',
        ]


class AmtstraegerRegistrierungForm(RegistrierungForm):
    rolle = CustomUser.Rolle.AMTSTRAEGER
    sofort_verifiziert = False

    class Meta:
        model = CustomUser
        fields = [
            'username',
            'email',
            'vorname',
            'nachname',
            'behoerde',
            'abteilung',
            'dienstbezeichnung',
            'dienstausweis_nr',
        ]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields['email'].label = 'Dienst-E-Mail'
        # Ohne diese Angaben kann die Administration das Konto nicht prüfen.
        for name in ('behoerde', 'abteilung', 'dienstbezeichnung', 'dienstausweis_nr'):
            self.fields[name].required = True


class ProfilForm(GestaltungMixin, forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = [
            'vorname',
            'nachname',
            'email',
            'telefon',
            'strasse',
            'plz',
            'ort',
            'bio',
            'profilbild',
        ]
        widgets = {'bio': forms.Textarea({'rows': 3})}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Wie bei der Registrierung: Anliegen und Kommentare stehen unter einem Namen.
        for name in ('vorname', 'nachname', 'email'):
            self.fields[name].required = True

    def clean_email(self) -> str:
        email: str = self.cleaned_data['email']
        belegt = CustomUser.objects.exclude(pk=self.instance.pk).filter(email__iexact=email)
        if belegt.exists():
            raise ValidationError('Diese E-Mail-Adresse wird bereits verwendet.', code='doppelt')
        return email

    def clean_profilbild(self) -> Any:
        bild = self.cleaned_data.get('profilbild')
        return bereinige_bild(bild) if isinstance(bild, UploadedFile) else bild
