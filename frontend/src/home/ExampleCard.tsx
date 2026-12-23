import { Icon } from './Icon';
import type { ExampleCase, ProcessStep } from './types';

function zustand(nummer: number, aktuell: number): string {
  if (nummer < aktuell) return 'erledigt';
  return nummer === aktuell ? 'aktiv' : 'offen';
}

/** Zeigt an einem laufenden Vorgang, was sich im Portal verfolgen lässt. */
export function ExampleCard({
  example,
  process,
}: {
  example: ExampleCase;
  process: ProcessStep[];
}) {
  const { currentStep, deadline, voting } = example;
  const schritt = process.find(({ number }) => number === currentStep);

  return (
    <article className="fallkarte">
      <header>
        <span className={`status-badge ${example.statusClass}`}>{example.statusLabel}</span>
        <span className="fallkarte-akz">{example.reference}</span>
      </header>
      <h2>{example.title}</h2>
      <ul className="fallkarte-angaben">
        {example.location && (
          <li>
            <Icon name="ort" />
            {example.location}
          </li>
        )}
        {example.department && (
          <li>
            <Icon name="behoerde" />
            Zuständig: {example.department}
          </li>
        )}
        {deadline && (
          <li>
            <Icon name="frist" />
            {voting ? `Abstimmung bis ${deadline}` : `Frist ${deadline}`}
          </li>
        )}
      </ul>
      <div className="fallkarte-ablauf">
        <p>
          Schritt {currentStep} von {process.length}: <strong>{schritt?.name}</strong>
        </p>
        <ol aria-hidden="true">
          {process.map(({ number }) => (
            <li className={zustand(number, currentStep)} key={number} />
          ))}
        </ol>
      </div>
      {voting && (
        <div className="fallkarte-stimmen">
          <p>
            <strong>{voting.approval} % dafür</strong>
            <span>
              {voting.votes} {voting.votes === 1 ? 'Stimme' : 'Stimmen'}
            </span>
          </p>
          <progress max={100} value={voting.approval} aria-label="Zustimmung" />
        </div>
      )}
      <a className="fallkarte-link" href={example.detailPath}>
        Ganzen Vorgang ansehen
        <Icon name="pfeil" />
      </a>
    </article>
  );
}
