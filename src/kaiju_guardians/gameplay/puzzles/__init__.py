"""Puzzle system for Kaiju Guardians.

This module implements the comprehensive puzzle system including factories,
puzzle types, elements, and puzzle management.
"""

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    IPuzzleElement,
    IPuzzleFactory,
    IPuzzleHintSystem,
    IPuzzleValidator,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)

__all__ = [
    "IPuzzle",
    "IPuzzleElement",
    "IPuzzleFactory",
    "IPuzzleValidator",
    "IPuzzleHintSystem",
    "PuzzleType",
    "PuzzleStatus",
    "PuzzleStateData",
    "PuzzleDifficulty",
    "PuzzleConfig",
    "PuzzleResult",
]
