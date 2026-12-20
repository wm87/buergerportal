from datetime import timedelta, date

from django.conf import settings
from django.db import models
from django.utils import timezone

# ── Workflow template: 7 steps every Antrag goes through ─────────────────────
WORKFLOW_TEMPLATE = [
    {
        'nr': 1,
        'bezeichnung': 'Einreichung & Dokumentation',
        'beschreibung': 'Vollständige Einreichung des Antrags inkl. aller Unterlagen durch den Antragsteller.',
        'rolle_label': 'Antragsteller',
        'tage': 0,
    },
    {
        'nr': 2,
        'bezeichnung': 'Eingangsbestätigung & Vorprüfung',
        'beschreibung': 'Vollständigkeitsprüfung, formale Kontrolle und Zuweisung an die zuständige Fachabteilung.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
    {
        'nr': 3,
        'bezeichnung': 'Fachliche Prüfung',
        'beschreibung': 'Inhaltliche und rechtliche Prüfung des Anliegens durch den zuständigen Sachbearbeiter.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 14,
    },
    {
        'nr': 4,
        'bezeichnung': 'Bürgerbeteiligung & Abstimmung',
        'beschreibung': 'Öffentliche Kommentierungs- und Abstimmungsphase für alle Bürgerinnen und Bürger.',
        'rolle_label': 'Öffentlichkeit',
        'tage': 30,
    },
    {
        'nr': 5,
        'bezeichnung': 'Entscheidungsvorbereitung',
        'beschreibung': 'Aufbereitung der Erkenntnisse, Erstellung der Beschlussvorlage durch die Fachabteilung.',
        'rolle_label': 'Abteilungsleiter',
        'tage': 7,
    },
    {
        'nr': 6,
        'bezeichnung': 'Finale Entscheidung',
        'beschreibung': 'Rechtsmittelfähige Entscheidung durch die zuständige Behörde.',
        'rolle_label': 'Behördenleiter',
        'tage': 5,
    },
    {
        'nr': 7,
        'bezeichnung': 'Bekanntmachung & Umsetzung',
        'beschreibung': 'Offizielle Bekanntmachung der Entscheidung und Einleitung aller notwendigen Maßnahmen.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
]


class Antrag(models.Model):
    KATEGORIE_CHOICES = [
        ('mangel', 'Mangel / Infrastruktur'),
        ('neubau', 'Neubau / Bauvorhaben'),
        ('anfrage', 'Anfrage / Information'),
        ('beschwerde', 'Beschwerde'),
        ('vorschlag', 'Verbesserungsvorschlag'),
        ('umwelt', 'Umwelt / Natur'),
        ('sonstiges', 'Sonstiges'),
    ]
    STATUS_CHOICES = [
        ('eingereicht', 'Eingereicht'),
        ('vorpruefung', 'Vorprüfung'),
        ('in_bearbeitung', 'In Bearbeitung'),
        ('beteiligung', 'Bürgerbeteiligung'),
        ('entscheidung', 'Entscheidungsvorbereitung'),
        ('entschieden', 'Entschieden'),
        ('abgeschlossen', 'Abgeschlossen'),
        ('abgelehnt', 'Abgelehnt'),
        ('zurueckgezogen', 'Zurückgezogen'),
    ]
    PRIORITAET_CHOICES = [
        ('niedrig', 'Niedrig'),
        ('mittel', 'Mittel'),
        ('hoch', 'Hoch'),
        ('kritisch', 'Kritisch'),
    ]

    titel = models.CharField(max_length=300)
    beschreibung = models.TextField()
    kategorie = models.CharField(max_length=20, choices=KATEGORIE_CHOICES, default='sonstiges')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='eingereicht')
    prioritaet = models.CharField(max_length=10, choices=PRIORITAET_CHOICES, default='mittel')
    aktenzeichen = models.CharField(max_length=30, blank=True, unique=True, null=True)

    ersteller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='antraege')
    zugewiesen_an = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='zugewiesene_antraege')

    bild = models.ImageField(upload_to='antraege/', null=True, blank=True)
    standort = models.CharField(max_length=300, blank=True)
    oeffentlich = models.BooleanField(default=True)

    abstimmung_aktiv = models.BooleanField(default=False)
    abstimmung_ende = models.DateField(null=True, blank=True)

    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)
    gesamtdeadline = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'Antrag'
        verbose_name_plural = 'Anträge'
        ordering = ['-erstellt_am']

    def __str__(self):
        return f"[{self.aktenzeichen}] {self.titel}"

    def save(self, *args, **kwargs):
        if not self.aktenzeichen:
            import random
            self.aktenzeichen = f"BP-{timezone.now().year}-{random.randint(10000, 99999)}"
        super().save(*args, **kwargs)

    @property
    def stimmen_gesamt(self):
        return self.abstimmungen.count()

    @property
    def stimmen_dafuer(self):
        return self.abstimmungen.filter(stimme='dafuer').count()

    @property
    def stimmen_dagegen(self):
        return self.abstimmungen.filter(stimme='dagegen').count()

    @property
    def zustimmung_prozent(self):
        g = self.stimmen_gesamt
        return round(self.stimmen_dafuer / g * 100) if g else 0

    @property
    def aktiver_schritt(self):
        return self.workflow_schritte.filter(status='aktiv').first()

    @property
    def fortschritt_prozent(self):
        gesamt = self.workflow_schritte.count()
        done = self.workflow_schritte.filter(status='abgeschlossen').count()
        return round(done / gesamt * 100) if gesamt else 0

    def get_status_css(self):
        return {
            'eingereicht': 'status-new',
            'vorpruefung': 'status-review',
            'in_bearbeitung': 'status-progress',
            'beteiligung': 'status-vote',
            'entscheidung': 'status-decision',
            'entschieden': 'status-done',
            'abgeschlossen': 'status-closed',
            'abgelehnt': 'status-rejected',
            'zurueckgezogen': 'status-withdrawn',
        }.get(self.status, 'status-new')


