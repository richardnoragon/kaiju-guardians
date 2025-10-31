"""Collectible element for items players can pick up."""

from typing import Any, Callable, Dict, Optional, Tuple

import pygame

from ..interfaces import CollisionData, ElementType
from .element_base import ZoneElementBase


class Collectible(ZoneElementBase):
    """
    Collectible item in the zone.

    Represents items that players can collect (coins, power-ups, etc.).
    """

    def __init__(
        self,
        element_id: str,
        position: Tuple[float, float],
        collectible_type: str,  # "coin", "health", "energy", "secret"
        value: float = 1.0,
        respawn_time: float = 0.0,  # 0 = no respawn
        on_collect: Optional[Callable[[], None]] = None,
        active: bool = True,
    ):
        """
        Initialize collectible.

        Args:
            element_id: Unique identifier
            position: (x, y) position
            collectible_type: Type of collectible
            value: Value/amount of collectible
            respawn_time: Time in seconds before respawn (0 = never)
            on_collect: Optional callback when collected
            active: Whether collectible is active
        """
        # Create collision box for pickup detection
        collision_data = CollisionData(
            rect=pygame.Rect(int(position[0] - 16), int(position[1] - 16), 32, 32),
            is_solid=False,
            collision_layer=1,
            damage_on_touch=0.0,
            bounce_factor=0.0,
        )

        super().__init__(
            element_id=element_id,
            element_type=ElementType.COLLECTIBLE,
            position=position,
            active=active,
            collision_data=collision_data,
        )

        self._collectible_type = collectible_type
        self._value = value
        self._respawn_time = respawn_time
        self._on_collect = on_collect

        self._collected = False
        self._time_since_collected = 0.0
        self._float_offset = 0.0  # For floating animation

    def get_collectible_type(self) -> str:
        """Get the type of collectible."""
        return self._collectible_type

    def get_value(self) -> float:
        """Get the value of this collectible."""
        return self._value

    def is_collected(self) -> bool:
        """Check if this collectible has been collected."""
        return self._collected

    def collect(self) -> bool:
        """
        Collect this item.

        Returns:
            True if collected, False if already collected
        """
        if self._collected:
            return False

        self._collected = True
        self._active = False

        # Trigger callback
        if self._on_collect:
            self._on_collect()

        return True

    def update(self, delta_time: float) -> None:
        """Update collectible state."""
        if not self._active:
            # Handle respawn
            if self._respawn_time > 0 and self._collected:
                self._time_since_collected += delta_time
                if self._time_since_collected >= self._respawn_time:
                    self._collected = False
                    self._active = True
                    self._time_since_collected = 0.0
        else:
            # Floating animation
            import math

            self._float_offset += delta_time * 2.0
            self._float_offset = self._float_offset % (2 * math.pi)

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render collectible."""
        if not self._active:
            return

        import math

        # Calculate screen position with floating effect
        float_y = 10 * math.sin(self._float_offset)
        screen_x = int(self._position[0] - camera_offset[0])
        screen_y = int(self._position[1] - camera_offset[1] + float_y)

        # Color based on type
        color_map = {
            "coin": (255, 215, 0),  # Gold
            "health": (255, 0, 0),  # Red
            "energy": (0, 100, 255),  # Blue
            "secret": (255, 0, 255),  # Magenta
        }
        color = color_map.get(self._collectible_type, (255, 255, 255))

        # Draw collectible
        pygame.draw.circle(surface, color, (screen_x, screen_y), 12)
        pygame.draw.circle(surface, (255, 255, 255), (screen_x, screen_y), 12, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize collectible to dictionary."""
        data = super().to_dict()
        data.update(
            {
                "collectible_type": self._collectible_type,
                "value": self._value,
                "respawn_time": self._respawn_time,
                "collected": self._collected,
                "time_since_collected": self._time_since_collected,
            }
        )
        return data

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load collectible state from dictionary."""
        super().from_dict(data)
        if "collectible_type" in data:
            self._collectible_type = data["collectible_type"]
        if "value" in data:
            self._value = data["value"]
        if "respawn_time" in data:
            self._respawn_time = data["respawn_time"]
        if "collected" in data:
            self._collected = data["collected"]
        if "time_since_collected" in data:
            self._time_since_collected = data["time_since_collected"]
