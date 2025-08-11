#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Game Systems DI Module
Game system specialized dependency injection containers.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

# Base game system container
from .game_system_container import (
    GameSystemContainer,
    IGameSystemComponent,
    GameSystemComponentBase,
)

# Specialized game system containers
from .character_container import (
    CharacterContainer,
    ICharacterFactory,
    IAbilitySystem,
    ICharacterManager,
)

from .puzzle_container import (
    PuzzleContainer,
    PuzzleDifficulty,
    IPuzzleFactory,
    IPuzzleSolver,
    IHintSystem,
    IProgressTracker,
)

from .combat_container import (
    CombatContainer,
    CombatPhase,
    ICombatManager,
    IDamageCalculator,
    IEffectSystem,
    ITurnManager,
)

__all__ = [
    # Base classes
    "GameSystemContainer",
    "IGameSystemComponent",
    "GameSystemComponentBase",
    # Character system
    "CharacterContainer",
    "ICharacterFactory",
    "IAbilitySystem",
    "ICharacterManager",
    # Puzzle system
    "PuzzleContainer",
    "PuzzleDifficulty",
    "IPuzzleFactory",
    "IPuzzleSolver",
    "IHintSystem",
    "IProgressTracker",
    # Combat system
    "CombatContainer",
    "CombatPhase",
    "ICombatManager",
    "IDamageCalculator",
    "IEffectSystem",
    "ITurnManager",
]
