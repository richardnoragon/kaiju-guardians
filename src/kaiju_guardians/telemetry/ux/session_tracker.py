from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Dict, Optional
from uuid import UUID, uuid4

from .models import (
    MenuTransitionEvent,
    SatisfactionPromptEvent,
    SettingsChangeEvent,
    TelemetryValidationError,
    UXSessionMetric,
    validate_menu_transition_event,
    validate_satisfaction_prompt_event,
    validate_session_metric,
    validate_settings_change_event,
)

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
        consent_status: Optional[Dict[str, object]] = None,
    ) -> UXSessionMetric:
        metric = UXSessionMetric(
            session_id=session_id or uuid4(),
            tester_id=tester_id,
            accessibility_profile_id=accessibility_profile_id,
            start_timestamp=start_timestamp or datetime.now(timezone.utc),
            system_snapshot=dict(system_snapshot or {}),
        )
        self._emit("session_started", metric)
        if consent_status is not None:
            self.attach_consent_status(metric, consent_status)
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

    def record_menu_transition(
        self,
        metric: UXSessionMetric,
        event: MenuTransitionEvent,
    ) -> None:
        validate_menu_transition_event(event)
        metric.menu_transitions.append(event)
        self._emit("menu_transition_recorded", metric)

    def record_settings_change(
        self,
        metric: UXSessionMetric,
        event: SettingsChangeEvent,
    ) -> None:
        validate_settings_change_event(event)
        metric.settings_change_events.append(event)
        self._emit("settings_change_recorded", metric)

    def record_tutorial_completion(
        self,
        metric: UXSessionMetric,
        duration_ms: int,
    ) -> None:
        if duration_ms < 0:
            raise TelemetryValidationError("tutorial duration must be non-negative.")
        metric.tutorial_completion_time_ms = duration_ms
        self._emit("tutorial_completion_recorded", metric)

    def record_satisfaction_prompt(
        self,
        metric: UXSessionMetric,
        prompt_id: str,
        *,
        triggered_at: Optional[datetime] = None,
        responded: bool = False,
        response_value: Optional[int] = None,
    ) -> SatisfactionPromptEvent:
        event = SatisfactionPromptEvent(
            prompt_id=prompt_id,
            triggered_at=triggered_at or datetime.now(timezone.utc),
            responded=responded,
            response_value=response_value,
        )
        validate_satisfaction_prompt_event(event)
        metric.satisfaction_prompt_events.append(event)
        if responded and response_value is not None:
            metric.satisfaction_rating = response_value
        self._emit("satisfaction_prompt_recorded", metric)
        return event

    def attach_consent_status(
        self,
        metric: UXSessionMetric,
        consent_status: Dict[str, object],
    ) -> None:
        metric.consent_status = dict(consent_status)
        self._emit("session_consent_attached", metric)

    def _emit(self, name: str, metric: UXSessionMetric) -> None:
        if self._event_hook is not None:
            self._event_hook(name, metric)
