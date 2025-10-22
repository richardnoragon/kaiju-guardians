#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Ancient Construct Enemy
Heavy tanky enemy with high health and area attacks.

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


class AncientConstruct(EnemyBase):
    """
    Ancient Construct - Heavy tank enemy with area attacks.

    Characteristics:
    - Very high health and defense
    - Low speed
    - Heat elemental affinity
    - Area-of-effect attacks
    - Can overheat and explode
    - Immune to status effects periodically
    """

    def __init__(self, level: int = 1):
        """
        Initialize Ancient Construct.

        Args:
            level: Enemy level for scaling
        """
        # Scale stats based on level
        stats = EnemyStats(
            level=level,
            max_health=180.0 + (level * 25),  # Very high health
            attack_power=55.0 + (level * 7),
            defense=60.0 + (level * 10),  # Very high defense
            speed=25.0 + (level * 1),  # Very slow
            critical_rate=0.02,
            evasion_rate=0.01,  # Almost never evades
        )

        super().__init__(
            enemy_id=f"ancient_construct_{uuid.uuid4().hex[:8]}",
            name=f"Ancient Construct Lv.{level}",
            enemy_type=EnemyType.ANCIENT_CONSTRUCT,
            stats=stats,
            elemental_affinity="heat",
            ai_behavior="tactical",
        )

        # Ancient Construct specific state
        self._heat_level = 0  # 0-100
        self._overheated = False
        self._core_exposed = False
        self._damage_taken_this_turn = 0

        logger.info(f"Created Ancient Construct Level {level}")

    def _initialize_loot_table(self) -> Dict[str, float]:
        """Initialize Ancient Construct loot table."""
        return {
            "ancient_gear": 0.6,  # 60% chance
            "heat_core": 0.4,  # 40% chance
            "defense_matrix": 0.25,  # 25% chance
            "legendary_part": 0.08,  # 8% rare drop
        }

    def _is_immune_to_effect(self, effect) -> bool:
        """Constructs immune to organic status effects."""
        organic_effects = {
            StatusEffectType.POISONED,
            StatusEffectType.BURNING,  # Made of metal, can't burn
            StatusEffectType.CONFUSED,  # Construct, can't be confused
        }
        return effect.effect_type in organic_effects

    def _get_enemy_ability(self, ability_name: str) -> Dict[str, Any]:
        """Get Ancient Construct abilities."""
        abilities = {
            "basic_attack": {
                "name": "Crushing Blow",
                "damage": 45.0,
                "damage_type": "physical",
                "description": "Powerful mechanical strike",
            },
            "tactical_strike": {
                "name": "Seismic Slam",
                "damage": 70.0,
                "damage_type": "physical",
                "description": "Ground-shaking slam that hits all enemies",
                "area_of_effect": True,
            },
            "reposition": {
                "name": "Defensive Stance",
                "damage": 0.0,
                "description": "Reinforces defensive plating",
                "defense_bonus": 30,
                "duration": 3.0,
            },
            "overheat_blast": {
                "name": "Core Overload",
                "damage": 120.0,
                "damage_type": "heat",
                "description": "Releases catastrophic heat blast",
                "area_of_effect": True,
                "self_damage": 50.0,  # Damages itself
            },
        }

        return abilities.get(ability_name, super()._get_enemy_ability(ability_name))

    def _decide_tactical_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Ancient Construct tactical AI with heat management."""
        participants = combat_state.get("participants", {})

        # Check if overheated
        if self._heat_level >= 100 and not self._overheated:
            self._overheated = True
            logger.warning(f"{self._name} is overheating!")
            return self._create_ability_action(valid_targets, "overheat_blast")

        # Check health
        health_percent = self._current_health / self._stats.max_health

        # Low health - expose core for higher damage but lower defense
        if health_percent < 0.3 and not self._core_exposed:
            self._core_exposed = True
            logger.info(f"{self._name} core is exposed!")

        # If multiple enemies, use AoE
        if len(valid_targets) >= 2:
            # 70% seismic slam, 30% defend
            if random.random() < 0.7:
                self._heat_level += 20
                return self._create_ability_action(valid_targets, "tactical_strike")
            else:
                return self._create_ability_action([self._enemy_id], "reposition")

        # Single target - focus fire
        else:
            # Target lowest health enemy
            weakest_target = min(
                valid_targets,
                key=lambda t: participants.get(t, {}).get("health", 100),
            )

            self._heat_level += 10
            return self._create_attack_action([weakest_target])

    def take_damage(self, damage: float, damage_type, source_id: str):
        """Override to track damage and heat generation."""
        # Track damage taken
        self._damage_taken_this_turn += damage

        # Generate heat when taking damage
        self._heat_level += int(damage / 10)

        # Reduce defense if core exposed
        actual_damage = damage
        if self._core_exposed:
            actual_damage *= 1.5  # Take 50% more damage

        # Reduce damage if overheated (heat shield)
        if self._overheated:
            actual_damage *= 0.7  # Take 30% less damage
            self._heat_level -= 5  # Cool down slightly

        result = super().take_damage(actual_damage, damage_type, source_id)

        # Log heat level
        if self._heat_level >= 80:
            logger.warning(f"{self._name} heat level critical: {self._heat_level}/100")

        return result

    def heal(self, amount: float, source_id: str) -> float:
        """Constructs use repair instead of healing."""
        logger.info(f"{self._name} repairs for {amount} HP")
        return super().heal(amount, source_id)

    def get_available_actions(self) -> List[str]:
        """Override to add construct-specific actions."""
        actions = super().get_available_actions()

        if self._heat_level >= 100:
            actions.append("overheat_blast")

        return actions

    def _create_attack_action(self, targets: List[str]) -> CombatAction:
        """Override to apply heat accumulation."""
        action = super()._create_attack_action(targets)
        self._heat_level += 5
        return action
