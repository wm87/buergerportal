/** Ausschnitt der Schnittstelle, die OpenLayers für Objekte aus Vektorkacheln anbietet. */
export interface Linie {
  get: (name: string) => unknown;
  getFlatCoordinates: () => number[];
  getEnds: () => number[] | number[][] | null;
}

function abstandZurStrecke(
  [px, py]: [number, number],
  [ax, ay]: [number, number],
  [bx, by]: [number, number],
): number {
  const [dx, dy] = [bx - ax, by - ay];
  const laenge = dx * dx + dy * dy;
  const anteil = laenge ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / laenge)) : 0;
  return Math.hypot(px - (ax + anteil * dx), py - (ay + anteil * dy));
}

/** Name der nächsten benannten Straße innerhalb des Umkreises, sonst leer. */
export function naechsteStrasse(
  linien: Iterable<Linie>,
  punkt: [number, number],
  umkreis: number,
): string {
  let name = '';
  let kleinster = umkreis;
  for (const linie of linien) {
    const strasse = linie.get('name');
    if (linie.get('ebene') !== 'roads' || typeof strasse !== 'string') continue;
    const koordinaten = linie.getFlatCoordinates();
    let beginn = 0;
    for (const ende of (linie.getEnds() ?? [koordinaten.length]).flat()) {
      for (let i = beginn + 2; i < ende; i += 2) {
        const [ax = 0, ay = 0, bx = 0, by = 0] = koordinaten.slice(i - 2, i + 2);
        const abstand = abstandZurStrecke(punkt, [ax, ay], [bx, by]);
        if (abstand < kleinster) [kleinster, name] = [abstand, strasse];
      }
      beginn = ende;
    }
  }
  return name;
}
