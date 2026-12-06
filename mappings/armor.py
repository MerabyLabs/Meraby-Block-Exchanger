"""
Armor block mappings.
"""

from mappings.registry import MappingCategory


ARMOR_PAIRS = {
    # ============================================================
    # LARGE GRID - Standard shapes
    # ============================================================
    "LargeBlockArmorBlock": "LargeHeavyBlockArmorBlock",
    "LargeBlockArmorSlope": "LargeHeavyBlockArmorSlope",
    "LargeBlockArmorCorner": "LargeHeavyBlockArmorCorner",
    "LargeBlockArmorCornerInv": "LargeHeavyBlockArmorCornerInv",
    # 2x1 slopes and corners
    "LargeBlockArmorSlope2Base": "LargeHeavyBlockArmorSlope2Base",
    "LargeBlockArmorSlope2Tip": "LargeHeavyBlockArmorSlope2Tip",
    "LargeBlockArmorCorner2Base": "LargeHeavyBlockArmorCorner2Base",
    "LargeBlockArmorCorner2Tip": "LargeHeavyBlockArmorCorner2Tip",
    "LargeBlockArmorInvCorner2Base": "LargeHeavyBlockArmorInvCorner2Base",
    "LargeBlockArmorInvCorner2Tip": "LargeHeavyBlockArmorInvCorner2Tip",
    # Half blocks
    "LargeHalfArmorBlock": "LargeHeavyHalfArmorBlock",
    "LargeHalfSlopeArmorBlock": "LargeHeavyHalfSlopeArmorBlock",
    # Panels
    "LargeArmorPanelLight": "LargeArmorPanelHeavy",
    # Sloped corners
    "LargeArmorSlopedCorner": "LargeHeavyArmorSlopedCorner",
    "LargeArmorSlopedCornerTip": "LargeHeavyArmorSlopedCornerTip",
    "LargeArmorSlopedCornerBase": "LargeHeavyArmorSlopedCornerBase",
    # ============================================================
    # LARGE GRID - Extended shapes (Decorative / Warfare DLC)
    # ============================================================
    # Half slope corners
    "LargeBlockArmorHalfSlopeCorner": "LargeBlockHeavyArmorHalfSlopeCorner",
    "LargeBlockArmorHalfSlopeCornerInverted": "LargeBlockHeavyArmorHalfSlopeCornerInverted",
    # Half corners
    "LargeBlockArmorHalfCorner": "LargeBlockHeavyArmorHalfCorner",
    # Half slope inverted
    "LargeBlockArmorHalfSlopedCorner": "LargeBlockHeavyArmorHalfSlopedCorner",
    "LargeBlockArmorHalfSlopedCornerBase": "LargeBlockHeavyArmorHalfSlopedCornerBase",
    # Slope transitions
    "LargeBlockArmorSlopeTransition": "LargeBlockHeavyArmorSlopeTransition",
    "LargeBlockArmorSlopeTransitionBase": "LargeBlockHeavyArmorSlopeTransitionBase",
    "LargeBlockArmorSlopeTransitionTip": "LargeBlockHeavyArmorSlopeTransitionTip",
    "LargeBlockArmorSlopeTransitionMirrored": "LargeBlockHeavyArmorSlopeTransitionMirrored",
    "LargeBlockArmorSlopeTransitionBaseMirrored": "LargeBlockHeavyArmorSlopeTransitionBaseMirrored",
    "LargeBlockArmorSlopeTransitionTipMirrored": "LargeBlockHeavyArmorSlopeTransitionTipMirrored",
    # Quarter / corner combos
    "LargeArmorQuarterBlock": "LargeHeavyArmorQuarterBlock",
    "LargeBlockArmorRoundedSlope": "LargeHeavyBlockArmorRoundedSlope",
    "LargeBlockArmorRoundedCorner": "LargeHeavyBlockArmorRoundedCorner",
    # Armor panels (additional shapes)
    "LargeArmorPanelLightSlope": "LargeArmorPanelHeavySlope",
    "LargeArmorPanelLightHalfSlope": "LargeArmorPanelHeavyHalfSlope",
    # ============================================================
    # SMALL GRID - Standard shapes
    # ============================================================
    "SmallBlockArmorBlock": "SmallHeavyBlockArmorBlock",
    "SmallBlockArmorSlope": "SmallHeavyBlockArmorSlope",
    "SmallBlockArmorCorner": "SmallHeavyBlockArmorCorner",
    "SmallBlockArmorCornerInv": "SmallHeavyBlockArmorCornerInv",
    # Round armor
    "SmallRoundArmor_Slope": "SmallHeavyRoundArmor_Slope",
    "SmallRoundArmor_Corner": "SmallHeavyRoundArmor_Corner",
    "SmallRoundArmor_CornerInv": "SmallHeavyRoundArmor_CornerInv",
    # 2x1 slopes and corners
    "SmallBlockArmorSlope2Base": "SmallHeavyBlockArmorSlope2Base",
    "SmallBlockArmorSlope2Tip": "SmallHeavyBlockArmorSlope2Tip",
    "SmallBlockArmorCorner2Base": "SmallHeavyBlockArmorCorner2Base",
    "SmallBlockArmorCorner2Tip": "SmallHeavyBlockArmorCorner2Tip",
    "SmallBlockArmorInvCorner2Base": "SmallHeavyBlockArmorInvCorner2Base",
    "SmallBlockArmorInvCorner2Tip": "SmallHeavyBlockArmorInvCorner2Tip",
    # Half blocks
    "SmallHalfArmorBlock": "SmallHeavyHalfArmorBlock",
    "SmallHalfSlopeArmorBlock": "SmallHeavyHalfSlopeArmorBlock",
    # Panels
    "SmallArmorPanelLight": "SmallArmorPanelHeavy",
    # Sloped corners
    "SmallArmorSlopedCorner": "SmallHeavyArmorSlopedCorner",
    "SmallArmorSlopedCornerTip": "SmallHeavyArmorSlopedCornerTip",
    "SmallArmorSlopedCornerBase": "SmallHeavyArmorSlopedCornerBase",
    # ============================================================
    # SMALL GRID - Extended shapes (Decorative / Warfare DLC)
    # ============================================================
    # Half slope corners
    "SmallBlockArmorHalfSlopeCorner": "SmallBlockHeavyArmorHalfSlopeCorner",
    "SmallBlockArmorHalfSlopeCornerInverted": "SmallBlockHeavyArmorHalfSlopeCornerInverted",
    # Half corners
    "SmallBlockArmorHalfCorner": "SmallBlockHeavyArmorHalfCorner",
    # Half slope inverted
    "SmallBlockArmorHalfSlopedCorner": "SmallBlockHeavyArmorHalfSlopedCorner",
    "SmallBlockArmorHalfSlopedCornerBase": "SmallBlockHeavyArmorHalfSlopedCornerBase",
    # Slope transitions
    "SmallBlockArmorSlopeTransition": "SmallBlockHeavyArmorSlopeTransition",
    "SmallBlockArmorSlopeTransitionBase": "SmallBlockHeavyArmorSlopeTransitionBase",
    "SmallBlockArmorSlopeTransitionTip": "SmallBlockHeavyArmorSlopeTransitionTip",
    "SmallBlockArmorSlopeTransitionMirrored": "SmallBlockHeavyArmorSlopeTransitionMirrored",
    "SmallBlockArmorSlopeTransitionBaseMirrored": "SmallBlockHeavyArmorSlopeTransitionBaseMirrored",
    "SmallBlockArmorSlopeTransitionTipMirrored": "SmallBlockHeavyArmorSlopeTransitionTipMirrored",
    # Quarter / corner combos
    "SmallArmorQuarterBlock": "SmallHeavyArmorQuarterBlock",
    "SmallBlockArmorRoundedSlope": "SmallHeavyBlockArmorRoundedSlope",
    "SmallBlockArmorRoundedCorner": "SmallHeavyBlockArmorRoundedCorner",
    # Armor panels (additional shapes)
    "SmallArmorPanelLightSlope": "SmallArmorPanelHeavySlope",
    "SmallArmorPanelLightHalfSlope": "SmallArmorPanelHeavyHalfSlope",
}


def get_category() -> MappingCategory:
    return MappingCategory(
        name="armor",
        description="Vanilla armor conversions between light and heavy variants.",
        pairs=ARMOR_PAIRS,
        grid_sizes=("Large", "Small"),
    )

