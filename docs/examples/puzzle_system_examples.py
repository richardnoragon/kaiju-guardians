"""Comprehensive examples for the Puzzle System.

This module demonstrates how to use the puzzle system in various scenarios.
"""

from kaiju_guardians.gameplay.puzzles.factories.puzzle_factory import (
    PuzzleFactory,
)
from kaiju_guardians.gameplay.puzzles.interfaces import (
    PuzzleDifficulty,
    PuzzleStatus,
    PuzzleType,
)
from kaiju_guardians.gameplay.puzzles.puzzle_manager import PuzzleManager


# Example 1: Basic Puzzle Creation and Solving
def example_basic_puzzle():
    """Create and solve a basic puzzle."""
    print("=== Example 1: Basic Puzzle Creation ===\n")

    # Create factory
    factory = PuzzleFactory()

    # Generate config
    config = factory.generate_config(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.TUTORIAL,
    )

    # Create puzzle
    puzzle = factory.create_puzzle(config)
    print(f"Created puzzle with grid size: {config.grid_size}")

    # Start puzzle
    puzzle.start()
    print(f"Puzzle status: {puzzle.get_state().status.name}")

    # Get progress
    progress = puzzle.get_progress()
    print(f"Initial progress: {progress * 100:.1f}%")

    # Get a hint
    hint = puzzle.get_hint()
    print(f"Hint: {hint}")

    print()


# Example 2: Using Puzzle Manager
def example_puzzle_manager():
    """Use puzzle manager to handle multiple puzzles."""
    print("=== Example 2: Puzzle Manager ===\n")

    # Create manager
    manager = PuzzleManager()

    # Create multiple puzzles
    puzzle_id1 = manager.create_puzzle(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.EASY,
    )
    puzzle_id2 = manager.create_puzzle(
        PuzzleType.LIGHT_REFRACTION,
        PuzzleDifficulty.MEDIUM,
    )

    print(f"Created {manager.get_active_puzzle_count()} puzzles")

    # Start first puzzle
    manager.start_puzzle(puzzle_id1)
    current = manager.get_current_puzzle()
    print(f"Current puzzle type: {current.get_state().puzzle_type.name}")

    # Update puzzles (simulating game loop)
    manager.update_puzzles(0.016)  # 16ms frame time

    print()


# Example 3: Pattern Recognition Puzzle Interaction
def example_pattern_recognition():
    """Demonstrate pattern recognition puzzle."""
    print("=== Example 3: Pattern Recognition Puzzle ===\n")

    factory = PuzzleFactory()
    config = factory.generate_config(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.EASY,
        grid_size=(4, 4),
    )

    puzzle = factory.create_puzzle(config)
    puzzle.start()

    from kaiju_guardians.gameplay.puzzles.types.pattern_recognition import (
        PatternRecognitionPuzzle,
    )

    if isinstance(puzzle, PatternRecognitionPuzzle):
        print(f"Grid size: {puzzle.grid_width}x{puzzle.grid_height}")
        print(f"Number of colors: {puzzle.num_colors}")

        # Show goal pattern (first row)
        print(f"Goal pattern (first row): {puzzle.goal_pattern[0]}")
        print(f"Player grid (first row): {puzzle.player_grid[0]}")

        # Interact with puzzle (cycle first tile)
        puzzle.interact((0, 0), {"action": "cycle"})
        print(f"After cycle: {puzzle.player_grid[0]}")

        # Set specific color
        puzzle.interact((1, 0), {"action": "set", "color": 2})
        print(f"After set: {puzzle.player_grid[0]}")

    print()


