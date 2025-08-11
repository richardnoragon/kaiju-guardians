#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Factory System
Comprehensive character factory system with all components.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

# Core interfaces
from .interfaces import (
    IKaijuFactory,
    IAbilityFactory,
    IProgressionFactory,
    ISynergyFactory,
    ICharacterBuilder,
    IAbilityComposer,
    IStatCalculator,
    IEquipmentManager,
    CharacterType,
    AbilityTier,
    CharacterTemplate,
    AbilityTemplate,
    ProgressionTemplate,
)

# Factory implementations
from .kaiju_factory import KaijuFactory
from .ability_factory import AbilityFactory
from .progression_factory import ProgressionFactory
from .synergy_factory import SynergyFactory
from .character_builder import CharacterBuilder
from .ability_composer import AbilityComposer
from .stat_calculator import StatCalculator
from .equipment_manager import EquipmentManager

__all__ = [
    # Interfaces
    "IKaijuFactory",
    "IAbilityFactory",
    "IProgressionFactory",
    "ISynergyFactory",
    "ICharacterBuilder",
    "IAbilityComposer",
    "IStatCalculator",
    "IEquipmentManager",
    # Enums and data classes
    "CharacterType",
    "AbilityTier",
    "CharacterTemplate",
    "AbilityTemplate",
    "ProgressionTemplate",
    # Factory implementations
    "KaijuFactory",
    "AbilityFactory",
    "ProgressionFactory",
    "SynergyFactory",
    "CharacterBuilder",
    "AbilityComposer",
    "StatCalculator",
    "EquipmentManager",
]

# Version information
__version__ = "1.0.0"
__author__ = "Kaiju Guardians Development Team"
