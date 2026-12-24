import { test as basis, expect } from '@playwright/test';
import type { Page } from '@playwright/test';

/** Lässt jeden Test scheitern, der Konsolenfehler oder Anfragen an fremde Server auslöst. */
export const test = basis.extend<{ sauber: undefined }>({
  sauber: [
    async ({ page, baseURL }, use) => {
      const meldungen: string[] = [];
      page.on('pageerror', (fehler) => meldungen.push(fehler.message));
      page.on('console', (eintrag) => {
        if (eintrag.type() === 'error') meldungen.push(eintrag.text());
      });
      page.on('request', (anfrage) => {
        const adresse = new URL(anfrage.url());
        const eigene = new URL(baseURL ?? '').host;
        if (adresse.protocol.startsWith('http') && adresse.host !== eigene) {
          meldungen.push(`Fremder Server: ${anfrage.url()}`);
        }
      });
      await use(undefined);
      expect(meldungen).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };

/** Alle Seitentypen der Demo. Eine Liste mit „→ Fallakte“ steht für ihr erstes Anliegen. */
export const SEITEN = [
  '',
  'portal/antraege/',
  'portal/antraege/?status=abstimmung → Fallakte',
  'portal/antraege/?status=abgelehnt → Fallakte',
  'portal/karte/',
  'portal/statistiken/',
  'accounts/login/',
  'accounts/passwort/vergessen/',
  'accounts/registrieren/buerger/',
  'accounts/registrieren/amtstraeger/',
  'datenschutz/',
  'buerger/portal/',
  'buerger/portal/nachrichten/',
  'buerger/portal/antraege/neu/',
  'buerger/accounts/profil/',
  'buerger/accounts/email/',
  'verwaltung/portal/behoerden/',
  'verwaltung/portal/antraege/?status=abstimmung → Fallakte',
];

export async function oeffne(page: Page, seite: string) {
  const [adresse = '', fallakte] = seite.split(' → ');
  await page.goto(adresse);
  if (!fallakte) return;
  const ziel = await page.locator('.antrag-card:visible').first().getAttribute('href');
  await page.goto(ziel ?? '');
}
