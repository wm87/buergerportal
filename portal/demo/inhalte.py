"""Textbausteine der Demo: erfundene Anliegen an echten Leipziger Orten.

Die Orte dienen nur der Anschauung. Zustände, Entscheidungen und Personen sind frei
erfunden; Betriebe und Privatpersonen kommen bewusst nicht vor.
"""

from typing import NamedTuple


class Vorlage(NamedTuple):
    """Ein Anliegen, das an mehreren Orten vorkommen kann.

    ``{wo}`` steht im Text für den Ort mit Verhältniswort, etwa „am Südplatz“.
    """

    kategorie: str
    titel: str
    beschreibung: str
    orte: tuple[str, ...]


class Antwort(NamedTuple):
    """Eine Antwort der Behörde und wann sie stimmt.

    ``schritte`` nennt die laufenden Schritte, ``beitraege`` die Zahl der Bürgerbeiträge
    davor und ``frage`` den Beitrag, auf den sie eingeht.
    """

    schritte: range
    text: str
    beitraege: int = 0
    frage: str = ''

    @property
    def hat_bezug(self) -> bool:
        return bool(self.frage or self.beitraege)

    def passt(self, schritt: int, bisher: list[str]) -> bool:
        return (
            schritt in self.schritte
            and len(bisher) >= self.beitraege
            and (not self.frage or self.frage in bisher)
        )


