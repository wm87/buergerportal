import { describe, expect, it } from 'vitest';
import { standImBild } from '../home/rollen';
import { EINSTIEG, einstellung, fliege, RATHAUS, standpunkte, tagBei } from './drehbuch';
import { lies, pflanze } from './lesen';
import { alsLichter } from './lichter';
import { auge, bildpunkt, kamera, umkehrung, vomMarkt } from './mathe';

/** Schreibt Zahlen wie `werkzeuge/stadt_bauen.py`. */
const zahl = (wert: number): number[] =>
  wert > 127 ? [(wert & 127) | 128, ...zahl(wert >> 7)] : [wert];
const ganz = (wert: number) => zahl(wert >= 0 ? wert * 2 : -wert * 2 - 1);
const linie = (...punkte: [number, number][]) => [
  ...zahl(punkte.length),
  ...punkte.flatMap(([x, y]) => [...ganz(x), ...ganz(y)]),
];

describe('Stadtmodell', () => {
  // Ein Haus von 10 mal 10 Metern mit flachem Dach in 5 Metern Höhe; eine Kante ist innen.
  const ecke = (dx: number, dy: number, dz: number, aussen: number) => [
    ...ganz(dx),
    ...ganz(dy),
    ...zahl(((dz >= 0 ? dz * 2 : -dz * 2 - 1) << 1) | aussen),
  ];
  const haus = [
    ...zahl(1),
    ...[...ganz(-400), ...ganz(300)],
    ...[...zahl(1), ...zahl(1), ...zahl(4)],
    ...[...ecke(0, 0, 20, 1), ...ecke(40, 0, 0, 1), ...ecke(0, 40, 0, 1), ...ecke(-40, 0, 0, 0)],
  ];
  const datei = (haeuser: number) =>
    new Uint8Array([
      ...Array.from('STADT2', (zeichen) => zeichen.charCodeAt(0)),
      ...zahl(haeuser),
      ...Array.from({ length: haeuser }, () => haus).flat(),
      ...[...zahl(1), ...zahl(8), ...zahl(1), ...linie([0, 0], [40, 0])],
      ...zahl(0),
      ...[...zahl(1), ...linie([0, 0], [4000, 0], [0, 4000])],
    ]);

  it('macht aus Dachkanten Wände bis zum Boden', () => {
    const { haeuser, strassen, wasser, gruen } = lies(datei(1));
    const ecken = Array.from({ length: haeuser.length / 4 }, (_, i) => [
      ...haeuser.subarray(i * 4, i * 4 + 4),
    ]);
    const [waende, dach] = [
      ecken.filter(([, , , w = 0]) => w < 0),
      ecken.filter(([, , , w = 0]) => w >= 0),
    ];
    expect(waende).toHaveLength(3 * 6);
    expect(new Set(waende.map(([, , z]) => z))).toEqual(new Set([0, 20]));
    expect(dach).toHaveLength(6);
    expect(new Set(dach.map(([x, y]) => `${x},${y}`))).toEqual(
      new Set(['-400,300', '-360,300', '-360,340', '-400,340']),
    );
    // Die unteren drei Bits tragen die Art des Hauses.
    expect(dach.every(([, , , w = 0]) => w % 8 === 1)).toBe(true);
    expect([strassen.length / 6, wasser.length, gruen.length / 2]).toEqual([6, 0, 3]);
  });

  it('lässt auf schwachen Geräten die kleinsten Häuser weg, liest aber alles danach', () => {
    const [alle, halb] = [lies(datei(4)), lies(datei(4), 0.5)];
    expect(halb.haeuser.length).toBe(alle.haeuser.length / 2);
    expect(halb.strassen).toEqual(alle.strassen);
  });

  it('lehnt fremde Dateien ab', () => {
    expect(() => lies(new Uint8Array(20))).toThrow('Unbekanntes Format');
  });

  it('pflanzt jedes Mal dieselben Bäume und bleibt im Grünen', () => {
    const dreieck = new Int16Array([0, 0, 4000, 0, 0, 4000]);
    const baeume = pflanze(dreieck, 10_000);
    expect(baeume).toEqual(pflanze(dreieck, 10_000));
    expect(baeume.length / 4).toBeGreaterThan(4000);
    expect(pflanze(dreieck, 100).length / 4).toBeLessThan(130);
    for (let i = 0; i < baeume.length; i += 4) {
      expect((baeume[i] ?? 0) + (baeume[i + 1] ?? 0)).toBeLessThanOrEqual(4000);
    }
  });
});

