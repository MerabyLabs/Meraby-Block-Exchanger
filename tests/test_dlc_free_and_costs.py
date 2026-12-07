"""DLC-free copies, recipe-based costs, server limits and refreshed block data."""

from __future__ import annotations

import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from app_settings import AppSettings
from blueprint_analytics import BlueprintAnalyticsEngine
from blueprint_converter import BlueprintConverter
from mappings.dlc_substitution import DLC_TO_BASE_PAIRS, dlc_free_pairs
from se_assets import compatibility
from se_assets.compatibility import baseline_catalog, compile_mapping, resolve_token
from se_assets.dlc_free import dlc_counts, generated_dlc_pairs, scan_blueprint_dlc, variant_groups

XSI = "http://www.w3.org/2001/XMLSchema-instance"


def _kept_dlc_block() -> tuple:
    """A large-grid DLC armor-style block with no base-game twin."""
    pairs = dlc_free_pairs()
    for definition in sorted(baseline_catalog().definitions.values(), key=lambda d: d.key):
        if (definition.dlc and definition.type_id == "CubeBlock" and definition.cube_size == "Large"
                and definition.subtype_id and definition.subtype_id not in pairs):
            return definition.type_id, definition.subtype_id
    raise AssertionError("catalog has no unreplaceable DLC block")


def _write_blueprint(folder: Path, blocks: list) -> Path:
    folder.mkdir(parents=True)
    ET.register_namespace("xsi", XSI)
    root = ET.Element("Definitions")
    grid = ET.SubElement(ET.SubElement(ET.SubElement(root, "ShipBlueprints"), "ShipBlueprint"), "CubeGrid")
    ET.SubElement(grid, "GridSizeEnum").text = "Large"
    cubes = ET.SubElement(grid, "CubeBlocks")
    for index, (type_id, subtype) in enumerate(blocks):
        block = ET.SubElement(cubes, "MyObjectBuilder_CubeBlock")
        block.set(f"{{{XSI}}}type", f"MyObjectBuilder_{type_id}")
        ET.SubElement(block, "SubtypeName").text = subtype
        ET.SubElement(block, "Min", {"x": str(index * 3), "y": "0", "z": "0"})
    ET.ElementTree(root).write(folder / "bp.sbc", encoding="utf-8", xml_declaration=True)
    return folder


def test_variant_groups_ship_with_the_catalog():
    groups = variant_groups()
    assert len(groups) > 100
    assert "BatteryBlock/LargeBlockBatteryReskin" in groups["BatteryGroup"]


def test_generated_pairs_are_unambiguous_dlc_to_base_swaps():
    catalog = baseline_catalog()
    pairs = generated_dlc_pairs(catalog)
    assert pairs["LargeWarheadType2"] == "LargeWarhead"
    assert pairs["LargePistonBaseReskin"].endswith("/LargePistonBase")
    for source, target in pairs.items():
        before, after = resolve_token(source, catalog), resolve_token(target, catalog)
        assert before is not None and after is not None, (source, target)
        assert before.dlc and not after.dlc, source
        assert (before.type_id, before.cube_size, before.size) == (after.type_id, after.cube_size, after.size)
    _compiled, issues = compile_mapping(pairs, catalog)
    assert issues == []


def test_hand_pairs_win_over_generated_ones():
    merged = dlc_free_pairs()
    for source, target in DLC_TO_BASE_PAIRS.items():
        assert merged[source] == target
    assert len(merged) > len(DLC_TO_BASE_PAIRS) * 4


def test_dlc_free_copy_swaps_twins_and_lists_the_rest(tmp_path: Path):
    kept = _kept_dlc_block()
    source = _write_blueprint(tmp_path / "Ship", [
        ("BatteryBlock", "LargeBlockBatteryReskin"),
        ("Warhead", "LargeWarheadType2"),
        kept,
        ("CubeBlock", "LargeBlockArmorBlock"),
    ])
    before = (source / "bp.sbc").read_bytes()
    dest, scanned, converted = BlueprintConverter(include_profiles=False).make_dlc_free(source)
    assert dest.name == "DLCFREE_Ship"
    assert (scanned, converted) == (4, 2)
    assert (source / "bp.sbc").read_bytes() == before
    leftover = scan_blueprint_dlc(dest / "bp.sbc", baseline_catalog(), {})
    assert dict(leftover.kept) == {kept[1]: 1}
    text = (dest / "bp.sbc").read_text(encoding="utf-8")
    assert "LargeBlockBatteryBlock" in text and ">LargeWarhead<" in text


