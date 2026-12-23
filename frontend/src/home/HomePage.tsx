import { RequestCard } from './RequestCard';
import type { HomePageData, HomeStats } from './types';

const KENNZAHLEN: { feld: keyof HomeStats; label: string }[] = [
  { feld: 'gesamt', label: 'Anliegen gesamt' },
  { feld: 'in_bearbeitung', label: 'In Bearbeitung' },
  { feld: 'abstimmung', label: 'Zur Abstimmung' },
  { feld: 'abgeschlossen', label: 'Abgeschlossen' },
];

const SCHRITTE = [
  {
    titel: 'Einreichen',
    text: 'Beschreiben Sie Ihr Anliegen präzise — mit Foto, Standort und Kategorie.',
  },
  {
    titel: 'Prüfen & Zuweisen',
    text: 'Die Behörde prüft die Vollständigkeit und leitet das Anliegen an die Fachabteilung weiter.',
  },
  {
    titel: 'Entscheiden',
    text: 'Nach Bürgerbeteiligung und Fachprüfung ergeht eine begründete Entscheidung.',
  },
];

type Links = HomePageData['links'];

function Hero({ stats, links }: { stats: HomeStats; links: Links }) {
  return (
    <section className="hero">
      <div className="hero-grid" />
      <div className="hero-glow" />
      <div className="hero-inner">
        <div>
          <div className="hero-eyebrow">Digitale Bürgerbeteiligung</div>
          <h1>
            Demokratie.
            <br />
            <em>Transparent.</em>
            <br />
            Wirksam.
          </h1>
          <p>
            Melden Sie Mängel, diskutieren Sie Bauvorhaben, stimmen Sie ab — und verfolgen Sie jeden
            Schritt bis zur offiziellen Entscheidung.
          </p>
          <div className="hero-actions">
            <a className="btn-hero-primary" href={links.createRequest}>
              Anliegen einreichen
            </a>
            <a className="btn-hero-outline" href={links.requestList}>
              Alle ansehen
            </a>
          </div>
        </div>
        <div className="hero-stat-grid">
          {KENNZAHLEN.map(({ feld, label }, index) => (
            <div className={index === 0 ? 'hero-stat hs-accent' : 'hero-stat'} key={feld}>
              <div className="hero-stat-num">{stats[feld].toLocaleString('de-DE')}</div>
              <div className="hero-stat-label">{label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Ablauf() {
  return (
    <section className="hiw-section section">
      <div className="section-inner">
        <div className="section-header section-header-mitte">
          <span className="section-label">So funktioniert es</span>
          <h2 className="section-title">Von der Idee zur Entscheidung</h2>
          <p className="section-sub">
            Sieben klar definierte Schritte mit Verantwortlichen, Fristen und öffentlicher
            Transparenz.
          </p>
        </div>
        <div className="steps-row">
          {SCHRITTE.map(({ titel, text }, index) => (
            <div className="step-item" key={titel}>
              <div className="step-num" aria-hidden="true">
                {index + 1}
              </div>
              <h3>{titel}</h3>
              <p>{text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Aktuelles({ requests, links }: Pick<HomePageData, 'requests' | 'links'>) {
  return (
    <section className="section section-hell">
      <div className="section-inner">
        <div className="section-header-row">
          <div>
            <span className="section-label">Aktuell</span>
            <h2 className="section-title">Neueste Anliegen</h2>
          </div>
          <a className="btn btn-secondary btn-sm" href={links.requestList}>
            Alle anzeigen →
          </a>
        </div>
        <div className="cards-grid">
          {requests.map((request) => (
            <RequestCard key={request.id} request={request} />
          ))}
          {requests.length === 0 && (
            <div className="empty-state">
              <div className="empty-icon" aria-hidden="true">
                📭
              </div>
              <h3>Noch keine Anliegen</h3>
              <p>Machen Sie den Anfang.</p>
              <a className="btn btn-primary" href={links.createRequest}>
                Anliegen einreichen
              </a>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

function Mitmachen({ links }: { links: Links }) {
  return (
    <section className="cta-section">
      <div className="cta-inner">
        <h2>Gestalten Sie Ihre Stadt mit</h2>
        <p>Kostenlos registrieren und direkt mitbestimmen — als Bürger oder Amtsträger.</p>
        <div className="cta-btns">
          <a className="btn-hero-primary" href={links.registerCitizen}>
            Als Bürger/in registrieren
          </a>
          <a className="btn-hero-outline" href={links.registerOfficial}>
            Als Amtsträger/in
          </a>
        </div>
      </div>
    </section>
  );
}

export function HomePage({ data }: { data: HomePageData }) {
  const { stats, requests, authenticated, links } = data;
  return (
    <>
      <Hero stats={stats} links={links} />
      <Ablauf />
      <Aktuelles requests={requests} links={links} />
      {!authenticated && <Mitmachen links={links} />}
    </>
  );
}
