"""Anmeldung, Registrierung, Profil und Freischaltung."""

import re
from datetime import datetime, timedelta

import pytest
from django.contrib.admin.sites import site
from django.contrib.auth import SESSION_KEY
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts import passwort
from accounts.forms import BuergerRegistrierungForm
from accounts.models import CustomUser

PASSWORT = 'Kastanie-Brunnen-42'
KONTO = {
    'username': 'erika',
    'email': 'erika@example.org',
    'vorname': 'Erika',
    'nachname': 'Muster',
    'password1': PASSWORT,
    'password2': PASSWORT,
}
DIENST = {
    'behoerde': 'Stadt Musterhausen',
    'abteilung': 'Bauamt',
    'dienstbezeichnung': 'Sachbearbeitung',
    'dienstausweis_nr': 'BA-2026-1',
}
pytestmark = pytest.mark.django_db


def anmelden(client, username, passwort=PASSWORT, **extra):
    return client.post(reverse('login'), {'username': username, 'password': passwort, **extra})


def registriere(client, adresse='register_buerger', **angaben):
    daten = KONTO | {'datenschutz': 'on'} | angaben
    return client.post(reverse(adresse), daten, follow=True)


def link_aus(mail):
    return re.search(r'http://testserver(/\S+)', mail.body)[1]


# ── Registrierung und Bestätigung ────────────────────────────────────────────
def test_registrierung_wird_erst_nach_bestaetigung_aktiv(client, mailoutbox):
    seite = registriere(client).content.decode()
    assert 'Bitte prüfen Sie Ihr Postfach' in seite
    assert 'erika@example.org' in seite
    konto = CustomUser.objects.get(username='erika')
    assert (konto.rolle, konto.verifiziert, konto.get_full_name()) == (
        'buerger',
        True,
        'Erika Muster',
    )
    assert (konto.email, konto.neue_email) == ('', 'erika@example.org')
    assert anmelden(client, 'erika').url == reverse('bestaetigung')
    assert SESSION_KEY not in client.session

    (mail,) = mailoutbox
    assert (mail.to, mail.subject) == (
        ['erika@example.org'],
        'Bitte bestätigen Sie Ihre E-Mail-Adresse',
    )
    link = link_aus(mail)
    assert 'erika' not in link
    assert link in mail.alternatives[0].content
    # Aufrufen allein bestätigt nichts, denn Virenscanner öffnen Links vorab.
    assert 'Ja, das ist meine Adresse' in client.get(link).content.decode()
    assert anmelden(client, 'erika').url == reverse('bestaetigung')
    assert client.post(link).url == reverse('login')
    konto.refresh_from_db()
    assert (konto.email, konto.neue_email) == ('erika@example.org', '')
    assert anmelden(client, 'erika').url == reverse('portal:dashboard')
    assert client.get(link).status_code == client.post(link).status_code == 410
    assert len(mailoutbox) == 1


def test_registrierung_verraet_vorhandene_adressen_nur_per_mail(client, buerger, mailoutbox):
    """Weder die Antwort noch ein zweiter Versuch mit demselben Namen macht einen Unterschied."""
    antworten = []
    for name, email in (('erika', 'MAX@example.org'), ('frida', 'frei@example.org')):
        for _ in range(2):
            client.logout()
            antwort = registriere(client, username=name, email=email)
            seite = re.sub(r'value="[^"]*"', '', antwort.content.decode())
            antworten.append(seite.replace(email, '…').replace(name, '…'))
    assert antworten[0] == antworten[2]
    assert antworten[1] == antworten[3]
    assert 'Benutzername' in antworten[1]
    vergeben, frei = mailoutbox
    # An die hinterlegte Schreibweise, nicht an die eingetippte
    assert (vergeben.to, vergeben.subject) == (['max@example.org'], 'Sie haben bereits ein Konto')
    assert 'Ihr Benutzername lautet: max' in vergeben.body
    assert reverse('login') in vergeben.body
    assert frei.subject == 'Bitte bestätigen Sie Ihre E-Mail-Adresse'


def test_mails_enthalten_keine_angaben_aus_dem_formular(client, mailoutbox):
    """Sonst ließe sich eigener Text im Namen des Portals an Fremde verschicken."""
    registriere(client, username='gewinn.example', vorname='Sie haben gewonnen')
    inhalt = mailoutbox[0].body + mailoutbox[0].alternatives[0].content
    assert 'gewinn' not in inhalt.lower().replace('gewonnen', 'gewinn')


