"""
python manage.py demo_data

Creates realistic demo data spanning 10 years:
  - 8 users (4 Bürger, 3 Amtsträger, 1 Admin)
  - ~120 Anträge across all categories, statuses, years
  - Workflow steps with realistic deadlines
  - Comments, votes, decisions
"""
import random
from datetime import date, timedelta, datetime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

# ── Realistic German content pools ────────────────────────────────────────────
MANGELMELDER = [
    ("Schlagloch Hauptstraße 14 – Gefahr für Radfahrer",
     "Auf der Hauptstraße 14 befindet sich seit mehreren Wochen ein tiefes Schlagloch von ca. 40 cm Durchmesser und 8 cm Tiefe. Mehrere Radfahrer sind bereits gestürzt. Der Belag ist großflächig aufgebrochen. Dringende Reparatur erforderlich, da die Stelle besonders nachts kaum sichtbar ist.",
     "mangel", "Hauptstraße 14, 80331 München"),
    ("Defekte Straßenlaterne Parkweg",
     "Die Straßenlaterne am Parkweg / Ecke Birkenallee ist seit drei Wochen ausgefallen. Der Bereich ist abends völlig unbeleuchtet. Besonders für ältere Bürger und Kinder auf dem Schulweg stellt dies ein erhebliches Sicherheitsrisiko dar. Ich bitte um schnellstmögliche Instandsetzung.",
     "mangel", "Parkweg 3, 80339 München"),
    ("Vandalismus Spielplatz Rosenanger – Geräte beschädigt",
     "Am Spielplatz Rosenanger wurden mehrere Geräte mutwillig beschädigt: Die Rutsche hat scharfe Metallkanten, eine Schaukel ist aus der Verankerung gerissen. Für spielende Kinder besteht akute Verletzungsgefahr. Bitte sofortige Sperrung und Reparatur veranlassen.",
     "mangel", "Rosenanger Spielplatz, 80538 München"),
    ("Wasserschaden Unterführung Bahnhofstraße",
     "In der Unterführung Bahnhofstraße tropft seit dem letzten Regen Wasser durch die Decke. Der Boden ist dauerhaft nass und rutschig. Es besteht Unfallgefahr. Außerdem drohen Frostschäden im Winter, falls die Feuchtigkeit nicht beseitigt wird.",
     "mangel", "Unterführung Bahnhofstraße, 80335 München"),
    ("Überwucherter Gehweg Lindenstraße",
     "Der Gehweg entlang der Lindenstraße zwischen Hausnummer 20 und 45 ist durch Heckenbewuchs auf weniger als 80 cm Breite eingeengt. Mit einem Kinderwagen oder Rollstuhl ist der Weg nicht mehr passierbar. Mehrere Anwohner haben bereits Beschwerden geäußert.",
     "mangel", "Lindenstraße 20-45, 80331 München"),
]

