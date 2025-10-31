"""Pattern Recognition Puzzle implementation.

Grid-based pattern matching puzzle with progressive difficulty.
"""

import random
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)


class PatternRecognitionPuzzle(IPuzzle):
    """Pattern recognition puzzle implementation.

    Players must match a pattern shown in a goal grid by
    manipulating tiles in a player grid.
    """

    def __init__(self) -> None:
        """Initialize the pattern recognition puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.goal_pattern: List[List[int]] = []
        self.player_grid: List[List[int]] = []
        self.grid_width: int = 0
        self.grid_height: int = 0
        self.num_colors: int = 3  # Default number of pattern colors
        self.time_elapsed: float = 0.0
        self.perfect_completion: bool = True

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration."""
        self.config = config
        self.grid_width = config.grid_size[0]
        self.grid_height = config.grid_size[1]

        # Determine number of colors based on difficulty
        complexity = config.custom_params.get("complexity", 0.5)
        self.num_colors = max(3, min(6, int(2 + complexity * 4)))

        # Generate goal pattern
        self._generate_pattern()

        # Initialize player grid (empty or randomized)
        self._initialize_player_grid()

        self.status = PuzzleStatus.ACTIVE

    def _generate_pattern(self) -> None:
        """Generate the goal pattern."""
        self.goal_pattern = []
        for i in range(self.grid_height):
            row = []
            for j in range(self.grid_width):
                # Create patterns with some structure
                if self.config and self.config.difficulty in [
                    PuzzleDifficulty.TUTORIAL,
                    PuzzleDifficulty.EASY,
                ]:
                    # Simpler patterns with repetition
                    color = (i + j) % self.num_colors
                else:
                    # More complex random patterns
                    color = random.randint(0, self.num_colors - 1)
                row.append(color)
            self.goal_pattern.append(row)

    def _initialize_player_grid(self) -> None:
        """Initialize the player grid."""
        self.player_grid = []

        # For tutorial, start with partially filled grid
        if self.config and self.config.difficulty == (PuzzleDifficulty.TUTORIAL):
            for i in range(self.grid_height):
                row = []
                for j in range(self.grid_width):
                    # Fill 50% of tiles correctly
                    if random.random() < 0.5:
                        row.append(self.goal_pattern[i][j])
                    else:
                        row.append(0)
                self.player_grid.append(row)
        else:
            # Start with empty or random grid
            for i in range(self.grid_height):
                row = [0] * self.grid_width
                self.player_grid.append(row)

    def start(self) -> None:
        """Start the puzzle."""
        if self.status == PuzzleStatus.ACTIVE:
            self.status = PuzzleStatus.IN_PROGRESS
            self.start_time = datetime.now()

    def update(self, delta_time: float) -> None:
        """Update puzzle state."""
        if self.status == PuzzleStatus.IN_PROGRESS:
            self.time_elapsed += delta_time

            # Check time limit
            if self.config and self.config.time_limit:
                if self.time_elapsed >= self.config.time_limit:
                    self.status = PuzzleStatus.FAILED
                    self.end_time = datetime.now()

    def interact(
        self, position: Tuple[int, int], interaction_data: Dict[str, Any]
    ) -> bool:
        """Handle player interaction.

        Args:
            position: (x, y) grid position
            interaction_data: {"action": "cycle" or "set", "color": int}
        """
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        x, y = position

        # Validate position
        if not (0 <= x < self.grid_width and 0 <= y < self.grid_height):
            return False

        action = interaction_data.get("action", "cycle")

        if action == "cycle":
            # Cycle to next color
            current = self.player_grid[y][x]
            self.player_grid[y][x] = (current + 1) % self.num_colors
        elif action == "set":
            # Set specific color
            color = interaction_data.get("color", 0)
            if 0 <= color < self.num_colors:
                self.player_grid[y][x] = color
            else:
                return False

        # Check if puzzle is solved
        if self.validate():
            self.status = PuzzleStatus.COMPLETED
            self.end_time = datetime.now()

        return True

    def validate(self) -> bool:
        """Validate the current puzzle state."""
        if not self.goal_pattern or not self.player_grid:
            return False

        # Check if player grid matches goal pattern
        for i in range(self.grid_height):
            for j in range(self.grid_width):
                if self.player_grid[i][j] != self.goal_pattern[i][j]:
                    return False

        return True

    def get_hint(self) -> Optional[str]:
        """Get a hint for solving the puzzle."""
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        # Find first incorrect tile
        for i in range(self.grid_height):
            for j in range(self.grid_width):
                if self.player_grid[i][j] != self.goal_pattern[i][j]:
                    hint_level = self.hints_used
                    if hint_level == 1:
                        return f"Check the tile in row {i+1}"
                    elif hint_level == 2:
                        return f"Look at tile ({j+1}, {i+1})"
                    else:
                        return (
                            f"Tile ({j+1}, {i+1}) should be "
                            f"color {self.goal_pattern[i][j]}"
                        )

        return "The puzzle is already solved!"

    def reset(self) -> None:
        """Reset the puzzle to initial state."""
        self.status = PuzzleStatus.ACTIVE
        self.start_time = None
        self.end_time = None
        self.hints_used = 0
        self.attempts += 1
        self.time_elapsed = 0.0
        self.perfect_completion = True
        self._initialize_player_grid()

    def get_state(self) -> PuzzleStateData:
        """Get the current puzzle state."""
        return PuzzleStateData(
            puzzle_id=self.puzzle_id,
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            status=self.status,
            progress=self.get_progress(),
            current_config=self.config
            or PuzzleConfig(
                puzzle_type=PuzzleType.PATTERN_RECOGNITION,
                difficulty=PuzzleDifficulty.MEDIUM,
            ),
            start_time=self.start_time,
            end_time=self.end_time,
            hints_used=self.hints_used,
            attempts=self.attempts,
            save_data=self.save(),
        )

    def save(self) -> Dict[str, Any]:
        """Save the puzzle state."""
        return {
            "puzzle_id": self.puzzle_id,
            "config": {
                "puzzle_type": (
                    self.config.puzzle_type.name
                    if self.config
                    else "PATTERN_RECOGNITION"
                ),
                "difficulty": self.config.difficulty.name if self.config else "MEDIUM",
                "grid_size": self.config.grid_size if self.config else (5, 5),
            },
            "status": self.status.name,
            "goal_pattern": self.goal_pattern,
            "player_grid": self.player_grid,
            "num_colors": self.num_colors,
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
            "start_time": self.start_time.isoformat() if self.start_time else None,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state from save data."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.status = PuzzleStatus[save_data.get("status", "ACTIVE")]
        self.goal_pattern = save_data.get("goal_pattern", [])
        self.player_grid = save_data.get("player_grid", [])
        self.num_colors = save_data.get("num_colors", 3)
        self.time_elapsed = save_data.get("time_elapsed", 0.0)
        self.hints_used = save_data.get("hints_used", 0)
        self.attempts = save_data.get("attempts", 0)

        if save_data.get("start_time"):
            self.start_time = datetime.fromisoformat(save_data["start_time"])

        self.grid_height = len(self.goal_pattern)
        self.grid_width = len(self.goal_pattern[0]) if self.goal_pattern else 0

    def get_progress(self) -> float:
        """Get puzzle completion progress."""
        if not self.goal_pattern or not self.player_grid:
            return 0.0

        total_cells = self.grid_width * self.grid_height
        if total_cells == 0:
            return 0.0

        correct_cells = 0
        for i in range(self.grid_height):
            for j in range(self.grid_width):
                if self.player_grid[i][j] == self.goal_pattern[i][j]:
                    correct_cells += 1

        return correct_cells / total_cells

    def is_completed(self) -> bool:
        """Check if puzzle is completed."""
        return self.status == PuzzleStatus.COMPLETED

    def get_result(self) -> Optional[PuzzleResult]:
        """Get the puzzle result if completed."""
        if not self.is_completed() or not self.start_time or not self.end_time:
            return None

        time_taken = (self.end_time - self.start_time).total_seconds()

        # Calculate score (0-1000)
        base_score = 1000
        time_penalty = int(time_taken * 2)
        hint_penalty = self.hints_used * 100
        attempt_penalty = (self.attempts - 1) * 150

        score = max(0, base_score - time_penalty - hint_penalty - attempt_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.attempts,
            score=score,
            perfect_completion=self.perfect_completion and self.attempts == 1,
        )

    def get_goal_pattern(self) -> List[List[int]]:
        """Get the goal pattern for display.

        Returns:
            2D list representing the goal pattern
        """
        return self.goal_pattern

    def get_player_grid(self) -> List[List[int]]:
        """Get the current player grid.

        Returns:
            2D list representing the player's current grid
        """
        return self.player_grid
