"""
Button Component

Interactive button UI component with click handling, hover effects,
customizable styling, and WCAG 2.1 AA accessibility support.
"""

from typing import Callable, Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme, UIEvent, UIEventType


class Button(UIComponentBase):
    """
    Interactive button component.

    Features:
    - Click handling with callback support
    - Hover and pressed visual feedback
    - Text and icon support
    - Customizable styling via theme
    - Keyboard activation (Enter/Space when focused)
    - WCAG 2.1 AA accessibility compliance
    - Standardized focus ring rendering
    """

    def __init__(
        self,
        text: str = "Button",
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (150, 50),
        theme: Optional[IUITheme] = None,
        on_click: Optional[Callable[[UIEvent], None]] = None,
        font_size: int = 16,
        component_id: Optional[str] = None,
        accessible_description: str = "",
    ):
        """
        Initialize button component.

        Args:
            text: Button label text
            position: Position (x, y)
            size: Size (width, height)
            theme: UI theme for styling
            on_click: Callback for click events
            font_size: Font size for text
            component_id: Unique ID
            accessible_description: Extended description for screen readers
        """
        super().__init__(
            component_id=component_id,
            position=position,
            size=size,
            focusable=True,
            accessible_name=text,
            accessible_role="button",
            accessible_description=accessible_description,
        )

        self._text = text
        self._theme = theme
        self._font_size = font_size

        # Register click callback
        if on_click:
            self.register_callback(UIEventType.CLICK, on_click)

        # Text rendering cache
        self._text_surface: Optional[pygame.Surface] = None
        self._text_rect: Optional[pygame.Rect] = None
        self._needs_text_update = True

    @property
    def text(self) -> str:
        """Button text"""
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        """Set button text"""
        self._text = value
        self._accessible_name = value
        self._accessibility.name = value
        self._needs_text_update = True

    def update(self, delta_time: float) -> None:
        """Update button state"""
        super().update(delta_time)

        # Update text rendering if needed
        if self._needs_text_update and self._theme:
            self._render_text()
            self._needs_text_update = False

    def render(self, surface: pygame.Surface) -> None:
        """Render button to surface"""
        if not self._theme:
            return

        bounds = self.bounds

        # Get colors based on state
        bg_color = self._theme.get_color("primary", self.state)
        border_color = self._theme.get_color("border", self.state)
        border_width = self._theme.get_border_width("button", self.state)
        border_radius = self._theme.get_border_radius("button")

        # Draw button background
        pygame.draw.rect(surface, bg_color, bounds, border_radius=border_radius)

        # Draw border
        if border_width > 0:
            pygame.draw.rect(
                surface,
                border_color,
                bounds,
                width=border_width,
                border_radius=border_radius,
            )

        # Draw text
        if self._text_surface and self._text_rect:
            # Center text in button
            text_x = bounds.centerx - self._text_rect.width // 2
            text_y = bounds.centery - self._text_rect.height // 2
            surface.blit(self._text_surface, (text_x, text_y))

        # Draw focus ring for accessibility (WCAG 2.4.7)
        self.render_focus_ring(surface, bounds)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events including keyboard activation"""
        handled = super().handle_event(event)

        # Handle keyboard activation when focused
        if (
            self.has_focus
            and event.type == pygame.KEYDOWN
            and event.key in (pygame.K_RETURN, pygame.K_SPACE)
        ):
            self._fire_event(UIEventType.CLICK, {"key": event.key})
            return True

        return handled

    def _render_text(self) -> None:
        """Render text to cached surface"""
        if not self._theme:
            return

        font = self._theme.get_font("default", self._font_size)
        text_color = self._theme.get_color("text", self.state)

        self._text_surface = font.render(self._text, True, text_color)
        self._text_rect = self._text_surface.get_rect()
