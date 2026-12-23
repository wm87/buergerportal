import secrets
from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Self

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.db import models
from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.functional import cached_property

from . import geo

if TYPE_CHECKING:
    from accounts.models import CustomUser

AKTENZEICHEN_VERSUCHE = 20


def neues_aktenzeichen(jahr: int) -> str:
    return f'BP-{jahr}-{secrets.randbelow(90_000) + 10_000}'


@dataclass(frozen=True, slots=True)
class Stimmenbild:
    """Ausgezähltes Ergebnis einer Abstimmung."""

    dafuer: int = 0
    dagegen: int = 0
    enthalten: int = 0

    @property
    def gesamt(self) -> int:
        return self.dafuer + self.dagegen + self.enthalten

    def _anteil(self, anzahl: int) -> int:
        return round(anzahl / self.gesamt * 100) if self.gesamt else 0

    @property
    def dafuer_prozent(self) -> int:
        return self._anteil(self.dafuer)

    @property
    def dagegen_prozent(self) -> int:
        return self._anteil(self.dagegen)

    @property
    def bis_enthalten(self) -> int:
        """Ende des mittleren Balkenteils: Zustimmung und Enthaltungen zusammen."""
        return self._anteil(self.dafuer + self.enthalten)


def _anzahl(queryset: models.QuerySet[Any]) -> Coalesce:
    """Zählt verknüpfte Zeilen je Antrag als Unterabfrage.

    Mehrere ``Count`` über verschiedene Joins würden sich gegenseitig vervielfachen.
    """
    je_antrag = (
        queryset.filter(antrag=OuterRef('pk'))
        .order_by()
        .values('antrag')
        .annotate(anzahl=Count('pk'))
        .values('anzahl')
    )
    return Coalesce(Subquery(je_antrag, output_field=models.IntegerField()), 0)


class AntragQuerySet(models.QuerySet['Antrag']):
    def veroeffentlicht(self) -> Self:
        return self.filter(oeffentlich=True)

    def sichtbar_fuer(self, user: CustomUser | AnonymousUser) -> Self:
        if isinstance(user, AnonymousUser):
            return self.veroeffentlicht()
        if user.kann_verwalten:
            return self.all()
        return self.filter(Q(oeffentlich=True) | Q(ersteller=user))

    def mit_zaehlern(self) -> Self:
        return self.annotate(
            kommentar_count=_anzahl(Kommentar.objects.filter(oeffentlich=True)),
            stimmen_count=_anzahl(Abstimmung.objects.all()),
            dafuer_count=_anzahl(Abstimmung.objects.filter(stimme=Abstimmung.Stimme.DAFUER)),
        )

    def auf_der_karte(self) -> Self:
        return self.filter(breitengrad__isnull=False, laengengrad__isnull=False)

    def nicht_auf_der_karte(self) -> Self:
        return self.filter(stadtbezirk='')

    def mit_fortschritt(self) -> Self:
        fertig = WorkflowSchritt.objects.filter(status__in=WorkflowSchritt.ERLEDIGT)
        return self.annotate(
            schritte_gesamt=_anzahl(WorkflowSchritt.objects.all()),
            schritte_fertig=_anzahl(fertig),
        )


