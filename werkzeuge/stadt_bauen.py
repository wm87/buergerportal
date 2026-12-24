# /// script
# requires-python = ">=3.13"
# dependencies = ["pmtiles>=3.5"]
# ///
"""Baut das 3D-Modell der Leipziger Innenstadt unter ``static/karte/stadt.bin``.

Aufruf: ``uv run werkzeuge/stadt_bauen.py ORDNER`` mit den Kacheln ``lod2_33*_2_sn_citygml.zip``
des amtlichen 3D-Stadtmodells (https://www.geodaten.sachsen.de, Datenlizenz Deutschland –
Namensnennung – Version 2.0, Quelle: GeoSN). Straßen, Wasser und Grün stammen aus
``leipzig.pmtiles``, also aus OpenStreetMap.

Gespeichert sind nur Dachflächen. Die Wände ergeben sich daraus: Jede Außenkante eines Dachs
reicht senkrecht bis zum Boden. Die größten Gebäude stehen vorn, damit schwache Geräte einen
Teil weglassen können. Der Aufbau der Datei steht in ``frontend/src/stadt/lesen.ts``.
"""

import gzip
import math
import re
import sys
import zipfile
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ZIEL = Path(__file__).resolve().parents[1] / 'static' / 'karte'
MITTE = (12.3747, 51.3404)  # Markt
ERDRADIUS = 6_371_008.8
JE_METER = 4  # Auflösung der Koordinaten: 25 Zentimeter
KLEINSTE_FLAECHE = 35  # Quadratmeter; Garagen und Schuppen fallen weg
KLEINSTE_HOEHE = 3.5
KACHELZOOM = 14

# Wie ein Gebäude nachts aussieht, nach seiner Funktion im Liegenschaftskataster
WOHNEN, ANGESTRAHLT, REPRAESENTATIV, DUNKEL = range(4)
ARTEN = {
    '31001_3041': ANGESTRAHLT,  # Kirche
    '31001_3042': ANGESTRAHLT,  # Synagoge
    '31001_3043': ANGESTRAHLT,  # Kapelle
    '31001_3012': REPRAESENTATIV,  # Rathaus
    '31001_3031': REPRAESENTATIV,  # Schloss
    '31001_3032': REPRAESENTATIV,  # Theater, Oper
    '31001_3034': REPRAESENTATIV,  # Museum
    '31001_2461': DUNKEL,  # Parkhaus
    '31001_2463': DUNKEL,  # Garage
}
DENKMAL = '51001_1003'
# Das Völkerschlachtdenkmal ist amtlich nur ein Quader. Hier seine Stufen: halbe Breite und Höhe
# in Metern, nach Ansichten geschätzt.
VOELKERSCHLACHTDENKMAL = (
    (38, 6), (33, 12), (27, 21), (23.5, 30), (22.5, 58), (20.5, 66), (17.5, 73), (13.5, 80),
    (9, 86), (4, 91),
)  # fmt: skip

type Punkt = tuple[int, int, int]


# ── Koordinaten ──────────────────────────────────────────────────────────────
def _utm_nach_grad(ost: float, nord: float) -> tuple[float, float]:
    """UTM Zone 33 (ETRS89) nach Länge und Breite, auf wenige Zentimeter genau."""
    a, f, k = 6_378_137.0, 1 / 298.257222101, 0.9996
    n = f / (2 - f)
    radius = a / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    xi, eta = nord / (k * radius), (ost - 500_000) / (k * radius)
    for j, beta in enumerate(
        (n / 2 - 2 * n**2 / 3 + 37 * n**3 / 96, n**2 / 48 + n**3 / 15, 17 * n**3 / 480), start=1
    ):
        # Die Korrekturen sind klein; der Fehler der Näherung mit xi und eta liegt im Millimeter.
        xi, eta = (
            xi - beta * math.sin(2 * j * xi) * math.cosh(2 * j * eta),
            eta - beta * math.cos(2 * j * xi) * math.sinh(2 * j * eta),
        )
    chi = math.asin(math.sin(xi) / math.cosh(eta))
    breite = chi
    for j, delta in enumerate((2 * n - 2 * n**2 / 3, 7 * n**2 / 3, 56 * n**3 / 15), start=1):
        breite += delta * math.sin(2 * j * chi)
    laenge = math.radians(15) + math.atan2(math.sinh(eta), math.cos(xi))
    return math.degrees(laenge), math.degrees(breite)