VORLAGEN = (
    Vorlage(
        'mangel',
        'Tiefe Schlaglöcher {wo}',
        '{Wo} hat sich der Belag auf rund 30 Metern gelöst. Die Löcher sind bis zu acht Zentimeter tief. Wer mit dem Rad unterwegs ist, weicht in den fließenden Verkehr aus. Bei Regen sind die Stellen nicht mehr zu erkennen.',
        (
            'in der Georg-Schwarz-Straße',
            'in der Torgauer Straße',
            'in der Zschocherschen Straße',
            'in der Bornaischen Straße',
            'in der Mockauer Straße',
        ),
    ),
    Vorlage(
        'mangel',
        'Straßenlaternen ausgefallen {wo}',
        'Seit drei Wochen sind {wo} vier Laternen nacheinander dunkel. Der Weg wird morgens von Schulkindern und abends von vielen Menschen auf dem Heimweg genutzt. Ich bitte um Reparatur, bevor die Tage noch kürzer werden.',
        (
            'im Arthur-Bretschneider-Park',
            'im Volkspark Kleinzschocher',
            'im Täubchenweg',
            'in der Slevogtstraße',
            'im Rabet',
        ),
    ),
    Vorlage(
        'mangel',
        'Klettergerüst gesperrt: Spielplatz {wo}',
        'Das große Klettergerüst {wo} ist seit dem Frühjahr mit Flatterband abgesperrt. Ein Hinweis, wann es weitergeht, fehlt. An warmen Tagen drängen sich alle Kinder an zwei Schaukeln.',
        ('im Lene-Voigt-Park', 'im Mariannenpark', 'im Schönauer Park', 'im Friedenspark'),
    ),
    Vorlage(
        'mangel',
        'Gehweg durch Wurzeln angehoben {wo}',
        'Baumwurzeln haben die Gehwegplatten {wo} um mehrere Zentimeter angehoben. Mit Rollator oder Kinderwagen ist kein Durchkommen, eine Nachbarin ist bereits gestürzt. Die Bäume sollen bleiben, der Weg muss aber sicher sein.',
        (
            'in der Waldstraße',
            'in der Stieglitzstraße',
            'in der Naunhofer Straße',
            'in der Kantstraße',
        ),
    ),
    Vorlage(
        'mangel',
        'Fußgängerampel schaltet zu kurz {wo}',
        'Die Grünphase {wo} reicht nicht aus, um die Fahrbahn in normalem Tempo zu überqueren. Ältere Menschen bleiben regelmäßig auf der Mittelinsel stehen, zwischen Autos und Straßenbahn. Bitte prüfen Sie eine längere Schaltung.',
        ('am Waldplatz', 'am Connewitzer Kreuz', 'in der Prager Straße', 'in der Ratzelstraße'),
    ),
    Vorlage(
        'mangel',
        'Radweg endet ohne Überleitung {wo}',
        'Der Radweg {wo} hört unvermittelt an einer Bordsteinkante auf. Wer weiterfahren will, muss ohne Markierung in den Autoverkehr einfädeln. Eine abgesenkte Kante und ein Schutzstreifen würden genügen.',
        ('in der Dresdner Straße', 'in der Lützner Straße', 'in der Delitzscher Straße'),
    ),
    Vorlage(
        'mangel',
        'Wartehäuschen beschädigt {wo}',
        'An der Haltestelle {wo} fehlen zwei Glasscheiben, die Sitzbank ist herausgerissen. Bei Wind und Regen gibt es keinen Schutz mehr. Auf dem Boden liegen noch Splitter.',
        ('am Huygensplatz', 'in der Wittenberger Straße', 'in der Holzhäuser Straße'),
    ),
    Vorlage(
        'mangel',
        'Brückengeländer lose {wo}',
        'Am Brückengeländer {wo} haben sich mehrere Streben gelöst, eine Lücke ist breit genug für ein Kleinkind. Darunter geht es mehrere Meter in die Tiefe. Bitte sofort sichern.',
        ('am Karl-Heine-Kanal', 'am Elsterflutbett'),
    ),
    Vorlage(
        'mangel',
        'Regenwasser staut sich {wo}',
        'Nach jedem kräftigen Regen steht {wo} das Wasser knöchelhoch auf Fahrbahn und Gehweg. Die Einläufe sind offenbar verstopft. Im Winter wird daraus eine Eisfläche.',
        ('in der Antonienstraße', 'in der Georg-Schumann-Straße', 'in der Arno-Nitzsche-Straße'),
    ),
    Vorlage(
        'neubau',
        'Begegnungszentrum für das Viertel {wo}',
        '{Wo} fehlt ein Ort, an dem sich Nachbarn ohne Verzehrzwang treffen können. Ich schlage ein offenes Haus mit Beratung, Hausaufgabenhilfe und einem Saal für Vereine vor. Es soll auch abends und am Wochenende öffnen.',
        ('am Volkmarsdorfer Markt', 'in der Stuttgarter Allee', 'in der Theodor-Heuss-Straße'),
    ),
    Vorlage(
        'neubau',
        'Überdachte Fahrradstellplätze {wo}',
        '{Wo} stehen täglich mehrere hundert Räder an Laternen, Geländern und Bäumen. Ein überdachtes, beleuchtetes Parkhaus für Fahrräder würde Platz auf den Gehwegen schaffen und Diebstähle erschweren.',
        ('am Willy-Brandt-Platz', 'am Bayerischen Platz', 'am Lindenauer Markt'),
    ),
    Vorlage(
        'neubau',
        'Neue Kita {wo}',
        'Viele junge Familien sind in den letzten Jahren hergezogen, freie Betreuungsplätze gibt es im Umkreis kaum. Auf der städtischen Fläche {wo} wäre Raum für eine Kita mit 90 Plätzen und großem Garten.',
        (
            'in der Kurt-Eisner-Straße',
            'in der Landsberger Straße',
            'in der Sommerfelder Straße',
            'in der Dieskaustraße',
        ),
    ),
    Vorlage(
        'neubau',
        'Brücke für Fußgänger und Radfahrer {wo}',
        'Der nächste Übergang ist {wo} mehr als einen Kilometer entfernt. Eine schmale Brücke nur für Menschen zu Fuß und mit dem Rad würde zwei Stadtteile verbinden und Schulwege deutlich verkürzen.',
        ('am Elsterflutbett', 'an der Parthe', 'am Karl-Heine-Kanal'),
    ),
    Vorlage(
        'neubau',
        'Bolzplatz und Skateanlage {wo}',
        'Jugendliche haben {wo} kaum Orte, an denen sie willkommen sind. Ein eingezäunter Bolzplatz und eine kleine Betonanlage für Skateboards wären das ganze Jahr nutzbar. Wir helfen gern bei der Planung mit.',
        ('im Rabet', 'in der Ratzelstraße', 'im Arthur-Bretschneider-Park'),
    ),
    Vorlage(
        'neubau',
        'Geschützter Radweg {wo}',
        '{Wo} teilen sich Straßenbahn, Lieferverkehr und Fahrräder eine enge Fahrbahn. Ein baulich getrennter Radweg würde allen helfen, auch dem Autoverkehr. Ich beantrage eine Planung auf ganzer Länge.',
        (
            'in der Eisenbahnstraße',
            'in der Prager Straße',
            'in der Georg-Schumann-Straße',
            'in der Käthe-Kollwitz-Straße',
        ),
    ),
    Vorlage(
        'neubau',
        'Bezahlbare Seniorenwohnungen {wo}',
        'Wer im Alter eine kleinere, barrierefreie Wohnung sucht, muss oft den Stadtteil verlassen. {Wo} liegt ein städtisches Grundstück seit Jahren brach. Dort könnten 60 Wohnungen mit Gemeinschaftsraum entstehen.',
        ('in der Merseburger Straße', 'in der Permoserstraße', 'in der Max-Liebermann-Straße'),
    ),
    Vorlage(
        'neubau',
        'Öffentliche Toilette {wo}',
        'An schönen Tagen sind {wo} hunderte Menschen unterwegs, eine öffentliche Toilette gibt es nicht. Darunter leiden vor allem Familien, Ältere und die Grünanlagen. Ich wünsche mir eine barrierefreie, kostenlose Anlage.',
        ('im Clara-Zetkin-Park', 'am Lindenauer Markt', 'am Cospudener See', 'im Rosental'),
    ),
    Vorlage(
        'vorschlag',
        'Trinkbrunnen {wo}',
        'Die Sommer werden heißer, kostenloses Trinkwasser gibt es unterwegs kaum. Ein Brunnen {wo} würde allen helfen, die viel zu Fuß unterwegs sind, und nebenbei Plastikflaschen sparen.',
        ('am Augustusplatz', 'am Südplatz', 'am Stannebeinplatz', 'im Rabet'),
    ),
    Vorlage(
        'vorschlag',
        'Autofreier Sonntag {wo}',
        'Einmal im Monat könnte {wo} die Fahrbahn den Menschen gehören: mit Tischen vor den Häusern, Spielen und Musik. Anlieger und Rettungsdienste behalten Zufahrt. Ein Versuch über einen Sommer würde zeigen, ob es trägt.',
        (
            'in der Karl-Heine-Straße',
            'in der Karl-Liebknecht-Straße',
            'in der Georg-Schwarz-Straße',
        ),
    ),
    Vorlage(
        'vorschlag',
        'Öffentlicher Bücherschrank {wo}',
        'Bücher tauschen statt wegwerfen: Ein wetterfester Schrank {wo} wäre Tag und Nacht zugänglich. Drei Nachbarinnen haben schon zugesagt, ihn zu pflegen. Die Stadt müsste nur den Standort genehmigen.',
        ('am Huygensplatz', 'am Liviaplatz', 'am Eutritzscher Markt', 'am Albrecht-Dürer-Platz'),
    ),
    Vorlage(
        'vorschlag',
        'Mehr Sitzbänke mit Lehne {wo}',
        'Viele ältere Menschen schaffen den Weg {wo} nur mit Pausen. Es fehlen Bänke mit Rücken- und Armlehnen, am besten im Schatten und alle 150 Meter. Vier Standorte habe ich mir schon angesehen.',
        ('in der Stuttgarter Allee', 'im Friedenspark', 'am Auensee', 'im Johannapark'),
    ),
    Vorlage(
        'vorschlag',
        'Feierabendmarkt {wo}',
        'Die Wochenmärkte schließen, bevor die meisten Berufstätigen Feierabend haben. Ein Markt {wo} einmal pro Woche von 16 bis 20 Uhr würde regionale Erzeuger stärken und den Platz beleben.',
        ('am Wiedebachplatz', 'am Eutritzscher Markt', 'am Liebertwolkwitzer Markt'),
    ),
    Vorlage(
        'vorschlag',
        'Offene Reparaturwerkstatt {wo}',
        'Toaster, Fahrräder, Hosen: Vieles landet im Müll, obwohl es sich leicht reparieren ließe. Ich schlage {wo} eine Werkstatt mit Werkzeug und ehrenamtlicher Hilfe vor. Ein leerer städtischer Raum würde reichen.',
        ('in der Eisenbahnstraße', 'in der Zschocherschen Straße'),
    ),
    Vorlage(
        'vorschlag',
        'Sommerkino unter freiem Himmel {wo}',
        'An fünf Abenden im August könnte {wo} eine Leinwand stehen: Eintritt frei, Decken mitbringen, Schluss um 23 Uhr. Das bringt Menschen zusammen, die sich sonst nicht begegnen.',
        ('im Palmengarten', 'im Mariannenpark'),
    ),
    Vorlage(
        'vorschlag',
        'Nachtbus am Wochenende {wo}',
        'Freitags und samstags fährt nach Mitternacht {wo} kein Bus mehr. Wer in der Stadt arbeitet oder feiert, ist auf ein Taxi angewiesen. Eine Fahrt pro Stunde bis vier Uhr würde schon viel verändern.',
        ('am Liebertwolkwitzer Markt', 'in der Seehausener Straße', 'in der Linkelstraße'),
    ),
    Vorlage(
        'beschwerde',
        'Zugeparkte Feuerwehrzufahrt {wo}',
        'Fast jeden Abend steht {wo} mindestens ein Auto in der gekennzeichneten Feuerwehrzufahrt. Bei einem Brand ginge wertvolle Zeit verloren. Ich bitte um regelmäßige Kontrollen auch nach 20 Uhr.',
        ('in der Könneritzstraße', 'in der Gohliser Straße', 'in der Riebeckstraße'),
    ),
    Vorlage(
        'beschwerde',
        'Immer wieder Sperrmüll {wo}',
        '{Wo} werden seit Monaten Matratzen, Kühlschränke und Farbeimer abgeladen. Kaum ist geräumt, liegt der nächste Haufen da. Bessere Beleuchtung und ein Hinweis auf die kostenlose Abholung könnten helfen.',
        (
            'in der Volbedingstraße',
            'in der Industriestraße',
            'in der Engertstraße',
            'in der Hans-Driesch-Straße',
        ),
    ),
    Vorlage(
        'beschwerde',
        'Es wird viel zu schnell gefahren {wo}',
        '{Wo} hält sich kaum jemand an die erlaubte Geschwindigkeit, besonders früh und spät. Ein Schulweg kreuzt die Straße. Ich bitte um Messungen und eine Anzeige, die das Tempo sichtbar macht.',
        (
            'in der Linkelstraße',
            'in der Zweinaundorfer Straße',
            'in der Rödelstraße',
            'in der Sommerfelder Straße',
        ),
    ),
    Vorlage(
        'beschwerde',
        'Kehrmaschine vor sechs Uhr morgens {wo}',
        'Zweimal pro Woche beginnt die Reinigung {wo} noch vor sechs Uhr. Danach ist für die Anwohnenden an Schlaf nicht mehr zu denken. Eine Stunde später würde niemanden stören.',
        ('am Nikolaikirchhof', 'am Burgplatz'),
    ),
    Vorlage(
        'beschwerde',
        'Überfüllte Papierkörbe {wo}',
        'An jedem warmen Wochenende quellen {wo} die Papierkörbe über, Krähen und Füchse verteilen den Rest. Größere Behälter und eine zusätzliche Leerung am Sonntagabend würden das Problem lösen.',
        ('im Clara-Zetkin-Park', 'am Cospudener See', 'am Kulkwitzer See', 'im Johannapark'),
    ),
    Vorlage(
        'beschwerde',
        'Leihroller blockieren den Gehweg {wo}',
        '{Wo} liegen täglich Leihroller quer über dem Gehweg und auf den Leitstreifen. Für blinde Menschen ist das gefährlich. Feste Abstellflächen wie in anderen Städten wären eine einfache Lösung.',
        ('am Augustusplatz', 'am Südplatz', 'am Waldplatz', 'am Wilhelm-Leuschner-Platz'),
    ),
    Vorlage(
        'beschwerde',
        'Baustelle ohne sicheren Fußweg {wo}',
        'Seit Beginn der Bauarbeiten endet der Gehweg {wo} an einem Zaun. Eine Umleitung ist nicht ausgeschildert, die meisten laufen auf der Fahrbahn. Bitte richten Sie einen geschützten Notweg ein.',
        ('in der Harkortstraße', 'in der Arthur-Hoffmann-Straße', 'in der Richard-Lehmann-Straße'),
    ),
    Vorlage(
        'anfrage',
        'Ist Tempo 30 {wo} möglich?',
        '{Wo} liegen eine Schule, zwei Kitas und ein Pflegeheim dicht beieinander. Welche Voraussetzungen müssen für Tempo 30 erfüllt sein, und wurde das schon geprüft? Über eine Einschätzung mit Zeitplan würde ich mich freuen.',
        (
            'in der Kurt-Eisner-Straße',
            'in der Wittenberger Straße',
            'in der Stötteritzer Straße',
            'in der Seehausener Straße',
        ),
    ),
    Vorlage(
        'anfrage',
        'Wann wird die Haltestelle {wo} barrierefrei?',
        'Der Einstieg in die Straßenbahn ist {wo} nur über eine hohe Stufe möglich. Mit dem Rollstuhl bin ich auf fremde Hilfe angewiesen. Gibt es schon einen Termin für den Umbau?',
        ('am Adler', 'am Stannebeinplatz', 'am Wiedebachplatz'),
    ),
    Vorlage(
        'anfrage',
        'Wann wird die Fahrbahn {wo} saniert?',
        '{Wo} wird seit Jahren nur geflickt. Ist eine grundhafte Sanierung geplant, und werden Radwege und Bäume dabei mitgedacht? Bitte nennen Sie den aktuellen Stand der Planung.',
        ('in der Dieskaustraße', 'in der Rückmarsdorfer Straße', 'in der Gorkistraße'),
    ),
    Vorlage(
        'anfrage',
        'Abendtermine im Bürgerbüro {wo}',
        'Wer tagsüber arbeitet, bekommt {wo} kaum einen Termin. Wäre an zwei Tagen pro Woche eine Öffnung bis 20 Uhr denkbar? Auch ein Samstag im Monat würde vielen helfen.',
        ('am Burgplatz', 'in der Stuttgarter Allee', 'in der Heiterblickallee'),
    ),
    Vorlage(
        'anfrage',
        'Ist ein Zebrastreifen {wo} geplant?',
        'Viele Kinder überqueren {wo} allein die Straße, um zur Schule zu kommen. Gibt es Pläne für einen Zebrastreifen? Falls nicht: Was müssten wir als Elternvertretung einreichen?',
        ('in der Slevogtstraße', 'in der Breisgaustraße', 'in der Naunhofer Straße'),
    ),
    Vorlage(
        'umwelt',
        'Baumscheiben gemeinsam bepflanzen {wo}',
        'Rund um die Straßenbäume {wo} ist der Boden kahl und festgetreten. Wir sind elf Nachbarn und würden die Flächen bepflanzen und gießen. Dafür brauchen wir eine Genehmigung und einfache Einfassungen.',
        (
            'in der Eisenbahnstraße',
            'in der Lützner Straße',
            'in der Riebeckstraße',
            'in der Antonienstraße',
        ),
    ),
    Vorlage(
        'umwelt',
        'Neue Straßenbäume {wo}',
        '{Wo} heizen sich Asphalt und Fassaden im Sommer stark auf, Schatten gibt es kaum. Ich wünsche mir 40 neue Bäume, die Trockenheit vertragen, und dazu Regenwasser aus den Fallrohren.',
        (
            'in der Torgauer Straße',
            'in der Brünner Straße',
            'in der Permoserstraße',
            'in der Ossietzkystraße',
        ),
    ),
    Vorlage(
        'umwelt',
        'Blühwiese statt Rasen {wo}',
        'Ein Teil der Rasenflächen {wo} wird kaum genutzt, aber alle drei Wochen gemäht. Eine Wiese aus heimischen Wildblumen bräuchte zwei Schnitte im Jahr und böte Insekten Nahrung. Liegewiese und Wege bleiben frei.',
        (
            'im Friedenspark',
            'im Stünzer Park',
            'im Volkspark Kleinzschocher',
            'im Robert-Koch-Park',
        ),
    ),
    Vorlage(
        'umwelt',
        'Schutz für wandernde Amphibien {wo}',
        'Jedes Frühjahr überqueren {wo} hunderte Kröten und Molche die Wege zu ihren Laichgewässern, viele werden überfahren. Mobile Zäune und eine Sperrung in den Abendstunden von März bis April würden sie schützen.',
        ('im Rosental', 'am Auensee', 'an der Nonne'),
    ),
    Vorlage(
        'umwelt',
        'Naturnahes Ufer {wo}',
        'Das Ufer {wo} ist auf langen Strecken mit Steinen befestigt. Flache Buchten mit Schilf und Weiden wären Lebensraum für Fische und Eisvögel und hielten bei Hochwasser Wasser zurück.',
        ('am Elsterflutbett', 'an der Parthe', 'am Karl-Heine-Kanal'),
    ),
    Vorlage(
        'umwelt',
        'Mehr Schatten {wo}',
        '{Wo} werden im Hochsommer über 40 Grad gemessen, Sitzplätze liegen in der prallen Sonne. Große Bäume, Sonnensegel und ein flacher Wasserlauf würden den Platz auch an Hitzetagen nutzbar machen.',
        (
            'am Wilhelm-Leuschner-Platz',
            'am Augustusplatz',
            'am Lindenauer Markt',
            'in der Stuttgarter Allee',
        ),
    ),
    Vorlage(
        'umwelt',
        'Weniger Streusalz auf den Wegen {wo}',
        'Im letzten Winter wurde {wo} trotz milder Temperaturen mehrfach Salz gestreut. An den Bäumen sind die Schäden schon zu sehen. Splitt oder Sand wären auf diesen Wegen ausreichend.',
        ('im Palmengarten', 'im Wildpark'),
    ),
)