describe('Kamera', () => {
  it('zeigt das Ziel in der Mitte und mit Versatz daneben', () => {
    const [x = 0, y = 0] = bildpunkt(kamera(EINSTIEG, 1.6), EINSTIEG.ziel) ?? [];
    expect([x, y]).toEqual([expect.closeTo(0.5), expect.closeTo(0.5)]);
    const [rechts = 0, hoch = 0] =
      bildpunkt(kamera(EINSTIEG, 1.6, [0.4, 0.2]), EINSTIEG.ziel) ?? [];
    expect([rechts, hoch]).toEqual([expect.closeTo(0.7), expect.closeTo(0.4)]);
  });

  it('kennt oben, rechts und hinten', () => {
    const blick = {
      ziel: [0, 0, 0] as [number, number, number],
      abstand: 100,
      neigung: 0,
      richtung: 0,
    };
    expect(auge(blick)).toEqual([expect.closeTo(0), expect.closeTo(-100), expect.closeTo(0)]);
    const matrix = kamera(blick, 1);
    expect(bildpunkt(matrix, [10, 0, 0])?.[0]).toBeGreaterThan(0.5);
    expect(bildpunkt(matrix, [0, 0, 10])?.[1]).toBeLessThan(0.5);
    expect(bildpunkt(matrix, [0, -200, 0])).toBeNull();
  });

  it('lässt sich umkehren', () => {
    const matrix = kamera(EINSTIEG, 1.6);
    const zurueck = umkehrung(umkehrung(matrix));
    matrix.forEach((wert, i) => {
      expect(zurueck[i] ?? 0).toBeCloseTo(wert, 1);
    });
  });

  it('rechnet Koordinaten in Meter vom Markt um', () => {
    expect(vomMarkt([12.3747, 51.3404])).toEqual([0, 0]);
    const [ost, nord] = vomMarkt([12.3747, 51.3494]);
    expect([ost, Math.round(nord)]).toEqual([0, 1001]);
  });
});

describe('Drehbuch', () => {
  const orte = standpunkte([1500, -1400], EINSTIEG);

  it('steht zu jedem Kapitel an seinem Ort und steigt unterwegs auf', () => {
    expect(einstellung(0, orte).blick.abstand).toBeCloseTo(EINSTIEG.abstand);
    expect(einstellung(1, orte).blick.ziel.slice(0, 2)).toEqual([1500, -1400]);
    expect(einstellung(6, orte).blick.ziel.slice(0, 2)).toEqual(RATHAUS.slice(0, 2));
    const [a, b] = [orte[6], orte[7]];
    if (!a || !b) throw new Error('Standpunkte fehlen');
    expect(fliege(a, b, 0.5).abstand).toBeGreaterThan(Math.max(a.abstand, b.abstand));
    expect(einstellung(99, orte).blick.ziel).toEqual(orte.at(-1)?.ziel);
  });

  it('dreht sich immer auf dem kürzeren Weg', () => {
    const [von, nach] = [
      { ...EINSTIEG, richtung: 350 },
      { ...EINSTIEG, richtung: 10 },
    ];
    expect(fliege(von, nach, 0.5).richtung).toBeCloseTo(360);
  });

  it('färbt das Licht nach dem Stand des Anliegens', () => {
    const [arbeit, abstimmung, erledigt] = [2, 4, 7].map((p) => einstellung(p, orte).ton);
    expect(arbeit?.[2]).toBe(1);
    expect(abstimmung?.[0]).toBeGreaterThan(arbeit?.[0] ?? 1);
    expect(erledigt?.[0]).toBeGreaterThan(erledigt?.[2] ?? 1);
    expect(einstellung(4, orte).stimmen).toBeGreaterThan(0);
    expect(einstellung(5, orte).stimmen).toBe(1);
    expect(einstellung(6, orte).vorlage).toBe(0);
  });

  it('zählt die Tage zwischen den Schritten', () => {
    const tage = [0, 1, 3, 33, 47, 52, 54];
    expect([0, 1, 4, 7, 9].map((p) => tagBei(p, tage))).toEqual([0, 0, 33, 54, 54]);
    expect(tagBei(3.5, tage)).toBe(18);
  });
});

it('lässt die Lichter in der Reihenfolge der Einreichung aufgehen', () => {
  const [erstes, zweites] = alsLichter([
    [1, 'Alt', 12.37, 51.34, 'entschieden', 2017],
    [2, 'Neu', 12.38, 51.34, 'abstimmung', 2026],
  ]);
  expect([erstes?.aufgang, zweites?.aufgang]).toEqual([0, 0.5]);
  expect([erstes?.puls, zweites?.puls]).toEqual([false, true]);
});

it('erkennt, welcher Abschnitt in der Bildmitte steht', () => {
  const abschnitte = (...mitten: number[]) =>
    mitten.map(
      (mitte) => ({ getBoundingClientRect: () => ({ top: mitte - 50, height: 100 }) }) as Element,
    );
  expect(standImBild(abschnitte(500, 1500), 1000)).toBe(0);
  expect(standImBild(abschnitte(700, 1500), 1000)).toBe(0);
  expect(standImBild(abschnitte(-500, 500, 1500), 1000)).toBe(1);
  expect(standImBild(abschnitte(0, 1000), 1000)).toBe(0.5);
  expect(standImBild(abschnitte(-900, 100), 1000)).toBe(1);
  expect(standImBild([], 1000)).toBe(0);
});
