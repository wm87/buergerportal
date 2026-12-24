import { useEffect, useRef, useState } from 'react';
import type { PointerEvent, ReactNode, RefObject } from 'react';
import type { StadtLicht } from '../stadt/lichter';
import type { Regie } from '../stadt/regie';
import { Icon } from './Icon';
import { standImBild } from './rollen';
import type { ProcessStep, RunningCase, Story } from './types';
import { Zeitstrahl } from './Zeitstrahl';

const STAND = { abstimmung: 'wird abgestimmt', laufend: 'in Arbeit', entschieden: 'entschieden' };

interface Props {
  modell: string;
  lichter: string;
  story: Story | null;
  process: ProcessStep[];
  /** Laufender Vorgang, zu dem die Kamera fliegt; `null` zeigt die ganze Stadt. */
  ziel: RunningCase | null;
  /** Wohin die Seite eines Anliegens führt, mit `0` als Platzhalter für seine Nummer. */
  fallakte: string;
  /** Zählt beim Aufgehen der Lichter bis `gesamt`; nicht jedes Anliegen hat einen Ort. */
  zaehler: RefObject<HTMLElement | null>;
  gesamt: number;
  children: ReactNode;
}

interface Schild {
  licht: StadtLicht;
  x: number;
  y: number;
}

/**
 * Leipzig bei Nacht hinter Einstieg und Ablauf. Die Stadt bleibt stehen, während der Text darüber
 * rollt, und fährt dabei von Kapitel zu Kapitel. Ohne Grafikkarte bleibt ein Standbild.
 */
export function Buehne(props: Props) {
  const { modell, lichter, story, process, ziel, fallakte, zaehler, gesamt, children } = props;
  const rahmen = useRef<HTMLDivElement>(null);
  const leinwand = useRef<HTMLCanvasElement>(null);
  const strahl = useRef<HTMLDivElement>(null);
  const regie = useRef<Regie>(null);
  const letztesZiel = useRef(ziel);
  const [bereit, setBereit] = useState(false);
  const [schild, setSchild] = useState<Schild | null>(null);
  const [ruhe, setRuhe] = useState(() => matchMedia('(prefers-reduced-motion: reduce)').matches);

  useEffect(() => {
    const buehne = rahmen.current;
    const flaeche = leinwand.current;
    if (!buehne || !flaeche) return;
    let aktiv = true;
    const rolle = () => {
      const kapitel = [...buehne.querySelectorAll('[data-kapitel]')];
      const stelle = standImBild(kapitel, innerHeight);
      regie.current?.setzeStelle(stelle);
      // Die Kopfzeile bleibt durchsichtig, bis der helle Teil der Seite sie erreicht.
      buehne.dataset.kopf = buehne.getBoundingClientRect().bottom > 60 ? 'frei' : '';
      buehne.dataset.kapitelNr = String(Math.round(stelle));
      strahl.current?.dispatchEvent(new CustomEvent('stelle', { detail: stelle }));
    };
    const sicht = new IntersectionObserver(([eintrag]) => {
      regie.current?.setzeSichtbar(eintrag?.isIntersecting ?? true);
    });
    const start = async () => {
      const { starteRegie } = await import('../stadt/regie');
      if (!aktiv) return;
      const neu = await starteRegie({
        leinwand: flaeche,
        modell,
        lichter,
        geschichte: story,
        beiJahr: (jahr, anteil) => {
          const stand = Math.round(gesamt * anteil).toLocaleString('de-DE');
          if (zaehler.current) zaehler.current.textContent = stand;
          zaehler.current?.setAttribute('data-jahr', String(jahr));
        },
        beiZeigen: (licht, x, y) => {
          setSchild(licht && { licht, x, y });
        },
        beiUeberlastung: () => {
          regie.current?.setzeRuhe(true);
          setRuhe(true);
        },
      });
      // Die Seite kann inzwischen verlassen sein, etwa im Testmodus von React.
      if (!rahmen.current?.isConnected) {
        neu.beende();
        return;
      }
      regie.current = neu;
      const wartend = letztesZiel.current;
      if (wartend) neu.waehle(wartend.point, wartend.id);
      setBereit(true);
      rolle();
      sicht.observe(flaeche);
    };
    start().catch((fehler: unknown) => {
      // Das Standbild bleibt stehen, der Text ist vollständig.
      console.info('Stadtmodell nicht verfügbar:', fehler);
    });
    rolle();
    addEventListener('scroll', rolle, { passive: true });
    addEventListener('resize', rolle);
    return () => {
      aktiv = false;
      removeEventListener('scroll', rolle);
      removeEventListener('resize', rolle);
      sicht.disconnect();
      regie.current?.beende();
      regie.current = null;
    };
  }, [modell, lichter, story, zaehler, gesamt]);

  useEffect(() => {
    if (letztesZiel.current === ziel) return;
    letztesZiel.current = ziel;
    regie.current?.waehle(ziel?.point ?? null, ziel?.id ?? null);
  }, [ziel]);

  const zeige = (ereignis: PointerEvent) => {
    const flaeche = leinwand.current?.getBoundingClientRect();
    if (!flaeche || (ereignis.target as Element).closest('.licht-schild')) return;
    regie.current?.zeigeAuf(ereignis.clientX - flaeche.left, ereignis.clientY - flaeche.top);
  };

  return (
    <div
      className={bereit ? 'buehne bereit' : 'buehne'}
      ref={rahmen}
      onPointerMove={zeige}
      onPointerDown={zeige}
    >
      <div className="buehne-bild">
        <canvas ref={leinwand} aria-hidden="true" />
        {schild && (
          <a
            className={`licht-schild licht-${schild.licht.stand}`}
            href={fallakte.replace('/0/', `/${schild.licht.id}/`)}
            style={{ left: schild.x, top: schild.y }}
            // Alle Anliegen stehen auch in der Liste; per Tastatur wären es hunderte Schritte.
            tabIndex={-1}
          >
            <strong>{schild.licht.titel}</strong>
            <span>
              {schild.licht.jahr}, {STAND[schild.licht.stand]}
            </span>
          </a>
        )}
        {story && <Zeitstrahl ref={strahl} story={story} process={process} />}
        <div className="buehne-fuss">
          {bereit && (
            <button
              className="buehne-pause"
              type="button"
              onClick={() => {
                regie.current?.setzeRuhe(!ruhe);
                setRuhe(!ruhe);
              }}
            >
              <Icon name={ruhe ? 'abspielen' : 'pause'} />
              <span>{ruhe ? 'Animation abspielen' : 'Animation anhalten'}</span>
            </button>
          )}
          <p className="buehne-quelle">
            3D-Modell: GeoSN (<a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a>),
            bearbeitet. <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a>
          </p>
        </div>
      </div>
      <div className="buehne-inhalt">{children}</div>
    </div>
  );
}
