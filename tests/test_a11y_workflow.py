"""Der axe-Gate muss die /base3/-URL scannen und beide Seiten abdecken.

Gleiche Fehlerklasse wie bei Lighthouse: Der Scan lief auf `/`, die Seite
referenziert aber `/base3/...` — Schriften, Manifest und Service Worker
antworteten mit 404, und `page.goto('/')` hätte bei einem Server ab Wurzel
sogar ein Verzeichnislisting geprüft (ohne Verstöße, also grün).
"""

from __future__ import annotations

from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent


def test_playwright_serves_the_pages_path():
    text = (BASE3 / "playwright.config.js").read_text(encoding="utf-8")
    assert "baseURL: 'http://localhost:8765'" in text, (
        "playwright.config.js braucht die Origin als baseURL — die /base3/-Pfade "
        "stehen in der Spec"
    )
    assert "--directory .lh" in text, "der Server muss den .lh-Baum ausliefern"
    assert "ln -sfn" in text and ".lh/base3" in text, (
        "das Repo muss unter .lh/base3 ausgelegt werden"
    )


def test_axe_spec_scans_both_delivered_pages():
    spec = (BASE3 / "tests" / "a11y.spec.js").read_text(encoding="utf-8")
    assert "'/base3/'" in spec, "die Startseite wird nicht unter /base3/ gescannt"
    assert "'/base3/404.html'" in spec, "404.html wird nicht gescannt"
    assert "expect(page.url())" in spec, (
        "der Scan prüft nicht, dass er die angeforderte URL geladen hat"
    )
    assert "toHaveText(marker)" in spec, (
        "der Scan prüft nicht, dass er UNSERE Seite geladen hat — eine 404 des "
        "Servers hätte dieselbe URL"
    )


def test_every_browser_spec_is_registered_in_test_match():
    """Eine neue *.spec.js ohne Eintrag in testMatch läuft nie — Playwright
    meldet dann nicht einmal eine fehlende Datei, die Suite bleibt grün
    und die Spec ist tot. Die Liste kommt aus dem Repo (glob), nicht aus
    einer zweiten Hand-Liste, die selbst veralten würde."""
    import re

    config = (BASE3 / "playwright.config.js").read_text(encoding="utf-8")
    # Pro Zeile parsen: Die beiden Projekt-Pattern enden unterschiedlich
    # ("/," vs "/ },") — ein dateiweites Regex fräße beide zu einem Muster.
    muster = []
    for zeile in config.splitlines():
        treffer = re.search(r"testMatch:\s*/(.+)/\s*[,}]", zeile)
        if treffer:
            muster.append(re.compile(treffer.group(1)))
    assert muster, "playwright.config.js braucht ein testMatch-Muster"
    specs = sorted((BASE3 / "tests").glob("*.spec.js"))
    assert specs, "keine Browser-Specs gefunden"
    for spec in specs:
        assert any(m.search(spec.name) for m in muster), (
            f"{spec.name} steht in keinem testMatch von playwright.config.js — "
            "die Spec würde nie laufen"
        )


def test_browser_install_docs_match_config_projects():
    """README und a11y.yml müssen jeden Browser aus playwright.config.js
    installieren. Sonst folgt ein frischer Clone der README und
    `npx playwright test` scheitert an fehlenden Executables — genau so
    war es, als nur noch Chromium in der Anleitung stand, obwohl WebKit
    und Firefox längst eigene Projekte hatten."""
    import re

    config = (BASE3 / "playwright.config.js").read_text(encoding="utf-8")
    projekte = re.findall(r"name:\s*'([^']+)'", config)
    assert projekte, "keine Projekte in playwright.config.js gefunden"
    quellen = {
        "README.md": (BASE3 / "README.md").read_text(encoding="utf-8"),
        "a11y.yml": (BASE3 / ".github/workflows/a11y.yml").read_text(encoding="utf-8"),
    }
    for label, text in quellen.items():
        install_zeilen = [
            zeile for zeile in text.splitlines() if "playwright install" in zeile
        ]
        assert install_zeilen, f"{label}: keine playwright-install-Zeile gefunden"
        for projekt in projekte:
            assert any(
                re.search(rf"\b{re.escape(projekt)}\b", zeile) for zeile in install_zeilen
            ), f"{label}: Browser '{projekt}' wird nicht installiert"
