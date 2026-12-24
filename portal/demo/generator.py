"""Erzeugt zusammenhängende Demo-Daten über zehn Jahre."""

import random
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from itertools import cycle, islice
from typing import Any, NamedTuple

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils import timezone
from django.utils.formats import date_format

from accounts.models import CustomUser
from portal.models import (
    Abstimmung,
    Antrag,
    Benachrichtigung,
    Entscheidung,
    Kommentar,
    WorkflowSchritt,
)
from portal.statistik import PLANTAGE
from portal.workflow import SCHRITT_BETEILIGUNG, SCHRITT_ENTSCHEIDUNG, WORKFLOW_TEMPLATE

from .inhalte import (
    ANTWORTEN,
    ENTSCHEIDUNGEN,
    KOMMENTARE_BUERGER,
    SCHRITTNOTIZEN,
    VORLAGEN,
)
from .orte import ORTE

S = Antrag.Status
E = Entscheidung.Ergebnis
Rolle = CustomUser.Rolle
Typ = Benachrichtigung.Typ

PASSWORT_DEMO = 'demo1234'
PASSWORT_ADMIN = 'admin1234'

# Erledigte Anliegen je Jahr, vom ältesten bis zum laufenden Jahr.
JAHRESMENGEN = (4, 6, 7, 9, 11, 13, 15, 17, 19, 14)
# Laufende Anliegen: Status -> Anzahl, geringstes und höchstes Alter in Tagen.
# Das Alter passt zu den Fristen des Ablaufs; einzelne Vorgänge sind knapp überfällig.
LAUFEND: dict[S, tuple[int, int, int]] = {
    S.EINGEREICHT: (2, 0, 2),
    S.VORPRUEFUNG: (1, 1, 4),
    S.IN_BEARBEITUNG: (3, 6, 21),
    S.BETEILIGUNG: (5, 18, 42),
    S.ENTSCHEIDUNG: (2, 49, 58),
    S.ENTSCHIEDEN: (1, 0, 0),
}
# So alt ist ein erledigtes Anliegen mindestens.
ERLEDIGT_NACH_TAGEN = 95

BUERGER = (
    ('max.mueller', 'Max', 'Müller', '04229'),
    ('anna.schmidt', 'Anna', 'Schmidt', '04315'),
    ('thomas.weber', 'Thomas', 'Weber', '04155'),
    ('julia.bauer', 'Julia', 'Bauer', '04277'),
)
# Weitere Bürger, die nur abstimmen. Ohne Passwort, eine Anmeldung ist nicht möglich.
VORNAMEN = ('Lena', 'Paul', 'Emine', 'Jonas', 'Sofia', 'Karl', 'Aylin', 'Felix', 'Ruth', 'Milan')
NACHNAMEN = ('Becker', 'Yilmaz', 'Hoffmann', 'Nowak', 'Schulz', 'Wagner', 'Kaya', 'Richter')

AMTSTRAEGER = (
    ('dr.fischer', 'Dr. Hans', 'Fischer', 'Baurechtsamt', 'Abteilungsleiter Städtebau'),
    ('sabine.klein', 'Sabine', 'Klein', 'Tiefbauamt', 'Sachbearbeiterin Infrastruktur'),
    ('michael.vogel', 'Michael', 'Vogel', 'Umweltamt', 'Sachbearbeiter Grünflächen'),
    ('leyla.aydin', 'Leyla', 'Aydin', 'Bürgerservice', 'Sachbearbeiterin Bürgeranliegen'),
)
# Alles Übrige bearbeitet der Bürgerservice.
ZUSTAENDIG = {'neubau': 'Baurechtsamt', 'mangel': 'Tiefbauamt', 'umwelt': 'Umweltamt'}

RECHTSMITTEL = (
    'Gegen diese Entscheidung kann innerhalb eines Monats nach Bekanntgabe '
    'Widerspruch bei der erlassenden Behörde eingelegt werden.'
)

