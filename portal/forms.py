from django import forms

from .models import Antrag, Kommentar, Entscheidung, WorkflowSchritt


class AntragForm(forms.ModelForm):
    class Meta:
        model = Antrag
        fields = ['titel', 'kategorie', 'beschreibung', 'standort', 'bild', 'prioritaet', 'oeffentlich']
        widgets = {
            'titel': forms.TextInput(attrs={'placeholder': 'Kurz und prägnant beschreiben'}),
            'beschreibung': forms.Textarea(
                attrs={'rows': 6, 'placeholder': 'Detaillierte Beschreibung, Hintergründe, betroffene Personen…'}),
            'standort': forms.TextInput(attrs={'placeholder': 'z. B. Hauptstraße 12, 10115 Berlin'}),
        }

    def clean_titel(self):
        t = self.cleaned_data.get('titel', '')
        if len(t) < 10:
            raise forms.ValidationError('Mindestens 10 Zeichen erforderlich.')
        return t

    def clean_beschreibung(self):
        b = self.cleaned_data.get('beschreibung', '')
        if len(b) < 30:
            raise forms.ValidationError('Mindestens 30 Zeichen für eine aussagekräftige Beschreibung.')
        return b


class KommentarForm(forms.ModelForm):
    class Meta:
        model = Kommentar
        fields = ['text']
        widgets = {'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Ihr Kommentar…'})}
        labels = {'text': ''}


class EntscheidungForm(forms.ModelForm):
    class Meta:
        model = Entscheidung
        fields = ['ergebnis', 'begruendung', 'massnahmen', 'frist', 'rechtsmittel']
        widgets = {
            'begruendung': forms.Textarea(attrs={'rows': 5}),
            'massnahmen': forms.Textarea(attrs={'rows': 4}),
            'rechtsmittel': forms.Textarea(attrs={'rows': 3}),
            'frist': forms.DateInput(attrs={'type': 'date'}),
        }


class WorkflowSchrittForm(forms.ModelForm):
    class Meta:
        model = WorkflowSchritt
        fields = ['bearbeiter', 'notiz', 'deadline']
        widgets = {
            'notiz': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Notiz zu diesem Schritt…'}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'bearbeiter': 'Zuweisen an',
            'notiz': 'Abschlussnotiz',
            'deadline': 'Deadline anpassen',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from accounts.models import CustomUser
        self.fields['bearbeiter'].queryset = CustomUser.objects.filter(rolle__in=['amtstraeger', 'admin'])
        self.fields['bearbeiter'].required = False


class AntragStatusForm(forms.ModelForm):
    class Meta:
        model = Antrag
        fields = ['status', 'prioritaet', 'zugewiesen_an', 'abstimmung_aktiv', 'abstimmung_ende']
        widgets = {'abstimmung_ende': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from accounts.models import CustomUser
        self.fields['zugewiesen_an'].queryset = CustomUser.objects.filter(rolle__in=['amtstraeger', 'admin'])
        self.fields['zugewiesen_an'].required = False
