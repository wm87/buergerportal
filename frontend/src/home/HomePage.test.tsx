import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { starteStartkarte } from '../karte/start';
import { HomePage } from './HomePage';
import type { HomePageData, PublicRequest, RunningCase } from './types';

vi.mock('../karte/start', () => ({ starteStartkarte: vi.fn() }));
const waehle = vi.fn();
const beende = vi.fn();
beforeEach(() => {
  vi.mocked(starteStartkarte).mockReturnValue({ waehle, beende });
});

const pageData: HomePageData = {
  stats: { gesamt: 1200, in_bearbeitung: 4, abstimmung: 2, abgeschlossen: 6 },
  daysToDecision: 54,
  cases: [],
  process: [
    { number: 1, name: 'Einreichung', text: 'Sie beschreiben Ihr Anliegen.', days: 0 },
    { number: 2, name: 'Prüfung', text: 'Die Behörde prüft.', days: 10 },
    { number: 3, name: 'Entscheidung', text: 'Die Behörde entscheidet.', days: 30 },
  ],
  requests: [],
  authenticated: false,
  iconSprite: '/static/img/icons.svg',
  mapTiles: '/static/karte/leipzig.pmtiles',
  links: {
    createRequest: '/portal/antraege/neu/',
    requestList: '/portal/antraege/',
    map: '/portal/karte/',
    registerCitizen: '/accounts/registrieren/buerger/',
    registerOfficial: '/accounts/registrieren/amtstraeger/',
  },
};

const item: RunningCase = {
  id: 9,
  icon: 'umwelt',
  district: 'Süd',
  point: [12.37, 51.32],
  title: 'Radweg am Fluss',
  reference: 'BP-2026-12345',
  location: 'Flussauen',
  department: 'Tiefbauamt',
  statusLabel: 'Bürgerbeteiligung',
  statusClass: 'status-vote',
  currentStep: 2,
  deadline: '28.12.2026',
  voting: { approval: 67, votes: 3 },
  detailPath: '/portal/antraege/9/',
};

const request: PublicRequest = {
  id: 7,
  title: '<img src=x onerror=alert(1)>',
  description: 'Öffentliche Beschreibung',
  icon: 'mangel',
  categoryLabel: 'Mangel / Infrastruktur',
  statusLabel: 'Eingereicht',
  statusClass: 'status-new',
  location: '',
  commentCount: 0,
  votingActive: false,
  voteCount: 0,
  createdAt: '20.12.2026',
  imageUrl: null,
  detailPath: '/portal/antraege/7/',
};

const zeige = (abweichung: Partial<HomePageData> = {}) =>
  render(<HomePage data={{ ...pageData, ...abweichung }} />);

describe('Einstieg', () => {
  it('führt direkt zum Einreichen und durchsucht die Anliegenliste', () => {
    zeige();
    const [einreichen] = screen.getAllByRole('link', { name: 'Anliegen einreichen' });
    expect(einreichen).toHaveAttribute('href', pageData.links.createRequest);
    const suche = screen.getByRole('searchbox', { name: 'Gibt es Ihr Anliegen schon?' });
    expect(suche).toHaveAttribute('name', 'q');
    expect(suche.closest('form')).toHaveAttribute('action', pageData.links.requestList);
  });

  it('nennt die mittlere Dauer nur, wenn es Entscheidungen gibt', () => {
    const { rerender } = zeige();
    expect(screen.getByText('1.200')).toBeInTheDocument();
    expect(screen.getByText('54')).toBeInTheDocument();
    rerender(<HomePage data={{ ...pageData, daysToDecision: null }} />);
    expect(screen.queryByText(/im Mittel/)).not.toBeInTheDocument();
  });
});

