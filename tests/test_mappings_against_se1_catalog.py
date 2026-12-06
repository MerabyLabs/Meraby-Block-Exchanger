"""Every registered pair must write a block that exists in Space Engineers 1.

A target the game does not define is dropped on paste or projection. The
registry keeps only pairs the catalog accepts (same footprint, public, known
TypeId and subtype); this pins that for both directions of every category.
"""

from __future__ import annotations

import pytest

from mappings import build_registry
from mappings.registry import MappingRegistry
from se_assets.compatibility import baseline_catalog, compile_mapping

REGISTRY = build_registry()
CATEGORIES = {category.name: category for category in REGISTRY.list_categories()}


def test_catalog_is_the_versioned_baseline():
    catalog = baseline_catalog()
    assert len(catalog.definitions) == 1576


def test_dlc_pairs_turn_dlc_blocks_into_base_game_blocks():
    """A source must need a DLC and its target must not; otherwise the swap does nothing useful."""
    catalog = baseline_catalog()
    by_subtype: dict[str, list] = {}
    for definition in catalog.definitions.values():
        by_subtype.setdefault(definition.subtype_id, []).append(definition)
    for source, target in CATEGORIES["dlc_substitution"].pairs.items():
        target_subtype = target.split("/", 1)[1] if "/" in target else target
        target_type = target.split("/", 1)[0] if "/" in target else None
        assert any(d.dlc for d in by_subtype[source]), source
        targets = [d for d in by_subtype[target_subtype] if target_type in (None, d.type_id)]
        assert targets and not any(d.dlc for d in targets), target


@pytest.mark.parametrize("name", sorted(CATEGORIES))
def test_forward_pairs_compile_against_catalog(name: str):
    compiled, issues = compile_mapping(CATEGORIES[name].pairs, baseline_catalog())
    assert issues == []
    assert len(compiled) == len(CATEGORIES[name].pairs)


@pytest.mark.parametrize(
    "name",
    sorted(n for n, c in CATEGORIES.items() if MappingRegistry.category_is_reversible(c)),
)
def test_reverse_pairs_compile_against_catalog(name: str):
    reverse = {target: source for source, target in CATEGORIES[name].pairs.items()}
    _compiled, issues = compile_mapping(reverse, baseline_catalog())
    assert issues == []
