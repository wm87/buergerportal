import type { Stand } from '../karte/daten';
import { vomMarkt } from './mathe';
import type { Vektor } from './mathe';
import type { Licht } from './szene';

/** Vertrag mit `portal.abfragen.lichter`. */
export type LichtDaten = [
  id: number,
  titel: string,
  laenge: number,
  breite: number,
  stand: Stand,
  jahr: number,
];

export interface StadtLicht extends Licht {
  id: number;
  titel: string;
  stand: Stand;
  jahr: number;
}

export const TON: Record<Stand, Vektor> = {
  abstimmung: [0.52, 0.24, 1],
  laufend: [0.12, 0.52, 1],
  entschieden: [1, 0.56, 0.22],
};
const HOEHE: Record<Stand, number> = { abstimmung: 200, laufend: 140, entschieden: 95 };

/** Die Lichter gehen in der Reihenfolge auf, in der die Anliegen eingereicht wurden. */
export function alsLichter(daten: LichtDaten[]): StadtLicht[] {
  return daten.map(([id, titel, laenge, breite, stand, jahr], stelle) => ({
    id,
    titel,
    stand,
    jahr,
    ort: vomMarkt([laenge, breite]),
    farbe: TON[stand],
    hoehe: HOEHE[stand],
    aufgang: stelle / Math.max(1, daten.length),
    puls: stand === 'abstimmung',
  }));
}
