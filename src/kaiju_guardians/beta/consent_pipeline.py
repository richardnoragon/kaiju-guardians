"""Consent-aware helpers bridging enrollment with telemetry and feedback."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional
from uuid import UUID

from kaiju_guardians.core.telemetry import UXMetricsCollector

from .models import (
    BetaTesterRecord,
    EnrollmentStatus,
    GuardianVerificationStatus,
)

FeedbackSink = Callable[[Dict[str, Any]], None]


class ConsentRequiredError(PermissionError):
    """Raised when consent gating prevents downstream processing."""


@dataclass(slots=True)
class ConsentSnapshot:
    """Immutable view of a tester's consent position."""

    tester_id: UUID
    enrollment_status: EnrollmentStatus
    guardian_status: GuardianVerificationStatus
    consent_artifact_path: Optional[str]
    requires_guardian_consent: bool
    updated_at: datetime
    is_active: bool
    consent_payload: Dict[str, Any]


class ConsentStateRegistry:
    """Cache consent snapshots for telemetry and feedback services."""

    def __init__(self) -> None:
        self._snapshots: Dict[UUID, ConsentSnapshot] = {}

    def update(self, record: BetaTesterRecord) -> ConsentSnapshot:
        """Record the latest consent state for a tester."""

        consent_payload = record.build_consent_payload()
        snapshot = ConsentSnapshot(
            tester_id=record.tester_id,
            enrollment_status=record.enrollment_status,
            guardian_status=record.guardian_verification_status,
            consent_artifact_path=record.consent_artifact_path,
            requires_guardian_consent=record.requires_guardian_consent(),
            updated_at=datetime.now(tz=timezone.utc),
            is_active=self._is_active(record),
            consent_payload=consent_payload,
        )
        self._snapshots[record.tester_id] = snapshot
        return snapshot

    def get_snapshot(self, tester_id: UUID) -> ConsentSnapshot:
        """Return a snapshot for the tester or raise if it does not exist."""

        snapshot = self._snapshots.get(tester_id)
        if snapshot is None:
            raise ConsentRequiredError(
                f"Tester {tester_id} has no recorded consent snapshot"
            )
        return snapshot

    def require_active(self, tester_id: UUID) -> ConsentSnapshot:
        """Return the snapshot ensuring active consent is in place."""

        snapshot = self.get_snapshot(tester_id)
        if not snapshot.is_active:
            message = "Tester {} lacks active consent " "(enrollment={}, guardian={})"
            raise ConsentRequiredError(
                message.format(
                    tester_id,
                    snapshot.enrollment_status.value,
                    snapshot.guardian_status.value,
                )
            )
        return snapshot

    def is_active(self, tester_id: UUID) -> bool:
        """Return True when the tester currently has active consent."""

        snapshot = self.get_snapshot(tester_id)
        return snapshot.is_active

    def get_consent_payload(self, tester_id: UUID) -> Dict[str, Any]:
        """Return a copy of the stored consent payload for the tester."""

        snapshot = self.get_snapshot(tester_id)
        return dict(snapshot.consent_payload)

    @staticmethod
    def _is_active(record: BetaTesterRecord) -> bool:
        if record.enrollment_status != EnrollmentStatus.ACTIVE:
            return False
        if not record.requires_guardian_consent():
            return True
        return (
            record.guardian_verification_status == GuardianVerificationStatus.VERIFIED
        )


def _build_consent_payload(snapshot: ConsentSnapshot) -> Dict[str, Any]:
    payload = dict(snapshot.consent_payload)
    payload.setdefault("updated_at", snapshot.updated_at.isoformat())
    return payload


class ConsentAwareTelemetry:
    """Wrap ``UXMetricsCollector`` with consent validation helpers."""

    def __init__(
        self,
        collector: Any,
        registry: ConsentStateRegistry,
    ) -> None:
        self._collector = collector
        self._registry = registry

    def start_session(
        self,
        tester_id: UUID,
        *,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        accessibility_profile_id: Optional[UUID] = None,
        system_snapshot: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Begin a telemetry session once consent is confirmed."""

        snapshot = self._registry.require_active(tester_id)
        consent_payload = _build_consent_payload(snapshot)

        start_method = getattr(self._collector, "start_session")
        try:
            return start_method(
                tester_id,
                accessibility_profile_id,
                system_snapshot=system_snapshot,
                consent_status=consent_payload,
            )
        except TypeError:
            prepared_metadata = dict(metadata or {})
            prepared_metadata["tester_id"] = str(snapshot.tester_id)
            prepared_metadata["consent"] = consent_payload
            return start_method(
                session_id=session_id,
                metadata=prepared_metadata,
            )

    def update_consent_status(
        self,
        tester_id: UUID,
    ) -> None:
        snapshot = self._registry.require_active(tester_id)
        consent_payload = _build_consent_payload(snapshot)
        updater = getattr(self._collector, "update_consent_status", None)
        if updater is not None:
            updater(consent_payload)

    def __getattr__(self, item: str) -> Any:
        return getattr(self._collector, item)


class ConsentAwareFeedbackGateway:
    """Enforce consent when forwarding feedback payloads."""

    def __init__(
        self,
        registry: ConsentStateRegistry,
        sink: Optional[FeedbackSink] = None,
    ) -> None:
        self._registry = registry
        self._sink = sink or self._noop_sink

    def submit(
        self,
        tester_id: UUID,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Validate consent, enrich payload, and forward to the sink."""

        snapshot = self._registry.require_active(tester_id)
        enriched = dict(payload)
        enriched["tester_id"] = str(snapshot.tester_id)
        enriched["consent"] = _build_consent_payload(snapshot)
        self._sink(enriched)
        return enriched

    @staticmethod
    def _noop_sink(_: Dict[str, Any]) -> None:
        """Default sink when none is supplied."""

        return None


__all__ = [
    "ConsentAwareFeedbackGateway",
    "ConsentAwareTelemetry",
    "ConsentRequiredError",
    "ConsentSnapshot",
    "ConsentStateRegistry",
]
