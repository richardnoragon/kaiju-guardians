"""Unit tests for text scaling helpers."""

from __future__ import annotations

from kaiju_guardians.telemetry.ux.models import TextScale
from kaiju_guardians.ui.themes.text_scaling import (
    TextScalingController,
    get_scale_factor,
    scale_dimensions,
    scale_font_size,
    scale_spacing,
)


def test_scale_factors_expected_values() -> None:
    assert get_scale_factor(TextScale.SCALE_100) == 1.0
    assert get_scale_factor(TextScale.SCALE_125) == 1.25
    assert get_scale_factor(TextScale.SCALE_150) == 1.5
    assert get_scale_factor(TextScale.SCALE_200) == 2.0


def test_font_sizes_scale_and_record_events() -> None:
    events = []
    controller = TextScalingController(event_logger=events.append)
    assert controller.scale_font_size(16, TextScale.SCALE_100) == 16
    assert controller.scale_font_size(16, TextScale.SCALE_125) == 20
    assert controller.scale_font_size(16, TextScale.SCALE_150) == 24
    assert controller.scale_font_size(16, TextScale.SCALE_200) == 32

    history = controller.get_event_history()
    assert history
    assert history[-1]["name"] == "font_scaled"
    assert events[-1].name == "font_scaled"


def test_top_level_scale_font_size_helper() -> None:
    assert scale_font_size(18, TextScale.SCALE_150) == 27


def test_dimensions_respect_bounds() -> None:
    width, height = scale_dimensions(
        400,
        200,
        TextScale.SCALE_200,
        max_size=(512, 256),
    )
    assert (width, height) == (512, 256)


def test_spacing_tokens_scaled() -> None:
    tokens = {"padding": 10, "margin": 4}
    scaled = scale_spacing(tokens, TextScale.SCALE_150)
    assert scaled == {"padding": 15, "margin": 6}
