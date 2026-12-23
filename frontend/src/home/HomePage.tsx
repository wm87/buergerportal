import { Hero } from './Hero';
import { Icon } from './Icon';
import { IconSprite } from './iconSprite';
import { Process } from './Process';
import { RequestCard } from './RequestCard';
import type { HomePageData } from './types';

function Aktuelles({ requests, links }: Pick<HomePageData, 'requests' | 'links'>) {
  return (
    <section className="start-abschnitt">
      <div className="start-breite">
        <div className="start-kopf">
          <h2>Das bewegt die Stadt gerade</h2>
          <a href={links.requestList}>
            Alle Anliegen
            <Icon name="pfeil" />
          </a>
        </div>
        <div className="cards-grid">
          {requests.map((request) => (
            <RequestCard key={request.id} request={request} />
          ))}
          {requests.length === 0 && (
            <div className="empty-state">
              <Icon name="leer" />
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

function Mitmachen({ links }: Pick<HomePageData, 'links'>) {
  return (
    <section className="start-abschnitt start-mitmachen">
      <div className="start-breite">
        <div>
          <h2>Mit einem Konto bestimmen Sie mit</h2>
          <p>
            Reichen Sie Anliegen ein, stimmen Sie ab und erfahren Sie von jeder Änderung. Die
            Registrierung ist kostenlos.
          </p>
        </div>
        <div className="start-mitmachen-wahl">
          <a className="btn btn-primary btn-lg" href={links.registerCitizen}>
            Als Bürger/in registrieren
          </a>
          <a href={links.registerOfficial}>
            Sie arbeiten in der Verwaltung? Dienstkonto beantragen
          </a>
        </div>
      </div>
    </section>
  );
}

export function HomePage({ data }: { data: HomePageData }) {
  const { requests, authenticated, links, process, iconSprite, ...rest } = data;
  return (
    <IconSprite value={iconSprite}>
      <Hero {...rest} process={process} links={links} />
      <Process process={process} />
      <Aktuelles requests={requests} links={links} />
      {!authenticated && <Mitmachen links={links} />}
    </IconSprite>
  );
}
