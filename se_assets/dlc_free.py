"""Make blueprints pasteable without DLC.

The game's BlockVariantGroups (the blocks the G-menu cycles through) say which
blocks are variants of each other. A DLC block gets a base-game replacement
only when its group holds exactly one public base-game block of the same
object-builder type, grid size, footprint and topology. Anything else is left
alone and reported, so a conversion never guesses.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional

import safe_xml
from se_assets.block_identity import BlockIdentity
from se_assets.compatibility import variant_groups
from se_assets.cube_catalog import BlockDefinition, CubeBlockCatalog


def _signature(definition: BlockDefinition) -> tuple:
    return (definition.type_id, definition.cube_size, definition.size,
            definition.cube_topology, definition.block_topology)


def _token(definition: BlockDefinition, subtype_counts: Counter) -> str:
    if definition.subtype_id and subtype_counts[definition.subtype_id] == 1:
        return definition.subtype_id
    return f"{definition.type_id}/{definition.subtype_id}"


def generated_dlc_pairs(
    catalog: CubeBlockCatalog,
    groups: Optional[Mapping[str, Iterable[str]]] = None,
) -> Dict[str, str]:
    """DLC subtype -> base-game token, only where the replacement is unambiguous."""
    groups = variant_groups() if groups is None else groups
    subtype_counts = Counter(d.subtype_id for d in catalog.definitions.values())
    pairs: Dict[str, str] = {}
    for members in groups.values():
        defs = [catalog.definitions[m] for m in members if m in catalog.definitions]
        for source in defs:
            if not source.dlc or not source.subtype_id or subtype_counts[source.subtype_id] != 1:
                continue
            bases = [d for d in defs if not d.dlc and d.public and _signature(d) == _signature(source)]
            if len(bases) == 1:
                pairs[source.subtype_id] = _token(bases[0], subtype_counts)
    return dict(sorted(pairs.items()))


@dataclass
class DlcReport:
    """DLC blocks in a blueprint, split by whether MBX can replace them."""

    total_blocks: int = 0
    replaceable: Counter = field(default_factory=Counter)
    kept: Counter = field(default_factory=Counter)
    by_dlc: Counter = field(default_factory=Counter)

    @property
    def dlc_blocks(self) -> int:
        return sum(self.replaceable.values()) + sum(self.kept.values())

    def summary_lines(self, limit: int = 12) -> List[str]:
        if not self.dlc_blocks:
            return ["No DLC blocks found. This blueprint pastes without DLC."]
        lines = [f"{self.dlc_blocks} DLC blocks: {sum(self.replaceable.values())} replaceable, "
                 f"{sum(self.kept.values())} have no base-game twin."]
        lines.append("Needs: " + ", ".join(f"{name} ({count})" for name, count in self.by_dlc.most_common()))
        if self.kept:
            lines.append("Kept (no same-size base-game block):")
            for subtype, count in self.kept.most_common(limit):
                lines.append(f"  {subtype} x{count}")
            if len(self.kept) > limit:
                lines.append(f"  ... and {len(self.kept) - limit} more types")
        return lines


    def leftover_lines(self, replaced: int, limit: int = 12) -> List[str]:
        """Result of a DLC-free copy: what was replaced, then what still needs DLC in the copy."""
        lines = [f"Replaced {replaced:,} DLC blocks with base-game versions."]
        if not self.dlc_blocks:
            lines.append("Nothing else needs DLC. This copy pastes without DLC.")
            return lines
        lines.append(f"{self.dlc_blocks:,} blocks still need DLC because the base game has no same-size version:")
        lines.append("Needs: " + ", ".join(f"{name} ({count})" for name, count in self.by_dlc.most_common()))
        remaining = self.replaceable + self.kept
        for subtype, count in remaining.most_common(limit):
            lines.append(f"  {subtype} x{count}")
        if len(remaining) > limit:
            lines.append(f"  ... and {len(remaining) - limit} more types")
        return lines


def scan_blueprint_dlc(
    bp_file: Path,
    catalog: CubeBlockCatalog,
    mapping: Optional[Mapping[str, str]] = None,
) -> DlcReport:
    """Count DLC blocks in a bp.sbc. ``mapping`` holds the replacements on offer."""
    tree = safe_xml.parse(Path(bp_file))
    report = DlcReport()
    mapping = mapping or {}
    for block in tree.getroot().iter():
        if safe_xml.local_tag(block.tag) != "MyObjectBuilder_CubeBlock":
            continue
        report.total_blocks += 1
        identity = BlockIdentity.from_block(block)
        definition = catalog.get_exact(identity.type_id, identity.subtype_id)
        if definition is None or not definition.dlc:
            continue
        for name in definition.dlc:
            report.by_dlc[name] += 1
        if identity.token in mapping or identity.subtype_id in mapping:
            report.replaceable[identity.token] += 1
        else:
            report.kept[identity.token] += 1
    return report


def definitions_for_token(token: str, catalog: CubeBlockCatalog) -> List[BlockDefinition]:
    if "/" in token:
        type_id, subtype = token.split("/", 1)
        hit = catalog.get_exact(type_id, subtype)
        return [hit] if hit else []
    return [d for d in catalog.definitions.values() if d.subtype_id == token]


def dlc_counts(
    block_counts: Mapping[str, int],
    catalog: CubeBlockCatalog,
    mapping: Mapping[str, str],
) -> DlcReport:
    """DLC report from analytics block counts (subtype or Type/Subtype tokens)."""
    report = DlcReport(total_blocks=sum(int(n) for n in block_counts.values()))
    for token, count in block_counts.items():
        defs = definitions_for_token(token, catalog)
        if len(defs) != 1 or not defs[0].dlc:
            continue
        for name in defs[0].dlc:
            report.by_dlc[name] += int(count)
        bucket = report.replaceable if (token in mapping or defs[0].subtype_id in mapping) else report.kept
        bucket[token] += int(count)
    return report

