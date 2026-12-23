import Feature from 'ol/Feature';
import type { FeatureLike } from 'ol/Feature';
import GeoJSON from 'ol/format/GeoJSON';
import MultiPolygon from 'ol/geom/MultiPolygon';
import Point from 'ol/geom/Point';
import Polygon from 'ol/geom/Polygon';
import VectorLayer from 'ol/layer/Vector';
import { fromLonLat } from 'ol/proj';
import Cluster from 'ol/source/Cluster';
import VectorSource from 'ol/source/Vector';
import { Fill, Stroke, Style, Text } from 'ol/style';
import { zaehle } from './daten';
import type { Anliegen, Stand } from './daten';
import { MITTE } from './grundkarte';
import { gruppe, marker, STANDFARBEN } from './marker';

export type AnliegenPunkt = Feature<Point>;

export const anliegenVon = (punkt: FeatureLike) => punkt.get('anliegen') as Anliegen;
export const mitglieder = (gruppiert: FeatureLike) =>
  (gruppiert.get('features') ?? []) as AnliegenPunkt[];

/** Näher beieinander liegende Marker werden zusammengefasst, in Pixeln. */
export const GRUPPENABSTAND = 44;

/** Marker der Anliegen. Nahe beieinander liegende werden zusammengefasst, die Auswahl nie. */
export function anliegenEbene() {
  const alle = new Map<number, AnliegenPunkt>();
  const quelle = new VectorSource<AnliegenPunkt>();
  const auswahlQuelle = new VectorSource<AnliegenPunkt>();
  let sichtbar = new Set<number>();
  let auswahl: number | null = null;
  let gezeigt: number | null = null;

  const gruppen = new VectorLayer({
    source: new Cluster({ distance: GRUPPENABSTAND, minDistance: 22, source: quelle }),
    style: (objekt) => {
      const punkte = mitglieder(objekt);
      const erster = punkte[0];
      if (!erster) return [];
      if (punkte.length > 1) {
        return gruppe(zaehle(punkte, (punkt): Stand => anliegenVon(punkt).stand));
      }
      const { symbol, stand } = anliegenVon(erster);
      return marker(symbol, STANDFARBEN[stand]);
    },
    zIndex: 10,
  });
  const obenauf = new VectorLayer({
    source: auswahlQuelle,
    style: (objekt) => {
      const { symbol, stand } = anliegenVon(objekt);
      return marker(symbol, STANDFARBEN[stand], true);
    },
    zIndex: 11,
  });

  function zeichne() {
    const oben = new Set([auswahl, gezeigt].filter((id) => id !== null));
    quelle.clear(true);
    quelle.addFeatures(
      [...alle].filter(([id]) => sichtbar.has(id) && !oben.has(id)).map(([, punkt]) => punkt),
    );
    auswahlQuelle.clear(true);
    auswahlQuelle.addFeatures(
      [...oben].map((id) => alle.get(id)).filter((punkt) => punkt !== undefined),
    );
  }

  return {
    ebenen: [gruppen, obenauf],
    lade(anliegen: Anliegen[]) {
      for (const eintrag of anliegen) {
        const geometry = new Point(fromLonLat(eintrag.punkt));
        alle.set(eintrag.id, new Feature({ geometry, anliegen: eintrag }));
      }
    },
    zeige(anliegen: Anliegen[]) {
      sichtbar = new Set(anliegen.map(({ id }) => id));
      zeichne();
    },
    waehle(id: number | null) {
      auswahl = id;
      zeichne();
    },
    /** Hebt ein Anliegen kurz hervor, etwa beim Zeigen auf seinen Listeneintrag. */
    deute(id: number | null) {
      if (id === gezeigt) return;
      gezeigt = id;
      zeichne();
    },
    ort: (id: number) => alle.get(id)?.getGeometry()?.getCoordinates(),
  };
}

export type Bezirk = Feature<MultiPolygon>;

export async function ladeBezirke(url: string): Promise<Bezirk[]> {
  const daten: unknown = await (await fetch(url)).json();
  return new GeoJSON()
    .readFeatures(daten, { featureProjection: 'EPSG:3857' })
    .filter((objekt): objekt is Bezirk => objekt.getGeometry() instanceof MultiPolygon);
}

export const bezirksname = (bezirk: FeatureLike) => String(bezirk.get('name'));

/** Legt einen Schleier über das Umland, damit das Stadtgebiet hervortritt. */
export function umlandEbene(bezirke: Bezirk[], farbe = 'rgba(243, 246, 250, .7)') {
  const [x = 0, y = 0] = MITTE;
  const weit = 1_000_000;
  const aussen = [
    [x - weit, y - weit],
    [x + weit, y - weit],
    [x + weit, y + weit],
    [x - weit, y + weit],
    [x - weit, y - weit],
  ];
  const loecher = bezirke.flatMap((bezirk) =>
    (bezirk.getGeometry()?.getCoordinates() ?? []).flatMap((flaeche) => flaeche.slice(0, 1)),
  );
  return new VectorLayer({
    source: new VectorSource({ features: [new Feature(new Polygon([aussen, ...loecher]))] }),
    style: new Style({ fill: new Fill({ color: farbe }) }),
    zIndex: 1,
  });
}

/** Helle bis dunkle Stufen eines Blaus; die erste bedeutet: keine Anliegen. */
const STUFEN = ['#EEF3F8', '#CFE1F0', '#A5C8E4', '#6FA5D0', '#3A7DB0', '#165D91'];

export function bezirksEbene(bezirke: Bezirk[]) {
  let anzahl = new Map<string, number>();
  let gewaehlt = '';
  let flaechig = false;
  let unterZeiger = '';

  function alsLinie(name: string): Style {
    const aktiv = name === gewaehlt;
    return new Style({
      stroke: new Stroke({
        color: aktiv ? '#165D91' : 'rgba(22, 93, 145, .28)',
        width: aktiv ? 3 : 1,
      }),
      zIndex: aktiv ? 2 : 1,
    });
  }

  function alsFlaeche(name: string): Style {
    const aktiv = name === unterZeiger;
    const wert = anzahl.get(name) ?? 0;
    const stufe = Math.ceil((wert / Math.max(1, ...anzahl.values())) * (STUFEN.length - 1));
    return new Style({
      fill: new Fill({ color: `${STUFEN[stufe] ?? '#EEF3F8'}E6` }),
      stroke: new Stroke({ color: aktiv ? '#0C3354' : '#FFFFFF', width: aktiv ? 3 : 2 }),
      text: new Text({
        text: [
          String(wert),
          "700 20px 'Sora Variable', sans-serif",
          `\n${name}`,
          "600 13px 'Instrument Sans Variable', sans-serif",
        ],
        fill: new Fill({ color: stufe > 3 ? '#FFFFFF' : '#17283D' }),
        overflow: true,
      }),
      zIndex: aktiv ? 2 : 1,
    });
  }

  const ebene = new VectorLayer({
    source: new VectorSource({ features: bezirke }),
    style: (bezirk) => (flaechig ? alsFlaeche : alsLinie)(bezirksname(bezirk)),
    zIndex: 2,
  });

  return {
    ebene,
    setze(werte: { anzahl?: Map<string, number>; gewaehlt?: string; flaechig?: boolean }) {
      anzahl = werte.anzahl ?? anzahl;
      gewaehlt = werte.gewaehlt ?? gewaehlt;
      flaechig = werte.flaechig ?? flaechig;
      ebene.changed();
    },
    deute(name: string) {
      if (name === unterZeiger) return;
      unterZeiger = name;
      ebene.changed();
    },
  };
}
