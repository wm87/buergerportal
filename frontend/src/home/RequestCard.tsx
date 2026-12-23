import { kuerze } from './text';
import type { PublicRequest } from './types';

function Kennzahl({ icon, wert, label }: { icon: string; wert: number; label: string }) {
  return (
    <span>
      <span aria-hidden="true">{icon}</span> {wert}
      <span className="sr-only"> {label}</span>
    </span>
  );
}

export function RequestCard({ request }: { request: PublicRequest }) {
  return (
    <a className="antrag-card" href={request.detailPath}>
      {request.imageUrl ? (
        <div className="card-thumb">
          <img alt="" loading="lazy" src={request.imageUrl} />
        </div>
      ) : (
        <div className="card-thumb card-thumb-placeholder" aria-hidden="true">
          {request.icon}
        </div>
      )}
      <div className="card-content">
        <div className="card-tags">
          <span className="kat-chip">{request.categoryLabel}</span>
          <span className={`status-badge ${request.statusClass}`}>{request.statusLabel}</span>
        </div>
        <h3 className="card-title-text">{kuerze(request.title, 70)}</h3>
        <div className="card-excerpt">{kuerze(request.description, 110)}</div>
        {request.location && (
          <div className="card-location">
            <span aria-hidden="true">📍</span> {kuerze(request.location, 45)}
          </div>
        )}
        <div className="card-meta-row">
          <div className="card-meta-stats">
            <Kennzahl icon="💬" wert={request.commentCount} label="Kommentare" />
            {request.votingActive && <Kennzahl icon="🗳" wert={request.voteCount} label="Stimmen" />}
          </div>
          <span className="card-meta-date">{request.createdAt}</span>
        </div>
      </div>
    </a>
  );
}
