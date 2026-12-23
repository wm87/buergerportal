type Inhalt = Node | string | null | false;

/** Baut ein Element. Texte landen immer als Textknoten im Dokument, nie als HTML. */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attribute: Record<string, string> = {},
  ...inhalt: Inhalt[]
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  for (const [name, wert] of Object.entries(attribute)) element.setAttribute(name, wert);
  element.append(...inhalt.filter((teil) => teil !== null && teil !== false));
  return element;
}

const SVG = 'http://www.w3.org/2000/svg';

export function symbol(sprite: string, name: string): SVGSVGElement {
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  const verweis = document.createElementNS(SVG, 'use');
  verweis.setAttribute('href', `${sprite}#${name}`);
  svg.append(verweis);
  return svg;
}

export function suche(auswahl: string, wurzel: ParentNode = document): HTMLElement {
  const element = wurzel.querySelector<HTMLElement>(auswahl);
  if (!element) throw new Error(`${auswahl} fehlt auf der Seite.`);
  return element;
}

export const zahl = (wert: number) => wert.toLocaleString('de');
