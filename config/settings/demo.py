"""Statische Demo für GitHub Pages, siehe ``manage.py demo_export``."""

from urllib.parse import urlsplit

from config import env

from .base import *

DEBUG = False
SECRET_KEY = 'nur-fuer-den-statischen-export'  # noqa: S105
ALLOWED_HOSTS = ['testserver']

DEMO_URL = env.text('DEMO_URL', 'https://wm87.github.io/buergerportal/')
DEMO_PFAD = urlsplit(DEMO_URL).path
DEMO_QUELLE = env.text('DEMO_QUELLE', 'https://github.com/wm87/buergerportal')
DEMO_DATEN_ERLAUBT = True
STATIC_URL = f'{DEMO_PFAD}static/'
TEMPLATES[0]['OPTIONS']['context_processors'].append('core.kontext.demo')

# Der Export braucht keinen Datenbankserver; die Daten leben nur während des Laufs.
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
AXES_ENABLED = False
# Statische Dateien kopiert der Export selbst.
MIDDLEWARE.remove('whitenoise.middleware.WhiteNoiseMiddleware')
# Suche und Blättern übernimmt der Browser, deshalb stehen alle Einträge auf einer Seite.
ANLIEGEN_JE_SEITE = VORGAENGE_JE_SEITE = EIGENE_JE_SEITE = NACHRICHTEN_JE_SEITE = 1000
LOGGING['root']['level'] = LOGGING['loggers']['django']['level'] = 'WARNING'
