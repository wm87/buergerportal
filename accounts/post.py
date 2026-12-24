"""E-Mails rund um das Konto: Aufbau, Versand und Obergrenze."""

import logging
from dataclasses import dataclass
from hashlib import sha256
from smtplib import SMTPException

from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

# Schützt fremde Postfächer davor, über das Portal mit Nachrichten überschüttet zu werden.
HOECHSTENS_JE_STUNDE = 5


@dataclass(frozen=True, slots=True)
class Nachricht:
    """Inhalt einer E-Mail.

    Was jemand ohne Anmeldung in ein Formular tippt, gehört nicht hinein. Sonst ließe sich
    eigener Text im Namen des Portals an fremde Adressen verschicken.
    """

    betreff: str
    absaetze: tuple[str, ...]
    knopf: str
    ziel: str
    hinweis: str


def verschicke_auf_anfrage(adresse: str, nachricht: Nachricht) -> bool:
    """Für alles, was sich ohne Anmeldung auslösen lässt; ``False``, wenn der Versand scheitert.

    Ist die Obergrenze erreicht, wird stillschweigend nichts verschickt.
    """
    schluessel = f'post-{sha256(adresse.lower().encode()).hexdigest()}'
    cache.add(schluessel, 0, timeout=3600)
    if cache.incr(schluessel) > HOECHSTENS_JE_STUNDE:
        logger.warning('Zu viele Anfragen für dieselbe Adresse, keine weitere E-Mail verschickt.')
        return True
    return verschicke(adresse, nachricht)


def verschicke(adresse: str, nachricht: Nachricht) -> bool:
    kontext = {'nachricht': nachricht}
    mail = EmailMultiAlternatives(
        subject=nachricht.betreff,
        body=render_to_string('mail/nachricht.txt', kontext),
        to=[adresse],
        headers={'Auto-Submitted': 'auto-generated'},
    )
    mail.attach_alternative(render_to_string('mail/nachricht.html', kontext), 'text/html')
    try:
        mail.send()
    except OSError, SMTPException:
        logger.exception('E-Mail „%s“ ließ sich nicht verschicken.', nachricht.betreff)
        return False
    return True
