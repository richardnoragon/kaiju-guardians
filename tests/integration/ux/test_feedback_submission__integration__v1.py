from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, List
from uuid import uuid4

import pytest

from kaiju_guardians.qa.feedback.feedback_service import (
    FeedbackService,
    FeedbackStatus,
)
from kaiju_guardians.qa.feedback.models import (
    FeedbackCategory,
    FeedbackSeverity,
    FeedbackSubmission,
)
from kaiju_guardians.qa.feedback.sync_client import FeedbackSyncClient

pytestmark = pytest.mark.integration


class _FakeResponse:
    def __init__(self, *, status: int = 202, body: str = "accepted") -> None:
        self.status = status
        self._body = body

    async def __aenter__(self) -> "_FakeResponse":
        return self

    async def __aexit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:  # pragma: no cover - API parity
        await asyncio.sleep(0)

    async def text(self) -> str:
        await asyncio.sleep(0)
        return self._body


class _FakeSession:
    def __init__(self, responses: List[_FakeResponse]) -> None:
        self._responses = list(responses)
        self.requests: List[dict[str, Any]] = []

    def post(
        self,
        url: str,
        *,
        json: dict[str, Any],
        timeout: Any,
    ) -> _FakeResponse:
        response = self._responses.pop(0)
        self.requests.append({"url": url, "payload": json})
        return response

    async def close(self) -> None:  # pragma: no cover - compatibility shim
        await asyncio.sleep(0)


def _build_submission() -> FeedbackSubmission:
    return FeedbackSubmission(
        feedback_id=uuid4(),
        tester_id=uuid4(),
        category=FeedbackCategory.UX_UI,
        description="Settings menu tooltip overlaps copy",
        submitted_at=datetime.now(timezone.utc),
        severity=FeedbackSeverity.HIGH,
        attachments=["reports/ux/screenshots/settings.png"],
    )


@pytest.mark.asyncio
async def test_feedback_submission_round_trip(
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    storage_dir = tmp_path / "feedback"
    captured_events: List[str] = []

    def _service_logger(event) -> None:
        captured_events.append(event.name)
        record_test_event(
            "feedback_service_event",
            payload=event.to_dict(),
        )

    service = FeedbackService(storage_dir, event_logger=_service_logger)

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
    assert record.submission.feedback_id == submission.feedback_id

    fake_session = _FakeSession([_FakeResponse(status=202)])
    client = FeedbackSyncClient(
        "https://staging.beta.kaijuguardians.com",
        event_logger=lambda event: record_test_event(
            "feedback_sync_event",
            payload=event.to_dict(),
        ),
    )
    client._session = fake_session  # type: ignore[attr-defined]
    client._owns_session = False  # type: ignore[attr-defined]

    try:
        result = await client.submit_feedback(record.submission)
    finally:
        await client.close()

    assert result.success is True
    assert result.status_code == 202
    assert fake_session.requests
    assert fake_session.requests[0]["payload"].get("consent_status") == consent

    service.record_sync_attempt(
        record.submission.feedback_id,
        success=True,
        status_code=result.status_code,
    )
    synced_at = datetime.now(timezone.utc)
    service.mark_status(
        record.submission.feedback_id,
        FeedbackStatus.RESOLVED,
        synced_at=synced_at,
    )

    assert service.dequeue_next() is None
    queue_path = storage_dir / "queue.json"
    assert queue_path.exists()

    event_names = [event["name"] for event in service.get_event_history()]
    assert "feedback_submission_sync_succeeded" in event_names
    assert "feedback_submission_status_updated" in event_names

    record_test_event(
        "feedback_submission_round_trip_complete",
        details={
            "queue_path": str(queue_path),
            "captured_events": captured_events,
        },
    )
