"""Erzeugt zusammenhängende Demo-Daten über zehn Jahre."""

import random
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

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
from portal.workflow import SCHRITT_BETEILIGUNG, WORKFLOW_TEMPLATE

from .inhalte import ALL_TEMPLATES, ENTSCHEIDUNGEN, KOMMENTARE_BEHOERDE, KOMMENTARE_BUERGER

S = Antrag.Status
E = Entscheidung.Ergebnis
Rolle = CustomUser.Rolle
Typ = Benachrichtigung.Typ

PASSWORT_DEMO = 'demo1234'
PASSWORT_ADMIN = 'admin1234'

# Anzahl neuer Anliegen je Jahr, vom ältesten bis zum laufenden Jahr.
JAHRESMENGEN = (4, 6, 7, 9, 11, 13, 15, 17, 19, 14)

BUERGER = (
    ('max.mueller', 'Max', 'Müller', '12345'),
    ('anna.schmidt', 'Anna', 'Schmidt', '12345'),
    ('thomas.weber', 'Thomas', 'Weber', '12345'),
    ('julia.bauer', 'Julia', 'Bauer', '12345'),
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

SCHRITTNOTIZEN = (
    'Ortstermin durchgeführt, Situation bestätigt.',
    'Alle Unterlagen vollständig, Prüfung abgeschlossen.',
    'Abstimmung gestartet, hohe Bürgerbeteiligung.',
    'Gutachten liegt vor, Entscheidung vorbereitet.',
)
RECHTSMITTEL = (
    'Gegen diese Entscheidung kann innerhalb eines Monats nach Bekanntgabe '
    'Widerspruch bei der erlassenden Behörde eingelegt werden.'
)

# Meldungen der letzten 30 Tage sind ungelesen; was über 90 Tage zurückliegt, entfällt.
UNGELESEN_TAGE = 30
MELDUNGEN_TAGE = 90

# Ältere Jahrgänge sind häufiger erledigt: Mindestalter in Jahren -> Statusgewichte.
STATUS_NACH_ALTER: tuple[tuple[int, dict[S, int]], ...] = (
    (4, {S.ABGESCHLOSSEN: 75, S.ABGELEHNT: 25}),
    (
        1,
        {
            S.ABGESCHLOSSEN: 68,
            S.ABGELEHNT: 20,
            S.ENTSCHIEDEN: 4,
            S.IN_BEARBEITUNG: 5,
            S.ENTSCHEIDUNG: 3,
        },
    ),
    (
        0,
        {
            S.EINGEREICHT: 15,
            S.VORPRUEFUNG: 15,
            S.IN_BEARBEITUNG: 25,
            S.BETEILIGUNG: 35,
            S.ENTSCHEIDUNG: 10,
            S.ENTSCHIEDEN: 10,
            S.ABGESCHLOSSEN: 5,
        },
    ),
)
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
    S.ABGESCHLOSSEN: {E.GENEHMIGT: 70, E.TEILGENEHMIGT: 30},
    S.ENTSCHIEDEN: {E.GENEHMIGT: 45, E.ABGELEHNT: 25, E.TEILGENEHMIGT: 20, E.VERTAGT: 10},
    S.ABGELEHNT: {E.ABGELEHNT: 100},
}
MIT_STIMMEN = {S.BETEILIGUNG, S.ENTSCHEIDUNG, S.ENTSCHIEDEN, S.ABGESCHLOSSEN, S.ABGELEHNT}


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
        self.nummern = iter(self.zufall.sample(range(10_000, 100_000), sum(JAHRESMENGEN)))

    @transaction.atomic
    def erzeuge(self) -> None:
        self._konten()
        erstes_jahr = self.heute.year - len(JAHRESMENGEN) + 1
        for jahr, menge in enumerate(JAHRESMENGEN, start=erstes_jahr):
            for vorlage in self.zufall.sample(ALL_TEMPLATES, min(menge, len(ALL_TEMPLATES))):
                self._anliegen(jahr, vorlage)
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
                    strasse=f'Musterstraße {self.zufall.randint(1, 50)}',
                    plz=plz,
                    ort='Musterstadt',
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
                    behoerde='Stadtverwaltung Musterstadt',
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
    def _anliegen(self, jahr: int, vorlage: tuple[str, str, str, str]) -> None:
        titel, beschreibung, kategorie, standort = vorlage
        status = self._status(self.heute.year - jahr)
        eingang = self._eingang(jahr, status)
        in_beteiligung = status == S.BETEILIGUNG
        antrag = Antrag.objects.create(
            aktenzeichen=f'BP-{jahr}-{next(self.nummern)}',
            titel=titel,
            beschreibung=beschreibung,
            kategorie=kategorie,
            standort=standort,
            status=status,
            prioritaet=self._gewichtet(dict(zip(Antrag.Prioritaet, (15, 45, 30, 10), strict=True))),
            ersteller=self.zufall.choice(self.buerger),
            zugewiesen_an=None if status == S.EINGEREICHT else self._zustaendig(kategorie),
            abstimmung_aktiv=in_beteiligung,
            abstimmung_ende=self.heute + timedelta(days=self.zufall.randint(5, 28))
            if in_beteiligung
            else None,
        )
        frist = self._schritte(antrag, eingang)
        # auto_now_add lässt sich nur nachträglich überschreiben.
        Antrag.objects.filter(pk=antrag.pk).update(
            erstellt_am=self._uhrzeit(eingang), gesamtdeadline=frist
        )
        if status in MIT_STIMMEN:
            self._stimmen(antrag)
        self._kommentare(antrag, eingang)
        if status in ERGEBNISSE:
            self._entscheidung(antrag, eingang)

    def _zustaendig(self, kategorie: str) -> CustomUser:
        amt = ZUSTAENDIG.get(kategorie, 'Bürgerservice')
        return next(person for person in self.amtstraeger if person.abteilung == amt)

    def _status(self, alter: int) -> S:
        gewichte = next(g for mindestalter, g in STATUS_NACH_ALTER if alter >= mindestalter)
        return self._gewichtet(gewichte)

    def _eingang(self, jahr: int, status: S) -> date:
        if jahr < self.heute.year:
            return date(jahr, 1, 1) + timedelta(days=self.zufall.randint(0, 364))
        # Offene Vorgänge des laufenden Jahres sind so jung, dass ihre Fristen plausibel bleiben.
        alter = {S.EINGEREICHT: 3, S.VORPRUEFUNG: 4, S.IN_BEARBEITUNG: 20, S.BETEILIGUNG: 40}
        tage_im_jahr = (self.heute - date(jahr, 1, 1)).days
        hoechstens = min(alter.get(status, 300), tage_im_jahr)
        return self.heute - timedelta(days=self.zufall.randint(min(1, hoechstens), hoechstens))

    def _schritte(self, antrag: Antrag, eingang: date) -> date:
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
                schritt.abgeschlossen_am = self._uhrzeit(self._zwischen(beginn, frist))
                if vorlage['nr'] > 1:
                    schritt.bearbeiter = antrag.zugewiesen_an
                    schritt.notiz = self.zufall.choice(('', '', *SCHRITTNOTIZEN))
            elif vorlage['nr'] == aktiv:
                schritt.status = WorkflowSchritt.Status.AKTIV
                schritt.bearbeiter = antrag.zugewiesen_an
            schritte.append(schritt)
        WorkflowSchritt.objects.bulk_create(schritte)
        return frist

    def _stimmen(self, antrag: Antrag) -> None:
        anzahl = self.zufall.randint(20, len(self.stimmberechtigte))
        teilnehmende = self.zufall.sample(self.stimmberechtigte, anzahl)
        # Jedes Anliegen findet unterschiedlich viel Zuspruch.
        dafuer = self.zufall.randint(38, 86)
        gewichte = dict(zip(Abstimmung.Stimme, (dafuer, 92 - dafuer, 8), strict=True))
        Abstimmung.objects.bulk_create(
            Abstimmung(antrag=antrag, buerger=person, stimme=self._gewichtet(gewichte))
            for person in teilnehmende
        )

    def _kommentare(self, antrag: Antrag, eingang: date) -> None:
        texte = self.zufall.sample(KOMMENTARE_BUERGER, self.zufall.randint(0, 5))
        beitraege = [(self.zufall.choice(self.buerger), text, False) for text in texte]
        if antrag.zugewiesen_an and self.zufall.random() < 0.65:  # noqa: PLR2004
            beitraege.append((antrag.zugewiesen_an, self.zufall.choice(KOMMENTARE_BEHOERDE), True))
        for autor, text, behoerde in beitraege:
            kommentar = Kommentar.objects.create(
                antrag=antrag, autor=autor, text=text, ist_behoerden_kommentar=behoerde
            )
            tag = self._zwischen(eingang, eingang + timedelta(days=20))
            Kommentar.objects.filter(pk=kommentar.pk).update(erstellt_am=self._uhrzeit(tag))

    def _entscheidung(self, antrag: Antrag, eingang: date) -> None:
        ergebnis = self._gewichtet(ERGEBNISSE[S(antrag.status)])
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
        tag = self._zwischen(eingang + timedelta(days=50), eingang + timedelta(days=59))
        Entscheidung.objects.filter(pk=entscheidung.pk).update(erstellt_am=self._uhrzeit(tag))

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
    def _gewichtet[T](self, gewichte: dict[T, int]) -> T:
        return self.zufall.choices(list(gewichte), weights=list(gewichte.values()))[0]

    def _zwischen(self, von: date, bis: date) -> date:
        """Zufälliger Tag im Zeitraum, aber nie in der Zukunft."""
        tag = von + timedelta(days=self.zufall.randint(0, max(0, (bis - von).days)))
        return min(tag, self.heute)

    def _uhrzeit(self, tag: date) -> datetime:
        uhrzeit = time(self.zufall.randint(7, 18), self.zufall.randint(0, 59))
        return min(timezone.make_aware(datetime.combine(tag, uhrzeit)), timezone.now())
