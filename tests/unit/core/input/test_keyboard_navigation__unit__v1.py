"""
Unit tests for KeyboardNavigationManager.

Phase 3.2 Input Accessibility - Full Keyboard Navigation
"""

from unittest.mock import patch

import pygame
import pytest

from kaiju_guardians.core.input.keyboard_navigation import (
    FocusableElement,
    FocusAction,
    KeyboardNavigationManager,
    NavigationDirection,
    NavigationMode,
    get_default_navigation_manager,
    reset_default_navigation_manager,
)


@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset singleton before each test."""
    reset_default_navigation_manager()
    yield
    reset_default_navigation_manager()


@pytest.fixture
def manager():
    """Create a fresh KeyboardNavigationManager."""
    return KeyboardNavigationManager()


@pytest.fixture
def mock_pygame_init():
    """Mock pygame initialization."""
    with patch("pygame.key.get_mods", return_value=0):
        yield


class TestFocusableElement:
    """Tests for FocusableElement dataclass."""

    def test_element_creation(self):
        """Test creating a focusable element."""
        element = FocusableElement(
            component_id="test_btn",
            position=(100, 100),
            size=(200, 50),
        )
        assert element.component_id == "test_btn"
        assert element.position == (100, 100)
        assert element.size == (200, 50)
        assert element.is_enabled is True
        assert element.is_visible is True
        assert element.tab_index == 0

    def test_element_center_calculation(self):
        """Test that element center is correctly calculated."""
        element = FocusableElement(
            component_id="test",
            position=(100, 100),
            size=(200, 100),
        )
        assert element.center == (200, 150)

    def test_element_bounds(self):
        """Test that element bounds returns pygame Rect."""
        element = FocusableElement(
            component_id="test",
            position=(100, 100),
            size=(200, 100),
        )
        bounds = element.bounds
        assert isinstance(bounds, pygame.Rect)
        assert bounds.x == 100
        assert bounds.y == 100
        assert bounds.width == 200
        assert bounds.height == 100


class TestKeyboardNavigationManager:
    """Tests for KeyboardNavigationManager core functionality."""

    def test_initialization(self, manager):
        """Test manager initialization."""
        assert manager is not None
        assert manager.get_focused_id() is None
        assert manager.is_enabled() is True

    def test_singleton_pattern(self):
        """Test that get_default_navigation_manager returns same instance."""
        mgr1 = get_default_navigation_manager()
        mgr2 = get_default_navigation_manager()
        assert mgr1 is mgr2

    def test_register_element(self, manager):
        """Test registering a focusable element."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
        )

        # Verify through focused element
        manager.set_focus("btn1")
        element = manager.get_focused_element()
        assert element is not None
        assert element.component_id == "btn1"

    def test_unregister_element(self, manager):
        """Test unregistering an element."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
        )
        result = manager.unregister_element("btn1")

        assert result is True
        # After unregister, can't focus the element
        result = manager.set_focus("btn1")
        assert result is False

    def test_set_focus(self, manager):
        """Test focusing an element."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
        )
        result = manager.set_focus("btn1")

        assert result is True
        assert manager.get_focused_id() == "btn1"

    def test_focus_nonexistent_element(self, manager):
        """Test focusing non-existent element returns False."""
        result = manager.set_focus("nonexistent")
        assert result is False

    def test_focus_disabled_element(self, manager):
        """Test that disabled elements cannot be focused."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
            is_enabled=False,
        )
        result = manager.set_focus("btn1")

        assert result is False

    def test_focus_invisible_element(self, manager):
        """Test that invisible elements cannot be focused."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
            is_visible=False,
        )
        result = manager.set_focus("btn1")

        assert result is False

    def test_clear_focus(self, manager):
        """Test clearing focus with set_focus(None)."""
        manager.register_element(
            component_id="btn1",
            position=(100, 100),
            size=(200, 50),
        )
        manager.set_focus("btn1")
        manager.set_focus(None)

        assert manager.get_focused_id() is None


class TestNavigationDirections:
    """Tests for directional navigation via handle_event."""

    @pytest.fixture
    def manager_with_grid(self, manager, mock_pygame_init):
        """Create manager with a 3x3 grid of elements."""
        for row in range(3):
            for col in range(3):
                manager.register_element(
                    component_id=f"btn_{row}_{col}",
                    position=(col * 100, row * 100),
                    size=(80, 80),
                )

        manager.set_focus("btn_1_1")  # Focus center
        return manager

    def test_navigate_up(self, manager_with_grid):
        """Test navigating up via arrow key."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)
        manager_with_grid.handle_event(event)
        focused = manager_with_grid.get_focused_id()
        assert focused == "btn_0_1"

    def test_navigate_down(self, manager_with_grid):
        """Test navigating down via arrow key."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
        manager_with_grid.handle_event(event)
        focused = manager_with_grid.get_focused_id()
        assert focused == "btn_2_1"

    def test_navigate_left(self, manager_with_grid):
        """Test navigating left via arrow key."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
        manager_with_grid.handle_event(event)
        focused = manager_with_grid.get_focused_id()
        assert focused == "btn_1_0"

    def test_navigate_right(self, manager_with_grid):
        """Test navigating right via arrow key."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT)
        manager_with_grid.handle_event(event)
        focused = manager_with_grid.get_focused_id()
        assert focused == "btn_1_2"