def test_wer_zuerst_bestaetigt_bekommt_die_adresse(client, mailoutbox):
    for name in ('erste', 'zweite'):
        client.logout()
        registriere(client, username=name)
    links = [link_aus(mail) for mail in mailoutbox]
    assert client.post(links[1]).status_code == 302
    zu_spaet = client.post(links[0])
    assert zu_spaet.status_code == 409
    assert 'schon vergeben' in zu_spaet.content.decode()
    assert CustomUser.objects.get(email='erika@example.org').username == 'zweite'


def test_adresse_laesst_sich_berichtigen_und_mail_erneut_anfordern(client, mailoutbox):
    registriere(client, email='tipfehler@example.org')
    alter_link = link_aus(mailoutbox[0])
    ziel = reverse('bestaetigung')
    client.post(ziel, {'email': 'erika@example.org'})
    assert mailoutbox[1].to == ['erika@example.org']
    assert client.get(alter_link).status_code == 410
    assert client.get(link_aus(mailoutbox[1])).status_code == 200
    # Eine fremde Sitzung kommt an das Konto nicht heran.
    assert Client().get(ziel).url == reverse('login')


def test_hoechstens_fuenf_mails_je_adresse_und_stunde(client, mailoutbox):
    registriere(client)
    for _ in range(7):
        antwort = client.post(reverse('bestaetigung'), {'email': 'Erika@example.org'}, follow=True)
    assert 'unterwegs' in antwort.content.decode()
    assert len(mailoutbox) == 5


def test_ausfall_des_mailservers_wird_erklaert(client, monkeypatch, mailoutbox):
    def ausfall(_mail):
        raise ConnectionRefusedError

    with monkeypatch.context() as ohne_server:
        ohne_server.setattr('django.core.mail.EmailMultiAlternatives.send', ausfall)
        assert 'ließ sich gerade nicht verschicken' in registriere(client).content.decode()
    anmelden(client, 'erika')
    client.post(reverse('bestaetigung'), {'email': 'erika@example.org'})
    assert len(mailoutbox) == 1


def test_abgelaufener_link(client, mailoutbox, settings):
    registriere(client)
    settings.PASSWORD_RESET_TIMEOUT = -1
    antwort = client.post(link_aus(mailoutbox[0]))
    assert antwort.status_code == 410
    assert 'gilt nicht mehr' in antwort.content.decode()


def test_unbestaetigte_registrierungen_werden_geloescht(client, buerger):
    alt = timezone.now() - timedelta(days=8)
    CustomUser.objects.create_user('verlassen', neue_email='weg@example.org')
    CustomUser.objects.create_user('frisch', neue_email='neu@example.org')
    CustomUser.objects.create_user('ohne-adresse')
    CustomUser.objects.exclude(username='frisch').update(registriert_am=alt)
    CustomUser.objects.filter(pk=buerger.pk).update(neue_email='umzug@example.org')
    anmelden(client, 'niemand')
    namen = set(CustomUser.objects.values_list('username', flat=True))
    assert namen == {'max', 'frisch', 'ohne-adresse'}


@pytest.mark.parametrize(
    ('aenderung', 'feld'),
    [
        ({'datenschutz': ''}, 'datenschutz'),
        ({'password1': 'kurz', 'password2': 'kurz'}, 'password2'),
    ],
)
def test_registrierung_lehnt_ab(client, buerger, aenderung, feld):
    daten = KONTO | {'datenschutz': 'on'} | aenderung
    response = client.post(reverse('register_buerger'), daten)
    assert feld in response.context['form'].errors
    assert not CustomUser.objects.filter(username='erika').exists()


def test_nur_gepruefte_dienstkonten_tragen_ein_kennzeichen(als, buerger, amt):
    assert 'freigeschaltet' not in als(buerger).get(reverse('profil')).content.decode()
    assert 'Dienstkonto freigeschaltet' in als(amt).get(reverse('profil')).content.decode()


