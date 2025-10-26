"""Data models supporting beta tester enrollment flows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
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

        self.participation_milestones[name] = when
