import type { FeatureLike } from 'ol/Feature';
import { Fill, Stroke, Style, Text } from 'ol/style';

export type Thema = 'hell' | 'dunkel';

interface Farben {
  land: string;
  siedlung: string;
  gruen: string;
  wald: string;
  wasser: string;
  gebaeude: string;
  rand: string;
  autobahn: string;
  hauptstrasse: string;
  strasse: string;
  weg: string;
  schiene: string;
  schrift: string;
  schriftWasser: string;
  hof: string;
}

/** Die Karte tritt hinter die Anliegen zurück: wenige, helle Töne aus der Palette des Portals. */
const FARBEN: Record<Thema, Farben> = {
  hell: {
    land: '#F4F6F8',
    siedlung: '#EDF1F5',
    gruen: '#DDEBDD',
    wald: '#CFE2D2',
    wasser: '#B5D3EA',
    gebaeude: '#E0E6EC',
    rand: '#D2DBE4',
    autobahn: '#F6DFB8',
    hauptstrasse: '#FFFFFF',
    strasse: '#FFFFFF',
    weg: '#C9D3DC',
    schiene: '#BAC6D2',
    schrift: '#4A5F75',
    schriftWasser: '#3C7199',
    hof: 'rgba(255, 255, 255, .92)',
  },
  dunkel: {
    land: '#0C3354',
    siedlung: '#0E385B',
    gruen: '#0E4059',
    wald: '#0F4459',
    wasser: '#1B5E8C',
    gebaeude: '#14446C',
    rand: 'rgba(0, 0, 0, 0)',
    autobahn: '#2F6E9C',
    hauptstrasse: '#28628E',
    strasse: '#1A4E78',
    weg: '#174870',
    schiene: '#1D537D',
    schrift: '#9CBBD5',
    schriftWasser: '#7FB2D8',
    hof: 'rgba(12, 51, 84, .9)',
  },
};

const SCHRIFT = "'Instrument Sans Variable', system-ui, sans-serif";

const WALD = new Set(['forest', 'wood', 'nature_reserve', 'national_park', 'scrub']);
const GRUEN = new Set([
  'park',
  'grass',
  'meadow',
  'cemetery',
  'garden',
  'allotments',
  'golf_course',
  'pitch',
  'playground',
  'recreation_ground',
  'village_green',
  'zoo',
  'grassland',
  'dog_park',
  'orchard',
]);
const SIEDLUNG = new Set(['residential', 'industrial', 'commercial', 'school', 'hospital']);

/** Zwischen den Stützstellen `[Zoomstufe, Wert]` linear verlaufender Wert. */
export function verlauf(zoom: number, ...stuetzen: [number, number][]): number {
  let [z1, w1] = stuetzen[0] ?? [0, 0];
  for (const [z2, w2] of stuetzen) {
    if (zoom <= z2) return z2 === z1 ? w2 : w1 + ((w2 - w1) * (zoom - z1)) / (z2 - z1);
    [z1, w1] = [z2, w2];
  }
  return w1;
}

type Strassenart = 'autobahn' | 'hauptstrasse' | 'strasse' | 'weg' | 'schiene';

const BREITEN: Record<Strassenart, [number, number][]> = {
  autobahn: [
    [10, 1.4],
    [13, 3.5],
    [17, 12],
  ],
  hauptstrasse: [
    [10, 0.7],
    [13, 2.6],
    [17, 13],
  ],
  strasse: [
    [12.5, 0.4],
    [14, 1.4],
    [17, 9],
  ],
  weg: [
    [14, 0.6],
    [17, 1.6],
  ],
  schiene: [
    [11, 0.5],
    [17, 1.8],
  ],
};
const EBENE: Record<Strassenart, number> = {
  weg: 20,
  strasse: 21,
  hauptstrasse: 22,
  autobahn: 23,
  schiene: 24,
};

function strassenart(art: string): Strassenart | null {
  if (art === 'highway') return 'autobahn';
  if (art === 'major_road') return 'hauptstrasse';
  if (art === 'minor_road') return 'strasse';
  if (art === 'path') return 'weg';
  return art === 'rail' ? 'schiene' : null;
}

const AB_ZOOM: Record<Strassenart, number> = {
  autobahn: 0,
  hauptstrasse: 0,
  strasse: 12.5,
  weg: 14.5,
  schiene: 11,
};

function eigenschaft(objekt: FeatureLike, name: string): string {
  const wert: unknown = objekt.get(name);
  return typeof wert === 'string' ? wert : '';
}

