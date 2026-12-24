/**
 * Welcher Abschnitt gerade in der Bildmitte steht: 0 für den ersten, 1,5 heißt genau zwischen dem
 * zweiten und dem dritten.
 */
export function standImBild(abschnitte: Element[], fensterhoehe: number): number {
  const mitten = abschnitte.map((abschnitt) => {
    const { top, height } = abschnitt.getBoundingClientRect();
    return top + height / 2 - fensterhoehe / 2;
  });
  const naechster = mitten.findIndex((mitte) => mitte > 0);
  if (naechster === 0 || mitten.length === 0) return 0;
  if (naechster === -1) return mitten.length - 1;
  const [vorher = 0, danach = 1] = [mitten[naechster - 1], mitten[naechster]];
  return naechster - 1 + -vorher / (danach - vorher);
}
