# Release-Prozess für base3

base3 ist ein Verweis-Repo (Pointer). Es hat keinen eigenen Code-Release-Zyklus.
Die Version-Pills, JSON-LD-Daten und README-Angaben müssen nach jedem Sub-Release
in schach9x9 oder trischach aktualisiert werden.

## Wenn ein Sub-Repo einen Release veröffentlicht

### Manueller Schritt

1. Prüfe die neue Version:
   - Schach9x9: https://github.com/bumblei3/schach9x9/releases
   - Trischach: https://github.com/bumblei3/trischach/releases

2. Sync die Version-Pills aus den Nachbar-Repos:

   **Lokal (Sub-Repos vorhanden):**
   ```bash
   python3 scripts/sync-versions.py
   ```
   Das Script liest `package.json` und das Tag-Datum aus den lokalen Repos
   (Standard-Pfade: `/home/tobber/schach9x9`, `/home/tobber/trischach`) und patcht
   `index.html`, `README.md` und `FAQ.md`. Die „Was ist neu"-Bullets bleiben im
   lokalen Modus unangetastet (es gibt hier keine Release-Notes).

   Bei Bedarf alternative Pfade angeben:
   ```bash
   python3 scripts/sync-versions.py \
     --schach-path /path/to/schach9x9 \
     --trischach-path /path/to/trischach
   ```

   **API-Modus (Sub-Repos nicht lokal verfügbar):**
   ```bash
   python3 scripts/sync-versions.py --api-mode \
     --schach-repo-owner bumblei3 \
     --schach-repo-name schach9x9 \
     --trischach-repo-owner bumblei3 \
     --trischach-repo-name trischach
   ```
   Das Script fragt GitHub Contents API (package.json) nach der Version und
   GitHub Releases API (releases/tags/vX.Y.Z) nach dem Release-Datum ab.
   Repository.owner/name kann auch automatisch aus dem lokalen
   `package.json`/`repository.url` extrahiert werden, wenn vorhanden.
   Unauthenticated Requests — öffentliche Repos, rate-limited (~60/h).

   **Achtung (2026-12-10):** Der API-Modus schreibt die „Was ist neu"-Bullets
   *beider* Spiele neu aus den Release-Notes, auch für das Spiel ohne neues
   Release. Er übernimmt die ersten Sätze der Notes und entfernt Klammern
   samt Inhalt; heraus kommen Technikbegriffe und kaputte Sätze („nennt sie
   beim Namen“ statt „pawn“)"). Lokal ist der sichere Weg: lokalen Modus
   laufen lassen und die Bullets des neuen Releases von Hand für Spieler
   formulieren. `tests/test_accessibility.py::test_whats_new_matches_the_live_games`
   pinnt die aktuellen Bullets und muss mit angepasst werden.

   Das Script nutzt als Fallback auch die GitHub Releases API, falls das
   lokale Git-Repo nicht verfügbar ist oder das Tag-Datum nicht gelesen werden kann.

3. Prüfe die Ausgabe:
   - `index.html`, `README.md`, `FAQ.md` sollten jetzt die neuen Versionen zeigen.
   - Die „Was ist neu“-Bullets werden aus den Release-Notes des neuesten
     Releases des jeweiligen Repos gezogen (nur im `--api-mode`; im lokalen
     Modus bleiben sie unangetastet). Mit `--no-whats-new` lässt man sie
     grundsätzlich aus.
   - `sitemap.xml`: `lastmod` der Base3-Seite = Datum des letzten Commits an
     den Inhaltsdateien; die Sub-Repos bekommen ihr Release-Datum. Fehlende
     Daten (`????-??-??`) überschreiben nichts.

