import { use, useEffect, useRef } from 'react';
import type { Startkarte } from '../karte/start';
import { IconSprite } from './iconSprite';
import type { RunningCase } from './types';

interface Props {
  cases: RunningCase[];
  selected: number;
  tiles: string;
  onSelect: (id: number) => void;
}

/** Karte hinter dem Einstieg. Sie lädt erst nach dem ersten Bild, damit der Text nicht wartet. */
export function HeroMap({ cases, selected, tiles, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<Startkarte>(null);
  const latest = useRef({ selected, onSelect });
  const sprite = use(IconSprite);

  useEffect(() => {
    latest.current = { selected, onSelect };
    map.current?.waehle(selected);
  }, [selected, onSelect]);

  useEffect(() => {
    let active = true;
    const points = cases.flatMap(({ id, title, icon, point, voting }) =>
      point ? [{ id, title, icon, point, voting: voting !== null }] : [],
    );
    const start = async () => {
      const { starteStartkarte } = await import('../karte/start');
      if (!active || !container.current) return;
      map.current = starteStartkarte(
        container.current,
        { kacheln: tiles, symbole: sprite },
        points,
        (id) => {
          latest.current.onSelect(id);
        },
      );
      map.current.waehle(latest.current.selected);
      container.current.classList.add('bereit');
    };
    start().catch((error: unknown) => {
      console.error(error);
    });
    return () => {
      active = false;
      map.current?.beende();
      map.current = null;
    };
  }, [cases, tiles, sprite]);

  return <div className="start-karte" ref={container} />;
}
