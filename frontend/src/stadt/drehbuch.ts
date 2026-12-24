import { TON } from './lichter';
import type { Blick, Vektor } from './mathe';

/** Turm des Neuen Rathauses, vom Markt aus gemessen. */
export const RATHAUS: Vektor = [-152, -452, 105];
/** Kapitel: 0 ist der Einstieg, 1 bis 7 sind die Schritte, 8 ist der Blick über die ganze Stadt. */
export const FINALE = 8;
export const EINSTIEG: Blick = { ziel: [60, -160, 20], abstand: 1950, neigung: 21, richtung: 18 };

export interface Einstellung {
  blick: Blick;
  /** Wie weit Stimmen und Vorlage unterwegs sind, von 0 bis 1. */
  stimmen: number;
  vorlage: number;
  /** Wie stark das eine Anliegen hervortritt. */
  naehe: number;
  ton: Vektor;
  abendrot: number;
}

const zwischen = (a: number, b: number, t: number) => a + (b - a) * t;
export const weich = (von: number, bis: number, wert: number) => {
  const t = Math.min(1, Math.max(0, (wert - von) / (bis - von)));
  return t * t * (3 - 2 * t);
};
const mische = (a: Vektor, b: Vektor, t: number): Vektor => [
  zwischen(a[0], b[0], t),
  zwischen(a[1], b[1], t),
  zwischen(a[2], b[2], t),
];

/** Kamerafahrt zwischen zwei Einstellungen; über weite Strecken steigt sie auf und wieder ab. */
export function fliege(a: Blick, b: Blick, t: number): Blick {
  const strecke = Math.hypot(b.ziel[0] - a.ziel[0], b.ziel[1] - a.ziel[1]);
  const anstieg = 1 + Math.sin(Math.PI * t) * Math.min(0.9, strecke / 2600);
  const drehung = ((((b.richtung - a.richtung) % 360) + 540) % 360) - 180;
  return {
    ziel: mische(a.ziel, b.ziel, t),
    abstand: Math.exp(zwischen(Math.log(a.abstand), Math.log(b.abstand), t)) * anstieg,
    neigung: zwischen(a.neigung, b.neigung, t),
    richtung: a.richtung + drehung * t,
  };
}

/** Die neun Standpunkte der Kamera für ein Anliegen an diesem Ort. */
export function standpunkte([x, y]: [number, number], anfang: Blick): Blick[] {
  const zumRathaus = [RATHAUS[0] - x, RATHAUS[1] - y] as const;
  const weit = Math.hypot(...zumRathaus);
  const hin = (Math.atan2(zumRathaus[0], zumRathaus[1]) * 180) / Math.PI;
  const mitte: Vektor = [x + zumRathaus[0] * 0.55, y + zumRathaus[1] * 0.55, 40];
  return [
    anfang,
    { ziel: [x, y, 60], abstand: 560, neigung: 24, richtung: hin - 70 },
    { ziel: [x, y, 45], abstand: 430, neigung: 19, richtung: hin - 38 },
    { ziel: [x, y, 20], abstand: 820, neigung: 54, richtung: hin - 10 },
    { ziel: [x, y, 70], abstand: 1150, neigung: 23, richtung: hin + 24 },
    { ziel: mitte, abstand: Math.max(760, weit * 1.7), neigung: 21, richtung: hin + 6 },
    { ziel: [RATHAUS[0], RATHAUS[1], 48], abstand: 430, neigung: 17, richtung: hin + 34 },
    { ziel: [x, y, 50], abstand: 480, neigung: 16, richtung: hin + 150 },
    { ziel: [100, -420, 0], abstand: 4300, neigung: 33, richtung: hin + 190 },
  ];
}

/** Was bei einem Stand des Rollens zu sehen ist; ganze Zahlen sind die Mitten der Kapitel. */
export function einstellung(stelle: number, orte: Blick[]): Einstellung {
  const p = Math.min(orte.length - 1, Math.max(0, stelle));
  const von = Math.min(Math.floor(p), orte.length - 2);
  const [a = EINSTIEG, b = EINSTIEG] = [orte[von], orte[von + 1]];
  // Rund um die Mitte eines Kapitels steht die Kamera fast still, damit man lesen kann.
  const blick = fliege(a, b, weich(0.1, 0.9, p - von));
  const wirdAbgestimmt = weich(3.45, 3.9, p);
  const istErledigt = weich(6.6, 7.05, p);
  return {
    blick,
    stimmen: Math.min(1, Math.max(0, (p - 3.45) / 1.15)),
    vorlage: weich(4.5, 5.2, p) * (1 - weich(5.55, 5.9, p)),
    naehe: weich(0.25, 0.8, p) * (1 - weich(7.3, 7.9, p)),
    ton: mische(mische(TON.laufend, TON.abstimmung, wirdAbgestimmt), TON.entschieden, istErledigt),
    abendrot: 1 - 0.75 * weich(0.4, 2.5, p) + 0.75 * weich(6.4, 8, p),
  };
}

/** Tag im Ablauf, passend zum Stand des Rollens. */
export function tagBei(stelle: number, tage: number[]): number {
  const p = Math.min(tage.length, Math.max(1, stelle)) - 1;
  const von = Math.min(Math.floor(p), tage.length - 2);
  return Math.round(zwischen(tage[von] ?? 0, tage[von + 1] ?? 0, weich(0.1, 0.9, p - von)));
}
