const { test, expect } = require('@playwright/test');

// Druck und Systemeinstellungen (weniger Bewegung, mehr Kontrast, …): Zustände,
// die beim normalen Ansehen nie auffallen. Geprüft wird das gerenderte Ergebnis.
const PAGES = [
  { path: '/base3/', name: 'Startseite', marker: /^Zwei ungewöhnliche Schachspiele$/ },
  { path: '/base3/404.html', name: '404', marker: /^Diese Seite gibt es nicht$/ },
];

async function open(page, { path, marker }) {
  await page.goto(path);
  await expect(page.locator('h1')).toHaveText(marker);
}

// Einstellungen, die emulateMedia nicht kennt.
async function emulate(page, name, value) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Emulation.setEmulatedMedia', { features: [{ name, value }] });
}

const css = (locator, property, pseudo) =>
  locator.evaluate((el, [p, ps]) => getComputedStyle(el, ps)[p], [property, pseudo]);
const alpha = (color) => Number(/rgba\(.*, ([\d.]+)\)/.exec(color)?.[1] ?? 1);

for (const seite of PAGES) {
  test.describe(seite.name, () => {
    test('Druck: jeder Text ist auf weißem Papier lesbar', async ({ page }) => {
      await page.emulateMedia({ media: 'print' });
      await open(page, seite);
      const { geprueft, zuHell } = await page.evaluate(() => {
        const kontrast = (farbe) => {
          const [r, g, b] = farbe.match(/[\d.]+/g).map(Number)
            .map((v) => v / 255)
            .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
          return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05);
        };
        const texte = [...document.querySelectorAll('body *')].filter((el) =>
          el.checkVisibility() && !el.closest('script, style, noscript, .sr-only, .skip-link')
          && [...el.childNodes].some((n) => n.nodeType === 3 && n.data.trim()));
        return {
          geprueft: texte.length,
          zuHell: texte
            .map((el) => [el, getComputedStyle(el).webkitTextFillColor])
            .filter(([, farbe]) => /, 0\)$/.test(farbe) || kontrast(farbe) < 4.5)
            .map(([el, farbe]) => `${el.tagName}.${el.className} ${farbe}`),
        };
      });
      expect(geprueft).toBeGreaterThan(5);
      expect(zuHell).toEqual([]);
    });

    test('Druck: Link-Ziele stehen dabei', async ({ page }) => {
      await page.emulateMedia({ media: 'print' });
      await open(page, seite);
      const ohneZiel = await page.locator('main a[href^="http"], .footer a').evaluateAll((links) =>
        links.filter((el) => el.checkVisibility())
          .filter((el) => !getComputedStyle(el, '::after').content.includes(el.getAttribute('href')))
          .map((el) => el.textContent.trim()));
      expect(ohneZiel).toEqual([]);
    });

    test('mehr Kontrast: Text heller, Rahmen deutlicher', async ({ page }) => {
      await open(page, seite);
      const werte = () => page.evaluate(() => {
        const root = getComputedStyle(document.documentElement);
        return ['--color-text-muted', '--color-text-secondary', '--color-border']
          .map((name) => root.getPropertyValue(name).trim());
      });
      const [vorher] = await werte();
      await page.emulateMedia({ contrast: 'more' });
      const [muted, , border] = await werte();
      expect(muted).not.toBe(vorher);
      expect(muted).toBe('#cbd5e1');
      expect(alpha(border)).toBeGreaterThanOrEqual(0.5);
    });

    test('weniger Transparenz: Karten sind deckend', async ({ page }) => {
      await open(page, seite);
      await emulate(page, 'prefers-reduced-transparency', 'reduce');
      const karte = page.locator('.game-card, a.card').first();
      await expect.poll(async () => alpha(await css(karte, 'backgroundColor'))).toBeGreaterThan(0.9);
      expect(await css(karte, 'backdropFilter')).toBe('none');
    });

    test('Tastaturfokus ist sichtbar', async ({ page }) => {
      await open(page, seite);
      const link = page.locator('.play-btn, a.card').first();
      await page.keyboard.press('Tab');
      await link.focus();
      expect(await css(link, 'outlineStyle')).toBe('solid');
      // Der Button blendet Änderungen ein, die Breite steht erst danach.
      await expect.poll(() => css(link, 'outlineWidth')).toBe('2px');
    });

    test('dunkle Bedienelemente, kein Pull-to-Refresh', async ({ page }) => {
      await open(page, seite);
      const html = page.locator('html');
      expect(await css(html, 'colorScheme')).toBe('dark');
      expect(await css(html, 'overscrollBehaviorY')).toBe('none');
    });

    test('Fließtext ist mindestens 15 px groß', async ({ page }) => {
      await open(page, seite);
      const zuKlein = await page
        .locator('.faq-a, .how-to-list, .footer, .features-list, .whats-new-list, .faq-links, a.card, .hint')
        .evaluateAll((alle) => alle.map((el) => [el.className, parseFloat(getComputedStyle(el).fontSize)])
          .filter(([, px]) => px < 15));
      expect(zuKlein).toEqual([]);
    });
  });
}

test('Druck: Karten gestapelt, ohne Bilder, nichts übereinander', async ({ page }) => {
  await page.emulateMedia({ media: 'print' });
  await open(page, PAGES[0]);
  await expect(page.locator('.game-preview').first()).toBeHidden();
  await expect(page.locator('.top-nav')).toBeHidden();
  const [oben, unten] = await page.locator('.game-card').evaluateAll((k) => k.map((el) => el.getBoundingClientRect()));
  expect(unten.top).toBeGreaterThanOrEqual(oben.bottom);
  expect(await css(page.locator('.game-card').first(), 'breakInside')).toBe('avoid');
  // Als Flex malte Chromium beim Seitenumbruch FAQ und Footer übereinander.
  for (const el of ['body', 'main']) expect(await css(page.locator(el), 'display')).toBe('block');
});

test('weniger Bewegung: alles sichtbar, kein sanftes Scrollen', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await open(page, PAGES[0]);
  const unsichtbar = await page.locator('main, main *').evaluateAll((alle) =>
    alle.filter((el) => getComputedStyle(el).opacity === '0').map((el) => `${el.tagName}.${el.className}`));
  expect(unsichtbar).toEqual([]);
  expect(await css(page.locator('html'), 'scrollBehavior')).toBe('auto');
});

test('Hochkontrast: Überschrift gefüllt, Buttons mit Rahmen', async ({ page }) => {
  await page.emulateMedia({ forcedColors: 'active' });
  await open(page, PAGES[0]);
  expect(await css(page.locator('h1'), 'backgroundImage')).toBe('none');
  for (const button of await page.locator('.play-btn').all()) {
    expect(await css(button, 'borderTopStyle')).toBe('solid');
  }
});