# Example 4: Light Refraction Puzzle Interaction
def example_light_refraction():
    """Demonstrate light refraction puzzle."""
    print("=== Example 4: Light Refraction Puzzle ===\n")

    factory = PuzzleFactory()
    config = factory.generate_config(
        PuzzleType.LIGHT_REFRACTION,
        PuzzleDifficulty.MEDIUM,
        grid_size=(6, 6),
    )

    puzzle = factory.create_puzzle(config)
    puzzle.start()

    from kaiju_guardians.gameplay.puzzles.types.light_refraction import (
        LightRefractionPuzzle,
    )

    if isinstance(puzzle, LightRefractionPuzzle):
        print(f"Grid size: {puzzle.grid_width}x{puzzle.grid_height}")
        print(f"Light source: {puzzle.light_source}")
        print(f"Number of targets: {len(puzzle.targets)}")
        print(f"Targets: {puzzle.targets}")

        # Find a mirror or prism to rotate
        for y in range(puzzle.grid_height):
            for x in range(puzzle.grid_width):
                if puzzle.grid[y][x] in [1, 2]:  # Mirror or prism
                    obj_type = "Mirror" if puzzle.grid[y][x] == 1 else "Prism"
                    print(f"\nFound {obj_type} at ({x}, {y})")
                    print(f"Initial rotation: {puzzle.rotations[y][x]}")

                    # Rotate it
                    puzzle.interact((x, y), {"action": "rotate_cw"})
                    print(f"After rotation: {puzzle.rotations[y][x]}")

                    # Check activated targets
                    activated = len(puzzle.activated_targets)
                    total = len(puzzle.targets)
                    print(f"Activated targets: {activated}/{total}")
                    break
            else:
                continue
            break

    print()


# Example 5: Save and Load Puzzle State
def example_save_load():
    """Demonstrate save and load functionality."""
    print("=== Example 5: Save and Load ===\n")

    # Create and modify puzzle
    factory = PuzzleFactory()
    puzzle = factory.create_random_puzzle(PuzzleDifficulty.EASY, seed=42)
    puzzle.start()

    # Interact with puzzle
    puzzle.interact((0, 0), {"action": "cycle"})
    puzzle.get_hint()

    print(f"Original hints used: {puzzle.get_state().hints_used}")

    # Save state
    save_data = puzzle.save()
    print("Puzzle state saved")

    # Create new puzzle and load state
    new_puzzle = factory.create_random_puzzle(PuzzleDifficulty.EASY, seed=999)
    new_puzzle.load(save_data)

    print(f"Loaded hints used: {new_puzzle.get_state().hints_used}")
    print(f"Puzzle IDs match: {puzzle.puzzle_id == new_puzzle.puzzle_id}")

    print()


# Example 6: Puzzle Series with Progression
def example_puzzle_series():
    """Create a series of puzzles with difficulty progression."""
    print("=== Example 6: Puzzle Series ===\n")

    factory = PuzzleFactory()

    # Create linear progression
    puzzles = factory.create_puzzle_series(
        PuzzleType.PATTERN_RECOGNITION,
        count=5,
        progression="linear",
    )

    print(f"Created {len(puzzles)} puzzles with linear progression:")
    for i, puzzle in enumerate(puzzles):
        state = puzzle.get_state()
        print(
            f"  Puzzle {i + 1}: "
            f"{state.current_config.difficulty.name}, "
            f"Grid: {state.current_config.grid_size}"
        )

    print()


# Example 7: Complete Game Loop Integration
def example_game_loop_integration():
    """Demonstrate puzzle system in game loop."""
    print("=== Example 7: Game Loop Integration ===\n")

    manager = PuzzleManager()

    # Create puzzle
    puzzle_id = manager.create_puzzle(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.EASY,
        time_limit=60.0,
    )

    # Start puzzle
    manager.start_puzzle(puzzle_id)

    # Simulate game loop
    print("Simulating game loop...")
    total_time = 0.0
    frame_count = 0

    while frame_count < 10:  # Simulate 10 frames
        delta_time = 0.016  # 60 FPS
        total_time += delta_time

        # Update puzzles
        manager.update_puzzles(delta_time)

        # Get current puzzle
        puzzle = manager.get_current_puzzle()
        if puzzle:
            state = puzzle.get_state()
            if state.status == PuzzleStatus.IN_PROGRESS:
                print(
                    f"Frame {frame_count + 1}: "
                    f"Progress: {puzzle.get_progress() * 100:.1f}%, "
                    f"Time: {total_time:.3f}s"
                )

        frame_count += 1

    print()


