"""Versand von E-Mails, eingestellt über Umgebungsvariablen."""

from typing import Any

from django.core.exceptions import ImproperlyConfigured

from . import env

# STARTTLS auf Port 587, durchgehendes TLS auf Port 465 oder gar keine Verschlüsselung
VERSCHLUESSELUNG = {'starttls': 587, 'tls': 465, 'keine': 25}


def mailer() -> dict[str, Any]:
    """Ohne ``MAIL_HOST`` erscheinen die Nachrichten nur im Protokoll."""
    host = env.text('MAIL_HOST', '')
    if not host:
        return {'BACKEND': 'django.core.mail.backends.console.EmailBackend'}
    art = env.text('MAIL_VERSCHLUESSELUNG', 'starttls')
    if art not in VERSCHLUESSELUNG:
        raise ImproperlyConfigured(
            f'MAIL_VERSCHLUESSELUNG muss {", ".join(VERSCHLUESSELUNG)} sein, nicht {art!r}.'
        )
    passwort = env.text('MAIL_PASSWORD', '')
    if passwort and art == 'keine':
        raise ImproperlyConfigured('MAIL_PASSWORD würde unverschlüsselt übertragen.')
    return {
        'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
        'OPTIONS': {
            'host': host,
            'port': env.ganzzahl('MAIL_PORT', VERSCHLUESSELUNG[art]),
            'username': env.text('MAIL_USER', ''),
            'password': passwort,
            'use_tls': art == 'starttls',
            'use_ssl': art == 'tls',
            # Ein stockender Mailserver soll keine Anfrage lange aufhalten.
            'timeout': 10,
        },
    }
