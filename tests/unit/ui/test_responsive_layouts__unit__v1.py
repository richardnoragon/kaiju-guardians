"""Unit coverage for responsive layout helpers."""

from __future__ import annotations

from kaiju_guardians.ui.themes.responsive_layouts import (
    ResponsiveLayoutManager,
)


def _rect_within_bounds(
    rect: tuple[int, int, int, int],
    bounds: tuple[int, int],
) -> bool:
    x, y, width, height = rect
    max_width, max_height = bounds
    return (
        0 <= x <= max_width
        and 0 <= y <= max_height
        and x + width <= max_width
        and y + height <= max_height
    )


def test_minimum_spec_profile_uses_safe_area() -> None:
    manager = ResponsiveLayoutManager()
    layout = manager.build_main_menu_layout((1280, 720))

    decision = layout.decision
    assert decision.profile in {"minimum_spec", "standard_16_9"}
    assert decision.pillarbox == 0
    assert decision.letterbox == 0

    safe_left, safe_top, safe_width, safe_height = decision.safe_area
    assert safe_left == 0 and safe_top == 0
    assert safe_width == 1280 and safe_height == 720

    assert _rect_within_bounds(layout.button_panel_rect, (1280, 720))
    assert _rect_within_bounds(layout.placeholder_panel_rect, (1280, 720))


def test_ultrawide_profiles_apply_pillarbox() -> None:
    manager = ResponsiveLayoutManager()
    layout = manager.build_main_menu_layout((5120, 1440))

    decision = layout.decision
    assert decision.profile == "ultrawide_32_9"
    assert decision.pillarbox > 0
    assert decision.letterbox == 0

    safe_left, _safe_top, safe_width, safe_height = decision.safe_area
    assert safe_width == int(round(1440 * (16 / 9)))
    assert safe_left == decision.pillarbox
    assert safe_height == 1440

    safe_bounds = (safe_left + safe_width, safe_height)
    assert _rect_within_bounds(layout.button_panel_rect, safe_bounds)
    assert _rect_within_bounds(layout.placeholder_panel_rect, safe_bounds)


def test_letterbox_supports_legacy_four_three() -> None:
    manager = ResponsiveLayoutManager()
    layout = manager.build_main_menu_layout((640, 480))

    decision = layout.decision
    assert decision.letterbox > 0
    assert decision.pillarbox == 0
    safe_left, safe_top, safe_width, safe_height = decision.safe_area
    assert safe_left == 0
    assert safe_width == 640
    assert safe_height < 480
    assert safe_top == decision.letterbox

    safe_bounds = (safe_width, safe_top + safe_height)
    assert _rect_within_bounds(layout.button_panel_rect, safe_bounds)
    assert _rect_within_bounds(layout.placeholder_panel_rect, safe_bounds)


def test_event_logger_receives_layout_events() -> None:
    events = []
    manager = ResponsiveLayoutManager(event_logger=events.append)
    manager.build_main_menu_layout((2560, 1440))

    assert events
    names = [event.name for event in events]
    assert "layout_profile_resolved" in names
    assert "main_menu_layout_resolved" in names
