# Schriften (lokal gehostet)

Diese Dateien liegen absichtlich im Repo: die Seite lädt ihre Schriften nicht
mehr von `fonts.googleapis.com`. Das entfernt einen Cross-Origin-Request vor
dem ersten Paint und verhindert, dass die IP-Adresse jedes Besuchers an Google
geht (LG München 2022; Standardlösung ist Self-Hosting).

| Datei | Familie | Gewichtsbereich | Subset | Größe |
|---|---|---|---|---|
| `outfit-latin.woff2` | Outfit | 100–900 (Variable Font) | genutzte Zeichen | 18,3 KB |
| `jetbrains-mono-latin.woff2` | JetBrains Mono | 400–800 (Variable Font) | genutzte Zeichen | 11,4 KB |

Beide sind Variable Fonts: eine Datei deckt den ganzen Gewichtsbereich ab.
Deshalb **nicht** pro Gewicht eine Kopie ablegen (Google liefert für jedes
Gewicht dieselben Bytes — fünf identische Dateien wären 160 KB statt 18 KB).

Die Zeichenmenge liest `scripts/subset-fonts.py` aus `index.html` und `404.html`
(sichtbarer Text plus `alt`/`title`/`aria-label`). Ein neu ins Markup aufgenommener
Buchstabe ohne Neu-Stützung fällt auf — `tests/test_font_coverage.py` und
`python3 scripts/subset-fonts.py --check` prüfen das.

Zusätzlich stehen in `index.html`, `404.html` und `scripts/og-image.html`
lokale Metrik-Fallback-Gesichter (`Outfit Fallback`, `JetBrains Mono Fallback`,
nur `src: local()` — keine Dateien): Sie zwingen die Systemschrift auf die
Linienmetrik der Webschrift, damit der Font-Swap beim kalten Laden nichts
verschiebt (gemessen: CLS 0,21 ohne, 0,0003 mit). Die Ausgabe von
`fetch-fonts.py` ersetzt nur die beiden woff2-Regeln — die Fallback-Regeln
bleiben stehen; `test_font_coverage.py` leitet ihre Soll-Metrik aus den
Font-Dateien ab und würde ein Entfernen rot melden.

Lizenz: **SIL Open Font License 1.1** (Google-Fonts-Metadaten: `license: ofl`).

- Outfit — Smartsheet Inc & Rodrigo Fuenzalida
- JetBrains Mono — JetBrains, Philipp Nurullin & Konstantin Bulenkov

Regeneration (Netz nötig):

```bash
python3 scripts/fetch-fonts.py          # lädt und stützt assets/fonts/*.woff2
# @font-face-Regeln stehen in index.html — die Ausgabe des Scripts dorthin übernehmen
python3 scripts/subset-fonts.py --check  # ohne Netz: prüft Zeichen und Achsen
```

Das Script prüft die woff2-Magic-Bytes und schlägt fehl, wenn Google für ein
Gewicht keine Datei liefert. `tests/test_fonts.py` wacht darüber, dass keine
Google-Referenz zurückkehrt, dass jede `src:`-Datei existiert und dass die
deklarierten Gewichtsbereiche die tatsächlich genutzten Gewichte abdecken.
