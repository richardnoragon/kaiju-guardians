"""Utilities for capturing UX telemetry sessions.

Implements a small in-memory collector that groups navigation, task
completion, tutorial, and error recovery metrics before exporting them to
JSON session artifacts for later analysis.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any, Callable, Dict, List, Optional


class UXMetricError(ValueError):
    """Raised when telemetry payloads fail validation."""


@dataclass
class _SessionBuffers:
    """Internal container for session metric lists."""

    navigation: List[Dict[str, Any]] = field(default_factory=list)
    tasks: List[Dict[str, Any]] = field(default_factory=list)
    tutorial_steps: List[Dict[str, Any]] = field(default_factory=list)
    error_recovery: List[Dict[str, Any]] = field(default_factory=list)


class UXMetricsCollector:
    """Collects anonymized UX metrics for beta testing analysis."""

    def __init__(
        self,
        output_directory: Optional[Path | str] = None,
        clock: Optional[Callable[[], float]] = None,
    ) -> None:
        """Initialise the collector.

        Args:
            output_directory: Directory where session files will be written.
            clock: Optional monotonic time provider used for deterministic
                testing. Defaults to ``time.time`` semantics.
        """

        self._clock: Callable[[], float] = clock or time.time
        base_dir = (
            Path(output_directory)
            if output_directory
            else Path("reports") / "ux" / "telemetry"
        )
        base_dir.mkdir(parents=True, exist_ok=True)
        self._output_directory: Path = base_dir

        self._session_id: Optional[str] = None
        self._session_metadata: Dict[str, Any] = {}
        self._started_at: Optional[datetime] = None
        self._last_export_path: Optional[Path] = None
        self._buffers = _SessionBuffers()

    # ------------------------------------------------------------------
    # Session lifecycle helpers
    # ------------------------------------------------------------------
    def start_session(
        self,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Begin a new telemetry session and clear existing buffers."""

        now = self._now()
        resolved_id = session_id or now.strftime("ux-%Y%m%dT%H%M%S%fZ")
        if not resolved_id:
            raise UXMetricError("Session identifier may not be empty.")

        self._session_id = resolved_id
        self._session_metadata = dict(metadata or {})
        self._started_at = now
        self._buffers = _SessionBuffers()
        self._last_export_path = None
        return resolved_id

    def is_active(self) -> bool:
        """Return True when a session has been initialised."""

        return self._session_id is not None and self._started_at is not None

    def _ensure_session(self) -> None:
        if not self.is_active():
            self.start_session()

    def _now(self) -> datetime:
        return datetime.fromtimestamp(self._clock(), tz=timezone.utc)

    # ------------------------------------------------------------------
    # Tracking helpers
    # ------------------------------------------------------------------
    def track_navigation_time(
        self,
        from_screen: str,
        to_screen: str,
        duration_ms: int,
    ) -> None:
        """Record the time taken to navigate between two UI screens."""

        self._ensure_session()
        if duration_ms < 0:
            raise UXMetricError("Navigation duration must be non-negative.")
        if not from_screen or not to_screen:
            raise UXMetricError("Screen names must be provided for navigation metrics.")

        self._buffers.navigation.append(
            {
                "from": from_screen,
                "to": to_screen,
                "duration_ms": duration_ms,
                "recorded_at": self._now().isoformat(),
            }
        )

    def track_task_completion(
        self,
        task_id: str,
        success: bool,
        attempts: int,
    ) -> None:
        """Record completion status for an in-game UX task."""

        self._ensure_session()
        if not task_id:
            raise UXMetricError("Task identifier must be provided.")
        if attempts <= 0:
            raise UXMetricError("Attempts must be greater than zero.")

        self._buffers.tasks.append(
            {
                "task_id": task_id,
                "success": bool(success),
                "attempts": attempts,
                "recorded_at": self._now().isoformat(),
            }
        )

    def track_tutorial_progress(
        self,
        step: int,
        completion_time_ms: int,
    ) -> None:
        """Record completion of a tutorial step with timing information."""

        self._ensure_session()
        if step <= 0:
            raise UXMetricError("Tutorial steps use positive indexing.")
        if completion_time_ms < 0:
            raise UXMetricError("Completion time must be non-negative.")

        self._buffers.tutorial_steps.append(
            {
                "step": step,
                "completion_time_ms": completion_time_ms,
                "recorded_at": self._now().isoformat(),
            }
        )

    def track_error_recovery(
        self,
        error_type: str,
        recovery_duration_ms: int,
    ) -> None:
        """Record how long it took a player to recover from an error state."""

        self._ensure_session()
        if not error_type:
            raise UXMetricError("Error type must be provided for recovery metrics.")
        if recovery_duration_ms < 0:
            raise UXMetricError("Recovery duration must be non-negative.")

        self._buffers.error_recovery.append(
            {
                "error_type": error_type,
                "recovery_duration_ms": recovery_duration_ms,
                "recorded_at": self._now().isoformat(),
            }
        )

    # ------------------------------------------------------------------
    # Export helpers
    # ------------------------------------------------------------------
    def snapshot(self) -> Dict[str, Any]:
        """Return the current session payload without writing to disk."""

        if not self.is_active():
            raise UXMetricError("No active session to snapshot.")

        return self._build_payload(self._now())

    def export_session(self) -> Path:
        """Serialise the session to disk and return the artifact path."""

        if not self.is_active():
            raise UXMetricError("No active session to export.")

        completed_at = self._now()
        payload = self._build_payload(completed_at)
        filename = f"session_{completed_at.strftime('%Y%m%dT%H%M%SZ')}.json"
        target_path = self._output_directory / filename
        target_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        self._last_export_path = target_path
        return target_path

    def last_export_path(self) -> Optional[Path]:
        """Return the path of the last exported session, if any."""

        return self._last_export_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _build_payload(self, completed_at: datetime) -> Dict[str, Any]:
        assert self._started_at is not None
        navigation = list(self._buffers.navigation)
        tasks = list(self._buffers.tasks)
        tutorial_steps = list(self._buffers.tutorial_steps)
        error_recovery = list(self._buffers.error_recovery)

        summary = {
            "navigation_count": len(navigation),
            "navigation_avg_duration_ms": self._safe_mean(
                [e["duration_ms"] for e in navigation]
            ),
            "tasks_completed": sum(1 for e in tasks if e["success"]),
            "tasks_failed": sum(1 for e in tasks if not e["success"]),
            "task_avg_attempts": self._safe_mean([e["attempts"] for e in tasks]),
            "tutorial_highest_step": max(
                (e["step"] for e in tutorial_steps),
                default=0,
            ),
            "tutorial_avg_completion_ms": self._safe_mean(
                [e["completion_time_ms"] for e in tutorial_steps]
            ),
            "error_recovery_count": len(error_recovery),
            "error_recovery_avg_ms": self._safe_mean(
                [e["recovery_duration_ms"] for e in error_recovery]
            ),
        }

        return {
            "session": {
                "id": self._session_id,
                "started_at": self._started_at.isoformat(),
                "completed_at": completed_at.isoformat(),
                "duration_ms": int(
                    (completed_at - self._started_at).total_seconds() * 1000
                ),
                "metadata": self._session_metadata,
            },
            "metrics": {
                "navigation": navigation,
                "tasks": tasks,
                "tutorial": tutorial_steps,
                "error_recovery": error_recovery,
            },
            "summary": summary,
        }

    @staticmethod
    def _safe_mean(values: List[int]) -> Optional[float]:
        return round(mean(values), 2) if values else None
