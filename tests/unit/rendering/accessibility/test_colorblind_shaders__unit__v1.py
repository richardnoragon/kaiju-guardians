"""Unit tests for colorblind shader transformations."""

from __future__ import annotations

from typing import List

import pytest

from kaiju_guardians.rendering.accessibility.colorblind_shaders import (
    ColorblindShader,
    apply_palette_transform,
)
from kaiju_guardians.telemetry.ux.models import ColorblindMode
from tests.data.accessibility.palette_samples import (
    EXPECTED_TRANSFORMS,
    SAMPLE_PALETTE,
)


@pytest.mark.parametrize(
    "mode",
    [
        ColorblindMode.OFF,
        ColorblindMode.PROTANOPIA,
        ColorblindMode.DEUTERANOPIA,
        ColorblindMode.TRITANOPIA,
        ColorblindMode.MONOCHROME,
    ],
)
def test_palette_transforms_match_reference(mode: ColorblindMode) -> None:
    transformed = apply_palette_transform(SAMPLE_PALETTE, mode)
    assert transformed == EXPECTED_TRANSFORMS[mode]


def test_shader_records_events_and_invokes_logger() -> None:
    captured = []
    shader = ColorblindShader(
        ColorblindMode.TRITANOPIA,
        event_logger=captured.append,
    )

    result = shader.transform_palette(SAMPLE_PALETTE[:2])

    assert result == EXPECTED_TRANSFORMS[ColorblindMode.TRITANOPIA][:2]

    history = shader.get_event_history()
    assert history[-1]["name"] == "palette_transformed"
    assert history[-1]["details"]["palette_size"] == 2

    assert captured
    assert captured[-1].name == "palette_transformed"


def test_shader_mode_change_emits_event() -> None:
    shader = ColorblindShader(ColorblindMode.PROTANOPIA)
    shader.set_mode(ColorblindMode.MONOCHROME)
    history = shader.get_event_history()
    names: List[str] = [event["name"] for event in history]
    assert "shader_mode_changed" in names
    last_event = history[-1]
    assert last_event["details"]["mode"] == ColorblindMode.MONOCHROME.value
    assert last_event["details"]["previous"] == ColorblindMode.PROTANOPIA.value
