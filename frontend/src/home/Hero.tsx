import { useState } from 'react';
import type { RefObject } from 'react';
import { CaseCard } from './CaseCard';
import { Icon } from './Icon';
import type { HomePageData, RunningCase } from './types';

type Props = Pick<HomePageData, 'stats' | 'daysToDecision' | 'cases' | 'process' | 'links'> & {
  /** Zählt mit, während die Lichter der Stadt aufgehen. */
  zaehler: RefObject<HTMLElement | null>;
  onSelect: (item: RunningCase) => void;
};

export function Hero(props: Props) {
  const { stats, daysToDecision, cases, process, links, zaehler, onSelect } = props;
  const [position, setPosition] = useState(0);
  const current = cases[position];
  const zahlen = [
    { wert: stats.gesamt, label: 'Anliegen eingereicht', ref: zaehler },
    { wert: stats.abstimmung, label: 'werden gerade abgestimmt', stand: 'abstimmung' },
    { wert: stats.entschieden, label: 'sind entschieden', stand: 'entschieden' },
    ...(daysToDecision === null
      ? []
      : [{ wert: daysToDecision, label: 'Tage im Mittel bis zur Entscheidung' }]),
  ];

  return (
    <section className="start-hero" data-kapitel="0">
      <div className="start-hero-inhalt">
        <div className="start-hero-text">
          <h1>Sagen Sie Leipzig, was sich ändern soll.</h1>
          <p>
            Jedes Licht über der Stadt ist ein Anliegen. Melden Sie ein Schlagloch, schlagen Sie
            einen Radweg vor oder stimmen Sie mit ab.
          </p>
          <a className="start-knopf" href={links.createRequest}>
            Anliegen einreichen
            <Icon name="pfeil" />
          </a>
          <search>
            <form className="start-suche" action={links.requestList}>
              <label htmlFor="start-suche">Gibt es Ihr Anliegen schon?</label>
              <div>
                <Icon name="suche" />
                <input
                  id="start-suche"
                  name="q"
                  type="search"
                  placeholder="Ort, Stichwort, Aktenzeichen"
                />
                <button type="submit">
                  <span>Suchen</span>
                  <Icon name="suche" />
                </button>
              </div>
            </form>
          </search>
        </div>
        {current && (
          <div className="start-hero-vorgang">
            <CaseCard
              item={current}
              process={process}
              position={position}
              total={cases.length}
              onStep={(offset) => {
                const naechste = (position + offset + cases.length) % cases.length;
                setPosition(naechste);
                const item = cases[naechste];
                if (item) onSelect(item);
              }}
            />
            <a className="buehne-link" href={links.map}>
              <Icon name="karte" />
              Alle Anliegen auf der Karte
            </a>
          </div>
        )}
      </div>
      <dl className="start-zahlen">
        {zahlen.map(({ wert, label, stand, ref }) => (
          <div key={label} className={stand && `start-zahl-${stand}`}>
            <dt>{label}</dt>
            <dd ref={ref}>{wert.toLocaleString('de-DE')}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
