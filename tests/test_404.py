"""Tests für die gebrandete 404-Seite (404.html).

GitHub Pages liefert diese Datei für unbekannte Pfade unter /base3/. Sie muss
deshalb im Deploy-Artefakt liegen (die Staged-Liste in pages.yml ist explizit —
genau diese Falle hat schon einmal Favicons live zu 404ern gemacht) und darf
selbst keine Ressourcen nachladen, die auf einer Fehlerseite entbehrlich sind.
"""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

BASE3 = Path(__file__).resolve().parent.parent
PAGE = BASE3 / "404.html"
HTML = PAGE.read_text(encoding="utf-8")

_spec = importlib.util.spec_from_file_location(
    "check_deployed_404", BASE3 / "scripts" / "check-deployed.py"
)
cd = importlib.util.module_from_spec(_spec)
sys.modules["check_deployed_404"] = cd
_spec.loader.exec_module(cd)


def test_page_exists_and_is_not_indexable():
    assert PAGE.is_file()
    assert '<meta name="robots" content="noindex' in HTML, "Fehlerseite darf nicht indexiert werden"


def test_is_not_in_the_sitemap():
    sitemap = (BASE3 / "sitemap.xml").read_text(encoding="utf-8")
    assert "404" not in sitemap


def test_is_part_of_the_deploy():
    """Sonst antwortet Pages weiter mit der generischen 404."""
    staged, _ = cd.staged_files()
    assert "404.html" in staged, "404.html fehlt in der Staged-Liste von pages.yml"
    assert "404.html" in cd.expected_urls(cd.DEFAULT_BASE_URL)


def test_has_no_third_party_dependencies():
    extern = [u for u in re.findall(r'(?:href|src)="(https?://[^"]+)"', HTML)]
    assert extern, "die 404-Seite sollte auf die Spiele verlinken"
    for url in extern:
        assert url.startswith("https://bumblei3.github.io/") or url.startswith(
            "https://github.com/bumblei3/"
        ), f"unerwartetes Ziel: {url}"
    assert "fonts.googleapis.com" not in HTML and "fonts.gstatic.com" not in HTML


def test_only_local_stylesheets_and_fonts():
    for link in re.findall(r"<link[^>]+>", HTML):
        assert 'rel="stylesheet"' not in link, "kein externes Stylesheet auf der Fehlerseite"
    for src in re.findall(r"url\('([^']+)'\)", HTML):
        if src.endswith(".woff2"):
            rel = src.lstrip("/")
            if rel.startswith(BASE3.name + "/"):
                rel = rel[len(BASE3.name) + 1 :]
            path = (BASE3 / rel).resolve()
            assert path.is_file(), f"{src} fehlt"


def test_no_relative_references():
    """Pages liefert 404.html am aufgerufenen, unbekannten Pfad aus — jede
    relative Referenz löst gegen dessen Tiefe auf. Gemessen: Auf
    /base3/tief/verschachtelt/falsch luden beide Webfonts als 404
    (…/tief/verschachtelt/assets/…, document.fonts im Fehlerzustand),
    während flache Pfade gingen. Erlaubt sind absolute URLs, absolute
    Pfade (/base3/...), data:-URIs und Fragmente — nichts Relatives."""
    refs = re.findall(r'(?:href|src)="([^"]+)"', HTML)
    refs += re.findall(r"""url\(['"]?([^)'"]+)['"]?\)""", HTML)
    assert refs, "keine Referenzen gefunden — der Guard würde nichts prüfen"
    for ref in refs:
        assert ref.startswith(("https://", "http://", "data:", "/", "#")), (
            f"relative Referenz auf der Fehlerseite: {ref} — sie würde auf "
            "tiefen unbekannten URLs falsch auflösen"
        )


def test_no_javascript_needed():
    """Eine Fehlerseite muss auch mit blockiertem JS funktionieren."""
    assert "<script" not in HTML, "404.html sollte ohne JavaScript auskommen"


def test_decorative_emoji_are_hidden_from_screen_readers():
    """Die Karten-Icons sind dekorativ — das Label folgt direkt. Ohne
    aria-hidden liest der Screenreader „Haus Zur Startseite“."""
    cards = re.findall(r'<a class="card"[^>]*><span([^>]*)>([^<]+)</span><span>', HTML)
    assert len(cards) == 4, f"{len(cards)} Karten statt 4"
    for attrs, emoji in cards:
        assert 'aria-hidden="true"' in attrs, f"{emoji} ist nicht aria-hidden"


def test_links_to_both_games_and_the_start():
    for target in (
        'href="/base3/"',
        "https://bumblei3.github.io/schach9x9/",
        "https://bumblei3.github.io/trischach/",
    ):
        assert target in HTML, f"{target} fehlt auf der 404-Seite"


@pytest.mark.parametrize(
    "check,message",
    [
        (lambda: re.search(r"<title>([^<]+)</title>", HTML), "kein <title>"),
        (lambda: re.search(r'<html lang="([^"]+)"', HTML), "kein lang-Attribut"),
    ],
)
def test_sets_title_and_language(check, message):
    match = check()
    assert match, message


