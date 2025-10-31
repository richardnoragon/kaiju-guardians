#!/usr/bin/env python3
"""Scan event handler fixtures for contract compliance."""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from kaiju_guardians.core.events.interfaces.i_event_handler import (
    EventHandlerBase,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"
DEFAULT_FIXTURE_PATH = SRC_ROOT / "kaiju_guardians" / "core" / "events" / "fixtures"


@dataclass
class Violation:
    """Represents a contract violation discovered during scanning."""

    fixture: str
    issue: str
    details: Optional[str] = None
    waived: bool = False

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "fixture": self.fixture,
            "issue": self.issue,
        }
        if self.details:
            payload["details"] = self.details
        if self.waived:
            payload["waived"] = True
        return payload


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate event handler fixture implementations.",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        type=Path,
        default=[DEFAULT_FIXTURE_PATH],
        help="One or more directories or files to scan.",
    )
    parser.add_argument(
        "--non-strict",
        dest="strict",
        action="store_false",
        help="Return success even when violations are detected.",
    )
    parser.set_defaults(strict=True)
    parser.add_argument(
        "--waiver",
        type=Path,
        help="Optional JSON file containing waived fixture identifiers.",
    )
    return parser.parse_args(argv)


def load_waived_fixtures(path: Optional[Path]) -> set[str]:
    if not path:
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - defensive IO guard
        print(f"Failed to load waiver file: {exc}", file=sys.stderr)
        return set()
    waived = data.get("waivedFixtures", []) if isinstance(data, dict) else []
    return {str(entry) for entry in waived}


def discover_python_files(paths: Iterable[Path]) -> List[Path]:
    files: List[Path] = []
    for path in paths:
        target = path if path.is_absolute() else Path.cwd() / path
        if target.is_dir():
            files.extend(target.rglob("*.py"))
        elif target.is_file() and target.suffix == ".py":
            files.append(target)
    return files


def module_name_for_file(file_path: Path) -> Optional[str]:
    try:
        relative = file_path.resolve().relative_to(SRC_ROOT)
    except ValueError:
        return None
    return ".".join(relative.with_suffix("").parts)


def import_module_from_path(module_name: str) -> Any:
    if str(SRC_ROOT) not in sys.path:
        sys.path.insert(0, str(SRC_ROOT))
    return importlib.import_module(module_name)


def validate_handler_class(
    handler_cls: type[EventHandlerBase],
) -> Optional[Violation]:
    fixture_id = f"{handler_cls.__module__}.{handler_cls.__name__}"

    try:
        instance = handler_cls()
    except Exception as exc:  # pragma: no cover - defensive
        return Violation(
            fixture=fixture_id,
            issue="instantiation_failed",
            details=str(exc),
        )

    handler_name = getattr(instance, "handler_name", "")
    if not isinstance(handler_name, str) or not handler_name:
        return Violation(
            fixture=fixture_id,
            issue="handler_name_missing",
        )

    supports_async = getattr(instance, "supports_async", None)
    if supports_async is None:
        return Violation(
            fixture=fixture_id,
            issue="supports_async_missing",
        )

    metadata = getattr(instance, "metadata", None)
    if callable(metadata):
        metadata = metadata()

    if not isinstance(metadata, dict):
        return Violation(
            fixture=fixture_id,
            issue="metadata_missing",
            details="Expected metadata to be a dictionary.",
        )

    fixture_key = metadata.get("fixture_id")
    description = metadata.get("description")
    if not fixture_key or not isinstance(fixture_key, str):
        return Violation(
            fixture=fixture_id,
            issue="metadata_fixture_id_invalid",
        )
    if not description or not isinstance(description, str):
        return Violation(
            fixture=fixture_id,
            issue="metadata_description_invalid",
        )

    if "domains" not in metadata or "tags" not in metadata:
        return Violation(
            fixture=fixture_id,
            issue="metadata_fields_missing",
            details="Expected domains and tags keys.",
        )

    return None


def scan_paths(paths: Iterable[Path], waived: set[str]) -> Dict[str, Any]:
    results: Dict[str, Any] = {
        "compliantHandlers": 0,
        "violations": [],
        "waived": [],
    }
    python_files = discover_python_files(paths)

    for file_path in python_files:
        module_name = module_name_for_file(file_path)
        if not module_name:
            continue
        try:
            module = import_module_from_path(module_name)
        except Exception as exc:  # pragma: no cover - defensive
            violation = Violation(
                fixture=str(file_path),
                issue="import_failed",
                details=str(exc),
            )
            results["violations"].append(violation.to_dict())
            continue

        for _, handler_cls in inspect.getmembers(module, inspect.isclass):
            if handler_cls is EventHandlerBase:
                continue
            if not issubclass(handler_cls, EventHandlerBase):
                continue
            if handler_cls.__module__ != module.__name__:
                continue
            if inspect.isabstract(handler_cls):
                continue
            if handler_cls.__name__.startswith("_"):
                continue

            violation = validate_handler_class(handler_cls)
            fixture_name = f"{module.__name__}.{handler_cls.__name__}"
            if violation:
                if fixture_name in waived:
                    violation.waived = True
                    results["waived"].append(violation.to_dict())
                else:
                    results["violations"].append(violation.to_dict())
            else:
                results["compliantHandlers"] += 1

    return results


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    waived = load_waived_fixtures(args.waiver)
    results = scan_paths(args.paths, waived)

    print(json.dumps(results, indent=2))

    has_failures = bool(results["violations"])
    if has_failures and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
