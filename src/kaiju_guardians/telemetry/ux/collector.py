from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID

from .exporter import TelemetryExporter
from .models import (
    AccessibilityProfileSnapshot,
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    MenuTransitionEvent,
    SatisfactionPromptEvent,
    SettingsChangeEvent,
    TelemetryValidationError,
    UXSessionMetric,
    validate_error_recovery_event,
    validate_session_metric,
)
from .session_tracker import SessionTracker


def _profile_to_snapshot(profile: object) -> AccessibilityProfileSnapshot:
    """Convert an accessibility profile to a telemetry snapshot.

    Import performed lazily to avoid circular dependency during module import.
    """

    from kaiju_guardians.rendering.accessibility import models as accessibility_models

    return accessibility_models.profile_to_snapshot(profile)


class UXTelemetryCollector:
    """Captures UX telemetry metrics during gameplay sessions."""

    def __init__(
        self,
        tracker: SessionTracker,
        exporter: TelemetryExporter,
    ) -> None:
        self._tracker = tracker
        self._exporter = exporter
        self._active_metric: Optional[UXSessionMetric] = None
        self._accessibility_provider: Optional[Any] = None

    @property
    def active_metric(self) -> Optional[UXSessionMetric]:
        return self._active_metric

    def start_session(
        self,
        tester_id: UUID,
        accessibility_profile_id: UUID,
        *,
        system_snapshot: Optional[dict] = None,
        consent_status: Optional[Dict[str, object]] = None,
    ) -> UXSessionMetric:
        if self._active_metric is not None:
            raise TelemetryValidationError(
                "An active telemetry session already exists."
            )
        self._active_metric = self._tracker.create_session(
            tester_id,
            accessibility_profile_id,
            system_snapshot=system_snapshot,
            consent_status=consent_status,
        )
        self._ensure_accessibility_snapshot(self._active_metric)
        return self._active_metric

    def record_menu_click(self, count: int = 1) -> None:
        metric = self._require_metric()
        if count < 0:
            raise TelemetryValidationError(
                "Menu click increments must be non-negative."
            )
        metric.menu_navigation_clicks += count

    def record_menu_transition(
        self,
        *,
        target: str,
        source_view: str,
        duration_ms: int,
        handled: bool,
        result_view: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        metric = self._require_metric()
        event = MenuTransitionEvent(
            target=target,
            source_view=source_view,
            result_view=result_view or source_view,
            duration_ms=duration_ms,
            handled=handled,
            metadata=dict(metadata or {}),
        )
        self._tracker.record_menu_transition(metric, event)
        metric.menu_navigation_clicks += 1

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
        before_value: Any,
        after_value: Any,
        snapshot_before: Dict[str, Any],
        snapshot_after: Dict[str, Any],
    ) -> None:
        metric = self._require_metric()
        event = SettingsChangeEvent(
            category=category,
            attribute=attribute,
            change_type=change_type,
            before_value=before_value,
            after_value=after_value,
            snapshot_before=dict(snapshot_before),
            snapshot_after=dict(snapshot_after),
        )
        self._tracker.record_settings_change(metric, event)

    def record_accessibility_snapshot(
        self, snapshot: AccessibilityProfileSnapshot
    ) -> None:
        metric = self._require_metric()
        self._append_accessibility_snapshot(metric, snapshot)

    def end_session(
        self,
        *,
        duration_seconds: int,
        tutorial_completion_time_ms: int,
        satisfaction_rating: Optional[int] = None,
        flush: bool = True,
    ) -> UXSessionMetric:
        metric = self._require_metric()
        self._ensure_accessibility_snapshot(metric)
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

    def record_tutorial_completion(self, duration_ms: int) -> None:
        metric = self._require_metric()
        self._tracker.record_tutorial_completion(metric, duration_ms)

    def record_satisfaction_prompt(
        self,
        prompt_id: str,
        *,
        triggered_at: Optional[datetime] = None,
        responded: bool = False,
        response_value: Optional[int] = None,
    ) -> SatisfactionPromptEvent:
        metric = self._require_metric()
        return self._tracker.record_satisfaction_prompt(
            metric,
            prompt_id,
            triggered_at=triggered_at,
            responded=responded,
            response_value=response_value,
        )

    def flush(self) -> None:
        self._exporter.flush()

    def bind_accessibility_service(self, provider: Any) -> None:
        """Bind an accessibility provider exposing ``get_active_profile``."""

        self._accessibility_provider = provider
        if self._active_metric is not None:
            snapshot = self._capture_accessibility_snapshot()
            if snapshot is not None:
                self._append_accessibility_snapshot(
                    self._active_metric,
                    snapshot,
                )

    def update_consent_status(self, consent_status: Dict[str, object]) -> None:
        metric = self._require_metric()
        self._tracker.attach_consent_status(metric, consent_status)

    def _require_metric(self) -> UXSessionMetric:
        if self._active_metric is None:
            raise TelemetryValidationError(
                "No active telemetry session. Call start_session first."
            )
        return self._active_metric

    def _capture_accessibility_snapshot(
        self,
    ) -> Optional[AccessibilityProfileSnapshot]:
        provider = self._accessibility_provider
        if provider is None:
            return None
        get_profile = getattr(provider, "get_active_profile", None)
        if get_profile is None:
            return None
        profile = get_profile()
        if profile is None:
            return None
        try:
            snapshot = _profile_to_snapshot(profile)
        except Exception as exc:  # pragma: no cover - defensive path
            raise TelemetryValidationError(
                f"Failed to capture accessibility snapshot: {exc}"
            ) from exc
        return snapshot

    def _append_accessibility_snapshot(
        self,
        metric: UXSessionMetric,
        snapshot: AccessibilityProfileSnapshot,
    ) -> None:
        if metric.accessibility_snapshots:
            last = metric.accessibility_snapshots[-1]
            if (
                last.profile_id == snapshot.profile_id
                and last.last_updated == snapshot.last_updated
            ):
                return
        metric.accessibility_snapshots.append(snapshot)

    def _ensure_accessibility_snapshot(
        self,
        metric: UXSessionMetric,
    ) -> None:
        snapshot = self._capture_accessibility_snapshot()
        if snapshot is not None:
            self._append_accessibility_snapshot(metric, snapshot)
