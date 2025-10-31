"""Base class for zone elements."""

from abc import ABC
from typing import Any, Dict, Optional, Tuple

import pygame

from ..interfaces import CollisionData, ElementType, IZoneElement


class ZoneElementBase(IZoneElement, ABC):
    """Base implementation for zone elements."""

    def __init__(
        self,
        element_id: str,
        element_type: ElementType,
        position: Tuple[float, float],
        active: bool = True,
        collision_data: Optional[CollisionData] = None,
    ):
        """
        Initialize zone element.

        Args:
            element_id: Unique identifier
            element_type: Type of element
            position: (x, y) position in world space
            active: Whether element is active
            collision_data: Optional collision data
        """
        self._element_id = element_id
        self._element_type = element_type
        self._position = list(position)
        self._active = active
        self._collision_data = collision_data

    def get_element_id(self) -> str:
        """Get the unique identifier for this element."""
        return self._element_id

    def get_element_type(self) -> ElementType:
        """Get the type of this element."""
        return self._element_type

    def get_position(self) -> Tuple[float, float]:
        """Get the (x, y) position of this element."""
        return tuple(self._position)

    def set_position(self, x: float, y: float) -> None:
        """Set the position of this element."""
        self._position = [x, y]
        # Update collision rect if present
        if self._collision_data:
            self._collision_data.rect.x = int(x)
            self._collision_data.rect.y = int(y)

    def is_active(self) -> bool:
        """Check if this element is currently active."""
        return self._active

    def set_active(self, active: bool) -> None:
        """Set the active state of this element."""
        self._active = active

    def get_collision_data(self) -> Optional[CollisionData]:
        """Get collision data for this element, if any."""
        return self._collision_data

    def update(self, delta_time: float) -> None:
        """Update element state (called every frame)."""
        pass  # Override in subclasses if needed

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render the element to the given surface."""
        pass  # Override in subclasses

    def to_dict(self) -> Dict[str, Any]:
        """Serialize element to dictionary for saving."""
        return {
            "element_id": self._element_id,
            "element_type": self._element_type.name,
            "position": self._position,
            "active": self._active,
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load element state from dictionary."""
        if "position" in data:
            x, y = data["position"]
            self.set_position(x, y)
        if "active" in data:
            self.set_active(data["active"])
