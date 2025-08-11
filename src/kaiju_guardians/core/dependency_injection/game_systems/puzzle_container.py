#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Puzzle Container
Specialized container for puzzle system dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Type, TypeVar, Optional, Dict, Any, List
from enum import Enum

from .game_system_container import GameSystemContainer, IGameSystemComponent
from ..interfaces.i_container import IContainer

T = TypeVar("T")
logger = logging.getLogger(__name__)


class PuzzleDifficulty(Enum):
    """Enumeration for puzzle difficulty levels."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class PuzzleContainer(GameSystemContainer):
    """
    Specialized container for puzzle system components.

    Manages puzzle-related services including:
    - Puzzle factories
    - Puzzle solvers
    - Hint systems
    - Progress tracking
    """

    def __init__(self, parent: Optional[IContainer] = None):
        """
        Initialize the puzzle container.

        Args:
            parent: Optional parent container
        """
        super().__init__("puzzle_system", parent)
        self._active_puzzles: Dict[str, Any] = {}
        self._puzzle_progress: Dict[str, Dict[str, Any]] = {}

        logger.info("Puzzle container initialized")

    def register_puzzle_factory(
        self,
        puzzle_type: str,
        factory_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
    ) -> "PuzzleContainer":
        """
        Register a puzzle factory for a specific puzzle type.

        Args:
            puzzle_type: Type of puzzle (e.g., "gravity", "energy")
            factory_type: Factory interface type
            implementation_type: Factory implementation type

        Returns:
            Self for method chaining
        """
        factory_name = f"{puzzle_type}_puzzle_factory"
        self.register_system_component(
            factory_name,
            factory_type,
            implementation_type,
            initialization_order=10,  # Factories first
        )

        logger.debug(f"Registered puzzle factory: {factory_name}")
        return self

    def register_puzzle_solver(
        self, solver_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "PuzzleContainer":
        """
        Register a puzzle solver system.

        Args:
            solver_type: Solver interface type
            implementation_type: Solver implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "puzzle_solver",
            solver_type,
            implementation_type,
            initialization_order=20,  # After factories
        )

        logger.debug("Registered puzzle solver")
        return self

    def register_hint_system(
        self, hint_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "PuzzleContainer":
        """
        Register a hint system for puzzle assistance.

        Args:
            hint_type: Hint system interface type
            implementation_type: Hint system implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "hint_system",
            hint_type,
            implementation_type,
            initialization_order=25,  # After solver
        )

        logger.debug("Registered hint system")
        return self

    def register_progress_tracker(
        self, tracker_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "PuzzleContainer":
        """
        Register a progress tracking system.

        Args:
            tracker_type: Progress tracker interface type
            implementation_type: Tracker implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "progress_tracker",
            tracker_type,
            implementation_type,
            initialization_order=30,  # After hint system
        )

        logger.debug("Registered progress tracker")
        return self

    def create_puzzle(
        self,
        puzzle_type: str,
        puzzle_id: str,
        difficulty: PuzzleDifficulty = PuzzleDifficulty.MEDIUM,
        **kwargs,
    ) -> Any:
        """
        Create a puzzle instance using the appropriate factory.

        Args:
            puzzle_type: Type of puzzle to create
            puzzle_id: Unique identifier for the puzzle
            difficulty: Difficulty level for the puzzle
            **kwargs: Additional parameters for puzzle creation

        Returns:
            Created puzzle instance

        Raises:
            ServiceNotFoundException: If factory not found
        """
        factory_name = f"{puzzle_type}_puzzle_factory"

        try:
            factory = self.resolve(object, factory_name)
            puzzle = factory.create_puzzle(puzzle_id, difficulty, **kwargs)

            # Store puzzle instance for management
            self._active_puzzles[puzzle_id] = puzzle

            # Initialize progress tracking
            self._puzzle_progress[puzzle_id] = {
                "type": puzzle_type,
                "difficulty": difficulty.value,
                "created_at": self._get_current_time(),
                "attempts": 0,
                "hints_used": 0,
                "completed": False,
            }

            logger.info(
                f"Created puzzle: {puzzle_id} " f"({puzzle_type}, {difficulty.value})"
            )
            return puzzle

        except Exception as e:
            logger.error(f"Failed to create puzzle {puzzle_id}: {e}")
            raise

    def get_puzzle(self, puzzle_id: str) -> Optional[Any]:
        """
        Get a puzzle instance by ID.

        Args:
            puzzle_id: Puzzle identifier

        Returns:
            Puzzle instance or None if not found
        """
        return self._active_puzzles.get(puzzle_id)

    def solve_puzzle(self, puzzle_id: str, solution: Any) -> bool:
        """
        Attempt to solve a puzzle.

        Args:
            puzzle_id: Puzzle identifier
            solution: Proposed solution

        Returns:
            True if puzzle was solved correctly
        """
        if puzzle_id not in self._active_puzzles:
            logger.warning(f"Puzzle not found: {puzzle_id}")
            return False

        try:
            puzzle = self._active_puzzles[puzzle_id]
            solver = self.resolve(object, "puzzle_solver")

            # Track attempt
            self._puzzle_progress[puzzle_id]["attempts"] += 1

            # Check solution
            is_correct = solver.check_solution(puzzle, solution)

            if is_correct:
                self._puzzle_progress[puzzle_id]["completed"] = True
                self._puzzle_progress[puzzle_id][
                    "completed_at"
                ] = self._get_current_time()
                logger.info(f"Puzzle solved: {puzzle_id}")

            return is_correct

        except Exception as e:
            logger.error(f"Error solving puzzle {puzzle_id}: {e}")
            return False

    def get_hint(self, puzzle_id: str) -> Optional[str]:
        """
        Get a hint for a puzzle.

        Args:
            puzzle_id: Puzzle identifier

        Returns:
            Hint text or None if not available
        """
        if puzzle_id not in self._active_puzzles:
            return None

        try:
            puzzle = self._active_puzzles[puzzle_id]
            hint_system = self.resolve(object, "hint_system")

            # Track hint usage
            self._puzzle_progress[puzzle_id]["hints_used"] += 1

            hint = hint_system.get_hint(puzzle)
            logger.debug(f"Provided hint for puzzle: {puzzle_id}")

            return hint

        except Exception as e:
            logger.error(f"Error getting hint for puzzle {puzzle_id}: {e}")
            return None

    def get_puzzle_progress(self, puzzle_id: str) -> Optional[Dict[str, Any]]:
        """
        Get progress information for a puzzle.

        Args:
            puzzle_id: Puzzle identifier

        Returns:
            Progress information or None if not found
        """
        return self._puzzle_progress.get(puzzle_id)

    def get_all_progress(self) -> Dict[str, Dict[str, Any]]:
        """
        Get progress information for all puzzles.

        Returns:
            Dictionary of puzzle ID to progress information
        """
        return self._puzzle_progress.copy()

    def remove_puzzle(self, puzzle_id: str) -> bool:
        """
        Remove a puzzle instance.

        Args:
            puzzle_id: Puzzle identifier

        Returns:
            True if puzzle was removed, False if not found
        """
        removed = False

        if puzzle_id in self._active_puzzles:
            puzzle = self._active_puzzles.pop(puzzle_id)

            # Call cleanup if available
            if hasattr(puzzle, "cleanup"):
                puzzle.cleanup()

            removed = True

        if puzzle_id in self._puzzle_progress:
            self._puzzle_progress.pop(puzzle_id)

        if removed:
            logger.info(f"Removed puzzle: {puzzle_id}")

        return removed

    def _get_current_time(self) -> float:
        """Get current timestamp."""
        import time

        return time.time()


