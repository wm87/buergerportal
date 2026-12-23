import { zaehle } from './daten';
import type { Anliegen } from './daten';
import { el, symbol, zahl } from './dom';

export const TAKT = 850;
/** So viele Jahre stehen einzeln da. Alles davor fasst „früher“ zusammen, sonst wird es eng. */
export const EINZELNE_JAHRE = 10;

/**
 * Säulen je Jahr zum Anklicken. „Abspielen“ lässt die Anliegen Jahr für Jahr auf der Karte
 * erscheinen; der Zeitraum wächst dabei bis heute. Ältere Jahre sind dabei von Anfang an zu sehen.
 */
export function zeitleiste(
  ziel: HTMLElement,
  sprite: string,
  anliegen: Anliegen[],
  beiWechsel: (von: number, bis: number) => void,
) {
  let jeJahr = zaehle(anliegen, ({ jahr }) => jahr);
  const erstes = Math.min(...jeJahr.keys());
  const letztes = Math.max(...jeJahr.keys());
  const erstesEinzelne = Math.max(erstes, letztes - EINZELNE_JAHRE + 1);
  const abschnitte = [
    ...(erstes < erstesEinzelne ? [{ von: erstes, bis: erstesEinzelne - 1 }] : []),
    ...Array.from({ length: letztes - erstesEinzelne + 1 }, (_, stelle) => {
      const jahr = erstesEinzelne + stelle;
      return { von: jahr, bis: jahr };
    }),
  ];
  // „Früher“ umfasst beliebig viele Jahre und zählt nicht mit, es würde alle Säulen kleindrücken.
  const hoechste = Math.max(
    ...[...jeJahr].filter(([jahr]) => jahr >= erstesEinzelne).map(([, anzahl]) => anzahl),
  );
  let uhr: ReturnType<typeof setInterval> | undefined;

  const titel = el('p', { class: 'zeit-titel' });
  const spielen = el('button', { class: 'zeit-spielen', type: 'button' });
  const alle = el('button', { class: 'zeit-alle', type: 'button' }, 'Alle Jahre');
  const saeulen = abschnitte.map(({ von, bis }) => {
    const frueher = bis < erstesEinzelne;
    const balken = el('i', { 'aria-hidden': 'true' });
    const knopf = el(
      'button',
      { type: 'button', class: frueher ? 'zeit-frueher' : '' },
      el('span', { class: 'zeit-saeule' }, balken),
      el('span', { class: 'zeit-jahr', 'aria-hidden': 'true' }, frueher ? 'früher' : String(von)),
    );
    knopf.addEventListener('click', () => {
      halteAn();
      if (zeitraum.von === von && zeitraum.bis === bis) setze(erstes, letztes);
      else setze(von, bis);
    });
    return { von, bis, frueher, balken, knopf };
  });
  let zeitraum = { von: erstes, bis: letztes };

  const zeitspanne = (von: number, bis: number) =>
    von === bis ? String(von) : `${von} bis ${bis}`;
  const summe = (von: number, bis: number) =>
    [...jeJahr].reduce((wert, [jahr, n]) => (jahr >= von && jahr <= bis ? wert + n : wert), 0);

  /** Säulen und Summe folgen den übrigen Filtern der Karte. */
  function zeichne() {
    for (const { von, bis, frueher, balken, knopf } of saeulen) {
      const anzahl = summe(von, bis);
      if (frueher) balken.textContent = zahl(anzahl);
      else balken.style.height = `${anzahl ? Math.max(8, (anzahl / hoechste) * 100) : 0}%`;
      knopf.setAttribute('aria-label', `${zeitspanne(von, bis)}: ${zahl(anzahl)} Anliegen`);
    }
    const { von, bis } = zeitraum;
    titel.replaceChildren(el('b', {}, zeitspanne(von, bis)), ` ${zahl(summe(von, bis))} Anliegen`);
  }

  function setze(von: number, bis: number) {
    const ganz = von === erstes && bis === letztes;
    zeitraum = { von, bis };
    for (const { von: beginn, bis: ende, knopf } of saeulen) {
      const drin = beginn >= von && ende <= bis;
      knopf.classList.toggle('blass', !drin);
      knopf.setAttribute('aria-pressed', String(!ganz && drin));
    }
    alle.hidden = ganz;
    zeichne();
    beiWechsel(von, bis);
  }

  function zeigeKnopf() {
    const laeuft = uhr !== undefined;
    const name = laeuft ? 'Anhalten' : 'Entwicklung abspielen';
    spielen.replaceChildren(symbol(sprite, laeuft ? 'pause' : 'abspielen'));
    spielen.setAttribute('aria-label', name);
    spielen.title = name;
  }

  function halteAn() {
    clearInterval(uhr);
    uhr = undefined;
    zeigeKnopf();
  }

  spielen.addEventListener('click', () => {
    if (uhr !== undefined) {
      halteAn();
      return;
    }
    const enden = abschnitte.map(({ bis }) => bis).values();
    setze(erstes, enden.next().value ?? letztes);
    uhr = setInterval(() => {
      const bis = enden.next().value ?? letztes;
      setze(erstes, bis);
      if (bis >= letztes) halteAn();
    }, TAKT);
    zeigeKnopf();
  });
  alle.addEventListener('click', () => {
    halteAn();
    setze(erstes, letztes);
    spielen.focus();
  });

  zeigeKnopf();
  ziel.replaceChildren(
    spielen,
    el('div', { class: 'zeit-kopf' }, titel, alle),
    el('div', { class: 'zeit-jahre' }, ...saeulen.map(({ knopf }) => knopf)),
  );
  ziel.hidden = false;
  setze(erstes, letztes);

  return {
    zeige(gefiltert: Anliegen[]) {
      jeJahr = zaehle(gefiltert, ({ jahr }) => jahr);
      zeichne();
    },
  };
}
