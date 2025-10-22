"""Unit tests for puzzle interfaces and base classes."""

from datetime import datetime

from kaiju_guardians.gameplay.puzzles.interfaces import (
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)


class TestPuzzleEnums:
    """Test puzzle enumerations."""

    def test_puzzle_type_enum(self):
        """Test PuzzleType enum."""
        assert PuzzleType.PATTERN_RECOGNITION
        assert PuzzleType.LIGHT_REFRACTION
        assert len(list(PuzzleType)) >= 2

    def test_puzzle_status_enum(self):
        """Test PuzzleStatus enum."""
        assert PuzzleStatus.INACTIVE
        assert PuzzleStatus.ACTIVE
        assert PuzzleStatus.IN_PROGRESS
        assert PuzzleStatus.COMPLETED
        assert PuzzleStatus.FAILED
        assert PuzzleStatus.LOCKED

    def test_puzzle_difficulty_enum(self):
        """Test PuzzleDifficulty enum."""
        assert PuzzleDifficulty.TUTORIAL
        assert PuzzleDifficulty.EASY
        assert PuzzleDifficulty.MEDIUM
        assert PuzzleDifficulty.HARD
        assert PuzzleDifficulty.EXPERT


class TestPuzzleConfig:
    """Test PuzzleConfig dataclass."""

    def test_create_basic_config(self):
        """Test creating basic puzzle configuration."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.EASY,
        )

        assert config.puzzle_type == PuzzleType.PATTERN_RECOGNITION
        assert config.difficulty == PuzzleDifficulty.EASY
        assert config.grid_size == (5, 5)  # Default
        assert config.max_hints == 3  # Default
        assert config.allow_reset is True  # Default

    def test_create_custom_config(self):
        """Test creating custom puzzle configuration."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.LIGHT_REFRACTION,
            difficulty=PuzzleDifficulty.HARD,
            grid_size=(7, 7),
            time_limit=120.0,
            max_hints=1,
            allow_reset=False,
            custom_params={"complexity": 0.9},
        )

        assert config.grid_size == (7, 7)
        assert config.time_limit == 120.0
        assert config.max_hints == 1
        assert config.allow_reset is False
        assert config.custom_params["complexity"] == 0.9


class TestPuzzleResult:
    """Test PuzzleResult dataclass."""

    def test_create_result(self):
        """Test creating puzzle result."""
        result = PuzzleResult(
            completed=True,
            time_taken=45.5,
            hints_used=2,
            attempts=1,
            score=850,
            perfect_completion=False,
        )

        assert result.completed is True
        assert result.time_taken == 45.5
        assert result.hints_used == 2
        assert result.attempts == 1
        assert result.score == 850
        assert result.perfect_completion is False
        assert isinstance(result.timestamp, datetime)

    def test_perfect_completion(self):
        """Test perfect completion result."""
        result = PuzzleResult(
            completed=True,
            time_taken=30.0,
            hints_used=0,
            attempts=1,
            score=1000,
            perfect_completion=True,
        )

        assert result.perfect_completion is True
        assert result.hints_used == 0
        assert result.attempts == 1


class TestPuzzleStateData:
    """Test PuzzleStateData dataclass."""

    def test_create_state_data(self):
        """Test creating puzzle state data."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.MEDIUM,
        )

        state_data = PuzzleStateData(
            puzzle_id="test-123",
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            status=PuzzleStatus.IN_PROGRESS,
            progress=0.5,
            current_config=config,
            hints_used=1,
            attempts=1,
        )

        assert state_data.puzzle_id == "test-123"
        assert state_data.puzzle_type == PuzzleType.PATTERN_RECOGNITION
        assert state_data.status == PuzzleStatus.IN_PROGRESS
        assert state_data.progress == 0.5
        assert state_data.hints_used == 1
        assert state_data.attempts == 1

    def test_state_data_with_times(self):
        """Test state data with start and end times."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.LIGHT_REFRACTION,
            difficulty=PuzzleDifficulty.EASY,
        )

        start = datetime.now()
        end = datetime.now()

        state_data = PuzzleStateData(
            puzzle_id="test-456",
            puzzle_type=PuzzleType.LIGHT_REFRACTION,
            status=PuzzleStatus.COMPLETED,
            progress=1.0,
            current_config=config,
            start_time=start,
            end_time=end,
        )

        assert state_data.start_time == start
        assert state_data.end_time == end
        assert state_data.progress == 1.0
        assert state_data.status == PuzzleStatus.COMPLETED
