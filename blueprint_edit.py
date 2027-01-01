"""
In-memory preview edits and Save As for Space Engineers blueprints.

Mutates a copied bp.sbc (CubeBlocks delete / Min move). Never silently
overwrites the source folder under Blueprints/local.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import stat
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple
import xml.etree.ElementTree as ET

import safe_xml
from se_render.orientation import (
    cell_size_meters,
    invert_rigid_mat4,
    mat3_to_mat4,
    mul_mat4,
    orientation_matrix,
)
from se_render.scene_graph import BlockInstance, _blocks_in_grid, _iter_cube_grids, _text


Identity = Tuple[str, Tuple[int, int, int], str]
logger = logging.getLogger(__name__)


@dataclass
class GridEditSession:
    """Deletes, hides (inspect only), and 1-cell moves. Undo is one level."""

    source_path: Optional[Path] = None
    deleted: Set[Identity] = field(default_factory=set)
    hidden: Set[Identity] = field(default_factory=set)
    moves: Dict[Identity, Tuple[int, int, int]] = field(default_factory=dict)
    _undo: Optional[dict] = None

    def snapshot(self) -> dict:
        return {
            "deleted": set(self.deleted),
            "hidden": set(self.hidden),
            "moves": dict(self.moves),
        }

    def restore(self, snap: dict) -> None:
        self.deleted = set(snap.get("deleted") or ())
        self.hidden = set(snap.get("hidden") or ())
        self.moves = dict(snap.get("moves") or {})

    def _push_undo(self) -> None:
        self._undo = self.snapshot()

    def can_undo(self) -> bool:
        return self._undo is not None

    def undo(self) -> bool:
        if self._undo is None:
            return False
        self.restore(self._undo)
        self._undo = None
        return True

    def canonical_identity(self, ident: Identity) -> Identity:
        """Stable Min-only key: later picks at a move dest still refer to the source."""
        if ident in self.moves or ident in self.deleted or ident in self.hidden:
            return ident
        gid, mn, eid = ident
        if eid:
            return ident
        for key, dest in self.moves.items():
            kg, _km, ke = key
            if ke:
                continue
            if dest != mn:
                continue
            if gid and kg and kg != gid:
                continue
            return key
        return ident

    def delete(self, ident: Identity) -> None:
        self._push_undo()
        key = self.canonical_identity(ident)
        self.deleted.add(key)
        self.hidden.discard(key)

    def hide(self, ident: Identity) -> None:
        self._push_undo()
        self.hidden.add(self.canonical_identity(ident))

    def move(self, ident: Identity, current_min: Tuple[int, int, int], delta: Sequence[int]) -> Tuple[int, int, int]:
        self._push_undo()
        key = self.canonical_identity(ident)
        base = self.moves.get(key, current_min)
        nxt = (int(base[0] + delta[0]), int(base[1] + delta[1]), int(base[2] + delta[2]))
        if key != ident and ident in self.moves and ident != key:
            del self.moves[ident]
        self.moves[key] = nxt
        return nxt

    def is_removed(self, ident: Identity) -> bool:
        return self.canonical_identity(ident) in self.deleted

    def is_inspect_hidden(self, ident: Identity) -> bool:
        key = self.canonical_identity(ident)
        return key in self.hidden or key in self.deleted

    def min_for(self, ident: Identity, fallback: Tuple[int, int, int]) -> Tuple[int, int, int]:
        return self.moves.get(self.canonical_identity(ident), fallback)

    def committed_edits(self) -> Tuple[Set[Identity], Dict[Identity, Tuple[int, int, int]]]:
        """Deletes and moves keyed by the original CubeBlock identity."""
        deleted = {self.canonical_identity(ident) for ident in self.deleted}
        moves: Dict[Identity, Tuple[int, int, int]] = {}
        for ident, dest in self.moves.items():
            key = self.canonical_identity(ident)
            if key in deleted:
                continue
            moves[key] = dest
        return deleted, moves


def resolve_blueprint_dir(path: Path) -> Path:
    path = Path(path)
    if path.is_file() and path.name.lower() == "bp.sbc":
        return path.parent
    if path.is_dir() and (path / "bp.sbc").exists():
        return path
    raise FileNotFoundError(f"No blueprint folder / bp.sbc at {path}")


def unique_edited_dir(source_dir: Path) -> Path:
    parent = source_dir.parent
    base = source_dir.name
    candidate = parent / f"{base} (edited)"
    if not candidate.exists():
        return candidate
    n = 2
    while True:
        extra = parent / f"{base} (edited {n})"
        if not extra.exists():
            return extra
        n += 1


def _same_path(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return str(a) == str(b)


def copy_blueprint_folder(source_dir: Path, dest_dir: Path) -> Path:
    """Copy the whole blueprint folder. Refuses to clobber dest or the source."""
    source_dir = resolve_blueprint_dir(source_dir)
    dest_dir = Path(dest_dir)
    safe_xml.validate_new_copy_destination(source_dir, dest_dir)
    shutil.copytree(source_dir, dest_dir)
    cache = dest_dir / "bp.sbcB5"
    if cache.exists():
        cache.unlink()
    return dest_dir / "bp.sbc"


def _min_from_element(block: ET.Element) -> Tuple[int, int, int]:
    min_elem = block.find("Min")
    if min_elem is None:
        min_elem = block.find("{*}Min")
    if min_elem is None:
        return (0, 0, 0)
    return (
        int(float(min_elem.attrib.get("x", 0))),
        int(float(min_elem.attrib.get("y", 0))),
        int(float(min_elem.attrib.get("z", 0))),
    )


def _entity_id(block: ET.Element) -> str:
    return (_text(block, "EntityId") or "").strip()


def _identity(grid_eid: str, block: ET.Element) -> Identity:
    return (str(grid_eid or ""), _min_from_element(block), _entity_id(block))


def _matches(ident: Identity, grid_eid: str, block: ET.Element) -> bool:
    gid, mn, eid = ident
    if gid and gid != str(grid_eid or ""):
        return False
    block_eid = _entity_id(block)
    if eid:
        # A present EntityId never falls back to Min — that deletes the wrong block.
        return bool(block_eid) and eid == block_eid
    return mn == _min_from_element(block)


def _cube_blocks_parent(grid: ET.Element) -> ET.Element:
    parent = grid.find("CubeBlocks")
    if parent is None:
        parent = grid.find("{*}CubeBlocks")
    return parent if parent is not None else grid


def _index_cube_blocks(root: ET.Element) -> dict:
    """One O(N) pass: identity lookups for delete/move without scanning every ident."""
    by_eid: Dict[Tuple[str, str], Tuple[ET.Element, ET.Element]] = {}
    by_min: Dict[Tuple[str, Tuple[int, int, int]], Tuple[ET.Element, ET.Element]] = {}
    by_eid_any: Dict[str, List[Tuple[ET.Element, ET.Element, str]]] = {}
    by_min_any: Dict[Tuple[int, int, int], List[Tuple[ET.Element, ET.Element, str]]] = {}
    for grid in _iter_cube_grids(root):
        grid_eid = _text(grid, "EntityId") or ""
        parent = _cube_blocks_parent(grid)
        for block in _blocks_in_grid(grid):
            eid = _entity_id(block)
            mn = _min_from_element(block)
            if eid:
                if (grid_eid, eid) not in by_eid:
                    by_eid[(grid_eid, eid)] = (parent, block)
                by_eid_any.setdefault(eid, []).append((parent, block, grid_eid))
            if (grid_eid, mn) not in by_min:
                by_min[(grid_eid, mn)] = (parent, block)
            by_min_any.setdefault(mn, []).append((parent, block, grid_eid))
    return {
        "by_eid": by_eid,
        "by_min": by_min,
        "by_eid_any": by_eid_any,
        "by_min_any": by_min_any,
    }


def _indexed_hits(ident: Identity, index: dict) -> list:
    gid, mn, eid = ident
    hits = index["by_eid_any"].get(eid, []) if eid else index["by_min_any"].get(mn, [])
    return [hit for hit in hits if not gid or hit[2] == gid]


def _lookup_indexed_block(ident: Identity, index: dict) -> Optional[Tuple[ET.Element, ET.Element]]:
    hits = _indexed_hits(ident, index)
    if len(hits) > 1:
        raise ValueError("ambiguous block identity; no edit was applied")
    if hits:
        return hits[0][0], hits[0][1]
    return None


def _delete_hits(ident: Identity, index: dict) -> list:
    hits = _indexed_hits(ident, index)
    gid, _, eid = ident
    # Preserve the established repair behavior: a Min-only delete in one
    # specifically identified grid removes duplicate occupants of that cell.
    # It must never also delete the same coordinates in another grid.
    if len(hits) > 1 and (not gid or eid or len({id(hit[0]) for hit in hits}) != 1):
        raise ValueError("ambiguous block identity; no edit was applied")
    return [(parent, block) for parent, block, _ in hits]


def _delete_matching_blocks(root: ET.Element, identities: Sequence[Identity]) -> int:
    """Remove every live CubeBlock that matches a delete identity."""
    if not identities:
        return 0
    index = _index_cube_blocks(root)
    # Resolve every identity before mutating, and deduplicate aliases.
    hits = [hit for ident in identities for hit in _delete_hits(ident, index)]
    selected = {}
    for hit in hits:
        selected[id(hit[1])] = hit
    for parent, block in selected.values():
        parent.remove(block)
    return len(selected)


def collapse_min_only_moves(
    root: ET.Element,
    moves: Dict[Identity, Tuple[int, int, int]],
    index: Optional[dict] = None,
) -> Dict[Identity, Tuple[int, int, int]]:
    """
    Sequential Min-only nudges record a new key at each dest. If that key
    has no live CubeBlock, it is a continuation and must not be dropped.
    """
    if not moves:
        return {}
    collapsed = dict(moves)
    if index is None:
        index = _index_cube_blocks(root)
    changed = True
    while changed:
        changed = False
        for key, dest in list(collapsed.items()):
            gid, mn, eid = key
            if eid or _lookup_indexed_block(key, index) is not None:
                continue
            for src, src_dest in list(collapsed.items()):
                if src == key:
                    continue
                sg, _sm, se = src
                if se:
                    continue
                if src_dest != mn:
                    continue
                if gid and sg and gid != sg:
                    continue
                collapsed[src] = dest
                del collapsed[key]
                changed = True
                break
    return collapsed


def retarget_min_only_deletes(
    root: ET.Element,
    deleted: Sequence[Identity],
    moves: Dict[Identity, Tuple[int, int, int]],
    index: Optional[dict] = None,
) -> List[Identity]:
    """Move-then-delete without EntityId uses the dest Min; map it back to the source."""
    if not deleted:
        return []
    if index is None:
        index = _index_cube_blocks(root)
    out: List[Identity] = []
    for ident in deleted:
        gid, mn, eid = ident
        if eid or ident in moves or _delete_hits(ident, index):
            out.append(ident)
            continue
        retarget = None
        for src, dest in moves.items():
            sg, _sm, se = src
            if se:
                continue
            if dest != mn:
                continue
            if gid and sg and gid != sg:
                continue
            retarget = src
            break
        out.append(retarget or ident)
    return out


def apply_edits_to_tree(
    tree: ET.ElementTree,
    deleted: Iterable[Identity],
    moves: Dict[Identity, Tuple[int, int, int]],
    new_name: Optional[str] = None,
) -> Tuple[int, int]:
    """Remove deleted CubeBlocks and rewrite Min for moves. Returns (deleted, moved)."""
    root = tree.getroot()
    raw_moves = dict(moves)
    index = _index_cube_blocks(root)
    collapsed_moves = collapse_min_only_moves(root, raw_moves, index=index)
    deleted_list = retarget_min_only_deletes(root, list(deleted), collapsed_moves, index=index)
    deleted_set = set(deleted_list)
    # A malformed/ambiguous move must be refused before any deletion.
    for ident in collapsed_moves:
        _lookup_indexed_block(ident, index)
    removed = _delete_matching_blocks(root, deleted_list)
    # Rebuild after deletes so moves never touch detached nodes or stale keys.
    if removed:
        index = _index_cube_blocks(root)
    moved = 0
    for ident, nxt in collapsed_moves.items():
        if ident in deleted_set:
            continue
        hit = _lookup_indexed_block(ident, index)
        if hit is None:
            continue
        _parent, block = hit
        min_elem = block.find("Min")
        if min_elem is None:
            min_elem = block.find("{*}Min")
        if min_elem is None:
            # Origin is represented by an omitted Min in some exports.
            ns = block.tag.rsplit("}", 1)[0] + "}" if block.tag.startswith("{") else ""
            min_elem = ET.Element(ns + "Min")
            block.insert(0, min_elem)
        min_elem.attrib["x"] = str(int(nxt[0]))
        min_elem.attrib["y"] = str(int(nxt[1]))
        min_elem.attrib["z"] = str(int(nxt[2]))
        moved += 1
    if new_name:
        _rename_blueprint(root, new_name)
    return removed, moved


def _direct_child(parent: ET.Element, tag: str) -> Optional[ET.Element]:
    for child in parent:
        if safe_xml.local_tag(child.tag) == tag:
            return child
    return None


def _ship_blueprint_elem(root: ET.Element) -> Optional[ET.Element]:
    found = root.find(".//ShipBlueprint")
    if found is None:
        found = root.find(".//{*}ShipBlueprint")
    return found


def _rename_blueprint(root: ET.Element, name: str) -> None:
    """Rename only the blueprint-level DisplayName and ShipBlueprint/Id/SubtypeId."""
    ship = _ship_blueprint_elem(root)
    scope = ship if ship is not None else root
    display = _direct_child(scope, "DisplayName")
    if display is not None:
        display.text = name
    ident = _direct_child(scope, "Id")
    if ident is None:
        return
    if "Subtype" in ident.attrib:
        ident.set("Subtype", name)
    subtype = _direct_child(ident, "SubtypeId")
    if subtype is not None:
        subtype.text = name


def _file_digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _commit_confirmed_overwrite(tree: ET.ElementTree, bp_file: Path, original_sha: str) -> None:
    """Stage XML first; hold the exact old cache until publish definitively succeeds.

    The game must be closed for in-place edits. On failure, restore the held
    cache only to an absent cache path beside the unchanged original XML. If
    an outside writer changed either path, retain the held cache and report
    its location instead of overwriting a newly created file.
    """
    cache = bp_file.with_name(bp_file.name + "B5")
    recovery = Path(tempfile.mkdtemp(prefix=".mbx-overwrite-", dir=bp_file.parent))
    staged = recovery / "edited.xml"
    held = recovery / "original-cache.B5"
    committed = False
    primary_failure = False
    try:
        # Serialization/disk-space errors happen before the original cache
        # can be removed, and a successful staging stays on the same volume.
        safe_xml.safe_write(tree, staged)
        if _file_digest(bp_file) != original_sha:
            raise ValueError("Source blueprint changed during the edit; no overwrite applied.")
        try:
            info = cache.lstat()
        except FileNotFoundError:
            info = None
        if info is not None:
            if (not stat.S_ISREG(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & 0x400):
                raise ValueError("Refusing a redirected or non-file binary cache.")
            # Move, never unlink: failure on a locked file leaves the old
            # XML and binary untouched.
            safe_xml.publish_new_path(cache, held)
        if cache.exists() or cache.is_symlink():
            raise ValueError("Binary cache reappeared during edit. Close the game and retry.")
        if _file_digest(bp_file) != original_sha:
            raise ValueError("Source blueprint changed during the edit; no overwrite applied.")
        staged.replace(bp_file)
        committed = True
    except BaseException:
        primary_failure = True
        if held.exists():
            try:
                if _file_digest(bp_file) != original_sha:
                    raise ValueError("Source XML no longer matches the original.")
                safe_xml.publish_new_path(held, cache)
            except (OSError, ValueError) as recovery_error:
                raise RuntimeError(
                    f"Could not safely restore the original binary cache; it is retained at {held}. "
                    "Close the game and reconcile the source files."
                ) from recovery_error
        raise
    finally:
        # Delete held cache only after the new XML was published. On an
        # unresolvable rollback, keep the exact original bytes separately.
        try:
            staged.unlink(missing_ok=True)
            if committed:
                held.unlink(missing_ok=True)
            if not held.exists():
                recovery.rmdir()
        except OSError as cleanup_error:
            # Publication is the success boundary. A later housekeeping
            # failure must not invite a caller to repeat an applied edit,
            # or mask a pre-commit failure/failed rollback. Retain the
            # exact directory and report its path for separate cleanup.
            logger.warning(
                "Blueprint overwrite %s; cleanup pending at %s (%s)",
                "committed" if committed else "failed",
                recovery, cleanup_error,
            )
            if not committed and not primary_failure:
                raise


def save_blueprint_as(
    source_path: Path,
    deleted: Iterable[Identity],
    moves: Dict[Identity, Tuple[int, int, int]],
    dest_dir: Optional[Path] = None,
    overwrite_original: bool = False,
) -> Path:
    """
    Write a NEW blueprint folder with edits applied.

    overwrite_original=True is required to write back into the source
    folder. Default is a sibling "<name> (edited)".
    """
    source_dir = resolve_blueprint_dir(source_path)
    deleted_list = list(deleted)
    if overwrite_original:
        dest = source_dir
        if dest_dir is not None and not _same_path(Path(dest_dir), source_dir):
            raise ValueError("overwrite_original writes the source folder only")
        bp_file = dest / "bp.sbc"
        original_sha = _file_digest(bp_file)
        tree = safe_xml.parse(bp_file)
        apply_edits_to_tree(tree, deleted_list, moves, new_name=None)
        _commit_confirmed_overwrite(tree, bp_file, original_sha)
        return dest

    dest = Path(dest_dir) if dest_dir is not None else unique_edited_dir(source_dir)
    safe_xml.validate_new_copy_destination(source_dir, dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Never publish a partial folder if copy, XML edit, or cache removal fails.
    with tempfile.TemporaryDirectory(prefix="mbx-edit-", dir=dest.parent) as temporary:
        staged = Path(temporary) / "blueprint"
        bp_file = copy_blueprint_folder(source_dir, staged)
        tree = safe_xml.parse(bp_file)
        apply_edits_to_tree(tree, deleted_list, moves, new_name=dest.name)
        safe_xml.safe_write(tree, bp_file)
        safe_xml.validate_new_copy_destination(source_dir, dest)
        safe_xml.publish_new_path(staged, dest)
    return dest


def nudge_block_instance(block: BlockInstance, delta: Sequence[int]) -> BlockInstance:
    """Shift Min one cell and keep the world matrix consistent with the grid pose."""
    dx, dy, dz = int(delta[0]), int(delta[1]), int(delta[2])
    old_min = block.local_min
    new_min = (old_min[0] + dx, old_min[1] + dy, old_min[2] + dz)
    cell = cell_size_meters(block.grid_size)
    old_center = ((old_min[0] + 0.5) * cell, (old_min[1] + 0.5) * cell, (old_min[2] + 0.5) * cell)
    new_center = ((new_min[0] + 0.5) * cell, (new_min[1] + 0.5) * cell, (new_min[2] + 0.5) * cell)
    local = mat3_to_mat4(orientation_matrix(block.forward, block.up), old_center)
    grid_world = mul_mat4(block.world_matrix, invert_rigid_mat4(local))
    new_local = mat3_to_mat4(orientation_matrix(block.forward, block.up), new_center)
    block.min_x, block.min_y, block.min_z = new_min
    block.local_min = new_min
    block.world_matrix = mul_mat4(grid_world, new_local)
    return block


__all__ = [
    "GridEditSession",
    "Identity",
    "apply_edits_to_tree",
    "copy_blueprint_folder",
    "_index_cube_blocks",
    "_lookup_indexed_block",
    "_rename_blueprint",
    "nudge_block_instance",
    "resolve_blueprint_dir",
    "save_blueprint_as",
    "unique_edited_dir",
]
