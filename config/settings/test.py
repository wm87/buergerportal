"""Automatisierte Tests: schnell, ohne Dateisystem und ohne Frontend-Build."""

from .base import *

DEBUG = False
SECRET_KEY = 'nur-fuer-tests'  # noqa: S105
ALLOWED_HOSTS = ['testserver']
DEMO_DATEN_ERLAUBT = True
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
STORAGES['default'] = {'BACKEND': 'django.core.files.storage.InMemoryStorage'}
# Verweist auf den Dev-Server, damit Tests kein gebautes Manifest benötigen.
DJANGO_VITE['default']['dev_mode'] = True
AXES_ENABLED = False
LOGGING['root']['level'] = 'WARNING'
