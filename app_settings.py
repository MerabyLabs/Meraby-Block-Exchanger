"""
Persistent application settings.
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


def _default_settings_path() -> Path:
    # Keep SEBlockExchanger so existing settings survive the MBX rename.
    appdata = os.getenv("APPDATA")
    if appdata:
        base = Path(appdata) / "SEBlockExchanger"
    else:
        base = Path.home() / ".se_block_exchanger"
    base.mkdir(parents=True, exist_ok=True)
    return base / "settings.json"


def _positive_float(value, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if math.isfinite(number) and number > 0 else default


def _non_negative_int(value, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return default


@dataclass
class AppSettings:
    appearance_mode: str = "System"
    auto_check_updates: bool = True
    recent_blueprint_dirs: List[str] = field(default_factory=list)
    enabled_categories: List[str] = field(default_factory=lambda: ["armor"])
    recent_blueprints: List[str] = field(default_factory=list)
    cache_hours: int = 24
    space_engineers_install: str = ""
    space_engineers_cleared: bool = False
    subgrids_projection: str = "Top"
    subgrids_dissect_mode: str = "peel"
    # Analytics: the world's assembler efficiency and server limits (0 = no limit).
    assembler_efficiency: float = 1.0
    pcu_limit: int = 0
    block_limit: int = 0

    @classmethod
    def from_dict(cls, data: Dict) -> "AppSettings":
        return cls(
            appearance_mode=data.get("appearance_mode", "System"),
            auto_check_updates=bool(data.get("auto_check_updates", True)),
            recent_blueprint_dirs=list(data.get("recent_blueprint_dirs", [])),
            enabled_categories=list(data.get("enabled_categories", ["armor"])),
            recent_blueprints=list(data.get("recent_blueprints", [])),
            cache_hours=_non_negative_int(data.get("cache_hours"), 24),
            space_engineers_install=str(data.get("space_engineers_install", "") or ""),
            space_engineers_cleared=bool(data.get("space_engineers_cleared", False)),
            subgrids_projection=str(data.get("subgrids_projection", "Top") or "Top"),
            subgrids_dissect_mode=str(data.get("subgrids_dissect_mode", "peel") or "peel"),
            assembler_efficiency=_positive_float(data.get("assembler_efficiency"), 1.0),
            pcu_limit=_non_negative_int(data.get("pcu_limit")),
            block_limit=_non_negative_int(data.get("block_limit")),
        )

    def to_dict(self) -> Dict:
        return {
            "appearance_mode": self.appearance_mode,
            "auto_check_updates": self.auto_check_updates,
            "recent_blueprint_dirs": self.recent_blueprint_dirs,
            "enabled_categories": self.enabled_categories,
            "recent_blueprints": self.recent_blueprints,
            "cache_hours": self.cache_hours,
            "space_engineers_install": self.space_engineers_install,
            "space_engineers_cleared": self.space_engineers_cleared,
            "subgrids_projection": self.subgrids_projection,
            "subgrids_dissect_mode": self.subgrids_dissect_mode,
            "assembler_efficiency": self.assembler_efficiency,
            "pcu_limit": self.pcu_limit,
            "block_limit": self.block_limit,
        }


class SettingsStore:
    """Load and save AppSettings from a local JSON file."""

    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path else _default_settings_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("settings root must be an object")
            return AppSettings.from_dict(data)
        except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as exc:
            print(
                f"Warning: could not read settings ({self.path}): {exc}. Using defaults.",
                file=sys.stderr,
            )
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(settings.to_dict(), handle, indent=2)

    def add_recent_dir(self, settings: AppSettings, directory: str, limit: int = 8) -> AppSettings:
        directory = str(directory)
        existing = [entry for entry in settings.recent_blueprint_dirs if entry != directory]
        settings.recent_blueprint_dirs = [directory] + existing[: max(limit - 1, 0)]
        self.save(settings)
        return settings

    def add_recent_blueprint(self, settings: AppSettings, blueprint_name: str, limit: int = 20) -> AppSettings:
        blueprint_name = str(blueprint_name)
        existing = [entry for entry in settings.recent_blueprints if entry != blueprint_name]
        settings.recent_blueprints = [blueprint_name] + existing[: max(limit - 1, 0)]
        self.save(settings)
        return settings

