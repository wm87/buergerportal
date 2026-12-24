"""Konfiguration, Sicherheitsheader, Protokollierung und Demo-Daten."""

import json
import logging
import os
import re
import subprocess
import sys
from io import StringIO

import pytest
from django.contrib.staticfiles import finders
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.db import DatabaseError, connection
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from config import env
from config.mail import mailer
from core.netz import besucheradresse
from core.protokoll import JsonFormatter, RequestIdFilter
from portal.models import Antrag, Benachrichtigung, Kommentar

JSON_DATEN = re.compile(r'<script [^>]*application/json.*?</script>', re.DOTALL)


# ── Zustand und Header ───────────────────────────────────────────────────────
@pytest.mark.django_db
def test_health_unabhaengig_vom_hostnamen(client):
    assert client.get('/health/live', headers={'host': '10.0.0.7'}).json() == {'status': 'ok'}
    assert client.get('/health/ready', headers={'host': '10.0.0.7'}).status_code == 200


@pytest.mark.django_db
def test_ready_meldet_datenbankausfall(client, monkeypatch):
    def ausfall():
        raise DatabaseError('keine Verbindung')

    monkeypatch.setattr(connection, 'cursor', ausfall)
    response = client.get('/health/ready')
    assert (response.status_code, response.json()['datenbank']) == (503, False)


@pytest.mark.parametrize('adresse', ['/portal/antraege/?q=a%00', '/media/antraege/%00.jpg'])
def test_nullzeichen_sind_eine_ungueltige_anfrage(client, db, adresse):
    antwort = client.get(adresse)
    assert antwort.status_code == 400
    assert 'Ungültige Anfrage' in antwort.content.decode()


@pytest.mark.django_db
def test_sicherheitsheader(client):
    header = client.get('/').headers
    richtlinie = header['Content-Security-Policy']
    assert "script-src 'self'" in richtlinie
    assert 'unsafe' not in richtlinie
    assert header['X-Frame-Options'] == 'DENY'
    assert header['X-Content-Type-Options'] == 'nosniff'
    assert header['Referrer-Policy'] == 'same-origin'
    assert 'geolocation=(self)' in header['Permissions-Policy']


def test_seiten_ohne_inline_code_und_fremde_server(client, als, amt, buerger, antrag):
    """Inline-Code würde die Content-Security-Policy im Browser blockieren."""
    detail = reverse('portal:antrag_detail', args=[antrag.pk])
    aufrufe = [
        *((client, reverse(n)) for n in ('home', 'login', 'register_buerger', 'impressum')),
        *((client, reverse(n)) for n in ('datenschutz', 'barrierefreiheit')),
        *((client, reverse(f'portal:{n}')) for n in ('antraege_liste', 'karte', 'statistiken')),
        *((als(buerger), reverse(n)) for n in ('profil', 'passwort_aendern', 'portal:dashboard')),
        (als(buerger), reverse('portal:antrag_erstellen')),
        *((als(person), detail) for person in (buerger, amt)),
        (als(amt), reverse('portal:behoerden_dashboard')),
    ]
    for person, ziel in aufrufe:
        response = person.get(ziel)
        assert response.status_code == 200, ziel
        seite = JSON_DATEN.sub('', response.content.decode())
        assert not re.search(r'\s(style|on[a-z]+)="', seite), ziel
        assert '<style' not in seite, ziel
        # Der Dev-Server steht im Test stellvertretend für das gebaute Frontend.
        # Verweise mit <a> lädt der Browser nicht von selbst, sie sind erlaubt.
        fremd = re.findall(
            r'<(?!a\s)[a-z]+\s[^>]*?(?:src|href)="(https?://(?!localhost:5173)[^"]+)', seite
        )
        assert not fremd, ziel


@pytest.mark.django_db
def test_zeichen_des_portals_ist_ueberall_dasselbe(client):
    """Symbol im Browser, Kopf und Fuß; ältere Programme fragen nach /favicon.ico."""
    ziel = client.get('/favicon.ico').url
    assert finders.find(ziel.removeprefix('/static/'))
    assert client.get(reverse('login')).content.decode().count(f'"{ziel}"') == 3


@pytest.mark.django_db
def test_fehlerseite(client):
    response = client.get('/gibt-es-nicht/')
    assert response.status_code == 404
    assert 'Seite nicht gefunden' in response.content.decode()


