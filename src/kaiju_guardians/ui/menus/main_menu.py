"""
Main Menu

Main game menu with start, settings, and quit options.
"""

from enum import Enum, auto
from typing import Callable, Optional, Tuple

import pygame

from kaiju_guardians.ui.components.button import Button
from kaiju_guardians.ui.components.label import Label
from kaiju_guardians.ui.components.panel import Panel
from kaiju_guardians.ui.factories.component_factory import ComponentFactory
from kaiju_guardians.ui.interfaces import IUITheme, UIEvent
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


class MenuAction(Enum):
    """Menu actions"""

    START_GAME = auto()
    SETTINGS = auto()
    QUIT = auto()
    NONE = auto()


class MainMenu:
    """
    Main menu UI for game start screen.

    Features:
    - Start Game button
    - Settings button
    - Quit button
    - Title display
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        on_action: Optional[Callable[[MenuAction], None]] = None,
    ):
        """
        Initialize main menu.

        Args:
            screen_size: Screen dimensions (width, height)
            theme: UI theme
            on_action: Callback for menu actions
        """
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._on_action = on_action
        self._factory = ComponentFactory(self._theme)

        # Menu state
        self._visible = True
        self._last_action = MenuAction.NONE

        # Create container panel
        panel_width = 400
        panel_height = 450
        panel_x = (screen_size[0] - panel_width) // 2
        panel_y = (screen_size[1] - panel_height) // 2

        self._container = self._factory.create_panel(
            position=(panel_x, panel_y),
            size=(panel_width, panel_height),
        )

        # Create title
        self._title_label = self._factory.create_label(
            text="KAIJU GUARDIANS",
            position=(panel_x + 50, panel_y + 50),
            font_size=32,
            color=pygame.Color(70, 130, 180),
        )

        # Create buttons
        button_width = 300
        button_height = 60
        button_x = panel_x + (panel_width - button_width) // 2
        button_start_y = panel_y + 150
        button_spacing = 80

        self._start_button = self._factory.create_button(
            text="Start Game",
            position=(button_x, button_start_y),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(MenuAction.START_GAME),
            font_size=20,
        )

        self._settings_button = self._factory.create_button(
            text="Settings",
            position=(button_x, button_start_y + button_spacing),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(MenuAction.SETTINGS),
            font_size=20,
        )

        self._quit_button = self._factory.create_button(
            text="Quit",
            position=(button_x, button_start_y + button_spacing * 2),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(MenuAction.QUIT),
            font_size=20,
        )

        # Add components to container
        self._container.add_child(self._title_label)
        self._container.add_child(self._start_button)
        self._container.add_child(self._settings_button)
        self._container.add_child(self._quit_button)

    @property
    def visible(self) -> bool:
        """Whether menu is visible"""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set menu visibility"""
        self._visible = value
        self._container.visible = value

    @property
    def last_action(self) -> MenuAction:
        """Last menu action taken"""
        return self._last_action

    def reset(self) -> None:
        """Reset menu state"""
        self._last_action = MenuAction.NONE

    def update(self, delta_time: float) -> None:
        """Update menu components"""
        if self._visible:
            self._container.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render menu"""
        if self._visible:
            # Draw semi-transparent overlay
            overlay = pygame.Surface(self._screen_size, pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surface.blit(overlay, (0, 0))

            # Render menu components
            self._container.render(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events"""
        if self._visible:
            return self._container.handle_event(event)
        return False

    def _handle_action(self, action: MenuAction) -> None:
        """Handle menu action"""
        self._last_action = action
        if self._on_action:
            self._on_action(action)
