import { screen } from '@testing-library/dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { starteEingaben } from './eingaben';

const AKTION = '/antraege/7/kommentare/';
const formular = (wert = '') => `
  <details><form method="post" action="${AKTION}">
    <input type="hidden" name="csrfmiddlewaretoken" value="neu">
    <textarea name="text" aria-label="Kommentar">${wert}</textarea>
    <input type="checkbox" name="oeffentlich" aria-label="Öffentlich" checked>
    <input type="file" name="bild">
  </form></details>`;

/** Lädt eine Seite wie der Browser: neues Dokument, gleicher Tab. */
function lade(inhalt: string, konto?: string) {
  document.body.innerHTML = inhalt;
  if (konto) document.body.dataset.konto = konto;
  else delete document.body.dataset.konto;
  starteEingaben();
}
const ANMELDUNG = '<p data-eingabe-unterbrochen hidden>Sitzung abgelaufen</p>';
const text = () => screen.getByLabelText<HTMLTextAreaElement>('Kommentar');

function sendeAb() {
  text().value = 'Ein langer Text';
  screen.getByLabelText<HTMLInputElement>('Öffentlich').checked = false;
  document.forms[0]?.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
}

beforeEach(() => {
  sessionStorage.clear();
  Element.prototype.scrollIntoView = vi.fn();
});

describe('Eingaben', () => {
  it('kommen nach abgelaufener Sitzung und neuer Anmeldung zurück', () => {
    lade(formular(), '3');
    sendeAb();
    expect(sessionStorage.getItem('eingabe')).not.toContain('csrf');
    lade(ANMELDUNG);
    expect(screen.getByText('Sitzung abgelaufen')).toBeVisible();
    lade('<p>Zwischenseite</p>', '3');
    lade(formular(), '3');
    expect(text().value).toBe('Ein langer Text');
    expect(screen.getByLabelText('Öffentlich')).not.toBeChecked();
    expect(screen.getByRole('status')).toHaveTextContent('Ihre Eingabe ist wieder da.');
    expect(document.querySelector('details')).toHaveAttribute('open');
    expect(document.querySelector<HTMLInputElement>('[type=hidden]')?.value).toBe('neu');

    lade(formular(), '3');
    expect(text().value).toBe('');
  });

  it('verschwinden, sobald sie angekommen sind', () => {
    lade(formular(), '3');
    sendeAb();
    lade(formular(), '3');
    expect(text().value).toBe('');
    expect(sessionStorage).toHaveLength(0);
  });

  it('erscheinen nicht bei einem anderen Konto', () => {
    lade(formular(), '3');
    sendeAb();
    lade(ANMELDUNG);
    lade(formular(), '4');
    expect(text().value).toBe('');
    expect(sessionStorage).toHaveLength(0);
  });

  it('melden auf der Anmeldeseite nichts, wenn nichts verloren ging', () => {
    lade(ANMELDUNG);
    expect(document.querySelector('[data-eingabe-unterbrochen]')).not.toBeVisible();
  });

  it('stören ohne Speicher nicht', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('gesperrt');
    });
    lade(formular(), '3');
    expect(sendeAb).not.toThrow();
    vi.restoreAllMocks();
  });
});
