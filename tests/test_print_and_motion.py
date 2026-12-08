"""Tests für Bewegung-reduziert und Druckausgabe.

Zwei Zustände, die im Browser kaum jemand prüft und die trotzdem echte Nutzer
treffen:

1. `prefers-reduced-motion: reduce` — der Block schaltet `animation: none`.
   Elemente, die ihren Startzustand mit `opacity: 0` definieren und erst durch
   die Animation sichtbar werden, bleiben dann dauerhaft unsichtbar.
2. Drucken — Papier ist weiß, und Browser drucken Hintergründe nicht. Die
   hellen Textfarben (#f1f5f9 …) landen damit auf weißem Papier.
"""

import re
from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent
HTML = (BASE3 / "index.html").read_text(encoding="utf-8")
STYLE = HTML[HTML.index("<style>") + len("<style>"):HTML.index("</style>")]

NOT_FOUND = (BASE3 / "404.html").read_text(encoding="utf-8")
NOT_FOUND_STYLE = NOT_FOUND[
    NOT_FOUND.index("<style>") + len("<style>"):NOT_FOUND.index("</style>")
]


def _block(header_regex: str, css: str = STYLE) -> str:
    """Den Inhalt eines @media-Blocks über Klammerzählung holen."""
    match = re.search(header_regex, css)
    if not match:
        return ""
    start = css.index("{", match.start())
    depth, i = 0, start
    while i < len(css):
        if css[i] == "{":
            depth += 1
        elif css[i] == "}":
            depth -= 1
            if depth == 0:
                return css[start + 1:i]
        i += 1
    raise AssertionError(f"Block {header_regex} ist nicht geschlossen")


def _rules(css: str) -> list[tuple[str, str]]:
    """(Selektor, Deklarationen) — Kommentare aus dem Selektor entfernt."""
    rules = []
    for match in re.finditer(r"([^{}]+)\{([^}]*)\}", css):
        selector = re.sub(r"/\*.*?\*/", "", match.group(1), flags=re.S)
        selector = " ".join(selector.split())
        if selector:
            rules.append((selector, match.group(2).strip()))
    return rules


def _animated_but_hidden() -> set[str]:
    """Selektoren, die ohne Animation unsichtbar blieben (opacity: 0 + forwards)."""
    found = set()
    for selector, body in _rules(STYLE):
        if re.search(r"opacity:\s*0\s*;", body) and re.search(r"animation:[^;]*forwards", body):
            found.add(" ".join(selector.split()))
    return found


def test_there_are_animated_intro_rules_to_guard():
    """Selbsttest: ohne diese Regeln prüft der Test unten nichts."""
    assert _animated_but_hidden(), "keine animierten opacity:0-Selektoren gefunden"


def test_reduced_motion_keeps_animated_content_visible():
    reduced = _block(r"@media\s*\(prefers-reduced-motion:\s*reduce\)")
    assert reduced, "kein prefers-reduced-motion-Block"
    assert "animation: none" in reduced
    missing = []
    for selector in sorted(_animated_but_hidden()):
        pattern = re.escape(selector) + r"[^{}]*\{[^}]*opacity:\s*1"
        if not re.search(pattern, reduced):
            missing.append(selector)
    assert not missing, (
        "unter prefers-reduced-motion bleibt unsichtbar (Startzustand opacity: 0, "
        f"Animation aus): {missing}"
    )


def test_print_block_exists_and_inverts_the_palette():
    css = _block(r"@media\s*print")
    assert css, "kein @media print-Block — heller Text landet auf weißem Papier"
    assert re.search(r"background:\s*#fff", css), "Druckhintergrund nicht auf Weiß gesetzt"
    # Text muss auf Papier dunkel sein, nicht hell
    assert re.search(r"--color-text-primary:\s*#1[0-9a-f]{2}", css, re.I), (
        "Textfarben werden für den Druck nicht abgedunkelt"
    )


def test_print_block_suppresses_decorations():
    css = _block(r"@media\s*print")
    for decor in ("body::before", ".top-nav", ".hero-badge"):
        assert decor in css, f"{decor} fehlt in den Print-Regeln (Deko/Interaktion auf Papier)"


