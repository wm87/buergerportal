import { defaults as bedienelemente } from 'ol/control/defaults';
import type { Coordinate } from 'ol/coordinate';
import { createEmpty, extend, getCenter, getHeight, getWidth } from 'ol/extent';
import type { Extent } from 'ol/extent';
import Feature from 'ol/Feature';
import Point from 'ol/geom/Point';
import { circular } from 'ol/geom/Polygon';
import type Layer from 'ol/layer/Layer';
import VectorLayer from 'ol/layer/Vector';
import OlMap from 'ol/Map';
import Overlay from 'ol/Overlay';
import type { Pixel } from 'ol/pixel';
import { fromLonLat } from 'ol/proj';
import VectorSource from 'ol/source/Vector';
import { Circle, Fill, Stroke, Style } from 'ol/style';
import { alsAdresse, ausAdresse, passt, zaehle } from './daten';
import type { Anliegen, Filter, Stand } from './daten';
import { el, suche, symbol, zahl } from './dom';
import {
  anliegenEbene,
  anliegenVon,
  bezirksEbene,
  bezirksname,
  GRUPPENABSTAND,
  ladeBezirke,
  mitglieder,
  umlandEbene,
} from './ebenen';
import { ansicht, grundkarte, ruhig, schriftenGeladen, STADT } from './grundkarte';
import { ladeSymbole, STANDFARBEN } from './marker';
import { zeitleiste } from './zeitleiste';

const HOECHSTENS_IN_LISTE = 60;
/** Kleinere Karten zeigen die Auswahl am unteren Rand statt am Marker. */
const SCHMAL = 640;
const NIEDRIG = 440;
const RAND_STADT = [20, 20, 96, 20];

type Modus = 'anliegen' | 'bezirke';

const knopfUnter = (ereignis: Event, auswahl = 'button') =>
  (ereignis.target as Element).closest<HTMLButtonElement>(auswahl);

