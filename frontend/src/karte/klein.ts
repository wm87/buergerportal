import 'ol/ol.css';
import { defaults as bedienelemente } from 'ol/control/defaults';
import Feature from 'ol/Feature';
import Point from 'ol/geom/Point';
import VectorLayer from 'ol/layer/Vector';
import OlMap from 'ol/Map';
import { fromLonLat } from 'ol/proj';
import VectorSource from 'ol/source/Vector';
import type { Stand } from './daten';
import { ansicht, grundkarte, schriftenGeladen } from './grundkarte';
import { ladeSymbole, marker, STANDFARBEN } from './marker';

/** Lagekarte der Fallakte: ein Marker, ohne Bedienung. Ein Klick führt zur großen Karte. */
export async function starteKleineKarte(ziel: HTMLElement) {
  const { kacheln = '', symbole = '', symbol = '', stand = 'laufend', punkt = '' } = ziel.dataset;
  const ort = fromLonLat(punkt.split(' ').map(Number));
  await Promise.all([ladeSymbole(symbole), schriftenGeladen()]);
  const nadel = new Feature(new Point(ort));
  nadel.setStyle(marker(symbol, STANDFARBEN[stand as Stand], true));
  new OlMap({
    target: ziel,
    interactions: [],
    controls: bedienelemente({
      zoom: false,
      rotate: false,
      attributionOptions: { collapsible: false },
    }),
    layers: [
      grundkarte(kacheln, 'hell'),
      new VectorLayer({ source: new VectorSource({ features: [nadel] }), zIndex: 10 }),
    ],
    view: ansicht({ center: ort, zoom: 15 }),
  });
}

for (const ziel of document.querySelectorAll<HTMLElement>('[data-kleine-karte]')) {
  starteKleineKarte(ziel).catch((fehler: unknown) => {
    console.error(fehler);
  });
}
