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
  await karte.getByRole('button', { name: 'Vorheriger Vorgang' }).click();
  await expect(titel).toHaveText(erster);
});

test('Startseite: Der Weg eines Anliegens führt durch alle Schritte zur Akte', async ({ page }) => {
  await page.goto('');
  const kapitel = page.locator('.kapitel');
  await expect(kapitel).toHaveCount(8);
  await kapitel.nth(3).scrollIntoViewIfNeeded();
  await expect(kapitel.nth(3)).toContainText('Bürgerbeteiligung');
  const titel = await kapitel.first().getByRole('heading').innerText();
  await page.getByRole('link', { name: 'Die ganze Akte' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(titel);
  await expect(page.locator('.ablauf-abgeschlossen')).toHaveCount(7);
});

for (const [breite, hoehe] of [
  [390, 844],
  [1100, 875],
  [1660, 848],
] as const) {
  test(`Startseite: Die Stadt verdeckt bei ${breite} px nichts darunter`, async ({ page }) => {
    await page.setViewportSize({ width: breite, height: hoehe });
    await page.goto('');
    const bild = page.locator('.buehne-bild');
    const unterkante = (e: Element) => e.getBoundingClientRect().bottom;
    // Solange die Bühne läuft, füllt die Stadt das Fenster.
    await page
      .locator('.kapitel')
      .nth(3)
      .evaluate((e) => {
        e.scrollIntoView({ block: 'center', behavior: 'instant' });
      });
    expect(await bild.evaluate(unterkante)).toBeCloseTo(hoehe, 0);
    for (const abschnitt of ['#aktuelles', '.start-mitmachen']) {
      await page.locator(abschnitt).evaluate((e) => {
        e.scrollIntoView({ block: 'end', behavior: 'instant' });
      });
      const ende = await page.locator('.buehne').evaluate(unterkante);
      expect(await bild.evaluate(unterkante)).toBeLessThanOrEqual(ende + 1);
    }
    await page.getByRole('link', { name: 'Als Bürger/in registrieren' }).click();
    await expect(page).toHaveURL(/registrieren\/buerger/);
  });
}

test('Startseite: Die 3D-Stadt zeichnet jedes Kapitel', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Nur Chromium zeichnet hier ohne Grafikkarte.');
  // Ohne Grafikkarte zeigt die Seite sonst das Standbild; hier soll die Software zeichnen.
  await page.addInitScript(() => {
    const { prototype } = HTMLCanvasElement;
    const original = Reflect.get(prototype, 'getContext') as () => unknown;
    Reflect.set(prototype, 'getContext', function (this: HTMLCanvasElement, art: string) {
      const angaben = { antialias: false, preserveDrawingBuffer: true };
      return Reflect.apply(original, this, [art, angaben]) as unknown;
    });
    const auskunft = Reflect.get(WebGL2RenderingContext.prototype, 'getParameter') as () => unknown;
    Reflect.set(
      WebGL2RenderingContext.prototype,
      'getParameter',
      function (this: unknown, nr: number) {
        const istName = [0x9246, WebGL2RenderingContext.RENDERER].includes(nr);
        return istName ? 'Prüfkarte' : (Reflect.apply(auskunft, this, [nr]) as unknown);
      },
    );
  });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.setViewportSize({ width: 480, height: 640 });
  await page.goto('');
  await expect(page.locator('.buehne.bereit')).toBeVisible({ timeout: 45_000 });
  await expect(page.getByRole('button', { name: 'Animation abspielen' })).toBeVisible();
  const helligkeit = () =>
    page.locator('.buehne-bild canvas').evaluate((leinwand: HTMLCanvasElement) => {
      const flaeche = new OffscreenCanvas(32, 32).getContext('2d');
      flaeche?.drawImage(leinwand, 0, 0, 32, 32);
      const punkte = [...(flaeche?.getImageData(0, 0, 32, 32).data ?? [])];
      const farben = punkte.filter((_, i) => i % 4 !== 3);
      return farben.reduce((summe, wert) => summe + wert, 0) / farben.length;
    });
  for (const kapitel of [0, 1, 4, 8]) {
    await page.locator(`[data-kapitel="${kapitel}"]`).evaluate((e) => {
      e.scrollIntoView({ block: 'center', behavior: 'instant' });
    });
    // Weder schwarz noch überstrahlt
    await expect.poll(helligkeit, { timeout: 20_000 }).toBeGreaterThan(8);
    expect(await helligkeit()).toBeLessThan(150);
  }
});

test('Seitenwechsel: Der Titel wandert in die Fallakte', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Andere Browser wechseln teils noch ohne Übergang.');
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.addInitScript(() => {
    window.addEventListener('pagereveal', ({ viewTransition }) => {
      void viewTransition?.ready.then(() => {
        const teile = document.getAnimations().map(({ effect }) => effect as KeyframeEffect);
        document.documentElement.dataset.wandert = String(
          teile.some(({ pseudoElement }) => pseudoElement === '::view-transition-group(titel)'),
        );
      });
    });
  });
  await page.goto('portal/antraege/');
  await page.locator('.antrag-card:visible').first().click();
  await expect(page.locator('html')).toHaveAttribute('data-wandert', 'true');
});

test('Schnellsuche: per Tastatur von jeder Seite zum Anliegen', async ({ page }) => {
  await page.goto('portal/statistiken/');
  await page.keyboard.press('Control+k');
  const feld = page.getByRole('searchbox', { name: 'Seiten und Anliegen suchen' });
  await expect(feld).toBeFocused();
  await expect(page.getByText('Hier können Sie gerade abstimmen')).toBeVisible();
  await feld.fill('radweg');
  const erster = page.locator('.schnell-treffer a').first();
  await expect(erster).toContainText(/radweg/i);
  const titel = await erster.locator('strong').innerText();
  await page.keyboard.press('ArrowDown');
  await expect(erster).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(titel);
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
