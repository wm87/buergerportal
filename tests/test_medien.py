"""Hochladen, Bereinigen und geschützte Auslieferung von Bildern."""

from io import BytesIO

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from core.bilder import bereinige_bild
from portal.models import Antrag

GPS_IFD, HERSTELLER = 0x8825, 0x010F


def lies(response):
    """Liest die Antwort vollständig; erst danach gibt der Testclient die Datei frei."""
    assert response.status_code == 200
    return b''.join(response.streaming_content)


def test_metadaten_werden_entfernt(bilddatei):
    exif = Image.Exif()
    exif[HERSTELLER] = 'Testkamera'
    exif.get_ifd(GPS_IFD)[1] = 'N'
    upload = bilddatei(exif=exif)
    assert b'Testkamera' in upload.read()

    sauber = bereinige_bild(upload)
    inhalt = sauber.read()
    assert b'Testkamera' not in inhalt
    assert not Image.open(BytesIO(inhalt)).getexif()
    assert 'Foto' not in sauber.name


@pytest.mark.parametrize(
    ('bildformat', 'endung'), [('PNG', 'png'), ('WEBP', 'webp'), ('JPEG', 'jpg')]
)
def test_erlaubte_formate_behalten_ihr_format(bilddatei, bildformat, endung):
    sauber = bereinige_bild(bilddatei(bildformat))
    assert sauber.name.endswith(f'.{endung}')
    assert Image.open(sauber).format == bildformat


def test_smartphone_foto_mit_mehreren_bildern():
    """Pillow meldet solche JPEG-Dateien als eigenes Format MPO."""
    puffer = BytesIO()
    zweites = Image.new('RGB', (40, 30), 'white')
    Image.new('RGB', (40, 30), 'steelblue').save(
        puffer, 'MPO', save_all=True, append_images=[zweites]
    )
    sauber = bereinige_bild(SimpleUploadedFile('IMG_1.jpg', puffer.getvalue(), 'image/jpeg'))
    assert sauber.name.endswith('.jpg')
    assert Image.open(sauber).format == 'JPEG'


def test_unzulaessige_uploads(bilddatei, settings):
    for upload in (bilddatei('GIF'), SimpleUploadedFile('x.jpg', b'<script>alert(1)</script>')):
        with pytest.raises(ValidationError, match='gültiges Bild'):
            bereinige_bild(upload)
    settings.UPLOAD_BILD_MAX_PIXEL = 100
    with pytest.raises(ValidationError, match='Auflösung'):
        bereinige_bild(bilddatei())
    settings.UPLOAD_BILD_MAX_BYTES = 10
    with pytest.raises(ValidationError, match='höchstens'):
        bereinige_bild(bilddatei())


@pytest.fixture
def mit_bild(als, buerger, bilddatei):
    def erzeuge(**extra):
        daten = {
            'titel': 'Anliegen mit einem Foto',
            'beschreibung': 'Eine ausreichend lange Beschreibung.',
            'kategorie': 'mangel',
            'prioritaet': 'mittel',
            'bild': bilddatei(),
            **extra,
        }
        als(buerger).post(reverse('portal:antrag_erstellen'), daten)
        return Antrag.objects.latest('pk')

    return erzeuge


def test_oeffentliches_foto_ist_fuer_alle_abrufbar(client, mit_bild):
    response = client.get(mit_bild(oeffentlich='on').bild.url)
    assert lies(response).startswith(b'\xff\xd8')
    assert response.headers['Content-Type'] == 'image/jpeg'
    assert 'sandbox' in response.headers['Content-Security-Policy']
    assert response.headers['X-Content-Type-Options'] == 'nosniff'


def test_internes_foto_bleibt_geschuetzt(client, als, amt, nachbarin, mit_bild):
    url = mit_bild().bild.url
    assert client.get(url).status_code == 404
    assert als(nachbarin).get(url).status_code == 404
    assert lies(als(amt).get(url))


def test_foto_ersetzen_und_entfernen(als, buerger, mit_bild):
    antrag = mit_bild()
    daten = {
        'titel': antrag.titel,
        'beschreibung': antrag.beschreibung,
        'kategorie': antrag.kategorie,
        'prioritaet': antrag.prioritaet,
    }
    ziel = reverse('portal:antrag_bearbeiten', args=[antrag.pk])
    als(buerger).post(ziel, daten)
    antrag.refresh_from_db()
    assert antrag.bild
    als(buerger).post(ziel, daten | {'bild-clear': 'on'})
    antrag.refresh_from_db()
    assert not antrag.bild


def test_profilbild_nur_fuer_die_person_und_verwaltung(
    client, als, buerger, nachbarin, amt, bilddatei
):
    daten = {'vorname': 'Max', 'nachname': 'Müller', 'email': buerger.email}
    daten['profilbild'] = bilddatei('PNG')
    als(buerger).post(reverse('profil'), daten)
    buerger.refresh_from_db()
    url = buerger.profilbild.url
    assert client.get(url).status_code == als(nachbarin).get(url).status_code == 404
    for person in (buerger, amt):
        assert lies(als(person).get(url)).startswith(b'\x89PNG')


@pytest.mark.django_db
@pytest.mark.parametrize('pfad', ['antraege/fehlt.jpg', 'geheim.txt', '../config/env.py'])
def test_unbekannte_pfade(client, pfad):
    assert client.get(f'/media/{pfad}').status_code == 404
