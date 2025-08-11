#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Progression Factory Implementation
Comprehensive factory for character progression and level management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import (
    IProgressionFactory,
    CharacterType,
    ProgressionTemplate,
)
from ..base.character_stats import CharacterStats
from ..exceptions.character_exceptions import CharacterCreationException

if TYPE_CHECKING:
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class ProgressionFactory(IProgressionFactory):
    """
    Comprehensive progression factory for character advancement.

    This factory manages character progression including level-based
    stat scaling, ability unlocks, synergy progression, and experience
    management with configurable progression curves.

    Features:
    - Template-based progression configuration
    - Level-based stat scaling with character-specific curves
    - Ability unlock management
    - Synergy progression tracking
    - Experience curve calculation
    - Performance monitoring
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the progression factory.

        Args:
            container: DI container for service resolution
        """
        self._container = container
        self._progression_templates: Dict[CharacterType, ProgressionTemplate] = {}

        # Progression statistics
        self._progression_stats = {
            "total_progressions_created": 0,
            "by_character_type": {char_type: 0 for char_type in CharacterType},
            "max_level_calculated": 0,
        }

        # Initialize default progression templates
        self._initialize_default_templates()

        logger.info("ProgressionFactory initialized with progression templates")

    def create_progression_data(
        self, character_type: CharacterType, level: int = 1
    ) -> Dict[str, Any]:
        """
        Create progression data for character at specified level.

        Args:
            character_type: Type of character
            level: Target level for progression data

        Returns:
            Dictionary containing progression information

        Raises:
            ValueError: If character type is not supported
        """
        if character_type not in self._progression_templates:
            raise ValueError(f"No progression template for: {character_type}")

        template = self._progression_templates[character_type]

        # Calculate level bonuses
        level_bonuses = self._calculate_cumulative_bonuses(template, level)

        # Get unlocked abilities
        unlocked_abilities = self._get_unlocked_abilities(template, level)

        # Get unlocked synergies
        unlocked_synergies = self._get_unlocked_synergies(template, level)

        # Calculate experience requirements
        experience_required = self.get_experience_requirement(character_type, level)
        next_level_exp = self.get_experience_requirement(character_type, level + 1)

        progression_data = {
            "character_type": character_type,
            "level": level,
            "level_bonuses": level_bonuses,
            "unlocked_abilities": unlocked_abilities,
            "unlocked_synergies": unlocked_synergies,
            "experience_required": experience_required,
            "next_level_experience": next_level_exp,
            "total_experience_to_level": sum(template.experience_curve[:level]),
        }

        # Update statistics
        self._update_progression_stats(character_type, level)

        logger.debug(
            f"Created progression data for {character_type.value} at level {level}"
        )

        return progression_data

    def calculate_level_stats(
        self,
        character_type: CharacterType,
        base_stats: CharacterStats,
        level: int,
    ) -> CharacterStats:
        """
        Calculate stats for character at specified level.

        Args:
            character_type: Type of character
            base_stats: Base character statistics
            level: Target level

        Returns:
            Scaled character statistics

        Raises:
            ValueError: If character type is not supported
        """
        if character_type not in self._progression_templates:
            raise ValueError(f"No progression template for: {character_type}")

        template = self._progression_templates[character_type]

        # Start with base stats
        scaled_stats = CharacterStats(
            max_health=base_stats.max_health,
            current_health=base_stats.current_health,
            max_energy=base_stats.max_energy,
            current_energy=base_stats.current_energy,
            attack_power=base_stats.attack_power,
            defense=base_stats.defense,
            speed=base_stats.speed,
            level=level,
            experience=base_stats.experience,
        )

        # Apply level bonuses
        level_bonuses = self._calculate_cumulative_bonuses(template, level)

        # Apply stat scaling
        scaled_stats.max_health += level_bonuses.get("max_health", 0.0)
        scaled_stats.max_energy += level_bonuses.get("max_energy", 0.0)
        scaled_stats.attack_power += level_bonuses.get("attack_power", 0.0)
        scaled_stats.defense += level_bonuses.get("defense", 0.0)
        scaled_stats.speed += level_bonuses.get("speed", 0.0)

        # Apply percentage bonuses
        if "health_multiplier" in level_bonuses:
            scaled_stats.max_health *= level_bonuses["health_multiplier"]

        if "energy_multiplier" in level_bonuses:
            scaled_stats.max_energy *= level_bonuses["energy_multiplier"]

        if "damage_multiplier" in level_bonuses:
            scaled_stats.attack_power *= level_bonuses["damage_multiplier"]

        # Ensure current values don't exceed maximums
        scaled_stats.current_health = min(
            scaled_stats.current_health, scaled_stats.max_health
        )
        scaled_stats.current_energy = min(
            scaled_stats.current_energy, scaled_stats.max_energy
        )

        return scaled_stats

    def get_abilities_at_level(
        self, character_type: CharacterType, level: int
    ) -> List[str]:
        """
        Get abilities available at specified level.

        Args:
            character_type: Type of character
            level: Character level

        Returns:
            List of available ability IDs
        """
        if character_type not in self._progression_templates:
            return []

        template = self._progression_templates[character_type]
        return self._get_unlocked_abilities(template, level)

    def get_experience_requirement(
        self, character_type: CharacterType, level: int
    ) -> int:
        """
        Get experience required to reach specified level.

        Args:
            character_type: Type of character
            level: Target level

        Returns:
            Experience points required
        """
        if character_type not in self._progression_templates:
            return 0

        template = self._progression_templates[character_type]

        if level <= 1:
            return 0

        if level - 1 < len(template.experience_curve):
            return template.experience_curve[level - 1]

        # Extrapolate for levels beyond curve
        base_exp = template.experience_curve[-1] if template.experience_curve else 100
        extra_levels = level - len(template.experience_curve)
        return base_exp + (extra_levels * base_exp // 2)

    def get_progression_template(
        self, character_type: CharacterType
    ) -> ProgressionTemplate:
        """
        Get progression template for character type.

        Args:
            character_type: Type of character

        Returns:
            Progression template

        Raises:
            ValueError: If character type is not supported
        """
        if character_type not in self._progression_templates:
            raise ValueError(f"No progression template for: {character_type}")

        return self._progression_templates[character_type]

    def register_progression_template(
        self, character_type: CharacterType, template: ProgressionTemplate
    ) -> None:
        """
        Register a new progression template.

        Args:
            character_type: Character type identifier
            template: Progression template to register
        """
        self._progression_templates[character_type] = template
        logger.info(f"Registered progression template for {character_type.value}")

    def get_progression_statistics(self) -> Dict[str, Any]:
        """
        Get progression factory statistics.

        Returns:
            Dictionary containing progression metrics
        """
        return {
            "total_progressions_created": self._progression_stats[
                "total_progressions_created"
            ],
            "progressions_by_character_type": {
                char_type.value: count
                for char_type, count in self._progression_stats[
                    "by_character_type"
                ].items()
            },
            "max_level_calculated": self._progression_stats["max_level_calculated"],
            "registered_templates": len(self._progression_templates),
            "template_types": [t.value for t in self._progression_templates.keys()],
        }

    def _initialize_default_templates(self) -> None:
        """Initialize default progression templates."""
        # Godzilla progression template
        godzilla_template = self._create_godzilla_template()
        self.register_progression_template(CharacterType.GODZILLA, godzilla_template)

        # TODO: Add Kong and Suko templates when implemented

        logger.debug("Initialized default progression templates")

    def _create_godzilla_template(self) -> ProgressionTemplate:
        """Create Godzilla's progression template."""
        # Level bonuses (cumulative per level)
        level_bonuses = {}
        for level in range(1, 51):  # Support up to level 50
            level_bonuses[level] = {
                "max_health": 15.0 * level,
                "max_energy": 8.0 * level,
                "attack_power": 3.0 * level,
                "defense": 2.0 * level,
                "speed": 1.0 * level,
            }

            # Special bonuses at milestone levels
            if level % 10 == 0:
                level_bonuses[level]["health_multiplier"] = 1.1
                level_bonuses[level]["damage_multiplier"] = 1.05

        # Ability unlocks
        ability_unlocks = {
            1: ["atomic_breath", "regenerative_healing"],
            3: ["tail_whip"],
            5: ["tectonic_roar"],
            8: ["radiation_pulse"],
            10: ["abyssal_rage"],
            15: ["void_breaker"],
            20: ["oceanic_core"],
            25: ["abyssal_plating"],
        }

        # Synergy unlocks
        synergy_unlocks = {
            5: ["titan_resonance"],
            10: ["core_overload"],
            15: ["elemental_mastery"],
            20: ["kaiju_dominance"],
        }

        # Experience curve (experience needed for each level)
        experience_curve = []
        for level in range(1, 51):
            if level == 1:
                experience_curve.append(0)
            else:
                # Exponential growth with some smoothing
                base_exp = 100
                exp_needed = int(base_exp * (1.15 ** (level - 2)))
                experience_curve.append(exp_needed)

        return ProgressionTemplate(
            character_type=CharacterType.GODZILLA,
            level_bonuses=level_bonuses,
            ability_unlocks=ability_unlocks,
            synergy_unlocks=synergy_unlocks,
            experience_curve=experience_curve,
        )

    def _calculate_cumulative_bonuses(
        self, template: ProgressionTemplate, level: int
    ) -> Dict[str, float]:
        """Calculate cumulative bonuses up to specified level."""
        cumulative_bonuses: Dict[str, float] = {}

        for current_level in range(1, level + 1):
            if current_level in template.level_bonuses:
                level_bonus = template.level_bonuses[current_level]
                for stat, bonus in level_bonus.items():
                    if stat not in cumulative_bonuses:
                        cumulative_bonuses[stat] = 0.0
                    cumulative_bonuses[stat] += bonus

        return cumulative_bonuses

    def _get_unlocked_abilities(
        self, template: ProgressionTemplate, level: int
    ) -> List[str]:
        """Get all abilities unlocked up to specified level."""
        unlocked_abilities = []

        for unlock_level, abilities in template.ability_unlocks.items():
            if level >= unlock_level:
                unlocked_abilities.extend(abilities)

        return unlocked_abilities

    def _get_unlocked_synergies(
        self, template: ProgressionTemplate, level: int
    ) -> List[str]:
        """Get all synergies unlocked up to specified level."""
        unlocked_synergies = []

        for unlock_level, synergies in template.synergy_unlocks.items():
            if level >= unlock_level:
                unlocked_synergies.extend(synergies)

        return unlocked_synergies

    def _update_progression_stats(
        self, character_type: CharacterType, level: int
    ) -> None:
        """Update progression statistics."""
        self._progression_stats["total_progressions_created"] += 1
        self._progression_stats["by_character_type"][character_type] += 1
        self._progression_stats["max_level_calculated"] = max(
            self._progression_stats["max_level_calculated"], level
        )

    def __str__(self) -> str:
        """String representation of the factory."""
        return (
            f"ProgressionFactory(templates={len(self._progression_templates)}, "
            f"created={self._progression_stats['total_progressions_created']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the factory."""
        return (
            f"ProgressionFactory("
            f"templates={len(self._progression_templates)}, "
            f"total_created={self._progression_stats['total_progressions_created']}, "
            f"max_level={self._progression_stats['max_level_calculated']})"
        )
