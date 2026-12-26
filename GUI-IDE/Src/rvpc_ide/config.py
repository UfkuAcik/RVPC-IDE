"""Persistent JSON settings for RVPC IDE."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List

SETTINGS_DIR = Path.home() / ".rvpc_ide"
SETTINGS_FILE = SETTINGS_DIR / "settings.json"


@dataclass
class AppSettings:
    theme: str = "dark"
    matrix_rain_enabled: bool = True
    font_family: str = ""
    font_size: int = 11
    tab_width: int = 4
    last_workspace: str = ""
    open_projects: List[str] = field(default_factory=list)
    recent_workspaces: List[str] = field(default_factory=list)
    upload_protocol: str = "wlink"  # "wlink", "minichlink", "pio"
    swio_speed: str = "high"        # "high", "medium", "low"
    serial_baud: int = 115200
    show_hidden: bool = False
    window_width: int = 1360
    window_height: int = 840
    window_x: int = -1
    window_y: int = -1
    window_maximized: bool = False
    h_splitter_sizes: List[int] = field(default_factory=lambda: [275, 1085])
    v_splitter_sizes: List[int] = field(default_factory=lambda: [520, 230])

    def add_recent_workspace(self, path: str) -> None:
        norm = os.path.normpath(path)
        self.last_workspace = norm
        recents = [p for p in self.recent_workspaces if os.path.normpath(p) != norm]
        recents.insert(0, norm)
        self.recent_workspaces = recents[:10]


def load_settings() -> AppSettings:
    if not SETTINGS_FILE.is_file():
        return AppSettings()
    try:
        raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppSettings()
        defaults = AppSettings()
        valid = {k: raw[k] for k in asdict(defaults) if k in raw}
        return AppSettings(**valid)
    except Exception:
        return AppSettings()


def save_settings(settings: AppSettings) -> None:
    try:
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(
            json.dumps(asdict(settings), indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass
