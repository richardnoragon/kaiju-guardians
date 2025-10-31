"""Puzzle Manager for coordinating puzzle instances.

This module manages active puzzles, handles lifecycle, and coordinates
with the game state management system.
"""

import uuid
from typing import Dict, List, Optional

from kaiju_guardians.gameplay.puzzles.factories.puzzle_factory import (
    PuzzleFactory,
)
from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleStatus,
    PuzzleType,
)


class PuzzleManager:
    """Manages puzzle instances and lifecycle."""

    def __init__(self) -> None:
        """Initialize the puzzle manager."""
        self.factory = PuzzleFactory()
        self.active_puzzles: Dict[str, IPuzzle] = {}
        self.completed_puzzles: List[str] = []
        self.current_puzzle_id: Optional[str] = None

    def create_puzzle(
        self, puzzle_type: PuzzleType, difficulty: PuzzleDifficulty, **kwargs
    ) -> str:
        """Create a new puzzle instance.

        Args:
            puzzle_type: Type of puzzle to create
            difficulty: Difficulty level
            **kwargs: Additional configuration parameters

        Returns:
            Puzzle ID for the created puzzle
        """
        config = self.factory.generate_config(puzzle_type, difficulty, **kwargs)
        puzzle = self.factory.create_puzzle(config)

        puzzle_id = str(uuid.uuid4())
        self.active_puzzles[puzzle_id] = puzzle

        return puzzle_id

    def start_puzzle(self, puzzle_id: str) -> bool:
        """Start a puzzle.

        Args:
            puzzle_id: ID of puzzle to start

        Returns:
            True if puzzle was started successfully
        """
        if puzzle_id not in self.active_puzzles:
            return False

        puzzle = self.active_puzzles[puzzle_id]
        puzzle.start()
        self.current_puzzle_id = puzzle_id
        return True

    def update_puzzles(self, delta_time: float) -> None:
        """Update all active puzzles.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        puzzles_to_complete = []

        for puzzle_id, puzzle in self.active_puzzles.items():
            if puzzle.get_state().status == PuzzleStatus.IN_PROGRESS:
                puzzle.update(delta_time)

                # Check if puzzle completed
                if puzzle.is_completed():
                    puzzles_to_complete.append(puzzle_id)

        # Move completed puzzles
        for puzzle_id in puzzles_to_complete:
            self.completed_puzzles.append(puzzle_id)
            if self.current_puzzle_id == puzzle_id:
                self.current_puzzle_id = None

    def get_puzzle(self, puzzle_id: str) -> Optional[IPuzzle]:
        """Get a puzzle instance.

        Args:
            puzzle_id: ID of puzzle to retrieve

        Returns:
            Puzzle instance or None if not found
        """
        return self.active_puzzles.get(puzzle_id)

    def get_current_puzzle(self) -> Optional[IPuzzle]:
        """Get the currently active puzzle.

        Returns:
            Current puzzle instance or None
        """
        if self.current_puzzle_id:
            return self.active_puzzles.get(self.current_puzzle_id)
        return None

    def remove_puzzle(self, puzzle_id: str) -> bool:
        """Remove a puzzle from active puzzles.

        Args:
            puzzle_id: ID of puzzle to remove

        Returns:
            True if puzzle was removed
        """
        if puzzle_id in self.active_puzzles:
            del self.active_puzzles[puzzle_id]
            if self.current_puzzle_id == puzzle_id:
                self.current_puzzle_id = None
            return True
        return False

    def reset_puzzle(self, puzzle_id: str) -> bool:
        """Reset a puzzle to its initial state.

        Args:
            puzzle_id: ID of puzzle to reset

        Returns:
            True if puzzle was reset
        """
        if puzzle_id not in self.active_puzzles:
            return False

        puzzle = self.active_puzzles[puzzle_id]
        puzzle.reset()
        return True

    def get_active_puzzle_count(self) -> int:
        """Get number of active puzzles.

        Returns:
            Count of active puzzles
        """
        return len(self.active_puzzles)

    def get_completed_puzzle_count(self) -> int:
        """Get number of completed puzzles.

        Returns:
            Count of completed puzzles
        """
        return len(self.completed_puzzles)

    def clear_completed_puzzles(self) -> None:
        """Clear the list of completed puzzles."""
        self.completed_puzzles.clear()

    def save_state(self) -> Dict:
        """Save manager state.

        Returns:
            Dictionary containing manager state
        """
        return {
            "active_puzzles": {
                pid: puzzle.save() for pid, puzzle in self.active_puzzles.items()
            },
            "completed_puzzles": self.completed_puzzles,
            "current_puzzle_id": self.current_puzzle_id,
        }

    def load_state(self, state: Dict) -> None:
        """Load manager state.

        Args:
            state: Dictionary containing manager state
        """
        self.completed_puzzles = state.get("completed_puzzles", [])
        self.current_puzzle_id = state.get("current_puzzle_id")

        # Restore active puzzles
        active_data = state.get("active_puzzles", {})
        for puzzle_id, puzzle_data in active_data.items():
            # Determine puzzle type from save data
            puzzle_type_name = puzzle_data.get("config", {}).get(
                "puzzle_type", "PATTERN_RECOGNITION"
            )
            puzzle_type = PuzzleType[puzzle_type_name]

            # Create puzzle and load its state
            config = PuzzleConfig(
                puzzle_type=puzzle_type,
                difficulty=PuzzleDifficulty.MEDIUM,
            )
            puzzle = self.factory.create_puzzle(config)
            puzzle.load(puzzle_data)

            self.active_puzzles[puzzle_id] = puzzle
