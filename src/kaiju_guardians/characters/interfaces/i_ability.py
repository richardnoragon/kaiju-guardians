#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Ability Interface
Core interface for character abilities.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import Dict, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass

if TYPE_CHECKING:
    from .i_character import ICharacter


class AbilityType(Enum):
    """Ability type enumeration with game-specific categories."""

    ACTIVE = auto()  # Manually activated abilities
    PASSIVE = auto()  # Always-active abilities
    ULTIMATE = auto()  # High-power, long-cooldown abilities
    SYNERGY = auto()  # Multi-character combination abilities
    ENVIRONMENTAL = auto()  # Environment-interaction abilities


class AbilityTarget(Enum):
    """Ability target type enumeration."""

    SELF = auto()  # Targets the caster
    ENEMY = auto()  # Targets enemies
    ALLY = auto()  # Targets allies
    AREA = auto()  # Area of effect
    POSITION = auto()  # Specific position
    DIRECTION = auto()  # Directional attack


@dataclass
class AbilityMetadata:
    """Comprehensive ability metadata container."""

    name: str
    display_name: str
    description: str
    ability_type: AbilityType
    target_type: AbilityTarget
    cooldown: float
    energy_cost: float
    range: float
    damage: float = 0.0
    healing: float = 0.0
    duration: float = 0.0
    area_radius: float = 0.0
    level_requirement: int = 1
    elemental_type: str = "neutral"
    animation_name: str = ""
    sound_effect: str = ""
    visual_effect: str = ""


class IAbility(ABC):
    """
    Core ability interface for all character abilities.

    Defines the contract for ability implementations including
    usage validation, effect application, cooldown management,
    and integration with the character and event systems.
    """

    @property
    @abstractmethod
    def metadata(self) -> AbilityMetadata:
        """
        Get ability metadata containing all configuration data.

        Returns:
            AbilityMetadata object with ability properties
        """
        pass

    @property
    @abstractmethod
    def is_ready(self) -> bool:
        """
        Check if ability is ready to use (not on cooldown).

        Returns:
            True if ability can be used immediately
        """
        pass

    @property
    @abstractmethod
    def cooldown_remaining(self) -> float:
        """
        Get remaining cooldown time in seconds.

        Returns:
            Seconds remaining until ability can be used again
        """
        pass

    @property
    @abstractmethod
    def is_active(self) -> bool:
        """
        Check if ability is currently active (for duration-based abilities).

        Returns:
            True if ability effect is currently active
        """
        pass

    @property
    @abstractmethod
    def upgrade_level(self) -> int:
        """
        Get current upgrade level of the ability.

        Returns:
            Current upgrade level (1-5)
        """
        pass

    @property
    @abstractmethod
    def usage_statistics(self) -> Dict[str, Any]:
        """
        Get ability usage statistics for performance tracking.

        Returns:
            Dictionary containing usage metrics and statistics
        """
        pass

    @abstractmethod
    def can_use(self, target: Optional[Any] = None) -> bool:
        """
        Check if ability can be used with comprehensive validation.

        Validates cooldown, energy cost, character state, target validity,
        and any custom conditions specific to the ability.

        Args:
            target: Optional target for the ability

        Returns:
            True if ability can be used successfully
        """
        pass

    @abstractmethod
    def use(self, target: Optional[Any] = None, **kwargs) -> bool:
        """
        Use the ability with comprehensive effect application.

        Applies all ability effects, triggers animations and sounds,
        manages cooldowns, and dispatches appropriate events.

        Args:
            target: Optional target for the ability
            **kwargs: Additional parameters for ability usage

        Returns:
            True if ability was used successfully
        """
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update ability state including cooldowns and active effects.

        Called every frame to update cooldown timers, active effect
        durations, and any other time-based ability state.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    @abstractmethod
    def upgrade(self, new_level: int) -> bool:
        """
        Upgrade ability to a new level with enhanced effects.

        Args:
            new_level: Target upgrade level (1-5)

        Returns:
            True if upgrade was successful
        """
        pass

    @abstractmethod
    def get_effect_description(self) -> str:
        """
        Get human-readable effect description with current stats.

        Returns:
            Formatted description string including current damage,
            healing, cooldown, and other relevant statistics
        """
        pass

    def get_scaled_damage(self, character: "ICharacter") -> float:
        """
        Get damage scaled by character level and ability upgrade level.

        Args:
            character: Character using the ability

        Returns:
            Scaled damage value
        """
        base_damage = self.metadata.damage
        if base_damage <= 0:
            return 0.0

        # Scale by character level (10% per level)
        character_scaling = 1.0 + (character.stats.level - 1) * 0.1

        # Scale by upgrade level (20% per upgrade level)
        upgrade_scaling = 1.0 + (self.upgrade_level - 1) * 0.2

        return base_damage * character_scaling * upgrade_scaling

    def get_scaled_healing(self, character: "ICharacter") -> float:
        """
        Get healing scaled by character level and ability upgrade level.

        Args:
            character: Character using the ability

        Returns:
            Scaled healing value
        """
        base_healing = self.metadata.healing
        if base_healing <= 0:
            return 0.0

        # Scale by character level (10% per level)
        character_scaling = 1.0 + (character.stats.level - 1) * 0.1

        # Scale by upgrade level (20% per upgrade level)
        upgrade_scaling = 1.0 + (self.upgrade_level - 1) * 0.2

        return base_healing * character_scaling * upgrade_scaling

    def get_effective_range(self, character: "ICharacter") -> float:
        """
        Get effective range considering character modifiers.

        Args:
            character: Character using the ability

        Returns:
            Effective ability range
        """
        base_range = self.metadata.range

        # Could be modified by character stats or equipment in the future
        return base_range

    def get_effective_cooldown(self, character: "ICharacter") -> float:
        """
        Get effective cooldown considering character modifiers.

        Args:
            character: Character using the ability

        Returns:
            Effective cooldown time in seconds
        """
        base_cooldown = self.metadata.cooldown

        # Reduce cooldown by upgrade level (10% per level)
        upgrade_reduction = 1.0 - (self.upgrade_level - 1) * 0.1

        return base_cooldown * max(0.1, upgrade_reduction)  # Minimum 10% cooldown
