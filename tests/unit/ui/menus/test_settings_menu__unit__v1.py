"""Unit coverage for the settings menu bindings."""

from __future__ import annotations

import os
from typing import Iterator

import pytest

from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.ui.menus.settings_menu import SettingsMenu, pygame_gui
from kaiju_guardians.utils.pygame_compat import pygame

USEREVENT = pygame.USEREVENT


@pytest.fixture(scope="module", autouse=True)
def _setup_pygame() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((640, 480))
    yield
    getattr(display, "quit")()
    getattr(pygame, "quit")()


@pytest.fixture
def settings_manager(tmp_path) -> SettingsManager:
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
    assert profile.audio.master_volume == pytest.approx(0.35, rel=1e-3)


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
    assert profile.audio.music_volume == pytest.approx(0.7, rel=1e-3)

    names = [entry["name"] for entry in menu.get_event_history()]
    assert "reset_completed" in names


def test_tab_selection_records_event(menu: SettingsMenu) -> None:
    _press_tab(menu, "audio")
    names = [entry["name"] for entry in menu.get_event_history()]
    assert "tab_selected" in names


class TelemetrySettingsStub:
    def __init__(self) -> None:
        self.changes: list[dict[str, object]] = []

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


def test_settings_change_emits_telemetry(
    settings_manager: SettingsManager,
) -> None:
    telemetry = TelemetrySettingsStub()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=telemetry,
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


def test_undo_reverts_last_change(settings_manager: SettingsManager) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    
    # Initially can't undo
    assert not menu.can_undo()
    
    # Change a setting
    button = menu.get_control("video", "fullscreen")
    assert button is not None
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(event)
    
    # Verify change was applied
    profile = settings_manager.load_settings()
    assert profile.video.fullscreen is True
    
    # Now can undo
    assert menu.can_undo()
    
    # Undo the change
    success = menu.undo_last_change()
    assert success is True
    
    # Verify change was reverted
    profile = settings_manager.load_settings()
    assert profile.video.fullscreen is False
    
    # Can't undo anymore
    assert not menu.can_undo()


def test_undo_with_keyboard_shortcut(settings_manager: SettingsManager) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    
    # Change a setting
    _press_tab(menu, "audio")
    slider = menu.get_control("audio", "master_volume")
    assert slider is not None
    change_event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_HORIZONTAL_SLIDER_MOVED,
            "ui_element": slider,
            "value": 0.35,
        },
    )
    menu.handle_event(change_event)
    
    # Verify change
    profile = settings_manager.load_settings()
    assert profile.audio.master_volume == pytest.approx(0.35, rel=1e-3)
    
    # Press Ctrl+Z
    undo_event = pygame.event.Event(
        pygame.KEYDOWN,
        {"key": pygame.K_z, "mod": pygame.KMOD_CTRL},
    )
    consumed = menu.handle_event(undo_event)
    assert consumed is True
    
    # Verify undo
    profile = settings_manager.load_settings()
    assert profile.audio.master_volume == pytest.approx(0.8, rel=1e-3)


def test_undo_emits_telemetry(settings_manager: SettingsManager) -> None:
    telemetry = TelemetrySettingsStub()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=telemetry,
    )
    
    # Change a setting
    button = menu.get_control("video", "vsync")
    assert button is not None
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(event)
    
    # Undo the change
    menu.undo_last_change()
    
    # Check telemetry was recorded for undo
    assert len(telemetry.changes) >= 2
    undo_event = telemetry.changes[-1]
    assert undo_event["change_type"] == "undo"
    assert undo_event["category"] == "video"
    assert undo_event["attribute"] == "vsync"


def test_undo_multiple_changes(settings_manager: SettingsManager) -> None:
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
    )
    
    # Make multiple changes
    _press_tab(menu, "accessibility")
    
    # Change 1: colorblind mode
    dropdown = menu.get_control("accessibility", "colorblind_mode")
    assert dropdown is not None
    event1 = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown,
            "text": "protanopia",
        },
    )
    menu.handle_event(event1)
    
    # Change 2: text scale
    dropdown2 = menu.get_control("accessibility", "text_scale")
    assert dropdown2 is not None
    event2 = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown2,
            "text": "150",
        },
    )
    menu.handle_event(event2)
    
    # Verify both changes
    profile = settings_manager.load_settings()
    assert profile.accessibility.colorblind_mode == "protanopia"
    assert profile.accessibility.text_scale == 150
    
    # Undo text scale
    menu.undo_last_change()
    profile = settings_manager.load_settings()
    assert profile.accessibility.text_scale == 100
    assert profile.accessibility.colorblind_mode == "protanopia"
    
    # Undo colorblind mode
    menu.undo_last_change()
    profile = settings_manager.load_settings()
    assert profile.accessibility.colorblind_mode == "off"


def test_accessibility_changes_update_telemetry_snapshot(
    settings_manager: SettingsManager,
) -> None:
    telemetry = TelemetrySettingsStub()
    menu = SettingsMenu(
        resolution=(640, 480),
        settings_manager=settings_manager,
        telemetry=telemetry,
    )
    
    _press_tab(menu, "accessibility")
    
    # Change accessibility setting
    dropdown = menu.get_control("accessibility", "colorblind_mode")
    assert dropdown is not None
    event = pygame.event.Event(
        USEREVENT,
        {
            "user_type": pygame_gui.UI_DROP_DOWN_MENU_CHANGED,
            "ui_element": dropdown,
            "text": "deuteranopia",
        },
    )
    menu.handle_event(event)
    
    # Verify telemetry was recorded with accessibility snapshot
    assert telemetry.changes
    payload = telemetry.changes[-1]
    assert payload["category"] == "accessibility"
    assert payload["attribute"] == "colorblind_mode"
    assert payload["snapshot_after"]["colorblind_mode"] == "deuteranopia"
