#!/usr/bin/env python3
"""Reconstruct a feature's .spec-context.json from on-disk artifacts + git.

This fallback complements the hook-driven write-context.py
in this same directory. When a spec-kit lifecycle hook never fired (so no
.spec-context.json exists or it lags the artifacts), this script infers the
feature's step/status purely from which files are present (spec.md / plan.md /
tasks.md and the task-marker checkbox state) and writes the same canonical
.spec-context.json shape that write-context.py emits.

Best-effort by design: never raises, never exits non-zero, and never drags a
more-advanced spec backward (no-backward-clobber).

Stdlib only. Safe to run anywhere `python3` is available.
"""

# Preserve the installed command name used by workflow hooks.
# pylint: disable=invalid-name

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Resolve sibling modules when invoked directly as a command.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_context as context  # noqa: E402
import task_sync as tasks  # noqa: E402


def _infer(feature_dir: Path) -> tuple[str, str] | None:
    """Infer (step, status), or None when no artifacts exist."""
    tasks_md = feature_dir / "tasks.md"
    plan_md = feature_dir / "plan.md"
    spec_md = feature_dir / "spec.md"

    if tasks_md.is_file():
        all_ids, done_ids = tasks.parse_task_markers(tasks_md)
        if tasks.tasks_at_100((all_ids, done_ids)):
            return "implement", "implemented"
        return "tasks", "ready-to-implement"
    if plan_md.is_file():
        return "plan", "planned"
    if spec_md.is_file():
        return "specify", "specified"
    return None


def _derive_task_log(feature_dir, ctx, log, by):
    all_ids, done_ids = tasks.parse_task_markers(feature_dir / "tasks.md")
    distinct_all = list(dict.fromkeys(all_ids))
    distinct_done = list(dict.fromkeys(done_ids))
    already = context.journaled_tasks(log)
    # Match sync_tasks: substep is null and task carries the id.
    # Derived and captured specs both have one finish event per task.
    for tid in distinct_done:
        if tid in already:
            continue
        log.append(
            {
                "step": "implement",
                "substep": None,
                "task": tid,
                "kind": "complete",
                "by": by,
                "at": context.now_iso(),
            }
        )
    pending = [tid for tid in distinct_all if tid not in distinct_done]
    last_done = distinct_done[-1] if distinct_done else None
    ctx["currentTask"] = pending[0] if pending else last_done
    # Close the implement step itself once every marker is checked off.
    all_done = tasks.tasks_at_100((all_ids, done_ids))
    if all_done and not context.has_complete(log, "implement", None):
        log.append(
            {
                "step": "implement",
                "substep": None,
                "kind": "complete",
                "by": by,
                "at": context.now_iso(),
            }
        )


def derive(feature_dir: Path, by: str = "derive") -> Path | None:
    target = feature_dir / ".spec-context.json"
    ctx = context.read_ctx(target)

    inferred = _infer(feature_dir)
    if inferred is None:
        print(
            f"[companion] No spec.md/plan.md/tasks.md in {feature_dir}; "
            "nothing to derive.",
            file=sys.stderr,
        )
        return None
    step, status = inferred

    if ctx and context.is_more_advanced(ctx, step):
        print(
            f"[companion] {target} already at "
            f"currentStep={ctx.get('currentStep')} / "
            f"status={ctx.get('status')}; not regressing.",
            file=sys.stderr,
        )
        return None

    now = context.now_iso()
    branch = context.git_branch(context.repo_root_for(feature_dir)) or "main"

    log = context.canonical_log(ctx)
    context.fill_required(ctx, feature_dir, branch)

    ctx["currentStep"] = step
    ctx["status"] = status

    if not context.has_step_start(log, step, None):
        log.append(
            {
                "step": step,
                "substep": None,
                "kind": "start",
                "by": by,
                "at": now,
            }
        )

    if step == "implement":
        _derive_task_log(feature_dir, ctx, log, by)

    context.commit_log(ctx, log)

    context.atomic_write(target, ctx)
    print(
        f"[companion] Derived {target} from files "
        f"(currentStep={step}, status={status}, by={by}).",
        file=sys.stderr,
    )
    return target


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Reconstruct a feature's .spec-context.json "
            "from on-disk artifacts."
        )
    )
    parser.add_argument("--feature-dir", default=None)
    parser.add_argument("--by", default="derive")
    args = parser.parse_args()

    root = context.repo_root()
    feature_dir = context.resolve_feature_dir(root, args.feature_dir)
    if feature_dir is None or not feature_dir.is_dir():
        print(
            "[companion] Could not resolve the active feature directory "
            "(checked --feature-dir, SPECIFY_FEATURE_DIRECTORY, "
            "SPECIFY_FEATURE, "
            ".specify/feature.json, git branch prefix). Skipping derive.",
            file=sys.stderr,
        )
        return  # best-effort: never fail the host command

    try:
        derive(feature_dir, args.by)
    # This command must not fail the host workflow on a capture defect.
    # pylint: disable-next=broad-exception-caught
    except Exception as exc:  # noqa: BLE001
        print(
            f"[companion] Warning: skipped .spec-context.json derive: {exc}",
            file=sys.stderr,
        )
        return


if __name__ == "__main__":
    main()
