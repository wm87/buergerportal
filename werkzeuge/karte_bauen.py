# /// script
# requires-python = ">=3.13"
# dependencies = ["pmtiles>=3.5", "urllib3>=2.5"]
# ///
"""Erzeugt die Kartendaten unter ``static/karte/`` aus OpenStreetMap.

Aufruf: ``uv run werkzeuge/karte_bauen.py [JJJJMMTT]``

- ``leipzig.pmtiles``: Vektorkacheln für Leipzig, ausgeschnitten aus der täglichen
  Weltkarte von Protomaps. Ebenen, die das Portal nicht zeichnet, entfallen.
- ``stadtbezirke.json``: Grenzen der zehn Stadtbezirke als GeoJSON, vereinfacht.

So braucht das Portal im Betrieb keinen fremden Kartendienst. Die Daten stehen
unter der ODbL; die Quellenangabe zeigt die Karte an.
"""

import functools
import gzip
import json
import math
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import urllib3
from pmtiles.tile import (
    Compression,
    Entry,
    TileType,
    deserialize_directory,
    deserialize_header,
    find_tile,
    zxy_to_tileid,
)
from pmtiles.writer import Writer

ZIEL = Path(__file__).resolve().parents[1] / 'static' / 'karte'
KENNUNG = {'User-Agent': 'geodata-build/1.0'}
QUELLE = '© OpenStreetMap-Mitwirkende'

GEMEINDESCHLUESSEL = '14713000'
# OpenStreetMap schreibt diesen Bezirk ohne Bindestrich.
AMTLICH = {'Altwest': 'Alt-West'}
WEST, SUED, OST, NORD = 12.12, 51.21, 12.62, 51.47
ZOOMSTUFEN = range(8, 15)
EBENEN = {'earth', 'water', 'landuse', 'roads', 'buildings', 'places'}
# Zulässige Abweichung der vereinfachten Grenzen in Grad, etwa 15 Meter.
TOLERANZ = 0.00018

# Nachbarkacheln liegen in der Quelle fast hintereinander und kommen in einem Abruf.
LUECKE = 100_000
BLOCK = 4_000_000

type Punkt = tuple[float, float]

# Hält Verbindungen offen; bei hunderten kleinen Abrufen spart das Minuten.
netz = urllib3.PoolManager(maxsize=16, headers=KENNUNG, timeout=90)


# ── Kacheln ──────────────────────────────────────────────────────────────────
def kacheln(stand: str) -> None:
    url = f'https://build.protomaps.com/{stand}.pmtiles'

    def hole(beginn: int, laenge: int) -> bytes:
        bereich = {'Range': f'bytes={beginn}-{beginn + laenge - 1}'}
        antwort = netz.request('GET', url, headers=KENNUNG | bereich)
        if antwort.status != 206:
            raise RuntimeError(f'{url} antwortet mit Status {antwort.status}.')
        return antwort.data

    kopf = deserialize_header(hole(0, 127))

    @functools.cache
    def verzeichnis(beginn: int, laenge: int) -> list[Entry]:
        return deserialize_directory(hole(beginn, laenge))

    def suche(kachel: tuple[int, int, int]) -> Entry | None:
        """Folgt den Verzeichnissen bis zum Eintrag der Kachel."""
        nummer = zxy_to_tileid(*kachel)
        beginn, laenge = kopf['root_offset'], kopf['root_length']
        while eintrag := find_tile(verzeichnis(beginn, laenge), nummer):
            if eintrag.run_length:
                return eintrag
            beginn, laenge = kopf['leaf_directory_offset'] + eintrag.offset, eintrag.length
        return None

    gesucht = [
        (z, x, y)
        for z in ZOOMSTUFEN
        for x in range(_kachel(WEST, NORD, z)[0], _kachel(OST, SUED, z)[0] + 1)
        for y in range(_kachel(WEST, NORD, z)[1], _kachel(OST, SUED, z)[1] + 1)
    ]
    eintraege = {k: eintrag for k in gesucht if (eintrag := suche(k))}
    bloecke = _buendle({(e.offset, e.length) for e in eintraege.values()})
    with ThreadPoolExecutor(8) as pool:
        geladen = dict(
            zip(
                bloecke,
                pool.map(lambda b: hole(kopf['tile_data_offset'] + b[0], b[1]), bloecke),
                strict=True,
            )
        )

    def inhalt(eintrag: Entry) -> bytes:
        beginn, daten = next((b, d) for (b, n), d in geladen.items() if b <= eintrag.offset < b + n)
        return daten[eintrag.offset - beginn :][: eintrag.length]

    datei = ZIEL / 'leipzig.pmtiles'
    with datei.open('wb') as ausgabe:
        schreiber = Writer(ausgabe)
        for kachel in sorted(eintraege, key=lambda k: zxy_to_tileid(*k)):
            schlank = b''.join(_ebenen(gzip.decompress(inhalt(eintraege[kachel]))))
            schreiber.write_tile(
                zxy_to_tileid(*kachel), gzip.compress(schlank, compresslevel=9, mtime=0)
            )
        schreiber.finalize(
            {
                'tile_type': TileType.MVT,
                'tile_compression': Compression.GZIP,
                'min_zoom': ZOOMSTUFEN[0],
                'max_zoom': ZOOMSTUFEN[-1],
                'min_lon_e7': int(WEST * 1e7),
                'min_lat_e7': int(SUED * 1e7),
                'max_lon_e7': int(OST * 1e7),
                'max_lat_e7': int(NORD * 1e7),
                'center_zoom': 12,
                'center_lon_e7': int(12.375 * 1e7),
                'center_lat_e7': int(51.34 * 1e7),
            },
            {'name': 'Leipzig', 'attribution': QUELLE, 'stand': stand},
        )
    groesse = datei.stat().st_size / 1e6
    print(f'{datei.name}: {len(eintraege)} Kacheln in {len(bloecke)} Abrufen, {groesse:.1f} MB')