class TestTabNavigation:
    """Tests for tab-order navigation."""

    @pytest.fixture
    def manager_with_tabs(self, manager, mock_pygame_init):
        """Create manager with elements having tab indices."""
        manager.register_element(
            component_id="btn_a",
            position=(0, 0),
            size=(100, 50),
            tab_index=2,
        )
        manager.register_element(
            component_id="btn_b",
            position=(0, 60),
            size=(100, 50),
            tab_index=0,
        )
        manager.register_element(
            component_id="btn_c",
            position=(0, 120),
            size=(100, 50),
            tab_index=1,
        )
        return manager

    def test_navigate_next_via_tab(self, manager_with_tabs):
        """Test Tab key moves to next in tab order."""
        manager_with_tabs.set_focus("btn_b")
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB)
        with patch("pygame.key.get_mods", return_value=0):
            manager_with_tabs.handle_event(event)

        focused = manager_with_tabs.get_focused_id()
        assert focused == "btn_c"

    def test_navigate_previous_via_shift_tab(self, manager_with_tabs):
        """Test Shift+Tab moves to previous in tab order."""
        manager_with_tabs.set_focus("btn_c")
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB)
        with patch("pygame.key.get_mods", return_value=pygame.KMOD_SHIFT):
            manager_with_tabs.handle_event(event)

        focused = manager_with_tabs.get_focused_id()
        assert focused == "btn_b"


class TestGroupNavigation:
    """Tests for focus group management."""

    def test_add_element_to_group(self, manager):
        """Test adding element to group."""
        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
            group_id="menu",
        )

        # Check via statistics
        stats = manager.get_statistics()
        assert stats["group_count"] == 1


class TestFocusListeners:
    """Tests for focus change listeners."""

    def test_focus_change_listener(self, manager):
        """Test focus change listener is called."""
        listener_calls = []

        def on_focus_change(old_id, new_id):
            listener_calls.append((old_id, new_id))

        manager.add_focus_listener(on_focus_change)

        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
        )
        manager.set_focus("btn1")

        assert len(listener_calls) == 1
        assert listener_calls[0][1] == "btn1"

    def test_remove_listener(self, manager):
        """Test removing a focus listener."""
        listener_calls = []

        def on_focus_change(old_id, new_id):
            listener_calls.append((old_id, new_id))

        listener_id = manager.add_focus_listener(on_focus_change)
        manager.remove_focus_listener(listener_id)

        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
        )
        manager.set_focus("btn1")

        assert len(listener_calls) == 0


class TestEventHandling:
    """Tests for pygame event handling."""

    def test_handle_tab_key(self, manager, mock_pygame_init):
        """Test handling Tab key event."""
        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
            tab_index=0,
        )
        manager.register_element(
            component_id="btn2",
            position=(0, 60),
            size=(100, 50),
            tab_index=1,
        )
        manager.set_focus("btn1")

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB)
        handled = manager.handle_event(event)

        assert handled is True
        assert manager.get_focused_id() == "btn2"

    def test_handle_arrow_keys(self, manager, mock_pygame_init):
        """Test handling arrow keys for navigation."""
        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
        )
        manager.register_element(
            component_id="btn2",
            position=(0, 100),
            size=(100, 50),
        )
        manager.set_focus("btn1")

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
        manager.handle_event(event)

        assert manager.get_focused_id() == "btn2"


class TestEnableDisable:
    """Tests for enabling/disabling navigation."""

    def test_disable_navigation(self, manager, mock_pygame_init):
        """Test that disabled manager doesn't handle events."""
        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
        )
        manager.set_focus("btn1")

        manager.set_enabled(False)
        assert manager.is_enabled() is False

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB)
        handled = manager.handle_event(event)

        assert handled is False


class TestStatistics:
    """Tests for statistics and diagnostics."""

    def test_get_statistics(self, manager):
        """Test getting navigation statistics."""
        manager.register_element(
            component_id="btn1",
            position=(0, 0),
            size=(100, 50),
        )
        manager.set_focus("btn1")

        stats = manager.get_statistics()

        assert "element_count" in stats
        assert stats["element_count"] == 1
        assert "current_focus" in stats
        assert stats["current_focus"] == "btn1"


class TestFocusTrap:
    """Tests for focus trap functionality."""

    def test_set_focus_trap(self, manager):
        """Test setting focus trap."""
        manager.register_element(
            component_id="modal_btn",
            position=(100, 100),
            size=(100, 50),
        )

        manager.push_focus_trap("modal_trap", {"modal_btn"})
        assert manager.get_active_trap() == "modal_trap"

    def test_clear_focus_trap(self, manager):
        """Test clearing focus trap."""
        manager.register_element(
            component_id="modal_btn",
            position=(100, 100),
            size=(100, 50),
        )

        manager.push_focus_trap("modal_trap", {"modal_btn"})
        result = manager.pop_focus_trap()
        assert result is True
        assert manager.get_active_trap() is None


class TestSkipLinks:
    """Tests for skip link functionality."""

    def test_register_skip_link_target(self, manager):
        """Test registering skip link target."""
        manager.register_element(
            component_id="main_content",
            position=(0, 200),
            size=(800, 600),
            skip_link_target=True,
        )

        targets = manager.get_skip_link_targets()
        assert "main_content" in targets

    def test_jump_to_skip_link(self, manager):
        """Test jumping to skip link target."""
        manager.register_element(
            component_id="header_btn",
            position=(0, 0),
            size=(100, 50),
        )
        manager.register_element(
            component_id="main_content",
            position=(0, 200),
            size=(800, 600),
            skip_link_target=True,
        )

        manager.set_focus("header_btn")
        result = manager.jump_to_skip_link("main_content")

        assert result is True
        assert manager.get_focused_id() == "main_content"
