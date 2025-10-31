"""Mirror element for light refraction puzzles."""

from typing import Any, Dict

from kaiju_guardians.gameplay.puzzles.interfaces import IPuzzleElement


class MirrorElement(IPuzzleElement):
    """A rotatable mirror for light puzzles."""

    def __init__(self) -> None:
        """Initialize the mirror element."""
        self.x: int = 0
        self.y: int = 0
        self.rotation: int = 0  # 0-3 for 0/90/180/270 degrees
        self.target_rotation: int = 0

    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize the element."""
        self.x = config.get("x", 0)
        self.y = config.get("y", 0)
        self.rotation = config.get("rotation", 0)
        self.target_rotation = config.get("target_rotation", 0)

    def get_state(self) -> Dict[str, Any]:
        """Get the current state."""
        return {
            "x": self.x,
            "y": self.y,
            "rotation": self.rotation,
            "target_rotation": self.target_rotation,
        }

    def set_state(self, state: Dict[str, Any]) -> None:
        """Set the state."""
        self.x = state.get("x", self.x)
        self.y = state.get("y", self.y)
        self.rotation = state.get("rotation", self.rotation)
        self.target_rotation = state.get("target_rotation", self.target_rotation)

    def interact(self, interaction_data: Dict[str, Any]) -> bool:
        """Handle interaction to rotate mirror."""
        action = interaction_data.get("action", "rotate_cw")
        if action == "rotate_cw":
            self.rotation = (self.rotation + 1) % 4
        elif action == "rotate_ccw":
            self.rotation = (self.rotation - 1) % 4
        return True

    def is_correct(self) -> bool:
        """Check if mirror is correctly positioned."""
        return self.rotation == self.target_rotation

    def reset(self) -> None:
        """Reset the mirror."""
        self.rotation = 0
