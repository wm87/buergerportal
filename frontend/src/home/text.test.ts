import { expect, it } from 'vitest';
import { kuerze } from './text';

it('lässt kurze Texte unverändert', () => {
  expect(kuerze('Radweg', 6)).toBe('Radweg');
});

it('kürzt auf die gewünschte Länge einschließlich Auslassungszeichen', () => {
  expect(kuerze('Schlagloch', 5)).toBe('Schl…');
});

it('zerschneidet keine zusammengesetzten Emojis', () => {
  expect(kuerze('👨‍👩‍👧 Familie', 3)).toBe('👨‍👩‍👧 …');
});
