"""Tests für die gestützten Schriften (Zeichenmenge und Gewichtsbereich).

Hintergrund: beide woff2 liegen per `<link rel="preload">` auf dem kritischen
Pfad. Gestützt auf die tatsächlich genutzten Zeichen waren es 29,7 KB statt
40,8 KB — die Differenz lädt sonst jeder Besucher mit.

Zwei Fallen, die diese Tests schließen:

1. Ein neu ins Markup aufgenommener Buchstabe ohne Neu-Stützung fällt
   stillschweigend auf die Systemschrift zurück (anders gestylt, manchmal
   auch eine Leerstelle).
2. Die `@font-face`-Regel darf die fvar-Achse des Fonts nicht schmaler
   deklarieren als sie ist — der Browser klemmt `font-weight`-Werte dann
   still auf den Rand (Outfit war 300–800 deklariert, hat 100–900; JetBrains
   Mono 400–600 bei 400–800).
"""

import importlib.util
import re
import sys
from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent
FONT_DIR = BASE3 / "assets" / "fonts"
HTML = (BASE3 / "index.html").read_text(encoding="utf-8")

_spec = importlib.util.spec_from_file_location("subset_fonts", BASE3 / "scripts" / "subset-fonts.py")
assert _spec is not None and _spec.loader is not None
sf = importlib.util.module_from_spec(_spec)
sys.modules["subset_fonts"] = sf
_spec.loader.exec_module(sf)

FACE_RE = re.compile(r"@font-face\s*\{(?P<body>.*?)\}", re.S)
WOFF2_MAGIC = b"wOF2"

# Jede Datei im Repo mit einer @font-face-Regel — abgeleitet, nicht gelistet.
# Die Fehler in 404.html (Outfit 300–800 statt 100–900, JetBrains Mono 400–600
# statt 400–800) blieben unentdeckt, weil nur index.html gelesen wurde —
# gemessen klemmte 900 auf 800 und 700/800 auf 600. Eine vierte Seite mit
# Schriftregeln soll nicht wieder still mitwandern.
FONT_SEITEN = tuple(
    sorted(
        str(p.relative_to(BASE3))
        for p in BASE3.rglob("*.html")
        if "@font-face" in p.read_text(encoding="utf-8")
    )
)


def _pfad(face: dict) -> Path:
    """Dateipfad einer url()-Schrift relativ zur Quellseite.

    Absolute Pfade (/base3/assets/... — so steht es in 404.html, weil die
    Fehlerseite auf beliebiger URL-Tiefe ausgeliefert wird) sind
    seitenrelativ zum Repo-Root zu lesen, relative gegen das Verzeichnis
    der Quellseite (404: ./…, OG-Quelle: ../…).
    """
    src = face["path"]
    if src.startswith("/"):
        rel = src.lstrip("/")
        if rel.startswith(BASE3.name + "/"):
            rel = rel[len(BASE3.name) + 1 :]
        return (BASE3 / rel).resolve()
    return ((BASE3 / face["seite"]).parent / src).resolve()


def _faces() -> list[dict]:
    """@font-face-Regeln aller Schriften-Seiten, mit Quell-Datei.

    Nicht nur index.html: 404.html und die OG-Quelle tragen eigene Regeln, und
    dort stand der Gewichtsbereich zu schmal — ohne diese Liste prüft der
    Achsen-Wächter nur die eine Seite, die schon stimmte.
    """
    out = []
    for seite in FONT_SEITEN:
        quelle = (BASE3 / seite).read_text(encoding="utf-8")
        for match in FACE_RE.finditer(quelle):
            body = match.group("body")
            src = re.search(r"url\('([^']+)'\)", body)
            local = re.search(r"local\('([^']+)'\)", body)
            family = re.search(r"font-family:\s*'([^']+)'", body)
            weight = re.search(r"font-weight:\s*([\d ]+);", body)
            assert weight and (src or local), f"{seite}: unvollständige @font-face-Regel: {body[:80]}"
            out.append(
                {
                    "seite": seite,
                    "family": family.group(1) if family else None,
                    "path": src.group(1) if src else None,
                    "kind": "url" if src else "local",
                    "weights": [int(w) for w in weight.group(1).split()],
                    "body": body,
                }
            )
    return out


def test_jede_datei_ist_woff2_und_unter_dem_budget():
    """Die Schriften sind der größte Posten auf dem kritischen Pfad."""
    dateien = sorted(FONT_DIR.glob("*.woff2"))
    assert len(dateien) == 2, f"erwartet zwei Schriften, gefunden: {[d.name for d in dateien]}"
    for datei in dateien:
        assert datei.read_bytes()[:4] == WOFF2_MAGIC, f"{datei.name} ist kein woff2"
    gesamt = sum(d.stat().st_size for d in dateien)
    assert gesamt <= 45 * 1024, (
        f"Schriften zusammen {gesamt/1024:.1f} KB — über dem Budget von 45 KB. "
        "scripts/subset-fonts.py läuft noch nicht oder die Zeichenmenge ist gewachsen."
    )


def test_jedes_genutzte_zeichen_ist_im_font():
    """Nur Symbole/Emoji dürfen auf die Systemschrift ausweichen."""
    cmap = {}
    for datei in FONT_DIR.glob("*.woff2"):
        cmap[datei.name] = sf._cmap(datei)
    gemeinsam = set().union(*cmap.values())

    fehlend = [
        z for z in sf.used_characters()
        if ord(z) not in gemeinsam and ord(z) not in sf.AUSNAHMEN
    ]
    assert not fehlend, (
        "Zeichen werden gerendert, haben aber keine Glyphe: "
        f"{''.join(sorted(fehlend))!r} — scripts/subset-fonts.py neu laufen lassen"
    )


