"""Structured logging helpers shared across maintenance scripts.

The module keeps logging lightweight and dependency-free while offering a
``task_runner`` wrapper that ensures consistent diagnostics for automation
entry-points.
"""

from __future__ import annotations

import json
import sys
import time
from typing import Any, Callable, Mapping, MutableMapping, Optional, TypeVar

T = TypeVar("T")


class TaskConversionError(RuntimeError):
    """Raised when the task conversion pipeline encounters a fatal error."""


class ChecklistAutomationError(RuntimeError):
    """Raised when checklist automation support scripts fail."""


def task_runner(
    func: Callable[[], T],
    *,
    task_id: str,
    context: Optional[Mapping[str, Any]] = None,
) -> T:
    """Execute ``func`` with consistent structured logging."""

    metadata: MutableMapping[str, Any] = dict(context or {})
    metadata.setdefault("task_id", task_id)
    _emit("task.start", metadata)
    start = time.perf_counter()
    try:
        result = func()
    except Exception as exc:  # noqa: BLE001 - bubble up after logging
        duration = round(time.perf_counter() - start, 3)
        error_payload = dict(metadata)
        error_payload.update(
            {
                "duration_s": duration,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }
        )
        _emit("task.error", error_payload)
        raise
    else:
        duration = round(time.perf_counter() - start, 3)
        success_payload = dict(metadata)
        success_payload["duration_s"] = duration
        _emit("task.success", success_payload)
        return result


def _emit(event: str, payload: Mapping[str, Any]) -> None:
    entry = {
        "event": event,
        **payload,
    }
    sys.stdout.write(json.dumps(entry, ensure_ascii=True) + "\n")
    sys.stdout.flush()


__all__ = [
    "ChecklistAutomationError",
    "TaskConversionError",
    "task_runner",
]
