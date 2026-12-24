import { fireEvent, screen, waitFor } from '@testing-library/dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { bewerte, hebeHervor, starteSchnellsuche } from './schnellsuche';

const DATEN = [
  [9, 'Radweg im Rosental', 'Rosental', 'Mitte', 'BP-2026-9', 'abstimmung', 'Bürgerbeteiligung'],
  [8, 'Laterne defekt', 'Radefelder Weg', 'Nordwest', 'BP-2026-8', 'laufend', 'In Bearbeitung'],
  [7, 'Neuer Radweg', 'Südplatz', 'Süd', 'BP-2025-7', 'entschieden', 'Abgeschlossen'],
];
const titel = () =>
  [...document.querySelectorAll('.schnell-treffer strong')].map((e) => e.textContent);
const feld = () => screen.getByRole<HTMLInputElement>('searchbox', { hidden: true });
const tippe = (value: string) => fireEvent.input(feld(), { target: { value } });

function baue() {
  document.body.innerHTML = `
    <a href="/liste/" data-schnellsuche>Suchen</a><input aria-label="anderes Feld">
    <dialog id="schnellsuche" data-quelle="/suche.json" data-liste="/liste/" data-fallakte="/antraege/0/">
      <input type="search"><p role="status"></p><ul class="schnell-treffer"></ul>
      <a class="schnell-alle" hidden></a>
      <section class="schnell-seiten"><ul>
        <li><a href="/karte/">Karte</a></li><li><a href="/statistik/">Statistik</a></li>
      </ul></section>
    </dialog>`;
  const dialog = document.querySelector('dialog');
  if (!dialog) throw new Error('Testaufbau');
  dialog.showModal = vi.fn(() => {
    dialog.setAttribute('open', '');
  });
  dialog.close = vi.fn(() => {
    dialog.removeAttribute('open');
  });
  return dialog;
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(Response.json({ anliegen: DATEN }))),
  );
});

describe('Bewertung', () => {
  it.each([
    ['radweg', 8],
    ['rosental', 6],
    ['adweg', 3],
    ['mitte', 2],
    ['radweg mitte', 10],
    ['radweg nord', 0],
  ])('%s ergibt %i', (anfrage, punkte) => {
    expect(bewerte(['radweg im rosental', 'mitte bp-2026-9'], anfrage.split(' '))).toBe(punkte);
  });

  it('hebt Suchworte hervor und behandelt Sonderzeichen als Text', () => {
    const teile = hebeHervor('Radweg (neu)', 'rad (');
    expect(
      teile.map((teil) => (typeof teil === 'string' ? teil : `[${teil.textContent}]`)),
    ).toEqual(['[Rad]', 'weg ', '[(]', 'neu)']);
    expect(hebeHervor('Radweg', '')).toEqual(['Radweg']);
    expect(hebeHervor('Sitzbänke Straße', 'BANK strasse').map(String)).toHaveLength(4);
  });
});

describe('Schnellsuche', () => {
  it('öffnet sich per Tastenkürzel, aber nicht beim Schreiben', () => {
    const dialog = baue();
    starteSchnellsuche();
    fireEvent.keyDown(screen.getByLabelText('anderes Feld'), { key: '/' });
    expect(dialog.open).toBe(false);
    fireEvent.keyDown(document.body, { key: '/' });
    expect(dialog.open).toBe(true);
    const [innen, aussen] = [
      { clientX: 0, clientY: 0 },
      { clientX: 50, clientY: 50 },
    ];
    fireEvent.pointerDown(dialog, innen);
    fireEvent.pointerUp(dialog, aussen);
    expect(dialog.open).toBe(true);
    fireEvent.pointerDown(dialog, aussen);
    fireEvent.pointerUp(dialog, aussen);
    expect(dialog.open).toBe(false);
    fireEvent.keyDown(screen.getByLabelText('anderes Feld'), { key: 'k', ctrlKey: true });
    expect(dialog.open).toBe(true);
  });

  it('zeigt erst laufende Abstimmungen, dann die besten Treffer', async () => {
    baue();
    starteSchnellsuche();
    fireEvent.click(screen.getByText('Suchen'));
    await waitFor(() => {
      expect(titel()).toEqual(['Radweg im Rosental']);
    });
    tippe('rad');
    // Titelanfang vor Wortanfang, der Ort zählt am wenigsten
    expect(titel()).toEqual(['Radweg im Rosental', 'Neuer Radweg', 'Laterne defekt']);
    expect(screen.getByRole('status')).toHaveTextContent('3 Vorschläge');
    expect(document.querySelector('.schnell-treffer a')).toHaveAttribute('href', '/antraege/9/');
    expect(document.querySelector('.schnell-seiten')).not.toBeVisible();
    expect(document.querySelector('.schnell-alle')).toHaveAttribute('href', '/liste/?q=rad');
    tippe('sud');
    expect(titel()).toEqual(['Neuer Radweg']);
    tippe('stat');
    expect(screen.getByText('Statistik')).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('durchsucht auch die Beschreibungen');
    expect(fetch).toHaveBeenCalledOnce();
  });

  it('lässt sich ganz mit der Tastatur bedienen', async () => {
    const dialog = baue();
    starteSchnellsuche();
    fireEvent.keyDown(document.body, { key: '/' });
    await waitFor(() => {
      expect(titel()).toHaveLength(1);
    });
    tippe('radweg');
    feld().focus();
    fireEvent.keyDown(feld(), { key: 'ArrowDown' });
    expect(document.activeElement).toHaveTextContent('Radweg im Rosental');
    fireEvent.keyDown(document.activeElement ?? dialog, { key: 'ArrowDown' });
    expect(document.activeElement).toHaveTextContent('Neuer Radweg');
    fireEvent.keyDown(document.activeElement ?? dialog, { key: 'ArrowUp' });
    fireEvent.keyDown(document.activeElement ?? dialog, { key: 'ArrowUp' });
    expect(feld()).toHaveFocus();
    const geklickt = vi.fn((ereignis: Event) => {
      ereignis.preventDefault();
    });
    document.querySelector('.schnell-treffer a')?.addEventListener('click', geklickt);
    fireEvent.keyDown(feld(), { key: 'Enter' });
    expect(geklickt).toHaveBeenCalledOnce();
  });

  it('führt ohne Vorschläge zur vollständigen Suche', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.reject(new Error('offline'))),
    );
    baue();
    starteSchnellsuche();
    fireEvent.keyDown(document.body, { key: '/' });
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('nicht verfügbar');
    });
    tippe('bank');
    const alle = document.querySelector('.schnell-alle');
    const geklickt = vi.fn((ereignis: Event) => {
      ereignis.preventDefault();
    });
    alle?.addEventListener('click', geklickt);
    fireEvent.keyDown(feld(), { key: 'Enter' });
    expect(geklickt).toHaveBeenCalledOnce();
    expect(alle).toHaveAttribute('href', '/liste/?q=bank');
  });
});
