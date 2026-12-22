"""Tests für Kontrast-Check und Accessibility-Markup der Landing Page."""

import importlib.util
import re
import sys
from pathlib import Path

BASE3 = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location(
    "check_contrast", BASE3 / "scripts" / "check-contrast.py"
)
assert _spec is not None and _spec.loader is not None
cc = importlib.util.module_from_spec(_spec)
sys.modules["check_contrast"] = cc
_spec.loader.exec_module(cc)

HTML = (BASE3 / "index.html").read_text(encoding="utf-8")


# ------------------------------------------------------------- Mathe
def test_ratio_extremes():
    assert abs(cc.contrast_ratio("#ffffff", "#000000") - 21.0) < 0.01
    assert abs(cc.contrast_ratio("#000000", "#ffffff") - 21.0) < 0.01
    assert cc.contrast_ratio("#ffffff", "#ffffff") == 1.0


def test_detects_insufficient_contrast():
    assert cc.contrast_ratio("#777777", "#ffffff") < cc.AA_NORMAL
    assert cc.contrast_ratio("#818cf8", "#05071a") >= cc.AA_NORMAL


# ------------------------------------------------------- reale Seite
def test_real_palette_has_no_failures():
    """Die committede Palette muss alle AA-Schwellen bestehen."""
    failures = [
        (name, cc.contrast_ratio(fg, bg), large)
        for name, fg, bg, large in cc.build_pairs()
        if cc.contrast_ratio(fg, bg) < (cc.AA_LARGE if large else cc.AA_NORMAL)
    ]
    assert failures == []


def test_palette_tokens_match_root_block():
    assert cc.check_palette_consistency() == []


# -------------------------------------------------- Accessibility-Markup
def test_root_declares_dark_color_scheme():
    """Das Meta allein lässt computed color-scheme in allen Engines bei
    'normal' (gemessen) — die Eigenschaft auf :root ist die verlässliche
    Basis für dunkle native Widgets (Scrollbars, Select, Autofill)."""
    root = HTML.split(":root {", 1)[1].split("}", 1)[0]
    assert "color-scheme: dark;" in root


def test_skip_link_exists_and_targets_main():
    assert 'class="skip-link"' in HTML
    assert 'href="#main-content"' in HTML
    assert 'id="main-content"' in HTML
    # tabindex="-1" am Ziel: Chromium/Firefox setzen den Fokus-Startpunkt
    # auch ohne ihn, WebKit/Safari bewegen den Fokus beim Fragment-Sprung
    # aber nur auf fokussierbare Ziele — ohne das Attribut bliebe der
    # Tastaturnutzer nach dem Skip-Link am Seitenanfang stehen.
    zeile = next(l for l in HTML.splitlines() if 'id="main-content"' in l)
    assert 'tabindex="-1"' in zeile, "main braucht tabindex=-1, sonst greift der Skip-Link in WebKit nicht"
    # Fokusring komplett im Bild: ohne den 2px-Abstand schneidet der
    # Viewportrand oben/links den Outline-Offset ab (Screenshot-Messung).
    assert ".skip-link:focus { left: 0; margin: 2px; }" in HTML


def test_focus_visible_styles_exist():
    assert ":focus-visible" in HTML
    assert ":focus:not(:focus-visible)" in HTML


def test_how_to_label_uses_the_pill_rule():
    assert ".whats-new-label,\n    .how-to-label {" in HTML


def test_how_to_labels_do_not_shrink():
    # Bei Normalbreite einzeilig (max-content), aber schrumpfbar statt
    # nowrap: Das nowrap sprengte bei Text-Zoom die Zeile über den
    # Viewport (gemessen 14px) — jetzt nur Umbruch unter Zwang.
    assert ".how-to-list li strong { flex: 0 1 auto; min-width: 0; }" in HTML


def test_stats_omit_the_slogan():
    assert "Möglichkeiten" not in HTML
    assert ">2</div><div class=\"stat-label\">Spiele</div>" in HTML


def test_platform_cards_stack_below_768px():
    mobile = HTML.split("@media (max-width: 768px)", 1)[1].split("@media", 1)[0]
    assert ".platform-cards { grid-template-columns: minmax(0, 1fr); }" in mobile
    assert ".platform-cards { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);" in HTML


def test_platform_intro_is_left_aligned():
    assert "text-align: left;" in HTML.split(".platform-text {", 1)[1].split("}", 1)[0]
    assert "text-align: left;" in HTML.split(".platform-card {", 1)[1].split("}", 1)[0]
    assert "text-align: center;" in HTML.split(".platform-heading {", 1)[1].split("}", 1)[0]


def test_how_to_cards_are_left_aligned():
    assert "text-align: left;" in HTML.split(".how-to-card {", 1)[1].split("}", 1)[0]
    assert "text-align: center;" in HTML.split(".how-to-heading {", 1)[1].split("}", 1)[0]


def test_faq_cards_are_left_aligned():
    assert ".faq-card {" in HTML
    assert "text-align: left;" in HTML.split(".faq-card {", 1)[1].split("}", 1)[0]
    assert "text-align: center;" in HTML.split(".faq-q {", 1)[1].split("}", 1)[0]


