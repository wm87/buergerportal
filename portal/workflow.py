"""Vorlage des siebenstufigen Ablaufs, den jedes Anliegen durchläuft."""

from typing import TypedDict


class SchrittVorlage(TypedDict):
    nr: int
    bezeichnung: str
    beschreibung: str
    rolle_label: str
    tage: int


WORKFLOW_TEMPLATE: list[SchrittVorlage] = [
    {
        'nr': 1,
        'bezeichnung': 'Einreichung & Dokumentation',
        'beschreibung': 'Vollständige Einreichung des Antrags inkl. aller Unterlagen durch den Antragsteller.',
        'rolle_label': 'Antragsteller',
        'tage': 0,
    },
    {
        'nr': 2,
        'bezeichnung': 'Eingangsbestätigung & Vorprüfung',
        'beschreibung': 'Vollständigkeitsprüfung, formale Kontrolle und Zuweisung an die zuständige Fachabteilung.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
    {
        'nr': 3,
        'bezeichnung': 'Fachliche Prüfung',
        'beschreibung': 'Inhaltliche und rechtliche Prüfung des Anliegens durch den zuständigen Sachbearbeiter.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 14,
    },
    {
        'nr': 4,
        'bezeichnung': 'Bürgerbeteiligung & Abstimmung',
        'beschreibung': 'Öffentliche Kommentierungs- und Abstimmungsphase für alle Bürgerinnen und Bürger.',
        'rolle_label': 'Öffentlichkeit',
        'tage': 30,
    },
    {
        'nr': 5,
        'bezeichnung': 'Entscheidungsvorbereitung',
        'beschreibung': 'Aufbereitung der Erkenntnisse, Erstellung der Beschlussvorlage durch die Fachabteilung.',
        'rolle_label': 'Abteilungsleiter',
        'tage': 7,
    },
    {
        'nr': 6,
        'bezeichnung': 'Finale Entscheidung',
        'beschreibung': 'Rechtsmittelfähige Entscheidung durch die zuständige Behörde.',
        'rolle_label': 'Behördenleiter',
        'tage': 5,
    },
    {
        'nr': 7,
        'bezeichnung': 'Bekanntmachung & Umsetzung',
        'beschreibung': 'Offizielle Bekanntmachung der Entscheidung und Einleitung aller notwendigen Maßnahmen.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
]

SCHRITT_VORPRUEFUNG = 2
SCHRITT_BETEILIGUNG = 4
