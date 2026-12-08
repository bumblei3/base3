const { test, expect } = require('@playwright/test');

// Das Mobil-Menü war die einzige Interaktion der Seite ohne Test — und ohne
// Escape und ohne zustandsgemäße Beschriftung. Beides hier festgehalten.
test.describe('Mobil-Menü', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/base3/');
    await page.waitForTimeout(250);
  });

  test('geschlossen: Knopf sichtbar, Menü nicht', async ({ page }) => {
    const menue = page.locator('.nav-links');
    await expect(menue).toBeHidden();
    await expect(page.locator('.nav-toggle')).toBeVisible();
    await expect(page.locator('.nav-toggle')).toHaveAttribute('aria-expanded', 'false');
    await expect(page.locator('.nav-toggle')).toHaveAttribute('aria-label', 'Menü öffnen');
    // Der Knopf muss das Panel ansprechen, das er schaltet — nicht nur
    // aria-expanded mitgeben.
    const ziel = await page.locator('.nav-toggle').getAttribute('aria-controls');
    expect(ziel).toBeTruthy();
    await expect(page.locator(`#${ziel}`)).toHaveClass(/nav-links/);
  });

  test('Klick öffnet und beschriftet um', async ({ page }) => {
    const schalter = page.locator('.nav-toggle');
    await schalter.click();
    await expect(page.locator('.nav-links')).toBeVisible();
    await expect(schalter).toHaveAttribute('aria-expanded', 'true');
    await expect(schalter).toHaveAttribute('aria-label', 'Menü schließen');
    // geschlossen
    await schalter.click();
    await expect(page.locator('.nav-links')).toBeHidden();
    await expect(schalter).toHaveAttribute('aria-expanded', 'false');
    await expect(schalter).toHaveAttribute('aria-label', 'Menü öffnen');
  });

  test('offene Menü-Einträge sind volle Touch-Ziele (44px)', async ({ page }) => {
    await page.locator('.nav-toggle').click();
    await expect(page.locator('.nav-links')).toBeVisible();
    for (const link of await page.locator('.nav-links a').all()) {
      const box = await link.boundingBox();
      expect(box.height).toBeGreaterThanOrEqual(44);
    }
  });

  test('Menü-Knopf ist ein volles Touch-Ziel (44px)', async ({ page }) => {
    // type="button" explizit: Ohne Attribut wäre der Default "submit" —
    // folgenlos außerhalb eines Formulars, aber eine Markup-Änderung
    // könnte ihn versehentlich zum Submit machen.
    await expect(page.locator('.nav-toggle')).toHaveAttribute('type', 'button');
    const box = await page.locator('.nav-toggle').boundingBox();
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.height).toBeGreaterThanOrEqual(44);
  });

  test('Escape schließt wieder', async ({ page }) => {
    const schalter = page.locator('.nav-toggle');
    await schalter.click();
    await expect(page.locator('.nav-links')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.locator('.nav-links')).toBeHidden();
    await expect(schalter).toHaveAttribute('aria-expanded', 'false');
  });

  test('Escape ohne geöffnetem Menü schlägt fehl', async ({ page }) => {
    await page.keyboard.press('Escape');
    await expect(page.locator('.nav-links')).toBeHidden();
  });

  test('Escape vom Menü-Link gibt den Fokus an den Knopf zurück', async ({ page }) => {
    // Stand der Fokus auf einem Link, fällt er beim Ausblenden sonst auf
    // <body> — der Tastaturnutzer stünde am Seitenanfang (gemessen).
    const schalter = page.locator('.nav-toggle');
    await schalter.click();
    await page.locator('.nav-links li:nth-child(2) a').focus();
    await page.keyboard.press('Escape');
    await expect(page.locator('.nav-links')).toBeHidden();
    await expect(schalter).toBeFocused();
    await expect(schalter).toHaveAttribute('aria-expanded', 'false');
  });

  test('Klick außerhalb der Kopfleiste schließt', async ({ page }) => {
    const schalter = page.locator('.nav-toggle');
    await schalter.click();
    await expect(page.locator('.nav-links')).toBeVisible();
    await page.locator('.hero h1').click();
    await expect(page.locator('.nav-links')).toBeHidden();
    await expect(schalter).toHaveAttribute('aria-expanded', 'false');
  });

  test('Breakpoint-Wechsel setzt den Offen-Zustand zurück', async ({ page }) => {
    // Sonst käme das Menü beim Zurückdrehen auf Mobil-Breite wieder
    // hervor, obwohl niemand es geöffnet hat (gemessen).
    const schalter = page.locator('.nav-toggle');
    await schalter.click();
    await expect(schalter).toHaveAttribute('aria-expanded', 'true');
    await page.setViewportSize({ width: 1280, height: 900 });
    await expect(schalter).toHaveAttribute('aria-expanded', 'false');
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.locator('.nav-links')).toBeHidden();
  });

  test('geöffnetes Menü liegt über dem Hero-Inhalt', async ({ page }) => {
    // Per Screenshot gefunden: Ohne Stacking der Kopfleiste malte der
    // Hero (Animations-Fill) über der geöffneten Liste — der dritte
    // Link war verdeckt. elementFromPoint muss den Link treffen.
    await page.locator('.nav-toggle').click();
    const treffer = await page.evaluate(() => {
      const r = document.querySelector('.nav-links li:nth-child(3) a').getBoundingClientRect();
      const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      return el ? el.textContent.trim() : '';
    });
    expect(treffer).toContain('Trischach');
  });

  test('Menü bleibt bei doppelter Schriftgröße im Viewport', async ({ page }) => {
    // Panel rechts verankert: Bei Root-Font 200 % war es breiter als der
    // Viewport und links um 5px beschnitten (gemessen) — max-width deckelt.
    await page.setViewportSize({ width: 320, height: 700 });
    await page.evaluate(() => { document.documentElement.style.fontSize = '32px'; });
    await page.locator('.nav-toggle').click();
    const box = await page.locator('.nav-links').boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(320);
  });

  test('Drehen auf Desktop-Breite gibt Fokus vom Knopf an die Marke', async ({ page }) => {
    // Wird der Knopf per Breakpoint versteckt, fiele sein Fokus sonst auf
    // <body> (gemessen) — die Marke ist das nächste sinnvolle Ziel.
    const schalter = page.locator('.nav-toggle');
    await schalter.focus();
    await expect(schalter).toBeFocused();
    await page.setViewportSize({ width: 1280, height: 900 });
    await expect(page.locator('.nav-brand')).toBeFocused();
  });

  test('Schrumpfen auf Mobil-Breite gibt Fokus vom Link an den Knopf', async ({ page }) => {
    // Spiegelbild zum Desktop-Fall: Die eingeklappte Leiste versteckt den
    // fokussierten Link — ohne Umleitung fiele der Fokus auf <body>.
    await page.setViewportSize({ width: 1280, height: 900 });
    const link = page.locator('.nav-links li:nth-child(2) a');
    await link.focus();
    await expect(link).toBeFocused();
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.locator('.nav-toggle')).toBeFocused();
  });

  test('einem Link im Menü führt zu einer der Spielseiten', async ({ page }) => {
    await page.locator('.nav-toggle').click();
    const ziele = await page.locator('.nav-links a').evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    expect(ziele).toEqual([
      './',
      'https://bumblei3.github.io/schach9x9/',
      'https://bumblei3.github.io/trischach/',
    ]);
  });

  test('auf breitem Viewport kein Knopf', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await expect(page.locator('.nav-toggle')).toBeHidden();
    await expect(page.locator('.nav-links')).toBeVisible();
  });

  // Progressive Enhancement: die Kommentare in index.html behaupten, dass die
  // drei Links ohne JavaScript sichtbar bleiben (nur umbrechend) und der
  // ☰-Knopf dann gar nicht erst erscheint — sonst stünde ein funktionsloser
  // Knopf über einer versteckten Navigation. Genau deshalb hängt die
  // Mobil-Navigation an der .js-Class. Ohne diesen Test wäre das eine
  // Behauptung, die eine CSS-Änderung still durchgehen ließe, und der
  // Handy-Besucher hätte plötzlich keine Navigation.
  test('ohne JavaScript bleibt die Navigation sichtbar', async ({ browser }) => {
    const ctx = await browser.newContext({ javaScriptEnabled: false });
    const page = await ctx.newPage();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/base3/');
    await expect(page.locator('.nav-links')).toBeVisible();
    await expect(page.locator('.nav-toggle')).toBeHidden();
    const ziele = await page
      .locator('.nav-links a')
      .evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    expect(ziele).toEqual([
      './',
      'https://bumblei3.github.io/schach9x9/',
      'https://bumblei3.github.io/trischach/',
    ]);
    await ctx.close();
  });
});