def _lokal(laenge: float, breite: float) -> tuple[int, int]:
    """Viertelmeter östlich und nördlich vom Markt."""
    x = math.radians(laenge - MITTE[0]) * math.cos(math.radians(MITTE[1])) * ERDRADIUS
    y = math.radians(breite - MITTE[1]) * ERDRADIUS
    return round(x * JE_METER), round(y * JE_METER)


# ── Gebäude ──────────────────────────────────────────────────────────────────
_DACH = re.compile(r'<bldg:RoofSurface.*?</bldg:RoofSurface>', re.DOTALL)
_BODEN = re.compile(r'<bldg:GroundSurface.*?</bldg:GroundSurface>', re.DOTALL)
_POLYGON = re.compile(r'<gml:Polygon.*?</gml:Polygon>', re.DOTALL)
_FUNKTION = re.compile(r'<bldg:function>([^<]*)')
_RING = re.compile(r'<gml:posList[^>]*>([^<]*)</gml:posList>')


def gebaeude(archiv: Path) -> list[tuple[int, bytes]]:
    """Alle Gebäude einer Kachel als (Bedeutung, gepackte Dachflächen)."""
    with zipfile.ZipFile(archiv) as datei:
        name = next(n for n in datei.namelist() if n.endswith('.gml'))
        text = datei.read(name).decode()
    ergebnis = []
    for teil in text.split('<bldg:Building gml:id=')[1:]:
        boeden = [z for flaeche in _BODEN.findall(teil) for z in _hoehen(flaeche)]
        if not boeden:
            continue
        funktion = _FUNKTION.search(teil)
        code = funktion.group(1) if funktion else ''
        art = ARTEN.get(code, WOHNEN if code.startswith('31001') else DUNKEL)
        boden = min(boeden)
        flaechen = [
            ringe
            for dach in _DACH.findall(teil)
            for polygon in _POLYGON.findall(dach)
            if (ringe := _ringe(polygon, boden))
        ]
        if code == DENKMAL and flaechen:
            flaechen, art = _denkmal(flaechen), ANGESTRAHLT
        groesse = sum(_flaeche(ringe[0]) for ringe in flaechen)
        hoehe = max((p[2] for ringe in flaechen for p in ringe[0]), default=0) / JE_METER
        if groesse >= KLEINSTE_FLAECHE and hoehe >= KLEINSTE_HOEHE:
            ergebnis.append((round(groesse * hoehe * hoehe), _packe(flaechen, art)))
    return ergebnis


def _denkmal(flaechen: list[list[list[Punkt]]]) -> list[list[list[Punkt]]]:
    """Achteckige Stufen anstelle des Quaders."""
    punkte = [p for ringe in flaechen for p in ringe[0]]
    x, y = (round((min(p[i] for p in punkte) + max(p[i] for p in punkte)) / 2) for i in (0, 1))
    # Wie der Quader steht auch das Denkmal schräg zu den Himmelsrichtungen.
    drehung = math.radians(-30)
    stufen = []
    for halb, hoehe in VOELKERSCHLACHTDENKMAL:
        weit = halb / math.cos(math.pi / 8) * JE_METER
        winkel = [drehung + math.pi / 8 + i * math.pi / 4 for i in range(8)]
        ring = [
            (round(x + weit * math.cos(w)), round(y + weit * math.sin(w)), round(hoehe * JE_METER))
            for w in winkel
        ]
        stufen.append([ring])
    return stufen


