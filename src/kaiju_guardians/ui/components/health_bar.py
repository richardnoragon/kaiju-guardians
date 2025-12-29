"""
HealthBar Component

Visual health bar UI component for displaying character health.
Includes WCAG 2.1 AA accessibility support with non-color indicators.
"""

from typing import Optional, Tuple

import pygame

from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    EasingType,
    apply_easing,
    lerp_with_easing,
)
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
    - WCAG 2.1 AA accessibility support (non-color indicators)
    - Screen reader support with progressbar role
    """

    # Health thresholds for visual indicators
    HEALTH_CRITICAL_THRESHOLD = 0.20  # Below 20%
    HEALTH_LOW_THRESHOLD = 0.35  # Below 35%
    HEALTH_MEDIUM_THRESHOLD = 0.60  # Below 60%
    # VIS-007 A12: Smooth health transition timing
    HEALTH_LERP_MS = AnimationDuration.HEALTH_LERP  # 150ms
    HEALTH_EASING = EasingType.EASE_OUT

    def __init__(
        self,
        position: Tuple[int, int] = (0, 0),
        size: Tuple[int, int] = (200, 20),
        current_health: float = 100.0,
        max_health: float = 100.0,
        theme: Optional[IUITheme] = None,
        show_text: bool = True,
        show_pattern: bool = True,
        character_name: str = "Character",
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
            show_pattern: Whether to show accessibility patterns
            character_name: Name for screen reader announcements
            component_id: Unique ID
        """
        super().__init__(
            component_id=component_id,
            position=position,
            size=size,
            focusable=False,
            accessible_name=f"{character_name} health",
            accessible_role="progressbar",
            accessible_description=f"Shows {character_name}'s current health level",
        )

        # VIS-011: Add aria-live for health change announcements
        self._accessibility.live_region = "polite"

        self._current_health = current_health
        self._max_health = max_health
        self._theme = theme
        self._show_text = show_text
        self._show_pattern = show_pattern
        self._character_name = character_name

        # Smooth transition
        self._display_health = current_health
        self._target_health = current_health  # VIS-007 A12: Track target for lerp
        self._health_lerp_elapsed = 0.0  # VIS-007 A12: Lerp progress
        self._transition_speed = 50.0  # HP per second (fallback)
        self._surface: Optional[pygame.Surface] = None
        self._needs_redraw = True

        # Track last announced health state for screen readers
        self._last_announced_state: Optional[str] = None

        # Update accessibility values
        self._update_accessibility_info()

    def _update_accessibility_info(self) -> None:
        """Update accessibility info with current health values."""
        self._accessibility.value_min = 0.0
        self._accessibility.value_max = self._max_health
        self._accessibility.value_now = self._current_health
        health_pct = int((self._current_health / self._max_health) * 100)
        self._accessibility.value_text = (
            f"{self._character_name} health: "
            f"{int(self._current_health)} of {int(self._max_health)} "
            f"({health_pct} percent)"
        )

    def _get_health_state(self) -> str:
        """Get current health state for announcements."""
        health_pct = self._current_health / self._max_health
        if health_pct <= self.HEALTH_CRITICAL_THRESHOLD:
            return "critical"
        elif health_pct <= self.HEALTH_LOW_THRESHOLD:
            return "low"
        elif health_pct <= self.HEALTH_MEDIUM_THRESHOLD:
            return "medium"
        else:
            return "healthy"

    @property
    def current_health(self) -> float:
        """Current health value"""
        return self._current_health

    @current_health.setter
    def current_health(self, value: float) -> None:
        """Set current health"""
        clamped = max(0.0, min(value, self._max_health))
        if clamped != self._current_health:
            old_state = self._get_health_state()
            self._current_health = clamped
            # VIS-007 A12: Start lerp animation to new health value
            self._target_health = clamped
            self._health_lerp_elapsed = 0.0
            self._needs_redraw = True
            self._update_accessibility_info()

            # Announce significant health changes
            new_state = self._get_health_state()
            if new_state != old_state and new_state != self._last_announced_state:
                self._last_announced_state = new_state
                self._announce_health_change(new_state)

    def _announce_health_change(self, state: str) -> None:
        """Announce health state change to screen readers."""
        messages = {
            "critical": f"Warning! {self._character_name} health is critical!",
            "low": f"{self._character_name} health is low",
            "medium": f"{self._character_name} health is moderate",
            "healthy": f"{self._character_name} health is good",
        }
        priority = "assertive" if state == "critical" else "polite"
        self.announce_to_screen_reader(messages.get(state, ""), priority)

    @property
    def max_health(self) -> float:
        """Maximum health value"""
        return self._max_health

    @max_health.setter
    def max_health(self, value: float) -> None:
        """Set maximum health"""
        new_max = max(1.0, value)
        if new_max != self._max_health:
            self._max_health = new_max
            self._needs_redraw = True
            self._update_accessibility_info()
        if self._current_health > self._max_health:
            self._current_health = self._max_health
            self._needs_redraw = True
            self._update_accessibility_info()

    def update(self, delta_time: float) -> None:
        """Update health bar with smooth transitions"""
        super().update(delta_time)

        # VIS-007 A12: Smooth lerp transition with easing
        if abs(self._display_health - self._target_health) > 0.1:
            self._health_lerp_elapsed += delta_time * 1000
            progress = min(1.0, self._health_lerp_elapsed / self.HEALTH_LERP_MS)
            eased = apply_easing(progress, self.HEALTH_EASING)
            # Calculate starting point for this lerp cycle
            start = self._display_health
            self._display_health = lerp_with_easing(start, self._target_health, eased)
            if progress >= 1.0:
                self._display_health = self._target_health
                self._health_lerp_elapsed = 0.0
            self._needs_redraw = True
        else:
            self._display_health = self._target_health

    def render(self, surface: pygame.Surface) -> None:
        """Render health bar to surface"""
        cached = self._ensure_surface()
        surface.blit(cached, self.position)

    def _get_health_color(self) -> pygame.Color:
        """Get health bar color based on percentage"""
        health_pct = self._current_health / self._max_health

        if health_pct > self.HEALTH_MEDIUM_THRESHOLD:
            # Green for high health - use theme success color
            if self._theme:
                return self._theme.get_color("success")
            return pygame.Color(76, 175, 80)
        elif health_pct > self.HEALTH_LOW_THRESHOLD:
            # Yellow for medium health - use theme warning color
            if self._theme:
                return self._theme.get_color("warning")
            return pygame.Color(255, 235, 59)
        else:
            # Red for low health - use theme error color
            if self._theme:
                return self._theme.get_color("error")
            return pygame.Color(244, 67, 54)

    def _draw_accessibility_pattern(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        health_pct: float,
    ) -> None:
        """
        Draw non-color accessibility patterns for colorblind users.

        WCAG 1.4.1: Information conveyed by color is also available
        through other means.
        """
        if not self._show_pattern:
            return

        if health_pct <= self.HEALTH_CRITICAL_THRESHOLD:
            # Critical: Dense diagonal stripes
            self._draw_stripe_pattern(surface, rect, spacing=4, width=2)
        elif health_pct <= self.HEALTH_LOW_THRESHOLD:
            # Low: Sparse diagonal stripes
            self._draw_stripe_pattern(surface, rect, spacing=8, width=1)
        elif health_pct <= self.HEALTH_MEDIUM_THRESHOLD:
            # Medium: Dotted pattern
            self._draw_dot_pattern(surface, rect, spacing=6)
        # High health: No pattern (solid fill)

    def _draw_stripe_pattern(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        spacing: int = 6,
        width: int = 1,
    ) -> None:
        """Draw diagonal stripe pattern overlay."""
        # Use semi-transparent white for accessibility pattern overlay
        if self._theme:
            base_color = self._theme.get_color("text")
            stripe_color = pygame.Color(base_color.r, base_color.g, base_color.b, 80)
        else:
            stripe_color = pygame.Color(255, 255, 255, 80)

        for offset in range(-rect.height, rect.width + rect.height, spacing):
            start_x = rect.x + offset
            start_y = rect.y
            end_x = rect.x + offset + rect.height
            end_y = rect.y + rect.height

            # Clip to rect bounds
            if start_x < rect.x:
                start_y += rect.x - start_x
                start_x = rect.x
            if end_x > rect.right:
                end_y -= end_x - rect.right
                end_x = rect.right

            if start_y < rect.bottom and end_y > rect.y:
                pygame.draw.line(
                    surface,
                    stripe_color,
                    (start_x, start_y),
                    (end_x, min(end_y, rect.bottom)),
                    width,
                )

    def _draw_dot_pattern(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        spacing: int = 6,
    ) -> None:
        """Draw dot pattern overlay."""
        # Use semi-transparent white for accessibility pattern overlay
        if self._theme:
            base_color = self._theme.get_color("text")
            dot_color = pygame.Color(base_color.r, base_color.g, base_color.b, 60)
        else:
            dot_color = pygame.Color(255, 255, 255, 60)

        for x in range(rect.x + spacing // 2, rect.right, spacing):
            for y in range(rect.y + spacing // 2, rect.bottom, spacing):
                pygame.draw.circle(surface, dot_color, (x, y), 1)

    def _ensure_surface(self) -> pygame.Surface:
        size = self.size
        surface_resize_needed = (
            self._surface is None
            or self._surface.get_width() != size[0]
            or self._surface.get_height() != size[1]
        )
        if surface_resize_needed:
            base_surface = pygame.Surface(size, pygame.SRCALPHA)
            self._surface = base_surface.convert_alpha()
            self._needs_redraw = True

        assert self._surface is not None

        if self._needs_redraw:
            self._surface.fill((0, 0, 0, 0))
            local_rect = pygame.Rect(0, 0, size[0], size[1])

            if self._theme:
                bg_color = self._theme.get_color("health_background")
                health_color = self._get_health_color()
                border_color = self._theme.get_color("border")
            else:
                bg_color = (
                    self._theme.get_color("background")
                    if self._theme
                    else pygame.Color(50, 50, 50)
                )
                health_color = self._get_health_color()
                border_color = (
                    self._theme.get_color("border")
                    if self._theme
                    else pygame.Color(100, 100, 100)
                )

            pygame.draw.rect(
                self._surface,
                bg_color,
                local_rect,
                border_radius=3,
            )

            health_pct = self._display_health / self._max_health
            health_pct = max(0.0, min(health_pct, 1.0))
            fill_width = int(local_rect.width * health_pct)
            if fill_width > 0:
                fill_rect = pygame.Rect(0, 0, fill_width, local_rect.height)
                pygame.draw.rect(
                    self._surface,
                    health_color,
                    fill_rect,
                    border_radius=3,
                )

                # Draw accessibility pattern overlay
                self._draw_accessibility_pattern(
                    self._surface,
                    fill_rect,
                    health_pct,
                )

            pygame.draw.rect(
                self._surface,
                border_color,
                local_rect,
                width=2,
                border_radius=3,
            )

            if self._show_text and self._theme:
                font = self._theme.get_font("default", 14)  # Typography.BODY_SM
                text = f"{int(self._current_health)}/{int(self._max_health)}"
                text_color = self._theme.get_color("text")
                text_surface = font.render(
                    text,
                    True,
                    text_color,
                )
                text_rect = text_surface.get_rect(center=local_rect.center)
                self._surface.blit(text_surface, text_rect)

            self._needs_redraw = False

        return self._surface
