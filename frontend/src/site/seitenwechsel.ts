/** Ab dieser Wartezeit in Millisekunden ist ein weicher Übergang keiner mehr. */
const TRAEGE = 1000;
const TITEL = 'titel';

const ueberschrift = (link: Element | null | undefined) =>
  link?.querySelector<HTMLElement>('h2, h3, strong') ?? (link as HTMLElement | null | undefined);

/**
 * Lässt beim Öffnen eines Anliegens seinen Titel an die neue Stelle wandern. Den Übergang selbst
 * beschreibt `main.css`; ohne Unterstützung im Browser wechselt die Seite wie gewohnt.
 */
export function starteSeitenwechsel() {
  // Chromium prüft vor dem ersten Bild, ob diese Seite Übergänge erlaubt, wertet die Regel dafür
  // aber erst mit den Stilen aus. Die Abfrage erzwingt das rechtzeitig.
  getComputedStyle(document.documentElement).getPropertyValue('opacity');

  let zeit = 0;
  let link: Element | null = null;
  let benannt: HTMLElement[] = [];

  document.addEventListener(
    'click',
    ({ target }) => {
      zeit = performance.now();
      link = (target as Element).closest('a[href]');
    },
    { capture: true },
  );

  window.addEventListener('pageswap', ({ viewTransition, activation }) => {
    if (!viewTransition) return;
    // Bei langsamer Verbindung bricht der Browser den Übergang mit einem Fehler ab.
    const [seite] = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[];
    const aufbau = seite ? seite.domContentLoadedEventStart - seite.responseStart : 0;
    if ((zeit && performance.now() - zeit > TRAEGE) || aufbau > 2 * TRAEGE) {
      viewTransition.skipTransition();
      return;
    }
    for (const element of benannt) element.style.viewTransitionName = '';
    benannt = [];
    const ziel = ueberschrift(link);
    if (!ziel || (link as HTMLAnchorElement).href !== activation?.entry.url) return;
    // Ein Name darf nur einmal vorkommen; auf einer Akte trägt ihn schon die Überschrift.
    for (const element of document.querySelectorAll<HTMLElement>('.akte-kopf h1')) {
      element.style.viewTransitionName = 'none';
      benannt.push(element);
    }
    ziel.style.viewTransitionName = TITEL;
    benannt.push(ziel);
  });
}
