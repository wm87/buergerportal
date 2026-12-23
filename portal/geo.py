"""Lage in Leipzig: Stadtbezirke, Entfernungen und Umrisse für Grafiken."""

import json
import math
from dataclasses import dataclass
from functools import cache
from itertools import pairwise

from django.conf import settings

type Punkt = tuple[float, float]
type Ring = list[Punkt]

# Rand der Karte (West, Süd, Ost, Nord), siehe werkzeuge/karte_bauen.py.
KARTENRAND = (12.12, 51.21, 12.62, 51.47)
METER_JE_GRAD = 111_320
# Feinheit der Suche nach einem Platz für die Beschriftung
RASTER = 24


@dataclass(frozen=True, slots=True)
class Umriss:
    """Ein Stadtbezirk als SVG-Pfad mit einem Punkt für die Beschriftung."""

    name: str
    pfad: str
    x: str
    y: str


@cache
def _ringe() -> dict[str, list[Ring]]:
    """Außengrenzen je Bezirk als Listen von (Länge, Breite)."""
    datei = settings.BASE_DIR / 'static' / 'karte' / 'stadtbezirke.json'
    return {
        bezirk['properties']['name']: [
            [(laenge, breite) for laenge, breite in flaeche[0]]
            for flaeche in bezirk['geometry']['coordinates']
        ]
        for bezirk in json.loads(datei.read_text(encoding='utf-8'))['features']
    }


def stadtbezirk(breite: float, laenge: float) -> str:
    """Name des Stadtbezirks oder leer, wenn der Punkt außerhalb von Leipzig liegt."""
    for name, ringe in _ringe().items():
        if any(_enthaelt(ring, laenge, breite) for ring in ringe):
            return name
    return ''


def _enthaelt(ring: Ring, x: float, y: float) -> bool:
    """Zählt, wie oft ein Strahl nach rechts den Ring schneidet."""
    innen = False
    for (x1, y1), (x2, y2) in pairwise(ring):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            innen = not innen
    return innen


def entfernung(von: Punkt, bis: Punkt) -> int:
    """Luftlinie in Metern zwischen zwei Punkten (Breite, Länge); genügt im Stadtgebiet."""
    nord = (bis[0] - von[0]) * METER_JE_GRAD
    ost = (bis[1] - von[1]) * METER_JE_GRAD * math.cos(math.radians(von[0]))
    return round(math.hypot(nord, ost))


@cache
def umrisse(breite: int = 600) -> tuple[int, list[Umriss]]:
    """Höhe des Bildes und Umrisse aller Bezirke, eingepasst in die Bildbreite."""
    punkte = [punkt for ringe in _ringe().values() for ring in ringe for punkt in ring]
    west, ost = min(x for x, _ in punkte), max(x for x, _ in punkte)
    sued, nord = min(y for _, y in punkte), max(y for _, y in punkte)
    # In dieser Breite ist ein Längengrad um diesen Faktor kürzer als ein Breitengrad.
    stauchung = math.cos(math.radians((sued + nord) / 2))
    massstab = breite / ((ost - west) * stauchung)

    def lage(punkt: Punkt) -> Punkt:
        return (punkt[0] - west) * stauchung * massstab, (nord - punkt[1]) * massstab

    ergebnis = []
    for name, ringe in _ringe().items():
        bild = [[lage(punkt) for punkt in ring] for ring in ringe]
        pfad = ''.join('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in ring) + 'Z' for ring in bild)
        x, y = _innenpunkt(max(bild, key=len))
        ergebnis.append(Umriss(name, pfad, f'{x:.1f}', f'{y:.1f}'))
    return round((nord - sued) * massstab), ergebnis


def _innenpunkt(ring: Ring) -> Punkt:
    """Der Rasterpunkt, der am weitesten vom Rand entfernt ist; dort hat die Schrift Platz."""
    xs, ys = [x for x, _ in ring], [y for _, y in ring]
    raster = [
        (
            min(xs) + (max(xs) - min(xs)) * i / RASTER,
            min(ys) + (max(ys) - min(ys)) * j / RASTER,
        )
        for i in range(1, RASTER)
        for j in range(1, RASTER)
    ]
    innen = [punkt for punkt in raster if _enthaelt(ring, *punkt)]
    return max(innen, key=lambda punkt: min(math.dist(punkt, ecke) for ecke in ring))