def test_analytics_offers_the_dlc_free_fix_and_counts_dlc():
    engine = BlueprintAnalyticsEngine()
    result = engine.analyze_counts({"LargeBlockBatteryReskin": 2, "LargeBlockArmorBlock": 5}, blueprint_name="t")
    issue = next(i for i in result.health_issues if i.code == "needs_dlc")
    assert issue.fix_id == "dlc_free"
    assert "2 blocks need DLC" in issue.message
    report = dlc_counts({"LargeBlockBatteryReskin": 2}, baseline_catalog(), dlc_free_pairs())
    assert sum(report.replaceable.values()) == 2


def test_ingots_come_from_game_recipes_and_scale_with_assembler_efficiency():
    realistic = BlueprintAnalyticsEngine().analyze_counts({"LargeBlockArmorBlock": 1}, blueprint_name="t")
    plates = realistic.component_totals["SteelPlate"]
    assert realistic.ingot_totals["Iron"] == pytest.approx(plates * 21.0)
    fast = BlueprintAnalyticsEngine(assembler_efficiency=3).analyze_counts(
        {"LargeBlockArmorBlock": 1}, blueprint_name="t")
    assert fast.ingot_totals["Iron"] == pytest.approx(plates * 7.0)
    assert "3x" in fast.coverage_text
    bom = BlueprintAnalyticsEngine.generate_survival_bom_report(realistic)
    assert "| **Iron ore** | 0.0 kg" not in bom


def test_server_limits_flag_pcu_and_block_count():
    engine = BlueprintAnalyticsEngine(pcu_limit=10, block_limit=3)
    result = engine.analyze_counts({"LargeBlockArmorBlock": 2, "LargeBlockBatteryBlock": 2}, blueprint_name="t")
    codes = {i.code: i for i in result.health_issues}
    assert "over_block_limit" in codes
    assert "over_pcu_limit" in codes and "LargeBlockBatteryBlock" in codes["over_pcu_limit"].suggestion
    quiet = BlueprintAnalyticsEngine().analyze_counts({"LargeBlockArmorBlock": 2}, blueprint_name="t")
    assert not {"over_block_limit", "over_pcu_limit"} & {i.code for i in quiet.health_issues}


def test_settings_keep_limits_and_reject_bad_values():
    settings = AppSettings.from_dict({"assembler_efficiency": 3, "pcu_limit": 5000, "block_limit": "x"})
    assert (settings.assembler_efficiency, settings.pcu_limit, settings.block_limit) == (3.0, 5000, 0)
    assert AppSettings.from_dict(settings.to_dict()) == settings
    assert AppSettings.from_dict({"assembler_efficiency": -1}).assembler_efficiency == 1.0