NEUBAUTEN = [
    ("Neubau Fahrradparkhaus Hauptbahnhof – 500 gesicherte Stellplätze",
     "Der Hauptbahnhof verfügt über keinerlei gesicherte Fahrradabstellmöglichkeiten. Täglich kommen hunderte Pendler mit dem Rad, die ihre Fahrräder ungesichert am Straßenrand abstellen müssen. Ich beantrage den Bau eines überdachten, gesicherten Fahrradparkhauses mit mindestens 500 Stellplätzen direkt am Bahnhofsvorplatz.",
     "neubau", "Hauptbahnhof München, 80335 München"),
    ("Errichtung Bürgerzentrum Stadteil Neuperlach",
     "Im Stadtteil Neuperlach fehlt ein zentraler Begegnungsort für Bürgerinnen und Bürger. Ein Bürgerzentrum mit Veranstaltungsräumen, Beratungsangeboten, Café und Co-Working-Space würde die Gemeinschaft stärken und soziale Isolation bekämpfen. Geeignete städtische Grundstücke sind vorhanden.",
     "neubau", "Neuperlachers Stadtzentrum, 81737 München"),
    ("Kita-Neubau Westpark – 80 neue Plätze",
     "Im Bereich Westpark fehlen dringend Betreuungsplätze für Kinder unter 3 Jahren. Wartelisten bei bestehenden Einrichtungen sind auf 18 Monate angewachsen. Auf dem städtischen Grundstück an der Westparkstraße 22 könnte eine 4-gruppige Kita mit 80 Plätzen errichtet werden.",
     "neubau", "Westparkstraße 22, 81373 München"),
    ("Neubau Radschnellweg Innenstadt – Isarvorstadt",
     "Um den Radverkehr zu fördern und die Innenstadt zu entlasten, beantrage ich den Bau eines durchgehenden Radschnellwegs von der Isarvorstadt bis zum Marienplatz. Der Weg sollte von motorisiertem Verkehr vollständig getrennt sein und eine Breite von mindestens 3,5 m aufweisen.",
     "neubau", "Isarvorstadt – Marienplatz, 80469 München"),
    ("Seniorenwohnanlage mit Pflegebereich Pasing",
     "Die demografische Entwicklung im Stadtteil Pasing zeigt einen wachsenden Bedarf an altersgerechtem Wohnraum. Ich beantrage den Bau einer gemischten Seniorenwohnanlage mit 60 betreuten Wohnungen und einem integrierten Pflegebereich für 30 Personen.",
     "neubau", "Pasing, 81241 München"),
]

VORSCHLAEGE = [
    ("Einführung kostenloses WLAN in allen städtischen Parks",
     "In Zeiten der Digitalisierung sollte öffentliches WLAN eine Selbstverständlichkeit sein. Ich schlage vor, in allen 20 größeren städtischen Parks kostenloses WLAN-Netz einzurichten. Dies fördert die Teilhabe aller Bürger, besonders junger Menschen und sozial schwächerer Gruppen.",
     "vorschlag", "Alle städtischen Parks, München"),
    ("Einführung Bürgerbudget – 500.000 € direkte Mitbestimmung",
     "Andere Städte machen es vor: Mit einem Bürgerbudget von 500.000 € jährlich können Bürgerinnen und Bürger direkt über Projekte in ihrem Viertel abstimmen. Ich schlage ein transparentes Online-Verfahren vor, das alle Altersgruppen einbezieht und niedrigschwellig zugänglich ist.",
     "vorschlag", "Stadtgebiet München"),
    ("Nacht-Bürgerbus für Randgebiete freitags und samstags",
     "In den Außenbezirken endet der öffentliche Nahverkehr bereits um 23 Uhr. Ich schlage die Einführung eines Nacht-Bürgerbusses an Wochenenden vor, der die wichtigsten Wohngebiete mit dem Stadtzentrum verbindet. Dies würde Taxikosten senken und die Verkehrssicherheit erhöhen.",
     "vorschlag", "Außenbezirke München"),
    ("Repair-Café Netzwerk – Reparieren statt Wegwerfen",
     "Um Ressourcen zu schonen und die Gemeinschaft zu stärken, schlage ich ein städtisch gefördertes Netzwerk von Repair-Cafés vor. Monatliche Veranstaltungen in jedem Stadtbezirk, wo Bürger mit ehrenamtlicher Hilfe Elektrogeräte, Kleidung und mehr reparieren können.",
     "vorschlag", "Alle Stadtbezirke, München"),
]

BESCHWERDEN = [
    ("Dauerparker blockieren Feuerwehrzufahrt Bergstraße 8",
     "Vor der Bergstraße 8 parken regelmäßig Fahrzeuge in der gekennzeichneten Feuerwehrzufahrt, sodass diese im Notfall nicht nutzbar wäre. Trotz mehrfacher Meldung beim Ordnungsamt ändert sich nichts. Ich bitte um verstärkte Kontrollen und konsequentes Abschleppen.",
     "beschwerde", "Bergstraße 8, 80339 München"),
    ("Lärmbelästigung Gaststätte Mondlicht – Nachtbetrieb bis 4 Uhr",
     "Die Gaststätte Mondlicht in der Kellerstraße 5 betreibt seit Monaten einen Außenbereich bis 4 Uhr morgens mit Livemusik. Trotz Beschwerden der Anwohner und mehrfacher Polizeieinsätze hält sich der Betreiber nicht an die Sperrzeiten. Die Lebensqualität im gesamten Quartier leidet erheblich.",
     "beschwerde", "Kellerstraße 5, 80469 München"),
    ("Illegale Müllentsorgung Industriegebiet West – täglich",
     "Im Industriegebiet West werden täglich illegal Müllsäcke, Sperrmüll und zum Teil auch Sondermüll entsorgt. Die Situation hat sich in den letzten Monaten dramatisch verschlimmert. Ich bitte um Videoüberwachung und konsequente Verfolgung der Verursacher.",
     "beschwerde", "Industriegebiet West, München"),
]

