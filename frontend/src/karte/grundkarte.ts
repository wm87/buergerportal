import type { Extent } from 'ol/extent';
import MVT from 'ol/format/MVT';
import VectorTileLayer from 'ol/layer/VectorTile';
import { fromLonLat, transformExtent } from 'ol/proj';
import VectorTileSource from 'ol/source/VectorTile';
import { createXYZ } from 'ol/tilegrid';
import VectorTile from 'ol/VectorTile';
import View from 'ol/View';
import { PMTiles } from 'pmtiles';
import { hintergrund, kartenstil } from './stil';
import type { Thema } from './stil';

/** Ausschnitt der Kartendaten, siehe werkzeuge/karte_bauen.py. */
const RAND = transformExtent([12.12, 51.21, 12.62, 51.47], 'EPSG:4326', 'EPSG:3857');
/** Das Stadtgebiet mit etwas Luft. */
export const STADT: Extent = transformExtent(
  [12.21, 51.24, 12.55, 51.448],
  'EPSG:4326',
  'EPSG:3857',
);
export const MITTE = fromLonLat([12.375, 51.34]);

const QUELLE = '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap-Mitwirkende</a>';

/**
 * Grundkarte aus dem eigenen Kachelpaket. Der Browser lädt nur die Bereiche der Datei, die
 * er für den Ausschnitt braucht; ein fremder Kartendienst ist nicht beteiligt.
 */
export function grundkarte(
  url: string,
  thema: Thema,
  optionen?: { beschriftet?: boolean },
): VectorTileLayer {
  const archiv = new PMTiles(url);
  const format = new MVT({ layerName: 'ebene' });
  const source = new VectorTileSource({
    attributions: QUELLE,
    tileGrid: createXYZ({ minZoom: 8, maxZoom: 14, tileSize: 512 }),
    tileUrlFunction: ([z, x, y]) => `${z ?? 0}/${x ?? 0}/${y ?? 0}`,
    tileLoadFunction: (kachel, adresse) => {
      const [z = 0, x = 0, y = 0] = adresse.split('/').map(Number);
      if (!(kachel instanceof VectorTile)) return;
      kachel.setLoader((extent, _aufloesung, featureProjection) => {
        archiv.getZxy(z, x, y).then(
          (antwort) => {
            const objekte = antwort
              ? format.readFeatures(antwort.data, { extent, featureProjection })
              : [];
            kachel.setFeatures(objekte);
          },
          () => {
            kachel.onError();
          },
        );
      });
    },
  });
  return new VectorTileLayer({
    source,
    style: kartenstil(thema, optionen),
    background: hintergrund(thema),
    declutter: 'grundkarte',
    renderBuffer: 64,
  });
}

export const ansicht = (optionen: { center?: number[]; zoom?: number; maxZoom?: number } = {}) =>
  new View({
    center: MITTE,
    zoom: 11.6,
    minZoom: 9.6,
    maxZoom: 18,
    extent: RAND,
    showFullExtent: true,
    ...optionen,
  });

/** Schriften müssen vor dem ersten Zeichnen bereitstehen, sonst zeichnet Canvas die Ersatzschrift. */
export const schriftenGeladen = () =>
  Promise.all(
    ['500 12px', '600 14px'].map((schrift) =>
      document.fonts.load(`${schrift} 'Instrument Sans Variable'`),
    ),
  ).catch(() => []);

export const ruhig = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
