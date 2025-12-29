"""
Label Component

Simple text display UI component with accessibility support.

Accessibility Features:
- Automatic accessible_name from text content
- Support for aria-live regions for dynamic content
- Screen reader announcements for text changes
"""

from typing import Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme


class Label(UIComponentBase):
    """
    Text label component for displaying static or dynamic text.

    Features:
    - Text rendering with theme support
    - Automatic size calculation
    - Text alignment options
    - Color customization
    - WCAG 2.1 AA compliant accessibility

    Accessibility:
    - role: "text" (static) or "status" (live region)
    - accessible_name: text content
    - live_region: "polite" for dynamic labels
    """

    def __init__(
        self,
        text: str = "",
        position: Tuple[int, int] = (0, 0),
        theme: Optional[IUITheme] = None,
        font_size: int = 16,
        color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
        is_live_region: bool = False,
        accessible_description: Optional[str] = None,
    ):
        """
        Initialize label component.

        Args:
            text: Label text
            position: Position (x, y)
            theme: UI theme for styling
            font_size: Font size
            color: Custom text color (overrides theme)
            component_id: Unique ID
            is_live_region: If True, announces text changes to screen readers
            accessible_description: Optional description for screen readers
        """
        # Calculate initial size based on text
        initial_size = (100, 30)

        super().__init__(
            component_id=component_id,
            position=position,
            size=initial_size,
            focusable=False,
        )

        self._text = text
        self._theme = theme
        self._font_size = font_size
        self._custom_color = color
        self._is_live_region = is_live_region
        self._accessible_description_text = accessible_description

        # Text rendering cache
        self._text_surface: Optional[pygame.Surface] = None
        self._needs_text_update = True

        # Initialize accessibility info
        self._update_accessibility_info()

    def _update_accessibility_info(self) -> None:
        """Update accessibility information based on current state."""
        # Use property setters to update accessibility
        self.accessible_role = "status" if self._is_live_region else "text"
        self.accessible_name = self._text
        if self._accessible_description_text:
            self.accessible_description = self._accessible_description_text

    @property
    def text(self) -> str:
        """Label text"""
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        """Set label text and announce change if live region."""
        old_text = self._text
        self._text = value
        self._needs_text_update = True
        self._update_accessibility_info()

        # Announce text change for live regions
        if self._is_live_region and old_text != value and value:
            self.announce_to_screen_reader(value)

    @property
    def is_live_region(self) -> bool:
        """Whether this label announces changes to screen readers."""
        return self._is_live_region

    @is_live_region.setter
    def is_live_region(self, value: bool) -> None:
        """Set whether this label is a live region."""
        self._is_live_region = value
        self._update_accessibility_info()

    def update(self, delta_time: float) -> None:
        """Update label"""
        super().update(delta_time)

        if self._needs_text_update:
            self._render_text()
            self._needs_text_update = False

    def render(self, surface: pygame.Surface) -> None:
        """Render label to surface"""
        if self._text_surface:
            surface.blit(self._text_surface, self.position)

    def _render_text(self) -> None:
        """Render text to cached surface"""
        if not self._theme:
            return

        font = self._theme.get_font("default", self._font_size)

        # Use custom color or theme color
        if self._custom_color:
            text_color = self._custom_color
        else:
            text_color = self._theme.get_color("text", self.state)

        self._text_surface = font.render(self._text, True, text_color)

        # Update size based on rendered text
        if self._text_surface:
            self._size = self._text_surface.get_size()