class Antrag(models.Model):
    class Kategorie(models.TextChoices):
        MANGEL = 'mangel', 'Mangel / Infrastruktur'
        NEUBAU = 'neubau', 'Neubau / Bauvorhaben'
        ANFRAGE = 'anfrage', 'Anfrage / Information'
        BESCHWERDE = 'beschwerde', 'Beschwerde'
        VORSCHLAG = 'vorschlag', 'Verbesserungsvorschlag'
        UMWELT = 'umwelt', 'Umwelt / Natur'
        SONSTIGES = 'sonstiges', 'Sonstiges'

    class Status(models.TextChoices):
        EINGEREICHT = 'eingereicht', 'Eingereicht'
        VORPRUEFUNG = 'vorpruefung', 'Vorprüfung'
        IN_BEARBEITUNG = 'in_bearbeitung', 'In Bearbeitung'
        BETEILIGUNG = 'beteiligung', 'Bürgerbeteiligung'
        ENTSCHEIDUNG = 'entscheidung', 'Entscheidungsvorbereitung'
        ENTSCHIEDEN = 'entschieden', 'Entschieden'
        ABGESCHLOSSEN = 'abgeschlossen', 'Abgeschlossen'
        ABGELEHNT = 'abgelehnt', 'Abgelehnt'
        ZURUECKGEZOGEN = 'zurueckgezogen', 'Zurückgezogen'

    class Prioritaet(models.TextChoices):
        NIEDRIG = 'niedrig', 'Niedrig'
        MITTEL = 'mittel', 'Mittel'
        HOCH = 'hoch', 'Hoch'
        KRITISCH = 'kritisch', 'Kritisch'

    class Stadtbezirk(models.TextChoices):
        # Namen wie in static/karte/stadtbezirke.json; ohne eigene Bezeichnung stünde „Sued“ da
        MITTE = 'Mitte', 'Mitte'
        NORDOST = 'Nordost', 'Nordost'
        OST = 'Ost', 'Ost'
        SUEDOST = 'Südost', 'Südost'
        SUED = 'Süd', 'Süd'
        SUEDWEST = 'Südwest', 'Südwest'
        WEST = 'West', 'West'
        ALT_WEST = 'Alt-West', 'Alt-West'
        NORDWEST = 'Nordwest', 'Nordwest'
        NORD = 'Nord', 'Nord'

    # Namen der Symbole in static/img/icons.svg
    KATEGORIE_ICONS = {
        Kategorie.MANGEL: 'mangel',
        Kategorie.NEUBAU: 'neubau',
        Kategorie.ANFRAGE: 'anfrage',
        Kategorie.BESCHWERDE: 'beschwerde',
        Kategorie.VORSCHLAG: 'vorschlag',
        Kategorie.UMWELT: 'umwelt',
        Kategorie.SONSTIGES: 'sonstiges',
    }
    # Für Karten, auf denen neben dem Status kein Platz für die volle Bezeichnung ist
    KATEGORIE_KURZ = {
        Kategorie.MANGEL: 'Mangel',
        Kategorie.NEUBAU: 'Neubau',
        Kategorie.ANFRAGE: 'Anfrage',
        Kategorie.BESCHWERDE: 'Beschwerde',
        Kategorie.VORSCHLAG: 'Vorschlag',
        Kategorie.UMWELT: 'Umwelt',
        Kategorie.SONSTIGES: 'Sonstiges',
    }
    # Noch nicht entschieden
    OFFEN = (
        Status.EINGEREICHT,
        Status.VORPRUEFUNG,
        Status.IN_BEARBEITUNG,
        Status.BETEILIGUNG,
        Status.ENTSCHEIDUNG,
    )
    STATUS_CSS = {
        Status.EINGEREICHT: 'status-new',
        Status.VORPRUEFUNG: 'status-review',
        Status.IN_BEARBEITUNG: 'status-progress',
        Status.BETEILIGUNG: 'status-vote',
        Status.ENTSCHEIDUNG: 'status-decision',
        Status.ENTSCHIEDEN: 'status-done',
        Status.ABGESCHLOSSEN: 'status-closed',
        Status.ABGELEHNT: 'status-rejected',
        Status.ZURUECKGEZOGEN: 'status-withdrawn',
    }

    titel = models.CharField(max_length=300)
    beschreibung = models.TextField()
    kategorie = models.CharField(
        max_length=20, choices=Kategorie.choices, default=Kategorie.SONSTIGES
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.EINGEREICHT)
    prioritaet = models.CharField(
        'Priorität', max_length=10, choices=Prioritaet.choices, default=Prioritaet.MITTEL
    )
    aktenzeichen = models.CharField(max_length=30, blank=True, unique=True, null=True)

    ersteller = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='antraege'
    )
    zugewiesen_an = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='zugewiesene_antraege',
    )

    bild = models.ImageField(upload_to='antraege/', null=True, blank=True)
    standort = models.CharField(max_length=300, blank=True)
    breitengrad = models.FloatField(null=True, blank=True)
    laengengrad = models.FloatField('Längengrad', null=True, blank=True)
    # Ergibt sich aus den Koordinaten; gespeichert, damit sich danach filtern lässt.
    stadtbezirk = models.CharField(
        max_length=10, choices=Stadtbezirk.choices, blank=True, editable=False
    )
    oeffentlich = models.BooleanField('Öffentlich sichtbar', default=True)

    abstimmung_aktiv = models.BooleanField(default=False)
    abstimmung_ende = models.DateField(null=True, blank=True)

    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)
    gesamtdeadline = models.DateField(null=True, blank=True)

    objects = AntragQuerySet.as_manager()

    class Meta:
        verbose_name = 'Antrag'
        verbose_name_plural = 'Anträge'
        ordering = ['-erstellt_am']
        indexes = [
            models.Index(fields=['oeffentlich', '-erstellt_am'], name='antrag_oeffentlich_neu'),
            models.Index(fields=['status', '-erstellt_am'], name='antrag_status_neu'),
            models.Index(fields=['bild'], name='antrag_bild'),
            models.Index(fields=['stadtbezirk', '-erstellt_am'], name='antrag_bezirk_neu'),
        ]

    def __str__(self) -> str:
        return f'[{self.aktenzeichen}] {self.titel}'

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.aktenzeichen:
            self.aktenzeichen = self._freies_aktenzeichen()
        self.stadtbezirk = geo.stadtbezirk(*self.punkt) if self.punkt else ''
        super().save(*args, **kwargs)

    @classmethod
    def _freies_aktenzeichen(cls) -> str:
        jahr = timezone.localdate().year
        for _ in range(AKTENZEICHEN_VERSUCHE):
            kandidat = neues_aktenzeichen(jahr)
            if not cls.objects.filter(aktenzeichen=kandidat).exists():
                return kandidat
        raise RuntimeError(f'Kein freies Aktenzeichen für {jahr} gefunden.')

    @property
    def punkt(self) -> tuple[float, float] | None:
        """Breite und Länge, wenn das Anliegen auf der Karte liegt."""
        if self.breitengrad is None or self.laengengrad is None:
            return None
        return self.breitengrad, self.laengengrad

    @property
    def karten_stand(self) -> str:
        """Grobe Einteilung für die Karte."""
        if self.abstimmung_offen:
            return 'abstimmung'
        return 'laufend' if self.status in self.OFFEN else 'entschieden'

    @cached_property
    def stimmenbild(self) -> Stimmenbild:
        return Stimmenbild(**Counter(self.abstimmungen.values_list('stimme', flat=True)))

    @property
    def abstimmung_offen(self) -> bool:
        """Ob gerade abgestimmt werden darf (Schalter gesetzt und Frist nicht abgelaufen)."""
        return self.abstimmung_aktiv and (
            self.abstimmung_ende is None or self.abstimmung_ende >= timezone.localdate()
        )

    @property
    def fortschritt_prozent(self) -> int:
        """Anteil erledigter Schritte; nutzt Werte aus ``mit_fortschritt()``, falls vorhanden."""
        gesamt = getattr(self, 'schritte_gesamt', None)
        fertig = getattr(self, 'schritte_fertig', None)
        if gesamt is None or fertig is None:
            status = [s.status for s in self.workflow_schritte.all()]
            gesamt = len(status)
            fertig = sum(s in WorkflowSchritt.ERLEDIGT for s in status)
        return round(fertig / gesamt * 100) if gesamt else 0

    @property
    def bearbeitbar(self) -> bool:
        """Solange die Prüfung nicht begonnen hat, darf der Text noch geändert werden."""
        return self.status == self.Status.EINGEREICHT

    @property
    def kategorie_icon(self) -> str:
        return self.KATEGORIE_ICONS.get(self.Kategorie(self.kategorie), 'sonstiges')

    @property
    def kategorie_kurz(self) -> str:
        return self.KATEGORIE_KURZ[self.Kategorie(self.kategorie)]

    def get_status_css(self) -> str:
        return self.STATUS_CSS.get(self.Status(self.status), 'status-new')


