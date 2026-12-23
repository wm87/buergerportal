export type Stand = 'abstimmung' | 'laufend' | 'entschieden';

/** Vertrag mit `portal.abfragen.kartendaten`. */
export interface Anliegen {
  id: number;
  titel: string;
  aktenzeichen: string;
  kategorie: string;
  symbol: string;
  stand: Stand;
  status: string;
  statusKlasse: string;
  ort: string;
  bezirk: string;
  punkt: [laenge: number, breite: number];
  jahr: number;
  datum: string;
  stimmen: number;
  dafuer: number;
  ende: string | null;
  url: string;
  /** Kommt aus `portal.abfragen.kartentexte`, sobald jemand sucht. */
  beschreibung?: string;
}

export interface Filter {
  suche: string;
  kategorie: string;
  bezirk: string;
  stand: Stand | '';
  von: number;
  bis: number;
}

export const KEIN_FILTER: Filter = {
  suche: '',
  kategorie: '',
  bezirk: '',
  stand: '',
  von: 0,
  bis: Infinity,
};

const normal = (text: string) => text.toLocaleLowerCase('de').trim();

export function passt(anliegen: Anliegen, filter: Filter): boolean {
  const suche = normal(filter.suche);
  return (
    (!filter.kategorie || anliegen.kategorie === filter.kategorie) &&
    (!filter.bezirk || anliegen.bezirk === filter.bezirk) &&
    (!filter.stand || anliegen.stand === filter.stand) &&
    anliegen.jahr >= filter.von &&
    anliegen.jahr <= filter.bis &&
    (!suche ||
      [
        anliegen.titel,
        anliegen.ort,
        anliegen.aktenzeichen,
        anliegen.bezirk,
        anliegen.beschreibung ?? '',
      ].some((text) => normal(text).includes(suche)))
  );
}

/** Zählt die Werte, die `schluessel` für jedes Element liefert. */
export function zaehle<T, K>(elemente: Iterable<T>, schluessel: (element: T) => K): Map<K, number> {
  const anzahl = new Map<K, number>();
  for (const element of elemente) {
    const wert = schluessel(element);
    anzahl.set(wert, (anzahl.get(wert) ?? 0) + 1);
  }
  return anzahl;
}

/** Filter aus der Adresse, damit sich ein Kartenausschnitt verlinken lässt. */
export function ausAdresse(anfrage: string): Filter & { fall: number | null } {
  const werte = new URLSearchParams(anfrage);
  const stand = werte.get('stand') ?? '';
  return {
    ...KEIN_FILTER,
    suche: werte.get('q') ?? '',
    kategorie: werte.get('kat') ?? '',
    bezirk: werte.get('bezirk') ?? '',
    stand: stand === 'abstimmung' || stand === 'laufend' || stand === 'entschieden' ? stand : '',
    fall: Number(werte.get('fall')) || null,
  };
}

export function alsAdresse(filter: Filter, fall: number | null): string {
  const werte = {
    q: filter.suche,
    kat: filter.kategorie,
    bezirk: filter.bezirk,
    stand: filter.stand,
    fall: fall ? String(fall) : '',
  };
  return new URLSearchParams(Object.entries(werte).filter(([, wert]) => wert)).toString();
}
