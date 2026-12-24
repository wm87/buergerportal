import { Icon } from './Icon';
import { kuerze } from './text';
import type { HomePageData, ProcessStep, Story } from './types';

interface Kapitel {
  titel: string;
  text: string;
}

function erzaehle(story: Story, process: ProcessStep[]): Kapitel[] {
  const { votes, approval, department, result, daysToDecision } = story;
  const [einreichung, vorpruefung, fachpruefung, , vorbereitung, , umsetzung] = process;
  const ersterSatz = /^.*?[.!?](?=\s|$)/s.exec(story.measures)?.[0] ?? umsetzung?.text ?? '';
  return [
    { titel: story.title, text: kuerze(story.description, 210) || (einreichung?.text ?? '') },
    {
      titel: 'Jemand kümmert sich',
      text: `${vorpruefung?.text ?? ''}${department && ` Hier übernimmt: ${department}.`}`,
    },
    { titel: 'Geht das überhaupt?', text: fachpruefung?.text ?? '' },
    {
      titel: `${votes} Menschen stimmen ab`,
      text: `Jeder Funke ist eine Stimme aus der Stadt. ${approval}\u00a0% sind dafür.`,
    },
    { titel: 'Auf dem Weg ins Rathaus', text: vorbereitung?.text ?? '' },
    {
      titel: result,
      text: `Nach ${daysToDecision} Tagen steht die Entscheidung fest. Die Begründung kann jede und jeder nachlesen.`,
    },
    { titel: 'Ab jetzt leuchtet es warm', text: ersterSatz },
  ];
}

interface Props {
  story: Story;
  process: ProcessStep[];
  entschieden: number;
  links: HomePageData['links'];
}

/** Der Weg eines echten Anliegens in sieben Kapiteln, danach der Blick über die ganze Stadt. */
export function Flug({ story, process, entschieden, links }: Props) {
  return (
    <section className="flug" id="ablauf" aria-labelledby="flug-titel">
      <h2 className="sr-only" id="flug-titel">
        Der Weg eines Anliegens: {story.title}
      </h2>
      <ol>
        {erzaehle(story, process).map(({ titel, text }, stelle) => {
          const schritt = process[stelle];
          const wann = story.steps[stelle];
          return (
            <li className="kapitel" data-kapitel={stelle + 1} key={schritt?.number}>
              <div>
                <p className="kapitel-schritt">
                  <span>{schritt?.number}</span>
                  {schritt?.name}
                </p>
                <h3>{titel}</h3>
                <p>{text}</p>
                <p className="kapitel-datum">
                  <time>{wann?.date}</time>
                  {stelle > 0 && <span>Tag {wann?.day}</span>}
                </p>
              </div>
            </li>
          );
        })}
      </ol>
      <div className="kapitel kapitel-finale" data-kapitel="8">
        <div>
          <h3>
            {entschieden.toLocaleString('de-DE')} Anliegen sind entschieden. Ihres kann das nächste
            Licht sein.
          </h3>
          <div className="kapitel-wege">
            <a className="start-knopf" href={links.createRequest}>
              Anliegen einreichen
              <Icon name="pfeil" />
            </a>
            <a href={story.detailPath}>Die ganze Akte zu den Bildern lesen</a>
            <a href={links.map}>Alle Anliegen auf der Karte</a>
          </div>
        </div>
      </div>
    </section>
  );
}
