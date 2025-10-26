"""Test configuration helpers."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project source directory is importable when running tests.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

project_root_str = str(PROJECT_ROOT)
if project_root_str not in sys.path:
    sys.path.insert(0, project_root_str)

src_path_str = str(SRC_PATH)
if src_path_str not in sys.path:
    sys.path.insert(0, src_path_str)
