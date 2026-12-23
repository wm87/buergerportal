import type { ProcessStep } from './types';

const tage = (anzahl: number) => (anzahl === 1 ? '1 Tag' : `${anzahl} Tage`);

/** Sieben Schritte, maßstäblich auf einer gemeinsamen Zeitachse. */
export function Process({ process }: { process: ProcessStep[] }) {
  const gesamt = process.reduce((summe, { days }) => summe + days, 0);
  const beginn = (index: number) =>
    process.slice(0, index).reduce((summe, { days }) => summe + days, 0);
  const anteil = (wert: number) => `${(wert / Math.max(gesamt, 1)) * 100}%`;

  return (
    <section className="start-abschnitt start-ablauf" id="ablauf">
      <div className="start-breite">
        <div className="start-ablauf-kopf">
          <h2>So geht es mit Ihrem Anliegen weiter</h2>
          <p>
            Jeder Schritt hat eine Frist und eine klare Zuständigkeit. Planmäßig vergehen {gesamt}
            &nbsp;Tage von Ihrer Meldung bis zur Umsetzung.
          </p>
        </div>
        <ol className="zeitplan">
          {process.map(({ number, name, text, days }, index) => (
            <li key={number}>
              <span className="zeitplan-nr">{number}</span>
              <div className="zeitplan-text">
                <h3>{name}</h3>
                <p>{text}</p>
              </div>
              <div className="zeitplan-achse" aria-hidden="true">
                <span
                  className={days === 0 ? 'zeitplan-start' : undefined}
                  style={{ left: anteil(beginn(index)), width: days ? anteil(days) : undefined }}
                />
              </div>
              <span className="zeitplan-dauer">{days === 0 ? 'sofort' : tage(days)}</span>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
