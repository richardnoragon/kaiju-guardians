#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Events
Character-specific event classes for event system integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from abc import ABC


@dataclass
class BaseEvent(ABC):
    """Base class for all events in the system."""

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Post-initialization hook for event validation."""
        self.validate()

    def validate(self) -> None:
        """Validate event data. Override in subclasses."""
        pass


@dataclass
class GameEvent(BaseEvent):
    """Base class for game-specific events."""

    game_session_id: Optional[str] = None
    player_id: Optional[str] = None
    zone_id: Optional[str] = None


@dataclass
class CharacterMovedEvent(GameEvent):
    """Character movement event with physics integration."""

    character_id: str = ""
    old_position: Tuple[float, float] = (0.0, 0.0)
    new_position: Tuple[float, float] = (0.0, 0.0)
    movement_type: str = "walk"
    movement_speed: float = 0.0
    facing_direction: float = 0.0

    def validate(self) -> None:
        """Validate movement event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for movement event")
        if len(self.old_position) != 2 or len(self.new_position) != 2:
            raise ValueError("Positions must be 2-tuples (x, y)")


@dataclass
class CharacterAbilityUsedEvent(GameEvent):
    """Character ability usage event with detailed tracking."""

    character_id: str = ""
    ability_id: str = ""
    ability_type: str = ""
    target_position: Optional[Tuple[float, float]] = None
    target_character_id: Optional[str] = None
    ability_power: float = 1.0
    energy_consumed: float = 0.0
    cooldown_applied: float = 0.0
    success: bool = True

    def validate(self) -> None:
        """Validate ability usage event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for ability event")
        if not self.ability_id:
            raise ValueError("Ability ID is required for ability event")
        if self.ability_power < 0:
            raise ValueError("Ability power cannot be negative")
        if self.energy_consumed < 0:
            raise ValueError("Energy consumed cannot be negative")


@dataclass
class CharacterHealthChangedEvent(GameEvent):
    """Character health change event with source tracking."""

    character_id: str = ""
    old_health: float = 0.0
    new_health: float = 0.0
    max_health: float = 100.0
    change_amount: float = 0.0
    damage_source: Optional[str] = None
    healing_source: Optional[str] = None
    damage_type: str = "physical"

    def validate(self) -> None:
        """Validate health change event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for health event")
        if self.old_health < 0 or self.new_health < 0:
            raise ValueError("Health values cannot be negative")
        if self.max_health <= 0:
            raise ValueError("Max health must be positive")
        if self.new_health > self.max_health:
            raise ValueError("New health cannot exceed max health")


@dataclass
class CharacterEnergyChangedEvent(GameEvent):
    """Character energy change event."""

    character_id: str = ""
    old_energy: float = 0.0
    new_energy: float = 0.0
    max_energy: float = 100.0
    change_amount: float = 0.0
    change_source: str = "unknown"

    def validate(self) -> None:
        """Validate energy change event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for energy event")
        if self.old_energy < 0 or self.new_energy < 0:
            raise ValueError("Energy values cannot be negative")
        if self.max_energy <= 0:
            raise ValueError("Max energy must be positive")
        if self.new_energy > self.max_energy:
            raise ValueError("New energy cannot exceed max energy")


@dataclass
class CharacterLevelUpEvent(GameEvent):
    """Character level progression event with detailed bonuses."""

    character_id: str = ""
    old_level: int = 1
    new_level: int = 1
    experience_gained: int = 0
    total_experience: int = 0
    stat_bonuses: Dict[str, float] = field(default_factory=dict)
    new_abilities: List[str] = field(default_factory=list)
    unlocked_features: List[str] = field(default_factory=list)

    def validate(self) -> None:
        """Validate level up event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for level up event")
        if self.old_level < 1 or self.new_level < 1:
            raise ValueError("Character levels must be at least 1")
        if self.new_level <= self.old_level:
            raise ValueError("New level must be higher than old level")
        if self.experience_gained < 0:
            raise ValueError("Experience gained cannot be negative")


@dataclass
class CharacterStateChangedEvent(GameEvent):
    """Character state transition event."""

    character_id: str = ""
    old_state: str = ""
    new_state: str = ""
    state_duration: float = 0.0
    trigger_reason: str = "unknown"

    def validate(self) -> None:
        """Validate state change event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for state event")
        if not self.old_state or not self.new_state:
            raise ValueError("Both old and new states are required")
        if self.state_duration < 0:
            raise ValueError("State duration cannot be negative")


@dataclass
class CharacterSynergyActivatedEvent(GameEvent):
    """Character synergy activation event."""

    primary_character_id: str = ""
    synergy_name: str = ""
    synergy_type: str = ""
    bonus_multiplier: float = 1.0
    synergy_partners: List[str] = field(default_factory=list)
    duration: float = 0.0
    effects: List[str] = field(default_factory=list)

    def validate(self) -> None:
        """Validate synergy activation event data."""
        if not self.primary_character_id:
            raise ValueError("Primary character ID is required")
        if not self.synergy_partners:
            raise ValueError("Synergy partners list cannot be empty")
        if not self.synergy_name:
            raise ValueError("Synergy name is required")
        if self.bonus_multiplier < 0:
            raise ValueError("Bonus multiplier cannot be negative")
        if self.duration < 0:
            raise ValueError("Duration cannot be negative")


@dataclass
class CharacterUpgradeActivatedEvent(GameEvent):
    """Character upgrade activation event."""

    character_id: str = ""
    upgrade_name: str = ""
    upgrade_type: str = "passive"
    upgrade_level: int = 1
    upgrade_effects: List[str] = field(default_factory=list)
    stat_changes: Dict[str, float] = field(default_factory=dict)

    def validate(self) -> None:
        """Validate upgrade activation event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for upgrade event")
        if not self.upgrade_name:
            raise ValueError("Upgrade name is required")
        if self.upgrade_level < 1:
            raise ValueError("Upgrade level must be at least 1")


