import type { HomePageData, PublicRequest } from './types';

const categoryIcons: Record<string, string> = {
  mangel: '🔧',
  neubau: '🏗',
  anfrage: '📋',
  beschwerde: '⚠',
  vorschlag: '💡',
  umwelt: '🌿',
};

function truncateText(value: string, maximumLength: number) {
  const characters = Array.from(value);
  return characters.length > maximumLength
    ? `${characters.slice(0, maximumLength - 3).join('')}...`
    : value;
}

function RequestCard({ request }: { request: PublicRequest }) {
  return (
    <a className="antrag-card" href={request.detailPath}>
      {request.imageUrl ? (
        <div className="card-thumb">
          <img alt={request.title} src={request.imageUrl} />
        </div>
      ) : (
        <div className="card-thumb card-thumb-placeholder" aria-hidden="true">
          {categoryIcons[request.category] ?? '📌'}
        </div>
      )}
      <div className="card-content">
        <div className="card-tags">
          <span className="kat-chip">{request.categoryLabel}</span>
          <span className={`status-badge ${request.statusClass}`}>
            {request.statusLabel}
          </span>
        </div>
        <div className="card-title-text">{truncateText(request.title, 70)}</div>
        <div className="card-excerpt">
          {truncateText(request.description, 110)}
        </div>
        {request.location && (
          <div className="card-location">
            📍 {truncateText(request.location, 45)}
          </div>
        )}
        <div className="card-meta-row">
          <div className="card-meta-stats">
            <span>💬 {request.commentCount}</span>
            {request.votingActive && <span>🗳 {request.voteCount}</span>}
          </div>
          <span className="card-meta-date">{request.createdAt}</span>
        </div>
      </div>
    </a>
  );
}

export function HomePage({ data }: { data: HomePageData }) {
  const { stats, requests, authenticated, links } = data;

  return (
    <>
      <section className="hero">
        <div className="hero-grid" />
        <div className="hero-glow" />
        <div className="hero-inner">
          <div>
            <div className="hero-eyebrow">Offizielles Bürgerportal</div>
            <h1>
              Demokratie.
              <br />
              <em>Transparent.</em>
              <br />
              Wirksam.
            </h1>
            <p>
              Melden Sie Mängel, diskutieren Sie Bauvorhaben, stimmen Sie ab —
              und verfolgen Sie jeden Schritt bis zur offiziellen Entscheidung.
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
            <div className="hero-stat hs-accent">
              <div className="hero-stat-num">{stats.gesamt}</div>
              <div className="hero-stat-label">Anliegen gesamt</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-num">{stats.in_bearbeitung}</div>
              <div className="hero-stat-label">In Bearbeitung</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-num">{stats.abstimmung}</div>
              <div className="hero-stat-label">Zur Abstimmung</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-num">{stats.abgeschlossen}</div>
              <div className="hero-stat-label">Abgeschlossen</div>
            </div>
          </div>
        </div>
      </section>

      <section className="hiw-section section">
        <div className="section-inner">
          <div className="section-header" style={{ textAlign: 'center' }}>
            <span className="section-label">So funktioniert es</span>
            <h2 className="section-title">Von der Idee zur Entscheidung</h2>
            <p className="section-sub" style={{ margin: '0 auto' }}>
              Sieben klar definierte Schritte mit Verantwortlichen, Deadlines
              und öffentlicher Transparenz.
            </p>
          </div>
          <div className="steps-row">
            {[
              {
                title: 'Einreichen',
                description:
                  'Beschreiben Sie Ihr Anliegen präzise — mit Foto, Standort und Kategorie.',
              },
              {
                title: 'Prüfen & Zuweisen',
                description:
                  'Die Behörde prüft die Vollständigkeit und leitet das Anliegen an die Fachabteilung weiter.',
              },
              {
                title: 'Entscheiden',
                description:
                  'Nach Bürgerbeteiligung und Fachprüfung ergeht eine rechtsmittelfähige Entscheidung.',
              },
            ].map((step, index) => (
              <div className="step-item" key={step.title}>
                <div className="step-num">{index + 1}</div>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section" style={{ background: 'var(--bg)' }}>
        <div className="section-inner">
          <div className="section-header-row">
            <div>
              <span className="section-label">Aktuell</span>
              <h2 className="section-title" style={{ marginBottom: 0 }}>
                Neueste Anliegen
              </h2>
            </div>
            <a className="btn btn-secondary btn-sm" href={links.requestList}>
              Alle anzeigen →
            </a>
          </div>
          <div className="cards-grid">
            {requests.length > 0 ? (
              requests.map((request) => (
                <RequestCard key={request.id} request={request} />
              ))
            ) : (
              <div className="empty-state" style={{ gridColumn: '1 / -1' }}>
                <div className="empty-icon">📭</div>
                <h3>Noch keine Anliegen</h3>
                <p>Seien Sie der Erste!</p>
                <a className="btn btn-primary" href={links.createRequest}>
                  Anliegen einreichen
                </a>
              </div>
            )}
          </div>
        </div>
      </section>

      {!authenticated && (
        <section className="cta-section">
          <div className="cta-inner">
            <h2>Gestalten Sie Ihre Stadt mit</h2>
            <p>
              Kostenlos registrieren und direkt mitbestimmen — als Bürger oder
              Amtsträger.
            </p>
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
      )}
    </>
  );
}