ENTSCHEIDUNGEN = [
    (
        'genehmigt',
        'Nach eingehender Prüfung und unter Berücksichtigung der Bürgerbeteiligung wird dem Antrag vollumfänglich stattgegeben. Die Maßnahme entspricht dem öffentlichen Interesse und ist haushaltstechnisch umsetzbar.',
        'Die Umsetzung erfolgt im Rahmen des nächsten Haushaltsplans. Die zuständige Fachabteilung wird unverzüglich beauftragt.',
    ),
    (
        'abgelehnt',
        'Der Antrag muss leider abgelehnt werden. Die geplante Maßnahme steht im Widerspruch zu übergeordneten Planungszielen und ist im aktuellen Haushaltsjahr nicht finanzierbar.',
        '',
    ),
    (
        'teilgenehmigt',
        'Dem Antrag wird in wesentlichen Teilen entsprochen. Einzelne Punkte können aufgrund rechtlicher und finanzieller Einschränkungen nicht umgesetzt werden.',
        'Die genehmigten Teilmaßnahmen werden priorisiert und in den Jahresplan aufgenommen.',
    ),
    (
        'weitergeleitet',
        'Für diese Maßnahme ist nicht die Stadt zuständig, sondern der Freistaat Sachsen als Eigentümer der Fläche. Wir haben den Vorgang mit einer befürwortenden Stellungnahme dorthin weitergeleitet.',
        '',
    ),
]

