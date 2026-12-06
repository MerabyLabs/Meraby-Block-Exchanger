"""Locks the pair counts and the internal fixes from the 2026-09-28 gap pass.

These tests do not claim the pairs match a Space Engineers install.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from blueprint_scanner import BlueprintScanner
from mappings.dlc_substitution import DLC_TO_BASE_PAIRS
from mappings.prototech import PROTOTECH_TO_VANILLA_PAIRS
from mappings.registry import (
    MappingValidationError,
    authored_exchange_targets,
    build_registry,
    coerce_mergeable_categories,
)
from pb_doctor.script_fixer import ScriptFixer
from pb_doctor.script_validator import PBScriptValidator
from se_armor_replacer import ArmorBlockReplacer

ROOT = Path(__file__).resolve().parents[1]

SBC = """<?xml version="1.0" encoding="utf-8"?>
<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <ShipBlueprints>
    <ShipBlueprint>
      <CubeGrids>
        <CubeGrid>
          <GridSizeEnum>Large</GridSizeEnum>
          <CubeBlocks>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_CubeBlock">
              <SubtypeName>LargeAssembler</SubtypeName>
              <Min x="0" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_CubeBlock">
              <SubtypeName>LargeIndustrialAssembler</SubtypeName>
              <Min x="1" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_CubeBlock">
              <SubtypeName>LargeHeavyBlockArmorBlock</SubtypeName>
              <Min x="2" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
          </CubeBlocks>
        </CubeGrid>
      </CubeGrids>
    </ShipBlueprint>
  </ShipBlueprints>
</Definitions>
"""


def test_registered_pairs_match_the_se1_1210014_catalog():
    """Raw tables can hold candidates; only catalog-safe pairs register."""
    registry = build_registry()
    counts = {category.name: len(category.pairs) for category in registry.list_categories()}
    assert counts == {
        "armor": 116,
        "dlc_substitution": 21,
        "functional": 0,
        "prototech": 1,
        "thrusters": 0,
        "weapons": 1,
    }
    costs = json.loads((ROOT / "data" / "block_costs.json").read_text(encoding="utf-8"))
    assert costs["blocks"]


def test_reverse_all_builtin_skips_one_way_dlc(tmp_path: Path):
    replacer = ArmorBlockReplacer(
        include_profiles=False,
        enabled_categories=["all"],
        reverse=True,
    )
    assert "dlc_substitution" in replacer.enabled_categories
    assert replacer.mapping["LargeHeavyBlockArmorBlock"] == "LargeBlockArmorBlock"
    assert not set(DLC_TO_BASE_PAIRS) & set(replacer.mapping.values())

    blueprint = tmp_path / "ship"
    blueprint.mkdir()
    (blueprint / "bp.sbc").write_text(SBC, encoding="utf-8")
    replacer.process_blueprint(str(blueprint), dry_run=True)
    changes = dict(replacer.change_log)
    assert changes["LargeHeavyBlockArmorBlock"] == "LargeBlockArmorBlock"
    assert "LargeAssembler" not in changes


def test_reverse_dlc_alone_is_rejected():
    with pytest.raises(MappingValidationError, match="one-way"):
        ArmorBlockReplacer(
            include_profiles=False,
            enabled_categories=["dlc_substitution"],
            reverse=True,
        )


def test_scanner_default_reverse_does_not_crash():
    scanner = BlueprintScanner()
    scanner.set_reverse(True)
    assert scanner._mapping["LargeHeavyBlockArmorBlock"] == "LargeBlockArmorBlock"


def test_colliding_saved_categories_fall_back_to_armor():
    registry = build_registry()
    names, repaired = coerce_mergeable_categories(registry, ["armor", "no_such_category"])
    assert repaired is True
    assert names == ["armor"]
    ok, repaired_ok = coerce_mergeable_categories(registry, ["armor", "thrusters"])
    assert repaired_ok is False
    assert ok == ["armor", "thrusters"]


def test_pb_entry_points_ignore_comments_and_strings():
    commented = '// void Main(string argument)\npublic void Update() {\n    Echo("idle");\n}\n'
    report = PBScriptValidator.validate_script(commented)
    assert report.has_main_method is False
    assert any(item.rule_id == "MISSING_MAIN" for item in report.diagnostics)

    quoted = 'public void Update() {\n    Echo("void Main(string argument)");\n}\n'
    quoted_report = PBScriptValidator.validate_script(quoted)
    assert quoted_report.has_main_method is False

    real = "public void Main(string argument, UpdateType updateSource) {\n    Echo(\"ok\");\n}\n"
    real_report = PBScriptValidator.validate_script(real)
    assert real_report.has_main_method is True
    assert not any(item.rule_id == "MISSING_MAIN" for item in real_report.diagnostics)

    fixed, fixes = ScriptFixer.fix_script(commented)
    assert any("Main" in note for note in fixes)
    assert "void Main" in fixed


def test_exchange_suggestions_stay_inside_authored_tables():
    registry = build_registry()
    targets = authored_exchange_targets(
        registry,
        extra_one_way=PROTOTECH_TO_VANILLA_PAIRS,
    )
    authored = set()
    for category in registry.list_categories():
        authored |= set(category.pairs) | set(category.pairs.values())
    authored |= set(PROTOTECH_TO_VANILLA_PAIRS) | set(PROTOTECH_TO_VANILLA_PAIRS.values())
    for source, values in targets.items():
        assert source in authored
        assert set(values) <= authored

    panel_source = (ROOT / "ui" / "selective_exchange_panel.py").read_text(encoding="utf-8")
    assert "PrototechGyro" not in panel_source
    assert 'replace("Industrial"' not in panel_source