def _buendle(bereiche: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """Fasst nahe beieinander liegende Bereiche zu gemeinsamen Abrufen zusammen."""
    bloecke: list[tuple[int, int]] = []
    for beginn, laenge in sorted(bereiche):
        if bloecke:
            start, umfang = bloecke[-1]
            if beginn - (start + umfang) < LUECKE and beginn + laenge - start < BLOCK:
                bloecke[-1] = (start, beginn + laenge - start)
                continue
        bloecke.append((beginn, laenge))
    return bloecke


def _kachel(laenge: float, breite: float, z: int) -> tuple[int, int]:
    n = 2**z
    y = (1 - math.asinh(math.tan(math.radians(breite))) / math.pi) / 2 * n
    return int((laenge + 180) / 360 * n), int(y)


def _ebenen(kachel: bytes) -> Iterator[bytes]:
    """Gibt nur die benötigten Ebenen einer Vektorkachel zurück (Protobuf, Feld 3)."""
    stelle = 0
    while stelle < len(kachel):
        beginn = stelle
        _, stelle = _varint(kachel, stelle)
        laenge, stelle = _varint(kachel, stelle)
        if _name(kachel[stelle : stelle + laenge]) in EBENEN:
            yield kachel[beginn : stelle + laenge]
        stelle += laenge


def _name(ebene: bytes) -> str:
    stelle = 0
    while stelle < len(ebene):
        feld, stelle = _varint(ebene, stelle)
        wert, stelle = _varint(ebene, stelle)
        if feld & 7 == 2:
            if feld >> 3 == 1:
                return ebene[stelle : stelle + wert].decode()
            stelle += wert
    return ''


def _varint(daten: bytes, stelle: int) -> tuple[int, int]:
    wert = verschiebung = 0
    while True:
        byte = daten[stelle]
        stelle += 1
        wert |= (byte & 127) << verschiebung
        if byte < 128:
            return wert, stelle
        verschiebung += 7


# ── Stadtbezirke ─────────────────────────────────────────────────────────────
def stadtbezirke() -> None:
    abfrage = (
        '[out:json][timeout:60];'
        f'area["de:amtlicher_gemeindeschluessel"="{GEMEINDESCHLUESSEL}"]->.stadt;'
        'rel(area.stadt)["boundary"="administrative"]["admin_level"="9"];out geom;'
    )
    antwort = netz.request(
        'POST',
        'https://overpass-api.de/api/interpreter',
        fields={'data': abfrage},
        headers=KENNUNG | {'Accept': 'application/json'},
        encode_multipart=False,
    )
    bezirke = antwort.json()['elements']
    features = [
        {
            'type': 'Feature',
            'properties': {'name': AMTLICH.get(bezirk['tags']['name'], bezirk['tags']['name'])},
            'geometry': {'type': 'MultiPolygon', 'coordinates': [[r] for r in _ringe(bezirk)]},
        }
        for bezirk in sorted(bezirke, key=lambda b: b['tags']['name'])
    ]
    datei = ZIEL / 'stadtbezirke.json'
    sammlung = {'type': 'FeatureCollection', 'attribution': QUELLE, 'features': features}
    datei.write_text(
        json.dumps(sammlung, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8'
    )
    print(f'{datei.name}: {len(features)} Bezirke, {datei.stat().st_size / 1e3:.0f} kB')


def _ringe(bezirk: dict) -> list[list[Punkt]]:
    """Setzt die Außengrenze aus ihren Teilstücken zusammen.

    Vereinfacht wird jedes Teilstück für sich. Benachbarte Bezirke teilen sich ihre
    Teilstücke, deshalb entstehen an gemeinsamen Grenzen keine Lücken.
    """
    stuecke = [
        _vereinfache([(round(p['lon'], 5), round(p['lat'], 5)) for p in teil['geometry']])
        for teil in bezirk['members']
        if teil['type'] == 'way' and teil['role'] == 'outer'
    ]
    ringe = []
    while stuecke:
        ring = stuecke.pop()
        while ring[0] != ring[-1]:
            nummer = next(i for i, s in enumerate(stuecke) if ring[-1] in {s[0], s[-1]})
            stueck = stuecke.pop(nummer)
            ring += (stueck if stueck[0] == ring[-1] else stueck[::-1])[1:]
        ringe.append(ring)
    return ringe


def _vereinfache(linie: list[Punkt]) -> list[Punkt]:
    """Douglas-Peucker mit festen Endpunkten."""
    if len(linie) < 3:
        return linie
    (x1, y1), (x2, y2) = linie[0], linie[-1]
    laenge = math.hypot(x2 - x1, y2 - y1)

    def abstand(punkt: Punkt) -> float:
        x, y = punkt
        if not laenge:
            return math.hypot(x - x1, y - y1)
        return abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / laenge

    weitester = max(range(1, len(linie) - 1), key=lambda i: abstand(linie[i]))
    if abstand(linie[weitester]) <= TOLERANZ:
        return [linie[0], linie[-1]]
    return _vereinfache(linie[: weitester + 1])[:-1] + _vereinfache(linie[weitester:])


if __name__ == '__main__':
    ZIEL.mkdir(parents=True, exist_ok=True)
    stadtbezirke()
    kacheln(sys.argv[1] if len(sys.argv) > 1 else f'{date.today() - timedelta(days=1):%Y%m%d}')
