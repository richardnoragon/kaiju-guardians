"""Integration coverage for beta main menu navigation flows.

Updated 2025-12-24: Migrated to MainMenuV2 as primary implementation.
Legacy MainMenu tests preserved in test_main_menu_legacy__integration__v1.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Union

import pygame_gui
import pytest

from kaiju_guardians.core.state import GameState
from kaiju_guardians.ui.menus import GameMode, MainMenuV2, MenuAction
from kaiju_guardians.utils.pygame_compat import pygame
from tests.helpers.ux_runtime import build_runtime

pytestmark = pytest.mark.integration

USEREVENT = getattr(pygame, "USEREVENT")


def _press_button(menu: MainMenuV2, action: MenuAction) -> None:
    """Press an action button on the menu."""
    button = menu.get_button(action)
    if button is None:
        pytest.fail(f"Button for action {action} not found")
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    assert menu.handle_event(event) is True


def _press_mode_button(menu: MainMenuV2, mode: GameMode) -> None:
    """Press a game mode button on the menu."""
    button = menu.get_mode_button(mode)
    if button is None:
        pytest.fail(f"Button for mode {mode} not found")
    event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    assert menu.handle_event(event) is True


def test_main_menu_triggers_runtime_callbacks(
    _pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    """Test that MainMenuV2 triggers runtime callbacks correctly."""
    runtime, telemetry, _exporter, state_manager = build_runtime(
        tmp_path / "settings",
        tmp_path / "telemetry",
    )
    menu = MainMenuV2(
        (1280, 720),
        telemetry=telemetry,
        callbacks={
            MenuAction.STORY: runtime.launch_story_mode,
            MenuAction.ARCADE: runtime.launch_arcade_mode,
            MenuAction.TUTORIAL: runtime.launch_tutorial,
        },
        event_logger=lambda event: record_test_event(
            "main_menu_event",
            name=event.name,
            view=event.view,
        ),
    )

    record_test_event("menu_navigation_test_start")

    # Test Story Mode (using mode button)
    _press_mode_button(menu, GameMode.STORY_SINGLE)
    record_test_event(
        "story_mode_invoked",
        transition_count=len(state_manager.transitions),
    )
    assert state_manager.transitions
    assert state_manager.transitions[-1][0] is GameState.IN_GAME
    story_transition_count = len(state_manager.transitions)

    menu.reset()
    menu.show()

    # Test Arcade Mode
    _press_mode_button(menu, GameMode.ARCADE)
    record_test_event(
        "arcade_mode_invoked",
        transition_count=len(state_manager.transitions),
    )
    assert len(state_manager.transitions) > story_transition_count
    arcade_transition_count = len(state_manager.transitions)

    menu.reset()
    menu.show()

    # Test Tutorial Mode
    _press_mode_button(menu, GameMode.TUTORIAL)
    outcome = runtime.get_tutorial_outcome()
    record_test_event(
        "tutorial_launch_completed",
        completed=bool(outcome and outcome.completed),
    )
    assert outcome is not None and outcome.completed is True
    assert len(state_manager.transitions) > arcade_transition_count

    metric = telemetry.active_metric
    assert metric is not None
    targets = {transition.target for transition in metric.menu_transitions}
    assert {"story", "arcade", "tutorial"}.issubset(targets)
    assert metric.menu_navigation_clicks >= 3
    assert metric.tutorial_completion_time_ms > 0

    tutorial_duration = metric.tutorial_completion_time_ms
    duration_seconds = max(1, tutorial_duration // 1000 + 1)
    telemetry.end_session(
        duration_seconds=duration_seconds,
        tutorial_completion_time_ms=tutorial_duration,
        flush=False,
    )
    record_test_event("menu_navigation_test_complete")
    assert telemetry.active_metric is None


def test_main_menu_character_selection_integration(
    _pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    """Test MainMenuV2 character selection with runtime integration."""
    from kaiju_guardians.utils.pygame_compat import pygame

    K_RIGHT = getattr(pygame, "K_RIGHT", 275)
    K_LEFT = getattr(pygame, "K_LEFT", 276)
    KEYDOWN = getattr(pygame, "KEYDOWN", 768)

    runtime, telemetry, _exporter, state_manager = build_runtime(
        tmp_path / "settings",
        tmp_path / "telemetry",
    )

    menu = MainMenuV2(
        (1280, 720),
        telemetry=telemetry,
        callbacks={
            MenuAction.STORY: runtime.launch_story_mode,
        },
        event_logger=lambda event: record_test_event(
            "character_selection_event",
            name=event.name,
            view=event.view,
        ),
    )

    record_test_event("character_selection_test_start")

    # No character selected initially
    assert menu.selected_character is None

    # Select first character with right arrow
    key_event = pygame.event.Event(KEYDOWN, {"key": K_RIGHT})
    menu.handle_event(key_event)

    first_character = menu.selected_character
    assert first_character is not None
    record_test_event("first_character_selected", character=first_character)

    # Navigate to next character
    menu.handle_event(pygame.event.Event(KEYDOWN, {"key": K_RIGHT}))
    second_character = menu.selected_character
    assert second_character is not None
    assert second_character != first_character
    record_test_event("second_character_selected", character=second_character)

    # Navigate back
    menu.handle_event(pygame.event.Event(KEYDOWN, {"key": K_LEFT}))
    assert menu.selected_character == first_character

    # Start game with selected character
    _press_mode_button(menu, GameMode.STORY_SINGLE)

    assert menu.selected_mode == GameMode.STORY_SINGLE
    assert menu.visible is False

    record_test_event("character_selection_test_complete")
