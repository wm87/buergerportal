import { Icon, Style } from 'ol/style';
import type { Stand } from './daten';

export const STANDFARBEN: Record<Stand, string> = {
  abstimmung: '#7C3AED',
  laufend: '#165D91',
  entschieden: '#7F8D9D',
};
const REIHENFOLGE: Stand[] = ['abstimmung', 'laufend', 'entschieden'];

let symbole = new Map<string, string>();

/** Liest die Symbole des Portals ein, damit Marker und Oberfläche dieselben zeigen. */
export async function ladeSymbole(url: string): Promise<void> {
  const text = await (await fetch(url)).text();
  const dokument = new DOMParser().parseFromString(text, 'image/svg+xml');
  symbole = new Map(
    [...dokument.querySelectorAll('symbol')].map((symbol) => [symbol.id, symbol.innerHTML]),
  );
}

const alsBild = (svg: string) => `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;

const speicher = new Map<string, Style>();
function einmal(schluessel: string, baue: () => Style): Style {
  let stil = speicher.get(schluessel);
  if (!stil) speicher.set(schluessel, (stil = baue()));
  return stil;
}

/** Runder Marker mit dem Symbol des Themas; hervorgehoben als Nadel mit Spitze. */
export function markerSvg(symbol: string, farbe: string, hervorgehoben: boolean): string {
  const zeichen = `<g fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" color="#fff" transform="translate(13 13) scale(.75)">${symbole.get(symbol) ?? ''}</g>`;
  const form = hervorgehoben
    ? `<path d="M22 47c-5-7-16-13-16-25a16 16 0 0 1 32 0c0 12-11 18-16 25z" fill="${farbe}" stroke="#fff" stroke-width="2.5"/>`
    : `<circle cx="22" cy="22" r="14.500" fill="${farbe}" stroke="#fff" stroke-width="2.5"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="44" height="50" viewBox="0 0 44 50"><ellipse cx="22" cy="${hervorgehoben ? 47 : 37}" rx="${hervorgehoben ? 6 : 10}" ry="2.500" fill="#0C3354" opacity=".22"/>${form}${zeichen}</svg>`;
}

export function marker(symbol: string, farbe: string, hervorgehoben = false): Style {
  return einmal(`${symbol}${farbe}${hervorgehoben}`, () => {
    return new Style({
      image: new Icon({
        src: alsBild(markerSvg(symbol, farbe, hervorgehoben)),
        anchor: hervorgehoben ? [0.5, 0.94] : [0.5, 0.44],
        scale: hervorgehoben ? 1.18 : 1,
      }),
      zIndex: hervorgehoben ? 100 : farbe === STANDFARBEN.abstimmung ? 20 : 10,
    });
  });
}

/** Gruppe aus mehreren Anliegen: Anzahl in der Mitte, der Ring zeigt die Anteile je Stand. */
export function gruppenSvg(anzahl: Map<Stand, number>): string {
  const gesamt = [...anzahl.values()].reduce((summe, wert) => summe + wert, 0);
  const radius = Math.min(27, 16 + Math.sqrt(gesamt) * 1.6);
  const umfang = 2 * Math.PI * (radius - 2.5);
  const groesse = radius * 2 + 8;
  const mitte = groesse / 2;
  let versatz = 0;
  const ring = REIHENFOLGE.filter((stand) => anzahl.get(stand)).map((stand) => {
    const laenge = ((anzahl.get(stand) ?? 0) / gesamt) * umfang;
    const bogen = `<circle cx="${mitte}" cy="${mitte}" r="${radius - 2.5}" fill="none" stroke="${STANDFARBEN[stand]}" stroke-width="5" stroke-dasharray="${laenge} ${umfang}" stroke-dashoffset="${-versatz}" transform="rotate(-90 ${mitte} ${mitte})"/>`;
    versatz += laenge;
    return bogen;
  });
  const schrift = `font-family="Segoe UI, system-ui, sans-serif" font-weight="700" font-size="${gesamt > 99 ? 13 : 14}"`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${groesse}" height="${groesse}"><circle cx="${mitte}" cy="${mitte}" r="${radius + 2}" fill="#fff"/><circle cx="${mitte}" cy="${mitte}" r="${radius + 2}" fill="none" stroke="#0C3354" stroke-opacity=".16"/>${ring.join('')}<text x="${mitte}" y="${mitte}" dy=".36em" text-anchor="middle" fill="#17283D" ${schrift}>${gesamt}</text></svg>`;
}

export function gruppe(anzahl: Map<Stand, number>): Style {
  const schluessel = `g${REIHENFOLGE.map((stand) => anzahl.get(stand) ?? 0).join('-')}`;
  return einmal(
    schluessel,
    () => new Style({ image: new Icon({ src: alsBild(gruppenSvg(anzahl)) }), zIndex: 15 }),
  );
}
