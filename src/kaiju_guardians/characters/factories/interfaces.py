#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Factory Interfaces
Core interfaces for the comprehensive Character Factory System.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass
from enum import Enum, auto

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ..interfaces.i_ability import IAbility
    from ..base.character_stats import CharacterStats, Position


class CharacterType(Enum):
    """Character type enumeration."""

    GODZILLA = "godzilla"
    KONG = "kong"
    SUKO = "suko"


class AbilityTier(Enum):
    """Ability tier classification."""

    BASIC = auto()
    ADVANCED = auto()
    SIGNATURE = auto()
    ULTIMATE = auto()


@dataclass
class CharacterTemplate:
    """Character creation template."""

    character_type: CharacterType
    base_stats: "CharacterStats"
    default_abilities: List[str]
    elemental_affinity: str
    combat_style: str
    size_category: str
    movement_types: List[str]
    synergy_tags: List[str]


@dataclass
class AbilityTemplate:
    """Ability creation template."""

    ability_id: str
    name: str
    description: str
    tier: AbilityTier
    character_types: List[CharacterType]
    base_damage: float
    base_healing: float
    base_cooldown: float
    base_energy_cost: float
    base_range: float
    scaling_factors: Dict[str, float]


@dataclass
class ProgressionTemplate:
    """Character progression template."""

    character_type: CharacterType
    level_bonuses: Dict[int, Dict[str, float]]
    ability_unlocks: Dict[int, List[str]]
    synergy_unlocks: Dict[int, List[str]]
    experience_curve: List[int]


class IKaijuFactory(ABC):
    """
    Interface for Kaiju character creation with specialized methods.

    Provides type-safe creation methods for each Kaiju character type
    with comprehensive configuration and validation.
    """

    @abstractmethod
    def create_godzilla(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional["CharacterStats"] = None,
        **kwargs,
    ) -> "ICharacter":
        """Create Godzilla with specific configuration."""
        pass

    @abstractmethod
    def create_kong(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional["CharacterStats"] = None,
        **kwargs,
    ) -> "ICharacter":
        """Create Kong with specific configuration."""
        pass

    @abstractmethod
    def create_suko(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
        custom_stats: Optional["CharacterStats"] = None,
        **kwargs,
    ) -> "ICharacter":
        """Create Suko with specific configuration."""
        pass

    @abstractmethod
    def get_character_template(
        self, character_type: CharacterType
    ) -> CharacterTemplate:
        """Get character template for specified type."""
        pass

    @abstractmethod
    def register_character_template(
        self, character_type: CharacterType, template: CharacterTemplate
    ) -> None:
        """Register a new character template."""
        pass


class IAbilityFactory(ABC):
    """
    Interface for ability creation and management.

    Handles creation of abilities with proper scaling, validation,
    and integration with character systems.
    """

    @abstractmethod
    def create_ability(
        self,
        ability_id: str,
        owner: "ICharacter",
        level: int = 1,
        custom_scaling: Optional[Dict[str, float]] = None,
        **kwargs,
    ) -> "IAbility":
        """Create an ability instance for a character."""
        pass

    @abstractmethod
    def get_abilities_for_character(
        self, character_type: CharacterType, level: int = 1
    ) -> List[str]:
        """Get available abilities for character type at specified level."""
        pass

    @abstractmethod
    def get_ability_template(self, ability_id: str) -> AbilityTemplate:
        """Get ability template by ID."""
        pass

    @abstractmethod
    def register_ability_template(
        self, ability_id: str, template: AbilityTemplate
    ) -> None:
        """Register a new ability template."""
        pass

    @abstractmethod
    def validate_ability_for_character(
        self, ability_id: str, character_type: CharacterType
    ) -> bool:
        """Validate if ability can be used by character type."""
        pass


class IProgressionFactory(ABC):
    """
    Interface for character progression management.

    Handles level-based progression, stat scaling, ability unlocks,
    and experience management.
    """

    @abstractmethod
    def create_progression_data(
        self, character_type: CharacterType, level: int = 1
    ) -> Dict[str, Any]:
        """Create progression data for character at specified level."""
        pass

    @abstractmethod
    def calculate_level_stats(
        self,
        character_type: CharacterType,
        base_stats: "CharacterStats",
        level: int,
    ) -> "CharacterStats":
        """Calculate stats for character at specified level."""
        pass

    @abstractmethod
    def get_abilities_at_level(
        self, character_type: CharacterType, level: int
    ) -> List[str]:
        """Get abilities available at specified level."""
        pass

    @abstractmethod
    def get_experience_requirement(
        self, character_type: CharacterType, level: int
    ) -> int:
        """Get experience required to reach specified level."""
        pass

    @abstractmethod
    def get_progression_template(
        self, character_type: CharacterType
    ) -> ProgressionTemplate:
        """Get progression template for character type."""
        pass


