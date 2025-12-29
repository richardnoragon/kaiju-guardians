"""
Difficulty Accessibility System (Phase 3.3)

Provides flexible difficulty options for cognitive accessibility:
- Story Mode: Minimal challenge, focus on narrative
- Normal Mode: Balanced experience
- Challenge Mode: For experienced players
- Custom difficulty: Granular adjustments

Target Audience: Ages 8-15
Goal: Game completable by ages 8+ on Story Mode
"""

from kaiju_guardians.gameplay.difficulty.difficulty_manager import (
    CustomDifficultySettings,
    DifficultyCategory,
    DifficultyEvent,
    DifficultyLevel,
    DifficultyManager,
    DifficultyParameter,
    DifficultyPreset,
    DynamicDifficultyMode,
)

__all__ = [
    "DifficultyManager",
    "DifficultyLevel",
    "DifficultyPreset",
    "DifficultyParameter",
    "DifficultyCategory",
    "DifficultyEvent",
    "CustomDifficultySettings",
    "DynamicDifficultyMode",
]
