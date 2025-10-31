"""Unit tests for guardian verification evidence capture."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict
from uuid import UUID, uuid4

import pytest

from kaiju_guardians.beta.consent.guardian_verification import (
    GuardianVerificationArtifact,
    GuardianVerificationRequest,
    GuardianVerificationService,
    VerificationError,
)

pytestmark = pytest.mark.unit


class _AdvancingClock:
    """Provide deterministic timestamps for test assertions."""

    def __init__(self, start: datetime) -> None:
        self._cursor = start

    def __call__(self) -> datetime:
        value = self._cursor
        self._cursor = value + timedelta(minutes=1)
        return value


@pytest.fixture()
def clock() -> _AdvancingClock:
    return _AdvancingClock(datetime(2025, 1, 1, 15, 0, tzinfo=timezone.utc))


@pytest.fixture()
def service(
    tmp_path: Path,
    clock: _AdvancingClock,
) -> GuardianVerificationService:
    return GuardianVerificationService(
        evidence_root=tmp_path / "guardian_consents",
        clock=clock,
        default_expiry=timedelta(hours=1),
    )


def _read_artifact(
    artifact: GuardianVerificationArtifact,
) -> Dict[str, Any]:
    return json.loads(artifact.artifact_path.read_text(encoding="utf-8"))


def test_start_verification_generates_token_and_expiry(
    service: GuardianVerificationService,
) -> None:
    tester_id = uuid4()

    request: GuardianVerificationRequest = service.start_verification(
        tester_id,
        channel="email",
        contact="guardian@example.com",
    )

    assert isinstance(request.request_id, UUID)
    assert request.tester_id == tester_id
    assert request.token
    assert request.expires_at > request.created_at


def test_record_approval_persists_hashed_artifact(
    service: GuardianVerificationService,
) -> None:
    request = service.start_verification(
        uuid4(),
        channel="sms",
        contact="guardian@example.com",
    )

    outcome = service.record_approval(
        request.request_id,
        guardian_name="Jordan Guardian",
        signature_payload="signed-payload",
        challenge_type="knowledge",
        challenge_response="blue",
        metadata={"ip": "203.0.113.5", "nested": {"code": "abc"}},
    )

    artifact = outcome.artifact
    assert isinstance(artifact, GuardianVerificationArtifact)
    assert artifact.received_at.tzinfo == timezone.utc
    assert artifact.artifact_path.exists()

    payload: Dict[str, Any] = _read_artifact(artifact)
    assert payload["guardian_name_sha256"] != "Jordan Guardian"
    assert payload["contact_sha256"] != "guardian@example.com"
    assert payload["signature_sha256"] != "signed-payload"
    assert payload["challenge_response_sha256"] != "blue"
    metadata = payload["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["ip"] != "203.0.113.5"
    nested = metadata["nested"]
    assert isinstance(nested, dict)
    assert nested["code"] != "abc"
    received_at = payload["received_at"]
    assert isinstance(received_at, str)
    assert received_at.endswith("Z") or received_at.endswith("+00:00")


def test_record_rejection_marks_status(
    service: GuardianVerificationService,
) -> None:
    request = service.start_verification(
        uuid4(),
        channel="email",
        contact="guardian@example.com",
    )

    outcome = service.record_rejection(
        request.request_id,
        reason="mismatched-id",
    )

    assert outcome.artifact is None
    assert request.status == "rejected:mismatched-id"


def test_record_approval_after_expiry_raises(
    service: GuardianVerificationService,
    clock: _AdvancingClock,
) -> None:
    request = service.start_verification(
        uuid4(),
        channel="email",
        contact="guardian@example.com",
        expires_in=timedelta(minutes=1),
    )
    clock()  # advance to expiry window
    clock()

    with pytest.raises(VerificationError):
        service.record_approval(
            request.request_id,
            guardian_name="Jordan",
            signature_payload="payload",
            challenge_type="sms",
            challenge_response="123456",
        )
    assert request.status == "expired"
