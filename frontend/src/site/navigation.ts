const MELDUNG_SICHTBAR_MS = 6000;
const AUSBLENDEN_MS = 400;

function schalte(knopf: HTMLElement, offen: boolean) {
  const menue = document.getElementById(knopf.dataset.menue ?? '');
  menue?.classList.toggle('open', offen);
  knopf.setAttribute('aria-expanded', String(offen));
}

/** Aufklappmenüs: schließen per Klick außerhalb oder mit Escape. */
export function starteMenues() {
  const knoepfe = [...document.querySelectorAll<HTMLElement>('[data-menue]')];

  document.addEventListener('click', (ereignis) => {
    const ziel = ereignis.target as Element;
    for (const knopf of knoepfe) {
      const menue = document.getElementById(knopf.dataset.menue ?? '');
      if (knopf.contains(ziel)) {
        schalte(knopf, knopf.getAttribute('aria-expanded') !== 'true');
      } else if (!menue?.contains(ziel)) {
        schalte(knopf, false);
      }
    }
  });

  document.addEventListener('keydown', (ereignis) => {
    if (ereignis.key !== 'Escape') return;
    for (const knopf of knoepfe) {
      if (knopf.getAttribute('aria-expanded') !== 'true') continue;
      schalte(knopf, false);
      knopf.focus();
    }
  });
}

/** Erfolgsmeldungen verschwinden von selbst, Fehler bleiben bis zum Schließen stehen. */
export function starteMeldungen() {
  for (const meldung of document.querySelectorAll<HTMLElement>('.toast')) {
    const entferne = () => {
      meldung.classList.add('toast-aus');
      setTimeout(() => {
        meldung.remove();
      }, AUSBLENDEN_MS);
    };
    meldung.querySelector('.toast-close')?.addEventListener('click', entferne);
    if (!meldung.classList.contains('toast-error')) setTimeout(entferne, MELDUNG_SICHTBAR_MS);
  }
}

export function starteLinkKopieren() {
  for (const knopf of document.querySelectorAll<HTMLElement>('[data-link-kopieren]')) {
    // Davor steht das Symbol, das erhalten bleiben soll.
    const text = knopf.lastChild;
    const beschriftung = text?.textContent ?? '';
    // Ohne HTTPS stellt der Browser die Zwischenablage nicht bereit.
    const kopiere = async () => navigator.clipboard.writeText(location.href);
    knopf.addEventListener('click', () => {
      void kopiere()
        .then(
          () => 'Kopiert',
          () => 'Kopieren nicht möglich',
        )
        .then((ergebnis) => {
          if (!text) return;
          text.textContent = ergebnis;
          setTimeout(() => {
            text.textContent = beschriftung;
          }, 2000);
        });
    });
  }
}
