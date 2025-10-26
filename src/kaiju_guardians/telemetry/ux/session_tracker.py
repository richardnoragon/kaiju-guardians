from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Optional
from uuid import UUID, uuid4

from .models import TelemetryValidationError, UXSessionMetric, validate_session_metric

SessionEventHook = Callable[[str, UXSessionMetric], None]


class SessionTracker:
    """Creates and finalises UX telemetry sessions."""

    def __init__(self, event_hook: Optional[SessionEventHook] = None) -> None:
        self._event_hook = event_hook

    def create_session(
        self,
        tester_id: UUID,
        accessibility_profile_id: UUID,
        *,
        system_snapshot: Optional[dict] = None,
        session_id: Optional[UUID] = None,
        start_timestamp: Optional[datetime] = None,
    ) -> UXSessionMetric:
        metric = UXSessionMetric(
            session_id=session_id or uuid4(),
            tester_id=tester_id,
            accessibility_profile_id=accessibility_profile_id,
            start_timestamp=start_timestamp or datetime.now(timezone.utc),
            system_snapshot=dict(system_snapshot or {}),
        )
        self._emit("session_started", metric)
        return metric

    def finalise_session(
        self,
        metric: UXSessionMetric,
        *,
        duration_seconds: int,
        tutorial_completion_time_ms: int,
        satisfaction_rating: Optional[int] = None,
    ) -> UXSessionMetric:
        if duration_seconds < 0:
            raise TelemetryValidationError("duration_seconds must be non-negative.")
        metric.duration_seconds = duration_seconds
        metric.tutorial_completion_time_ms = tutorial_completion_time_ms
        metric.satisfaction_rating = satisfaction_rating
        validate_session_metric(metric)
        self._emit("session_finished", metric)
        return metric

    def _emit(self, name: str, metric: UXSessionMetric) -> None:
        if self._event_hook is not None:
            self._event_hook(name, metric)
