import { defineConfig } from '@playwright/test';

const ORDNER = process.env.DEMO_ORDNER ?? 'demo';
const PORT = process.env.E2E_PORT ?? '4173';
// Ohne Angabe laufen die Tests gegen den Export auf der Platte, sonst gegen eine laufende Seite.
const ADRESSE = process.env.E2E_URL;

export default defineConfig({
  testDir: 'e2e',
  outputDir: 'e2e/ergebnisse',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  timeout: 30_000,
  reporter: process.env.CI ? [['github'], ['list']] : 'list',
  use: {
    baseURL: ADRESSE ?? `http://127.0.0.1:${PORT}/buergerportal/`,
    locale: 'de-DE',
    timezoneId: 'Europe/Berlin',
    reducedMotion: 'reduce',
    trace: 'retain-on-failure',
  },
  projects: [
    // Nutzt den installierten Browser statt eines eigenen Downloads.
    { name: 'chrome', use: { channel: process.env.E2E_BROWSER ?? 'chrome' } },
    // Firefox und die Engine von Safari brauchen „npx playwright install firefox webkit“.
    // Die Barrierefreiheit hängt nicht vom Browser ab und wird nur einmal geprüft.
    ...(process.env.E2E_ALLE === 'true'
      ? (['firefox', 'webkit'] as const).map((browserName) => ({
          name: browserName,
          use: { browserName },
          grepInvert: /barrierefrei/,
        }))
      : []),
  ],
  ...(ADRESSE
    ? {}
    : {
        webServer: {
          command: `node e2e/server.ts "${ORDNER}" ${PORT}`,
          url: `http://127.0.0.1:${PORT}/buergerportal/`,
          reuseExistingServer: !process.env.CI,
        },
      }),
});
