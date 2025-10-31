"""Puzzle type implementations."""

from kaiju_guardians.gameplay.puzzles.types.jigsaw_puzzle import (
    JigsawPuzzle,
)
from kaiju_guardians.gameplay.puzzles.types.light_refraction import (
    LightRefractionPuzzle,
)
from kaiju_guardians.gameplay.puzzles.types.pattern_recognition import (
    PatternRecognitionPuzzle,
)
from kaiju_guardians.gameplay.puzzles.types.sliding_puzzle import (
    SlidingPuzzle,
)
from kaiju_guardians.gameplay.puzzles.types.sudoku_puzzle import (
    SudokuPuzzle,
)
from kaiju_guardians.gameplay.puzzles.types.word_search import (
    WordSearchPuzzle,
)

__all__ = [
    "PatternRecognitionPuzzle",
    "LightRefractionPuzzle",
    "SlidingPuzzle",
    "JigsawPuzzle",
    "WordSearchPuzzle",
    "SudokuPuzzle",
]
