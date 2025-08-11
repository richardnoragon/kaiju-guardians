#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Events
Character system event classes for event system integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from .character_events import (
    CharacterMovedEvent,
    CharacterAbilityUsedEvent,
    CharacterHealthChangedEvent,
    CharacterEnergyChangedEvent,
    CharacterLevelUpEvent,
    CharacterStateChangedEvent,
    CharacterSynergyActivatedEvent,
    CharacterUpgradeActivatedEvent,
    CharacterTrapDeployedEvent,
    CharacterTrapDetonatedEvent,
    CharacterBeaconDetectedEvent,
)

__all__ = [
    "CharacterMovedEvent",
    "CharacterAbilityUsedEvent",
    "CharacterHealthChangedEvent",
    "CharacterEnergyChangedEvent",
    "CharacterLevelUpEvent",
    "CharacterStateChangedEvent",
    "CharacterSynergyActivatedEvent",
    "CharacterUpgradeActivatedEvent",
    "CharacterTrapDeployedEvent",
    "CharacterTrapDetonatedEvent",
    "CharacterBeaconDetectedEvent",
]