def test_gleichzeitige_registrierung_ergibt_ein_konto(client, buerger, monkeypatch):
    """Zwischen Prüfung und Speichern belegt eine andere Anfrage den Benutzernamen."""
    pruefe = BuergerRegistrierungForm.is_valid

    def ueberholt(form):
        ergebnis = pruefe(form)
        CustomUser.objects.create_user(KONTO['username'])
        return ergebnis

    monkeypatch.setattr(BuergerRegistrierungForm, 'is_valid', ueberholt)
    antwort = client.post(reverse('register_buerger'), KONTO | {'datenschutz': 'on'})
    assert antwort.status_code == 200
    assert 'username' in antwort.context['form'].errors
    assert CustomUser.objects.filter(username=KONTO['username']).count() == 1


def test_rolle_laesst_sich_nicht_einschleusen(client):
    extra = {'datenschutz': 'on', 'rolle': 'admin', 'is_staff': 'on', 'is_superuser': 'on'}
    client.post(reverse('register_buerger'), KONTO | extra)
    user = CustomUser.objects.get(username='erika')
    assert (user.rolle, user.is_staff, user.is_superuser) == ('buerger', False, False)


def test_amtstraeger_erst_nach_freigabe(client, admin_user, mailoutbox):
    assert 'behoerde' in client.post(reverse('register_amtstraeger'), KONTO).context['form'].errors
    client.post(reverse('register_amtstraeger'), KONTO | DIENST)
    assert client.post(link_aus(mailoutbox[0]), follow=True).status_code == 200
    user = CustomUser.objects.get(username='erika')
    assert (user.verifiziert, user.dienstausweis_nr) == (False, 'BA-2026-1')

    response = anmelden(client, 'erika')
    assert 'noch nicht freigeschaltet' in response.content.decode()
    assert SESSION_KEY not in client.session

    client.force_login(admin_user)
    client.post(
        reverse('admin:accounts_customuser_changelist'),
        {'action': 'verifizieren', '_selected_action': [user.pk]},
    )
    client.logout()
    assert anmelden(client, 'erika').url == reverse('portal:dashboard')


def test_angemeldete_sehen_keine_registrierung(als, buerger):
    for name in ('register_buerger', 'register_amtstraeger', 'login'):
        assert als(buerger).get(reverse(name)).status_code == 302


def test_abmelden_nur_per_post(als, buerger):
    client = als(buerger)
    assert client.get(reverse('logout')).status_code == 405
    assert SESSION_KEY in client.session
    assert client.post(reverse('logout')).url == reverse('home')
    assert SESSION_KEY not in client.session


def test_login_leitet_nicht_auf_fremde_seiten(client, buerger):
    buerger.set_password(PASSWORT)
    buerger.save()
    assert anmelden(client, 'max', next='https://boese.example/').url == reverse('portal:dashboard')


def test_sperre_nach_fuenf_fehlversuchen(client, buerger, settings):
    settings.AXES_ENABLED = True
    buerger.set_password(PASSWORT)
    buerger.save()
    antworten = [anmelden(client, 'max', 'falsch').status_code for _ in range(5)]
    assert antworten == [200, 200, 200, 200, 429]
    gesperrt = anmelden(client, 'max')
    assert gesperrt.status_code == 429
    assert 'vorübergehend gesperrt' in gesperrt.content.decode()


def test_sperre_unterscheidet_besucher_hinter_dem_proxy(client, buerger, settings):
    """Sonst könnte jede Person jedes Konto für alle sperren."""
    settings.AXES_ENABLED = True
    settings.PROXY_ANZAHL = 1
    buerger.set_password(PASSWORT)
    buerger.save()
    fremd, eigen = ({'headers': {'x-forwarded-for': ip}} for ip in ('203.0.113.7', '198.51.100.4'))
    daten = {'username': 'max', 'password': 'falsch'}
    for _ in range(5):
        antwort = client.post(reverse('login'), daten, **fremd)
    assert antwort.status_code == 429
    antwort = client.post(reverse('login'), daten | {'password': PASSWORT}, **eigen)
    assert antwort.status_code == 302


def test_profil_speichern_haelt_namen_synchron(als, buerger):
    client = als(buerger)
    daten = {'vorname': 'Moritz', 'nachname': 'Müller', 'email': 'heimlich@example.org'}
    assert client.post(reverse('profil'), daten).status_code == 302
    buerger.refresh_from_db()
    assert (buerger.first_name, buerger.display_name) == ('Moritz', 'Moritz Müller')
    assert (buerger.email, buerger.neue_email) == ('max@example.org', '')

    ohne_namen = client.post(reverse('profil'), daten | {'vorname': '', 'nachname': ''})
    assert {'vorname', 'nachname'} <= ohne_namen.context['form'].errors.keys()


