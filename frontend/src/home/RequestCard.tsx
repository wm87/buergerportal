import { Icon } from './Icon';
import { kuerze } from './text';
import type { PublicRequest } from './types';

function Kennzahl({ icon, wert, label }: { icon: string; wert: number; label: string }) {
  return (
    <span>
      <Icon name={icon} /> {wert}
      <span className="sr-only"> {label}</span>
    </span>
  );
}

export function RequestCard({ request }: { request: PublicRequest }) {
  return (
    <a className="antrag-card" href={request.detailPath}>
      {request.imageUrl && (
        <div className="card-thumb">
          <img alt="" loading="lazy" src={request.imageUrl} />
        </div>
      )}
      <div className="card-content">
        <div className="card-kopf">
          <span className="card-kategorie">
            <Icon name={request.icon} />
            {request.categoryLabel}
          </span>
          <span className={`status-badge ${request.statusClass}`}>{request.statusLabel}</span>
        </div>
        <h3 className="card-title-text">{kuerze(request.title, 70)}</h3>
        <p className="card-excerpt">{kuerze(request.description, 220)}</p>
        {request.location && (
          <div className="card-location">
            <Icon name="ort" />
            {kuerze(request.location, 45)}
          </div>
        )}
        <div className="card-meta-row">
          <div className="card-meta-stats">
            <Kennzahl
              icon="kommentar"
              wert={request.commentCount}
              label={request.commentCount === 1 ? 'Kommentar' : 'Kommentare'}
            />
            {request.votingActive && (
              <Kennzahl
                icon="stimme"
                wert={request.voteCount}
                label={request.voteCount === 1 ? 'Stimme' : 'Stimmen'}
              />
            )}
          </div>
          <span className="card-meta-date">{request.createdAt}</span>
        </div>
      </div>
    </a>
  );
}
