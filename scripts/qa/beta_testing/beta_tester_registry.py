#!/usr/bin/env python3
"""Beta Tester Registry System.

Manages beta tester registration, profiles, and panel coordination.
Supports COPPA compliance for underage testers with guardian verification.

Features:
- Tester profile management with demographics
- Accessibility needs tracking
- Guardian consent workflow for under-13 testers
- Geographic diversity tracking
- Incentive and reward management
- Status lifecycle tracking
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from uuid import UUID, uuid4

logger = logging.getLogger(__name__)


class TesterStatus(Enum):
    """Status lifecycle for beta testers."""

    PENDING_REGISTRATION = auto()  # Initial registration submitted
    PENDING_CONSENT = auto()  # Awaiting guardian consent (under-13)
    CONSENT_EXPIRED = auto()  # Guardian consent expired/revoked
    VERIFIED = auto()  # Fully verified, ready for testing
    ACTIVE = auto()  # Currently participating in testing
    INACTIVE = auto()  # Temporarily not participating
    COMPLETED = auto()  # Finished testing period
    REJECTED = auto()  # Registration rejected
    WITHDRAWN = auto()  # Voluntarily withdrew


class AgeGroup(Enum):
    """Age group classification for testers."""

    CHILD_8_12 = ("8-12", 50, "Primary audience")
    TEEN_13_15 = ("13-15", 30, "Secondary audience")
    ADULT_16_PLUS = ("16+", 20, "Parents/guardians and general")

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def target_percentage(self) -> int:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]

    @classmethod
    def from_age(cls, age: int) -> "AgeGroup":
        """Determine age group from numeric age."""
        if 8 <= age <= 12:
            return cls.CHILD_8_12
        elif 13 <= age <= 15:
            return cls.TEEN_13_15
        else:
            return cls.ADULT_16_PLUS

    @property
    def requires_guardian_consent(self) -> bool:
        """Check if this age group requires guardian consent (COPPA)."""
        return self == AgeGroup.CHILD_8_12


class AccessibilityNeed(Enum):
    """Accessibility needs categories for diverse testing."""

    VISUAL_IMPAIRMENT = ("visual", "Visual impairment (low vision, colorblindness)")
    HEARING_IMPAIRMENT = ("hearing", "Hearing impairment (deaf, hard of hearing)")
    MOTOR_IMPAIRMENT = ("motor", "Motor impairment (limited mobility, one-handed)")
    COGNITIVE_IMPAIRMENT = ("cognitive", "Cognitive needs (dyslexia, ADHD, autism)")
    VESTIBULAR_SENSITIVITY = ("vestibular", "Motion sensitivity (vestibular disorders)")
    NONE = ("none", "No specific accessibility needs")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


class GeographicRegion(Enum):
    """Geographic regions for diversity tracking."""

    NORTH_AMERICA = ("NA", "North America", ["US", "CA", "MX"])
    EUROPE = ("EU", "Europe", ["GB", "DE", "FR", "ES", "IT", "NL", "PL", "SE"])
    ASIA_PACIFIC = ("APAC", "Asia Pacific", ["JP", "KR", "AU", "NZ", "SG", "IN"])
    LATIN_AMERICA = ("LATAM", "Latin America", ["BR", "AR", "CL", "CO", "PE"])
    OTHER = ("OTHER", "Other regions", [])

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def name(self) -> str:
        return self.value[1]

    @property
    def countries(self) -> List[str]:
        return self.value[2]

    @classmethod
    def from_country_code(cls, country_code: str) -> "GeographicRegion":
        """Determine region from ISO country code."""
        code = country_code.upper()
        for region in cls:
            if code in region.countries:
                return region
        return cls.OTHER


class RecruitmentChannel(Enum):
    """Channels used for beta tester recruitment."""

    DISCORD = ("discord", "Discord community")
    TWITTER = ("twitter", "Twitter/X campaign")
    REDDIT = ("reddit", "Reddit communities")
    GAMING_FORUMS = ("forums", "Gaming forums")
    WORD_OF_MOUTH = ("referral", "Word of mouth/referral")
    WEBSITE = ("website", "Official website signup")
    NEWSLETTER = ("newsletter", "Newsletter subscription")
    INFLUENCER = ("influencer", "Influencer referral")
    OTHER = ("other", "Other channels")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


class IncentiveType(Enum):
    """Incentives offered to beta testers."""

    EARLY_ACCESS = ("early_access", "Early access to game")
    EXCLUSIVE_COSMETIC = ("cosmetic", "Exclusive in-game cosmetic")
    CREDITS = ("credits", "Credits in game")
    MERCHANDISE = ("merch", "Physical merchandise")
    GAME_KEY = ("key", "Free game key at launch")
    NONE = ("none", "No incentive")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


@dataclass
class GuardianConsent:
    """Guardian consent record for COPPA compliance."""

    consent_id: UUID = field(default_factory=uuid4)
    guardian_email: str = ""
    guardian_name: str = ""
    verification_token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    verification_method: str = ""  # "email", "phone", "micro_charge"
    verification_artifact_hash: str = ""  # Hash of verification evidence
    consent_timestamp: Optional[datetime] = None
    expiry_timestamp: Optional[datetime] = None  # 12 months from consent
    revocation_timestamp: Optional[datetime] = None
    status: str = "pending"  # pending, verified, expired, revoked

    def __post_init__(self) -> None:
        if self.consent_timestamp and not self.expiry_timestamp:
            self.expiry_timestamp = self.consent_timestamp + timedelta(days=365)

    @property
    def is_valid(self) -> bool:
        """Check if consent is currently valid."""
        if self.status != "verified":
            return False
        if self.revocation_timestamp:
            return False
        if self.expiry_timestamp and datetime.now(timezone.utc) > self.expiry_timestamp:
            return False
        return True

    def verify(
        self,
        verification_method: str,
        verification_evidence: bytes,
    ) -> None:
        """Mark consent as verified with evidence."""
        self.verification_method = verification_method
        self.verification_artifact_hash = hashlib.sha256(
            verification_evidence
        ).hexdigest()
        self.consent_timestamp = datetime.now(timezone.utc)
        self.expiry_timestamp = self.consent_timestamp + timedelta(days=365)
        self.status = "verified"

    def revoke(self) -> None:
        """Revoke guardian consent."""
        self.revocation_timestamp = datetime.now(timezone.utc)
        self.status = "revoked"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "consent_id": str(self.consent_id),
            "guardian_email": self.guardian_email,
            "guardian_name": self.guardian_name,
            "verification_method": self.verification_method,
            "verification_artifact_hash": self.verification_artifact_hash,
            "consent_timestamp": (
                self.consent_timestamp.isoformat() if self.consent_timestamp else None
            ),
            "expiry_timestamp": (
                self.expiry_timestamp.isoformat() if self.expiry_timestamp else None
            ),
            "revocation_timestamp": (
                self.revocation_timestamp.isoformat()
                if self.revocation_timestamp
                else None
            ),
            "status": self.status,
            "is_valid": self.is_valid,
        }


@dataclass
class BetaTester:
    """Beta tester profile with full demographic and tracking data."""

    tester_id: UUID = field(default_factory=uuid4)

    # Registration info
    email: str = ""
    username: str = ""
    display_name: str = ""
    registered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Demographics
    birth_year: int = 0
    age_group: AgeGroup = AgeGroup.ADULT_16_PLUS
    country_code: str = ""
    region: GeographicRegion = GeographicRegion.OTHER
    language: str = "en"

    # Gaming profile
    gaming_experience: str = "casual"  # none, casual, regular, hardcore
    preferred_platform: str = "pc"  # pc, console, mobile
    preferred_input: str = "keyboard_mouse"  # keyboard_mouse, controller, touch
    play_hours_per_week: int = 0

    # Accessibility
    accessibility_needs: List[AccessibilityNeed] = field(default_factory=list)
    accessibility_notes: str = ""

    # COPPA compliance
    guardian_consent: Optional[GuardianConsent] = None

    # Recruitment
    recruitment_channel: RecruitmentChannel = RecruitmentChannel.OTHER
    referral_code: str = ""

    # Incentives
    incentives_granted: List[IncentiveType] = field(default_factory=list)

    # Status
    status: TesterStatus = TesterStatus.PENDING_REGISTRATION
    status_history: List[Tuple[TesterStatus, datetime, str]] = field(
        default_factory=list
    )

    # Testing activity
    alpha_invited: bool = False
    alpha_participated: bool = False
    beta_phase: int = 0  # 0=not assigned, 1=wave1, 2=wave2, etc.
    feedback_count: int = 0
    bugs_reported: int = 0
    sessions_completed: int = 0
    last_active: Optional[datetime] = None

    # Privacy
    data_consent: bool = False
    marketing_consent: bool = False
    telemetry_consent: bool = False

    # Notes
    notes: str = ""
    tags: Set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        # Calculate age group from birth year
        if self.birth_year:
            current_year = datetime.now().year
            age = current_year - self.birth_year
            self.age_group = AgeGroup.from_age(age)

        # Determine region from country code
        if self.country_code:
            self.region = GeographicRegion.from_country_code(self.country_code)

        # Initialize guardian consent for under-13
        if self.age_group.requires_guardian_consent and not self.guardian_consent:
            self.guardian_consent = GuardianConsent()
            self.status = TesterStatus.PENDING_CONSENT

    @property
    def current_age(self) -> int:
        """Calculate current age from birth year."""
        if not self.birth_year:
            return 0
        return datetime.now().year - self.birth_year

    @property
    def requires_guardian_consent(self) -> bool:
        """Check if tester requires guardian consent."""
        return self.age_group.requires_guardian_consent

    @property
    def is_eligible_for_testing(self) -> bool:
        """Check if tester is eligible to participate."""
        if self.status not in [TesterStatus.VERIFIED, TesterStatus.ACTIVE]:
            return False
        if self.requires_guardian_consent:
            return self.guardian_consent is not None and self.guardian_consent.is_valid
        return self.data_consent

    def update_status(self, new_status: TesterStatus, reason: str = "") -> None:
        """Update tester status with history tracking."""
        old_status = self.status
        self.status = new_status
        self.status_history.append((old_status, datetime.now(timezone.utc), reason))
        logger.info(
            f"Tester {self.tester_id} status: {old_status.name} -> {new_status.name}"
        )

    def grant_incentive(self, incentive: IncentiveType) -> None:
        """Grant an incentive to the tester."""
        if incentive not in self.incentives_granted:
            self.incentives_granted.append(incentive)
            logger.info(f"Granted {incentive.code} to tester {self.tester_id}")

    def record_activity(self) -> None:
        """Record testing activity timestamp."""
        self.last_active = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tester_id": str(self.tester_id),
            "email": self.email,
            "username": self.username,
            "display_name": self.display_name,
            "registered_at": self.registered_at.isoformat(),
            "birth_year": self.birth_year,
            "current_age": self.current_age,
            "age_group": self.age_group.label,
            "country_code": self.country_code,
            "region": self.region.code,
            "language": self.language,
            "gaming_experience": self.gaming_experience,
            "preferred_platform": self.preferred_platform,
            "preferred_input": self.preferred_input,
            "play_hours_per_week": self.play_hours_per_week,
            "accessibility_needs": [n.code for n in self.accessibility_needs],
            "accessibility_notes": self.accessibility_notes,
            "guardian_consent": (
                self.guardian_consent.to_dict() if self.guardian_consent else None
            ),
            "recruitment_channel": self.recruitment_channel.code,
            "referral_code": self.referral_code,
            "incentives_granted": [i.code for i in self.incentives_granted],
            "status": self.status.name,
            "alpha_invited": self.alpha_invited,
            "alpha_participated": self.alpha_participated,
            "beta_phase": self.beta_phase,
            "feedback_count": self.feedback_count,
            "bugs_reported": self.bugs_reported,
            "sessions_completed": self.sessions_completed,
            "last_active": self.last_active.isoformat() if self.last_active else None,
            "data_consent": self.data_consent,
            "marketing_consent": self.marketing_consent,
            "telemetry_consent": self.telemetry_consent,
            "notes": self.notes,
            "tags": list(self.tags),
            "is_eligible_for_testing": self.is_eligible_for_testing,
            "requires_guardian_consent": self.requires_guardian_consent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BetaTester":
        """Create BetaTester from dictionary."""
        tester = cls(
            tester_id=UUID(data.get("tester_id", str(uuid4()))),
            email=data.get("email", ""),
            username=data.get("username", ""),
            display_name=data.get("display_name", ""),
            birth_year=data.get("birth_year", 0),
            country_code=data.get("country_code", ""),
            language=data.get("language", "en"),
            gaming_experience=data.get("gaming_experience", "casual"),
            preferred_platform=data.get("preferred_platform", "pc"),
            preferred_input=data.get("preferred_input", "keyboard_mouse"),
            play_hours_per_week=data.get("play_hours_per_week", 0),
            accessibility_notes=data.get("accessibility_notes", ""),
            referral_code=data.get("referral_code", ""),
            alpha_invited=data.get("alpha_invited", False),
            alpha_participated=data.get("alpha_participated", False),
            beta_phase=data.get("beta_phase", 0),
            feedback_count=data.get("feedback_count", 0),
            bugs_reported=data.get("bugs_reported", 0),
            sessions_completed=data.get("sessions_completed", 0),
            data_consent=data.get("data_consent", False),
            marketing_consent=data.get("marketing_consent", False),
            telemetry_consent=data.get("telemetry_consent", False),
            notes=data.get("notes", ""),
            tags=set(data.get("tags", [])),
        )

        # Parse accessibility needs
        for need_code in data.get("accessibility_needs", []):
            for need in AccessibilityNeed:
                if need.code == need_code:
                    tester.accessibility_needs.append(need)
                    break

        # Parse recruitment channel
        channel_code = data.get("recruitment_channel", "other")
        for channel in RecruitmentChannel:
            if channel.code == channel_code:
                tester.recruitment_channel = channel
                break

        # Parse status
        status_name = data.get("status", "PENDING_REGISTRATION")
        for status in TesterStatus:
            if status.name == status_name:
                tester.status = status
                break

        # Parse incentives
        for incentive_code in data.get("incentives_granted", []):
            for incentive in IncentiveType:
                if incentive.code == incentive_code:
                    tester.incentives_granted.append(incentive)
                    break

        return tester


class BetaTesterRegistry:
    """Central registry for managing beta testers."""

    TARGET_TOTAL: int = 100
    TARGET_DEMOGRAPHICS: Dict[str, int] = {
        "ages_8_12": 50,  # 50% primary audience
        "ages_13_15": 30,  # 30% secondary audience
        "adults": 20,  # 20% parents/guardians
        "accessibility_needs": 25,  # 25% with accessibility needs
    }

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        on_registration: Optional[Callable[[BetaTester], None]] = None,
        on_status_change: Optional[
            Callable[[BetaTester, TesterStatus, TesterStatus], None]
        ] = None,
    ):
        self.data_dir = data_dir or Path("reports/ux/beta_testing")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._testers: Dict[UUID, BetaTester] = {}
        self._email_index: Dict[str, UUID] = {}
        self._username_index: Dict[str, UUID] = {}

        self._on_registration = on_registration
        self._on_status_change = on_status_change

        self._load_testers()

    def _load_testers(self) -> None:
        """Load testers from persistent storage."""
        testers_file = self.data_dir / "testers.json"
        if testers_file.exists():
            try:
                data = json.loads(testers_file.read_text(encoding="utf-8"))
                for tester_data in data.get("testers", []):
                    tester = BetaTester.from_dict(tester_data)
                    self._testers[tester.tester_id] = tester
                    if tester.email:
                        self._email_index[tester.email.lower()] = tester.tester_id
                    if tester.username:
                        self._username_index[tester.username.lower()] = tester.tester_id
                logger.info(f"Loaded {len(self._testers)} testers from storage")
            except Exception as e:
                logger.error(f"Error loading testers: {e}")

    def _save_testers(self) -> None:
        """Save testers to persistent storage."""
        testers_file = self.data_dir / "testers.json"
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "testers": [t.to_dict() for t in self._testers.values()],
        }
        testers_file.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

    def register(
        self,
        email: str,
        username: str,
        birth_year: int,
        country_code: str,
        **kwargs: Any,
    ) -> Tuple[BetaTester, List[str]]:
        """
        Register a new beta tester.

        Returns:
            Tuple of (BetaTester, list of validation warnings)
        """
        warnings = []

        # Validate email format
        email = email.strip().lower()
        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", email):
            raise ValueError(f"Invalid email format: {email}")

        # Check for duplicates
        if email in self._email_index:
            raise ValueError(f"Email already registered: {email}")

        username = username.strip().lower()
        if username in self._username_index:
            raise ValueError(f"Username already taken: {username}")

        # Validate age
        current_year = datetime.now().year
        age = current_year - birth_year
        if age < 8:
            raise ValueError("Testers must be at least 8 years old")
        if age > 100:
            warnings.append("Unusually high age detected, please verify birth year")

        # Create tester
        tester = BetaTester(
            email=email,
            username=username,
            birth_year=birth_year,
            country_code=country_code.upper(),
            **kwargs,
        )

        # Check demographics quotas
        quota_status = self._check_quota_status(tester)
        if quota_status:
            warnings.append(quota_status)

        # Store tester
        self._testers[tester.tester_id] = tester
        self._email_index[email] = tester.tester_id
        self._username_index[username] = tester.tester_id

        # Set initial status based on age
        if tester.requires_guardian_consent:
            tester.update_status(
                TesterStatus.PENDING_CONSENT, "Awaiting guardian consent"
            )
        else:
            tester.update_status(
                TesterStatus.PENDING_REGISTRATION, "Registration submitted"
            )

        self._save_testers()

        if self._on_registration:
            self._on_registration(tester)

        logger.info(f"Registered new tester: {tester.tester_id} ({email})")
        return tester, warnings

    def _check_quota_status(self, tester: BetaTester) -> Optional[str]:
        """Check if demographic quotas are being met."""
        current = self.get_demographics_summary()

        if tester.age_group == AgeGroup.CHILD_8_12:
            if (
                current["age_groups"].get("8-12", 0)
                >= self.TARGET_DEMOGRAPHICS["ages_8_12"]
            ):
                return "Primary audience (8-12) quota reached"
        elif tester.age_group == AgeGroup.TEEN_13_15:
            if (
                current["age_groups"].get("13-15", 0)
                >= self.TARGET_DEMOGRAPHICS["ages_13_15"]
            ):
                return "Secondary audience (13-15) quota reached"

        return None

    def get_tester(self, tester_id: UUID) -> Optional[BetaTester]:
        """Get tester by ID."""
        return self._testers.get(tester_id)

    def get_tester_by_email(self, email: str) -> Optional[BetaTester]:
        """Get tester by email."""
        tester_id = self._email_index.get(email.strip().lower())
        return self._testers.get(tester_id) if tester_id else None

    def get_tester_by_username(self, username: str) -> Optional[BetaTester]:
        """Get tester by username."""
        tester_id = self._username_index.get(username.strip().lower())
        return self._testers.get(tester_id) if tester_id else None

    def update_status(
        self,
        tester_id: UUID,
        new_status: TesterStatus,
        reason: str = "",
    ) -> Optional[BetaTester]:
        """Update tester status."""
        tester = self._testers.get(tester_id)
        if not tester:
            return None

        old_status = tester.status
        tester.update_status(new_status, reason)
        self._save_testers()

        if self._on_status_change:
            self._on_status_change(tester, old_status, new_status)

        return tester

    def verify_guardian_consent(
        self,
        tester_id: UUID,
        guardian_email: str,
        guardian_name: str,
        verification_method: str,
        verification_evidence: bytes,
    ) -> bool:
        """Verify guardian consent for under-13 tester."""
        tester = self._testers.get(tester_id)
        if not tester or not tester.guardian_consent:
            return False

        tester.guardian_consent.guardian_email = guardian_email
        tester.guardian_consent.guardian_name = guardian_name
        tester.guardian_consent.verify(verification_method, verification_evidence)

        tester.update_status(TesterStatus.VERIFIED, "Guardian consent verified")
        self._save_testers()

        logger.info(f"Guardian consent verified for tester {tester_id}")
        return True

    def revoke_guardian_consent(self, tester_id: UUID, reason: str = "") -> bool:
        """Revoke guardian consent."""
        tester = self._testers.get(tester_id)
        if not tester or not tester.guardian_consent:
            return False

        tester.guardian_consent.revoke()
        tester.update_status(
            TesterStatus.CONSENT_EXPIRED, reason or "Guardian consent revoked"
        )
        self._save_testers()

        logger.info(f"Guardian consent revoked for tester {tester_id}")
        return True

    def get_all_testers(self) -> List[BetaTester]:
        """Get all registered testers."""
        return list(self._testers.values())

    def get_testers_by_status(self, status: TesterStatus) -> List[BetaTester]:
        """Get testers with specific status."""
        return [t for t in self._testers.values() if t.status == status]

    def get_eligible_testers(self) -> List[BetaTester]:
        """Get testers eligible for testing."""
        return [t for t in self._testers.values() if t.is_eligible_for_testing]

    def get_testers_for_alpha(self, count: int = 20) -> List[BetaTester]:
        """
        Select testers for closed alpha testing.

        Prioritizes diverse demographics and accessibility testers.
        """
        eligible = self.get_eligible_testers()

        # Score testers based on diversity value
        scored = []
        for tester in eligible:
            if tester.alpha_invited:
                continue  # Skip already invited

            score = 0

            # Prioritize accessibility testers (25% target)
            if (
                tester.accessibility_needs
                and AccessibilityNeed.NONE not in tester.accessibility_needs
            ):
                score += 30

            # Prioritize underrepresented age groups
            demographics = self.get_demographics_summary()
            age_counts = demographics["age_groups"]
            if tester.age_group == AgeGroup.CHILD_8_12:
                score += 20 if age_counts.get("8-12", 0) < 10 else 10
            elif tester.age_group == AgeGroup.TEEN_13_15:
                score += 15 if age_counts.get("13-15", 0) < 6 else 5

            # Prioritize geographic diversity
            region_counts = demographics["regions"]
            if region_counts.get(tester.region.code, 0) < 5:
                score += 15

            # Add some randomness
            import random

            score += random.randint(0, 10)

            scored.append((score, tester))

        # Sort by score and select top N
        scored.sort(key=lambda x: x[0], reverse=True)
        selected = [t for _, t in scored[:count]]

        # Mark as invited
        for tester in selected:
            tester.alpha_invited = True

        self._save_testers()
        return selected

    def get_demographics_summary(self) -> Dict[str, Any]:
        """Get summary of tester demographics."""
        age_groups: Dict[str, int] = {}
        regions: Dict[str, int] = {}
        accessibility: Dict[str, int] = {}
        channels: Dict[str, int] = {}
        statuses: Dict[str, int] = {}

        total = len(self._testers)
        eligible = 0

        for tester in self._testers.values():
            # Age groups
            label = tester.age_group.label
            age_groups[label] = age_groups.get(label, 0) + 1

            # Regions
            code = tester.region.code
            regions[code] = regions.get(code, 0) + 1

            # Accessibility
            if tester.accessibility_needs:
                for need in tester.accessibility_needs:
                    accessibility[need.code] = accessibility.get(need.code, 0) + 1

            # Recruitment channels
            ch_code = tester.recruitment_channel.code
            channels[ch_code] = channels.get(ch_code, 0) + 1

            # Status
            statuses[tester.status.name] = statuses.get(tester.status.name, 0) + 1

            # Eligible count
            if tester.is_eligible_for_testing:
                eligible += 1

        return {
            "total_registered": total,
            "total_eligible": eligible,
            "target": self.TARGET_TOTAL,
            "completion_percentage": (
                (total / self.TARGET_TOTAL) * 100 if self.TARGET_TOTAL > 0 else 0
            ),
            "age_groups": age_groups,
            "regions": regions,
            "accessibility_needs": accessibility,
            "recruitment_channels": channels,
            "statuses": statuses,
            "target_demographics": self.TARGET_DEMOGRAPHICS,
        }

    def generate_panel_report(
        self, output_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive beta testing panel report."""
        demographics = self.get_demographics_summary()

        # Calculate target achievement
        target_achievement = {}
        total = demographics["total_registered"]

        if total > 0:
            age_groups = demographics["age_groups"]
            target_achievement["ages_8_12"] = {
                "current": age_groups.get("8-12", 0),
                "target": self.TARGET_DEMOGRAPHICS["ages_8_12"],
                "percentage": (
                    age_groups.get("8-12", 0)
                    / max(1, self.TARGET_DEMOGRAPHICS["ages_8_12"])
                )
                * 100,
            }
            target_achievement["ages_13_15"] = {
                "current": age_groups.get("13-15", 0),
                "target": self.TARGET_DEMOGRAPHICS["ages_13_15"],
                "percentage": (
                    age_groups.get("13-15", 0)
                    / max(1, self.TARGET_DEMOGRAPHICS["ages_13_15"])
                )
                * 100,
            }

            # Accessibility target
            accessibility_count = len(
                [
                    t
                    for t in self._testers.values()
                    if t.accessibility_needs
                    and AccessibilityNeed.NONE not in t.accessibility_needs
                ]
            )
            target_achievement["accessibility"] = {
                "current": accessibility_count,
                "target": self.TARGET_DEMOGRAPHICS["accessibility_needs"],
                "percentage": (
                    accessibility_count
                    / max(1, self.TARGET_DEMOGRAPHICS["accessibility_needs"])
                )
                * 100,
            }

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": demographics,
            "target_achievement": target_achievement,
            "testers": [t.to_dict() for t in self._testers.values()],
            "eligible_for_alpha": [t.to_dict() for t in self.get_eligible_testers()],
            "pending_guardian_consent": [
                t.to_dict()
                for t in self.get_testers_by_status(TesterStatus.PENDING_CONSENT)
            ],
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report


