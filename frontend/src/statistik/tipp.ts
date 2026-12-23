/** Vertrag mit `portal.statistik._tipp`. */
export interface Tipp {
  titel: string;
  zeilen: { wert: number; name: string; art: string }[];
}

const ABSTAND = 14;

function element(tag: string, klasse: string, text = ''): HTMLElement {
  const knoten = document.createElement(tag);
  knoten.className = klasse;
  knoten.textContent = text;
  return knoten;
}

const lies = (marke: Element) => JSON.parse(marke.getAttribute('data-tipp') ?? '') as Tipp;

function fuelle(anzeige: HTMLElement, { titel, zeilen }: Tipp) {
  anzeige.replaceChildren(
    element('p', 'tipp-titel', titel),
    ...zeilen.map(({ wert, name, art }) => {
      const zeile = element('p', 'tipp-zeile');
      zeile.append(
        element('span', `farbe farbe-${art}`),
        element('b', '', wert.toLocaleString('de')),
        element('span', '', name),
      );
      return zeile;
    }),
  );
}

/** Setzt die Anzeige neben den Punkt, ohne dass sie aus dem Fenster ragt. */
export function lage(
  punkt: { x: number; y: number },
  groesse: { width: number; height: number },
  fenster: { width: number; height: number },
) {
  const rechts = punkt.x + ABSTAND;
  const x = rechts + groesse.width > fenster.width ? punkt.x - ABSTAND - groesse.width : rechts;
  const oben = punkt.y - ABSTAND - groesse.height;
  const y = oben < 0 ? punkt.y + ABSTAND : oben;
  return {
    x: Math.max(4, Math.min(x, fenster.width - groesse.width - 4)),
    y: Math.min(y, Math.max(4, fenster.height - groesse.height - 4)),
  };
}

/**
 * Zeigt zu jeder Marke eines Diagramms ihre Werte: beim Zeigen mit der Maus, beim
 * Antippen und mit den Pfeiltasten. Dieselben Zahlen stehen immer auch als Text auf der Seite.
 */
export function starteTipps() {
  const anzeige = element('div', 'tipp');
  anzeige.hidden = true;
  anzeige.setAttribute('aria-hidden', 'true');
  const ansage = element('p', 'sr-only');
  ansage.setAttribute('role', 'status');
  document.body.append(anzeige, ansage);

  let aktiv: Element | null = null;
  let perTastatur = false;
  const verberge = () => {
    aktiv?.classList.remove('aktiv');
    aktiv = null;
    perTastatur = false;
    anzeige.hidden = true;
  };
  const zeige = (marke: Element, x: number, y: number) => {
    if (marke !== aktiv) {
      verberge();
      aktiv = marke;
      marke.classList.add('aktiv');
      fuelle(anzeige, lies(marke));
      anzeige.hidden = false;
    }
    const ziel = lage({ x, y }, anzeige.getBoundingClientRect(), {
      width: document.documentElement.clientWidth,
      height: window.innerHeight,
    });
    anzeige.style.transform = `translate(${Math.round(ziel.x)}px, ${Math.round(ziel.y)}px)`;
  };

  const zeigeAnMarke = (marke: Element) => {
    const { left, width, top } = marke.getBoundingClientRect();
    zeige(marke, left + width / 2, top + ABSTAND);
    perTastatur = true;
  };

  for (const diagramm of document.querySelectorAll<HTMLElement>('[data-diagramm]')) {
    const marken = [...diagramm.querySelectorAll('[data-tipp]')];
    if (marken.length === 0) continue;
    diagramm.tabIndex = 0;

    const unterZeiger = (ereignis: PointerEvent) => {
      const marke = (ereignis.target as Element).closest('[data-tipp]');
      if (marke) zeige(marke, ereignis.clientX, ereignis.clientY);
      else verberge();
    };
    diagramm.addEventListener('pointermove', unterZeiger);
    diagramm.addEventListener('pointerdown', unterZeiger);
    diagramm.addEventListener('pointerleave', ({ pointerType }) => {
      // Ein Finger verlässt das Diagramm schon beim Loslassen; die Werte sollen stehen bleiben.
      if (pointerType !== 'touch') verberge();
    });
    diagramm.addEventListener('blur', verberge);
    diagramm.addEventListener('keydown', (ereignis) => {
      if (ereignis.target !== diagramm) return;
      if (ereignis.key === 'Escape') {
        verberge();
        return;
      }
      const stelle = aktiv ? marken.indexOf(aktiv) : -1;
      const naechste = {
        ArrowRight: Math.min(stelle + 1, marken.length - 1),
        ArrowLeft: Math.max(stelle - 1, 0),
        Home: 0,
        End: marken.length - 1,
      }[ereignis.key];
      const marke = naechste === undefined ? undefined : marken[naechste];
      if (!marke) return;
      ereignis.preventDefault();
      zeigeAnMarke(marke);
      const { titel, zeilen } = lies(marke);
      ansage.textContent = `${titel}: ${zeilen.map(({ wert, name }) => `${wert} ${name}`).join(', ')}`;
    });
  }
  document.addEventListener('pointerdown', ({ target }) => {
    if (!(target as Element).closest('[data-diagramm]')) verberge();
  });
  // Beim Fokussieren kann die Seite noch rollen; die Anzeige wandert dann mit ihrer Marke mit.
  window.addEventListener(
    'scroll',
    () => {
      if (aktiv && perTastatur) zeigeAnMarke(aktiv);
      else verberge();
    },
    { passive: true },
  );
}
