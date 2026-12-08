const { test, expect } = require('@playwright/test');

// Das Spielerprofil ist die einzige Schreib-Interaktion der Seite:
// Formular -> localStorage -> Chip, Favorit-Badge und ?spieler=-Parameter
// an allen vier Spiel-Links. Bisher prüften nur Text-Assertions in
// test_accessibility.py, dass die Markup-Bausteine existieren — kein Test
// fuhr den Ablauf im Browser. Genau dort fiel auf, dass ein beschädigter
// Eintrag (name als Zahl) render() mit einem TypeError sterben ließ.
const KEY = 'base3-player-profile-v1';

test.describe('Spielerprofil', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/base3/');
    await page.waitForTimeout(250);
  });

  test('ohne Profil: kein Chip, keine Badges, Links ohne Parameter', async ({ page }) => {
    await expect(page.locator('#profile-chip')).toBeHidden();
    // Beide Badges einzeln — der Sammel-Locator löst auf zwei Elemente auf.
    await expect(page.locator('[data-favorite-for="schach9x9"]')).toBeHidden();
    await expect(page.locator('[data-favorite-for="trischach"]')).toBeHidden();
    const hrefs = await page
      .locator('[data-profile-link]')
      .evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    expect(hrefs).toHaveLength(10);
    for (const href of hrefs) expect(href).not.toContain('?spieler=');
  });

  test('leer speichern meldet sich und setzt den Fokus in den Namen', async ({ page }) => {
    await page.click('.profile-save');
    await expect(page.locator('#profile-status')).toHaveText('Bitte einen Namen eintragen.');
    await expect(page.locator('#profile-name')).toBeFocused();
    // Der Fehlerzustand gehört ans Feld (aria-invalid) und die Meldung per
    // aria-describedby ans Feld gebunden — sonst sagt der Screenreader beim
    // Zurückkehren zum Feld nichts über den Fehler.
    await expect(page.locator('#profile-name')).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('#profile-name')).toHaveAttribute('aria-describedby', 'profile-status profile-hint');
    // Sichtbare Bindung ans Feld: Rahmen wechselt aufs Fehler-Rot statt
    // beim Ruhe-Token zu bleiben (vorher per Computed Style gemessen).
    expect(
      await page.locator('#profile-name').evaluate((e) => getComputedStyle(e).borderTopColor),
    ).toBe('rgb(248, 113, 113)');
    expect(await page.evaluate((k) => localStorage.getItem(k), KEY)).toBeNull();
    // Tippen nimmt die Markierung zurück, Speichern hält den sauberen Zustand.
    await page.fill('#profile-name', 'Ada');
    await expect(page.locator('#profile-name')).not.toHaveAttribute('aria-invalid', 'true');
    await page.click('.profile-save');
    await expect(page.locator('#profile-status')).toHaveText('Profil gespeichert — nur auf diesem Gerät.');
    expect(await page.locator('#profile-name').getAttribute('aria-invalid')).toBeNull();
  });

  test('speichern: Chip, Badge, kodierter Link-Parameter — und Reload hält', async ({ page }) => {
    await page.fill('#profile-name', 'Ada & Böb');
    await page.selectOption('#profile-favorite', 'schach9x9');
    await page.click('.profile-save');
    await expect(page.locator('#profile-status')).toHaveText('Profil gespeichert — nur auf diesem Gerät.');
    await expect(page.locator('#profile-chip')).toBeVisible();
    await expect(page.locator('#profile-chip-text')).toHaveText('Ada & Böb · Schach9x9');
    await expect(page.locator('[data-favorite-for="schach9x9"]')).toBeVisible();
    await expect(page.locator('[data-favorite-for="trischach"]')).toBeHidden();
    const hrefs = await page
      .locator('[data-profile-link]')
      .evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    for (const href of hrefs) expect(href).toContain('?spieler=Ada%20%26%20B%C3%B6b');

    await page.reload();
    await expect(page.locator('#profile-name')).toHaveValue('Ada & Böb');
    await expect(page.locator('#profile-favorite')).toHaveValue('schach9x9');
    await expect(page.locator('#profile-chip')).toBeVisible();
  });

  test('löschen entfernt Speicher, Chip und Badges', async ({ page }) => {
    await page.fill('#profile-name', 'Ada');
    await page.selectOption('#profile-favorite', 'trischach');
    await page.click('.profile-save');
    await expect(page.locator('#profile-chip')).toBeVisible();

    // Per Tastatur auslösen (der reale Fall): render() versteckt den Chip
    // mit dem Knopf — ohne Fokus-Nachführung landete der Fokus auf <body>.
    await page.focus('#profile-delete');
    await page.keyboard.press('Enter');
    await expect(page.locator('#profile-status')).toHaveText('Profil gelöscht.');
    await expect(page.locator('#profile-name')).toBeFocused();
    await expect(page.locator('#profile-chip')).toBeHidden();
    await expect(page.locator('[data-favorite-for="schach9x9"]')).toBeHidden();
    await expect(page.locator('[data-favorite-for="trischach"]')).toBeHidden();
    await expect(page.locator('#profile-name')).toHaveValue('');
    expect(await page.evaluate((k) => localStorage.getItem(k), KEY)).toBeNull();
    const hrefs = await page
      .locator('[data-profile-link]')
      .evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    for (const href of hrefs) expect(href).not.toContain('?spieler=');
  });

  // Der eigentliche Fund: {name: 123} ließ p.name.trim() werfen — die
  // Seite lud zwar, aber Chip/Badges/Links blieben tot und das Formular
  // halb gefüllt. Ungültige Formen gelten jetzt als „kein Profil".
  test('beschädigte Speicher-Einträge brechen die Seite nicht', async ({ page }) => {
    const faelle = [
      JSON.stringify({ name: 123, favorite: 'beide' }),
      JSON.stringify({ name: '   ', favorite: 'schach9x9' }),
      JSON.stringify({ name: 'Ada', favorite: 'gibtsnicht' }),
      JSON.stringify(['Ada']),
      JSON.stringify({ name: 'Ada' + String.fromCharCode(0xd83d) + 'x', favorite: 'beide' }),
      '{kaputt',
    ];
    for (const roh of faelle) {
      const fehler = [];
      page.on('pageerror', (e) => fehler.push(String(e)));
      await page.evaluate(([k, v]) => localStorage.setItem(k, v), [KEY, roh]);
      await page.reload();
      await page.waitForTimeout(250);
      expect(fehler, roh).toEqual([]);
      await expect(page.locator('#player-profile-form')).toBeVisible();
    }
    // Nach dem letzten ungültigen Eintrag ist das Profil leer, aber die
    // Seite voll funktionsfähig: speichern geht wieder.
    await expect(page.locator('#profile-chip')).toBeHidden();
    await page.fill('#profile-name', 'Ada');
    await page.click('.profile-save');
    await expect(page.locator('#profile-chip')).toBeVisible();
  });

  // Gemessen gefunden: Ein 36-Zeichen-Name ohne Umbruch schob den
  // Lösch-Button bei 320 px auf x=526 (206 px Überlauf) — die
  // Responsive-Suite sieht den Chip nicht, weil er ohne Profil
  // versteckt ist. Der Chip muss umbrechen, der Button im Sichtfeld bleiben.
  test('langer Name ohne Umbruch läuft nicht über', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 800 });
    await page.fill('#profile-name', 'WunderkindMaximilianAlexanderTheodorXX'); // 38 Zeichen, maxlength 40
    await page.click('.profile-save');
    await expect(page.locator('#profile-chip')).toBeVisible();
    const mass = await page.evaluate(() => {
      const del = document.getElementById('profile-delete').getBoundingClientRect();
      return {
        ueberlauf: document.documentElement.scrollWidth - window.innerWidth,
        loeschRechts: del.right,
        fensterBreite: window.innerWidth,
      };
    });
    expect(mass.ueberlauf).toBeLessThanOrEqual(0);
    expect(mass.loeschRechts).toBeLessThanOrEqual(mass.fensterBreite);
  });

  test('Formular bleibt auf Desktop einzeilig (kein Umbruch-Kipppunkt)', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto('/base3/');
    await page.waitForTimeout(400);
    const gleichzeilig = await page.evaluate(() => {
      const btn = document.querySelector('.profile-save').getBoundingClientRect();
      const feld = document.querySelectorAll('.profile-field')[1].getBoundingClientRect();
      // align-items: flex-end — Button- und Feld-Unterkante müssen übereinstimmen.
      return Math.abs(btn.bottom - feld.bottom) < 2;
    });
    expect(gleichzeilig).toBe(true);
  });

  test('Monogramm mit Emoji-Namen bleibt ein ganzes Grapheme', async ({ page }) => {
    // parts[0][0] lieferte U+D83D als einsames Surrogat (�) — Intl.Segmenter
    // muss das erste Grapheme liefern, inklusive Flaggen-Paaren.
    await page.fill('#profile-name', '🚀Ada Lovelace');
    await page.click('.profile-save');
    await expect(page.locator('#profile-monogram')).toHaveText('🚀L');

    await page.fill('#profile-name', '🇩🇪 Ada Familie');
    await page.click('.profile-save');
    await expect(page.locator('#profile-monogram')).toHaveText('🇩🇪A');
  });

  test('zwei Tabs bleiben synchron (storage-Event)', async ({ context }) => {
    const p1 = await context.newPage();
    const p2 = await context.newPage();
    await p1.goto('/base3/');
    await p2.goto('/base3/');
    await p1.fill('#profile-name', 'TabEins');
    await p1.click('.profile-save');
    // Tab 2 bekommt das storage-Event und zieht ohne Reload nach.
    await expect(p2.locator('#profile-chip')).toBeVisible();
    await expect(p2.locator('#profile-name')).toHaveValue('TabEins');
    // Löschen in Tab 1 räumt auch Tab 2 auf. Stand Tab 2s Fokus auf dem
    // Lösch-Knopf, muss er auf dem Namensfeld landen statt auf <body>,
    // und die Statusmeldung muss auch in Tab 2 ankommen (gemessen).
    await p2.focus('#profile-delete');
    await p1.click('#profile-delete');
    await expect(p2.locator('#profile-chip')).toBeHidden();
    await expect(p2.locator('#profile-name')).toBeFocused();
    await expect(p2.locator('#profile-status')).toHaveText('Profil gelöscht.');
    await p1.close();
    await p2.close();
  });

  test('fremdes Speichern schont laufende Eingaben, leere Felder folgen', async ({ context }) => {
    const p1 = await context.newPage();
    const p2 = await context.newPage();
    await p1.goto('/base3/');
    await p2.goto('/base3/');
    // Laufender Text bleibt — und der Caret mit ihm: Das Zurückschreiben
    // des Werts allein wirft ihn ans Textende (gemessen 3 -> 4).
    await p2.fill('#profile-name', 'AdaX');
    await p2.evaluate(() => { const i = document.getElementById('profile-name'); i.focus(); i.setSelectionRange(3, 3); });
    await p1.fill('#profile-name', 'Grace');
    await p1.click('.profile-save');
    await expect(p2.locator('#profile-name')).toHaveValue('AdaX');
    expect(await p2.evaluate(() => document.getElementById('profile-name').selectionStart)).toBe(3);
    // Nur fokussiert, nichts getippt: das leere Feld folgt dem Speicher
    // (vorher blieb es leer, während der Chip den Namen schon zeigte).
    await p2.fill('#profile-name', '');
    await p2.focus('#profile-name');
    await p1.fill('#profile-name', 'Ada');
    await p1.selectOption('#profile-favorite', 'schach9x9');
    await p1.click('.profile-save');
    await expect(p2.locator('#profile-name')).toHaveValue('Ada');
    // Ungespeicherte Auswahl in Tab 2 bleibt bei fremdem Speichern stehen.
    await p2.focus('#profile-favorite');
    await p2.selectOption('#profile-favorite', 'trischach');
    await p1.fill('#profile-name', 'AdaZwei');
    await p1.click('.profile-save');
    await expect(p2.locator('#profile-favorite')).toHaveValue('trischach');
    await expect(p2.locator('#profile-name')).toHaveValue('AdaZwei');
    await p1.close();
    await p2.close();
  });

  test('Platzhalter erscheint in der Token-Farbe statt im UA-Grau', async ({ page }) => {
    // Chromium liefert sonst #757575 (3,6:1 auf dem dunklen Feld, unter AA).
    const color = await page.evaluate(
      () => getComputedStyle(document.getElementById('profile-name'), '::placeholder').color,
    );
    expect(color).toBe('rgb(138, 152, 184)');
  });

  test('Speichern-Knopf bleibt bei doppelter Schriftgröße im Viewport', async ({ page }) => {
    // Text-Zoom (Root-Font 200 %) bei 320 px: Die xl-Polsterung des
    // Knopfs sprengte den Viewport (gemessen rechte Kante 368px).
    await page.setViewportSize({ width: 320, height: 700 });
    await page.evaluate(() => { document.documentElement.style.fontSize = '32px'; });
    await page.waitForTimeout(200);
    const box = await page.locator('.profile-save').boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(320);
    // Auch lange Wörter (H1, Komposita) dürfen die Seite nicht sprengen —
    // sie brechen bei Text-Zoom um statt abgeschnitten zu werden.
    const scrollW = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scrollW).toBeLessThanOrEqual(320);
  });

  test('Namensfeld korrigiert keine Namen um', async ({ page }) => {
    // Proper names: iOS/Android-Autokorrektur und die Rechtschreibprüfung
    // würden Eigennamen verformen bzw. rot unterstreichen.
    const attrs = await page.evaluate(() => {
      const i = document.getElementById('profile-name');
      return {
        autocorrect: i.getAttribute('autocorrect'),
        autocapitalize: i.getAttribute('autocapitalize'),
        spellcheck: i.getAttribute('spellcheck'),
        enterkeyhint: i.getAttribute('enterkeyhint'),
      };
    });
    expect(attrs).toEqual({ autocorrect: 'off', autocapitalize: 'none', spellcheck: 'false', enterkeyhint: 'done' });
  });

  test('echte Buttons erben die Seitenfont statt der UA-Schrift', async ({ page }) => {
    // UA-Stylesheets setzen Arial/sans-serif direkt an <button> — ohne
    // font: inherit rendern Speichern/Löschen/Menü-Knopf in falscher Schrift.
    await page.fill('#profile-name', 'FontProbe');
    await page.click('.profile-save');
    for (const sel of ['.profile-save', '#profile-delete']) {
      const fam = await page.evaluate(
        (s) => getComputedStyle(document.querySelector(s)).fontFamily,
        sel,
      );
      expect(fam.startsWith('Outfit')).toBe(true);
    }
  });

  test('Name wird nur als Text eingesetzt, nie als Markup', async ({ page }) => {
    await page.fill('#profile-name', '<b>Ada</b>');
    await page.click('.profile-save');
    await expect(page.locator('#profile-chip-text')).toHaveText('<b>Ada</b> · Beide Spiele');
    expect(await page.locator('#profile-chip-text b').count()).toBe(0);
  });

  test('ohne JavaScript: Formular ausgeblendet, Hinweis sichtbar, Spiele erreichbar', async ({ browser }) => {
    // Gemessen vorher: Das sichtbare Formular war ohne JS funktionslos —
    // Absenden schrieb den Namen per GET in die URL (?name=...) und lud
    // danach leer neu. Per noscript-Style ist es jetzt gar nicht erst da;
    // der Hinweis und die Spiel-Links bleiben.
    const ctx = await browser.newContext({ javaScriptEnabled: false });
    const page = await ctx.newPage();
    await page.goto('/base3/');
    await expect(page.locator('#player-profile-form')).toBeHidden();
    await expect(page.locator('#profile-status')).toBeHidden();
    // getByText läuft im JS-losen Kontext ins Leere — CSS-Locator +
    // textContent gehen über das Protokoll und finden den Hinweis.
    const hint = page.locator('noscript p.player-profile-hint');
    await expect(hint).toBeVisible();
    expect(await hint.textContent()).toContain('braucht aktivierte Skripte');
    await expect(page.locator('a[data-profile-link]').first()).toBeVisible();
    await ctx.close();
  });
});
