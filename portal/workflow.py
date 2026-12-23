"""Vorlage des siebenstufigen Ablaufs, den jedes Anliegen durchläuft."""

from typing import TypedDict


class SchrittVorlage(TypedDict):
    nr: int
    kurzname: str
    fuer_buerger: str
    bezeichnung: str
    beschreibung: str
    rolle_label: str
    tage: int


WORKFLOW_TEMPLATE: list[SchrittVorlage] = [
    {
        'nr': 1,
        'kurzname': 'Einreichung',
        'fuer_buerger': 'Sie beschreiben Ihr Anliegen und erhalten sofort ein Aktenzeichen.',
        'bezeichnung': 'Einreichung & Dokumentation',
        'beschreibung': 'Vollständige Einreichung des Antrags inkl. aller Unterlagen durch den Antragsteller.',
        'rolle_label': 'Antragsteller',
        'tage': 0,
    },
    {
        'nr': 2,
        'kurzname': 'Vorprüfung',
        'fuer_buerger': 'Die Behörde prüft Ihre Angaben und bestimmt, wer zuständig ist.',
        'bezeichnung': 'Eingangsbestätigung & Vorprüfung',
        'beschreibung': 'Vollständigkeitsprüfung, formale Kontrolle und Zuweisung an die zuständige Fachabteilung.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
    {
        'nr': 3,
        'kurzname': 'Fachprüfung',
        'fuer_buerger': 'Fachleute klären, was technisch und rechtlich möglich ist.',
        'bezeichnung': 'Fachliche Prüfung',
        'beschreibung': 'Inhaltliche und rechtliche Prüfung des Anliegens durch den zuständigen Sachbearbeiter.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 14,
    },
    {
        'nr': 4,
        'kurzname': 'Bürgerbeteiligung',
        'fuer_buerger': 'Alle können mitreden und abstimmen.',
        'bezeichnung': 'Bürgerbeteiligung & Abstimmung',
        'beschreibung': 'Öffentliche Kommentierungs- und Abstimmungsphase für alle Bürgerinnen und Bürger.',
        'rolle_label': 'Öffentlichkeit',
        'tage': 30,
    },
    {
        'nr': 5,
        'kurzname': 'Vorbereitung',
        'fuer_buerger': 'Prüfung und Abstimmung fließen in eine Beschlussvorlage ein.',
        'bezeichnung': 'Entscheidungsvorbereitung',
        'beschreibung': 'Aufbereitung der Erkenntnisse, Erstellung der Beschlussvorlage durch die Fachabteilung.',
        'rolle_label': 'Abteilungsleiter',
        'tage': 7,
    },
    {
        'nr': 6,
        'kurzname': 'Entscheidung',
        'fuer_buerger': 'Die Behörde entscheidet und begründet das öffentlich.',
        'bezeichnung': 'Finale Entscheidung',
        'beschreibung': 'Rechtsmittelfähige Entscheidung durch die zuständige Behörde.',
        'rolle_label': 'Behördenleiter',
        'tage': 5,
    },
    {
        'nr': 7,
        'kurzname': 'Umsetzung',
        'fuer_buerger': 'Die Entscheidung wird bekannt gegeben, die Maßnahmen beginnen.',
        'bezeichnung': 'Bekanntmachung & Umsetzung',
        'beschreibung': 'Offizielle Bekanntmachung der Entscheidung und Einleitung aller notwendigen Maßnahmen.',
        'rolle_label': 'Sachbearbeiter',
        'tage': 3,
    },
]

SCHRITT_VORPRUEFUNG = 2
SCHRITT_BETEILIGUNG = 4
SCHRITT_ENTSCHEIDUNG = 6