def test_faq_grid_is_two_columns_from_700px():
    assert ".faq-grid { display: grid; grid-template-columns: minmax(0, 1fr);" in HTML
    assert "@media (min-width: 700px)" in HTML
    assert ".faq-grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }" in HTML


def test_text_grids_cannot_blow_out_under_text_spacing():
    """Grid-Blowout-Schutz (gemessen unter WCAG-1.4.12-Text-Spacing und bei
    200 % Root-Schriftgröße — Android-Textskalierung): Trischach-Feature-
    Spalte 5 px über den Kartenrand (Karte clippt), How-to-Spur 282 px in
    236 px Container, FAQ-Section 108 px über den Viewport. 1fr-Spalten ohne
    minmax(0, …) wachsen auf die min-content-Breite ihrer Items —
    die hier festgenagelten Regeln verhindern das strukturell."""
    erwartet = {
        ".features-list {": "repeat(2, minmax(0, 1fr))",
        ".platform-cards {": "minmax(0, 1fr) minmax(0, 1fr)",
        ".how-to-list {": "grid-template-columns: minmax(0, 1fr)",
        ".whats-new-grid {": "minmax(min(280px, 100%), 1fr)",
        ".whats-new-list {": "grid-template-columns: minmax(0, 1fr)",
        ".how-to-grid {": "minmax(min(280px, 100%), 1fr)",
        ".faq-grid {": "grid-template-columns: minmax(0, 1fr);",
    }
    for selektor, spuren in erwartet.items():
        regel = HTML.split(selektor, 1)[1].split("}", 1)[0]
        assert spuren in regel, f"{selektor}: Spuren ohne Blowout-Schutz: {regel.strip()[:80]}"
    mobil = HTML.split("@media (max-width: 768px)", 1)[1].split("@media", 1)[0]
    for regel in (
        ".games-grid { grid-template-columns: minmax(0, 1fr);",
        ".features-list { grid-template-columns: minmax(0, 1fr);",
        ".platform-cards { grid-template-columns: minmax(0, 1fr);",
    ):
        assert regel in mobil, f"Mobile Regel ohne Blowout-Schutz: {regel}"
    for li in (".features-list li {", ".how-to-list li {", ".whats-new-list li {"):
        regel = HTML.split(li, 1)[1].split("}", 1)[0]
        assert "min-width: 0" in regel, f"{li}: ohne min-width: 0 kann das Item nicht schrumpfen"
        assert "overflow-wrap: anywhere" in regel, f"{li}: ohne overflow-wrap bricht lange Wörter nicht um"
    # FAQ-Texte: Lange Komposita (Entwicklungsmöglichkeiten, 3-Spieler-Hex-
    # Schach) sprengten bei 200 % Root-Schriftgröße die Karte — nur
    # overflow-wrap an der Textwurzel verhindert das (gemessen).
    for selektor in (".faq-a {", ".faq-links {"):
        regel = HTML.split(selektor, 1)[1].split("}", 1)[0]
        assert "overflow-wrap: anywhere" in regel, f"{selektor}: lange Wörter brechen nicht um"


def test_landing_page_omits_siehe_auch_card():
    assert '<h3 class="faq-q">Siehe auch</h3>' not in HTML
    faq = (BASE3 / "FAQ.md").read_text(encoding="utf-8")
    assert "## Siehe auch" in faq


def test_hero_offers_both_games():
    hero = HTML.split('<section class="hero">', 1)[1].split(
        '<section class="platform-intro"', 1
    )[0]
    assert hero.index('<div class="hero-actions">') < hero.index("dev-status-note")
    actions = hero.split('<div class="hero-actions">', 1)[1].split("</div>", 1)[0]
    assert 'href="https://bumblei3.github.io/schach9x9/">Schach9x9 spielen</a>' in actions
    assert 'href="https://bumblei3.github.io/trischach/">Trischach spielen</a>' in actions
    css = HTML.split(".hero-actions {", 1)[1].split("}", 1)[0]
    assert "flex-wrap: wrap" in css
    reduced = HTML.split("@media (prefers-reduced-motion: reduce)", 1)[1].split(
        "@media print", 1
    )[0]
    assert ".hero-actions" in reduced


def test_game_card_actions_name_their_game():
    """Die Karten-Aktionen müssen ihr Spiel nennen: Zweimal „Spielen →“
    (und „GitHub ↗“) mit verschiedenen Zielen ist in der Link-Liste einer
    Screenreader-/Sprachsteuerungs-Nutzung nicht unterscheidbar — der
    sichtbare Text ist der Ansatz, nicht aria-label (Label-in-Name)."""
    blocks = re.findall(r'class="card-links">(.*?)</div>', HTML, re.S)
    assert len(blocks) == 2, f"{len(blocks)} card-links-Blöcke statt 2"
    schach, trischach = blocks
    assert '>Schach9x9 spielen</a>' in schach
    assert '>Schach9x9 auf GitHub <span class="sr-only">(öffnet in neuem Tab)</span></a>' in schach
    assert '>Trischach spielen</a>' in trischach
    assert '>Trischach auf GitHub <span class="sr-only">(öffnet in neuem Tab)</span></a>' in trischach
    assert '>Spielen →</a>' not in HTML
    assert '>GitHub ↗</a>' not in HTML


