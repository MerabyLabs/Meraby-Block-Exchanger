"""
Blueprint Converter Module
Handles safe copying and block conversion of Space Engineers blueprints.
"""

from __future__ import annotations

import shutil
import hashlib
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import safe_xml
from blueprint_mod_warning import armor_category_enabled, warning_for_blueprint_file
from mappings import MappingRegistry
from se_armor_replacer import ArmorBlockReplacer, BinaryCacheError, remove_blueprint_binary_cache

_SHIP_BLUEPRINT_TYPE = "MyObjectBuilder_ShipBlueprintDefinition"


def stage_blueprint_for_spawn(source: Path, dest: Path) -> Tuple[Path, str, bool]:
    """Copy a blueprint folder for spawn and delete ``bp.sbcB5``.

    Does not rewrite block subtypes, ModItem, WorkshopId, or DLC entries.
    Returns ``(dest, mod_warning, binary_cache_removed)``. A locked cache
    raises ``BinaryCacheError`` and the destination folder is removed.
    """
    source = Path(source)
    dest = Path(dest)
    if source.is_file():
        if source.name.lower() != "bp.sbc":
            raise ValueError(f"Stage a blueprint folder or bp.sbc, not {source.name}")
        source_dir = source.parent
    else:
        source_dir = source
    bp_file = source_dir / "bp.sbc"
    if not bp_file.is_file():
        raise FileNotFoundError(f"No bp.sbc found in: {source_dir}")
    safe_xml.validate_new_copy_destination(source_dir, dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mbx-spawn-", dir=dest.parent) as temporary:
        staged = Path(temporary) / "blueprint"
        shutil.copytree(source_dir, staged)
        removed = False
        binary_bp_file = staged / "bp.sbcB5"
        if binary_bp_file.exists():
            remove_blueprint_binary_cache(binary_bp_file)
            removed = True
        warning = warning_for_blueprint_file(staged / "bp.sbc")
        safe_xml.validate_new_copy_destination(source_dir, dest)
        safe_xml.publish_new_directory(staged, dest)
    return dest, warning, removed


def copy_blueprint_folder(source_dir: Path, dest_dir: Path, identity: Optional[str] = None) -> Path:
    """Copy a blueprint folder, drop ``bp.sbcB5``, and sync ship identity.

    The original folder is not modified. A locked cache raises
    ``BinaryCacheError`` and the destination is removed.
    """
    source_dir = Path(source_dir)
    dest_dir = Path(dest_dir)
    bp_file = source_dir / "bp.sbc"
    if not bp_file.is_file():
        raise FileNotFoundError(f"No bp.sbc found in: {source_dir}")
    safe_xml.validate_new_copy_destination(source_dir, dest_dir)
    shutil.copytree(source_dir, dest_dir)
    binary_bp_file = dest_dir / "bp.sbcB5"
    if binary_bp_file.exists():
        try:
            remove_blueprint_binary_cache(binary_bp_file)
        except BinaryCacheError:
            shutil.rmtree(dest_dir, ignore_errors=True)
            raise
    out_file = dest_dir / "bp.sbc"
    _sync_ship_blueprint_identity(out_file, identity or dest_dir.name)
    return out_file


def _iter_cube_blocks(root):
    return list(safe_xml.iter_cube_blocks(root))


def _apply_subtype_text(block, target: str) -> None:
    subtype_name = block.find("SubtypeName")
    subtype_id = block.find("SubtypeId")
    if subtype_name is not None:
        subtype_name.text = target
    if subtype_id is not None:
        subtype_id.text = target


def _scale_subtype_prefix(current_val: str, source_prefix: str, dest_prefix: str) -> Optional[str]:
    """Swap a leading Large/Small grid prefix only.

    A mid-string Large↔Small replace turns LargeBlockLargeThrust into
    SmallBlockSmallThrust. Lg↔Sm inside a name is the same class of miss.
    """
    if current_val.startswith(source_prefix):
        return dest_prefix + current_val[len(source_prefix):]
    lowered = source_prefix.lower()
    if current_val.startswith(lowered):
        return dest_prefix.lower() + current_val[len(lowered):]
    return None


def _sync_ship_blueprint_identity(bp_file: Path, identity: str) -> None:
    """Set ShipBlueprint Id Subtype and DisplayName to the new folder name.

    Mirrors projector splits: Id carries Type plus Subtype, and DisplayName
    matches the blueprint the game lists. SubtypeId is updated only when the
    copied blueprint already has that child.
    """
    tree = safe_xml.parse(bp_file)
    root = tree.getroot()
    ships = root.findall(".//ShipBlueprint")
    if not ships:
        return
    for ship in ships:
        id_elem = ship.find("Id")
        if id_elem is None:
            id_elem = ET.Element("Id")
            ship.insert(0, id_elem)
        if not (id_elem.get("Type") or "").strip():
            id_elem.set("Type", _SHIP_BLUEPRINT_TYPE)
        id_elem.set("Subtype", identity)
        subtype_id = id_elem.find("SubtypeId")
        if subtype_id is not None:
            subtype_id.text = identity
        direct_subtype = ship.find("SubtypeId")
        if direct_subtype is not None:
            direct_subtype.text = identity
        display = ship.find("DisplayName")
        if display is None:
            display = ET.Element("DisplayName")
            id_index = list(ship).index(id_elem)
            ship.insert(id_index + 1, display)
        display.text = identity
    safe_xml.safe_write(tree, bp_file)


def required_dlcs(ship: ET.Element, catalog, listed: Sequence[str]) -> List[str]:
    """DLC names a ship's blocks need, for the blueprint's ``<DLC>`` list.

    Space Engineers writes one ``<DLC>`` per pack the blocks come from, and the
    blueprint screen shows them. A copy that swapped DLC blocks out must drop
    the packs it no longer uses. Known blocks decide the known packs; a listed
    pack the catalog has never heard of stays while any block is unknown,
    since that block may belong to it.
    """
    known_packs = {name for d in catalog.definitions.values() for name in d.dlc}
    needed: set = set()
    unknown_block = False
    from se_assets.block_identity import BlockIdentity
    # iter_cube_blocks also yields blocks stored under their concrete builder
    # tag (<MyObjectBuilder_AirVent>), not only <MyObjectBuilder_CubeBlock>.
    for block in safe_xml.iter_cube_blocks(ship):
        identity = BlockIdentity.from_block(block)
        definition = catalog.get_exact(identity.type_id, identity.subtype_id)
        if definition is None:
            unknown_block = True
            continue
        needed.update(definition.dlc)
    if unknown_block:
        needed.update(name for name in listed if name not in known_packs)
    ordered = [name for name in listed if name in needed]
    ordered += sorted(needed - set(ordered))
    return ordered


def _sync_ship_blueprint_dlcs(bp_file: Path, catalog=None) -> None:
    """Rewrite each ShipBlueprint's ``<DLC>`` list to what its blocks still need."""
    if catalog is None:
        from se_assets.compatibility import baseline_catalog
        catalog = baseline_catalog()
    tree = safe_xml.parse(bp_file)
    changed = False
    for ship in tree.getroot().iter():
        if safe_xml.local_tag(ship.tag) != "ShipBlueprint":
            continue
        children = list(ship)
        old = [c for c in children if safe_xml.local_tag(c.tag) == "DLC"]
        listed = [(c.text or "").strip() for c in old if (c.text or "").strip()]
        wanted = required_dlcs(ship, catalog, listed)
        if wanted == listed:
            continue
        if old:
            position = children.index(old[0])
            tag, tail = old[0].tag, old[-1].tail
            indent = old[0].tail
        else:
            anchor = next((c for c in children if safe_xml.local_tag(c.tag) == "DisplayName"), None)
            if anchor is None:
                anchor = next((c for c in children if safe_xml.local_tag(c.tag) == "Id"), None)
            position = children.index(anchor) + 1 if anchor is not None else 0
            tag = "DLC"
            indent = anchor.tail if anchor is not None else None
            tail = indent
        for element in old:
            ship.remove(element)
        for offset, name in enumerate(wanted):
            element = ET.Element(tag)
            element.text = name
            element.tail = indent if offset < len(wanted) - 1 else tail
            ship.insert(position + offset, element)
        changed = True
    if changed:
        safe_xml.safe_write(tree, bp_file)


class BlueprintConverter:
    """Converts blueprints by copying and applying selected mapping categories."""

    HEAVYARMOR_PREFIX = "HEAVYARMOR_"
    LIGHTARMOR_PREFIX = "LIGHTARMOR_"
    CONVERTED_PREFIX = "CONVERTED_"
    REVERSED_PREFIX = "REVERSED_"

    def __init__(
        self,
        verbose: bool = False,
        reverse: bool = False,
        enabled_categories: Optional[Sequence[str]] = None,
        include_profiles: bool = True,
        profile_dir: Optional[Path] = None,
        registry: Optional[MappingRegistry] = None,
    ):
        self.verbose = verbose
        self.reverse = reverse
        self.enabled_categories = list(enabled_categories) if enabled_categories else ["armor"]
        self.replacer = ArmorBlockReplacer(
            verbose=verbose,
            reverse=reverse,
            enabled_categories=self.enabled_categories,
            registry=registry,
            include_profiles=include_profiles,
            profile_dir=profile_dir,
        )
        self.prefix = self._select_prefix()
        self._history: List[Path] = []
        self._owned_outputs: Dict[Path, str] = {}
        self.last_skipped_pairs: List[str] = []
        self.last_mod_block_warning = ""
        self.removed_binary_cache = False

    def _select_prefix(self) -> str:
        normalized = [name.lower() for name in self.enabled_categories]
        only_armor = normalized == ["armor"]
        if only_armor and not self.reverse:
            return self.HEAVYARMOR_PREFIX
        if only_armor and self.reverse:
            return self.LIGHTARMOR_PREFIX
        return self.REVERSED_PREFIX if self.reverse else self.CONVERTED_PREFIX

    def log(self, message: str) -> None:
        if self.verbose:
            print(f"[CONVERTER] {message}")

    def _require_blueprint_dir(self, source_path: Path) -> Path:
        source_path = Path(source_path)
        if not source_path.exists():
            raise FileNotFoundError(f"Source blueprint not found: {source_path}")
        if source_path.is_file() and source_path.name.lower() == "bp.sbc":
            source_path = source_path.parent
        if not source_path.is_dir():
            raise ValueError(f"Source must be a directory: {source_path}")
        bp_file = source_path / "bp.sbc"
        if not bp_file.exists():
            raise ValueError(f"No bp.sbc found in: {source_path}")
        return source_path.resolve()

    @staticmethod
    def _output_fingerprint(path: Path) -> str:
        digest = hashlib.sha256()
        if path.resolve() != path or path.is_symlink():
            raise ValueError("Refusing an output path that has been redirected")
        for item in sorted(path.rglob("*")):
            if item.is_symlink() or getattr(item.stat(), "st_file_attributes", 0) & 0x400:
                raise ValueError("Refusing an output containing links or junctions")
            digest.update(item.relative_to(path).as_posix().encode())
            if item.is_file():
                with item.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
        return digest.hexdigest()

    def _publish_copy(self, source: Path, destination: Path, transform):
        """Transform an isolated copy before exposing it to the game or history."""
        if destination.parent != source.parent or destination == source:
            raise ValueError("Converted output must be a new sibling blueprint folder")
        if destination.exists():
            raise FileExistsError(f"Converted copy already exists: {destination}")
        with tempfile.TemporaryDirectory(prefix="sebx-stage-", dir=source.parent.parent,
                                         ignore_cleanup_errors=True) as temporary:
            stage = Path(temporary) / "blueprint"
            bp_file = self._copy_blueprint_folder(source, stage, destination.name)
            result = transform(bp_file)
            # A transform may rewrite bp.sbc from a tree parsed off the source;
            # sync the ship name to the new folder after it.
            _sync_ship_blueprint_identity(bp_file, destination.name)
            # Swapped-out DLC blocks must not keep their pack in the header list.
            _sync_ship_blueprint_dlcs(bp_file)
            fingerprint = self._output_fingerprint(stage.resolve())
            if destination.exists():
                raise FileExistsError(f"Converted copy already exists: {destination}")
            safe_xml.publish_new_directory(stage, destination)
        self._owned_outputs[destination] = fingerprint
        self._history.append(destination)
        return result

    def _copy_blueprint_folder(self, source_path: Path, dest_path: Path, identity: Optional[str] = None) -> Path:
        if dest_path.exists():
            raise FileExistsError(f"Converted copy already exists: {dest_path}")
        self.log(f"Copying blueprint folder: {source_path.name} -> {dest_path.name}")
        # Drop bp.sbcB5 before any subtype rewrite. A lock raises BinaryCacheError
        # and the new folder is removed, so the game never sees a converted name
        # paired with the stale binary cache.
        had_cache = (source_path / "bp.sbcB5").exists()
        bp_file = copy_blueprint_folder(source_path, dest_path, identity)
        if had_cache:
            self.log(f"Removing binary blueprint cache: {dest_path / 'bp.sbcB5'}")
            self.removed_binary_cache = True
        return bp_file

    def _rewrite_with_mapping(self, bp_file: Path, mapping: Dict[str, str]) -> Tuple[int, int]:
        replacer = ArmorBlockReplacer(include_profiles=False)
        replacer.mapping = dict(mapping)
        return replacer.process_blueprint(str(bp_file), create_backup=False)

    def vanillafy_blueprint(self, source_path: Path) -> Tuple[Path, int, int]:
        from mappings.dlc_substitution import DLC_TO_BASE_PAIRS
        return self._create_mapped_copy(source_path, "VANILLA_", DLC_TO_BASE_PAIRS)

    def _create_mapped_copy(self, source_path: Path, prefix: str, mapping: Dict[str, str]) -> Tuple[Path, int, int]:
        source_path = self._require_blueprint_dir(source_path)
        bp_file = source_path / "bp.sbc"
        # Tool tables (Survival Sanity, Upgrade to Prototech, Vanillafy) hold
        # candidates. Apply the pairs the catalog accepts; a block whose
        # counterpart has another footprint or type stays as it is and is
        # reported. With nothing safe to apply, fail before writing anything.
        from se_assets.compatibility import conversion_catalog, validate_mapping
        safe, skipped = validate_mapping(mapping, conversion_catalog())
        full = ArmorBlockReplacer(include_profiles=False)
        full.mapping = dict(mapping)
        try:
            full.process_blueprint(str(bp_file), dry_run=True)
            unsafe_hits: List[str] = []
        except ValueError as exc:
            unsafe_hits = [str(exc)]
        validator = ArmorBlockReplacer(include_profiles=False)
        validator.mapping = dict(safe)
        validator.process_blueprint(str(bp_file), dry_run=True)
        if unsafe_hits and not validator.change_log:
            raise ValueError(unsafe_hits[0])
        self.last_skipped_pairs = [f"{i.source} -> {i.target}: {i.reason}" for i in skipped
                                   if unsafe_hits and i.source in unsafe_hits[0]]
        self.last_mod_block_warning = ""
        destination = self._free_destination(source_path.parent, f"{prefix}{source_path.name}")
        scanned, converted = self._publish_copy(source_path, destination,
            lambda path: self._rewrite_with_mapping(path, safe))
        from blueprint_mod_warning import warning_for_blueprint_file
        self.last_mod_block_warning = warning_for_blueprint_file(destination / "bp.sbc")
        return destination, scanned, converted

    @staticmethod
    def _free_destination(parent: Path, name: str) -> Path:
        """``name``, or ``name (2)``, ``name (3)``… when a copy with that name already exists."""
        candidate = parent / name
        number = 2
        while candidate.exists():
            candidate = parent / f"{name} ({number})"
            number += 1
        return candidate

    def create_converted_blueprint(
        self,
        source_path: Path,
        custom_mapping: Optional[Dict[str, str]] = None,
        selected_subtypes: Optional[Iterable[str]] = None,
        custom_suffix: Optional[str] = None,
    ) -> Tuple[Path, int, int]:
        """
        Create a new blueprint folder with converted blocks.
        """
        source_path = self._require_blueprint_dir(source_path)
        self.replacer.process_blueprint(str(source_path / "bp.sbc"), dry_run=True,
                                       custom_mapping=custom_mapping, selected_subtypes=selected_subtypes)
        if custom_suffix:
            if any(c in custom_suffix for c in '/\\:') or custom_suffix in (".", ".."):
                raise ValueError("Conversion suffix must be a plain name, not a path")
            dest_path = source_path.parent / f"{custom_suffix}_{source_path.name}"
        else:
            dest_path = self.get_destination_path(source_path)

        self.last_mod_block_warning = ""
        self.removed_binary_cache = False
        blocks_scanned, replacements = self._publish_copy(source_path, dest_path,
            lambda path: self.replacer.process_blueprint(
            str(path),
            create_backup=False,
            custom_mapping=custom_mapping,
            selected_subtypes=selected_subtypes,
        ))
        if armor_category_enabled(self.replacer.enabled_categories):
            self.last_mod_block_warning = self.replacer.mod_block_warning
        self.log(f"Conversion complete ({replacements} replacement(s))")
        return dest_path, blocks_scanned, replacements

    def create_selective_converted_blueprint(
        self,
        source_path: Path,
        custom_mapping: Dict[str, str],
        selected_subtypes: Optional[Iterable[str]] = None,
    ) -> Tuple[Path, int, int]:
        """Create a custom converted copy using per-block source/target pairs."""
        return self.create_converted_blueprint(
            source_path=source_path,
            custom_mapping=custom_mapping,
            selected_subtypes=selected_subtypes,
            custom_suffix="Custom",
        )

    def create_heavy_armor_blueprint(self, source_path: Path) -> Tuple[Path, int, int]:
        """
        Backward-compatible wrapper for existing callers.
        """
        return self.create_converted_blueprint(source_path)

    def get_destination_path(self, source_path: Path) -> Path:
        source_path = Path(source_path)
        return source_path.parent / f"{self.prefix}{source_path.name}"

    def check_destination_exists(self, source_path: Path) -> bool:
        return self.get_destination_path(source_path).exists()

    def delete_heavy_armor_blueprint(self, source_path: Path) -> bool:
        """
        Backward-compatible delete method.
        """
        return self.delete_converted_blueprint(source_path)

    def delete_converted_blueprint(self, source_path: Path) -> bool:
        dest_path = self.get_destination_path(Path(source_path).resolve())
        if dest_path.exists():
            self._remove_owned_output(dest_path)
            return True
        return False

    def _remove_owned_output(self, path: Path) -> None:
        expected = self._owned_outputs.get(path)
        if expected is None or expected != self._output_fingerprint(path):
            raise ValueError("Output was not created in this session, or has changed; keep it and remove it manually if intended.")
        shutil.rmtree(path)
        self._owned_outputs.pop(path, None)

    def undo_last_conversion(self) -> Optional[Path]:
        """
        Delete the most recently created converted blueprint, if present.
        """
        while self._history:
            path = self._history[-1]
            if path.exists():
                self._remove_owned_output(path)
                self._history.pop()
                self.log(f"Undo conversion: removed {path}")
                return path
            self._history.pop()
        return None

    def scale_grid_size(self, source_path: Path, target_size: str) -> Tuple[Path, int, int]:
        """Scale a single armor grid geometrically, retaining cell coordinates.

        Changing metres per cell must not also scale Min: doing both separates
        adjacent blocks (or rounds several blocks onto the same cell). Functional
        blocks and mechanical grids require dedicated inventory/link migration.
        """
        from se_assets.block_identity import BlockIdentity
        from se_assets.compatibility import conversion_catalog

        source_path = self._require_blueprint_dir(source_path)
        target_size = target_size.strip().capitalize()
        if target_size not in ("Large", "Small"):
            raise ValueError(f"Invalid target grid size: {target_size}")
        tree = safe_xml.parse(source_path / "bp.sbc")
        grids = safe_xml.iter_cube_grids(tree.getroot())
        if len(grids) != 1:
            raise ValueError("Scaling supports a single armor grid; mechanical subgrids are unsupported.")
        grid = grids[0]
        size_element = grid.find("{*}GridSizeEnum")
        if size_element is None or size_element.text not in ("Large", "Small"):
            raise ValueError("Blueprint has no valid grid size.")
        old_size = size_element.text
        if old_size == target_size:
            raise ValueError(f"Blueprint is already {target_size}.")
        catalog = conversion_catalog()
        planned = []
        issues = []
        known_armor = set(ArmorBlockReplacer.LIGHT_TO_HEAVY) | set(ArmorBlockReplacer.HEAVY_TO_LIGHT)
        for block in safe_xml.iter_blocks_in_grid(grid):
            identity = BlockIdentity.from_block(block)
            source = catalog.get_exact(identity.type_id, identity.subtype_id)
            target_name = identity.subtype_id.replace(old_size, target_size, 1)
            target = catalog.get_exact(identity.type_id, target_name)
            if (identity.type_id != "CubeBlock" or identity.subtype_id not in known_armor
                    or source is None or target is None or not target.public
                    or source.cube_size != old_size or target.cube_size != target_size
                    or source.size != target.size):
                issues.append(f"{identity.key}: no safe same-shape armor counterpart")
                continue
            planned.append((block, BlockIdentity(target.type_id, target.subtype_id)))
        if not planned or issues:
            raise ValueError("Scaling blocked: " + "; ".join(issues[:20] or ["no armor blocks"]))
        for block, identity in planned:
            identity.apply(block)
        size_element.text = target_size
        prefix = "SCALED_SMALL_" if target_size == "Small" else "SCALED_LARGE_"
        destination = source_path.parent / f"{prefix}{source_path.name}"
        self._publish_copy(source_path, destination, lambda path: safe_xml.safe_write(tree, path))
        return destination, len(planned), len(planned)

    def survival_sanity_prototech(self, source_path: Path) -> Tuple[Path, int, int]:
        """Replace uncraftable Prototech blocks with survival-craftable vanilla counterparts."""
        from mappings.prototech import get_survival_sanity_mapping

        return self._create_mapped_copy(source_path, "SURVIVAL_READY_", get_survival_sanity_mapping())

    def make_dlc_free(self, source_path: Path) -> Tuple[Path, int, int]:
        """Swap DLC blocks for same-size base-game variants so players without the DLC can paste the ship."""
        from mappings.dlc_substitution import dlc_free_pairs

        return self._create_mapped_copy(source_path, "DLCFREE_", dlc_free_pairs())

    def upgrade_to_prototech(self, source_path: Path) -> Tuple[Path, int, int]:
        """Upgrade standard vanilla blocks to Factorum Prototech equivalents."""
        from mappings.prototech import VANILLA_TO_PROTOTECH_PAIRS

        return self._create_mapped_copy(source_path, "PROTOTECH_", VANILLA_TO_PROTOTECH_PAIRS)