def _hoehen(flaeche: str) -> list[float]:
    return [float(z) for ring in _RING.findall(flaeche) for z in ring.split()[2::3]]


def _ringe(polygon: str, boden: float) -> list[list[Punkt]]:
    """Außenring und Löcher ohne überflüssige Punkte; leer, wenn kaum Fläche bleibt."""
    ringe = []
    for nummer, werte in enumerate(_RING.findall(polygon)):
        zahlen = [float(wert) for wert in werte.split()]
        punkte: list[Punkt] = []
        for x, y, z in zip(zahlen[::3], zahlen[1::3], zahlen[2::3], strict=True):
            punkt = (*_lokal(*_utm_nach_grad(x, y)), max(0, round((z - boden) * JE_METER)))
            if not punkte or punkt[:2] != punkte[-1][:2]:
                punkte.append(punkt)
        if len(punkte) > 1 and punkte[0][:2] == punkte[-1][:2]:
            punkte.pop()
        punkte = _ohne_zwischenpunkte(punkte)
        if len(punkte) >= 3 and _flaeche(punkte) >= 1:
            ringe.append(punkte)
        elif nummer == 0:
            return []
    return ringe


def _ohne_zwischenpunkte(punkte: list[Punkt]) -> list[Punkt]:
    """Entfernt Punkte, die weniger als einen halben Meter von der Geraden abweichen."""
    rest = list(punkte)
    stelle = 0
    while stelle < len(rest) and len(rest) > 3:
        vorher, punkt, nachher = rest[stelle - 1], rest[stelle], rest[(stelle + 1) % len(rest)]
        strecke = math.dist(vorher, nachher)
        anteil = math.dist(vorher, punkt) / strecke if strecke else 0
        auf_gerade = [v + (n - v) * anteil for v, n in zip(vorher, nachher, strict=True)]
        if anteil < 1 and math.dist(punkt, auf_gerade) < 1.6:
            rest.pop(stelle)
        else:
            stelle += 1
    return rest


def _flaeche(ring: list[Punkt]) -> float:
    paare = zip(ring, ring[1:] + ring[:1], strict=True)
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in paare)) / 2 / JE_METER**2


def _packe(flaechen: list[list[list[Punkt]]], art: int) -> bytes:
    kanten = Counter(
        frozenset((a[:2], b[:2]))
        for ringe in flaechen
        for ring in ringe
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True)
    )
    anfang = flaechen[0][0][0]
    daten = bytearray(_zahl(art) + _vorzeichen(anfang[0]) + _vorzeichen(anfang[1]))
    daten += _zahl(len(flaechen))
    x, y = anfang[:2]
    for ringe in flaechen:
        daten += _zahl(len(ringe))
        hoehe = 0
        for ring in ringe:
            daten += _zahl(len(ring))
            for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
                aussen = kanten[frozenset((a[:2], b[:2]))] == 1
                sprung = _zickzack(a[2] - hoehe) << 1 | aussen
                daten += _vorzeichen(a[0] - x) + _vorzeichen(a[1] - y) + _zahl(sprung)
                x, y, hoehe = a
    return bytes(daten)


# ── Straßen, Wasser und Grün aus den Vektorkacheln ───────────────────────────
BREITEN = {'highway': 14, 'major_road': 11, 'medium_road': 8, 'minor_road': 5}
GRUEN = {
    'park',
    'forest',
    'wood',
    'grass',
    'garden',
    'cemetery',
    'nature_reserve',
    'recreation_ground',
}