4. Verifiziere die Seite:
   ```bash
   python3 -m pytest                                # Unit-Tests
   python3 scripts/validate_landing_page.py        # Tag-Balance, JSON-LD, Links
   python3 scripts/check-links.py                  # ausgehende Links live
   python3 scripts/validate-html.py --strict --file index.html --file 404.html  # HTML-Standard (W3C Nu)
   python3 scripts/check-deployed.py               # Live-Seite == Repo (nach dem Deploy)
   python3 scripts/sync-faq-schema.py --check      # FAQPage-JSON-LD == FAQ-Sektion?
   python3 scripts/sync-versions.py --check \
     --schach-path /home/tobber/schach9x9 \
     --trischach-path /home/tobber/trischach
   ```
   `check-deployed.py` läuft in CI automatisch als Job `Verify live deployment`
   in `pages.yml`; lokal ist es der einzige Weg, eine grüne Deploy-Auslieferung
   mit 404-Lücken zu erkennen (Staged-Liste ≠ referenzierte Dateien).
   Der `--check`-Lauf muss exit 0 liefern, sonst ist ein Fixed-Point verletzt
   (ein zweiter Sync-Lauf darf nichts mehr ändern). CI ruft diesen Check nicht auf.

   **Service-Worker-Cache:** Wenn sich Precache-Inhalt oder -Strategie
   ändert, `CACHE_VERSION` in `sw.js` hochzählen. Der Browser installiert den
   Worker nur neu, wenn sich `sw.js` bytegenau ändert — ohne die neue
   Cache-Version behält ein bereits aktiver Besucher die alten Dateien
   dauerhaft, und die neue `404.html` bleibt ihm unerreichbar.

5. Committe die Änderungen:
   ```bash
   git add index.html README.md FAQ.md sitemap.xml
   git commit -m "chore(base3): sync versions to Schach9x9 vX.Y.Z + Trischach vA.B.C"
   git push origin main
   ```

   Das `pages.yml`-Workflow deployt automatisch nach dem Push — mit
   `index.html`, `assets/`, `og-image.jpg`, `sw.js`, den Icons,
   `manifest.webmanifest`, `robots.txt` und `sitemap.xml`.

### Drift prüfen, ohne zu schreiben

```bash
python3 scripts/sync-versions.py --check \
  --schach-path /home/tobber/schach9x9 \
  --trischach-path /home/tobber/trischach
```

Endet mit Code 1 und schreibt nichts, wenn `index.html`/`README.md`/`FAQ.md`
nicht auf dem Stand der Nachbar-Repos sind. Das läuft lokal, nicht in CI.
Für das `FAQPage`-Schema ist `python3 scripts/sync-faq-schema.py --check` das
Äquivalent: Exit 1, wenn der ausgelieferte Block nicht zur sichtbaren
FAQ-Sektion passt (fehlend oder veraltet) — ebenfalls ohne zu schreiben.

## Die Social-Karte (og-image) erneuern

`og-image.jpg` ist kein Handbild, sondern gerendert: `scripts/og-image.html`
ist die Quelle, `scripts/make-og-image.py` rendert sie headless auf 1200×630
(2x, dann herunterskaliert) und schreibt das JPEG.

```bash
python3 scripts/make-og-image.py
```

Die Karte enthält bewusst **keine Versionsnummern** — die gehen bei jedem
Sub-Release verloren, und die Karte ist eine Link-Vorschau, kein Changelog.
Sie bindet die Karten-Vorschauen aus `assets/preview-*.png` ein; ändern sich
die Spiele optisch, einfach neu rendern und den Stand mit committen.

JPEG gewählt, weil das Bild Fotos enthält: gemessen 234 KB als PNG gegen
59 KB als JPEG.

## Hinweis

base3 deployt über `pages.yml`. `tests.yml` führt pytest, den
Seiten-Validator, den W3C-Nu-Check und den Kontrast-Check aus. Ein Workflow,
der Version-Pills automatisch aus den Nachbar-Repos zieht, gibt es nicht mehr.
Stattdessen wacht `release-drift.yml` einmal pro Woche **nur lesend** darüber,
ob die Seite älter ist als das neueste Release von schach9x9/trischach —
geschrieben oder gepusht wird nichts, ein Merge wird nicht blockiert.

Die Pills pflegt nach wie vor lokal:

```bash
python3 scripts/sync-versions.py            # Sub-Repos liegen lokal
python3 scripts/sync-versions.py --api-mode # nur GitHub-API
```

Das CI der Spiele lebt in den eigenständigen Repos:

- https://github.com/bumblei3/schach9x9/actions
- https://github.com/bumblei3/trischach/actions
