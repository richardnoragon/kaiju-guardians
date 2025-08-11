#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Builder Implementation
Fluent builder pattern for complex character creation and configuration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import (
    ICharacterBuilder,
    CharacterType,
    CharacterTemplate,
    IKaijuFactory,
    IAbilityFactory,
    IProgressionFactory,
    IStatCalculator,
)
from ..base.character_stats import CharacterStats, Position
from ..exceptions.character_exceptions import (
    CharacterCreationException,
    InvalidCharacterStateException,
)

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class CharacterBuilder(ICharacterBuilder):
    """
    Fluent character builder for complex character creation.

    This builder provides a step-by-step approach to character creation
    with validation, configuration chaining, and comprehensive error
    handling. Supports template-based configuration and custom overrides.

    Features:
    - Fluent API for intuitive character building
    - Template-based configuration with custom overrides
    - Comprehensive validation at each step
    - Integration with all factory systems
    - Performance monitoring and error handling
    """

    def __init__(
        self,
        container: Optional["IContainer"] = None,
        kaiju_factory: Optional[IKaijuFactory] = None,
        ability_factory: Optional[IAbilityFactory] = None,
        progression_factory: Optional[IProgressionFactory] = None,
        stat_calculator: Optional[IStatCalculator] = None,
    ):
        """
        Initialize the character builder.

        Args:
            container: DI container for service resolution
            kaiju_factory: Factory for creating characters
            ability_factory: Factory for creating abilities
            progression_factory: Factory for progression management
            stat_calculator: Calculator for character stats
        """
        self._container = container
        self._kaiju_factory = kaiju_factory
        self._ability_factory = ability_factory
        self._progression_factory = progression_factory
        self._stat_calculator = stat_calculator

        # Builder state
        self._character_type: Optional[CharacterType] = None
        self._level: int = 1
        self._position: Optional[Position] = None
        self._abilities: List[str] = []
        self._custom_stats: Optional[CharacterStats] = None
        self._template: Optional[CharacterTemplate] = None
        self._additional_config: Dict[str, Any] = {}

        # Builder statistics
        self._build_stats = {
            "total_builds": 0,
            "successful_builds": 0,
            "failed_builds": 0,
            "by_character_type": {char_type: 0 for char_type in CharacterType},
        }

        # Resolve dependencies from container if available
        self._resolve_dependencies()

        logger.debug("CharacterBuilder initialized")

    def set_character_type(self, character_type: CharacterType) -> "ICharacterBuilder":
        """
        Set character type for building.

        Args:
            character_type: Type of character to create

        Returns:
            Builder instance for method chaining
        """
        self._character_type = character_type
        logger.debug(f"Set character type: {character_type.value}")
        return self

    def set_level(self, level: int) -> "ICharacterBuilder":
        """
        Set character level.

        Args:
            level: Character level (must be >= 1)

        Returns:
            Builder instance for method chaining

        Raises:
            ValueError: If level is invalid
        """
        if level < 1:
            raise ValueError("Character level must be >= 1")

        if level > 50:  # Reasonable maximum
            raise ValueError("Character level must be <= 50")

        self._level = level
        logger.debug(f"Set character level: {level}")
        return self

    def set_position(self, position: Position) -> "ICharacterBuilder":
        """
        Set character position.

        Args:
            position: Starting position for the character

        Returns:
            Builder instance for method chaining
        """
        self._position = position
        logger.debug(f"Set character position: ({position.x}, {position.y})")
        return self

    def add_ability(self, ability_id: str) -> "ICharacterBuilder":
        """
        Add ability to character.

        Args:
            ability_id: Unique ability identifier

        Returns:
            Builder instance for method chaining
        """
        if ability_id not in self._abilities:
            self._abilities.append(ability_id)
            logger.debug(f"Added ability: {ability_id}")
        return self

    def set_custom_stats(self, stats: CharacterStats) -> "ICharacterBuilder":
        """
        Set custom character stats.

        Args:
            stats: Custom character statistics

        Returns:
            Builder instance for method chaining
        """
        self._custom_stats = stats
        logger.debug("Set custom character stats")
        return self

    def apply_template(self, template: CharacterTemplate) -> "ICharacterBuilder":
        """
        Apply character template.

        Args:
            template: Character template to apply

        Returns:
            Builder instance for method chaining
        """
        self._template = template
        self._character_type = template.character_type

        # Apply template defaults if not already set
        if not self._abilities:
            self._abilities = template.default_abilities.copy()

        if self._custom_stats is None:
            self._custom_stats = template.base_stats

        logger.debug(f"Applied template for {template.character_type.value}")
        return self

    def set_config(self, key: str, value: Any) -> "ICharacterBuilder":
        """
        Set additional configuration parameter.

        Args:
            key: Configuration key
            value: Configuration value

        Returns:
            Builder instance for method chaining
        """
        self._additional_config[key] = value
        logger.debug(f"Set config: {key} = {value}")
        return self

    def build(self) -> "ICharacter":
        """
        Build and return the configured character.

        Returns:
            Fully configured character instance

        Raises:
            CharacterCreationException: If character creation fails
            InvalidCharacterStateException: If builder state is invalid
        """
        try:
            self._build_stats["total_builds"] += 1

            # Validate builder state
            self._validate_builder_state()

            # Resolve dependencies if needed
            if not self._kaiju_factory:
                self._resolve_dependencies()

            if not self._kaiju_factory:
                raise CharacterCreationException(
                    "No KaijuFactory available for character creation",
                    character_type=(
                        self._character_type.value
                        if self._character_type
                        else "unknown"
                    ),
                    level=self._level,
                )

            # Prepare creation parameters
            creation_params = self._prepare_creation_parameters()

            # Create character based on type
            character = self._create_character_by_type(creation_params)

            # Apply post-creation configuration
            self._apply_post_creation_config(character)

            # Update statistics
            self._build_stats["successful_builds"] += 1
            if self._character_type:
                self._build_stats["by_character_type"][self._character_type] += 1

            logger.info(
                f"Successfully built {self._character_type.value if self._character_type else 'unknown'} "
                f"character at level {self._level}"
            )

            return character

        except Exception as e:
            self._build_stats["failed_builds"] += 1
            logger.error(f"Failed to build character: {e}")
            raise CharacterCreationException(
                f"Character building failed: {e}",
                character_type=(
                    self._character_type.value if self._character_type else "unknown"
                ),
                level=self._level,
                original_error=str(e),
            ) from e

    def reset(self) -> "ICharacterBuilder":
        """
        Reset builder to initial state.

        Returns:
            Builder instance for method chaining
        """
        self._character_type = None
        self._level = 1
        self._position = None
        self._abilities = []
        self._custom_stats = None
        self._template = None
        self._additional_config = {}

        logger.debug("Builder state reset")
        return self

    def get_build_statistics(self) -> Dict[str, Any]:
        """
        Get builder statistics.

        Returns:
            Dictionary containing build metrics
        """
        success_rate = 0.0
        if self._build_stats["total_builds"] > 0:
            success_rate = (
                self._build_stats["successful_builds"]
                / self._build_stats["total_builds"]
            )

        return {
            "total_builds": self._build_stats["total_builds"],
            "successful_builds": self._build_stats["successful_builds"],
            "failed_builds": self._build_stats["failed_builds"],
            "success_rate": success_rate,
            "builds_by_character_type": {
                char_type.value: count
                for char_type, count in self._build_stats["by_character_type"].items()
            },
            "has_kaiju_factory": self._kaiju_factory is not None,
            "has_ability_factory": self._ability_factory is not None,
            "has_progression_factory": self._progression_factory is not None,
            "has_stat_calculator": self._stat_calculator is not None,
        }

    def _validate_builder_state(self) -> None:
        """Validate current builder state."""
        if self._character_type is None:
            raise InvalidCharacterStateException(
                "Character type must be set before building",
                current_state="unset",
                operation="build",
                character_id="builder",
            )

        if self._level < 1:
            raise InvalidCharacterStateException(
                f"Invalid character level: {self._level}",
                current_state=str(self._level),
                operation="build",
                character_id="builder",
            )

        # Validate abilities if ability factory is available
        if self._ability_factory and self._abilities:
            for ability_id in self._abilities:
                if not self._ability_factory.validate_ability_for_character(
                    ability_id, self._character_type
                ):
                    raise InvalidCharacterStateException(
                        f"Ability {ability_id} not valid for {self._character_type.value}",
                        current_state="invalid_ability",
                        operation="build",
                        character_id="builder",
                    )

    def _prepare_creation_parameters(self) -> Dict[str, Any]:
        """Prepare parameters for character creation."""
        params = {
            "level": self._level,
            "position": self._position,
            "abilities": self._abilities,
            "custom_stats": self._custom_stats,
        }

        # Add additional configuration
        params.update(self._additional_config)

        return params

    def _create_character_by_type(self, params: Dict[str, Any]) -> "ICharacter":
        """Create character based on type."""
        if self._character_type == CharacterType.GODZILLA:
            return self._kaiju_factory.create_godzilla(**params)
        elif self._character_type == CharacterType.KONG:
            return self._kaiju_factory.create_kong(**params)
        elif self._character_type == CharacterType.SUKO:
            return self._kaiju_factory.create_suko(**params)
        else:
            raise ValueError(f"Unsupported character type: {self._character_type}")

    def _apply_post_creation_config(self, character: "ICharacter") -> None:
        """Apply post-creation configuration to character."""
        # Apply any additional configuration that couldn't be set during creation
        # This could include special modifiers, temporary effects, etc.
        pass

    def _resolve_dependencies(self) -> None:
        """Resolve dependencies from DI container if available."""
        if not self._container:
            return

        try:
            # Resolve kaiju factory
            if self._kaiju_factory is None:
                self._kaiju_factory = self._container.resolve(IKaijuFactory)

            # Resolve ability factory
            if self._ability_factory is None:
                self._ability_factory = self._container.resolve(IAbilityFactory)

            # Resolve progression factory
            if self._progression_factory is None:
                self._progression_factory = self._container.resolve(IProgressionFactory)

            # Resolve stat calculator
            if self._stat_calculator is None:
                self._stat_calculator = self._container.resolve(IStatCalculator)

            logger.debug("Resolved dependencies from DI container")

        except Exception as e:
            logger.warning(f"Failed to resolve some dependencies: {e}")

    def __str__(self) -> str:
        """String representation of the builder."""
        return (
            f"CharacterBuilder(type={self._character_type.value if self._character_type else 'None'}, "
            f"level={self._level}, abilities={len(self._abilities)})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the builder."""
        return (
            f"CharacterBuilder("
            f"type={self._character_type.value if self._character_type else 'None'}, "
            f"level={self._level}, "
            f"abilities={self._abilities}, "
            f"has_template={self._template is not None}, "
            f"builds={self._build_stats['total_builds']})"
        )
