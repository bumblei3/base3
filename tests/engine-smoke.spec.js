const { test, expect } = require('@playwright/test');

// Engine-Smoke für die Nicht-Chromium-Engines (WebKit + Firefox): Beide
// haben bekannte Abweichungen, die Chromium nicht zeigt (Skip-Link-Fokus
// braucht tabindex="-1", backdrop-filter-Prefixe, Segmenter-Verfügbarkeit).
// Bewusst klein gehalten: Überlauf in vier Breiten, Skip-Link-Ablauf,
// Mobil-Menü und Profil-Flow mit Emoji — die breite Suite läuft weiter nur
// in Chromium (a11y.yml installiert alle drei Browser).
test.describe('Engine-Smoke', () => {
  for (const width of [320, 390, 800, 1280]) {
    test(`kein horizontaler Überlauf bei ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto('/base3/');
      await expect(page.locator('h1')).toHaveText(/^Zwei ungewöhnliche Schachspiele$/);
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      expect(overflow).toBeLessThanOrEqual(0);
    });
  }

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

  test('Mobil-Menü öffnet und schließt per Escape', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/base3/');
    await page.locator('.nav-toggle').click();
    await expect(page.locator('.nav-links')).toBeVisible();
    await expect(page.locator('.nav-toggle')).toHaveAttribute('aria-expanded', 'true');
    await page.keyboard.press('Escape');
    await expect(page.locator('.nav-toggle')).toHaveAttribute('aria-expanded', 'false');
  });

  test('Touch-Hygiene: kein Pull-to-Refresh, kein Tap-Flash', async ({ page }, testInfo) => {
    await page.goto('/base3/');
    const werte = await page.evaluate(() => {
      const cs = getComputedStyle(document.documentElement);
      return { over: cs.overscrollBehaviorY, tap: cs.webkitTapHighlightColor || '' };
    });
    expect(werte.over).toBe('none');
    // Firefox kennt die Eigenschaft nicht (leer) — nur WebKit/Chromium prüfen.
    if (testInfo.project.name === 'webkit') {
      expect(werte.tap).toBe('rgba(0, 0, 0, 0)');
    }
  });

  test('Profil speichern mit Emoji-Namen (Monogramm bleibt ganz)', async ({ page }) => {
    await page.goto('/base3/');
    await page.fill('#profile-name', '🚀Ada Lovelace');
    await page.click('.profile-save');
    await expect(page.locator('#profile-monogram')).toHaveText('🚀L');
    const href = await page.locator('[data-profile-link]').first().getAttribute('href');
    expect(href).toContain('spieler=%F0%9F%9A%80Ada');
  });
});
