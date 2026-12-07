"""Copies rewrite the blueprint's <DLC> list to the packs their blocks still need."""

import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import safe_xml
from blueprint_converter import BlueprintConverter, required_dlcs
from se_assets.compatibility import baseline_catalog
from se_assets.dlc_free import scan_blueprint_dlc

FIXTURE = Path(__file__).parent / "fixtures" / "skp_burn_and_turn_original.sbc"

SHIP = """<?xml version="1.0"?>
<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <ShipBlueprints>
    <ShipBlueprint xsi:type="MyObjectBuilder_ShipBlueprintDefinition">
      <Id Type="MyObjectBuilder_ShipBlueprintDefinition" Subtype="Hangar" />
      <DisplayName>Hangar</DisplayName>
      <DLC>Warfare2</DLC>
      <DLC>DecorativeBlocks2</DLC>
      <DLC>SomeFuturePack</DLC>
      <CubeGrids>
        <CubeGrid>
          <GridSizeEnum>Large</GridSizeEnum>
          <CubeBlocks>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_AirtightHangarDoor">
              <SubtypeName>AirtightHangarDoorWarfare2A</SubtypeName>
              <Min x="0" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_CubeBlock">
              <SubtypeName>GratedHalfStairs</SubtypeName>
              <Min x="5" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
            <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_CubeBlock">
              <SubtypeName>LargeBlockArmorBlock</SubtypeName>
              <Min x="9" y="0" z="0" />
            </MyObjectBuilder_CubeBlock>
          </CubeBlocks>
        </CubeGrid>
      </CubeGrids>
    </ShipBlueprint>
  </ShipBlueprints>
</Definitions>
"""


def _dlcs(path: Path) -> list:
    return re.findall(r"<DLC>(.*?)</DLC>", path.read_text(encoding="utf-8"))


def _ship(xml: str) -> ET.Element:
    root = ET.fromstring(xml)
    return next(e for e in root.iter() if safe_xml.local_tag(e.tag) == "ShipBlueprint")


def test_required_dlcs_drops_unknown_packs_when_every_block_is_known():
    catalog = baseline_catalog()
    ship = _ship(SHIP)
    assert required_dlcs(ship, catalog, ["Warfare2", "DecorativeBlocks2", "SomeFuturePack"]) == [
        "Warfare2", "DecorativeBlocks2"]


def test_required_dlcs_keeps_unknown_packs_while_a_block_is_unknown():
    catalog = baseline_catalog()
    ship = _ship(SHIP.replace("LargeBlockArmorBlock", "ModOnlyBlockXYZ"))
    assert required_dlcs(ship, catalog, ["Warfare2", "SomeFuturePack"]) == [
        "Warfare2", "SomeFuturePack", "DecorativeBlocks2"]


def test_required_dlcs_counts_blocks_stored_under_their_concrete_tag():
    catalog = baseline_catalog()
    fan = next(d for d in catalog.definitions.values() if d.dlc and d.type_id == "AirVent" and d.subtype_id)
    xml = SHIP.replace(
        '<MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_AirtightHangarDoor">\n'
        '              <SubtypeName>AirtightHangarDoorWarfare2A</SubtypeName>\n'
        '              <Min x="0" y="0" z="0" />\n'
        '            </MyObjectBuilder_CubeBlock>',
        f'<MyObjectBuilder_AirVent><SubtypeName>{fan.subtype_id}</SubtypeName><Min x="0" y="0" z="0" /></MyObjectBuilder_AirVent>')
    assert fan.subtype_id in xml
    assert required_dlcs(_ship(xml), catalog, []) == sorted({*fan.dlc, "DecorativeBlocks2"})


def test_dlc_free_copy_lists_no_dlc_when_every_dlc_block_was_replaced(tmp_path):
    source = tmp_path / "Hangar"
    source.mkdir()
    (source / "bp.sbc").write_text(SHIP, encoding="utf-8")
    dest, _scanned, converted = BlueprintConverter().make_dlc_free(source)
    assert converted == 2
    assert _dlcs(dest / "bp.sbc") == []
    assert _dlcs(source / "bp.sbc") == ["Warfare2", "DecorativeBlocks2", "SomeFuturePack"]
    text = (dest / "bp.sbc").read_text(encoding="utf-8")
    assert "<DisplayName>DLCFREE_Hangar</DisplayName>\n      <CubeGrids>" in text


def test_skp_dlc_free_copy_lists_exactly_the_packs_left_in_it(tmp_path):
    source = tmp_path / "SKP"
    source.mkdir()
    shutil.copy(FIXTURE, source / "bp.sbc")
    dest, _scanned, _converted = BlueprintConverter().make_dlc_free(source)
    listed = _dlcs(dest / "bp.sbc")
    left = set(scan_blueprint_dlc(dest / "bp.sbc", baseline_catalog()).by_dlc)
    assert "Fieldwork" in _dlcs(source / "bp.sbc")
    assert "Fieldwork" not in listed
    assert set(listed) == left