def test_no_link_name_points_to_two_destinations():
    """Seitenweit: Kein zugänglicher Linkname zeigt auf zwei Ziele.

    Gemessen über den Accessibility-Tree: „Schach9x9“ hieß in der Nav die
    Demo, im Fließtext das Repo; „Feedback“ zweimal für zwei Formulare.
    Der Name wird wie im Browser gerechnet: aria-label zuerst, sonst
    sichtbarer Text ohne aria-hidden-Teile (die Nav-Icons). Gleiche
    Namen aufs selbe Ziel (Hero + Karte) bleiben erlaubt."""
    from html.parser import HTMLParser

    class Linknamen(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.links = []
            self._href = None
            self._label = None
            self._parts = []
            self._hidden = 0

        def handle_starttag(self, tag, attrs):
            if self._href is not None:
                if self._hidden:
                    self._hidden += 1
                elif dict(attrs).get("aria-hidden") == "true":
                    self._hidden = 1
            elif tag == "a":
                attrs = dict(attrs)
                self._href = attrs.get("href", "")
                self._label = attrs.get("aria-label")
                self._parts = []

        def handle_endtag(self, tag):
            if self._href is None:
                return
            if self._hidden:
                self._hidden -= 1
            elif tag == "a":
                name = self._label or "".join(self._parts)
                self.links.append((re.sub(r"\s+", " ", name).strip(), self._href))
                self._href = None

        def handle_data(self, data):
            if self._href is not None and not self._hidden:
                self._parts.append(data)

    parser = Linknamen()
    parser.feed(HTML)
    assert len(parser.links) >= 20, f"nur {len(parser.links)} Links geparst — Guard prüft nichts"
    by_name = {}
    for name, href in parser.links:
        by_name.setdefault(name, set()).add(href)
    collisions = {n: sorted(h) for n, h in by_name.items() if len(h) > 1}
    assert collisions == {}, f"Linkname mit mehreren Zielen: {collisions}"


def test_new_tab_links_warn_screen_readers():
    """Jeder target=_blank-Link sagt Screenreadern, dass ein neuer Tab
    aufgeht (sr-only-Spanne, sichtbar unverändert). Gleiche Ziele mit
    und ohne _blank (Footer-Demo vs. FAQ-Live-Demo) waren vorher im
    zugänglichen Namen nicht unterscheidbar."""
    links = re.findall(r'<a\b[^>]*target="_blank"[^>]*>(.*?)</a>', HTML, re.S)
    assert len(links) == 6, f"{len(links)} _blank-Links statt 6"
    for inner in links:
        assert '<span class="sr-only">(öffnet in neuem Tab)</span>' in inner
    assert ".sr-only" in HTML.split("</style>", 1)[0]


def test_footer_links_are_underlined_at_rest():
    """Footer-Links waren nur farblich vom Footer-Text abgesetzt —
    gemessen 1,03:1 Luminanz (G183 verlangt 3:1 für farbige Links) und
    kein Unterstrich in Ruhe. Jetzt Unterstrich immer, Hover hellt auf
    die Primärtextfarbe auf."""
    rest = re.search(r"\.footer a \{([^}]*)\}", HTML)
    assert rest and "text-decoration: underline" in rest.group(1)
    hover = re.search(r"\.footer a:hover \{([^}]*)\}", HTML)
    assert hover and "color: var(--color-text-primary)" in hover.group(1)


def test_touch_action_and_hyphenation():
    """Controls ohne Doppel-Tap-Zoom (computed vorher 'auto') und
    Silbentrennung für lange Wörter (vorher 'manual') — beides greift
    nur in den jeweiligen Grenzfällen, Layout sonst unverändert."""
    assert "a, button, input, select { touch-action: manipulation; }" in HTML
    assert ".profile-save:active" in HTML
    assert ".game-card.schach9x9 .play-btn:active" in HTML
    assert "overflow-wrap: break-word; hyphens: auto;" in HTML
    assert "scrollbar-color: var(--color-accent-primary) #05071a;" in HTML
    assert "h1, h2, h3 { text-wrap: balance; }" in HTML
    assert "p { text-wrap: pretty; }" in HTML


def test_stable_viewport_units_and_gutter():
    """svh statt nur vh (kein Toolbar-Sprung auf iOS) und reservierte
    Scrollbalken-Rinne — beides greift nur, wo es nötig ist."""
    assert "min-height: 100svh;" in HTML
    assert "scrollbar-gutter: stable;" in HTML


def test_pointer_cursor_and_no_image_drag():
    """Pointer-Cursor auf allen Links und Ghost-Buttons (UA gibt <button>
    den Pfeil — der Löschen-Knopf fiel heraus, gemessen) und Vorschau-
    Bilder nicht herausziehbar."""
    assert "a, .ghost-btn { cursor: pointer; }" in HTML
    assert HTML.count('draggable="false"') == 2
    # Menü-Knopf: einziger Button ohne Hover-/Press-Feedback (gemessen)
    assert ".nav-toggle:hover { color: var(--color-accent-hover); }" in HTML
    assert ".nav-toggle:active { transform: scale(0.95); }" in HTML


def test_selection_is_themed():
    """Markierter Text in der Seitenpalette statt System-Blau —
    Weiß auf #4f46e5 ≈ 6,3:1 (Badge-Paarung)."""
    assert "::selection { background: #4f46e5; color: #ffffff; }" in HTML


def test_game_card_lifts_on_focus_within_like_hover():
    """Die Spielkarte hebt sich bei Hover (-8px, Schatten, Rahmen) — per
    Tastatur blieb sie unverändert (gemessen: Identitätstransform bei
    Fokus im Button). :focus-within spiegelt den Hover-Zustand."""
    assert ".game-card:hover, .game-card:focus-within {" in HTML
    assert ".game-card:hover::before, .game-card:focus-within::before { opacity: 1; }" in HTML
    # Das forwards-Fill der Eingangs-Animation darf den Transform nicht
    # festpinnen (gemessen: Hover blieb Identität) — Endframe ohne transform.
    endframe = re.search(r"@keyframes fadeInUp \{ from \{[^}]*\} to \{([^}]*)\}", HTML)
    assert endframe and "transform" not in endframe.group(1)


def test_dev_note_links_react_on_hover():
    """Die Repo-Links in der Entwicklungs-Notiz hatten keine Hover-Regel —
    im Hover-Sweep mit echter Maus blieben Farbe und Dekoration gleich
    (alle anderen Linkgruppen reagieren). #fde68a: ~14,7:1 auf der
    Notizfläche statt ~11:1 im Ruhezustand, AA in beiden Zuständen."""
    m = re.search(r"\.dev-status-note a:hover\s*\{([^}]*)\}", HTML)
    assert m, "keine .dev-status-note a:hover-Regel"
    assert "color: #fde68a" in m.group(1)


def test_nav_toggle_glyph_is_hidden_from_screen_readers():
    """Das ☰ im Menü-Knopf ist Dekoration: nackt landete es als
    StaticText-Knoten im Accessibility-Tree (AX-Sweep, Mobil-Breite) —
    der Name kommt aus dem aria-label, das Zeichen darf nicht mitlesen."""
    assert (
        'aria-controls="hauptnavigation"><span aria-hidden="true">☰</span></button>'
        in HTML
    )


def test_hero_says_install_is_the_browser_not_steam():
    hero = HTML.split('<section class="hero">', 1)[1].split(
        '<section class="platform-intro"', 1
    )[0]
    note = " ".join(
        hero.split('<p class="install-note">', 1)[1].split("</p>", 1)[0].split()
    )
    assert "Im Browser lassen sich beide Spiele als App installieren." in note
    assert "Eine Windows-Datei und eine Steam-Seite gibt es nicht." in note
    assert hero.index("hero-actions") < hero.index("install-note") < hero.index("dev-status-note")


def test_trischach_mentions_solo_mode():
    card = HTML.split('id="trischach"', 1)[1].split("</article>", 1)[0]
    assert "<li>Solo gegen die KI</li>" in card
    how = HTML.split('class="how-to-card trischach-card"', 1)[1].split("</article>", 1)[0]
    assert "Solo gegen die KI, oder eine Runde zu dritt." in how
    platform = HTML.split('<section class="platform-intro"', 1)[1].split("</section>", 1)[0]
    assert "Solo gegen die KI" in platform
    faq = (BASE3 / "FAQ.md").read_text(encoding="utf-8")
    assert "Solo-Modus: eine Fraktion gegen die KI" in faq


def test_trischach_auto_battle_is_not_promised_as_tournament():
    """Kein Turnier-/Elo-Feature versprechen, das es in der App nicht gibt.

    Geprüft gegen den Trischach-Code (2026-12-07): In js/ und index.html
    existiert weder Turnier- noch Elo-Code — Elo lebt nur in den
    Bench-Skripten (scripts/elo-common.ts). Die App hat Auto-Battle
    („Automatisch“): Die Engine steuert alle Fraktionen selbst. Die alte
    Formulierung stand in JSON-LD, Plattformkarte, Feature-Liste und How-to
    (und im README des Schwester-Repos).
    """
    for text in (
        HTML,
        (BASE3 / "FAQ.md").read_text(encoding="utf-8"),
        (BASE3 / "README.md").read_text(encoding="utf-8"),
    ):
        assert "Turniere" not in text
        assert "Elo-Rating" not in text
    assert "Engine gegen Engine" in HTML


def test_player_profile_is_local_only_with_accessible_form():
    """Spielerprofil: Formular mit Labels, nur lokaler Speicher, kein Versand.

    Das Profil bleibt im localStorage dieser Herkunft (base3) — bewusst
    kein Konto und keine Übertragung (der Seitentext sagt das auch). Der
    Name wird nur per textContent angezeigt, nie als innerHTML; die
    Spiel-Links erhalten ihn als ?spieler=-Parameter (data-profile-link),
    ohne JS bleiben sie unverändert. Alle zehn Demo-Links tragen das
    Attribut (Hero, Karten, Nav, FAQ, Footer) — vorher nur die vier
    Primär-Buttons; Nav- und Footer-Demos öffneten ohne den Namen. Im Druck ist die interaktive Karte
    ausgeblendet.
    """
    assert 'id="player-profile-form"' in HTML
    assert "button { font: inherit; }" in HTML
    assert ":-webkit-autofill" in HTML and "-webkit-box-shadow: inset" in HTML
    assert 'aria-describedby="profile-status profile-hint"' in HTML
    assert 'id="profile-favorite-hint"' in HTML
    assert 'aria-describedby="profile-favorite-hint"' in HTML
    assert "accent-color: var(--color-accent-primary);" in HTML
    assert ".profile-field input:hover, .profile-field select:hover { border-color: var(--color-border-hover); }" in HTML
    assert ".profile-field select { cursor: pointer; }" in HTML
    assert 'for="profile-name"' in HTML
    assert 'for="profile-favorite"' in HTML
    assert "base3-player-profile-v1" in HTML
    assert 'data-profile-link="schach9x9"' in HTML
    assert 'data-profile-link="trischach"' in HTML
    assert HTML.count("data-profile-link=") == 10
    # Das Lieblingsspiel-Feld ist keine tote Anzeige: Es steuert das
    # Favorit-Badge auf der Spielkarte (hidden per Default + [hidden]-CSS).
    assert HTML.count("data-favorite-for=") == 2
    assert "Dein Favorit" in HTML
    assert ".favorite-badge[hidden]" in HTML
    assert "bleibt lokal auf diesem Gerät" in HTML
    script = HTML[HTML.rindex("<script>"):]
    assert "localStorage.setItem" in script
    assert "innerHTML" not in script
    assert "fetch(" not in script
    assert "sendBeacon" not in script
    assert ".player-profile { display: none" in HTML


def test_whats_new_matches_the_live_games():
    """Die Karten nennen das, was die *aktuelle* Version enthält.

    Geprüft wurde das historisch: Unter der Beschriftung „Schach9x9 · v2.2.0"
    standen die Highlights von v2.1.0, weil der lokale Sync nur die Versionsstand-
    Pillen austauscht und die Bullets handgepflegt sind.
    """
    stale = "Tipps in Kampagnen nur mit Perk"
    splitting = "Code-Splitting"
    # Bullets älterer Schach9x9-Versionen dürfen nicht mehr unter dem neuen Label stehen.
    previous = (
        "Brett wieder quadratisch",
        "Overlays als echte Dialoge",
        "Feedback-Sounds für Undo",
        "Matt-Puzzles jetzt spielbar",
        "Neustart beendet den Replay-Modus",
        "Schnellerer Start: Das Menü steht",
        "3D-Ansicht: Auswahl und mögliche Züge sichtbar",
        "die letzten deutschen Reste sind übersetzt",
        "Komplett auf Englisch spielbar: Menüs, Tutorial",
        "Matt-Puzzles per Tastatur und Maus lösbar",
    )
    handy = "Auf dem Handy richtig spielbar"
    tipps = "Tipps bewerten den vorgeschlagenen Zug"
    preise = "Neue Preise im Shop: Engel 14, Nachtreiter 4"
    endspiel = "Der Solo-Gegner bleibt im Endspiel nicht mehr stehen"
    lernen = "Der wirkungslose Tab „Lernen“ ist weg"
    for text in (HTML, (BASE3 / "FAQ.md").read_text(encoding="utf-8"), (BASE3 / "README.md").read_text(encoding="utf-8")):
        assert stale not in text
        assert splitting not in text
        for old in previous:
            assert old not in text
        for bullet in (handy, tipps, preise, endspiel, lernen):
            assert bullet in text


def test_schach9x9_mentions_daily_puzzle_and_later_campaign():
    card = HTML.split('id="schach9x9"', 1)[1].split("</article>", 1)[0]
    assert "<li>Tägliches Puzzle</li>" in card
    assert "Kampagne bis Akt IV" in card
    how = HTML.split('class="how-to-card schach9x9-card"', 1)[1].split("</article>", 1)[0]
    assert "tägliches Puzzle" in how
    # Die Kampagne hat vier Akte: I (1–6), II (7–12), III (13–18), IV (19–25)
    # — js/campaign/campaignData.ts im schach9x9-Repo. Hier stand früher nur
    # „Akt II und Akt IV", also die Hälfte.
    assert "Kampagne Akt I–IV (Kapitel 1–25)" in how
    faq = (BASE3 / "FAQ.md").read_text(encoding="utf-8")
    assert "tägliches Puzzle" in faq
    assert "Kampagne Akt I–IV (Kapitel 1–25)" in faq


def test_fairy_pieces_match_the_game():
    """Die Feenfiguren beschreiben, was im Spiel steht — nicht was jemand
    einmal davongeträumt hat.

    Ursprung: Der Engel wurde als „Defensivfigur, die schützende Züge
    ermöglicht und tief in die eigenen Linien zurückkehrt" angekündigt; er ist
    in Wahrheit Dame + Springer und die stärkste Figur. Der Nachtreiter fehlte
    in allen drei Dateien komplett.
    """
    names = ("Erzbischof", "Kanzler", "Nachtreiter", "Engel")
    combos = ("Läufer+Springer", "Turm+Springer", "Dame+Springer", "gleitender")
    texts = {
        "index.html": HTML,
        "README.md": (BASE3 / "README.md").read_text(encoding="utf-8"),
        "FAQ.md": (BASE3 / "FAQ.md").read_text(encoding="utf-8"),
    }
    for label, text in texts.items():
        flat = re.sub(r"\s+", "", text)
        for name in names:
            assert name in flat, f"{label}: {name} fehlt"
        for combo in combos:
            assert combo in flat, f"{label}: {combo} fehlt"
        assert "Defensiv" not in flat, (
            f"{label}: der Engel wird immer noch als Defensivfigur beschrieben"
        )
    # Das Manifest stand in keiner der drei Dateien oben: Sein Screenshot-
    # Label sagte „den drei Feenfiguren“ — es sind vier (Namen oben).
    manifest = (BASE3 / "manifest.webmanifest").read_text(encoding="utf-8")
    assert "drei Feenfiguren" not in manifest
    assert "vier Feenfiguren" in manifest


def test_figurenwerte_kommen_aus_dem_spiel():
    """Die Punktezahlen der Feenfiguren stehen in js/config.ts des Spiels.

    Quelle: `SHOP_PIECES` (Anzeigewerte im Upgrade-Shop) und `PIECE_VALUES`
    (Materialwert der KI) in js/config.ts von schach9x9. Beide Tabellen
    stehen auf 8 für den Kanzler, mit dem Vermerk „Fixed from 9 to 8" —
    README und FAQ hielten an der alten 9 fest.

    Genau die Falle, vor der der Skill warnt: Zahlen, die natürlich klingen,
    werden erfunden und überleben jede Doku-Runde. Der Stand liegt als
    Fixture bei; ändert das Spiel die Zahl, müssen Fixture und Doku im
    selben Schritt gehen — sonst schlägt dieser Test fehl.
    """
    fixture = BASE3 / "tests" / "fixtures" / "schach9x9-shop-pieces.txt"
    werte: dict[str, int] = {}
    for zeile in fixture.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#"):
            continue
        schluessel, punkte, name = zeile.split()
        werte[name] = int(punkte)
    assert werte, "Fixture leer"

    for doku in ("README.md", "FAQ.md"):
        text = (BASE3 / doku).read_text(encoding="utf-8")
        for name, punkte in werte.items():
            # \b, weil der Engel „(12 Punkte, Premium)" heißt — die Zahl
            # darf also von einem Komma gefolgt sein.
            treffer = re.search(rf"\*\*{re.escape(name)}\*\* \({punkte} Punkte\b", text)
            assert treffer, (
                f"{doku}: {name} steht nicht mit {punkte} Punkten da "
                f"(Quelle: js/config.ts SHOP_PIECES im schach9x9-Repo)"
            )


def test_docs_agree_that_the_whats_new_bullets_are_handwritten():
    """README und FAQ durften behaupten, die Bullets kämen vom Script.

    Die Auto-Extraktion lieferte „Code-Splitting", die Bullets wurden von Hand
    korrigiert und werden von einem Test festgehalten — die Doku sagte aber
    noch das Gegenteil.
    """
    for name in ("README.md", "FAQ.md"):
        text = (BASE3 / name).read_text(encoding="utf-8")
        assert "handgepflegt" in text, f"{name} sage nicht, dass die Bullets handgepflegt sind"
        assert "Bullets kommen aus den Release-Notes" not in text, (
            f"{name} behauptet noch, die Bullets kämen aus den Release-Notes"
        )


def test_decorative_bullets_are_not_text_glyphs():
    """Ein content-Glyph in einem Pseudo-Element wird vom Screenreader gesagt.

    Der Stern in .features-list ist schon als SVG-Maske umgesetzt, weil ein
    Textglyph einmal pro Feature „Funkeln" vorgelesen wurde. Die Listenpunkte
    in .whats-new-list und .how-to-list standen als '·' bzw. '•' und landeten
    so im Accessibility-Tree — gemessen über Accessibility.getFullAXTree.
    """
    bodies = re.findall(r"::(?:before|after)\s*\{([^}]*)\}", HTML)
    assert bodies, "keine Pseudo-Elemente gefunden — der Test prüft nichts"
    glyphs = []
    for body in bodies:
        for match in re.finditer(r"content:\s*([^;]+);", body):
            value = match.group(1).strip()
            # Der Druckfall schreibt Link-Ziele mit (attr(href)) — kein Deko-
            # Glyph, und bewusst hörbar.
            if "attr(" in value:
                continue
            text = value.strip("'\"").strip()
            if text:
                glyphs.append(text)
    assert glyphs == [], (
        f"dekorative Pseudo-Elemente mit Textglyph: {glyphs!r} — das landet im "
        "Accessibility-Tree und wird je Zeile vorgelesen"
    )


def test_play_faq_uses_demo_names():
    assert ">Schach9x9 Live-Demo</a>" in HTML
    assert ">Trischach Live-Demo</a>" in HTML
    assert ">https://bumblei3.github.io/schach9x9/</a>" not in HTML
    assert ">https://bumblei3.github.io/trischach/</a>" not in HTML
    faq = (BASE3 / "FAQ.md").read_text(encoding="utf-8")
    assert "[Schach9x9 Live-Demo](https://bumblei3.github.io/schach9x9/)" in faq
    assert "[Trischach Live-Demo](https://bumblei3.github.io/trischach/)" in faq


def test_navigation_has_aria_label():
    assert 'aria-label="Hauptnavigation"' in HTML


def test_top_bar_is_banner_with_navigation_inside():
    """Landmarks: banner (<header>) → navigation (<nav>) → main → contentinfo.

    Gemessen über den Accessibility-Baum fehlte die banner-Rolle, weil die
    Leiste ein nacktes <nav class="top-nav"> war. Die .top-nav-Styles (Flex,
    backdrop-filter) liegen jetzt auf dem <header>; das mobile Menü hängt am
    selben Containing Block wie vorher.
    """
    assert '<header class="top-nav">' in HTML
    assert '<span aria-hidden="true">·</span>' in HTML
    assert "Schach9x9</a> ·" not in HTML  # blankes Trennzeichen wird vorgelesen
    start = HTML.index('<header class="top-nav">')
    nav = HTML.index('aria-label="Hauptnavigation"')
    ende = HTML.index("</header>")
    assert start < nav < ende
    assert ".nav-brand:hover" in HTML  # Marke reagiert auf Hover wie die Navi-Links


def test_images_have_alt_text():
    import re

    imgs = re.findall(r"<img [^>]*>", HTML)
    assert imgs, "keine Bilder gefunden"
    for img in imgs:
        assert "alt=" in img, f"img ohne alt: {img}"


def test_language_attribute_set():
    assert '<html lang="de" dir="ltr">' in HTML


def test_every_article_has_a_heading():
    """Offline-Spiegel der Nu-Warnung „Article lacks heading".

    Eine <article> ohne h2-h6 ist für Screenreader kein Sprungziel und wird vom
    W3C-Validator beanstandet (scripts/validate-html.py --strict prüft dasselbe
    online). Die Karten-Labels (platform/whats-new/how-to) sind deshalb <h3>.
    """
    import re

    articles = re.findall(r"<article[^>]*>(.*?)</article>", HTML, re.S)
    assert articles, "keine <article> gefunden"
    without = [
        card.strip()[:60]
        for card in articles
        if not re.search(r"<h[2-6][^>]*>", card)
    ]
    assert not without, f"<article> ohne Überschrift: {without}"


def test_mobile_nav_works_without_javascript():
    """Ohne JS muss die Navigation benutzbar bleiben.

    Im Mobile-Block war .nav-links per Media-Query versteckt und nur über
    '.open' (vom ☰-Button per JS gesetzt) sichtbar — ohne JavaScript war die
    Navigation damit auf dem Handy nicht erreichbar. Das Einklappen hängt
    deshalb an der .js-Class, die ein früher Inline-Script im <head> setzt.
    """
    import re

    head = HTML.split("</head>")[0]
    assert "document.documentElement.classList.add('js')" in head, (
        "die .js-Class muss vor dem ersten Rendern gesetzt werden"
    )
    assert ".js .nav-links {" in HTML, "das Einklappen muss auf .js beschränkt sein"
    assert ".js .nav-toggle {" in HTML
    # Nichts versteckt die Links ohne .js
    assert not re.search(r"(?<!\.js )\.nav-links\s*\{\s*display:\s*none", HTML)
    # Der Button bleibt ohne JS unsichtbar (sonst ein Bedienelement ohne Funktion)
    assert re.search(r"\.nav-toggle\s*\{\s*display:\s*none", HTML)
    # Fallback im Mobile-Block: sichtbar und umbrechend
    assert "flex-wrap: wrap; justify-content: flex-end;" in HTML


def test_decorative_emoji_are_hidden_from_screen_readers():
    """Emoji neben dem sie beschreibenden Wort sind dekorativ. Ohne
    aria-hidden liest der Screenreader beides vor („Haus Start“,
    „Feuer Feuer“) — das Doppelte ist reines Rauschen."""
    import re

    for icon, label in (("🏠", "Start"), ("♟️", "Schach9x9"), ("⬡", "Trischach")):
        match = re.search(
            r'<span class="icon"([^>]*)>' + re.escape(icon) + r"</span><span>" + label,
            HTML,
        )
        assert match, f"Icon {icon} mit Label {label} nicht gefunden"
        assert 'aria-hidden="true"' in match.group(1), f"{icon} ist nicht aria-hidden"

    assert '<span class="logo" aria-hidden="true">♟</span>' in HTML, (
        "das Logo-Symbol ist dekorativ (das Wort Base3 folgt direkt)"
    )
    # Inline-Emoji, die ihr eigenes Wort wiederholen: jede Stelle im sichtbaren
    # Text muss in einem aria-hidden-Span stehen. Das JSON-LD liegt in einem
    # <script> und wird deshalb ausgenommen. Welche Emoji auftauchen, hängt vom
    # Inhalt der Release-Notes ab — geprüft wird das Wrapping, nicht die
    # Präsenz.
    import re as _re

    body = _re.sub(r"<script.*?</script>", "", HTML.split("</style>", 1)[1], flags=_re.S)
    for emoji in ("🔥", "🌿", "🌊", "💬", "♟", "⬡", "🏠", "🐙"):
        start = 0
        while True:
            i = body.find(emoji, start)
            if i < 0:
                break
            tag_start = body.rfind("<span", 0, i)
            tag = body[tag_start : body.find(">", tag_start)]
            assert 'aria-hidden="true"' in tag, (
                f"{emoji} steht ungeschützt im Text: <{tag}>"
            )
            start = i + 1


def test_features_star_is_not_a_text_glyph():
    """content: '✦' landet im Accessibility-Tree und wird pro Feature als
    „Funkeln“ vorgelesen. Als SVG-Maske mit content:'' entsteht der Knoten
    nicht — das Bild bleibt identisch."""
    import re

    rule = re.search(r"\.features-list li::before\s*\{([^}]*)\}", HTML)
    assert rule, "Regel für .features-list li::before fehlt"
    body = rule.group(1)
    assert "content: ''" in body, "Stern muss mit content:'' gerendert werden"
    assert "mask" in body, "Stern muss als SVG-Maske gerendert werden"
    assert "✦" not in body, "✦ als Textglyph würde vorgelesen"


def test_fließtext_liegt_über_der_lesbarkeits_schwelle():
    """Die dichten Abschnitte hatten 0.82–0.9rem Fließtext.

    WCAG verlangt kein Minimum, aber bei diesen Textmengen (FAQ, Regeln,
    News, Footer) ist 13 px im Browser eine Augenbelastung. Fließtext liegt
    jetzt bei 1rem, Listen bei 0.95rem — der Test hält die Schwelle fest,
    damit sie nicht still wieder nach unten optimiert wird.

    Gilt für jede ausgelieferte Seite, nicht nur die Startseite: auf 404.html
    stand `.hint` bei 0.82rem (13,1 px) und die Karten bei 0.92rem — die
    Fehlerseite war die einzige Seite unter dem Sockel.
    """
    import re

    regeln = {
        "index.html": {
            ".platform-card p": 16,
            ".faq-a": 16,
            ".how-to-list": 16,
            ".footer": 16,
            ".features-list": 15.2,
            ".whats-new-list": 15.2,
            ".faq-links": 15.2,
        },
        "404.html": {
            "a.card": 15.2,
            ".hint": 15.2,
        },
    }
    for seite, regeln_pro_seite in regeln.items():
        quelle = (BASE3 / seite).read_text(encoding="utf-8")
        for selektor, minimum in regeln_pro_seite.items():
            treffer = re.search(rf"{re.escape(selektor)}\s*\{{([^}}]*)\}}", quelle)
            assert treffer, f"{seite}: {selektor} nicht im CSS gefunden"
            größe = re.search(r"font-size:\s*([0-9.]+)\s*rem", treffer.group(1))
            assert größe, f"{seite}: {selektor} hat keine rem-Schriftgröße"
            assert float(größe.group(1)) * 16 >= minimum - 0.01, (
                f"{seite}: {selektor}: {float(größe.group(1)) * 16:.1f}px liegt unter {minimum}px"
            )


def test_was_ist_neu_bullets_sind_einspaltig():
    """Die Bullets sind ganze Sätze, die Karten schmal (max ~345 px).

    Bei `1fr 1fr` kamen auf 1280 px 142 px Spalten zusammen und ein Bullet
    brach in 6–7 Zeilen — gemessen. Die sibling-Regel `.features-list`
    kürzt unter 768 px ebenfalls auf eine Spalte, dort sind die Einträge
    aber kurze Phrasen.
    """
    treffer = re.search(r"\.whats-new-list\s*\{([^}]*)\}", HTML)
    assert treffer, ".whats-new-list nicht im CSS gefunden"
    assert "grid-template-columns: minmax(0, 1fr);" in treffer.group(1), (
        ".whats-new-list ist wieder zweispaltig — die Sätze brechen in "
        "schmalen Spalten in 6–7 Zeilen"
    )
