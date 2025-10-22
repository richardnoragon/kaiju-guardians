"""Sliding Puzzle implementation.

Classic sliding tile puzzle where players arrange tiles to form a complete image
or numerical sequence by sliding them into an empty space.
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


class SlidingPuzzle(IPuzzle):
    """Sliding tile puzzle implementation.

    Players must arrange tiles to match a goal configuration by sliding
    tiles into an empty space. Supports difficulty scaling through grid size
    and randomization depth.
    """

    def __init__(self) -> None:
        """Initialize the sliding puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.grid_width: int = 0
        self.grid_height: int = 0
        self.current_state: List[List[int]] = []
        self.goal_state: List[List[int]] = []
        self.empty_pos: Tuple[int, int] = (0, 0)
        self.time_elapsed: float = 0.0
        self.move_count: int = 0
        self.perfect_completion: bool = True
        self.solution_path: List[Tuple[int, int]] = []

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration."""
        self.config = config
        self.grid_width = config.grid_size[0]
        self.grid_height = config.grid_size[1]

        # Generate goal state (solved puzzle)
        self._generate_goal_state()

        # Shuffle from goal state to ensure solvability
        self._shuffle_puzzle()

        self.status = PuzzleStatus.ACTIVE

    def _generate_goal_state(self) -> None:
        """Generate the goal state for the puzzle."""
        self.goal_state = []
        tile_num = 1

        for i in range(self.grid_height):
            row = []
            for j in range(self.grid_width):
                if i == self.grid_height - 1 and j == self.grid_width - 1:
                    row.append(0)  # Empty space
                else:
                    row.append(tile_num)
                    tile_num += 1
            self.goal_state.append(row)

    def _shuffle_puzzle(self) -> None:
        """Shuffle the puzzle by making random valid moves."""
        # Copy goal state
        self.current_state = [row[:] for row in self.goal_state]
        self.empty_pos = (self.grid_height - 1, self.grid_width - 1)

        # Determine shuffle depth based on difficulty
        complexity = (
            self.config.custom_params.get("complexity", 0.5) if self.config else 0.5
        )
        min_moves = self.grid_width * self.grid_height * 2
        shuffle_moves = int(min_moves * (1 + complexity * 4))

        # Perform random valid moves
        prev_move = None
        for _ in range(shuffle_moves):
            valid_moves = self._get_valid_moves()
            # Avoid undoing the previous move
            if prev_move and len(valid_moves) > 1:
                try:
                    valid_moves.remove(prev_move)
                except ValueError:
                    pass

            if valid_moves:
                move = random.choice(valid_moves)
                self._make_move(move[0], move[1], count=False)
                prev_move = (self.empty_pos[0], self.empty_pos[1])

    def _get_valid_moves(self) -> List[Tuple[int, int]]:
        """Get list of valid tile positions that can be moved."""
        valid = []
        row, col = self.empty_pos

        # Check all four adjacent positions
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < self.grid_height and 0 <= new_col < self.grid_width:
                valid.append((new_row, new_col))

        return valid

    def _make_move(self, row: int, col: int, count: bool = True) -> bool:
        """Move a tile to the empty space.

        Args:
            row: Row of tile to move
            col: Column of tile to move
            count: Whether to count this as a move

        Returns:
            True if move was valid
        """
        # Check if move is valid (adjacent to empty)
        empty_row, empty_col = self.empty_pos
        is_adjacent = (abs(row - empty_row) == 1 and col == empty_col) or (
            abs(col - empty_col) == 1 and row == empty_row
        )

        if not is_adjacent:
            return False

        # Swap tile with empty space
        self.current_state[empty_row][empty_col] = self.current_state[row][col]
        self.current_state[row][col] = 0
        self.empty_pos = (row, col)

        if count:
            self.move_count += 1

        return True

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
                    self.perfect_completion = False

    def interact(
        self, position: Tuple[int, int], interaction_data: Dict[str, Any]
    ) -> bool:
        """Handle player interaction with the puzzle.

        Args:
            position: Grid position of tile to move
            interaction_data: Additional interaction data

        Returns:
            True if interaction was valid
        """
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        row, col = position

        # Attempt to move the tile
        success = self._make_move(row, col)

        if success:
            self.attempts += 1

            # Check if puzzle is solved
            if self.validate():
                self.status = PuzzleStatus.COMPLETED
                self.end_time = datetime.now()

        return success

    def validate(self) -> bool:
        """Validate the current puzzle state.

        Returns:
            True if puzzle is correctly solved
        """
        return self.current_state == self.goal_state

    def get_hint(self) -> Optional[str]:
        """Get a hint for solving the puzzle.

        Returns:
            Hint text or None if no hints available
        """
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        # Calculate next best move using A* or simple heuristic
        hint = self._calculate_next_move()

        if hint:
            row, col = hint
            tile_num = self.current_state[row][col]
            return f"Try moving tile {tile_num} at position ({row}, {col})"

        return "Look for tiles that are close to their goal positions"

    def _calculate_next_move(self) -> Optional[Tuple[int, int]]:
        """Calculate the next best move.

        Returns:
            Position of tile to move, or None
        """
        valid_moves = self._get_valid_moves()

        if not valid_moves:
            return None

        # Simple heuristic: choose move that reduces Manhattan distance
        best_move = None
        best_score = float("inf")

        for move_pos in valid_moves:
            # Calculate Manhattan distance for this move
            score = self._calculate_manhattan_distance(move_pos)
            if score < best_score:
                best_score = score
                best_move = move_pos

        return best_move

    def _calculate_manhattan_distance(self, move_pos: Tuple[int, int]) -> float:
        """Calculate total Manhattan distance after a potential move."""
        # Simulate move
        temp_state = [row[:] for row in self.current_state]
        empty_row, empty_col = self.empty_pos
        move_row, move_col = move_pos
        temp_state[empty_row][empty_col] = temp_state[move_row][move_col]
        temp_state[move_row][move_col] = 0

        # Calculate distance
        total_distance = 0
        for i in range(self.grid_height):
            for j in range(self.grid_width):
                tile = temp_state[i][j]
                if tile != 0:
                    # Find goal position of this tile
                    goal_row = (tile - 1) // self.grid_width
                    goal_col = (tile - 1) % self.grid_width
                    total_distance += abs(i - goal_row) + abs(j - goal_col)

        return total_distance

    def reset(self) -> None:
        """Reset the puzzle to its initial state."""
        if self.config:
            self.initialize(self.config)
        self.start_time = None
        self.end_time = None
        self.hints_used = 0
        self.attempts = 0
        self.time_elapsed = 0.0
        self.move_count = 0
        self.perfect_completion = True
        self.status = PuzzleStatus.ACTIVE

    def get_state(self) -> PuzzleStateData:
        """Get the current puzzle state."""
        return PuzzleStateData(
            puzzle_id=self.puzzle_id,
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,  # Use appropriate type
            status=self.status,
            progress=self.get_progress(),
            current_config=(
                self.config
                if self.config
                else PuzzleConfig(
                    puzzle_type=PuzzleType.PATTERN_RECOGNITION,
                    difficulty=PuzzleDifficulty.MEDIUM,
                )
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
            "current_state": self.current_state,
            "goal_state": self.goal_state,
            "empty_pos": self.empty_pos,
            "move_count": self.move_count,
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
            "status": self.status.value,
            "perfect_completion": self.perfect_completion,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state from save data."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.current_state = save_data.get("current_state", [])
        self.goal_state = save_data.get("goal_state", [])
        self.empty_pos = tuple(save_data.get("empty_pos", (0, 0)))
        self.move_count = save_data.get("move_count", 0)
        self.time_elapsed = save_data.get("time_elapsed", 0.0)
        self.hints_used = save_data.get("hints_used", 0)
        self.attempts = save_data.get("attempts", 0)
        self.perfect_completion = save_data.get("perfect_completion", True)

        status_val = save_data.get("status")
        if isinstance(status_val, int):
            self.status = PuzzleStatus(status_val)
        else:
            self.status = PuzzleStatus.ACTIVE

    def get_progress(self) -> float:
        """Get puzzle completion progress.

        Returns:
            Progress value from 0.0 to 1.0
        """
        if not self.current_state or not self.goal_state:
            return 0.0

        correct_tiles = 0
        total_tiles = self.grid_width * self.grid_height - 1  # Exclude empty

        for i in range(self.grid_height):
            for j in range(self.grid_width):
                if (
                    self.current_state[i][j] == self.goal_state[i][j]
                    and self.current_state[i][j] != 0
                ):
                    correct_tiles += 1

        return correct_tiles / total_tiles if total_tiles > 0 else 0.0

    def is_completed(self) -> bool:
        """Check if puzzle is completed."""
        return self.status == PuzzleStatus.COMPLETED

    def get_result(self) -> Optional[PuzzleResult]:
        """Get the puzzle result if completed."""
        if not self.is_completed() or not self.start_time or not self.end_time:
            return None

        time_taken = (self.end_time - self.start_time).total_seconds()

        # Calculate score based on time, moves, and hints
        base_score = 1000
        time_penalty = max(0, int(time_taken) - 60) * 5
        move_penalty = max(0, self.move_count - 50) * 2
        hint_penalty = self.hints_used * 50

        score = max(0, base_score - time_penalty - move_penalty - hint_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.move_count,
            score=score,
            perfect_completion=self.perfect_completion and self.hints_used == 0,
        )
