"""Integration tests for settings persistence and telemetry wiring."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import pygame_gui
import pytest

from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.ui.menus.settings_menu import SettingsMenu
from kaiju_guardians.utils.pygame_compat import pygame
from tests.helpers.ux_runtime import build_runtime

pytestmark = pytest.mark.integration

USEREVENT = getattr(pygame, "USEREVENT")


def _move_slider(
    menu: SettingsMenu,
    category: str,
    attribute: str,
    value: float,
) -> None:
    control = menu.get_control(category, attribute)
    assert control is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_HORIZONTAL_SLIDER_MOVED,
            "ui_element": control,
            "value": value,
        },
    )
    assert menu.handle_event(event) is True


def test_settings_survive_restart(
    _pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    settings_dir = tmp_path / "settings"
    telemetry_dir = tmp_path / "telemetry"
    runtime, telemetry, exporter, _state_manager = build_runtime(
        settings_dir,
        telemetry_dir,
    )

    record_test_event("settings_persistence_test_start")

    assert runtime.open_settings_menu(resolution=(1280, 720)) is True
    menu = runtime.get_settings_menu()
    assert menu is not None

    new_brightness = 1.35
    _move_slider(menu, "video", "brightness", new_brightness)

    metric = telemetry.active_metric
    assert metric is not None
    assert metric.settings_change_events
    change_event = metric.settings_change_events[-1]
    assert change_event.category == "video"
    assert change_event.attribute == "brightness"

    telemetry.end_session(
        duration_seconds=5,
        tutorial_completion_time_ms=0,
        flush=True,
    )
    exported = exporter.recent_flush_paths
    record_test_event(
        "settings_telemetry_exported",
        files=[str(path) for path in exported],
    )

    rehydrated = SettingsManager(settings_dir=settings_dir)
    persisted_profile = rehydrated.load_settings()
    assert persisted_profile.video.brightness == pytest.approx(
        new_brightness,
        rel=1e-3,
    )

    exported_payloads = [
        json.loads(path.read_text(encoding="utf-8")) for path in exported
    ]
    assert any(item.get("settings_change_events") for item in exported_payloads)

    record_test_event(
        "settings_persistence_test_complete",
        brightness=persisted_profile.video.brightness,
    )
