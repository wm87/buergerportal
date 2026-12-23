import { useCallback, useState } from 'react';
import { CaseCard } from './CaseCard';
import { HeroMap } from './HeroMap';
import { Icon } from './Icon';
import type { HomePageData } from './types';

type Props = Pick<
  HomePageData,
  'stats' | 'daysToDecision' | 'cases' | 'process' | 'links' | 'mapTiles'
>;

export function Hero({ stats, daysToDecision, cases, process, links, mapTiles }: Props) {
  const [position, setPosition] = useState(0);
  const current = cases[position];
  const select = useCallback(
    (id: number) => {
      setPosition(cases.findIndex((item) => item.id === id));
    },
    [cases],
  );
  const zahlen = [
    { wert: stats.gesamt, label: 'Anliegen eingereicht' },
    { wert: stats.abgeschlossen, label: 'davon abgeschlossen' },
    { wert: stats.abstimmung, label: 'in der Abstimmung' },
    ...(daysToDecision === null
      ? []
      : [{ wert: daysToDecision, label: 'Tage im Mittel bis zur Entscheidung' }]),
  ];

  return (
    <section className="start-hero">
      <div className="start-hero-inhalt">
        <div className="start-hero-text">
          <h1>Sagen Sie Leipzig, was sich ändern soll.</h1>
          <p>
            Melden Sie ein Schlagloch, schlagen Sie einen Radweg vor oder stimmen Sie mit ab. Sie
            sehen jederzeit, wer zuständig ist und bis wann entschieden wird.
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
            <HeroMap cases={cases} selected={current.id} tiles={mapTiles} onSelect={select} />
            <CaseCard
              item={current}
              process={process}
              position={position}
              total={cases.length}
              onStep={(offset) => {
                setPosition((position + offset + cases.length) % cases.length);
              }}
            />
            <p className="start-karte-fuss">
              <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap-Mitwirkende</a>
              <a className="start-karte-link" href={links.map}>
                <Icon name="karte" />
                Alle Anliegen auf der Karte
              </a>
            </p>
          </div>
        )}
      </div>
      <dl className="start-zahlen">
        {zahlen.map(({ wert, label }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{wert.toLocaleString('de-DE')}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
