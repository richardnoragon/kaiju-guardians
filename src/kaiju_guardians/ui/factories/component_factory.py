"""
Component Factory

Factory for creating UI components with consistent configuration.
"""

from typing import Callable, Optional, Tuple

import pygame

from kaiju_guardians.ui.components.button import Button
from kaiju_guardians.ui.components.health_bar import HealthBar
from kaiju_guardians.ui.components.label import Label
from kaiju_guardians.ui.components.panel import Panel
from kaiju_guardians.ui.interfaces import IUITheme, UIEvent
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


class ComponentFactory:
    """
    Factory for creating UI components.

    Provides a centralized way to create UI components with
    consistent theming and configuration.
    """

    def __init__(self, theme: Optional[IUITheme] = None):
        """
        Initialize component factory.

        Args:
            theme: UI theme to use for created components (defaults to DefaultTheme)
        """
        self._theme = theme or DefaultTheme()

    @property
    def theme(self) -> IUITheme:
        """Current theme"""
        return self._theme

    @theme.setter
    def theme(self, value: IUITheme) -> None:
        """Set theme"""
        self._theme = value

    # -------------------------------------------------------------------------
    # Button Factory Methods
    # -------------------------------------------------------------------------

    def create_button(
        self,
        text: str = "Button",
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (150, 50),
        on_click: Optional[Callable[[UIEvent], None]] = None,
        font_size: int = 16,
        component_id: Optional[str] = None,
        accessible_description: str = "",
    ) -> Button:
        """
        Create a button component.

        Args:
            text: Button label text
            position: Position (x, y)
            size: Size (width, height)
            on_click: Click callback
            font_size: Font size
            component_id: Unique ID
            accessible_description: Screen reader description (VIS-011)

        Returns:
            Button instance
        """
        return Button(
            text=text,
            position=position,
            size=size,
            theme=self._theme,
            on_click=on_click,
            font_size=font_size,
            component_id=component_id,
            accessible_description=accessible_description,
        )

    # -------------------------------------------------------------------------
    # Label Factory Methods
    # -------------------------------------------------------------------------

    def create_label(
        self,
        text: str = "",
        position: Tuple[int, int] = (0, 0),
        font_size: int = 16,
        color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
    ) -> Label:
        """
        Create a label component.

        Args:
            text: Label text
            position: Position (x, y)
            font_size: Font size
            color: Custom text color
            component_id: Unique ID

        Returns:
            Label instance
        """
        return Label(
            text=text,
            position=position,
            theme=self._theme,
            font_size=font_size,
            color=color,
            component_id=component_id,
        )

    # -------------------------------------------------------------------------
    # HealthBar Factory Methods
    # -------------------------------------------------------------------------

    def create_health_bar(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (200, 20),
        current_health: float = 100.0,
        max_health: float = 100.0,
        show_text: bool = True,
        component_id: Optional[str] = None,
    ) -> HealthBar:
        """
        Create a health bar component.

        Args:
            position: Position (x, y)
            size: Size (width, height)
            current_health: Current health value
            max_health: Maximum health value
            show_text: Whether to show text overlay
            component_id: Unique ID

        Returns:
            HealthBar instance
        """
        return HealthBar(
            position=position,
            size=size,
            current_health=current_health,
            max_health=max_health,
            theme=self._theme,
            show_text=show_text,
            component_id=component_id,
        )

    # -------------------------------------------------------------------------
    # Panel Factory Methods
    # -------------------------------------------------------------------------

    def create_panel(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (300, 200),
        background_color: Optional[pygame.Color] = None,
        component_id: Optional[str] = None,
    ) -> Panel:
        """
        Create a panel component.

        Args:
            position: Position (x, y)
            size: Size (width, height)
            background_color: Custom background color
            component_id: Unique ID

        Returns:
            Panel instance
        """
        return Panel(
            position=position,
            size=size,
            theme=self._theme,
            background_color=background_color,
            component_id=component_id,
        )
