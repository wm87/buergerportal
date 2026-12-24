import { useRef, useState } from 'react';
import { Buehne } from './Buehne';
import { Flug } from './Flug';
import { Hero } from './Hero';
import { Icon } from './Icon';
import { IconSprite } from './iconSprite';
import { Process } from './Process';
import { RequestCard } from './RequestCard';
import type { HomePageData, RunningCase } from './types';

function Aktuelles({ requests, links }: Pick<HomePageData, 'requests' | 'links'>) {
  return (
    <section className="start-abschnitt" id="aktuelles">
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
  const { requests, authenticated, links, process, iconSprite, cityModel, stats, ...rest } = data;
  const zaehler = useRef<HTMLElement>(null);
  const [ziel, setZiel] = useState<RunningCase | null>(null);
  // Die Erzählung hat genau ein Kapitel je Schritt.
  const story = rest.story?.steps.length === process.length ? rest.story : null;
  return (
    <IconSprite value={iconSprite}>
      <Buehne
        modell={cityModel}
        lichter={links.lights}
        story={story}
        process={process}
        ziel={ziel}
        fallakte={links.request}
        zaehler={zaehler}
        gesamt={stats.gesamt}
      >
        <Hero
          {...rest}
          stats={stats}
          process={process}
          links={links}
          zaehler={zaehler}
          onSelect={setZiel}
        />
        {story && (
          <Flug story={story} process={process} entschieden={stats.entschieden} links={links} />
        )}
      </Buehne>
      {!story && <Process process={process} />}
      <Aktuelles requests={requests} links={links} />
      {!authenticated && <Mitmachen links={links} />}
    </IconSprite>
  );
}
