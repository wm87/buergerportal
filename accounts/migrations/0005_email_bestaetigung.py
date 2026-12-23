import django.db.models.functions.text
from django.core.management.base import CommandError
from django.db import migrations, models


def pruefe_doppelte(apps, schema_editor):
    """Nennt die betroffenen Konten; die Datenbank meldete nur die verletzte Regel."""
    konten = apps.get_model('accounts', 'CustomUser').objects.exclude(email='')
    klein = django.db.models.functions.text.Lower('email')
    doppelt = (
        konten.order_by()
        .values(adresse=klein)
        .annotate(anzahl=models.Count('pk'))
        .filter(anzahl__gt=1)
        .values_list('adresse', flat=True)
    )
    betroffen = konten.annotate(adresse=klein).filter(adresse__in=list(doppelt))
    if namen := list(betroffen.order_by('adresse', 'pk').values_list('username', flat=True)):
        raise CommandError(
            'Diese Konten teilen sich eine E-Mail-Adresse: '
            + ', '.join(namen)
            + '. Bitte vor der Aktualisierung in der Administration je Adresse nur ein Konto '
            'behalten oder die übrigen Adressen ändern.'
        )


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0004_freigeschaltet'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(pruefe_doppelte, migrations.RunPython.noop),
        migrations.AddField(
            model_name='customuser',
            name='neue_email',
            field=models.EmailField(
                blank=True, editable=False, max_length=254, verbose_name='Unbestätigte E-Mail'
            ),
        ),
        migrations.AddConstraint(
            model_name='customuser',
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower('email'),
                condition=models.Q(('email', ''), _negated=True),
                name='konto_email_eindeutig',
                violation_error_message='Mit dieser E-Mail-Adresse besteht bereits ein Konto.',
            ),
        ),
    ]
