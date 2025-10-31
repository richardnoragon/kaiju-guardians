"""Integration tests validating accessibility toggles during runtime."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import pygame_gui
import pytest

from kaiju_guardians.rendering.accessibility.colorblind_shaders import ColorblindMode
from kaiju_guardians.rendering.accessibility.models import MotionReductionLevel
from kaiju_guardians.telemetry.ux.models import TextScale
from kaiju_guardians.utils.pygame_compat import pygame
from tests.helpers.ux_runtime import StubStateManager, build_runtime

pytestmark = pytest.mark.integration

USEREVENT = getattr(pygame, "USEREVENT")


def _press_button(menu, category: str, attribute: str) -> None:
    control = menu.get_control(category, attribute)
    assert control is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_BUTTON_PRESSED,
            "ui_element": control,
        },
    )
    assert menu.handle_event(event) is True


def _select_dropdown(menu, category: str, attribute: str, text: str) -> None:
    control = menu.get_control(category, attribute)
    assert control is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": control,
            "text": text,
        },
    )
    assert menu.handle_event(event) is True


def _activate_tab(menu, category: str) -> None:
    tab_button = menu.get_tab_button(category)
    assert tab_button is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_BUTTON_PRESSED,
            "ui_element": tab_button,
        },
    )
    assert menu.handle_event(event) is True


def test_accessibility_runtime_toggles(
    _pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    settings_dir = tmp_path / "settings"
    telemetry_dir = tmp_path / "telemetry"
    runtime, telemetry, exporter, state_manager = build_runtime(
        settings_dir,
        telemetry_dir,
    )
    assert isinstance(state_manager, StubStateManager)

    record_test_event("accessibility_toggle_test_start")

    assert runtime.open_settings_menu(resolution=(1280, 720)) is True
    menu = runtime.get_settings_menu()
    assert menu is not None

    _activate_tab(menu, "accessibility")

    _select_dropdown(
        menu,
        "accessibility",
        "colorblind_mode",
        ColorblindMode.PROTANOPIA.value,
    )
    _select_dropdown(menu, "accessibility", "text_scale", "150")
    _press_button(menu, "accessibility", "high_contrast_mode")
    _select_dropdown(
        menu,
        "accessibility",
        "motion_reduction_level",
        MotionReductionLevel.MINIMAL.value,
    )

    metric = telemetry.active_metric
    assert metric is not None
    assert metric.accessibility_snapshots

    snapshot = metric.accessibility_snapshots[-1]
    assert snapshot.colorblind_mode == ColorblindMode.PROTANOPIA
    assert snapshot.text_scale == TextScale.SCALE_150
    assert snapshot.high_contrast_enabled is True
    assert snapshot.motion_reduction_level == MotionReductionLevel.MINIMAL

    assert runtime.launch_story_mode() is True
    assert state_manager.transitions

    accessibility_changes = [
        event
        for event in metric.settings_change_events
        if event.category == "accessibility"
    ]
    assert accessibility_changes, "Expected accessibility settings change events"

    telemetry.end_session(
        duration_seconds=12,
        tutorial_completion_time_ms=0,
        flush=True,
    )

    record_test_event(
        "accessibility_toggle_test_complete",
        snapshots=len(metric.accessibility_snapshots),
        transitions=len(state_manager.transitions),
        exports=[str(path) for path in exporter.recent_flush_paths],
    )