@pytest.fixture
def max_mit_passwort(client, buerger):
    buerger.set_password(PASSWORT)
    buerger.save()
    anmelden(client, 'max')
    return buerger


def test_neue_adresse_gilt_erst_nach_bestaetigung(client, max_mit_passwort, mailoutbox):
    konto, ziel = max_mit_passwort, reverse('email_aendern')
    daten = {'email': 'neu@example.org', 'passwort': PASSWORT}
    falsch = client.post(ziel, daten | {'passwort': 'geraten'})
    assert 'passwort' in falsch.context['form'].errors
    assert not mailoutbox

    assert client.post(ziel, daten).url == reverse('bestaetigung')
    konto.refresh_from_db()
    assert (konto.email, konto.neue_email) == ('max@example.org', 'neu@example.org')
    assert (
        'neu@example.org</span> ist noch nicht bestätigt'
        in client.get(reverse('profil')).content.decode()
    )
    assert client.post(link_aus(mailoutbox[0])).url == reverse('profil')
    konto.refresh_from_db()
    assert (konto.email, konto.neue_email) == ('neu@example.org', '')
    hinweis = mailoutbox[1]
    assert (hinweis.to, hinweis.subject) == (
        ['max@example.org'],
        'Ihre E-Mail-Adresse wurde geändert',
    )
    assert client.get(reverse('bestaetigung')).url == reverse('profil')
    assert client.post(ziel, daten).url == reverse('profil')


def test_offene_sitzung_genuegt_nicht_fuer_eine_andere_adresse(
    client, max_mit_passwort, mailoutbox
):
    """Beim erneuten Anfordern lässt sich die Adresse nicht unterschieben."""
    client.post(reverse('email_aendern'), {'email': 'neu@example.org', 'passwort': PASSWORT})
    client.post(reverse('bestaetigung'), {'email': 'angreifer@example.org'})
    assert [mail.to for mail in mailoutbox] == [['neu@example.org']] * 2
    client.post(reverse('bestaetigung'), {'abbrechen': '1'})
    max_mit_passwort.refresh_from_db()
    assert (max_mit_passwort.email, max_mit_passwort.neue_email) == ('max@example.org', '')
    assert client.get(link_aus(mailoutbox[0])).status_code == 410


def test_adressaenderung_verraet_vergebene_adressen_nicht(
    client, max_mit_passwort, nachbarin, mailoutbox
):
    daten = {'email': nachbarin.email, 'passwort': PASSWORT}
    seite = client.post(reverse('email_aendern'), daten, follow=True).content.decode()
    assert 'Bitte prüfen Sie Ihr Postfach' in seite
    assert (mailoutbox[0].to, mailoutbox[0].subject) == (
        ['anna@example.org'],
        'Sie haben bereits ein Konto',
    )


# ── Passwort ─────────────────────────────────────────────────────────────────
NEU = {'new_password1': 'Ahorn-Laterne-77', 'new_password2': 'Ahorn-Laterne-77'}


def fordere_an(client, adresse):
    return client.post(reverse('passwort_vergessen'), {'email': adresse}, follow=True)


def test_vergessenes_passwort_per_mail_ersetzen(client, max_mit_passwort, mailoutbox, settings):
    settings.AXES_ENABLED = True
    andere_sitzung = client
    client = Client()
    for _ in range(5):
        gesperrt = anmelden(client, 'max', 'falsch')
    assert reverse('passwort_vergessen') in gesperrt.content.decode()

    assert 'Bitte prüfen Sie Ihr Postfach' in fordere_an(client, 'MAX@example.org').content.decode()
    (mail,) = mailoutbox
    assert (mail.to, mail.subject) == (['max@example.org'], 'Neues Passwort festlegen')
    assert 'Ihr Benutzername lautet: max' in mail.body

    link = link_aus(mail)
    formular = client.get(link, follow=True)
    adresse = formular.redirect_chain[-1][0]
    assert link.split('/')[-2] not in adresse, 'Der Schlüssel darf nicht in der Adresse stehen'
    assert 'autocomplete="username"' in formular.content.decode()
    zu_kurz = client.post(adresse, {'new_password1': 'kurz', 'new_password2': 'kurz'})
    assert zu_kurz.context['form'].errors
    assert client.post(adresse, NEU).url == reverse('login')

    # Die Sperre ist aufgehoben, fremde Sitzungen sind beendet, der Link ist verbraucht.
    assert anmelden(client, 'max', NEU['new_password1']).status_code == 302
    assert andere_sitzung.get(reverse('profil')).status_code == 302
    verbraucht = Client().get(link)
    assert verbraucht.status_code == 410
    assert 'Neuen Link anfordern' in verbraucht.content.decode()
    assert (mailoutbox[1].to, mailoutbox[1].subject) == (
        ['max@example.org'],
        'Ihr Passwort wurde geändert',
    )


