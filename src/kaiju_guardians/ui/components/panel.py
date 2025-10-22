"""
Panel Component

Container panel UI component for grouping other components.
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
    """

    def __init__(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (300, 200),
        theme: Optional[IUITheme] = None,
        background_color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
    ):
        """
        Initialize panel.

        Args:
            position: Position (x, y)
            size: Size (width, height)
            theme: UI theme for styling
            background_color: Custom background color
            component_id: Unique ID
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

    @property
    def children(self) -> List[IUIComponent]:
        """List of child components"""
        return self._children.copy()

    def add_child(self, component: IUIComponent) -> None:
        """Add a child component"""
        if component not in self._children:
            self._children.append(component)

    def remove_child(self, component_id: str) -> bool:
        """Remove a child component by ID"""
        for i, child in enumerate(self._children):
            if child.component_id == component_id:
                self._children.pop(i)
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

    def update(self, delta_time: float) -> None:
        """Update panel and children"""
        super().update(delta_time)

        for child in self._children:
            if child.visible:
                child.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render panel and children"""
        bounds = self.bounds

        # Get colors
        if self._background_color:
            bg_color = self._background_color
        elif self._theme:
            bg_color = self._theme.get_color("background")
        else:
            bg_color = pygame.Color(45, 45, 48)

        border_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(100, 100, 100)
        )
        border_radius = self._theme.get_border_radius("panel") if self._theme else 3

        # Draw panel background
        pygame.draw.rect(surface, bg_color, bounds, border_radius=border_radius)

        # Draw border
        pygame.draw.rect(
            surface,
            border_color,
            bounds,
            width=1,
            border_radius=border_radius,
        )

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
