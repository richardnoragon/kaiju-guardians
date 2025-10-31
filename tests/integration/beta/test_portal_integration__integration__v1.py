"""Integration tests covering beta portal sync workflows."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from typing import Any, Dict, List

import pytest

from kaiju_guardians.beta import (
    ConsentStateRegistry,
    EnrollmentService,
    PortalClient,
    Region,
)
from kaiju_guardians.beta.consent.guardian_verification import (
    GuardianVerificationService,
)

pytestmark = pytest.mark.integration


class _FakeResponse:
    def __init__(self, *, status: int = 202, body: str = "accepted") -> None:
        self.status = status
        self._body = body

    async def __aenter__(self) -> "_FakeResponse":
        return self

    async def __aexit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:  # pragma: no cover - parity
        await asyncio.sleep(0)

    async def text(self) -> str:
        await asyncio.sleep(0)
        return self._body


class _FakeSession:
    def __init__(self) -> None:
        self.requests: List[Dict[str, Any]] = []

    def post(self, url: str, *, json: Dict[str, Any]) -> _FakeResponse:
        self.requests.append({"url": url, "payload": json})
        return _FakeResponse(status=202)

    async def close(self) -> None:  # pragma: no cover - compatibility shim
        await asyncio.sleep(0)


@pytest.fixture()
def guardian_service(tmp_path) -> GuardianVerificationService:
    return GuardianVerificationService(
        evidence_root=tmp_path / "guardian_consents",
    )


@pytest.fixture()
def enrollment_service(
    guardian_service: GuardianVerificationService,
) -> EnrollmentService:
    registry = ConsentStateRegistry()

    def _observer(record) -> None:
        registry.update(record)

    service = EnrollmentService(
        guardian_service=guardian_service,
        record_observers=[_observer],
    )
    setattr(service, "_registry", registry)
    return service


@pytest.mark.asyncio
async def test_portal_client_syncs_consent_and_feedback(
    enrollment_service: EnrollmentService,
    record_test_event,
) -> None:
    registry_attr = getattr(enrollment_service, "_registry")
    assert isinstance(registry_attr, ConsentStateRegistry)
    registry = registry_attr
    today = date(2025, 1, 1)
    result = enrollment_service.register_tester(
        birth_year=2014,
        region=Region.NORTH_AMERICA,
        guardian_contact="guardian@example.com",
        today=today,
    )
    request = result.guardian_request
    assert request is not None

    outcome = enrollment_service.complete_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=request.request_id,
        guardian_name="Jordan Guardian",
        signature_payload="signed-payload",
        challenge_type="sms",
        challenge_response="123456",
    )
    assert outcome.artifact is not None

    snapshot = registry.require_active(result.record.tester_id)
    consent_payload = registry.get_consent_payload(result.record.tester_id)
    assert consent_payload["guardian_status"] == "verified"
    assert consent_payload["enrollment_status"] == "active"

    record_test_event(
        "portal_consent_snapshot_prepared",
        tester_id=str(result.record.tester_id),
        consent=consent_payload,
    )

    portal = PortalClient("https://portal.beta.example.com")
    fake_session = _FakeSession()
    portal._session = fake_session  # type: ignore[attr-defined]
    portal._owns_session = False  # type: ignore[attr-defined]

    await portal.post_consent_update(result.record)

    feedback_payload = {
        "summary": "Settings menu feedback",
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "history": [
            {
                "status": "submitted",
                "timestamp": snapshot.updated_at.isoformat(),
            },
        ],
    }
    await portal.post_feedback_sync(
        str(result.record.tester_id),
        feedback_payload,
    )

    await portal.close()

    assert len(fake_session.requests) == 2
    consent_request = fake_session.requests[0]
    assert consent_request["url"].endswith("/api/webhooks/consent")
    assert consent_request["payload"]["guardian_verification_status"] == "verified"
    assert consent_request["payload"]["participation_milestones"] == {}

    feedback_request = fake_session.requests[1]
    assert feedback_request["url"].endswith(
        f"/api/webhooks/feedback/{result.record.tester_id}"
    )
    assert feedback_request["payload"] == feedback_payload

    record_test_event(
        "portal_requests_captured",
        consent_request=consent_request,
        feedback_request=feedback_request,
        consent_active=snapshot.is_active,
    )

    history = registry.get_snapshot(result.record.tester_id)
    assert history.updated_at >= snapshot.updated_at
    assert history.is_active is True
