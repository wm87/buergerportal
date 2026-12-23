from datetime import date
from typing import Any

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.core.validators import MinLengthValidator
from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import CustomUser
from core.bilder import bereinige_bild
from core.formulare import GestaltungMixin

from . import geo
from .models import Antrag, Entscheidung, Kommentar


def _verwaltungskonten() -> QuerySet[CustomUser]:
    rollen = [CustomUser.Rolle.AMTSTRAEGER, CustomUser.Rolle.ADMIN]
    return CustomUser.objects.filter(rolle__in=rollen, verifiziert=True, is_active=True).order_by(
        'last_name', 'first_name'
    )


class PersonenFeld(forms.ModelChoiceField):
    def label_from_instance(self, obj: CustomUser) -> str:
        return f'{obj.display_name} · {obj.abteilung}' if obj.abteilung else obj.display_name


class DatumsFeld(forms.DateInput):
    """Natives Datumsfeld; Browser erwarten den Wert im ISO-Format."""

    input_type = 'date'

    def __init__(self) -> None:
        super().__init__(format='%Y-%m-%d')


class BildInput(forms.ClearableFileInput):
    template_name = 'components/bild_input.html'


class AntragForm(GestaltungMixin, forms.ModelForm):
    titel = forms.CharField(
        max_length=300,
        validators=[MinLengthValidator(10)],
        help_text='Kurz und prägnant, mindestens 10 Zeichen',
    )
    beschreibung = forms.CharField(
        label='Ausführliche Beschreibung',
        max_length=20_000,
        validators=[MinLengthValidator(30)],
        help_text='Mindestens 30 Zeichen; je genauer, desto schneller die Bearbeitung',
        widget=forms.Textarea({'rows': 7}),
    )

    class Meta:
        model = Antrag
        fields = [
            'titel',
            'kategorie',
            'beschreibung',
            'standort',
            'breitengrad',
            'laengengrad',
            'bild',
            'prioritaet',
            'oeffentlich',
        ]
        labels = {'standort': 'Ort oder Adresse'}
        widgets = {
            'standort': forms.TextInput(
                {'placeholder': 'z. B. Karl-Heine-Straße 40 oder Spielplatz im Rabet'}
            ),
            'breitengrad': forms.HiddenInput(),
            'laengengrad': forms.HiddenInput(),
            'bild': BildInput(),
        }

    def clean(self) -> dict[str, Any]:
        daten = super().clean() or self.cleaned_data
        breite, laenge = daten.get('breitengrad'), daten.get('laengengrad')
        if breite is None or laenge is None:
            daten['breitengrad'] = daten['laengengrad'] = None
        elif not geo.stadtbezirk(breite, laenge):
            self.add_error('standort', 'Bitte markieren Sie auf der Karte einen Ort in Leipzig.')
        return daten

    def clean_bild(self) -> Any:
        bild = self.cleaned_data.get('bild')
        return bereinige_bild(bild) if isinstance(bild, UploadedFile) else bild


class KommentarForm(GestaltungMixin, forms.ModelForm):
    class Meta:
        model = Kommentar
        fields = ['text']
        labels = {'text': 'Kommentar hinzufügen'}
        widgets = {'text': forms.Textarea({'rows': 3})}


class EntscheidungForm(GestaltungMixin, forms.ModelForm):
    kompakt = True

    class Meta:
        model = Entscheidung
        fields = ['ergebnis', 'begruendung', 'massnahmen', 'frist', 'rechtsmittel']
        labels = {'frist': 'Umsetzungsfrist', 'rechtsmittel': 'Rechtsmittelbelehrung'}
        help_texts = {'rechtsmittel': ''}
        widgets = {
            'begruendung': forms.Textarea({'rows': 5}),
            'massnahmen': forms.Textarea({'rows': 4}),
            'rechtsmittel': forms.Textarea({'rows': 3}),
            'frist': DatumsFeld(),
        }


class WorkflowSchrittForm(GestaltungMixin, forms.Form):
    kompakt = True

    bearbeiter = PersonenFeld(
        queryset=CustomUser.objects.none(), required=False, empty_label='Ich selbst'
    )
    deadline = forms.DateField(
        label='Frist anpassen',
        required=False,
        widget=DatumsFeld(),
        help_text='Leer lassen, um die bisherige Frist zu behalten',
    )
    notiz = forms.CharField(
        label='Abschlussnotiz',
        required=False,
        widget=forms.Textarea({'rows': 2}),
        help_text='Bei öffentlichen Anliegen für alle sichtbar',
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields['bearbeiter'].queryset = _verwaltungskonten()  # type: ignore[attr-defined]


class VorgangForm(GestaltungMixin, forms.Form):
    """Angaben der Verwaltung. Den Status bestimmt der Ablauf, nicht dieses Formular."""

    kompakt = True

    stand = forms.CharField(widget=forms.HiddenInput)
    prioritaet = forms.ChoiceField(label='Priorität', choices=Antrag.Prioritaet.choices)
    zugewiesen_an = PersonenFeld(queryset=CustomUser.objects.none(), required=False)
    abstimmung_ende = forms.DateField(
        label='Abstimmung bis',
        widget=DatumsFeld(),
        help_text='Spätere Fristen verschieben sich mit.',
    )
    zurueckgezogen = forms.BooleanField(
        label='Anliegen wurde zurückgezogen, Vorgang beenden', required=False
    )

    def __init__(self, *args: Any, antrag: Antrag, **kwargs: Any) -> None:
        angaben = ('prioritaet', 'zugewiesen_an', 'abstimmung_ende')
        kwargs['initial'] = {feld: getattr(antrag, feld) for feld in angaben} | {
            'stand': antrag.aktualisiert_am.isoformat()
        }
        super().__init__(*args, **kwargs)
        if not antrag.abstimmung_offen:
            del self.fields['abstimmung_ende']
        if antrag.status not in Antrag.OFFEN:
            del self.fields['zurueckgezogen']
        self.fields['zugewiesen_an'].queryset = _verwaltungskonten()  # type: ignore[attr-defined]

    def clean_abstimmung_ende(self) -> date:
        ende: date = self.cleaned_data['abstimmung_ende']
        if ende < timezone.localdate():
            raise forms.ValidationError('Das Ende darf nicht in der Vergangenheit liegen.')
        return ende
