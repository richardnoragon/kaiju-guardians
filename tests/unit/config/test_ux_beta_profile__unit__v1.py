"""Smoke tests for the generated UX beta profile configuration."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

TEMPLATE_PATH = Path("config/test_profiles/ux_beta.template.yaml")
PROFILE_PATH = Path("config/test_profiles/ux_beta.yaml")
PLACEHOLDER_TIMESTAMP = "1970-01-01T00:00:00Z"


@pytest.fixture(scope="module")
def template_data() -> dict:
    """Load the template YAML for structural comparisons."""

    if not TEMPLATE_PATH.exists():
        pytest.skip("ux_beta template is missing; bootstrap script cannot run.")
    return yaml.safe_load(TEMPLATE_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def profile_content() -> str:
    """Read the generated profile YAML as raw text."""

    if not PROFILE_PATH.exists():
        pytest.skip("ux_beta profile has not been generated; run bootstrap script.")
    return PROFILE_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def profile_data(profile_content: str) -> dict:
    """Parse the generated profile YAML once per module."""

    return yaml.safe_load(profile_content)


def test_timestamp_is_current_and_parseable(profile_data: dict) -> None:
    generated_at = profile_data["profile"]["generated_at"]
    # Accepts "Z" suffix by normalising to UTC offset expected by datetime.
    parsed = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    assert parsed.tzinfo == timezone.utc
    # Timestamp should not be the placeholder value used in the template.
    assert generated_at != PLACEHOLDER_TIMESTAMP


def test_profile_matches_template_structure(
    template_data: dict, profile_content: str, profile_data: dict
) -> None:
    actual_timestamp = profile_data["profile"]["generated_at"]
    normalised = yaml.safe_load(
        profile_content.replace(actual_timestamp, PLACEHOLDER_TIMESTAMP)
    )
    assert normalised == template_data


def test_required_fields_are_present(profile_data: dict) -> None:
    profile = profile_data["profile"]
    settings = profile_data["settings"]
    telemetry = profile_data["telemetry"]

    assert profile["id"] == "ux_beta"
    assert profile["version"] == 1
    assert profile["seed_user"] == {
        "display_name": "Example Tester",
        "locale": "en-US",
        "input_profile": "gamepad",
    }
    assert profile["feature_flags"] == {
        "onboarding_ftue_enabled": True,
        "telemetry_batch_uploads": True,
        "accessibility_preview": True,
    }

    assert settings["video"] == {
        "resolution": "1920x1080",
        "fullscreen": False,
        "vsync": True,
    }
    assert settings["audio"] == {
        "master_volume": 0.85,
        "music_volume": 0.75,
        "sfx_volume": 0.8,
    }
    assert settings["accessibility"] == {
        "colorblind_mode": "off",
        "text_scale": 1.0,
        "motion_reduction": "medium",
    }
    assert settings["controls"] == {
        "invert_y_axis": False,
        "sensitivity": 1.0,
    }

    assert telemetry["exporter_interval_minutes"] == 15
    assert telemetry["session_tags"] == ["ux-beta", "onboarding"]