def test_print_makes_gradient_headline_visible():
    """Die h1 bekommt ihre Farbe aus background-clip: text.

    Die Füllung ist transparent, die Farbe lebt im Verlaufs-Hintergrund — und
    den druckt ein Browser nicht. Ohne eine eigene Füllung im Print-Block
    bliebe die Überschrift unsichtbar; im erzeugten PDF war oberhalb des
    Untertitels alles weiß.
    """
    gradient = [
        " ".join(selector.split())
        for selector, body in _rules(STYLE)
        if "background-clip: text" in body
    ]
    assert gradient, "kein Gradient-Text gefunden — der Test prüft nichts"
    css = _block(r"@media\s*print")
    assert "-webkit-text-fill-color" in css, (
        "Gradient-Text hat im Druck keine eigene Füllung und wäre auf Papier "
        "unsichtbar"
    )
    assert re.search(r"background:\s*none", css), (
        "der Verlauf selbst muss im Druck weg, er würde Tinte kosten"
    )


def test_print_keeps_light_variant_colors_readable():
    """Buttons, Pills und Labels haben helle Farben für den dunklen Schirm.

    Im PDF (printBackground aus, per Pixelmessung geprüft 2026-12-07) war
    der Text der Spiel-Buttons weiß auf weiß (0 dunkle Pixel in der
    Textbox), die hellblauen Pills/Labels (#bfdbfe/#c7d2fe, ~1,6:1 auf
    Weiß) und die Amber-Hinweisbox praktisch unleserlich. Der Print-Block
    muss diese Variantenfarben dunkel überschreiben; die
    Akzent-Variablen werden dort auf drucktaugliche Werte gesetzt
    (betrifft .stat-value, .faq a und die Footer-Links).
    """
    css = _block(r"@media\s*print")
    assert css, "kein @media print-Block"
    for selector in (
        ".play-btn",
        ".version-pill",
        ".whats-new-label",
        ".platform-label",
        ".how-to-label",
        ".dev-status-note",
    ):
        assert selector in css, (
            f"{selector} fehlt im Print-Block (helle Farbe auf Papier)"
        )
    assert re.search(
        r"\.play-btn[^{}]*\{[^}]*color:\s*#111\s*!important", css, re.S
    ), "die weißen Button-Texte brauchen ein !important, sonst gewinnen die Varianten-Regeln"
    assert re.search(r"--color-accent-hover:\s*#111", css)
    assert re.search(r"--color-accent-primary:\s*#[0-9a-f]{6}", css, re.I)


def test_forced_colors_makes_gradient_headline_visible():
    """Dieselbe Gradient-h1 wie im Druck-Test, aber für Windows-Hochkontrast.

    Im forced-colors-Modus fallen Hintergründe weg; die h1 hat eine
    transparente Füllung und bekommt ihre Farbe aus dem Verlauf. Chrome
    zieht die Füllung zwar auf CanvasText nach (per Pixelmessung mit
    Playwright `forcedColors: active` geprüft: schwarze Schrift auf Weiß,
    annähernd gleich viele Textpixel wie ohne Modus) — aber das ist
    Engine-Verhalten, kein Autoren-Versprechen, und andere Engines sind
    da nicht einheitlich. Deshalb wie im Print-Block eine eigene Füllung:
    `currentColor` wird zu CanvasText erzwungen.
    """
    gradient = [
        " ".join(selector.split())
        for selector, body in _rules(STYLE)
        if "background-clip: text" in body
    ]
    assert gradient, "kein Gradient-Text gefunden — der Test prüft nichts"
    css = _block(r"@media\s*\(forced-colors:\s*active\)")
    assert css, "kein @media (forced-colors: active)-Block"
    flat = " ".join(css.split())
    for selector in gradient:
        assert selector in flat, (
            f"{selector} fehlt im forced-colors-Block und bliebe dort "
            "ohne eigene Füllung"
        )
    assert "-webkit-text-fill-color" in css
    assert re.search(r"background:\s*none", css)


def test_forced_colors_keeps_button_boundaries():
    """Die Play-Buttons (Farbverlauf, border: none) verlieren im
    Hochkontrastmodus Hintergrund UND Begrenzung — im Screenshot standen
    sie als nackter Linktext da („Profil speichern" ohne Rahmen).
    Der forced-colors-Block muss ihnen eine CanvasText-Begrenzung geben."""
    css = _block(r"@media\s*\(forced-colors:\s*active\)")
    assert css, "kein @media (forced-colors: active)-Block"
    assert re.search(r"\.play-btn\s*\{[^}]*border:\s*1px solid CanvasText", css), (
        "Play-Buttons ohne Begrenzung im forced-colors-Modus — als Schaltflächen nicht erkennbar"
    )


