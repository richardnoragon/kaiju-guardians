"""Sudoku Puzzle implementation.

Classic 9x9 Sudoku puzzle with variants for different grid sizes.
Players must fill grid so each row, column, and box contains unique numbers.
"""

import random
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)


class SudokuPuzzle(IPuzzle):
    """Sudoku puzzle implementation."""

    def __init__(self) -> None:
        """Initialize the sudoku puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.size: int = 9  # 9x9 standard
        self.box_size: int = 3  # 3x3 boxes
        self.grid: List[List[int]] = []
        self.solution: List[List[int]] = []
        self.fixed_cells: Set[Tuple[int, int]] = set()
        self.time_elapsed: float = 0.0
        self.perfect_completion: bool = True

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle."""
        self.config = config

        # Determine grid size based on difficulty
        if config.difficulty == PuzzleDifficulty.TUTORIAL:
            self.size = 4
            self.box_size = 2
        elif config.difficulty == PuzzleDifficulty.EASY:
            self.size = 6
            self.box_size = 2
        else:
            self.size = 9
            self.box_size = 3

        # Generate complete solution
        self._generate_solution()

        # Remove numbers to create puzzle
        self._create_puzzle()

        self.status = PuzzleStatus.ACTIVE

    def _generate_solution(self) -> None:
        """Generate a complete valid Sudoku solution."""
        self.solution = [[0 for _ in range(self.size)] for _ in range(self.size)]
        self._solve_sudoku(self.solution, 0, 0)

    def _solve_sudoku(self, grid: List[List[int]], row: int, col: int) -> bool:
        """Solve sudoku using backtracking."""
        if row == self.size:
            return True

        next_row = row if col < self.size - 1 else row + 1
        next_col = (col + 1) % self.size

        if grid[row][col] != 0:
            return self._solve_sudoku(grid, next_row, next_col)

        # Try numbers in random order
        numbers = list(range(1, self.size + 1))
        random.shuffle(numbers)

        for num in numbers:
            if self._is_valid(grid, row, col, num):
                grid[row][col] = num
                if self._solve_sudoku(grid, next_row, next_col):
                    return True
                grid[row][col] = 0

        return False

    def _is_valid(self, grid: List[List[int]], row: int, col: int, num: int) -> bool:
        """Check if number can be placed at position."""
        # Check row
        if num in grid[row]:
            return False

        # Check column
        if num in [grid[i][col] for i in range(self.size)]:
            return False

        # Check box
        box_row = (row // self.box_size) * self.box_size
        box_col = (col // self.box_size) * self.box_size
        for i in range(box_row, box_row + self.box_size):
            for j in range(box_col, box_col + self.box_size):
                if grid[i][j] == num:
                    return False

        return True

    def _create_puzzle(self) -> None:
        """Create puzzle by removing numbers from solution."""
        self.grid = [row[:] for row in self.solution]
        self.fixed_cells = set()

        # Determine how many cells to keep
        total_cells = self.size * self.size
        if self.config:
            complexity = self.config.custom_params.get("complexity", 0.5)
            keep_percentage = 0.6 - (complexity * 0.3)  # 60%-30%
        else:
            keep_percentage = 0.4

        cells_to_keep = int(total_cells * keep_percentage)

        # Randomly select cells to keep
        all_positions = [(i, j) for i in range(self.size) for j in range(self.size)]
        random.shuffle(all_positions)

        for i in range(cells_to_keep):
            self.fixed_cells.add(all_positions[i])

        # Remove non-fixed cells
        for i in range(self.size):
            for j in range(self.size):
                if (i, j) not in self.fixed_cells:
                    self.grid[i][j] = 0

    def start(self) -> None:
        """Start the puzzle."""
        if self.status == PuzzleStatus.ACTIVE:
            self.status = PuzzleStatus.IN_PROGRESS
            self.start_time = datetime.now()

    def update(self, delta_time: float) -> None:
        """Update puzzle state."""
        if self.status == PuzzleStatus.IN_PROGRESS:
            self.time_elapsed += delta_time

            if self.config and self.config.time_limit:
                if self.time_elapsed >= self.config.time_limit:
                    self.status = PuzzleStatus.FAILED
                    self.end_time = datetime.now()

    def interact(
        self, position: Tuple[int, int], interaction_data: Dict[str, Any]
    ) -> bool:
        """Handle player interaction."""
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        row, col = position

        # Check if cell is fixed
        if (row, col) in self.fixed_cells:
            return False

        num = interaction_data.get("number", 0)

        # Validate number
        if not (0 <= num <= self.size):
            return False

        # Place number
        self.grid[row][col] = num
        self.attempts += 1

        # Check if complete
        if self.validate():
            self.status = PuzzleStatus.COMPLETED
            self.end_time = datetime.now()

        return True

    def validate(self) -> bool:
        """Validate the puzzle solution."""
        return self.grid == self.solution

    def get_hint(self) -> Optional[str]:
        """Get a hint."""
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        # Find an empty cell
        for i in range(self.size):
            for j in range(self.size):
                if self.grid[i][j] == 0:
                    correct_num = self.solution[i][j]
                    return f"Try placing {correct_num} at row {i}, col {j}"

        return "Puzzle is complete!"

    def reset(self) -> None:
        """Reset the puzzle."""
        if self.config:
            self.initialize(self.config)
        self.start_time = None
        self.end_time = None
        self.hints_used = 0
        self.attempts = 0
        self.time_elapsed = 0.0
        self.perfect_completion = True

    def get_state(self) -> PuzzleStateData:
        """Get current puzzle state."""
        return PuzzleStateData(
            puzzle_id=self.puzzle_id,
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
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
        """Save puzzle state."""
        return {
            "puzzle_id": self.puzzle_id,
            "grid": self.grid,
            "solution": self.solution,
            "fixed_cells": list(self.fixed_cells),
            "size": self.size,
            "box_size": self.box_size,
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
            "status": self.status.value,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.grid = save_data.get("grid", [])
        self.solution = save_data.get("solution", [])
        self.fixed_cells = set(tuple(cell) for cell in save_data.get("fixed_cells", []))
        self.size = save_data.get("size", 9)
        self.box_size = save_data.get("box_size", 3)
        self.time_elapsed = save_data.get("time_elapsed", 0.0)
        self.hints_used = save_data.get("hints_used", 0)
        self.attempts = save_data.get("attempts", 0)

    def get_progress(self) -> float:
        """Get puzzle progress."""
        if not self.grid:
            return 0.0

        correct = sum(
            1
            for i in range(self.size)
            for j in range(self.size)
            if self.grid[i][j] == self.solution[i][j]
        )
        total = self.size * self.size

        return correct / total if total > 0 else 0.0

    def is_completed(self) -> bool:
        """Check if completed."""
        return self.status == PuzzleStatus.COMPLETED

    def get_result(self) -> Optional[PuzzleResult]:
        """Get puzzle result."""
        if not self.is_completed() or not self.start_time or not self.end_time:
            return None

        time_taken = (self.end_time - self.start_time).total_seconds()

        base_score = 1000
        time_penalty = max(0, int(time_taken) - 300) * 2
        hint_penalty = self.hints_used * 100

        score = max(0, base_score - time_penalty - hint_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.attempts,
            score=score,
            perfect_completion=self.hints_used == 0,
        )
