#!/usr/bin/env python3
"""Zieht die Versionen auf der Seite auf die neuesten Releases der Spiele nach.

Fragt GitHub nach dem neuesten Release von schach9x9 und trischach und setzt
Version und Datum in index.html (Spielkarte, „Was ist neu“-Label, JSON-LD),
die lastmod-Daten in sitemap.xml und zählt CACHE_VERSION in sw.js hoch.

Die „Was ist neu“-Texte bleiben Handarbeit: Release-Notes sind für Entwickler
geschrieben, die Seite ist für Spieler. Das Skript erinnert daran.

Aufruf: python3 scripts/sync-versions.py [--check]
"""

import argparse
import datetime
import importlib.util
import re
import sys
from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent
OWNER = "bumblei3"
GAMES = {"Schach9x9": "schach9x9", "Trischach": "trischach"}
VER = r"\d+\.\d+\.\d+"
DATE = r"\d{4}-\d{2}-\d{2}"

_spec = importlib.util.spec_from_file_location(
    "check_release_drift", BASE3 / "scripts" / "check-release-drift.py"
)
drift = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drift)


def _replace(pattern: str, repl: str, text: str) -> str:
    """Ersetzt genau eine Stelle. Fehlt sie, hat sich das Markup geändert."""
    new, count = re.subn(pattern, repl, text, count=1)
    if not count:
        raise ValueError(f"Stelle nicht gefunden: {pattern}")
    return new


def patch_index(html: str, label: str, version: str, date: str) -> str:
    html = _replace(
        rf'(id="{GAMES[label]}">(?:(?!</article>)[\s\S])*?class="version-pill">)v{VER} · {DATE}<',
        rf"\g<1>v{version} · {date}<", html,
    )
    html = _replace(
        rf'(class="whats-new-label">{label} · )v{VER}<', rf"\g<1>v{version}<", html
    )
    return _replace(
        rf'("name": "{label}"[\s\S]*?"softwareVersion": ")v{VER}(",\s*"datePublished": "){DATE}"',
        rf'\g<1>v{version}\g<2>{date}"', html,
    )


def patch_sitemap(xml: str, path: str, date: str) -> str:
    return _replace(
        rf"(github\.io/{path}/</loc>\s*<lastmod>){DATE}<", rf"\g<1>{date}<", xml
    )


def bump_cache(sw: str) -> str:
    """Ohne neue Version installiert der Browser den Service Worker nicht neu."""
    current = int(re.search(r"CACHE_VERSION = 'v(\d+)'", sw).group(1))
    return _replace(r"CACHE_VERSION = 'v\d+'", f"CACHE_VERSION = 'v{current + 1}'", sw)


def main(argv: list[str] | None = None, root: Path = BASE3) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="nur prüfen, nichts schreiben (Exit 1 bei Abweichung)"
    )
    args = parser.parse_args(argv)

    index, sitemap, sw = (root / name for name in ("index.html", "sitemap.xml", "sw.js"))
    old = index.read_text(encoding="utf-8")
    new, xml = old, sitemap.read_text(encoding="utf-8")
    changed = []
    for label, repo in GAMES.items():
        try:
            version, date = drift.fetch_latest(OWNER, repo)
        except (OSError, ValueError) as error:
            print(f"FEHLER: {label} nicht abfragbar: {error}", file=sys.stderr)
            return 1
        if not date:
            print(f"FEHLER: {label} v{version} hat kein Release-Datum", file=sys.stderr)
            return 1
        before = new
        new = patch_index(new, label, version, date)
        xml = patch_sitemap(xml, repo, date)
        if new != before:
            changed.append(label)
        print(f"{label}: v{version} ({date}) {'neu' if new != before else 'aktuell'}")

    if not changed:
        return 0
    if args.check:
        print(f"VERALTET: {', '.join(changed)}", file=sys.stderr)
        return 1
    index.write_text(new, encoding="utf-8")
    today = datetime.date.today().isoformat()
    sitemap.write_text(patch_sitemap(xml, "base3", today), encoding="utf-8")
    sw.write_text(bump_cache(sw.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Geschrieben. Jetzt „Was ist neu“ in index.html von Hand anpassen: {', '.join(changed)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
