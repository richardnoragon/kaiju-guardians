"""
HUD System

Heads-up display showing game information during gameplay.
"""

from typing import Optional, Tuple

import pygame

from kaiju_guardians.ui.components.health_bar import HealthBar
from kaiju_guardians.ui.components.label import Label
from kaiju_guardians.ui.components.panel import Panel
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


class GameHUD:
    """
    Game HUD displaying character stats, score, and other gameplay info.

    Components:
    - Character health bar
    - Character energy bar
    - Score display
    - Level indicator
    - Ability cooldown indicators
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
    ):
        """
        Initialize game HUD.

        Args:
            screen_size: Screen dimensions (width, height)
            theme: UI theme
        """
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()

        # Create HUD container
        self._container = Panel(
            position=(0, 0),
            size=(screen_size[0], 100),
            theme=self._theme,
            background_color=pygame.Color(30, 30, 30, 180),
        )

        # Create health bar
        self._health_bar = HealthBar(
            position=(20, 20),
            size=(200, 25),
            current_health=100.0,
            max_health=100.0,
            theme=self._theme,
            show_text=True,
        )

        # Create energy bar
        self._energy_bar = HealthBar(
            position=(20, 55),
            size=(200, 20),
            current_health=100.0,
            max_health=100.0,
            theme=self._theme,
            show_text=True,
        )

        # Create character name label
        self._character_label = Label(
            text="Character",
            position=(230, 20),
            theme=self._theme,
            font_size=18,
        )

        # Create score label
        self._score_label = Label(
            text="Score: 0",
            position=(screen_size[0] - 150, 20),
            theme=self._theme,
            font_size=20,
        )

        # Create level label
        self._level_label = Label(
            text="Level: 1",
            position=(screen_size[0] - 150, 50),
            theme=self._theme,
            font_size=16,
        )

        # Add components to container
        self._container.add_child(self._health_bar)
        self._container.add_child(self._energy_bar)
        self._container.add_child(self._character_label)
        self._container.add_child(self._score_label)
        self._container.add_child(self._level_label)

        self._visible = True

    @property
    def visible(self) -> bool:
        """Whether HUD is visible"""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set HUD visibility"""
        self._visible = value
        self._container.visible = value

    def update_health(self, current: float, maximum: float) -> None:
        """Update health bar"""
        self._health_bar.current_health = current
        self._health_bar.max_health = maximum

    def update_energy(self, current: float, maximum: float) -> None:
        """Update energy bar"""
        self._energy_bar.current_health = current
        self._energy_bar.max_health = maximum

    def update_character_name(self, name: str) -> None:
        """Update character name"""
        self._character_label.text = name

    def update_score(self, score: int) -> None:
        """Update score display"""
        self._score_label.text = f"Score: {score}"

    def update_level(self, level: int) -> None:
        """Update level display"""
        self._level_label.text = f"Level: {level}"

    def update(self, delta_time: float) -> None:
        """Update HUD components"""
        if self._visible:
            self._container.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render HUD"""
        if self._visible:
            self._container.render(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events"""
        if self._visible:
            return self._container.handle_event(event)
        return False