class WorkflowSchritt(models.Model):
    class Status(models.TextChoices):
        AUSSTEHEND = 'ausstehend', 'Ausstehend'
        AKTIV = 'aktiv', 'Aktiv'
        ABGESCHLOSSEN = 'abgeschlossen', 'Abgeschlossen'
        UEBERSPRUNGEN = 'uebersprungen', 'Übersprungen'

    ERLEDIGT = (Status.ABGESCHLOSSEN, Status.UEBERSPRUNGEN)
    STATUS_CSS = {
        Status.AUSSTEHEND: 'step-pending',
        Status.AKTIV: 'step-active',
        Status.ABGESCHLOSSEN: 'step-done',
        Status.UEBERSPRUNGEN: 'step-skipped',
    }
    BALD_FAELLIG_TAGE = 3

    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='workflow_schritte')
    schritt_nr = models.PositiveSmallIntegerField()
    bezeichnung = models.CharField(max_length=200)
    beschreibung = models.TextField()
    rolle_label = models.CharField(max_length=100)
    bearbeiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workflow_schritte',
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AUSSTEHEND)
    deadline = models.DateField()
    dauer_tage = models.PositiveSmallIntegerField(default=0)
    abgeschlossen_am = models.DateTimeField(null=True, blank=True)
    notiz = models.TextField(blank=True)

    class Meta:
        ordering = ['schritt_nr']
        unique_together = ['antrag', 'schritt_nr']
        indexes = [models.Index(fields=['status', 'deadline'], name='schritt_status_deadline')]

    def __str__(self) -> str:
        return f'Schritt {self.schritt_nr}: {self.bezeichnung} ({self.antrag.aktenzeichen})'

    @property
    def ist_ueberfaellig(self) -> bool:
        return self.status == self.Status.AKTIV and timezone.localdate() > self.deadline

    @property
    def tage_bis_deadline(self) -> int | None:
        if self.status not in {self.Status.AKTIV, self.Status.AUSSTEHEND}:
            return None
        return (self.deadline - timezone.localdate()).days

    @property
    def tage_ueberfaellig(self) -> int:
        return max(0, -(self.tage_bis_deadline or 0))

    @property
    def bald_faellig(self) -> bool:
        tage = self.tage_bis_deadline
        return tage is not None and 0 <= tage <= self.BALD_FAELLIG_TAGE

    def get_status_css(self) -> str:
        if self.ist_ueberfaellig:
            return 'step-overdue'
        return self.STATUS_CSS.get(self.Status(self.status), 'step-pending')


