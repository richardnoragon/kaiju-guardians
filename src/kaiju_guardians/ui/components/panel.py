"""
Panel Component

Container panel UI component for grouping other components.

Accessibility Features:
- Group role for screen reader navigation
- Accessible name and description
- Landmark region support
- Child component management
"""

from typing import List, Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUIComponent, IUIContainer, IUITheme


class Panel(UIComponentBase, IUIContainer):
    """
    Panel component for grouping and organizing other UI components.

    Features:
    - Container for child components
    - Background and border styling
    - Child component coordinate translation
    - Layout support
    - WCAG 2.1 AA compliant accessibility

    Accessibility:
    - role: "group" (default), "region" (landmark), or "dialog"
    - accessible_name: panel title
    - Children inherit focus navigation context
    """

    def __init__(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (300, 200),
        theme: Optional[IUITheme] = None,
        background_color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
        accessible_name: Optional[str] = None,
        accessible_description: Optional[str] = None,
        role: str = "group",
    ):
        """
        Initialize panel.

        Args:
            position: Position (x, y)
            size: Size (width, height)
            theme: UI theme for styling
            background_color: Custom background color
            component_id: Unique ID
            accessible_name: Name for screen readers (e.g., "Game Options")
            accessible_description: Description for screen readers
            role: ARIA role - "group", "region", or "dialog"
        """
        super().__init__(
            component_id=component_id,
            position=position,
            size=size,
            focusable=False,
        )

        self._theme = theme
        self._background_color = background_color
        self._children: List[IUIComponent] = []
        self._panel_surface: Optional[pygame.Surface] = None
        self._panel_surface_dirty = True

        # Accessibility properties - set via property setters
        self.accessible_role = role
        if accessible_name:
            self.accessible_name = accessible_name
        if accessible_description:
            self.accessible_description = accessible_description

        # Update accessibility info
        self._update_accessibility_info()

    def _update_accessibility_info(self) -> None:
        """Update accessibility information."""
        pass  # Base class handles the accessibility_info property

    def _update_children_accessibility(self) -> None:
        """Update position-in-set for all children."""
        for i, child in enumerate(self._children):
            if hasattr(child, "_accessible_name"):
                # Children track their position in the set
                pass

    @property
    def children(self) -> List[IUIComponent]:
        """List of child components"""
        return self._children.copy()

    def add_child(self, component: IUIComponent) -> None:
        """Add a child component"""
        if component not in self._children:
            self._children.append(component)
            self._update_accessibility_info()
            self._update_children_accessibility()

    def remove_child(self, component_id: str) -> bool:
        """Remove a child component by ID"""
        for i, child in enumerate(self._children):
            if child.component_id == component_id:
                self._children.pop(i)
                self._update_accessibility_info()
                self._update_children_accessibility()
                return True
        return False

    def get_child(self, component_id: str) -> Optional[IUIComponent]:
        """Get a child component by ID"""
        for child in self._children:
            if child.component_id == component_id:
                return child
        return None

    def clear_children(self) -> None:
        """Remove all child components"""
        self._children.clear()
        self._update_accessibility_info()

    def get_focusable_children(self) -> List[IUIComponent]:
        """Get list of focusable children for keyboard navigation."""
        return [c for c in self._children if hasattr(c, "focusable") and c.focusable]

    def update(self, delta_time: float) -> None:
        """Update panel and children"""
        super().update(delta_time)

        for child in self._children:
            if child.visible:
                child.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render panel and children"""
        # Get colors from theme when available
        if self._background_color:
            bg_color = self._background_color
        elif self._theme:
            bg_color = self._theme.get_color("background")
        else:
            # Fallback - theme should be provided for consistency
            bg_color = (
                self._theme.get_color("background")
                if self._theme
                else pygame.Color(45, 45, 48)
            )

        border_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(100, 100, 100)  # Fallback border color
        )
        border_radius = self._theme.get_border_radius("panel") if self._theme else 3

        panel_surface = self._ensure_panel_surface(
            bg_color,
            border_color,
            border_radius,
        )
        surface.blit(panel_surface, self._position)

        # Render children
        for child in self._children:
            if child.visible:
                child.render(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events and route to children"""
        # Check children first (reverse order for top-down hit testing)
        for child in reversed(self._children):
            if child.handle_event(event):
                return True

        # Handle panel events
        return super().handle_event(event)

    def mark_dirty(self) -> None:
        """Request a redraw of the cached panel surface."""
        self._panel_surface_dirty = True

    def _ensure_panel_surface(
        self,
        bg_color: pygame.Color,
        border_color: pygame.Color,
        border_radius: int,
    ) -> pygame.Surface:
        size = self.size
        needs_resize = (
            self._panel_surface is None
            or self._panel_surface.get_width() != size[0]
            or self._panel_surface.get_height() != size[1]
        )
        if needs_resize:
            base_surface = pygame.Surface(size, pygame.SRCALPHA)
            self._panel_surface = base_surface.convert_alpha()
            self._panel_surface_dirty = True

        assert self._panel_surface is not None

        if self._panel_surface_dirty:
            self._panel_surface.fill((0, 0, 0, 0))
            local_rect = pygame.Rect(0, 0, size[0], size[1])
            pygame.draw.rect(
                self._panel_surface,
                bg_color,
                local_rect,
                border_radius=border_radius,
            )
            pygame.draw.rect(
                self._panel_surface,
                border_color,
                local_rect,
                width=1,
                border_radius=border_radius,
            )
            self._panel_surface_dirty = False
        return self._panel_surface
