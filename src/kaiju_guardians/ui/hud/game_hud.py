"""Heads-up display showing game information during gameplay."""

from __future__ import annotations

import time
from dataclasses import dataclass
from math import isclose
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.components.health_bar import HealthBar
from kaiju_guardians.ui.components.label import Label
from kaiju_guardians.ui.components.panel import Panel
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


@dataclass(frozen=True)
class HUDEvent:
    """Structured diagnostic payload for HUD activity."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {"name": self.name, "timestamp": self.timestamp}
        payload.update(self.details)
        return payload


HUDLogger = Callable[[HUDEvent], None]


class GameHUD:
    """
    Game HUD displaying character stats, score, and other gameplay info.

    Components:
    - Character health bar
    - Character energy bar
    - Score display
    - Level indicator
    - Ability cooldown indicators

    Diagnostics:
    - hud_initialized (resolution/theme snapshot)
    - hud_visibility_changed (toggle state)
    - hud_health_updated (current/max/percent)
    - hud_energy_updated (current/max/percent)
    - hud_character_updated (active character name)
    - hud_score_updated (score integer)
    - hud_level_updated (level integer)
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        event_logger: Optional[HUDLogger] = None,
    ):
        """
        Initialize game HUD.

        Args:
            screen_size: Screen dimensions (width, height)
            theme: UI theme
        """
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._event_logger = event_logger
        self._events: List[HUDEvent] = []
        self._max_event_history = 100

        # Create HUD container - use theme background with custom alpha
        hud_bg_color = self._theme.get_color("background")
        hud_bg_with_alpha = pygame.Color(
            hud_bg_color.r, hud_bg_color.g, hud_bg_color.b, 180
        )
        self._container = Panel(
            position=(0, 0),
            size=(screen_size[0], 100),
            theme=self._theme,
            background_color=hud_bg_with_alpha,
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
        self._last_score = 0
        self._last_level = 1
        self._last_character = "Character"
        self._record_event(
            "hud_initialized",
            width=screen_size[0],
            height=screen_size[1],
            theme=self._theme.__class__.__name__,
        )

    @property
    def visible(self) -> bool:
        """Whether HUD is visible"""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set HUD visibility"""
        if self._visible == value:
            return
        self._visible = value
        self._container.visible = value
        self._record_event("hud_visibility_changed", visible=value)

    def update_health(self, current: float, maximum: float) -> None:
        """Update health bar"""
        clamped_max = max(1.0, maximum)
        clamped_current = max(0.0, min(current, clamped_max))
        has_change = not isclose(
            self._health_bar.current_health,
            clamped_current,
            abs_tol=0.1,
        ) or not isclose(
            self._health_bar.max_health,
            clamped_max,
            abs_tol=0.1,
        )
        if not has_change:
            return
        self._health_bar.max_health = clamped_max
        self._health_bar.current_health = clamped_current
        self._record_event(
            "hud_health_updated",
            current=round(clamped_current, 2),
            maximum=round(clamped_max, 2),
            percent=round(clamped_current / clamped_max, 4),
        )

    def update_energy(self, current: float, maximum: float) -> None:
        """Update energy bar"""
        clamped_max = max(1.0, maximum)
        clamped_current = max(0.0, min(current, clamped_max))
        has_change = not isclose(
            self._energy_bar.current_health,
            clamped_current,
            abs_tol=0.1,
        ) or not isclose(
            self._energy_bar.max_health,
            clamped_max,
            abs_tol=0.1,
        )
        if not has_change:
            return
        self._energy_bar.max_health = clamped_max
        self._energy_bar.current_health = clamped_current
        self._record_event(
            "hud_energy_updated",
            current=round(clamped_current, 2),
            maximum=round(clamped_max, 2),
            percent=round(clamped_current / clamped_max, 4),
        )

    def update_character_name(self, name: str) -> None:
        """Update character name"""
        if name == self._last_character:
            return
        self._last_character = name
        self._character_label.text = name
        self._record_event("hud_character_updated", character=name)

    def update_score(self, score: int) -> None:
        """Update score display"""
        if score == self._last_score:
            return
        self._last_score = score
        self._score_label.text = f"Score: {score}"
        self._record_event("hud_score_updated", score=score)

    def update_level(self, level: int) -> None:
        """Update level display"""
        if level == self._last_level:
            return
        self._last_level = level
        self._level_label.text = f"Level: {level}"
        self._record_event("hud_level_updated", level=level)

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

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Return diagnostic event history as dictionaries."""
        return [event.to_dict() for event in self._events]

    def _record_event(self, event_name: str, **details: Any) -> None:
        event = HUDEvent(
            name=event_name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        if len(self._events) > self._max_event_history:
            self._events.pop(0)
        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception:
                # pragma: no cover - diagnostics should not break HUD
                pass
