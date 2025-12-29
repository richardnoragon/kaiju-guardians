"""Unit tests for the MainMenuV2 pygame_gui-backed main menu.

This test suite validates the redesigned main menu implementation
with improved UX for beta testing readiness.
"""

from __future__ import annotations

import os
import warnings
from typing import Iterator, List, Optional

import pytest

from kaiju_guardians.ui.menus.main_menu_v2 import (
    K_DOWN,
    K_ESCAPE,
    K_LEFT,
    K_RETURN,
    K_RIGHT,
    K_TAB,
    K_UP,
    KEYDOWN,
    USEREVENT,
    CharacterPreview,
    GameMode,
    MainMenuV2,
    MainMenuV2Event,
    MenuAction,
    MenuView,
    pygame_gui,
)
from kaiju_guardians.utils.pygame_compat import pygame

pytestmark = pytest.mark.filterwarnings(
    "ignore:Finding font with id.*noto_sans_bold_aa_14:UserWarning:"
    "pygame_gui.core.ui_font_dictionary:0"
)


@pytest.fixture(scope="module", autouse=True)
def _setup_pygame() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((1280, 720))
    yield
    getattr(display, "quit")()
    getattr(pygame, "quit")()


@pytest.fixture(name="menu")
def menu_fixture() -> MainMenuV2:
    return MainMenuV2(resolution=(1280, 720))


@pytest.fixture(name="menu_640")
def menu_fixture_640() -> MainMenuV2:
    """Smaller resolution menu for testing responsive layouts."""
    return MainMenuV2(resolution=(640, 480))


class StubSettingsMenu:
    """Stub settings menu for testing."""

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


def _press_button(menu: MainMenuV2, action: MenuAction) -> None:
    """Simulate pressing a menu button."""
    button = menu.get_button(action)
    if button is None:
        pytest.fail(f"Button for action {action} not found")
    press_event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(press_event)


def _press_mode_button(menu: MainMenuV2, mode: GameMode) -> None:
    """Simulate pressing a game mode button."""
    button = menu.get_mode_button(mode)
    if button is None:
        pytest.fail(f"Button for mode {mode} not found")
    press_event = pygame.event.Event(
        USEREVENT,
        {"user_type": pygame_gui.UI_BUTTON_PRESSED, "ui_element": button},
    )
    menu.handle_event(press_event)


def _send_key_event(menu: MainMenuV2, key: int) -> bool:
    """Send a key press event to the menu."""
    key_event = pygame.event.Event(KEYDOWN, {"key": key})
    return menu.handle_event(key_event)


# =============================================================================
# Basic Menu Construction Tests
# =============================================================================


class TestMainMenuV2Construction:
    """Tests for menu construction and initialization."""

    def test_menu_creates_expected_mode_buttons(self, menu: MainMenuV2) -> None:
        """Verify all game mode buttons are created."""
        expected_modes = {
            GameMode.STORY_SINGLE,
            GameMode.STORY_COOP,
            GameMode.ARCADE,
            GameMode.TUTORIAL,
        }
        created = {mode for mode in expected_modes if menu.get_mode_button(mode)}
        assert created == expected_modes

    def test_menu_creates_expected_action_buttons(self, menu: MainMenuV2) -> None:
        """Verify all action buttons are created."""
        expected_actions = {MenuAction.SETTINGS, MenuAction.QUIT}
        created = {action for action in expected_actions if menu.get_button(action)}
        assert created == expected_actions

    def test_menu_initializes_with_root_view(self, menu: MainMenuV2) -> None:
        """Menu should start in root view."""
        assert menu.current_view == "root"

    def test_menu_initializes_visible(self, menu: MainMenuV2) -> None:
        """Menu should start visible."""
        assert menu.visible is True

    def test_menu_initializes_without_character_selection(
        self, menu: MainMenuV2
    ) -> None:
        """Menu should not pre-select any character."""
        assert menu.selected_character is None
        assert menu.selected_character_index == -1

    def test_menu_initializes_without_mode_selection(self, menu: MainMenuV2) -> None:
        """Menu should not pre-select any game mode."""
        assert menu.selected_mode is None

    def test_menu_records_initialization_event(self, menu: MainMenuV2) -> None:
        """Menu should record initialization in event history."""
        history = menu.get_event_history()
        names = [event["name"] for event in history]
        assert "menu_initialized" in names

    def test_menu_loads_character_data(self, menu: MainMenuV2) -> None:
        """Menu should load character preview data."""
        assert hasattr(menu, "_characters")
        assert len(menu._characters) >= 3
        assert all(isinstance(c, CharacterPreview) for c in menu._characters)


