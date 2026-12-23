import { fireEvent, screen } from '@testing-library/dom';
import Feature from 'ol/Feature';
import LineString from 'ol/geom/LineString';
import Polygon from 'ol/geom/Polygon';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { alsAdresse, ausAdresse, KEIN_FILTER, passt, zaehle } from './daten';
import type { Anliegen } from './daten';
import { el, suche, symbol } from './dom';
import { gruppe, gruppenSvg, ladeSymbole, marker, markerSvg, STANDFARBEN } from './marker';
import { kartenstil, verlauf } from './stil';
import { naechsteStrasse } from './strasse';
import type { Linie } from './strasse';
import { TAKT, zeitleiste } from './zeitleiste';

const anliegen: Anliegen = {
  id: 7,
  titel: 'Trinkbrunnen am Südplatz',
  aktenzeichen: 'BP-2026-12345',
  kategorie: 'vorschlag',
  symbol: 'vorschlag',
  stand: 'laufend',
  status: 'In Bearbeitung',
  statusKlasse: 'status-progress',
  ort: 'Südplatz',
  bezirk: 'Süd',
  punkt: [12.37, 51.32],
  jahr: 2026,
  datum: '1. Dezember 2026',
  stimmen: 0,
  dafuer: 0,
  ende: null,
  url: '/portal/antraege/7/',
  beschreibung: 'In der Sommerhitze fehlt Trinkwasser.',
};

describe('Filter', () => {
  it.each([
    [{}, true],
    [{ suche: ' südPLATZ ' }, true],
    [{ suche: '12345' }, true],
    [{ suche: 'Nordplatz' }, false],
    [{ suche: 'sommerhitze' }, true],
    [{ kategorie: 'umwelt' }, false],
    [{ bezirk: 'Süd', stand: 'laufend' as const }, true],
    [{ stand: 'abstimmung' as const }, false],
    [{ von: 2017, bis: 2025 }, false],
    [{ von: 2026, bis: 2026 }, true],
  ])('%o ergibt %s', (filter, erwartet) => {
    expect(passt(anliegen, { ...KEIN_FILTER, ...filter })).toBe(erwartet);
  });

  it('steht in der Adresse und lässt sich daraus lesen', () => {
    const filter = {
      ...KEIN_FILTER,
      suche: 'Süd & West',
      bezirk: 'Süd',
      stand: 'laufend' as const,
    };
    const anfrage = alsAdresse(filter, 7);
    expect(ausAdresse(anfrage)).toEqual({ ...filter, fall: 7 });
    expect(alsAdresse(KEIN_FILTER, null)).toBe('');
  });

  it('verwirft unbekannte Werte aus der Adresse', () => {
    expect(ausAdresse('?stand=quatsch&fall=x')).toMatchObject({ stand: '', fall: null });
  });

  it('zählt nach Schlüssel', () => {
    expect([...zaehle(['a', 'b', 'a'], (wert) => wert)]).toEqual([
      ['a', 2],
      ['b', 1],
    ]);
  });
});

describe('Bausteine', () => {
  it('setzt Texte nie als HTML ein', () => {
    const element = el('p', { class: 'x' }, '<b>fett</b>', null, false, el('i', {}, '!'));
    expect(element).toHaveTextContent('<b>fett</b>!');
    expect(element.querySelector('b')).toBeNull();
  });
  it('verweist auf das Symbol im Sprite', () => {
    expect(symbol('/icons.svg', 'karte').querySelector('use')).toHaveAttribute(
      'href',
      '/icons.svg#karte',
    );
  });
  it('meldet fehlende Elemente', () => {
    expect(() => suche('.gibt-es-nicht')).toThrow('.gibt-es-nicht fehlt auf der Seite.');
  });
});

describe('Marker', () => {
  beforeEach(async () => {
    const sprite =
      '<svg xmlns="http://www.w3.org/2000/svg"><symbol id="ort"><path d="M1 2"/></symbol></svg>';
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(sprite)));
    await ladeSymbole('/icons.svg');
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('zeichnet das Symbol des Portals, hervorgehoben als Nadel', () => {
    expect(markerSvg('ort', '#165D91', false)).toContain('<circle');
    const nadel = markerSvg('ort', '#165D91', true);
    expect(nadel).toContain('d="M1 2"');
    expect(nadel).not.toContain('<circle');
  });
  it('teilt den Ring einer Gruppe nach dem Stand auf', () => {
    const svg = gruppenSvg(
      new Map([
        ['entschieden', 3],
        ['abstimmung', 1],
      ]),
    );
    expect(svg).toContain('>4</text>');
    expect(svg.indexOf(STANDFARBEN.abstimmung)).toBeLessThan(svg.indexOf(STANDFARBEN.entschieden));
    expect(svg).not.toContain(STANDFARBEN.laufend);
  });
  it('verwendet gleiche Stile wieder', () => {
    expect(marker('ort', '#111111')).toBe(marker('ort', '#111111'));
    expect(marker('ort', '#111111', true)).not.toBe(marker('ort', '#111111'));
    expect(gruppe(new Map([['laufend', 2]]))).toBe(gruppe(new Map([['laufend', 2]])));
  });
});

