"""Test configuration helpers."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project source directory is importable when running tests.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))
