"""Build the SE1 block data snapshot from an installed game.

Only definition identifiers, dimensions, numerical costs, recipe amounts and
variant group membership are exported; no models, textures, executable code or
other game assets are included.

Files read (and fingerprinted): Content/Data/CubeBlocks/*.sbc, Components.sbc,
BlockVariantGroups.sbc (the blocks the G-menu cycles through) and Blueprints.sbc
(assembler and refinery recipe amounts). For the shipped snapshot, read the
version from the game's main menu and the build id from Steam.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile

import safe_xml
from se_assets.cube_catalog import CubeBlockCatalog, CATALOG_SCHEMA


def read_variant_groups(path: Path) -> dict:
    """Group name -> sorted "Type/Subtype" tokens, from BlockVariantGroups.sbc."""
    if not path.is_file():
        return {}
    groups = {}
    root = safe_xml.parse(path).getroot()
    for group in root.findall("./{*}BlockVariantGroups/{*}BlockVariantGroup"):
        ident = group.find("./{*}Id")
        name = ident.get("Subtype") if ident is not None else None
        if not name:
            continue
        members = set()
        for block in group.findall("./{*}Blocks/{*}Block"):
            type_id = (block.get("Type") or "").replace("MyObjectBuilder_", "")
            if type_id:
                members.add(f"{type_id}/{block.get('Subtype') or ''}")
        if members:
            groups[name] = sorted(members)
    return dict(sorted(groups.items()))


def _items(parent) -> list:
    return [(i.get("TypeId"), i.get("SubtypeId"), float(i.get("Amount", "0"))) for i in parent]


def read_recipes(path: Path) -> tuple:
    """Ingots per component at 1x assembler efficiency, and ingot per ore at the base refinery recipe."""
    if not path.is_file():
        return {}, {}
    components: dict = {}
    ores: dict = {}
    root = safe_xml.parse(path).getroot()
    for blueprint in root.findall("./{*}Blueprints/{*}Blueprint"):
        subtype = blueprint.findtext("./{*}Id/{*}SubtypeId") or ""
        prerequisites = _items(blueprint.findall("./{*}Prerequisites/{*}Item"))
        single = blueprint.find("./{*}Result")
        results = _items([single]) if single is not None else _items(blueprint.findall("./{*}Results/{*}Item"))
        if len(results) != 1 or not prerequisites or results[0][2] <= 0:
            continue
        kind, name, amount = results[0]
        if kind == "Component" and all(p[0] == "Ingot" for p in prerequisites):
            components.setdefault(name, {p[1]: round(p[2] / amount, 6) for p in prerequisites})
        elif (kind == "Ingot" and len(prerequisites) == 1 and prerequisites[0][0] == "Ore"
              and subtype == f"{name}OreToIngot" and prerequisites[0][2] > 0):
            ores[name] = round(amount / prerequisites[0][2], 6)
    return dict(sorted(components.items())), dict(sorted(ores.items()))


def build(install: Path, output: Path, version: str, steam_build: str) -> dict:
    with tempfile.TemporaryDirectory() as scratch:
        catalog = CubeBlockCatalog(Path(scratch) / "catalog.json").load(install, force=True)
    if not catalog.definitions:
        raise ValueError("No SE1 block definitions found")
    masses = {}
    digest = hashlib.sha256()
    data = install / "Content" / "Data"
    sources = sorted((data / "CubeBlocks").rglob("*.sbc")) + [data / "Components.sbc", data / "BlockVariantGroups.sbc",
                                                                data / "Blueprints.sbc"]
    for path in sources:
        if not path.is_file():
            continue
        digest.update(path.relative_to(data).as_posix().encode() + b"\0")
        digest.update(path.read_bytes())
        if path.name != "Components.sbc":
            continue
        root = safe_xml.parse(path).getroot()
        for component in root.findall("./{*}Components/*"):
            subtype = component.findtext("./{*}Id/{*}SubtypeId")
            if subtype:
                masses[subtype] = float(component.findtext("{*}Mass", "0"))
    variant_groups = read_variant_groups(data / "BlockVariantGroups.sbc")
    component_recipes, ore_yields = read_recipes(data / "Blueprints.sbc")
    blocks = []
    for definition in sorted(catalog.definitions.values(), key=lambda d: d.key):
        item = asdict(definition)
        item.pop("model_path")
        item.pop("model_offset")
        blocks.append(item)
    payload = {
        "schema": CATALOG_SCHEMA,
        "game": "Space Engineers 1",
        "version": version,
        "steam_build": steam_build,
        "definition_sha256": digest.hexdigest(),
        "component_masses": masses,
        "variant_groups": variant_groups,
        "component_recipes": component_recipes,
        "ore_yields": ore_yields,
        "definitions": blocks,
    }
    safe_xml.atomic_write_text(output, json.dumps(payload, indent=2) + "\n")
    return payload

