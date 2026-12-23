import { fireEvent, screen } from '@testing-library/dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { starteLinkKopieren, starteMenues, starteMeldungen, starteReiter } from './navigation';

beforeEach(() => {
  document.body.innerHTML = '';
  vi.useFakeTimers();
});

describe('Menüs', () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <button data-menue="m" aria-expanded="false">Konto</button>
      <div id="m"><a href="#x">Profil</a></div><p>außen</p>`;
    starteMenues();
  });
  const knopf = () => screen.getByRole('button', { name: 'Konto' });

  it('öffnet und schließt per Klick', () => {
    fireEvent.click(knopf());
    expect(knopf()).toHaveAttribute('aria-expanded', 'true');
    expect(document.getElementById('m')).toHaveClass('open');
    fireEvent.click(knopf());
    expect(knopf()).toHaveAttribute('aria-expanded', 'false');
  });

  it('bleibt bei Klicks im Menü offen und schließt bei Klicks außerhalb', () => {
    fireEvent.click(knopf());
    fireEvent.click(screen.getByText('Profil'));
    expect(knopf()).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(screen.getByText('außen'));
    expect(knopf()).toHaveAttribute('aria-expanded', 'false');
  });

  it('schließt mit Escape und gibt den Fokus zurück', () => {
    fireEvent.click(knopf());
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(knopf()).toHaveAttribute('aria-expanded', 'false');
    expect(knopf()).toHaveFocus();
  });
});

describe('Meldungen', () => {
  it('blendet Erfolge automatisch aus, Fehler erst auf Klick', () => {
    document.body.innerHTML = `
      <div class="toast toast-success">Gespeichert</div>
      <div class="toast toast-error">Fehler<button class="toast-close">x</button></div>`;
    starteMeldungen();
    vi.advanceTimersByTime(7000);
    expect(screen.queryByText('Gespeichert')).toBeNull();
    expect(screen.getByText('Fehler')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button'));
    vi.advanceTimersByTime(500);
    expect(screen.queryByText('Fehler')).toBeNull();
  });
});

describe('Reiter', () => {
  it('wechselt per Klick und Pfeiltaste und läuft am Ende um', () => {
    document.body.innerHTML = `
      <div role="tablist">
        <button role="tab" aria-controls="a" aria-selected="true">A</button>
        <button role="tab" aria-controls="b" aria-selected="false">B</button>
      </div><div id="a">Inhalt A</div><div id="b" hidden>Inhalt B</div>`;
    starteReiter();
    const [a, b] = screen.getAllByRole('tab') as [HTMLElement, HTMLElement];

    fireEvent.click(b);
    expect(screen.getByText('Inhalt B')).toBeVisible();
    expect(screen.getByText('Inhalt A')).not.toBeVisible();

    fireEvent.keyDown(b, { key: 'ArrowRight' });
    expect(a).toHaveAttribute('aria-selected', 'true');
    expect(a).toHaveFocus();

    fireEvent.keyDown(a, { key: 'ArrowLeft' });
    expect(b).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(b, { key: 'x' });
    expect(b).toHaveAttribute('aria-selected', 'true');
  });
});

describe('Link kopieren', () => {
  it.each([
    [() => Promise.resolve(), '✓ Kopiert'],
    [() => Promise.reject(new Error('verweigert')), 'Kopieren nicht möglich'],
  ])('meldet das Ergebnis und stellt die Beschriftung wieder her', async (writeText, text) => {
    vi.stubGlobal('navigator', { clipboard: { writeText } });
    document.body.innerHTML = '<button data-link-kopieren>Link kopieren</button>';
    starteLinkKopieren();
    fireEvent.click(screen.getByRole('button'));
    await vi.advanceTimersByTimeAsync(0);
    expect(screen.getByRole('button')).toHaveTextContent(text);
    await vi.advanceTimersByTimeAsync(2000);
    expect(screen.getByRole('button')).toHaveTextContent('Link kopieren');
    vi.unstubAllGlobals();
  });
});
