"""Unit tests for task metadata parsing utilities."""

from scripts.common.task_records import parse_markdown_tasks

SAMPLE_MARKDOWN = """
## Phase 1: Setup
- [x] T001 [SHARED] Document telemetry bootstrap script with pytest smoke run.
- [ ] T002 [P] [US1] Implement automation workflow after T001.
- [ ] T003 [US1] Update docs after T002 to capture checklist automation.
""".strip()


def test_parse_markdown_tasks_extracts_rich_metadata() -> None:
    records = parse_markdown_tasks(SAMPLE_MARKDOWN)

    assert len(records) == 3

    first, second, third = records

    assert first.id == "T001"
    assert first.phase == "Phase 1: Setup"
    assert first.story == "SHARED"
    assert first.status == "completed"
    assert not first.parallel
    assert "documentation" in first.deliverables
    assert "pytest" in first.validation
    assert "tests-ready" in first.prerequisites
    assert "cli-script" in first.automation_hooks
    assert first.estimate_hours == 1.0
    assert first.risk == "high"
    assert first.dependencies == []

    assert second.id == "T002"
    assert second.story == "US1"
    assert second.status == "pending"
    assert second.parallel is True
    assert "automation-pipeline" in second.automation_hooks
    assert "ci-workflow" in second.automation_hooks
    assert second.estimate_hours == 4.0
    assert second.risk == "medium"
    assert second.dependencies == ["T001"]

    assert third.id == "T003"
    assert third.story == "US1"
    assert third.parallel is False
    assert "docs-templates" in third.prerequisites
    assert "checklist-refresh" in third.automation_hooks
    assert third.dependencies == ["T002"]


def test_parse_markdown_tasks_ignores_non_task_lines() -> None:
    records = parse_markdown_tasks("No tasks here")
    assert records == []
