"""Known SE1 DLC substitutions. Every pair is validated against real definitions."""
from mappings.registry import MappingCategory

DLC_TO_BASE_PAIRS = {
    # Prosperity, Contact and cockpit variants.
    "LargeBlockOpenSlopedCockpit": "LargeBlockCockpit",
    "LargeBlockClosedSlopedCockpit": "LargeBlockCockpit",
    "SmallBlockOpenSlopedCockpit": "SmallBlockCockpit",
    "SmallBlockClosedSlopedCockpit": "SmallBlockCockpit",
    "LargeBlockBatteryReskin": "LargeBlockBatteryBlock",
    "LargeBlockBatteryReskinOffset": "LargeBlockBatteryBlock",
    "SmallBlockBatteryReskin": "SmallBlockBatteryBlock",
    "LargeBlockModularBridgeCockpit": "LargeBlockCockpit",
    # Open Cockpit and Rover Cockpit are base-game blocks, so they stay as they are.
    "BuggyCockpit": "RoverCockpit",
    # Default turret definitions deliberately use empty subtypes.
    "LargeGatlingTurretReskin": "LargeGatlingTurret/",
    "LargeMissileTurretReskin": "LargeMissileTurret/",
    "SmallGatlingTurretReskin": "SmallGatlingTurret",
    "SmallMissileTurretReskin": "SmallMissileTurret",
    "LargeBlockSmallThrustSciFi": "LargeBlockSmallThrust",
    "LargeBlockLargeThrustSciFi": "LargeBlockLargeThrust",
    "SmallBlockSmallThrustSciFi": "SmallBlockSmallThrust",
    "SmallBlockLargeThrustSciFi": "SmallBlockLargeThrust",
    "LargeBlockSmallHydrogenThrustIndustrial": "LargeBlockSmallHydrogenThrust",
    "LargeBlockLargeHydrogenThrustIndustrial": "LargeBlockLargeHydrogenThrust",
    "SmallBlockSmallHydrogenThrustIndustrial": "SmallBlockSmallHydrogenThrust",
    "SmallBlockLargeHydrogenThrustIndustrial": "SmallBlockLargeHydrogenThrust",
    "LargeBlockSmallAtmosphericThrustSciFi": "LargeBlockSmallAtmosphericThrust",
    "LargeBlockLargeAtmosphericThrustSciFi": "LargeBlockLargeAtmosphericThrust",
    "SmallBlockSmallAtmosphericThrustSciFi": "SmallBlockSmallAtmosphericThrust",
    "SmallBlockLargeAtmosphericThrustSciFi": "SmallBlockLargeAtmosphericThrust",
    # Warfare 3 (1.211) "Type 2" variants: same type and footprint as the base block.
    "AutoCannonTurretType2": "AutoCannonTurret",
    "LargeBlockMediumCalibreTurretType2": "LargeBlockMediumCalibreTurret",
    "SmallBlockMediumCalibreTurretType2": "SmallBlockMediumCalibreTurret",
    "LargeCalibreTurretType2": "LargeCalibreTurret",
    "LargeBlockLaserAntennaType2": "LargeBlockLaserAntenna",
    "SmallBlockLaserAntennaType2": "SmallBlockLaserAntenna",
    "SmallBlockAutocannonType2": "SmallBlockAutocannon",
    "LargeBlockLargeCalibreGunType2": "LargeBlockLargeCalibreGun",
    "SmallBlockMediumCalibreGunType2": "SmallBlockMediumCalibreGun",
    "LargeWarheadType2": "LargeWarhead",
    "SmallWarheadType2": "SmallWarhead",
}


def dlc_free_pairs() -> dict:
    """Pairs generated from the game's variant groups, with the hand-written table on top."""
    from se_assets.compatibility import baseline_catalog
    from se_assets.dlc_free import generated_dlc_pairs

    pairs = generated_dlc_pairs(baseline_catalog())
    pairs.update(DLC_TO_BASE_PAIRS)
    return pairs


def get_category() -> MappingCategory:
    return MappingCategory(
        name="dlc_substitution",
        description=("Make DLC-free: swap DLC blocks for the same-size base-game variant; "
                     "blocks without one stay unchanged and are listed."),
        pairs=dlc_free_pairs(), enabled_by_default=False,
        tags=("utility", "vanilla", "dlc"),
    )
