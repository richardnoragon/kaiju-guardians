"""Unit coverage for QA feedback data models."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from kaiju_guardians.qa.feedback.models import (
    MAX_ATTACHMENTS,
    FeedbackCategory,
    FeedbackSeverity,
    FeedbackSubmission,
    FeedbackValidationError,
    feedback_submission_from_dict,
    feedback_submission_to_dict,
    validate_feedback_submission,
)


def _build_submission(**overrides: object) -> FeedbackSubmission:
    payload: dict[str, object] = {
        "feedback_id": uuid4(),
        "tester_id": uuid4(),
        "category": FeedbackCategory.BUG,
        "description": "Crash when opening menu",
        "submitted_at": datetime.now(timezone.utc),
        "attachments": ["screenshots/example.png"],
        "severity": FeedbackSeverity.HIGH,
    }
    payload.update(overrides)
    return FeedbackSubmission(**payload)  # type: ignore[arg-type]


def test_round_trip_serialization_preserves_fields() -> None:
    submission = _build_submission()
    validate_feedback_submission(submission)

    serialized = feedback_submission_to_dict(submission)
    restored = feedback_submission_from_dict(serialized)

    assert restored.feedback_id == submission.feedback_id
    assert restored.category == submission.category
    assert restored.severity == submission.severity
    assert restored.attachments == submission.attachments


def test_consent_payload_round_trip() -> None:
    consent = {
        "enrollment_status": "active",
        "guardian_status": "not_required",
        "requires_guardian_consent": False,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    submission = _build_submission(consent_status=consent)
    validate_feedback_submission(submission)

    serialized = feedback_submission_to_dict(submission)
    assert serialized["consent_status"] == consent

    restored = feedback_submission_from_dict(serialized)
    assert restored.consent_status == consent


def test_consent_payload_requires_mandatory_fields() -> None:
    submission = _build_submission(
        consent_status={
            "enrollment_status": "active",
            "guardian_status": "not_required",
        }
    )
    with pytest.raises(FeedbackValidationError):
        validate_feedback_submission(submission)


@pytest.mark.parametrize("description", ["", "   "])
def test_validate_rejects_empty_description(description: str) -> None:
    submission = _build_submission(description=description)
    with pytest.raises(FeedbackValidationError):
        validate_feedback_submission(submission)


def test_validate_rejects_excessive_description() -> None:
    submission = _build_submission(description="a" * 501)
    with pytest.raises(FeedbackValidationError):
        validate_feedback_submission(submission)


def test_attachment_limit_enforced() -> None:
    attachments = [f"screenshots/{index}.png" for index in range(MAX_ATTACHMENTS + 1)]
    submission = _build_submission(attachments=attachments)
    with pytest.raises(FeedbackValidationError):
        validate_feedback_submission(submission)


def test_synced_timestamp_must_follow_submission() -> None:
    submitted_at = datetime(2025, 10, 30, 10, 15, tzinfo=timezone.utc)
    synced_at = datetime(2025, 10, 30, 10, 0, tzinfo=timezone.utc)
    submission = _build_submission(
        submitted_at=submitted_at,
        synced_to_dashboard_at=synced_at,
    )
    with pytest.raises(FeedbackValidationError):
        validate_feedback_submission(submission)
