"""Puzzle Factory for creating puzzle instances.

This module implements the main puzzle factory that creates puzzles based on
type and difficulty, with support for procedural generation and difficulty
scaling.
"""

import random
from typing import Dict, List, Optional, Type

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    IPuzzleFactory,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleType,
)


class PuzzleFactory(IPuzzleFactory):
    """Factory for creating puzzle instances.

    Supports:
    - Pattern Recognition puzzles
    - Light Refraction puzzles
    - Circuit Completion puzzles (future)
    - Sound Wave puzzles (future)
    - Gravity Manipulation puzzles (future)
    """

    def __init__(self) -> None:
        """Initialize the puzzle factory."""
        self._puzzle_classes: Dict[PuzzleType, Type[IPuzzle]] = {}
        self._difficulty_params: Dict[PuzzleDifficulty, Dict] = {
            PuzzleDifficulty.TUTORIAL: {
                "grid_size": (3, 3),
                "complexity": 0.2,
                "time_multiplier": 2.0,
                "hints": 5,
            },
            PuzzleDifficulty.EASY: {
                "grid_size": (4, 4),
                "complexity": 0.4,
                "time_multiplier": 1.5,
                "hints": 4,
            },
            PuzzleDifficulty.MEDIUM: {
                "grid_size": (5, 5),
                "complexity": 0.6,
                "time_multiplier": 1.0,
                "hints": 3,
            },
            PuzzleDifficulty.HARD: {
                "grid_size": (6, 6),
                "complexity": 0.8,
                "time_multiplier": 0.8,
                "hints": 2,
            },
            PuzzleDifficulty.EXPERT: {
                "grid_size": (7, 7),
                "complexity": 1.0,
                "time_multiplier": 0.6,
                "hints": 1,
            },
        }
        self._register_puzzle_types()

    def _register_puzzle_types(self) -> None:
        """Register available puzzle types."""
        # Import puzzle types here to avoid circular imports
        from kaiju_guardians.gameplay.puzzles.types import (
            jigsaw_puzzle,
            light_refraction,
            pattern_recognition,
            sliding_puzzle,
            sudoku_puzzle,
            word_search,
        )

        self._puzzle_classes[PuzzleType.PATTERN_RECOGNITION] = (
            pattern_recognition.PatternRecognitionPuzzle
        )
        self._puzzle_classes[PuzzleType.LIGHT_REFRACTION] = (
            light_refraction.LightRefractionPuzzle
        )
        # Register new puzzle types
        # Note: These use PATTERN_RECOGNITION type temporarily
        # Add proper enum values in interfaces.py for production
        self._sliding_puzzle_class = sliding_puzzle.SlidingPuzzle
        self._jigsaw_puzzle_class = jigsaw_puzzle.JigsawPuzzle
        self._word_search_class = word_search.WordSearchPuzzle
        self._sudoku_puzzle_class = sudoku_puzzle.SudokuPuzzle

    def create_puzzle(self, config: PuzzleConfig) -> IPuzzle:
        """Create a puzzle instance from configuration.

        Args:
            config: Puzzle configuration

        Returns:
            New puzzle instance

        Raises:
            ValueError: If puzzle type is not supported
        """
        if config.puzzle_type not in self._puzzle_classes:
            raise ValueError(f"Unsupported puzzle type: {config.puzzle_type}")

        puzzle_class = self._puzzle_classes[config.puzzle_type]
        puzzle = puzzle_class()
        puzzle.initialize(config)
        return puzzle

    def get_supported_types(self) -> List[PuzzleType]:
        """Get list of supported puzzle types.

        Returns:
            List of PuzzleType enums
        """
        return list(self._puzzle_classes.keys())

    def generate_config(
        self,
        puzzle_type: PuzzleType,
        difficulty: PuzzleDifficulty,
        **kwargs,
    ) -> PuzzleConfig:
        """Generate a puzzle configuration.

        Args:
            puzzle_type: Type of puzzle to create
            difficulty: Difficulty level
            **kwargs: Additional configuration parameters

        Returns:
            Generated puzzle configuration
        """
        # Get base parameters for difficulty
        params = self._difficulty_params.get(
            difficulty, self._difficulty_params[PuzzleDifficulty.MEDIUM]
        )

        # Create config with merged parameters
        config = PuzzleConfig(
            puzzle_type=puzzle_type,
            difficulty=difficulty,
            grid_size=kwargs.get("grid_size", params["grid_size"]),
            time_limit=kwargs.get("time_limit", self._calc_time(params)),
            max_hints=kwargs.get("max_hints", params["hints"]),
            allow_reset=kwargs.get("allow_reset", True),
            character_specific=kwargs.get("character_specific", None),
            custom_params={
                "complexity": params["complexity"],
                "time_multiplier": params["time_multiplier"],
                **kwargs.get("custom_params", {}),
            },
        )

        return config

    def _calc_time(self, params: Dict) -> Optional[float]:
        """Calculate time limit based on difficulty parameters.

        Args:
            params: Difficulty parameters

        Returns:
            Time limit in seconds or None for no limit
        """
        base_time = 60.0  # 60 seconds base
        grid_factor = params["grid_size"][0] * params["grid_size"][1]
        time_limit = base_time * params["time_multiplier"] * (grid_factor / 25.0)
        return time_limit

    def create_random_puzzle(
        self, difficulty: PuzzleDifficulty, seed: Optional[int] = None
    ) -> IPuzzle:
        """Create a random puzzle at specified difficulty.

        Args:
            difficulty: Difficulty level
            seed: Random seed for reproducibility

        Returns:
            New random puzzle instance
        """
        if seed is not None:
            random.seed(seed)

        # Choose random supported puzzle type
        puzzle_type = random.choice(self.get_supported_types())

        # Generate configuration
        config = self.generate_config(puzzle_type, difficulty)

        # Create puzzle
        return self.create_puzzle(config)

    def create_puzzle_series(
        self,
        puzzle_type: PuzzleType,
        count: int,
        progression: str = "linear",
    ) -> List[IPuzzle]:
        """Create a series of puzzles with difficulty progression.

        Args:
            puzzle_type: Type of puzzles to create
            count: Number of puzzles to create
            progression: Progression type ('linear', 'exponential')

        Returns:
            List of puzzle instances
        """
        puzzles = []
        difficulties = list(PuzzleDifficulty)

        for i in range(count):
            # Calculate difficulty index
            if progression == "linear":
                diff_idx = int((i / count) * len(difficulties))
            elif progression == "exponential":
                diff_idx = int(((i / count) ** 2) * len(difficulties))
            else:
                diff_idx = i % len(difficulties)

            diff_idx = min(diff_idx, len(difficulties) - 1)
            difficulty = difficulties[diff_idx]

            # Generate config and create puzzle
            config = self.generate_config(puzzle_type, difficulty)
            puzzle = self.create_puzzle(config)
            puzzles.append(puzzle)

        return puzzles

    def validate_config(self, config: PuzzleConfig) -> bool:
        """Validate a puzzle configuration.

        Args:
            config: Configuration to validate

        Returns:
            True if configuration is valid
        """
        # Check puzzle type is supported
        if config.puzzle_type not in self._puzzle_classes:
            return False

        # Check grid size is reasonable
        if config.grid_size[0] < 2 or config.grid_size[1] < 2:
            return False
        if config.grid_size[0] > 10 or config.grid_size[1] > 10:
            return False

        # Check time limit if set
        if config.time_limit is not None and config.time_limit <= 0:
            return False

        # Check hints
        if config.max_hints < 0:
            return False

        return True
