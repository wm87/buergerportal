from django.db import migrations

OFFEN = ['eingereicht', 'vorpruefung', 'in_bearbeitung', 'beteiligung', 'entscheidung']
BEENDET = ['abgeschlossen', 'abgelehnt', 'zurueckgezogen']


def bereinige(apps, schema_editor):
    """Bringt Status, Schritte und Abstimmung älterer Vorgänge in Einklang.

    Bis Version 2.0 ließ sich der Status von Hand ändern, ohne dass Schritte und
    Abstimmung folgten.
    """
    Antrag = apps.get_model('portal', 'Antrag')
    Schritt = apps.get_model('portal', 'WorkflowSchritt')
    Schritt.objects.filter(status='ueberfaellig').update(status='aktiv')

    # Eine Vertagung ist vorläufig: Der Vorgang wartet wieder auf seine Entscheidung.
    vertagt = list(
        Antrag.objects.filter(
            status='entschieden', entscheidung__ergebnis='vertagt'
        ).values_list('pk', flat=True)
    )
    Antrag.objects.filter(pk__in=vertagt).update(status='entscheidung', abstimmung_aktiv=False)
    Schritt.objects.filter(antrag__in=vertagt, schritt_nr=6).update(status='aktiv')
    Schritt.objects.filter(antrag__in=vertagt, schritt_nr=7).update(status='ausstehend')
    Schritt.objects.filter(antrag__in=vertagt, schritt_nr__lt=6).exclude(
        status='abgeschlossen'
    ).update(status='uebersprungen')

    unerledigt = Schritt.objects.exclude(status='abgeschlossen')
    unerledigt.filter(antrag__status__in=BEENDET).update(status='uebersprungen')
    entschieden = unerledigt.filter(antrag__status='entschieden')
    entschieden.filter(schritt_nr__lt=7).update(status='uebersprungen')
    entschieden.filter(schritt_nr=7).update(status='aktiv')
    Antrag.objects.exclude(status__in=OFFEN).update(abstimmung_aktiv=False)


class Migration(migrations.Migration):
    dependencies = [('portal', '0005_schrittstatus')]
    operations = [migrations.RunPython(bereinige, migrations.RunPython.noop)]
