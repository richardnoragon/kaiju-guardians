from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from uuid import UUID, uuid4

from kaiju_guardians.qa.feedback.feedback_service import (
    FeedbackService,
    FeedbackStatus,
)
from kaiju_guardians.qa.feedback.models import (
    FeedbackCategory,
    FeedbackSeverity,
    FeedbackSubmission,
)


def _build_submission(
    *,
    feedback_id: UUID | None = None,
    tester_id: UUID | None = None,
    description: str = "Menu button misaligned",
    attachments: List[str] | None = None,
    severity: FeedbackSeverity = FeedbackSeverity.MEDIUM,
    consent_status: dict[str, object] | None = None,
) -> FeedbackSubmission:
    return FeedbackSubmission(
        feedback_id=feedback_id or uuid4(),
        tester_id=tester_id or uuid4(),
        category=FeedbackCategory.UX_UI,
        description=description,
        submitted_at=datetime.now(timezone.utc),
        attachments=list(attachments or []),
        severity=severity,
        consent_status=consent_status,
    )


def test_enqueue_and_dequeue_submission(tmp_path: Path) -> None:
    storage_dir = tmp_path / "feedback"
    service = FeedbackService(storage_dir)
    submission = _build_submission()

    record = service.enqueue_submission(submission)
    assert record.submission.feedback_id == submission.feedback_id
    queue_path = storage_dir / "queue.json"
    assert queue_path.exists()

    dequeued = service.dequeue_next()
    assert dequeued is record
    pending = service.pending_records()
    assert pending == [record]

    event_names = [event["name"] for event in service.get_event_history()]
    assert "feedback_submission_enqueued" in event_names
    assert "feedback_submission_dequeued" in event_names


def test_enqueue_attaches_consent_payload(tmp_path: Path) -> None:
    storage_dir = tmp_path / "feedback"
    service = FeedbackService(storage_dir)
    submission = _build_submission()
    consent = {
        "enrollment_status": "active",
        "guardian_status": "not_required",
        "requires_guardian_consent": False,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    record = service.enqueue_submission(
        submission,
        consent_status=consent,
    )

    assert record.submission.consent_status == consent
    event_names = [event["name"] for event in service.get_event_history()]
    assert "feedback_submission_consent_attached" in event_names


def test_duplicate_submission_merges_attachments(tmp_path: Path) -> None:
    service = FeedbackService(tmp_path / "feedback")
    feedback_id = uuid4()
    first = _build_submission(
        feedback_id=feedback_id,
        attachments=["reports/one.png"],
        severity=FeedbackSeverity.LOW,
    )
    second = _build_submission(
        feedback_id=feedback_id,
        attachments=["reports/two.png", "reports/one.png"],
        severity=FeedbackSeverity.CRITICAL,
        description="Updated description",
        consent_status={
            "enrollment_status": "active",
            "guardian_status": "not_required",
            "requires_guardian_consent": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    record = service.enqueue_submission(first)
    updated = service.enqueue_submission(second)

    assert record is updated
    assert sorted(record.submission.attachments) == [
        "reports/one.png",
        "reports/two.png",
    ]
    assert record.submission.description == "Updated description"
    assert record.submission.severity == FeedbackSeverity.CRITICAL
    assert record.submission.consent_status is not None

    event_names = [event["name"] for event in service.get_event_history()]
    assert "feedback_duplicate_detected" in event_names


def test_record_sync_attempt_updates_status(tmp_path: Path) -> None:
    service = FeedbackService(tmp_path / "feedback")
    submission = _build_submission()
    record = service.enqueue_submission(submission)

    service.record_sync_attempt(
        record.submission.feedback_id,
        success=True,
        status_code=202,
    )
    assert record.sync_attempts == 1
    assert record.last_synced_at is not None
    assert record.last_error is None

    synced_at = datetime.now(timezone.utc)
    service.mark_status(
        record.submission.feedback_id,
        FeedbackStatus.RESOLVED,
        synced_at=synced_at,
    )
    assert record.status is FeedbackStatus.RESOLVED
    assert service.dequeue_next() is None

    event_names = [event["name"] for event in service.get_event_history()]
    assert "feedback_submission_sync_succeeded" in event_names
    assert "feedback_submission_status_updated" in event_names


def test_service_restores_from_disk(tmp_path: Path) -> None:
    storage_dir = tmp_path / "feedback"
    service = FeedbackService(storage_dir)
    submission = _build_submission()
    service.enqueue_submission(submission)
    service.flush_to_disk()

    queue_path = storage_dir / "queue.json"
    payload = json.loads(queue_path.read_text(encoding="utf-8"))
    assert payload["records"]

    restored = FeedbackService(storage_dir)
    recovered = restored.dequeue_next()
    assert recovered is not None
    assert recovered.submission.feedback_id == submission.feedback_id

    event_names = [event["name"] for event in restored.get_event_history()]
    assert "feedback_service_restored" in event_names
