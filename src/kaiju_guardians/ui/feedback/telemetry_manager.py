"""
Telemetry Manager - Opt-in Anonymized UX Metrics Collection

Provides GDPR/CCPA compliant telemetry collection:
- Explicit consent required for data collection
- Anonymized player identifiers (hashed)
- Session-based metrics
- Event-driven architecture
- Local storage with optional sync

Privacy-first design with data minimization principles.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)

DEFAULT_BATCH_SIZE = 50
DEFAULT_SYNC_INTERVAL_SECONDS = 300  # 5 minutes
DEFAULT_RETENTION_DAYS = 30


class ConsentStatus(str, Enum):
    """User consent status for telemetry."""

    NOT_ASKED = "not_asked"
    GRANTED = "granted"
    DENIED = "denied"
    REVOKED = "revoked"
    EXPIRED = "expired"  # Consent needs renewal


class TelemetryCategory(str, Enum):
    """Categories of telemetry events."""

    NAVIGATION = "navigation"  # Menu/screen navigation
    INTERACTION = "interaction"  # Button clicks, UI interactions
    GAMEPLAY = "gameplay"  # Gameplay events (level, combat, etc.)
    PERFORMANCE = "performance"  # FPS, load times, etc.
    ACCESSIBILITY = "accessibility"  # A11y feature usage
    ERROR = "error"  # Errors and crashes
    SESSION = "session"  # Session start/end
    FEEDBACK = "feedback"  # Feedback-related events


class PrivacyLevel(str, Enum):
    """Level of data privacy/anonymization."""

    ANONYMOUS = "anonymous"  # Fully anonymized, no user linkage
    PSEUDONYMOUS = "pseudonymous"  # Hashed identifiers
    IDENTIFIED = "identified"  # Direct user identification (requires explicit consent)


@dataclass(slots=True)
class TelemetryConsent:
    """User consent record for telemetry collection."""

    consent_id: UUID
    tester_id: UUID  # Anonymized
    status: ConsentStatus
    categories_granted: Set[TelemetryCategory]
    privacy_level: PrivacyLevel
    granted_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    ip_country: Optional[str] = None  # For regional compliance
    consent_version: str = "1.0"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "consent_id": str(self.consent_id),
            "tester_id": str(self.tester_id),
            "status": self.status.value,
            "categories_granted": [c.value for c in self.categories_granted],
            "privacy_level": self.privacy_level.value,
            "granted_at": self.granted_at.isoformat() if self.granted_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "ip_country": self.ip_country,
            "consent_version": self.consent_version,
        }

    def is_valid(self) -> bool:
        """Check if consent is currently valid."""
        if self.status != ConsentStatus.GRANTED:
            return False
        if self.expires_at and datetime.now(timezone.utc) > self.expires_at:
            return False
        return True

    def is_category_granted(self, category: TelemetryCategory) -> bool:
        """Check if a specific category is granted."""
        return self.is_valid() and category in self.categories_granted


@dataclass(slots=True)
class TelemetryEvent:
    """Single telemetry event record."""

    event_id: UUID
    session_id: UUID
    anonymous_id: str  # Hashed identifier
    category: TelemetryCategory
    event_name: str
    event_data: Dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    privacy_level: PrivacyLevel = PrivacyLevel.ANONYMOUS
    synced: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "event_id": str(self.event_id),
            "session_id": str(self.session_id),
            "anonymous_id": self.anonymous_id,
            "category": self.category.value,
            "event_name": self.event_name,
            "event_data": self.event_data,
            "timestamp": self.timestamp.isoformat(),
            "privacy_level": self.privacy_level.value,
            "synced": self.synced,
        }


@dataclass(slots=True)
class SessionMetrics:
    """Aggregated session metrics."""

    session_id: UUID
    anonymous_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    event_count: int = 0
    screen_visits: Dict[str, int] = field(default_factory=dict)
    feature_usage: Dict[str, int] = field(default_factory=dict)
    accessibility_features: Set[str] = field(default_factory=set)
    performance_samples: List[float] = field(default_factory=list)  # FPS samples
    error_count: int = 0
    feedback_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "session_id": str(self.session_id),
            "anonymous_id": self.anonymous_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": round(self.duration_seconds, 2),
            "event_count": self.event_count,
            "screen_visits": self.screen_visits,
            "feature_usage": self.feature_usage,
            "accessibility_features": list(self.accessibility_features),
            "performance_samples": [
                round(s, 1) for s in self.performance_samples[-100:]
            ],
            "error_count": self.error_count,
            "feedback_count": self.feedback_count,
        }


@dataclass(slots=True)
class TelemetryConfig:
    """Configuration for telemetry collection."""

    enabled: bool = False  # Default off until consent
    batch_size: int = DEFAULT_BATCH_SIZE
    sync_interval_seconds: float = DEFAULT_SYNC_INTERVAL_SECONDS
    retention_days: int = DEFAULT_RETENTION_DAYS
    anonymize_identifiers: bool = True
    collect_performance: bool = True
    collect_navigation: bool = True
    collect_gameplay: bool = True
    collect_accessibility: bool = True
    collect_errors: bool = True
    sample_rate: float = 1.0  # 0.0-1.0, for high-volume events
    max_events_per_session: int = 10000
    storage_path: Optional[Path] = None


class TelemetryManager:
    """
    Manages opt-in telemetry collection with privacy controls.

    Features:
    - Explicit consent management (GDPR/CCPA compliant)
    - Anonymized/pseudonymized identifiers
    - Category-based event collection
    - Session metrics aggregation
    - Local storage with optional cloud sync
    - Data retention policies
    - Event callbacks for integration
    """

    def __init__(
        self,
        config: Optional[TelemetryConfig] = None,
        storage_path: Optional[Path | str] = None,
    ) -> None:
        self._config = config or TelemetryConfig()

        if storage_path:
            self._storage_path = Path(storage_path)
        elif self._config.storage_path:
            self._storage_path = self._config.storage_path
        else:
            self._storage_path = Path("data/telemetry")

        self._storage_path.mkdir(parents=True, exist_ok=True)

        # Session state
        self._session_id = uuid4()
        self._session_start = datetime.now(timezone.utc)
        self._anonymous_id: Optional[str] = None
        self._consent: Optional[TelemetryConsent] = None

        # Event storage
        self._events: List[TelemetryEvent] = []
        self._session_metrics: Optional[SessionMetrics] = None
        self._last_sync: Optional[datetime] = None

        # Callbacks
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._consent_callbacks: List[Callable[[TelemetryConsent], None]] = []

        # Load existing consent
        self._load_consent()

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for telemetry events."""
        self._event_callbacks.append(callback)

    def register_consent_callback(
        self,
        callback: Callable[[TelemetryConsent], None],
    ) -> None:
        """Register a callback for consent changes."""
        self._consent_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def _emit_consent_change(self, consent: TelemetryConsent) -> None:
        """Emit consent change to all registered callbacks."""
        for callback in self._consent_callbacks:
            try:
                callback(consent)
            except Exception as e:
                LOGGER.warning("Consent callback failed: %s", e)

    # ------------------------------------------------------------------
    # Consent Management
    # ------------------------------------------------------------------

    def request_consent(
        self,
        categories: Optional[Set[TelemetryCategory]] = None,
        privacy_level: PrivacyLevel = PrivacyLevel.ANONYMOUS,
        duration_days: int = 365,
    ) -> TelemetryConsent:
        """
        Create a consent request for the user.

        This should be presented to the user with clear explanation
        of what data will be collected and how it will be used.
        """
        if categories is None:
            categories = set(TelemetryCategory)

        consent = TelemetryConsent(
            consent_id=uuid4(),
            tester_id=uuid4(),  # Will be set on grant
            status=ConsentStatus.NOT_ASKED,
            categories_granted=categories,
            privacy_level=privacy_level,
        )

        self._emit_event(
            "telemetry_consent_requested",
            {
                "consent_id": str(consent.consent_id),
                "categories": [c.value for c in categories],
                "privacy_level": privacy_level.value,
            },
        )

        return consent

    def grant_consent(
        self,
        tester_id: UUID,
        categories: Set[TelemetryCategory],
        privacy_level: PrivacyLevel = PrivacyLevel.ANONYMOUS,
        duration_days: int = 365,
    ) -> TelemetryConsent:
        """Grant consent for telemetry collection."""
        now = datetime.now(timezone.utc)

        consent = TelemetryConsent(
            consent_id=uuid4(),
            tester_id=tester_id,
            status=ConsentStatus.GRANTED,
            categories_granted=categories,
            privacy_level=privacy_level,
            granted_at=now,
            expires_at=now + timedelta(days=duration_days),
        )

        self._consent = consent
        self._anonymous_id = self._generate_anonymous_id(tester_id)
        self._config.enabled = True

        # Initialize session metrics
        self._session_metrics = SessionMetrics(
            session_id=self._session_id,
            anonymous_id=self._anonymous_id,
            start_time=self._session_start,
        )

        self._save_consent()
        self._emit_consent_change(consent)

        self._emit_event(
            "telemetry_consent_granted",
            {
                "consent_id": str(consent.consent_id),
                "categories": [c.value for c in categories],
                "expires_at": (
                    consent.expires_at.isoformat() if consent.expires_at else None
                ),
            },
        )

        return consent

    def revoke_consent(self) -> None:
        """Revoke previously granted consent."""
        if self._consent:
            self._consent.status = ConsentStatus.REVOKED
            self._consent.revoked_at = datetime.now(timezone.utc)

            self._save_consent()
            self._emit_consent_change(self._consent)

            self._emit_event(
                "telemetry_consent_revoked",
                {
                    "consent_id": str(self._consent.consent_id),
                },
            )

        self._config.enabled = False
        self._delete_collected_data()

    def deny_consent(self) -> TelemetryConsent:
        """Record that consent was denied."""
        consent = TelemetryConsent(
            consent_id=uuid4(),
            tester_id=uuid4(),
            status=ConsentStatus.DENIED,
            categories_granted=set(),
            privacy_level=PrivacyLevel.ANONYMOUS,
        )

        self._consent = consent
        self._config.enabled = False
        self._save_consent()

        self._emit_event(
            "telemetry_consent_denied",
            {
                "consent_id": str(consent.consent_id),
            },
        )

        return consent

    def get_consent_status(self) -> ConsentStatus:
        """Get current consent status."""
        if self._consent is None:
            return ConsentStatus.NOT_ASKED
        return self._consent.status

    def is_consent_granted(self) -> bool:
        """Check if valid consent is granted."""
        return self._consent is not None and self._consent.is_valid()

    def is_category_enabled(self, category: TelemetryCategory) -> bool:
        """Check if a category is enabled for collection."""
        if not self._config.enabled:
            return False
        if self._consent is None:
            return False
        return self._consent.is_category_granted(category)

    # ------------------------------------------------------------------
    # Event Collection
    # ------------------------------------------------------------------

    def track_event(
        self,
        category: TelemetryCategory,
        event_name: str,
        event_data: Optional[Dict[str, Any]] = None,
    ) -> Optional[TelemetryEvent]:
        """
        Track a telemetry event.

        Returns:
            The tracked event if collection is enabled, None otherwise.
        """
        if not self.is_category_enabled(category):
            return None

        if len(self._events) >= self._config.max_events_per_session:
            LOGGER.warning("Max events per session reached, dropping event")
            return None

        # Apply sampling for high-volume events
        if self._config.sample_rate < 1.0:
            import random

            if random.random() > self._config.sample_rate:
                return None

        event = TelemetryEvent(
            event_id=uuid4(),
            session_id=self._session_id,
            anonymous_id=self._anonymous_id or "unknown",
            category=category,
            event_name=event_name,
            event_data=self._sanitize_event_data(event_data or {}),
            privacy_level=(
                self._consent.privacy_level if self._consent else PrivacyLevel.ANONYMOUS
            ),
        )

        self._events.append(event)
        self._update_session_metrics(event)

        self._emit_event(
            "telemetry_event_tracked",
            {
                "event_id": str(event.event_id),
                "category": category.value,
                "event_name": event_name,
            },
        )

        # Auto-sync if batch size reached
        if len(self._events) >= self._config.batch_size:
            self.flush_events()

        return event

    def track_screen_view(self, screen_name: str) -> Optional[TelemetryEvent]:
        """Track a screen/menu view."""
        return self.track_event(
            TelemetryCategory.NAVIGATION,
            "screen_view",
            {"screen_name": screen_name},
        )

    def track_button_click(
        self,
        button_id: str,
        screen_name: Optional[str] = None,
    ) -> Optional[TelemetryEvent]:
        """Track a button click."""
        return self.track_event(
            TelemetryCategory.INTERACTION,
            "button_click",
            {"button_id": button_id, "screen_name": screen_name},
        )

    def track_feature_usage(
        self,
        feature_name: str,
        action: str = "used",
    ) -> Optional[TelemetryEvent]:
        """Track feature usage."""
        return self.track_event(
            TelemetryCategory.GAMEPLAY,
            "feature_usage",
            {"feature_name": feature_name, "action": action},
        )

    def track_accessibility_feature(
        self,
        feature_name: str,
        enabled: bool,
    ) -> Optional[TelemetryEvent]:
        """Track accessibility feature toggling."""
        event = self.track_event(
            TelemetryCategory.ACCESSIBILITY,
            "accessibility_toggle",
            {"feature_name": feature_name, "enabled": enabled},
        )

        if self._session_metrics and enabled:
            self._session_metrics.accessibility_features.add(feature_name)

        return event

    def track_performance_sample(self, fps: float) -> Optional[TelemetryEvent]:
        """Track a performance sample (FPS)."""
        if self._session_metrics:
            self._session_metrics.performance_samples.append(fps)

        # Only track event every 10 seconds to reduce volume
        if (
            len(
                self._session_metrics.performance_samples
                if self._session_metrics
                else []
            )
            % 600
            == 0
        ):
            return self.track_event(
                TelemetryCategory.PERFORMANCE,
                "fps_sample",
                {"fps": round(fps, 1)},
            )
        return None

    def track_error(
        self,
        error_type: str,
        error_message: str,
        stack_trace: Optional[str] = None,
    ) -> Optional[TelemetryEvent]:
        """Track an error event."""
        if self._session_metrics:
            self._session_metrics.error_count += 1

        return self.track_event(
            TelemetryCategory.ERROR,
            "error",
            {
                "error_type": error_type,
                "error_message": self._truncate_string(error_message, 200),
                "has_stack_trace": stack_trace is not None,
            },
        )

    def track_session_start(self) -> Optional[TelemetryEvent]:
        """Track session start."""
        return self.track_event(
            TelemetryCategory.SESSION,
            "session_start",
            {
                "session_id": str(self._session_id),
                "start_time": self._session_start.isoformat(),
            },
        )

    def track_session_end(self) -> Optional[TelemetryEvent]:
        """Track session end and finalize metrics."""
        if self._session_metrics:
            self._session_metrics.end_time = datetime.now(timezone.utc)
            self._session_metrics.duration_seconds = (
                self._session_metrics.end_time - self._session_metrics.start_time
            ).total_seconds()

        event = self.track_event(
            TelemetryCategory.SESSION,
            "session_end",
            self._session_metrics.to_dict() if self._session_metrics else {},
        )

        self.flush_events()
        return event

    # ------------------------------------------------------------------
    # Data Management
    # ------------------------------------------------------------------

    def flush_events(self) -> int:
        """
        Flush pending events to storage.

        Returns:
            Number of events flushed.
        """
        if not self._events:
            return 0

        count = len(self._events)

        # Save to local storage
        events_file = self._storage_path / f"events_{self._session_id}.json"
        existing_events = []

        if events_file.exists():
            try:
                existing_events = json.loads(events_file.read_text())
            except json.JSONDecodeError:
                existing_events = []

        new_events = [e.to_dict() for e in self._events]
        all_events = existing_events + new_events

        events_file.write_text(json.dumps(all_events, indent=2))

        # Mark as synced and clear
        for event in self._events:
            event.synced = True
        self._events.clear()

        self._last_sync = datetime.now(timezone.utc)

        self._emit_event(
            "telemetry_events_flushed",
            {
                "count": count,
                "file": str(events_file),
            },
        )

        return count

    def get_session_metrics(self) -> Optional[SessionMetrics]:
        """Get current session metrics."""
        return self._session_metrics

    def get_event_count(self) -> int:
        """Get total events in current session."""
        if self._session_metrics:
            return self._session_metrics.event_count
        return len(self._events)

    def export_data(self) -> Dict[str, Any]:
        """
        Export all collected data for the user.

        GDPR compliance: Users have the right to access their data.
        """
        data = {
            "consent": self._consent.to_dict() if self._consent else None,
            "session_metrics": (
                self._session_metrics.to_dict() if self._session_metrics else None
            ),
            "pending_events": [e.to_dict() for e in self._events],
            "exported_at": datetime.now(timezone.utc).isoformat(),
        }

        # Include stored events
        stored_events = []
        for events_file in self._storage_path.glob("events_*.json"):
            try:
                stored_events.extend(json.loads(events_file.read_text()))
            except json.JSONDecodeError:
                continue

        data["stored_events"] = stored_events

        self._emit_event(
            "telemetry_data_exported",
            {
                "event_count": len(stored_events) + len(self._events),
            },
        )

        return data

    def delete_all_data(self) -> None:
        """
        Delete all collected telemetry data.

        GDPR compliance: Users have the right to deletion.
        """
        self._delete_collected_data()

        self._emit_event("telemetry_data_deleted", {})

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _generate_anonymous_id(self, tester_id: UUID) -> str:
        """Generate an anonymized identifier from tester ID."""
        if self._config.anonymize_identifiers:
            # Hash the tester ID with a salt
            salt = "kaiju_guardians_telemetry_v1"
            data = f"{salt}:{tester_id}".encode()
            return hashlib.sha256(data).hexdigest()[:16]
        return str(tester_id)

    def _sanitize_event_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize event data to remove sensitive information."""
        sanitized = {}

        # Remove potentially sensitive fields
        sensitive_keys = {"password", "email", "phone", "address", "name", "ip"}

        for key, value in data.items():
            if key.lower() in sensitive_keys:
                continue
            if isinstance(value, str):
                sanitized[key] = self._truncate_string(value, 500)
            elif isinstance(value, (int, float, bool)):
                sanitized[key] = value
            elif isinstance(value, (list, dict)):
                sanitized[key] = value  # Could recursively sanitize

        return sanitized

    def _truncate_string(self, value: str, max_length: int) -> str:
        """Truncate string to max length."""
        if len(value) > max_length:
            return value[: max_length - 3] + "..."
        return value

    def _update_session_metrics(self, event: TelemetryEvent) -> None:
        """Update session metrics based on event."""
        if not self._session_metrics:
            return

        self._session_metrics.event_count += 1

        if event.category == TelemetryCategory.NAVIGATION:
            screen_name = event.event_data.get("screen_name", "unknown")
            self._session_metrics.screen_visits[screen_name] = (
                self._session_metrics.screen_visits.get(screen_name, 0) + 1
            )
        elif event.category == TelemetryCategory.GAMEPLAY:
            feature_name = event.event_data.get("feature_name", "unknown")
            self._session_metrics.feature_usage[feature_name] = (
                self._session_metrics.feature_usage.get(feature_name, 0) + 1
            )
        elif event.category == TelemetryCategory.FEEDBACK:
            self._session_metrics.feedback_count += 1

    def _save_consent(self) -> None:
        """Save consent to storage."""
        if self._consent:
            consent_file = self._storage_path / "consent.json"
            consent_file.write_text(json.dumps(self._consent.to_dict(), indent=2))

    def _load_consent(self) -> None:
        """Load consent from storage."""
        consent_file = self._storage_path / "consent.json"

        if not consent_file.exists():
            return

        try:
            data = json.loads(consent_file.read_text())

            self._consent = TelemetryConsent(
                consent_id=UUID(data["consent_id"]),
                tester_id=UUID(data["tester_id"]),
                status=ConsentStatus(data["status"]),
                categories_granted={
                    TelemetryCategory(c) for c in data["categories_granted"]
                },
                privacy_level=PrivacyLevel(data["privacy_level"]),
                granted_at=(
                    datetime.fromisoformat(data["granted_at"])
                    if data.get("granted_at")
                    else None
                ),
                expires_at=(
                    datetime.fromisoformat(data["expires_at"])
                    if data.get("expires_at")
                    else None
                ),
                revoked_at=(
                    datetime.fromisoformat(data["revoked_at"])
                    if data.get("revoked_at")
                    else None
                ),
                ip_country=data.get("ip_country"),
                consent_version=data.get("consent_version", "1.0"),
            )

            if self._consent.is_valid():
                self._config.enabled = True
                self._anonymous_id = self._generate_anonymous_id(
                    self._consent.tester_id
                )
                self._session_metrics = SessionMetrics(
                    session_id=self._session_id,
                    anonymous_id=self._anonymous_id,
                    start_time=self._session_start,
                )

            LOGGER.info("Loaded telemetry consent: %s", self._consent.status.value)

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            LOGGER.warning("Failed to load consent: %s", e)

    def _delete_collected_data(self) -> None:
        """Delete all collected telemetry data."""
        for events_file in self._storage_path.glob("events_*.json"):
            events_file.unlink(missing_ok=True)

        consent_file = self._storage_path / "consent.json"
        if consent_file.exists():
            consent_file.unlink()

        self._events.clear()
        self._session_metrics = None
        self._consent = None
        self._anonymous_id = None


__all__ = [
    "ConsentStatus",
    "TelemetryCategory",
    "PrivacyLevel",
    "TelemetryConsent",
    "TelemetryEvent",
    "SessionMetrics",
    "TelemetryConfig",
    "TelemetryManager",
]
