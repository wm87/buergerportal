type Kriterien = Record<string, string>;

const normal = (text: string) => text.toLocaleLowerCase('de').trim();

/** Prüft einen Eintrag gegen die Filter; `q` sucht im Text, sonst muss ein Wort genau passen. */
export function passt(eintrag: DOMStringMap, kriterien: Kriterien): boolean {
  return Object.entries(kriterien).every(([feld, wert]) => {
    if (!wert) return true;
    const inhalt = eintrag[feld] ?? '';
    if (feld === 'q') return normal(inhalt).includes(normal(wert));
    return inhalt.split(' ').includes(wert);
  });
}

function knopf(text: string, label: string, aktiv: boolean, beiKlick: () => void) {
  const element = document.createElement('button');
  element.type = 'button';
  element.className = aktiv ? 'page-btn active' : 'page-btn';
  element.textContent = text;
  element.setAttribute('aria-label', label);
  if (aktiv) element.setAttribute('aria-current', 'page');
  element.addEventListener('click', beiKlick);
  return element;
}

/** Ersetzt Suche, Filter und Blättern des Servers durch eine Umsetzung im Browser. */
export function starteFilter() {
  const formular = document.querySelector<HTMLFormElement>('form[data-demo-filter]');
  const liste = document.querySelector<HTMLElement>('[data-demo-liste]');
  if (!formular || !liste) return;

  const jeSeite = Number(formular.dataset.demoFilter);
  const eintraege = [...liste.children].filter((e): e is HTMLElement => e instanceof HTMLElement);
  const anzahl = document.querySelector('[data-demo-anzahl]');
  const seiten = document.createElement('nav');
  seiten.className = 'pagination';
  seiten.setAttribute('aria-label', 'Seiten');
  const leer = document.createElement('p');
  leer.className = 'empty-state';
  leer.setAttribute('role', 'status');
  leer.textContent = 'Keine Anliegen gefunden. Versuchen Sie andere Suchbegriffe oder Filter.';
  (liste.closest('.dashboard-table-scroll') ?? liste).after(leer, seiten);

  liste.tabIndex = -1;

  const zeige = (seite: number) => {
    const kriterien = Object.fromEntries(
      [...new FormData(formular)].filter((e): e is [string, string] => typeof e[1] === 'string'),
    );
    const treffer = eintraege.filter((eintrag) => passt(eintrag.dataset, kriterien));
    const sichtbar = new Set(treffer.slice((seite - 1) * jeSeite, seite * jeSeite));
    for (const eintrag of eintraege) eintrag.hidden = !sichtbar.has(eintrag);

    if (anzahl) anzahl.textContent = String(treffer.length);
    leer.hidden = treffer.length > 0;
    const seitenzahl = Math.ceil(treffer.length / jeSeite);
    seiten.hidden = seitenzahl < 2;
    seiten.replaceChildren(
      ...Array.from({ length: seitenzahl }, (_, index) => {
        const nummer = index + 1;
        return knopf(String(nummer), `Seite ${nummer}`, nummer === seite, () => {
          zeige(nummer);
          liste.scrollIntoView({ block: 'start' });
          // Der angeklickte Knopf ist ersetzt; der Fokus geht mit zum Anfang der Liste.
          liste.focus({ preventScroll: true });
        });
      }),
    );

    const gesetzt = Object.entries(kriterien).filter(([, wert]) => wert);
    const anfrage = new URLSearchParams(gesetzt).toString();
    history.replaceState(null, '', anfrage ? `?${anfrage}` : location.pathname);
  };

  // Links wie „?kat=umwelt“ sollen die Filter vorbelegen.
  for (const [feld, wert] of new URLSearchParams(location.search)) {
    const element = formular.elements.namedItem(feld);
    if (element instanceof HTMLInputElement || element instanceof HTMLSelectElement) {
      element.value = wert;
    }
  }
  formular.addEventListener('submit', (ereignis) => {
    ereignis.preventDefault();
    zeige(1);
  });
  // „reset“ feuert, bevor die Felder geleert sind.
  formular.addEventListener('reset', () => {
    setTimeout(() => {
      zeige(1);
    });
  });
  zeige(1);
}
