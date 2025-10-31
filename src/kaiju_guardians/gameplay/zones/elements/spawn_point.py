"""Spawn point element for player and NPC spawning."""

from typing import Any, Dict, Tuple

import pygame

from ..interfaces import ElementType
from .element_base import ZoneElementBase


class SpawnPoint(ZoneElementBase):
    """
    Spawn point for players or NPCs.

    Defines a location where entities can be spawned in the zone.
    """

    def __init__(
        self,
        element_id: str,
        position: Tuple[float, float],
        spawn_type: str = "player",  # "player", "npc", "enemy"
        facing_direction: float = 0.0,  # Angle in degrees
        active: bool = True,
    ):
        """
        Initialize spawn point.

        Args:
            element_id: Unique identifier
            position: (x, y) spawn position
            spawn_type: Type of entity that spawns here
            facing_direction: Initial facing direction in degrees
            active: Whether spawn point is active
        """
        super().__init__(
            element_id=element_id,
            element_type=ElementType.SPAWN_POINT,
            position=position,
            active=active,
            collision_data=None,  # Spawn points don't have collision
        )
        self._spawn_type = spawn_type
        self._facing_direction = facing_direction

    def get_spawn_type(self) -> str:
        """Get the type of entity that spawns here."""
        return self._spawn_type

    def get_facing_direction(self) -> float:
        """Get the initial facing direction in degrees."""
        return self._facing_direction

    def set_facing_direction(self, direction: float) -> None:
        """Set the initial facing direction in degrees."""
        self._facing_direction = direction % 360.0

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render spawn point (debug visualization)."""
        if not self._active:
            return

        # Calculate screen position
        screen_x = int(self._position[0] - camera_offset[0])
        screen_y = int(self._position[1] - camera_offset[1])

        # Draw spawn point indicator (debug mode)
        color = (0, 255, 0) if self._spawn_type == "player" else (255, 255, 0)
        pygame.draw.circle(surface, color, (screen_x, screen_y), 10, 2)

        # Draw direction indicator
        import math

        rad = math.radians(self._facing_direction)
        end_x = screen_x + int(20 * math.cos(rad))
        end_y = screen_y + int(20 * math.sin(rad))
        pygame.draw.line(surface, color, (screen_x, screen_y), (end_x, end_y), 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize spawn point to dictionary."""
        data = super().to_dict()
        data.update(
            {
                "spawn_type": self._spawn_type,
                "facing_direction": self._facing_direction,
            }
        )
        return data

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load spawn point state from dictionary."""
        super().from_dict(data)
        if "spawn_type" in data:
            self._spawn_type = data["spawn_type"]
        if "facing_direction" in data:
            self._facing_direction = data["facing_direction"]
