#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Synergy Factory Implementation
Comprehensive factory for character synergy calculation and management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, Set, TYPE_CHECKING

from .interfaces import CharacterType, ISynergyFactory
from ..exceptions.character_exceptions import CharacterCreationException

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class SynergyFactory(ISynergyFactory):
    """
    Comprehensive synergy factory for team composition bonuses.

    This factory manages character synergy calculations including
    team composition bonuses, character interactions, and synergy
    effect creation with configurable synergy rules.

    Features:
    - Team composition analysis
    - Character-specific synergy bonuses
    - Synergy combination validation
    - Performance monitoring
    - Configurable synergy rules
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the synergy factory.

        Args:
            container: DI container for service resolution
        """
        self._container = container

        # Synergy definitions
        self._synergy_rules: Dict[str, Dict[str, Any]] = {}
        self._character_synergies: Dict[CharacterType, List[str]] = {}
        self._team_bonuses: Dict[frozenset, Dict[str, float]] = {}

        # Synergy statistics
        self._synergy_stats = {
            "total_calculations": 0,
            "by_team_size": {2: 0, 3: 0},
            "by_synergy_type": {},
        }

        # Initialize default synergy rules
        self._initialize_default_synergies()

        logger.info("SynergyFactory initialized with synergy rules")

    def calculate_team_synergy(
        self, characters: List["ICharacter"]
    ) -> Dict[str, float]:
        """
        Calculate synergy bonuses for team composition.

        Args:
            characters: List of characters in the team

        Returns:
            Dictionary of synergy bonuses by type

        Raises:
            ValueError: If team composition is invalid
        """
        if len(characters) < 2:
            return {}

        if len(characters) > 3:
            raise ValueError("Maximum team size is 3 characters")

        # Get character types
        character_types = [self._get_character_type(char) for char in characters]
        team_key = frozenset(character_types)

        # Calculate base synergy bonuses
        synergy_bonuses = {}

        # Check for predefined team combinations
        if team_key in self._team_bonuses:
            synergy_bonuses.update(self._team_bonuses[team_key])

        # Calculate individual character synergies
        for i, character in enumerate(characters):
            teammates = characters[:i] + characters[i + 1 :]
            individual_bonus = self.get_synergy_bonus(character, teammates)
            if individual_bonus > 0:
                char_type = self._get_character_type(character)
                synergy_bonuses[f"{char_type.value}_bonus"] = individual_bonus

        # Apply synergy multipliers based on team composition
        synergy_bonuses = self._apply_synergy_multipliers(
            synergy_bonuses, character_types
        )

        # Update statistics
        self._update_synergy_stats(len(characters), synergy_bonuses)

        logger.debug(
            f"Calculated team synergy for {len(characters)} characters: "
            f"{synergy_bonuses}"
        )

        return synergy_bonuses

    def get_synergy_bonus(
        self, character: "ICharacter", teammates: List["ICharacter"]
    ) -> float:
        """
        Get synergy bonus for specific character with teammates.

        Args:
            character: Character to calculate bonus for
            teammates: List of teammate characters

        Returns:
            Synergy bonus multiplier (1.0 = no bonus)
        """
        if not teammates:
            return 0.0

        character_type = self._get_character_type(character)
        teammate_types = [self._get_character_type(tm) for tm in teammates]

        # Get character's synergy tags
        character_synergies = self._character_synergies.get(character_type, [])

        total_bonus = 0.0

        # Check each synergy rule
        for synergy_id in character_synergies:
            if synergy_id in self._synergy_rules:
                synergy_rule = self._synergy_rules[synergy_id]
                bonus = self._calculate_synergy_rule_bonus(
                    synergy_rule, character_type, teammate_types
                )
                total_bonus += bonus

        return total_bonus

    def get_available_synergies(
        self, character_types: List[CharacterType]
    ) -> List[str]:
        """
        Get available synergy combinations for character types.

        Args:
            character_types: List of character types

        Returns:
            List of available synergy IDs
        """
        if len(character_types) < 2:
            return []

        available_synergies = []

        # Check each synergy rule
        for synergy_id, synergy_rule in self._synergy_rules.items():
            if self._is_synergy_available(synergy_rule, character_types):
                available_synergies.append(synergy_id)

        return available_synergies

    def validate_synergy_combination(
        self, character_types: List[CharacterType]
    ) -> bool:
        """
        Validate if character types can form synergies.

        Args:
            character_types: List of character types to validate

        Returns:
            True if character types can form synergies
        """
        if len(character_types) < 2:
            return False

        if len(character_types) > 3:
            return False

        # Check if any synergies are available
        available_synergies = self.get_available_synergies(character_types)
        return len(available_synergies) > 0

    def register_synergy_rule(
        self, synergy_id: str, synergy_rule: Dict[str, Any]
    ) -> None:
        """
        Register a new synergy rule.

        Args:
            synergy_id: Unique synergy identifier
            synergy_rule: Synergy rule configuration
        """
        self._synergy_rules[synergy_id] = synergy_rule

        # Update character synergies mapping
        required_characters = synergy_rule.get("required_characters", [])
        for char_type in required_characters:
            if char_type not in self._character_synergies:
                self._character_synergies[char_type] = []
            if synergy_id not in self._character_synergies[char_type]:
                self._character_synergies[char_type].append(synergy_id)

        logger.info(f"Registered synergy rule: {synergy_id}")

    def get_synergy_statistics(self) -> Dict[str, Any]:
        """
        Get synergy factory statistics.

        Returns:
            Dictionary containing synergy metrics
        """
        return {
            "total_calculations": self._synergy_stats["total_calculations"],
            "calculations_by_team_size": dict(self._synergy_stats["by_team_size"]),
            "calculations_by_synergy_type": dict(
                self._synergy_stats["by_synergy_type"]
            ),
            "registered_synergies": len(self._synergy_rules),
            "synergy_ids": list(self._synergy_rules.keys()),
            "team_combinations": len(self._team_bonuses),
        }

    def _initialize_default_synergies(self) -> None:
        """Initialize default synergy rules."""
        # Titan Resonance (Godzilla + Kong)
        titan_resonance = {
            "name": "Titan Resonance",
            "description": "Ancient titans amplify each other's power",
            "required_characters": [CharacterType.GODZILLA, CharacterType.KONG],
            "bonus_type": "multiplicative",
            "bonuses": {
                "attack_power": 0.15,
                "defense": 0.10,
                "ability_damage": 0.20,
            },
            "conditions": ["both_alive", "proximity_bonus"],
        }
        self.register_synergy_rule("titan_resonance", titan_resonance)

        # Core Overload (Godzilla + Suko)
        core_overload = {
            "name": "Core Overload",
            "description": "Atomic and kinetic energies create explosive synergy",
            "required_characters": [CharacterType.GODZILLA, CharacterType.SUKO],
            "bonus_type": "additive",
            "bonuses": {
                "energy_regeneration": 0.25,
                "ability_cooldown_reduction": 0.15,
                "movement_speed": 0.10,
            },
            "conditions": ["energy_threshold"],
        }
        self.register_synergy_rule("core_overload", core_overload)

        # Trial Spark (Kong + Suko)
        trial_spark = {
            "name": "Trial Spark",
            "description": "Primal strength and tunnel agility complement",
            "required_characters": [CharacterType.KONG, CharacterType.SUKO],
            "bonus_type": "multiplicative",
            "bonuses": {
                "critical_chance": 0.20,
                "evasion": 0.15,
                "combo_damage": 0.25,
            },
            "conditions": ["combo_active"],
        }
        self.register_synergy_rule("trial_spark", trial_spark)

        # Kaiju Dominance (All three)
        kaiju_dominance = {
            "name": "Kaiju Dominance",
            "description": "The ultimate kaiju trinity unleashes devastating power",
            "required_characters": [
                CharacterType.GODZILLA,
                CharacterType.KONG,
                CharacterType.SUKO,
            ],
            "bonus_type": "multiplicative",
            "bonuses": {
                "all_stats": 0.30,
                "ultimate_damage": 0.50,
                "team_healing": 0.20,
                "experience_gain": 0.25,
            },
            "conditions": ["all_alive", "level_threshold"],
        }
        self.register_synergy_rule("kaiju_dominance", kaiju_dominance)

        # Initialize team bonus combinations
        self._initialize_team_bonuses()

        logger.debug("Initialized default synergy rules")

    def _initialize_team_bonuses(self) -> None:
        """Initialize predefined team bonus combinations."""
        # Godzilla + Kong team
        godzilla_kong = frozenset([CharacterType.GODZILLA, CharacterType.KONG])
        self._team_bonuses[godzilla_kong] = {
            "titan_power": 0.15,
            "elemental_resistance": 0.10,
        }

        # Godzilla + Suko team
        godzilla_suko = frozenset([CharacterType.GODZILLA, CharacterType.SUKO])
        self._team_bonuses[godzilla_suko] = {
            "energy_efficiency": 0.20,
            "burst_damage": 0.15,
        }

        # Kong + Suko team
        kong_suko = frozenset([CharacterType.KONG, CharacterType.SUKO])
        self._team_bonuses[kong_suko] = {
            "agility_boost": 0.25,
            "critical_synergy": 0.18,
        }

        # All three team
        all_kaiju = frozenset(
            [
                CharacterType.GODZILLA,
                CharacterType.KONG,
                CharacterType.SUKO,
            ]
        )
        self._team_bonuses[all_kaiju] = {
            "kaiju_mastery": 0.30,
            "ultimate_synergy": 0.25,
            "legendary_presence": 0.20,
        }

    def _get_character_type(self, character: "ICharacter") -> CharacterType:
        """Get character type from character instance."""
        character_type_str = character.character_type.lower()

        if "godzilla" in character_type_str or "abyssal" in character_type_str:
            return CharacterType.GODZILLA
        elif "kong" in character_type_str or "primal" in character_type_str:
            return CharacterType.KONG
        elif "suko" in character_type_str or "tunnel" in character_type_str:
            return CharacterType.SUKO
        else:
            # Default fallback
            return CharacterType.GODZILLA

    def _calculate_synergy_rule_bonus(
        self,
        synergy_rule: Dict[str, Any],
        character_type: CharacterType,
        teammate_types: List[CharacterType],
    ) -> float:
        """Calculate bonus from a specific synergy rule."""
        required_chars = synergy_rule.get("required_characters", [])

        # Check if all required characters are present
        all_types = [character_type] + teammate_types
        if not all(req_char in all_types for req_char in required_chars):
            return 0.0

        # Calculate base bonus
        bonuses = synergy_rule.get("bonuses", {})
        bonus_type = synergy_rule.get("bonus_type", "additive")

        # For simplicity, return average of all bonuses
        if bonuses:
            total_bonus = sum(bonuses.values()) / len(bonuses)
            return total_bonus if bonus_type == "additive" else total_bonus

        return 0.0

    def _is_synergy_available(
        self, synergy_rule: Dict[str, Any], character_types: List[CharacterType]
    ) -> bool:
        """Check if synergy rule is available for character types."""
        required_chars = synergy_rule.get("required_characters", [])
        return all(req_char in character_types for req_char in required_chars)

    def _apply_synergy_multipliers(
        self, synergy_bonuses: Dict[str, float], character_types: List[CharacterType]
    ) -> Dict[str, float]:
        """Apply synergy multipliers based on team composition."""
        # Apply team size multiplier
        team_size_multiplier = {2: 1.0, 3: 1.2}.get(len(character_types), 1.0)

        # Apply character diversity bonus
        unique_types = len(set(character_types))
        diversity_multiplier = 1.0 + (unique_types - 1) * 0.05

        # Apply multipliers
        multiplied_bonuses = {}
        for bonus_type, bonus_value in synergy_bonuses.items():
            final_bonus = bonus_value * team_size_multiplier * diversity_multiplier
            multiplied_bonuses[bonus_type] = final_bonus

        return multiplied_bonuses

    def _update_synergy_stats(
        self, team_size: int, synergy_bonuses: Dict[str, float]
    ) -> None:
        """Update synergy calculation statistics."""
        self._synergy_stats["total_calculations"] += 1

        if team_size in self._synergy_stats["by_team_size"]:
            self._synergy_stats["by_team_size"][team_size] += 1

        for synergy_type in synergy_bonuses.keys():
            if synergy_type not in self._synergy_stats["by_synergy_type"]:
                self._synergy_stats["by_synergy_type"][synergy_type] = 0
            self._synergy_stats["by_synergy_type"][synergy_type] += 1

    def __str__(self) -> str:
        """String representation of the factory."""
        return (
            f"SynergyFactory(rules={len(self._synergy_rules)}, "
            f"calculations={self._synergy_stats['total_calculations']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the factory."""
        return (
            f"SynergyFactory("
            f"rules={len(self._synergy_rules)}, "
            f"team_bonuses={len(self._team_bonuses)}, "
            f"total_calculations={self._synergy_stats['total_calculations']})"
        )
