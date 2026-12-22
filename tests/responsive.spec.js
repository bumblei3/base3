const { test, expect } = require('@playwright/test');

// Breakpoints und Geräteklassen, für die die Seite laufen soll. Ein
// horizontaler Überlauf ist die eine Responsive-Fehlerart, die weder axe noch
// der Seiten-Validator sehen — sie fällt nur auf, wenn man wirklich rendert.
//
// 480 und 640 sind nicht Geräte, sondern Zoomstufen: 640 CSS px entsprechen
// 200 % Browserzoom bei einem 1280er-Fenster, 480 knapp 267 %. Genau dort
// bricht WCAG 1.4.4 (Text vergrößern) und 1.4.10 (Reflow) — die Breiten
// darüber prüfen nur, dass die Seite auf dem Gerät passt.
const WIDTHS = [320, 360, 390, 480, 640, 768, 1024, 1280, 1920];

// Beide ausgelieferten Seiten. Die 404 war die einzige Seite ohne
// Responsive-Prüfung — dieselbe Lücke, in der auf ihr auch schon zwei
// Schriftdefekte unentdeckt blieben (Achsen, Fließtext-Sockel). Ein eigener
// Marker pro Seite verhindert, dass ein Server-404 still als „ungelesen"
// durchläuft: der hat dieselbe URL und wäre sonst ein grüner Test, der nichts
// prüft.
const PAGES = [
  { path: '/base3/', name: 'Startseite', marker: /^Zwei ungewöhnliche Schachspiele$/ },
  { path: '/base3/404.html', name: '404', marker: /^Diese Seite gibt es nicht$/ },
];

async function loadFully(page, path, marker) {
  await page.goto(path);
  // Erst prüfen, dass wir wirklich UNSERE Seite scannen.
  await expect(page.locator('h1')).toHaveText(marker);
  // Erst scrollen: die Karten-Vorschauen sind lazy und reservieren sonst
  // keinen Platz.
  await page.evaluate(async () => {
    const step = window.innerHeight / 2;
    for (let y = 0; y <= document.body.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await new Promise((resolve) => setTimeout(resolve, 60));
    }
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(250);
}

for (const { path, name, marker } of PAGES) {
  for (const width of WIDTHS) {
    test(`${name} ${width}px: kein horizontaler Überlauf`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await loadFully(page, path, marker);
      const state = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        scrollWidth: document.documentElement.scrollWidth,
      }));
      expect(
        state.overflow,
        `bei ${width}px ist die Seite ${state.scrollWidth}px breit statt ${width}px`,
      ).toBeLessThanOrEqual(0);
    });
  }
}

// Die Labels in „Wie spielt man?“ brachen neben langem Text mitten im Wort
// („Re/gel/n:“). Ein Überlauf war das nicht, also blieb es unbemerkt.
for (const width of [390, 768, 1280]) {
  test(`Startseite ${width}px: Anleitungs-Labels bleiben einzeilig`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await loadFully(page, '/base3/', PAGES[0].marker);
    const zeilen = await page.locator('.how-to-list strong').evaluateAll((labels) =>
      labels.map((el) => [el.textContent, el.getClientRects().length, el.offsetHeight])
    );
    expect(zeilen.length).toBeGreaterThan(0);
    for (const [text, rects, hoehe] of zeilen) {
      expect(rects, `${text} bricht um`).toBe(1);
      expect(hoehe, `${text} ist mehrzeilig`).toBeLessThan(32);
    }
  });
}

// WCAG 1.4.4 und 1.4.12: doppelte Schriftgröße und weite Abstände dürfen
// nichts über den Rand schieben, auch nicht bei aufgeklappter FAQ.
for (const [name, css] of [
  ['200 % Schrift', 'html { font-size: 200% !important; }'],
  ['weite Textabstände', '* { letter-spacing: 0.12em !important; word-spacing: 0.16em !important; line-height: 1.5 !important; }'],
]) {
  test(`Startseite 320px, ${name}: nichts läuft über`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 900 });
    await page.goto('/base3/');
    await page.addStyleTag({ content: css });
    const zuBreit = await page.evaluate(() => {
      document.querySelectorAll('details').forEach((el) => { el.open = true; });
      return [...document.querySelectorAll('main :is(h1, h2, h3, p, li, a, button, input, select)')]
        .filter((el) => el.checkVisibility() && !el.classList.contains('sr-only'))
        .filter((el) => el.getBoundingClientRect().right > window.innerWidth + 1)
        .map((el) => `${el.tagName} ${el.textContent.trim().slice(0, 30)}`);
    });
    expect(zuBreit).toEqual([]);
  });
}
