"""
UI Manager

Central coordinator for the UI system. Manages all UI components,
handles event routing, coordinates updates and rendering, and
maintains focus management.
"""

import time
from typing import Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.interfaces import (
    IUIComponent,
    UIEvent,
    UIEventType,
)


class UIManager:
    """
    Central manager for the UI system.

    Responsibilities:
    - Component registration and lifecycle management
    - Event routing to components
    - Update and render coordination
    - Focus management
    - Layer management for z-ordering
    - Performance monitoring
    """

    def __init__(
        self,
        screen: pygame.Surface,
        enable_keyboard_navigation: bool = True,
    ):
        """
        Initialize UI manager.

        Args:
            screen: pygame Surface to render UI to
            enable_keyboard_navigation: Whether to enable tab navigation
        """
        self._screen = screen
        self._enable_keyboard_navigation = enable_keyboard_navigation

        # Component storage
        self._components: Dict[str, IUIComponent] = {}
        self._render_order: List[str] = []

        # Focus management
        self._focused_component_id: Optional[str] = None
        self._focusable_components: List[str] = []

        # Performance tracking
        self._update_time = 0.0
        self._render_time = 0.0
        self._event_count = 0

    # -------------------------------------------------------------------------
    # Component Management
    # -------------------------------------------------------------------------

    def add_component(
        self,
        component: IUIComponent,
        layer: int = 0,
    ) -> None:
        """
        Add a component to the UI manager.

        Args:
            component: Component to add
            layer: Render layer (higher = rendered on top)
        """
        component_id = component.component_id

        if component_id in self._components:
            raise ValueError(f"Component with ID '{component_id}' already exists")

        self._components[component_id] = component

        # Insert into render order based on layer
        inserted = False
        for i, existing_id in enumerate(self._render_order):
            existing_component = self._components[existing_id]
            existing_layer = getattr(existing_component, "layer", 0)
            if layer < existing_layer:
                self._render_order.insert(i, component_id)
                inserted = True
                break

        if not inserted:
            self._render_order.append(component_id)

        # Track focusable components
        if getattr(component, "focusable", False):
            self._focusable_components.append(component_id)

    def remove_component(self, component_id: str) -> bool:
        """
        Remove a component from the UI manager.

        Args:
            component_id: ID of component to remove

        Returns:
            True if component was found and removed
        """
        if component_id not in self._components:
            return False

        # Clear focus if this component has it
        if self._focused_component_id == component_id:
            self._focused_component_id = None

        # Remove from tracking
        del self._components[component_id]
        self._render_order.remove(component_id)
        if component_id in self._focusable_components:
            self._focusable_components.remove(component_id)

        return True

    def get_component(self, component_id: str) -> Optional[IUIComponent]:
        """
        Get a component by ID.

        Args:
            component_id: ID of component to retrieve

        Returns:
            Component if found, None otherwise
        """
        return self._components.get(component_id)

    def clear_components(self) -> None:
        """Remove all components"""
        self._components.clear()
        self._render_order.clear()
        self._focusable_components.clear()
        self._focused_component_id = None

    def get_component_count(self) -> int:
        """Get the number of registered components"""
        return len(self._components)

    # -------------------------------------------------------------------------
    # Update and Render
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """
        Update all components.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        start_time = time.perf_counter()

        for component_id in self._render_order:
            component = self._components.get(component_id)
            if component and component.visible:
                component.update(delta_time)

        self._update_time = time.perf_counter() - start_time

    def render(self) -> None:
        """Render all visible components in render order"""
        start_time = time.perf_counter()

        for component_id in self._render_order:
            component = self._components.get(component_id)
            if component and component.visible:
                component.render(self._screen)

        self._render_time = time.perf_counter() - start_time

    # -------------------------------------------------------------------------
    # Event Handling
    # -------------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Route event to components (reverse render order for top-down hit testing).

        Args:
            event: pygame event to handle

        Returns:
            True if event was handled by a component
        """
        self._event_count += 1

        # Handle tab navigation
        if self._enable_keyboard_navigation and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self._focus_next_component(
                    reverse=bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                )
                return True

        # Route to components in reverse render order (top to bottom)
        for component_id in reversed(self._render_order):
            component = self._components.get(component_id)
            if component and component.handle_event(event):
                return True

        return False

    # -------------------------------------------------------------------------
    # Focus Management
    # -------------------------------------------------------------------------

    def set_focus(self, component_id: Optional[str]) -> None:
        """
        Set focus to a component.

        Args:
            component_id: ID of component to focus (None to clear focus)
        """
        # Clear previous focus
        if self._focused_component_id:
            component = self._components.get(self._focused_component_id)
            if component:
                component.set_focus(False)

        # Set new focus
        self._focused_component_id = component_id
        if component_id:
            component = self._components.get(component_id)
            if component:
                component.set_focus(True)

    def get_focused_component(self) -> Optional[IUIComponent]:
        """Get the currently focused component"""
        if self._focused_component_id:
            return self._components.get(self._focused_component_id)
        return None

    def _focus_next_component(self, reverse: bool = False) -> None:
        """
        Focus the next focusable component.

        Args:
            reverse: Whether to go in reverse order (Shift+Tab)
        """
        if not self._focusable_components:
            return

        # Find current index
        current_index = -1
        if self._focused_component_id:
            try:
                current_index = self._focusable_components.index(
                    self._focused_component_id
                )
            except ValueError:
                pass

        # Calculate next index
        if reverse:
            next_index = (current_index - 1) % len(self._focusable_components)
        else:
            next_index = (current_index + 1) % len(self._focusable_components)

        # Set focus
        next_component_id = self._focusable_components[next_index]
        self.set_focus(next_component_id)

    # -------------------------------------------------------------------------
    # Performance Monitoring
    # -------------------------------------------------------------------------

    def get_performance_stats(self) -> Dict[str, float]:
        """
        Get performance statistics.

        Returns:
            Dictionary with performance metrics
        """
        return {
            "update_time_ms": self._update_time * 1000,
            "render_time_ms": self._render_time * 1000,
            "total_time_ms": (self._update_time + self._render_time) * 1000,
            "component_count": len(self._components),
            "event_count": self._event_count,
        }

    def reset_performance_stats(self) -> None:
        """Reset performance counters"""
        self._event_count = 0

    # -------------------------------------------------------------------------
    # Utility Methods
    # -------------------------------------------------------------------------

    def get_component_at_position(
        self, position: Tuple[int, int]
    ) -> Optional[IUIComponent]:
        """
        Get the topmost component at a screen position.

        Args:
            position: (x, y) screen coordinates

        Returns:
            Topmost component at position, or None
        """
        # Check in reverse render order (top to bottom)
        for component_id in reversed(self._render_order):
            component = self._components.get(component_id)
            if component and component.visible and component.contains_point(position):
                return component
        return None
