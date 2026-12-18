# base3 — Schachvarianten im Browser

> 📌 **Verweis-Repo (Pointer).** base3 ist die aktive Landing Page für zwei
> eigenständige Spiele. Der Code des früheren Merge-Monorepos ist entfernt.
> Tests und CI hier gelten für die Seite. Die Spiele leben in den Standalone-Repos.

🌐 **Live:** [bumblei3.github.io/base3](https://bumblei3.github.io/base3/)

---

## Was ist base3?

base3 ist eine statische Landing Page, die als Eintrittspunkt für zwei eigenständige
Schach-Varianten dient — zwei Experimente an der Grenze dessen, was ein Schachspiel
sein kann, ohne sich in einen Multiplayer-Komplex zu verrenken.

Die eine Seite ist **Schach9x9**: ein 9×9-Brett mit Feenfiguren
(Erzbischof, Kanzler, Nachtreiter, Engel), die das klassische Schach erweitern, ohne
das Fundament zu zerstören. Fünf KI-Persönlichkeiten, ein Engine-Analyse-Modus und
ein Eröffnungs-Trainer machen es zu einem Standalone-Schach-Erlebnis mit Tiefe.

Die andere ist **Trischach**: 3-Spieler-Hex-Schach mit Stein-Schere-Papier-Kampfmechanik.
Drei Fraktionen (Feuer, Natur, Wasser) stehen in einem zyklischen Kampf — nicht nur
Schach, sondern Schach in einem Ringkampf, in dem die Beziehung zwischen den Fraktionen
genauso wichtig ist wie der Brettaufbau.

Die Plattform existiert, weil beides zwei Seiten derselben Neugier ist: Schach
verändern, ohne es zu verlassen. Code, Build und CI der Spiele leben in den
eigenständigen Repos. base3 ist das Eingangstor: die Landing Page mit eigenen
Tests und sechs Workflows.

**Offline:** Ein Service Worker (`sw.js`) macht die Seite nach dem ersten Besuch
auch ohne Verbindung erreichbar. Er arbeitet *network-first* — online immer die
frische Datei, der Cache ist ausschließlich der Offline-Fallback. Dateinamen
sind nicht gehasht, ein cache-first würde nach einer Änderung noch alte Schriften
oder Bilder ausliefern; deshalb wird darauf bewusst verzichtet.

**Cache-Fenster:** GitHub Pages liefert jede Datei — auch `index.html` — mit
`cache-control: max-age=600` plus `etag`/`last-modified` aus, und die Header
sind dort nicht konfigurierbar (per `curl -I` geprüft). Ein Wiederbesucher
kann daher bis zu zehn Minuten nach einem Deploy die vorherige Seite sehen,
auch wenn der Service Worker network-first ist: der Browser beantwortet die
Anfrage aus seinem HTTP-Cache. Weil die Dateinamen nicht gehasht sind, würde
ein Versions-Suffix auf der URL nichts daran ändern — das Fenster liegt in den
Headern, nicht in den Pfaden.

**Lizenz:** WTFPL — wie in den beiden Spiel-Repos. Kopieren, ändern und
weitergeben ist ausdrücklich erlaubt, die Landing Page ebenso wie die Spiele.

---

## Feenfiguren im Detail

Schach9x9 ergänzt das Brett um vier Feenfiguren. Erzbischof und Kanzler stehen
von Anfang an auf der Grundreihe, Nachtreiter und Engel kommen über den
Upgrade-Shop dazu:

- **Erzbischof** (7 Punkte) — Läufer + Springer in einer Figur.
  Stärker als beide Einzelfiguren, aber teuer in der Entwicklung.
- **Kanzler** (8 Punkte) — Turm + Springer. Vereint Turm-Kraft mit der
  Flexibilität eines Springers.
- **Nachtreiter** (6 Punkte) — ein „gleitender" Springer: mehrere
  Springer-Sprünge in einer Linie.
- **Engel** (12 Punkte, Premium) — Dame + Springer. Die stärkste Figur des
  Bretts.

Die Feenfiguren verändern das Spiel dadurch, dass die Eröffnung und die Bündnis-Theorie
neue Muster bekommen, ohne dass das klassische Schach-Grundverständnis über Bord geht.
Wer normales Schach kennt, findet sofort rein, aber die Tiefe kommt von den neuen Figuren.

---

## Spiele

Zwei einzigartige Schachvarianten — vom klassischen 9×9 Brett mit Feenfiguren
bis zum strategischen 3-Spieler-Hex-Schach.

### ♟️ Schach9x9

9×9 Brett mit Feenfiguren (Erzbischof, Kanzler, Nachtreiter, Engel). *(aktuell: v2.3.1)*

- 9×9 Brett mit Feenfiguren (Erzbischof, Kanzler, Nachtreiter, Engel)
- 5 KI-Persönlichkeiten + adaptives Zeitmanagement
- Engine-Analyse-Modus & Zug-Qualitäts-Indikatoren
- Variantenbaum nach Solo-Partien (Top-Züge + Fortsetzung)
- Eröffnungs-Trainer
- Tägliches Puzzle
- Kampagne bis Akt IV & Talentbaum (XP)
- 3D-Schlachtmodus (Three.js, Skins)
- PWA & Mobile Ready (Touch, Offline)

➡️ **[Live-Demo](https://bumblei3.github.io/schach9x9/)** ·
**[Repository](https://github.com/bumblei3/schach9x9)**

### ⬡ Trischach

3-Spieler Hexagonales Schach mit Stein-Schere-Papier-Kampfmechanik. *(aktuell: v1.10.0)*

- 3 Fraktionen (Feuer 🔥 / Natur 🌿 / Wasser 🌊)
- Solo gegen die KI
- RPS Kampfmechanik (Feuer > Natur > Wasser > Feuer)
- Engine: Alpha-Beta, 4 Persönlichkeiten, Pondering
- Auto-Battle: Engine gegen Engine
- Replay-System (TSPN) & Opening Book
- PWA & Mobile (Swipe-to-Rotate, Touch)

➡️ **[Live-Demo](https://bumblei3.github.io/trischach/)** ·
**[Repository](https://github.com/bumblei3/trischach)**

---

## Was ist neu

### Schach9x9 · v2.3.1 (2026-12-18)

- Auf dem Handy richtig spielbar: Antippen, Shop und Menü funktionieren per Finger
- Tipps bewerten den vorgeschlagenen Zug, Wiederholen bringt auch die Antwort des Computers zurück
- Neue Preise im Shop: Engel 14, Nachtreiter 4, gemessen in rund 3400 Partien

### Trischach · v1.10.0 (2026-12-10)

- Komplett auf Englisch spielbar: Menüs, Tutorial, Puzzles und Coach
- Matt-Puzzles per Tastatur und Maus lösbar
- Figuren im Kontextmenü mit Namen statt interner Bezeichnung

## CI & Tests

base3 hat sechs Workflows (`.github/workflows/`) — GitHub listet zusätzlich
`Dependabot Updates` als siebten, dafür gibt es hier aber keine Datei.
Der automatische Versions-Sync ist entfernt; `release-drift.yml` prüft nur
lesend, ob die Seite älter ist als die neuesten Releases der Sub-Repos.
Pills zieht bei einem Sub-Release `python3 scripts/sync-versions.py` lokal,
siehe `RELEASE.md`.

| Workflow | Zweck | Trigger |
|---|---|---|
| `pages.yml` | Deploy der Staged-Liste (`index.html`, **`404.html`**, `assets/`, `og-image.jpg`, **`sw.js`**, Icons + Favicons, `manifest.webmanifest`, `robots.txt`, `sitemap.xml`); danach Job `Verify live deployment` | push auf `main` |
| `tests.yml` | pytest, `validate_landing_page.py`, W3C-Nu-HTML-Check und WCAG-Kontrast | push, PR + manuell |
| `check-links.yml` | alle ausgehenden Links aus `index.html`, `404.html`, `README.md`, `FAQ.md` und `sitemap.xml` erreichbar? (inkl. `<meta content>`-URLs wie `og:image`) | push, PR, montags 03:00 UTC + manuell |
| `release-drift.yml` | zwei Wochenwachen, nur lesend: ist die angezeigte Version älter als das neueste Release von schach9x9/trischach, und ist die Live-Seite noch byte-identisch zum Repo? | montags 05:00 UTC + manuell |
| `lighthouse.yml` | Lighthouse-Audit der Landing Page (Performance/A11y/Best-Practices/SEO) | push auf `main`, manuell |
| `a11y.yml` | axe-core WCAG 2.x (Startseite + 404), Offline-Verhalten des Service Workers, das Mobil-Menü (Öffnen, Escape, Beschriftung, Viewports, Navigation ohne JavaScript), das Spielerprofil (Speichern, Favorit-Badge, Link-Parameter, beschädigte Speicher-Einträge), ein Engine-Smoke in WebKit und Firefox (Überlauf, Skip-Link, Menü, Profil) und horizontaler Überlauf auf Startseite und 404 in neun Viewport-Breiten (320–1920 px, inkl. 480/640 als 200 %-Zoom-Stufen) | push, PR + manuell |

Die „Was ist neu"-Bullets sind handgepflegt: Die Auto-Extraktion aus den
Release-Notes liefert dort oft Maintenance-PRs (Bundle-Aufteilung,
Abhängigkeits-Bumps), nicht das, was Besucher sehen. Im lokalen Modus lässt
`sync-versions.py` sie deshalb unangetastet; nur `--api-mode` schreibt sie
(außer mit `--no-whats-new`). `--api-mode --check` wertet ihre Abweichung
deshalb als HINWEIS und endet mit 0 — als Drift zählen nur Pills,
Release-Daten und `sitemap.xml`. Sonst wäre der Guard permanent rot, und
sein „Fix"-Hinweis empfahl genau den Lauf, der die Hand-Pflege überschreibt.

Das `FAQPage`-JSON-LD (`scripts/sync-faq-schema.py`) wird **aus der sichtbaren
FAQ-Sektion abgeleitet**, nicht parallel gepflegt: sonst driftet es bei der
ersten geänderten Antwort auseinander. Die Antwort „Welche Versionen sind
aktuell?" schreibt `sync-versions.py`, wenn man es lokal laufen lässt.
pytest prüft, dass der committede Block zur FAQ-Sektion passt.

`check-links.yml` wertet 403/429/503 als „nicht beurteilbar" und ignoriert
`<link rel="preconnect">` (ein 404 dort ist normal).

`pages.yml` prüft sich nach dem Deploy selbst nach: der Job
`Verify live deployment` lädt jede ausgelieferte Datei erneut von der
Pages-URL und vergleicht sie per SHA-256 mit der Repo-Datei
(`scripts/check-deployed.py`, mit Retries für die CDN-Propagation). Nötig,
weil ein grüner Deploy-Run nur beweist, dass *ein* Artefakt hochgeladen wurde,
nicht dass die Seite vollständig ist — genau das passierte, als drei in
`index.html` referenzierte Dateien in der Staged-Liste fehlten und live 404
lieferten, während jeder Job grün war.

`scripts/validate-html.py` schickt die Seite an den **W3C-Nu-Validator** und
läuft in `tests.yml` mit `--strict` (Warnungen zählen wie Fehler). Der
eigene Tag-Balance-Check ist blind für Standard-Verstöße, die der Browser
gnädig repariert — so blieb ein `data:`-URI mit rohen Leerzeichen im `href`
unbemerkt. Ist der Fremddienst nicht erreichbar, meldet das Script
„NICHT PRÜFBAR" und endet mit 0 (Lint, kein Korrektheits-Gate); mit
`--require-api` wird auch das zum Fehler.

Die Schriften (Outfit, JetBrains Mono) liegen **lokal** unter `assets/fonts/`
(Variable Fonts, auf die genutzten Zeichen gestützt, ~30 KB) — Details in
`assets/fonts/README.md`.
Vorher kam die Font-CSS als render-blockender Cross-Origin-Request von
`fonts.googleapis.com`: gemessen FCP 1040 ms bei TTFB 367 ms, und die IP jedes
Besuchers ging an Google. `scripts/fetch-fonts.py` lädt die Dateien neu (Netz
nötig) und stützt sie gleich selbst, `tests/test_fonts.py` hält den Zustand
„alles lokal" fest, `tests/test_font_coverage.py` prüft Zeichenmenge und Achsen.

Fehlerseiten liefert Pages aus `404.html` (im Deploy-Artefakt, `noindex`, ohne
JavaScript, gleiche Schriften wie die Landing Page). Die Mobile-Navigation hängt
an der `.js`-Class, die ein früher Inline-Script setzt: ohne JavaScript bleiben
die drei Links sichtbar und umbrechend, statt hinter einem funktionslosen
☰-Button zu verschwinden. Action- und npm-Updates kommen gruppiert als eine PR
pro Woche (`.github/dependabot.yml`), geprüft von `tests.yml` bzw. `a11y.yml`
bei PRs.

Das Web-Manifest ist vollständig für den Install-Prompt: `any`-Icons 192/512,
ein **maskables** 512er-Icon (randlos bis in die Ecken, damit der kreisförmige
Zuschnitt keine Kerben zeigt), zwei `screenshots` und zwei `shortcuts`
(`/#schach9x9`, `/#trischach` — dafür tragen die Spielkarten IDs).

Tests (kein Netz nötig, Fixtures unter `tests/fixtures/`):

```bash
python3 -m pip install pytest pillow fonttools brotli playwright
python3 -m pytest          # Sync, Sitemap, Validator, Deploy-Liste, FAQ-Schema, Schriften, Live-Ableitung
python3 scripts/validate_landing_page.py   # Tag-Balance, JSON-LD, Link-Inventar
python3 scripts/validate-html.py --strict --file index.html --file 404.html  # HTML-Standard (W3C Nu)
python3 scripts/check-deployed.py          # Live-Seite == Repo? (braucht Netz)
python3 scripts/check-release-drift.py     # angezeigte Versionen == neueste Releases? (braucht Netz)
python3 scripts/serve-preview.py --help    # Vorschau-Server wie Pages (gzip)
python3 scripts/sync-faq-schema.py --check # FAQPage-JSON-LD == FAQ-Sektion?
python3 scripts/make-og-image.py           # og-image.jpg neu rendern (Playwright + Pillow)
python3 scripts/fetch-fonts.py             # Schriften neu laden + stützen (nur bei Font-Update)
python3 scripts/subset-fonts.py --check    # Zeichenmenge und Achsen prüfen (ohne Netz)
```

Die Browser-Suite (axe WCAG, Service-Worker-Offline, horizontaler Überlauf,
Mobil-Menü, Spielerprofil, Engine-Smoke) läuft in `a11y.yml` und braucht Node + alle drei Browser (Chromium, WebKit, Firefox). Sie startet den
Vorschau-Server selbst (`playwright.config.js`), lokal also:

```bash
npm ci
npx playwright install chromium webkit firefox  # Linux: --with-deps ergänzen (braucht sudo)
npx playwright test
# nur die Chromium-Hauptsuite: npx playwright test --project=chromium
```

Die Patch-Funktionen arbeiten auf Dateikopien in `tmp_path`; nur die
Versions-/Datumsquellen werden monkeypatcht.

## Historie

Dieses Repo war ursprünglich ein Monorepo, das Schach9x9 und Trischach zusammen
hielt (Build, Tests, CI, Docs). Seit **2026-07-11** (Conversion-Commit `405f403c`)
ist es ein reines Verweis-Repo. Der letzte vollständige Monorepo-Stand ist über
die [Git-History](https://github.com/bumblei3/base3/commits/main) dieses Repos
einsehbar (`git log` vor dem Conversion-Commit).
