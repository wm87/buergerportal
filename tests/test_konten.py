"""Anmeldung, Registrierung, Profil und Freischaltung."""

import pytest
from django.contrib.admin.sites import site
from django.contrib.auth import SESSION_KEY
from django.urls import reverse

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


def test_buergerkonto_ist_sofort_aktiv(client):
    response = client.post(reverse('register_buerger'), KONTO | {'datenschutz': 'on'})
    assert response.url == reverse('portal:dashboard')
    user = CustomUser.objects.get(username='erika')
    assert (user.rolle, user.verifiziert, user.get_full_name()) == ('buerger', True, 'Erika Muster')
    assert client.session[SESSION_KEY] == str(user.pk)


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


@pytest.mark.parametrize('adresse', ['register_buerger', 'register_amtstraeger'])
def test_registrierung_verraet_keine_vorhandenen_adressen(client, buerger, adresse):
    antworten = []
    for name, email in (('erika', 'MAX@example.org'), ('frida', 'frei@example.org')):
        daten = KONTO | DIENST | {'datenschutz': 'on', 'username': name, 'email': email}
        antwort = client.post(reverse(adresse), daten)
        client.logout()
        antworten.append((antwort.status_code, antwort.url))
    assert antworten[0] == antworten[1]
    assert CustomUser.objects.filter(username__in=['erika', 'frida']).count() == 2


def test_administration_findet_mehrfach_verwendete_adressen(client, admin_user, buerger, nachbarin):
    zweites = CustomUser.objects.create_user('max2', email='MAX@example.org')
    client.force_login(admin_user)
    liste = reverse('admin:accounts_customuser_changelist')
    gefunden = client.get(liste, {'adresse': 'mehrfach'}).context['cl'].queryset
    assert set(gefunden) == {buerger, zweites}
    assert nachbarin in client.get(liste).context['cl'].queryset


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


def test_amtstraeger_erst_nach_freigabe(client, rf, admin_user):
    assert 'behoerde' in client.post(reverse('register_amtstraeger'), KONTO).context['form'].errors
    client.post(reverse('register_amtstraeger'), KONTO | DIENST)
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


def test_profil_speichern_haelt_namen_synchron(als, buerger, nachbarin):
    client = als(buerger)
    daten = {'vorname': 'Moritz', 'nachname': 'Müller', 'email': 'moritz@example.org'}
    assert client.post(reverse('profil'), daten).status_code == 302
    buerger.refresh_from_db()
    assert (buerger.first_name, buerger.display_name) == ('Moritz', 'Moritz Müller')

    ohne_namen = client.post(reverse('profil'), daten | {'vorname': '', 'nachname': ''})
    assert {'vorname', 'nachname'} <= ohne_namen.context['form'].errors.keys()

    # Auch hier darf die Antwort nicht verraten, dass es das andere Konto gibt.
    assert client.post(reverse('profil'), daten | {'email': nachbarin.email}).status_code == 302


def test_passwort_aendern(client, buerger):
    buerger.set_password(PASSWORT)
    buerger.save()
    anmelden(client, 'max')
    neu = 'Ahorn-Laterne-77'
    daten = {'old_password': PASSWORT, 'new_password1': neu, 'new_password2': neu}
    assert client.post(reverse('passwort_aendern'), daten).url == reverse('profil')
    buerger.refresh_from_db()
    assert buerger.check_password(neu)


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
