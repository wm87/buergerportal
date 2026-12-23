"""Statischer Export der Demo."""

import re

import pytest
from django.core.management import CommandError, call_command
from django.urls import get_script_prefix, reverse

from portal.demo.export import ExportFehler, StatischerExport

BASIS = '/projekt/'


@pytest.fixture
def konten(django_user_model):
    django_user_model.objects.create_user('max.mueller', vorname='Max', verifiziert=True)
    django_user_model.objects.create_user('dr.fischer', rolle='amtstraeger', verifiziert=True)


@pytest.fixture
def demo_einstellungen(settings):
    settings.DEMO_URL = f'https://beispiel.example{BASIS}'
    settings.DEMO_PFAD = BASIS
    settings.DEMO_QUELLE = 'https://beispiel.example/quelle'
    vorlagen = [{**settings.TEMPLATES[0]}]
    optionen = {**vorlagen[0]['OPTIONS']}
    optionen['context_processors'] = [*optionen['context_processors'], 'core.kontext.demo']
    vorlagen[0]['OPTIONS'] = optionen
    settings.TEMPLATES = vorlagen
    return settings


def test_export_ist_vollstaendig_und_in_sich_geschlossen(
    tmp_path, konten, demo_einstellungen, antrag, antrag_neu
):
    antrag_neu(titel='Internes Anliegen', oeffentlich=False)
    anzahl = StatischerExport(tmp_path, BASIS).exportiere()
    dateien = {
        p.relative_to(tmp_path).as_posix(): p.read_text('utf-8') for p in tmp_path.rglob('*.html')
    }
    assert len(dateien) == anzahl + 1  # zusätzlich 404.html
    csv = (tmp_path / 'portal/statistiken/anliegen.csv').read_text('utf-8')
    assert antrag.aktenzeichen in csv
    assert get_script_prefix() == '/'

    detail = f'portal/antraege/{antrag.pk}/index.html'
    assert {detail, f'buerger/{detail}', f'verwaltung/{detail}'} <= dateien.keys()
    assert 'Behörden-Aktionen' in dateien[f'verwaltung/{detail}']
    assert 'Behörden-Aktionen' not in dateien[detail]
    assert 'Internes Anliegen' not in ''.join(t for n, t in dateien.items() if n[:4] != 'verw')

    for name, inhalt in dateien.items():
        assert 'csrfmiddlewaretoken' not in inhalt, name
        for ziel in re.findall(r'href="(/[^"#?]*)', inhalt):
            if ziel.startswith('/static/'):  # nur config.settings.demo setzt hier den Unterpfad
                continue
            assert ziel.startswith(BASIS), (name, ziel)
            if ziel.endswith('/'):
                assert f'{ziel.removeprefix(BASIS)}index.html' in dateien, (name, ziel)

    start = dateien['buerger/portal/index.html']
    assert re.search(r'href="/projekt/buerger/portal/" aria-current="true">Bürger', start)
    assert 'noindex' in start


def test_toter_link_bricht_den_export_ab(tmp_path, konten, demo_einstellungen):
    vorlage = demo_einstellungen.TEMPLATES[0]
    ordner = tmp_path / 'vorlagen'
    ordner.mkdir()
    (ordner / 'home.html').write_text('<a href="/projekt/gibt-es-nicht/">tot</a>', 'utf-8')
    demo_einstellungen.TEMPLATES = [{**vorlage, 'DIRS': [ordner, *vorlage['DIRS']]}]
    with pytest.raises(ExportFehler, match='/gibt-es-nicht/ antwortet mit Status 404'):
        StatischerExport(tmp_path / 'seite', BASIS).exportiere()


def test_befehl_schuetzt_vor_falschen_einstellungen_und_ueberschreiben(tmp_path, settings):
    with pytest.raises(CommandError, match=r'config\.settings\.demo'):
        call_command('demo_export', tmp_path / 'neu')
    settings.DEMO_PFAD = BASIS
    with pytest.raises(CommandError, match='existiert bereits'):
        call_command('demo_export', tmp_path)


def test_anwendung_zeigt_keine_demoleiste(client, db):
    assert 'demo-leiste' not in client.get(reverse('home')).content.decode()
