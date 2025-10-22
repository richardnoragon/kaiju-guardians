"""Puzzle system interfaces for Kaiju Guardians.

This module defines all interfaces and base classes for the puzzle system,
including puzzle types, elements, validators, and hint systems.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple


class PuzzleType(Enum):
    """Types of puzzles available in the game."""

    PATTERN_RECOGNITION = auto()
    LIGHT_REFRACTION = auto()
    CIRCUIT_COMPLETION = auto()
    SOUND_WAVE = auto()
    GRAVITY_MANIPULATION = auto()
    TEMPORAL_DISTORTION = auto()
    VOID_ILLUSION = auto()
    CELESTIAL_HARMONY = auto()


class PuzzleStatus(Enum):
    """Current state of a puzzle."""

    INACTIVE = auto()
    ACTIVE = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    FAILED = auto()
    LOCKED = auto()


class PuzzleDifficulty(Enum):
    """Difficulty levels for puzzles."""

    TUTORIAL = auto()
    EASY = auto()
    MEDIUM = auto()
    HARD = auto()
    EXPERT = auto()


@dataclass
class PuzzleConfig:
    """Configuration for puzzle generation."""

    puzzle_type: PuzzleType
    difficulty: PuzzleDifficulty
    grid_size: Tuple[int, int] = (5, 5)
    time_limit: Optional[float] = None  # seconds, None = no limit
    max_hints: int = 3
    allow_reset: bool = True
    character_specific: Optional[str] = None  # character_id
    custom_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PuzzleResult:
    """Result of a puzzle attempt."""

    completed: bool
    time_taken: float
    hints_used: int
    attempts: int
    score: int
    perfect_completion: bool
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class PuzzleStateData:
    """Current state of a puzzle instance."""

    puzzle_id: str
    puzzle_type: PuzzleType
    status: PuzzleStatus
    progress: float  # 0.0 to 1.0
    current_config: PuzzleConfig
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    hints_used: int = 0
    attempts: int = 0
    save_data: Dict[str, Any] = field(default_factory=dict)


class IPuzzleElement(ABC):
    """Interface for puzzle elements (individual components of a puzzle)."""

    @abstractmethod
    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize the element with configuration.

        Args:
            config: Configuration dictionary for the element
        """
        pass

    @abstractmethod
    def get_state(self) -> Dict[str, Any]:
        """Get the current state of the element.

        Returns:
            Dictionary containing element state
        """
        pass

    @abstractmethod
    def set_state(self, state: Dict[str, Any]) -> None:
        """Set the state of the element.

        Args:
            state: Dictionary containing element state
        """
        pass

    @abstractmethod
    def interact(self, interaction_data: Dict[str, Any]) -> bool:
        """Handle interaction with the element.

        Args:
            interaction_data: Data about the interaction

        Returns:
            True if interaction was successful
        """
        pass

    @abstractmethod
    def is_correct(self) -> bool:
        """Check if the element is in the correct state.

        Returns:
            True if element is correctly configured
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset the element to its initial state."""
        pass


class IPuzzle(ABC):
    """Interface for puzzle instances."""

    @abstractmethod
    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration.

        Args:
            config: Puzzle configuration
        """
        pass

    @abstractmethod
    def start(self) -> None:
        """Start the puzzle."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update puzzle state.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    @abstractmethod
    def interact(
        self, position: Tuple[int, int], interaction_data: Dict[str, Any]
    ) -> bool:
        """Handle player interaction with the puzzle.

        Args:
            position: Grid position of interaction
            interaction_data: Additional interaction data

        Returns:
            True if interaction was valid
        """
        pass

    @abstractmethod
    def validate(self) -> bool:
        """Validate the current puzzle state.

        Returns:
            True if puzzle is correctly solved
        """
        pass

    @abstractmethod
    def get_hint(self) -> Optional[str]:
        """Get a hint for solving the puzzle.

        Returns:
            Hint text or None if no hints available
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset the puzzle to its initial state."""
        pass

    @abstractmethod
    def get_state(self) -> PuzzleStateData:
        """Get the current puzzle state.

        Returns:
            Current puzzle state data
        """
        pass

    @abstractmethod
    def save(self) -> Dict[str, Any]:
        """Save the puzzle state.

        Returns:
            Dictionary containing puzzle save data
        """
        pass

    @abstractmethod
    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state from save data.

        Args:
            save_data: Dictionary containing puzzle save data
        """
        pass

    @abstractmethod
    def get_progress(self) -> float:
        """Get puzzle completion progress.

        Returns:
            Progress value from 0.0 to 1.0
        """
        pass

    @abstractmethod
    def is_completed(self) -> bool:
        """Check if puzzle is completed.

        Returns:
            True if puzzle is completed
        """
        pass

    @abstractmethod
    def get_result(self) -> Optional[PuzzleResult]:
        """Get the puzzle result if completed.

        Returns:
            PuzzleResult if completed, None otherwise
        """
        pass


class IPuzzleFactory(ABC):
    """Interface for puzzle factories."""

    @abstractmethod
    def create_puzzle(self, config: PuzzleConfig) -> IPuzzle:
        """Create a puzzle instance.

        Args:
            config: Puzzle configuration

        Returns:
            New puzzle instance
        """
        pass

    @abstractmethod
    def get_supported_types(self) -> List[PuzzleType]:
        """Get list of supported puzzle types.

        Returns:
            List of PuzzleType enums
        """
        pass

    @abstractmethod
    def generate_config(
        self, puzzle_type: PuzzleType, difficulty: PuzzleDifficulty, **kwargs
    ) -> PuzzleConfig:
        """Generate a puzzle configuration.

        Args:
            puzzle_type: Type of puzzle
            difficulty: Difficulty level
            **kwargs: Additional configuration parameters

        Returns:
            Generated puzzle configuration
        """
        pass


class IPuzzleValidator(ABC):
    """Interface for puzzle validators."""

    @abstractmethod
    def validate(self, puzzle: IPuzzle) -> bool:
        """Validate a puzzle solution.

        Args:
            puzzle: Puzzle to validate

        Returns:
            True if puzzle is correctly solved
        """
        pass

    @abstractmethod
    def get_error_count(self, puzzle: IPuzzle) -> int:
        """Get number of errors in current puzzle state.

        Args:
            puzzle: Puzzle to check

        Returns:
            Number of errors found
        """
        pass

    @abstractmethod
    def get_errors(self, puzzle: IPuzzle) -> List[str]:
        """Get list of errors in current puzzle state.

        Args:
            puzzle: Puzzle to check

        Returns:
            List of error descriptions
        """
        pass


class IPuzzleHintSystem(ABC):
    """Interface for puzzle hint systems."""

    @abstractmethod
    def initialize(self, puzzle: IPuzzle) -> None:
        """Initialize hint system for a puzzle.

        Args:
            puzzle: Puzzle to provide hints for
        """
        pass

    @abstractmethod
    def get_hint(self, difficulty_level: int = 1) -> Optional[str]:
        """Get a hint at specified difficulty level.

        Args:
            difficulty_level: Level of hint (1=subtle, 5=explicit)

        Returns:
            Hint text or None if no hints available
        """
        pass

    @abstractmethod
    def get_hints_remaining(self) -> int:
        """Get number of hints remaining.

        Returns:
            Number of hints available
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset hint system."""
        pass