def boden(rahmen: tuple[int, int, int, int]) -> tuple[list, list, list]:
    from pmtiles.reader import MmapSource, Reader  # noqa: PLC0415

    strassen, wasser, gruen = [], [], []
    with (ZIEL / 'leipzig.pmtiles').open('rb') as datei:
        leser = Reader(MmapSource(datei))
        for x, y in _kacheln(rahmen):
            inhalt = leser.get(KACHELZOOM, x, y)
            if not inhalt:
                continue
            for ebene, art, angaben, linien in _mvt(gzip.decompress(inhalt), x, y):
                kind = angaben.get('kind', '')
                strasse = ebene == 'roads' and art == 2 and kind in BREITEN
                if strasse and not angaben.get('is_tunnel'):
                    strassen += [(BREITEN[kind], linie) for linie in linien]
                elif ebene == 'roads' and art == 2 and kind == 'rail':
                    strassen += [(3, linie) for linie in linien]
                elif ebene == 'water' and art == 3:
                    wasser += [linie for linie in linien if len(linie) > 2]
                elif ebene == 'landuse' and art == 3 and kind in GRUEN:
                    gruen += [linie for linie in linien if len(linie) > 2]
    return strassen, wasser, gruen


def _kacheln(rahmen: tuple[int, int, int, int]) -> Iterator[tuple[int, int]]:
    def kachel(x: int, y: int) -> tuple[int, int]:
        mitte = math.radians(MITTE[1])
        laenge = MITTE[0] + math.degrees(x / JE_METER / ERDRADIUS / math.cos(mitte))
        breite = mitte + y / JE_METER / ERDRADIUS
        n = 2**KACHELZOOM
        zeile = (1 - math.asinh(math.tan(breite)) / math.pi) / 2 * n
        return int((laenge + 180) / 360 * n), int(zeile)

    west, sued, ost, nord = rahmen
    (x1, y1), (x2, y2) = kachel(west, nord), kachel(ost, sued)
    return ((x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1))


def _mvt(daten: bytes, kachel_x: int, kachel_y: int) -> Iterator[tuple[str, int, dict, list]]:
    """Liest Ebenen, Eigenschaften und Geometrien einer Vektorkachel."""
    n = 2**KACHELZOOM
    for feld, ebene in _felder(daten):
        if feld != 3:
            continue
        teile = list(_felder(ebene))
        name = next(w for f, w in teile if f == 1).decode()
        schluessel = [w.decode() for f, w in teile if f == 3]
        werte = [_wert(w) for f, w in teile if f == 4]
        weite = next((w for f, w in teile if f == 5), 4096)

        def ort(x: int, y: int, weite: int = weite) -> tuple[int, int]:
            laenge = (kachel_x + x / weite) / n * 360 - 180
            breite = math.degrees(
                math.atan(math.sinh(math.pi * (1 - 2 * (kachel_y + y / weite) / n)))
            )
            return _lokal(laenge, breite)

        for objekt in (dict(_felder(w)) for f, w in teile if f == 2):
            marken = _zahlen(objekt.get(2, b''))
            angaben = {
                schluessel[k]: werte[v] for k, v in zip(marken[::2], marken[1::2], strict=True)
            }
            linien = [[ort(*p) for p in linie] for linie in _geometrie(_zahlen(objekt.get(4, b'')))]
            yield name, objekt.get(3, 0), angaben, linien


def _geometrie(befehle: list[int]) -> list[list[tuple[int, int]]]:
    linien: list[list[tuple[int, int]]] = []
    x = y = stelle = 0
    while stelle < len(befehle):
        befehl, anzahl = befehle[stelle] & 7, befehle[stelle] >> 3
        stelle += 1
        if befehl == 7:
            continue
        for _ in range(anzahl):
            x += _entzickzack(befehle[stelle])
            y += _entzickzack(befehle[stelle + 1])
            stelle += 2
            if befehl == 1:
                linien.append([])
            linien[-1].append((x, y))
    return linien


def _felder(daten: bytes) -> Iterator[tuple[int, bytes | int]]:
    stelle = 0
    while stelle < len(daten):
        kopf, stelle = _varint(daten, stelle)
        if kopf & 7 == 0:
            wert, stelle = _varint(daten, stelle)
            yield kopf >> 3, wert
        else:
            art = kopf & 7
            laenge, stelle = _varint(daten, stelle) if art == 2 else ({1: 8, 5: 4}[art], stelle)
            yield kopf >> 3, daten[stelle : stelle + laenge]
            stelle += laenge


