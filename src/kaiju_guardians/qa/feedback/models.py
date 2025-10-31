"""Data models for structured QA feedback submissions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, TypeVar
from uuid import UUID

MAX_DESCRIPTION_LENGTH = 500
MAX_ATTACHMENTS = 5


class FeedbackValidationError(ValueError):
    """Raised when feedback payloads fail validation checks."""


class FeedbackCategory(str, Enum):
    BUG = "bug"
    UX_UI = "ux_ui"
    ACCESSIBILITY = "accessibility"
    FEATURE_REQUEST = "feature_request"


class FeedbackSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FeedbackStatus(str, Enum):
    NEW = "new"
    TRIAGED = "triaged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    DUPLICATE = "duplicate"
    CLOSED = "closed"


@dataclass(slots=True)
class FeedbackSubmission:
    """Structured feedback packet captured from the in-game reporter."""

    feedback_id: UUID
    tester_id: UUID
    category: FeedbackCategory
    description: str
    submitted_at: datetime
    session_id: Optional[UUID] = None
    consent_status: Optional[Dict[str, Any]] = None
    satisfaction_rating: Optional[int] = None
    attachments: List[str] = field(default_factory=list)
    status: FeedbackStatus = FeedbackStatus.NEW
    severity: FeedbackSeverity = FeedbackSeverity.MEDIUM
    synced_to_dashboard_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the feedback submission to a JSON-safe payload."""

        return feedback_submission_to_dict(self)


