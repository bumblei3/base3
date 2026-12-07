"""Tests für scripts/sync-versions.py — Drift-Check + Patch-Idempotenz.

Läuft ohne Netz: die Patch-Funktionen arbeiten auf Dateikopien in tmp_path,
release_date_from_repo wird für deterministische Datumsangaben monkeypatcht.
"""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

BASE3 = Path(__file__).resolve().parent.parent

# sync-versions.py hat einen Bindestrich im Dateinamen → kein normaler Import.
_spec = importlib.util.spec_from_file_location(
    "sync_versions", BASE3 / "scripts" / "sync-versions.py"
)
sv = importlib.util.module_from_spec(_spec)
sys.modules["sync_versions"] = sv
_spec.loader.exec_module(sv)

ORIGINAL_INDEX = (BASE3 / "index.html").read_text(encoding="utf-8")
ORIGINAL_README = (BASE3 / "README.md").read_text(encoding="utf-8")
ORIGINAL_FAQ = (BASE3 / "FAQ.md").read_text(encoding="utf-8")

NEW = ("9.9.9", "2099-01-01", "8.8.8", "2099-02-02")

FIXED_DATE = "2099-01-01"

# Fixed Point für die --check-Tests: lastmod entspricht den erwarteten Werten.
SITEMAP_FIXED_POINT = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://bumblei3.github.io/base3/</loc>
    <lastmod>2099-01-01</lastmod>
  </url>
  <url>
    <loc>https://bumblei3.github.io/schach9x9/</loc>
    <lastmod>2099-01-01</lastmod>
  </url>
  <url>
    <loc>https://bumblei3.github.io/trischach/</loc>
    <lastmod>2099-01-01</lastmod>
  </url>
