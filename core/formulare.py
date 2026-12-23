"""Gemeinsame Darstellung aller Formulare."""

from typing import Any

from django import forms
from django.forms.renderers import TemplatesSetting


class ProjektRenderer(TemplatesSetting):
    """Rendert Felder über die Projektvorlage mit Label, Hinweis und Fehlern."""

    field_template_name = 'components/feld.html'


class GestaltungMixin(forms.BaseForm):
    """Vergibt die CSS-Klasse des Designsystems an alle Eingabefelder."""

    kompakt = False

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        klasse = 'input input-sm' if self.kompakt else 'input'
        for feld in self.fields.values():
            if not isinstance(feld.widget, forms.CheckboxInput | forms.FileInput):
                feld.widget.attrs.setdefault('class', klasse)