def test_reduced_transparency_disables_blur_and_opacifies_glass():
    """Unter prefers-reduced-transparency muss der Backdrop-Blur aus sein
    und das Glas deckender — gemessen lief blur(12px) vorher auch mit der
    Präferenz weiter (CDP-Emulation, matchMedia true)."""
    css = _block(r"@media\s*\(prefers-reduced-transparency:\s*reduce\)")
    assert css, "kein @media (prefers-reduced-transparency: reduce)-Block"
    assert re.search(r"backdrop-filter:\s*none\s*!important", css), (
        "Blur bleibt unter reduzierter Transparenz aktiv"
    )
    assert "--color-bg-glass: rgba(20, 28, 58, 0.92)" in css, (
        "Glasflächen bleiben durchscheinend statt deckend"
    )


def test_more_contrast_strengthens_muted_text_and_borders():
    """Unter prefers-contrast: more muss der gedämpfte Text auf die
    Sekundärstufe springen und die Rahmen deutlich deckender werden
    (Border gegen Glas-Hintergrund gemessen 3,7:1 statt ~1,1:1)."""
    css = _block(r"@media\s*\(prefers-contrast:\s*more\)")
    assert css, "kein @media (prefers-contrast: more)-Block"
    assert "--color-text-muted: #cbd5e1" in css, (
        "Gedämpfter Text bleibt unter der Präferenz auf der Muted-Stufe"
    )
    treffer = re.search(r"--color-border:\s*rgba\(\d+,\s*\d+,\s*\d+,\s*([\d.]+)\)", css)
    assert treffer and float(treffer.group(1)) >= 0.5, (
        "Rahmen bleiben unter der Präferenz nahezu unsichtbar (Alpha 0.16)"
    )


def test_reduced_motion_disables_smooth_scroll():
    """scroll-behavior läuft nicht über transition/animation — ohne eigene
    Regel scrollte es unter reduced-motion weiter sanft (gemessen:
    computed 'smooth' bei emulierter Präferenz). Skip-Link und Anker
    müssen für diese Nutzer springen statt gleiten."""
    css = _block(r"@media\s*\(prefers-reduced-motion:\s*reduce\)")
    assert css, "kein @media (prefers-reduced-motion: reduce)-Block"
    assert re.search(r"html\s*\{[^}]*scroll-behavior:\s*auto", css), (
        "scroll-behavior bleibt unter reduced-motion aktiviert"
    )


def test_safe_area_insets_and_text_size_adjust():
    """viewport-fit=cover + Standalone-PWA: Ohne Safe-Area-Polster an der
    Leiste rutscht die Marke in Landscape unter die Dynamic Island;
    ohne text-size-adjust bläht iOS Safari Text im Querformat auf."""
    nav = HTML.split(".top-nav {", 1)[1].split("}", 1)[0]
    assert "env(safe-area-inset-top)" in nav, "Leiste ohne Safe-Area-Abstand oben"
    assert "env(safe-area-inset-left)" in nav and "env(safe-area-inset-right)" in nav, (
        "Leiste ohne Safe-Area-Abstand an den Seiten (Landscape-Notch)"
    )
    assert "-webkit-text-size-adjust: 100%" in HTML, "iOS-Text-Inflation nicht unterbunden"
    assert re.search(r"html\s*\{[^}]*text-size-adjust:\s*100%", HTML), (
        "Standard-text-size-adjust fehlt"
    )
    html_regel = HTML.split("html {", 1)[1].split("}", 1)[0]
    assert "overscroll-behavior: none" in html_regel, (
        "Pull-to-Refresh lädt im Standalone-Modus die Seite neu (Formularzustand weg); "
        "die Kurzform sperrt auch horizontales Swipe-Navigieren aus Versehen"
    )
    assert "-webkit-tap-highlight-color: transparent" in html_regel, (
        "UA-Tap-Flash (Android-Blau/grau) nicht abgeschaltet"
    )
    # Hauptinhalt und Footer brauchen dieselben Abstände: In Landscape
    # (Inset 47 px) lagen Seitenpolster von 36 px unter der Dynamic Island,
    # im Standalone-Betrieb ragt der Home-Indikator in den Footer-Text.
    main = HTML.split(".main-content {", 1)[1].split("}", 1)[0]
    assert "env(safe-area-inset-left)" in main and "env(safe-area-inset-right)" in main, (
        "Hauptinhalt ohne Safe-Area-Abstände an den Seiten"
    )
    footer = HTML.split(".footer {", 1)[1].split("}", 1)[0]
    assert "env(safe-area-inset-bottom)" in footer, "Footer ohne Safe-Area-Abstand unten"


