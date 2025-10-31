from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pytest
import yaml

pytestmark = pytest.mark.integration


def _load_contract() -> Dict[str, Any]:
    contract_path = Path("specs/002-ux-beta-readiness/contracts/openapi.yaml")
    data = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_contract_includes_feedback_and_telemetry_paths() -> None:
    data = _load_contract()
    paths = data.get("paths", {})
    assert "/api/v1/ux/sessions" in paths
    assert "/api/v1/feedback" in paths
    telemetry_post = paths["/api/v1/ux/sessions"]["post"]
    feedback_post = paths["/api/v1/feedback"]["post"]
    assert telemetry_post["responses"]["202"]["description"].startswith("Accepted")
    assert feedback_post["responses"]["202"]["description"].startswith(
        "Feedback accepted"
    )


def test_feedback_payload_constraints_match_service_expectations() -> None:
    data = _load_contract()
    components = data.get("components", {})
    schemas = components.get("schemas", {})
    feedback_schema = schemas["FeedbackSubmissionPayload"]
    attachments = feedback_schema["properties"]["attachments"]
    assert attachments["maxItems"] == 5
    description = feedback_schema["properties"]["description"]
    assert description["maxLength"] == 500
    satisfaction = feedback_schema["properties"]["satisfactionRating"]
    assert satisfaction["minimum"] == 1
    assert satisfaction["maximum"] == 5


def test_error_recovery_event_schema_allows_expected_types() -> None:
    data = _load_contract()
    components = data.get("components", {})
    schemas = components.get("schemas", {})
    error_schema = schemas["ErrorRecoveryEvent"]
    error_types = set(error_schema["properties"]["errorType"]["enum"])
    expected = {
        "network",
        "save_corrupt",
        "settings_restore",
        "feedback_throttle",
        "other",
    }
    assert expected.issubset(error_types)
