"""Jigsaw Puzzle implementation.

Classic jigsaw puzzle where players arrange pieces to form a complete image.
Supports rotation, irregular pieces, and difficulty scaling.
"""

import random
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)


class JigsawPiece:
    """Represents a single jigsaw puzzle piece."""

    def __init__(self, piece_id: int, goal_pos: Tuple[int, int]):
        """Initialize a jigsaw piece.

        Args:
            piece_id: Unique identifier for the piece
            goal_pos: Goal position (row, col) in the grid
        """
        self.piece_id = piece_id
        self.goal_pos = goal_pos
        self.current_pos: Optional[Tuple[int, int]] = None
        self.rotation: int = 0  # 0, 90, 180, 270 degrees
        self.is_placed: bool = False
        self.locked: bool = False


class JigsawPuzzle(IPuzzle):
    """Jigsaw puzzle implementation.

    Players must arrange puzzle pieces to match a reference image.
    Supports rotation, snap-to-grid, and edge detection.
    """

    def __init__(self) -> None:
        """Initialize the jigsaw puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.grid_width: int = 0
        self.grid_height: int = 0
        self.pieces: List[JigsawPiece] = []
        self.board: List[List[Optional[int]]] = []  # piece_id at each position
        self.time_elapsed: float = 0.0
        self.perfect_completion: bool = True
        self.allow_rotation: bool = True
        self.snap_threshold: float = 0.3

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration."""
        self.config = config
        self.grid_width = config.grid_size[0]
        self.grid_height = config.grid_size[1]

        # Determine if rotation is enabled based on difficulty
        if config.difficulty in [PuzzleDifficulty.TUTORIAL, PuzzleDifficulty.EASY]:
            self.allow_rotation = False
        else:
            self.allow_rotation = config.custom_params.get("allow_rotation", True)

        # Create pieces
        self._create_pieces()

        # Initialize empty board
        self.board = [
            [None for _ in range(self.grid_width)] for _ in range(self.grid_height)
        ]

        # Shuffle pieces
        self._shuffle_pieces()

        self.status = PuzzleStatus.ACTIVE

    def _create_pieces(self) -> None:
        """Create all puzzle pieces."""
        self.pieces = []
        piece_id = 0

        for i in range(self.grid_height):
            for j in range(self.grid_width):
                piece = JigsawPiece(piece_id, (i, j))

                # For tutorial, place some pieces correctly
                if self.config and self.config.difficulty == PuzzleDifficulty.TUTORIAL:
                    if random.random() < 0.3:  # 30% pre-placed
                        piece.current_pos = (i, j)
                        piece.is_placed = True
                        piece.locked = True
                        self.board[i][j] = piece_id

                self.pieces.append(piece)
                piece_id += 1

    def _shuffle_pieces(self) -> None:
        """Shuffle pieces that aren't locked."""
        available_pieces = [p for p in self.pieces if not p.locked]

        # Randomize rotation for non-tutorial
        if self.allow_rotation and self.config:
            if self.config.difficulty not in [
                PuzzleDifficulty.TUTORIAL,
                PuzzleDifficulty.EASY,
            ]:
                for piece in available_pieces:
                    piece.rotation = random.choice([0, 90, 180, 270])

        # Shuffle order for visual presentation
        random.shuffle(available_pieces)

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
        """Handle player interaction with the puzzle.

        Args:
            position: Grid position to place piece
            interaction_data: Must contain "piece_id" and optionally "rotation"

        Returns:
            True if interaction was valid
        """
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        piece_id = interaction_data.get("piece_id")
        if piece_id is None or piece_id < 0 or piece_id >= len(self.pieces):
            return False

        piece = self.pieces[piece_id]

        # Check if piece is locked
        if piece.locked:
            return False

        # Handle rotation if specified
        if "rotation" in interaction_data and self.allow_rotation:
            piece.rotation = interaction_data["rotation"] % 360

        # Attempt to place piece
        success = self._place_piece(piece, position)

        if success:
            self.attempts += 1

            # Check if puzzle is solved
            if self.validate():
                self.status = PuzzleStatus.COMPLETED
                self.end_time = datetime.now()

        return success

    def _place_piece(self, piece: JigsawPiece, position: Tuple[int, int]) -> bool:
        """Place a piece at the specified position.

        Args:
            piece: Piece to place
            position: Target position

        Returns:
            True if placement was successful
        """
        row, col = position

        # Check bounds
        if not (0 <= row < self.grid_height and 0 <= col < self.grid_width):
            return False

        # Remove piece from current position if placed
        if piece.is_placed and piece.current_pos:
            old_row, old_col = piece.current_pos
            self.board[old_row][old_col] = None

        # Check if target position is occupied
        if self.board[row][col] is not None:
            # Swap pieces
            other_piece_id = self.board[row][col]
            if other_piece_id is not None:
                other_piece = self.pieces[other_piece_id]
                if not other_piece.locked:
                    other_piece.current_pos = None
                    other_piece.is_placed = False
                else:
                    return False  # Can't swap with locked piece

        # Place piece
        piece.current_pos = (row, col)
        piece.is_placed = True
        self.board[row][col] = piece.piece_id

        # Check if piece is in correct position and rotation
        if piece.current_pos == piece.goal_pos and piece.rotation == 0:
            piece.locked = True  # Lock correctly placed pieces

        return True

    def validate(self) -> bool:
        """Validate the current puzzle state.

        Returns:
            True if puzzle is correctly solved
        """
        for piece in self.pieces:
            if not piece.is_placed:
                return False
            if piece.current_pos != piece.goal_pos:
                return False
            if self.allow_rotation and piece.rotation != 0:
                return False
        return True

    def get_hint(self) -> Optional[str]:
        """Get a hint for solving the puzzle.

        Returns:
            Hint text or None if no hints available
        """
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        # Find a misplaced piece
        for piece in self.pieces:
            if piece.locked:
                continue

            if not piece.is_placed or piece.current_pos != piece.goal_pos:
                goal_row, goal_col = piece.goal_pos
                if piece.is_placed:
                    curr_row, curr_col = piece.current_pos
                    return f"Piece {piece.piece_id} at ({curr_row}, {curr_col}) belongs at ({goal_row}, {goal_col})"
                else:
                    return f"Piece {piece.piece_id} belongs at position ({goal_row}, {goal_col})"

        # Check rotation
        if self.allow_rotation:
            for piece in self.pieces:
                if piece.rotation != 0:
                    return f"Piece {piece.piece_id} needs to be rotated to 0 degrees"

        return "All pieces are correctly placed!"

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
        pieces_data = []
        for piece in self.pieces:
            pieces_data.append(
                {
                    "piece_id": piece.piece_id,
                    "goal_pos": piece.goal_pos,
                    "current_pos": piece.current_pos,
                    "rotation": piece.rotation,
                    "is_placed": piece.is_placed,
                    "locked": piece.locked,
                }
            )

        return {
            "puzzle_id": self.puzzle_id,
            "pieces": pieces_data,
            "board": self.board,
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
            "status": self.status.value,
            "perfect_completion": self.perfect_completion,
            "allow_rotation": self.allow_rotation,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state from save data."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.board = save_data.get("board", [])
        self.time_elapsed = save_data.get("time_elapsed", 0.0)
        self.hints_used = save_data.get("hints_used", 0)
        self.attempts = save_data.get("attempts", 0)
        self.perfect_completion = save_data.get("perfect_completion", True)
        self.allow_rotation = save_data.get("allow_rotation", True)

        # Reconstruct pieces
        self.pieces = []
        for piece_data in save_data.get("pieces", []):
            piece = JigsawPiece(piece_data["piece_id"], tuple(piece_data["goal_pos"]))
            piece.current_pos = (
                tuple(piece_data["current_pos"]) if piece_data["current_pos"] else None
            )
            piece.rotation = piece_data["rotation"]
            piece.is_placed = piece_data["is_placed"]
            piece.locked = piece_data["locked"]
            self.pieces.append(piece)

        status_val = save_data.get("status")
        if isinstance(status_val, int):
            self.status = PuzzleStatus(status_val)
        else:
            self.status = PuzzleStatus.ACTIVE

    def get_progress(self) -> float:
        """Get puzzle completion progress."""
        if not self.pieces:
            return 0.0

        correct_pieces = sum(
            1
            for piece in self.pieces
            if piece.is_placed
            and piece.current_pos == piece.goal_pos
            and piece.rotation == 0
        )

        return correct_pieces / len(self.pieces)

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
        pieces_count = len(self.pieces)
        time_penalty = max(0, int(time_taken) - (pieces_count * 2)) * 3
        hint_penalty = self.hints_used * 50

        score = max(0, base_score - time_penalty - hint_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.attempts,
            score=score,
            perfect_completion=self.perfect_completion and self.hints_used == 0,
        )
