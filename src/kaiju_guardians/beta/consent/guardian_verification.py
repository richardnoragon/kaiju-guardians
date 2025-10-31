"""Guardian verification services for COPPA compliance."""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from uuid import UUID, uuid4


class VerificationError(RuntimeError):
    """Raised when guardian verification cannot proceed."""


@dataclass(slots=True)
class GuardianVerificationRequest:
    """Represents a pending guardian verification challenge."""

    request_id: UUID
    tester_id: UUID
    channel: str
    contact: str
    created_at: datetime
    expires_at: datetime
    token: str
    status: str = "pending"

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at


@dataclass(slots=True)
class GuardianVerificationArtifact:
    """Stores the location of hashed guardian consent evidence."""

    request_id: UUID
    tester_id: UUID
    received_at: datetime
    artifact_path: Path


@dataclass(slots=True)
class GuardianVerificationOutcome:
    """Result of processing a guardian response."""

    request: GuardianVerificationRequest
    artifact: Optional[GuardianVerificationArtifact] = None


class GuardianVerificationService:
    """Manage guardian verification challenges and evidence storage."""

    def __init__(
        self,
        evidence_root: Path | str = Path("reports/ux/uploads/coppa/guardian_consents"),
        *,
        clock: Optional[Callable[[], datetime]] = None,
        default_expiry: timedelta = timedelta(days=7),
    ) -> None:
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._default_expiry = default_expiry
        self._evidence_root = Path(evidence_root)
        self._requests: Dict[UUID, GuardianVerificationRequest] = {}

    def start_verification(
        self,
        tester_id: UUID,
        *,
        channel: str,
        contact: str,
        expires_in: Optional[timedelta] = None,
    ) -> GuardianVerificationRequest:
        """Create a new guardian verification challenge for a tester."""

        created_at = self._clock()
        expiry = created_at + (expires_in or self._default_expiry)
        request = GuardianVerificationRequest(
            request_id=uuid4(),
            tester_id=tester_id,
            channel=channel,
            contact=contact,
            created_at=created_at,
            expires_at=expiry,
            token=secrets.token_urlsafe(24),
        )
        self._requests[request.request_id] = request
        return request

    def record_approval(
        self,
        request_id: UUID,
        *,
        guardian_name: str,
        signature_payload: str,
        challenge_type: str,
        challenge_response: str,
        metadata: Optional[dict] = None,
    ) -> GuardianVerificationOutcome:
        """Persist hashed guardian evidence and mark verification approved."""

        request = self._get_request(request_id)
        now = self._clock()
        if request.is_expired(now):
            request.status = "expired"
            raise VerificationError("Verification request has expired")

        artifact = self._persist_artifact(
            request=request,
            guardian_name=guardian_name,
            signature_payload=signature_payload,
            challenge_type=challenge_type,
            challenge_response=challenge_response,
            received_at=now,
            metadata=metadata or {},
        )
        request.status = "approved"
        return GuardianVerificationOutcome(request=request, artifact=artifact)

    def record_rejection(
        self,
        request_id: UUID,
        *,
        reason: str,
    ) -> GuardianVerificationOutcome:
        """Flag the request as rejected with optional reason metadata."""

        request = self._get_request(request_id)
        request.status = f"rejected:{reason}" if reason else "rejected"
        return GuardianVerificationOutcome(request=request)

    def _get_request(self, request_id: UUID) -> GuardianVerificationRequest:
        if request_id not in self._requests:
            raise VerificationError("Unknown verification request")
        return self._requests[request_id]

    def _persist_artifact(
        self,
        *,
        request: GuardianVerificationRequest,
        guardian_name: str,
        signature_payload: str,
        challenge_type: str,
        challenge_response: str,
        received_at: datetime,
        metadata: Dict[str, Any],
    ) -> GuardianVerificationArtifact:
        self._ensure_root()
        timestamp = received_at.strftime("%Y%m%dT%H%M%SZ")
        filename = f"{request.tester_id}_{request.request_id}_{timestamp}.json"
        artifact_path = self._evidence_root / filename
        payload = {
            "request_id": str(request.request_id),
            "tester_id": str(request.tester_id),
            "guardian_name_sha256": _hash_value(guardian_name),
            "channel": request.channel,
            "contact_sha256": _hash_value(request.contact),
            "received_at": received_at.isoformat(timespec="seconds"),
            "signature_sha256": _hash_value(signature_payload),
            "challenge_type": challenge_type,
            "challenge_response_sha256": _hash_value(challenge_response),
            "metadata": self._sanitize_metadata(metadata),
        }
        artifact_path.write_text(
            json.dumps(payload, indent=2),
            encoding="utf-8",
        )
        return GuardianVerificationArtifact(
            request_id=request.request_id,
            tester_id=request.tester_id,
            received_at=received_at,
            artifact_path=artifact_path,
        )

    def _ensure_root(self) -> None:
        self._evidence_root.mkdir(parents=True, exist_ok=True)

    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Hash string values to avoid storing raw personal data."""

        return {key: self._sanitize_value(value) for key, value in metadata.items()}

    def _sanitize_value(self, value: Any) -> Any:
        if isinstance(value, str):
            return _hash_value(value)
        if isinstance(value, dict):
            return {k: self._sanitize_value(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [self._sanitize_value(item) for item in value]
        return value


def _hash_value(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()
