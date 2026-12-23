import { expect, test } from './seite.ts';

test.describe('Kartenseite', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('portal/karte/');
    await expect(page.locator('.kartenseite.bereit')).toBeVisible();
  });

  const eintraege = '.karte-liste button';
  const stand = (name: string) => `.karte-stand button[value=${name}]`;

  test('zeichnet Kacheln aus dem eigenen Paket', async ({ page }) => {
    const farben = await page.waitForFunction(() => {
      const flaeche = document.querySelector<HTMLCanvasElement>('.karte-flaeche canvas');
      const bild = flaeche?.getContext('2d')?.getImageData(0, 0, flaeche.width, flaeche.height);
      if (!bild) return 0;
      const werte = new Set<number>();
      for (let i = 0; i < bild.data.length; i += 400) {
        werte.add(((bild.data[i] ?? 0) << 8) | (bild.data[i + 2] ?? 0));
      }
      return werte.size > 40 ? werte.size : 0;
    });
    expect(await farben.jsonValue()).toBeGreaterThan(40);
    await expect(page.locator('.ol-attribution')).toContainText('OpenStreetMap');
  });

  test('filtert nach Stand, Thema und Text', async ({ page }) => {
    const abstimmungen = Number(await page.locator(`${stand('abstimmung')} b`).innerText());
    await page.locator(stand('abstimmung')).click();
    await expect(page.locator(eintraege)).toHaveCount(abstimmungen);
    expect(page.url()).toContain('stand=abstimmung');
    await page.locator(stand('abstimmung')).click();
    await page.getByRole('combobox', { name: 'Thema' }).selectOption('umwelt');
    await page.getByRole('searchbox').fill('neue straßenbäume');
    for (const text of await page.locator(`${eintraege} strong`).allInnerTexts()) {
      expect(text).toMatch(/Neue Straßenbäume/);
    }
    await page.getByRole('searchbox').fill('gibtesnicht');
    await expect(page.locator('.karte-rest')).toHaveText('Kein Anliegen passt zu diesen Filtern.');
  });

  test('öffnet ein Anliegen aus der Liste und merkt es sich in der Adresse', async ({ page }) => {
    const erster = page.locator(eintraege).first();
    const titel = await erster.locator('strong').innerText();
    await erster.click();
    const blase = page.locator('.karte-blase');
    await expect(blase.getByRole('heading')).toHaveText(titel);
    await expect(blase).toBeFocused();
    await page.reload();
    await expect(blase.getByRole('heading')).toHaveText(titel);
    await blase.getByRole('link', { name: titel }).click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(titel);
  });

  test('schließt die Auswahl mit Escape und gibt den Fokus zurück', async ({ page }) => {
    const erster = page.locator(eintraege).first();
    const nummer = (await erster.getAttribute('data-id')) ?? '';
    await erster.press('Enter');
    await expect(page.locator('.karte-blase')).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(page.locator('.karte-blase')).toBeHidden();
    await expect(page.locator(`${eintraege}[data-id="${nummer}"]`)).toBeFocused();
  });

  test('wählt einen Stadtbezirk auf der Karte', async ({ page }) => {
    await page.getByRole('button', { name: 'Stadtbezirke' }).click();
    const flaeche = page.locator('.karte-flaeche');
    const { width = 0, height = 0 } = (await flaeche.boundingBox()) ?? {};
    await flaeche.click({ position: { x: width / 2, y: height / 2 } });
    await expect(page.getByRole('combobox', { name: 'Stadtbezirk' })).toHaveValue('Mitte');
    await expect(page.getByRole('button', { name: 'Anliegen', exact: true })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    for (const text of await page.locator(`${eintraege} small`).allInnerTexts()) {
      expect(text).toContain('Mitte');
    }
  });

  test('spielt die Jahre ab', async ({ page }) => {
    const gesamt = await page.locator('.zeit-titel').innerText();
    await page.getByRole('button', { name: 'Entwicklung abspielen' }).click();
    await expect(page.locator('.zeit-titel')).not.toHaveText(gesamt);
    await page.getByRole('button', { name: 'Anhalten' }).click();
    await page.getByRole('button', { name: 'Alle Jahre' }).click();
    await expect(page.locator('.zeit-titel')).toHaveText(gesamt);
  });
});

for (const [lage, viewport] of [
  ['hochkant', { width: 375, height: 750 }],
  ['quer', { width: 740, height: 360 }],
] as const) {
  test.describe(`auf dem Handy ${lage}`, () => {
    test.use({ viewport });

    test('zeigt ein Anliegen aus der Liste auf der Karte', async ({ page }) => {
      await page.goto('portal/karte/');
      await expect(page.locator('.kartenseite.bereit')).toBeVisible();
      const eintrag = page.locator('.karte-liste button').nth(8);
      const nummer = (await eintrag.getAttribute('data-id')) ?? '';
      await eintrag.click();
      await expect(page.locator('.karte-blase h2')).toBeInViewport({ ratio: 1 });
      await expect(page.locator('.karte-zu')).toBeInViewport({ ratio: 1 });
      await page.locator('.karte-zu').click();
      const wieder = page.locator(`.karte-liste button[data-id="${nummer}"]`);
      await expect(wieder).toBeFocused();
      await expect(wieder).toBeInViewport();
    });
  });
}

