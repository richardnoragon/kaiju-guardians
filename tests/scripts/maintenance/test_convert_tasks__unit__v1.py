"""Tests for the task conversion dry-run pipeline."""

import json
from pathlib import Path

import pytest

from scripts._shared.logging import TaskConversionError
from scripts.common.task_records import parse_markdown_tasks
from scripts.maintenance.convert_tasks import (
    build_preview,
    load_task_records,
    run_conversion,
)

SAMPLE_MARKDOWN = """
## Phase 1: Setup
- [x] T001 [SHARED] Document telemetry bootstrap script with pytest smoke run.
- [ ] T002 [P] [US1] Implement automation workflow after T001.
- [ ] T003 [US1] Update docs after T002 to capture checklist automation.
""".strip()


@pytest.fixture()
def sample_tasks_file(tmp_path: Path) -> Path:
    tasks_path = tmp_path / "tasks.md"
    tasks_path.write_text(SAMPLE_MARKDOWN, encoding="utf-8")
    return tasks_path


def test_build_preview_exposes_core_counts() -> None:
    records = parse_markdown_tasks(SAMPLE_MARKDOWN)
    preview = build_preview(records)

    assert preview["total_tasks"] == 3
    assert preview["completed_count"] == 1
    assert preview["pending_count"] == 2
    assert preview["by_phase"]["Phase 1: Setup"]["parallel_count"] == 1

    automation_labels = {name for name, _ in preview["automation_hooks"]}
    assert "cli-script" in automation_labels
    assert "automation-pipeline" in automation_labels


def test_run_conversion_writes_preview(
    sample_tasks_file: Path,
    tmp_path: Path,
) -> None:
    preview_path = tmp_path / "preview.json5"

    run_conversion(
        tasks_path=sample_tasks_file,
        preview_path=preview_path,
        dry_run=True,
        check=False,
    )

    assert preview_path.exists()
    payload = json.loads(preview_path.read_text(encoding="utf-8"))
    assert payload["total_tasks"] == 3
    assert payload["pending_count"] == 2


def test_run_conversion_check_detects_stale_preview(
    sample_tasks_file: Path,
    tmp_path: Path,
) -> None:
    preview_path = tmp_path / "preview.json5"
    preview_path.write_text("{}\n", encoding="utf-8")

    with pytest.raises(TaskConversionError):
        run_conversion(
            tasks_path=sample_tasks_file,
            preview_path=preview_path,
            dry_run=False,
            check=True,
        )


def test_load_task_records_rejects_empty_file(tmp_path: Path) -> None:
    tasks_path = tmp_path / "tasks.md"
    tasks_path.write_text("", encoding="utf-8")

    with pytest.raises(TaskConversionError):
        load_task_records(tasks_path)
