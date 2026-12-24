import { EINSTIEG, einstellung, fliege, RATHAUS, standpunkte, weich } from './drehbuch';
import type { Stadt } from './lesen';
import { alsLichter } from './lichter';
import type { LichtDaten, StadtLicht } from './lichter';
import { bildpunkt, kamera, vomMarkt } from './mathe';
import type { Blick, Vektor } from './mathe';
import { erzeugeSzene, pruefeGrafik } from './szene';
import type { Szene, Zustand } from './szene';

export interface Vorgabe {
  leinwand: HTMLCanvasElement;
  modell: string;
  lichter: string;
  /** Das Anliegen, dessen Weg beim Rollen erzählt wird. */
  geschichte: { id: number; point: [number, number]; votes: number; approval: number } | null;
  /** Läuft beim Aufgehen der Lichter mit; am Ende ist der Anteil 1. */
  beiJahr: (jahr: number, anteil: number) => void;
  /** Das Licht unter dem Zeiger mit seinem Bildpunkt in CSS-Pixeln. */
  beiZeigen: (licht: StadtLicht | null, x: number, y: number) => void;
  /** Selbst das gröbste Bild kommt zu langsam. */
  beiUeberlastung: () => void;
}

export interface Regie {
  /** 0 ist der Einstieg, 1 bis 7 sind die Schritte, 8 der Blick über alles. */
  setzeStelle: (stelle: number) => void;
  waehle: (punkt: [number, number] | null, id: number | null) => void;
  zeigeAuf: (x: number, y: number) => void;
  setzeSichtbar: (sichtbar: boolean) => void;
  /** Hält jede selbsttätige Bewegung an; beim Rollen wechselt das Bild dann ohne Flug. */
  setzeRuhe: (ruhe: boolean) => void;
  beende: () => void;
}

const AUFGANG_SEKUNDEN = 5.5;
const ERWACHEN_SEKUNDEN = 3;
/** Uhrzeit, zu der alle Lichter an sind und die Kamera angekommen ist. */
const ANGEKOMMEN = AUFGANG_SEKUNDEN + 1.5;
/** Feinheit des Bildes; auf langsamen Geräten geht es Stufe um Stufe hinunter. */
const FEINHEIT = [1, 0.8, 0.62, 0.48];
const ZU_LANGSAM_MS = 27;

export const ruhig = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

function lade(url: string, anteil: number): Promise<Stadt> {
  const arbeiter = new Worker(new URL('./arbeiter.ts', import.meta.url), { type: 'module' });
  return new Promise<Stadt>((fertig, gescheitert) => {
    arbeiter.addEventListener('message', ({ data }: MessageEvent<Stadt | { fehler: string }>) => {
      if ('fehler' in data) gescheitert(new Error(data.fehler));
      else fertig(data);
    });
    arbeiter.addEventListener('error', ({ message }) => {
      gescheitert(new Error(message));
    });
    // Im Arbeiter gilt seine eigene Adresse als Ausgangspunkt.
    arbeiter.postMessage({ url: new URL(url, location.href).href, anteil });
  }).finally(() => {
    arbeiter.terminate();
  });
}

/** Schwache Geräte bekommen weniger Häuser und Bäume und kein geglättetes Bild. */
function istSparsam(): boolean {
  const { deviceMemory = 8 } = navigator as Navigator & { deviceMemory?: number };
  return deviceMemory < 4 || Math.min(screen.width, screen.height) < 500;
}

