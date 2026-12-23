"""Bestätigung von E-Mail-Adressen.

``email`` enthält nur bestätigte Adressen. Eine neue steht in ``neue_email``, bis jemand den
Link in der Nachricht öffnet. Gehört sie schon zu einem anderen Konto, erfährt das nur, wer
das Postfach lesen kann: Die Anwendung selbst antwortet in beiden Fällen gleich.
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from hashlib import sha256
from smtplib import SMTPException
from typing import cast

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import CustomUser

logger = logging.getLogger(__name__)

# Schützt fremde Postfächer davor, über das Portal mit Nachrichten überschüttet zu werden.
HOECHSTENS_JE_STUNDE = 5
# Danach wird eine Registrierung gelöscht, deren Adresse niemand bestätigt hat.
AUFBEWAHRUNG = timedelta(days=7)


class _Links(PasswordResetTokenGenerator):
    """Der Link enthält keine Adresse und verfällt, sobald sich eine der beiden ändert."""

    key_salt = 'accounts.bestaetigung'

    def _make_hash_value(self, user: AbstractBaseUser, timestamp: int) -> str:
        konto = cast('CustomUser', user)
        return f'{konto.pk} {konto.email} {konto.neue_email} {timestamp}'


links = _Links()


@dataclass(frozen=True, slots=True)
class Nachricht:
    betreff: str
    absaetze: tuple[str, ...]
    knopf: str
    ziel: str
    hinweis: str


# ── Ablauf ───────────────────────────────────────────────────────────────────
def beantrage(konto: CustomUser, adresse: str) -> None:
    """Merkt eine neue Adresse vor. Die bisherige gilt weiter, bis die neue bestätigt ist."""
    konto.neue_email = '' if adresse.lower() == konto.email.lower() else adresse
    konto.save(update_fields=['neue_email'])


def verschicke_link(request: HttpRequest, konto: CustomUser) -> bool:
    """Schickt eine Nachricht an die vorgemerkte Adresse; ``False``, wenn das misslingt."""
    adresse = konto.neue_email
    if not _im_rahmen(adresse):
        logger.warning('Zu viele Bestätigungen an dieselbe Adresse, keine weitere verschickt.')
        return True
    inhaber = CustomUser.objects.filter(email__iexact=adresse).exclude(pk=konto.pk).first()
    nachricht = _schon_vergeben(request, inhaber) if inhaber else _bitte(request, konto)
    return _sende(adresse, nachricht)


def bestaetige(request: HttpRequest, konto: CustomUser) -> bool:
    """Übernimmt die vorgemerkte Adresse; ``False``, wenn ein anderes Konto schneller war."""
    bisher = konto.email
    try:
        with transaction.atomic():
            konto.email, konto.neue_email = konto.neue_email, ''
            konto.save(update_fields=['email', 'neue_email'])
    except IntegrityError:
        return False
    if bisher:
        _sende(bisher, _adresse_geaendert(request, konto))
    return True


def raeume_auf() -> None:
    """Löscht Registrierungen, die niemand bestätigt hat, und gibt ihre Benutzernamen frei."""
    CustomUser.objects.filter(
        email='', last_login=None, registriert_am__lt=timezone.now() - AUFBEWAHRUNG
    ).exclude(neue_email='').delete()


# ── Nachrichten ──────────────────────────────────────────────────────────────
# Angaben aus dem Formular stehen hier bewusst nicht. Sonst ließe sich eigener Text im Namen
# des Portals an fremde Adressen verschicken.
def _bitte(request: HttpRequest, konto: CustomUser) -> Nachricht:
    ziel = reverse('bestaetigen', args=[konto.pk, links.make_token(konto)])
    tage = settings.PASSWORD_RESET_TIMEOUT // 86_400
    return Nachricht(
        betreff='Bitte bestätigen Sie Ihre E-Mail-Adresse',
        absaetze=(
            (
                f'diese Adresse wurde beim {settings.PORTAL_NAME} angegeben. Mit einem Klick '
                'bestätigen Sie, dass sie Ihnen gehört.'
            ),
        ),
        knopf='E-Mail-Adresse bestätigen',
        ziel=request.build_absolute_uri(ziel),
        hinweis=f'Der Link gilt {tage} Tage. Haben Sie die Adresse nicht selbst angegeben, '
        'müssen Sie nichts tun.',
    )


def _schon_vergeben(request: HttpRequest, inhaber: CustomUser) -> Nachricht:
    return Nachricht(
        betreff='Sie haben bereits ein Konto',
        absaetze=(
            (
                f'diese Adresse wurde gerade beim {settings.PORTAL_NAME} für ein anderes Konto '
                'angegeben. Sie gehört aber schon zu Ihrem Konto.'
            ),
            f'Ihr Benutzername lautet: {inhaber.username}',
        ),
        knopf='Zur Anmeldung',
        ziel=request.build_absolute_uri(reverse('login')),
        hinweis='Waren Sie das nicht selbst, müssen Sie nichts tun. Ihr Konto ist unverändert.',
    )


def _adresse_geaendert(request: HttpRequest, konto: CustomUser) -> Nachricht:
    return Nachricht(
        betreff='Ihre E-Mail-Adresse wurde geändert',
        absaetze=(
            (
                f'für Ihr Konto „{konto.username}“ beim {settings.PORTAL_NAME} gilt ab jetzt eine '
                'andere E-Mail-Adresse. An diese hier schreiben wir nicht mehr.'
            ),
        ),
        knopf='Profil öffnen',
        ziel=request.build_absolute_uri(reverse('profil')),
        hinweis='Waren Sie das nicht selbst, ändern Sie bitte sofort Ihr Passwort und wenden '
        'Sie sich an die Administration.',
    )


def _im_rahmen(adresse: str) -> bool:
    schluessel = f'bestaetigung-{sha256(adresse.lower().encode()).hexdigest()}'
    cache.add(schluessel, 0, timeout=3600)
    return cache.incr(schluessel) <= HOECHSTENS_JE_STUNDE


def _sende(adresse: str, nachricht: Nachricht) -> bool:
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