# ── Protokollierung ──────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ('proxys', 'kette', 'adresse'),
    [
        (0, '203.0.113.7', '127.0.0.1'),
        (1, '203.0.113.7', '203.0.113.7'),
        (1, '6.6.6.6, 203.0.113.7', '203.0.113.7'),
        (2, '6.6.6.6, 2001:db8::7, 10.0.0.5', '2001:db8::7'),
        (2, '203.0.113.7', '127.0.0.1'),
        (1, 'unsinn', '127.0.0.1'),
        (1, None, '127.0.0.1'),
    ],
)
def test_besucheradresse_glaubt_nur_den_eigenen_proxys(rf, settings, proxys, kette, adresse):
    settings.PROXY_ANZAHL = proxys
    header = {'x-forwarded-for': kette} if kette else {}
    assert besucheradresse(rf.get('/', headers=header)) == adresse


@pytest.mark.django_db
def test_request_id_wird_uebernommen_oder_ersetzt(client):
    gueltig = client.get('/health-x', headers={'x-request-id': 'proxy-12345678'})
    assert gueltig.headers['X-Request-ID'] == 'proxy-12345678'
    boese = client.get('/health-x', headers={'x-request-id': 'a b\tgefälscht'})
    assert re.fullmatch(r'[0-9a-f]{32}', boese.headers['X-Request-ID'])


@pytest.mark.django_db
def test_auch_404_protokolle_tragen_die_request_id(client, caplog):
    caplog.handler.addFilter(RequestIdFilter())
    logger = logging.getLogger('django.request')
    logger.addHandler(caplog.handler)
    try:
        client.get('/gibt-es-nicht/', headers={'x-request-id': 'spur-12345678'})
    finally:
        logger.removeHandler(caplog.handler)
    assert {r.request_id for r in caplog.records} == {'spur-12345678'}


def test_json_protokoll():
    eintrag = logging.LogRecord('portal', logging.ERROR, __file__, 1, 'Größe %s', ('ä',), None)
    try:
        raise ValueError('kaputt')
    except ValueError:
        eintrag.exc_info = sys.exc_info()
    eintrag.status_code = 500
    RequestIdFilter().filter(eintrag)
    daten = json.loads(JsonFormatter().format(eintrag))
    assert (daten['nachricht'], daten['level'], daten['status']) == ('Größe ä', 'ERROR', 500)
    assert 'ValueError: kaputt' in daten['fehler']
    assert daten['request_id'] == '-'


# ── Umgebungsvariablen und Produktionsschutz ─────────────────────────────────
def test_umgebungsvariablen(monkeypatch):
    monkeypatch.setenv('X', ' Ja ')
    assert env.flag('X', default=False) is True
    monkeypatch.setenv('X', 'off')
    assert env.flag('X', default=True) is False
    monkeypatch.setenv('X', 'a, b ,,c')
    assert env.liste('X') == ['a', 'b', 'c']
    for lesen in (lambda: env.flag('X', default=True), lambda: env.ganzzahl('X', 1)):
        with pytest.raises(ImproperlyConfigured):
            lesen()
    monkeypatch.delenv('X')
    with pytest.raises(ImproperlyConfigured):
        env.text('X')
    assert (env.text('X', 'd'), env.ganzzahl('X', 7), env.flag('X', default=True)) == ('d', 7, True)


PRODUKTION = {
    'DJANGO_SETTINGS_MODULE': 'config.settings.production',
    'SECRET_KEY': 'k3Jv9-' * 12,
    'ALLOWED_HOSTS': 'portal.example.org',
    'DB_PASSWORD': 'geheim',
    'HINTER_PROXY': 'true',
    'MAIL_HOST': 'smtp.example.org',
    'MAIL_ABSENDER': 'Portal <portal@example.org>',
}


def pruefe_produktion(**aenderung):
    umgebung = {k: v for k, v in (os.environ | PRODUKTION | aenderung).items() if v is not None}
    return subprocess.run(
        [
            sys.executable,
            'manage.py',
            'check',
            '--deploy',
            '--tag',
            'security',
            '--fail-level',
            'WARNING',
        ],
        env=umgebung,
        capture_output=True,
        text=True,
        check=False,
    )


def test_probelauf_kommt_ohne_mailserver_aus():
    ergebnis = pruefe_produktion(HTTPS_AKTIV='false', MAIL_HOST='', MAIL_PORT='')
    assert 'ImproperlyConfigured' not in ergebnis.stderr


@pytest.mark.parametrize(
    ('art', 'port', 'starttls', 'tls'),
    [(None, 587, True, False), ('tls', 465, False, True), ('keine', 25, False, False)],
)
def test_mailserver_aus_der_umgebung(monkeypatch, art, port, starttls, tls):
    monkeypatch.setenv('MAIL_HOST', 'smtp.example.org')
    if art:
        monkeypatch.setenv('MAIL_VERSCHLUESSELUNG', art)
    optionen = mailer()['OPTIONS']
    assert (optionen['port'], optionen['use_tls'], optionen['use_ssl']) == (port, starttls, tls)
    monkeypatch.setenv('MAIL_PORT', '2525')
    assert mailer()['OPTIONS']['port'] == 2525


