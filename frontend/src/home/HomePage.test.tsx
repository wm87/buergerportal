import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { starteRegie } from '../stadt/regie';
import type { Vorgabe } from '../stadt/regie';
import type { StadtLicht } from '../stadt/lichter';
import { HomePage } from './HomePage';
import type { HomePageData, PublicRequest, RunningCase, Story } from './types';

vi.mock('../stadt/regie', () => ({ starteRegie: vi.fn() }));
const regie = {
  setzeStelle: vi.fn(),
  waehle: vi.fn(),
  zeigeAuf: vi.fn(),
  setzeSichtbar: vi.fn(),
  setzeRuhe: vi.fn(),
  beende: vi.fn(),
};
const vorgabe = (): Vorgabe => {
  const [erste] = vi.mocked(starteRegie).mock.lastCall ?? [];
  if (!erste) throw new Error('Die Regie wurde nicht gestartet.');
  return erste;
};
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(starteRegie).mockResolvedValue(regie);
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      observe = vi.fn();
      disconnect = vi.fn();
    },
  );
});

const pageData: HomePageData = {
  stats: { gesamt: 1200, in_bearbeitung: 4, abstimmung: 2, abgeschlossen: 6, entschieden: 900 },
  daysToDecision: 54,
  cases: [],
  story: null,
  process: [
    { number: 1, name: 'Einreichung', text: 'Sie beschreiben Ihr Anliegen.', days: 0 },
    { number: 2, name: 'Prüfung', text: 'Die Behörde prüft.', days: 10 },
    { number: 3, name: 'Entscheidung', text: 'Die Behörde entscheidet.', days: 30 },
  ],
  requests: [],
  authenticated: false,
  iconSprite: '/static/img/icons.svg',
  cityModel: '/static/karte/stadt.bin',
  links: {
    lights: '/portal/karte/lichter.json',
    request: '/portal/antraege/0/',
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
  categoryLabel: 'Mangel',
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

  it('blättert im Kreis und fliegt erst dann zum Anliegen', async () => {
    const { container } = zeige({ cases: [item, zweiter] });
    await waitFor(() => {
      expect(container.querySelector('.buehne')).toHaveClass('bereit');
    });
    expect(regie.waehle).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Vorheriger Vorgang' }));
    expect(screen.getByText('Kita im Norden')).toBeInTheDocument();
    expect(screen.getByText('Frist 28.12.2026')).toBeInTheDocument();
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
    expect(regie.waehle).toHaveBeenLastCalledWith([12.37, 51.32], 10);
    fireEvent.click(screen.getByRole('button', { name: 'Nächster Vorgang' }));
    expect(screen.getByText('Radweg am Fluss')).toBeInTheDocument();
  });

  it('entfällt, wenn gerade kein Vorgang läuft', () => {
    zeige();
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
  });
});

describe('Stadt bei Nacht', () => {
  it('zählt die Lichter mit und benennt das unter dem Zeiger', async () => {
    const { container, unmount } = zeige();
    await waitFor(() => {
      expect(container.querySelector('.buehne')).toHaveClass('bereit');
    });
    act(() => {
      vorgabe().beiJahr(2019, 0.25);
    });
    expect(screen.getByText('300')).toHaveAttribute('data-jahr', '2019');
    const licht = { id: 7, titel: 'Bank im Park', stand: 'laufend', jahr: 2026 } as StadtLicht;
    act(() => {
      vorgabe().beiZeigen(licht, 100, 50);
    });
    const schild = screen.getByRole('link', { name: /Bank im Park/ });
    expect(schild).toHaveAttribute('href', '/portal/antraege/7/');
    expect(schild).toHaveTextContent('2026, in Arbeit');
    act(() => {
      vorgabe().beiZeigen(null, 0, 0);
    });
    expect(screen.queryByRole('link', { name: /Bank im Park/ })).not.toBeInTheDocument();
    unmount();
    expect(regie.beende).toHaveBeenCalled();
  });

  it('lässt sich anhalten und fortsetzen', async () => {
    zeige();
    fireEvent.click(await screen.findByRole('button', { name: 'Animation anhalten' }));
    expect(regie.setzeRuhe).toHaveBeenLastCalledWith(true);
    fireEvent.click(screen.getByRole('button', { name: 'Animation abspielen' }));
    expect(regie.setzeRuhe).toHaveBeenLastCalledWith(false);
    act(() => {
      vorgabe().beiUeberlastung();
    });
    expect(regie.setzeRuhe).toHaveBeenLastCalledWith(true);
    expect(screen.getByRole('button', { name: 'Animation abspielen' })).toBeInTheDocument();
  });

  it('bleibt ohne Grafikkarte beim Standbild und vollständig lesbar', async () => {
    const hinweis = vi.spyOn(console, 'info').mockImplementation(() => undefined);
    vi.mocked(starteRegie).mockRejectedValue(new Error('WebGL 2 steht nicht zur Verfügung.'));
    const { container } = zeige({ story });
    await waitFor(() => {
      expect(hinweis).toHaveBeenCalled();
    });
    expect(container.querySelector('.buehne')).not.toHaveClass('bereit');
    expect(screen.getByRole('heading', { name: 'Genehmigt' })).toBeInTheDocument();
  });
});

const story: Story = {
  id: 5,
  title: 'Bänke im Friedenspark',
  description: 'Es fehlen Bänke mit Lehne.',
  reference: 'BP-2026-1',
  location: 'Friedenspark',
  district: 'Mitte',
  point: [12.39, 51.33],
  department: 'Grünflächenamt',
  votes: 39,
  approval: 64,
  result: 'Genehmigt',
  reason: 'Im öffentlichen Interesse.',
  measures: 'Vier Bänke werden aufgestellt. Die Kosten trägt die Stadt.',
  daysToDecision: 52,
  steps: [
    { date: '3. Juli 2026', day: 0 },
    { date: '6. Juli 2026', day: 3 },
    { date: '24. August 2026', day: 52 },
  ],
  detailPath: '/portal/antraege/5/',
};

describe('Weg eines Anliegens', () => {
  it('ersetzt den Zeitplan, wenn es ein passendes Anliegen gibt', () => {
    const { container, rerender } = zeige({ story });
    expect(screen.getByRole('heading', { name: 'Bänke im Friedenspark' })).toBeInTheDocument();
    expect(screen.getByText('24. August 2026')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /^900 Anliegen sind entschieden/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /ganze Akte/ })).toHaveAttribute(
      'href',
      story.detailPath,
    );
    expect(container.querySelector('.zeitplan')).toBeNull();
    // Fehlt ein Schritt, passen Bilder und Text nicht zusammen.
    rerender(
      <HomePage data={{ ...pageData, story: { ...story, steps: story.steps.slice(0, 2) } }} />,
    );
    expect(container.querySelector('.zeitplan')).not.toBeNull();
    expect(container.querySelector('.flug')).toBeNull();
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
