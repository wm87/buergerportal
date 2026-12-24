export type Vektor = [x: number, y: number, z: number];

/** Blick auf einen Punkt der Stadt: Entfernung in Metern, Winkel in Grad. */
export interface Blick {
  /** Ziel in Metern östlich und nördlich vom Markt, dazu die Höhe. */
  ziel: Vektor;
  abstand: number;
  /** 0 schaut waagerecht, 90 senkrecht nach unten. */
  neigung: number;
  /** Himmelsrichtung, in die geschaut wird; 0 ist Norden, 90 Osten. */
  richtung: number;
}

const BOGEN = Math.PI / 180;

export function auge({ ziel, abstand, neigung, richtung }: Blick): Vektor {
  const flach = Math.cos(neigung * BOGEN) * abstand;
  return [
    ziel[0] - Math.sin(richtung * BOGEN) * flach,
    ziel[1] - Math.cos(richtung * BOGEN) * flach,
    ziel[2] + Math.sin(neigung * BOGEN) * abstand,
  ];
}

/**
 * Kamera mal Projektion, spaltenweise. `versatz` schiebt das Bild seitlich und nach oben,
 * damit das Ziel neben dem Text liegt statt dahinter (Anteil der halben Bildbreite und -höhe).
 */
export function kamera(
  blick: Blick,
  seitenverhaeltnis: number,
  versatz: [number, number] = [0, 0],
  oeffnung = 38,
): Float32Array<ArrayBuffer> {
  const [ex, ey, ez] = auge(blick);
  const sinR = Math.sin(blick.richtung * BOGEN);
  const cosR = Math.cos(blick.richtung * BOGEN);
  const sinN = Math.sin(blick.neigung * BOGEN);
  const cosN = Math.cos(blick.neigung * BOGEN);
  const vorn: Vektor = [sinR * cosN, cosR * cosN, -sinN];
  const rechts: Vektor = [cosR, -sinR, 0];
  const oben: Vektor = [sinR * sinN, cosR * sinN, cosN];
  const f = 1 / Math.tan((oeffnung * BOGEN) / 2);
  const nah = Math.max(2, blick.abstand * 0.02);
  const fern = 40_000;
  const tiefe = (fern + nah) / (nah - fern);
  const punkt = (a: Vektor) => -(a[0] * ex + a[1] * ey + a[2] * ez);
  const [vx, vy] = versatz;
  const matrix = new Float32Array(16);
  const zeilen: [Vektor, number][] = [
    [rechts, punkt(rechts)],
    [oben, punkt(oben)],
    [vorn, punkt(vorn)],
  ];
  for (let spalte = 0; spalte < 4; spalte++) {
    const wert = (zeile: number) => {
      const [achse, schub] = zeilen[zeile] ?? [vorn, 0];
      return spalte < 3 ? (achse[spalte] ?? 0) : schub;
    };
    const w = wert(2);
    matrix[spalte * 4] = (f / seitenverhaeltnis) * wert(0) + vx * w;
    matrix[spalte * 4 + 1] = f * wert(1) + vy * w;
    matrix[spalte * 4 + 2] = -tiefe * w + (spalte === 3 ? (2 * fern * nah) / (nah - fern) : 0);
    matrix[spalte * 4 + 3] = w;
  }
  return matrix;
}

/** Bildpunkt eines Orts, von 0 bis 1 ab links oben; hinter der Kamera `null`. */
export function bildpunkt(matrix: Float32Array, [x, y, z]: Vektor): [number, number] | null {
  const m = (i: number) => matrix[i] ?? 0;
  const w = m(3) * x + m(7) * y + m(11) * z + m(15);
  if (w <= 0) return null;
  return [
    ((m(0) * x + m(4) * y + m(8) * z + m(12)) / w + 1) / 2,
    (1 - (m(1) * x + m(5) * y + m(9) * z + m(13)) / w) / 2,
  ];
}

const MITTE: [laenge: number, breite: number] = [12.3747, 51.3404];
const ERDRADIUS = 6_371_008.8;

/** Länge und Breite in Meter östlich und nördlich vom Markt, wie im Stadtmodell. */
export function vomMarkt([laenge, breite]: [number, number]): [number, number] {
  return [
    (laenge - MITTE[0]) * BOGEN * Math.cos(MITTE[1] * BOGEN) * ERDRADIUS,
    (breite - MITTE[1]) * BOGEN * ERDRADIUS,
  ];
}

/** Kehrt eine 4×4-Matrix um (Gauß-Jordan). */
export function umkehrung(m: Float32Array): Float32Array<ArrayBuffer> {
  const a = Array.from({ length: 4 }, (_, zeile) => [
    ...Array.from({ length: 4 }, (_, spalte) => m[spalte * 4 + zeile] ?? 0),
    ...Array.from({ length: 4 }, (_, spalte) => (spalte === zeile ? 1 : 0)),
  ]);
  for (let i = 0; i < 4; i++) {
    let groesste = i;
    for (let j = i + 1; j < 4; j++) {
      if (Math.abs(a[j]?.[i] ?? 0) > Math.abs(a[groesste]?.[i] ?? 0)) groesste = j;
    }
    [a[i], a[groesste]] = [a[groesste] ?? [], a[i] ?? []];
    const zeile = a[i] ?? [];
    const teiler = zeile[i] ?? 1;
    for (let k = 0; k < 8; k++) zeile[k] = (zeile[k] ?? 0) / teiler;
    a.forEach((andere, j) => {
      if (j === i) return;
      const faktor = andere[i] ?? 0;
      for (let k = 0; k < 8; k++) andere[k] = (andere[k] ?? 0) - faktor * (zeile[k] ?? 0);
    });
  }
  const ergebnis = new Float32Array(16);
  for (let zeile = 0; zeile < 4; zeile++) {
    for (let spalte = 0; spalte < 4; spalte++)
      ergebnis[spalte * 4 + zeile] = a[zeile]?.[spalte + 4] ?? 0;
  }
  return ergebnis;
}
