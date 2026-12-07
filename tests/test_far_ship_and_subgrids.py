"""Far-from-origin ships and rotor or piston subgrids in the 3D scene.

A blueprint saved in a real world carries grid positions around 1e8 m. The
GPU draws in float32, where neighbouring blocks out there collapse onto the
same coordinate and the ship shows up as separate slices. The scene now
expresses every grid in the main grid's frame.
"""

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from se_render.orientation import transform_point
from se_render.preview_style import format_preview_count_caption
from se_render.scene_graph import extract_scene_from_root

FIXTURE = Path(__file__).parent / "fixtures" / "skp_burn_and_turn_original.sbc"

FAR = (-109_000_000.0, 164_000_000.0, 18_000_000.0)


def _pose(x: float, y: float, z: float) -> str:
    return (
        "<PositionAndOrientation>"
        f'<Position x="{x}" y="{y}" z="{z}" />'
        '<Forward x="0" y="0" z="-1" /><Up x="0" y="1" z="0" />'
        "</PositionAndOrientation>"
    )


def _armor(x: int, y: int, z: int, prefix: str = "LargeBlockArmorBlock") -> str:
    return (
        f"<MyObjectBuilder_CubeBlock><SubtypeName>{prefix}</SubtypeName>"
        f'<Min x="{x}" y="{y}" z="{z}" /><BlockOrientation Forward="Forward" Up="Up" />'
        "</MyObjectBuilder_CubeBlock>"
    )


def mechanical_ship(*, child_poses: bool) -> str:
    """Hull with a rotor and a piston, each carrying a small subgrid."""
    hx, hy, hz = FAR
    rotor_pose = _pose(hx + 5.0, hy + 5.0, hz) if child_poses else ""
    piston_pose = _pose(hx - 5.0, hy + 5.0, hz) if child_poses else ""
    hull_blocks = "".join(_armor(x, 0, z) for x in range(-3, 4) for z in range(-3, 4))
    return f"""<?xml version="1.0"?>
<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
 <ShipBlueprints><ShipBlueprint><CubeGrids>
  <CubeGrid>
   <EntityId>1</EntityId><DisplayName>Hull</DisplayName><GridSizeEnum>Large</GridSizeEnum>
   {_pose(*FAR)}
   <CubeBlocks>
    {hull_blocks}
    <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_MotorAdvancedStator">
     <SubtypeName>LargeAdvancedStator</SubtypeName><EntityId>11</EntityId>
     <Min x="2" y="1" z="0" /><BlockOrientation Forward="Forward" Up="Up" />
     <TopBlockId>21</TopBlockId><CurrentPosition>0.5</CurrentPosition>
    </MyObjectBuilder_CubeBlock>
    <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_ExtendedPistonBase">
     <SubtypeName>LargePistonBase</SubtypeName><EntityId>12</EntityId>
     <Min x="-2" y="1" z="0" /><BlockOrientation Forward="Forward" Up="Up" />
     <TopBlockId>31</TopBlockId><CurrentPosition>2.5</CurrentPosition>
    </MyObjectBuilder_CubeBlock>
   </CubeBlocks>
  </CubeGrid>
  <CubeGrid>
   <EntityId>2</EntityId><DisplayName>Turret head</DisplayName><GridSizeEnum>Large</GridSizeEnum>
   {rotor_pose}
   <CubeBlocks>
    <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_MotorAdvancedRotor">
     <SubtypeName>LargeAdvancedRotor</SubtypeName><EntityId>21</EntityId>
     <Min x="0" y="0" z="0" /><BlockOrientation Forward="Forward" Up="Up" />
    </MyObjectBuilder_CubeBlock>
    {_armor(0, 1, 0)}{_armor(1, 1, 0)}
   </CubeBlocks>
  </CubeGrid>
  <CubeGrid>
   <EntityId>3</EntityId><DisplayName>Drill arm</DisplayName><GridSizeEnum>Large</GridSizeEnum>
   {piston_pose}
   <CubeBlocks>
    <MyObjectBuilder_CubeBlock xsi:type="MyObjectBuilder_PistonTop">
     <SubtypeName>LargePistonTop</SubtypeName><EntityId>31</EntityId>
     <Min x="0" y="0" z="0" /><BlockOrientation Forward="Forward" Up="Up" />
    </MyObjectBuilder_CubeBlock>
    {_armor(0, 1, 0)}{_armor(0, 2, 0)}
   </CubeBlocks>
  </CubeGrid>
 </CubeGrids></ShipBlueprint></ShipBlueprints>
</Definitions>
"""