def test_viewport_covers_and_body_respects_safe_area():
    """Parität zur Startseite: ohne viewport-fit=cover greifen die
    env()-Insets gar nicht — und die 1.25rem-Seitenpolster der Seite
    lägen in Landscape unter der Dynamic Island (47px)."""
    assert "viewport-fit=cover" in HTML
    for inset in ("top", "right", "bottom", "left"):
        assert f"env(safe-area-inset-{inset})" in HTML, f"safe-area-inset-{inset} fehlt"
    # Fallback-Padding bleibt vor den calc-Deklarationen stehen.
    body = HTML.split("body {", 1)[1].split("}", 1)[0]
    assert body.index("padding: 2rem 1.25rem;") < body.index("env(safe-area-inset-top)")


def test_focus_ring_is_guaranteed_not_ua_default():
    """Vorher: nur der UA-Outline (1px auto, engineabhängig). Die
    Startseite garantiert 2px solid + Offset — hier dieselbe Regel."""
    rules = re.findall(r"a\.card:focus-visible\s*\{([^}]*)\}", HTML)
    assert any(
        "outline: 2px solid var(--color-accent-hover)" in r and "outline-offset: 2px" in r
        for r in rules
    ), f"keine Standalone-Fokusring-Regel in {rules}"
    assert "a.card:focus:not(:focus-visible) { outline: none; }" in HTML


def test_contrast_preference_and_touch_hygiene_mirror_index():
    """prefers-contrast war gemessen wirkungslos (Token blieb Muted);
    Touch-Hygiene (overscroll/tap-highlight/text-size-adjust) wie index."""
    block = HTML.split("@media (prefers-contrast: more)", 1)[1].split("}", 2)
    joined = "}".join(block[:2])
    assert "--color-text-muted: #cbd5e1" in joined
    assert "--color-border: rgba(148, 163, 184, 0.65)" in joined
    assert "overscroll-behavior: none" in HTML
    assert "-webkit-tap-highlight-color: transparent" in HTML
    assert "text-size-adjust: 100%" in HTML


def test_dark_color_scheme_property_like_index():
    """Meta allein meldet computed 'normal' (wie auf der Startseite
    gemessen, dort per :root-Eigenschaft behoben) — hier dieselbe
    Eigenschaft, damit Scrollbars dunkel bleiben."""
    assert "color-scheme: dark;" in HTML


def test_selection_is_themed_like_index():
    assert "::selection { background: #4f46e5; color: #ffffff; }" in HTML


def test_touch_action_and_hyphenation_like_index():
    assert "overflow-wrap: break-word; hyphens: auto;" in HTML
    assert "a { touch-action: manipulation; }" in HTML
    assert "scrollbar-color: #6366f1 #05071a;" in HTML


def test_stable_viewport_height_and_gutter():
    """Kurze Seite: svh hält die Zentrierung stabil (kein Toolbar-
    Sprung), die reservierte Rinne verhindert Seitwärts-Versatz beim
    Auftreten der Scrollleiste."""
    assert "min-height: 100svh;" in HTML
    assert "scrollbar-gutter: stable;" in HTML


def test_home_screen_icons_like_index():
    """Deep-Link auf die Fehlerseite: Touch-Icon + Standalone-Metas wie
    auf der Startseite (iOS-Home-Screen-Clip). Manifest und Canonical
    bleiben bewusst weg (kein SW ohne JS; noindex-Seite)."""
    assert '<link rel="apple-touch-icon" href="/base3/apple-touch-icon.png" />' in HTML
    assert '<link rel="mask-icon" href="/base3/safari-pinned-tab.svg" color="#6366f1" />' in HTML
    assert 'name="apple-mobile-web-app-capable" content="yes"' in HTML
    assert '<html lang="de" dir="ltr">' in HTML
    assert 'rel="manifest"' not in HTML
    assert 'rel="canonical"' not in HTML
    assert "%E2%99%9F" not in HTML


def test_error_code_is_decorative():
    """Die grosse 404-Zahl ist als Absatz mit Überschriften-Styling
    unterwegs (axe experimental: p-as-heading). Titel + H1 tragen die
    Information — die Zahl selbst ist Dekoration."""
    assert '<p class="code" aria-hidden="true">404</p>' in HTML


def test_reduced_transparency_raises_card_alpha():
    """Wie auf der Startseite: Unter prefers-reduced-transparency werden
    die Kartenflächen deckender — gemessen blieb die 404 bei 0,55."""
    block = HTML.split("@media (prefers-reduced-transparency: reduce)", 1)[1].split("}", 2)
    assert "--color-bg-glass: rgba(20, 28, 58, 0.92)" in "}".join(block[:2])


def test_main_landmark_named_like_index():
    assert '<main aria-label="Hauptinhalt">' in HTML


def test_brand_glyph_is_hidden_from_screen_readers():
    """Das ♟ in der Marke war nackter Text (wie das ☰ im Menü-Knopf der
    Startseite) — als aria-hidden-Spanne wie die Karten-Icons."""
    assert '<p class="brand"><span aria-hidden="true">♟</span> Base3</p>' in HTML