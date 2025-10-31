#!/usr/bin/env python3
"""Standardize test file names across the project test suite.

This script renames test files under the top-level ``tests`` directory so they
follow the naming template ``test_<module_id>__<test_type>__v1.py``. The
``module_id`` is derived from the relative path (excluding the test type
segment) and the original filename stem after removing any leading ``test_``
prefix. Non-Python files and ``__init__.py`` files are left untouched.

Run the script with ``--dry-run`` to preview the planned changes without
modifying the filesystem.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TEST_TYPES = {"unit", "integration", "performance", "e2e"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Standardize test file names for Kaiju Guardians."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned renames without applying them.",
    )
    parser.add_argument(
        "--tests-root",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "tests",
        help="Override the root tests directory (defaults to repo/tests).",
    )
    return parser.parse_args()


def build_module_identifier(path: Path, tests_root: Path) -> str:
    """Build the module identifier segment for the new filename."""
    relative_parts = path.relative_to(tests_root).parts
    if len(relative_parts) < 2:
        # Should always include test type + filename
        raise ValueError(f"Unexpected test path structure: {path}")

    test_type = relative_parts[0]
    if test_type not in TEST_TYPES:
        raise ValueError(f"Unknown test type directory '{test_type}' for {path}")

    # Build identifier from remaining directories + filename stem
    module_parts = list(relative_parts[1:-1])
    stem = path.stem
    if stem.startswith("test_"):
        stem = stem[5:]
    module_parts.append(stem)

    safe_parts = []
    for part in module_parts:
        safe_part = part.replace("-", "_").replace(".", "_")
        if safe_part:
            safe_parts.append(safe_part)

    module_id = "_".join(safe_parts).strip("_") or "general"
    return module_id


def compute_target_name(path: Path, tests_root: Path) -> Path:
    module_id = build_module_identifier(path, tests_root)
    test_type = path.relative_to(tests_root).parts[0]
    new_name = f"test_{module_id}__{test_type}__v1.py"
    return path.with_name(new_name)


def standardize_names(tests_root: Path, dry_run: bool = False) -> int:
    if not tests_root.is_dir():
        raise FileNotFoundError(f"Tests root '{tests_root}' does not exist.")

    rename_count = 0
    for file_path in sorted(tests_root.rglob("*.py")):
        if file_path.name == "__init__.py":
            continue

        try:
            target_path = compute_target_name(file_path, tests_root)
        except ValueError as exc:  # pragma: no cover - defensive guard
            print(f"Skipping {file_path}: {exc}", file=sys.stderr)
            continue

        if target_path == file_path:
            continue

        if target_path.exists():
            raise FileExistsError(
                "Cannot rename " f"{file_path} to {target_path}, target already exists."
            )

        print(
            f"{file_path.relative_to(tests_root)} -> "
            f"{target_path.relative_to(tests_root)}"
        )
        rename_count += 1
        if not dry_run:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.rename(target_path)

    return rename_count


def main() -> None:
    args = parse_args()
    renamed = standardize_names(args.tests_root, dry_run=args.dry_run)
    if renamed == 0:
        print("No test files required renaming.")


if __name__ == "__main__":
    main()
