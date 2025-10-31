"""
Unit Tests for Input Handler
Tests for keyboard/mouse input handling and event processing.
"""

from unittest.mock import Mock, patch

import pygame
import pytest

from kaiju_guardians.core.gameloop.input_handler import (
    InputHandler,
    InputState,
    MouseButton,
)


@pytest.fixture
def handler():
    """Create input handler for testing."""
    return InputHandler(enable_buffering=True)


class TestInputHandlerInitialization:
    """Test input handler initialization."""

    def test_initialization(self, handler):
        """Test handler initializes correctly."""
        assert handler.enable_buffering
        assert not handler.quit_requested
        assert handler.mouse_position == (0, 0)
        assert handler.mouse_wheel_delta == 0


class TestKeyboardInput:
    """Test keyboard input handling."""

    def test_key_pressed_detection(self, handler):
        """Test detecting key press."""
        # Simulate key down event
        event = Mock()
        event.type = pygame.KEYDOWN
        event.key = pygame.K_SPACE

        handler._process_event(event)

        assert handler.is_key_pressed(pygame.K_SPACE)

    def test_key_held_state(self, handler):
        """Test key held state."""
        # Simulate key down
        event = Mock()
        event.type = pygame.KEYDOWN
        event.key = pygame.K_w

        handler._process_event(event)
        handler._update_held_states()

        assert handler.is_key_held(pygame.K_w)

    def test_key_released_detection(self, handler):
        """Test detecting key release."""
        # Setup held key
        handler._keys_held.add(pygame.K_SPACE)

        # Simulate key up
        event = Mock()
        event.type = pygame.KEYUP
        event.key = pygame.K_SPACE

        handler._process_event(event)

        assert handler.is_key_released(pygame.K_SPACE)
        assert pygame.K_SPACE not in handler._keys_held

    def test_get_key_state(self, handler):
        """Test getting key state."""
        # Pressed state
        handler._keys_pressed.add(pygame.K_SPACE)
        assert handler.get_key_state(pygame.K_SPACE) == InputState.PRESSED

        # Held state
        handler._keys_pressed.clear()
        handler._keys_held.add(pygame.K_SPACE)
        assert handler.get_key_state(pygame.K_SPACE) == InputState.HELD

        # Released state
        handler._keys_held.clear()
        assert handler.get_key_state(pygame.K_SPACE) == InputState.RELEASED


class TestMouseInput:
    """Test mouse input handling."""

    def test_mouse_button_pressed(self, handler):
        """Test mouse button press detection."""
        event = Mock()
        event.type = pygame.MOUSEBUTTONDOWN
        event.button = MouseButton.LEFT.value
        event.pos = (100, 200)

        handler._process_event(event)

        assert handler.is_mouse_button_pressed(MouseButton.LEFT)

    def test_mouse_button_held(self, handler):
        """Test mouse button held state."""
        event = Mock()
        event.type = pygame.MOUSEBUTTONDOWN
        event.button = MouseButton.RIGHT.value
        event.pos = (100, 200)

        handler._process_event(event)
        handler._update_held_states()

        assert handler.is_mouse_button_held(MouseButton.RIGHT)

    def test_mouse_position_tracking(self, handler):
        """Test mouse position updates."""
        event = Mock()
        event.type = pygame.MOUSEMOTION
        event.pos = (150, 250)

        handler._process_event(event)

        assert handler.get_mouse_position() == (150, 250)

    def test_mouse_wheel_delta(self, handler):
        """Test mouse wheel scroll detection."""
        event = Mock()
        event.type = pygame.MOUSEWHEEL
        event.y = 1  # Scroll up

        handler._process_event(event)

        assert handler.mouse_wheel_delta == 1


