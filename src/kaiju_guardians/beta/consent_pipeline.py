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


class ConsentStateRegistry:
    """Cache consent snapshots for telemetry and feedback services."""

    def __init__(self) -> None:
        self._snapshots: Dict[UUID, ConsentSnapshot] = {}

    def update(self, record: BetaTesterRecord) -> ConsentSnapshot:
        """Record the latest consent state for a tester."""

        snapshot = ConsentSnapshot(
            tester_id=record.tester_id,
            enrollment_status=record.enrollment_status,
            guardian_status=record.guardian_verification_status,
            consent_artifact_path=record.consent_artifact_path,
            requires_guardian_consent=record.requires_guardian_consent(),
            updated_at=datetime.now(tz=timezone.utc),
            is_active=self._is_active(record),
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
    payload: Dict[str, Any] = {
        "enrollment_status": snapshot.enrollment_status.value,
        "guardian_status": snapshot.guardian_status.value,
        "requires_guardian_consent": snapshot.requires_guardian_consent,
        "updated_at": snapshot.updated_at.isoformat(),
    }
    if snapshot.consent_artifact_path:
        payload["consent_artifact_path"] = snapshot.consent_artifact_path
    return payload


class ConsentAwareTelemetry:
    """Wrap ``UXMetricsCollector`` with consent validation helpers."""

    def __init__(
        self,
        collector: UXMetricsCollector,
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
    ) -> str:
        """Begin a telemetry session once consent is confirmed."""

        snapshot = self._registry.require_active(tester_id)
        prepared_metadata = dict(metadata or {})
        prepared_metadata["tester_id"] = str(snapshot.tester_id)
        prepared_metadata["consent"] = _build_consent_payload(snapshot)
        return self._collector.start_session(
            session_id=session_id,
            metadata=prepared_metadata,
        )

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