</urlset>
"""


# ---------------------------------------------------------------- index.html
def test_patch_index_updates_every_version_slot():
    out, changed = sv.patch_index(ORIGINAL_INDEX, *NEW)
    assert changed
    assert "v9.9.9 · 2099-01-01" in out
    assert "v8.8.8 · 2099-02-02" in out
    assert '"softwareVersion": "v9.9.9"' in out
    assert '"datePublished": "2099-01-01"' in out
    assert '<h3 class="whats-new-label">Schach9x9 · v9.9.9</h3>' in out
    assert '<h3 class="how-to-label">Schach9x9</h3>' in out
    assert '<h3 class="how-to-label">Trischach</h3>' in out
    assert 'how-to-label">Schach9x9 · v' not in out
    assert 'how-to-label">Trischach · v' not in out
    assert "<b>Schach9x9:</b> v9.9.9 (2099-01-01)" in out
    assert "<b>Trischach:</b> v8.8.8 (2099-02-02)" in out


def test_patch_index_is_idempotent():
    once, _ = sv.patch_index(ORIGINAL_INDEX, *NEW)
    twice, changed = sv.patch_index(once, *NEW)
    assert not changed, "zweites Anwenden muss No-op sein"
    assert twice == once


def test_patch_index_noop_when_already_current():
    once, _ = sv.patch_index(ORIGINAL_INDEX, *NEW)
    _, changed = sv.patch_index(once, *NEW)
    assert not changed


def _current_pill(html: str, name: str) -> str:
    """Dercommittede Pill eines Spiels, aus der FAQ-Versionsliste gelesen.

    Hartkodierte Versionsnummern/Daten würden diesen Test bei jedem Release
    der Nachbar-Repos rot machen — geprüft wird die Struktur, nicht der Stand.
    """
    m = re.search(r"<b>" + name + r":</b> (v[\d.]+) \((\d{4}-\d{2}-\d{2})\)", html)
    assert m, f"FAQ-Versionsliste für {name} nicht gefunden"
    return f"{m.group(1)} ({m.group(2)})"


def test_index_faq_lists_replace_fake_bullets():
    assert '<h3 class="faq-q">Was gibt es Neues?</h3>' not in ORIGINAL_INDEX
    assert "faq-a\">•" not in ORIGINAL_INDEX
    assert f"<li><b>Schach9x9:</b> {_current_pill(ORIGINAL_INDEX, 'Schach9x9')}</li>" in ORIGINAL_INDEX
    assert 'href="https://github.com/bumblei3/schach9x9/issues/new?template=playtest.yml">Playtest</a>' in ORIGINAL_INDEX


def test_patch_index_keeps_unknown_version_shape():
    """Ein Pill ganz ohne Datum wird ebenfalls gefunden (Regex-Toleranz)."""
    pill = _current_pill(ORIGINAL_INDEX, "Schach9x9")
    version = pill.split(" ", 1)[0]
    broken = ORIGINAL_INDEX.replace(pill, version)
    assert broken != ORIGINAL_INDEX, "Pill nicht gefunden — Regex trifft die echten Bytes nicht"
    out, changed = sv.patch_index(broken, *NEW)
    assert changed
    assert f"{version} ·" not in out


# ---------------------------------------------------------------- README.md
def test_patch_readme_updates_versions_and_dates():
    out, changed = sv.patch_readme(ORIGINAL_README, *NEW)
    assert changed
    assert "(aktuell: v9.9.9)" in out
    assert "(aktuell: v8.8.8)" in out
    assert "Schach9x9 · v9.9.9 (2099-01-01)" in out


def test_patch_readme_is_idempotent():
    once, _ = sv.patch_readme(ORIGINAL_README, *NEW)
    _, changed = sv.patch_readme(once, *NEW)
    assert not changed


# ---------------------------------------------------------------- FAQ.md
def test_patch_faq_updates_versions_and_dates():
    out, changed = sv.patch_faq(ORIGINAL_FAQ, *NEW)
    assert changed
    assert "**Schach9x9:** v9.9.9 (2099-01-01)" in out
    assert "**Trischach:** v8.8.8 (2099-02-02)" in out


def test_patch_faq_is_idempotent():
    once, _ = sv.patch_faq(ORIGINAL_FAQ, *NEW)
    _, changed = sv.patch_faq(once, *NEW)
    assert not changed


# ---------------------------------------------------------------- --check
def _fake_repos(tmp_path: Path) -> tuple[Path, Path]:
    schach = tmp_path / "schach9x9"
    trischach = tmp_path / "trischach"
    for d, ver in ((schach, "9.9.9"), (trischach, "8.8.8")):
        d.mkdir()
        (d / "package.json").write_text(
            f'{{"name": "x", "version": "{ver}"}}', encoding="utf-8"
        )
    return schach, trischach


def _redirect_files(monkeypatch, tmp_path: Path) -> tuple[Path, Path, Path]:
    copies = []
    for src, dst in (
        (BASE3 / "index.html", tmp_path / "index.html"),
        (BASE3 / "README.md", tmp_path / "README.md"),
        (BASE3 / "FAQ.md", tmp_path / "FAQ.md"),
    ):
        dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        copies.append(dst)
    monkeypatch.setattr(sv, "INDEX_HTML", copies[0])
    monkeypatch.setattr(sv, "README_MD", copies[1])
    monkeypatch.setattr(sv, "FAQ_MD", copies[2])

    # Sitemap als Fixed Point: die erwarteten lastmod-Werte stehen schon drin,
    # damit der Sitemap-Job in den --check-Tests nicht zusätzlich driftet.
    sitemap = tmp_path / "sitemap.xml"
    sitemap.write_text(SITEMAP_FIXED_POINT, encoding="utf-8")
    monkeypatch.setattr(sv, "SITEMAP_XML", sitemap)
    monkeypatch.setattr(sv, "_get_base_lastmod", lambda: FIXED_DATE)
    return copies[0], copies[1], copies[2]


def test_check_mode_fails_on_drift_without_writing(monkeypatch, tmp_path, capsys):
    idx, readme, faq = _redirect_files(monkeypatch, tmp_path)
    schach, trischach = _fake_repos(tmp_path)
    monkeypatch.setattr(sv, "release_date_from_repo", lambda d, v: "2099-01-01")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sync-versions.py",
            "--schach-path",
            str(schach),
            "--trischach-path",
            str(trischach),
            "--check",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        sv.main()

    assert exc.value.code == 1, "--check muss bei Drift mit 1 enden"
    assert idx.read_text(encoding="utf-8") == ORIGINAL_INDEX, "--check darf nichts schreiben"
    assert readme.read_text(encoding="utf-8") == ORIGINAL_README
    assert faq.read_text(encoding="utf-8") == ORIGINAL_FAQ
    assert "DRIFT" in capsys.readouterr().out


def test_check_mode_passes_after_sync(monkeypatch, tmp_path):
    idx, readme, faq = _redirect_files(monkeypatch, tmp_path)
    schach, trischach = _fake_repos(tmp_path)
    monkeypatch.setattr(sv, "release_date_from_repo", lambda d, v: "2099-01-01")
    base = [
        "sync-versions.py",
        "--schach-path",
        str(schach),
        "--trischach-path",
        str(trischach),
    ]
    monkeypatch.setattr(sys, "argv", base)
    sv.main()
    assert "9.9.9" in idx.read_text(encoding="utf-8")

    monkeypatch.setattr(sys, "argv", base + ["--check"])
    sv.main()  # kein SystemExit → exit 0


def test_ci_does_not_run_version_sync():
    """Sync und Drift-Guard sind keine Workflows mehr. Das Script bleibt lokal."""
    workflows = BASE3 / ".github" / "workflows"
    assert not (workflows / "sync-versions.yml").exists()
    assert not (workflows / "check-sync.yml").exists()
    for path in workflows.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        assert "sync-versions.py" not in text, path.name


def test_tests_workflow_checks_out_full_history():
    """_get_base_lastmod liest git log und braucht die volle History.

    Bei fetch-depth: 1 hat HEAD keinen Parent; `git log -1 -- <pfade>` sieht
    dann den Shallow-Rand-Commit und liefert HEADs Datum.
    """
    text = (BASE3 / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    checkouts = text.split("uses: actions/checkout@")[1:]
    assert checkouts, "tests.yml: kein checkout-Schritt gefunden"
    for i, block in enumerate(checkouts, 1):
        head = "\n".join(block.splitlines()[:4])
        assert "fetch-depth: 0" in head, (
            f"tests.yml: Checkout #{i} ohne fetch-depth: 0 — "
            "lastmod würde auf das Shallow-Randdatum fallen"
        )


def test_check_nennt_sitemapdrift_beim_namen(monkeypatch, tmp_path, capsys):
    """Driftet nur das Sitemap, darf die Meldung nicht von Pills sprechen.

    Genau so sah es aus, als die Seite ohne Sub-Release geändert wurde:
    „FEHLER: Version-Pills sind nicht auf dem Stand" — während die Pills
    gerade geprüft und current waren. Die Botschaft verwirrt, wenn man
    danach sucht.
    """
    _redirect_files(monkeypatch, tmp_path)
    schach, trischach = _fake_repos(tmp_path)
    monkeypatch.setattr(sv, "release_date_from_repo", lambda d, v: "2099-01-01")
    basis = [
        "sync-versions.py",
        "--schach-path",
        str(schach),
        "--trischach-path",
        str(trischach),
    ]
    monkeypatch.setattr(sys, "argv", basis)
    sv.main()  # Pills stehen jetzt

    sitemap = tmp_path / "sitemap.xml"
    sitemap.write_text(SITEMAP_FIXED_POINT.replace("2099-01-01", "1999-01-01"), encoding="utf-8")
    monkeypatch.setattr(sv, "SITEMAP_XML", sitemap)

    monkeypatch.setattr(sys, "argv", basis + ["--check"])
    with pytest.raises(SystemExit) as exc:
        sv.main()
    assert exc.value.code == 1
    fehler = capsys.readouterr().err
    assert "sitemap.xml-lastmod" in fehler, fehler
    assert "Version-Pills" not in fehler, fehler


# ---------------------------------------------------- API-Modus: Bullets ≠ Drift
def _redirect_api(monkeypatch, tmp_path: Path) -> tuple[Path, Path, Path]:
    """API-Modus mit den *aktuellen* Versionswerten aus der Seite.

    Damit ist versionsseitig nichts drin — nur die Bullets weichen ab.
    """
    copies = []
    for src, dst in (
        (BASE3 / "index.html", tmp_path / "index.html"),
        (BASE3 / "README.md", tmp_path / "README.md"),
        (BASE3 / "FAQ.md", tmp_path / "FAQ.md"),
    ):
        dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        copies.append(dst)
    monkeypatch.setattr(sv, "INDEX_HTML", copies[0])
    monkeypatch.setattr(sv, "README_MD", copies[1])
    monkeypatch.setattr(sv, "FAQ_MD", copies[2])

    # Version/Datum aus der Seite ableiten statt sie hartzukodieren — sonst
    # bricht dieser Test beim nächsten Release, obwohl nur die Bullets abweichen.
    def versionsstand(name: str) -> tuple[str, str]:
        m = re.search(
            r"<b>" + name + r":</b> v([\d.]+) \((\d{4}-\d{2}-\d{2})\)", ORIGINAL_INDEX
        )
        assert m, f"FAQ-Versionsliste für {name} nicht gefunden"
        return m.group(1), m.group(2)

    schach_version, schach_datum = versionsstand("Schach9x9")
    trischach_version, trischach_datum = versionsstand("Trischach")

    sitemap = tmp_path / "sitemap.xml"
    sitemap.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        "    <loc>https://bumblei3.github.io/base3/</loc>\n"
        "    <lastmod>2099-01-01</lastmod>\n"
        "  </url>\n"
        "  <url>\n"
        "    <loc>https://bumblei3.github.io/schach9x9/</loc>\n"
        f"    <lastmod>{schach_datum}</lastmod>\n"
        "  </url>\n"
        "  <url>\n"
        "    <loc>https://bumblei3.github.io/trischach/</loc>\n"
        f"    <lastmod>{trischach_datum}</lastmod>\n"
        "  </url>\n"
        "</urlset>\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sv, "SITEMAP_XML", sitemap)
    monkeypatch.setattr(sv, "_get_base_lastmod", lambda: "2099-01-01")
    monkeypatch.setattr(
        sv,
        "version_from_remote_package",
        lambda owner, name: schach_version if name == "schach9x9" else trischach_version,
    )
    monkeypatch.setattr(
        sv,
        "release_date_from_github",
        lambda owner, name, version: schach_datum if name == "schach9x9" else trischach_datum,
    )
    return copies[0], copies[1], copies[2]


API_ARGS = [
    "sync-versions.py",
    "--api-mode",
    "--schach-repo-owner",
    "bumblei3",
    "--schach-repo-name",
    "schach9x9",
    "--trischach-repo-owner",
    "bumblei3",
    "--trischach-repo-name",
    "trischach",
]


def test_check_wertet_handgeschriebene_bullets_nicht_als_drift(
    monkeypatch, tmp_path, capsys
):
    """Nur die Bullets weichen ab → HINWEIS, Exit 0, nichts geschrieben.

    Die Bullets sind handgepflegt (tests/test_whats_new.py). Würde der Guard
    sie als Drift zählen, wäre er permanent rot — und sein „Fix"-Hinweis
    empfiehlt genau den Lauf, der die Hand-Pflege überschreibt.
    """
    idx, readme, faq = _redirect_api(monkeypatch, tmp_path)
    monkeypatch.setattr(
        sv,
        "fetch_release_body",
        lambda owner, name: "- Brandneue Meldung, die in der Seite noch nicht steht und dort auch nicht stehen sollte.",
    )
    monkeypatch.setattr(sys, "argv", API_ARGS + ["--check"])

    sv.main()  # kein SystemExit → Exit 0

    out = capsys.readouterr().out
    assert "HINWEIS" in out, out
    assert "DRIFT" not in out, out
    assert idx.read_text(encoding="utf-8") == ORIGINAL_INDEX, "--check darf nichts schreiben"
    assert readme.read_text(encoding="utf-8") == ORIGINAL_README
    assert faq.read_text(encoding="utf-8") == ORIGINAL_FAQ


def test_check_bei_versionsdrift_endet_mit_eins(monkeypatch, tmp_path, capsys):
    """Weicht die Version ab, zählt es weiterhin als Drift — Exit 1."""
    _redirect_api(monkeypatch, tmp_path)
    monkeypatch.setattr(
        sv, "version_from_remote_package", lambda owner, name: "9.9.9"
    )
    monkeypatch.setattr(
        sv, "fetch_release_body", lambda owner, name: "- Bullet aus den Release-Notes."
    )
    monkeypatch.setattr(sys, "argv", API_ARGS + ["--check"])

    with pytest.raises(SystemExit) as exc:
        sv.main()

    assert exc.value.code == 1
    assert "DRIFT" in capsys.readouterr().out