def _ensure_timezone(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _validate_satisfaction(rating: Optional[int]) -> None:
    if rating is None:
        return
    if rating < 1 or rating > 5:
        raise FeedbackValidationError("satisfaction_rating must be between 1 and 5.")


def _validate_description(text: str) -> None:
    if not text.strip():
        raise FeedbackValidationError("description is required.")
    if len(text) > MAX_DESCRIPTION_LENGTH:
        raise FeedbackValidationError(
            "description exceeds max length of " f"{MAX_DESCRIPTION_LENGTH} characters."
        )


def _validate_attachments(entries: Iterable[str]) -> List[str]:
    attachments = [str(entry) for entry in entries]
    if len(attachments) > MAX_ATTACHMENTS:
        raise FeedbackValidationError(
            f"attachments exceeds limit of {MAX_ATTACHMENTS} items."
        )
    for item in attachments:
        if not item:
            raise FeedbackValidationError("attachments may not contain empty paths.")
    return attachments


def _validate_consent_status(
    payload: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise FeedbackValidationError("consent_status must be a mapping.")
    required = {
        "enrollment_status",
        "guardian_status",
        "requires_guardian_consent",
        "updated_at",
    }
    missing = required - payload.keys()
    if missing:
        joined = ", ".join(sorted(missing))
        raise FeedbackValidationError(
            f"consent_status missing required fields: {joined}."
        )
    return dict(payload)


def validate_feedback_submission(submission: FeedbackSubmission) -> None:
    """Validate a feedback submission instance matches readiness contracts."""

    if not isinstance(submission.category, FeedbackCategory):
        raise FeedbackValidationError("category must be a FeedbackCategory instance.")
    if not isinstance(submission.severity, FeedbackSeverity):
        raise FeedbackValidationError("severity must be a FeedbackSeverity instance.")
    if not isinstance(submission.status, FeedbackStatus):
        raise FeedbackValidationError("status must be a FeedbackStatus instance.")

    _validate_description(submission.description)
    _validate_satisfaction(submission.satisfaction_rating)
    submission.consent_status = _validate_consent_status(submission.consent_status)

    submission.attachments[:] = _validate_attachments(submission.attachments)

    submission.submitted_at = _ensure_timezone(submission.submitted_at)
    if submission.synced_to_dashboard_at is not None:
        submission.synced_to_dashboard_at = _ensure_timezone(
            submission.synced_to_dashboard_at
        )
        if submission.synced_to_dashboard_at < submission.submitted_at:
            raise FeedbackValidationError(
                "synced_to_dashboard_at cannot precede submitted_at."
            )


def feedback_submission_to_dict(
    submission: FeedbackSubmission,
) -> Dict[str, Any]:
    """Convert a submission to a dictionary while enforcing validation."""

    validate_feedback_submission(submission)
    payload: Dict[str, Any] = {
        "feedback_id": str(submission.feedback_id),
        "tester_id": str(submission.tester_id),
        "category": submission.category.value,
        "description": submission.description,
        "submitted_at": submission.submitted_at.isoformat().replace(
            "+00:00",
            "Z",
        ),
        "attachments": list(submission.attachments),
        "status": submission.status.value,
        "severity": submission.severity.value,
    }
    if submission.session_id is not None:
        payload["session_id"] = str(submission.session_id)
    if submission.consent_status is not None:
        payload["consent_status"] = dict(submission.consent_status)
    if submission.satisfaction_rating is not None:
        payload["satisfaction_rating"] = submission.satisfaction_rating
    if submission.synced_to_dashboard_at is not None:
        payload[
            "synced_to_dashboard_at"
        ] = submission.synced_to_dashboard_at.isoformat().replace(
            "+00:00",
            "Z",
        )
    return payload


EnumType = TypeVar("EnumType", bound=Enum)


def _decode_enum(
    value: str,
    enum_cls: type[EnumType],
    field_name: str,
) -> EnumType:
    try:
        return enum_cls(value)
    except ValueError as exc:  # pragma: no cover - defensive fallback
        raise FeedbackValidationError(
            f"Invalid value '{value}' for {field_name}."
        ) from exc


def _parse_datetime(raw: str, field_name: str) -> datetime:
    try:
        if raw.endswith("Z"):
            raw = f"{raw[:-1]}+00:00"
        value = datetime.fromisoformat(raw)
    except ValueError as exc:  # pragma: no cover - defensive fallback
        raise FeedbackValidationError(f"{field_name} must be ISO 8601 format.") from exc
    return _ensure_timezone(value)


def feedback_submission_from_dict(payload: Dict[str, Any]) -> FeedbackSubmission:
    """Create a feedback submission from a serialized payload."""

    try:
        submission = FeedbackSubmission(
            feedback_id=UUID(payload["feedback_id"]),
            tester_id=UUID(payload["tester_id"]),
            category=_decode_enum(
                payload["category"],
                FeedbackCategory,
                "category",
            ),
            description=str(payload["description"]),
            submitted_at=_parse_datetime(
                payload["submitted_at"],
                "submitted_at",
            ),
            attachments=list(payload.get("attachments", [])),
            status=_decode_enum(
                payload.get("status", "new"),
                FeedbackStatus,
                "status",
            ),
            severity=_decode_enum(
                payload.get("severity", "medium"),
                FeedbackSeverity,
                "severity",
            ),
            session_id=(
                UUID(payload["session_id"])
                if payload.get("session_id") is not None
                else None
            ),
            satisfaction_rating=(
                int(payload["satisfaction_rating"])
                if payload.get("satisfaction_rating") is not None
                else None
            ),
            consent_status=(
                dict(payload["consent_status"])
                if payload.get("consent_status") is not None
                else None
            ),
            synced_to_dashboard_at=(
                _parse_datetime(
                    payload["synced_to_dashboard_at"],
                    "synced_to_dashboard_at",
                )
                if payload.get("synced_to_dashboard_at") is not None
                else None
            ),
        )
    except KeyError as exc:  # pragma: no cover - defensive fallback
        raise FeedbackValidationError(f"Missing field: {exc.args[0]}") from exc

    validate_feedback_submission(submission)
    return submission


__all__ = [
    "FeedbackValidationError",
    "FeedbackCategory",
    "FeedbackSeverity",
    "FeedbackStatus",
    "FeedbackSubmission",
    "feedback_submission_from_dict",
    "feedback_submission_to_dict",
    "validate_feedback_submission",
]
