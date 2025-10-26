#!/usr/bin/env python3
"""Refactor UX beta readiness tasks with structured metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, List, Sequence

from scripts.common.automation import (
    ScriptContext,
    ScriptError,
    StepDefinition,
    build_base_parser,
    run_script,
)

TASK_LINE = re.compile(r"^- \[(?P<status>[ xX])\] (?P<body>.+)$")
TASK_ID_RE = re.compile(r"^(?P<task_id>T\d{3}) (?P<rest>.+)$")
BRACKET_TOKEN = re.compile(r"^\[(?P<token>[^\]]+)\]$")
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
DEFAULT_PREREQS = (
    "specs/002-ux-beta-readiness/plan.md",
    "specs/002-ux-beta-readiness/spec.md",
    "specs/002-ux-beta-readiness/research.md",
    "specs/002-ux-beta-readiness/data-model.md",
    "specs/002-ux-beta-readiness/contracts/openapi.yaml",
    "specs/002-ux-beta-readiness/quickstart.md",
)


@dataclass
class TaskRecord:
    task_id: str
    description: str
    status: str
    story: str
    parallel: bool
    section: str
    dependencies: Sequence[str]


def _parse_task_line(
    line: str,
    section: str,
    previous: list[TaskRecord],
) -> TaskRecord:
    line_match = TASK_LINE.match(line)
    if not line_match:
        raise ScriptError(f"Unable to parse task line: {line}")

    body = line_match.group("body").strip()
    id_match = TASK_ID_RE.match(body)
    if not id_match:
        raise ScriptError(f"Missing task identifier in line: {line}")

    task_id = id_match.group("task_id")
    remainder = id_match.group("rest")

    tokens = remainder.split()
    meta_tokens: list[str] = []
    description_tokens: list[str] = []
    for token in tokens:
        bracket_match = BRACKET_TOKEN.match(token)
        if bracket_match and not description_tokens:
            meta_tokens.append(bracket_match.group("token"))
        else:
            description_tokens.append(token)

    description = " ".join(description_tokens).strip()
    if not description:
        raise ScriptError(f"Task description missing for {task_id}")

    parallel = "P" in meta_tokens
    story = next((token for token in meta_tokens if token != "P"), "SHARED")

    dependencies = _infer_dependencies(parallel, section, previous)
    status = "Completed" if line_match.group("status").lower() == "x" else "Pending"

    return TaskRecord(
        task_id=task_id,
        description=description,
        status=status,
        story=story,
        parallel=parallel,
        section=section,
        dependencies=dependencies,
    )


def _infer_dependencies(
    parallel: bool,
    section: str,
    previous: list[TaskRecord],
) -> Sequence[str]:
    same_section = [task for task in previous if task.section == section]
    if not same_section:
        return []

    if parallel:
        for task in reversed(same_section):
            if not task.parallel:
                return [task.task_id]
        return []

    last_task = same_section[-1]
    return [last_task.task_id]


def _estimate_time(description: str) -> str:
    lower = description.lower()
    if "unit test" in lower or "integration" in lower or "test " in lower:
        return "2h"
    if "document" in lower or "update" in lower and "doc" in lower:
        return "1h"
    if "configure" in lower or "add " in lower or "setup" in lower:
        return "3h"
    if "optimize" in lower or "profile" in lower:
        return "4h"
    if "implement" in lower or "create" in lower:
        return "4h"
    return "2h"


def _assess_risk(description: str) -> str:
    lower = description.lower()
    if "optimize" in lower or "telemetry" in lower or "integration" in lower:
        return "High"
    if "implement" in lower or "create" in lower or "configure" in lower:
        return "Medium"
    return "Low"


def _compute_prereqs(description: str) -> Sequence[str]:
    prereqs: List[str] = list(DEFAULT_PREREQS)
    lower = description.lower()
    if "test" in lower:
        prereqs.append("tests configured (pytest)")
    if "document" in lower or "docs" in lower or "guide" in lower:
        prereqs.append("documentation templates ready")
    if "script" in lower or "workflow" in lower:
        prereqs.append("automation permissions confirmed")
    if "telemetry" in lower or "settings" in lower:
        prereqs.append("application configuration snapshot")
    return prereqs


def _expected_outcome(description: str) -> str:
    sentence = description.strip()
    if not sentence.endswith("."):
        sentence += "."
    return sentence


def _validation_steps(description: str) -> str:
    lower = description.lower()
    if "unit test" in lower or "integration" in lower or "test " in lower:
        return "Run targeted pytest suite and verify green results."
    if "document" in lower or "guide" in lower or "update" in lower:
        return "Review rendered documentation and perform peer proofread."
    if "workflow" in lower or "script" in lower:
        return "Execute automation with --dry-run and inspect logs."
    if "telemetry" in lower or "settings" in lower:
        return "Launch instrumentation smoke test and confirm data capture."
    return "Peer review and smoke test the change path."


def _rollback_plan(description: str) -> str:
    lower = description.lower()
    if "document" in lower or "guide" in lower:
        return "Restore previous documentation version from git history."
    if "test" in lower:
        return "Revert new tests and fixtures to prior state using git revert."
    if "workflow" in lower or "script" in lower:
        return "Restore prior script version from git and verify CLI entry" " points."
    return "Revert associated commit and redeploy previous stable assets."


def _format_dependencies(dependencies: Sequence[str]) -> str:
    return ", ".join(dependencies) if dependencies else "None"


def _format_prereqs(prereqs: Sequence[str]) -> str:
    return ", ".join(prereqs)


def _format_task(record: TaskRecord) -> List[str]:
    estimated = _estimate_time(record.description)
    risk = _assess_risk(record.description)
    prereqs = _compute_prereqs(record.description)
    outcome = _expected_outcome(record.description)
    validation = _validation_steps(record.description)
    rollback = _rollback_plan(record.description)
    timestamp = datetime.now(timezone.utc).strftime(TIMESTAMP_FORMAT)

    checkbox = "- [x]" if record.status == "Completed" else "- [ ]"
    lines = [f"{checkbox} **{record.task_id}** {record.description}"]
    lines.append(f"  - **Story**: {record.story}")
    lines.append(f"  - **Parallel**: {'Yes' if record.parallel else 'No'}")
    lines.append(f"  - **Dependencies**: {_format_dependencies(record.dependencies)}")
    lines.append(f"  - **Estimated Time**: {estimated}")
    lines.append(f"  - **Risk**: {risk}")
    lines.append(f"  - **Prerequisites**: {_format_prereqs(prereqs)}")
    lines.append(f"  - **Expected Outcome**: {outcome}")
    lines.append(f"  - **Validation**: {validation}")
    lines.append(f"  - **Rollback**: {rollback}")
    lines.append(f"  - **Status**: {record.status}")
    lines.append(f"  - **Last Updated**: {timestamp}")
    lines.append("  - **Issues**: None")
    return lines


def _refactor_tasks(context: ScriptContext) -> None:
    tasks_path = context.tasks_file
    if not tasks_path.exists():
        raise ScriptError("tasks.md file is missing", exit_code=21)

    original_lines = tasks_path.read_text(encoding="utf-8").splitlines()
    new_lines: list[str] = []
    previous_tasks: list[TaskRecord] = []
    section = "ROOT"

    for line in original_lines:
        stripped = line.strip()
        if stripped.startswith("##"):
            section = stripped
            new_lines.append(line)
            continue

        match = TASK_LINE.match(line)
        if not match:
            new_lines.append(line)
            continue

        record = _parse_task_line(line, section, previous_tasks)
        previous_tasks.append(record)
        new_lines.extend(_format_task(record))

    tasks_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def _validate_tasks_file(context: ScriptContext) -> None:
    if not context.tasks_file.exists():
        raise ScriptError("tasks.md file is missing", exit_code=21)


def _build_steps() -> Iterable[StepDefinition]:
    return (
        StepDefinition(
            step_id="S-UX-TASK-REFORM-01",
            description="Validate tasks.md presence",
            action=_validate_tasks_file,
            failure_exit_code=21,
        ),
        StepDefinition(
            step_id="S-UX-TASK-REFORM-02",
            description="Refactor tasks into structured metadata",
            action=_refactor_tasks,
            failure_exit_code=22,
        ),
    )


def main() -> int:
    parser = build_base_parser(
        "Refactor UX beta readiness tasks with structured metadata",
    )
    args = parser.parse_args()
    return run_script(
        script_name="scripts.ux.refactor_tasks",
        steps=list(_build_steps()),
        args=args,
    )


if __name__ == "__main__":
    raise SystemExit(main())