def _wert(daten: bytes) -> str | int:
    feld, wert = next(_felder(daten))
    return wert.decode() if feld == 1 else wert


def _zahlen(daten: bytes) -> list[int]:
    zahlen, stelle = [], 0
    while stelle < len(daten):
        zahl, stelle = _varint(daten, stelle)
        zahlen.append(zahl)
    return zahlen


def _varint(daten: bytes, stelle: int) -> tuple[int, int]:
    wert = verschiebung = 0
    while True:
        byte = daten[stelle]
        stelle += 1
        wert |= (byte & 127) << verschiebung
        if byte < 128:
            return wert, stelle
        verschiebung += 7


# ── Ausgabe ──────────────────────────────────────────────────────────────────
def _zahl(wert: int) -> bytes:
    daten = bytearray()
    while wert > 127:
        daten.append(wert & 127 | 128)
        wert >>= 7
    daten.append(wert)
    return bytes(daten)


def _zickzack(wert: int) -> int:
    return wert * 2 if wert >= 0 else -wert * 2 - 1


def _entzickzack(wert: int) -> int:
    return wert >> 1 if wert % 2 == 0 else -(wert >> 1) - 1


def _vorzeichen(wert: int) -> bytes:
    return _zahl(_zickzack(wert))


def _linien(linien: list[list[tuple[int, int]]]) -> bytes:
    daten = bytearray(_zahl(len(linien)))
    x = y = 0
    for linie in linien:
        daten += _zahl(len(linie))
        for px, py in linie:
            daten += _vorzeichen(px - x) + _vorzeichen(py - y)
            x, y = px, py
    return bytes(daten)


def baue(ordner: Path) -> None:
    archive = sorted(ordner.glob('lod2_33*_citygml.zip'))
    with ProcessPoolExecutor(4) as pool:
        haeuser = [haus for kachel in pool.map(gebaeude, archive) for haus in kachel]
    haeuser.sort(key=lambda haus: -haus[0])
    west = min(int(a.name[7:10]) for a in archive) * 1000
    sued = min(int(a.name[11:15]) for a in archive) * 1000
    ost = max(int(a.name[7:10]) for a in archive) * 1000 + 2000
    nord = max(int(a.name[11:15]) for a in archive) * 1000 + 2000
    ecken = [_lokal(*_utm_nach_grad(x, y)) for x in (west, ost) for y in (sued, nord)]
    rahmen = (
        min(x for x, _ in ecken),
        min(y for _, y in ecken),
        max(x for x, _ in ecken),
        max(y for _, y in ecken),
    )
    strassen, wasser, gruen = boden(rahmen)
    strassen.sort(key=lambda s: -s[0])
    inhalt = bytearray(b'STADT2')
    inhalt += _zahl(len(haeuser)) + b''.join(daten for _, daten in haeuser)
    breiten = sorted({breite for breite, _ in strassen}, reverse=True)
    inhalt += _zahl(len(breiten))
    for breite in breiten:
        inhalt += _zahl(breite) + _linien([linie for b, linie in strassen if b == breite])
    inhalt += _linien(wasser) + _linien(gruen)
    datei = ZIEL / 'stadt.bin'
    datei.write_bytes(gzip.compress(bytes(inhalt), compresslevel=9, mtime=0))
    print(
        f'{datei.name}: {len(haeuser)} Gebäude, {len(strassen)} Straßen, {len(wasser)} Gewässer, '
        f'{len(gruen)} Grünflächen, {len(inhalt) / 1e6:.1f} MB, '
        f'gepackt {datei.stat().st_size / 1e6:.2f} MB'
    )


if __name__ == '__main__':
    baue(Path(sys.argv[1]))
