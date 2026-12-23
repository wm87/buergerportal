"""Produktivbetrieb. Unsichere oder fehlende Werte verhindern den Start."""

from django.core.exceptions import ImproperlyConfigured
from whitenoise.compress import Compressor

from config import env

from .base import *

DEBUG = False

SECRET_KEY = env.text('SECRET_KEY')
_MIN_SCHLUESSELLAENGE = 50
if len(SECRET_KEY) < _MIN_SCHLUESSELLAENGE or SECRET_KEY.startswith('django-insecure'):
    raise ImproperlyConfigured(
        f'SECRET_KEY muss zufällig und mindestens {_MIN_SCHLUESSELLAENGE} Zeichen lang sein.'
    )

ALLOWED_HOSTS = env.liste('ALLOWED_HOSTS')
if not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured('ALLOWED_HOSTS muss die erlaubten Hostnamen ausdrücklich nennen.')
CSRF_TRUSTED_ORIGINS = env.liste('CSRF_TRUSTED_ORIGINS')

DATABASES['default']['PASSWORD'] = env.text('DB_PASSWORD')
DATABASES['default']['OPTIONS'] = {
    'pool': {'min_size': 1, 'max_size': env.ganzzahl('DB_POOL_MAX', 6), 'timeout': 10},
}

# ── HTTPS ────────────────────────────────────────────────────────────────────
# HTTPS_AKTIV=false ist nur für einen lokalen Probelauf ohne TLS gedacht.
HTTPS_AKTIV = env.flag('HTTPS_AKTIV', default=True)
SECURE_SSL_REDIRECT = HTTPS_AKTIV
SESSION_COOKIE_SECURE = HTTPS_AKTIV
CSRF_COOKIE_SECURE = HTTPS_AKTIV
SECURE_HSTS_SECONDS = env.ganzzahl('HSTS_SEKUNDEN', 31_536_000) if HTTPS_AKTIV else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.flag('HSTS_SUBDOMAINS', default=False)
SECURE_HSTS_PRELOAD = env.flag('HSTS_PRELOAD', default=False)
# HSTS für Subdomains und Preload wirken über diese Anwendung hinaus und sind Betreiberentscheidung.
SILENCED_SYSTEM_CHECKS = ['security.W005', 'security.W021']

# Ohne bestätigte E-Mail-Adresse ist keine Anmeldung möglich. Beim Probelauf steht der Link im
# Protokoll.
if HTTPS_AKTIV and not (env.text('MAIL_HOST', '') and env.text('MAIL_ABSENDER', '')):
    raise ImproperlyConfigured('MAIL_HOST und MAIL_ABSENDER müssen gesetzt sein.')

# Nur aktivieren, wenn der Reverse Proxy diese Header selbst setzt und fremde Werte verwirft.
if env.flag('HINTER_PROXY', default=False):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    PROXY_ANZAHL = env.ganzzahl('PROXY_ANZAHL', 1)

STORAGES['staticfiles'] = {
    'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
}
# Das Kartenpaket ist bereits komprimiert, und Browser rufen nur Teile davon ab.
WHITENOISE_SKIP_COMPRESS_EXTENSIONS = (*Compressor.SKIP_COMPRESS_EXTENSIONS, 'pmtiles')
LOGGING['handlers']['console']['formatter'] = 'json'
