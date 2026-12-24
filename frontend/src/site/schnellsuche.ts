import type { Stand } from '../karte/daten';

/** Vertrag mit `portal.abfragen.suchverzeichnis`. */
type Zeile = [
  id: number,
  titel: string,
  ort: string,
  bezirk: string,
  aktenzeichen: string,
  stand: Stand,
  status: string,
];

export interface Eintrag {
  titel: string;
  zusatz: string;
  stand: Stand;
  url: string;
  /** Kleingeschrieben: Titel, dahinter alles Übrige. */
  suchtext: [titel: string, rest: string];
}

const HOECHSTENS = 7;

/** „Bänke“, „bänke“ und „banke“ sollen dasselbe finden. */
const klein = (text: string) =>
  text.toLocaleLowerCase('de').normalize('NFD').replace(/\p{M}/gu, '').replace(/ß/g, 'ss').trim();

/** Wie gut ein Eintrag passt; 0 heißt gar nicht. Jedes Wort muss irgendwo vorkommen. */
export function bewerte([titel, rest]: Eintrag['suchtext'], worte: string[]): number {
  let punkte = 0;
  for (const wort of worte) {
    const stelle = titel.indexOf(wort);
    if (stelle === 0) punkte += 8;
    else if (stelle > 0) punkte += /[\s-]/.test(titel.charAt(stelle - 1)) ? 6 : 3;
    else if (rest.includes(wort)) punkte += 2;
    else return 0;
  }
  return punkte;
}

/** Die besten Treffer; bei Gleichstand gewinnt das neuere Anliegen, das weiter vorn steht. */
export function suche(eintraege: Eintrag[], anfrage: string): Eintrag[] {
  const worte = klein(anfrage).split(/\s+/).filter(Boolean);
  if (worte.length === 0) {
    return eintraege.filter(({ stand }) => stand === 'abstimmung').slice(0, HOECHSTENS);
  }
  return eintraege
    .map((eintrag) => ({ eintrag, punkte: bewerte(eintrag.suchtext, worte) }))
    .filter(({ punkte }) => punkte > 0)
    .sort((a, b) => b.punkte - a.punkte)
    .slice(0, HOECHSTENS)
    .map(({ eintrag }) => eintrag);
}

/** Text mit hervorgehobenen Suchworten. */
export function hebeHervor(text: string, anfrage: string): (string | HTMLElement)[] {
  const worte = klein(anfrage)
    .split(/\s+/)
    .filter(Boolean)
    .map((wort) =>
      wort
        .replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
        .replace(/ss/g, '(?:ss|ß)')
        .replace(/[aou]/g, (laut) => `[${laut}${`${laut}\u0308`.normalize('NFC')}]`),
    );
  if (worte.length === 0) return [text];
  return text
    .split(new RegExp(`(${worte.join('|')})`, 'giu'))
    .filter(Boolean)
    .map((teil) => {
      const treffer = new RegExp(`^(${worte.join('|')})$`, 'iu').test(teil);
      if (!treffer) return teil;
      const marke = document.createElement('mark');
      marke.textContent = teil;
      return marke;
    });
}

async function lade(url: string, fallakte: string): Promise<Eintrag[]> {
  const antwort = await fetch(url);
  const { anliegen } = (await antwort.json()) as { anliegen: Zeile[] };
  return anliegen.map(([id, titel, ort, bezirk, aktenzeichen, stand, status]) => ({
    titel,
    zusatz: [status, bezirk, aktenzeichen].filter(Boolean).join(' · '),
    stand,
    url: fallakte.replace('/0/', `/${id}/`),
    suchtext: [klein(titel), klein([ort, bezirk, aktenzeichen, status].join(' '))],
  }));
}

function zeile({ titel, zusatz, stand, url }: Eintrag, anfrage: string): HTMLLIElement {
  const li = document.createElement('li');
  const link = document.createElement('a');
  link.href = url;
  const punkt = document.createElement('i');
  punkt.className = `schnell-punkt schnell-${stand}`;
  punkt.setAttribute('aria-hidden', 'true');
  const text = document.createElement('span');
  const oben = document.createElement('strong');
  oben.append(...hebeHervor(titel, anfrage));
  const unten = document.createElement('small');
  unten.textContent = zusatz;
  text.append(oben, unten);
  link.append(punkt, text);
  li.append(link);
  return li;
}

/** Ersetzt `closedby="any"`, das Safari noch nicht kennt. */
function schliesseDaneben(dialog: HTMLDialogElement) {
  const daneben = ({ clientX: x, clientY: y }: PointerEvent) => {
    const { left, right, top, bottom } = dialog.getBoundingClientRect();
    return x < left || x > right || y < top || y > bottom;
  };
  // Wer beim Markieren von Text über den Rand rutscht, will nicht schließen.
  let gedrueckt = false;
  dialog.addEventListener('pointerdown', (ereignis) => {
    gedrueckt = daneben(ereignis);
  });
  dialog.addEventListener('pointerup', (ereignis) => {
    if (gedrueckt && daneben(ereignis)) dialog.close();
  });
}