describe('Kartenstil', () => {
  const flaeche = new Polygon([
    [
      [0, 0],
      [1, 0],
      [1, 1],
      [0, 0],
    ],
  ]);
  const linie = new LineString([
    [0, 0],
    [9, 9],
  ]);
  const stil = kartenstil('hell');
  const nah = 1.2;
  const fern = 80;
  const objekt = (
    ebene: string,
    kind: string,
    geometry = flaeche as Polygon | LineString,
    name = '',
  ) => new Feature({ geometry, ebene, kind, name });

  it('verläuft linear zwischen den Stützstellen', () => {
    expect(verlauf(9, [10, 2], [12, 4])).toBe(2);
    expect(verlauf(11, [10, 2], [12, 4])).toBe(3);
    expect(verlauf(20, [10, 2], [12, 4])).toBe(4);
  });
  it('zeichnet Flächen je nach Art', () => {
    const farbe = (art: string) => stil(objekt('landuse', art), fern)[0]?.getFill()?.getColor();
    expect(farbe('park')).not.toBe(farbe('forest'));
    expect(farbe('residential')).toBeDefined();
    expect(farbe('unbekannt')).toBeUndefined();
    expect(stil(objekt('earth', 'earth'), fern)).toHaveLength(1);
    expect(stil(objekt('water', 'lake'), fern)).toHaveLength(1);
  });
  it('blendet Einzelheiten erst beim Hineinzoomen ein', () => {
    expect(stil(objekt('buildings', 'building'), fern)).toHaveLength(0);
    expect(stil(objekt('buildings', 'building'), nah)).toHaveLength(1);
    expect(stil(objekt('roads', 'minor_road', linie), fern)).toHaveLength(0);
    expect(stil(objekt('roads', 'path', linie), nah)).toHaveLength(1);
    expect(stil(objekt('roads', 'ferry', linie), nah)).toHaveLength(0);
    expect(stil(objekt('sonstwas', ''), nah)).toHaveLength(0);
  });
  it('beschriftet Straßen, Gewässer und Orte, wenn gewünscht', () => {
    const beschriftung = (stile: ReturnType<typeof stil>) =>
      stile.map((s) => s.getText()?.getText()).find(Boolean);
    const strasse = objekt('roads', 'major_road', linie, 'Prager Straße');
    expect(beschriftung(stil(strasse, nah))).toBe('Prager Straße');
    expect(
      beschriftung(kartenstil('dunkel', { beschriftet: false })(strasse, nah)),
    ).toBeUndefined();
    expect(beschriftung(stil(objekt('water', 'river', linie, 'Parthe'), nah))).toBe('Parthe');
    expect(beschriftung(stil(objekt('places', 'locality', linie, 'Taucha'), fern))).toBe('Taucha');
    expect(stil(objekt('places', 'locality', linie, 'Leipzig'), fern)).toHaveLength(0);
    expect(stil(objekt('places', 'neighbourhood', linie, 'Reudnitz'), 0.5)).toHaveLength(0);
  });
});

describe('Nächste Straße', () => {
  const linie = (
    name: unknown,
    punkte: number[],
    ebene = 'roads',
    enden: number[] | null = null,
  ): Linie => ({
    get: (feld) => (feld === 'ebene' ? ebene : name),
    getFlatCoordinates: () => punkte,
    getEnds: () => enden,
  });

  it('misst bis zur Strecke, nicht nur bis zu ihren Enden', () => {
    const linien = [linie('Nah', [0, 0, 100, 0]), linie('Fern', [0, 40, 100, 40])];
    expect(naechsteStrasse(linien, [50, 10], 30)).toBe('Nah');
    expect(naechsteStrasse(linien, [50, 35], 30)).toBe('Fern');
  });
  it('verbindet getrennte Linienteile nicht', () => {
    const geteilt = linie('Geteilt', [0, 0, 10, 0, 90, 0, 100, 0], 'roads', [4, 8]);
    expect(naechsteStrasse([geteilt], [50, 0], 20)).toBe('');
    expect(naechsteStrasse([geteilt], [95, 0], 20)).toBe('Geteilt');
  });
  it('übergeht Namenloses, andere Ebenen und zu weit Entferntes', () => {
    const linien = [
      linie(undefined, [0, 0, 1, 0]),
      linie('Bach', [0, 0, 1, 0], 'water'),
      linie('Punkt', [500, 500, 500, 500]),
    ];
    expect(naechsteStrasse(linien, [0, 0], 50)).toBe('');
  });
});

