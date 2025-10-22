"""
UI Component Base Class

Provides the base implementation for UI components, handling common
functionality like positioning, bounds checking, state management,
and event callbacks.
"""

import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.interfaces import (
    IUIComponent,
    UICallback,
    UIComponentState,
    UIEvent,
    UIEventType,
)


class UIComponentBase(IUIComponent):
    """
    Base implementation for UI components.

    Provides common functionality:
    - Position and size management
    - Visibility and enabled state
    - Component state tracking
    - Event callback registration
    - Bounds checking
    - Focus management
    """

    def __init__(
        self,
        component_id: Optional[str] = None,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (100, 50),
        visible: bool = True,
        enabled: bool = True,
        focusable: bool = True,
    ):
        """
        Initialize base component.

        Args:
            component_id: Unique ID (auto-generated if None)
            position: Initial position (x, y)
            size: Initial size (width, height)
            visible: Initial visibility
            enabled: Initial enabled state
            focusable: Whether component can receive focus
        """
        self._component_id = component_id or f"component_{uuid.uuid4().hex[:8]}"
        self._position = position
        self._size = size
        self._visible = visible
        self._enabled = enabled
        self._focusable = focusable
        self._state = UIComponentState.NORMAL
        self._has_focus = False

        # Event callbacks
        self._callbacks: Dict[UIEventType, List[UICallback]] = {}

        # Mouse tracking
        self._mouse_over = False
        self._mouse_down = False

        # Animation support
        self._animation_time = 0.0

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

    @property
    def component_id(self) -> str:
        """Unique identifier for the component"""
        return self._component_id

    @property
    def position(self) -> Tuple[int, int]:
        """Screen position (x, y) of the component"""
        return self._position

    @position.setter
    def position(self, value: Tuple[int, int]) -> None:
        """Set screen position"""
        self._position = value

    @property
    def size(self) -> Tuple[int, int]:
        """Size (width, height) of the component"""
        return self._size

    @size.setter
    def size(self, value: Tuple[int, int]) -> None:
        """Set size"""
        self._size = value

    @property
    def bounds(self) -> pygame.Rect:
        """Bounding rectangle of the component"""
        return pygame.Rect(
            self._position[0], self._position[1], self._size[0], self._size[1]
        )

    @property
    def visible(self) -> bool:
        """Whether the component is visible"""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set visibility"""
        self._visible = value

    @property
    def enabled(self) -> bool:
        """Whether the component is enabled for interaction"""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        """Set enabled state"""
        self._enabled = value
        if not value and self._state == UIComponentState.FOCUSED:
            self._state = UIComponentState.DISABLED

    @property
    def state(self) -> UIComponentState:
        """Current state of the component"""
        return self._state

    @property
    def focusable(self) -> bool:
        """Whether component can receive focus"""
        return self._focusable

    @property
    def has_focus(self) -> bool:
        """Whether component currently has focus"""
        return self._has_focus

    # -------------------------------------------------------------------------
    # Core Methods
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """
        Update component logic.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        self._animation_time += delta_time

        # Update state based on current conditions
        if not self._enabled:
            self._state = UIComponentState.DISABLED
        elif self._has_focus:
            self._state = UIComponentState.FOCUSED
        elif self._mouse_down:
            self._state = UIComponentState.PRESSED
        elif self._mouse_over:
            self._state = UIComponentState.HOVER
        else:
            self._state = UIComponentState.NORMAL

    def render(self, surface: pygame.Surface) -> None:
        """
        Render the component to a surface.

        Base implementation does nothing - override in subclasses.

        Args:
            surface: pygame Surface to render to
        """
        pass

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle a pygame event.

        Args:
            event: pygame event to handle

        Returns:
            True if event was handled and should not propagate further
        """
        if not self._visible or not self._enabled:
            return False

        handled = False

        if event.type == pygame.MOUSEMOTION:
            mouse_pos = event.pos
            was_over = self._mouse_over
            self._mouse_over = self.contains_point(mouse_pos)

            if self._mouse_over and not was_over:
                self._fire_event(UIEventType.HOVER_ENTER, {"mouse_pos": mouse_pos})
                handled = True
            elif not self._mouse_over and was_over:
                self._fire_event(UIEventType.HOVER_EXIT, {"mouse_pos": mouse_pos})
                handled = True

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.contains_point(event.pos):
                self._mouse_down = True
                self._fire_event(
                    UIEventType.MOUSE_DOWN,
                    {"button": event.button, "mouse_pos": event.pos},
                )
                handled = True

        elif event.type == pygame.MOUSEBUTTONUP:
            if self._mouse_down:
                self._mouse_down = False
                if self.contains_point(event.pos):
                    self._fire_event(
                        UIEventType.CLICK,
                        {"button": event.button, "mouse_pos": event.pos},
                    )
                self._fire_event(
                    UIEventType.MOUSE_UP,
                    {"button": event.button, "mouse_pos": event.pos},
                )
                handled = True

        elif event.type == pygame.KEYDOWN:
            if self._has_focus:
                self._fire_event(UIEventType.KEY_DOWN, {"key": event.key})
                handled = True

        elif event.type == pygame.KEYUP:
            if self._has_focus:
                self._fire_event(UIEventType.KEY_UP, {"key": event.key})
                handled = True

        return handled

    def contains_point(self, point: Tuple[int, int]) -> bool:
        """
        Check if a point is within the component's bounds.

        Args:
            point: (x, y) coordinates to check

        Returns:
            True if point is within bounds
        """
        return self.bounds.collidepoint(point)

    def on_event(self, ui_event: UIEvent) -> None:
        """
        Handle a UI event.

        Args:
            ui_event: UI event to handle
        """
        # Call registered callbacks
        if ui_event.event_type in self._callbacks:
            for callback in self._callbacks[ui_event.event_type]:
                callback(ui_event)

    # -------------------------------------------------------------------------
    # Focus Management
    # -------------------------------------------------------------------------

    def set_focus(self, focused: bool) -> None:
        """
        Set focus state.

        Args:
            focused: Whether component should have focus
        """
        if not self._focusable:
            return

        was_focused = self._has_focus
        self._has_focus = focused

        if focused and not was_focused:
            self._fire_event(UIEventType.FOCUS_GAINED, {})
        elif not focused and was_focused:
            self._fire_event(UIEventType.FOCUS_LOST, {})

    # -------------------------------------------------------------------------
    # Callback Management
    # -------------------------------------------------------------------------

    def register_callback(self, event_type: UIEventType, callback: UICallback) -> None:
        """
        Register a callback for an event type.

        Args:
            event_type: Type of event to listen for
            callback: Callback function to call
        """
        if event_type not in self._callbacks:
            self._callbacks[event_type] = []
        self._callbacks[event_type].append(callback)

    def unregister_callback(
        self, event_type: UIEventType, callback: UICallback
    ) -> bool:
        """
        Unregister a callback for an event type.

        Args:
            event_type: Type of event
            callback: Callback function to remove

        Returns:
            True if callback was found and removed
        """
        if event_type in self._callbacks and callback in self._callbacks[event_type]:
            self._callbacks[event_type].remove(callback)
            return True
        return False

    def clear_callbacks(self, event_type: Optional[UIEventType] = None) -> None:
        """
        Clear callbacks for an event type or all callbacks.

        Args:
            event_type: Event type to clear (None for all)
        """
        if event_type is None:
            self._callbacks.clear()
        elif event_type in self._callbacks:
            self._callbacks[event_type].clear()

    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------

    def _fire_event(self, event_type: UIEventType, data: Dict[str, Any]) -> None:
        """
        Fire a UI event and call registered callbacks.

        Args:
            event_type: Type of event
            data: Event data
        """
        ui_event = UIEvent(
            event_type=event_type,
            component_id=self._component_id,
            data=data,
            timestamp=time.time(),
        )
        self.on_event(ui_event)