def test_faq_links_react_on_hover():
    """Die FAQ ist die linkreichste Sektion — Hover muss sich merken.

    `.faq a:hover` war ein Noop (gleiche Farbe wie `.faq a`). An der
    berechneten Style ist gemessen: weder Farbe noch Dekoration änderten sich,
    während Navi- und Footer-Links reagieren.

    Der Normalzustand war übrigens auch zu dunkel: #6366f1 auf der Glas-Karte
    sind 4.0:1, unter AA — siehe check-contrast.py.
    """
    rules = dict(_rules(STYLE))
    base = rules.get(".faq a")
    hover = rules.get(".faq a:hover")
    assert base is not None, ".faq a fehlt"
    assert hover is not None, ".faq a:hover fehlt"
    assert " ".join(hover.split()) != " ".join(base.split()), (
        ".faq a:hover ist ein No-op — kein Hover-Feedback in der linkreichsten "
        "Sektion"
    )


def test_print_keeps_cards_whole_and_shows_link_targets():
    css = _block(r"@media\s*print")
    assert "break-inside: avoid" in css, "Karten dürfen nicht über Seiten umbrechen"
    assert re.search(r"a\[href\^=\"http\"\]::after", css), "Link-Ziele werden nicht ausgedruckt"


def test_print_stacks_game_cards_and_skips_previews():
    """Nebeneinander war jede Spielkarte 852 px hoch (76 % einer A4-Seite,
    Feature-Spalten ~125 px) — die „Was ist neu“-Seite blieb zu 75 % leer,
    weil die Karten nicht mehr darauf passten (am PDF gemessen). Gestapelt
    und ohne Vorschau-Bild passen beide Karten auf die Folgeseiten."""
    css = _block(r"@media\s*print")
    assert re.search(r"\.games-grid\s*\{[^}]*grid-template-columns:\s*1fr", css), (
        "Print: Spiele-Karten müssen gestapelt stehen (1 Spalte)"
    )
    assert re.search(r"\.game-preview\s*\{[^}]*display:\s*none", css), (
        "Print: Vorschau-Bild der Spielkarte wird nicht gedruckt"
    )


def test_print_block_uses_block_layout_not_flex():
    """Flex-Spalten (body/.main-content) fragmentieren in Chromium falsch:
    Die letzte FAQ-Karte und der Footer wurden an dieselbe Stelle gemalt
    (Kollisionen im PDF-Textlayer gemessen, Sichtprobe Seite 5). Im Druck
    muss beides Block sein — der einzige Fix, der alle Kollisionen beseitigt,
    ohne Grid oder break-inside anzufassen."""
    css = _block(r"@media\s*print")
    assert re.search(r"body\s*,\s*\.main-content\s*\{\s*display:\s*block", css), (
        "Print: body/.main-content müssen Block sein (Flex-Fragmentierung malt Überlagerungen)"
    )


def test_print_schreibt_auch_die_footer_ziele_mit():
    """Der Footer liegt außerhalb von <main> — die Regel darf nicht nur main decken.

    Am erzeugten PDF gemessen: die letzte Zeile der Seite (GitHub, Feedback,
    beide Demos, die beiden Repos) erschien als bloßer Text, ohne Ziel. Auf
    Papier ist so kein Link erreichbar.
    """
    css = _block(r"@media\s*print")
    assert re.search(r"\.footer\s+a\[href\]::after", css), (
        "Footer-Links werden ohne Ziel ausgedruckt — der Footer liegt "
        "außerhalb von <main>"
    )


# ------------------------------------------------------------ 404-Seite
def test_not_found_links_the_favicon():
    """Ohne Icon-Links fragt der Browser /favicon.ico am Host-Wurzelpfad an.

    Dort gibt es nichts — jede Fehlerseite erzeugte damit einen Konsolen-404.
    """
    assert re.search(r"<link[^>]+rel=\"shortcut icon\"", NOT_FOUND), (
        "404.html verlinkt kein Favicon"
    )


def test_not_found_print_keeps_text_readable():
    """Die Fehlerseite druckt nur mit umgestellten Token.

    Früher blieben .hint/p auf #8a98b8 (2.89:1) und die 404-Zahl auf #818cf8
    (2.98:1) — beides auf weiß kaum lesbar, am PDF gemessen.
    """
    css = _block(r"@media\s*print", NOT_FOUND_STYLE)
    assert "--color-text-muted: #444" in css, "Print: text-muted bleibt zu hell"
    assert "--color-bg-glass: #fff" in css, "Print: Glas-Karte bleibt dunkel"
    assert re.search(r"\.code\s*\{\s*color:\s*#111", css), (
        "Print: die 404-Zahl bleibt zu hell"
    )
    assert re.search(r"a\.card\[href\]::after", css), (
        "Print: Link-Ziele fehlen (auch der relative Startseiten-Link)"
    )
    assert "overflow-wrap" in css, "Print: die URL läuft über den Kartenrand"