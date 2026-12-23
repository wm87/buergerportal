"""Datenmigrationen, die bestehende Vorgänge verändern."""

from importlib import import_module

import pytest
from django.apps import apps
from django.core.management import CommandError
from django.db import connection

from accounts.models import CustomUser
from portal.models import Antrag, Entscheidung, WorkflowSchritt

S = WorkflowSchritt.Status
bereinige = import_module('portal.migrations.0006_ablauf_bereinigen').bereinige


@pytest.mark.parametrize(
    ('status', 'ergebnis', 'danach', 'schritte'),
    [
        ('zurueckgezogen', None, 'zurueckgezogen', [*[S.UEBERSPRUNGEN] * 6]),
        ('abgeschlossen', 'vertagt', 'abgeschlossen', [*[S.UEBERSPRUNGEN] * 6]),
        ('entschieden', 'genehmigt', 'entschieden', [*[S.UEBERSPRUNGEN] * 5, S.AKTIV]),
        ('entschieden', 'vertagt', 'entscheidung', [*[S.UEBERSPRUNGEN] * 4, S.AKTIV, S.AUSSTEHEND]),
        ('eingereicht', None, 'eingereicht', [S.AKTIV, *[S.AUSSTEHEND] * 5]),
    ],
)
def test_ablauf_passt_danach_zum_status(antrag_neu, amt, status, ergebnis, danach, schritte):
    antrag = antrag_neu(status=status, abstimmung_aktiv=True)
    if ergebnis:
        Entscheidung.objects.create(
            antrag=antrag, amtstraeger=amt, ergebnis=ergebnis, begruendung='Test'
        )
    bereinige(apps, None)
    antrag.refresh_from_db()
    assert antrag.status == danach
    assert [s.status for s in antrag.workflow_schritte.all()] == [S.ABGESCHLOSSEN, *schritte]
    assert antrag.abstimmung_aktiv == (status == 'eingereicht')
    assert Antrag.objects.count() == 1


def test_doppelte_adressen_nennt_die_migration_beim_namen(buerger):
    pruefe = import_module('accounts.migrations.0005_email_bestaetigung').pruefe_doppelte
    pruefe(apps, None)
    with connection.cursor() as cursor:
        cursor.execute('DROP INDEX konto_email_eindeutig')
    CustomUser.objects.create_user('zwilling', email='MAX@example.org')
    with pytest.raises(CommandError, match='max, zwilling'):
        pruefe(apps, None)
