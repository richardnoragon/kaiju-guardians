#!/usr/bin/env python3
"""Compatibility shim that forwards to the real validation module."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType


def _load_real_module() -> ModuleType:
    repo_root = Path(__file__).resolve().parents[3]
    real_script = (
        repo_root / "scripts" / "validation" / "scan_event_handler_fixtures.py"
    )
    spec = importlib.util.spec_from_file_location(
        "_real_scan_event_handler_fixtures",
        real_script,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load validation script at {real_script}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main(argv: list[str] | None = None) -> int:
    module = _load_real_module()
    if argv is None:
        argv = sys.argv[1:]
    result = module.main(argv)
    return int(result) if result is not None else 0


if __name__ == "__main__":
    sys.exit(main())
