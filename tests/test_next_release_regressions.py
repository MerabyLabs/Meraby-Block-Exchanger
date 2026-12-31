"""Reproductions from the v4.0.2 baseline. All files are disposable fixtures."""
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

import safe_xml
from app_settings import AppSettings, SettingsStore
from blueprint_converter import stage_blueprint_for_spawn
from blueprint_document import BlueprintDocumentCache, CancelledError, JobToken
from blueprint_edit import apply_edits_to_tree, save_blueprint_as
from blueprint_scanner import BlueprintScanner
from tests.test_blueprint_edit import TWO_BLOCK


def ship(tmp_path):
    source = tmp_path / "Ship"
    source.mkdir()
    (source / "bp.sbc").write_text(TWO_BLOCK, encoding="utf-8")
    (source / "thumb.png").write_bytes(b"thumbnail")
    return source


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_stage_cannot_destroy_source_or_existing_destination(tmp_path):
    source = ship(tmp_path)
    original = digest(source / "bp.sbc")
    with pytest.raises((FileExistsError, ValueError)):
        stage_blueprint_for_spawn(source, source)
    assert digest(source / "bp.sbc") == original
    existing = tmp_path / "Existing"
    existing.mkdir()
    sentinel = existing / "keep"
    sentinel.write_bytes(b"keep")
    with pytest.raises((FileExistsError, ValueError)):
        stage_blueprint_for_spawn(source, existing)
    assert sentinel.read_bytes() == b"keep"


def test_save_as_rejects_destination_inside_source_before_copying(tmp_path, monkeypatch):
    source = ship(tmp_path)
    original = digest(source / "bp.sbc")
    nested = source / "nested"
    # Stop before shutils would recurse through its own destination on the baseline.
    monkeypatch.setattr("blueprint_edit.shutil.copytree", lambda *_a, **_k: pytest.fail("unsafe nested copy attempted"))
    with pytest.raises(ValueError):
        save_blueprint_as(source, [], {}, dest_dir=nested)
    assert not nested.exists()
    assert digest(source / "bp.sbc") == original


def test_save_as_copy_failure_does_not_publish_partial_blueprint(tmp_path, monkeypatch):
    source = ship(tmp_path)
    dest = tmp_path / "Copy"
    original = digest(source / "bp.sbc")
    def interrupted_copy(src, target, **kwargs):
        target = Path(target)
        target.mkdir()
        (target / "bp.sbc").write_bytes(b"partial")
        raise OSError("simulated copy interruption")
    monkeypatch.setattr("blueprint_edit.shutil.copytree", interrupted_copy)
    with pytest.raises(OSError):
        save_blueprint_as(source, [], {}, dest_dir=dest)
    assert not dest.exists()
    assert digest(source / "bp.sbc") == original


def test_ambiguous_gridless_delete_does_not_delete_multiple_blocks():
    root = ET.fromstring(TWO_BLOCK)
    original = root.find(".//CubeGrid")
    other = ET.fromstring(ET.tostring(original))
    other.find("EntityId").text = "200"
    root.find(".//CubeGrids").append(other)
    before = ET.tostring(root)
    with pytest.raises(ValueError, match="ambiguous"):
        apply_edits_to_tree(ET.ElementTree(root), [("", (0, 0, 0), "")], {})
    assert ET.tostring(root) == before


def test_nudge_origin_block_with_omitted_min_is_persisted():
    root = ET.fromstring(TWO_BLOCK)
    first = root.find(".//MyObjectBuilder_CubeBlock")
    first.remove(first.find("Min"))
    removed, moved = apply_edits_to_tree(ET.ElementTree(root), [], {("100", (0, 0, 0), "10"): (-2, 0, 0)})
    assert (removed, moved) == (0, 1)
    assert safe_xml.min_xyz(first) == (-2, 0, 0)


def test_corrupt_scan_record_map_does_not_break_library_open(tmp_path):
    source = ship(tmp_path)
    cache = tmp_path / "scan.json"
    stamp = safe_xml.FileStamp.from_path(source / "bp.sbc")
    cache.write_text(json.dumps({"version": 1, "files": {"bad": {
        "path": stamp.path, "mtime_ns": stamp.mtime_ns, "size": stamp.size,
        "subtype_counts": ["corrupt"], "thruster_forwards": {},
    }}}), encoding="utf-8")
    scanner = BlueprintScanner(persist_cache=cache)
    records = scanner.scan_blueprints(tmp_path)
    assert len(records) == 1 and records[0].block_count == 2