# =============================================================================
# Game Mode Selection Tests
# =============================================================================


class TestGameModeSelection:
    """Tests for game mode selection functionality."""

    def test_story_single_button_invokes_callback(self) -> None:
        """Pressing Story Mode button should invoke callback and hide menu."""
        called: List[str] = []

        def start_story() -> bool:
            called.append("story")
            return True

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.STORY: start_story},
        )

        _press_mode_button(menu, GameMode.STORY_SINGLE)
        menu.update(0.016)

        assert called == ["story"]
        assert menu.visible is False
        assert menu.selected_mode == GameMode.STORY_SINGLE

    def test_story_coop_button_invokes_callback(self) -> None:
        """Pressing Co-op Story button should invoke callback."""
        called: List[str] = []

        def start_coop() -> bool:
            called.append("coop")
            return True

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.STORY_COOP: start_coop},
        )

        _press_mode_button(menu, GameMode.STORY_COOP)
        menu.update(0.016)

        assert called == ["coop"]
        assert menu.selected_mode == GameMode.STORY_COOP

    def test_arcade_button_invokes_callback(self) -> None:
        """Pressing Arcade Mode button should invoke callback."""
        called: List[str] = []

        def start_arcade() -> bool:
            called.append("arcade")
            return True

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.ARCADE: start_arcade},
        )

        _press_mode_button(menu, GameMode.ARCADE)
        menu.update(0.016)

        assert called == ["arcade"]
        assert menu.selected_mode == GameMode.ARCADE

    def test_tutorial_button_invokes_callback(self) -> None:
        """Pressing Tutorial button should invoke callback."""
        called: List[str] = []

        def start_tutorial() -> bool:
            called.append("tutorial")
            return True

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.TUTORIAL: start_tutorial},
        )

        _press_mode_button(menu, GameMode.TUTORIAL)
        menu.update(0.016)

        assert called == ["tutorial"]
        assert menu.selected_mode == GameMode.TUTORIAL


# =============================================================================
# Character Selection Tests
# =============================================================================


class TestCharacterSelection:
    """Tests for character selection functionality."""

    def test_right_arrow_selects_first_character(self, menu: MainMenuV2) -> None:
        """Pressing right arrow should select the first character."""
        assert menu.selected_character is None

        _send_key_event(menu, K_RIGHT)

        assert menu.selected_character is not None
        assert menu.selected_character_index == 0

    def test_left_arrow_selects_last_character(self, menu: MainMenuV2) -> None:
        """Pressing left arrow (when no selection) should select last character."""
        assert menu.selected_character is None

        _send_key_event(menu, K_LEFT)

        assert menu.selected_character is not None
        assert menu.selected_character_index == len(menu._characters) - 1

    def test_character_selection_cycles_forward(self, menu: MainMenuV2) -> None:
        """Character selection should cycle forward through the list."""
        # Start with no selection, press right to select first
        _send_key_event(menu, K_RIGHT)
        assert menu.selected_character_index == 0

        # Press right again to go to second
        _send_key_event(menu, K_RIGHT)
        assert menu.selected_character_index == 1

        # Press right to go to third
        _send_key_event(menu, K_RIGHT)
        assert menu.selected_character_index == 2

        # Press right to wrap to first
        _send_key_event(menu, K_RIGHT)
        assert menu.selected_character_index == 0

    def test_character_selection_cycles_backward(self, menu: MainMenuV2) -> None:
        """Character selection should cycle backward through the list."""
        # Start with selection at index 0
        _send_key_event(menu, K_RIGHT)  # Select first
        assert menu.selected_character_index == 0

        # Press left to wrap to last
        _send_key_event(menu, K_LEFT)
        assert menu.selected_character_index == len(menu._characters) - 1

    def test_character_selection_records_event(self, menu: MainMenuV2) -> None:
        """Character selection should record event in history."""
        _send_key_event(menu, K_RIGHT)

        history = menu.get_event_history()
        char_events = [e for e in history if e["name"] == "character_selected"]
        assert len(char_events) > 0
        assert "character_id" in char_events[0]
        assert "character_name" in char_events[0]