describe('Zeitleiste', () => {
  const alle = [2024, 2026, 2026].map((jahr, id) => ({ ...anliegen, id, jahr }));
  let wechsel: ReturnType<typeof vi.fn<(von: number, bis: number) => void>>;
  let leiste: ReturnType<typeof zeitleiste>;

  beforeEach(() => {
    vi.useFakeTimers();
    wechsel = vi.fn();
    const ziel = document.createElement('div');
    ziel.hidden = true;
    document.body.replaceChildren(ziel);
    leiste = zeitleiste(ziel, '/icons.svg', alle, wechsel);
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('zeigt auch Jahre ohne Anliegen und beginnt mit allen', () => {
    expect(screen.getByRole('button', { name: '2025: 0 Anliegen' })).toBeVisible();
    expect(screen.getByText('2024 bis 2026')).toBeVisible();
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2026);
    expect(screen.queryByRole('button', { name: 'Alle Jahre' })).not.toBeInTheDocument();
  });

  it('wählt ein Jahr und hebt die Wahl beim zweiten Klick auf', () => {
    const jahr = screen.getByRole('button', { name: '2026: 2 Anliegen' });
    fireEvent.click(jahr);
    expect(wechsel).toHaveBeenLastCalledWith(2026, 2026);
    expect(jahr).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(jahr);
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2026);
    fireEvent.click(jahr);
    fireEvent.click(screen.getByRole('button', { name: 'Alle Jahre' }));
    expect(jahr).toHaveAttribute('aria-pressed', 'false');
  });

  it('folgt den übrigen Filtern, ohne den Zeitraum zu ändern', () => {
    fireEvent.click(screen.getByRole('button', { name: '2026: 2 Anliegen' }));
    leiste.zeige(alle.slice(0, 2));
    expect(screen.getByRole('button', { name: '2026: 1 Anliegen' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByText('2026', { selector: 'b' }).parentElement).toHaveTextContent(
      '2026 1 Anliegen',
    );
  });

  it('fasst alles vor den letzten zehn Jahren zusammen und beginnt beim Abspielen damit', () => {
    const viele = Array.from({ length: 23 }, (_, i) => ({ ...anliegen, id: i, jahr: 2014 + i }));
    const ziel = document.createElement('div');
    document.body.replaceChildren(ziel);
    zeitleiste(ziel, '/icons.svg', viele, wechsel);
    expect(screen.getAllByRole('button', { name: /Anliegen$/ })).toHaveLength(11);
    const frueher = screen.getByRole('button', { name: '2014 bis 2026: 13 Anliegen' });
    expect(frueher).toHaveTextContent('13früher');
    fireEvent.click(frueher);
    expect(wechsel).toHaveBeenLastCalledWith(2014, 2026);
    fireEvent.click(frueher);
    expect(wechsel).toHaveBeenLastCalledWith(2014, 2036);
    fireEvent.click(screen.getByRole('button', { name: 'Entwicklung abspielen' }));
    expect(wechsel).toHaveBeenLastCalledWith(2014, 2026);
    vi.advanceTimersByTime(TAKT);
    expect(wechsel).toHaveBeenLastCalledWith(2014, 2027);
    vi.advanceTimersByTime(TAKT * 20);
    expect(wechsel).toHaveBeenLastCalledWith(2014, 2036);
    expect(screen.getByRole('button', { name: 'Entwicklung abspielen' })).toBeInTheDocument();
  });

  it('spielt die Entwicklung ab, hält am Ende an und lässt sich unterbrechen', () => {
    fireEvent.click(screen.getByRole('button', { name: 'Entwicklung abspielen' }));
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2024);
    vi.advanceTimersByTime(TAKT);
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2025);
    vi.advanceTimersByTime(TAKT * 5);
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2026);
    const spielen = screen.getByRole('button', { name: 'Entwicklung abspielen' });
    fireEvent.click(spielen);
    fireEvent.click(screen.getByRole('button', { name: 'Anhalten' }));
    vi.advanceTimersByTime(TAKT * 3);
    expect(wechsel).toHaveBeenLastCalledWith(2024, 2024);
  });
});
