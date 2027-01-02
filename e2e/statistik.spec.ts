import { readFile } from 'node:fs/promises';
import { expect, test } from './seite.ts';

const PLANTAGE = 59;

test('Kennzahlen lassen sich aus der CSV-Datei nachrechnen', async ({ page }) => {
  await page.goto('portal/statistiken/');
  const laden = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Tabelle herunterladen (CSV)' }).click();
  const text = await readFile(await (await laden).path(), 'utf-8');
  const [kopf = '', ...zeilen] = text
    .replace(/^\uFEFF/, '')
    .trim()
    .split('\r\n');
  const spalten = kopf.split(';');
  const faelle = zeilen.map((zeile) => {
    const werte = zeile.split(';');
    const wert = (name: string) => werte[spalten.indexOf(name)] ?? '';
    return {
      bezirk: wert('Stadtbezirk'),
      ergebnis: wert('Ergebnis'),
      positiv: wert('Ergebnis').endsWith('enehmigt'),
      tage: Number(wert('Tage bis zur Entscheidung')),
      saldo: Number(wert('Stimmen dafür')) - Number(wert('Stimmen dagegen')),
    };
  });
  const entschieden = faelle.filter(({ ergebnis }) => ergebnis);
  const tage = entschieden.map((fall) => fall.tage).sort((a, b) => a - b);
  const mitte = (tage.length - 1) / 2;
  const median = ((tage[Math.floor(mitte)] ?? 0) + (tage[Math.ceil(mitte)] ?? 0)) / 2;
  const imPlan = tage.filter((wert) => wert <= PLANTAGE).length;
  const positiv = entschieden.filter((fall) => fall.positiv).length;
  const bewertbar = entschieden.filter(
    ({ ergebnis, saldo }) => saldo !== 0 && !['Vertagt', 'Weitergeleitet'].includes(ergebnis),
  );
  const gefolgt = bewertbar.filter((fall) => fall.saldo > 0 === fall.positiv).length;
  const mitteAnzahl = faelle.filter(({ bezirk }) => bezirk === 'Mitte').length;

  await expect(page.locator('.dauer-zahl strong')).toHaveText(String(Math.round(median)));
  await expect(page.locator('.dauer-text')).toContainText(`${imPlan} von ${entschieden.length}`);
  await expect(page.locator('.tafel-aussage').first()).toContainText(
    `${positiv} von ${entschieden.length}`,
  );
  await expect(page.locator('.votum')).toContainText(`${gefolgt} von ${bewertbar.length}`);
  await expect(page.getByRole('link', { name: `Mitte ${mitteAnzahl} ` })).toBeVisible();
});

test('Diagramme zeigen ihre Werte mit Maus und Pfeiltasten', async ({ page }) => {
  await page.goto('portal/statistiken/');
  await page.locator('.dauer-bild [data-tipp]').nth(3).hover();
  await expect(page.locator('.tipp')).toContainText('Entscheidung');
  await page.locator('.dauer-bild [data-diagramm]').focus();
  await page.keyboard.press('End');
  await expect(page.locator('p.sr-only[role=status]')).toContainText('Tage:');
  await page.locator('.bezirk').first().hover();
  await expect(page.locator('.tipp')).toContainText('Stadtbezirk');
});

test('Säulen eines Jahres stehen nebeneinander', async ({ page }) => {
  await page.goto('portal/statistiken/');
  const gruppen = page.locator('.marke', { has: page.locator('.saeule-rechts') });
  // Auch am Jahresanfang müssen die SVG-Positionen leerer Säulen eindeutig sein.
  for (const gruppe of await gruppen.all()) {
    const links = gruppe.locator('.saeule-links');
    const rechts = gruppe.locator('.saeule-rechts');
    const x = parseFloat((await links.getAttribute('x')) ?? '');
    const breite = parseFloat((await links.getAttribute('width')) ?? '');
    const xRechts = parseFloat((await rechts.getAttribute('x')) ?? '');
    expect(breite).toBeGreaterThan(0);
    expect(x + breite).toBeLessThan(xRechts);
  }
  // Ein SVG-Rechteck mit Höhe null wird nicht gerendert. Die visuelle Prüfung
  // verwendet ein Jahr mit zwei tatsächlich sichtbaren Säulen.
  const jahr = gruppen
    .filter({ has: page.locator('.saeule-links:not([height="0.00%"])') })
    .filter({ has: page.locator('.saeule-rechts:not([height="0.00%"])') })
    .last();
  const links = await jahr.locator('.saeule-links').boundingBox();
  const rechts = await jahr.locator('.saeule-rechts').boundingBox();
  if (!links || !rechts) throw new Error('Säulen fehlen');
  expect(links.x + links.width).toBeLessThan(rechts.x);
});

test('Themen und Bezirke führen zu den passenden Anliegen', async ({ page }) => {
  await page.goto('portal/statistiken/');
  const thema = page.locator('.thema', { hasText: 'Umwelt / Natur' });
  const anzahl = parseInt(await thema.locator('.thema-anzahl').innerText());
  await thema.getByRole('link').click();
  await expect(page.locator('[data-demo-anzahl]')).toHaveText(String(anzahl));
  await page.goBack();
  await page.locator('.bezirksliste a').first().click();
  await expect(page.getByRole('combobox', { name: 'Stadtbezirk' })).not.toHaveValue('');
});

test.describe('ohne JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  test('sind die Diagramme vollständig', async ({ page }) => {
    await page.goto('portal/statistiken/');
    const hoehen = await page.locator('.klasse').count();
    expect(hoehen).toBeGreaterThan(4);
    await expect(page.locator('.bezirk')).toHaveCount(10);
  });
});
