#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Interfaces
Core interfaces for the character system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from .i_character import ICharacter
from .i_ability import IAbility, AbilityType, AbilityTarget
from .i_character_controller import ICharacterController
from .i_character_factory import ICharacterFactory

__all__ = [
    "ICharacter",
    "IAbility",
    "AbilityType",
    "AbilityTarget",
    "ICharacterController",
    "ICharacterFactory",
]
