import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { HomePage } from './HomePage';
import type { HomePageData } from './types';

const pageData: HomePageData = {
  stats: {
    gesamt: 12,
    in_bearbeitung: 4,
    abstimmung: 2,
    abgeschlossen: 6,
  },
  requests: [],
  authenticated: false,
  links: {
    createRequest: '/portal/antraege/neu/',
    requestList: '/portal/antraege/',
    registerCitizen: '/accounts/registrieren/buerger/',
    registerOfficial: '/accounts/registrieren/amtstraeger/',
  },
};

describe('HomePage', () => {
  it('renders the portal statistics and public registration actions', () => {
    render(<HomePage data={pageData} />);

    expect(
      screen.getByRole('heading', { name: /Demokratie.*Transparent.*Wirksam/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: 'Als Bürger/in registrieren' }),
    ).toHaveAttribute('href', pageData.links.registerCitizen);
  });

  it('shows an empty state and hides registration actions for signed-in users', () => {
    render(<HomePage data={{ ...pageData, authenticated: true }} />);

    expect(
      screen.getAllByRole('heading', { name: 'Noch keine Anliegen' }),
    ).toHaveLength(1);
    expect(
      screen.queryByRole('link', { name: 'Als Bürger/in registrieren' }),
    ).not.toBeInTheDocument();
  });

  it('renders request content as text and links to the Django detail page', () => {
    const request = {
      id: 7,
      title: '<img src=x onerror=alert(1)>',
      description: 'Öffentliche Beschreibung',
      category: 'mangel',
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
    const { container } = render(
      <HomePage data={{ ...pageData, requests: [request] }} />,
    );

    expect(screen.getByText(request.title)).toBeInTheDocument();
    expect(container.querySelector('[onerror]')).toBeNull();
    expect(screen.getByRole('link', { name: /Mangel \/ Infrastruktur/ })).toHaveAttribute(
      'href',
      request.detailPath,
    );
  });
});
