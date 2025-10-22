#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Shadow Guardian Enemy
Stealth-based enemy with high evasion and critical hits.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import random
import uuid
from typing import Any, Dict, List

from ..interfaces.i_combat_system import ActionType, CombatAction, StatusEffectType
from .enemy_base import EnemyBase, EnemyStats, EnemyType

logger = logging.getLogger(__name__)


class ShadowGuardian(EnemyBase):
    """
    Shadow Guardian - Fast, evasive enemy with high critical rate.

    Characteristics:
    - Low health, high speed
    - High evasion and critical rate
    - Can become invisible
    - Thunder elemental affinity
    - Assassin-style tactics
    """

    def __init__(self, level: int = 1):
        """
        Initialize Shadow Guardian.

        Args:
            level: Enemy level for scaling
        """
        # Scale stats based on level
        stats = EnemyStats(
            level=level,
            max_health=80.0 + (level * 10),  # Low health
            attack_power=60.0 + (level * 8),  # High attack
            defense=25.0 + (level * 3),  # Low defense
            speed=70.0 + (level * 5),  # Very fast
            critical_rate=0.20 + (level * 0.01),  # 20%+ crit rate
            evasion_rate=0.25 + (level * 0.01),  # 25%+ evasion
        )

        super().__init__(
            enemy_id=f"shadow_guardian_{uuid.uuid4().hex[:8]}",
            name=f"Shadow Guardian Lv.{level}",
            enemy_type=EnemyType.SHADOW_GUARDIAN,
            stats=stats,
            elemental_affinity="thunder",
            ai_behavior="aggressive",
        )

        # Shadow Guardian specific state
        self._is_invisible = False
        self._invisibility_turns = 0
        self._combo_counter = 0

        logger.info(f"Created Shadow Guardian Level {level}")

    def _initialize_loot_table(self) -> Dict[str, float]:
        """Initialize Shadow Guardian loot table."""
        return {
            "shadow_essence": 0.4,  # 40% chance
            "thunder_crystal": 0.3,  # 30% chance
            "energy_potion": 0.25,  # 25% chance
            "stealth_cloak": 0.03,  # 3% rare drop
        }

    def _is_immune_to_effect(self, effect) -> bool:
        """Shadow Guardians are immune to slow when invisible."""
        if self._is_invisible and effect.effect_type == StatusEffectType.SLOWED:
            return True
        return False

    def _get_enemy_ability(self, ability_name: str) -> Dict[str, Any]:
        """Get Shadow Guardian abilities."""
        abilities = {
            "basic_attack": {
                "name": "Shadow Strike",
                "damage": 40.0,
                "damage_type": "physical",
                "description": "Swift strike from the shadows",
            },
            "power_attack": {
                "name": "Thunder Assassinate",
                "damage": 90.0,
                "damage_type": "thunder",
                "description": "Devastating critical strike",
                "guaranteed_crit": True,
            },
            "charge": {
                "name": "Shadow Rush",
                "damage": 55.0,
                "damage_type": "thunder",
                "description": "Charges through enemies with lightning speed",
            },
            "stealth": {
                "name": "Fade to Shadow",
                "damage": 0.0,
                "description": "Becomes invisible, increasing evasion",
                "effect": "invisible",
                "duration": 2.0,
                "evasion_bonus": 0.5,  # +50% evasion
            },
        }

        return abilities.get(ability_name, super()._get_enemy_ability(ability_name))

    def _decide_aggressive_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Shadow Guardian aggressive AI with combo attacks."""
        health_percent = self._current_health / self._stats.max_health

        # Low health - go invisible and retreat
        if health_percent < 0.3 and not self._is_invisible:
            self._is_invisible = True
            self._invisibility_turns = 2
            return self._create_ability_action([self._enemy_id], "stealth")

        # Build combo with regular attacks
        if self._combo_counter < 2:
            self._combo_counter += 1
            return self._create_attack_action(valid_targets)

        # Unleash powerful attack after combo
        else:
            self._combo_counter = 0

            # 60% assassinate, 40% shadow rush
            if random.random() < 0.6:
                return self._create_ability_action(valid_targets, "power_attack")
            else:
                return self._create_ability_action(valid_targets, "charge")

    def can_perform_action(self, action: CombatAction) -> bool:
        """Override to handle invisibility state."""
        # Invisible guardians always act first
        if self._is_invisible:
            action.priority = 100

        return super().can_perform_action(action)

    def take_damage(self, damage: float, damage_type, source_id: str):
        """Override to implement high evasion."""
        # Check for evasion
        if self._try_evade():
            logger.info(f"{self._name} evaded the attack!")
            result = super().take_damage(0, damage_type, source_id)
            result.final_damage = 0
            return result

        # Break invisibility when hit
        if self._is_invisible:
            self._is_invisible = False
            self._invisibility_turns = 0
            logger.info(f"{self._name} is revealed from shadows!")

        return super().take_damage(damage, damage_type, source_id)

    def _try_evade(self) -> bool:
        """Try to evade incoming attack."""
        evasion_chance = self._stats.evasion_rate

        # Double evasion when invisible
        if self._is_invisible:
            evasion_chance *= 2

        return random.random() < evasion_chance

    def get_available_actions(self) -> List[str]:
        """Override to add stealth action."""
        actions = super().get_available_actions()
        actions.append("stealth")
        return actions
