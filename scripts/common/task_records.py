"""Utilities for representing and parsing UX beta readiness tasks.

This module provides the ``TaskRecord`` dataclass plus lightweight parsing
helpers that translate the existing markdown task list into richer metadata
structures. The conversion aims to retain ordering while extracting key
attributes that future automation can enrich.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Optional

_TASK_LINE_PATTERN = re.compile(
    r"^\s*- \[(?P<status>[ xX])\]\s+"  # checkbox
    r"(?P<id>T\d{3})\s+"  # task identifier
    r"(?P<tags>(?:\[[^\]]+\]\s*)*)"  # optional tag blocks
    r"(?P<description>.+)$"
)

_TAG_PATTERN = re.compile(r"\[(?P<tag>[^\]]+)\]")
_PHASE_PATTERN = re.compile(r"^#{2,3}\s+(?P<phase>.+?)\s*$")
_INLINE_DEPENDENCY_PATTERN = re.compile(r"T\d{3}")

_DELIVERABLE_KEYWORDS = {
    "document": "documentation",
    "add unit test": "unit-tests",
    "unit test": "unit-tests",
    "integration test": "integration-tests",
    "performance": "performance-checks",
    "visual": "visual-checks",
    "telemetry": "telemetry",
    "workflow": "workflow-updates",
    "script": "automation-script",
    "yaml": "configuration",
}

_VALIDATION_KEYWORDS = {
    "validate": "validation-steps",
    "check": "verification",
    "ensure": "verification",
    "pytest": "pytest",
    "ci": "ci",
}

_PREREQUISITE_KEYWORDS = {
    "test": "tests-ready",
    "pytest": "tests-ready",
    "document": "docs-templates",
    "docs": "docs-templates",
    "guide": "docs-templates",
    "script": "automation-permissions",
    "workflow": "automation-permissions",
    "telemetry": "telemetry-config",
    "settings": "settings-config",
}

_AUTOMATION_KEYWORDS = {
    "script": "cli-script",
    "automation": "automation-pipeline",
    "workflow": "ci-workflow",
    "checklist": "checklist-refresh",
}

_ESTIMATE_KEYWORDS = (
    ("document", 1.0),
    ("guide", 1.0),
    ("test", 2.0),
    ("pytest", 2.0),
    ("configure", 3.0),
    ("create", 3.0),
    ("implement", 4.0),
    ("optimize", 4.0),
)
_ESTIMATE_DEFAULT = 2.0

_RISK_KEYWORDS = (
    ("optimize", "high"),
    ("telemetry", "high"),
    ("integration", "high"),
    ("implement", "medium"),
    ("configure", "medium"),
    ("document", "low"),
    ("guide", "low"),
)
_RISK_DEFAULT = "medium"


class TaskParseError(ValueError):
    """Raised when the markdown structure cannot be parsed."""


@dataclass(slots=True)
class TaskRecord:
    """Normalized representation of a single task entry."""

    id: str
    story: str
    description: str
    phase: Optional[str] = None
    status: str = "pending"
    parallel: bool = False
    raw: Optional[str] = None
    deliverables: list[str] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    validation: list[str] = field(default_factory=list)
    risk: Optional[str] = None
    estimate_hours: Optional[float] = None
    automation_hooks: list[str] = field(default_factory=list)

    def to_summary(self) -> str:
        """Return a succinct human-readable summary."""

        phase_prefix = f"{self.phase}: " if self.phase else ""
        story_suffix = f" [{self.story}]" if self.story else ""
        summary = f"{phase_prefix}{self.id}{story_suffix} - {self.description}"
        return summary


def parse_markdown_tasks(markdown: str) -> list[TaskRecord]:
    """Parse a markdown task document into ``TaskRecord`` entries."""

    phase: Optional[str] = None
    records: list[TaskRecord] = []
    last_task_by_phase: dict[str, TaskRecord] = {}
    last_non_parallel_by_phase: dict[str, TaskRecord] = {}

    for line in markdown.splitlines():
        phase_match = _PHASE_PATTERN.match(line)
        if phase_match:
            phase = phase_match.group("phase")
            continue

        task_match = _TASK_LINE_PATTERN.match(line)
        if not task_match:
            continue

        task_id = task_match.group("id")
        status_char = task_match.group("status")
        tags = list(_extract_tags(task_match.group("tags")))
        description = task_match.group("description").strip()

        record = TaskRecord(
            id=task_id,
            story=_pick_story(tags),
            description=description,
            phase=phase,
            status=_status_from_checkbox(status_char),
            parallel=_is_parallel(tags),
            raw=line.strip(),
        )

        record.deliverables = _infer_from_keywords(
            description,
            _DELIVERABLE_KEYWORDS,
        )
        record.validation = _infer_from_keywords(
            description,
            _VALIDATION_KEYWORDS,
        )
        record.prerequisites = _infer_from_keywords(
            description,
            _PREREQUISITE_KEYWORDS,
        )
        record.automation_hooks = _infer_from_keywords(
            description,
            _AUTOMATION_KEYWORDS,
        )
        record.estimate_hours = _infer_estimate(description)
        record.risk = _infer_risk(description)

        dependencies = set(_extract_inline_dependencies(description))
        dependencies.update(
            _structural_dependencies(
                record,
                last_task_by_phase,
                last_non_parallel_by_phase,
            )
        )
        record.dependencies = sorted(dependencies)

        phase_key = phase or "__ROOT__"
        last_task_by_phase[phase_key] = record
        if not record.parallel:
            last_non_parallel_by_phase[phase_key] = record

        records.append(record)

    return records


def _extract_tags(tag_blob: str) -> Iterable[str]:
    for match in _TAG_PATTERN.finditer(tag_blob or ""):
        yield match.group("tag").strip()


def _pick_story(tags: Iterable[str]) -> str:
    for tag in tags:
        upper = tag.upper()
        if upper.startswith("US") or upper == "SHARED":
            return upper
    return "SHARED"


def _is_parallel(tags: Iterable[str]) -> bool:
    return any(tag.upper().startswith("P") for tag in tags)


def _status_from_checkbox(symbol: str) -> str:
    return "completed" if symbol.lower() == "x" else "pending"


def _infer_from_keywords(
    description: str,
    keyword_map: dict[str, str],
) -> list[str]:
    lowered = description.lower()
    seen: dict[str, None] = {}
    for needle, label in keyword_map.items():
        if needle in lowered:
            seen.setdefault(label, None)
    return list(seen.keys())


def _infer_estimate(description: str) -> float:
    lowered = description.lower()
    for needle, hours in _ESTIMATE_KEYWORDS:
        if needle in lowered:
            return hours
    return _ESTIMATE_DEFAULT


def _infer_risk(description: str) -> str:
    lowered = description.lower()
    for needle, rating in _RISK_KEYWORDS:
        if needle in lowered:
            return rating
    return _RISK_DEFAULT


def _extract_inline_dependencies(description: str) -> list[str]:
    return _INLINE_DEPENDENCY_PATTERN.findall(description)


def _structural_dependencies(
    record: TaskRecord,
    last_task_by_phase: dict[str, TaskRecord],
    last_non_parallel_by_phase: dict[str, TaskRecord],
) -> set[str]:
    dependencies: set[str] = set()
    phase_key = record.phase or "__ROOT__"

    if record.parallel:
        anchor = last_non_parallel_by_phase.get(phase_key)
        if anchor and anchor.id != record.id:
            dependencies.add(anchor.id)
    else:
        previous = last_task_by_phase.get(phase_key)
        if previous and previous.id != record.id:
            dependencies.add(previous.id)

    return dependencies


__all__ = [
    "TaskRecord",
    "TaskParseError",
    "parse_markdown_tasks",
]
