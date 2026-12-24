"""Neues Passwort per E-Mail.

Eine Nachricht geht in jedem Fall hinaus, auch wenn es zu der Adresse kein Konto gibt. So
verraten weder die Antwort noch ihre Dauer, wer hier registriert ist, und wer sich in der
Adresse geirrt hat, wartet nicht vergeblich.
"""

from datetime import timedelta

from axes.utils import reset as hebe_sperre_auf
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.http import HttpRequest
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import base36_to_int, urlsafe_base64_encode

from .models import CustomUser
from .post import Nachricht, verschicke, verschicke_auf_anfrage

GUELTIG = timedelta(hours=1)


class _Links(PasswordResetTokenGenerator):
    """Verfällt nach einer Stunde, nach jeder Anmeldung und mit jedem neuen Passwort."""

    key_salt = 'accounts.passwort'

    def check_token(self, user: CustomUser | None, token: str | None) -> bool:
        if not (token and super().check_token(user, token)):
            return False
        ausgestellt = base36_to_int(token.split('-')[0])
        return self._num_seconds(self._now()) - ausgestellt <= GUELTIG.total_seconds()


links = _Links()


def verschicke_link(request: HttpRequest, adresse: str) -> bool:
    """Beantwortet die Bitte um ein neues Passwort; ``False``, wenn der Versand scheitert."""
    konto = CustomUser.objects.filter(email__iexact=adresse, is_active=True).first()
    if konto and konto.has_usable_password():
        # An die hinterlegte Adresse: Die eingetippte kann ihr nur ähnlich sehen (ı statt i).
        return verschicke_auf_anfrage(konto.email, _neues_passwort(request, konto))
    return verschicke_auf_anfrage(adresse, _kein_konto(request))


def nach_aenderung(request: HttpRequest, konto: CustomUser) -> None:
    """Hebt eine Anmeldesperre auf und meldet die Änderung an die hinterlegte Adresse."""
    hebe_sperre_auf(username=konto.username)
    if konto.email:
        verschicke(konto.email, _geaendert(request, konto))


# ── Nachrichten ──────────────────────────────────────────────────────────────
def _neues_passwort(request: HttpRequest, konto: CustomUser) -> Nachricht:
    kennung = urlsafe_base64_encode(force_bytes(konto.pk))
    ziel = reverse('passwort_neu', args=[kennung, links.make_token(konto)])
    return Nachricht(
        betreff='Neues Passwort festlegen',
        absaetze=(
            f'für Ihr Konto beim {settings.PORTAL_NAME} wurde ein neues Passwort angefordert.',
            f'Ihr Benutzername lautet: {konto.username}',
        ),
        knopf='Neues Passwort festlegen',
        ziel=request.build_absolute_uri(ziel),
        hinweis='Der Link gilt eine Stunde. Waren Sie das nicht selbst, müssen Sie nichts tun. '
        'Ihr Passwort bleibt unverändert.',
    )


def _kein_konto(request: HttpRequest) -> Nachricht:
    text = (
        f'für diese Adresse wurde beim {settings.PORTAL_NAME} ein neues Passwort angefordert. '
        'Es gibt dazu aber kein aktives Konto. Vielleicht haben Sie sich mit einer anderen '
        'Adresse registriert oder die Registrierung noch nicht bestätigt.'
    )
    return Nachricht(
        betreff='Kein Konto zu dieser E-Mail-Adresse',
        absaetze=(text,),
        knopf='Zum Portal',
        ziel=request.build_absolute_uri(reverse('home')),
        hinweis='Waren Sie das nicht selbst, müssen Sie nichts tun.',
    )


def _geaendert(request: HttpRequest, konto: CustomUser) -> Nachricht:
    text = (
        f'das Passwort für Ihr Konto „{konto.username}“ beim {settings.PORTAL_NAME} wurde '
        'gerade geändert. Alle anderen Anmeldungen sind damit beendet.'
    )
    return Nachricht(
        betreff='Ihr Passwort wurde geändert',
        absaetze=(text,),
        knopf='Zur Anmeldung',
        ziel=request.build_absolute_uri(reverse('login')),
        hinweis='Waren Sie das nicht selbst, legen Sie bitte sofort über „Passwort vergessen“ '
        'ein neues fest und wenden Sie sich an die Administration.',
    )
