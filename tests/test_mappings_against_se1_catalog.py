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
    assert len(catalog.definitions) == 1503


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