ANFRAGEN = [
    ("Antrag auf Einrichtung einer Tempo-30-Zone Schulstraße",
     "Im Bereich der Schulstraße fahren trotz der Nähe zur Grundschule viele Fahrzeuge mit deutlich überhöhter Geschwindigkeit. Ich beantrage die Einrichtung einer Tempo-30-Zone vom Kreisverkehr bis zum Schulgebäude sowie die Aufstellung zusätzlicher Warnschilder.",
     "anfrage", "Schulstraße, 80331 München"),
    ("Anfrage: Barrierefreiheit U-Bahnhof Maxvorstadt",
     "Der U-Bahnhof Maxvorstadt verfügt noch immer über keinen funktionsfähigen Aufzug. Für Menschen mit Behinderung, ältere Bürger und Eltern mit Kinderwagen ist der Bahnhof daher nicht nutzbar. Wann ist die Nachrüstung mit einem Aufzug geplant?",
     "anfrage", "U-Bahnhof Maxvorstadt, München"),
    ("Anfrage: Öffnungszeiten Bürgerbüro – Abendöffnung gewünscht",
     "Das Bürgerbüro ist montags bis freitags von 8-16 Uhr geöffnet. Für Berufstätige ist es nahezu unmöglich, in dieser Zeit einen Termin wahrzunehmen. Ich frage an, ob eine Abendöffnung bis 19 Uhr an zwei Tagen pro Woche möglich wäre.",
     "anfrage", "Bürgerbüro, Marienplatz, München"),
]

UMWELT = [
    ("Schutz der Isarauen – Bebauung verhindern",
     "Die geplante Bebauung der nördlichen Isarauen würde ein einzigartiges Ökosystem dauerhaft zerstören. Die Isarauen sind Lebensraum für über 300 Vogelarten und dienen als natürliche Hochwasserschutzzone. Ich beantrage ein dauerhaftes Bauverbot und die Ausweisung als Naturschutzgebiet.",
     "umwelt", "Isarauen Nord, München"),
    ("Pflanzung von 1000 Stadtbäumen bis 2026",
     "Studien belegen, dass Stadtbäume die Luftqualität verbessern, Hitzeinsseln reduzieren und das Wohlbefinden der Bewohner steigern. Ich schlage ein Programm zur Pflanzung von 1000 neuen Bäumen in den nächsten zwei Jahren vor, mit Fokus auf hitzebelastete Stadtbereiche.",
     "umwelt", "Stadtgebiet München"),
    ("Renaturierung Stadtbach Dachauer Straße",
     "Der Stadtbach an der Dachauer Straße wurde in den 1960er Jahren in ein Betonbett gezwungen und ist seitdem ökologisch tot. Eine Renaturierung würde das Stadtbild aufwerten, Artenvielfalt fördern und als natürliche Klimaanlage wirken. Ähnliche Projekte in anderen Städten waren enorm erfolgreich.",
     "umwelt", "Dachauer Straße, 80335 München"),
]

ALL_TEMPLATES = MANGELMELDER + NEUBAUTEN + VORSCHLAEGE + BESCHWERDEN + ANFRAGEN + UMWELT

STATUS_FLOW = [
    'eingereicht', 'vorpruefung', 'in_bearbeitung',
    'beteiligung', 'entscheidung', 'entschieden', 'abgeschlossen',
]

