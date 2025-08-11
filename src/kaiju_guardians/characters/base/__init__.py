#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Base Classes
Base classes and data structures for the character system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from .character_stats import CharacterStats, Position
from .base_character import BaseCharacter, CharacterState, MovementType

__all__ = [
    "CharacterStats",
    "Position",
    "BaseCharacter",
    "CharacterState",
    "MovementType",
]