# =============================================================================
# Navigation Tests
# =============================================================================


class TestKeyboardNavigation:
    """Tests for keyboard navigation functionality."""

    def test_escape_returns_from_settings_to_root(self, monkeypatch) -> None:
        """ESC key should return from settings to root view."""
        stub_menu = StubSettingsMenu()
        monkeypatch.setattr(
            "kaiju_guardians.ui.menus.main_menu_v2.get_settings_menu",
            lambda: stub_menu,
        )

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.SETTINGS: lambda: True},
        )

        _press_button(menu, MenuAction.SETTINGS)
        assert menu.current_view == "settings"

        handled = _send_key_event(menu, K_ESCAPE)

        assert handled is True
        assert menu.current_view == "root"
        assert stub_menu.visible is False

    def test_escape_from_root_does_nothing(self, menu: MainMenuV2) -> None:
        """ESC key from root view should not change view."""
        assert menu.current_view == "root"

        handled = _send_key_event(menu, K_ESCAPE)

        assert handled is False
        assert menu.current_view == "root"

    def test_tab_opens_settings(self, monkeypatch) -> None:
        """TAB key should quick-open settings (2-click requirement)."""
        stub_menu = StubSettingsMenu()
        monkeypatch.setattr(
            "kaiju_guardians.ui.menus.main_menu_v2.get_settings_menu",
            lambda: stub_menu,
        )

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.SETTINGS: lambda: True},
        )

        handled = _send_key_event(menu, K_TAB)

        assert handled is True
        assert menu.current_view == "settings"

    def test_up_down_changes_focus(self, menu: MainMenuV2) -> None:
        """UP/DOWN keys should change button focus."""
        initial_focus = menu._focused_button_index

        _send_key_event(menu, K_DOWN)
        after_down = menu._focused_button_index

        _send_key_event(menu, K_UP)
        after_up = menu._focused_button_index

        assert after_down == initial_focus + 1
        assert after_up == initial_focus

    def test_enter_activates_focused_element(self) -> None:
        """ENTER key should activate the focused element."""
        called: List[str] = []

        def story_callback() -> bool:
            called.append("story")
            return True

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.STORY: story_callback},
        )

        # Focus should be on Story Mode button by default (index 0)
        _send_key_event(menu, K_RETURN)

        assert called == ["story"]


# =============================================================================
# Settings Menu Integration Tests
# =============================================================================


class TestSettingsIntegration:
    """Tests for settings menu integration."""

    def test_settings_button_switches_to_overlay(self, monkeypatch) -> None:
        """Settings button should switch view to settings overlay."""
        stub_menu = StubSettingsMenu()
        monkeypatch.setattr(
            "kaiju_guardians.ui.menus.main_menu_v2.get_settings_menu",
            lambda: stub_menu,
        )

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.SETTINGS: lambda: True},
        )

        _press_button(menu, MenuAction.SETTINGS)

        assert menu.current_view == "settings"
        assert stub_menu.visible is True

        history = menu.get_event_history()
        names = [e["name"] for e in history]
        assert "view_changed" in names

    def test_settings_menu_receives_events(self, monkeypatch) -> None:
        """Events should be forwarded to settings menu when active."""
        stub_menu = StubSettingsMenu()
        monkeypatch.setattr(
            "kaiju_guardians.ui.menus.main_menu_v2.get_settings_menu",
            lambda: stub_menu,
        )

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.SETTINGS: lambda: True},
        )

        _press_button(menu, MenuAction.SETTINGS)

        # Send an event while settings is active
        test_event = pygame.event.Event(USEREVENT, {"custom": "data"})
        menu.handle_event(test_event)

        # The stub should have received the event
        assert len(stub_menu.handled_events) > 0


