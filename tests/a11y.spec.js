const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;

// Beide ausgelieferten Seiten: Die 404 ist keine Nebenseite, sondern genau
// das, was ein alter Link ausliefert — und war bisher der einzige Teil der
// Seite, den der axe-Gate nicht geprüft hat.
//
// Die Pfade sind bewusst absolut und mit /base3/ genannt: GitHub Pages serviert
// das Repo dort, und page.goto('/') würde sonst den Server-Wurzelordner
// scannen (ein Verzeichnislisting hat keine axe-Verstöße — ein grüner Test,
// der nichts prüft).
const PAGES = [
  { path: '/base3/', marker: /^Zwei ungewöhnliche Schachspiele$/ },
  { path: '/base3/404.html', marker: /^Diese Seite gibt es nicht$/ },
];

for (const { path, marker } of PAGES) {
  test(`${path} has no axe WCAG 2.x violations`, async ({ page }) => {
    await page.goto(path);
    // Erst prüfen, dass wir wirklich UNSERE Seite scannen — eine 404 des
    // Servers hätte dieselbe URL und wäre sonst still durchgelaufen.
    expect(page.url()).toBe(`http://localhost:8765${path}`);
    await expect(page.locator('h1')).toHaveText(marker);
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22a', 'wcag22aa'])
      .analyze();
    if (results.violations.length) {
      console.log(path, JSON.stringify(results.violations, null, 2));
    }
    expect(results.violations).toEqual([]);
  });
}

// Der Gate lief immer im Ausgangszustand und auf Desktop-Breite. Das
// geöffnete Mobil-Menü ist eine eigene Überlagerung mit eigenem Kontrast und
// eigenem Fokus — den hat axe nie geprüft.
test('geöffnetes Mobil-Menü hat keine axe-Verstöße', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/base3/');
  await expect(page.locator('h1')).toHaveText(/^Zwei ungewöhnliche Schachspiele$/);
  await page.locator('.nav-toggle').click();
  await expect(page.locator('.nav-links')).toBeVisible();
  await expect(page.locator('.nav-toggle')).toHaveAttribute('aria-expanded', 'true');
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22a', 'wcag22aa'])
    .analyze();
  if (results.violations.length) {
    console.log('menü', JSON.stringify(results.violations, null, 2));
  }
  expect(results.violations).toEqual([]);
});

// Der Skip-Link muss den Fokus wirklich in den Hauptinhalt tragen — nicht
// nur scrollen. In Chromium griff das auch ohne tabindex am Ziel (der
// Fokus-Startpunkt wird gesetzt), in WebKit/Safari nicht; gemessen landete
// der Fokus vorher auf BODY. Mit tabindex="-1" ist main das aktive Element,
// und der nächste Tab trifft das erste interaktive Element im Hauptinhalt.
test('Skip-Link trägt den Fokus in den Hauptinhalt', async ({ page }) => {
  await page.goto('/base3/');
  await expect(page.locator('h1')).toHaveText(/^Zwei ungewöhnliche Schachspiele$/);
  await page.keyboard.press('Tab');
  await expect(page.locator('.skip-link')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#main-content')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.locator('#schach9x9 .play-btn')).toBeFocused();
});

// Die Desktop-Navigation und die Footer-Links waren die letzten Ziele
// unter 24 px Höhe (nur Linienhöhe, 20 px) — sie verließen sich auf die
// Abstand-Ausnahme von WCAG 2.5.8 statt auf eigene Zielgröße.
// Satzinterne Links (Hinweistexte) sind davon ausgenommen und bleiben.
test('Navigations- und Footer-Ziele sind mindestens 24px hoch', async ({ page }) => {
  await page.goto('/base3/');
  await expect(page.locator('h1')).toHaveText(/^Zwei ungewöhnliche Schachspiele$/);
  for (const link of await page.locator('.nav-links a').all()) {
    const box = await link.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(24);
  }
  await page.locator('.footer-links a').first().scrollIntoViewIfNeeded();
  for (const link of await page.locator('.footer-links a').all()) {
    const box = await link.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(24);
  }
});

// Die FAQ ist zugeklappt, axe sieht die Antworten sonst nicht.
test('FAQ: per Tastatur aufklappbar und aufgeklappt ohne axe-Verstöße', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/base3/');
  const karten = page.locator('.faq-card');
  const antwort = karten.first().locator('.faq-a');
  await expect(antwort).toBeHidden();
  await karten.first().locator('summary').focus();
  await page.keyboard.press('Enter');
  await expect(antwort).toBeVisible();
  await karten.evaluateAll((alle) => alle.forEach((karte) => { karte.open = true; }));
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22a', 'wcag22aa'])
    .analyze();
  expect(results.violations).toEqual([]);
});

test('Druck: zugeklappte FAQ-Antworten stehen mit auf dem Papier', async ({ page }) => {
  await page.goto('/base3/');
  await page.emulateMedia({ media: 'print' });
  const hoehen = await page.locator('.faq-a').evaluateAll((alle) => alle.map((el) => el.offsetHeight));
  expect(hoehen.length).toBe(5);
  for (const hoehe of hoehen) expect(hoehe).toBeGreaterThan(0);
});
