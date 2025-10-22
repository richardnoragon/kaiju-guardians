"""
HealthBar Component

Visual health bar UI component for displaying character health.
"""

from typing import Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme


class HealthBar(UIComponentBase):
    """
    Health bar component for visualizing character health.

    Features:
    - Current/max health tracking
    - Smooth transitions
    - Color gradients based on health percentage
    - Optional text display
    """

    def __init__(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (200, 20),
        current_health: float = 100.0,
        max_health: float = 100.0,
        theme: Optional[IUITheme] = None,
        show_text: bool = True,
        component_id: Optional[str] = None,
    ):
        """
        Initialize health bar.

        Args:
            position: Position (x, y)
            size: Size (width, height)
            current_health: Current health value
            max_health: Maximum health value
            theme: UI theme for styling
            show_text: Whether to show text overlay
            component_id: Unique ID
        """
        super().__init__(
            component_id=component_id,
            position=position,
            size=size,
            focusable=False,
        )

        self._current_health = current_health
        self._max_health = max_health
        self._theme = theme
        self._show_text = show_text

        # Smooth transition
        self._display_health = current_health
        self._transition_speed = 50.0  # HP per second

    @property
    def current_health(self) -> float:
        """Current health value"""
        return self._current_health

    @current_health.setter
    def current_health(self, value: float) -> None:
        """Set current health"""
        self._current_health = max(0.0, min(value, self._max_health))

    @property
    def max_health(self) -> float:
        """Maximum health value"""
        return self._max_health

    @max_health.setter
    def max_health(self, value: float) -> None:
        """Set maximum health"""
        self._max_health = max(1.0, value)
        self._current_health = min(self._current_health, self._max_health)

    def update(self, delta_time: float) -> None:
        """Update health bar with smooth transitions"""
        super().update(delta_time)

        # Smooth transition to current health
        if abs(self._display_health - self._current_health) > 0.1:
            if self._display_health < self._current_health:
                self._display_health = min(
                    self._display_health + self._transition_speed * delta_time,
                    self._current_health,
                )
            else:
                self._display_health = max(
                    self._display_health - self._transition_speed * delta_time,
                    self._current_health,
                )
        else:
            self._display_health = self._current_health

    def render(self, surface: pygame.Surface) -> None:
        """Render health bar to surface"""
        bounds = self.bounds

        # Get colors
        if self._theme:
            bg_color = self._theme.get_color("health_background")
            health_color = self._get_health_color()
            border_color = self._theme.get_color("border")
        else:
            bg_color = pygame.Color(50, 50, 50)
            health_color = pygame.Color(76, 175, 80)
            border_color = pygame.Color(100, 100, 100)

        # Draw background
        pygame.draw.rect(surface, bg_color, bounds, border_radius=3)

        # Draw health fill
        health_pct = self._display_health / self._max_health
        fill_width = int(bounds.width * health_pct)
        if fill_width > 0:
            fill_rect = pygame.Rect(bounds.x, bounds.y, fill_width, bounds.height)
            pygame.draw.rect(surface, health_color, fill_rect, border_radius=3)

        # Draw border
        pygame.draw.rect(surface, border_color, bounds, width=2, border_radius=3)

        # Draw text overlay
        if self._show_text and self._theme:
            font = self._theme.get_font("default", 12)
            text = f"{int(self._current_health)}/{int(self._max_health)}"
            text_surface = font.render(text, True, pygame.Color(255, 255, 255))
            text_rect = text_surface.get_rect(center=bounds.center)
            surface.blit(text_surface, text_rect)

    def _get_health_color(self) -> pygame.Color:
        """Get health bar color based on percentage"""
        health_pct = self._current_health / self._max_health

        if health_pct > 0.6:
            # Green for high health
            return pygame.Color(76, 175, 80)
        elif health_pct > 0.3:
            # Yellow for medium health
            return pygame.Color(255, 235, 59)
        else:
            # Red for low health
            return pygame.Color(244, 67, 54)
