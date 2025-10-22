"""Interactive object element for puzzles and NPCs."""

from typing import Any, Callable, Dict, Optional, Tuple

import pygame

from ..interfaces import CollisionData, ElementType
from .element_base import ZoneElementBase


class InteractiveObject(ZoneElementBase):
    """Interactive object that players can interact with."""

    def __init__(
        self,
        element_id: str,
        position: Tuple[float, float],
        interaction_type: str,  # "puzzle", "npc", "door", "lever"
        interaction_text: str = "Press E to interact",
        on_interact: Optional[Callable[[], None]] = None,
        width: int = 64,
        height: int = 64,
        active: bool = True,
    ):
        """Initialize interactive object."""
        collision_data = CollisionData(
            rect=pygame.Rect(int(position[0]), int(position[1]), width, height),
            is_solid=True,
            collision_layer=1,
            damage_on_touch=0.0,
            bounce_factor=0.0,
        )

        super().__init__(
            element_id=element_id,
            element_type=ElementType.INTERACTIVE,
            position=position,
            active=active,
            collision_data=collision_data,
        )

        self._interaction_type = interaction_type
        self._interaction_text = interaction_text
        self._on_interact = on_interact
        self._is_interacting = False
        self._width = width
        self._height = height

    def get_interaction_type(self) -> str:
        """Get the type of interaction."""
        return self._interaction_type

    def get_interaction_text(self) -> str:
        """Get the interaction prompt text."""
        return self._interaction_text

    def interact(self) -> bool:
        """
        Trigger interaction.

        Returns:
            True if interaction successful
        """
        if not self._active or self._is_interacting:
            return False

        self._is_interacting = True
        if self._on_interact:
            self._on_interact()
        return True

    def end_interaction(self) -> None:
        """End the current interaction."""
        self._is_interacting = False

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render interactive object."""
        if not self._active:
            return

        screen_x = int(self._position[0] - camera_offset[0])
        screen_y = int(self._position[1] - camera_offset[1])

        # Color based on type
        color_map = {
            "puzzle": (100, 100, 255),
            "npc": (255, 200, 100),
            "door": (150, 75, 0),
            "lever": (200, 200, 200),
        }
        color = color_map.get(self._interaction_type, (150, 150, 150))

        # Draw object
        rect = pygame.Rect(screen_x, screen_y, self._width, self._height)
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, (255, 255, 255), rect, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        data = super().to_dict()
        data.update(
            {
                "interaction_type": self._interaction_type,
                "interaction_text": self._interaction_text,
                "is_interacting": self._is_interacting,
                "width": self._width,
                "height": self._height,
            }
        )
        return data

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load from dictionary."""
        super().from_dict(data)
        if "interaction_type" in data:
            self._interaction_type = data["interaction_type"]
        if "interaction_text" in data:
            self._interaction_text = data["interaction_text"]
        if "is_interacting" in data:
            self._is_interacting = data["is_interacting"]
