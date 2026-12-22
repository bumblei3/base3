"""Tests für scripts/sync-versions.py (ohne Netz, auf Kopien)."""

import importlib.util
import re
import shutil
from pathlib import Path

import pytest

BASE3 = Path(__file__).resolve().parent.parent
HTML = (BASE3 / "index.html").read_text(encoding="utf-8")

_spec = importlib.util.spec_from_file_location(
    "sync_versions", BASE3 / "scripts" / "sync-versions.py"
)
sv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sv)

NEU = {"schach9x9": ("99.1.0", "2099-01-01"), "trischach": ("98.2.0", "2099-02-02")}


@pytest.fixture()
def seite(tmp_path, monkeypatch):
    for name in ("index.html", "sitemap.xml", "sw.js"):
        shutil.copy(BASE3 / name, tmp_path / name)
    monkeypatch.setattr(sv.drift, "fetch_latest", lambda owner, repo: NEU[repo])
    return tmp_path


def _stand(ordner):
    return {pfad.name: pfad.read_text(encoding="utf-8") for pfad in ordner.iterdir()}


def test_schreibt_jede_stelle_und_ist_danach_aktuell(seite):
    cache = int(re.search(r"CACHE_VERSION = 'v(\d+)'", _stand(seite)["sw.js"]).group(1))
    assert sv.main([], root=seite) == 0
    nach = _stand(seite)
    for version, datum in NEU.values():
        assert f'version-pill">v{version} · {datum}<' in nach["index.html"]
        assert f'· v{version}</h3>' in nach["index.html"]
        assert f'"softwareVersion": "v{version}"' in nach["index.html"]
        assert f'"datePublished": "{datum}"' in nach["index.html"]
        assert f"<lastmod>{datum}</lastmod>" in nach["sitemap.xml"]
    assert f"CACHE_VERSION = 'v{cache + 1}'" in nach["sw.js"]

    assert sv.main(["--check"], root=seite) == 0
    assert sv.main([], root=seite) == 0
    assert _stand(seite) == nach, "zweiter Lauf darf nichts ändern"


def test_check_meldet_abweichung_und_schreibt_nicht(seite):
    vorher = _stand(seite)
    assert sv.main(["--check"], root=seite) == 1
    assert _stand(seite) == vorher


def test_ohne_github_wird_nichts_geschrieben(seite, monkeypatch):
    def kaputt(owner, repo):
        raise OSError("kein Netz")

    monkeypatch.setattr(sv.drift, "fetch_latest", kaputt)
    vorher = _stand(seite)
    assert sv.main([], root=seite) == 1
    assert _stand(seite) == vorher


def test_geaendertes_markup_faellt_auf():
    with pytest.raises(ValueError, match="Stelle nicht gefunden"):
        sv.patch_index(HTML.replace("version-pill", "anders"), "Schach9x9", "9.9.9", "2099-01-01")


def test_seite_nennt_ueberall_dieselbe_version():
    for label, repo in sv.GAMES.items():
        pill = re.search(rf'id="{repo}">[\s\S]*?version-pill">(v[\d.]+) ·', HTML).group(1)
        assert f'whats-new-label">{label} · {pill}<' in HTML
        assert re.search(rf'"name": "{label}"[\s\S]*?"softwareVersion": "([^"]+)"', HTML).group(1) == pill