const sollDatenSparen = () =>
  (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData === true;

/** Lädt die Stadt und hält sie am Laufen, solange sie zu sehen ist. */
export async function starteRegie(vorgabe: Vorgabe): Promise<Regie> {
  const { leinwand, geschichte } = vorgabe;
  if (sollDatenSparen()) throw new Error('Der Datensparmodus ist an.');
  pruefeGrafik();
  const sparsam = istSparsam();
  const [stadt, daten] = await Promise.all([
    lade(vorgabe.modell, sparsam ? 0.55 : 1),
    fetch(vorgabe.lichter).then((a) => a.json() as Promise<{ lichter: LichtDaten[] }>),
  ]);
  const lichter = alsLichter(daten.lichter);
  const szene: Szene = erzeugeSzene(leinwand, stadt, sparsam);
  szene.setzeLichter(lichter);

  let ruhe = ruhig();
  let uhr = ruhe ? ANGEKOMMEN : 0;
  let stelle = 0;
  let gerollt = 0;
  let sichtbar = true;
  let laeuft = 0;
  let zuletzt = 0;
  let stufe = sparsam ? 1 : 0;
  let traege = 0;
  let ziel: Blick = EINSTIEG;
  let ausgang: Blick = EINSTIEG;
  let wechsel = 1;
  let gewaehlt = -1;
  let matrix = new Float32Array(16);
  let ablauf = 0;

  function messe() {
    const { clientWidth: breite, clientHeight: hoehe } = leinwand;
    const dichte = Math.min(devicePixelRatio, sparsam ? 1.25 : 1.75) * (FEINHEIT[stufe] ?? 0.48);
    szene.setzeGroesse(
      Math.max(1, Math.round(breite * dichte)),
      Math.max(1, Math.round(hoehe * dichte)),
    );
  }

  /** Das Ziel liegt neben dem Text: auf breiten Schirmen rechts davon, auf schmalen darüber. */
  function versatz(): [number, number] {
    const breit = leinwand.clientWidth >= 860;
    const kapitel = weich(0.3, 0.9, gerollt) * (1 - weich(7.4, 8, gerollt));
    return breit ? [0.2 + 0.12 * kapitel, 0.02] : [0, 0.12 + 0.3 * kapitel];
  }

  function baue(): Zustand {
    ablauf = weich(0, 1, uhr / AUFGANG_SEKUNDEN);
    const anfang = fliege(ausgang, ziel, weich(0, 1, wechsel));
    const anflug = (1 - weich(0, 1, uhr / (AUFGANG_SEKUNDEN + 1))) ** 2;
    const start: Blick = {
      ...anfang,
      abstand: anfang.abstand * (1 + anflug * 1.1),
      neigung: anfang.neigung + anflug * 16,
      richtung: anfang.richtung + Math.sin(uhr * 0.045) * 9 - anflug * 28,
    };
    const orte = geschichte ? standpunkte(vomMarkt(geschichte.point), start) : [start, start];
    const bild = einstellung(geschichte ? gerollt : 0, orte);
    const held = geschichte ? lichter.findIndex(({ id }) => id === geschichte.id) : -1;
    const erzaehlt = bild.naehe > 0.02 && held >= 0;
    const licht = lichter[held];
    const spitze: Vektor = licht ? [...licht.ort, licht.hoehe * 1.55] : [0, 0, 0];
    return {
      blick: {
        ...bild.blick,
        // Hochkant ist das Bild schmal; mit mehr Abstand passt trotzdem genug hinein.
        abstand: bild.blick.abstand * (leinwand.clientWidth < leinwand.clientHeight ? 1.35 : 1),
        richtung: bild.blick.richtung + (erzaehlt ? Math.sin(uhr * 0.11) * 2.5 : 0),
      },
      versatz: versatz(),
      zeit: uhr,
      wach: weich(0.05, 1, uhr / ERWACHEN_SEKUNDEN),
      ablauf,
      gewaehlt: erzaehlt ? held : gewaehlt,
      ton: erzaehlt ? bild.ton : null,
      betonung: erzaehlt ? bild.naehe : gewaehlt >= 0 ? 0.35 : 0,
      abendrot: bild.abendrot,
      funken:
        geschichte && erzaehlt
          ? {
              ziel: spitze,
              fortschritt: bild.stimmen,
              umkreis: 760,
              dafuer: geschichte.approval / 100,
              anzahl: Math.min(600, geschichte.votes),
            }
          : null,
      bogen:
        erzaehlt && bild.vorlage > 0
          ? { von: spitze, nach: RATHAUS, fortschritt: bild.vorlage, farbe: [0.62, 0.42, 1] }
          : null,
      blende: weich(0, 0.9, uhr),
    };
  }

  function passeAn(dauer: number) {
    // Einzelne Aussetzer zählen nicht, erst eine halbe Sekunde am Stück.
    traege = dauer > ZU_LANGSAM_MS ? traege + 1 : Math.max(0, traege - 2);
    if (traege <= 24) return;
    traege = 0;
    if (stufe < FEINHEIT.length - 1) {
      stufe++;
      messe();
    } else vorgabe.beiUeberlastung();
  }

  function zeichne(zeit: number) {
    laeuft = 0;
    if (!sichtbar) return;
    const dauer = zuletzt ? Math.min(100, zeit - zuletzt) : 16;
    zuletzt = zeit;
    // Die Kamera holt den Stand des Rollens sanft ein, statt ihm ruckartig zu folgen.
    gerollt = ruhe
      ? Math.round(stelle)
      : gerollt + (stelle - gerollt) * (1 - Math.exp(-dauer / 190));
    wechsel = ruhe ? 1 : Math.min(1, wechsel + dauer / 1900);
    if (!ruhe) uhr += dauer / 1000;
    const zustand = baue();
    szene.zeichne(zustand);
    matrix = kamera(zustand.blick, leinwand.clientWidth / leinwand.clientHeight, zustand.versatz);
    if (ablauf < 1 || !gemeldet) {
      const anzahl = Math.round(lichter.length * ablauf);
      vorgabe.beiJahr(lichter[Math.max(0, anzahl - 1)]?.jahr ?? 0, ablauf);
      gemeldet = ablauf >= 1;
    }
    if (ruhe) return;
    passeAn(dauer);
    plane();
  }
  let gemeldet = false;

  function plane() {
    if (!laeuft && sichtbar) laeuft = requestAnimationFrame(zeichne);
  }

  const beobachter = new ResizeObserver(() => {
    messe();
    plane();
  });
  beobachter.observe(leinwand);
  messe();
  plane();

  return {
    setzeStelle(neu) {
      stelle = neu;
      plane();
    },
    waehle(punkt, id) {
      ausgang = fliege(ausgang, ziel, weich(0, 1, wechsel));
      wechsel = 0;
      gewaehlt = id === null ? -1 : lichter.findIndex((licht) => licht.id === id);
      const [x, y] = punkt ? vomMarkt(punkt) : EINSTIEG.ziel;
      ziel = punkt
        ? { ziel: [x, y, 40], abstand: 1350, neigung: 21, richtung: ausgang.richtung + 24 }
        : EINSTIEG;
      plane();
    },
    zeigeAuf(x, y) {
      if (gerollt > 0.35 && gerollt < 7.6) {
        vorgabe.beiZeigen(null, 0, 0);
        return;
      }
      const { clientWidth: breite, clientHeight: hoehe } = leinwand;
      let bester: { licht: StadtLicht; x: number; y: number; weit: number } | null = null;
      for (const licht of lichter) {
        const punkt = bildpunkt(matrix, [...licht.ort, licht.hoehe]);
        if (!punkt) continue;
        const [bx, by] = [punkt[0] * breite, punkt[1] * hoehe];
        const weit = Math.hypot(bx - x, by - y);
        if (weit < (bester?.weit ?? 24)) bester = { licht, x: bx, y: by, weit };
      }
      vorgabe.beiZeigen(bester?.licht ?? null, bester?.x ?? 0, bester?.y ?? 0);
    },
    setzeRuhe(neu) {
      ruhe = neu;
      if (ruhe) uhr = Math.max(uhr, ANGEKOMMEN);
      zuletzt = 0;
      plane();
    },
    setzeSichtbar(neu) {
      sichtbar = neu;
      zuletzt = 0;
      plane();
    },
    beende() {
      sichtbar = false;
      cancelAnimationFrame(laeuft);
      beobachter.disconnect();
      szene.beende();
    },
  };
}
