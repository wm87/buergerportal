import { prozent, summe } from './daten';

function element(tag: string, klasse: string, text?: string): HTMLElement {
  const knoten = document.createElement(tag);
  knoten.className = klasse;
  if (text !== undefined) knoten.textContent = text;
  return knoten;
}

/** Legende der Kategorien mit Balken und absoluten Zahlen. */
export function baueLegende(
  ziel: HTMLElement,
  labels: string[],
  werte: number[],
  farben: string[],
) {
  const gesamt = summe(werte);
  const hoechster = Math.max(...werte, 1);
  labels.forEach((label, index) => {
    const wert = werte[index] ?? 0;
    if (wert === 0) return;
    const farbe = farben[index % farben.length] ?? '';

    const eintrag = element('div', 'stat-mini-item');
    eintrag.setAttribute('role', 'listitem');
    eintrag.setAttribute('aria-label', `${label}: ${wert} Anliegen (${prozent(wert, gesamt)}%)`);
    const punkt = element('span', 'stat-mini-dot');
    punkt.style.backgroundColor = farbe;
    const balken = element('span', 'stat-mini-bar');
    const fuellung = element('span', 'stat-mini-fill');
    fuellung.style.width = `${prozent(wert, hoechster)}%`;
    fuellung.style.backgroundColor = farbe;
    balken.append(fuellung);
    eintrag.append(
      punkt,
      element('span', 'stat-mini-label', label),
      balken,
      element('span', 'stat-mini-count', String(wert)),
    );
    ziel.append(eintrag);
  });
}

export function baueSparkline(ziel: HTMLElement, jahre: number[], werte: number[]) {
  const hoechster = Math.max(...werte, 1);
  ziel.replaceChildren(
    ...werte.map((wert, index) => {
      const vorlaeufig = index === werte.length - 1 ? ' (vorläufig)' : '';
      const balken = element('div', 'spark-bar');
      balken.style.height = `${Math.round((wert / hoechster) * 32)}px`;
      balken.dataset.tip = `${jahre[index] ?? ''}${vorlaeufig}: ${wert}`;
      return balken;
    }),
  );
}

/** Ersetzt ein Diagramm ohne Werte durch einen Hinweis. */
export function zeigeLeer(canvas: HTMLCanvasElement) {
  canvas.hidden = true;
  const hinweis = element('p', 'chart-empty', 'Für diese Auswertung liegen noch keine Fälle vor.');
  hinweis.setAttribute('role', 'status');
  canvas.after(hinweis);
}