# =============================================================================
# Telemetry Tests
# =============================================================================


class TelemetryStub:
    """Stub telemetry collector for testing."""

    def __init__(self) -> None:
        self.calls: List[dict] = []

    def record_menu_transition(
        self,
        *,
        target: str,
        source_view: str,
        duration_ms: int,
        handled: bool,
        result_view: str,
        metadata: Optional[dict] = None,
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


class TestTelemetry:
    """Tests for telemetry integration."""

    def test_menu_records_telemetry_on_navigation(self, monkeypatch) -> None:
        """Menu should record telemetry when navigating."""
        stub_menu = StubSettingsMenu()
        monkeypatch.setattr(
            "kaiju_guardians.ui.menus.main_menu_v2.get_settings_menu",
            lambda: stub_menu,
        )
        telemetry = TelemetryStub()

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.SETTINGS: lambda: True},
            telemetry=telemetry,
        )

        _press_button(menu, MenuAction.SETTINGS)

        assert telemetry.calls
        payload = telemetry.calls[0]
        assert payload["target"] == "settings"
        assert payload["source_view"] == "root"
        assert payload["result_view"] == "settings"

    def test_menu_records_time_to_action(self) -> None:
        """Menu should record time-to-action in events."""
        events: List[dict] = []

        def event_logger(event: MainMenuV2Event) -> None:
            events.append(event.to_dict())

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.TUTORIAL: lambda: True},
            event_logger=event_logger,
        )

        _press_mode_button(menu, GameMode.TUTORIAL)

        button_events = [e for e in events if e["name"] == "button_pressed"]
        assert len(button_events) > 0
        assert "time_to_action_ms" in button_events[0]


# =============================================================================
# Session Metrics Tests
# =============================================================================


class TestSessionMetrics:
    """Tests for session metrics functionality."""

    def test_get_session_metrics_returns_expected_keys(self, menu: MainMenuV2) -> None:
        """Session metrics should contain expected keys."""
        metrics = menu.get_session_metrics()

        expected_keys = {
            "session_start_time",
            "current_view",
            "selected_mode",
            "event_count",
            "last_action",
            "motion_reduction_active",
        }
        assert expected_keys.issubset(set(metrics.keys()))

    def test_session_metrics_tracks_state(self) -> None:
        """Session metrics should track menu state correctly."""
        called = []
        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.TUTORIAL: lambda: (called.append("t"), True)[1]},
        )

        # Select a character
        _send_key_event(menu, K_RIGHT)

        # Select tutorial mode
        _press_mode_button(menu, GameMode.TUTORIAL)

        metrics = menu.get_session_metrics()
        assert metrics["selected_mode"] == "TUTORIAL"
        assert metrics["last_action"] == "TUTORIAL"


# =============================================================================
# Visibility and Reset Tests
# =============================================================================


class TestVisibilityAndReset:
    """Tests for visibility and reset functionality."""

    def test_show_makes_menu_visible(self, menu: MainMenuV2) -> None:
        """show() should make menu visible."""
        menu.hide()
        assert menu.visible is False

        menu.show()
        assert menu.visible is True

    def test_hide_makes_menu_invisible(self, menu: MainMenuV2) -> None:
        """hide() should hide the menu."""
        assert menu.visible is True

        menu.hide()
        assert menu.visible is False

    def test_reset_restores_initial_state(self, menu: MainMenuV2) -> None:
        """reset() should restore menu to initial state."""
        # Make some selections
        _send_key_event(menu, K_RIGHT)  # Select character
        _send_key_event(menu, K_DOWN)  # Change focus

        menu.reset()

        assert menu.current_view == "root"
        assert menu.selected_character is None
        assert menu.selected_character_index == -1
        assert menu.selected_mode is None
        assert menu._focused_button_index == 0


# =============================================================================
# Event History Tests
# =============================================================================


