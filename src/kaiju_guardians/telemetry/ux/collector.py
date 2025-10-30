from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from .exporter import TelemetryExporter
from .models import (
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    SettingsChangeEvent,
    TelemetryValidationError,
    UXSessionMetric,
    validate_error_recovery_event,
    validate_session_metric,
)
from .session_tracker import SessionTracker


class UXTelemetryCollector:
    """Captures UX telemetry metrics during gameplay sessions."""

    def __init__(self, tracker: SessionTracker, exporter: TelemetryExporter) -> None:
        self._tracker = tracker
        self._exporter = exporter
        self._active_metric: Optional[UXSessionMetric] = None

    @property
    def active_metric(self) -> Optional[UXSessionMetric]:
        return self._active_metric

    def start_session(
        self,
        tester_id: UUID,
        accessibility_profile_id: UUID,
        *,
        system_snapshot: Optional[dict] = None,
    ) -> UXSessionMetric:
        if self._active_metric is not None:
            raise TelemetryValidationError(
                "An active telemetry session already exists."
            )
        self._active_metric = self._tracker.create_session(
            tester_id,
            accessibility_profile_id,
            system_snapshot=system_snapshot,
        )
        return self._active_metric

    def record_menu_click(self, count: int = 1) -> None:
        metric = self._require_metric()
        if count < 0:
            raise TelemetryValidationError(
                "Menu click increments must be non-negative."
            )
        metric.menu_navigation_clicks += count

    def record_error_recovery(
        self,
        error_type: ErrorRecoveryType,
        *,
        occurred_at: Optional[datetime] = None,
        recovery_duration_ms: int,
        recovered: bool = True,
    ) -> None:
        metric = self._require_metric()
        event = ErrorRecoveryEvent(
            error_type=error_type,
            occurred_at=occurred_at or datetime.now(timezone.utc),
            recovery_duration_ms=recovery_duration_ms,
            recovered=recovered,
        )
        validate_error_recovery_event(event)
        metric.error_recovery_events.append(event)

    def record_settings_change(
        self,
        *,
        category: str,
        attribute: str,
        change_type: str,
        before_value: any,
        after_value: any,
        snapshot_before: Optional[dict] = None,
        snapshot_after: Optional[dict] = None,
        occurred_at: Optional[datetime] = None,
    ) -> None:
        """Record a settings change with before/after state.
        
        Args:
            category: Settings category (e.g., "accessibility", "video")
            attribute: Specific attribute changed (e.g., "colorblind_mode")
            change_type: Type of change ("value", "reset", "error")
            before_value: Value before the change
            after_value: Value after the change
            snapshot_before: Full category snapshot before change
            snapshot_after: Full category snapshot after change
            occurred_at: When the change occurred (defaults to now)
        """
        metric = self._require_metric()
        event = SettingsChangeEvent(
            category=category,
            attribute=attribute,
            change_type=change_type,
            occurred_at=occurred_at or datetime.now(timezone.utc),
            before_value=before_value,
            after_value=after_value,
            snapshot_before=snapshot_before or {},
            snapshot_after=snapshot_after or {},
        )
        metric.settings_change_events.append(event)
        
        # Update accessibility profile snapshot if accessibility setting changed
        if category == "accessibility" and snapshot_after:
            metric.accessibility_profile_snapshot = snapshot_after

    def end_session(
        self,
        *,
        duration_seconds: int,
        tutorial_completion_time_ms: int,
        satisfaction_rating: Optional[int] = None,
        flush: bool = True,
    ) -> UXSessionMetric:
        metric = self._require_metric()
        finalised = self._tracker.finalise_session(
            metric,
            duration_seconds=duration_seconds,
            tutorial_completion_time_ms=tutorial_completion_time_ms,
            satisfaction_rating=satisfaction_rating,
        )
        validate_session_metric(finalised)
        self._exporter.enqueue(finalised)
        if flush:
            self._exporter.flush()
        self._active_metric = None
        return finalised

    def flush(self) -> None:
        self._exporter.flush()

    def _require_metric(self) -> UXSessionMetric:
        if self._active_metric is None:
            raise TelemetryValidationError(
                "No active telemetry session. Call start_session first."
            )
        return self._active_metric