/**
 * Suche über alle Seiten hinweg: Strg+K oder / öffnet sie, die Pfeiltasten wandern durch die
 * Treffer. Ohne Skript führt der Knopf zur Liste aller Anliegen.
 */
export function starteSchnellsuche() {
  const dialog = document.querySelector<HTMLDialogElement>('#schnellsuche');
  const feld = dialog?.querySelector<HTMLInputElement>('input');
  const treffer = dialog?.querySelector<HTMLElement>('.schnell-treffer');
  const seiten = dialog?.querySelector<HTMLElement>('.schnell-seiten');
  const alle = dialog?.querySelector<HTMLAnchorElement>('.schnell-alle');
  const stand = dialog?.querySelector('[role=status]');
  if (!dialog || !feld || !treffer || !seiten || !alle || !stand) return;
  const { quelle = '', fallakte = '', liste = '' } = dialog.dataset;
  const seitenlinks = [...seiten.querySelectorAll('li')];
  let eintraege: Eintrag[] | undefined;

  const zeige = () => {
    const anfrage = feld.value.trim();
    const gefunden = suche(eintraege ?? [], anfrage);
    treffer.replaceChildren(...gefunden.map((eintrag) => zeile(eintrag, anfrage)));
    dialog.classList.toggle('sucht', anfrage !== '');
    const worte = klein(anfrage).split(/\s+/);
    for (const seite of seitenlinks) {
      seite.hidden = !worte.every((wort) => klein(seite.textContent).includes(wort));
    }
    seiten.hidden = seitenlinks.every(({ hidden }) => hidden);
    alle.hidden = anfrage === '';
    alle.href = `${liste}?q=${encodeURIComponent(anfrage)}`;
    alle.textContent = `Alle Anliegen nach „${anfrage}“ durchsuchen`;
    if (anfrage && eintraege) {
      stand.textContent =
        gefunden.length === 0
          ? 'Kein Titel und kein Ort passt. Die Liste durchsucht auch die Beschreibungen.'
          : `${gefunden.length} ${gefunden.length === 1 ? 'Vorschlag' : 'Vorschläge'}`;
    } else stand.textContent = '';
  };

  const oeffne = () => {
    if (dialog.open) return;
    dialog.showModal();
    feld.select();
    zeige();
    if (eintraege) return;
    lade(quelle, fallakte).then(
      (neu) => {
        eintraege = neu;
        zeige();
      },
      () => {
        stand.textContent = 'Vorschläge sind gerade nicht verfügbar. Enter durchsucht die Liste.';
      },
    );
  };

  for (const knopf of document.querySelectorAll<HTMLElement>('[data-schnellsuche]')) {
    knopf.addEventListener('click', (ereignis) => {
      ereignis.preventDefault();
      oeffne();
    });
  }
  document.addEventListener('keydown', (ereignis) => {
    const ziel = ereignis.target as HTMLElement;
    const schreibt = ziel.isContentEditable || ziel.matches('input, textarea, select');
    const kuerzel = (ereignis.ctrlKey || ereignis.metaKey) && ereignis.key.toLowerCase() === 'k';
    if (!kuerzel && (ereignis.key !== '/' || schreibt)) return;
    ereignis.preventDefault();
    oeffne();
  });

  feld.addEventListener('input', zeige);
  if (!('closedBy' in HTMLDialogElement.prototype)) schliesseDaneben(dialog);
  dialog.addEventListener('keydown', (ereignis) => {
    const links = [...dialog.querySelectorAll<HTMLAnchorElement>('a')].filter(
      (link) => !link.closest('[hidden]'),
    );
    const stelle = links.indexOf(document.activeElement as HTMLAnchorElement);
    if (ereignis.key === 'Enter' && ereignis.target === feld) {
      ereignis.preventDefault();
      // Der erste Vorschlag, sonst die vollständige Suche
      (treffer.querySelector('a') ?? (alle.hidden ? links[0] : alle))?.click();
    } else if (ereignis.key === 'ArrowDown') {
      ereignis.preventDefault();
      links[Math.min(stelle + 1, links.length - 1)]?.focus();
    } else if (ereignis.key === 'ArrowUp') {
      ereignis.preventDefault();
      (stelle > 0 ? links[stelle - 1] : feld)?.focus();
    } else if (stelle >= 0 && ereignis.key.length === 1 && !ereignis.ctrlKey && !ereignis.metaKey) {
      // Weiterschreiben geht auch, während ein Treffer ausgewählt ist.
      feld.focus();
    }
  });
}
