"""Integration tests for Puzzle System.

Tests the complete puzzle system including factory, manager, and puzzle types.
"""

from kaiju_guardians.gameplay.puzzles.interfaces import (
    PuzzleDifficulty,
    PuzzleStatus,
    PuzzleType,
)
from kaiju_guardians.gameplay.puzzles.puzzle_manager import PuzzleManager


class TestPuzzleSystemIntegration:
    """Integration tests for the puzzle system."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.manager = PuzzleManager()

    def test_create_and_start_puzzle(self) -> None:
        """Test creating and starting a puzzle."""
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
        )

        assert puzzle_id is not None
        assert self.manager.get_active_puzzle_count() == 1

        success = self.manager.start_puzzle(puzzle_id)
        assert success is True

        puzzle = self.manager.get_puzzle(puzzle_id)
        assert puzzle is not None
        assert puzzle.get_state().status == PuzzleStatus.IN_PROGRESS

    def test_multiple_active_puzzles(self) -> None:
        """Test managing multiple active puzzles."""
        puzzle_id1 = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
        )
        puzzle_id2 = self.manager.create_puzzle(
            PuzzleType.LIGHT_REFRACTION,
            PuzzleDifficulty.MEDIUM,
        )

        assert self.manager.get_active_puzzle_count() == 2

        puzzle1 = self.manager.get_puzzle(puzzle_id1)
        puzzle2 = self.manager.get_puzzle(puzzle_id2)

        assert puzzle1 is not None
        assert puzzle2 is not None
        assert puzzle1 != puzzle2

    def test_complete_puzzle_workflow(self) -> None:
        """Test complete puzzle workflow from creation to completion."""
        # Create puzzle
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.TUTORIAL,
        )

        # Start puzzle
        self.manager.start_puzzle(puzzle_id)
        puzzle = self.manager.get_puzzle(puzzle_id)
        assert puzzle is not None

        # Solve puzzle
        puzzle.initialize(puzzle.config)
        puzzle.start()

        # Set all cells correctly
        for i in range(puzzle.grid_height):
            for j in range(puzzle.grid_width):
                from kaiju_guardians.gameplay.puzzles.types import (
                    pattern_recognition,
                )

                if isinstance(puzzle, pattern_recognition.PatternRecognitionPuzzle):
                    correct_color = puzzle.goal_pattern[i][j]
                    puzzle.interact((j, i), {"action": "set", "color": correct_color})

        # Update manager
        self.manager.update_puzzles(0.016)

        assert puzzle.is_completed()

    def test_puzzle_reset_workflow(self) -> None:
        """Test resetting a puzzle."""
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
        )

        self.manager.start_puzzle(puzzle_id)
        puzzle = self.manager.get_puzzle(puzzle_id)
        assert puzzle is not None

        # Interact with puzzle
        puzzle.interact((0, 0), {"action": "set", "color": 1})

        # Reset puzzle
        success = self.manager.reset_puzzle(puzzle_id)
        assert success is True

        # Verify reset
        state = puzzle.get_state()
        assert state.status == PuzzleStatus.ACTIVE

    def test_remove_puzzle(self) -> None:
        """Test removing a puzzle."""
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
        )

        assert self.manager.get_active_puzzle_count() == 1

        success = self.manager.remove_puzzle(puzzle_id)
        assert success is True
        assert self.manager.get_active_puzzle_count() == 0

    def test_manager_save_load(self) -> None:
        """Test saving and loading manager state."""
        # Create puzzles
        puzzle_id1 = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
        )
        puzzle_id2 = self.manager.create_puzzle(
            PuzzleType.LIGHT_REFRACTION,
            PuzzleDifficulty.MEDIUM,
        )

        self.manager.start_puzzle(puzzle_id1)

        # Save state
        save_data = self.manager.save_state()

        # Create new manager and load state
        new_manager = PuzzleManager()
        new_manager.load_state(save_data)

        assert new_manager.get_active_puzzle_count() == 2
        assert new_manager.current_puzzle_id == puzzle_id1

    def test_time_limited_puzzle(self) -> None:
        """Test puzzle with time limit."""
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
            time_limit=1.0,  # 1 second limit
        )

        self.manager.start_puzzle(puzzle_id)
        puzzle = self.manager.get_puzzle(puzzle_id)
        assert puzzle is not None

        # Update beyond time limit
        self.manager.update_puzzles(2.0)

        state = puzzle.get_state()
        assert state.status == PuzzleStatus.FAILED

    def test_hint_system_integration(self) -> None:
        """Test hint system integration."""
        puzzle_id = self.manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.EASY,
            max_hints=3,
        )

        self.manager.start_puzzle(puzzle_id)
        puzzle = self.manager.get_puzzle(puzzle_id)
        assert puzzle is not None

        # Get hints
        hint1 = puzzle.get_hint()
        hint2 = puzzle.get_hint()
        hint3 = puzzle.get_hint()
        hint4 = puzzle.get_hint()

        assert hint1 is not None
        assert hint2 is not None
        assert hint3 is not None
        assert hint4 is None  # Exceeded limit

        state = puzzle.get_state()
        assert state.hints_used == 3


class TestPuzzleTypeSpecific:
    """Test specific puzzle type behaviors."""

    def test_pattern_recognition_unique_features(self) -> None:
        """Test pattern recognition puzzle unique features."""
        manager = PuzzleManager()
        puzzle_id = manager.create_puzzle(
            PuzzleType.PATTERN_RECOGNITION,
            PuzzleDifficulty.MEDIUM,
            grid_size=(5, 5),
        )

        manager.start_puzzle(puzzle_id)
        puzzle = manager.get_puzzle(puzzle_id)

        from kaiju_guardians.gameplay.puzzles.types import (
            pattern_recognition,
        )

        if isinstance(puzzle, pattern_recognition.PatternRecognitionPuzzle):
            assert len(puzzle.goal_pattern) == 5
            assert len(puzzle.player_grid) == 5
            assert puzzle.num_colors >= 3

    def test_light_refraction_unique_features(self) -> None:
        """Test light refraction puzzle unique features."""
        manager = PuzzleManager()
        puzzle_id = manager.create_puzzle(
            PuzzleType.LIGHT_REFRACTION,
            PuzzleDifficulty.MEDIUM,
            grid_size=(6, 6),
        )

        manager.start_puzzle(puzzle_id)
        puzzle = manager.get_puzzle(puzzle_id)

        from kaiju_guardians.gameplay.puzzles.types import (
            light_refraction,
        )

        if isinstance(puzzle, light_refraction.LightRefractionPuzzle):
            assert len(puzzle.grid) == 6
            assert len(puzzle.targets) >= 1
            assert puzzle.light_source is not None
