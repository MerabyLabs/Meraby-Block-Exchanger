"""Rebuild data/se1_catalog.json from an installed Space Engineers 1.

Only definition identifiers, dimensions, numerical costs, recipe amounts and
variant group membership are exported; no game assets. See
se_assets/catalog_export.py for what is read.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from se_assets.catalog_export import build  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("install", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/se1_catalog.json"))
    parser.add_argument("--version", required=True, help="game version, e.g. 1.211.xxx")
    parser.add_argument("--steam-build", default="unknown", help="Steam build id")
    args = parser.parse_args()
    data = build(args.install, args.output, args.version, args.steam_build)
    print(f"Exported {len(data['definitions'])} definitions to {args.output}")