# Meldungen der letzten 30 Tage sind ungelesen; was über 90 Tage zurückliegt, entfällt.
UNGELESEN_TAGE = 30
MELDUNGEN_TAGE = 90

# Augenzahl für die Wahl einer Antwort. Sie hängt nicht von der Zahl der Texte ab: Sonst
# veränderte jeder neue Text auch Stimmen, Dauern und Ergebnisse der folgenden Anliegen.
WURF = 5

# Übliche Dauer bis zur Entscheidung in Tagen.
UEBLICHE_DAUER = {
    'anfrage': 43,
    'beschwerde': 48,
    'mangel': 50,
    'vorschlag': 52,
    'umwelt': 54,
    'neubau': 62,
}
ABLEHNUNGEN_PROZENT = {'neubau': 38, 'beschwerde': 30, 'vorschlag': 24}
AKTIVER_SCHRITT = {
    S.EINGEREICHT: 2,
    S.VORPRUEFUNG: 2,
    S.IN_BEARBEITUNG: 3,
    S.BETEILIGUNG: 4,
    S.ENTSCHEIDUNG: 5,
    S.ENTSCHIEDEN: 7,
    S.ABGESCHLOSSEN: 8,
    S.ABGELEHNT: 8,
}
ERGEBNISSE = {
    S.ABGESCHLOSSEN: {E.GENEHMIGT: 66, E.TEILGENEHMIGT: 26, E.WEITERGELEITET: 8},
    S.ENTSCHIEDEN: {E.GENEHMIGT: 70, E.TEILGENEHMIGT: 30},
    S.ABGELEHNT: {E.ABGELEHNT: 100},
}
# Zustimmung in Prozent: Die Verwaltung folgt dem Votum meistens, aber nicht immer.
ZUSTIMMUNG = {E.ABGELEHNT: (18, 58), E.WEITERGELEITET: (38, 70)}
MIT_STIMMEN = {S.BETEILIGUNG, S.ENTSCHEIDUNG, S.ENTSCHIEDEN, S.ABGESCHLOSSEN, S.ABGELEHNT}


class Entwurf(NamedTuple):
    """Ein Anliegen an einem bestimmten Ort, bevor es einen Status bekommt."""

    kategorie: str
    titel: str
    beschreibung: str
    ort: str
    punkt: tuple[float, float]


def alle_entwuerfe() -> list[Entwurf]:
    """Jede Vorlage an jedem ihrer Orte; mehrfach genutzte Orte bekommen eigene Punkte."""
    punkte = {ort: iter(koordinaten) for ort, koordinaten in ORTE.items()}
    entwuerfe = []
    for vorlage in VORLAGEN:
        for ort in vorlage.orte:
            texte = {'wo': ort, 'Wo': ort[0].upper() + ort[1:]}
            entwuerfe.append(
                Entwurf(
                    vorlage.kategorie,
                    vorlage.titel.format(**texte),
                    vorlage.beschreibung.format(**texte),
                    _ortsname(ort),
                    next(punkte[ort]),
                )
            )
    return entwuerfe


def _ortsname(ort: str) -> str:
    """Macht aus „in der Bornaischen Straße“ die Ortsangabe „Bornaische Straße“."""
    name = re.sub(r'^(in der|an der|im|am) ', '', ort)
    return re.sub(r'(isch|er)en (?=Straße)', r'\1e ', name).replace('schen Platz', 'scher Platz')


