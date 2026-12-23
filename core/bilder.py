"""Prüfung und Bereinigung hochgeladener Bilder."""

import uuid
from io import BytesIO

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.template.defaultfilters import filesizeformat
from PIL import Image, ImageOps, UnidentifiedImageError

ERLAUBTE_FORMATE = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}
# JPEG mit weiteren eingebetteten Bildern, wie es viele Smartphones speichern
MEHRFACH_JPEG = 'MPO'


def bereinige_bild(upload: UploadedFile) -> ContentFile[bytes]:
    """Kodiert ein Bild neu und entfernt dabei alle Metadaten.

    Fotos vom Smartphone enthalten oft GPS-Koordinaten und Gerätedaten, die in
    einem öffentlichen Portal nichts zu suchen haben. Das Neukodieren verwirft
    außerdem angehängte Fremddaten. Der Dateiname wird zufällig vergeben.
    """
    if upload.size is None or upload.size > settings.UPLOAD_BILD_MAX_BYTES:
        grenze = filesizeformat(settings.UPLOAD_BILD_MAX_BYTES)
        raise ValidationError(f'Das Bild darf höchstens {grenze} groß sein.', code='zu_gross')

    try:
        upload.seek(0)
        with Image.open(upload, formats=list(ERLAUBTE_FORMATE)) as original:
            bildformat = original.format or ''
            if bildformat == MEHRFACH_JPEG:
                bildformat = 'JPEG'
            if original.width * original.height > settings.UPLOAD_BILD_MAX_PIXEL:
                raise ValidationError('Die Auflösung des Bildes ist zu hoch.', code='zu_gross')
            bild = ImageOps.exif_transpose(original)
            bild.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValidationError(
            'Bitte laden Sie ein gültiges Bild als JPG, PNG oder WebP hoch.', code='ungueltig'
        ) from exc

    bild.info = {}
    puffer = BytesIO()
    if bildformat == 'PNG':
        bild.save(puffer, format=bildformat, optimize=True)
    else:
        bild.save(puffer, format=bildformat, quality=88)
    return ContentFile(puffer.getvalue(), name=f'{uuid.uuid4().hex}.{ERLAUBTE_FORMATE[bildformat]}')
