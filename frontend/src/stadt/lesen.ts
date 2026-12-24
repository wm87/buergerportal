import earcut from 'earcut';

/** Eine Einheit der Datei ist ein Viertelmeter; Ursprung ist der Markt. */
export const JE_METER = 4;

/** Dreiecke und Bänder, fertig für die Grafikkarte. Koordinaten in Viertelmetern. */
export interface Stadt {
  /** Je Ecke x, y, z und eine Kennzahl des Hauses; negativ bedeutet Wand, sonst Dach. */
  haeuser: Int16Array<ArrayBuffer>;
  /** Je Ecke x, y, Richtung quer zur Straße (x, y), Weg entlang der Straße und Breite. */
  strassen: Int16Array<ArrayBuffer>;
  /** Je Ecke x und y. */
  wasser: Int16Array<ArrayBuffer>;
  gruen: Int16Array<ArrayBuffer>;
  /** Je Baum x, y, Höhe in Viertelmetern und eine Zufallszahl. */
  baeume: Int16Array<ArrayBuffer>;
}

class Leser {
  private stelle = 0;
  constructor(private readonly daten: Uint8Array) {}

  text(laenge: number): string {
    this.stelle += laenge;
    return String.fromCharCode(...this.daten.subarray(this.stelle - laenge, this.stelle));
  }

  zahl(): number {
    let wert = 0;
    let faktor = 1;
    for (;;) {
      const byte = this.daten[this.stelle++] ?? 0;
      wert += (byte & 127) * faktor;
      if (byte < 128) return wert;
      faktor *= 128;
    }
  }

  ganz(): number {
    const wert = this.zahl();
    return wert % 2 === 0 ? wert / 2 : -(wert + 1) / 2;
  }

  linien(): [number, number][][] {
    let x = 0;
    let y = 0;
    return Array.from({ length: this.zahl() }, () =>
      Array.from({ length: this.zahl() }, (): [number, number] => {
        x += this.ganz();
        y += this.ganz();
        return [x, y];
      }),
    );
  }
}

/** Wächst beim Schreiben, damit die Zahl der Ecken nicht vorher feststehen muss. */
class Puffer {
  private daten: Int16Array<ArrayBuffer>;
  private laenge = 0;
  constructor(anfang: number) {
    this.daten = new Int16Array(anfang);
  }

  schreibe(...werte: number[]) {
    if (this.laenge + werte.length > this.daten.length) {
      const groesser = new Int16Array(this.daten.length * 2);
      groesser.set(this.daten);
      this.daten = groesser;
    }
    for (const wert of werte) this.daten[this.laenge++] = wert;
  }

  fertig() {
    return this.daten.slice(0, this.laenge);
  }
}

function lesHaeuser(leser: Leser, anteil: number) {
  const puffer = new Puffer(8_000_000);
  const anzahl = leser.zahl();
  for (let haus = 0; haus < anzahl; haus++) {
    // Die unteren drei Bits nennen die Art des Hauses, der Rest unterscheidet es von den anderen.
    const kennzahl = ((haus * 7919) % 4093) * 8 + leser.zahl();
    const zeichnen = haus < anzahl * anteil;
    let x = leser.ganz();
    let y = leser.ganz();
    for (let flaechen = leser.zahl(); flaechen > 0; flaechen--) {
      const ecken: number[] = [];
      const hoehen: number[] = [];
      const loecher: number[] = [];
      let hoehe = 0;
      const ringe = leser.zahl();
      for (let ring = 0; ring < ringe; ring++) {
        const beginn = hoehen.length;
        if (ring > 0) loecher.push(beginn);
        const punkte = leser.zahl();
        const aussen: boolean[] = [];
        for (let i = 0; i < punkte; i++) {
          x += leser.ganz();
          y += leser.ganz();
          const sprung = leser.zahl();
          const wert = Math.floor(sprung / 2);
          hoehe += wert % 2 === 0 ? wert / 2 : -(wert + 1) / 2;
          ecken.push(x, y);
          hoehen.push(hoehe);
          aussen.push(sprung % 2 === 1);
        }
        if (!zeichnen) continue;
        for (let i = 0; i < punkte; i++) {
          if (!aussen[i]) continue;
          const a = beginn + i;
          const b = beginn + ((i + 1) % punkte);
          const [ax = 0, ay = 0, bx = 0, by = 0] = [
            ecken[a * 2],
            ecken[a * 2 + 1],
            ecken[b * 2],
            ecken[b * 2 + 1],
          ];
          const wand = -1 - kennzahl;
          const [az = 0, bz = 0] = [hoehen[a], hoehen[b]];
          puffer.schreibe(ax, ay, 0, wand, bx, by, 0, wand, bx, by, bz, wand);
          puffer.schreibe(ax, ay, 0, wand, bx, by, bz, wand, ax, ay, az, wand);
        }
      }
      if (!zeichnen) continue;
      for (const ecke of earcut(ecken, loecher)) {
        puffer.schreibe(
          ecken[ecke * 2] ?? 0,
          ecken[ecke * 2 + 1] ?? 0,
          hoehen[ecke] ?? 0,
          kennzahl,
        );
      }
    }
  }
  return puffer.fertig();
}