@dataclass
class DemoGenerator:
    """Gleicher Startwert ergibt gleiche Daten; das hält Vorführungen vergleichbar."""

    startwert: int = 2026
    heute: date = field(default_factory=timezone.localdate)

    def __post_init__(self) -> None:
        self.zufall = random.Random(self.startwert)
        self.buerger: list[CustomUser] = []
        self.stimmberechtigte: list[CustomUser] = []
        self.amtstraeger: list[CustomUser] = []
        self.nummern = iter(self.zufall.sample(range(10_000, 100_000), sum(JAHRESMENGEN) + 50))

    @transaction.atomic
    def erzeuge(self) -> None:
        self._konten()
        entwuerfe = iter(self._gemischt(alle_entwuerfe()))
        # Zuerst, damit die laufenden Vorgänge nicht vom Tag der Erzeugung abhängen.
        self._laufende_anliegen(entwuerfe)
        erstes_jahr = self.heute.year - len(JAHRESMENGEN) + 1
        for jahr, menge in enumerate(JAHRESMENGEN, start=erstes_jahr):
            for entwurf in islice(entwuerfe, menge):
                self._erledigtes_anliegen(jahr, entwurf)
        self._benachrichtigungen()

    # ── Konten ───────────────────────────────────────────────────────────────
    def _konten(self) -> None:
        demo, verwaltung = make_password(PASSWORT_DEMO), make_password(PASSWORT_ADMIN)
        for username, vorname, nachname, plz in BUERGER:
            self.buerger.append(
                self._konto(
                    username,
                    demo,
                    vorname=vorname,
                    nachname=nachname,
                    strasse=f'Beispielweg {self.zufall.randint(1, 50)}',
                    plz=plz,
                    ort='Leipzig',
                )
            )
        self.stimmberechtigte = [*self.buerger, *self._weitere_buerger()]
        for username, vorname, nachname, abteilung, bezeichnung in AMTSTRAEGER:
            self.amtstraeger.append(
                self._konto(
                    username,
                    demo,
                    rolle=Rolle.AMTSTRAEGER,
                    vorname=vorname,
                    nachname=nachname,
                    behoerde='Stadtverwaltung Leipzig',
                    abteilung=abteilung,
                    dienstbezeichnung=bezeichnung,
                )
            )
        self._konto(
            'admin',
            verwaltung,
            rolle=Rolle.ADMIN,
            vorname='Portal',
            nachname='Administrator',
            is_staff=True,
            is_superuser=True,
        )

    @staticmethod
    def _weitere_buerger() -> list[CustomUser]:
        return CustomUser.objects.bulk_create(
            CustomUser(
                username=f'{vorname}.{nachname}'.lower(),
                email=f'{vorname}.{nachname}@example.org'.lower(),
                password=make_password(None),
                vorname=vorname,
                nachname=nachname,
                first_name=vorname,
                last_name=nachname,
                verifiziert=True,
            )
            for vorname in VORNAMEN
            for nachname in NACHNAMEN
        )

    @staticmethod
    def _konto(username: str, passwort: str, **angaben: Any) -> CustomUser:
        user, _ = CustomUser.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@example.org',
                'password': passwort,
                'verifiziert': True,
                **angaben,
            },
        )
        return user

    # ── Anliegen ─────────────────────────────────────────────────────────────
    def _erledigtes_anliegen(self, jahr: int, entwurf: Entwurf) -> None:
        beginn = date(jahr, 1, 1)
        ende = min(date(jahr, 12, 31), self.heute - timedelta(days=ERLEDIGT_NACH_TAGEN))
        if ende < beginn:  # Anfang des Jahres ist noch nichts erledigt.
            return
        ablehnung = ABLEHNUNGEN_PROZENT.get(entwurf.kategorie, 14)
        status = self._gewichtet({S.ABGELEHNT: ablehnung, S.ABGESCHLOSSEN: 100 - ablehnung})
        dauer = self._dauer(entwurf.kategorie)
        self._anliegen(entwurf, status, self._zwischen(beginn, ende), dauer, self._ersteller())

    def _laufende_anliegen(self, entwuerfe: Iterator[Entwurf]) -> None:
        # Reihum, damit jedes Demo-Konto eigene laufende Anliegen hat.
        ersteller = cycle(self.buerger)
        for status, (anzahl, juengstes, aeltestes) in LAUFEND.items():
            for entwurf in islice(entwuerfe, anzahl):
                dauer = self._dauer(entwurf.kategorie)
                alter = self.zufall.randint(juengstes, aeltestes)
                if status == S.ENTSCHIEDEN:
                    alter = dauer + self.zufall.randint(0, 2)
                eingang = self.heute - timedelta(days=alter)
                self._anliegen(entwurf, status, eingang, dauer, next(ersteller))

    def _dauer(self, kategorie: str) -> int:
        ueblich = UEBLICHE_DAUER[kategorie]
        return round(self.zufall.triangular(ueblich - 13, ueblich + 26, ueblich))

    def _anliegen(
        self, entwurf: Entwurf, status: S, eingang: date, dauer: int, ersteller: CustomUser
    ) -> None:
        in_beteiligung = status == S.BETEILIGUNG
        ergebnis = self._gewichtet(ERGEBNISSE[status]) if status in ERGEBNISSE else None
        antrag = Antrag.objects.create(
            aktenzeichen=f'BP-{eingang.year}-{next(self.nummern)}',
            titel=entwurf.titel,
            beschreibung=entwurf.beschreibung,
            kategorie=entwurf.kategorie,
            standort=entwurf.ort,
            breitengrad=entwurf.punkt[0],
            laengengrad=entwurf.punkt[1],
            status=status,
            prioritaet=self._gewichtet(dict(zip(Antrag.Prioritaet, (15, 45, 30, 10), strict=True))),
            ersteller=ersteller,
            zugewiesen_an=None if status == S.EINGEREICHT else self._zustaendig(entwurf.kategorie),
            abstimmung_aktiv=in_beteiligung,
        )
        # Nur entschiedene Vorgänge weichen vom Plan ab.
        frist = self._schritte(antrag, eingang, dauer / PLANTAGE if ergebnis else 1)
        if in_beteiligung:
            schritt = antrag.workflow_schritte.get(schritt_nr=SCHRITT_BETEILIGUNG)
            antrag.abstimmung_ende = schritt.deadline
            antrag.save(update_fields=['abstimmung_ende'])
        # auto_now_add lässt sich nur nachträglich überschreiben.
        Antrag.objects.filter(pk=antrag.pk).update(
            erstellt_am=self._uhrzeit(eingang), gesamtdeadline=frist
        )
        if status in MIT_STIMMEN:
            self._stimmen(antrag, ergebnis)
        self._kommentare(antrag, eingang)
        if ergebnis:
            self._entscheidung(antrag, ergebnis, eingang, dauer)

    def _ersteller(self) -> CustomUser:
        """Jedes fünfte Anliegen stammt von einem der vier Konten, die sich anmelden können."""
        eigene = self.zufall.random() < 0.2  # noqa: PLR2004
        return self.zufall.choice(self.buerger if eigene else self.stimmberechtigte)

    def _zustaendig(self, kategorie: str) -> CustomUser:
        amt = ZUSTAENDIG.get(kategorie, 'Bürgerservice')
        return next(person for person in self.amtstraeger if person.abteilung == amt)

    def _schritte(self, antrag: Antrag, eingang: date, tempo: float) -> date:
        """Legt die Schritte an; ``tempo`` streckt die Bearbeitung gegenüber dem Plan."""
        aktiv = AKTIVER_SCHRITT[S(antrag.status)]
        frist = eingang
        schritte = []
        for vorlage in WORKFLOW_TEMPLATE:
            beginn, frist = frist, frist + timedelta(days=vorlage['tage'])
            schritt = WorkflowSchritt(
                antrag=antrag,
                schritt_nr=vorlage['nr'],
                bezeichnung=vorlage['bezeichnung'],
                beschreibung=vorlage['beschreibung'],
                rolle_label=vorlage['rolle_label'],
                dauer_tage=vorlage['tage'],
                deadline=frist,
            )
            if vorlage['nr'] < aktiv:
                schritt.status = WorkflowSchritt.Status.ABGESCHLOSSEN
                fertig = self._zwischen(
                    eingang + (beginn - eingang) * tempo, eingang + (frist - eingang) * tempo
                )
                if vorlage['nr'] == SCHRITT_ENTSCHEIDUNG:
                    fertig = eingang + timedelta(days=round(PLANTAGE * tempo))
                schritt.abgeschlossen_am = self._uhrzeit(fertig)
                if vorlage['nr'] > 1:
                    schritt.bearbeiter = antrag.zugewiesen_an
                    schritt.notiz = self.zufall.choice(('', '', '', *SCHRITTNOTIZEN[vorlage['nr']]))
            elif vorlage['nr'] == aktiv:
                schritt.status = WorkflowSchritt.Status.AKTIV
                schritt.bearbeiter = antrag.zugewiesen_an
            schritte.append(schritt)
        WorkflowSchritt.objects.bulk_create(schritte)
        return frist

    def _stimmen(self, antrag: Antrag, ergebnis: E | None) -> None:
        anzahl = self.zufall.randint(20, len(self.stimmberechtigte))
        teilnehmende = self.zufall.sample(self.stimmberechtigte, anzahl)
        # Jedes Anliegen findet unterschiedlich viel Zuspruch.
        dafuer = self.zufall.randint(*ZUSTIMMUNG.get(ergebnis or E.GENEHMIGT, (48, 86)))
        gewichte = dict(zip(Abstimmung.Stimme, (dafuer, 92 - dafuer, 8), strict=True))
        Abstimmung.objects.bulk_create(
            Abstimmung(antrag=antrag, buerger=person, stimme=self._gewichtet(gewichte))
            for person in teilnehmende
        )

    def _kommentare(self, antrag: Antrag, eingang: date) -> None:
        texte = self.zufall.sample(KOMMENTARE_BUERGER, self.zufall.randint(0, 5))
        autoren = [self.zufall.choice(self.stimmberechtigte) for _ in texte]
        amt = antrag.zugewiesen_an
        antwortet = amt is not None and self.zufall.random() < 0.65  # noqa: PLR2004
        wurf = self.zufall.randrange(WURF) if antwortet else 0
        beitraege = [
            (self._kommentarzeit(eingang), autor, text, False)
            for autor, text in zip(autoren, texte, strict=True)
        ]
        if amt and antwortet:
            zeit = self._kommentarzeit(eingang)
            schritt = antrag.workflow_schritte.filter(abgeschlossen_am__lte=zeit).count() + 1
            bisher = [text for frueher, _, text, _ in beitraege if frueher <= zeit]
            if antwort := self._antwort(schritt, bisher, wurf):
                beitraege.append((zeit, amt, antwort, True))
        for zeit, autor, text, behoerde in beitraege:
            kommentar = Kommentar.objects.create(
                antrag=antrag, autor=autor, text=text, ist_behoerden_kommentar=behoerde
            )
            Kommentar.objects.filter(pk=kommentar.pk).update(erstellt_am=zeit)

    def _kommentarzeit(self, eingang: date) -> datetime:
        return self._uhrzeit(self._zwischen(eingang, eingang + timedelta(days=20)))

    @staticmethod
    def _antwort(schritt: int, bisher: list[str], wurf: int) -> str:
        """Eine passende Antwort; was auf Beiträge eingeht, hat Vorrang."""
        passend = [antwort for antwort in ANTWORTEN if antwort.passt(schritt, bisher)]
        auswahl = [antwort for antwort in passend if antwort.hat_bezug] or passend
        return auswahl[wurf % len(auswahl)].text if auswahl else ''

    def _entscheidung(self, antrag: Antrag, ergebnis: E, eingang: date, dauer: int) -> None:
        _, begruendung, massnahmen = next(e for e in ENTSCHEIDUNGEN if e[0] == ergebnis)
        entscheidung = Entscheidung.objects.create(
            antrag=antrag,
            amtstraeger=antrag.zugewiesen_an or self.zufall.choice(self.amtstraeger),
            ergebnis=ergebnis,
            begruendung=begruendung,
            massnahmen=massnahmen,
            frist=eingang + timedelta(days=self.zufall.randint(90, 365)) if massnahmen else None,
            rechtsmittel=RECHTSMITTEL,
        )
        tag = self._uhrzeit(eingang + timedelta(days=dauer))
        Entscheidung.objects.filter(pk=entscheidung.pk).update(erstellt_am=tag)

    # ── Benachrichtigungen ───────────────────────────────────────────────────
    def _benachrichtigungen(self) -> None:
        """Legt an, was die Anwendung zu den erzeugten Ereignissen verschickt hätte."""
        paare: list[tuple[Benachrichtigung, datetime]] = []
        antraege = Antrag.objects.select_related(
            'ersteller', 'zugewiesen_an', 'entscheidung__amtstraeger'
        ).prefetch_related('workflow_schritte__bearbeiter', 'kommentare__autor')
        for antrag in antraege:
            for typ, text, zeitpunkt, ausloeser in self._ereignisse(antrag):
                alter = (self.heute - timezone.localtime(zeitpunkt).date()).days
                if alter > MELDUNGEN_TAGE:
                    continue
                for person in (antrag.ersteller, antrag.zugewiesen_an):
                    if person is None or person == ausloeser:
                        continue
                    meldung = Benachrichtigung(
                        empfaenger=person,
                        typ=typ,
                        antrag=antrag,
                        text=text,
                        gelesen=alter > UNGELESEN_TAGE,
                    )
                    paare.append((meldung, zeitpunkt))

        meldungen = Benachrichtigung.objects.bulk_create(meldung for meldung, _ in paare)
        # auto_now_add lässt sich nur nachträglich überschreiben.
        for meldung, zeitpunkt in paare:
            meldung.erstellt_am = zeitpunkt
        Benachrichtigung.objects.bulk_update(meldungen, ['erstellt_am'])

    @staticmethod
    def _ereignisse(antrag: Antrag) -> Iterator[tuple[Typ, str, datetime, CustomUser | None]]:
        """Ereignisse eines Vorgangs mit Text, Zeitpunkt und auslösender Person."""
        for kommentar in antrag.kommentare.all():
            text = f'Neuer Kommentar zu Antrag {antrag.aktenzeichen}'
            yield Typ.KOMMENTAR, text, kommentar.erstellt_am, kommentar.autor
        for schritt in antrag.workflow_schritte.all():
            if schritt.schritt_nr == 1 or schritt.abgeschlossen_am is None:
                continue
            text = f'Schritt {schritt.schritt_nr} abgeschlossen: {schritt.bezeichnung}'
            yield Typ.STATUS, text, schritt.abgeschlossen_am, schritt.bearbeiter
            if schritt.schritt_nr == SCHRITT_BETEILIGUNG - 1 and antrag.abstimmung_ende:
                ende = date_format(antrag.abstimmung_ende, 'd.m.Y')
                text = f'Abstimmung zu {antrag.aktenzeichen} läuft bis {ende}'
                yield Typ.ABSTIMMUNG, text, schritt.abgeschlossen_am, None
        if entscheidung := getattr(antrag, 'entscheidung', None):
            ergebnis = entscheidung.get_ergebnis_display()
            text = f'Entscheidung zu Antrag {antrag.aktenzeichen}: {ergebnis}'
            yield Typ.ENTSCHEIDUNG, text, entscheidung.erstellt_am, entscheidung.amtstraeger

    # ── Hilfen ───────────────────────────────────────────────────────────────
    def _gemischt[T](self, werte: list[T]) -> list[T]:
        return self.zufall.sample(werte, len(werte))

    def _gewichtet[T](self, gewichte: dict[T, int]) -> T:
        return self.zufall.choices(list(gewichte), weights=list(gewichte.values()))[0]

    def _zwischen(self, von: date, bis: date) -> date:
        """Zufälliger Tag im Zeitraum, aber nie in der Zukunft."""
        tag = von + timedelta(days=self.zufall.randint(0, max(0, (bis - von).days)))
        return min(tag, self.heute)

    def _uhrzeit(self, tag: date) -> datetime:
        uhrzeit = time(self.zufall.randint(7, 18), self.zufall.randint(0, 59))
        return min(timezone.make_aware(datetime.combine(tag, uhrzeit)), timezone.now())