ENTSCHEIDUNGEN = [
    ("genehmigt",
     "Nach eingehender Prüfung und unter Berücksichtigung der Bürgerbeteiligung wird dem Antrag vollumfänglich stattgegeben. Die Maßnahme entspricht dem öffentlichen Interesse und ist haushaltstechnisch umsetzbar.",
     "Die Umsetzung erfolgt im Rahmen des nächsten Haushaltsplans. Die zuständige Fachabteilung wird unverzüglich beauftragt."),
    ("abgelehnt",
     "Der Antrag muss leider abgelehnt werden. Die geplante Maßnahme steht im Widerspruch zu übergeordneten Planungszielen und ist im aktuellen Haushaltsjahr nicht finanzierbar.",
     ""),
    ("teilgenehmigt",
     "Dem Antrag wird in wesentlichen Teilen entsprochen. Einzelne Punkte können aufgrund rechtlicher und finanzieller Einschränkungen nicht umgesetzt werden.",
     "Die genehmigten Teilmaßnahmen werden priorisiert und in den Jahresplan aufgenommen."),
    ("vertagt",
     "Die Entscheidung wird auf die nächste Sitzungsperiode vertagt. Es sind noch ergänzende Gutachten einzuholen, die eine fundierte Entscheidungsgrundlage liefern.",
     ""),
]

KOMMENTARE_BUERGER = [
    "Ich unterstütze dieses Anliegen vollständig! Das Problem besteht schon seit Jahren und ich freue mich, dass endlich etwas unternommen wird.",
    "Danke, dass Sie dieses Thema ansprechen. Mir ist es ähnlich ergangen, ich habe das Problem schon mehrfach gemeldet.",
    "Ich wohne direkt in der Nähe und kann die Schilderung nur bestätigen. Bitte schnell handeln!",
    "Sehr wichtiges Anliegen. Auch meine Kinder sind betroffen. Ich hoffe auf eine rasche Lösung.",
    "Das Problem betrifft nicht nur diese Straße, sondern die gesamte Umgebung. Eine umfassendere Lösung wäre wünschenswert.",
    "Ich war skeptisch, aber nach Lektüre der Beschreibung sehe ich den Handlungsbedarf ein.",
    "Bitte auch die benachbarte Situation in die Lösung einbeziehen – es gibt dort ähnliche Probleme.",
    "Gut dokumentiert! So sollten alle Anliegen eingereicht werden. Das erleichtert die Bearbeitung.",
]

KOMMENTARE_BEHOERDE = [
    "Das Anliegen wurde aufgenommen und wird im Rahmen unserer Kapazitäten schnellstmöglich bearbeitet. Wir danken für Ihren Hinweis.",
    "Die Fachabteilung wurde mit der Prüfung beauftragt. Ein Ortstermin ist für die nächste Woche geplant.",
    "Nach erster Einschätzung besteht tatsächlich Handlungsbedarf. Wir werden das Anliegen mit hoher Priorität behandeln.",
    "Die zuständige Abteilung hat den Antrag geprüft und stimmt der Notwendigkeit einer Intervention zu.",
    "Wir haben die Situation vor Ort besichtigt und nehmen den Sachverhalt sehr ernst. Weitere Maßnahmen werden eingeleitet.",
]