class WorkflowSchritt(models.Model):
    STATUS_CHOICES = [
        ('ausstehend', 'Ausstehend'),
        ('aktiv', 'Aktiv'),
        ('abgeschlossen', 'Abgeschlossen'),
        ('ueberfaellig', 'Überfällig'),
        ('uebersprungen', 'Übersprungen'),
    ]

    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='workflow_schritte')
    schritt_nr = models.PositiveSmallIntegerField()
    bezeichnung = models.CharField(max_length=200)
    beschreibung = models.TextField()
    rolle_label = models.CharField(max_length=100)
    bearbeiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='workflow_schritte')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ausstehend')
    deadline = models.DateField()
    dauer_tage = models.PositiveSmallIntegerField(default=0)
    abgeschlossen_am = models.DateTimeField(null=True, blank=True)
    notiz = models.TextField(blank=True)

    class Meta:
        ordering = ['schritt_nr']
        unique_together = ['antrag', 'schritt_nr']

    def __str__(self):
        return f"Schritt {self.schritt_nr}: {self.bezeichnung} ({self.antrag.aktenzeichen})"

    @property
    def ist_ueberfaellig(self):
        return self.status == 'aktiv' and date.today() > self.deadline

    @property
    def tage_bis_deadline(self):
        if self.status not in ['aktiv', 'ausstehend']:
            return None
        return (self.deadline - date.today()).days

    def get_status_css(self):
        if self.ist_ueberfaellig:
            return 'step-overdue'
        return {
            'ausstehend': 'step-pending',
            'aktiv': 'step-active',
            'abgeschlossen': 'step-done',
            'uebersprungen': 'step-skipped',
        }.get(self.status, 'step-pending')


def erstelle_workflow(antrag):
    """Auto-create 7 workflow steps when an Antrag is submitted."""
    current_deadline = date.today()
    for i, tpl in enumerate(WORKFLOW_TEMPLATE):
        current_deadline += timedelta(days=tpl['tage'])
        status = 'abgeschlossen' if tpl['nr'] == 1 else ('aktiv' if tpl['nr'] == 2 else 'ausstehend')
        WorkflowSchritt.objects.create(
            antrag=antrag,
            schritt_nr=tpl['nr'],
            bezeichnung=tpl['bezeichnung'],
            beschreibung=tpl['beschreibung'],
            rolle_label=tpl['rolle_label'],
            deadline=current_deadline,
            dauer_tage=tpl['tage'],
            status=status,
            abgeschlossen_am=timezone.now() if tpl['nr'] == 1 else None,
        )
    antrag.gesamtdeadline = current_deadline
    antrag.save(update_fields=['gesamtdeadline'])


class Kommentar(models.Model):
    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='kommentare')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    ist_behoerden_kommentar = models.BooleanField(default=False)
    oeffentlich = models.BooleanField(default=True)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['erstellt_am']


class Abstimmung(models.Model):
    STIMME_CHOICES = [('dafuer', 'Dafür'), ('dagegen', 'Dagegen'), ('enthalten', 'Enthalten')]
    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, related_name='abstimmungen')
    buerger = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='abstimmungen')
    stimme = models.CharField(max_length=10, choices=STIMME_CHOICES)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['antrag', 'buerger']


class Entscheidung(models.Model):
    ERGEBNIS_CHOICES = [
        ('genehmigt', 'Genehmigt'),
        ('abgelehnt', 'Abgelehnt'),
        ('teilgenehmigt', 'Teilweise genehmigt'),
        ('vertagt', 'Vertagt'),
        ('weitergeleitet', 'Weitergeleitet'),
    ]
    antrag = models.OneToOneField(Antrag, on_delete=models.CASCADE, related_name='entscheidung')
    amtstraeger = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='entscheidungen')
    ergebnis = models.CharField(max_length=20, choices=ERGEBNIS_CHOICES)
    begruendung = models.TextField()
    massnahmen = models.TextField(blank=True)
    frist = models.DateField(null=True, blank=True)
    rechtsmittel = models.TextField(blank=True, help_text='Rechtsmittelbelehrung')
    erstellt_am = models.DateTimeField(auto_now_add=True)

    def get_ergebnis_css(self):
        return {
            'genehmigt': 'ergebnis-yes',
            'abgelehnt': 'ergebnis-no',
            'teilgenehmigt': 'ergebnis-partial',
            'vertagt': 'ergebnis-postponed',
            'weitergeleitet': 'ergebnis-forwarded',
        }.get(self.ergebnis, '')


class Benachrichtigung(models.Model):
    TYP_CHOICES = [
        ('status', 'Statusänderung'),
        ('kommentar', 'Neuer Kommentar'),
        ('abstimmung', 'Abstimmung gestartet'),
        ('entscheidung', 'Entscheidung'),
        ('deadline', 'Deadline-Warnung'),
        ('zuweisung', 'Zuweisung'),
    ]
    empfaenger = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name='benachrichtigungen')
    typ = models.CharField(max_length=20, choices=TYP_CHOICES)
    antrag = models.ForeignKey(Antrag, on_delete=models.CASCADE, null=True, blank=True)
    text = models.TextField()
    gelesen = models.BooleanField(default=False)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
