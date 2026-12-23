import 'ol/ol.css';
import { defaults as bedienelemente } from 'ol/control/defaults';
import Feature from 'ol/Feature';
import Point from 'ol/geom/Point';
import { defaults as gesten } from 'ol/interaction/defaults';
import VectorLayer from 'ol/layer/Vector';
import OlMap from 'ol/Map';
import { fromLonLat, toLonLat } from 'ol/proj';
import VectorSource from 'ol/source/Vector';
import { suche } from './dom';
import { bezirksEbene, bezirksname, ladeBezirke, umlandEbene } from './ebenen';
import { ansicht, grundkarte, ruhig, schriftenGeladen, STADT } from './grundkarte';
import { ladeSymbole, marker, STANDFARBEN } from './marker';
import { naechsteStrasse } from './strasse';

/** So weit darf die nächste Straße entfernt sein, in Einheiten der Kartenprojektion. */
const UMKREIS = 160;
/** Erst ab dieser Stufe enthalten die Kacheln auch die kleinen Straßen. */
const NAH = 15;

/**
 * Ortswahl im Formular: Ein Klick setzt die Nadel, füllt die Koordinaten und schlägt die
 * nächste Straße vor. Ohne Karte genügt weiterhin die Ortsangabe als Text.
 */
export async function starteOrtswahl(wurzel: HTMLElement) {
  const { kacheln = '', symbole = '', bezirke: adresse = '' } = wurzel.dataset;
  const formular = wurzel.closest('form');
  if (!formular) return;
  const feld = (name: string) => formular.elements.namedItem(name) as HTMLInputElement;
  const [bezirke] = await Promise.all([
    ladeBezirke(adresse),
    ladeSymbole(symbole),
    schriftenGeladen(),
  ]);

  const quelle = new VectorSource();
  const grund = grundkarte(kacheln, 'hell');
  const view = ansicht();
  const karte = new OlMap({
    target: suche('.ortswahl-karte', wurzel),
    controls: bedienelemente({ rotate: false, attributionOptions: { collapsible: false } }),
    interactions: gesten({ onFocusOnly: true }),
    layers: [
      grund,
      umlandEbene(bezirke),
      bezirksEbene(bezirke).ebene,
      new VectorLayer({ source: quelle, zIndex: 10 }),
    ],
    view,
  });
  view.fit(STADT);

  const text = suche('.ortswahl-text', wurzel);
  const entfernen = suche('.ortswahl-entfernen', wurzel);
  let vorschlag = '';

  function leere() {
    quelle.clear();
    feld('breitengrad').value = feld('laengengrad').value = '';
    if (feld('standort').value === vorschlag) feld('standort').value = '';
    vorschlag = '';
    text.textContent = 'Klicken Sie auf die Karte, um den Ort zu markieren.';
    entfernen.hidden = true;
  }

  function setze(ort: number[], bezirk: string) {
    const [laenge = 0, breite = 0] = toLonLat(ort);
    const nadel = new Feature(new Point(ort));
    nadel.setStyle(marker('ort', STANDFARBEN.laufend, true));
    quelle.clear();
    quelle.addFeature(nadel);
    feld('breitengrad').value = breite.toFixed(6);
    feld('laengengrad').value = laenge.toFixed(6);
    text.textContent = `Markiert im Stadtbezirk ${bezirk}. Ein weiterer Klick versetzt die Nadel.`;
    entfernen.hidden = false;
  }

  const bezirkBei = (ort: number[]) =>
    bezirke.find((bezirk) => bezirk.getGeometry()?.intersectsCoordinate(ort));

  function schlageStrasseVor([x, y]: [number, number]) {
    const markiert = quelle.getFeatures()[0]?.getGeometry();
    // Beim Heranzoomen kann die Nadel schon wieder entfernt oder versetzt worden sein.
    if (!(markiert instanceof Point) || markiert.getCoordinates()[0] !== x) return;
    const umgebung = [x - UMKREIS, y - UMKREIS, x + UMKREIS, y + UMKREIS];
    const strasse = naechsteStrasse(grund.getFeaturesInExtent(umgebung), [x, y], UMKREIS);
    // Eine eigene Angabe bleibt stehen, nur ein früherer Vorschlag wird ersetzt.
    if (strasse && ['', vorschlag].includes(feld('standort').value)) {
      feld('standort').value = vorschlag = strasse;
    }
  }

  karte.on('singleclick', ({ coordinate }) => {
    const bezirk = bezirkBei(coordinate);
    if (!bezirk) {
      text.textContent = 'Dieser Punkt liegt außerhalb von Leipzig.';
      return;
    }
    const [x = 0, y = 0] = coordinate;
    setze([x, y], bezirksname(bezirk));
    if ((view.getZoom() ?? 0) >= NAH) {
      schlageStrasseVor([x, y]);
      return;
    }
    view.animate({ center: [x, y], zoom: NAH + 1, duration: ruhig() ? 0 : 700 }, () => {
      karte.once('rendercomplete', () => {
        schlageStrasseVor([x, y]);
      });
      karte.render();
    });
  });
  entfernen.addEventListener('click', leere);

  const [breite, laenge] = [feld('breitengrad').value, feld('laengengrad').value].map(Number);
  if (breite && laenge) {
    const ort = fromLonLat([laenge, breite]);
    const bezirk = bezirkBei(ort);
    if (bezirk) {
      setze(ort, bezirksname(bezirk));
      view.setCenter(ort);
      view.setZoom(15);
    }
  }
  wurzel.classList.add('bereit');
}

const wurzel = document.querySelector<HTMLElement>('[data-ortswahl]');
if (wurzel) {
  starteOrtswahl(wurzel).catch((fehler: unknown) => {
    console.error(fehler);
    suche('.ortswahl-text', wurzel).textContent =
      'Die Karte konnte nicht geladen werden. Die Ortsangabe als Text genügt.';
  });
}
