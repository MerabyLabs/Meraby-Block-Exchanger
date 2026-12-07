"""Catalog-backed SE1 mapping validation. Unknown targets never reach a writer."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import os
from pathlib import Path
from typing import Dict, Mapping, Optional, Tuple

from resource_paths import resource_path
from se_assets.block_identity import BlockIdentity, normalize_type
from se_assets.cube_catalog import BlockDefinition, CubeBlockCatalog


def local_catalog_path() -> Path:
    """Block data the player refreshed from their own game (Tools menu)."""
    from resource_paths import user_data_dir
    return user_data_dir() / "se1_catalog.json"


def _keys(payload: dict) -> set:
    return {(d["type_id"], d["subtype_id"]) for d in payload.get("definitions", [])}


@lru_cache(maxsize=1)
def catalog_payload() -> dict:
    """The shipped snapshot, or the player's refreshed one when it knows every shipped block."""
    shipped = json.loads(resource_path("data", "se1_catalog.json").read_text(encoding="utf-8"))
    if os.getenv("SEBX_SE1_CATALOG") == "baseline":
        return shipped
    try:
        local = json.loads(local_catalog_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return shipped
    if local.get("schema") == shipped.get("schema") and _keys(shipped) <= _keys(local):
        return local
    return shipped


@lru_cache(maxsize=1)
def variant_groups() -> Dict[str, Tuple[str, ...]]:
    """Group name -> "Type/Subtype" tokens: the blocks the game's G-menu cycles through."""
    return {name: tuple(members) for name, members in catalog_payload().get("variant_groups", {}).items()}


_RESET_HOOKS: list = []


def on_catalog_reset(hook) -> None:
    """Run ``hook`` whenever the block data changes (other modules' caches built from it)."""
    _RESET_HOOKS.append(hook)


def reset_catalog_caches() -> None:
    catalog_payload.cache_clear()
    for hook in _RESET_HOOKS:
        hook()
    baseline_catalog.cache_clear()
    variant_groups.cache_clear()


def unknown_installed_blocks(installed: CubeBlockCatalog) -> int:
    """Blocks in the player's game that the block data in use does not list."""
    known = {f"{t}/{s}" for t, s in _keys(catalog_payload())}
    return sum(1 for key, d in installed.definitions.items() if d.public and key not in known)


def refresh_local_catalog(install: Path) -> int:
    """Re-export block data from the installed game for this player. Returns the definition count."""
    from datetime import date
    from se_assets.catalog_export import build
    payload = build(Path(install), local_catalog_path(), f"installed (refreshed {date.today().isoformat()})", "unknown")
    reset_catalog_caches()
    return len(payload["definitions"])


@lru_cache(maxsize=1)
def baseline_catalog() -> CubeBlockCatalog:
    payload = catalog_payload()
    catalog = CubeBlockCatalog()
    catalog.fingerprint = payload["definition_sha256"]
    for item in payload["definitions"]:
        raw = dict(item)
        raw["dlc"] = tuple(raw.get("dlc", []))
        definition = BlockDefinition(**raw, model_path="", model_offset=(0.0, 0.0, 0.0))
        catalog.definitions[definition.key] = definition
        if definition.subtype_id:
            catalog.by_subtype[definition.subtype_id] = definition
    return catalog


def conversion_catalog(install: Optional[Path] = None) -> CubeBlockCatalog:
    """Validate against the installed game when available, otherwise the baseline."""
    from se_assets.install_locator import resolve_install
    if os.getenv("SEBX_SE1_CATALOG") == "baseline":
        return baseline_catalog()
    if install is None:
        from app_settings import SettingsStore
        settings = SettingsStore().load()
        status = resolve_install(os.getenv("SEBX_SE1_INSTALL") or settings.space_engineers_install,
                                 allow_detect=not settings.space_engineers_cleared)
        install = status.path
    if install is None:
        return baseline_catalog()
    # load() checks definition timestamps, including game/mod updates.
    return CubeBlockCatalog().load(install)


def resolve_token(token: str, catalog: CubeBlockCatalog) -> Optional[BlockDefinition]:
    if "/" in token:
        type_id, subtype = token.split("/", 1)
        return catalog.get_exact(normalize_type(type_id), subtype)
    matches = [d for d in catalog.definitions.values() if d.subtype_id == token]
    if len(matches) == 1:
        return matches[0]
    # Legacy default-type tokens (e.g. Cockpit) are read compatibly, but writes
    # always use the resolved empty subtype and concrete object-builder type.
    return catalog.get_exact(token, "") if not matches else None


@dataclass(frozen=True)
class MappingIssue:
    source: str
    target: str
    reason: str


def validate_pair(source: str, target: str, catalog: CubeBlockCatalog) -> Optional[str]:
    before, after = resolve_token(source, catalog), resolve_token(target, catalog)
    if before is None:
        return "Source definition is missing or ambiguous"
    if after is None:
        return "Target definition is missing or ambiguous"
    if not after.public:
        return "Target is not a public buildable definition"
    if before.type_id != after.type_id:
        return "Object-builder type changes require an explicit field migration"
    if before.cube_size != after.cube_size:
        return "Target uses a different grid size"
    if before.size != after.size:
        return "Target footprint differs; automatic resizing is unsupported"
    return None


def validate_mapping(mapping: Mapping[str, str], catalog: CubeBlockCatalog):
    valid: Dict[str, str] = {}
    issues = []
    for source, target in mapping.items():
        reason = validate_pair(source, target, catalog)
        if reason:
            issues.append(MappingIssue(source, target, reason))
        else:
            valid[source] = target
    return valid, issues


def compile_mapping(mapping: Mapping[str, str], catalog: CubeBlockCatalog):
    valid, issues = validate_mapping(mapping, catalog)
    compiled: Dict[BlockIdentity, BlockIdentity] = {}
    for source, target in valid.items():
        before, after = resolve_token(source, catalog), resolve_token(target, catalog)
        assert before is not None and after is not None
        compiled[BlockIdentity(before.type_id, before.subtype_id)] = BlockIdentity(after.type_id, after.subtype_id)
    return compiled, issues
