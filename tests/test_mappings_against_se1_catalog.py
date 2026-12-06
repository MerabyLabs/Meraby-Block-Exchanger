"""Every built-in pair must write a block that exists in Space Engineers 1.

The fixture lists the TypeId and SubtypeId of every CubeBlock definition in
SE1 1.210.014. A subtype swap keeps the block's xsi:type, so a target with
another TypeId, or one the game does not define, makes the game drop the
block on paste or projection. Pairs whose source is not in the fixture are
no-ops and are not checked here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pytest

from mappings.armor import ARMOR_PAIRS
from mappings.dlc_substitution import DLC_TO_BASE_PAIRS
from mappings.functional import FUNCTIONAL_PAIRS
from mappings.prototech import PROTOTECH_TO_VANILLA_PAIRS, VANILLA_TO_PROTOTECH_PAIRS
from mappings.thrusters import THRUSTER_PAIRS
from mappings.weapons import WEAPON_PAIRS

FIXTURE = Path(__file__).parent / "fixtures" / "se1_1210014_block_ids.tsv"


def _types_by_subtype() -> Dict[str, set]:
    types: Dict[str, set] = {}
    for line in FIXTURE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        type_id, subtype, _size, _footprint = line.split("\t")
        if subtype:
            types.setdefault(subtype, set()).add(type_id)
    return types


TYPES = _types_by_subtype()

# (table, also checked in reverse). Reverse runs for injective categories,
# which the GUI and CLI can flip with Heavy -> Light / --reverse.
TABLES = {
    "armor": (ARMOR_PAIRS, True),
    "thrusters": (THRUSTER_PAIRS, True),
    "weapons": (WEAPON_PAIRS, True),
    "functional": (FUNCTIONAL_PAIRS, True),
    "dlc_substitution": (DLC_TO_BASE_PAIRS, False),
    "prototech": (VANILLA_TO_PROTOTECH_PAIRS, True),
    "prototech_survival": (PROTOTECH_TO_VANILLA_PAIRS, False),
}


def _destructive(pairs: Dict[str, str]):
    bad = []
    for source, target in pairs.items():
        if source not in TYPES:
            continue
        if target not in TYPES:
            bad.append(f"{source} -> {target} (target not in SE1)")
        elif not TYPES[source] & TYPES[target]:
            bad.append(f"{source} -> {target} (TypeId {sorted(TYPES[source])} vs {sorted(TYPES[target])})")
    return bad


def test_fixture_loaded():
    assert len(TYPES) > 1400
    assert TYPES["LargeBlockArmorBlock"] == {"CubeBlock"}


@pytest.mark.parametrize("name", sorted(TABLES))
def test_forward_pairs_never_write_a_dropped_block(name: str):
    pairs, _ = TABLES[name]
    assert _destructive(pairs) == []


@pytest.mark.parametrize("name", sorted(n for n, (_, rev) in TABLES.items() if rev))
def test_reverse_pairs_never_write_a_dropped_block(name: str):
    pairs, _ = TABLES[name]
    assert _destructive({target: source for source, target in pairs.items()}) == []
