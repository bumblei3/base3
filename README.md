# base3 — Startseite für zwei Schachvarianten

**Live:** [bumblei3.github.io/base3](https://bumblei3.github.io/base3/)

Eine statische Seite, die zu zwei Browser-Spielen führt. Die Spiele selbst
liegen in eigenen Repos:

- **Schach9x9:** Schach auf 9×9 Feldern mit neuen Figuren.
  [Spielen](https://bumblei3.github.io/schach9x9/) · [Code](https://github.com/bumblei3/schach9x9)
- **Trischach:** Schach für drei auf Sechsecken.
  [Spielen](https://bumblei3.github.io/trischach/) · [Code](https://github.com/bumblei3/trischach)

Mit KI-Hilfe entwickelt. Lizenz: WTFPL.

## Aufbau

| Datei | Inhalt |
|---|---|
| `index.html` | die ganze Seite, CSS und JavaScript inline |
| `404.html` | Fehlerseite |
| `sw.js` | Service Worker: online immer frisch, der Cache ist nur für offline |
| `assets/` | Vorschaubilder und Schriften (lokal, siehe `assets/fonts/README.md`) |
| `scripts/` | Prüfungen und Generatoren, jeweils mit Erklärung im Kopf |

Jeder Push auf `main` geht über `pages.yml` direkt live. Eine neue Datei im
Hauptordner muss dort in die Liste, sonst fehlt sie auf der Seite. Wie man ein
Spiel-Release nachzieht, steht in [RELEASE.md](RELEASE.md).

## Testen

```bash
python3 -m pip install pytest pillow fonttools brotli playwright
python3 -m pytest

npm ci
npx playwright install chromium webkit firefox  # Linux: --with-deps ergänzen
npx playwright test
npm run test:html
```

Der Ordner muss `base3` heißen, die Seite nutzt absolute `/base3/`-Pfade.

Bis Juli 2026 lagen beide Spiele hier in einem gemeinsamen Repo. Der alte Stand
steckt in der Git-Historie vor Commit `405f403c`.
