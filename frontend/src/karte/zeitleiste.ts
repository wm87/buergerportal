import { zaehle } from './daten';
import type { Anliegen } from './daten';
import { el, symbol, zahl } from './dom';

export const TAKT = 850;

/**
 * Säulen je Jahr zum Anklicken. „Abspielen“ lässt die Anliegen Jahr für Jahr auf der Karte
 * erscheinen; der Zeitraum wächst dabei vom ersten Jahr bis heute.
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
  const hoechste = Math.max(...jeJahr.values());
  let uhr: ReturnType<typeof setInterval> | undefined;
  let einzeln: number | null = null;

  const titel = el('p', { class: 'zeit-titel' });
  const spielen = el('button', { class: 'zeit-spielen', type: 'button' });
  const alle = el('button', { class: 'zeit-alle', type: 'button' }, 'Alle Jahre');
  const saeulen = Array.from({ length: letztes - erstes + 1 }, (_, stelle) => {
    const jahr = erstes + stelle;
    const balken = el('i', { 'aria-hidden': 'true' });
    const knopf = el(
      'button',
      { type: 'button' },
      el('span', { class: 'zeit-saeule' }, balken),
      el('span', { class: 'zeit-jahr', 'aria-hidden': 'true' }, String(jahr)),
    );
    knopf.addEventListener('click', () => {
      halteAn();
      if (einzeln === jahr) setze(erstes, letztes);
      else setze(jahr, jahr);
    });
    return { jahr, balken, knopf };
  });
  let zeitraum = { von: erstes, bis: letztes };

  /** Säulen und Summe folgen den übrigen Filtern der Karte. */
  function zeichne() {
    const { von, bis } = zeitraum;
    let summe = 0;
    for (const { jahr, balken, knopf } of saeulen) {
      const anzahl = jeJahr.get(jahr) ?? 0;
      if (jahr >= von && jahr <= bis) summe += anzahl;
      balken.style.height = `${anzahl ? Math.max(8, (anzahl / hoechste) * 100) : 0}%`;
      knopf.setAttribute('aria-label', `${jahr}: ${anzahl} Anliegen`);
    }
    const text = von === bis ? String(von) : `${von} bis ${bis}`;
    titel.replaceChildren(el('b', {}, text), ` ${zahl(summe)} Anliegen`);
  }

  function setze(von: number, bis: number) {
    einzeln = von === bis ? von : null;
    const ganz = von === erstes && bis === letztes;
    zeitraum = { von, bis };
    for (const { jahr, knopf } of saeulen) {
      const drin = jahr >= von && jahr <= bis;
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
    let jahr = erstes;
    setze(erstes, jahr);
    uhr = setInterval(() => {
      jahr += 1;
      setze(erstes, jahr);
      if (jahr >= letztes) halteAn();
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
