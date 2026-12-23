from collections.abc import Callable
from io import BytesIO
from typing import Any

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from accounts.models import CustomUser
from portal import services
from portal.models import Antrag

Rolle = CustomUser.Rolle


@pytest.fixture(autouse=True)
def _leerer_zwischenspeicher() -> None:
    cache.clear()


@pytest.fixture
def buerger(db: None) -> CustomUser:
    return CustomUser.objects.create_user(
        'max', email='max@example.org', vorname='Max', nachname='Müller', verifiziert=True
    )


@pytest.fixture
def nachbarin(db: None) -> CustomUser:
    return CustomUser.objects.create_user('anna', email='anna@example.org', verifiziert=True)


@pytest.fixture
def amt(db: None) -> CustomUser:
    return CustomUser.objects.create_user(
        'fischer', rolle=Rolle.AMTSTRAEGER, verifiziert=True, abteilung='Bauamt'
    )


@pytest.fixture
def unverifiziert(db: None) -> CustomUser:
    return CustomUser.objects.create_user('neu', rolle=Rolle.AMTSTRAEGER, verifiziert=False)


@pytest.fixture
def als() -> Callable[[CustomUser], Client]:
    """Liefert einen Client mit angemeldeter Person."""

    def anmelden(user: CustomUser) -> Client:
        client = Client()
        client.force_login(user)
        return client

    return anmelden


@pytest.fixture
def antrag_neu(buerger: CustomUser) -> Callable[..., Antrag]:
    """Erzeugt Anliegen samt Ablauf; Angaben lassen sich überschreiben."""

    def erzeuge(**angaben: Any) -> Antrag:
        ersteller = angaben.pop('ersteller', buerger)
        werte = {'titel': 'Schlagloch Hauptstraße', 'beschreibung': 'Tiefes Loch.', **angaben}
        return services.reiche_ein(Antrag(**werte), ersteller)

    return erzeuge


@pytest.fixture
def antrag(antrag_neu: Callable[..., Antrag]) -> Antrag:
    return antrag_neu()


@pytest.fixture
def bilddatei() -> Callable[..., SimpleUploadedFile]:
    def erzeuge(
        bildformat: str = 'JPEG', groesse: tuple[int, int] = (40, 30), **optionen: Any
    ) -> SimpleUploadedFile:
        puffer = BytesIO()
        Image.new('RGB', groesse, 'steelblue').save(puffer, bildformat, **optionen)
        return SimpleUploadedFile('Mein Foto.jpg', puffer.getvalue(), 'image/jpeg')

    return erzeuge