function lesStrassen(leser: Leser) {
  const puffer = new Puffer(2_000_000);
  for (let klassen = leser.zahl(); klassen > 0; klassen--) {
    const breite = leser.zahl();
    leser.linien().forEach((linie, nummer) => {
      // Ein zufälliger Anfang, damit Laternen und Autos nicht überall im Gleichtakt stehen.
      let weg = (nummer * 397) % 4000;
      for (let i = 1; i < linie.length; i++) {
        const [ax, ay] = linie[i - 1] ?? [0, 0];
        const [bx, by] = linie[i] ?? [0, 0];
        const laenge = Math.hypot(bx - ax, by - ay);
        if (laenge === 0) continue;
        const qx = Math.round((-(by - ay) / laenge) * 32000);
        const qy = Math.round(((bx - ax) / laenge) * 32000);
        const ende = weg + laenge;
        const ecke = (x: number, y: number, seite: number, strecke: number) => {
          puffer.schreibe(x, y, qx * seite, qy * seite, strecke, breite * seite);
        };
        ecke(ax, ay, 1, weg);
        ecke(ax, ay, -1, weg);
        ecke(bx, by, -1, ende);
        ecke(ax, ay, 1, weg);
        ecke(bx, by, -1, ende);
        ecke(bx, by, 1, ende);
        weg = ende;
      }
    });
  }
  return puffer.fertig();
}

function lesFlaechen(leser: Leser) {
  const puffer = new Puffer(200_000);
  for (const flaeche of leser.linien()) {
    const ecken = flaeche.flat();
    for (const ecke of earcut(ecken))
      puffer.schreibe(ecken[ecke * 2] ?? 0, ecken[ecke * 2 + 1] ?? 0);
  }
  return puffer.fertig();
}

/** Verteilt Bäume zufällig, aber immer gleich, nach Fläche auf die Dreiecke der Grünanlagen. */
export function pflanze(gruen: Int16Array, hoechstens: number): Int16Array<ArrayBuffer> {
  let stand = 20260101;
  const zufall = () => {
    stand = (Math.imul(stand, 1664525) + 1013904223) >>> 0;
    return stand / 2 ** 32;
  };
  const dreiecke = [];
  let gesamt = 0;
  for (let i = 0; i + 5 < gruen.length; i += 6) {
    const [ax = 0, ay = 0, bx = 0, by = 0, cx = 0, cy = 0] = gruen.subarray(i, i + 6);
    const flaeche = Math.abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2 / JE_METER ** 2;
    gesamt += flaeche;
    dreiecke.push({ ax, ay, bx, by, cx, cy, flaeche });
  }
  const jeFlaeche = Math.min(1 / 85, hoechstens / Math.max(gesamt, 1));
  const puffer = new Puffer(4096);
  for (const { ax, ay, bx, by, cx, cy, flaeche } of dreiecke) {
    for (let rest = flaeche * jeFlaeche; rest > zufall(); rest--) {
      let [u, v] = [zufall(), zufall()];
      if (u + v > 1) [u, v] = [1 - u, 1 - v];
      const x = ax + (bx - ax) * u + (cx - ax) * v;
      const y = ay + (by - ay) * u + (cy - ay) * v;
      puffer.schreibe(x, y, (8 + zufall() ** 1.6 * 15) * JE_METER, zufall() * 32000);
    }
  }
  return puffer.fertig();
}

/** Aufbau der Datei: siehe `werkzeuge/stadt_bauen.py`. `anteil` lässt die kleinsten Häuser weg. */
export function lies(daten: Uint8Array, anteil = 1): Stadt {
  const leser = new Leser(daten);
  if (leser.text(6) !== 'STADT2') throw new Error('Unbekanntes Format des Stadtmodells.');
  const haeuser = lesHaeuser(leser, anteil);
  const strassen = lesStrassen(leser);
  const wasser = lesFlaechen(leser);
  const gruen = lesFlaechen(leser);
  return { haeuser, strassen, wasser, gruen, baeume: pflanze(gruen, 45_000 * anteil ** 2) };
}
