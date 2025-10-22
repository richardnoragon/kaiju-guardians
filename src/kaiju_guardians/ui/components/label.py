"""
Label Component

Simple text display UI component.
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
    """

    def __init__(
        self,
        text: str = "",
        position: Tuple[int, int] = (0, 0),
        theme: Optional[IUITheme] = None,
        font_size: int = 16,
        color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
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

        # Text rendering cache
        self._text_surface: Optional[pygame.Surface] = None
        self._needs_text_update = True

    @property
    def text(self) -> str:
        """Label text"""
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        """Set label text"""
        self._text = value
        self._needs_text_update = True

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
