#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Ability Factory Implementation
Comprehensive factory for creating character abilities with scaling and validation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import (
    IAbilityFactory,
    CharacterType,
    AbilityTemplate,
    AbilityTier,
)
from ..abilities.base_ability import BaseAbility, AbilityMetadata
from ..interfaces.i_ability import AbilityType, AbilityTarget
from ..exceptions.character_exceptions import (
    CharacterCreationException,
    AbilityException,
)

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ..interfaces.i_ability import IAbility
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class AbilityFactory(IAbilityFactory):
    """
    Comprehensive ability factory with template-based creation.

    This factory manages ability creation with proper scaling, validation,
    and integration with character systems. Supports template-based
    configuration and dynamic ability composition.

    Features:
    - Template-based ability creation
    - Level-based scaling and progression
    - Character type validation
    - Performance monitoring
    - Comprehensive error handling
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the ability factory.

        Args:
            container: DI container for service resolution
        """
        self._container = container
        self._ability_templates: Dict[str, AbilityTemplate] = {}
        self._character_abilities: Dict[CharacterType, List[str]] = {}

        # Creation statistics
        self._creation_stats = {
            "total_created": 0,
            "by_tier": {tier: 0 for tier in AbilityTier},
            "by_character_type": {char_type: 0 for char_type in CharacterType},
        }

        # Initialize default templates
        self._initialize_default_templates()

        logger.info("AbilityFactory initialized with template system")

    def create_ability(
        self,
        ability_id: str,
        owner: "ICharacter",
        level: int = 1,
        custom_scaling: Optional[Dict[str, float]] = None,
        **kwargs,
    ) -> "IAbility":
        """
        Create an ability instance for a character.

        Args:
            ability_id: Unique ability identifier
            owner: Character that will own this ability
            level: Ability level for scaling
            custom_scaling: Optional custom scaling factors
            **kwargs: Additional ability parameters

        Returns:
            Configured ability instance

        Raises:
            AbilityException: If ability creation fails
        """
        try:
            # Get ability template
            if ability_id not in self._ability_templates:
                raise AbilityException(
                    f"Unknown ability ID: {ability_id}",
                    ability_id=ability_id,
                    character_id=owner.character_id,
                )

            template = self._ability_templates[ability_id]

            # Validate character type compatibility
            character_type = self._get_character_type(owner)
            if not self.validate_ability_for_character(ability_id, character_type):
                raise AbilityException(
                    f"Ability {ability_id} not compatible with {character_type}",
                    ability_id=ability_id,
                    character_id=owner.character_id,
                )

            # Create ability metadata with scaling
            metadata = self._create_scaled_metadata(
                template, level, custom_scaling, **kwargs
            )

            # Create ability instance
            ability = self._create_ability_instance(template, metadata, owner)

            # Update statistics
            self._update_creation_stats(template.tier, character_type)

            logger.info(
                f"Created ability {ability_id} for {owner.name} at level {level}"
            )

            return ability

        except Exception as e:
            logger.error(f"Failed to create ability {ability_id}: {e}")
            raise AbilityException(
                f"Ability creation failed: {e}",
                ability_id=ability_id,
                character_id=owner.character_id,
                original_error=str(e),
            ) from e

    def get_abilities_for_character(
        self, character_type: CharacterType, level: int = 1
    ) -> List[str]:
        """
        Get available abilities for character type at specified level.

        Args:
            character_type: Type of character
            level: Character level for ability filtering

        Returns:
            List of available ability IDs
        """
        if character_type not in self._character_abilities:
            return []

        available_abilities = []
        for ability_id in self._character_abilities[character_type]:
            template = self._ability_templates.get(ability_id)
            if template and self._is_ability_available_at_level(template, level):
                available_abilities.append(ability_id)

        return available_abilities

    def get_ability_template(self, ability_id: str) -> AbilityTemplate:
        """
        Get ability template by ID.

        Args:
            ability_id: Ability identifier

        Returns:
            Ability template

        Raises:
            ValueError: If ability ID is not found
        """
        if ability_id not in self._ability_templates:
            raise ValueError(f"No template found for ability: {ability_id}")

        return self._ability_templates[ability_id]

    def register_ability_template(
        self, ability_id: str, template: AbilityTemplate
    ) -> None:
        """
        Register a new ability template.

        Args:
            ability_id: Unique ability identifier
            template: Ability template to register
        """
        self._ability_templates[ability_id] = template

        # Update character abilities mapping
        for character_type in template.character_types:
            if character_type not in self._character_abilities:
                self._character_abilities[character_type] = []
            if ability_id not in self._character_abilities[character_type]:
                self._character_abilities[character_type].append(ability_id)

        logger.info(f"Registered ability template: {ability_id}")

    def validate_ability_for_character(
        self, ability_id: str, character_type: CharacterType
    ) -> bool:
        """
        Validate if ability can be used by character type.

        Args:
            ability_id: Ability identifier
            character_type: Character type to validate

        Returns:
            True if ability is compatible with character type
        """
        if ability_id not in self._ability_templates:
            return False

        template = self._ability_templates[ability_id]
        return character_type in template.character_types

    def get_creation_statistics(self) -> Dict[str, Any]:
        """
        Get ability creation statistics.

        Returns:
            Dictionary containing creation metrics
        """
        return {
            "total_abilities_created": self._creation_stats["total_created"],
            "abilities_by_tier": {
                tier.name: count
                for tier, count in self._creation_stats["by_tier"].items()
            },
            "abilities_by_character_type": {
                char_type.value: count
                for char_type, count in self._creation_stats[
                    "by_character_type"
                ].items()
            },
            "registered_templates": len(self._ability_templates),
            "template_ids": list(self._ability_templates.keys()),
        }

    def _initialize_default_templates(self) -> None:
        """Initialize default ability templates."""
        # Godzilla abilities
        self._register_godzilla_abilities()

        # TODO: Add Kong and Suko abilities when implemented

        logger.debug("Initialized default ability templates")

    def _register_godzilla_abilities(self) -> None:
        """Register Godzilla's ability templates."""
        # Atomic Breath
        atomic_breath_template = AbilityTemplate(
            ability_id="atomic_breath",
            name="Atomic Breath",
            description="Unleash a devastating beam of atomic energy",
            tier=AbilityTier.SIGNATURE,
            character_types=[CharacterType.GODZILLA],
            base_damage=120.0,
            base_healing=0.0,
            base_cooldown=8.0,
            base_energy_cost=40.0,
            base_range=15.0,
            scaling_factors={
                "damage": 1.2,
                "cooldown": 0.95,
                "energy_cost": 1.1,
                "range": 1.05,
            },
        )
        self.register_ability_template("atomic_breath", atomic_breath_template)

        # Tail Whip
        tail_whip_template = AbilityTemplate(
            ability_id="tail_whip",
            name="Tail Whip",
            description="Sweep enemies with a powerful tail attack",
            tier=AbilityTier.BASIC,
            character_types=[CharacterType.GODZILLA],
            base_damage=80.0,
            base_healing=0.0,
            base_cooldown=5.0,
            base_energy_cost=25.0,
            base_range=6.0,
            scaling_factors={
                "damage": 1.15,
                "cooldown": 0.98,
                "energy_cost": 1.05,
                "range": 1.02,
            },
        )
        self.register_ability_template("tail_whip", tail_whip_template)

        # Abyssal Rage
        abyssal_rage_template = AbilityTemplate(
            ability_id="abyssal_rage",
            name="Abyssal Rage",
            description="Enter a rage state with increased power and immunity",
            tier=AbilityTier.ULTIMATE,
            character_types=[CharacterType.GODZILLA],
            base_damage=50.0,  # Damage per second to nearby enemies
            base_healing=0.0,
            base_cooldown=45.0,
            base_energy_cost=80.0,
            base_range=8.0,  # Aura radius
            scaling_factors={
                "damage": 1.3,
                "cooldown": 0.92,
                "energy_cost": 1.15,
                "range": 1.1,
            },
        )
        self.register_ability_template("abyssal_rage", abyssal_rage_template)

        # Regenerative Healing
        regen_healing_template = AbilityTemplate(
            ability_id="regenerative_healing",
            name="Regenerative Healing",
            description="Continuously heal over time",
            tier=AbilityTier.BASIC,
            character_types=[CharacterType.GODZILLA],
            base_damage=0.0,
            base_healing=15.0,  # Healing per second
            base_cooldown=0.0,  # Passive ability
            base_energy_cost=0.0,
            base_range=0.0,
            scaling_factors={
                "healing": 1.25,
            },
        )
        self.register_ability_template("regenerative_healing", regen_healing_template)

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

    def _is_ability_available_at_level(
        self, template: AbilityTemplate, level: int
    ) -> bool:
        """Check if ability is available at specified level."""
        # Basic abilities available from level 1
        if template.tier == AbilityTier.BASIC:
            return level >= 1

        # Advanced abilities available from level 5
        elif template.tier == AbilityTier.ADVANCED:
            return level >= 5

        # Signature abilities available from level 3
        elif template.tier == AbilityTier.SIGNATURE:
            return level >= 3

        # Ultimate abilities available from level 10
        elif template.tier == AbilityTier.ULTIMATE:
            return level >= 10

        return True

    def _create_scaled_metadata(
        self,
        template: AbilityTemplate,
        level: int,
        custom_scaling: Optional[Dict[str, float]] = None,
        **kwargs,
    ) -> AbilityMetadata:
        """Create ability metadata with level-based scaling."""
        # Apply level scaling
        scaling_factors = template.scaling_factors.copy()
        if custom_scaling:
            scaling_factors.update(custom_scaling)

        level_multiplier = 1.0 + ((level - 1) * 0.1)

        # Calculate scaled values
        scaled_damage = template.base_damage
        if "damage" in scaling_factors:
            scaled_damage *= scaling_factors["damage"] ** (level - 1)
        scaled_damage *= level_multiplier

        scaled_healing = template.base_healing
        if "healing" in scaling_factors:
            scaled_healing *= scaling_factors["healing"] ** (level - 1)
        scaled_healing *= level_multiplier

        scaled_cooldown = template.base_cooldown
        if "cooldown" in scaling_factors:
            scaled_cooldown *= scaling_factors["cooldown"] ** (level - 1)

        scaled_energy_cost = template.base_energy_cost
        if "energy_cost" in scaling_factors:
            scaled_energy_cost *= scaling_factors["energy_cost"] ** (level - 1)

        scaled_range = template.base_range
        if "range" in scaling_factors:
            scaled_range *= scaling_factors["range"] ** (level - 1)

        # Map tier to ability type
        ability_type_map = {
            AbilityTier.BASIC: AbilityType.ACTIVE,
            AbilityTier.ADVANCED: AbilityType.ACTIVE,
            AbilityTier.SIGNATURE: AbilityType.ACTIVE,
            AbilityTier.ULTIMATE: AbilityType.ULTIMATE,
        }

        # Determine target type based on ability characteristics
        if template.base_range == 0:
            target_type = AbilityTarget.SELF
        elif template.base_range > 10:
            target_type = AbilityTarget.AREA
        else:
            target_type = AbilityTarget.ENEMY

        return AbilityMetadata(
            name=template.ability_id,
            display_name=template.name,
            description=template.description,
            ability_type=ability_type_map.get(template.tier, AbilityType.ACTIVE),
            target_type=target_type,
            cooldown=scaled_cooldown,
            energy_cost=scaled_energy_cost,
            range=scaled_range,
            damage=scaled_damage,
            healing=scaled_healing,
            duration=kwargs.get("duration", 0.0),
            area_radius=kwargs.get("area_radius", 2.0),
            elemental_type=kwargs.get("elemental_type", "physical"),
            animation_name=kwargs.get("animation_name", ""),
            sound_effect=kwargs.get("sound_effect", ""),
            visual_effect=kwargs.get("visual_effect", ""),
        )

    def _create_ability_instance(
        self,
        template: AbilityTemplate,
        metadata: AbilityMetadata,
        owner: "ICharacter",
    ) -> "IAbility":
        """Create ability instance from template and metadata."""
        # For now, create a basic ability instance
        # In a full implementation, this would create specific ability classes
        return BaseAbility(metadata, owner)

    def _update_creation_stats(
        self, tier: AbilityTier, character_type: CharacterType
    ) -> None:
        """Update creation statistics."""
        self._creation_stats["total_created"] += 1
        self._creation_stats["by_tier"][tier] += 1
        self._creation_stats["by_character_type"][character_type] += 1

    def __str__(self) -> str:
        """String representation of the factory."""
        return (
            f"AbilityFactory(templates={len(self._ability_templates)}, "
            f"created={self._creation_stats['total_created']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the factory."""
        return (
            f"AbilityFactory("
            f"templates={len(self._ability_templates)}, "
            f"total_created={self._creation_stats['total_created']}, "
            f"has_container={self._container is not None})"
        )