def _gpu_positions(scene) -> np.ndarray:
    """Block centres as the renderer uploads them (float32)."""
    return np.array(
        [transform_point(b.world_matrix, (0.0, 0.0, 0.0)) for b in scene.blocks], dtype=np.float64
    ).astype(np.float32)


class FarShipTests(unittest.TestCase):
    def test_real_far_away_blueprint_keeps_every_block_distinct(self):
        root = ET.parse(FIXTURE).getroot()
        scene = extract_scene_from_root(root)
        self.assertEqual(scene.total_blocks, 966)
        points = _gpu_positions(scene)
        self.assertEqual(len({tuple(p) for p in points}), 966)
        # Drawn around the origin, not 1e8 m away.
        self.assertLess(float(np.abs(points).max()), 500.0)

    def test_caption_explains_hidden_interior_blocks(self):
        caption = format_preview_count_caption(803, 966)
        self.assertIn("803 of 966", caption)
        self.assertIn("163 hidden inside the hull", caption)


class MechanicalSubgridTests(unittest.TestCase):
    def _check(self, scene):
        self.assertEqual(scene.main_grid_name, "Hull")
        self.assertEqual(scene.parent_of, {"2": "1", "3": "1"})
        names = {g.entity_id: g.attachment_via for g in scene.grids}
        self.assertIn("LargeAdvancedStator", names["2"] or "")
        self.assertIn("LargePistonBase", names["3"] or "")
        points = _gpu_positions(scene)
        self.assertEqual(len({tuple(p) for p in points}), len(scene.blocks))
        self.assertLess(float(np.abs(points).max()), 100.0)
        subgrid_blocks = [b for b in scene.blocks if b.is_subgrid]
        self.assertEqual(len(subgrid_blocks), 6)
        return points

    def test_rotor_and_piston_with_stored_poses(self):
        scene = extract_scene_from_root(ET.fromstring(mechanical_ship(child_poses=True)))
        self._check(scene)
        head = next(b for b in scene.blocks if b.subtype == "LargeAdvancedRotor")
        pos = transform_point(head.world_matrix, (0, 0, 0))
        # Stored relative offset (+5, +5, 0) survives the rebase.
        self.assertAlmostEqual(pos[0], 5.0 + 1.25, places=3)
        self.assertAlmostEqual(pos[1], 5.0 + 1.25, places=3)

    def test_rotor_and_piston_without_child_poses_are_attached(self):
        scene = extract_scene_from_root(ET.fromstring(mechanical_ship(child_poses=False)))
        self._check(scene)
        stator = next(b for b in scene.blocks if b.subtype == "LargeAdvancedStator")
        rotor = next(b for b in scene.blocks if b.subtype == "LargeAdvancedRotor")
        base = next(b for b in scene.blocks if b.subtype == "LargePistonBase")
        top = next(b for b in scene.blocks if b.subtype == "LargePistonTop")
        s, r = transform_point(stator.world_matrix, (0, 0, 0)), transform_point(rotor.world_matrix, (0, 0, 0))
        b, t = transform_point(base.world_matrix, (0, 0, 0)), transform_point(top.world_matrix, (0, 0, 0))
        # Heads sit above their bases, not on top of them or 1e8 m away.
        self.assertGreater(r[1] - s[1], 0.4)
        self.assertGreater(t[1] - b[1], 2.5)
        self.assertLess(abs(r[0] - s[0]), 0.01)
        self.assertLess(abs(t[0] - b[0]), 0.01)

    def test_filtering_one_subgrid_keeps_its_blocks(self):
        scene = extract_scene_from_root(ET.fromstring(mechanical_ship(child_poses=True)))
        arm = scene.filter_grid(grid_entity_id="3")
        self.assertEqual(arm.total_blocks, 3)
        self.assertTrue(all(b.grid_name == "Drill arm" for b in arm.blocks))


if __name__ == "__main__":
    unittest.main()