def test_nonfinite_efficiency_cannot_zero_material_estimates():
    settings = AppSettings.from_dict({"assembler_efficiency": "Infinity"})
    assert math.isfinite(settings.assembler_efficiency)
    assert settings.assembler_efficiency == 1


def test_invalid_cache_hours_does_not_reset_unrelated_settings(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    store.path.write_text(json.dumps({"cache_hours": "broken", "appearance_mode": "Dark",
        "recent_blueprints": ["Ship"], "pcu_limit": 50000}), encoding="utf-8")
    settings = store.load()
    assert settings.cache_hours == 24
    assert settings.appearance_mode == "Dark"
    assert settings.recent_blueprints == ["Ship"] and settings.pcu_limit == 50000


def test_cancelled_cached_inspection_never_returns_a_result(tmp_path):
    source = ship(tmp_path)
    cache = BlueprintDocumentCache()
    cache.get_or_load(source)
    token = JobToken()
    generation = token.begin()
    token.cancel()
    with pytest.raises(CancelledError):
        cache.get_or_load(source, token=token, generation=generation)
    with pytest.raises(CancelledError):
        cache.get_or_load(source, cancel=lambda: True)


def test_namespaced_blueprint_scan_reads_all_direct_block_ids_and_min():
    root = ET.fromstring(TWO_BLOCK.replace("<Definitions ", '<Definitions xmlns="urn:mbx:test" '))
    blocks = list(safe_xml.iter_cube_blocks(root))
    assert len(blocks) == 2
    assert safe_xml.get_subtype(blocks[0]) == "LargeBlockArmorBlock"
    assert safe_xml.get_text(blocks[0], "EntityId") == "10"
    assert safe_xml.min_xyz(blocks[1]) == (1, 0, 0)

def test_cli_dry_run_never_stages_a_blueprint(tmp_path, monkeypatch):
    from se_armor_replacer import main
    source = ship(tmp_path)
    dest = tmp_path / "Staged"
    original = digest(source / "bp.sbc")
    monkeypatch.setattr("sys.argv", ["mbx", str(source), "--stage-for-spawn", str(dest), "--dry-run"])
    assert main() != 0
    assert not dest.exists()
    assert digest(source / "bp.sbc") == original


def test_cli_parent_with_multiple_blueprints_requires_specific_input(tmp_path):
    from se_armor_replacer import ArmorBlockReplacer
    first = ship(tmp_path)
    second = tmp_path / "Second"
    second.mkdir()
    (second / "bp.sbc").write_text(TWO_BLOCK, encoding="utf-8")
    with pytest.raises(ValueError, match="multiple"):
        ArmorBlockReplacer(include_profiles=False).find_blueprint_file(tmp_path)
    assert (first / "bp.sbc").is_file() and (second / "bp.sbc").is_file()


def test_explicit_same_output_path_still_makes_requested_backup(tmp_path):
    from se_armor_replacer import ArmorBlockReplacer
    source = ship(tmp_path) / "bp.sbc"
    original = digest(source)
    _, changed = ArmorBlockReplacer(include_profiles=False).process_blueprint(
        str(source), output_path=str(source), create_backup=True)
    assert changed == 2
    backup = source.with_suffix(".sbc.backup")
    assert backup.is_file() and digest(backup) == original


def test_explicit_edit_overwrite_cache_lock_refuses_before_xml_change(tmp_path, monkeypatch):
    from se_armor_replacer import BinaryCacheError
    source = ship(tmp_path)
    cache = source / "bp.sbcB5"
    cache.write_bytes(b"locked cache")
    original = digest(source / "bp.sbc")
    unlink = Path.unlink
    def locked(path, *args, **kwargs):
        if path == cache:
            raise PermissionError("simulated locked cache")
        return unlink(path, *args, **kwargs)
    monkeypatch.setattr(Path, "unlink", locked)
    with pytest.raises((PermissionError, BinaryCacheError)):
        save_blueprint_as(source, [("100", (0, 0, 0), "10")], {}, overwrite_original=True)
    assert digest(source / "bp.sbc") == original and cache.read_bytes() == b"locked cache"
