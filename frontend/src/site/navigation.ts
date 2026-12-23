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

/** Reiter nach dem ARIA-Muster „Tabs“ mit Pfeiltasten. */
export function starteReiter() {
  for (const leiste of document.querySelectorAll('[role=tablist]')) {
    const reiter = [...leiste.querySelectorAll<HTMLElement>('[role=tab]')];
    const waehle = (aktiv: HTMLElement) => {
      for (const eintrag of reiter) {
        const gewaehlt = eintrag === aktiv;
        eintrag.classList.toggle('active', gewaehlt);
        eintrag.setAttribute('aria-selected', String(gewaehlt));
        eintrag.tabIndex = gewaehlt ? 0 : -1;
        const inhalt = document.getElementById(eintrag.getAttribute('aria-controls') ?? '');
        if (inhalt) inhalt.hidden = !gewaehlt;
      }
    };
    reiter.forEach((eintrag, index) => {
      eintrag.addEventListener('click', () => {
        waehle(eintrag);
      });
      eintrag.addEventListener('keydown', (ereignis) => {
        const schritt = { ArrowRight: 1, ArrowLeft: -1 }[ereignis.key];
        const ziel = schritt && reiter.at((index + schritt) % reiter.length);
        if (!ziel) return;
        waehle(ziel);
        ziel.focus();
      });
    });
  }
}

export function starteLinkKopieren() {
  for (const knopf of document.querySelectorAll<HTMLElement>('[data-link-kopieren]')) {
    const beschriftung = knopf.textContent;
    knopf.addEventListener('click', () => {
      void navigator.clipboard
        .writeText(location.href)
        .then(
          () => '✓ Kopiert',
          () => 'Kopieren nicht möglich',
        )
        .then((ergebnis) => {
          knopf.textContent = ergebnis;
          setTimeout(() => {
            knopf.textContent = beschriftung;
          }, 2000);
        });
    });
  }
}