KOSTENFRAGE = 'Mich würden die Kosten interessieren. Gibt es dazu schon eine Schätzung?'
ZEITFRAGE = 'Gibt es schon einen Zeitplan? Hier warten viele darauf.'
# Die Beiträge erscheinen zu jedem Thema und in jedem Schritt und setzen deshalb nichts voraus.
KOMMENTARE_BUERGER = [
    'Das kann ich nur bestätigen, ich gehe hier jeden Tag vorbei.',
    'Danke fürs Aufschreiben. Ich habe das Thema schon vor einem Jahr angesprochen.',
    'Unterstütze ich voll. Bitte halten Sie uns hier auf dem Laufenden.',
    KOSTENFRAGE,
    'Ich war erst skeptisch, die Begründung hat mich aber überzeugt.',
    'Bitte die Anlieger früh einbeziehen, dann gibt es später weniger Ärger.',
    'Unsere Hausgemeinschaft macht gern mit, wenn Hilfe gebraucht wird.',
    'Gibt es Erfahrungen aus anderen Stadtteilen? In Schleußig wurde etwas Ähnliches gemacht.',
    'Ich sehe das anders: Es gibt in der Gegend dringendere Probleme.',
    'Mit zwei kleinen Kindern kann ich nur sagen: höchste Zeit!',
    ZEITFRAGE,
    'Gut beschrieben. Vielleicht noch ein Foto ergänzen, dann wird es noch deutlicher.',
    'Wichtig wäre mir, dass es nicht bei einer Ankündigung bleibt.',
    'Ich bin dafür und habe es in der Nachbarschaft weitererzählt.',
]