class Command(BaseCommand):
    help = 'Erstellt realistische Demo-Daten für das BürgerPortal (10 Jahre)'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Alle vorhandenen Daten löschen')

    @transaction.atomic
    def handle(self, *args, **options):
        from accounts.models import CustomUser
        from portal.models import (Antrag, WorkflowSchritt, Kommentar,
                                   Abstimmung, Entscheidung, Benachrichtigung,
                                   WORKFLOW_TEMPLATE)

        if options['clear']:
            self.stdout.write('🗑  Lösche vorhandene Daten …')
            Benachrichtigung.objects.all().delete()
            Entscheidung.objects.all().delete()
            Abstimmung.objects.all().delete()
            Kommentar.objects.all().delete()
            WorkflowSchritt.objects.all().delete()
            Antrag.objects.all().delete()
            CustomUser.objects.filter(is_superuser=False).delete()

        self.stdout.write('👤  Erstelle Benutzer …')

        # ── Bürger ──
        buerger_data = [
            ('max.mueller', 'Max', 'Müller', 'max.mueller@beispiel.de', '80331', 'München'),
            ('anna.schmidt', 'Anna', 'Schmidt', 'anna.schmidt@beispiel.de', '80469', 'München'),
            ('thomas.weber', 'Thomas', 'Weber', 'thomas.weber@beispiel.de', '80538', 'München'),
            ('julia.bauer', 'Julia', 'Bauer', 'julia.bauer@beispiel.de', '81737', 'München'),
        ]
        buerger = []
        for username, vn, nn, mail, plz, ort in buerger_data:
            u, _ = CustomUser.objects.get_or_create(username=username, defaults={
                'email': mail, 'vorname': vn, 'nachname': nn,
                'first_name': vn, 'last_name': nn,
                'rolle': 'buerger', 'verifiziert': True,
                'strasse': f'Musterstraße {random.randint(1, 50)}',
                'plz': plz, 'ort': ort,
            })
            u.set_password('demo1234')
            u.save()
            buerger.append(u)

        # ── Amtsträger ──
        amt_data = [
            ('dr.fischer', 'Dr. Hans', 'Fischer', 'h.fischer@muenchen.de', 'Baurechtsamt',
             'Abteilungsleiter Städtebau'),
            ('sabine.klein', 'Sabine', 'Klein', 's.klein@muenchen.de', 'Tiefbauamt', 'Sachbearbeiterin Infrastruktur'),
            ('michael.vogel', 'Michael', 'Vogel', 'm.vogel@muenchen.de', 'Umweltamt', 'Sachbearbeiter Grünflächen'),
        ]
        amtstraeger = []
        for username, vn, nn, mail, abt, bez in amt_data:
            u, _ = CustomUser.objects.get_or_create(username=username, defaults={
                'email': mail, 'vorname': vn, 'nachname': nn,
                'first_name': vn, 'last_name': nn,
                'rolle': 'amtstraeger', 'verifiziert': True,
                'behoerde': 'Landeshauptstadt München',
                'abteilung': abt, 'dienstbezeichnung': bez,
            })
            u.set_password('demo1234')
            u.save()
            amtstraeger.append(u)

        # ── Admin ──
        admin, _ = CustomUser.objects.get_or_create(username='admin', defaults={
            'email': 'admin@buergerportal.de', 'vorname': 'Portal',
            'nachname': 'Administrator', 'first_name': 'Portal', 'last_name': 'Administrator',
            'rolle': 'admin', 'verifiziert': True, 'is_staff': True, 'is_superuser': True,
        })
        admin.set_password('admin1234')
        admin.save()

        self.stdout.write('📋  Erstelle Anträge (10 Jahre) …')

        # ── Year-by-year volume ──
        today = date.today()
        year_volumes = {
            today.year - 9: 4,
            today.year - 8: 6,
            today.year - 7: 7,
            today.year - 6: 9,
            today.year - 5: 11,
            today.year - 4: 13,
            today.year - 3: 15,
            today.year - 2: 17,
            today.year - 1: 19,
            today.year: 14,  # current year (partial)
        }

        # Status distribution by age: older → more resolved
        def pick_status(year):
            age = today.year - year
            if age >= 7:
                return random.choices(
                    ['abgeschlossen', 'abgelehnt', 'entschieden'],
                    weights=[55, 25, 20])[0]
            elif age >= 4:
                return random.choices(
                    ['abgeschlossen', 'entschieden', 'abgelehnt', 'beteiligung'],
                    weights=[40, 25, 20, 15])[0]
            elif age >= 2:
                return random.choices(
                    ['abgeschlossen', 'entschieden', 'in_bearbeitung', 'beteiligung', 'abgelehnt'],
                    weights=[25, 20, 25, 20, 10])[0]
            else:
                return random.choices(
                    ['eingereicht', 'vorpruefung', 'in_bearbeitung', 'beteiligung',
                     'entscheidung', 'entschieden', 'abgeschlossen'],
                    weights=[15, 15, 25, 20, 10, 10, 5])[0]

        all_antraege = []
        import random as rnd

        for year, count in year_volumes.items():
            pool = ALL_TEMPLATES * ((count // len(ALL_TEMPLATES)) + 2)
            templates = rnd.sample(pool, count)
            for idx, (titel, beschreibung, kat, standort) in enumerate(templates):
                # Random date within that year
                jan1 = date(year, 1, 1)
                dec31 = date(year, 12, 28) if year < today.year else today - timedelta(days=1)
                days_in_year = (dec31 - jan1).days
                created_date = jan1 + timedelta(days=rnd.randint(0, days_in_year))

                status = pick_status(year)
                prio = rnd.choices(
                    ['niedrig', 'mittel', 'hoch', 'kritisch'],
                    weights=[15, 45, 30, 10])[0]
                ersteller = rnd.choice(buerger)
                zugewiesen = rnd.choice(amtstraeger) if status not in ['eingereicht'] else None

                # Unique title: append year so same template in different years is distinguishable
                titel_mod = f"{titel} ({year})"

                import secrets
                akz = f"BP-{year}-{secrets.randbelow(90000) + 10000}"

                antrag = Antrag(
                    titel=titel_mod,
                    beschreibung=beschreibung,
                    kategorie=kat,
                    status=status,
                    prioritaet=prio,
                    ersteller=ersteller,
                    zugewiesen_an=zugewiesen,
                    standort=standort,
                    oeffentlich=True,
                    aktenzeichen=akz,
                    abstimmung_aktiv=(status == 'beteiligung'),
                )
                antrag.save()

                # ── Override created_at via update ──
                created_dt = datetime.combine(created_date, datetime.min.time().replace(
                    hour=rnd.randint(7, 18), minute=rnd.randint(0, 59)
                ))
                Antrag.objects.filter(pk=antrag.pk).update(
                    erstellt_am=timezone.make_aware(created_dt)
                )

                # ── Workflow Steps ──
                current_dl = created_date
                step_status_map = _build_step_statuses(status)

                for tpl in WORKFLOW_TEMPLATE:
                    current_dl += timedelta(days=tpl['tage'])
                    s_status = step_status_map.get(tpl['nr'], 'ausstehend')
                    done_at = None
                    if s_status == 'abgeschlossen':
                        done_dt = datetime.combine(
                            created_date + timedelta(days=tpl['tage'] - rnd.randint(0, 1)),
                            datetime.min.time().replace(hour=rnd.randint(8, 17), minute=rnd.randint(0, 59))
                        )
                        done_at = timezone.make_aware(done_dt)
                    WorkflowSchritt.objects.create(
                        antrag=antrag,
                        schritt_nr=tpl['nr'],
                        bezeichnung=tpl['bezeichnung'],
                        beschreibung=tpl['beschreibung'],
                        rolle_label=tpl['rolle_label'],
                        deadline=current_dl,
                        dauer_tage=tpl['tage'],
                        status=s_status,
                        abgeschlossen_am=done_at,
                        bearbeiter=zugewiesen if s_status in ('aktiv', 'abgeschlossen') and tpl['nr'] > 1 else None,
                        notiz=rnd.choice(['', '', rnd.choice([
                            'Ortstermin durchgeführt, Situation bestätigt.',
                            'Alle Unterlagen vollständig, Prüfung abgeschlossen.',
                            'Abstimmung gestartet, hohe Bürgerbeteiligung.',
                            'Gutachten liegt vor, Entscheidung vorbereitet.',
                        ])]) if s_status == 'abgeschlossen' else '',
                    )

                antrag.gesamtdeadline = current_dl
                Antrag.objects.filter(pk=antrag.pk).update(gesamtdeadline=current_dl)

                # ── Abstimmungen ──
                if status in ('beteiligung', 'entscheidung', 'entschieden', 'abgeschlossen'):
                    vote_buerger = rnd.sample(buerger, rnd.randint(1, len(buerger)))
                    for b in vote_buerger:
                        Abstimmung.objects.get_or_create(
                            antrag=antrag, buerger=b,
                            defaults={'stimme': rnd.choices(
                                ['dafuer', 'dagegen', 'enthalten'],
                                weights=[60, 25, 15])[0]}
                        )

                # ── Kommentare ──
                n_kommentare = rnd.randint(0, 5)
                for _ in range(n_kommentare):
                    k_autor = rnd.choice(buerger)
                    k_date = created_date + timedelta(days=rnd.randint(1, 20))
                    k = Kommentar(
                        antrag=antrag,
                        autor=k_autor,
                        text=rnd.choice(KOMMENTARE_BUERGER),
                        ist_behoerden_kommentar=False,
                        oeffentlich=True,
                    )
                    k.save()
                    k_dt = datetime.combine(k_date, datetime.min.time().replace(hour=rnd.randint(8, 20),
                                                                                minute=rnd.randint(0, 59)))
                    Kommentar.objects.filter(pk=k.pk).update(erstellt_am=timezone.make_aware(k_dt))

                # Behörden-Kommentar wenn in Bearbeitung oder weiter
                if status not in ('eingereicht',) and rnd.random() > 0.35:
                    amt = rnd.choice(amtstraeger)
                    k = Kommentar(
                        antrag=antrag, autor=amt,
                        text=rnd.choice(KOMMENTARE_BEHOERDE),
                        ist_behoerden_kommentar=True, oeffentlich=True,
                    )
                    k.save()

                # ── Entscheidung ──
                if status in ('entschieden', 'abgeschlossen'):
                    # Bias: abgeschlossen → mostly genehmigt/teilgenehmigt
                    if status == 'abgeschlossen':
                        ergebnis = rnd.choices(
                            ['genehmigt', 'teilgenehmigt', 'abgelehnt'],
                            weights=[55, 25, 20])[0]
                    else:
                        ergebnis = rnd.choices(
                            ['genehmigt', 'abgelehnt', 'teilgenehmigt', 'vertagt'],
                            weights=[40, 30, 20, 10])[0]
                    # Pick text block matching the chosen ergebnis
                    e_data = next(e for e in ENTSCHEIDUNGEN if e[0] == ergebnis)
                    Entscheidung.objects.get_or_create(
                        antrag=antrag,
                        defaults={
                            'amtstraeger': rnd.choice(amtstraeger),
                            'ergebnis': ergebnis,
                            'begruendung': e_data[1],
                            'massnahmen': e_data[2],
                            'frist': created_date + timedelta(days=rnd.randint(90, 365)),
                            'rechtsmittel': 'Gegen diese Entscheidung kann innerhalb von 4 Wochen Widerspruch beim zuständigen Verwaltungsgericht eingelegt werden.',
                        }
                    )

                all_antraege.append(antrag)

        self.stdout.write(self.style.SUCCESS(
            f'\n✅  Demo-Daten erstellt:\n'
            f'   {len(buerger)} Bürger, {len(amtstraeger)} Amtsträger, 1 Admin\n'
            f'   {Antrag.objects.count()} Anträge\n'
            f'   {WorkflowSchritt.objects.count()} Workflow-Schritte\n'
            f'   {Kommentar.objects.count()} Kommentare\n'
            f'   {Abstimmung.objects.count()} Abstimmungen\n'
            f'   {Entscheidung.objects.count()} Entscheidungen\n\n'
            f'   Login Bürger:     max.mueller / demo1234\n'
            f'   Login Amtsträger: dr.fischer / demo1234\n'
            f'   Login Admin:      admin / admin1234\n'
        ))


def _build_step_statuses(antrag_status):
    """Map antrag status → which workflow steps are done/active/pending."""
    flow_idx = {
        'eingereicht': 1,
        'vorpruefung': 2,
        'in_bearbeitung': 3,
        'beteiligung': 4,
        'entscheidung': 5,
        'entschieden': 6,
        'abgeschlossen': 7,
        'abgelehnt': 6,
        'zurueckgezogen': 1,
    }
    active_nr = flow_idx.get(antrag_status, 1)
    result = {}
    for nr in range(1, 8):
        if nr < active_nr:
            result[nr] = 'abgeschlossen'
        elif nr == active_nr:
            result[nr] = 'aktiv'
        else:
            result[nr] = 'ausstehend'
    return result
