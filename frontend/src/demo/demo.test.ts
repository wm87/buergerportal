import { fireEvent, screen } from '@testing-library/dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { passt, starteFilter } from './filter';
import { starteSperre } from './sperre';

beforeEach(() => {
  history.replaceState(null, '', '/liste/');
  Element.prototype.scrollIntoView = vi.fn();
});

describe('passt', () => {
  const eintrag = {
    kat: 'umwelt',
    status: 'beteiligung abstimmung',
    q: 'BP-2026-1 Bäume am Mühlenweg',
  };
  it.each([
    [{}, true],
    [{ kat: '' }, true],
    [{ kat: 'umwelt', q: 'bäume' }, true],
    [{ kat: 'umwelt', q: 'Laterne' }, false],
    [{ kat: 'mangel' }, false],
    [{ prio: 'hoch' }, false],
    [{ status: 'abstimmung' }, true],
    [{ status: 'abst' }, false],
  ])('%o ergibt %s', (kriterien, erwartet) => {
    expect(passt(eintrag, kriterien)).toBe(erwartet);
  });
});

describe('Filter', () => {
  const baue = () => {
    document.body.innerHTML = `
      <span data-demo-anzahl>5</span>
      <form data-demo-filter="2">
        <input name="q" aria-label="Suche">
        <select name="kat"><option value="">Alle</option><option value="umwelt">Umwelt</option></select>
        <button type="submit">Suchen</button><button type="reset">Zurücksetzen</button>
      </form>
      <div data-demo-liste>
        ${[1, 2, 3, 4, 5].map((n) => `<a data-kat="${n > 3 ? 'umwelt' : 'mangel'}" data-q="Nr ${n}">Eintrag ${n}</a>`).join('')}
      </div>`;
    starteFilter();
  };
  const sichtbar = () =>
    screen
      .queryAllByText(/^Eintrag/)
      .filter((eintrag) => !eintrag.hidden)
      .map((eintrag) => eintrag.textContent.slice(-1))
      .join('');
  const anzahl = () => document.querySelector('[data-demo-anzahl]')?.textContent;

  it('blättert', () => {
    baue();
    expect(sichtbar()).toBe('12');
    fireEvent.click(screen.getByRole('button', { name: 'Seite 3' }));
    expect(sichtbar()).toBe('5');
    expect(document.querySelector('[data-demo-liste]')).toHaveFocus();
    expect(screen.getByRole('button', { name: 'Seite 3' })).toHaveAttribute('aria-current', 'page');
  });

  it('sucht, meldet leere Ergebnisse und setzt zurück', () => {
    vi.useFakeTimers();
    baue();
    const suche = screen.getByLabelText('Suche');
    fireEvent.change(suche, { target: { value: 'nr 4' } });
    fireEvent.click(screen.getByText('Suchen'));
    expect([sichtbar(), anzahl(), location.search]).toEqual(['4', '1', '?q=nr+4']);

    fireEvent.change(suche, { target: { value: 'gibt es nicht' } });
    fireEvent.click(screen.getByText('Suchen'));
    expect(sichtbar()).toBe('');
    expect(screen.getByRole('status')).toBeVisible();

    fireEvent.click(screen.getByText('Zurücksetzen'));
    vi.runAllTimers();
    expect([sichtbar(), anzahl(), location.search]).toEqual(['12', '5', '']);
    vi.useRealTimers();
  });

  it('übernimmt Filter aus der Adresse', () => {
    history.replaceState(null, '', '/liste/?kat=umwelt&unbekannt=1');
    baue();
    expect(sichtbar()).toBe('45');
  });

  it('bleibt auf Seiten ohne Liste untätig', () => {
    document.body.innerHTML = '';
    expect(starteFilter).not.toThrow();
  });
});

describe('Sperre', () => {
  it('fängt nur POST-Formulare ab und führt beim Abmelden zur Startseite', () => {
    document.body.innerHTML = `
      <dialog id="demo-dialog" data-start="/demo/"></dialog>
      <form method="post" action="/x/stimme/"><button>Dafür</button></form>
      <form method="post" action="/x/logout/"><button>Abmelden</button></form>
      <form method="get" action="/x/"><button>Suchen</button></form>`;
    const dialog = document.querySelector('dialog');
    if (!dialog) throw new Error('Testaufbau');
    const zeigeDialog = vi.fn();
    dialog.showModal = zeigeDialog;
    const gehe = vi.fn();
    const danach = vi.fn((ereignis: Event) => {
      ereignis.preventDefault();
    });
    document.querySelectorAll('form').forEach((formular) => {
      formular.addEventListener('submit', danach);
    });
    starteSperre(gehe);

    fireEvent.click(screen.getByText('Dafür'));
    expect(zeigeDialog).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByText('Abmelden'));
    expect(gehe).toHaveBeenCalledExactlyOnceWith('/demo/');
    expect(danach).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Suchen'));
    expect(danach).toHaveBeenCalledOnce();
  });
});
