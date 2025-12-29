"""
Pause Menu

In-game pause menu with resume, settings, and quit options.
"""

from enum import Enum, auto
from typing import Callable, Optional, Tuple

import pygame

from kaiju_guardians.ui.factories.component_factory import ComponentFactory
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


class PauseMenuAction(Enum):
    """Pause menu actions"""

    RESUME = auto()
    SETTINGS = auto()
    MAIN_MENU = auto()
    NONE = auto()


class PauseMenu:
    """
    Pause menu displayed during gameplay.

    Features:
    - Resume button
    - Settings button
    - Return to Main Menu button
    - Semi-transparent overlay
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        on_action: Optional[Callable[[PauseMenuAction], None]] = None,
    ):
        """
        Initialize pause menu.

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
        self._visible = False
        self._last_action = PauseMenuAction.NONE

        # Create container panel
        panel_width = 350
        panel_height = 400
        panel_x = (screen_size[0] - panel_width) // 2
        panel_y = (screen_size[1] - panel_height) // 2

        self._container = self._factory.create_panel(
            position=(panel_x, panel_y),
            size=(panel_width, panel_height),
        )

        # Create title - use theme warning color (yellow) for pause emphasis
        title_color = (
            self._theme.get_color("warning")
            if self._theme
            else pygame.Color(255, 235, 59)
        )
        self._title_label = self._factory.create_label(
            text="PAUSED",
            position=(panel_x + 100, panel_y + 50),
            font_size=32,  # Typography.H3
            color=title_color,
        )

        # Create buttons
        button_width = 280
        button_height = 55
        button_x = panel_x + (panel_width - button_width) // 2
        button_start_y = panel_y + 130
        button_spacing = 80  # Design System v2.0: SpacingScale.MASSIVE

        self._resume_button = self._factory.create_button(
            text="Resume",
            position=(button_x, button_start_y),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(PauseMenuAction.RESUME),
            font_size=18,
        )

        self._settings_button = self._factory.create_button(
            text="Settings",
            position=(button_x, button_start_y + button_spacing),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(PauseMenuAction.SETTINGS),
            font_size=18,
        )

        self._main_menu_button = self._factory.create_button(
            text="Main Menu",
            position=(button_x, button_start_y + button_spacing * 2),
            size=(button_width, button_height),
            on_click=lambda e: self._handle_action(PauseMenuAction.MAIN_MENU),
            font_size=18,
        )

        # Add components to container
        self._container.add_child(self._title_label)
        self._container.add_child(self._resume_button)
        self._container.add_child(self._settings_button)
        self._container.add_child(self._main_menu_button)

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
    def last_action(self) -> PauseMenuAction:
        """Last menu action taken"""
        return self._last_action

    def reset(self) -> None:
        """Reset menu state"""
        self._last_action = PauseMenuAction.NONE

    def show(self) -> None:
        """Show pause menu"""
        self.visible = True

    def hide(self) -> None:
        """Hide pause menu"""
        self.visible = False

    def toggle(self) -> None:
        """Toggle pause menu visibility"""
        self.visible = not self.visible

    def update(self, delta_time: float) -> None:
        """Update menu components"""
        if self._visible:
            self._container.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render menu"""
        if self._visible:
            # Draw semi-transparent overlay
            overlay = pygame.Surface(self._screen_size, pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            surface.blit(overlay, (0, 0))

            # Render menu components
            self._container.render(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events"""
        if self._visible:
            # Handle ESC key to resume
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self._handle_action(PauseMenuAction.RESUME)
                return True

            return self._container.handle_event(event)

        # Show pause menu on ESC key
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.show()
            return True

        return False

    def _handle_action(self, action: PauseMenuAction) -> None:
        """Handle menu action"""
        self._last_action = action

        # Auto-hide on resume
        if action == PauseMenuAction.RESUME:
            self.hide()

        if self._on_action:
            self._on_action(action)
