from typing import Any

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class CustomUser(AbstractUser):
    class Rolle(models.TextChoices):
        BUERGER = 'buerger', 'Bürger/in'
        AMTSTRAEGER = 'amtstraeger', 'Amtsträger/in'
        ADMIN = 'admin', 'Administrator'

    rolle = models.CharField(max_length=20, choices=Rolle.choices, default=Rolle.BUERGER)
    vorname = models.CharField(max_length=100, blank=True)
    nachname = models.CharField(max_length=100, blank=True)
    strasse = models.CharField('Straße und Hausnummer', max_length=200, blank=True)
    plz = models.CharField('PLZ', max_length=10, blank=True)
    ort = models.CharField(max_length=100, blank=True)
    telefon = models.CharField(max_length=30, blank=True)
    profilbild = models.ImageField(upload_to='profilbilder/', null=True, blank=True)
    verifiziert = models.BooleanField(
        'Freigeschaltet',
        default=False,
        help_text='Dienstkonten erst nach Prüfung freischalten; Bürgerkonten sind es sofort.',
    )
    abteilung = models.CharField(max_length=200, blank=True)
    behoerde = models.CharField('Behörde', max_length=200, blank=True)
    dienstbezeichnung = models.CharField(max_length=200, blank=True)
    dienstausweis_nr = models.CharField('Dienstausweis-Nr.', max_length=50, blank=True)
    bio = models.TextField('Über mich', blank=True)
    registriert_am = models.DateTimeField(auto_now_add=True)
    # Wartet auf Bestätigung, siehe accounts/bestaetigung.py
    neue_email = models.EmailField('Unbestätigte E-Mail', blank=True, editable=False)

    class Meta:
        verbose_name = 'Benutzer'
        verbose_name_plural = 'Benutzer'
        constraints = [
            models.UniqueConstraint(
                Lower('email'),
                condition=~models.Q(email=''),
                name='konto_email_eindeutig',
                violation_error_message='Mit dieser E-Mail-Adresse besteht bereits ein Konto.',
            )
        ]

    def __str__(self) -> str:
        return f'{self.display_name} ({self.get_rolle_display()})'

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Django und der Admin lesen first_name/last_name, die Oberfläche pflegt vorname/nachname.
        if self.vorname or self.nachname:
            self.first_name, self.last_name = self.vorname, self.nachname
            if (felder := kwargs.get('update_fields')) is not None:
                kwargs['update_fields'] = {*felder, 'first_name', 'last_name'}
        super().save(*args, **kwargs)

    @property
    def ist_buerger(self) -> bool:
        return self.rolle == self.Rolle.BUERGER

    @property
    def ist_amtstraeger(self) -> bool:
        """Ob das Konto eine Verwaltungsrolle trägt – unabhängig von der Freigabe."""
        return self.rolle in {self.Rolle.AMTSTRAEGER, self.Rolle.ADMIN}

    @property
    def kann_verwalten(self) -> bool:
        """Ob das Konto Vorgänge bearbeiten darf. Maßgeblich für jede Rechteprüfung."""
        return self.is_active and self.verifiziert and self.ist_amtstraeger

    @property
    def wartet_auf_bestaetigung(self) -> bool:
        """Ob nach der Registrierung noch niemand die E-Mail-Adresse bestätigt hat."""
        return not self.email and bool(self.neue_email) and self.last_login is None

    @property
    def display_name(self) -> str:
        return self.get_full_name() or self.username

    @property
    def initials(self) -> str:
        if self.vorname and self.nachname:
            return f'{self.vorname[0]}{self.nachname[0]}'.upper()
        return self.username[:2].upper()