export async function starteKartenseite(wurzel: HTMLElement) {
  const { kacheln = '', symbole = '' } = wurzel.dataset;
  const formular = suche('.karte-filter', wurzel) as HTMLFormElement;
  const feld = (name: string) =>
    formular.elements.namedItem(name) as HTMLInputElement | HTMLSelectElement;
  const { fall, ...ausgang } = ausAdresse(location.search);
  feld('q').value = ausgang.suche;
  feld('kat').value = ausgang.kategorie;
  feld('bezirk').value = ausgang.bezirk;

  const [{ anliegen: alle }, bezirke] = await Promise.all([
    fetch(wurzel.dataset.anliegen ?? '').then(
      (antwort) => antwort.json() as Promise<{ anliegen: Anliegen[] }>,
    ),
    ladeBezirke(wurzel.dataset.bezirke ?? ''),
    ladeSymbole(symbole),
    schriftenGeladen(),
  ]);
  const nachId = new Map(alle.map((anliegen) => [anliegen.id, anliegen]));

  const rahmen = suche('.karte-rahmen', wurzel);
  const stand = suche('.karte-stand', wurzel);
  const ergebnis = suche('.karte-ergebnis', wurzel);
  const liste = suche('.karte-liste', wurzel);
  const flaeche = suche('.karte-flaeche', wurzel);
  const blase = suche('.karte-blase', wurzel);
  const meldung = suche('.karte-meldung', wurzel);

  // ── Karte ──────────────────────────────────────────────────────────────────
  const punkte = anliegenEbene();
  punkte.lade(alle);
  const flaechen = bezirksEbene(bezirke);
  const eigenerOrt = new VectorSource();
  const view = ansicht();
  const karte = new OlMap({
    target: flaeche,
    controls: bedienelemente({
      zoom: false,
      rotate: false,
      attributionOptions: { collapsible: false },
    }),
    layers: [
      grundkarte(kacheln, 'hell'),
      umlandEbene(bezirke),
      flaechen.ebene,
      new VectorLayer({ source: eigenerOrt, zIndex: 9 }),
      ...punkte.ebenen,
    ],
    view,
  });
  const verankert = new Overlay({ positioning: 'bottom-center', offset: [0, -50] });
  karte.addOverlay(verankert);

  const dauer = (wert: number) => (ruhig() ? 0 : wert);
  const ganzeStadt = () => {
    view.fit(STADT, { duration: dauer(500), padding: RAND_STADT });
  };
  view.fit(STADT, { padding: RAND_STADT });

  // ── Zustand ────────────────────────────────────────────────────────────────
  // Wer schon während des Ladens tippt oder wählt, soll das nicht noch einmal tun müssen.
  let filter: Filter = {
    ...ausgang,
    suche: feld('q').value,
    kategorie: feld('kat').value,
    bezirk: feld('bezirk').value,
  };
  let treffer: Anliegen[] = [];
  let auswahl: number | null = null;
  let modus: Modus = 'anliegen';
  let leiste: ReturnType<typeof zeitleiste> | undefined;

  function merkeAdresse() {
    const anfrage = alsAdresse(filter, auswahl);
    history.replaceState(null, '', anfrage ? `?${anfrage}` : location.pathname);
  }

  function wende(neu: Partial<Filter>) {
    filter = { ...filter, ...neu };
    treffer = alle.filter((anliegen) => passt(anliegen, filter));
    const ohneBezirk = alle.filter((anliegen) => passt(anliegen, { ...filter, bezirk: '' }));
    punkte.zeige(treffer);
    flaechen.setze({
      gewaehlt: filter.bezirk,
      anzahl: zaehle(ohneBezirk, ({ bezirk }) => bezirk),
    });
    if (auswahl !== null && !treffer.some(({ id }) => id === auswahl)) schliesse();
    leiste?.zeige(alle.filter((anliegen) => passt(anliegen, { ...filter, von: 0, bis: Infinity })));
    zeigeStand();
    zeigeListe();
    merkeAdresse();
  }

  function zeigeStand() {
    const ohneStand = alle.filter((anliegen) => passt(anliegen, { ...filter, stand: '' }));
    const anzahl = zaehle(ohneStand, (anliegen) => anliegen.stand);
    for (const knopf of stand.querySelectorAll('button')) {
      const wert = knopf.value as Stand;
      knopf.setAttribute('aria-pressed', String(filter.stand === wert));
      suche('b', knopf).textContent = zahl(anzahl.get(wert) ?? 0);
    }
  }

  // ── Liste ──────────────────────────────────────────────────────────────────
  function eintrag(anliegen: Anliegen): HTMLLIElement {
    const angaben = [anliegen.status, anliegen.bezirk, anliegen.datum].filter(Boolean).join(' · ');
    return el(
      'li',
      {},
      el(
        'button',
        {
          type: 'button',
          'data-id': String(anliegen.id),
          'aria-pressed': String(anliegen.id === auswahl),
        },
        el('i', { class: `stand-punkt stand-${anliegen.stand}`, 'aria-hidden': 'true' }),
        el('span', {}, el('strong', {}, anliegen.titel), el('small', {}, angaben)),
      ),
    );
  }

  /** Treffer im sichtbaren Ausschnitt: Abstimmungen zuerst, dann nach Nähe zur Mitte. */
  function imAusschnitt(): Anliegen[] {
    const [west = 0, sued = 0, ost = 0, nord = 0] = view.calculateExtent(karte.getSize());
    const [mitteX = 0, mitteY = 0] = getCenter([west, sued, ost, nord]);
    const offen = (anliegen: Anliegen) => Number(anliegen.stand === 'abstimmung');
    return treffer
      .map((anliegen) => {
        const [x = 0, y = 0] = punkte.ort(anliegen.id) ?? [];
        return { anliegen, x, y, abstand: Math.hypot(x - mitteX, y - mitteY) };
      })
      .filter(({ x, y }) => x >= west && x <= ost && y >= sued && y <= nord)
      .sort((a, b) => offen(b.anliegen) - offen(a.anliegen) || a.abstand - b.abstand)
      .map(({ anliegen }) => anliegen);
  }

  function zeigeListe() {
    const nahe = imAusschnitt();
    const vollstaendig = nahe.length === treffer.length;
    ergebnis.replaceChildren(
      el('b', {}, zahl(nahe.length)),
      vollstaendig ? ' Anliegen' : ` von ${zahl(treffer.length)} Anliegen im Ausschnitt`,
    );
    const rest = nahe.length - HOECHSTENS_IN_LISTE;
    let hinweis = '';
    if (treffer.length === 0) hinweis = 'Kein Anliegen passt zu diesen Filtern.';
    else if (nahe.length === 0) hinweis = 'Im Ausschnitt liegt kein Anliegen. Zoomen Sie heraus.';
    else if (rest > 0) hinweis = `${zahl(rest)} weitere erscheinen, wenn Sie hineinzoomen.`;
    liste.replaceChildren(
      ...nahe.slice(0, HOECHSTENS_IN_LISTE).map(eintrag),
      ...(hinweis ? [el('li', { class: 'karte-rest' }, hinweis)] : []),
    );
  }

  for (const bereich of [liste, blase]) {
    bereich.addEventListener('click', (ereignis) => {
      const knopf = knopfUnter(ereignis, 'button[data-id]');
      if (knopf) waehle(Number(knopf.dataset.id), { zoome: true, fokus: true });
    });
  }
  const deute = (ereignis: Event) => {
    const knopf = knopfUnter(ereignis, 'button[data-id]');
    punkte.deute(knopf ? Number(knopf.dataset.id) : null);
  };
  const deuteNicht = () => {
    punkte.deute(null);
  };
  liste.addEventListener('pointerover', deute);
  liste.addEventListener('focusin', deute);
  liste.addEventListener('pointerleave', deuteNicht);
  liste.addEventListener('focusout', deuteNicht);

  // ── Auswahl ────────────────────────────────────────────────────────────────
  function schliesse() {
    blase.hidden = true;
    verankert.setPosition(undefined);
    markiere(null);
  }

  function markiere(id: number | null) {
    auswahl = id;
    punkte.deute(null);
    punkte.waehle(id);
    for (const knopf of liste.querySelectorAll<HTMLButtonElement>('button[data-id]')) {
      knopf.setAttribute('aria-pressed', String(knopf.dataset.id === String(id)));
    }
    merkeAdresse();
  }

  function schliessknopf() {
    const knopf = el(
      'button',
      { class: 'karte-zu', type: 'button', 'aria-label': 'Schließen' },
      symbol(symbole, 'schliessen'),
    );
    knopf.addEventListener('click', () => {
      const zuletzt = auswahl;
      schliesse();
      const ziel = liste.querySelector<HTMLButtonElement>(`button[data-id="${zuletzt ?? ''}"]`);
      (ziel ?? flaeche).focus();
    });
    return knopf;
  }

  /** Zeigt die Blase am Ort oder, wenn die Karte dafür zu klein ist, an ihrem unteren Rand. */
  function zeigeBlase(ort: Coordinate, { zoome = false, fokus = false } = {}) {
    const klein = flaeche.clientWidth < SCHMAL || flaeche.clientHeight < NIEDRIG;
    blase.hidden = false;
    if (klein) {
      verankert.setPosition(undefined);
      rahmen.append(blase);
    } else {
      verankert.setElement(blase);
      verankert.setPosition(ort);
    }
    fuehreHin(ort, klein ? -70 : 100, zoome);
    if (!fokus) return;
    // Auf schmalen Bildschirmen steht die Liste unter der Karte.
    rahmen.scrollIntoView({ block: 'nearest', behavior: ruhig() ? 'auto' : 'smooth' });
    blase.focus({ preventScroll: true });
  }

  function fuelleBlase(anliegen: Anliegen) {
    const ort = [anliegen.ort, anliegen.bezirk && `Stadtbezirk ${anliegen.bezirk}`];
    const stimmen =
      anliegen.stimmen === 0
        ? null
        : el(
            'div',
            { class: 'karte-blase-stimmen' },
            el('b', {}, `${anliegen.dafuer}\u00a0% dafür`),
            el(
              'span',
              {},
              `${zahl(anliegen.stimmen)} ${anliegen.stimmen === 1 ? 'Stimme' : 'Stimmen'}`,
            ),
            el('progress', {
              max: '100',
              value: String(anliegen.dafuer),
              'aria-label': 'Zustimmung',
            }),
          );
    blase.replaceChildren(
      schliessknopf(),
      el('span', { class: `status-badge ${anliegen.statusKlasse}` }, anliegen.status),
      el('h2', {}, el('a', { href: anliegen.url }, anliegen.titel)),
      el('p', { class: 'karte-blase-ort' }, symbol(symbole, 'ort'), ort.filter(Boolean).join(', ')),
      ...(stimmen ? [stimmen] : []),
      el(
        'a',
        { class: 'karte-blase-link', href: anliegen.url },
        anliegen.ende ? `Mitreden und abstimmen bis ${anliegen.ende}` : 'Zur Fallakte',
        symbol(symbole, 'pfeil'),
      ),
    );
  }

  /** Mehrere Anliegen am selben Ort trennt auch die größte Zoomstufe nicht. */
  function waehleOrt(anliegen: Anliegen[], ort: Coordinate) {
    markiere(null);
    const eintraege = el('ol', { class: 'karte-gruppe' }, ...anliegen.map(eintrag));
    blase.replaceChildren(
      schliessknopf(),
      el('h2', {}, `${zahl(anliegen.length)} Anliegen an diesem Ort`),
      eintraege,
    );
    zeigeBlase(ort, { fokus: true });
  }

  function waehle(id: number, { zoome = false, fokus = false } = {}) {
    const anliegen = nachId.get(id);
    const ort = punkte.ort(id);
    if (!anliegen || !ort) return;
    if (modus !== 'anliegen') setzeModus('anliegen');
    markiere(id);
    fuelleBlase(anliegen);
    zeigeBlase(ort, { zoome, fokus });
  }

  /** Bringt einen Ort in die Mitte. `versatz` schiebt ihn in Pixeln nach unten. */
  function fuehreHin(ort: Coordinate, versatz: number, zoome: boolean) {
    const jetzt = view.getZoom() ?? 12;
    const zoom = zoome ? Math.max(jetzt, 15) : jetzt;
    const [x = 0, y = 0] = ort;
    const center = [x, y + versatz * view.getResolutionForZoom(zoom)];
    view.animate({ center, zoom, duration: dauer(600) });
  }

  const zoomeAuf = (ausschnitt: Extent, padding: number[]) => {
    view.fit(ausschnitt, { duration: dauer(500), padding });
  };

  // ── Zeigen und Klicken auf der Karte ───────────────────────────────────────
  const objektBei = (pixel: Pixel) => {
    const ebenen: Layer[] = modus === 'bezirke' ? [flaechen.ebene] : punkte.ebenen;
    return karte.forEachFeatureAtPixel(pixel, (objekt) => objekt, {
      hitTolerance: modus === 'bezirke' ? 0 : 6,
      layerFilter: (ebene) => ebenen.includes(ebene),
    });
  };

  karte.on('singleclick', ({ pixel }) => {
    const objekt = objektBei(pixel);
    if (!objekt) {
      if (auswahl !== null) schliesse();
      return;
    }
    if (modus === 'bezirke') {
      waehleBezirk(bezirksname(objekt));
      return;
    }
    const gruppe = mitglieder(objekt);
    if (gruppe.length < 2) {
      waehle(anliegenVon(gruppe[0] ?? objekt).id);
      return;
    }
    const ausschnitt = createEmpty();
    for (const punkt of gruppe) {
      const geometrie = punkt.getGeometry();
      if (geometrie) extend(ausschnitt, geometrie.getExtent());
    }
    const kleinsterAbstand = GRUPPENABSTAND * view.getResolutionForZoom(view.getMaxZoom());
    if (Math.max(getWidth(ausschnitt), getHeight(ausschnitt)) < kleinsterAbstand) {
      waehleOrt(gruppe.map(anliegenVon), getCenter(ausschnitt));
    } else {
      zoomeAuf(ausschnitt, [80, 70, 130, 70]);
    }
  });
  karte.on('pointermove', ({ pixel, dragging }) => {
    if (dragging) return;
    const objekt = objektBei(pixel);
    flaeche.classList.toggle('zeigt', objekt !== undefined);
    if (modus === 'bezirke') flaechen.deute(objekt ? bezirksname(objekt) : '');
  });
  karte.on('moveend', zeigeListe);

  // ── Filter ─────────────────────────────────────────────────────────────────
  formular.addEventListener('submit', (ereignis) => {
    ereignis.preventDefault();
  });
  feld('q').addEventListener('focus', () => void ladeBeschreibungen());
  feld('q').addEventListener('input', () => {
    wende({ suche: feld('q').value });
    void ladeBeschreibungen();
  });
  feld('kat').addEventListener('change', () => {
    wende({ kategorie: feld('kat').value });
  });
  feld('bezirk').addEventListener('change', () => {
    waehleBezirk(feld('bezirk').value);
  });
  stand.addEventListener('click', (ereignis) => {
    const wert = knopfUnter(ereignis)?.value as Stand | undefined;
    if (wert) wende({ stand: filter.stand === wert ? '' : wert });
  });

  function waehleBezirk(name: string) {
    feld('bezirk').value = name;
    if (modus === 'bezirke') setzeModus('anliegen');
    wende({ bezirk: name });
    const umriss = bezirke.find((bezirk) => bezirksname(bezirk) === name)?.getGeometry();
    if (umriss) zoomeAuf(umriss.getExtent(), [30, 30, 104, 30]);
    else ganzeStadt();
  }

  let beschreibungen: 'fehlen' | 'laden' | 'da' = 'fehlen';
  /** Lädt die Texte zum Durchsuchen nach; für die Karte selbst wären sie nur Ballast. */
  async function ladeBeschreibungen() {
    if (beschreibungen !== 'fehlen') return;
    beschreibungen = 'laden';
    try {
      const antwort = await fetch(wurzel.dataset.texte ?? '');
      const { texte } = (await antwort.json()) as { texte: Record<string, string> };
      for (const anliegen of alle) anliegen.beschreibung = texte[anliegen.id] ?? '';
      beschreibungen = 'da';
      if (filter.suche) wende({});
    } catch {
      beschreibungen = 'fehlen';
      if (filter.suche) melde('Die Suche berücksichtigt gerade nur Titel, Ort und Aktenzeichen.');
    }
  }

  // ── Bedienelemente auf der Karte ───────────────────────────────────────────
  const modusLeiste = suche('.karte-modus', wurzel);
  function setzeModus(neu: Modus) {
    modus = neu;
    const flaechig = neu === 'bezirke';
    if (flaechig) {
      schliesse();
      ganzeStadt();
    }
    flaechen.setze({ flaechig });
    for (const ebene of punkte.ebenen) ebene.setVisible(!flaechig);
    for (const knopf of modusLeiste.querySelectorAll('button')) {
      knopf.setAttribute('aria-pressed', String(knopf.value === neu));
    }
  }
  modusLeiste.addEventListener('click', (ereignis) => {
    const wert = knopfUnter(ereignis)?.value as Modus | undefined;
    if (wert) setzeModus(wert);
  });

  const zoome = (stufen: number) => {
    view.animate({ zoom: (view.getZoom() ?? 12) + stufen, duration: dauer(220) });
  };
  suche('.karte-knoepfe', wurzel).addEventListener('click', (ereignis) => {
    const wert = knopfUnter(ereignis)?.value;
    if (wert === 'naeher') zoome(1);
    else if (wert === 'weiter') zoome(-1);
    else if (wert === 'stadt') ganzeStadt();
    else if (wert === 'standort') zeigeStandort();
  });

  let ausblenden: ReturnType<typeof setTimeout> | undefined;
  function melde(text: string) {
    clearTimeout(ausblenden);
    meldung.textContent = text;
    meldung.classList.add('sichtbar');
    ausblenden = setTimeout(() => {
      meldung.classList.remove('sichtbar');
    }, 6000);
  }

  /** Fragt den Standort erst nach dem Klick ab; er verlässt den Browser nicht. */
  function zeigeStandort() {
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const lage = [coords.longitude, coords.latitude];
        const ort = fromLonLat(lage);
        if (!bezirke.some((bezirk) => bezirk.getGeometry()?.intersectsCoordinate(ort))) {
          melde('Ihr Standort liegt außerhalb von Leipzig.');
          return;
        }
        const umkreis = new Feature(
          circular(lage, coords.accuracy, 48).transform('EPSG:4326', 'EPSG:3857'),
        );
        umkreis.setStyle(new Style({ fill: new Fill({ color: 'rgba(22, 93, 145, .14)' }) }));
        const punkt = new Feature(new Point(ort));
        punkt.setStyle(
          new Style({
            image: new Circle({
              radius: 8,
              fill: new Fill({ color: STANDFARBEN.laufend }),
              stroke: new Stroke({ color: '#fff', width: 3 }),
            }),
          }),
        );
        eigenerOrt.clear();
        eigenerOrt.addFeatures([umkreis, punkt]);
        fuehreHin(ort, 0, true);
      },
      () => {
        melde('Der Standort ist nicht verfügbar. Erlauben Sie den Zugriff in Ihrem Browser.');
      },
      { enableHighAccuracy: true, timeout: 10_000 },
    );
  }

  blase.addEventListener('keydown', (ereignis) => {
    if (ereignis.key === 'Escape') suche('.karte-zu', blase).click();
  });

  // ── Start ──────────────────────────────────────────────────────────────────
  wende({});
  if (alle.length > 0) {
    leiste = zeitleiste(suche('.karte-zeit', wurzel), symbole, alle, (von, bis) => {
      wende({ von, bis });
    });
  }
  if (filter.bezirk) waehleBezirk(filter.bezirk);
  else wende({});
  if (fall !== null) waehle(fall, { zoome: true });
  if (filter.suche) void ladeBeschreibungen();
  wurzel.classList.add('bereit');
}