class ISynergyFactory(ABC):
    """
    Interface for character synergy calculation and management.

    Handles team composition bonuses, character interactions,
    and synergy effect creation.
    """

    @abstractmethod
    def calculate_team_synergy(
        self, characters: List["ICharacter"]
    ) -> Dict[str, float]:
        """Calculate synergy bonuses for team composition."""
        pass

    @abstractmethod
    def get_synergy_bonus(
        self, character: "ICharacter", teammates: List["ICharacter"]
    ) -> float:
        """Get synergy bonus for specific character with teammates."""
        pass

    @abstractmethod
    def get_available_synergies(
        self, character_types: List[CharacterType]
    ) -> List[str]:
        """Get available synergy combinations for character types."""
        pass

    @abstractmethod
    def validate_synergy_combination(
        self, character_types: List[CharacterType]
    ) -> bool:
        """Validate if character types can form synergies."""
        pass


class ICharacterBuilder(ABC):
    """
    Interface for fluent character building with step-by-step configuration.

    Provides a builder pattern for complex character creation with
    validation and configuration chaining.
    """

    @abstractmethod
    def set_character_type(self, character_type: CharacterType) -> "ICharacterBuilder":
        """Set character type for building."""
        pass

    @abstractmethod
    def set_level(self, level: int) -> "ICharacterBuilder":
        """Set character level."""
        pass

    @abstractmethod
    def set_position(self, position: "Position") -> "ICharacterBuilder":
        """Set character position."""
        pass

    @abstractmethod
    def add_ability(self, ability_id: str) -> "ICharacterBuilder":
        """Add ability to character."""
        pass

    @abstractmethod
    def set_custom_stats(self, stats: "CharacterStats") -> "ICharacterBuilder":
        """Set custom character stats."""
        pass

    @abstractmethod
    def apply_template(self, template: CharacterTemplate) -> "ICharacterBuilder":
        """Apply character template."""
        pass

    @abstractmethod
    def build(self) -> "ICharacter":
        """Build and return the configured character."""
        pass

    @abstractmethod
    def reset(self) -> "ICharacterBuilder":
        """Reset builder to initial state."""
        pass


class IAbilityComposer(ABC):
    """
    Interface for ability composition and effect management.

    Handles complex ability creation with multiple effects,
    conditional triggers, and dynamic scaling.
    """

    @abstractmethod
    def compose_ability(
        self,
        base_template: AbilityTemplate,
        effects: List[Dict[str, Any]],
        conditions: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> "IAbility":
        """Compose complex ability from template and effects."""
        pass

    @abstractmethod
    def add_effect(
        self, ability: "IAbility", effect_type: str, parameters: Dict[str, Any]
    ) -> None:
        """Add effect to existing ability."""
        pass

    @abstractmethod
    def remove_effect(self, ability: "IAbility", effect_id: str) -> bool:
        """Remove effect from ability."""
        pass

    @abstractmethod
    def get_available_effects(self) -> List[str]:
        """Get list of available effect types."""
        pass


class IStatCalculator(ABC):
    """
    Interface for character stat calculation and scaling.

    Handles complex stat calculations including level scaling,
    equipment bonuses, synergy effects, and temporary modifiers.
    """

    @abstractmethod
    def calculate_base_stats(
        self, character_type: CharacterType, level: int
    ) -> "CharacterStats":
        """Calculate base stats for character type at level."""
        pass

    @abstractmethod
    def apply_level_scaling(
        self,
        base_stats: "CharacterStats",
        level: int,
        character_type: CharacterType,
    ) -> "CharacterStats":
        """Apply level-based stat scaling."""
        pass

    @abstractmethod
    def apply_synergy_bonuses(
        self, stats: "CharacterStats", synergy_bonuses: Dict[str, float]
    ) -> "CharacterStats":
        """Apply synergy bonuses to stats."""
        pass

    @abstractmethod
    def calculate_effective_stats(
        self,
        character: "ICharacter",
        temporary_modifiers: Optional[Dict[str, float]] = None,
    ) -> "CharacterStats":
        """Calculate effective stats including all modifiers."""
        pass


class IEquipmentManager(ABC):
    """
    Interface for character equipment management.

    Handles equipment slots, stat bonuses, and equipment effects
    for character customization and progression.
    """

    @abstractmethod
    def equip_item(self, character: "ICharacter", item_id: str, slot: str) -> bool:
        """Equip item to character slot."""
        pass

    @abstractmethod
    def unequip_item(self, character: "ICharacter", slot: str) -> Optional[str]:
        """Unequip item from character slot."""
        pass

    @abstractmethod
    def get_equipment_bonuses(self, character: "ICharacter") -> Dict[str, float]:
        """Get stat bonuses from equipped items."""
        pass

    @abstractmethod
    def get_available_slots(self, character_type: CharacterType) -> List[str]:
        """Get available equipment slots for character type."""
        pass

    @abstractmethod
    def validate_equipment(
        self, character_type: CharacterType, item_id: str, slot: str
    ) -> bool:
        """Validate if item can be equipped in slot for character type."""
        pass
