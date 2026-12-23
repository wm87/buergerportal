import 'ol/ol.css';
import OlMap from 'ol/Map';
import Overlay from 'ol/Overlay';
import { fromLonLat } from 'ol/proj';
import { el, symbol } from './dom';
import { ansicht, grundkarte, ruhig } from './grundkarte';

export interface Startpunkt {
  id: number;
  title: string;
  icon: string;
  point: [laenge: number, breite: number];
  voting: boolean;
}

export interface Startkarte {
  waehle: (id: number) => void;
  beende: () => void;
}

const ZOOM = 13;
const UEBERSICHT = 12.2;

/**
 * Dunkle Karte hinter dem Einstieg. Sie lässt sich nicht verschieben, damit sie das Rollen der
 * Seite nicht abfängt; die Marker sind Schaltflächen und damit auch per Tastatur erreichbar.
 */
export function starteStartkarte(
  ziel: HTMLElement,
  adressen: { kacheln: string; symbole: string },
  punkte: Startpunkt[],
  beiWahl: (id: number) => void,
): Startkarte {
  const view = ansicht({ zoom: UEBERSICHT });
  const karte = new OlMap({
    target: ziel,
    interactions: [],
    // Die Quellenangabe steht neben der Karte, wo die Ausblendung sie nicht verdeckt.
    controls: [],
    layers: [grundkarte(adressen.kacheln, 'dunkel', { beschriftet: false })],
    view,
  });

  // Beim Fokussieren eines Markers außerhalb des Bildes rollt der Browser den Kartenrahmen;
  // Marker und Karte lägen danach nicht mehr übereinander.
  ziel.addEventListener(
    'scroll',
    ({ target }) => {
      if (target instanceof Element) target.scrollTo(0, 0);
    },
    { capture: true },
  );

  const knoepfe = new Map(
    punkte.map(({ id, title, icon, point, voting }) => {
      const element = el(
        'button',
        {
          class: voting ? 'start-punkt start-punkt-abstimmung' : 'start-punkt',
          type: 'button',
          'aria-label': title,
          title,
        },
        symbol(adressen.symbole, icon),
      );
      element.addEventListener('click', () => {
        beiWahl(id);
      });
      const position = fromLonLat(point);
      element.addEventListener('focus', () => {
        if (!element.matches(':focus-visible')) return;
        view.setCenter(mitteFuer(position, view.getZoom() ?? ZOOM));
      });
      karte.addOverlay(
        // insertFirst kehrt sonst die Reihenfolge um, in der die Tab-Taste die Marker erreicht.
        new Overlay({
          element,
          position,
          positioning: 'center-center',
          stopEvent: false,
          insertFirst: false,
        }),
      );
      return [id, { element, position }];
    }),
  );

  /** Der Ort liegt oberhalb der Vorgangskarte, die den unteren Teil verdeckt. */
  function mitteFuer([x = 0, y = 0]: number[], zoom: number) {
    const [breite = 0, hoehe = 0] = karte.getSize() ?? [];
    const aufloesung = view.getResolutionForZoom(zoom);
    const schmal = breite < 620;
    const versatzX = schmal ? 0 : breite * 0.06;
    const versatzY = hoehe * (schmal ? 0.29 : 0.22);
    return [x - versatzX * aufloesung, y - versatzY * aufloesung];
  }

  let erste = true;
  return {
    waehle(id) {
      const gewaehlt = knoepfe.get(id);
      if (!gewaehlt) return;
      for (const [nummer, { element }] of knoepfe) {
        element.setAttribute('aria-pressed', String(nummer === id));
      }
      view.animate({
        center: mitteFuer(gewaehlt.position, ZOOM),
        zoom: ZOOM,
        duration: erste || ruhig() ? 0 : 1100,
      });
      erste = false;
    },
    beende() {
      karte.setTarget(undefined);
    },
  };
}
