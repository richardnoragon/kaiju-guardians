"""Data models supporting beta tester enrollment flows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional
from uuid import UUID


class EnrollmentStatus(str, Enum):
    """Lifecycle states for beta tester enrollment."""

    INVITED = "invited"
    PENDING_CONSENT = "pending_consent"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    WITHDRAWN = "withdrawn"


class GuardianVerificationStatus(str, Enum):
    """Guardian verification outcomes for COPPA compliance."""

    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class AgeBand(str, Enum):
    """Age brackets derived from the age-gate workflow."""

    UNDER_13 = "under_13"
    THIRTEEN_TO_FIFTEEN = "13_15"
    SIXTEEN_PLUS = "16_plus"


class Region(str, Enum):
    """Regions tracked for localization targeting."""

    NORTH_AMERICA = "na"
    EUROPE = "eu"
    ASIA = "asia"
    LATIN_AMERICA = "latam"
    OCEANIA = "oceania"
    OTHER = "other"


ParticipationMilestones = Dict[str, datetime]


@dataclass(slots=True)
class BetaTesterRecord:
    """Aggregated state for a single beta tester."""

    tester_id: UUID
    enrollment_status: EnrollmentStatus
    age_band: AgeBand
    region: Region
    accessibility_needs: List[str] = field(default_factory=list)
    guardian_verification_status: GuardianVerificationStatus = (
        GuardianVerificationStatus.NOT_REQUIRED
    )
    guardian_verification_timestamp: Optional[datetime] = None
    consent_artifact_path: Optional[str] = None
    participation_milestones: ParticipationMilestones = field(default_factory=dict)

    def requires_guardian_consent(self) -> bool:
        """Return True when this tester must pass guardian verification."""

        return self.age_band == AgeBand.UNDER_13

    def mark_milestone(self, name: str, when: datetime) -> None:
        """Record a milestone timestamp for audit reporting."""

        self.participation_milestones[name] = _ensure_utc(when)

    def to_dict(self) -> Dict[str, object]:
        """Serialize the tester record for portal or diagnostics usage."""

        return {
            "tester_id": str(self.tester_id),
            "enrollment_status": self.enrollment_status.value,
            "age_band": self.age_band.value,
            "region": self.region.value,
            "accessibility_needs": list(self.accessibility_needs),
            "guardian_verification_status": (self.guardian_verification_status.value),
            "guardian_verification_timestamp": (
                _ensure_utc(self.guardian_verification_timestamp).isoformat()
                if self.guardian_verification_timestamp
                else None
            ),
            "consent_artifact_path": self.consent_artifact_path,
            "participation_milestones": {
                key: _ensure_utc(value).isoformat()
                for key, value in self.participation_milestones.items()
            },
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "BetaTesterRecord":
        """Build a tester record from serialized payloads."""

        tester_id = UUID(str(payload["tester_id"]))
        enrollment_status = EnrollmentStatus(str(payload["enrollment_status"]))
        age_band = AgeBand(str(payload["age_band"]))
        region = Region(str(payload["region"]))
        accessibility_needs = list(payload.get("accessibility_needs", []))
        guardian_status = GuardianVerificationStatus(
            str(payload.get("guardian_verification_status", "not_required"))
        )
        guardian_timestamp_raw = payload.get("guardian_verification_timestamp")
        guardian_timestamp = (
            _parse_datetime(str(guardian_timestamp_raw))
            if guardian_timestamp_raw
            else None
        )
        consent_artifact_path = payload.get("consent_artifact_path")
        milestones_raw = payload.get("participation_milestones", {})
        milestones: ParticipationMilestones = {
            key: _parse_datetime(str(value))
            for key, value in dict(milestones_raw).items()
        }
        record = cls(
            tester_id=tester_id,
            enrollment_status=enrollment_status,
            age_band=age_band,
            region=region,
            accessibility_needs=accessibility_needs,
            guardian_verification_status=guardian_status,
            guardian_verification_timestamp=guardian_timestamp,
            consent_artifact_path=(
                str(consent_artifact_path)
                if consent_artifact_path is not None
                else None
            ),
            participation_milestones=milestones,
        )
        return record

    def build_consent_payload(self) -> Dict[str, object]:
        """Return a consent snapshot payload aligned with readiness specs."""

        payload: Dict[str, object] = {
            "enrollment_status": self.enrollment_status.value,
            "guardian_status": self.guardian_verification_status.value,
            "requires_guardian_consent": self.requires_guardian_consent(),
            "updated_at": _ensure_utc(_utcnow()).isoformat(),
        }
        if self.consent_artifact_path:
            payload["consent_artifact_path"] = self.consent_artifact_path
        if self.guardian_verification_timestamp is not None:
            payload["guardian_verification_timestamp"] = _ensure_utc(
                self.guardian_verification_timestamp
            ).isoformat()
        return payload

    def __post_init__(self) -> None:
        self.accessibility_needs[:] = sorted(
            dict.fromkeys(name.strip() for name in self.accessibility_needs if name)
        )
        if self.guardian_verification_timestamp is not None:
            self.guardian_verification_timestamp = _ensure_utc(
                self.guardian_verification_timestamp
            )
        if self.guardian_verification_status != GuardianVerificationStatus.VERIFIED:
            self.guardian_verification_timestamp = None
            self.consent_artifact_path = None
        milestone_items = list(self.participation_milestones.items())
        self.participation_milestones.clear()
        for key, value in milestone_items:
            self.participation_milestones[key] = _ensure_utc(value)


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(
        value.replace("Z", "+00:00") if value.endswith("Z") else value
    )
    return _ensure_utc(parsed)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)
