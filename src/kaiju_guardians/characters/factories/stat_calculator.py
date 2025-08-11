#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Stat Calculator Implementation
Comprehensive calculator for character stat calculation and scaling.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import IStatCalculator, CharacterType
from ..base.character_stats import CharacterStats
from ..exceptions.character_exceptions import CharacterCreationException

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class StatCalculator(IStatCalculator):
    """
    Comprehensive stat calculator for character statistics.

    This calculator handles complex stat calculations including level
    scaling, equipment bonuses, synergy effects, and temporary modifiers
    with configurable scaling curves and character-specific formulas.

    Features:
    - Character-specific base stat calculation
    - Level-based scaling with configurable curves
    - Equipment bonus integration
    - Synergy effect application
    - Temporary modifier support
    - Performance monitoring
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the stat calculator.

        Args:
            container: DI container for service resolution
        """
        self._container = container

        # Scaling configurations
        self._base_stats_config: Dict[CharacterType, Dict[str, float]] = {}
        self._scaling_curves: Dict[CharacterType, Dict[str, Any]] = {}
        self._stat_caps: Dict[str, float] = {}

        # Calculation statistics
        self._calc_stats = {
            "total_calculations": 0,
            "by_character_type": {char_type: 0 for char_type in CharacterType},
            "by_calculation_type": {
                "base_stats": 0,
                "level_scaling": 0,
                "synergy_bonuses": 0,
                "effective_stats": 0,
            },
        }

        # Initialize default configurations
        self._initialize_default_configs()

        logger.info("StatCalculator initialized with scaling configurations")

    def calculate_base_stats(
        self, character_type: CharacterType, level: int
    ) -> CharacterStats:
        """
        Calculate base stats for character type at level.

        Args:
            character_type: Type of character
            level: Character level

        Returns:
            Base character statistics

        Raises:
            ValueError: If character type is not supported
        """
        if character_type not in self._base_stats_config:
            raise ValueError(f"No base stats config for: {character_type}")

        base_config = self._base_stats_config[character_type]

        # Calculate base stats
        base_stats = CharacterStats(
            max_health=base_config["max_health"],
            current_health=base_config["max_health"],
            max_energy=base_config["max_energy"],
            current_energy=base_config["max_energy"],
            attack_power=base_config["attack_power"],
            defense=base_config["defense"],
            speed=base_config["speed"],
            level=level,
            experience=0,
        )

        # Apply level scaling
        if level > 1:
            base_stats = self.apply_level_scaling(base_stats, level, character_type)

        # Update statistics
        self._calc_stats["total_calculations"] += 1
        self._calc_stats["by_character_type"][character_type] += 1
        self._calc_stats["by_calculation_type"]["base_stats"] += 1

        logger.debug(
            f"Calculated base stats for {character_type.value} at level {level}"
        )

        return base_stats

    def apply_level_scaling(
        self,
        base_stats: CharacterStats,
        level: int,
        character_type: CharacterType,
    ) -> CharacterStats:
        """
        Apply level-based stat scaling.

        Args:
            base_stats: Base character statistics
            level: Target level
            character_type: Type of character

        Returns:
            Scaled character statistics
        """
        if character_type not in self._scaling_curves:
            # Use default linear scaling
            return self._apply_default_scaling(base_stats, level)

        scaling_config = self._scaling_curves[character_type]

        # Create scaled stats copy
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

        # Apply scaling for each stat
        for stat_name, scaling_data in scaling_config.items():
            if hasattr(scaled_stats, stat_name):
                current_value = getattr(scaled_stats, stat_name)
                scaled_value = self._calculate_scaled_stat(
                    current_value, level, scaling_data
                )
                setattr(scaled_stats, stat_name, scaled_value)

        # Apply stat caps
        scaled_stats = self._apply_stat_caps(scaled_stats)

        # Ensure current values don't exceed maximums
        scaled_stats.current_health = min(
            scaled_stats.current_health, scaled_stats.max_health
        )
        scaled_stats.current_energy = min(
            scaled_stats.current_energy, scaled_stats.max_energy
        )

        # Update statistics
        self._calc_stats["by_calculation_type"]["level_scaling"] += 1

        return scaled_stats

    def apply_synergy_bonuses(
        self, stats: CharacterStats, synergy_bonuses: Dict[str, float]
    ) -> CharacterStats:
        """
        Apply synergy bonuses to stats.

        Args:
            stats: Base character statistics
            synergy_bonuses: Dictionary of synergy bonuses

        Returns:
            Statistics with synergy bonuses applied
        """
        # Create copy of stats
        synergy_stats = CharacterStats(
            max_health=stats.max_health,
            current_health=stats.current_health,
            max_energy=stats.max_energy,
            current_energy=stats.current_energy,
            attack_power=stats.attack_power,
            defense=stats.defense,
            speed=stats.speed,
            level=stats.level,
            experience=stats.experience,
        )

        # Apply synergy bonuses
        for bonus_type, bonus_value in synergy_bonuses.items():
            if bonus_type == "all_stats":
                # Apply to all stats
                synergy_stats.max_health *= 1.0 + bonus_value
                synergy_stats.max_energy *= 1.0 + bonus_value
                synergy_stats.attack_power *= 1.0 + bonus_value
                synergy_stats.defense *= 1.0 + bonus_value
                synergy_stats.speed *= 1.0 + bonus_value
            elif bonus_type == "attack_power" or bonus_type.endswith("_bonus"):
                # Apply to attack power
                synergy_stats.attack_power *= 1.0 + bonus_value
            elif bonus_type == "defense":
                synergy_stats.defense *= 1.0 + bonus_value
            elif bonus_type == "speed" or bonus_type == "agility_boost":
                synergy_stats.speed *= 1.0 + bonus_value
            elif bonus_type == "health" or bonus_type == "titan_power":
                synergy_stats.max_health *= 1.0 + bonus_value
            elif bonus_type == "energy" or bonus_type == "energy_efficiency":
                synergy_stats.max_energy *= 1.0 + bonus_value

        # Apply stat caps
        synergy_stats = self._apply_stat_caps(synergy_stats)

        # Update current values proportionally
        health_ratio = stats.current_health / stats.max_health
        energy_ratio = stats.current_energy / stats.max_energy
        synergy_stats.current_health = synergy_stats.max_health * health_ratio
        synergy_stats.current_energy = synergy_stats.max_energy * energy_ratio

        # Update statistics
        self._calc_stats["by_calculation_type"]["synergy_bonuses"] += 1

        return synergy_stats

    def calculate_effective_stats(
        self,
        character: "ICharacter",
        temporary_modifiers: Optional[Dict[str, float]] = None,
    ) -> CharacterStats:
        """
        Calculate effective stats including all modifiers.

        Args:
            character: Character to calculate stats for
            temporary_modifiers: Optional temporary stat modifiers

        Returns:
            Effective character statistics
        """
        # Start with character's current stats
        effective_stats = character.stats

        # Apply temporary modifiers if provided
        if temporary_modifiers:
            effective_stats = self._apply_temporary_modifiers(
                effective_stats, temporary_modifiers
            )

        # Apply stat caps
        effective_stats = self._apply_stat_caps(effective_stats)

        # Update statistics
        self._calc_stats["by_calculation_type"]["effective_stats"] += 1

        return effective_stats

    def get_calculation_statistics(self) -> Dict[str, Any]:
        """
        Get stat calculation statistics.

        Returns:
            Dictionary containing calculation metrics
        """
        return {
            "total_calculations": self._calc_stats["total_calculations"],
            "calculations_by_character_type": {
                char_type.value: count
                for char_type, count in self._calc_stats["by_character_type"].items()
            },
            "calculations_by_type": dict(self._calc_stats["by_calculation_type"]),
            "configured_character_types": len(self._base_stats_config),
            "stat_caps_configured": len(self._stat_caps),
        }

    def _initialize_default_configs(self) -> None:
        """Initialize default stat configurations."""
        # Godzilla base stats
        self._base_stats_config[CharacterType.GODZILLA] = {
            "max_health": 800.0,
            "max_energy": 200.0,
            "attack_power": 85.0,
            "defense": 70.0,
            "speed": 45.0,
        }

        # Kong base stats
        self._base_stats_config[CharacterType.KONG] = {
            "max_health": 650.0,
            "max_energy": 180.0,
            "attack_power": 90.0,
            "defense": 60.0,
            "speed": 65.0,
        }

        # Suko base stats
        self._base_stats_config[CharacterType.SUKO] = {
            "max_health": 500.0,
            "max_energy": 220.0,
            "attack_power": 75.0,
            "defense": 45.0,
            "speed": 85.0,
        }

        # Initialize scaling curves
        self._initialize_scaling_curves()

        # Initialize stat caps
        self._stat_caps = {
            "max_health": 10000.0,
            "max_energy": 2000.0,
            "attack_power": 1000.0,
            "defense": 500.0,
            "speed": 200.0,
        }

        logger.debug("Initialized default stat configurations")

    def _initialize_scaling_curves(self) -> None:
        """Initialize character-specific scaling curves."""
        # Godzilla scaling (tank-focused)
        self._scaling_curves[CharacterType.GODZILLA] = {
            "max_health": {"type": "exponential", "base": 1.08, "linear": 15.0},
            "max_energy": {"type": "linear", "per_level": 8.0},
            "attack_power": {"type": "exponential", "base": 1.05, "linear": 3.0},
            "defense": {"type": "exponential", "base": 1.06, "linear": 2.5},
            "speed": {"type": "linear", "per_level": 1.0},
        }

        # Kong scaling (balanced)
        self._scaling_curves[CharacterType.KONG] = {
            "max_health": {"type": "exponential", "base": 1.06, "linear": 12.0},
            "max_energy": {"type": "linear", "per_level": 7.0},
            "attack_power": {"type": "exponential", "base": 1.06, "linear": 3.5},
            "defense": {"type": "exponential", "base": 1.04, "linear": 2.0},
            "speed": {"type": "linear", "per_level": 1.5},
        }

        # Suko scaling (speed-focused)
        self._scaling_curves[CharacterType.SUKO] = {
            "max_health": {"type": "exponential", "base": 1.04, "linear": 10.0},
            "max_energy": {"type": "linear", "per_level": 9.0},
            "attack_power": {"type": "exponential", "base": 1.04, "linear": 2.5},
            "defense": {"type": "linear", "per_level": 1.5},
            "speed": {"type": "exponential", "base": 1.03, "linear": 2.0},
        }

    def _apply_default_scaling(
        self, base_stats: CharacterStats, level: int
    ) -> CharacterStats:
        """Apply default linear scaling."""
        multiplier = 1.0 + ((level - 1) * 0.1)

        return CharacterStats(
            max_health=base_stats.max_health * multiplier,
            current_health=base_stats.max_health * multiplier,
            max_energy=base_stats.max_energy * multiplier,
            current_energy=base_stats.max_energy * multiplier,
            attack_power=base_stats.attack_power * multiplier,
            defense=base_stats.defense * multiplier,
            speed=base_stats.speed * multiplier,
            level=level,
            experience=base_stats.experience,
        )

    def _calculate_scaled_stat(
        self, base_value: float, level: int, scaling_data: Dict[str, Any]
    ) -> float:
        """Calculate scaled stat value based on scaling configuration."""
        scaling_type = scaling_data.get("type", "linear")

        if scaling_type == "linear":
            per_level = scaling_data.get("per_level", 1.0)
            return base_value + ((level - 1) * per_level)

        elif scaling_type == "exponential":
            base_multiplier = scaling_data.get("base", 1.05)
            linear_bonus = scaling_data.get("linear", 0.0)
            exponential_part = base_value * (base_multiplier ** (level - 1))
            linear_part = (level - 1) * linear_bonus
            return exponential_part + linear_part

        else:
            # Default to linear
            return base_value + (level - 1)

    def _apply_stat_caps(self, stats: CharacterStats) -> CharacterStats:
        """Apply stat caps to prevent excessive values."""
        capped_stats = CharacterStats(
            max_health=min(
                stats.max_health, self._stat_caps.get("max_health", float("inf"))
            ),
            current_health=stats.current_health,
            max_energy=min(
                stats.max_energy, self._stat_caps.get("max_energy", float("inf"))
            ),
            current_energy=stats.current_energy,
            attack_power=min(
                stats.attack_power, self._stat_caps.get("attack_power", float("inf"))
            ),
            defense=min(stats.defense, self._stat_caps.get("defense", float("inf"))),
            speed=min(stats.speed, self._stat_caps.get("speed", float("inf"))),
            level=stats.level,
            experience=stats.experience,
        )

        # Ensure current values don't exceed capped maximums
        capped_stats.current_health = min(
            capped_stats.current_health, capped_stats.max_health
        )
        capped_stats.current_energy = min(
            capped_stats.current_energy, capped_stats.max_energy
        )

        return capped_stats

    def _apply_temporary_modifiers(
        self, stats: CharacterStats, modifiers: Dict[str, float]
    ) -> CharacterStats:
        """Apply temporary stat modifiers."""
        modified_stats = CharacterStats(
            max_health=stats.max_health,
            current_health=stats.current_health,
            max_energy=stats.max_energy,
            current_energy=stats.current_energy,
            attack_power=stats.attack_power,
            defense=stats.defense,
            speed=stats.speed,
            level=stats.level,
            experience=stats.experience,
        )

        # Apply modifiers
        for modifier_type, modifier_value in modifiers.items():
            if modifier_type == "attack_power_multiplier":
                modified_stats.attack_power *= modifier_value
            elif modifier_type == "defense_multiplier":
                modified_stats.defense *= modifier_value
            elif modifier_type == "speed_multiplier":
                modified_stats.speed *= modifier_value
            elif modifier_type == "health_multiplier":
                modified_stats.max_health *= modifier_value
                modified_stats.current_health *= modifier_value
            elif modifier_type == "energy_multiplier":
                modified_stats.max_energy *= modifier_value
                modified_stats.current_energy *= modifier_value

        return modified_stats

    def __str__(self) -> str:
        """String representation of the calculator."""
        return (
            f"StatCalculator(configs={len(self._base_stats_config)}, "
            f"calculations={self._calc_stats['total_calculations']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the calculator."""
        return (
            f"StatCalculator("
            f"character_configs={len(self._base_stats_config)}, "
            f"scaling_curves={len(self._scaling_curves)}, "
            f"total_calculations={self._calc_stats['total_calculations']})"
        )