@pytest.mark.parametrize('art', ['ssl', 'keine'])
def test_mailserver_lehnt_unsichere_angaben_ab(monkeypatch, art):
    monkeypatch.setenv('MAIL_HOST', 'smtp.example.org')
    monkeypatch.setenv('MAIL_VERSCHLUESSELUNG', art)
    monkeypatch.setenv('MAIL_PASSWORD', 'geheim')
    with pytest.raises(ImproperlyConfigured, match='MAIL_'):
        mailer()


def test_produktionseinstellungen_bestehen_die_sicherheitspruefung():
    ergebnis = pruefe_produktion()
    assert ergebnis.returncode == 0, ergebnis.stderr


@pytest.mark.parametrize(
    'aenderung',
    [
        {'SECRET_KEY': 'django-insecure-' + 'x' * 60},
        {'SECRET_KEY': 'kurz'},
        {'ALLOWED_HOSTS': '*'},
        {'MAIL_HOST': ''},
        {'MAIL_ABSENDER': None},
    ],
)
def test_unsichere_produktion_startet_nicht(aenderung):
    ergebnis = pruefe_produktion(**aenderung)
    assert ergebnis.returncode != 0
    assert 'ImproperlyConfigured' in ergebnis.stderr


# ── Datenbankschema und Demo-Daten ───────────────────────────────────────────
@pytest.mark.django_db
def test_keine_fehlenden_migrationen():
    call_command('makemigrations', check=True, dry_run=True, stdout=StringIO())


@pytest.mark.django_db
def test_demo_daten_sind_plausibel_und_werden_nicht_verdoppelt():
    ausgabe = StringIO()
    call_command('demo_data', stdout=ausgabe)
    anzahl = Antrag.objects.count()
    assert anzahl in {115, 129}  # Anfang des Jahres ist im laufenden Jahr noch nichts erledigt.
    assert CustomUser.objects.exclude(password__startswith='!').count() == 9
    beteiligt = Antrag.objects.filter(status='beteiligung').first()
    assert beteiligt.stimmenbild.gesamt >= 20
    laternen = Antrag.objects.filter(kategorie='mangel').exclude(zugewiesen_an=None)
    assert {a.zugewiesen_an.abteilung for a in laternen} == {'Tiefbauamt'}
    jetzt = timezone.now()
    assert not Kommentar.objects.filter(erstellt_am__gt=jetzt).exists()
    assert not Antrag.objects.filter(erstellt_am__gt=jetzt).exists()
    assert not Antrag.objects.filter(status='abgeschlossen', entscheidung=None).exists()
    for antrag in Antrag.objects.all():
        assert antrag.aktenzeichen.startswith(f'BP-{timezone.localtime(antrag.erstellt_am).year}-')

    call_command('demo_data', stdout=ausgabe)
    assert Antrag.objects.count() == anzahl
    call_command('demo_data', clear=True, stdout=ausgabe)
    assert Antrag.objects.count() == anzahl


@pytest.mark.django_db
def test_demo_benachrichtigungen_passen_zu_den_vorgaengen(client):
    call_command('demo_data', stdout=StringIO())
    meldungen = Benachrichtigung.objects.select_related('antrag', 'empfaenger')
    assert not meldungen.filter(erstellt_am__gt=timezone.now()).exists()
    for meldung in meldungen:
        assert meldung.empfaenger_id in {
            meldung.antrag.ersteller_id,
            meldung.antrag.zugewiesen_an_id,
        }
        assert meldung.erstellt_am >= meldung.antrag.erstellt_am.replace(hour=0, minute=0)
        if 'BP-' in meldung.text:
            assert meldung.antrag.aktenzeichen in meldung.text

    for username, seite, hoechstens in (
        ('max.mueller', 'portal:dashboard', 8),
        ('dr.fischer', 'portal:behoerden_dashboard', 5),
    ):
        person = CustomUser.objects.get(username=username)
        anzahl = meldungen.filter(gelesen=False, empfaenger=person).count()
        assert anzahl > 0
        client.force_login(person)
        kontext = client.get(reverse(seite)).context
        gezeigt = (kontext['stats']['ungelesen'], len(kontext['notifs']))
        assert gezeigt == (anzahl, min(anzahl, hoechstens))


@pytest.mark.django_db
def test_demo_daten_ausserhalb_der_entwicklung_gesperrt(settings):
    settings.DEMO_DATEN_ERLAUBT = False
    with pytest.raises(CommandError, match='gesperrt'):
        call_command('demo_data')
    assert not CustomUser.objects.exists()
