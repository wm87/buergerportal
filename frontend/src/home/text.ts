const segmente = new Intl.Segmenter('de', { granularity: 'grapheme' });

/** Kürzt auf sichtbare Zeichen, ohne Emojis oder Umlaute zu zerschneiden. */
export function kuerze(text: string, laenge: number): string {
  const zeichen = Array.from(segmente.segment(text), ({ segment }) => segment);
  return zeichen.length > laenge ? `${zeichen.slice(0, laenge - 1).join('')}…` : text;
}
