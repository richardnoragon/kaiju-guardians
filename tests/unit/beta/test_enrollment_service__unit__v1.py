"""Unit tests for enrollment service consent transitions."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from kaiju_guardians.beta import (
    ConsentRequiredError,
    ConsentStateRegistry,
    EnrollmentResult,
    EnrollmentService,
    EnrollmentStatus,
    Region,
)
from kaiju_guardians.beta.consent.guardian_verification import (
    GuardianVerificationService,
)
from kaiju_guardians.beta.enrollment_service import EnrollmentError
from kaiju_guardians.beta.models import GuardianVerificationStatus

pytestmark = pytest.mark.unit


class _AdvancingClock:
    """Return timestamps spaced apart for deterministic snapshots."""

    def __init__(self, start: datetime) -> None:
        self._cursor = start

    def __call__(self) -> datetime:
        current = self._cursor
        self._cursor = current + timedelta(minutes=5)
        return current


@pytest.fixture()
def registry() -> ConsentStateRegistry:
    return ConsentStateRegistry()


@pytest.fixture()
def clock() -> _AdvancingClock:
    return _AdvancingClock(datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc))


@pytest.fixture()
def guardian_service(
    tmp_path: Path,
    clock: _AdvancingClock,
) -> GuardianVerificationService:
    return GuardianVerificationService(
        evidence_root=tmp_path / "guardian_consents",
        clock=clock,
    )


@pytest.fixture()
def enrollment_service(
    guardian_service: GuardianVerificationService,
    registry: ConsentStateRegistry,
    clock: _AdvancingClock,
) -> EnrollmentService:
    def _observer(record) -> None:
        registry.update(record)

    service = EnrollmentService(
        guardian_service=guardian_service,
        clock=clock,
        record_observers=[_observer],
    )
    return service


def test_register_minor_without_guardian_contact_raises(
    enrollment_service: EnrollmentService,
) -> None:
    with pytest.raises(EnrollmentError):
        enrollment_service.register_tester(
            birth_year=2015,
            region=Region.NORTH_AMERICA,
            today=date(2025, 1, 1),
        )


def test_complete_guardian_flow_activates_and_updates_registry(
    enrollment_service: EnrollmentService,
    registry: ConsentStateRegistry,
) -> None:
    result: EnrollmentResult = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.EUROPE,
        guardian_contact="guardian@example.com",
        guardian_channel="email",
        today=date(2025, 1, 1),
    )
    request = result.guardian_request
    assert request is not None

    outcome = enrollment_service.complete_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=request.request_id,
        guardian_name="Alex Guardian",
        signature_payload="signed-payload",
        challenge_type="sms",
        challenge_response="123456",
        metadata={"ip": "203.0.113.42"},
    )
    assert outcome.artifact is not None

    snapshot = registry.require_active(result.record.tester_id)
    assert snapshot.enrollment_status is EnrollmentStatus.ACTIVE
    assert snapshot.guardian_status is GuardianVerificationStatus.VERIFIED
    assert snapshot.is_active is True
    assert "consent_artifact_path" in snapshot.consent_payload


def test_expire_consent_reverts_to_pending_state(
    enrollment_service: EnrollmentService,
    registry: ConsentStateRegistry,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.ASIA,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    request = result.guardian_request
    assert request is not None
    enrollment_service.complete_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=request.request_id,
        guardian_name="Guardian",
        signature_payload="payload",
        challenge_type="email",
        challenge_response="code",
    )

    updated = enrollment_service.expire_consent(result.record.tester_id)
    assert updated.enrollment_status is EnrollmentStatus.PENDING_CONSENT
    assert updated.guardian_verification_status is GuardianVerificationStatus.PENDING

    snapshot = registry.get_snapshot(result.record.tester_id)
    assert snapshot.is_active is False
    with pytest.raises(ConsentRequiredError):
        registry.require_active(result.record.tester_id)


def test_resume_with_new_request_sets_pending_status(
    enrollment_service: EnrollmentService,
    registry: ConsentStateRegistry,
) -> None:
    result = enrollment_service.register_tester(
        birth_year=2015,
        region=Region.OCEANIA,
        guardian_contact="guardian@example.com",
        today=date(2025, 1, 1),
    )
    original_request = result.guardian_request
    assert original_request is not None
    enrollment_service.reject_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=original_request.request_id,
        reason="id-mismatch",
    )

    new_request = enrollment_service.resume_with_new_request(
        tester_id=result.record.tester_id,
        guardian_contact="guardian2@example.com",
    )
    assert new_request.request_id != original_request.request_id

    snapshot = registry.get_snapshot(result.record.tester_id)
    assert snapshot.enrollment_status is EnrollmentStatus.PENDING_CONSENT
    assert snapshot.guardian_status is GuardianVerificationStatus.PENDING
    assert snapshot.is_active is False