# Factory functions for common scenarios
def create_sample_testers(
    registry: BetaTesterRegistry, count: int = 20
) -> List[BetaTester]:
    """Create sample testers for testing/demonstration."""
    import random

    sample_data = [
        # Primary audience (8-12) - 50%
        {"birth_year": 2015, "country_code": "US", "gaming_experience": "casual"},
        {"birth_year": 2014, "country_code": "CA", "gaming_experience": "regular"},
        {"birth_year": 2016, "country_code": "GB", "gaming_experience": "casual"},
        {"birth_year": 2013, "country_code": "DE", "gaming_experience": "regular"},
        {"birth_year": 2015, "country_code": "JP", "gaming_experience": "casual"},
        {"birth_year": 2014, "country_code": "AU", "gaming_experience": "casual"},
        {"birth_year": 2016, "country_code": "BR", "gaming_experience": "none"},
        {"birth_year": 2013, "country_code": "FR", "gaming_experience": "regular"},
        {"birth_year": 2015, "country_code": "KR", "gaming_experience": "hardcore"},
        {"birth_year": 2014, "country_code": "MX", "gaming_experience": "casual"},
        # Secondary audience (13-15) - 30%
        {"birth_year": 2011, "country_code": "US", "gaming_experience": "regular"},
        {"birth_year": 2010, "country_code": "GB", "gaming_experience": "hardcore"},
        {"birth_year": 2012, "country_code": "DE", "gaming_experience": "regular"},
        {"birth_year": 2011, "country_code": "JP", "gaming_experience": "casual"},
        {"birth_year": 2010, "country_code": "CA", "gaming_experience": "regular"},
        {"birth_year": 2012, "country_code": "AU", "gaming_experience": "casual"},
        # Adults (16+) - 20%
        {"birth_year": 1985, "country_code": "US", "gaming_experience": "casual"},
        {"birth_year": 1990, "country_code": "GB", "gaming_experience": "regular"},
        {"birth_year": 1988, "country_code": "DE", "gaming_experience": "none"},
        {"birth_year": 1995, "country_code": "CA", "gaming_experience": "regular"},
    ]

    accessibility_options = [
        [],
        [AccessibilityNeed.VISUAL_IMPAIRMENT],
        [AccessibilityNeed.HEARING_IMPAIRMENT],
        [AccessibilityNeed.MOTOR_IMPAIRMENT],
        [AccessibilityNeed.COGNITIVE_IMPAIRMENT],
        [AccessibilityNeed.VESTIBULAR_SENSITIVITY],
    ]

    channels = list(RecruitmentChannel)
    testers = []

    for i in range(min(count, len(sample_data))):
        data = sample_data[i]
        username = f"tester_{i+1:03d}"
        email = f"{username}@example.com"

        # Assign accessibility needs (25% should have needs)
        needs = random.choice(accessibility_options) if random.random() < 0.25 else []

        try:
            tester, _ = registry.register(
                email=email,
                username=username,
                birth_year=data["birth_year"],
                country_code=data["country_code"],
                display_name=f"Test User {i+1}",
                gaming_experience=data["gaming_experience"],
                accessibility_needs=needs,
                recruitment_channel=random.choice(channels),
                data_consent=True,
                telemetry_consent=True,
            )

            # Auto-verify adults and teens for demo purposes
            if not tester.requires_guardian_consent:
                registry.update_status(
                    tester.tester_id, TesterStatus.VERIFIED, "Auto-verified for demo"
                )

            testers.append(tester)
        except ValueError as e:
            logger.warning(f"Could not create sample tester: {e}")

    return testers
