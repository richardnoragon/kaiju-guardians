"""Convert UX beta readiness tasks to structured metadata reports.

The script currently supports ``--dry-run`` reporting and ``--check`` gating
without mutating the source markdown. Future iterations will add full
conversion and rewrite capabilities.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts._shared.logging import TaskConversionError, task_runner
from scripts.common.task_records import (
    TaskParseError,
    TaskRecord,
    parse_markdown_tasks,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_TASKS_PATH = _REPO_ROOT / "specs/002-ux-beta-readiness/tasks.md"
_DEFAULT_PREVIEW_PATH = _REPO_ROOT / "reports/ux/tasks_conversion/preview.json5"


def build_preview(records: list[TaskRecord]) -> dict[str, Any]:
    """Construct a structured preview report for downstream automation."""

    total = len(records)
    completed = [record.id for record in records if record.status == "completed"]
    pending = [record.id for record in records if record.status != "completed"]

    by_phase: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "count": 0,
            "parallel_count": 0,
            "stories": set(),
            "pending_ids": [],
        }
    )
    automation_counter: Counter[str] = Counter()
    validation_counter: Counter[str] = Counter()
    risk_counter: Counter[str] = Counter()

    for record in records:
        phase = record.phase or "Unassigned"
        bucket = by_phase[phase]
        bucket["count"] += 1
        if record.parallel:
            bucket["parallel_count"] += 1
        if record.story:
            bucket["stories"].add(record.story)
        if record.status != "completed":
            bucket["pending_ids"].append(record.id)

        automation_counter.update(record.automation_hooks)
        validation_counter.update(record.validation)
        risk_counter.update([record.risk or "medium"])

    formatted_phases: dict[str, Any] = {}
    for phase, data in sorted(by_phase.items()):
        formatted_phases[phase] = {
            "count": data["count"],
            "parallel_count": data["parallel_count"],
            "stories": sorted(data["stories"]),
            "pending_ids": data["pending_ids"],
        }

    preview: dict[str, Any] = {
        "generated_at": datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_tasks": total,
        "completed_count": len(completed),
        "pending_count": len(pending),
        "completed_ids": completed,
        "pending_ids": pending,
        "by_phase": formatted_phases,
        "automation_hooks": automation_counter.most_common(),
        "validation_labels": validation_counter.most_common(),
        "risk_levels": risk_counter.most_common(),
    }

    return preview


def serialize_preview(preview: dict[str, Any]) -> str:
    """Serialize the preview payload into an ASCII-safe JSON5 string."""

    return json.dumps(preview, indent=2, ensure_ascii=True) + "\n"


def load_task_records(tasks_path: Path) -> list[TaskRecord]:
    """Read and parse the tasks markdown file."""

    try:
        markdown = tasks_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:  # pragma: no cover - defensive
        raise TaskConversionError(f"Tasks file not found: {tasks_path}") from exc

    try:
        records = parse_markdown_tasks(markdown)
    except TaskParseError as exc:  # pragma: no cover - defensive
        raise TaskConversionError(
            f"Failed to parse tasks markdown: {tasks_path}"
        ) from exc

    if not records:
        raise TaskConversionError(
            ("No tasks discovered; ensure the markdown contains " "checklist entries.")
        )

    return records


def run_conversion(
    *,
    tasks_path: Path,
    preview_path: Path,
    dry_run: bool,
    check: bool,
) -> str:
    """Execute the conversion pipeline for the requested mode."""

    if not dry_run and not check:
        raise TaskConversionError(
            (
                "Write mode is not yet implemented; use --dry-run (default) "
                "or --check."
            )
        )

    records = load_task_records(tasks_path)
    preview = build_preview(records)
    serialized = serialize_preview(preview)

    if check:
        if not preview_path.exists():
            raise TaskConversionError(
                (
                    f"Preview report missing at {preview_path}; run with "
                    "--dry-run first."
                )
            )

        existing = preview_path.read_text(encoding="utf-8")
        if existing.strip() != serialized.strip():
            raise TaskConversionError(
                "Dry-run preview is out of date; regenerate with --dry-run."
            )
    elif dry_run:
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        preview_path.write_text(serialized, encoding="utf-8")

    return serialized


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tasks",
        type=Path,
        default=_DEFAULT_TASKS_PATH,
        help="Path to the source tasks markdown file.",
    )
    parser.add_argument(
        "--preview",
        type=Path,
        default=_DEFAULT_PREVIEW_PATH,
        help="Where to write the dry-run preview JSON5 report.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing preview matches latest parsing output.",
    )
    parser.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        default=True,
        help=(
            "Generate the preview report without modifying source files " "(default)."
        ),
    )
    parser.add_argument(
        "--no-dry-run",
        dest="dry_run",
        action="store_false",
        help="Disable dry-run output (write mode not yet implemented).",
    )
    return parser


def _cli(args: argparse.Namespace) -> int:
    mode = _determine_mode(args.dry_run, args.check)
    run_conversion(
        tasks_path=args.tasks,
        preview_path=args.preview,
        dry_run=args.dry_run,
        check=args.check,
    )
    print(f"Conversion succeeded in {mode} mode; see {args.preview}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    mode = _determine_mode(args.dry_run, args.check)
    return task_runner(
        lambda: _cli(args),
        task_id="convert-tasks",
        context={"mode": mode},
    )


def _determine_mode(dry_run: bool, check: bool) -> str:
    if check:
        return "check"
    if dry_run:
        return "dry-run"
    return "write"


if __name__ == "__main__":  # pragma: no cover - CLI entry
    raise SystemExit(main())


__all__ = [
    "build_preview",
    "load_task_records",
    "main",
    "run_conversion",
    "serialize_preview",
]
