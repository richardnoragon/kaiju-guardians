"""
UI Component Base Class

Provides the base implementation for UI components, handling common
functionality like positioning, bounds checking, state management,
event callbacks, and accessibility support.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.interfaces import (
    IUIComponent,
    UICallback,
    UIComponentState,
    UIEvent,
    UIEventType,
)


@dataclass
class AccessibilityInfo:
    """Accessibility metadata for UI components (WCAG 2.1 AA compliance)."""

    role: str = "generic"
    name: str = ""
    description: str = ""
    value_min: Optional[float] = None
    value_max: Optional[float] = None
    value_now: Optional[float] = None
    value_text: str = ""
    live_region: str = ""  # "polite", "assertive", or ""
    expanded: Optional[bool] = None
    selected: Optional[bool] = None
    checked: Optional[bool] = None
    disabled: bool = False
    hidden: bool = False
    label_id: str = ""
    described_by: str = ""
    controls: str = ""
    owns: str = ""
    flow_to: str = ""
    custom_properties: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Export accessibility info as dictionary for telemetry."""
        result = {
            "role": self.role,
            "name": self.name,
            "description": self.description,
            "disabled": self.disabled,
            "hidden": self.hidden,
        }
        if self.value_min is not None:
            result["aria-valuemin"] = self.value_min
        if self.value_max is not None:
            result["aria-valuemax"] = self.value_max
        if self.value_now is not None:
            result["aria-valuenow"] = self.value_now
        if self.value_text:
            result["aria-valuetext"] = self.value_text
        if self.live_region:
            result["aria-live"] = self.live_region
        if self.expanded is not None:
            result["aria-expanded"] = self.expanded
        if self.selected is not None:
            result["aria-selected"] = self.selected
        if self.checked is not None:
            result["aria-checked"] = self.checked
        if self.label_id:
            result["aria-labelledby"] = self.label_id
        if self.described_by:
            result["aria-describedby"] = self.described_by
        if self.custom_properties:
            result.update(self.custom_properties)
        return result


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
    - Accessibility support (WCAG 2.1 AA)
    """

    # Standard focus ring configuration for accessibility
    FOCUS_RING_WIDTH: int = 4
    FOCUS_RING_OFFSET: int = 2
    FOCUS_RING_COLOR: Tuple[int, int, int] = (240, 180, 40)  # Accent color

    def __init__(
        self,
        component_id: Optional[str] = None,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (100, 50),
        visible: bool = True,
        enabled: bool = True,
        focusable: bool = True,
        accessible_name: str = "",
        accessible_role: str = "generic",
        accessible_description: str = "",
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
            accessible_name: Screen reader accessible name
            accessible_role: ARIA role for the component
            accessible_description: Extended description for screen readers
        """
        self._component_id = component_id or f"component_{uuid.uuid4().hex[:8]}"
        self._position = position
        self._size = size
        self._visible = visible
        self._enabled = enabled
        self._focusable = focusable
        self._state = UIComponentState.NORMAL
        self._has_focus = False

        # Accessibility support (WCAG 2.1 AA compliance)
        self._accessibility = AccessibilityInfo(
            role=accessible_role,
            name=accessible_name,
            description=accessible_description,
            disabled=not enabled,
            hidden=not visible,
        )

        # Event callbacks
        self._callbacks: Dict[UIEventType, List[UICallback]] = {}

        # Mouse tracking
        self._mouse_over = False
        self._mouse_down = False

        # Animation support
        self._animation_time = 0.0

        # Touch/gesture support
        self._touch_start_time: Optional[float] = None
        self._touch_start_pos: Optional[Tuple[int, int]] = None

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

    @property
    def accessible_name(self) -> str:
        """Screen reader accessible name for the component."""
        return self._accessibility.name

    @accessible_name.setter
    def accessible_name(self, value: str) -> None:
        """Set screen reader accessible name."""
        self._accessibility.name = value

    @property
    def accessible_role(self) -> str:
        """ARIA role for the component."""
        return self._accessibility.role

    @accessible_role.setter
    def accessible_role(self, value: str) -> None:
        """Set ARIA role."""
        self._accessibility.role = value

    @property
    def accessible_description(self) -> str:
        """Extended description for screen readers."""
        return self._accessibility.description

    @accessible_description.setter
    def accessible_description(self, value: str) -> None:
        """Set extended description."""
        self._accessibility.description = value

    @property
    def accessibility_info(self) -> AccessibilityInfo:
        """Full accessibility metadata for the component."""
        # Sync state with accessibility info
        self._accessibility.disabled = not self._enabled
        self._accessibility.hidden = not self._visible
        return self._accessibility

    def get_accessibility_dict(self) -> Dict[str, Any]:
        """Export accessibility info as dictionary for telemetry/testing."""
        return self.accessibility_info.to_dict()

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

    # -------------------------------------------------------------------------
    # Accessibility Helpers
    # -------------------------------------------------------------------------

    def render_focus_ring(
        self,
        surface: pygame.Surface,
        bounds: Optional[pygame.Rect] = None,
        color: Optional[Tuple[int, int, int]] = None,
        width: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> None:
        """
        Render a standardized focus ring around the component.

        Used for WCAG 2.4.7 Focus Visible compliance.

        Args:
            surface: Surface to render to
            bounds: Custom bounds (uses component bounds if None)
            color: Ring color (uses FOCUS_RING_COLOR if None)
            width: Ring width in pixels (uses FOCUS_RING_WIDTH if None)
            offset: Offset from bounds (uses FOCUS_RING_OFFSET if None)
        """
        if not self._has_focus:
            return

        ring_bounds = bounds or self.bounds
        ring_color = color or self.FOCUS_RING_COLOR
        ring_width = width or self.FOCUS_RING_WIDTH
        ring_offset = offset or self.FOCUS_RING_OFFSET

        # Expand bounds by offset
        focus_rect = pygame.Rect(
            ring_bounds.x - ring_offset,
            ring_bounds.y - ring_offset,
            ring_bounds.width + (ring_offset * 2),
            ring_bounds.height + (ring_offset * 2),
        )

        pygame.draw.rect(
            surface,
            ring_color,
            focus_rect,
            width=ring_width,
            border_radius=max(1, ring_offset + 2),
        )

    def announce_to_screen_reader(self, message: str, priority: str = "polite") -> None:
        """
        Queue a message to be announced by screen readers.

        Args:
            message: Text to announce
            priority: "polite" (waits for pause) or "assertive" (interrupts)
        """
        # Store announcement for screen reader integration
        self._accessibility.live_region = priority
        self._fire_event(
            UIEventType.VALUE_CHANGED,
            {
                "announcement": message,
                "priority": priority,
                "component_id": self._component_id,
            },
        )

    def get_minimum_touch_target(self) -> Tuple[int, int]:
        """
        Get minimum touch target size for WCAG 2.5.5 compliance.

        Returns:
            Minimum (width, height) in pixels (48x48 recommended)
        """
        return (48, 48)

    def meets_touch_target_size(self) -> bool:
        """
        Check if component meets minimum touch target size requirements.

        Returns:
            True if size meets WCAG 2.5.5 (48x48px minimum)
        """
        min_w, min_h = self.get_minimum_touch_target()
        return self._size[0] >= min_w and self._size[1] >= min_h