ANTWORTEN = (
    Antwort(
        range(1, 3),
        'Vielen Dank, Ihre Angaben sind angekommen. Wir prüfen gerade, ob alles Nötige vorliegt.',
    ),
    Antwort(
        range(1, 4),
        'Vielen Dank für Ihr Anliegen. Es liegt jetzt bei der zuständigen Fachabteilung, den Stand sehen Sie jederzeit im Bearbeitungsablauf.',
    ),
    Antwort(
        range(3, 4),
        'Wir klären gerade, was technisch und rechtlich möglich ist. Danach können alle abstimmen.',
    ),
    Antwort(
        range(3, 4),
        'Wir haben uns die Lage angesehen und holen jetzt die Stellungnahmen der beteiligten Ämter ein.',
    ),
    Antwort(
        range(4, 5),
        'Die fachliche Prüfung ist abgeschlossen. Jetzt sind Sie gefragt: Stimmen Sie ab und schreiben Sie uns, was Ihnen wichtig ist.',
    ),
    Antwort(
        range(4, 5),
        'Die Abstimmung läuft. Das Ergebnis fließt in unsere Entscheidung ein.',
    ),
    Antwort(
        range(4, 6),
        'Danke für die vielen Rückmeldungen. Sie fließen in die Vorbereitung der Entscheidung ein.',
        beitraege=3,
    ),
    Antwort(
        range(3, 6),
        'Zur Frage nach den Kosten: Eine erste Schätzung liegt vor und wird Teil der Beschlussvorlage.',
        frage=KOSTENFRAGE,
    ),
    Antwort(
        range(2, 6),
        'Zur Frage nach dem Zeitplan: Die Termine aller Schritte stehen oben im Bearbeitungsablauf.',
        frage=ZEITFRAGE,
    ),
)