class Kommentar(models.Model):
    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='kommentare')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField(max_length=5000)
    ist_behoerden_kommentar = models.BooleanField(default=False)
    oeffentlich = models.BooleanField(default=True)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Kommentar'
        verbose_name_plural = 'Kommentare'
        ordering = ['erstellt_am']

    def __str__(self) -> str:
        return f'Kommentar von {self.autor} zu {self.antrag.aktenzeichen}'


class Abstimmung(models.Model):
    class Stimme(models.TextChoices):
        DAFUER = 'dafuer', 'Dafür'
        DAGEGEN = 'dagegen', 'Dagegen'
        ENTHALTEN = 'enthalten', 'Enthalten'

    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='abstimmungen')
    buerger = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='abstimmungen'
    )
    stimme = models.CharField(max_length=10, choices=Stimme.choices)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Stimme'
        verbose_name_plural = 'Stimmen'
        unique_together = ['antrag', 'buerger']

    def __str__(self) -> str:
        return f'{self.get_stimme_display()} zu {self.antrag.aktenzeichen}'


class Entscheidung(models.Model):
    class Ergebnis(models.TextChoices):
        GENEHMIGT = 'genehmigt', 'Genehmigt'
        ABGELEHNT = 'abgelehnt', 'Abgelehnt'
        TEILGENEHMIGT = 'teilgenehmigt', 'Teilweise genehmigt'
        VERTAGT = 'vertagt', 'Vertagt'
        WEITERGELEITET = 'weitergeleitet', 'Weitergeleitet'

    ERGEBNIS_CSS = {
        Ergebnis.GENEHMIGT: 'ergebnis-yes',
        Ergebnis.ABGELEHNT: 'ergebnis-no',
        Ergebnis.TEILGENEHMIGT: 'ergebnis-partial',
        Ergebnis.VERTAGT: 'ergebnis-postponed',
        Ergebnis.WEITERGELEITET: 'ergebnis-forwarded',
    }

    antrag = models.OneToOneField(Antrag, on_delete=models.CASCADE, related_name='entscheidung')
    amtstraeger = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='entscheidungen'
    )
    ergebnis = models.CharField(max_length=20, choices=Ergebnis.choices)
    begruendung = models.TextField('Begründung')
    massnahmen = models.TextField('Maßnahmen', blank=True)
    frist = models.DateField(null=True, blank=True)
    rechtsmittel = models.TextField(blank=True, help_text='Rechtsmittelbelehrung')
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Entscheidung'
        verbose_name_plural = 'Entscheidungen'

    def __str__(self) -> str:
        return f'{self.get_ergebnis_display()}: {self.antrag.aktenzeichen}'

    def get_ergebnis_css(self) -> str:
        return self.ERGEBNIS_CSS.get(self.Ergebnis(self.ergebnis), '')


class Benachrichtigung(models.Model):
    class Typ(models.TextChoices):
        STATUS = 'status', 'Statusänderung'
        KOMMENTAR = 'kommentar', 'Neuer Kommentar'
        ABSTIMMUNG = 'abstimmung', 'Abstimmung gestartet'
        ENTSCHEIDUNG = 'entscheidung', 'Entscheidung'
        DEADLINE = 'deadline', 'Deadline-Warnung'
        ZUWEISUNG = 'zuweisung', 'Zuweisung'

    empfaenger = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='benachrichtigungen'
    )
    typ = models.CharField(max_length=20, choices=Typ.choices)
    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, null=True, blank=True)
    text = models.TextField()
    gelesen = models.BooleanField(default=False)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Benachrichtigung'
        verbose_name_plural = 'Benachrichtigungen'
        ordering = ['-erstellt_am']
        indexes = [
            models.Index(
                fields=['empfaenger', '-erstellt_am'],
                condition=Q(gelesen=False),
                name='benachrichtigung_ungelesen',
            )
        ]

    def __str__(self) -> str:
        return self.text
