"""Unit tests for the pygame_gui-backed main menu (LEGACY).

NOTE: This test file validates the deprecated MainMenu class.
New tests should use test_main_menu_v2__unit__v1.py instead.
"""

from __future__ import annotations

import os
import warnings
from typing import Iterator, List, Optional

import pytest

from kaiju_guardians.ui.menus.main_menu import (
    K_ESCAPE,
    KEYDOWN,
    USEREVENT,
    MainMenu,
    MainMenuEvent,
    MenuAction,
    pygame_gui,
)
from kaiju_guardians.utils.pygame_compat import pygame

pytestmark = [
    pytest.mark.filterwarnings(
        "ignore:Finding font with id.*noto_sans_bold_aa_14:UserWarning:"
        "pygame_gui.core.ui_font_dictionary:0"
    ),
    # Ignore deprecation warnings for MainMenu in these legacy tests
    pytest.mark.filterwarnings("ignore:MainMenu is deprecated:DeprecationWarning"),
]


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


@pytest.fixture(name="menu")
def menu_fixture() -> MainMenu:
    # Reset deprecation warning state for consistent test behavior
    MainMenu._deprecation_warning_issued = True  # Suppress during fixture
    return MainMenu(resolution=(640, 480))


class StubSettingsMenu:
    def __init__(self) -> None:
        self.visible = False
        self.handled_events: List[pygame.event.Event] = []
        self.update_calls: List[float] = []
        self.render_calls: List[pygame.Surface] = []

    def show(self) -> None:
        self.visible = True

    def hide(self) -> None:
        self.visible = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        self.handled_events.append(event)
        return False

    def update(self, delta: float) -> None:
        self.update_calls.append(delta)

    def render(self, surface: pygame.Surface) -> None:
        self.render_calls.append(surface)


def _press_button(menu: MainMenu, action: MenuAction) -> None:
    button = menu.get_button(action)
    press_event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(press_event)


def test_main_menu_creates_expected_buttons(menu: MainMenu) -> None:
    expected = {
        MenuAction.STORY,
        MenuAction.ARCADE,
        MenuAction.SETTINGS,
        MenuAction.TUTORIAL,
        MenuAction.QUIT,
    }
    created = {action for action in expected if menu.get_button(action)}
    assert created == expected


def test_button_press_invokes_callback_and_records_events() -> None:
    events: List[dict] = []
    called: List[str] = []

    def record_event(event: MainMenuEvent) -> None:
        events.append(event.to_dict())

    def start_story() -> bool:
        called.append("story")
        return True

    menu = MainMenu(
        resolution=(640, 480),
        callbacks={MenuAction.STORY: start_story},
        event_logger=record_event,
    )

    _press_button(menu, MenuAction.STORY)
    menu.update(0.016)

    assert called == ["story"]
    names = [entry["name"] for entry in events]
    assert "button_pressed" in names
    assert "callback_handled" in names
    assert not menu.visible


def test_escape_returns_to_root_view() -> None:
    menu = MainMenu(
        resolution=(640, 480),
        callbacks={MenuAction.SETTINGS: lambda: False},
    )

    _press_button(menu, MenuAction.SETTINGS)
    menu.update(0.016)
    assert menu.current_view == "settings"

    escape_event = pygame.event.Event(KEYDOWN, {"key": K_ESCAPE})
    handled = menu.handle_event(escape_event)
    menu.update(0)

    assert handled is True
    assert menu.current_view == "root"
    history = [entry["name"] for entry in menu.get_event_history()]
    assert "escape_to_main_menu" in history


def test_story_button_uses_default_loader(monkeypatch) -> None:
    invoked: List[str] = []

    def fake_loader() -> bool:
        invoked.append("story")
        return True

    monkeypatch.setattr(
        "kaiju_guardians.ui.menus.main_menu.story_mode_loader",
        fake_loader,
    )

    menu = MainMenu(resolution=(640, 480))
    _press_button(menu, MenuAction.STORY)

    assert invoked == ["story"]
    assert menu.visible is False


def test_settings_button_switches_to_overlay(monkeypatch) -> None:
    stub_menu = StubSettingsMenu()
    monkeypatch.setattr(
        "kaiju_guardians.ui.menus.main_menu.get_settings_menu",
        lambda: stub_menu,
    )

    menu = MainMenu(
        resolution=(640, 480),
        callbacks={MenuAction.SETTINGS: lambda: True},
    )

    _press_button(menu, MenuAction.SETTINGS)

    assert menu.current_view == "settings"
    assert stub_menu.visible is True
    names = [entry["name"] for entry in menu.get_event_history()]
    assert "view_changed" in names


def test_escape_from_settings_returns_to_root(monkeypatch) -> None:
    stub_menu = StubSettingsMenu()
    monkeypatch.setattr(
        "kaiju_guardians.ui.menus.main_menu.get_settings_menu",
        lambda: stub_menu,
    )

    menu = MainMenu(
        resolution=(640, 480),
        callbacks={MenuAction.SETTINGS: lambda: True},
    )

    _press_button(menu, MenuAction.SETTINGS)
    escape_event = pygame.event.Event(KEYDOWN, {"key": K_ESCAPE})

    handled = menu.handle_event(escape_event)

    assert handled is True
    assert menu.current_view == "root"
    assert stub_menu.visible is False


class TelemetryStub:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def record_menu_transition(
        self,
        *,
        target: str,
        source_view: str,
        duration_ms: int,
        handled: bool,
        result_view: str,
        metadata: Optional[dict[str, object]] = None,
    ) -> None:
        self.calls.append(
            {
                "target": target,
                "source_view": source_view,
                "duration_ms": duration_ms,
                "handled": handled,
                "result_view": result_view,
                "metadata": metadata,
            }
        )


def test_menu_records_telemetry_on_navigation(monkeypatch) -> None:
    stub_menu = StubSettingsMenu()
    monkeypatch.setattr(
        "kaiju_guardians.ui.menus.main_menu.get_settings_menu",
        lambda: stub_menu,
    )
    telemetry = TelemetryStub()

    menu = MainMenu(
        resolution=(640, 480),
        callbacks={MenuAction.SETTINGS: lambda: True},
        telemetry=telemetry,
    )

    _press_button(menu, MenuAction.SETTINGS)

    assert telemetry.calls
    payload = telemetry.calls[0]
    assert payload["target"] == "settings"
    assert payload["source_view"] == "root"
    assert payload["result_view"] == "settings"
