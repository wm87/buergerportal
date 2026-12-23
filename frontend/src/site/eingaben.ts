/**
 * Rettet Eingaben, wenn die Sitzung beim Absenden abgelaufen ist: Der Server leitet dann zur
 * Anmeldung, und der Text wäre verloren. Er bleibt nur in diesem Tab gespeichert.
 */
const SCHLUESSEL = 'eingabe';

interface Eingabe {
  konto: string;
  aktion: string;
  felder: [name: string, wert: string][];
  mitDatei: boolean;
  /** Erst die Anmeldeseite stellt fest, dass die Eingabe nicht angekommen ist. */
  unterbrochen: boolean;
}

function lies(): Eingabe | null {
  try {
    return JSON.parse(sessionStorage.getItem(SCHLUESSEL) ?? 'null') as Eingabe | null;
  } catch {
    return null;
  }
}

function merke(eingabe: Eingabe) {
  try {
    sessionStorage.setItem(SCHLUESSEL, JSON.stringify(eingabe));
  } catch {
    // Ohne Speicher geht es weiter wie bisher.
  }
}

function fuelle(formular: HTMLFormElement, { felder, mitDatei }: Eingabe) {
  const werte = new Map(felder);
  for (const feld of formular.elements) {
    if (feld instanceof HTMLInputElement && ['checkbox', 'radio'].includes(feld.type)) {
      feld.checked = werte.get(feld.name) === feld.value;
    } else if (
      feld instanceof HTMLInputElement ||
      feld instanceof HTMLSelectElement ||
      feld instanceof HTMLTextAreaElement
    ) {
      const wert = werte.get(feld.name);
      if (wert !== undefined) feld.value = wert;
    }
  }
  const hinweis = document.createElement('p');
  hinweis.className = 'form-wiederhergestellt';
  hinweis.setAttribute('role', 'status');
  hinweis.textContent = `Ihre Eingabe ist wieder da. Bitte senden Sie sie noch einmal ab.${
    mitDatei ? ' Das Foto wählen Sie bitte neu aus.' : ''
  }`;
  formular.prepend(hinweis);
  formular.closest('details')?.setAttribute('open', '');
  hinweis.scrollIntoView({ block: 'center' });
}

export function starteEingaben() {
  const eingabe = lies();
  const hinweis = document.querySelector<HTMLElement>('[data-eingabe-unterbrochen]');
  if (hinweis) {
    if (!eingabe) return;
    merke({ ...eingabe, unterbrochen: true });
    hinweis.hidden = false;
    return;
  }

  const { konto } = document.body.dataset;
  if (!konto) return;
  if (eingabe?.unterbrochen && eingabe.konto === konto) {
    const formular = [...document.forms].find(({ action }) => action === eingabe.aktion);
    if (formular) {
      sessionStorage.removeItem(SCHLUESSEL);
      fuelle(formular, eingabe);
    }
  } else if (eingabe) {
    // Angekommen oder von einem anderen Konto
    sessionStorage.removeItem(SCHLUESSEL);
  }

  document.addEventListener('submit', ({ target }) => {
    const formular = target as HTMLFormElement;
    if (formular.method !== 'post' || !formular.querySelector('textarea')) return;
    const angaben = [...new FormData(formular)];
    merke({
      konto,
      aktion: formular.action,
      felder: angaben.filter(
        (angabe): angabe is [string, string] =>
          typeof angabe[1] === 'string' && angabe[0] !== 'csrfmiddlewaretoken',
      ),
      mitDatei: angaben.some(([, wert]) => wert instanceof File && wert.size > 0),
      unterbrochen: false,
    });
  });
}
