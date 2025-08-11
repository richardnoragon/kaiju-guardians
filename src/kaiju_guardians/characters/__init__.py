#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character System
Main character system module with public API exports.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

# Core interfaces
from .interfaces.i_character import ICharacter
from .interfaces.i_ability import IAbility, AbilityType, AbilityTarget
from .interfaces.i_character_controller import ICharacterController
from .interfaces.i_character_factory import ICharacterFactory

# Base classes
from .base.base_character import BaseCharacter, CharacterState, MovementType
from .base.character_stats import CharacterStats, Position
from .abilities.base_ability import BaseAbility, AbilityMetadata

# Character implementations
from .implementations.godzilla import Godzilla
from .implementations.kong import Kong
from .implementations.suko import Suko

# Controllers
from .controllers.character_controller import CharacterController

# Factories
from .factories.character_factory import CharacterFactory

# Events
from .events.character_events import (
    CharacterMovedEvent,
    CharacterAbilityUsedEvent,
    CharacterHealthChangedEvent,
    CharacterEnergyChangedEvent,
    CharacterLevelUpEvent,
    CharacterStateChangedEvent,
    CharacterSynergyActivatedEvent,
    CharacterUpgradeActivatedEvent,
)

# Exceptions
from .exceptions.character_exceptions import (
    CharacterException,
    CharacterCreationException,
    AbilityException,
    InvalidCharacterStateException,
)

__all__ = [
    # Interfaces
    "ICharacter",
    "IAbility",
    "ICharacterController",
    "ICharacterFactory",
    # Enums
    "AbilityType",
    "AbilityTarget",
    "CharacterState",
    "MovementType",
    # Base classes
    "BaseCharacter",
    "BaseAbility",
    "CharacterStats",
    "Position",
    "AbilityMetadata",
    # Character implementations
    "Godzilla",
    "Kong",
    "Suko",
    # Controllers and factories
    "CharacterController",
    "CharacterFactory",
    # Events
    "CharacterMovedEvent",
    "CharacterAbilityUsedEvent",
    "CharacterHealthChangedEvent",
    "CharacterEnergyChangedEvent",
    "CharacterLevelUpEvent",
    "CharacterStateChangedEvent",
    "CharacterSynergyActivatedEvent",
    "CharacterUpgradeActivatedEvent",
    # Exceptions
    "CharacterException",
    "CharacterCreationException",
    "AbilityException",
    "InvalidCharacterStateException",
]

# Version information
__version__ = "1.0.0"
__author__ = "Kaiju Guardians Development Team"
