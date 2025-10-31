"""Zone trigger element for area-based events."""

from typing import Any, Callable, Dict, Optional, Tuple

import pygame

from ..interfaces import CollisionData, ElementType
from .element_base import ZoneElementBase


class ZoneTrigger(ZoneElementBase):
    """
    Zone trigger that activates when player enters area.

    Used for events, zone transitions, cutscenes, etc.
    """

    def __init__(
        self,
        element_id: str,
        position: Tuple[float, float],
        width: float,
        height: float,
        trigger_type: str = "event",  # "event", "transition", "cutscene"
        on_enter: Optional[Callable[[], None]] = None,
        on_exit: Optional[Callable[[], None]] = None,
        one_time: bool = False,
        active: bool = True,
    ):
        """Initialize zone trigger."""
        collision_data = CollisionData(
            rect=pygame.Rect(
                int(position[0]), int(position[1]), int(width), int(height)
            ),
            is_solid=False,
            collision_layer=2,
            damage_on_touch=0.0,
            bounce_factor=0.0,
        )

        super().__init__(
            element_id=element_id,
            element_type=ElementType.TRIGGER,
            position=position,
            active=active,
            collision_data=collision_data,
        )

        self._trigger_type = trigger_type
        self._on_enter = on_enter
        self._on_exit = on_exit
        self._one_time = one_time
        self._triggered = False
        self._entity_inside = False
        self._width = width
        self._height = height

    def get_trigger_type(self) -> str:
        """Get the type of trigger."""
        return self._trigger_type

    def is_triggered(self) -> bool:
        """Check if trigger has been activated."""
        return self._triggered

    def check_entity_overlap(self, x: float, y: float, w: float, h: float) -> bool:
        """
        Check if an entity overlaps this trigger.

        Args:
            x, y: Entity position
            w, h: Entity size

        Returns:
            True if entity is inside trigger area
        """
        if not self._active or (self._one_time and self._triggered):
            return False

        entity_rect = pygame.Rect(int(x), int(y), int(w), int(h))
        overlap = (
            self._collision_data.rect.colliderect(entity_rect)
            if self._collision_data
            else False
        )

        # Handle enter/exit events
        if overlap and not self._entity_inside:
            self._on_trigger_enter()
        elif not overlap and self._entity_inside:
            self._on_trigger_exit()

        self._entity_inside = overlap
        return overlap

    def _on_trigger_enter(self) -> None:
        """Handle entity entering trigger."""
        self._triggered = True
        if self._on_enter:
            self._on_enter()

        if self._one_time:
            self._active = False

    def _on_trigger_exit(self) -> None:
        """Handle entity exiting trigger."""
        if self._on_exit:
            self._on_exit()

    def reset(self) -> None:
        """Reset trigger state."""
        self._triggered = False
        self._entity_inside = False
        self._active = True

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render trigger (debug mode)."""
        if not self._active:
            return

        screen_x = int(self._position[0] - camera_offset[0])
        screen_y = int(self._position[1] - camera_offset[1])

        color = (255, 255, 0, 100) if not self._triggered else (0, 255, 0, 100)
        rect = pygame.Rect(screen_x, screen_y, int(self._width), int(self._height))

        # Draw semi-transparent trigger area
        s = pygame.Surface((int(self._width), int(self._height)))
        s.set_alpha(100)
        s.fill(color[:3])
        surface.blit(s, (screen_x, screen_y))

        # Draw border
        pygame.draw.rect(surface, color[:3], rect, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        data = super().to_dict()
        data.update(
            {
                "trigger_type": self._trigger_type,
                "one_time": self._one_time,
                "triggered": self._triggered,
                "width": self._width,
                "height": self._height,
            }
        )
        return data

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load from dictionary."""
        super().from_dict(data)
        if "trigger_type" in data:
            self._trigger_type = data["trigger_type"]
        if "one_time" in data:
            self._one_time = data["one_time"]
        if "triggered" in data:
            self._triggered = data["triggered"]
