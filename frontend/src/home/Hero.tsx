import { ExampleCard } from './ExampleCard';
import { Icon } from './Icon';
import type { HomePageData } from './types';

type Props = Pick<HomePageData, 'stats' | 'daysToDecision' | 'example' | 'process' | 'links'>;

export function Hero({ stats, daysToDecision, example, process, links }: Props) {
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
          <h1>Sagen Sie Ihrer Stadt, was sich ändern soll.</h1>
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
                  placeholder="Straße, Stichwort oder Aktenzeichen"
                />
                <button type="submit">Suchen</button>
              </div>
            </form>
          </search>
        </div>
        {example && <ExampleCard example={example} process={process} />}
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
