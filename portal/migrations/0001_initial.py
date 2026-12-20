import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Antrag',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titel', models.CharField(max_length=300)),
                ('beschreibung', models.TextField()),
                ('kategorie', models.CharField(choices=[('mangel', 'Mangel / Infrastruktur'), ('neubau', 'Neubau / Bauvorhaben'), ('anfrage', 'Anfrage / Information'), ('beschwerde', 'Beschwerde'), ('vorschlag', 'Verbesserungsvorschlag'), ('umwelt', 'Umwelt / Natur'), ('sonstiges', 'Sonstiges')], default='sonstiges', max_length=20)),
                ('status', models.CharField(choices=[('eingereicht', 'Eingereicht'), ('vorpruefung', 'Vorpruefung'), ('in_bearbeitung', 'In Bearbeitung'), ('beteiligung', 'Buergerbeteiligung'), ('entscheidung', 'Entscheidungsvorbereitung'), ('entschieden', 'Entschieden'), ('abgeschlossen', 'Abgeschlossen'), ('abgelehnt', 'Abgelehnt'), ('zurueckgezogen', 'Zurueckgezogen')], default='eingereicht', max_length=20)),
                ('prioritaet', models.CharField(choices=[('niedrig', 'Niedrig'), ('mittel', 'Mittel'), ('hoch', 'Hoch'), ('kritisch', 'Kritisch')], default='mittel', max_length=10)),
                ('aktenzeichen', models.CharField(blank=True, max_length=30, null=True, unique=True)),
                ('bild', models.ImageField(blank=True, null=True, upload_to='antraege/')),
                ('standort', models.CharField(blank=True, max_length=300)),
                ('oeffentlich', models.BooleanField(default=True)),
                ('abstimmung_aktiv', models.BooleanField(default=False)),
                ('abstimmung_ende', models.DateField(blank=True, null=True)),
                ('erstellt_am', models.DateTimeField(auto_now_add=True)),
                ('aktualisiert_am', models.DateTimeField(auto_now=True)),
                ('gesamtdeadline', models.DateField(blank=True, null=True)),
                ('ersteller', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='antraege', to=settings.AUTH_USER_MODEL)),
                ('zugewiesen_an', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='zugewiesene_antraege', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'Antrag', 'verbose_name_plural': 'Antraege', 'ordering': ['-erstellt_am']},
        ),
        migrations.CreateModel(
            name='WorkflowSchritt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('schritt_nr', models.PositiveSmallIntegerField()),
                ('bezeichnung', models.CharField(max_length=200)),
                ('beschreibung', models.TextField()),
                ('rolle_label', models.CharField(max_length=100)),
                ('status', models.CharField(choices=[('ausstehend', 'Ausstehend'), ('aktiv', 'Aktiv'), ('abgeschlossen', 'Abgeschlossen'), ('ueberfaellig', 'Ueberfaellig'), ('uebersprungen', 'Uebersprungen')], default='ausstehend', max_length=20)),
                ('deadline', models.DateField()),
                ('dauer_tage', models.PositiveSmallIntegerField(default=0)),
                ('abgeschlossen_am', models.DateTimeField(blank=True, null=True)),
                ('notiz', models.TextField(blank=True)),
                ('antrag', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='workflow_schritte', to='portal.antrag')),
                ('bearbeiter', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='workflow_schritte', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['schritt_nr']},
        ),
        migrations.AlterUniqueTogether(name='workflowschritt', unique_together={('antrag', 'schritt_nr')}),
        migrations.CreateModel(
            name='Kommentar',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField()),
                ('ist_behoerden_kommentar', models.BooleanField(default=False)),
                ('oeffentlich', models.BooleanField(default=True)),
                ('erstellt_am', models.DateTimeField(auto_now_add=True)),
                ('antrag', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='kommentare', to='portal.antrag')),
                ('autor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['erstellt_am']},
        ),
        migrations.CreateModel(
            name='Abstimmung',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('stimme', models.CharField(choices=[('dafuer', 'Dafuer'), ('dagegen', 'Dagegen'), ('enthalten', 'Enthalten')], max_length=10)),
                ('erstellt_am', models.DateTimeField(auto_now_add=True)),
                ('antrag', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='abstimmungen', to='portal.antrag')),
                ('buerger', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='abstimmungen', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AlterUniqueTogether(name='abstimmung', unique_together={('antrag', 'buerger')}),
        migrations.CreateModel(
            name='Entscheidung',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ergebnis', models.CharField(choices=[('genehmigt', 'Genehmigt'), ('abgelehnt', 'Abgelehnt'), ('teilgenehmigt', 'Teilweise genehmigt'), ('vertagt', 'Vertagt'), ('weitergeleitet', 'Weitergeleitet')], max_length=20)),
                ('begruendung', models.TextField()),
                ('massnahmen', models.TextField(blank=True)),
                ('frist', models.DateField(blank=True, null=True)),
                ('rechtsmittel', models.TextField(blank=True)),
                ('erstellt_am', models.DateTimeField(auto_now_add=True)),
                ('amtstraeger', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='entscheidungen', to=settings.AUTH_USER_MODEL)),
                ('antrag', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='entscheidung', to='portal.antrag')),
            ],
        ),
        migrations.CreateModel(
            name='Benachrichtigung',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('typ', models.CharField(choices=[('status', 'Statusaenderung'), ('kommentar', 'Neuer Kommentar'), ('abstimmung', 'Abstimmung gestartet'), ('entscheidung', 'Entscheidung'), ('deadline', 'Deadline-Warnung'), ('zuweisung', 'Zuweisung')], max_length=20)),
                ('text', models.TextField()),
                ('gelesen', models.BooleanField(default=False)),
                ('erstellt_am', models.DateTimeField(auto_now_add=True)),
                ('antrag', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to='portal.antrag')),
                ('empfaenger', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='benachrichtigungen', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-erstellt_am']},
        ),
    ]