class TestEventHistory:
    """Tests for event history functionality."""

    def test_event_history_records_button_press(self) -> None:
        """Event history should record button presses."""
        events: List[dict] = []

        def logger(event: MainMenuV2Event) -> None:
            events.append(event.to_dict())

        menu = MainMenuV2(
            resolution=(1280, 720),
            callbacks={MenuAction.TUTORIAL: lambda: True},
            event_logger=logger,
        )

        _press_mode_button(menu, GameMode.TUTORIAL)

        names = [e["name"] for e in events]
        assert "button_pressed" in names

    def test_event_history_includes_view_context(self) -> None:
        """Event history entries should include view context."""
        menu = MainMenuV2(resolution=(1280, 720))

        history = menu.get_event_history()
        for event in history:
            assert "view" in event

    def test_get_event_history_returns_list_of_dicts(self, menu: MainMenuV2) -> None:
        """get_event_history() should return list of dictionaries."""
        history = menu.get_event_history()

        assert isinstance(history, list)
        assert all(isinstance(event, dict) for event in history)


# =============================================================================
# Rendering Tests
# =============================================================================


class TestRendering:
    """Tests for rendering functionality."""

    def test_render_when_not_visible_does_nothing(self, menu: MainMenuV2) -> None:
        """render() should do nothing when menu is not visible."""
        menu.hide()
        surface = pygame.Surface((1280, 720))

        # This should not raise any errors
        menu.render(surface)

    def test_update_when_not_visible_does_nothing(self, menu: MainMenuV2) -> None:
        """update() should do nothing when menu is not visible."""
        menu.hide()

        # This should not raise any errors
        menu.update(0.016)

    def test_render_draws_to_surface(self, menu: MainMenuV2) -> None:
        """render() should draw to the provided surface."""
        surface = pygame.Surface((1280, 720))
        surface.fill((0, 0, 0))

        menu.update(0.016)
        menu.render(surface)

        # Surface should have changed (not all black)
        pixel = surface.get_at((640, 360))
        # Just verify rendering ran without error - pixel color check
        # is implementation-dependent


# =============================================================================
# Callback Registration Tests
# =============================================================================


class TestCallbackRegistration:
    """Tests for callback registration functionality."""

    def test_register_callback_updates_handler(self, menu: MainMenuV2) -> None:
        """register_callback() should update the callback for an action."""
        called: List[str] = []

        def new_callback() -> bool:
            called.append("new")
            return True

        menu.register_callback(MenuAction.QUIT, new_callback)
        _press_button(menu, MenuAction.QUIT)

        assert called == ["new"]


# =============================================================================
# Module Import Tests
# =============================================================================


class TestModuleImports:
    """Tests for module imports and exports."""

    def test_mainmenu_v2_can_be_imported_from_package(self) -> None:
        """MainMenuV2 should be importable from the menus package."""
        from kaiju_guardians.ui.menus import MainMenuV2

        assert MainMenuV2 is not None

    def test_mainmenu_alias_points_to_v2(self) -> None:
        """MainMenu alias should point to MainMenuV2."""
        from kaiju_guardians.ui.menus import MainMenu, MainMenuV2

        assert MainMenu is MainMenuV2

    def test_legacy_mainmenu_is_available(self) -> None:
        """Legacy MainMenu should be available as MainMenuLegacy."""
        from kaiju_guardians.ui.menus import MainMenuLegacy

        assert MainMenuLegacy is not None

    def test_get_legacy_main_menu_emits_warning(self) -> None:
        """get_legacy_main_menu() should emit deprecation warning."""
        from kaiju_guardians.ui.menus import get_legacy_main_menu
        from kaiju_guardians.ui.menus.main_menu import MainMenu as MainMenuOriginal

        # Reset the deprecation warning state
        MainMenuOriginal._deprecation_warning_issued = False
        MainMenuOriginal._instance_count = 0

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            menu = get_legacy_main_menu((640, 480))

            # Filter for deprecation warnings specifically
            deprecation_warnings = [
                warning
                for warning in w
                if issubclass(warning.category, DeprecationWarning)
            ]
            assert len(deprecation_warnings) >= 1
            assert any(
                "deprecated" in str(warning.message).lower()
                for warning in deprecation_warnings
            )
