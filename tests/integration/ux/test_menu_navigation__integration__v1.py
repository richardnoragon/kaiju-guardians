"""Integration coverage for beta main menu navigation flows."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import pygame_gui
import pytest

from kaiju_guardians.core.state import GameState
from kaiju_guardians.ui.menus.main_menu import MainMenu, MenuAction
from kaiju_guardians.utils.pygame_compat import pygame
from tests.helpers.ux_runtime import build_runtime

pytestmark = pytest.mark.integration

USEREVENT = getattr(pygame, "USEREVENT")


def _press_button(menu: MainMenu, action: MenuAction) -> None:
    button = menu.get_button(action)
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
    runtime, telemetry, _exporter, state_manager = build_runtime(
        tmp_path / "settings",
        tmp_path / "telemetry",
    )
    menu = MainMenu(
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

    _press_button(menu, MenuAction.STORY)
    record_test_event(
        "story_mode_invoked",
        transition_count=len(state_manager.transitions),
    )
    assert state_manager.transitions
    assert state_manager.transitions[-1][0] is GameState.IN_GAME
    story_transition_count = len(state_manager.transitions)

    menu.reset()
    menu.show()
    _press_button(menu, MenuAction.ARCADE)
    record_test_event(
        "arcade_mode_invoked",
        transition_count=len(state_manager.transitions),
    )
    assert len(state_manager.transitions) > story_transition_count
    arcade_transition_count = len(state_manager.transitions)

    menu.reset()
    menu.show()
    _press_button(menu, MenuAction.TUTORIAL)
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
