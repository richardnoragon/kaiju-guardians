"""Integration coverage for consent-aware telemetry and feedback flows."""

from __future__ import annotations

from datetime import date
from typing import Dict

import pytest

from kaiju_guardians.beta import (
    ConsentAwareFeedbackGateway,
    ConsentAwareTelemetry,
    ConsentRequiredError,
    ConsentStateRegistry,
    EnrollmentService,
    Region,
)
from kaiju_guardians.beta.consent.guardian_verification import (
    GuardianVerificationService,
)
from kaiju_guardians.core.telemetry import UXMetricsCollector


def test_telemetry_requires_active_consent(tmp_path) -> None:
    guardian_service = GuardianVerificationService(
        evidence_root=tmp_path / "consent_artifacts"
    )
    registry = ConsentStateRegistry()
    service = EnrollmentService(
        guardian_service=guardian_service,
        record_observers=[registry.update],
    )
    today = date(2025, 1, 1)
    result = service.register_tester(
        birth_year=2015,
        region=Region.NORTH_AMERICA,
        guardian_contact="guardian@example.com",
        today=today,
    )

    telemetry = ConsentAwareTelemetry(
        UXMetricsCollector(output_directory=tmp_path / "telemetry"),
        registry,
    )

    with pytest.raises(ConsentRequiredError):
        telemetry.start_session(result.record.tester_id)

    assert result.guardian_request is not None

    outcome = service.complete_guardian_verification(
        tester_id=result.record.tester_id,
        request_id=result.guardian_request.request_id,
        guardian_name="Guardian Example",
        signature_payload="payload",
        challenge_type="sms",
        challenge_response="123456",
    )
    assert outcome.artifact is not None

    session_id = telemetry.start_session(
        result.record.tester_id,
        metadata={"client_build": "test"},
    )
    assert session_id

    snapshot = telemetry.snapshot()
    metadata: Dict[str, Dict[str, str]] = snapshot["session"]["metadata"]
    assert metadata["tester_id"] == str(result.record.tester_id)
    consent_meta = metadata["consent"]
    assert consent_meta["guardian_status"] == "verified"
    assert consent_meta["enrollment_status"] == "active"

    service.withdraw_tester(result.record.tester_id)
    with pytest.raises(ConsentRequiredError):
        telemetry.start_session(result.record.tester_id)


def test_feedback_gateway_enriches_payload(tmp_path) -> None:
    guardian_service = GuardianVerificationService(
        evidence_root=tmp_path / "consents",
    )
    registry = ConsentStateRegistry()
    service = EnrollmentService(
        guardian_service=guardian_service,
        record_observers=[registry.update],
    )
    today = date(2025, 1, 1)
    result = service.register_tester(
        birth_year=2000,
        region=Region.EUROPE,
        today=today,
    )

    captured = []
    gateway = ConsentAwareFeedbackGateway(registry, captured.append)

    payload = {
        "category": "ux_ui",
        "description": "Settings tab misaligned.",
    }
    enriched = gateway.submit(result.record.tester_id, payload)

    assert captured == [enriched]
    assert enriched["tester_id"] == str(result.record.tester_id)
    consent_meta = enriched["consent"]
    assert consent_meta["enrollment_status"] == "active"
    assert consent_meta["guardian_status"] == "not_required"

    service.suspend_tester(result.record.tester_id)
    with pytest.raises(ConsentRequiredError):
        gateway.submit(result.record.tester_id, payload)
