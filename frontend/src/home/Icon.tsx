import { use } from 'react';
import { IconSprite } from './iconSprite';

export function Icon({ name }: { name: string }) {
  return (
    <svg className="icon" aria-hidden="true">
      <use href={`${use(IconSprite)}#${name}`} />
    </svg>
  );
}