def test_antwort_auf_vergessenes_passwort_ist_immer_gleich(client, buerger, mailoutbox):
    """Auch ohne passendes Konto geht eine E-Mail hinaus, sonst verriete es die Dauer."""
    CustomUser.objects.create_user('gesperrt', email='gesperrt@example.org', is_active=False)
    CustomUser.objects.create_user('unbestaetigt', neue_email='offen@example.org')
    buerger.set_password(PASSWORT)
    buerger.save()
    adressen = [buerger.email, 'fremd@example.org', 'gesperrt@example.org', 'offen@example.org']
    seiten = {fordere_an(client, adresse).content for adresse in adressen}
    assert len(seiten) == 1
    assert [mail.to for mail in mailoutbox] == [[adresse] for adresse in adressen]
    assert [mail.subject for mail in mailoutbox] == [
        'Neues Passwort festlegen',
        *['Kein Konto zu dieser E-Mail-Adresse'] * 3,
    ]


def test_link_fuer_neues_passwort_gilt_eine_stunde(client, buerger, monkeypatch):
    schluessel = passwort.links.make_token(buerger)
    for minuten, gueltig in ((59, True), (61, False)):
        spaeter = datetime.now() + timedelta(minutes=minuten)  # noqa: DTZ005
        monkeypatch.setattr(passwort.links, '_now', lambda spaeter=spaeter: spaeter)
        assert passwort.links.check_token(buerger, schluessel) is gueltig
    assert not passwort.links.check_token(buerger, None)


def test_ausfall_des_mailservers_beim_passwort(client, buerger, monkeypatch):
    def ausfall(_mail):
        raise TimeoutError

    monkeypatch.setattr('django.core.mail.EmailMultiAlternatives.send', ausfall)
    assert (
        'ließ sich gerade nicht verschicken' in fordere_an(client, 'x@example.org').content.decode()
    )


def test_passwort_aendern(client, max_mit_passwort, mailoutbox):
    daten = {'old_password': PASSWORT, **NEU}
    assert client.post(reverse('passwort_aendern'), daten).url == reverse('profil')
    max_mit_passwort.refresh_from_db()
    assert max_mit_passwort.check_password(NEU['new_password1'])
    assert client.get(reverse('profil')).status_code == 200
    assert mailoutbox[0].subject == 'Ihr Passwort wurde geändert'


def test_anzeige_ohne_namen(db):
    user = CustomUser(username='gast')
    assert (user.initials, user.display_name, str(user)) == ('GA', 'gast', 'gast (Bürger/in)')
    assert CustomUser(username='x', vorname='Erika', nachname='Muster').initials == 'EM'


@pytest.mark.parametrize('model', [m for m in site._registry if m._meta.app_label != 'axes'])
def test_adminlisten_und_formulare_laden(client, admin_user, antrag, model):
    client.force_login(admin_user)
    basis = f'admin:{model._meta.app_label}_{model._meta.model_name}'
    assert client.get(reverse(f'{basis}_changelist')).status_code == 200
    # Was dem Ablauf unterliegt, entsteht nur im Portal.
    nur_portal = {'antrag', 'workflowschritt', 'entscheidung', 'abstimmung'}
    anlegen = 403 if model._meta.model_name in nur_portal else 200
    assert client.get(reverse(f'{basis}_add')).status_code == anlegen


def test_admin_aendert_den_status_nicht_am_ablauf_vorbei(client, admin_user, antrag):
    client.force_login(admin_user)
    seite = client.get(reverse('admin:portal_antrag_change', args=[antrag.pk])).content.decode()
    assert 'name="titel"' in seite
    for feld in ('status', 'abstimmung_aktiv'):
        assert f'name="{feld}"' not in seite
