"""
Input Handler
Processes pygame events and provides input state management.

Performance Targets:
- Input lag < 50ms
- Event processing < 1ms per frame
- Memory overhead < 2MB
"""

import logging
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import pygame

logger = logging.getLogger(__name__)


class InputState(Enum):
    """Input button/key states."""

    RELEASED = 0
    PRESSED = 1
    HELD = 2


class MouseButton(Enum):
    """Mouse button identifiers."""

    LEFT = 1
    MIDDLE = 2
    RIGHT = 3
    WHEEL_UP = 4
    WHEEL_DOWN = 5


class InputHandler:
    """
    Input handling system with event processing and state tracking.

    Features:
    - Keyboard state tracking (pressed, held, released)
    - Mouse state tracking (position, buttons, wheel)
    - Event callbacks for custom handling
    - Input buffering for missed inputs
    - Configurable key mappings

    Example:
        ```python
        handler = InputHandler()

        # Register callbacks
        handler.on_key_pressed(pygame.K_SPACE, jump_action)
        handler.on_mouse_clicked(MouseButton.LEFT, shoot_action)

        # In game loop
        handler.process_events()

        # Check input states
        if handler.is_key_held(pygame.K_w):
            move_forward()

        mouse_pos = handler.get_mouse_position()
        ```
    """

    def __init__(self, enable_buffering: bool = True) -> None:
        """
        Initialize input handler.

        Args:
            enable_buffering: Enable input buffering for missed inputs
        """
        self.enable_buffering = enable_buffering

        # Keyboard state
        self._keys_pressed: Set[int] = set()
        self._keys_held: Set[int] = set()
        self._keys_released: Set[int] = set()
        self._previous_keys: Set[int] = set()

        # Mouse state
        self._mouse_position: Tuple[int, int] = (0, 0)
        self._mouse_buttons_pressed: Set[int] = set()
        self._mouse_buttons_held: Set[int] = set()
        self._mouse_buttons_released: Set[int] = set()
        self._previous_mouse_buttons: Set[int] = set()
        self._mouse_wheel_delta: int = 0

        # Event callbacks
        self._key_pressed_callbacks: Dict[int, List[Callable[[], None]]] = {}
        self._key_released_callbacks: Dict[int, List[Callable[[], None]]] = {}
        self._mouse_clicked_callbacks: Dict[
            int, List[Callable[[Tuple[int, int]], None]]
        ] = {}
        self._mouse_released_callbacks: Dict[
            int, List[Callable[[Tuple[int, int]], None]]
        ] = {}

        # Input buffer (for missed inputs)
        self._input_buffer: List[pygame.event.Event] = []
        self._buffer_max_size: int = 10

        # Quit flag
        self._quit_requested: bool = False

        logger.info(f"InputHandler initialized: buffering={enable_buffering}")

    @property
    def quit_requested(self) -> bool:
        """Check if quit has been requested."""
        return self._quit_requested

    @property
    def mouse_position(self) -> Tuple[int, int]:
        """Current mouse position."""
        return self._mouse_position

    @property
    def mouse_wheel_delta(self) -> int:
        """Mouse wheel delta for current frame."""
        return self._mouse_wheel_delta

    def process_events(self) -> None:
        """
        Process all pygame events and update input state.

        Should be called once per frame before game logic.
        """
        # Clear per-frame state
        self._keys_pressed.clear()
        self._keys_released.clear()
        self._mouse_buttons_pressed.clear()
        self._mouse_buttons_released.clear()
        self._mouse_wheel_delta = 0

        # Process buffered events first
        if self.enable_buffering and self._input_buffer:
            for event in self._input_buffer:
                self._process_event(event)
            self._input_buffer.clear()

        # Process current events
        for event in pygame.event.get():
            self._process_event(event)

            # Buffer critical events if enabled
            if self.enable_buffering and self._should_buffer_event(event):
                if len(self._input_buffer) < self._buffer_max_size:
                    self._input_buffer.append(event)

        # Update held states
        self._update_held_states()

    def _process_event(self, event: pygame.event.Event) -> None:
        """
        Process a single pygame event.

        Args:
            event: Pygame event to process
        """
        if event.type == pygame.QUIT:
            self._quit_requested = True
            logger.info("Quit event received")

        elif event.type == pygame.KEYDOWN:
            self._keys_pressed.add(event.key)
            self._fire_key_pressed_callbacks(event.key)

        elif event.type == pygame.KEYUP:
            self._keys_released.add(event.key)
            if event.key in self._keys_held:
                self._keys_held.remove(event.key)
            self._fire_key_released_callbacks(event.key)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            self._mouse_buttons_pressed.add(event.button)
            self._fire_mouse_clicked_callbacks(event.button, event.pos)

        elif event.type == pygame.MOUSEBUTTONUP:
            self._mouse_buttons_released.add(event.button)
            if event.button in self._mouse_buttons_held:
                self._mouse_buttons_held.remove(event.button)
            self._fire_mouse_released_callbacks(event.button, event.pos)

        elif event.type == pygame.MOUSEMOTION:
            self._mouse_position = event.pos

        elif event.type == pygame.MOUSEWHEEL:
            self._mouse_wheel_delta = event.y

    def _update_held_states(self) -> None:
        """Update held state for keys and mouse buttons."""
        # Update key held states
        for key in self._keys_pressed:
            self._keys_held.add(key)

        # Update mouse button held states
        for button in self._mouse_buttons_pressed:
            self._mouse_buttons_held.add(button)

        # Store current state for next frame
        self._previous_keys = self._keys_held.copy()
        self._previous_mouse_buttons = self._mouse_buttons_held.copy()

    def _should_buffer_event(self, event: pygame.event.Event) -> bool:
        """
        Check if event should be buffered.

        Input buffering is intended for movement/action inputs that might be
        missed during frame drops, NOT for one-shot action keys that trigger
        callbacks (like ESC, ENTER, etc.). Buffering callback-triggering keys
        causes them to fire twice (once when processed, once when replayed).

        Args:
            event: Event to check

        Returns:
            True if event should be buffered
        """
        if event.type == pygame.KEYDOWN:
            # Don't buffer keys that have callbacks registered - these are
            # typically one-shot action keys (ESC, ENTER, P, F-keys, etc.)
            # that should only fire once per press
            if event.key in self._key_pressed_callbacks:
                return False
            # Buffer other key events (movement keys, etc.)
            return True
        elif event.type == pygame.MOUSEBUTTONDOWN:
            # Don't buffer mouse clicks that have callbacks registered
            if event.button in self._mouse_clicked_callbacks:
                return False
            return True
        return False

    # Keyboard state queries

    def is_key_pressed(self, key: int) -> bool:
        """
        Check if key was pressed this frame.

        Args:
            key: Pygame key constant

        Returns:
            True if key was pressed this frame
        """
        return key in self._keys_pressed

    def is_key_held(self, key: int) -> bool:
        """
        Check if key is currently held down.

        Args:
            key: Pygame key constant

        Returns:
            True if key is held down
        """
        return key in self._keys_held

    def is_key_released(self, key: int) -> bool:
        """
        Check if key was released this frame.

        Args:
            key: Pygame key constant

        Returns:
            True if key was released this frame
        """
        return key in self._keys_released

    def get_key_state(self, key: int) -> InputState:
        """
        Get current state of key.

        Args:
            key: Pygame key constant

        Returns:
            InputState enum value
        """
        if key in self._keys_pressed:
            return InputState.PRESSED
        elif key in self._keys_held:
            return InputState.HELD
        else:
            return InputState.RELEASED

    # Mouse state queries

    def is_mouse_button_pressed(self, button: MouseButton) -> bool:
        """
        Check if mouse button was pressed this frame.

        Args:
            button: MouseButton enum value

        Returns:
            True if button was pressed this frame
        """
        return button.value in self._mouse_buttons_pressed

    def is_mouse_button_held(self, button: MouseButton) -> bool:
        """
        Check if mouse button is currently held down.

        Args:
            button: MouseButton enum value

        Returns:
            True if button is held down
        """
        return button.value in self._mouse_buttons_held

    def is_mouse_button_released(self, button: MouseButton) -> bool:
        """
        Check if mouse button was released this frame.

        Args:
            button: MouseButton enum value

        Returns:
            True if button was released this frame
        """
        return button.value in self._mouse_buttons_released

    def get_mouse_position(self) -> Tuple[int, int]:
        """
        Get current mouse position.

        Returns:
            Tuple of (x, y) coordinates
        """
        return self._mouse_position

    # Event callbacks

    def on_key_pressed(self, key: int, callback: Callable[[], None]) -> None:
        """
        Register callback for key press event.

        Args:
            key: Pygame key constant
            callback: Function to call when key is pressed
        """
        if key not in self._key_pressed_callbacks:
            self._key_pressed_callbacks[key] = []
        self._key_pressed_callbacks[key].append(callback)
        logger.debug(f"Registered key pressed callback for key {key}")

    def on_key_released(self, key: int, callback: Callable[[], None]) -> None:
        """
        Register callback for key release event.

        Args:
            key: Pygame key constant
            callback: Function to call when key is released
        """
        if key not in self._key_released_callbacks:
            self._key_released_callbacks[key] = []
        self._key_released_callbacks[key].append(callback)
        logger.debug(f"Registered key released callback for key {key}")

    def on_mouse_clicked(
        self, button: MouseButton, callback: Callable[[Tuple[int, int]], None]
    ) -> None:
        """
        Register callback for mouse click event.

        Args:
            button: MouseButton enum value
            callback: Function taking mouse position tuple
        """
        if button.value not in self._mouse_clicked_callbacks:
            self._mouse_clicked_callbacks[button.value] = []
        self._mouse_clicked_callbacks[button.value].append(callback)
        logger.debug(f"Registered mouse clicked callback for button {button.name}")

    def on_mouse_released(
        self, button: MouseButton, callback: Callable[[Tuple[int, int]], None]
    ) -> None:
        """
        Register callback for mouse release event.

        Args:
            button: MouseButton enum value
            callback: Function taking mouse position tuple
        """
        if button.value not in self._mouse_released_callbacks:
            self._mouse_released_callbacks[button.value] = []
        self._mouse_released_callbacks[button.value].append(callback)
        logger.debug(f"Registered mouse released callback for button {button.name}")

    def _fire_key_pressed_callbacks(self, key: int) -> None:
        """Fire all callbacks for key press."""
        if key in self._key_pressed_callbacks:
            for callback in self._key_pressed_callbacks[key]:
                try:
                    callback()
                except Exception as e:
                    logger.error(f"Error in key pressed callback: {e}", exc_info=True)

    def _fire_key_released_callbacks(self, key: int) -> None:
        """Fire all callbacks for key release."""
        if key in self._key_released_callbacks:
            for callback in self._key_released_callbacks[key]:
                try:
                    callback()
                except Exception as e:
                    logger.error(f"Error in key released callback: {e}", exc_info=True)

    def _fire_mouse_clicked_callbacks(self, button: int, pos: Tuple[int, int]) -> None:
        """Fire all callbacks for mouse click."""
        if button in self._mouse_clicked_callbacks:
            for callback in self._mouse_clicked_callbacks[button]:
                try:
                    callback(pos)
                except Exception as e:
                    logger.error(f"Error in mouse clicked callback: {e}", exc_info=True)

    def _fire_mouse_released_callbacks(self, button: int, pos: Tuple[int, int]) -> None:
        """Fire all callbacks for mouse release."""
        if button in self._mouse_released_callbacks:
            for callback in self._mouse_released_callbacks[button]:
                try:
                    callback(pos)
                except Exception as e:
                    logger.error(
                        f"Error in mouse released callback: {e}", exc_info=True
                    )

    def clear_callbacks(self) -> None:
        """Clear all registered callbacks."""
        self._key_pressed_callbacks.clear()
        self._key_released_callbacks.clear()
        self._mouse_clicked_callbacks.clear()
        self._mouse_released_callbacks.clear()
        logger.info("All input callbacks cleared")

    def reset(self) -> None:
        """Reset input handler state."""
        self._keys_pressed.clear()
        self._keys_held.clear()
        self._keys_released.clear()
        self._previous_keys.clear()
        self._mouse_buttons_pressed.clear()
        self._mouse_buttons_held.clear()
        self._mouse_buttons_released.clear()
        self._previous_mouse_buttons.clear()
        self._input_buffer.clear()
        self._quit_requested = False
        self._mouse_wheel_delta = 0
        logger.info("Input handler state reset")