# Example 8: Puzzle Completion and Results
def example_puzzle_completion():
    """Demonstrate puzzle completion and results."""
    print("=== Example 8: Puzzle Completion ===\n")

    factory = PuzzleFactory()
    puzzle = factory.create_random_puzzle(PuzzleDifficulty.TUTORIAL, seed=123)
    puzzle.start()

    from kaiju_guardians.gameplay.puzzles.types.pattern_recognition import (
        PatternRecognitionPuzzle,
    )

    if isinstance(puzzle, PatternRecognitionPuzzle):
        # Solve the puzzle
        print("Solving puzzle...")
        for i in range(puzzle.grid_height):
            for j in range(puzzle.grid_width):
                puzzle.player_grid[i][j] = puzzle.goal_pattern[i][j]

        # Validate
        is_solved = puzzle.validate()
        print(f"Puzzle solved: {is_solved}")

        # Get result
        if puzzle.is_completed():
            result = puzzle.get_result()
            if result:
                print(f"Time taken: {result.time_taken:.2f}s")
                print(f"Hints used: {result.hints_used}")
                print(f"Score: {result.score}")
                print(f"Perfect: {result.perfect_completion}")

    print()


# Example 9: Manager State Persistence
def example_manager_persistence():
    """Demonstrate manager state persistence."""
    print("=== Example 9: Manager Persistence ===\n")

    # Create manager with puzzles
    manager = PuzzleManager()
    puzzle_id1 = manager.create_puzzle(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.EASY,
    )
    puzzle_id2 = manager.create_puzzle(
        PuzzleType.LIGHT_REFRACTION,
        PuzzleDifficulty.MEDIUM,
    )
    manager.start_puzzle(puzzle_id1)

    print(f"Original active puzzles: {manager.get_active_puzzle_count()}")

    # Save manager state
    save_data = manager.save_state()
    print("Manager state saved")

    # Create new manager and restore
    new_manager = PuzzleManager()
    new_manager.load_state(save_data)

    print(f"Restored active puzzles: " f"{new_manager.get_active_puzzle_count()}")
    print(f"Current puzzle matches: " f"{new_manager.current_puzzle_id == puzzle_id1}")

    print()


# Example 10: Custom Puzzle Configuration
def example_custom_configuration():
    """Demonstrate custom puzzle configuration."""
    print("=== Example 10: Custom Configuration ===\n")

    factory = PuzzleFactory()

    # Create custom config
    config = factory.generate_config(
        PuzzleType.PATTERN_RECOGNITION,
        PuzzleDifficulty.HARD,
        grid_size=(8, 8),
        time_limit=180.0,
        max_hints=1,
        allow_reset=False,
        custom_params={
            "special_mode": True,
            "bonus_multiplier": 1.5,
        },
    )

    print(f"Difficulty: {config.difficulty.name}")
    print(f"Grid size: {config.grid_size}")
    print(f"Time limit: {config.time_limit}s")
    print(f"Max hints: {config.max_hints}")
    print(f"Allow reset: {config.allow_reset}")
    print(f"Custom params: {config.custom_params}")

    # Validate config
    is_valid = factory.validate_config(config)
    print(f"Configuration valid: {is_valid}")

    print()


def run_all_examples():
    """Run all examples."""
    example_basic_puzzle()
    example_puzzle_manager()
    example_pattern_recognition()
    example_light_refraction()
    example_save_load()
    example_puzzle_series()
    example_game_loop_integration()
    example_puzzle_completion()
    example_manager_persistence()
    example_custom_configuration()


if __name__ == "__main__":
    print("=" * 60)
    print("Kaiju Guardians - Puzzle System Examples")
    print("=" * 60)
    print()

    run_all_examples()

    print("=" * 60)
    print("All examples completed!")
    print("=" * 60)
