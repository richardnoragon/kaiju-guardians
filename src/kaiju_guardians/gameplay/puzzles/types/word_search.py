"""Word Search Puzzle implementation.

Classic word search where players find hidden words in a grid of letters.
Words can be horizontal, vertical, diagonal, forwards, or backwards.
"""

import random
import string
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


class WordSearchPuzzle(IPuzzle):
    """Word search puzzle implementation.

    Players must find all hidden words in a grid of letters.
    Supports multiple word directions and difficulty scaling.
    """

    # Word directions: (row_delta, col_delta)
    DIRECTIONS = [
        (0, 1),  # Right
        (1, 0),  # Down
        (1, 1),  # Diagonal down-right
        (0, -1),  # Left
        (-1, 0),  # Up
        (-1, -1),  # Diagonal up-left
        (1, -1),  # Diagonal down-left
        (-1, 1),  # Diagonal up-right
    ]

    def __init__(self) -> None:
        """Initialize the word search puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.grid_width: int = 0
        self.grid_height: int = 0
        self.grid: List[List[str]] = []
        self.words: List[str] = []
        self.found_words: Set[str] = set()
        self.word_positions: Dict[str, Tuple[int, int, int, int]] = {}
        self.time_elapsed: float = 0.0
        self.perfect_completion: bool = True

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration."""
        self.config = config
        self.grid_width = config.grid_size[0]
        self.grid_height = config.grid_size[1]

        # Generate word list based on difficulty
        self._generate_word_list()

        # Create empty grid
        self.grid = [
            ["" for _ in range(self.grid_width)] for _ in range(self.grid_height)
        ]

        # Place words in grid
        self._place_words()

        # Fill empty spaces with random letters
        self._fill_empty_spaces()

        self.found_words = set()
        self.status = PuzzleStatus.ACTIVE

    def _generate_word_list(self) -> None:
        """Generate list of words to find based on difficulty."""
        # Theme-based word banks (can be customized)
        word_banks = {
            "kaiju": [
                "GODZILLA",
                "KONG",
                "TITAN",
                "ROAR",
                "ATOMIC",
                "MONSTER",
                "SUKO",
                "BEAST",
                "CITY",
                "POWER",
                "FIGHT",
                "DEFEND",
                "EARTH",
                "HERO",
                "LEGEND",
            ],
            "general": [
                "PUZZLE",
                "GAME",
                "LOGIC",
                "BRAIN",
                "SOLVE",
                "THINK",
                "SMART",
                "CLEVER",
                "MIND",
                "QUEST",
            ],
        }

        # Combine word banks
        all_words = word_banks["kaiju"] + word_banks["general"]

        # Determine number of words based on difficulty
        if self.config:
            complexity = self.config.custom_params.get("complexity", 0.5)
            grid_size = self.grid_width * self.grid_height
            max_words = int(5 + (grid_size / 10) * complexity)

            # Filter words that fit in grid
            valid_words = [
                w for w in all_words if len(w) <= min(self.grid_width, self.grid_height)
            ]

            # Select random words
            word_count = min(max_words, len(valid_words))
            self.words = random.sample(valid_words, word_count)
        else:
            self.words = all_words[:5]

    def _place_words(self) -> None:
        """Place words in the grid."""
        self.word_positions = {}

        # Determine allowed directions based on difficulty
        if self.config:
            if self.config.difficulty == PuzzleDifficulty.TUTORIAL:
                directions = [(0, 1), (1, 0)]  # Right, Down only
            elif self.config.difficulty == PuzzleDifficulty.EASY:
                directions = [(0, 1), (1, 0), (1, 1)]  # Add diagonal
            else:
                directions = self.DIRECTIONS  # All directions
        else:
            directions = [(0, 1), (1, 0)]

        for word in self.words:
            placed = False
            attempts = 0
            max_attempts = 100

            while not placed and attempts < max_attempts:
                # Random starting position
                row = random.randint(0, self.grid_height - 1)
                col = random.randint(0, self.grid_width - 1)

                # Random direction
                direction = random.choice(directions)

                # Try to place word
                if self._try_place_word(word, row, col, direction):
                    placed = True
                    # Store word position
                    dr, dc = direction
                    end_row = row + dr * (len(word) - 1)
                    end_col = col + dc * (len(word) - 1)
                    self.word_positions[word] = (row, col, end_row, end_col)

                attempts += 1

    def _try_place_word(
        self, word: str, row: int, col: int, direction: Tuple[int, int]
    ) -> bool:
        """Try to place a word at the specified position and direction.

        Returns:
            True if word was placed successfully
        """
        dr, dc = direction

        # Check if word fits in grid
        end_row = row + dr * (len(word) - 1)
        end_col = col + dc * (len(word) - 1)

        if not (0 <= end_row < self.grid_height and 0 <= end_col < self.grid_width):
            return False

        # Check if positions are empty or match word letters
        positions = []
        for i, letter in enumerate(word):
            curr_row = row + dr * i
            curr_col = col + dc * i

            current_letter = self.grid[curr_row][curr_col]
            if current_letter != "" and current_letter != letter:
                return False

            positions.append((curr_row, curr_col, letter))

        # Place word
        for curr_row, curr_col, letter in positions:
            self.grid[curr_row][curr_col] = letter

        return True

    def _fill_empty_spaces(self) -> None:
        """Fill empty grid spaces with random letters."""
        for i in range(self.grid_height):
            for j in range(self.grid_width):
                if self.grid[i][j] == "":
                    self.grid[i][j] = random.choice(string.ascii_uppercase)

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
        """Handle player interaction (selecting word).

        Args:
            position: Starting position of selection
            interaction_data: Must contain "end_position"

        Returns:
            True if interaction was valid
        """
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        end_position = interaction_data.get("end_position")
        if not end_position:
            return False

        # Extract word from selection
        word = self._extract_word(position, end_position)

        if word and word in self.words and word not in self.found_words:
            self.found_words.add(word)
            self.attempts += 1

            # Check if all words found
            if self.validate():
                self.status = PuzzleStatus.COMPLETED
                self.end_time = datetime.now()

            return True

        return False

    def _extract_word(
        self, start: Tuple[int, int], end: Tuple[int, int]
    ) -> Optional[str]:
        """Extract word from start to end positions.

        Returns:
            Word string or None if invalid selection
        """
        start_row, start_col = start
        end_row, end_col = end

        # Calculate direction
        dr = 0 if end_row == start_row else (1 if end_row > start_row else -1)
        dc = 0 if end_col == start_col else (1 if end_col > start_col else -1)

        # Must be in a valid direction
        if dr == 0 and dc == 0:
            return None

        # Extract letters
        word = ""
        row, col = start_row, start_col

        while True:
            if not (0 <= row < self.grid_height and 0 <= col < self.grid_width):
                break

            word += self.grid[row][col]

            if row == end_row and col == end_col:
                break

            row += dr
            col += dc

        return word if len(word) > 1 else None

    def validate(self) -> bool:
        """Validate the current puzzle state."""
        return len(self.found_words) == len(self.words)

    def get_hint(self) -> Optional[str]:
        """Get a hint for solving the puzzle."""
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        # Find an unfound word
        unfound = [w for w in self.words if w not in self.found_words]
        if not unfound:
            return "All words have been found!"

        word = random.choice(unfound)

        # Provide hint based on hint level
        if self.hints_used <= 2:
            return f"Look for the word: {word}"
        else:
            # More specific hint with position
            if word in self.word_positions:
                pos = self.word_positions[word]
                return f"Word '{word}' starts at row {pos[0]}, col {pos[1]}"
            return f"Look for the word: {word}"

    def reset(self) -> None:
        """Reset the puzzle to its initial state."""
        if self.config:
            self.initialize(self.config)
        self.start_time = None
        self.end_time = None
        self.hints_used = 0
        self.attempts = 0
        self.time_elapsed = 0.0
        self.perfect_completion = True
        self.found_words = set()
        self.status = PuzzleStatus.ACTIVE

    def get_state(self) -> PuzzleStateData:
        """Get the current puzzle state."""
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
        """Save the puzzle state."""
        return {
            "puzzle_id": self.puzzle_id,
            "grid": self.grid,
            "words": self.words,
            "found_words": list(self.found_words),
            "word_positions": {k: list(v) for k, v in self.word_positions.items()},
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
            "status": self.status.value,
            "perfect_completion": self.perfect_completion,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state from save data."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.grid = save_data.get("grid", [])
        self.words = save_data.get("words", [])
        self.found_words = set(save_data.get("found_words", []))

        word_pos_data = save_data.get("word_positions", {})
        self.word_positions = {k: tuple(v) for k, v in word_pos_data.items()}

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
        """Get puzzle completion progress."""
        if not self.words:
            return 0.0
        return len(self.found_words) / len(self.words)

    def is_completed(self) -> bool:
        """Check if puzzle is completed."""
        return self.status == PuzzleStatus.COMPLETED

    def get_result(self) -> Optional[PuzzleResult]:
        """Get the puzzle result if completed."""
        if not self.is_completed() or not self.start_time or not self.end_time:
            return None

        time_taken = (self.end_time - self.start_time).total_seconds()

        # Calculate score
        base_score = 1000
        word_bonus = len(self.words) * 50
        time_penalty = max(0, int(time_taken) - 120) * 5
        hint_penalty = self.hints_used * 50

        score = max(0, base_score + word_bonus - time_penalty - hint_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.attempts,
            score=score,
            perfect_completion=(self.perfect_completion and self.hints_used == 0),
        )
