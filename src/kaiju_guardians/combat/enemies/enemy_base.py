#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Enemy Base Class
Base class for all enemy types in combat.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from ..interfaces.i_combat_system import (
    ActionType,
    CombatAction,
    DamageResult,
    DamageType,
    ICombatParticipant,
    StatusEffect,
)

logger = logging.getLogger(__name__)


class EnemyType(Enum):
    """Types of enemies in the game."""

    CRYSTAL_BEAST = "crystal_beast"
    SHADOW_GUARDIAN = "shadow_guardian"
    ANCIENT_CONSTRUCT = "ancient_construct"
    TITAN_BOSS = "titan_boss"


@dataclass
class EnemyStats:
    """Statistics for enemy characters."""

    level: int = 1
    max_health: float = 100.0
    attack_power: float = 50.0
    defense: float = 30.0
    speed: float = 50.0
    critical_rate: float = 0.05
    evasion_rate: float = 0.05


class EnemyBase(ICombatParticipant):
    """
    Base class for all enemy types.

    Features:
    - Complete ICombatParticipant implementation
    - AI decision making for actions
    - Difficulty scaling
    - Loot drop system
    - Experience point rewards
    - Behavioral patterns
    """

    def __init__(
        self,
        enemy_id: str,
        name: str,
        enemy_type: EnemyType,
        stats: EnemyStats,
        elemental_affinity: str = "physical",
        ai_behavior: str = "aggressive",
    ):
        """
        Initialize enemy base.

        Args:
            enemy_id: Unique enemy identifier
            name: Display name
            enemy_type: Type of enemy
            stats: Enemy statistics
            elemental_affinity: Elemental type
            ai_behavior: AI behavior pattern
        """
        self._enemy_id = enemy_id
        self._name = name
        self._enemy_type = enemy_type
        self._stats = stats
        self._elemental_affinity = elemental_affinity
        self._ai_behavior = ai_behavior

        # Combat state
        self._current_health = stats.max_health
        self._is_alive = True
        self._active_status_effects: List[StatusEffect] = []

        # AI state
        self._last_action: Optional[str] = None
        self._action_history: List[str] = []
        self._aggro_target: Optional[str] = None

        # Rewards
        self._experience_reward = self._calculate_exp_reward()
        self._loot_table: Dict[str, float] = self._initialize_loot_table()

        logger.info(f"Created enemy: {name} (Level {stats.level})")

    # ICombatParticipant implementation

    @property
    def combat_id(self) -> str:
        """Get unique combat identifier."""
        return self._enemy_id

    @property
    def is_alive(self) -> bool:
        """Check if enemy is alive."""
        return self._is_alive and self._current_health > 0

    @property
    def current_health(self) -> float:
        """Get current health."""
        return self._current_health

    @property
    def max_health(self) -> float:
        """Get maximum health."""
        return self._stats.max_health

    @property
    def stats(self) -> EnemyStats:
        """Get enemy stats."""
        return self._stats

    def take_damage(
        self, damage: float, damage_type: DamageType, source_id: str
    ) -> DamageResult:
        """
        Take damage and return result.

        Args:
            damage: Amount of damage
            damage_type: Type of damage
            source_id: ID of damage source

        Returns:
            DamageResult with calculations
        """
        # Apply damage
        actual_damage = min(damage, self._current_health)
        self._current_health -= actual_damage

        # Update alive status
        if self._current_health <= 0:
            self._is_alive = False
            logger.info(f"Enemy {self._name} defeated!")

        # Update aggro
        self._aggro_target = source_id

        # Create result
        result = DamageResult(
            base_damage=damage,
            final_damage=actual_damage,
            damage_type=damage_type,
            is_critical=False,
            resistances_applied={},
            status_effects_applied=[],
            blocked=False,
            absorbed=False,
        )

        logger.debug(f"{self._name} took {actual_damage} {damage_type.value} damage")

        return result

    def heal(self, amount: float, source_id: str) -> float:
        """
        Heal enemy.

        Args:
            amount: Amount to heal
            source_id: ID of healing source

        Returns:
            Actual healing done
        """
        if not self.is_alive:
            return 0.0

        # Calculate actual healing
        healing_needed = self._stats.max_health - self._current_health
        actual_healing = min(amount, healing_needed)

        self._current_health += actual_healing

        logger.debug(f"{self._name} healed for {actual_healing}")

        return actual_healing

    def get_available_actions(self) -> List[str]:
        """
        Get list of available actions based on AI behavior.

        Returns:
            List of action names
        """
        actions = ["basic_attack", "defend"]

        # Add behavior-specific actions
        if self._ai_behavior == "aggressive":
            actions.extend(["power_attack", "charge"])
        elif self._ai_behavior == "defensive":
            actions.extend(["heal", "shield"])
        elif self._ai_behavior == "tactical":
            actions.extend(["tactical_strike", "reposition"])

        return actions

    def can_perform_action(self, action: CombatAction) -> bool:
        """
        Check if action can be performed.

        Args:
            action: Combat action to check

        Returns:
            True if action is valid
        """
        if not self.is_alive:
            return False

        # Check if action is in available actions
        available = self.get_available_actions()

        if action.action_type.value in available:
            return True

        if action.ability_name and action.ability_name in available:
            return True

        return False

    def apply_status_effect(self, effect: StatusEffect) -> bool:
        """
        Apply status effect to enemy.

        Args:
            effect: Status effect to apply

        Returns:
            True if effect was applied
        """
        # Check for immunities (bosses may be immune to certain effects)
        if self._is_immune_to_effect(effect):
            logger.debug(f"{self._name} is immune to {effect.effect_type.value}")
            return False

        self._active_status_effects.append(effect)
        logger.debug(f"Applied {effect.effect_type.value} to {self._name}")

        return True

    def remove_status_effect(self, effect_id: str) -> bool:
        """
        Remove status effect.

        Args:
            effect_id: ID of effect to remove

        Returns:
            True if effect was removed
        """
        for i, effect in enumerate(self._active_status_effects):
            if effect.effect_id == effect_id:
                self._active_status_effects.pop(i)
                logger.debug(f"Removed effect {effect_id} from {self._name}")
                return True

        return False

    def get_elemental_affinity(self) -> str:
        """Get enemy's elemental affinity."""
        return self._elemental_affinity

    def get_active_status_effects(self) -> List[StatusEffect]:
        """Get all active status effects."""
        return self._active_status_effects.copy()

    def get_ability(self, ability_name: str) -> Any:
        """
        Get ability by name.

        Args:
            ability_name: Name of ability

        Returns:
            Ability object or None
        """
        # Enemies have simple predefined abilities
        return self._get_enemy_ability(ability_name)

    # Enemy-specific methods

    def decide_action(self, combat_state: Dict[str, Any]) -> CombatAction:
        """
        AI decision making for next action.

        Args:
            combat_state: Current combat state information

        Returns:
            Chosen combat action
        """
        # Extract combat information
        participants = combat_state.get("participants", {})

        # Find valid targets (alive enemies)
        valid_targets = [
            pid
            for pid, pinfo in participants.items()
            if pinfo.get("is_alive", False) and pid != self._enemy_id
        ]

        if not valid_targets:
            # No valid targets, defend
            return self._create_defend_action()

        # AI behavior patterns
        if self._ai_behavior == "aggressive":
            return self._decide_aggressive_action(valid_targets, combat_state)
        elif self._ai_behavior == "defensive":
            return self._decide_defensive_action(valid_targets, combat_state)
        elif self._ai_behavior == "tactical":
            return self._decide_tactical_action(valid_targets, combat_state)
        else:
            # Default: basic attack
            return self._create_attack_action(valid_targets)

    def get_experience_reward(self) -> int:
        """Get experience points for defeating this enemy."""
        return self._experience_reward

    def get_loot_drops(self) -> List[Dict[str, Any]]:
        """
        Generate loot drops based on loot table.

        Returns:
            List of dropped items
        """
        import random

        drops = []

        for item_id, drop_chance in self._loot_table.items():
            if random.random() < drop_chance:
                drops.append(
                    {
                        "item_id": item_id,
                        "quantity": 1,
                    }
                )

        return drops

    # Helper methods

    def _is_immune_to_effect(self, effect: StatusEffect) -> bool:
        """Check if enemy is immune to effect."""
        # Base implementation - can be overridden by specific enemies
        return False

    def _get_enemy_ability(self, ability_name: str) -> Optional[Dict[str, Any]]:
        """Get enemy ability definition."""
        # Simple ability definitions
        abilities = {
            "basic_attack": {
                "name": "Basic Attack",
                "damage": 30.0,
                "damage_type": "physical",
            },
            "power_attack": {
                "name": "Power Attack",
                "damage": 50.0,
                "damage_type": "physical",
            },
        }

        return abilities.get(ability_name)

    def _calculate_exp_reward(self) -> int:
        """Calculate experience reward based on level."""
        base_exp = 50
        level_multiplier = self._stats.level
        return base_exp * level_multiplier

    def _initialize_loot_table(self) -> Dict[str, float]:
        """Initialize loot drop table."""
        # Base loot table - override in specific enemies
        return {
            "health_potion": 0.3,
            "energy_crystal": 0.2,
        }

    def _decide_aggressive_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Decide action for aggressive AI."""
        import random

        # 70% chance to use power attack, 30% basic attack
        if random.random() < 0.7:
            return self._create_ability_action(valid_targets, "power_attack")
        else:
            return self._create_attack_action(valid_targets)

    def _decide_defensive_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Decide action for defensive AI."""
        # Check health
        health_percent = self._current_health / self._stats.max_health

        if health_percent < 0.3:
            # Low health, try to heal
            return self._create_ability_action([self._enemy_id], "heal")
        elif health_percent < 0.5:
            # Medium health, defend
            return self._create_defend_action()
        else:
            # High health, attack
            return self._create_attack_action(valid_targets)

    def _decide_tactical_action(
        self, valid_targets: List[str], combat_state: Dict[str, Any]
    ) -> CombatAction:
        """Decide action for tactical AI."""
        participants = combat_state.get("participants", {})

        # Target weakest enemy
        weakest_target = min(
            valid_targets,
            key=lambda t: participants[t].get("health", 100),
        )

        return self._create_ability_action([weakest_target], "tactical_strike")

    def _create_attack_action(self, targets: List[str]) -> CombatAction:
        """Create basic attack action."""
        import random

        return CombatAction(
            action_id=str(uuid.uuid4()),
            actor_id=self._enemy_id,
            action_type=ActionType.ATTACK,
            target_ids=[random.choice(targets)],
            parameters={"damage": 30.0, "damage_type": "physical"},
        )

    def _create_ability_action(
        self, targets: List[str], ability_name: str
    ) -> CombatAction:
        """Create ability action."""
        import random

        return CombatAction(
            action_id=str(uuid.uuid4()),
            actor_id=self._enemy_id,
            action_type=ActionType.ABILITY,
            target_ids=[random.choice(targets)] if targets else [self._enemy_id],
            ability_name=ability_name,
        )

    def _create_defend_action(self) -> CombatAction:
        """Create defend action."""
        return CombatAction(
            action_id=str(uuid.uuid4()),
            actor_id=self._enemy_id,
            action_type=ActionType.DEFEND,
            target_ids=[self._enemy_id],
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<{self.__class__.__name__} '{self._name}' "
            f"Level {self._stats.level} "
            f"HP: {self._current_health}/{self._stats.max_health}>"
        )