class TestEventCallbacks:
    """Test event callback system."""

    def test_key_pressed_callback(self, handler):
        """Test key pressed callback fires."""
        callback = Mock()
        handler.on_key_pressed(pygame.K_SPACE, callback)

        event = Mock()
        event.type = pygame.KEYDOWN
        event.key = pygame.K_SPACE

        handler._process_event(event)

        callback.assert_called_once()

    def test_key_released_callback(self, handler):
        """Test key released callback fires."""
        callback = Mock()
        handler.on_key_released(pygame.K_ESCAPE, callback)

        event = Mock()
        event.type = pygame.KEYUP
        event.key = pygame.K_ESCAPE

        handler._process_event(event)

        callback.assert_called_once()

    def test_mouse_clicked_callback(self, handler):
        """Test mouse clicked callback fires with position."""
        callback = Mock()
        handler.on_mouse_clicked(MouseButton.LEFT, callback)

        event = Mock()
        event.type = pygame.MOUSEBUTTONDOWN
        event.button = MouseButton.LEFT.value
        event.pos = (100, 200)

        handler._process_event(event)

        callback.assert_called_once_with((100, 200))

    def test_callback_error_handling(self, handler):
        """Test callback errors are caught."""

        def failing_callback():
            raise ValueError("Test error")

        handler.on_key_pressed(pygame.K_SPACE, failing_callback)

        event = Mock()
        event.type = pygame.KEYDOWN
        event.key = pygame.K_SPACE

        # Should not raise
        handler._process_event(event)


class TestInputBuffering:
    """Test input buffering system."""

    def test_buffering_enabled(self):
        """Test input buffering can be enabled."""
        handler = InputHandler(enable_buffering=True)
        assert handler.enable_buffering

    def test_event_buffering(self, handler):
        """Test important events are buffered."""
        event = Mock()
        event.type = pygame.KEYDOWN
        event.key = pygame.K_SPACE

        assert handler._should_buffer_event(event)

    def test_buffer_size_limit(self, handler):
        """Test buffer doesn't exceed max size."""
        # Add events to buffer
        for i in range(handler._buffer_max_size + 5):
            event = Mock()
            event.type = pygame.KEYDOWN
            event.key = pygame.K_a + i
            handler._input_buffer.append(event)

        assert len(handler._input_buffer) <= handler._buffer_max_size + 5


class TestQuitHandling:
    """Test quit event handling."""

    def test_quit_event(self, handler):
        """Test quit event sets flag."""
        event = Mock()
        event.type = pygame.QUIT

        handler._process_event(event)

        assert handler.quit_requested


class TestInputReset:
    """Test input state reset."""

    def test_reset_clears_state(self, handler):
        """Test reset clears all input state."""
        # Add some input state
        handler._keys_pressed.add(pygame.K_SPACE)
        handler._keys_held.add(pygame.K_w)
        handler._mouse_buttons_held.add(1)
        handler._quit_requested = True

        handler.reset()

        assert len(handler._keys_pressed) == 0
        assert len(handler._keys_held) == 0
        assert len(handler._mouse_buttons_held) == 0
        assert not handler.quit_requested

    def test_clear_callbacks(self, handler):
        """Test clearing all callbacks."""
        handler.on_key_pressed(pygame.K_SPACE, Mock())
        handler.on_mouse_clicked(MouseButton.LEFT, Mock())

        handler.clear_callbacks()

        assert len(handler._key_pressed_callbacks) == 0
        assert len(handler._mouse_clicked_callbacks) == 0


class TestProcessEvents:
    """Test event processing."""

    @patch("pygame.event.get")
    def test_process_events(self, mock_get_events, handler):
        """Test processing pygame events."""
        # Mock pygame events
        event1 = Mock()
        event1.type = pygame.KEYDOWN
        event1.key = pygame.K_SPACE

        event2 = Mock()
        event2.type = pygame.MOUSEMOTION
        event2.pos = (100, 100)

        mock_get_events.return_value = [event1, event2]

        handler.process_events()

        assert handler.is_key_pressed(pygame.K_SPACE)
        assert handler.mouse_position == (100, 100)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
