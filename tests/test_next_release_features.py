"""User-facing advanced library filters and original build shopping list."""
import csv
from types import SimpleNamespace

import pytest

from blueprint_analytics import BlueprintAnalyticsEngine
from blueprint_scanner import BlueprintScanner
from ui.blueprint_panel import blueprint_matches_search, search_pack_order
from tests.test_next_release_regressions import ship, digest


def test_advanced_search_can_combine_name_grid_block_category_and_block_count():
    cruiser = SimpleNamespace(name="Red Destroyer", display_name="Red Ship", grid_size="Large",
        block_count=120, subtype_counts={"LargeBlockLargeGenerator": 1, "LargeBlockArmorBlock": 119},
        category_counts={"armor": 119})
    fighter = SimpleNamespace(name="Red Fighter", display_name="Red Ship", grid_size="Small",
        block_count=22, subtype_counts={"SmallBlockArmorBlock": 22},
        category_counts={"armor": 22})
    query = "red grid:large block:generator category:armor minblocks:100 maxblocks:200"
    assert blueprint_matches_search(cruiser, query)
    assert not blueprint_matches_search(fighter, query)
    assert search_pack_order(["first", "second"], [fighter, cruiser], query) == ["second"]
    assert blueprint_matches_search(cruiser, "Red Destroyer")  # unchanged free-text search
    for malformed in ("minblocks:bad", "maxblocks:-1", 'block:"unterminated', "grid:"):
        assert not blueprint_matches_search(cruiser, malformed)


def test_original_build_bom_csv_matches_scan_counts_and_preserves_source(tmp_path):
    source = ship(tmp_path)
    original = digest(source / "bp.sbc")
    bp = BlueprintScanner(persist_cache=False).parse_folder(source)
    engine = BlueprintAnalyticsEngine()
    result = engine.analyze_counts(bp.subtype_counts, blueprint_name=bp.name,
        grid_size=bp.grid_size, block_count=bp.block_count)
    destination = tmp_path / "bom.csv"
    assert engine.export_build_bom_csv(result, destination) == destination
    with destination.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [r for r in rows if r["Section"] == "Summary" and r["Item"] == "Blocks"][0]["Quantity"] == "2"
    assert {r["Item"]: int(r["Quantity"]) for r in rows if r["Section"] == "Components"} == result.component_totals
    assert {r["Item"]: float(r["Quantity"]) for r in rows if r["Section"] == "Ore"} == {
        k: round(v, 3) for k, v in result.ore_totals.items()}
    assert any(r["Section"] == "Coverage" and "catalog-matched" in r["Item"] for r in rows)
    with pytest.raises(ValueError):
        engine.export_build_bom_csv(result, source / "bp.sbc")
    assert digest(source / "bp.sbc") == original


def test_bom_export_escapes_imported_spreadsheet_text(tmp_path):
    engine = BlueprintAnalyticsEngine()
    result = engine.analyze_counts({"=BadName()": 1}, blueprint_name="@Formula",
        grid_size="Large", block_count=1)
    destination = tmp_path / "bom.csv"
    engine.export_build_bom_csv(result, destination)
    with destination.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert any(r["Item"] == "'@Formula" for r in rows)
    assert any(r["Item"] == "'=BadName()" for r in rows)

def test_documented_reactor_search_matches_exact_catalog_reactor_but_not_other_generators():
    from se_assets.compatibility import baseline_catalog
    reactors = {definition.subtype_id for definition in baseline_catalog().definitions.values()
        if definition.type_id == "Reactor"}
    assert "LargeBlockLargeGenerator" in reactors
    for subtype in reactors:
        bp = SimpleNamespace(name="ship", display_name="ship", grid_size="Large",
            block_count=120, subtype_counts={subtype: 1})
        assert blueprint_matches_search(bp, "grid:large block:reactor minblocks:100")
    bp = SimpleNamespace(name="ship", display_name="ship", grid_size="Large",
        block_count=120, subtype_counts={"LargeHydrogenEngine": 1, "LargeOxygenGenerator": 2})
    assert not blueprint_matches_search(bp, "block:reactor")
