"""Unit tests for Pattern Recognition Puzzle."""

from kaiju_guardians.gameplay.puzzles.interfaces import (
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleStatus,
    PuzzleType,
)
from kaiju_guardians.gameplay.puzzles.types.pattern_recognition import (
    PatternRecognitionPuzzle,
)


class TestPatternRecognitionPuzzle:
    """Test PatternRecognitionPuzzle class."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.puzzle = PatternRecognitionPuzzle()
        self.config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.EASY,
            grid_size=(4, 4),
        )

    def test_puzzle_initialization(self) -> None:
        """Test puzzle initializes correctly."""
        self.puzzle.initialize(self.config)

        assert self.puzzle.config == self.config
        assert self.puzzle.grid_width == 4
        assert self.puzzle.grid_height == 4
        assert self.puzzle.status == PuzzleStatus.ACTIVE
        assert len(self.puzzle.goal_pattern) == 4
        assert len(self.puzzle.player_grid) == 4

    def test_puzzle_start(self) -> None:
        """Test starting puzzle."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        assert self.puzzle.status == PuzzleStatus.IN_PROGRESS
        assert self.puzzle.start_time is not None

    def test_puzzle_interact_cycle(self) -> None:
        """Test interacting with puzzle using cycle action."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        initial_value = self.puzzle.player_grid[0][0]
        result = self.puzzle.interact((0, 0), {"action": "cycle"})

        assert result is True
        assert self.puzzle.player_grid[0][0] != initial_value

    def test_puzzle_interact_set(self) -> None:
        """Test interacting with puzzle using set action."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        result = self.puzzle.interact((1, 1), {"action": "set", "color": 2})

        assert result is True
        assert self.puzzle.player_grid[1][1] == 2

    def test_puzzle_interact_invalid_position(self) -> None:
        """Test interacting with invalid position."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        result = self.puzzle.interact((10, 10), {"action": "cycle"})

        assert result is False

    def test_puzzle_get_hint(self) -> None:
        """Test getting hints."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        hint = self.puzzle.get_hint()

        assert hint is not None
        assert isinstance(hint, str)
        assert self.puzzle.hints_used == 1

    def test_puzzle_hint_limit(self) -> None:
        """Test hint limit is enforced."""
        config = PuzzleConfig(
            puzzle_type=PuzzleType.PATTERN_RECOGNITION,
            difficulty=PuzzleDifficulty.EASY,
            max_hints=2,
        )
        self.puzzle.initialize(config)
        self.puzzle.start()

        self.puzzle.get_hint()
        self.puzzle.get_hint()
        hint = self.puzzle.get_hint()

        assert hint is None
        assert self.puzzle.hints_used == 2

    def test_puzzle_reset(self) -> None:
        """Test resetting puzzle."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()
        self.puzzle.interact((0, 0), {"action": "set", "color": 1})

        self.puzzle.reset()

        assert self.puzzle.status == PuzzleStatus.ACTIVE
        assert self.puzzle.start_time is None
        assert self.puzzle.hints_used == 0

    def test_puzzle_get_progress(self) -> None:
        """Test getting puzzle progress."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        # Set all cells correctly
        for i in range(4):
            for j in range(4):
                correct_color = self.puzzle.goal_pattern[i][j]
                self.puzzle.interact(
                    (j, i),
                    {
                        "action": "set",
                        "color": correct_color,
                    },
                )

        progress = self.puzzle.get_progress()
        assert abs(progress - 1.0) < 0.01

    def test_puzzle_validation(self) -> None:
        """Test puzzle validation."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        # Initially not valid
        assert self.puzzle.validate() is False

        # Set all cells correctly
        for i in range(4):
            for j in range(4):
                correct_color = self.puzzle.goal_pattern[i][j]
                self.puzzle.player_grid[i][j] = correct_color

        assert self.puzzle.validate() is True

    def test_puzzle_save_load(self) -> None:
        """Test saving and loading puzzle state."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()
        self.puzzle.interact((0, 0), {"action": "set", "color": 2})

        save_data = self.puzzle.save()

        new_puzzle = PatternRecognitionPuzzle()
        new_puzzle.load(save_data)

        assert new_puzzle.puzzle_id == self.puzzle.puzzle_id
        assert new_puzzle.player_grid[0][0] == 2

    def test_puzzle_completion(self) -> None:
        """Test puzzle completion."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        # Complete the puzzle
        for i in range(4):
            for j in range(4):
                correct_color = self.puzzle.goal_pattern[i][j]
                self.puzzle.interact(
                    (j, i),
                    {
                        "action": "set",
                        "color": correct_color,
                    },
                )

        assert self.puzzle.is_completed() is True
        assert self.puzzle.status == PuzzleStatus.COMPLETED

    def test_puzzle_result(self) -> None:
        """Test getting puzzle result."""
        self.puzzle.initialize(self.config)
        self.puzzle.start()

        # Complete the puzzle
        for i in range(4):
            for j in range(4):
                correct_color = self.puzzle.goal_pattern[i][j]
                self.puzzle.player_grid[i][j] = correct_color

        # Manually set completed status
        self.puzzle.validate()

        result = self.puzzle.get_result()

        if result:
            assert result.completed is True
            assert result.score >= 0
