"""Shared automation utilities for Kaiju Guardians scripts.

This module standardises logging, error handling, and task status updates so
scripts produce consistent diagnostics and keep the UX beta readiness task log
synchronised.
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from typing import Callable, Iterable, Optional, Sequence

DEFAULT_TASKS_FILE = Path("specs/002-ux-beta-readiness/tasks.md")
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%S%z"


class ScriptError(Exception):
    """Raised for known script failures with helpful diagnostics."""

    def __init__(self, message: str, exit_code: int = 1):
        super().__init__(message)
        self.exit_code = exit_code


class SkipStep(Exception):
    """Raised when a step detects it should be skipped."""

    def __init__(self, message: str = "Step skipped", *, fatal: bool = False):
        super().__init__(message)
        self.fatal = fatal


@dataclass
class StepDefinition:
    """Describes a logical block of work executed by a script."""

    step_id: str
    description: str
    action: Callable[["ScriptContext"], None]
    failure_exit_code: int
    update_task_log: bool = True


class ScriptContext:
    """Runtime context shared across script steps."""

    def __init__(
        self,
        *,
        script_name: str,
        tasks_file: Optional[Path] = None,
        verbose: bool = False,
        dry_run: bool = False,
        skip_task_updates: bool = False,
    ) -> None:
        self.script_name = script_name
        self.tasks_file = Path(tasks_file) if tasks_file else DEFAULT_TASKS_FILE
        self.dry_run = dry_run
        self.skip_task_updates = skip_task_updates

        logging_level = logging.DEBUG if verbose else logging.INFO
        self.logger = logging.getLogger(script_name)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(
                logging.Formatter(
                    fmt="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
                    datefmt="%H:%M:%S",
                )
            )
            self.logger.addHandler(handler)
        self.logger.setLevel(logging_level)
        self.logger.propagate = False

    def run_steps(self, steps: Sequence[StepDefinition]) -> int:
        """Execute each step sequentially with robust error handling."""

        overall_exit_code = 0

        for step in steps:
            exit_code, should_stop = self._execute_step(step)
            overall_exit_code = max(overall_exit_code, exit_code)
            if should_stop:
                break

        return overall_exit_code

    def _execute_step(self, step: StepDefinition) -> tuple[int, bool]:
        """Run an individual step and return the exit code and stop flag."""

        start_time = monotonic()
        self.logger.info("Starting %s (%s)", step.step_id, step.description)

        if self.dry_run:
            self.logger.warning("Dry-run mode: skipping execution of %s", step.step_id)
            self._update_task_state(
                step,
                status="Skipped",
                issues="Dry run",
            )
            return 0, False

        try:
            step.action(self)
        except SkipStep as skipped:
            duration = monotonic() - start_time
            self.logger.info("Skipped %s in %.2fs: %s", step.step_id, duration, skipped)
            self._update_task_state(
                step,
                status="Skipped",
                issues=str(skipped) if skipped.fatal else "Skip requested",
            )
            if skipped.fatal:
                return step.failure_exit_code, True
            return 0, False
        except ScriptError as scripted_error:
            duration = monotonic() - start_time
            self.logger.error(
                "Failed %s in %.2fs: %s",
                step.step_id,
                duration,
                scripted_error,
            )
            self._update_task_state(
                step,
                status="Failed",
                issues=str(scripted_error),
            )
            return scripted_error.exit_code, True
        except Exception as unexpected_error:
            # pylint: disable=broad-except
            duration = monotonic() - start_time
            self.logger.exception(
                "Unhandled exception in %s after %.2fs",
                step.step_id,
                duration,
            )
            self._update_task_state(
                step,
                status="Failed",
                issues=repr(unexpected_error),
            )
            return step.failure_exit_code, True

        duration = monotonic() - start_time
        self.logger.info("Completed %s in %.2fs", step.step_id, duration)
        self._update_task_state(step, status="Completed", issues=None)
        return 0, False

    # ------------------------------------------------------------------
    # Task status management
    # ------------------------------------------------------------------

    def _update_task_state(
        self,
        step: StepDefinition,
        *,
        status: str,
        issues: Optional[str],
    ) -> None:
        if self.skip_task_updates or not step.update_task_log:
            return

        try:
            self._apply_task_update(step.step_id, status=status, issues=issues)
        except Exception as update_error:  # pylint: disable=broad-except
            self.logger.warning(
                "Unable to update task log for %s: %s",
                step.step_id,
                update_error,
            )

    def _apply_task_update(
        self, step_id: str, *, status: str, issues: Optional[str]
    ) -> None:
        tasks_path = self.tasks_file
        if not tasks_path.exists():
            raise FileNotFoundError(f"Tasks file not found: {tasks_path}")

        content = tasks_path.read_text(encoding="utf-8")
        block_pattern = re.compile(
            (rf"(- \[[ xX]\] \*\*{re.escape(step_id)}\*\*.*?)" rf"(?=\n- \[|\n##|\Z)"),
            re.DOTALL,
        )
        match = block_pattern.search(content)
        if not match:
            raise ValueError(f"Step block not located for {step_id}")

        block = match.group(1)
        updated_block = self._refresh_block(
            block,
            status=status,
            issues=issues,
        )
        content = content[: match.start()] + updated_block + content[match.end() :]
        tasks_path.write_text(content, encoding="utf-8")

    def _refresh_block(self, block: str, *, status: str, issues: Optional[str]) -> str:
        block = self._set_checkbox(block, status)
        block = self._set_metadata(block, label="Status", value=status)
        timestamp = datetime.now(timezone.utc).strftime(TIMESTAMP_FORMAT)
        block = self._set_metadata(
            block,
            label="Last Updated",
            value=timestamp,
        )
        block = self._set_metadata(
            block,
            label="Issues",
            value=issues if issues else "None",
        )
        return block

    @staticmethod
    def _set_checkbox(block: str, status: str) -> str:
        checkbox_re = re.compile(r"^- \[[ xX]\]", re.MULTILINE)
        if status.lower() == "completed":
            replacement = "- [x]"
        else:
            replacement = "- [ ]"
        return checkbox_re.sub(replacement, block, count=1)

    @staticmethod
    def _set_metadata(block: str, *, label: str, value: str) -> str:
        pattern = re.compile(rf"(\n\s*- \*\*{label}\*\*:)(.*)")
        replacement = f"\n  - **{label}**: {value}"
        if pattern.search(block):
            return pattern.sub(replacement, block, count=1)
        return block + replacement


# ----------------------------------------------------------------------
# Argument parsing helper
# ----------------------------------------------------------------------


def build_base_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--tasks-file",
        type=Path,
        default=DEFAULT_TASKS_FILE,
        help="Path to the tasks.md file to update",
    )
    parser.add_argument(
        "--skip-task-updates",
        action="store_true",
        help="Do not write progress updates back to tasks.md",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without executing actions; useful for smoke tests",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser


def run_script(
    *,
    script_name: str,
    steps: Iterable[StepDefinition],
    args: argparse.Namespace,
) -> int:
    context = ScriptContext(
        script_name=script_name,
        tasks_file=args.tasks_file,
        verbose=args.verbose,
        dry_run=args.dry_run,
        skip_task_updates=args.skip_task_updates,
    )
    return context.run_steps(list(steps))


__all__ = [
    "ScriptContext",
    "ScriptError",
    "SkipStep",
    "StepDefinition",
    "build_base_parser",
    "run_script",
    "DEFAULT_TASKS_FILE",
]
