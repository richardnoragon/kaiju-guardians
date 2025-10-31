"""Unit tests for beta enrollment workflows."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from typing import List
from uuid import uuid4

import pytest

from kaiju_guardians.beta.consent.guardian_verification import (
    GuardianVerificationOutcome,
    GuardianVerificationService,
)
from kaiju_guardians.beta.enrollment_service import (
    EnrollmentError,
    EnrollmentResult,
    EnrollmentService,
)
from kaiju_guardians.beta.models import (
    AgeBand,
    BetaTesterRecord,
    EnrollmentStatus,
    GuardianVerificationStatus,
    Region,
)

pytestmark = pytest.mark.unit


class _AdvancingClock:
    """Deterministic clock returning increasing timestamps."""

    def __init__(self, start: datetime) -> None:
        self._current = start

    def __call__(self) -> datetime:  # pragma: no cover - trivial
        value = self._current
        self._current = value + timedelta(minutes=5)
        return value


@pytest.fixture()
def evidence_root(tmp_path: Path) -> Path:
    return tmp_path / "guardian_consents"


@pytest.fixture()
def clock() -> _AdvancingClock:
    return _AdvancingClock(datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc))


@pytest.fixture()
def guardian_service(
    evidence_root: Path,
    clock: _AdvancingClock,
) -> GuardianVerificationService:
    return GuardianVerificationService(
        evidence_root=evidence_root,
        clock=clock,
    )


@pytest.fixture()
def enrollment_service(
    guardian_service: GuardianVerificationService,
    clock: _AdvancingClock,
) -> EnrollmentService:
    observers: List[BetaTesterRecord] = []

    def _observer(record: BetaTesterRecord) -> None:
        observers.append(record)

    service = EnrollmentService(
        guardian_service=guardian_service,
        clock=clock,
        record_observers=[_observer],
    )
    setattr(service, "_test_observers", observers)
    return service


def _observers(service: EnrollmentService) -> List[BetaTesterRecord]:
    return getattr(service, "_test_observers")


def test_register_minor_triggers_guardian_flow(
    enrollment_service: EnrollmentService,
    evidence_root: Path,
) -> None:
    today = date(2025, 1, 1)
    result: EnrollmentResult = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.NORTH_AMERICA,
        guardian_contact="guardian@example.com",
        guardian_channel="email",
        today=today,
    )

    record = result.record
    assert result.guardian_request is not None
    assert record.enrollment_status == EnrollmentStatus.PENDING_CONSENT
    assert record.guardian_verification_status == GuardianVerificationStatus.PENDING
    assert record.age_band == AgeBand.UNDER_13
    assert len(_observers(enrollment_service)) == 1, "observer should fire once"


def test_complete_guardian_verification_activates_tester(
    enrollment_service: EnrollmentService,
    guardian_service: GuardianVerificationService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.EUROPE,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    request = result.guardian_request
    assert request is not None

    outcome: GuardianVerificationOutcome = (
        enrollment_service.complete_guardian_verification(
            tester_id=result.record.tester_id,
            request_id=request.request_id,
            guardian_name="Alex Guardian",
            signature_payload="signed-payload",
            challenge_type="knowledge",
            challenge_response="favorite color blue",
            metadata={"ip": "203.0.113.42"},
        )
    )

    assert outcome.artifact is not None
    artifact = outcome.artifact
    assert artifact.artifact_path.exists()
    stored = artifact.artifact_path.read_text(encoding="utf-8")
    assert "signed-payload" not in stored
    assert "challenge_response_sha256" in stored
    assert "guardian@example.com" not in stored
    assert "Alex Guardian" not in stored

    payload = json.loads(stored)
    assert (
        payload["guardian_name_sha256"]
        == sha256("Alex Guardian".encode("utf-8")).hexdigest()
    )
    assert (
        payload["contact_sha256"]
        == sha256("guardian@example.com".encode("utf-8")).hexdigest()
    )
    assert (
        payload["metadata"]["ip"] == sha256("203.0.113.42".encode("utf-8")).hexdigest()
    )
    assert artifact.received_at.tzinfo is not None

    final = enrollment_service.get_record(result.record.tester_id)
    assert final.enrollment_status == EnrollmentStatus.ACTIVE
    assert final.guardian_verification_status == GuardianVerificationStatus.VERIFIED
    assert final.consent_artifact_path == str(artifact.artifact_path)
    assert final.guardian_verification_timestamp is not None
    assert len(_observers(enrollment_service)) >= 2


def test_reject_guardian_verification_suspends_tester(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.ASIA,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    request = result.guardian_request
    assert request is not None

    enrollment_service.reject_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=request.request_id,
        reason="id-mismatch",
    )

    record = enrollment_service.get_record(result.record.tester_id)
    assert record.enrollment_status == EnrollmentStatus.SUSPENDED
    assert record.guardian_verification_status == GuardianVerificationStatus.REJECTED


def test_beta_tester_record_consent_payload_includes_required_fields() -> None:
    tester_id = uuid4()
    timestamp = datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc)
    record = BetaTesterRecord(
        tester_id=tester_id,
        enrollment_status=EnrollmentStatus.ACTIVE,
        age_band=AgeBand.SIXTEEN_PLUS,
        region=Region.NORTH_AMERICA,
        accessibility_needs=["large_text"],
        guardian_verification_status=GuardianVerificationStatus.VERIFIED,
        guardian_verification_timestamp=timestamp,
        consent_artifact_path="reports/ux/uploads/coppa/sample.json",
    )

    payload = record.build_consent_payload()

    assert payload["enrollment_status"] == EnrollmentStatus.ACTIVE.value
    assert payload["guardian_status"] == GuardianVerificationStatus.VERIFIED.value
    assert payload["requires_guardian_consent"] is False
    assert payload["consent_artifact_path"] == "reports/ux/uploads/coppa/sample.json"
    assert "updated_at" in payload


def test_resume_with_new_request_requires_guardian(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.OCEANIA,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    tester_id = result.record.tester_id
    original_request = result.guardian_request
    assert original_request is not None
    enrollment_service.reject_guardian_verification(
        tester_id=tester_id,
        request_id=original_request.request_id,
        reason="retry",
    )

    new_request = enrollment_service.resume_with_new_request(
        tester_id=tester_id,
        guardian_contact="guardian2@example.com",
    )
    assert new_request.tester_id == tester_id
    assert new_request.request_id != original_request.request_id


def test_expire_consent_for_non_minor_raises(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2000,
        region=Region.NORTH_AMERICA,
        today=date(2025, 1, 1),
    )
    with pytest.raises(EnrollmentError):
        enrollment_service.expire_consent(result.record.tester_id)


def test_withdraw_tester_marks_withdrawn(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.NORTH_AMERICA,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    tester_id = result.record.tester_id
    enrollment_service.withdraw_tester(tester_id)
    record = enrollment_service.get_record(tester_id)
    assert record.enrollment_status == EnrollmentStatus.WITHDRAWN
    assert record.guardian_verification_status == GuardianVerificationStatus.REJECTED


def test_register_without_guardian_contact_raises(
    enrollment_service: EnrollmentService,
) -> None:
    with pytest.raises(EnrollmentError):
        enrollment_service.register_tester(
            birth_year=2015,
            region=Region.NORTH_AMERICA,
            today=date(2025, 1, 1),
        )


def test_register_sixteen_plus_auto_activates(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=1999,
        region=Region.EUROPE,
        today=date(2025, 1, 1),
    )
    record = result.record
    assert record.enrollment_status == EnrollmentStatus.ACTIVE
    assert (
        record.guardian_verification_status == GuardianVerificationStatus.NOT_REQUIRED
    )
    assert result.guardian_request is None
    assert record.age_band == AgeBand.SIXTEEN_PLUS


def test_register_invalid_birth_year(
    enrollment_service: EnrollmentService,
) -> None:
    with pytest.raises(EnrollmentError):
        enrollment_service.register_tester(
            birth_year=1880,
            region=Region.EUROPE,
            today=date(2025, 1, 1),
        )


def test_resume_without_guardian_requirement(
    enrollment_service: EnrollmentService,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2000,
        region=Region.NORTH_AMERICA,
        today=date(2025, 1, 1),
    )
    with pytest.raises(EnrollmentError):
        enrollment_service.resume_with_new_request(
            tester_id=result.record.tester_id,
            guardian_contact="guardian@example.com",
        )


def test_get_record_missing_tester(
    enrollment_service: EnrollmentService,
) -> None:
    with pytest.raises(EnrollmentError):
        enrollment_service.get_record(uuid4())