@pytest.fixture
def isolated_catalog(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("SEBX_SE1_CATALOG", raising=False)
    monkeypatch.setattr(compatibility, "local_catalog_path", lambda: tmp_path / "se1_catalog.json")
    compatibility.reset_catalog_caches()
    yield tmp_path / "se1_catalog.json"
    compatibility.reset_catalog_caches()


def test_refreshed_block_data_is_used_only_when_it_knows_every_shipped_block(isolated_catalog: Path):
    shipped = compatibility.catalog_payload()
    extra = dict(shipped["definitions"][0], subtype_id="BrandNewBlock")
    isolated_catalog.write_text(json.dumps(dict(shipped, definitions=shipped["definitions"] + [extra])))
    compatibility.reset_catalog_caches()
    assert len(baseline_catalog().definitions) == len(shipped["definitions"]) + 1

    isolated_catalog.write_text(json.dumps(dict(shipped, definitions=shipped["definitions"][1:])))
    compatibility.reset_catalog_caches()
    assert len(baseline_catalog().definitions) == len(shipped["definitions"])


def test_unknown_installed_blocks_counts_what_the_data_misses(isolated_catalog: Path):
    from dataclasses import replace

    from se_assets.cube_catalog import CubeBlockCatalog

    installed = CubeBlockCatalog()
    installed.definitions = dict(baseline_catalog().definitions)
    sample = next(iter(installed.definitions.values()))
    new = replace(sample, subtype_id="FromAFutureUpdate")
    installed.definitions[new.key] = new
    assert compatibility.unknown_installed_blocks(installed) == 1


def test_cli_report_exits_3_over_a_limit(tmp_path: Path, monkeypatch, capsys):
    import se_armor_replacer

    folder = _write_blueprint(tmp_path / "Ship", [("BatteryBlock", "LargeBlockBatteryBlock")] * 3)
    monkeypatch.setattr("sys.argv", ["mbx", str(folder), "--report", "--block-limit", "2"])
    assert se_armor_replacer.main() == 3
    out = capsys.readouterr().out
    assert "over the server limit of 2" in out and "SURVIVAL BILL OF MATERIALS" in out


def test_cli_dlc_free_writes_a_copy_and_lists_leftovers(tmp_path: Path, monkeypatch, capsys):
    import se_armor_replacer

    kept = _kept_dlc_block()
    folder = _write_blueprint(tmp_path / "Ship", [("BatteryBlock", "LargeBlockBatteryReskin"), kept])
    out_file = tmp_path / "out.sbc"
    monkeypatch.setattr("sys.argv", ["mbx", str(folder), "--dlc-free", "--no-profiles", "-o", str(out_file)])
    assert se_armor_replacer.main() == 0
    text = capsys.readouterr().out
    assert "Replacements made: 1" in text
    assert kept[1] in text and "Replaced 1 DLC blocks" in text and "still need DLC" in text


def test_refining_time_uses_the_ore_rate_table():
    times = BlueprintAnalyticsEngine.calculate_refining_time({"Iron Ore": 750.0})
    assert times["Iron Ore"] == pytest.approx(37.5)


def test_pb_fixer_ignores_braces_inside_strings_and_comments():
    from pb_doctor.script_fixer import ScriptFixer

    script = 'public Program() {}\npublic void Main(string a, UpdateType u) {\n    Echo("{"); // {\n}\n'
    fixed, fixes = ScriptFixer.fix_script(script)
    assert not any("closing brace" in f for f in fixes)
    assert fixed.count("}") == script.count("}")


def test_workshop_fallback_sbc_is_imported_as_bp_sbc(tmp_path: Path, monkeypatch):
    from workshop_sync.steam_fetcher import SteamWorkshopFetcher, WorkshopItem

    source = tmp_path / "123"
    source.mkdir()
    (source / "MyShip.sbc").write_text("<Definitions/>", encoding="utf-8")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    item = WorkshopItem(workshop_id="123", folder_path=source, sbc_path=source / "MyShip.sbc", title="t")
    dest = SteamWorkshopFetcher.import_to_local_blueprints(item)
    assert (dest / "bp.sbc").is_file()


@pytest.mark.parametrize("name", ["C:/evil/bp.sbc", "../bp.sbc", "/abs/bp.sbc", "a\\..\\..\\bp.sbc"])
def test_modio_zip_rejects_escaping_entries(tmp_path: Path, name: str):
    import zipfile

    from workshop_sync.modio_fetcher import ModioFetcher

    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(name, "<Definitions/>")
    with pytest.raises(ValueError, match="Illegal zip entry"):
        ModioFetcher.extract_zip_blueprint(archive, tmp_path / "out")


@pytest.mark.parametrize("subtype", ["EventControllerLarge", "SlidingHatchDoor", "AirVentFanFull",
                                     "LadderShaft", "PipeWorkBlockB", "TransparentLCDLarge"])
def test_game_blocks_are_not_reported_as_mod_blocks(subtype: str):
    from blueprint_mod_warning import is_unresolved_mod_subtype

    assert not is_unresolved_mod_subtype(subtype)
    assert is_unresolved_mod_subtype("STR350_FlatThruster")


def test_reactor_counts_as_power_by_block_type():
    result = BlueprintAnalyticsEngine().analyze_counts(
        {"SmallBlockLargeGenerator": 1, "SmallBlockCockpit": 1}, blueprint_name="t")
    codes = {i.code for i in result.health_issues}
    assert "missing_power" not in codes and "missing_control" not in codes


def test_dlc_free_twice_numbers_the_copy_and_reports_fresh_warnings(tmp_path: Path):
    source = _write_blueprint(tmp_path / "Ship", [("BatteryBlock", "LargeBlockBatteryReskin")])
    converter = BlueprintConverter(include_profiles=False)
    converter.last_mod_block_warning = "stale warning from an earlier ship"
    first, _scanned, _converted = converter.make_dlc_free(source)
    assert converter.last_mod_block_warning == ""
    second, _scanned, converted = converter.make_dlc_free(source)
    assert (first.name, second.name, converted) == ("DLCFREE_Ship", "DLCFREE_Ship (2)", 1)


def test_leftover_lines_lead_with_what_was_replaced(tmp_path: Path):
    kept = _kept_dlc_block()
    folder = _write_blueprint(tmp_path / "Ship", [kept])
    report = scan_blueprint_dlc(folder / "bp.sbc", baseline_catalog(), {})
    lines = report.leftover_lines(27)
    assert lines[0] == "Replaced 27 DLC blocks with base-game versions."
    assert any(kept[1] in line for line in lines)
