import { Icon } from './Icon';
import type { ProcessStep, RunningCase } from './types';

function zustand(nummer: number, aktuell: number): string {
  if (nummer < aktuell) return 'erledigt';
  return nummer === aktuell ? 'aktiv' : 'offen';
}

interface Props {
  item: RunningCase;
  process: ProcessStep[];
  position: number;
  total: number;
  onStep: (offset: number) => void;
}

/** Laufender Vorgang: wo er liegt, wie weit er ist und wie die Abstimmung steht. */
export function CaseCard({ item, process, position, total, onStep }: Props) {
  const { currentStep, deadline, voting } = item;
  const schritt = process.find(({ number }) => number === currentStep);
  const ort = [item.location, item.district].filter(Boolean).join(', ');

  return (
    <article className="fallkarte" aria-label="Laufender Vorgang">
      <header>
        <span className={`status-badge ${item.statusClass}`}>{item.statusLabel}</span>
        {total > 1 && (
          <div className="fallkarte-wechsel">
            <span>
              {position + 1} von {total}
            </span>
            <button
              type="button"
              aria-label="Vorheriger Vorgang"
              onClick={() => {
                onStep(-1);
              }}
            >
              <Icon name="zurueck" />
            </button>
            <button
              type="button"
              aria-label="Nächster Vorgang"
              onClick={() => {
                onStep(1);
              }}
            >
              <Icon name="weiter" />
            </button>
          </div>
        )}
      </header>
      <div aria-live="polite">
        <h2>
          <a href={item.detailPath}>{item.title}</a>
        </h2>
        <p className="fallkarte-angaben">
          {ort && (
            <span>
              <Icon name="ort" />
              {ort}
            </span>
          )}
          {item.department && (
            <span>
              <Icon name="behoerde" />
              {item.department}
            </span>
          )}
        </p>
        {voting && (
          <div className="fallkarte-stimmen">
            <p>
              <strong>{voting.approval}&nbsp;% dafür</strong>
              <span>
                {voting.votes} {voting.votes === 1 ? 'Stimme' : 'Stimmen'}
                {deadline && `, noch bis ${deadline}`}
              </span>
            </p>
            <progress max={100} value={voting.approval} aria-label="Zustimmung" />
          </div>
        )}
        <div className="fallkarte-ablauf">
          <ol aria-hidden="true">
            {process.map(({ number }) => (
              <li className={zustand(number, currentStep)} key={number} />
            ))}
          </ol>
          <p>
            <span>
              Schritt {currentStep} von {process.length}: <strong>{schritt?.name}</strong>
            </span>
            {!voting && deadline && <span>Frist {deadline}</span>}
          </p>
        </div>
      </div>
    </article>
  );
}