def test_die_zeichenmenge_kommt_aus_dem_markup():
    """Ein Listing im Skript würde bei jeder Markup-Änderung ins Leere laufen."""
    zeichen = sf.used_characters()
    assert "ß" in zeichen and "—" in zeichen, "Grundzeichen fehlen"
    assert len(zeichen) < 200, f"{len(zeichen)} Zeichen — die Menge ist nicht aus dem Markup gekommen"


def test_extraction_verschlingest_keinen_css_wortschatz():
    """Im HTML-Kommentar über dem Preload steht „inline-<style>".

    Wird zuerst nach <style>-Blöcken gesucht, nimmt der Ausdruck den Kommentar
    in den Block — und damit CSS-Wortschatz (und Buchstaben wie J/Y) in die
    Zeichenmenge. Genau das ist passiert; die Reihenfolge muss kleben.
    """
    zeichen = sf.used_characters()
    for wort in ("font-weight", "color:", "display", "@media"):
        assert wort not in zeichen, f"CSS-Wortschatz „{wort}“ ist in der Zeichenmenge gelandet"


def test_gewichtsbereich_deckt_die_achse_ab():
    """Eine zu schmale @font-face-Regel klemmt font-weight still.

    Gilt für jede Schriftseite, nicht nur index.html: 404.html hatte Outfit
    300–800 bei einer Achse von 100–900 und JetBrains Mono 400–600 bei
    400–800 — gemessen renderten 900 und 700/800 auf dem Randwert, nicht auf
    dem angefragten Gewicht.
    """
    for face in _faces():
        if face["kind"] == "local":
            # Lokale Metrik-Fallbacks haben keine Datei und keine fvar-Achse;
            # ihre Overrides prüft test_lokale_fallbacks_tragen_die_webfont_metrik.
            continue
        pfad = _pfad(face)
        assert pfad.is_file(), f"{face['seite']}: {face['path']} fehlt"
        bereich = sf._gewichtsbereich(pfad).split()
        lo, hi = int(bereich[0]), int(bereich[-1])
        assert face["weights"][0] <= lo and face["weights"][-1] >= hi, (
            f"{face['seite']}: {pfad.name} Regel {face['weights']} deckt die Achse "
            f"{lo}–{hi} nicht ab — font-weight würde geklemmt"
        )


def test_lokale_fallbacks_tragen_die_webfont_metrik():
    """Jede Webfont-Familie jeder Schriftseite braucht ein lokales
    Metrik-Fallback-Gesicht, dessen Override-Summe (ascent+descent+gap)
    der hhea-Linienmetrik der echten Datei entspricht — Erwartung aus
    der Datei abgeleitet, nicht hartcodiert. Hintergrund: Kalt geladen
    sprang die Seite live um CLS 0,21, weil die Systemschrift enger
    läuft als Outfit (normal-Zeilenhöhe ~115 % statt 126 %); ohne
    diesen Guard veraltet der Schutz still, sobald eine Schrift wechselt.
    """
    from fontTools.ttLib import TTFont

    faces = _faces()
    for face in faces:
        if face["kind"] != "url":
            continue
        fallback = next(
            (
                f for f in faces
                if f["kind"] == "local"
                and f["seite"] == face["seite"]
                and f["family"] == f"{face['family']} Fallback"
            ),
            None,
        )
        assert fallback, f"{face['seite']}: kein lokales Fallback-Gesicht für {face['family']}"
        pfad = _pfad(face)
        font = TTFont(pfad)
        upm = font["head"].unitsPerEm
        hhea = font["hhea"]
        erwartet = (hhea.ascent - hhea.descent + hhea.lineGap) / upm * 100
        summe = 0.0
        for key in ("ascent-override", "descent-override", "line-gap-override"):
            treffer = re.search(rf"{key}:\s*([\d.]+)%", fallback["body"])
            assert treffer, f"{face['seite']}: {fallback['family']} ohne {key}"
            summe += float(treffer.group(1))
        # size-adjust skaliert auch die Override-Metriken mit (gemessen:
        # 72 px Schrift → 88 statt 91 px Zeilenhöhe) — maßgeblich ist die
        # wirksame Summe, also Overrides × size-adjust.
        adjust = re.search(r"size-adjust:\s*([\d.]+)%", fallback["body"])
        wirksam = summe * (float(adjust.group(1)) / 100 if adjust else 1.0)
        assert abs(wirksam - erwartet) <= 1.0, (
            f"{face['seite']}: {fallback['family']} wirksame Linienmetrik {wirksam:.1f}% "
            f"(Overrides {summe:.1f}%) != Webfont {erwartet:.1f}% ({pfad.name}) — der Font-Swap würde wieder schieben"
        )


def test_check_läuft_durch():
    """`--check` prüft die abgelegten Dateien ohne sie zu schreiben."""
    import subprocess

    ergebnis = subprocess.run(
        [sys.executable, str(BASE3 / "scripts" / "subset-fonts.py"), "--check"],
        capture_output=True, text=True,
    )
    assert ergebnis.returncode == 0, ergebnis.stderr
    assert "SUBSET OK" in ergebnis.stderr
