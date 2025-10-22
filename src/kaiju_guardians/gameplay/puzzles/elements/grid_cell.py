"""Grid cell element for pattern puzzles."""

from typing import Any, Dict

from kaiju_guardians.gameplay.puzzles.interfaces import IPuzzleElement


class GridCell(IPuzzleElement):
    """A single cell in a grid-based puzzle."""

    def __init__(self) -> None:
        """Initialize the grid cell."""
        self.x: int = 0
        self.y: int = 0
        self.value: int = 0
        self.target_value: int = 0

    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize the element."""
        self.x = config.get("x", 0)
        self.y = config.get("y", 0)
        self.value = config.get("value", 0)
        self.target_value = config.get("target_value", 0)

    def get_state(self) -> Dict[str, Any]:
        """Get the current state."""
        return {
            "x": self.x,
            "y": self.y,
            "value": self.value,
            "target_value": self.target_value,
        }

    def set_state(self, state: Dict[str, Any]) -> None:
        """Set the state."""
        self.x = state.get("x", self.x)
        self.y = state.get("y", self.y)
        self.value = state.get("value", self.value)
        self.target_value = state.get("target_value", self.target_value)

    def interact(self, interaction_data: Dict[str, Any]) -> bool:
        """Handle interaction."""
        action = interaction_data.get("action", "cycle")
        if action == "cycle":
            self.value = (self.value + 1) % 10
        elif action == "set":
            self.value = interaction_data.get("value", 0)
        return True

    def is_correct(self) -> bool:
        """Check if the element is correct."""
        return self.value == self.target_value

    def reset(self) -> None:
        """Reset the element."""
        self.value = 0
