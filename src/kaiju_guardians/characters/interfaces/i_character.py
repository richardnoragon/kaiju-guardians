#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Interface
Core interface for all character implementations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import Dict, List, Optional, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .i_ability import IAbility
    from ..base.character_stats import CharacterStats, Position


class CharacterState(Enum):
    """Character state enumeration for state management."""

    IDLE = auto()
    MOVING = auto()
    ATTACKING = auto()
    USING_ABILITY = auto()
    STUNNED = auto()
    DEAD = auto()


class MovementType(Enum):
    """Movement type enumeration for different movement modes."""

    WALK = auto()
    RUN = auto()
    DASH = auto()
    TELEPORT = auto()
    CLIMB = auto()
    SWIM = auto()


class ICharacter(ABC):
    """
    Core character interface for all character implementations.

    Defines the contract for character behavior including state management,
    ability usage, movement, combat interactions, and system integration.
    All character implementations must provide these core capabilities.
    """

    # Core Properties
    @property
    @abstractmethod
    def character_id(self) -> str:
        """
        Get character unique identifier.

        Returns:
            Unique string identifier for this character instance
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Get character display name.

        Returns:
            Human-readable character name
        """
        pass

    @property
    @abstractmethod
    def character_type(self) -> str:
        """
        Get character type classification.

        Returns:
            Character type string (e.g., "kaiju", "human", "enhanced")
        """
        pass

    @property
    @abstractmethod
    def stats(self) -> "CharacterStats":
        """
        Get character statistics (read-only copy).

        Returns:
            CharacterStats object containing all character statistics
        """
        pass

    @property
    @abstractmethod
    def position(self) -> "Position":
        """
        Get current character position (read-only copy).

        Returns:
            Position object with current world coordinates
        """
        pass

    @property
    @abstractmethod
    def state(self) -> CharacterState:
        """
        Get current character state.

        Returns:
            Current CharacterState enum value
        """
        pass

    @property
    @abstractmethod
    def is_alive(self) -> bool:
        """
        Check if character is alive and can perform actions.

        Returns:
            True if character has health > 0 and is not in DEAD state
        """
        pass

    @property
    @abstractmethod
    def abilities(self) -> Dict[str, "IAbility"]:
        """
        Get character abilities (read-only copy).

        Returns:
            Dictionary mapping ability names to IAbility instances
        """
        pass

    @property
    @abstractmethod
    def health_percentage(self) -> float:
        """
        Get health as percentage (0.0 to 1.0).

        Returns:
            Current health divided by maximum health
        """
        pass

    @property
    @abstractmethod
    def energy_percentage(self) -> float:
        """
        Get energy as percentage (0.0 to 1.0).

        Returns:
            Current energy divided by maximum energy
        """
        pass

    # Core Methods
    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update character state including regeneration, abilities, and effects.

        Called every frame to update character systems including health/energy
        regeneration, ability cooldowns, active effects, and state transitions.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    @abstractmethod
    def use_ability(
        self, ability_name: str, target: Optional[Any] = None, **kwargs
    ) -> bool:
        """
        Use a character ability with comprehensive validation and handling.

        Validates ability availability, energy cost, cooldown status, and
        target validity before applying effects and triggering events.

        Args:
            ability_name: Name of the ability to use
            target: Optional target for the ability
            **kwargs: Additional parameters for ability usage

        Returns:
            True if ability was used successfully
        """
        pass

    @abstractmethod
    def take_damage(
        self, amount: float, damage_type: str = "physical", source: Optional[str] = None
    ) -> float:
        """
        Take damage with defense calculation and event handling.

        Applies damage after calculating defense reduction and resistance,
        updates health, checks for death, and dispatches appropriate events.

        Args:
            amount: Base damage amount
            damage_type: Type of damage (physical, elemental, etc.)
            source: Optional source of damage for tracking

        Returns:
            Actual damage dealt after all reductions
        """
        pass

    @abstractmethod
    def heal(self, amount: float, source: Optional[str] = None) -> float:
        """
        Heal character with event handling.

        Restores health up to maximum value and dispatches healing events.

        Args:
            amount: Healing amount
            source: Optional source of healing for tracking

        Returns:
            Actual healing done (may be less than amount if near max health)
        """
        pass

    @abstractmethod
    def move_to(
        self,
        target_position: "Position",
        movement_type: MovementType = MovementType.WALK,
    ) -> bool:
        """
        Move character to target position with physics integration.

        Initiates movement to the target position using the specified
        movement type, integrating with physics and collision systems.

        Args:
            target_position: Target position to move to
            movement_type: Type of movement to use

        Returns:
            True if movement was initiated successfully
        """
        pass

    @abstractmethod
    def add_experience(self, amount: int) -> bool:
        """
        Add experience points and check for level progression.

        Adds experience points, checks for level up conditions,
        applies level up bonuses, and dispatches progression events.

        Args:
            amount: Experience points to add

        Returns:
            True if character leveled up as a result
        """
        pass

    # Character-Specific Abstract Methods
    @abstractmethod
    def get_signature_abilities(self) -> List[str]:
        """
        Get list of signature ability names for this character.

        Returns:
            List of ability names that define this character's playstyle
        """
        pass

    @abstractmethod
    def get_elemental_affinity(self) -> str:
        """
        Get character's elemental affinity for synergy calculations.

        Returns:
            Elemental affinity string (e.g., "radiation", "thunder", "heat")
        """
        pass

    @abstractmethod
    def get_combat_style(self) -> str:
        """
        Get character's combat style classification.

        Returns:
            Combat style string (e.g., "area_control", "melee_brawler")
        """
        pass

    @abstractmethod
    def calculate_synergy_bonus(self, other_characters: List["ICharacter"]) -> float:
        """
        Calculate synergy bonus with other characters in the team.

        Analyzes team composition and calculates multiplicative bonuses
        based on character combinations and elemental affinities.

        Args:
            other_characters: List of other characters in the team

        Returns:
            Synergy bonus multiplier (1.0 = no bonus, 1.25 = 25% bonus)
        """
        pass

    # Utility Methods (with default implementations)
    def has_ability(self, ability_name: str) -> bool:
        """
        Check if character has a specific ability.

        Args:
            ability_name: Name of the ability to check

        Returns:
            True if character has the ability
        """
        return ability_name in self.abilities

    def get_ability(self, ability_name: str) -> Optional["IAbility"]:
        """
        Get a specific ability by name.

        Args:
            ability_name: Name of the ability to retrieve

        Returns:
            IAbility instance or None if not found
        """
        return self.abilities.get(ability_name)

    def is_ability_ready(self, ability_name: str) -> bool:
        """
        Check if a specific ability is ready to use.

        Args:
            ability_name: Name of the ability to check

        Returns:
            True if ability exists and is ready to use
        """
        ability = self.get_ability(ability_name)
        return ability is not None and ability.is_ready

    def get_available_abilities(self) -> List[str]:
        """
        Get list of abilities that are currently ready to use.

        Returns:
            List of ability names that can be used immediately
        """
        return [
            name
            for name, ability in self.abilities.items()
            if ability.is_ready and ability.can_use()
        ]

    def is_in_state(self, *states: CharacterState) -> bool:
        """
        Check if character is in any of the specified states.

        Args:
            *states: Variable number of CharacterState values to check

        Returns:
            True if character is in any of the specified states
        """
        return self.state in states

    def can_act(self) -> bool:
        """
        Check if character can perform actions (not stunned or dead).

        Returns:
            True if character can perform actions
        """
        return self.is_alive and not self.is_in_state(
            CharacterState.STUNNED, CharacterState.DEAD
        )

    def get_distance_to(self, target: "ICharacter") -> float:
        """
        Get distance to another character.

        Args:
            target: Target character to measure distance to

        Returns:
            Distance in world units
        """
        return self.position.distance_to(target.position)

    def is_within_range(self, target: "ICharacter", range_limit: float) -> bool:
        """
        Check if target character is within specified range.

        Args:
            target: Target character to check
            range_limit: Maximum allowed distance

        Returns:
            True if target is within range
        """
        return self.get_distance_to(target) <= range_limit
