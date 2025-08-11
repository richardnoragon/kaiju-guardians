#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Status Effect Manager Implementation
Comprehensive status effect management with duration tracking and stacking.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import time
from typing import Dict, List, Optional, Set
from collections import defaultdict

from ..interfaces.i_combat_system import (
    IStatusEffectManager,
    StatusEffect,
    StatusEffectType,
    ICombatParticipant,
)

logger = logging.getLogger(__name__)


class StatusEffectManager(IStatusEffectManager):
    """
    Advanced status effect management system.

    Features:
    - Duration-based effect tracking
    - Effect stacking and intensity management
    - Automatic expiration handling
    - Stat modifier application
    - Tick damage processing
    - Effect immunity and resistance
    - Priority-based effect resolution
    """

    def __init__(self):
        """Initialize status effect manager."""
        # Active effects by target ID
        self._active_effects: Dict[str, List[StatusEffect]] = defaultdict(list)

        # Effect stacking rules
        self._stackable_effects: Set[StatusEffectType] = {
            StatusEffectType.BURNING,
            StatusEffectType.POISONED,
            StatusEffectType.REGENERATING,
        }

        # Effect immunities by type
        self._effect_immunities: Dict[str, Set[StatusEffectType]] = {}

        # Effect priorities for resolution order
        self._effect_priorities = {
            StatusEffectType.STUNNED: 10,
            StatusEffectType.FROZEN: 9,
            StatusEffectType.CONFUSED: 8,
            StatusEffectType.SLOWED: 7,
            StatusEffectType.HASTED: 6,
            StatusEffectType.ENRAGED: 5,
            StatusEffectType.SHIELDED: 4,
            StatusEffectType.BURNING: 3,
            StatusEffectType.POISONED: 2,
            StatusEffectType.REGENERATING: 1,
        }

        logger.info("StatusEffectManager initialized")

    def apply_effect(self, effect: StatusEffect) -> bool:
        """
        Apply status effect to target.

        Args:
            effect: Status effect to apply

        Returns:
            True if effect was applied successfully
        """
        target_id = effect.target_id

        # Check for immunity
        if self._is_immune_to_effect(target_id, effect.effect_type):
            logger.debug(f"Target {target_id} is immune to {effect.effect_type.value}")
            return False

        # Handle effect stacking
        if effect.effect_type in self._stackable_effects:
            self._stack_effect(effect)
        else:
            self._replace_or_refresh_effect(effect)

        logger.info(
            f"Applied {effect.effect_type.value} to {target_id} "
            f"(duration: {effect.duration}s, intensity: {effect.intensity})"
        )

        return True

    def remove_effect(self, target_id: str, effect_id: str) -> bool:
        """
        Remove specific status effect.

        Args:
            target_id: ID of target character
            effect_id: ID of effect to remove

        Returns:
            True if effect was removed
        """
        if target_id not in self._active_effects:
            return False

        effects = self._active_effects[target_id]
        for i, effect in enumerate(effects):
            if effect.effect_id == effect_id:
                removed_effect = effects.pop(i)
                logger.info(
                    f"Removed {removed_effect.effect_type.value} " f"from {target_id}"
                )
                return True

        return False

    def update_effects(self, delta_time: float) -> List[StatusEffect]:
        """
        Update all effects and return expired ones.

        Args:
            delta_time: Time elapsed since last update

        Returns:
            List of expired effects
        """
        expired_effects = []
        current_time = time.time()

        for target_id, effects in self._active_effects.items():
            # Process each effect
            for effect in effects[:]:  # Copy list to allow modification
                # Update duration
                effect.duration -= delta_time

                # Process tick damage
                if effect.tick_damage > 0:
                    self._process_tick_damage(effect, delta_time)

                # Check for expiration
                if effect.duration <= 0:
                    effects.remove(effect)
                    expired_effects.append(effect)
                    logger.debug(
                        f"Effect {effect.effect_type.value} expired on " f"{target_id}"
                    )

        # Clean up empty effect lists
        self._active_effects = {
            target_id: effects
            for target_id, effects in self._active_effects.items()
            if effects
        }

        return expired_effects

    def get_active_effects(self, target_id: str) -> List[StatusEffect]:
        """
        Get all active effects on target.

        Args:
            target_id: ID of target character

        Returns:
            List of active status effects
        """
        effects = self._active_effects.get(target_id, [])

        # Sort by priority for consistent ordering
        return sorted(
            effects,
            key=lambda e: self._effect_priorities.get(e.effect_type, 0),
            reverse=True,
        )

    def clear_effects(self, target_id: str) -> int:
        """
        Clear all effects from target.

        Args:
            target_id: ID of target character

        Returns:
            Number of effects cleared
        """
        if target_id not in self._active_effects:
            return 0

        effect_count = len(self._active_effects[target_id])
        del self._active_effects[target_id]

        logger.info(f"Cleared {effect_count} effects from {target_id}")
        return effect_count

    def get_stat_modifiers(self, target_id: str) -> Dict[str, float]:
        """
        Get combined stat modifiers from all active effects.

        Args:
            target_id: ID of target character

        Returns:
            Dictionary of stat modifiers
        """
        combined_modifiers = defaultdict(float)

        for effect in self.get_active_effects(target_id):
            if effect.stat_modifiers:
                for stat, modifier in effect.stat_modifiers.items():
                    # Apply intensity scaling
                    scaled_modifier = modifier * effect.intensity
                    combined_modifiers[stat] += scaled_modifier

        return dict(combined_modifiers)

    def has_effect_type(self, target_id: str, effect_type: StatusEffectType) -> bool:
        """
        Check if target has specific effect type.

        Args:
            target_id: ID of target character
            effect_type: Type of effect to check for

        Returns:
            True if target has the effect type
        """
        for effect in self.get_active_effects(target_id):
            if effect.effect_type == effect_type:
                return True
        return False

    def get_effect_intensity(
        self, target_id: str, effect_type: StatusEffectType
    ) -> float:
        """
        Get total intensity of specific effect type.

        Args:
            target_id: ID of target character
            effect_type: Type of effect

        Returns:
            Total intensity of effect type
        """
        total_intensity = 0.0

        for effect in self.get_active_effects(target_id):
            if effect.effect_type == effect_type:
                total_intensity += effect.intensity

        return total_intensity

    def set_immunity(
        self, target_id: str, effect_types: List[StatusEffectType]
    ) -> None:
        """
        Set effect immunities for target.

        Args:
            target_id: ID of target character
            effect_types: List of effect types to be immune to
        """
        self._effect_immunities[target_id] = set(effect_types)
        logger.info(
            f"Set immunities for {target_id}: " f"{[e.value for e in effect_types]}"
        )

    def remove_immunity(self, target_id: str, effect_type: StatusEffectType) -> None:
        """
        Remove specific immunity from target.

        Args:
            target_id: ID of target character
            effect_type: Effect type to remove immunity for
        """
        if target_id in self._effect_immunities:
            self._effect_immunities[target_id].discard(effect_type)

    def _is_immune_to_effect(
        self, target_id: str, effect_type: StatusEffectType
    ) -> bool:
        """Check if target is immune to effect type."""
        immunities = self._effect_immunities.get(target_id, set())
        return effect_type in immunities

    def _stack_effect(self, new_effect: StatusEffect) -> None:
        """Stack effect with existing effects of same type."""
        target_id = new_effect.target_id
        effects = self._active_effects[target_id]

        # Find existing effects of same type
        same_type_effects = [
            e for e in effects if e.effect_type == new_effect.effect_type
        ]

        if same_type_effects:
            # Stack with existing effect
            existing = same_type_effects[0]
            existing.intensity += new_effect.intensity
            existing.duration = max(existing.duration, new_effect.duration)

            # Combine tick damage
            if new_effect.tick_damage > 0:
                existing.tick_damage += new_effect.tick_damage

            logger.debug(
                f"Stacked {new_effect.effect_type.value} on {target_id} "
                f"(new intensity: {existing.intensity})"
            )
        else:
            # Add as new effect
            effects.append(new_effect)

    def _replace_or_refresh_effect(self, new_effect: StatusEffect) -> None:
        """Replace or refresh non-stackable effect."""
        target_id = new_effect.target_id
        effects = self._active_effects[target_id]

        # Find existing effect of same type
        for i, existing in enumerate(effects):
            if existing.effect_type == new_effect.effect_type:
                # Replace with new effect if it's stronger or longer
                if (
                    new_effect.intensity >= existing.intensity
                    or new_effect.duration > existing.duration
                ):
                    effects[i] = new_effect
                    logger.debug(
                        f"Replaced {new_effect.effect_type.value} on " f"{target_id}"
                    )
                else:
                    # Refresh duration if new effect is weaker
                    existing.duration = max(existing.duration, new_effect.duration)
                    logger.debug(
                        f"Refreshed {new_effect.effect_type.value} on " f"{target_id}"
                    )
                return

        # Add as new effect if none exists
        effects.append(new_effect)

    def _process_tick_damage(self, effect: StatusEffect, delta_time: float) -> None:
        """Process tick damage for effect."""
        # Calculate damage for this tick
        damage_per_second = effect.tick_damage * effect.intensity
        tick_damage = damage_per_second * delta_time

        if tick_damage > 0:
            logger.debug(
                f"Tick damage: {tick_damage} from "
                f"{effect.effect_type.value} on {effect.target_id}"
            )

            # Note: Actual damage application would be handled by combat system
            # This just logs the damage that should be applied

    def create_effect(
        self,
        effect_type: StatusEffectType,
        source_id: str,
        target_id: str,
        duration: float,
        intensity: float = 1.0,
        tick_damage: float = 0.0,
        stat_modifiers: Optional[Dict[str, float]] = None,
    ) -> StatusEffect:
        """
        Create a new status effect with auto-generated ID.

        Args:
            effect_type: Type of status effect
            source_id: ID of effect source
            target_id: ID of effect target
            duration: Effect duration in seconds
            intensity: Effect intensity multiplier
            tick_damage: Damage per second
            stat_modifiers: Stat modifiers to apply

        Returns:
            Created StatusEffect instance
        """
        effect_id = f"{effect_type.value}_{source_id}_{target_id}_{time.time()}"

        return StatusEffect(
            effect_id=effect_id,
            effect_type=effect_type,
            source_id=source_id,
            target_id=target_id,
            duration=duration,
            intensity=intensity,
            tick_damage=tick_damage,
            stat_modifiers=stat_modifiers or {},
        )

    def get_effect_summary(self, target_id: str) -> Dict[str, any]:
        """
        Get summary of all effects on target.

        Args:
            target_id: ID of target character

        Returns:
            Dictionary with effect summary
        """
        effects = self.get_active_effects(target_id)

        summary = {
            "total_effects": len(effects),
            "effect_types": [e.effect_type.value for e in effects],
            "stat_modifiers": self.get_stat_modifiers(target_id),
            "total_tick_damage": sum(e.tick_damage * e.intensity for e in effects),
            "debuffs": len(
                [
                    e
                    for e in effects
                    if e.effect_type
                    in {
                        StatusEffectType.BURNING,
                        StatusEffectType.STUNNED,
                        StatusEffectType.POISONED,
                        StatusEffectType.FROZEN,
                        StatusEffectType.CONFUSED,
                        StatusEffectType.SLOWED,
                    }
                ]
            ),
            "buffs": len(
                [
                    e
                    for e in effects
                    if e.effect_type
                    in {
                        StatusEffectType.HASTED,
                        StatusEffectType.SHIELDED,
                        StatusEffectType.REGENERATING,
                        StatusEffectType.ENRAGED,
                    }
                ]
            ),
        }

        return summary
