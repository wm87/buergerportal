"""Lokale Entwicklung mit Debugmodus und Vite-Dev-Server."""

from django.utils.csp import CSP

from config import env

from .base import *

DEBUG = True
SECRET_KEY = env.text('SECRET_KEY', 'django-insecure-nur-fuer-die-lokale-entwicklung')
ALLOWED_HOSTS = env.liste('ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]')
DEMO_DATEN_ERLAUBT = True

# WhiteNoise statt des Dev-Servers: Browser speichern CSS sonst zwischen und zeigen alte Stände.
INSTALLED_APPS.insert(0, 'whitenoise.runserver_nostatic')

# 127.0.0.1 statt localhost: Unter Windows kann localhost auf ::1 und damit auf
# den Dev-Server eines anderen Projekts zeigen.
VITE_DEV_MODE = env.flag('VITE_DEV_MODE', default=True)
VITE_HOST = '127.0.0.1'
VITE_PORT = env.ganzzahl('VITE_PORT', 5173)
DJANGO_VITE['default'] |= {
    'dev_mode': VITE_DEV_MODE,
    'dev_server_host': VITE_HOST,
    'dev_server_port': VITE_PORT,
}

if VITE_DEV_MODE:
    _vite = f'http://{VITE_HOST}:{VITE_PORT}'
    SECURE_CSP |= {
        'script-src': [CSP.SELF, _vite, CSP.UNSAFE_INLINE],
        'style-src': [CSP.SELF, _vite, CSP.UNSAFE_INLINE],
        'font-src': [CSP.SELF, _vite],
        'connect-src': [CSP.SELF, _vite, f'ws://{VITE_HOST}:{VITE_PORT}'],
    }
