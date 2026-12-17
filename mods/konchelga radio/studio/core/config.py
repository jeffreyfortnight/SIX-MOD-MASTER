"""Paths and constants shared by the studio core."""
from __future__ import annotations

import os
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parents[1]
MOD_DIR = STUDIO_DIR.parent  # "mods/konchelga radio"
WEB_DIR = STUDIO_DIR / "web"

# Overridable for tests (set env before importing core.config).
PACKS_DIR = Path(os.environ.get("KONCHELGA_PACKS_DIR") or (MOD_DIR / "packs"))
DIST_DIR = Path(os.environ.get("KONCHELGA_DIST_DIR") or (MOD_DIR / "dist"))

APP_NAME = "Konchelga Radio"
FORMAT = "konchelga-radio/1"