# Was beim Abschluss eines Schritts vermerkt wird. Die Texte gelten auch für Ablehnungen.
SCHRITTNOTIZEN = {
    2: (
        'Angaben vollständig, an die Fachabteilung übergeben.',
        'Zuständigkeit geklärt, Unterlagen vollständig.',
        'Rückfrage zum Ort geklärt, Vorprüfung abgeschlossen.',
    ),
    3: (
        'Stellungnahmen der beteiligten Ämter liegen vor.',
        'Angaben geprüft und bestätigt.',
        'Rechtliche Voraussetzungen geklärt, Abstimmung freigegeben.',
    ),
    4: (
        'Abstimmung beendet, Ergebnis festgehalten.',
        'Abstimmung ohne Auffälligkeiten beendet.',
        'Ergebnis der Abstimmung an die Fachabteilung übergeben.',
    ),
    5: (
        'Beschlussvorlage mit dem Ergebnis der Abstimmung erstellt.',
        'Kosten und Folgekosten in der Beschlussvorlage beziffert.',
        'Beschlussvorlage mit den beteiligten Ämtern abgestimmt.',
    ),
    6: (
        'Entscheidung getroffen und begründet.',
        'Entscheidung geprüft und freigegeben.',
        'Entscheidung unterzeichnet.',
    ),
    7: (
        'Entscheidung bekannt gegeben.',
        'Entscheidung veröffentlicht, Vorgang geschlossen.',
        'Alle Beteiligten informiert.',
    ),
}