@dataclass
class CharacterTrapDeployedEvent(GameEvent):
    """Character trap deployment event (Suko-specific)."""

    character_id: str = ""
    trap_id: str = ""
    trap_type: str = ""
    position: Tuple[float, float] = (0.0, 0.0)
    active_traps: int = 0
    max_traps: int = 1

    def validate(self) -> None:
        """Validate trap deployment event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for trap event")
        if not self.trap_id:
            raise ValueError("Trap ID is required")
        if not self.trap_type:
            raise ValueError("Trap type is required")
        if len(self.position) != 2:
            raise ValueError("Position must be a 2-tuple (x, y)")
        if self.active_traps < 0 or self.max_traps < 0:
            raise ValueError("Trap counts cannot be negative")
        if self.active_traps > self.max_traps:
            raise ValueError("Active traps cannot exceed max traps")


@dataclass
class CharacterTrapDetonatedEvent(GameEvent):
    """Character trap detonation event (Suko-specific)."""

    character_id: str = ""
    trap_id: str = ""
    damage_amount: float = 0.0
    remaining_traps: int = 0
    affected_targets: List[str] = field(default_factory=list)

    def validate(self) -> None:
        """Validate trap detonation event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for trap event")
        if not self.trap_id:
            raise ValueError("Trap ID is required")
        if self.damage_amount < 0:
            raise ValueError("Damage amount cannot be negative")
        if self.remaining_traps < 0:
            raise ValueError("Remaining traps cannot be negative")


@dataclass
class CharacterBeaconDetectedEvent(GameEvent):
    """Character beacon detection event (Kong-specific)."""

    character_id: str = ""
    beacon_id: str = ""
    beacon_type: str = "elemental"
    distance: float = 0.0
    total_beacons: int = 1
    strength_bonus: float = 0.0

    def validate(self) -> None:
        """Validate beacon detection event data."""
        if not self.character_id:
            raise ValueError("Character ID is required for beacon event")
        if not self.beacon_id:
            raise ValueError("Beacon ID is required")
        if self.distance < 0:
            raise ValueError("Distance cannot be negative")
        if self.total_beacons < 1:
            raise ValueError("Total beacons must be at least 1")
        if self.strength_bonus < 0:
            raise ValueError("Strength bonus cannot be negative")


# Event utility functions
def create_character_moved_event(
    character_id: str,
    old_pos: Tuple[float, float],
    new_pos: Tuple[float, float],
    movement_type: str = "walk",
    **kwargs,
) -> CharacterMovedEvent:
    """
    Utility function to create character moved event.

    Args:
        character_id: Character identifier
        old_pos: Previous position
        new_pos: New position
        movement_type: Type of movement
        **kwargs: Additional event parameters

    Returns:
        CharacterMovedEvent instance
    """
    return CharacterMovedEvent(
        character_id=character_id,
        old_position=old_pos,
        new_position=new_pos,
        movement_type=movement_type,
        **kwargs,
    )


def create_ability_used_event(
    character_id: str,
    ability_id: str,
    ability_type: str,
    success: bool = True,
    **kwargs,
) -> CharacterAbilityUsedEvent:
    """
    Utility function to create ability used event.

    Args:
        character_id: Character identifier
        ability_id: Ability identifier
        ability_type: Type of ability
        success: Whether ability use was successful
        **kwargs: Additional event parameters

    Returns:
        CharacterAbilityUsedEvent instance
    """
    return CharacterAbilityUsedEvent(
        character_id=character_id,
        ability_id=ability_id,
        ability_type=ability_type,
        success=success,
        **kwargs,
    )


def create_health_changed_event(
    character_id: str, old_health: float, new_health: float, max_health: float, **kwargs
) -> CharacterHealthChangedEvent:
    """
    Utility function to create health changed event.

    Args:
        character_id: Character identifier
        old_health: Previous health value
        new_health: New health value
        max_health: Maximum health value
        **kwargs: Additional event parameters

    Returns:
        CharacterHealthChangedEvent instance
    """
    change_amount = new_health - old_health
    return CharacterHealthChangedEvent(
        character_id=character_id,
        old_health=old_health,
        new_health=new_health,
        max_health=max_health,
        change_amount=change_amount,
        **kwargs,
    )
