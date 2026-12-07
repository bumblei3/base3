"""Tests für die selbst gehosteten Schriften (kein Netz, keine Google-Referenz).

Hintergrund: die Seite lud ihre Schriften als render-blockende CSS von
fonts.googleapis.com — ein Cross-Origin-Request vor dem ersten Paint und eine
IP-Übermittlung an Google. Diese Tests halten den Zustand "alles lokal" fest,
damit die Abhängigkeit nicht unbemerkt zurückkommt.
"""

import re
from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent
FONT_DIR = BASE3 / "assets" / "fonts"
HTML = (BASE3 / "index.html").read_text(encoding="utf-8")

FACE_RE = re.compile(r"@font-face\s*\{(?P<body>.*?)\}", re.S)
WOFF2_MAGIC = b"wOF2"


def _faces() -> list[dict]:
    """Alle @font-face-Regeln inkl. der lokalen Metrik-Fallbacks.

    ``kind == "url"``: echte Schriftdatei (self-hosted woff2).
    ``kind == "local"``: Metrik-Fallback per src: local() — keine Datei,
    kein Deploy-Artefakt; Datei-Prüfungen gelten nur für url-Gesichter.
    """
    out = []
    for match in FACE_RE.finditer(HTML):
        body = match.group("body")
        family = re.search(r"font-family:\s*'([^']+)'", body)
        weight = re.search(r"font-weight:\s*([\d ]+)", body)
        src = re.search(r"url\('([^']+)'\)", body)
        local = re.search(r"local\('([^']+)'\)", body)
        assert family and weight and (src or local), f"unvollständige @font-face-Regel: {body[:80]}"
        out.append(
            {
                "family": family.group(1),
                "weights": [int(w) for w in weight.group(1).split()],
                "path": src.group(1) if src else None,
                "kind": "url" if src else "local",
                "body": body,
            }
        )
    return out


def _url_faces() -> list[dict]:
    return [f for f in _faces() if f["kind"] == "url"]


def test_no_third_party_font_references():
    for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
        assert host not in HTML, f"{host} ist wieder im Markup"


def test_no_external_stylesheet_blocks_the_render():
    """Third-Party-CSS blockiert den ersten Paint — der Grund für das Self-Hosting."""
    links = re.findall(r"<link[^>]+>", HTML)
    for link in links:
        if 'rel="stylesheet"' in link or ('rel="preload"' in link and 'as="style"' in link):
            href = re.search(r'href="([^"]+)"', link)
            assert href and not href.group(1).startswith(("http://", "https://")), (
                f"externe, render-blockende Stylesheet-Referenz: {link[:90]}"
            )


def test_every_font_face_file_exists_and_is_woff2():
    faces = _url_faces()
    assert faces, "keine @font-face-Regeln gefunden"
    for face in faces:
        path = (BASE3 / face["path"].lstrip("./")).resolve()
        assert path.is_file(), f"{face['path']} fehlt"
        assert path.read_bytes()[:4] == WOFF2_MAGIC, f"{path.name} ist kein woff2"


def test_no_orphan_font_files():
    """Jede abgelegte Schrift muss auch benutzt werden — sonst wandert Ballast mit."""
    referenced = {(BASE3 / f["path"].lstrip("./")).resolve() for f in _url_faces()}
    on_disk = {p.resolve() for p in FONT_DIR.glob("*.woff2")}
    assert on_disk == referenced, f"unbenutzt: {sorted(p.name for p in on_disk - referenced)}"
    assert on_disk, "keine Schriftdateien gefunden"


def test_declared_weight_ranges_cover_the_weights_used():
    """Ein Gewicht ohne passende @font-face-Regel wird synthetisch verfälscht."""
    without_faces = FACE_RE.sub("", HTML)
    used = {int(w) for w in re.findall(r"font-weight:\s*(\d+)", without_faces)}
    assert used, "keine font-weight-Angaben außerhalb der @font-face-Regeln gefunden"
    # Nur die echten Dateien zählen: Ein lokaler Fallback mit gleicher Achse
    # dürfte eine fehlende woff2-Regel nicht verdecken.
    declared = _url_faces()
    uncovered = [
        w
        for w in sorted(used)
        if not any(len(f["weights"]) == 2 and f["weights"][0] <= w <= f["weights"][1]
                   or w in f["weights"] for f in declared)
    ]
    assert not uncovered, f"Gewichte ohne Schrift: {uncovered}"


def test_both_families_are_declared_and_used():
    declared = {f["family"] for f in _faces()}
    assert {"Outfit", "JetBrains Mono"} <= declared
    # Verwendung = kommt in einem font-family-Stack vor (nicht nur als
    # erstes Glied — die Fallback-Gesichter stehen an zweiter Stelle).
    stacks = re.findall(r"font-family:\s*([^;]+);", FACE_RE.sub("", HTML))
    used = {fam for stack in stacks for fam in re.findall(r"'([^']+)'", stack)}
    for family in declared:
        assert family in used, f"{family} ist deklariert, wird aber nirgends verwendet"


def test_font_preloads_carry_crossorigin():
    """Ohne crossorigin verwirft Chromium die Font-Preloads („request
    credentials mode does not match") — gemessen warnt er dann bei jedem
    Laden, und nur der HTTP-Cache rettet den zweiten Fetch. Mit dem Attribut
    matcht das Preload den @font-face-Fetch: ein Fetch, keine Warnung."""
    preloads = [
        link for link in re.findall(r"<link[^>]+>", HTML)
        if 'rel="preload"' in link and 'as="font"' in link
    ]
    assert preloads, "keine Font-Preloads gefunden — der Test prüft nichts"
    for link in preloads:
        assert "crossorigin" in link, f"Font-Preload ohne crossorigin: {link}"


def test_fonts_are_part_of_the_deploy():
    """Sonst sind sie live 404 — dieselbe Falle wie bei den Favicons."""
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location(
        "check_deployed_fonts", BASE3 / "scripts" / "check-deployed.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_deployed_fonts"] = module
    spec.loader.exec_module(module)

    urls = module.expected_urls(module.DEFAULT_BASE_URL)
    for face in _url_faces():
        rel = face["path"].lstrip("./")
        assert rel in urls, f"{rel} wird nicht ausgeliefert (pages.yml-Staged-Liste)"