describe('Laufende Vorgänge', () => {
  const zweiter = { ...item, id: 10, title: 'Kita im Norden', voting: null, district: '' };

  it('zeigt Ort, Schritt, Zuständigkeit und Abstimmungsstand', () => {
    zeige({ cases: [item] });
    const karte = within(screen.getByRole('article'));
    expect(karte.getByText(/Schritt 2 von 3/)).toHaveTextContent('Prüfung');
    expect(karte.getByText('Flussauen, Süd')).toBeInTheDocument();
    expect(karte.getByText('Tiefbauamt')).toBeInTheDocument();
    expect(karte.getByText('3 Stimmen, noch bis 28.12.2026')).toBeInTheDocument();
    expect(karte.getByRole('progressbar', { name: 'Zustimmung' })).toHaveAttribute('value', '67');
    expect(karte.getByRole('link')).toHaveAttribute('href', item.detailPath);
    expect(karte.queryByRole('button')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Alle Anliegen auf der Karte' })).toHaveAttribute(
      'href',
      pageData.links.map,
    );
  });

  it('blättert im Kreis und führt die Karte mit', async () => {
    zeige({ cases: [item, zweiter] });
    await waitFor(() => {
      expect(waehle).toHaveBeenLastCalledWith(9);
    });
    fireEvent.click(screen.getByRole('button', { name: 'Vorheriger Vorgang' }));
    expect(screen.getByText('Kita im Norden')).toBeInTheDocument();
    expect(screen.getByText('Frist 28.12.2026')).toBeInTheDocument();
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
    expect(waehle).toHaveBeenLastCalledWith(10);
    fireEvent.click(screen.getByRole('button', { name: 'Nächster Vorgang' }));
    expect(screen.getByText('Radweg am Fluss')).toBeInTheDocument();
  });

  it('übernimmt die Wahl eines Markers und räumt die Karte wieder ab', async () => {
    const { unmount } = zeige({
      cases: [item, { ...zweiter, point: null }, { ...zweiter, id: 11 }],
    });
    await waitFor(() => {
      expect(starteStartkarte).toHaveBeenCalled();
    });
    const [, , punkte, beiWahl] = vi.mocked(starteStartkarte).mock.calls[0] ?? [];
    expect(punkte?.map(({ id, voting }) => [id, voting])).toEqual([
      [9, true],
      [11, false],
    ]);
    act(() => beiWahl?.(11));
    expect(screen.getByText('3 von 3')).toBeInTheDocument();
    unmount();
    expect(beende).toHaveBeenCalled();
  });

  it('entfällt, wenn gerade kein Vorgang läuft', () => {
    zeige();
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
    expect(starteStartkarte).not.toHaveBeenCalled();
  });
});

it('ordnet die Schritte maßstäblich auf der Zeitachse an', () => {
  const { container } = zeige();
  const balken = [...container.querySelectorAll<HTMLElement>('.zeitplan-achse span')];
  expect(balken.map(({ style }) => [style.left, style.width])).toEqual([
    ['0%', ''],
    ['0%', '25%'],
    ['25%', '75%'],
  ]);
  expect(screen.getByText(/Planmäßig vergehen 40\sTage/)).toBeInTheDocument();
  expect(screen.getByText('sofort')).toBeInTheDocument();
});

describe('Anliegen', () => {
  it('behandelt Eingaben als Text und verlinkt die Fallakte', () => {
    const { container } = zeige({ requests: [request] });
    expect(screen.getByText(request.title)).toBeInTheDocument();
    expect(container.querySelector('[onerror]')).toBeNull();
    expect(screen.getByRole('link', { name: /Mangel/ })).toHaveAttribute(
      'href',
      request.detailPath,
    );
    expect(container.querySelector('.card-kategorie use')).toHaveAttribute(
      'href',
      '/static/img/icons.svg#mangel',
    );
  });

  it('zeigt Fotos, Ort und Stimmen nur, wenn es sie gibt', () => {
    const voll = {
      ...request,
      imageUrl: '/media/a.jpg',
      location: 'Hauptstraße 1',
      votingActive: true,
    };
    const { container, rerender } = zeige({ requests: [voll] });
    expect(container.querySelector('.card-thumb img')).toHaveAttribute('src', '/media/a.jpg');
    expect(screen.getByText('Hauptstraße 1')).toBeInTheDocument();
    expect(screen.getByText('Stimmen')).toBeInTheDocument();
    rerender(<HomePage data={{ ...pageData, requests: [request] }} />);
    expect(container.querySelector('.card-thumb')).toBeNull();
    expect(screen.queryByText('Stimmen')).not.toBeInTheDocument();
  });
});

it('wirbt nur bei Gästen für ein Konto', () => {
  const { rerender } = zeige();
  expect(screen.getByRole('link', { name: 'Als Bürger/in registrieren' })).toHaveAttribute(
    'href',
    pageData.links.registerCitizen,
  );
  expect(screen.getByRole('heading', { name: 'Noch keine Anliegen' })).toBeInTheDocument();
  rerender(<HomePage data={{ ...pageData, authenticated: true }} />);
  expect(
    screen.queryByRole('link', { name: 'Als Bürger/in registrieren' }),
  ).not.toBeInTheDocument();
});
