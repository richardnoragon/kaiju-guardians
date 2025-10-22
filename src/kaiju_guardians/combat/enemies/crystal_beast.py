#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Crystal Beast Enemy
Crystal-based enemy with atomic affinity and defensive capabilities.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import uuid
from typing import Any, Dict, List

from ..interfaces.i_combat_system import ActionType, CombatAction, StatusEffectType
from .enemy_base import EnemyBase, EnemyStats, EnemyType

logger = logging.getLogger(__name__)


class CrystalBeast(EnemyBase):
    """
    Crystal Beast - Defensive enemy with atomic powers.

    Characteristics:
    - High defense, medium attack
    - Atomic elemental affinity
    - Can crystallize (shield ability)
    - Reflects damage when shielded
    - Drops crystal shards
    """

    def __init__(self, level: int = 1):
        """
        Initialize Crystal Beast.

        Args:
            level: Enemy level for scaling
        """
        # Scale stats based on level
        stats = EnemyStats(
            level=level,
            max_health=120.0 + (level * 15),
            attack_power=40.0 + (level * 5),
            defense=50.0 + (level * 8),  # High defense
            speed=35.0 + (level * 2),  # Slower
            critical_rate=0.03,
            evasion_rate=0.02,
        )

        super().__init__(
            enemy_id=f"crystal_beast_{uuid.uuid4().hex[:8]}",
            name=f"Crystal Beast Lv.{level}",
            enemy_type=EnemyType.CRYSTAL_BEAST,
            stats=stats,
            elemental_affinity="atomic",
            ai_behavior="defensive",
        )

        # Crystal Beast specific state
        self._crystallized = False
        self._reflect_damage_percent = 0.3  # Reflects 30% of damage when shielded

        logger.info(f"Created Crystal Beast Level {level}")

    def _initialize_loot_table(self) -> Dict[str, float]:
        """Initialize Crystal Beast loot table."""
        return {
            "crystal_shard": 0.5,  # 50% chance
            "atomic_essence": 0.3,  # 30% chance
            "health_potion": 0.2,  # 20% chance
            "rare_crystal": 0.05,  # 5% chance
        }

    def _is_immune_to_effect(self, effect) -> bool:
        """Crystal Beasts are immune to frozen status."""
        return effect.effect_type == StatusEffectType.FROZEN

    def _get_enemy_ability(self, ability_name: str) -> Dict[str, Any]:
        """Get Crystal Beast abilities."""
        abilities = {
            "basic_attack": {
                "name": "Crystal Slash",
                "damage": 35.0,
                "damage_type": "physical",
                "description": "Slashes with razor-sharp crystal edges",
            },
            "power_attack": {
                "name": "Atomic Burst",
                "damage": 60.0,
                "damage_type": "atomic",
                "description": "Releases stored atomic energy in a burst",
            },
            "shield": {
                "name": "Crystallize",
                "damage": 0.0,
                "damage_type": "physical",
                "description": "Forms a reflective crystal shield",
                "effect": "shielded",
                "duration": 3.0,
            },
            "heal": {
                "name": "Crystal Regeneration",
                "healing": 40.0,
                "description": "Repairs crystalline structure",
            },
        }

        return abilities.get(ability_name, super()._get_enemy_ability(ability_name))

    def _decide_defensive_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Crystal Beast defensive AI with shield priority."""
        import random

        health_percent = self._current_health / self._stats.max_health

        # Very low health - prioritize healing
        if health_percent < 0.25:
            return self._create_ability_action([self._enemy_id], "heal")

        # Low health - shield up
        elif health_percent < 0.5 and not self._crystallized:
            self._crystallized = True
            return self._create_ability_action([self._enemy_id], "shield")

        # Good health - 50% attack, 30% atomic burst, 20% shield
        else:
            roll = random.random()
            if roll < 0.5:
                return self._create_attack_action(valid_targets)
            elif roll < 0.8:
                return self._create_ability_action(valid_targets, "power_attack")
            else:
                return self._create_ability_action([self._enemy_id], "shield")

    def take_damage(self, damage: float, damage_type, source_id: str):
        """Override to implement damage reflection."""
        result = super().take_damage(damage, damage_type, source_id)

        # If crystallized, reflect damage
        if self._crystallized:
            reflected_damage = damage * self._reflect_damage_percent
            logger.info(
                f"{self._name} reflects {reflected_damage} damage back to {source_id}"
            )
            # Note: Actual reflection would be handled by combat system

        return result

    def remove_status_effect(self, effect_id: str) -> bool:
        """Override to track shield removal."""
        removed = super().remove_status_effect(effect_id)

        if removed:
            # Check if shield was removed
            for effect in self._active_status_effects:
                if effect.effect_type == StatusEffectType.SHIELDED:
                    return removed

            # No more shields
            self._crystallized = False

        return removed