test('findet auch Wörter, die nur in der Beschreibung stehen', async ({ page }) => {
  await page.goto('portal/karte/');
  await expect(page.locator('.kartenseite.bereit')).toBeVisible();
  const [liste, texte] = await page.evaluate(async () => {
    const hole = async (name: string) => (await (await fetch(name)).json()) as unknown;
    return [await hole('anliegen.json'), await hole('texte.json')];
  });
  const { anliegen } = liste as { anliegen: { id: number; titel: string; ort: string }[] };
  const beschreibungen = (texte as { texte: Record<string, string> }).texte;
  const fall = anliegen[0];
  const wort = (beschreibungen[fall?.id ?? 0] ?? '')
    .split(/[^\p{L}]+/u)
    .find((w) => w.length > 6 && !`${fall?.titel} ${fall?.ort}`.includes(w));
  if (!fall || !wort) throw new Error('Kein passendes Wort in der Beschreibung');
  await page.getByRole('searchbox').fill(wort);
  await expect(page.locator(`.karte-liste button[data-id="${fall.id}"]`)).toBeVisible();
});

test('Eingaben während des Ladens bleiben erhalten', async ({ page }) => {
  const freigabe = Promise.withResolvers<undefined>();
  await page.route('**/anliegen.json', async (route) => {
    await freigabe.promise;
    await route.continue();
  });
  await page.goto('portal/karte/');
  await page.getByRole('searchbox').fill('gibtesnicht');
  freigabe.resolve(undefined);
  await expect(page.locator('.karte-rest')).toHaveText('Kein Anliegen passt zu diesen Filtern.');
  await expect(page.getByRole('searchbox')).toHaveValue('gibtesnicht');
});

test('Anliegen am selben Ort lassen sich einzeln öffnen', async ({ page }) => {
  // Alle Anliegen auf einen Punkt legen; das trennt auch die größte Zoomstufe nicht.
  await page.route('**/anliegen.json', async (route) => {
    const daten = (await (await route.fetch()).json()) as { anliegen: { punkt: number[] }[] };
    const anliegen = daten.anliegen
      .slice(0, 3)
      .map((fall) => ({ ...fall, punkt: [12.3747, 51.3404] }));
    await route.fulfill({ json: { anliegen } });
  });
  await page.goto('portal/karte/');
  await expect(page.locator('.kartenseite.bereit')).toBeVisible();
  await page.locator('.karte-liste button').first().click();
  await page.keyboard.press('Escape');
  await page.waitForTimeout(700);
  const flaeche = page.locator('.karte-flaeche');
  const { width = 0, height = 0 } = (await flaeche.boundingBox()) ?? {};
  await flaeche.click({ position: { x: width / 2, y: height / 2 + 100 } });
  const blase = page.locator('.karte-blase');
  await expect(blase.getByRole('heading')).toHaveText('3 Anliegen an diesem Ort');
  const zweites = blase.getByRole('button').nth(2);
  const titel = await zweites.locator('strong').innerText();
  await zweites.click();
  await expect(blase.getByRole('heading')).toHaveText(titel);
});

test('zeigt den eigenen Standort nur auf Wunsch', async ({ page, context }) => {
  await context.grantPermissions(['geolocation']);
  await context.setGeolocation({ longitude: 13.4, latitude: 52.52 });
  await page.goto('portal/karte/');
  await page.getByRole('button', { name: 'Mein Standort' }).click();
  await expect(page.getByText('Ihr Standort liegt außerhalb von Leipzig.')).toBeVisible();
  await context.setGeolocation({ longitude: 12.3747, latitude: 51.3404 });
  await page.getByRole('button', { name: 'Mein Standort' }).click();
  await expect(page.locator('.karte-ergebnis')).toContainText('im Ausschnitt');
});

test('Formular: Klick setzt den Ort und schlägt die Straße vor', async ({ page }) => {
  await page.goto('buerger/portal/antraege/neu/');
  await expect(page.locator('.ortswahl.bereit')).toBeVisible();
  const karte = page.locator('.ortswahl-karte');
  await karte.scrollIntoViewIfNeeded();
  await karte.click();
  await expect(page.locator('.ortswahl-text')).toContainText('Markiert im Stadtbezirk');
  await expect(page.locator('#id_breitengrad')).toHaveValue(/^51\.\d{6}$/);
  // Der erste Klick kommt aus der Gesamtansicht; die Karte zoomt heran und findet die Straße.
  const ort = page.getByLabel('Ort oder Adresse');
  await expect(ort).toHaveValue(/\S/);
  await ort.fill('Eigene Angabe');
  await karte.click({ position: { x: 200, y: 150 } });
  await expect(ort).toHaveValue('Eigene Angabe');
  await page.getByRole('button', { name: 'Markierung entfernen' }).click();
  await expect(page.locator('#id_breitengrad')).toHaveValue('');
});
