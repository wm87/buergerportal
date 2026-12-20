from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    ROLLE_CHOICES = [
        ('buerger', 'Bürger/in'),
        ('amtstraeger', 'Amtsträger/in'),
        ('admin', 'Administrator'),
    ]
    rolle = models.CharField(max_length=20, choices=ROLLE_CHOICES, default='buerger')
    vorname = models.CharField(max_length=100, blank=True)
    nachname = models.CharField(max_length=100, blank=True)
    strasse = models.CharField(max_length=200, blank=True)
    plz = models.CharField(max_length=10, blank=True)
    ort = models.CharField(max_length=100, blank=True)
    telefon = models.CharField(max_length=30, blank=True)
    profilbild = models.ImageField(upload_to='profilbilder/', null=True, blank=True)
    verifiziert = models.BooleanField(default=False)
    abteilung = models.CharField(max_length=200, blank=True)
    behoerde = models.CharField(max_length=200, blank=True)
    dienstbezeichnung = models.CharField(max_length=200, blank=True)
    bio = models.TextField(blank=True)
    registriert_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Benutzer'
        verbose_name_plural = 'Benutzer'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_rolle_display()})"

    @property
    def ist_buerger(self):
        return self.rolle == 'buerger'

    @property
    def ist_amtstraeger(self):
        return self.rolle in ['amtstraeger', 'admin']

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def initials(self):
        if self.vorname and self.nachname:
            return f"{self.vorname[0]}{self.nachname[0]}".upper()
        return (self.username[0:2]).upper()
