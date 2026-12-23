import { fireEvent, screen, waitFor } from '@testing-library/dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteDateiauswahl } from './formulare';

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
  document.body.innerHTML = '';
});

describe('Formulare', () => {
  it('zeigt den Dateinamen und stellt den Hinweis nach dem Leeren wieder her', () => {
    document.body.innerHTML = `
      <div data-dateiauswahl><span class="file-zone-text">Foto wählen</span><input type="file"></div>
      <div data-dateiauswahl></div>`;
    starteDateiauswahl();
    const zone = document.querySelector<HTMLElement>('[data-dateiauswahl]');
    const eingabe = document.querySelector('input');
    if (!zone || !eingabe) throw new Error('Testaufbau');

    fireEvent.dragEnter(zone);
    expect(zone).toHaveClass('dragover');
    fireEvent.drop(zone);
    expect(zone).not.toHaveClass('dragover');

    fireEvent.change(eingabe, { target: { files: [new File(['x'], 'loch.jpg')] } });
    expect(screen.getByText('loch.jpg')).toBeInTheDocument();
    fireEvent.change(eingabe, { target: { files: [] } });
    expect(screen.getByText('Foto wählen')).toBeInTheDocument();
    expect(zone).not.toHaveClass('has-file');
  });
});

describe('Darstellung', () => {
  it('begrenzt Balken auf 0 bis 100 Prozent', () => {
    vi.stubGlobal('requestAnimationFrame', (fn: () => void) => {
      fn();
    });
    document.body.innerHTML = '<i data-pct="40"></i><i data-pct="250"></i><i data-pct="x"></i>';
    starteBalken();
    const breiten = [...document.querySelectorAll<HTMLElement>('i')].map((e) => e.style.width);
    expect(breiten).toEqual(['40%', '100%', '0%']);
  });

  it('zeigt Karten ohne IntersectionObserver sofort', () => {
    document.body.innerHTML = '<a class="reveal"></a>';
    starteEinblenden();
    expect(document.querySelector('.reveal')).toHaveClass('revealed');
  });

  it('blendet nur sichtbare Karten ein', () => {
    let melde: (eintraege: { isIntersecting: boolean; target: Element }[]) => void = () =>
      undefined;
    const unobserve = vi.fn();
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(rueckruf: typeof melde) {
          melde = rueckruf;
        }
        observe = vi.fn();
        unobserve = unobserve;
      },
    );
    document.body.innerHTML = '<a class="reveal" id="a"></a><a class="reveal" id="b"></a>';
    starteEinblenden();
    const [a, b] = [...document.querySelectorAll('.reveal')] as [Element, Element];
    melde([
      { isIntersecting: true, target: a },
      { isIntersecting: false, target: b },
    ]);
    expect(a).toHaveClass('revealed');
    expect(b).not.toHaveClass('revealed');
    expect(unobserve).toHaveBeenCalledExactlyOnceWith(a);
  });
});

describe('Benachrichtigungen', () => {
  const seite = '<span id="notif-badge" data-url="/count" hidden></span>';
  const antworte = (count: number) =>
    vi.fn<typeof fetch>(() => Promise.resolve(Response.json({ count })));

  it.each([
    [1, '1', '1 ungelesene Nachricht'],
    [120, '99+', '120 ungelesene Nachrichten'],
  ])('zeigt %i als %s', async (anzahl, text, beschriftung) => {
    vi.stubGlobal('fetch', antworte(anzahl));
    document.body.innerHTML = seite;
    starteBenachrichtigungen();
    const badge = document.getElementById('notif-badge');
    await waitFor(() => {
      expect(badge).toHaveTextContent(text);
    });
    expect(badge).toBeVisible();
    expect(badge).toHaveAccessibleName(beschriftung);
  });

  it('übersteht Netzwerkfehler und fragt regelmäßig erneut', async () => {
    vi.useFakeTimers();
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce(new Response(null, { status: 500 }))
      .mockResolvedValue(Response.json({ count: 0 }));
    vi.stubGlobal('fetch', fetchMock);
    document.body.innerHTML = seite;
    starteBenachrichtigungen();
    await vi.advanceTimersByTimeAsync(120_000);
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(document.getElementById('notif-badge')).not.toBeVisible();
  });

  it('fragt ohne Anmeldung nichts ab', () => {
    const fetchMock = antworte(1);
    vi.stubGlobal('fetch', fetchMock);
    starteBenachrichtigungen();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