/** Liefert die Stilfunktion für die Vektorkacheln (Schema: Protomaps Basemap 4). */
export function kartenstil(thema: Thema, { beschriftet = true } = {}) {
  const farben = FARBEN[thema];
  const speicher = new Map<string, Style[]>();
  const einmal = (schluessel: string, baue: () => Style[]) => {
    let stile = speicher.get(schluessel);
    if (!stile) speicher.set(schluessel, (stile = baue()));
    return stile;
  };
  const flaeche = (farbe: string, zIndex: number) =>
    einmal(`f${farbe}`, () => [new Style({ fill: new Fill({ color: farbe }), zIndex })]);

  const text = (groesse: number, farbe: string, optionen = {}) =>
    new Text({
      font: `500 ${groesse}px ${SCHRIFT}`,
      fill: new Fill({ color: farbe }),
      stroke: new Stroke({ color: farben.hof, width: 3 }),
      ...optionen,
    });

  function strasse(objekt: FeatureLike, zoom: number): Style[] {
    const art = strassenart(eigenschaft(objekt, 'kind'));
    if (!art || zoom < AB_ZOOM[art]) return [];
    const stufe = Math.round(zoom * 2) / 2;
    const stile = einmal(`s${art}${stufe}`, () => {
      const width = verlauf(stufe, ...BREITEN[art]);
      const linie = (farbe: string, breite: number, zIndex: number) =>
        new Style({
          stroke: new Stroke({ color: farbe, width: breite, lineCap: 'round', lineJoin: 'round' }),
          zIndex,
        });
      const mitRand = art !== 'weg' && art !== 'schiene' && width > 1.2 && thema === 'hell';
      return [
        ...(mitRand ? [linie(farben.rand, width + 1.6, EBENE[art] - 10)] : []),
        linie(farben[art], width, EBENE[art]),
      ];
    });
    const name = eigenschaft(objekt, 'name');
    const abZoom = { autobahn: 99, hauptstrasse: 13.5, strasse: 15, weg: 16.5, schiene: 99 }[art];
    if (!beschriftet || !name || zoom < abZoom) return stile;
    const schrift = einmal(`n${name}${stufe}`, () => [
      new Style({
        text: text(verlauf(stufe, [13.5, 11], [17, 13]), farben.schrift, {
          text: name,
          placement: 'line',
          maxAngle: Math.PI / 6,
          repeat: 420,
        }),
        zIndex: 40,
      }),
    ]);
    return [...stile, ...schrift];
  }

  function wasser(objekt: FeatureLike, zoom: number): Style[] {
    if (objekt.getGeometry()?.getType().includes('Polygon')) return flaeche(farben.wasser, 5);
    const name = eigenschaft(objekt, 'name');
    const stufe = Math.round(zoom);
    return einmal(`w${name}${stufe}`, () => [
      new Style({
        stroke: new Stroke({
          color: farben.wasser,
          width: verlauf(stufe, [10, 0.8], [14, 2], [17, 5]),
        }),
        zIndex: 5,
        ...(beschriftet && name && stufe >= 13
          ? {
              text: text(12, farben.schriftWasser, {
                text: name,
                placement: objekt.getGeometry()?.getType() === 'Point' ? 'point' : 'line',
                repeat: 600,
              }),
            }
          : {}),
      }),
    ]);
  }

  function ort(objekt: FeatureLike, zoom: number): Style[] {
    const name = eigenschaft(objekt, 'name');
    const stadtteil = eigenschaft(objekt, 'kind') !== 'locality';
    if (!beschriftet || !name || name === 'Leipzig' || (stadtteil && zoom < 11.8)) return [];
    if (zoom > 16) return [];
    const stufe = Math.round(zoom);
    return einmal(`o${name}${stufe}`, () => [
      new Style({
        text: text(verlauf(stufe, [10, 12], [14, 14.5]), farben.schrift, {
          text: name,
          font: `600 ${verlauf(stufe, [10, 12], [14, 14.5])}px ${SCHRIFT}`,
        }),
        zIndex: 50,
      }),
    ]);
  }

  return (objekt: FeatureLike, aufloesung: number): Style[] => {
    const zoom = Math.log2(156_543.034 / aufloesung);
    const art = eigenschaft(objekt, 'kind');
    switch (objekt.get('ebene')) {
      case 'earth':
        return flaeche(farben.land, 0);
      case 'landuse':
        if (WALD.has(art)) return flaeche(farben.wald, 3);
        if (GRUEN.has(art)) return flaeche(farben.gruen, 4);
        return SIEDLUNG.has(art) ? flaeche(farben.siedlung, 1) : [];
      case 'water':
        return wasser(objekt, zoom);
      case 'buildings':
        return zoom >= 14 && objekt.getGeometry()?.getType() !== 'Point'
          ? flaeche(farben.gebaeude, 8)
          : [];
      case 'roads':
        return strasse(objekt, zoom);
      case 'places':
        return ort(objekt, zoom);
      default:
        return [];
    }
  };
}

export const hintergrund = (thema: Thema) => FARBEN[thema].land;
