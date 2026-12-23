import { expect, test } from './seite.ts';

const anzahl = '[data-demo-anzahl]';

test('Startseite: Suche führt zur gefilterten Liste', async ({ page }) => {
  await page.goto('');
  await expect(page).toHaveTitle(/Bürger Portal Leipzig/);
  await page.getByRole('searchbox', { name: 'Gibt es Ihr Anliegen schon?' }).fill('Radweg');
  await page.getByRole('button', { name: 'Suchen' }).click();
  await expect(page).toHaveURL(/antraege\/\?q=Radweg/);
  await expect(page.locator(anzahl)).not.toHaveText('0');
});

test('Startseite: Vorgänge durchblättern und auf der Karte wählen', async ({ page }) => {
  await page.goto('');
  const karte = page.getByRole('article', { name: 'Laufender Vorgang' });
  const titel = karte.getByRole('heading');
  const erster = await titel.innerText();
  await karte.getByRole('button', { name: 'Nächster Vorgang' }).click();
  await expect(titel).not.toHaveText(erster);
  await expect(page.locator('.start-punkt')).not.toHaveCount(0);
  await expect(page.locator('.start-karte canvas')).toBeVisible();
  await page.locator('.start-punkt').first().press('Enter');
  await expect(titel).toHaveText(erster);
});

test('Liste: blättern, filtern, zurücksetzen', async ({ page }) => {
  await page.goto('portal/antraege/');
  const gesamt = Number(await page.locator(anzahl).innerText());
  await expect(page.locator('.antrag-card:visible')).toHaveCount(12);
  await page.getByRole('button', { name: 'Seite 2' }).click();
  await expect(page.locator('.page-btn[aria-current=page]')).toHaveText('2');
  for (const [feld, wert] of [
    ['Kategorie', 'umwelt'],
    ['Stadtbezirk', 'Mitte'],
  ] as const) {
    await page.getByRole('combobox', { name: feld }).selectOption(wert);
  }
  // Erst der Knopf lädt neu; sonst löste schon die erste Pfeiltaste in der Auswahl den Wechsel aus.
  await page.getByRole('button', { name: 'Suchen' }).click();
  expect(page.url()).toContain('kat=umwelt&bezirk=Mitte');
  const treffer = Number(await page.locator(anzahl).innerText());
  expect(treffer).toBeGreaterThan(0);
  expect(treffer).toBeLessThan(gesamt);
  await page.getByRole('searchbox').fill('gibtesnicht');
  await page.keyboard.press('Enter');
  await expect(page.getByText('Keine Anliegen gefunden')).toBeVisible();
  await page.getByRole('button', { name: 'Zurücksetzen' }).click();
  await expect(page.locator(anzahl)).toHaveText(String(gesamt));
});

test.describe('ohne JavaScript', () => {
  test.use({ javaScriptEnabled: false, reducedMotion: 'no-preference' });

  test('sind die Anliegen der Liste sichtbar', async ({ page }) => {
    await page.goto('portal/antraege/');
    await expect(page.locator('.antrag-card').first()).toHaveCSS('opacity', '1');
  });
});

test('Fallakte: Lagekarte, Nachbarschaft und Weg zur großen Karte', async ({ page }) => {
  await page.goto('portal/antraege/?status=abstimmung');
  await page.locator('.antrag-card:visible').first().click();
  await expect(page.getByRole('heading', { name: 'Stimmen Sie mit ab' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Bearbeitungsablauf' })).toBeVisible();
  await expect(page.locator('.akte-naehe a')).toHaveCount(3);
  await expect(page.locator('.kleine-karte canvas')).toBeVisible();
  const titel = await page.getByRole('heading', { level: 1 }).innerText();
  await page.getByRole('link', { name: 'Große Karte' }).click();
  await expect(page.locator('.karte-blase h2')).toHaveText(titel);
});

test('Verwaltung: zugewiesene Vorgänge und Hinweis beim Speichern', async ({ page }) => {
  await page.goto('verwaltung/portal/behoerden/');
  await expect(page.locator('.overdue-item')).not.toHaveCount(0);
  await page.locator('.zahl', { hasText: 'Mir zugewiesen' }).click();
  await expect(page.getByLabel('Zuständigkeit')).toHaveValue('me');
  await expect(page.locator(anzahl)).not.toHaveText('0');
  await page.locator('tbody tr:visible .col-title a').first().click();
  await page.getByText('Zuweisung und Frist').click();
  await page.getByRole('button', { name: 'Speichern', exact: true }).click();
  await expect(page.locator('#demo-dialog')).toBeVisible();
});

test('Ansichten: vom Bürger zurück zum Gast', async ({ page }) => {
  await page.goto('buerger/portal/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Guten Tag, Max');
  await expect(page.locator('.antrag-row-item')).not.toHaveCount(0);
  await page.locator('.nav-user-btn').click();
  await page.locator('#user-dd button').click();
  await expect(page.getByRole('link', { name: 'Registrieren' }).first()).toBeVisible();
});

test('Anmelden erklärt, dass die Demo keine Konten hat', async ({ page }) => {
  await page.goto('accounts/login/');
  await page.getByLabel('Benutzername').fill('x');
  await page.getByLabel('Passwort').fill('y');
  await page.locator('.konto-karte form button[type=submit]').click();
  await expect(page.getByRole('dialog')).toContainText('In der Demo nicht verfügbar');
});

test('Unbekannte Adresse zeigt die Fehlerseite', async ({ request }) => {
  const antwort = await request.get('gibt/es/nicht/');
  expect(antwort.status()).toBe(404);
  expect(await antwort.text()).toContain('Seite nicht gefunden');
});
