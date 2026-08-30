"""Unit coverage for the settings menu bindings."""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Iterator, cast

import pytest

from kaiju_guardians.rendering.motion_controller import MotionController
from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.models import (
    AccessibilityProfileSnapshot,
    ColorblindMode,
    MotionReductionLevel,
)
from kaiju_guardians.ui.menus.settings_menu import SettingsMenu, pygame_gui
from kaiju_guardians.utils.pygame_compat import pygame

USEREVENT = pygame.USEREVENT


@pytest.fixture(scope="module", autouse=True)
def setup_pygame_env() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((640, 480))
    yield
    getattr(display, "quit")()
    getattr(pygame, "quit")()


@pytest.fixture
def settings_manager(tmp_path: Path) -> SettingsManager:
    manager = SettingsManager(settings_dir=tmp_path / "settings")
    manager.load_settings()
    return manager


@pytest.fixture
def menu(settings_manager: SettingsManager) -> SettingsMenu:
    return SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )


def _press_tab(menu: SettingsMenu, category: str) -> None:
    button = menu.get_tab_button(category)
    assert button is not None
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(event)


def test_menu_initializes_default_tab(menu: SettingsMenu) -> None:
    names = [entry["name"] for entry in menu.get_event_history()]
    assert "settings_menu_initialized" in names
    assert menu.active_tab == "video"


def test_toggle_updates_settings_and_events(
    menu: SettingsMenu,
    settings_manager: SettingsManager,
) -> None:
    button = menu.get_control("video", "fullscreen")
    assert button is not None
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    handled = menu.handle_event(event)
    assert handled is True

    profile = settings_manager.load_settings()
    assert profile.video.fullscreen is True

    names = [entry["name"] for entry in menu.get_event_history()]
    assert "value_changed" in names
    assert "value_saved" in names


def test_slider_persists_master_volume(
    settings_manager: SettingsManager,
) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    _press_tab(menu, "audio")
    slider = menu.get_control("audio", "master_volume")
    assert slider is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_HORIZONTAL_SLIDER_MOVED,
            "ui_element": slider,
            "value": 0.35,
        },
    )
    menu.handle_event(event)

    profile = settings_manager.load_settings()
    assert math.isclose(profile.audio.master_volume, 0.35, rel_tol=1e-3)


def test_dropdown_converts_to_int(settings_manager: SettingsManager) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    _press_tab(menu, "accessibility")
    dropdown = menu.get_control("accessibility", "text_scale")
    assert dropdown is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown,
            "text": "150",
        },
    )
    menu.handle_event(event)

    profile = settings_manager.load_settings()
    assert profile.accessibility.text_scale == 150


def test_reset_button_restores_defaults(
    settings_manager: SettingsManager,
) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    _press_tab(menu, "audio")
    slider = menu.get_control("audio", "music_volume")
    assert slider is not None
    change_event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_HORIZONTAL_SLIDER_MOVED,
            "ui_element": slider,
            "value": 0.15,
        },
    )
    menu.handle_event(change_event)

    reset_button = menu.get_reset_button("audio")
    assert reset_button is not None
    reset_event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_BUTTON_PRESSED,
            "ui_element": reset_button,
        },
    )
    menu.handle_event(reset_event)

    profile = settings_manager.load_settings()
    assert math.isclose(profile.audio.music_volume, 0.7, rel_tol=1e-3)

    names = [entry["name"] for entry in menu.get_event_history()]
    assert "reset_completed" in names


def test_tab_selection_records_event(menu: SettingsMenu) -> None:
    _press_tab(menu, "audio")
    names = [entry["name"] for entry in menu.get_event_history()]
    assert "tab_selected" in names


class TelemetrySettingsStub:
    def __init__(self) -> None:
        self.changes: list[dict[str, object]] = []
        self.snapshots: list[AccessibilityProfileSnapshot] = []

    def record_settings_change(
        self,
        *,
        category: str,
        attribute: str,
        change_type: str,
        before_value: object,
        after_value: object,
        snapshot_before: dict[str, object],
        snapshot_after: dict[str, object],
    ) -> None:
        self.changes.append(
            {
                "category": category,
                "attribute": attribute,
                "change_type": change_type,
                "before_value": before_value,
                "after_value": after_value,
                "snapshot_before": snapshot_before,
                "snapshot_after": snapshot_after,
            }
        )

    def record_accessibility_snapshot(
        self, snapshot: AccessibilityProfileSnapshot
    ) -> None:
        self.snapshots.append(snapshot)


def test_settings_change_emits_telemetry(
    settings_manager: SettingsManager,
) -> None:
    telemetry = TelemetrySettingsStub()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=cast(UXTelemetryCollector, telemetry),
    )
    button = menu.get_control("video", "fullscreen")
    assert button is not None
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(event)

    assert telemetry.changes
    payload = telemetry.changes[-1]
    assert payload["category"] == "video"
    assert payload["attribute"] == "fullscreen"
    assert payload["change_type"] in {"value", "error"}


def test_accessibility_motion_dropdown_updates_and_previews(
    settings_manager: SettingsManager,
) -> None:
    telemetry = TelemetrySettingsStub()
    motion = MotionController()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=cast(UXTelemetryCollector, telemetry),
        motion_controller=motion,
    )
    _press_tab(menu, "accessibility")
    dropdown = menu.get_control("accessibility", "motion_reduction_level")
    assert dropdown is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown,
            "text": MotionReductionLevel.MINIMAL.value,
        },
    )
    menu.handle_event(event)

    profile = settings_manager.load_settings()
    assert (
        profile.accessibility.motion_reduction_level
        == MotionReductionLevel.MINIMAL.value
    )
    assert motion.get_level() == MotionReductionLevel.MINIMAL
    assert telemetry.snapshots
    last_snapshot = telemetry.snapshots[-1]
    assert last_snapshot.motion_reduction_level == MotionReductionLevel.MINIMAL


def test_accessibility_ctrl_z_undo_reverts_change(
    settings_manager: SettingsManager,
) -> None:
    telemetry = TelemetrySettingsStub()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=cast(UXTelemetryCollector, telemetry),
    )
    _press_tab(menu, "accessibility")
    dropdown = menu.get_control("accessibility", "colorblind_mode")
    assert dropdown is not None
    change_event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown,
            "text": ColorblindMode.PROTANOPIA.value,
        },
    )
    menu.handle_event(change_event)

    profile_after_change = settings_manager.load_settings()
    assert profile_after_change.accessibility.colorblind_mode == (
        ColorblindMode.PROTANOPIA.value
    )

    undo_event = pygame.event.Event(
        pygame.KEYDOWN,
        {
            "key": getattr(pygame, "K_z"),
            "mod": getattr(pygame, "KMOD_CTRL"),
        },
    )
    handled = menu.handle_event(undo_event)
    assert handled is True

    profile = settings_manager.load_settings()
    assert profile.accessibility.colorblind_mode == ColorblindMode.OFF.value
    assert telemetry.snapshots
    assert telemetry.snapshots[-1].colorblind_mode == ColorblindMode.OFF
