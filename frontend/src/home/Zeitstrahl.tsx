import { useEffect, useRef } from 'react';
import type { RefObject } from 'react';
import { tagBei } from '../stadt/drehbuch';
import type { ProcessStep, Story } from './types';

interface Props {
  ref: RefObject<HTMLDivElement | null>;
  story: Story;
  process: ProcessStep[];
}

/** Zählt beim Rollen die Tage mit. Die Abschnitte sind so lang, wie die Schritte gedauert haben. */
export function Zeitstrahl({ ref, story, process }: Props) {
  const zahl = useRef<HTMLElement>(null);
  const tage = story.steps.map(({ day }) => day);
  const gesamt = Math.max(1, tage.at(-1) ?? 1);

  useEffect(() => {
    const strahl = ref.current;
    const zaehle = (ereignis: Event) => {
      const stelle = (ereignis as CustomEvent<number>).detail;
      const tag = tagBei(stelle, tage);
      if (zahl.current) zahl.current.textContent = String(tag);
      strahl?.style.setProperty('--tag', String(tag / gesamt));
      strahl?.classList.toggle('sichtbar', stelle > 0.6 && stelle < 7.5);
    };
    strahl?.addEventListener('stelle', zaehle);
    return () => {
      strahl?.removeEventListener('stelle', zaehle);
    };
  });

  return (
    // Tag und Datum stehen auch im Text der Kapitel.
    <div className="zeitstrahl" ref={ref} aria-hidden="true">
      <p>
        Tag <b ref={zahl}>0</b>
      </p>
      <ol>
        {process.map(({ number, name }, stelle) => {
          const von = tage[stelle - 1] ?? 0;
          const breite = ((tage[stelle] ?? 0) - von) / gesamt;
          return (
            <li key={number} style={{ flexGrow: Math.max(0.012, breite) }}>
              <span>{breite > 0.09 ? name : ''}</span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
