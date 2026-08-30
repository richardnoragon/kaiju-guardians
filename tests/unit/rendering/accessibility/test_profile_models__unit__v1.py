"""Unit coverage for accessibility profile models."""

from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from kaiju_guardians.rendering.accessibility.models import (
    AccessibilityProfileValidationError,
    ColorblindMode,
    InputModality,
    MotionReductionLevel,
    merge_profile_defaults,
    profile_from_dict,
    profile_to_dict,
    update_profile_timestamp,
)


def test_profile_round_trip_serialisation() -> None:
    tester_id = uuid4()
    profile = merge_profile_defaults(
        tester_id,
        {
            "colorblind_mode": "protanopia",
            "text_scale": 150,
            "high_contrast_enabled": True,
            "motion_reduction_level": "minimal",
            "input_modality": "controller",
        },
    )

    serialised = profile_to_dict(profile)
    rehydrated = profile_from_dict(serialised, default_tester_id=tester_id)

    assert UUID(serialised["profile_id"]) == profile.profile_id
    assert rehydrated.colorblind_mode == ColorblindMode.PROTANOPIA
    assert int(rehydrated.text_scale) == 150
    assert rehydrated.high_contrast_enabled is True
    assert rehydrated.motion_reduction_level == MotionReductionLevel.MINIMAL
    assert rehydrated.input_modality == InputModality.CONTROLLER


def test_validation_rejects_invalid_values() -> None:
    tester_id = uuid4()
    payload = {
        "profile_id": str(uuid4()),
        "tester_id": str(tester_id),
        "colorblind_mode": "unknown",
        "text_scale": 95,
        "motion_reduction_level": "fast",
    }
    with pytest.raises(AccessibilityProfileValidationError):
        profile_from_dict(payload, default_tester_id=tester_id)


def test_merge_defaults_overrides_base_profile() -> None:
    tester_id = uuid4()
    base = merge_profile_defaults(
        tester_id,
        {
            "colorblind_mode": "off",
            "text_scale": 100,
        },
    )

    merged = merge_profile_defaults(
        tester_id,
        {"text_scale": 200, "input_modality": "mixed"},
        profile_id=base.profile_id,
        base=base,
    )

    assert merged.profile_id == base.profile_id
    assert int(merged.text_scale) == 200
    assert merged.input_modality == InputModality.MIXED
    assert merged.colorblind_mode == base.colorblind_mode


def test_update_timestamp_refreshes_last_updated() -> None:
    tester_id = uuid4()
    profile = merge_profile_defaults(tester_id, {})
    original = profile.last_updated
    refreshed = update_profile_timestamp(profile)

    assert refreshed.last_updated >= original
    assert refreshed.profile_id == profile.profile_id
    assert refreshed is not profile
