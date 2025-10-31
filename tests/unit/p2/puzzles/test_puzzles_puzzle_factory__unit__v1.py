"""Unit tests for Puzzle Factory."""

from kaiju_guardians.gameplay.puzzles.factories.puzzle_factory import (
    PuzzleFactory,
)
from kaiju_guardians.gameplay.puzzles.interfaces import (
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleType,
)


class TestPuzzleFactory:
    """Test PuzzleFactory class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.factory = PuzzleFactory()

    def test_factory_initialization(self):
        """Test factory initializes correctly."""
        assert self.factory is not None
        assert len(self.factory.get_supported_types()) >= 2

    def test_get_supported_types(self):
        """Test getting supported puzzle types."""
        types = self.factory.get_supported_types()

        assert PuzzleType.PATTERN_RECOGNITION in types
        assert PuzzleType.LIGHT_REFRACTION in types
        assert len(types) >= 2

    def test_generate_config_tutorial(self):
        """Test generating tutorial difficulty config."""
        config = self.factory.generate_config(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.TUTORIAL,
        )

        assert config.puzzle_type == PuzzleType.PATTERN_RECOGNITION
        assert config.difficulty == PuzzleDifficulty.TUTORIAL
        assert config.grid_size == (3, 3)
        assert config.max_hints == 5

    def test_generate_config_easy(self):
        """Test generating easy difficulty config."""
        config = self.factory.generate_config(
            PuzzleType.LIGHT_REFRACTION,
            PuzzleDifficulty.EASY,
        )

        assert config.difficulty == PuzzleDifficulty.EASY
        assert config.grid_size == (4, 4)
        assert config.max_hints == 4

    def test_generate_config_medium(self):
        """Test generating medium difficulty config."""
        config = self.factory.generate_config(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.MEDIUM,
        )

        assert config.difficulty == PuzzleDifficulty.MEDIUM
        assert config.grid_size == (5, 5)
        assert config.max_hints == 3

    def test_generate_config_hard(self):
        """Test generating hard difficulty config."""
        config = self.factory.generate_config(
            PuzzleType.LIGHT_REFRACTION,
            PuzzleDifficulty.HARD,
        )

        assert config.difficulty == PuzzleDifficulty.HARD
        assert config.grid_size == (6, 6)
        assert config.max_hints == 2

    def test_generate_config_expert(self):
        """Test generating expert difficulty config."""
        config = self.factory.generate_config(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EXPERT,
        )

        assert config.difficulty == PuzzleDifficulty.EXPERT
        assert config.grid_size == (7, 7)
        assert config.max_hints == 1

    def test_generate_config_custom_params(self):
        """Test generating config with custom parameters."""
        config = self.factory.generate_config(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.MEDIUM,
            grid_size=(8, 8),
            max_hints=10,
            custom_params={"test": "value"},
        )

        assert config.grid_size == (8, 8)
        assert config.max_hints == 10
        assert config.custom_params["test"] == "value"

    def test_create_pattern_recognition_puzzle(self):
        """Test creating pattern recognition puzzle."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.EASY,
        )

        puzzle = self.factory.create_puzzle(config)

        assert puzzle is not None
        assert not puzzle.is_completed()

    def test_create_light_refraction_puzzle(self):
        """Test creating light refraction puzzle."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.LIGHT_REFRACTION,
            difficulty=PuzzleDifficulty.MEDIUM,
        )

        puzzle = self.factory.create_puzzle(config)

        assert puzzle is not None
        assert not puzzle.is_completed()

    def test_create_random_puzzle(self):
        """Test creating random puzzle."""
        puzzle = self.factory.create_random_puzzle(
            PuzzleDifficulty.MEDIUM,
            seed=42,
        )

        assert puzzle is not None
        assert not puzzle.is_completed()

    def test_create_random_puzzle_reproducibility(self):
        """Test random puzzle generation is reproducible with seed."""
        puzzle1 = self.factory.create_random_puzzle(
            PuzzleDifficulty.EASY,
            seed=123,
        )
        puzzle2 = self.factory.create_random_puzzle(
            PuzzleDifficulty.EASY,
            seed=123,
        )

        # Both should be same type since seed is same
        state1 = puzzle1.get_state()
        state2 = puzzle2.get_state()

        assert state1.puzzle_type == state2.puzzle_type

    def test_create_puzzle_series(self):
        """Test creating a series of puzzles."""
        puzzles = self.factory.create_puzzle_series(
            PuzzleType.PATTERN_RECOGNITION,
            count=5,
            progression="linear",
        )

        assert len(puzzles) == 5
        for puzzle in puzzles:
            assert puzzle is not None

    def test_validate_config_valid(self):
        """Test validating valid config."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.MEDIUM,
            grid_size=(5, 5),
            time_limit=60.0,
            max_hints=3,
        )

        assert self.factory.validate_config(config) is True

    def test_validate_config_invalid_grid_size(self):
        """Test validating config with invalid grid size."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.MEDIUM,
            grid_size=(1, 1),  # Too small
        )

        assert self.factory.validate_config(config) is False

    def test_validate_config_invalid_time_limit(self):
        """Test validating config with invalid time limit."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.MEDIUM,
            time_limit=-1.0,  # Negative
        )

        assert self.factory.validate_config(config) is False

    def test_validate_config_invalid_hints(self):
        """Test validating config with invalid hints."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.MEDIUM,
            max_hints=-1,  # Negative
        )

        assert self.factory.validate_config(config) is False
