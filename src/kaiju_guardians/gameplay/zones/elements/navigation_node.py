"""Navigation node for pathfinding and waypoints."""

from typing import Any, Dict, List, Tuple

import pygame

from ..interfaces import ElementType
from .element_base import ZoneElementBase


class NavigationNode(ZoneElementBase):
    """Navigation node for pathfinding."""

    def __init__(
        self,
        element_id: str,
        position: Tuple[float, float],
        connections: List[str] = None,
        node_type: str = "waypoint",  # "waypoint", "checkpoint", "exit"
        active: bool = True,
    ):
        """Initialize navigation node."""
        super().__init__(
            element_id=element_id,
            element_type=ElementType.NAVIGATION,
            position=position,
            active=active,
            collision_data=None,
        )

        self._connections = connections or []
        self._node_type = node_type

    def get_connections(self) -> List[str]:
        """Get IDs of connected nodes."""
        return self._connections.copy()

    def add_connection(self, node_id: str) -> None:
        """Add a connection to another node."""
        if node_id not in self._connections:
            self._connections.append(node_id)

    def remove_connection(self, node_id: str) -> None:
        """Remove a connection to another node."""
        if node_id in self._connections:
            self._connections.remove(node_id)

    def get_node_type(self) -> str:
        """Get the type of navigation node."""
        return self._node_type

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render navigation node (debug mode)."""
        if not self._active:
            return

        screen_x = int(self._position[0] - camera_offset[0])
        screen_y = int(self._position[1] - camera_offset[1])

        color = (0, 255, 255)
        pygame.draw.circle(surface, color, (screen_x, screen_y), 8, 1)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        data = super().to_dict()
        data.update(
            {
                "connections": self._connections,
                "node_type": self._node_type,
            }
        )
        return data

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load from dictionary."""
        super().from_dict(data)
        if "connections" in data:
            self._connections = data["connections"]
        if "node_type" in data:
            self._node_type = data["node_type"]
