"""Gemeinsame Einstellungen aller Umgebungen."""

from datetime import timedelta
from pathlib import Path
from typing import Any

from django.utils.csp import CSP
from dotenv import load_dotenv

from config import env
from config.mail import mailer

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / '.env')

PORTAL_NAME = 'Bürger Portal Leipzig'

# ── Anwendungen ──────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.forms',
    'axes',
    'django_vite',
    'core',
    'accounts',
    'portal',
]

MIDDLEWARE = [
    # Muss vor Host-Prüfung und HTTPS-Umleitung stehen, damit Orchestratoren prüfen können.
    'core.middleware.HealthCheckMiddleware',
    'core.middleware.RequestIdMiddleware',
    'core.middleware.NullzeichenMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'core.middleware.PermissionsPolicyMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Muss laut django-axes an letzter Stelle stehen.
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'

TEMPLATES: list[dict[str, Any]] = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
            'builtins': ['core.templatetags.portal'],
        },
    },
]
FORM_RENDERER = 'core.formulare.ProjektRenderer'

# ── Datenbank ────────────────────────────────────────────────────────────────
DATABASES: dict[str, dict[str, Any]] = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env.text('DB_NAME', 'buergerportal'),
        'USER': env.text('DB_USER', 'postgres'),
        'PASSWORD': env.text('DB_PASSWORD', ''),
        'HOST': env.text('DB_HOST', 'localhost'),
        'PORT': env.text('DB_PORT', '5432'),
        'OPTIONS': {},
    },
}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Anmeldung ────────────────────────────────────────────────────────────────
AUTH_USER_MODEL = 'accounts.CustomUser'
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 12},
    },
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'portal:dashboard'
LOGOUT_REDIRECT_URL = 'home'

# Sperre nach wiederholten Fehlversuchen für die Kombination aus Konto und Adresse.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_CLIENT_IP_CALLABLE = 'core.netz.besucheradresse'
# Reverse Proxys, deren X-Forwarded-For-Einträge glaubwürdig sind
PROXY_ANZAHL = 0
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = 'accounts.views.anmeldung_gesperrt'
AXES_VERBOSE = False

# ── Sprache und Zeit ─────────────────────────────────────────────────────────
LANGUAGE_CODE = 'de'
TIME_ZONE = 'Europe/Berlin'
USE_I18N = True
USE_TZ = True

# ── Statische Dateien und Uploads ────────────────────────────────────────────
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
# Uploads werden nie direkt ausgeliefert, sondern über eine View mit Rechteprüfung.
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
UPLOAD_BILD_MAX_BYTES = 10 * 1024 * 1024
UPLOAD_BILD_MAX_PIXEL = 40_000_000

STORAGES: dict[str, dict[str, Any]] = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}

DJANGO_VITE = {
    'default': {
        'dev_mode': False,
        'manifest_path': BASE_DIR / 'static' / 'dist' / 'manifest.json',
        'static_url_prefix': 'dist/',
    },
}

# ── Sicherheit ───────────────────────────────────────────────────────────────
SECURE_CSP: dict[str, list[str]] = {
    'default-src': [CSP.SELF],
    'script-src': [CSP.SELF],
    'style-src': [CSP.SELF],
    'img-src': [CSP.SELF, 'data:'],
    'font-src': [CSP.SELF],
    'connect-src': [CSP.SELF],
    'object-src': [CSP.NONE],
    'base-uri': [CSP.NONE],
    'form-action': [CSP.SELF],
    'frame-ancestors': [CSP.NONE],
}
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'

ANLIEGEN_JE_SEITE = 12
VORGAENGE_JE_SEITE = 20
EIGENE_JE_SEITE = 8
KOMMENTARE_JE_SEITE = 50
NACHRICHTEN_JE_SEITE = 25

# Demo-Konten haben öffentlich bekannte Passwörter und sind nur lokal zulässig.
DEMO_DATEN_ERLAUBT = False
# Nur config.settings.demo setzt diese Werte für den statischen Export.
DEMO_URL = DEMO_PFAD = DEMO_QUELLE = ''

MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'

# ── E-Mail ───────────────────────────────────────────────────────────────────
MAILERS = {'default': mailer()}
DEFAULT_FROM_EMAIL = env.text('MAIL_ABSENDER', '') or f'{PORTAL_NAME} <portal@localhost>'

# ── Protokollierung ──────────────────────────────────────────────────────────
LOG_LEVEL = env.text('LOG_LEVEL', 'INFO').upper()
LOGGING: dict[str, Any] = {
    'version': 1,
    'disable_existing_loggers': False,
    'filters': {'request_id': {'()': 'core.protokoll.RequestIdFilter'}},
    'formatters': {
        'text': {'format': '%(asctime)s %(levelname)-7s [%(request_id)s] %(name)s: %(message)s'},
        'json': {'()': 'core.protokoll.JsonFormatter'},
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'filters': ['request_id'],
            'formatter': 'text',
        },
    },
    'root': {'handlers': ['console'], 'level': LOG_LEVEL},
    'loggers': {
        'django': {'handlers': ['console'], 'level': LOG_LEVEL, 'propagate': False},
        # Schreibt eigene Handler, die sonst doppelt protokollieren.
        'django.server': {'handlers': ['console'], 'level': LOG_LEVEL, 'propagate': False},
    },
}
