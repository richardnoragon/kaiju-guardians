"""Enrollment workflows tying testers to guardian verification."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable, Dict, Iterable, Optional
from uuid import UUID, uuid4

from .consent.guardian_verification import (
    GuardianVerificationOutcome,
    GuardianVerificationRequest,
    GuardianVerificationService,
)
from .models import (
    AgeBand,
    BetaTesterRecord,
    EnrollmentStatus,
    GuardianVerificationStatus,
    Region,
)

RecordObserver = Callable[[BetaTesterRecord], object]


class EnrollmentError(RuntimeError):
    """Raised when an enrollment transition cannot be satisfied."""


@dataclass(slots=True)
class EnrollmentResult:
    """Return value for enrollment operations."""

    record: BetaTesterRecord
    guardian_request: Optional[GuardianVerificationRequest] = None


class EnrollmentService:
    """Manage tester enrollment states and consent flows."""

    def __init__(
        self,
        *,
        guardian_service: Optional[GuardianVerificationService] = None,
        clock: Callable[[], datetime] = datetime.utcnow,
        record_observers: Optional[Iterable[RecordObserver]] = None,
    ) -> None:
        self._records: Dict[UUID, BetaTesterRecord] = {}
        self._clock = clock
        self._guardian_service = guardian_service or GuardianVerificationService()
        self._record_observers = list(record_observers or ())

    def register_tester(
        self,
        *,
        birth_year: int,
        region: Region,
        accessibility_needs: Optional[Iterable[str]] = None,
        guardian_contact: Optional[str] = None,
        guardian_channel: str = "email",
        tester_id: Optional[UUID] = None,
        today: Optional[date] = None,
    ) -> EnrollmentResult:
        """Register a tester and initiate consent requirements when needed."""

        tester_uuid = tester_id or uuid4()
        record = BetaTesterRecord(
            tester_id=tester_uuid,
            enrollment_status=EnrollmentStatus.INVITED,
            age_band=self._determine_age_band(birth_year, today),
            region=region,
            accessibility_needs=list(accessibility_needs or ()),
        )
        self._records[tester_uuid] = record

        if record.requires_guardian_consent():
            if not guardian_contact:
                raise EnrollmentError(
                    "Guardian contact information required for COPPA flow"
                )
            self._set_enrollment_status(
                record,
                EnrollmentStatus.PENDING_CONSENT,
            )
            record.guardian_verification_status = GuardianVerificationStatus.PENDING
            request = self._guardian_service.start_verification(
                tester_id=record.tester_id,
                channel=guardian_channel,
                contact=guardian_contact,
            )
            self._notify_record_observers(record)
            return EnrollmentResult(record=record, guardian_request=request)

        self._activate_without_guardian(record)
        self._notify_record_observers(record)
        return EnrollmentResult(record=record)

    def complete_guardian_verification(
        self,
        tester_id: UUID,
        request_id: UUID,
        *,
        guardian_name: str,
        signature_payload: str,
        challenge_type: str,
        challenge_response: str,
        metadata: Optional[dict] = None,
    ) -> GuardianVerificationOutcome:
        """Resolve guardian verification and activate the tester."""

        record = self._get_record(tester_id)
        outcome = self._guardian_service.record_approval(
            request_id,
            guardian_name=guardian_name,
            signature_payload=signature_payload,
            challenge_type=challenge_type,
            challenge_response=challenge_response,
            metadata=metadata,
        )
        if not outcome.artifact:
            raise EnrollmentError("Approval did not produce evidence artifact")
        record.guardian_verification_status = GuardianVerificationStatus.VERIFIED
        record.guardian_verification_timestamp = outcome.artifact.received_at
        record.consent_artifact_path = str(outcome.artifact.artifact_path)
        self._set_enrollment_status(record, EnrollmentStatus.ACTIVE)
        self._notify_record_observers(record)
        return outcome

    def reject_guardian_verification(
        self,
        tester_id: UUID,
        request_id: UUID,
        *,
        reason: str,
    ) -> GuardianVerificationOutcome:
        """Record a guardian rejection and suspend enrollment."""

        record = self._get_record(tester_id)
        outcome = self._guardian_service.record_rejection(
            request_id,
            reason=reason,
        )
        record.guardian_verification_status = GuardianVerificationStatus.REJECTED
        self._set_enrollment_status(record, EnrollmentStatus.SUSPENDED)
        self._notify_record_observers(record)
        return outcome

    def withdraw_tester(self, tester_id: UUID) -> BetaTesterRecord:
        """Mark a tester as withdrawn and revoke active consent."""

        record = self._get_record(tester_id)
        self._set_enrollment_status(record, EnrollmentStatus.WITHDRAWN)
        record.guardian_verification_status = GuardianVerificationStatus.REJECTED
        self._notify_record_observers(record)
        return record

    def suspend_tester(self, tester_id: UUID) -> BetaTesterRecord:
        """Suspend a tester without altering consent evidence."""

        record = self._get_record(tester_id)
        self._set_enrollment_status(record, EnrollmentStatus.SUSPENDED)
        self._notify_record_observers(record)
        return record

    def get_record(self, tester_id: UUID) -> BetaTesterRecord:
        """Return the stored tester record."""

        return self._get_record(tester_id)

    def _activate_without_guardian(self, record: BetaTesterRecord) -> None:
        record.guardian_verification_status = GuardianVerificationStatus.NOT_REQUIRED
        self._set_enrollment_status(record, EnrollmentStatus.ACTIVE)

    def _determine_age_band(
        self,
        birth_year: int,
        today: Optional[date],
    ) -> AgeBand:
        reference = today or date.today()
        age = reference.year - birth_year
        if age < 0 or age > 120:
            raise EnrollmentError("Birth year appears invalid for age gate")
        if age < 13:
            return AgeBand.UNDER_13
        if age <= 15:
            return AgeBand.THIRTEEN_TO_FIFTEEN
        return AgeBand.SIXTEEN_PLUS

    def _set_enrollment_status(
        self,
        record: BetaTesterRecord,
        status: EnrollmentStatus,
    ) -> None:
        record.enrollment_status = status

    def _get_record(self, tester_id: UUID) -> BetaTesterRecord:
        if tester_id not in self._records:
            raise EnrollmentError("Tester is not registered")
        return self._records[tester_id]

    def expire_consent(self, tester_id: UUID) -> BetaTesterRecord:
        """Expire active consent and revert to pending state."""

        record = self._get_record(tester_id)
        if not record.requires_guardian_consent():
            raise EnrollmentError(
                "Cannot expire consent for age band without guardian flow"
            )
        record.guardian_verification_status = GuardianVerificationStatus.PENDING
        record.guardian_verification_timestamp = None
        record.consent_artifact_path = None
        self._set_enrollment_status(record, EnrollmentStatus.PENDING_CONSENT)
        self._notify_record_observers(record)
        return record

    def resume_with_new_request(
        self,
        tester_id: UUID,
        *,
        guardian_contact: str,
        guardian_channel: str = "email",
    ) -> GuardianVerificationRequest:
        """Generate a fresh guardian verification request for a tester."""

        record = self._get_record(tester_id)
        if not record.requires_guardian_consent():
            raise EnrollmentError("Tester does not require guardian consent")
        record.guardian_verification_status = GuardianVerificationStatus.PENDING
        self._set_enrollment_status(record, EnrollmentStatus.PENDING_CONSENT)
        self._notify_record_observers(record)
        return self._guardian_service.start_verification(
            tester_id=tester_id,
            channel=guardian_channel,
            contact=guardian_contact,
        )

    def add_record_observer(self, observer: RecordObserver) -> None:
        """Register a callback invoked whenever a tester record changes."""

        if observer not in self._record_observers:
            self._record_observers.append(observer)

    def _notify_record_observers(self, record: BetaTesterRecord) -> None:
        for observer in self._record_observers:
            observer(record)