class IPuzzleFactory(IGameSystemComponent):
    """
    Interface for puzzle factories.

    Puzzle factories create puzzle instances with proper
    configuration and difficulty settings.
    """

    def create_puzzle(
        self, puzzle_id: str, difficulty: PuzzleDifficulty, **kwargs
    ) -> Any:
        """
        Create a puzzle instance.

        Args:
            puzzle_id: Unique identifier for the puzzle
            difficulty: Difficulty level for the puzzle
            **kwargs: Additional parameters for puzzle creation

        Returns:
            Created puzzle instance
        """
        raise NotImplementedError

    def get_supported_difficulties(self) -> List[PuzzleDifficulty]:
        """
        Get list of supported difficulty levels.

        Returns:
            List of supported difficulty levels
        """
        raise NotImplementedError


class IPuzzleSolver(IGameSystemComponent):
    """
    Interface for puzzle solvers.

    Puzzle solvers validate solutions and provide
    feedback on puzzle attempts.
    """

    def check_solution(self, puzzle: Any, solution: Any) -> bool:
        """
        Check if a solution is correct for a puzzle.

        Args:
            puzzle: Puzzle instance
            solution: Proposed solution

        Returns:
            True if solution is correct
        """
        raise NotImplementedError

    def get_solution_feedback(self, puzzle: Any, solution: Any) -> Dict[str, Any]:
        """
        Get detailed feedback on a solution attempt.

        Args:
            puzzle: Puzzle instance
            solution: Proposed solution

        Returns:
            Dictionary containing feedback information
        """
        raise NotImplementedError


class IHintSystem(IGameSystemComponent):
    """
    Interface for hint systems.

    Hint systems provide assistance to players
    when they are stuck on puzzles.
    """

    def get_hint(self, puzzle: Any) -> str:
        """
        Get a hint for a puzzle.

        Args:
            puzzle: Puzzle instance

        Returns:
            Hint text
        """
        raise NotImplementedError

    def get_progressive_hint(self, puzzle: Any, hint_level: int) -> str:
        """
        Get a progressive hint based on difficulty level.

        Args:
            puzzle: Puzzle instance
            hint_level: Level of hint (1 = subtle, higher = more direct)

        Returns:
            Hint text appropriate for the level
        """
        raise NotImplementedError


class IProgressTracker(IGameSystemComponent):
    """
    Interface for progress tracking systems.

    Progress trackers monitor player progress through
    puzzles and provide analytics.
    """

    def track_attempt(self, puzzle_id: str, solution: Any, is_correct: bool) -> None:
        """
        Track a puzzle solution attempt.

        Args:
            puzzle_id: Puzzle identifier
            solution: Attempted solution
            is_correct: Whether the solution was correct
        """
        raise NotImplementedError

    def get_completion_stats(self) -> Dict[str, Any]:
        """
        Get overall completion statistics.

        Returns:
            Dictionary containing completion statistics
        """
        raise NotImplementedError

    def get_difficulty_analysis(self) -> Dict[str, Any]:
        """
        Get analysis of puzzle difficulty effectiveness.

        Returns:
            Dictionary containing difficulty analysis
        """
        raise NotImplementedError
