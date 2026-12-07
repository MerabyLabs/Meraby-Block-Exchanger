"""Honesty wording and startup guards that should not depend on a Windows desktop."""

from __future__ import annotations

from pathlib import Path

from app_settings import SettingsStore
from blueprint_analytics import compute_se2_readiness
from mapping_profiles import ProfileManager
from resource_paths import bundled_profiles_dir
from se_armor_replacer import resolve_profile_dir
from version import __build_date__, __version__
from workshop_sync.steam_fetcher import SteamWorkshopFetcher

ROOT = Path(__file__).resolve().parents[1]


def test_build_date_is_the_release_stamp():
    import re

    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", __build_date__)
    assert "date.today" not in (ROOT / "version.py").read_text(encoding="utf-8")


def test_se2_summary_does_not_claim_a_score():
    # v4 never scores SE2 readiness from keywords: native checks decide.
    readiness = compute_se2_readiness({"LargeBlockArmorBlock": 4})
    assert readiness.status == "NOT_VALIDATED"
    assert readiness.score == 0


def test_commercial_license_is_not_offered_for_sale():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "not currently offered for sale" in license_text
    assert "not a checkout" in license_text
    assert "Stripe" not in license_text
    assert "not currently for sale" in readme
    assert "Not affiliated with or endorsed by Keen Software House" in readme


def test_profile_dir_default_is_bundled_not_the_working_directory():
    assert resolve_profile_dir(None) == bundled_profiles_dir()
    assert resolve_profile_dir("   ") == bundled_profiles_dir()
    assert resolve_profile_dir("custom") == Path("custom")


def test_corrupt_settings_do_not_raise(tmp_path: Path):
    path = tmp_path / "settings.json"
    path.write_text("{", encoding="utf-8")
    settings = SettingsStore(path).load()
    assert settings.enabled_categories == ["armor"]
    path.write_text('{"cache_hours": "nope"}', encoding="utf-8")
    assert SettingsStore(path).load().cache_hours == 24
    path.write_text('{"cache_hours": 1e999}', encoding="utf-8")
    assert SettingsStore(path).load().cache_hours == 24


def test_broken_profile_is_skipped(tmp_path: Path):
    good = tmp_path / "ok.sebx-profile"
    good.write_text((ROOT / "profiles" / "build_vision.sebx-profile").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "bad.sebx-profile").write_text("{", encoding="utf-8")
    loaded = ProfileManager(tmp_path).load_all()
    assert [profile.name for profile in loaded] == ["Build Vision Enhancements"]


def test_steam_library_vdf_paths_unescape():
    text = '"path"\t\t"D:\\\\Games\\\\Steam"\n"path" "C:\\\\Program Files (x86)\\\\Steam"\n'
    roots = [str(path) for path in SteamWorkshopFetcher.library_folders_from_vdf(text)]
    assert r"D:\Games\Steam" in roots
    assert r"C:\Program Files (x86)\Steam" in roots


def test_windows_launchers_pin_directory_and_supported_python():
    launch = (ROOT / "launch.bat").read_text(encoding="utf-8")
    gui = (ROOT / "launch_gui.bat").read_text(encoding="utf-8")
    for text in (launch, gui):
        assert 'cd /d "%~dp0"' in text
        assert "py -3.12" in text
        assert "py -3.11" in text
        assert "Python313" not in text
