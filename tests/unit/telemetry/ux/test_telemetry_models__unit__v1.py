from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from kaiju_guardians.telemetry.ux import (
    AccessibilityProfileSnapshot,
    ColorblindMode,
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    InputModality,
    MotionReductionLevel,
    TelemetryValidationError,
    TextScale,
    UXSessionMetric,
    accessibility_profile_from_dict,
    accessibility_profile_to_dict,
    session_metric_from_dict,
    session_metric_to_dict,
    validate_error_recovery_event,
)


@pytest.fixture
def utc_now() -> datetime:
    return datetime(2025, 10, 26, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def sample_profile(utc_now: datetime):
    return AccessibilityProfileSnapshot(
        profile_id=uuid4(),
        tester_id=uuid4(),
        colorblind_mode=ColorblindMode.PROTANOPIA,
        text_scale=TextScale.SCALE_150,
        high_contrast_enabled=True,
        motion_reduction_level=MotionReductionLevel.REDUCED,
        input_modality=InputModality.CONTROLLER,
        last_updated=utc_now,
    )


def test_accessibility_profile_round_trip(
    sample_profile: AccessibilityProfileSnapshot,
) -> None:
    payload = accessibility_profile_to_dict(sample_profile)
    restored = accessibility_profile_from_dict(payload)
    assert restored == sample_profile
    assert payload["last_updated"].endswith("Z")


def test_session_metric_round_trip(
    utc_now: datetime, sample_profile: AccessibilityProfileSnapshot
) -> None:
    session_id = uuid4()
    metric = UXSessionMetric(
        session_id=session_id,
        tester_id=sample_profile.tester_id,
        accessibility_profile_id=sample_profile.profile_id,
        start_timestamp=utc_now,
        system_snapshot={"hardware": "mid-spec", "input": "gamepad"},
        duration_seconds=90,
        tutorial_completion_time_ms=25000,
        menu_navigation_clicks=4,
        error_recovery_events=[
            ErrorRecoveryEvent(
                error_type=ErrorRecoveryType.NETWORK,
                occurred_at=utc_now + timedelta(seconds=30),
                recovery_duration_ms=5000,
                recovered=True,
            )
        ],
        satisfaction_rating=5,
        consent_status={
            "enrollment_status": "active",
            "guardian_status": "not_required",
            "requires_guardian_consent": False,
            "updated_at": utc_now.isoformat(),
        },
    )
    payload = session_metric_to_dict(metric)
    assert payload["start_timestamp"].endswith("Z")
    restored = session_metric_from_dict(payload)
    assert restored == metric


def test_session_metric_validation_rejects_out_of_range_rating(
    utc_now: datetime, sample_profile: AccessibilityProfileSnapshot
) -> None:
    metric = UXSessionMetric(
        session_id=uuid4(),
        tester_id=sample_profile.tester_id,
        accessibility_profile_id=sample_profile.profile_id,
        start_timestamp=utc_now,
    )
    metric.duration_seconds = 10
    metric.tutorial_completion_time_ms = 5000
    metric.satisfaction_rating = 7
    with pytest.raises(TelemetryValidationError):
        session_metric_to_dict(metric)


def test_session_metric_requires_valid_consent_payload(
    utc_now: datetime, sample_profile: AccessibilityProfileSnapshot
) -> None:
    metric = UXSessionMetric(
        session_id=uuid4(),
        tester_id=sample_profile.tester_id,
        accessibility_profile_id=sample_profile.profile_id,
        start_timestamp=utc_now,
        consent_status={
            "enrollment_status": "active",
            "requires_guardian_consent": False,
        },
    )
    metric.duration_seconds = 10
    with pytest.raises(TelemetryValidationError):
        session_metric_to_dict(metric)


def test_error_recovery_requires_positive_duration(utc_now: datetime):
    with pytest.raises(TelemetryValidationError):
        event = ErrorRecoveryEvent(
            error_type=ErrorRecoveryType.OTHER,
            occurred_at=utc_now,
            recovery_duration_ms=-1,
            recovered=False,
        )
        validate_error_recovery_event(event)
