/** Vertrag mit `portal.abfragen.statistik`. */
export interface Statistikdaten {
  years: number[];
  eingereicht: number[];
  abgeschlossen: number[];
  genehmigt: number[];
  abgelehnt: number[];
  kategorie_labels: string[];
  kategorie_werte: number[];
  status_labels: string[];
  status_werte: number[];
  prioritaet_labels: string[];
  prioritaet_werte: number[];
}

export const summe = (werte: number[]) => werte.reduce((gesamt, wert) => gesamt + wert, 0);

export const prozent = (teil: number, gesamt: number) =>
  gesamt > 0 ? Math.round((teil / gesamt) * 100) : 0;

export function kumuliert(werte: number[]): number[] {
  let stand = 0;
  return werte.map((wert) => (stand += wert));
}

/** Das laufende Jahr ist unvollständig und trägt deshalb einen Stern. */
export const jahresbeschriftung = (jahre: number[]) =>
  jahre.map((jahr, index) => (index === jahre.length - 1 ? `${jahr}*` : String(jahr)));

export function mitDeckkraft(hex: string, deckkraft: number): string {
  const kanaele = (hex.slice(1).match(/.{2}/g) ?? []).map((kanal) => Number.parseInt(kanal, 16));
  return `rgba(${kanaele.join(', ')}, ${deckkraft})`;
}
