"""
Unit Tests for Button Component

Tests for button functionality, events, rendering, and interaction.
"""

import pygame
import pytest

from kaiju_guardians.ui.components.button import Button
from kaiju_guardians.ui.interfaces import UIComponentState, UIEvent, UIEventType
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


@pytest.fixture
def theme():
    """Create a theme"""
    return DefaultTheme()


@pytest.fixture
def button(theme):
    """Create a test button"""
    return Button(
        text="Test Button",
        position=(100, 100),
        size=(150, 50),
        theme=theme,
    )


class TestButtonInitialization:
    """Test button initialization"""

    def test_initialization(self, theme):
        """Test basic initialization"""
        button = Button(text="Click Me", theme=theme)
        assert button.text == "Click Me"
        assert button.visible is True
        assert button.enabled is True

    def test_with_click_callback(self, theme):
        """Test initialization with click callback"""
        callback_called = False

        def on_click(event: UIEvent):
            nonlocal callback_called
            callback_called = True

        button = Button(text="Button", theme=theme, on_click=on_click)
        button._fire_event(UIEventType.CLICK, {})
        assert callback_called is True

    def test_custom_size(self, theme):
        """Test custom size"""
        button = Button(size=(200, 60), theme=theme)
        assert button.size == (200, 60)


class TestButtonProperties:
    """Test button property accessors"""

    def test_text_property(self, button):
        """Test text property getter/setter"""
        button.text = "New Text"
        assert button.text == "New Text"

    def test_position_property(self, button):
        """Test position property"""
        button.position = (200, 200)
        assert button.position == (200, 200)

    def test_visible_property(self, button):
        """Test visibility property"""
        button.visible = False
        assert button.visible is False

    def test_enabled_property(self, button):
        """Test enabled property"""
        button.enabled = False
        assert button.enabled is False


class TestButtonState:
    """Test button state management"""

    def test_normal_state(self, button):
        """Test normal state"""
        button.update(0.016)
        assert button.state == UIComponentState.NORMAL

    def test_hover_state(self, button):
        """Test hover state"""
        button._mouse_over = True
        button.update(0.016)
        assert button.state == UIComponentState.HOVER

    def test_pressed_state(self, button):
        """Test pressed state"""
        button._mouse_down = True
        button.update(0.016)
        assert button.state == UIComponentState.PRESSED

    def test_disabled_state(self, button):
        """Test disabled state"""
        button.enabled = False
        button.update(0.016)
        assert button.state == UIComponentState.DISABLED

    def test_focused_state(self, button):
        """Test focused state"""
        button.set_focus(True)
        button.update(0.016)
        assert button.state == UIComponentState.FOCUSED


class TestButtonEvents:
    """Test button event handling"""

    def test_mouse_motion_over(self, button):
        """Test mouse motion over button"""
        event = pygame.event.Event(pygame.MOUSEMOTION, {"pos": (150, 125)})
        handled = button.handle_event(event)
        assert handled is True

    def test_mouse_motion_outside(self, button):
        """Test mouse motion outside button"""
        event = pygame.event.Event(pygame.MOUSEMOTION, {"pos": (50, 50)})
        handled = button.handle_event(event)
        assert handled is False

    def test_mouse_button_down(self, button):
        """Test mouse button down on button"""
        event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"pos": (150, 125), "button": 1}
        )
        handled = button.handle_event(event)
        assert handled is True

    def test_mouse_button_up_triggers_click(self, button):
        """Test mouse button up triggers click"""
        # Press button
        down_event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"pos": (150, 125), "button": 1}
        )
        button.handle_event(down_event)

        # Release button
        click_triggered = False

        def on_click(event):
            nonlocal click_triggered
            click_triggered = True

        button.register_callback(UIEventType.CLICK, on_click)

        up_event = pygame.event.Event(
            pygame.MOUSEBUTTONUP, {"pos": (150, 125), "button": 1}
        )
        button.handle_event(up_event)

        assert click_triggered is True

    def test_keyboard_enter_triggers_click(self, button):
        """Test Enter key triggers click when focused"""
        button.set_focus(True)

        click_triggered = False

        def on_click(event):
            nonlocal click_triggered
            click_triggered = True

        button.register_callback(UIEventType.CLICK, on_click)

        event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN})
        handled = button.handle_event(event)

        assert handled is True
        assert click_triggered is True

    def test_keyboard_space_triggers_click(self, button):
        """Test Space key triggers click when focused"""
        button.set_focus(True)

        click_triggered = False

        def on_click(event):
            nonlocal click_triggered
            click_triggered = True

        button.register_callback(UIEventType.CLICK, on_click)

        event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_SPACE})
        handled = button.handle_event(event)

        assert handled is True
        assert click_triggered is True


class TestButtonRendering:
    """Test button rendering"""

    def test_render_without_theme(self):
        """Test render without theme does nothing"""
        button = Button(text="Button", theme=None)
        surface = pygame.Surface((800, 600))
        button.render(surface)
        # No exception means success

    def test_render_with_theme(self, button):
        """Test render with theme"""
        button.update(0.016)  # Update to render text
        surface = pygame.Surface((800, 600))
        button.render(surface)
        # No exception means success


class TestButtonBounds:
    """Test button bounds checking"""

    def test_contains_point_inside(self, button):
        """Test contains_point for point inside button"""
        assert button.contains_point((150, 125)) is True

    def test_contains_point_outside(self, button):
        """Test contains_point for point outside button"""
        assert button.contains_point((50, 50)) is False

    def test_contains_point_on_edge(self, button):
        """Test contains_point for point on edge"""
        assert button.contains_point((100, 100)) is True


class TestButtonCallbacks:
    """Test button callback system"""

    def test_register_callback(self, button):
        """Test registering a callback"""
        called = False

        def callback(event):
            nonlocal called
            called = True

        button.register_callback(UIEventType.HOVER_ENTER, callback)
        button._fire_event(UIEventType.HOVER_ENTER, {})

        assert called is True

    def test_unregister_callback(self, button):
        """Test unregistering a callback"""
        called = False

        def callback(event):
            nonlocal called
            called = True

        button.register_callback(UIEventType.CLICK, callback)
        button.unregister_callback(UIEventType.CLICK, callback)
        button._fire_event(UIEventType.CLICK, {})

        assert called is False

    def test_multiple_callbacks(self, button):
        """Test multiple callbacks for same event"""
        call_count = 0

        def callback1(event):
            nonlocal call_count
            call_count += 1

        def callback2(event):
            nonlocal call_count
            call_count += 1

        button.register_callback(UIEventType.CLICK, callback1)
        button.register_callback(UIEventType.CLICK, callback2)
        button._fire_event(UIEventType.CLICK, {})

        assert call_count == 2
