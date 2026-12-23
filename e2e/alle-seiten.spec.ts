import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import type { AxeResults } from 'axe-core';
import { expect, oeffne, SEITEN, test } from './seite.ts';

const AXE = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf-8');
const BREITEN = [320, 375, 430, 641, 768, 861, 989, 1101, 1280, 1600];
const REGELN = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];

for (const seite of SEITEN) {
  const name = `/${seite}`;

  test(`${name} läuft bei keiner Breite über`, async ({ page }) => {
    await oeffne(page, seite);
    for (const width of BREITEN) {
      await page.setViewportSize({ width, height: 900 });
      await expect
        .poll(
          () =>
            page.evaluate(
              () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
            ),
          { message: `${width}px`, timeout: 2000 },
        )
        .toBeLessThanOrEqual(0);
    }
  });

  for (const width of [1280, 375]) {
    test(`${name} ist barrierefrei bei ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await oeffne(page, seite);
      await page.waitForLoadState('networkidle');
      // Als Skript-Element würde die Content-Security-Policy der Seite axe blockieren.
      await page.evaluate(AXE);
      const verstoesse = await page.evaluate(async (values) => {
        const { axe } = window as unknown as {
          axe: { run: (wo: Document, was: object) => Promise<AxeResults> };
        };
        const { violations } = await axe.run(document, { runOnly: values });
        return violations.map(
          ({ id, nodes }) => `${id}: ${nodes.map(({ target }) => target.join(' ')).join(', ')}`,
        );
      }, REGELN);
      expect(verstoesse).toEqual([]);
    });
  }
}
