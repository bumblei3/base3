# Ein Spiel-Release nachziehen

Nach einem neuen Release von Schach9x9 oder Trischach:

1. Versionen holen:

   ```bash
   python3 scripts/sync-versions.py
   ```

   Das setzt Version und Datum in `index.html`, die Daten in `sitemap.xml` und
   zählt `CACHE_VERSION` in `sw.js` hoch.
2. „Was ist neu“ in `index.html` von Hand anpassen: zwei bis drei Sätze für
   Spieler, nicht die Release-Notes.
3. Branch, PR, grüne CI, mergen. Der Merge geht direkt live.

Vergisst man es, meldet sich `release-drift.yml` am nächsten Morgen mit einem roten Lauf.

## Bei anderen Änderungen

- **`index.html`, `404.html` oder ein anderer Eintrag aus `SHELL` in `sw.js`:**
  `CACHE_VERSION` von Hand hochzählen. Ein Test erinnert daran.
- **FAQ geändert:** `python3 scripts/sync-faq-schema.py` schreibt die
  Suchmaschinen-Daten neu.
- **Neue Zeichen auf der Seite:** `python3 scripts/subset-fonts.py --check`
- **Vorschaubilder:** 640×640 als WebP und PNG in `assets/`, danach
  `python3 scripts/make-og-image.py` für die Link-Vorschau.
