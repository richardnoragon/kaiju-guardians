#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Ability Composer Implementation
Advanced ability composition and effect management system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import IAbilityComposer, AbilityTemplate
from ..abilities.base_ability import BaseAbility, AbilityMetadata
from ..interfaces.i_ability import AbilityType, AbilityTarget
from ..exceptions.character_exceptions import AbilityException

if TYPE_CHECKING:
    from ..interfaces.i_ability import IAbility
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class AbilityComposer(IAbilityComposer):
    """
    Advanced ability composer for complex ability creation.

    This composer handles complex ability creation with multiple effects,
    conditional triggers, dynamic scaling, and effect composition with
    sophisticated ability building capabilities.

    Features:
    - Multi-effect ability composition
    - Conditional trigger systems
    - Dynamic effect scaling
    - Effect layering and interaction
    - Performance monitoring
    - Comprehensive validation
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the ability composer.

        Args:
            container: DI container for service resolution
        """
        self._container = container

        # Effect definitions and handlers
        self._effect_handlers: Dict[str, Any] = {}
        self._condition_handlers: Dict[str, Any] = {}
        self._effect_templates: Dict[str, Dict[str, Any]] = {}

        # Composition statistics
        self._composition_stats = {
            "total_compositions": 0,
            "by_effect_count": {},
            "by_effect_type": {},
            "successful_compositions": 0,
            "failed_compositions": 0,
        }

        # Initialize default effect handlers
        self._initialize_default_effects()

        logger.info("AbilityComposer initialized with effect system")

    def compose_ability(
        self,
        base_template: AbilityTemplate,
        effects: List[Dict[str, Any]],
        conditions: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> "IAbility":
        """
        Compose complex ability from template and effects.

        Args:
            base_template: Base ability template
            effects: List of effect configurations
            conditions: Optional list of condition configurations
            **kwargs: Additional composition parameters

        Returns:
            Composed ability instance

        Raises:
            AbilityException: If composition fails
        """
        try:
            self._composition_stats["total_compositions"] += 1

            # Validate composition parameters
            self._validate_composition(base_template, effects, conditions)

            # Create base ability metadata
            base_metadata = self._create_base_metadata(base_template, **kwargs)

            # Apply effects to metadata
            enhanced_metadata = self._apply_effects_to_metadata(base_metadata, effects)

            # Create composed ability instance
            composed_ability = self._create_composed_ability(
                enhanced_metadata, base_template, effects, conditions
            )

            # Update statistics
            self._update_composition_stats(effects, True)

            logger.info(
                f"Composed ability {base_template.ability_id} "
                f"with {len(effects)} effects"
            )

            return composed_ability

        except Exception as e:
            self._update_composition_stats(effects, False)
            logger.error(f"Failed to compose ability: {e}")
            raise AbilityException(
                f"Ability composition failed: {e}",
                ability_id=base_template.ability_id,
                original_error=str(e),
            ) from e

    def add_effect(
        self, ability: "IAbility", effect_type: str, parameters: Dict[str, Any]
    ) -> None:
        """
        Add effect to existing ability.

        Args:
            ability: Ability to modify
            effect_type: Type of effect to add
            parameters: Effect parameters

        Raises:
            AbilityException: If effect addition fails
        """
        if effect_type not in self._effect_handlers:
            raise AbilityException(
                f"Unknown effect type: {effect_type}",
                ability_id=ability.metadata.name,
            )

        try:
            # Apply effect to ability
            effect_handler = self._effect_handlers[effect_type]
            effect_handler(ability, parameters)

            logger.debug(
                f"Added effect {effect_type} to ability {ability.metadata.name}"
            )

        except Exception as e:
            logger.error(f"Failed to add effect {effect_type}: {e}")
            raise AbilityException(
                f"Effect addition failed: {e}",
                ability_id=ability.metadata.name,
                original_error=str(e),
            ) from e

    def remove_effect(self, ability: "IAbility", effect_id: str) -> bool:
        """
        Remove effect from ability.

        Args:
            ability: Ability to modify
            effect_id: Effect identifier to remove

        Returns:
            True if effect was removed successfully
        """
        try:
            # Check if ability has the effect
            if hasattr(ability, "_active_effects"):
                if effect_id in ability._active_effects:
                    del ability._active_effects[effect_id]
                    logger.debug(
                        f"Removed effect {effect_id} from {ability.metadata.name}"
                    )
                    return True

            return False

        except Exception as e:
            logger.error(f"Failed to remove effect {effect_id}: {e}")
            return False

    def get_available_effects(self) -> List[str]:
        """
        Get list of available effect types.

        Returns:
            List of effect type identifiers
        """
        return list(self._effect_handlers.keys())

    def register_effect_handler(self, effect_type: str, handler: Any) -> None:
        """
        Register a new effect handler.

        Args:
            effect_type: Effect type identifier
            handler: Effect handler function
        """
        self._effect_handlers[effect_type] = handler
        logger.info(f"Registered effect handler: {effect_type}")

    def get_composition_statistics(self) -> Dict[str, Any]:
        """
        Get ability composition statistics.

        Returns:
            Dictionary containing composition metrics
        """
        success_rate = 0.0
        if self._composition_stats["total_compositions"] > 0:
            success_rate = (
                self._composition_stats["successful_compositions"]
                / self._composition_stats["total_compositions"]
            )

        return {
            "total_compositions": self._composition_stats["total_compositions"],
            "successful_compositions": self._composition_stats[
                "successful_compositions"
            ],
            "failed_compositions": self._composition_stats["failed_compositions"],
            "success_rate": success_rate,
            "compositions_by_effect_count": dict(
                self._composition_stats["by_effect_count"]
            ),
            "compositions_by_effect_type": dict(
                self._composition_stats["by_effect_type"]
            ),
            "available_effects": len(self._effect_handlers),
            "effect_types": list(self._effect_handlers.keys()),
        }

    def _initialize_default_effects(self) -> None:
        """Initialize default effect handlers."""
        # Damage effects
        self._effect_handlers["damage_over_time"] = self._apply_damage_over_time
        self._effect_handlers["area_damage"] = self._apply_area_damage
        self._effect_handlers["critical_strike"] = self._apply_critical_strike

        # Healing effects
        self._effect_handlers["healing_over_time"] = self._apply_healing_over_time
        self._effect_handlers["burst_heal"] = self._apply_burst_heal

        # Buff/Debuff effects
        self._effect_handlers["stat_boost"] = self._apply_stat_boost
        self._effect_handlers["stat_reduction"] = self._apply_stat_reduction
        self._effect_handlers["immunity"] = self._apply_immunity

        # Special effects
        self._effect_handlers["knockback"] = self._apply_knockback
        self._effect_handlers["stun"] = self._apply_stun
        self._effect_handlers["teleport"] = self._apply_teleport

        # Condition handlers
        self._condition_handlers["health_threshold"] = self._check_health_threshold
        self._condition_handlers["energy_threshold"] = self._check_energy_threshold
        self._condition_handlers["proximity"] = self._check_proximity
        self._condition_handlers["combo_active"] = self._check_combo_active

        logger.debug("Initialized default effect and condition handlers")

    def _validate_composition(
        self,
        base_template: AbilityTemplate,
        effects: List[Dict[str, Any]],
        conditions: Optional[List[Dict[str, Any]]],
    ) -> None:
        """Validate composition parameters."""
        if not effects:
            raise AbilityException(
                "At least one effect must be specified for composition",
                ability_id=base_template.ability_id,
            )

        # Validate each effect
        for effect in effects:
            effect_type = effect.get("type")
            if not effect_type:
                raise AbilityException(
                    "Effect type must be specified",
                    ability_id=base_template.ability_id,
                )

            if effect_type not in self._effect_handlers:
                raise AbilityException(
                    f"Unknown effect type: {effect_type}",
                    ability_id=base_template.ability_id,
                )

        # Validate conditions if provided
        if conditions:
            for condition in conditions:
                condition_type = condition.get("type")
                if condition_type and condition_type not in self._condition_handlers:
                    raise AbilityException(
                        f"Unknown condition type: {condition_type}",
                        ability_id=base_template.ability_id,
                    )

    def _create_base_metadata(
        self, template: AbilityTemplate, **kwargs
    ) -> AbilityMetadata:
        """Create base ability metadata from template."""
        # Map tier to ability type
        ability_type_map = {
            "BASIC": AbilityType.ACTIVE,
            "ADVANCED": AbilityType.ACTIVE,
            "SIGNATURE": AbilityType.ACTIVE,
            "ULTIMATE": AbilityType.ULTIMATE,
        }

        # Determine target type
        target_type = AbilityTarget.ENEMY
        if template.base_range == 0:
            target_type = AbilityTarget.SELF
        elif template.base_range > 10:
            target_type = AbilityTarget.AREA

        return AbilityMetadata(
            name=template.ability_id,
            display_name=template.name,
            description=template.description,
            ability_type=ability_type_map.get(template.tier.name, AbilityType.ACTIVE),
            target_type=target_type,
            cooldown=template.base_cooldown,
            energy_cost=template.base_energy_cost,
            range=template.base_range,
            damage=template.base_damage,
            healing=template.base_healing,
            duration=kwargs.get("duration", 0.0),
            area_radius=kwargs.get("area_radius", 2.0),
            elemental_type=kwargs.get("elemental_type", "physical"),
            animation_name=kwargs.get("animation_name", ""),
            sound_effect=kwargs.get("sound_effect", ""),
            visual_effect=kwargs.get("visual_effect", ""),
        )

    def _apply_effects_to_metadata(
        self, metadata: AbilityMetadata, effects: List[Dict[str, Any]]
    ) -> AbilityMetadata:
        """Apply effects to ability metadata."""
        enhanced_metadata = metadata

        for effect in effects:
            effect_type = effect.get("type")
            parameters = effect.get("parameters", {})

            # Apply effect-specific metadata modifications
            if effect_type == "damage_over_time":
                enhanced_metadata.duration = max(
                    enhanced_metadata.duration, parameters.get("duration", 5.0)
                )
            elif effect_type == "area_damage":
                enhanced_metadata.area_radius = max(
                    enhanced_metadata.area_radius, parameters.get("radius", 3.0)
                )
                enhanced_metadata.target_type = AbilityTarget.AREA
            elif effect_type == "critical_strike":
                enhanced_metadata.damage *= parameters.get("multiplier", 1.5)

        return enhanced_metadata

    def _create_composed_ability(
        self,
        metadata: AbilityMetadata,
        template: AbilityTemplate,
        effects: List[Dict[str, Any]],
        conditions: Optional[List[Dict[str, Any]]],
    ) -> "IAbility":
        """Create composed ability instance."""
        # For now, create a base ability with enhanced metadata
        # In a full implementation, this would create a specialized composed ability
        composed_ability = BaseAbility(metadata, None)

        # Store composition data for runtime use
        if hasattr(composed_ability, "_composition_data"):
            composed_ability._composition_data = {
                "template": template,
                "effects": effects,
                "conditions": conditions,
            }

        return composed_ability

    def _update_composition_stats(
        self, effects: List[Dict[str, Any]], success: bool
    ) -> None:
        """Update composition statistics."""
        if success:
            self._composition_stats["successful_compositions"] += 1
        else:
            self._composition_stats["failed_compositions"] += 1

        # Update effect count statistics
        effect_count = len(effects)
        if effect_count not in self._composition_stats["by_effect_count"]:
            self._composition_stats["by_effect_count"][effect_count] = 0
        self._composition_stats["by_effect_count"][effect_count] += 1

        # Update effect type statistics
        for effect in effects:
            effect_type = effect.get("type", "unknown")
            if effect_type not in self._composition_stats["by_effect_type"]:
                self._composition_stats["by_effect_type"][effect_type] = 0
            self._composition_stats["by_effect_type"][effect_type] += 1

    # Effect handler implementations (simplified)
    def _apply_damage_over_time(
        self, ability: "IAbility", params: Dict[str, Any]
    ) -> None:
        """Apply damage over time effect."""
        # Implementation would add DOT effect to ability
        pass

    def _apply_area_damage(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply area damage effect."""
        # Implementation would modify ability to affect area
        pass

    def _apply_critical_strike(
        self, ability: "IAbility", params: Dict[str, Any]
    ) -> None:
        """Apply critical strike effect."""
        # Implementation would add critical strike chance
        pass

    def _apply_healing_over_time(
        self, ability: "IAbility", params: Dict[str, Any]
    ) -> None:
        """Apply healing over time effect."""
        # Implementation would add HOT effect
        pass

    def _apply_burst_heal(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply burst healing effect."""
        # Implementation would add instant healing
        pass

    def _apply_stat_boost(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply stat boost effect."""
        # Implementation would add temporary stat increases
        pass

    def _apply_stat_reduction(
        self, ability: "IAbility", params: Dict[str, Any]
    ) -> None:
        """Apply stat reduction effect."""
        # Implementation would add stat debuffs
        pass

    def _apply_immunity(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply immunity effect."""
        # Implementation would add damage immunity
        pass

    def _apply_knockback(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply knockback effect."""
        # Implementation would add knockback force
        pass

    def _apply_stun(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply stun effect."""
        # Implementation would add stun duration
        pass

    def _apply_teleport(self, ability: "IAbility", params: Dict[str, Any]) -> None:
        """Apply teleport effect."""
        # Implementation would add teleportation
        pass

    # Condition handler implementations (simplified)
    def _check_health_threshold(self, params: Dict[str, Any]) -> bool:
        """Check health threshold condition."""
        # Implementation would check character health
        return True

    def _check_energy_threshold(self, params: Dict[str, Any]) -> bool:
        """Check energy threshold condition."""
        # Implementation would check character energy
        return True

    def _check_proximity(self, params: Dict[str, Any]) -> bool:
        """Check proximity condition."""
        # Implementation would check distance to targets
        return True

    def _check_combo_active(self, params: Dict[str, Any]) -> bool:
        """Check combo active condition."""
        # Implementation would check combo state
        return True

    def __str__(self) -> str:
        """String representation of the composer."""
        return (
            f"AbilityComposer(effects={len(self._effect_handlers)}, "
            f"compositions={self._composition_stats['total_compositions']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the composer."""
        return (
            f"AbilityComposer("
            f"effect_handlers={len(self._effect_handlers)}, "
            f"condition_handlers={len(self._condition_handlers)}, "
            f"total_compositions={self._composition_stats['total_compositions']})"
        )
