#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Damage Calculator Implementation
Comprehensive damage calculation with elemental effectiveness and critical hits.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import random
from typing import Dict, Tuple, Any

from ..interfaces.i_combat_system import (
    IDamageCalculator,
    ICombatParticipant,
    DamageResult,
    DamageType,
    CombatAction,
    ActionType,
)

logger = logging.getLogger(__name__)


class DamageCalculator(IDamageCalculator):
    """
    Advanced damage calculation system with comprehensive mechanics.

    Features:
    - Elemental effectiveness matrix
    - Critical hit calculations with character-specific rates
    - Defense penetration and armor calculations
    - Status effect damage modifiers
    - Level-based scaling
    - Random variance for natural combat feel
    """

    def __init__(self):
        """Initialize damage calculator with elemental effectiveness matrix."""
        self._elemental_effectiveness = self._initialize_elemental_matrix()
        self._base_critical_rate = 0.05  # 5% base critical chance
        self._critical_multiplier = 2.0  # 2x damage on critical
        self._damage_variance = 0.1  # ±10% random variance

        logger.info("DamageCalculator initialized with elemental matrix")

    def calculate_damage(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        base_damage: float,
        damage_type: DamageType,
        action: CombatAction,
    ) -> DamageResult:
        """
        Calculate final damage with all modifiers applied.

        Damage Formula:
        1. Base damage from ability/attack
        2. Apply attacker's attack power scaling
        3. Apply critical hit multiplier if applicable
        4. Apply elemental effectiveness
        5. Apply target's defense and resistances
        6. Apply status effect modifiers
        7. Apply random variance
        8. Calculate final damage and effects

        Args:
            attacker: Character performing the attack
            target: Character receiving the damage
            base_damage: Base damage value
            damage_type: Type of damage being dealt
            action: Combat action being performed

        Returns:
            DamageResult with all calculations and effects
        """
        # Step 1: Initialize result
        result = DamageResult(
            base_damage=base_damage,
            final_damage=0.0,
            damage_type=damage_type,
            is_critical=False,
            resistances_applied={},
            status_effects_applied=[],
            blocked=False,
            absorbed=False,
        )

        # Step 2: Apply attacker scaling
        scaled_damage = self._apply_attacker_scaling(attacker, base_damage, action)

        # Step 3: Check for critical hit
        is_critical, crit_multiplier = self.calculate_critical_hit(
            attacker, target, action
        )
        result.is_critical = is_critical

        if is_critical:
            scaled_damage *= crit_multiplier
            logger.debug(f"Critical hit! Damage multiplied by {crit_multiplier}")

        # Step 4: Apply elemental effectiveness
        elemental_multiplier = self._get_elemental_effectiveness(
            attacker, target, damage_type
        )
        scaled_damage *= elemental_multiplier

        # Step 5: Apply target defenses
        defended_damage = self._apply_target_defenses(
            target, scaled_damage, damage_type, result
        )

        # Step 6: Apply status effect modifiers
        modified_damage = self._apply_status_modifiers(
            attacker, target, defended_damage, damage_type, result
        )

        # Step 7: Apply random variance
        final_damage = self._apply_damage_variance(modified_damage)

        # Step 8: Ensure minimum damage
        final_damage = max(1.0, final_damage)  # Minimum 1 damage

        result.final_damage = final_damage

        logger.debug(
            f"Damage calculation: {base_damage} -> {final_damage} "
            f"(type: {damage_type.value}, critical: {is_critical})"
        )

        return result

    def calculate_critical_hit(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        action: CombatAction,
    ) -> Tuple[bool, float]:
        """
        Calculate critical hit chance and multiplier.

        Critical hit formula:
        - Base rate: 5%
        - Modified by attacker's stats and abilities
        - Some abilities have guaranteed crits
        - Speed affects critical chance

        Args:
            attacker: Attacking character
            target: Target character
            action: Combat action

        Returns:
            Tuple of (is_critical, multiplier)
        """
        # Base critical rate
        crit_rate = self._base_critical_rate
        crit_multiplier = self._critical_multiplier

        # Get attacker stats if available
        if hasattr(attacker, "stats"):
            stats = attacker.stats

            # Speed affects critical chance (every 10 speed = +1% crit)
            speed_bonus = getattr(stats, "speed", 50) / 1000.0
            crit_rate += speed_bonus

            # Level affects critical chance slightly
            level_bonus = getattr(stats, "level", 1) * 0.001
            crit_rate += level_bonus

        # Check for ability-specific critical modifiers
        if action.ability_name:
            ability_crit_bonus = self._get_ability_critical_bonus(
                attacker, action.ability_name
            )
            crit_rate += ability_crit_bonus

        # Some abilities guarantee critical hits
        if self._is_guaranteed_critical(attacker, action):
            return True, crit_multiplier * 1.5  # Enhanced crit for guaranteed

        # Roll for critical hit
        is_critical = random.random() < crit_rate

        # Enhanced critical multiplier for high-level characters
        if is_critical and hasattr(attacker, "stats"):
            level = getattr(attacker.stats, "level", 1)
            if level >= 10:
                crit_multiplier += 0.1 * (level // 10)

        return is_critical, crit_multiplier

    def apply_resistances(
        self, target: ICombatParticipant, damage: float, damage_type: DamageType
    ) -> float:
        """
        Apply damage resistances based on target's properties.

        Args:
            target: Target character
            damage: Incoming damage
            damage_type: Type of damage

        Returns:
            Damage after resistances
        """
        resistance_multiplier = 1.0

        # Get character-specific resistances
        if hasattr(target, "get_elemental_affinity"):
            target_element = target.get_elemental_affinity()

            # Characters resist their own element
            if damage_type.value == target_element:
                resistance_multiplier *= 0.5  # 50% resistance
                logger.debug(f"Applied elemental resistance: {target_element}")

        # Apply defense-based resistance
        if hasattr(target, "stats"):
            defense = getattr(target.stats, "defense", 0)
            # Defense reduces damage by up to 50%
            defense_reduction = min(0.5, defense / 200.0)
            resistance_multiplier *= 1.0 - defense_reduction

        return damage * resistance_multiplier

    def calculate_elemental_effectiveness(
        self, attacker_element: str, target_element: str
    ) -> float:
        """
        Calculate elemental effectiveness multiplier.

        Args:
            attacker_element: Attacker's elemental affinity
            target_element: Target's elemental affinity

        Returns:
            Effectiveness multiplier
        """
        return self._elemental_effectiveness.get(
            (attacker_element, target_element), 1.0
        )

    def _initialize_elemental_matrix(self) -> Dict[Tuple[str, str], float]:
        """Initialize elemental effectiveness matrix."""
        # Effectiveness matrix: (attacker_element, target_element) -> multiplier
        return {
            # Atomic effectiveness
            ("atomic", "thunder"): 1.2,  # Atomic > Thunder
            ("atomic", "heat"): 0.8,  # Atomic < Heat
            ("atomic", "atomic"): 0.5,  # Atomic resists Atomic
            # Thunder effectiveness
            ("thunder", "heat"): 1.3,  # Thunder > Heat
            ("thunder", "atomic"): 0.9,  # Thunder < Atomic
            ("thunder", "thunder"): 0.5,  # Thunder resists Thunder
            # Heat effectiveness
            ("heat", "atomic"): 1.1,  # Heat > Atomic
            ("heat", "thunder"): 0.7,  # Heat < Thunder
            ("heat", "heat"): 0.5,  # Heat resists Heat
            # Physical damage
            ("physical", "atomic"): 1.0,
            ("physical", "thunder"): 1.0,
            ("physical", "heat"): 1.0,
            # Special interactions
            ("atomic", "physical"): 1.1,
            ("thunder", "physical"): 1.0,
            ("heat", "physical"): 0.9,
        }

    def _apply_attacker_scaling(
        self, attacker: ICombatParticipant, base_damage: float, action: CombatAction
    ) -> float:
        """Apply attacker's stats to scale damage."""
        if not hasattr(attacker, "stats"):
            return base_damage

        stats = attacker.stats
        attack_power = getattr(stats, "attack_power", 50)
        level = getattr(stats, "level", 1)

        # Scale damage based on attack power (50 is baseline)
        attack_scaling = attack_power / 50.0

        # Level provides minor scaling
        level_scaling = 1.0 + (level - 1) * 0.02  # 2% per level

        return base_damage * attack_scaling * level_scaling

    def _get_elemental_effectiveness(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        damage_type: DamageType,
    ) -> float:
        """Get elemental effectiveness between attacker and target."""
        # For non-elemental damage, return neutral effectiveness
        if damage_type == DamageType.PHYSICAL:
            return 1.0

        attacker_element = "physical"
        target_element = "physical"

        if hasattr(attacker, "get_elemental_affinity"):
            attacker_element = attacker.get_elemental_affinity()

        if hasattr(target, "get_elemental_affinity"):
            target_element = target.get_elemental_affinity()

        return self.calculate_elemental_effectiveness(attacker_element, target_element)

    def _apply_target_defenses(
        self,
        target: ICombatParticipant,
        damage: float,
        damage_type: DamageType,
        result: DamageResult,
    ) -> float:
        """Apply target's defensive capabilities."""
        # Apply basic resistances
        defended_damage = self.apply_resistances(target, damage, damage_type)

        # Track resistance application
        if defended_damage < damage:
            resistance_percent = (damage - defended_damage) / damage
            result.resistances_applied[damage_type.value] = resistance_percent

        # Check for damage blocking (shields, etc.)
        if self._check_damage_blocking(target, damage_type):
            result.blocked = True
            return 0.0

        # Check for damage absorption
        if self._check_damage_absorption(target, damage_type):
            result.absorbed = True
            return 0.0

        return defended_damage

    def _apply_status_modifiers(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        damage: float,
        damage_type: DamageType,
        result: DamageResult,
    ) -> float:
        """Apply status effect modifiers to damage."""
        modified_damage = damage

        # Check for attacker buffs
        if hasattr(attacker, "get_active_status_effects"):
            for effect in attacker.get_active_status_effects():
                if effect.effect_type.value == "enraged":
                    modified_damage *= 1.5
                    logger.debug("Applied enraged damage bonus")

        # Check for target debuffs
        if hasattr(target, "get_active_status_effects"):
            for effect in target.get_active_status_effects():
                if effect.effect_type.value == "vulnerable":
                    modified_damage *= 1.3
                    logger.debug("Applied vulnerable damage increase")

        return modified_damage

    def _apply_damage_variance(self, damage: float) -> float:
        """Apply random variance to damage for natural feel."""
        variance = random.uniform(-self._damage_variance, self._damage_variance)
        return damage * (1.0 + variance)

    def _get_ability_critical_bonus(
        self, attacker: ICombatParticipant, ability_name: str
    ) -> float:
        """Get critical hit bonus for specific abilities."""
        # Some abilities have higher critical rates
        high_crit_abilities = {
            "atomic_breath": 0.1,  # +10% crit for Godzilla's atomic breath
            "thunder_fist": 0.15,  # +15% crit for Kong's thunder fist
            "heat_dash": 0.2,  # +20% crit for Suko's heat dash
        }

        return high_crit_abilities.get(ability_name, 0.0)

    def _is_guaranteed_critical(
        self, attacker: ICombatParticipant, action: CombatAction
    ) -> bool:
        """Check if action guarantees a critical hit."""
        # Ultimate abilities often guarantee crits
        if hasattr(attacker, "get_ability"):
            ability = attacker.get_ability(action.ability_name)
            if ability and hasattr(ability, "metadata"):
                return ability.metadata.ability_type.value == "ULTIMATE"

        return False

    def _check_damage_blocking(
        self, target: ICombatParticipant, damage_type: DamageType
    ) -> bool:
        """Check if target can block this damage type."""
        # Check for shield effects
        if hasattr(target, "get_active_status_effects"):
            for effect in target.get_active_status_effects():
                if effect.effect_type.value == "shielded":
                    return True

        return False

    def _check_damage_absorption(
        self, target: ICombatParticipant, damage_type: DamageType
    ) -> bool:
        """Check if target can absorb this damage type."""
        # Some characters can absorb their own element
        if hasattr(target, "get_elemental_affinity"):
            target_element = target.get_elemental_affinity()
            if damage_type.value == target_element:
                # 10% chance to absorb same-element damage
                return random.random() < 0.1

        return False

    def get_damage_preview(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        base_damage: float,
        damage_type: DamageType,
    ) -> Dict[str, Any]:
        """
        Get damage preview without applying variance.

        Useful for UI to show expected damage ranges.

        Returns:
            Dictionary with min, max, and average expected damage
        """
        # Calculate base damage without variance
        temp_action = CombatAction(
            action_id="preview",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        # Calculate multiple times to get range
        damages = []
        for _ in range(100):
            result = self.calculate_damage(
                attacker, target, base_damage, damage_type, temp_action
            )
            damages.append(result.final_damage)

        return {
            "min_damage": min(damages),
            "max_damage": max(damages),
            "average_damage": sum(damages) / len(damages),
            "critical_chance": self.calculate_critical_hit(
                attacker, target, temp_action
            )[0],
        }
