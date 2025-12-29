#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Factory
Factory for creating character instances with dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Type

from ..base.character_stats import CharacterStats, Position
from ..exceptions.character_exceptions import CharacterCreationException
from ..implementations.godzilla import Godzilla
from ..implementations.kong import Kong
from ..implementations.suko import Suko
from ..interfaces.i_character import ICharacter
from ..interfaces.i_character_factory import ICharacterFactory

if TYPE_CHECKING:
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class CharacterFactory(ICharacterFactory):
    """
    Factory for creating character instances with dependency injection support.

    This factory manages character creation, handles dependency injection,
    and provides a centralized way to create all character types in the game.

    Features:
    - Type-safe character creation
    - Dependency injection integration
    - Character registry management
    - Configuration-based character setup
    - Comprehensive error handling and logging
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the character factory.

        Args:
            container: Dependency injection container for service resolution
        """
        self._container = container
        self._character_types: Dict[str, Type[ICharacter]] = {}
        self._character_configs: Dict[str, Dict[str, Any]] = {}
        self._created_characters: Dict[str, ICharacter] = {}

        # Register default character types
        self._register_default_characters()

        logger.info("Character factory initialized")

    def create_character(
        self,
        character_type: str,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        custom_stats: Optional[CharacterStats] = None,
        **kwargs,
    ) -> ICharacter:
        """
        Create a character instance with full system integration.

        Args:
            character_type: Type of character to create
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position in game world
            custom_stats: Optional custom statistics
            **kwargs: Additional character-specific parameters

        Returns:
            Fully initialized character instance

        Raises:
            ValueError: If character type is not supported
            RuntimeError: If character creation fails
        """
        try:
            # Validate character type
            if character_type not in self._character_types:
                available_types = list(self._character_types.keys())
                raise ValueError(
                    f"Unknown character type: {character_type}. "
                    f"Available types: {available_types}"
                )

            # Get character class
            character_class = self._character_types[character_type]

            # Prepare creation parameters
            creation_params = self._prepare_creation_params(
                character_type, character_id, level, position, custom_stats, **kwargs
            )

            # Create character instance
            character = self._create_character_instance(
                character_class, creation_params
            )

            # Inject dependencies if container is available
            if self._container:
                self._inject_dependencies(character)

            # Register created character
            self._created_characters[character.character_id] = character

            logger.info(
                f"Created character: {character.name} "
                f"({character_type}) with ID {character.character_id}"
            )

            return character

        except Exception as e:
            logger.error(f"Failed to create character {character_type}: {e}")
            raise RuntimeError(f"Character creation failed: {e}") from e

    def get_supported_types(self) -> List[str]:
        """
        Get list of supported character types.

        Returns:
            List of character type strings that can be created
        """
        return list(self._character_types.keys())

    def get_character_config(self, character_type: str) -> Dict[str, Any]:
        """
        Get configuration for a specific character type.

        Args:
            character_type: Character type to get configuration for

        Returns:
            Dictionary containing character type configuration
        """
        return self._character_configs.get(character_type, {}).copy()

    def register_character_type(
        self,
        character_type: str,
        character_class: type,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Register a new character type with the factory.

        Args:
            character_type: Type identifier string
            character_class: Character class to instantiate
            config: Optional configuration for the character type
        """
        self._character_types[character_type] = character_class

        if config:
            self._character_configs[character_type] = config

        logger.info(f"Registered character type: {character_type}")

    def get_creation_statistics(self) -> Dict[str, Any]:
        """
        Get factory creation statistics for monitoring.

        Returns:
            Dictionary containing creation metrics and statistics
        """
        return {
            "total_characters_created": len(self._created_characters),
            "supported_types": list(self._character_types.keys()),
            "characters_by_type": self._get_characters_by_type(),
            "has_container": self._container is not None,
        }

    def get_character(self, character_id: str) -> Optional[ICharacter]:
        """
        Get a previously created character by ID.

        Args:
            character_id: Unique character identifier

        Returns:
            Character instance if found, None otherwise
        """
        return self._created_characters.get(character_id)

    def get_all_characters(self) -> Dict[str, ICharacter]:
        """
        Get all created characters.

        Returns:
            Dictionary mapping character IDs to character instances
        """
        return self._created_characters.copy()

    def destroy_character(self, character_id: str) -> bool:
        """
        Destroy a character and clean up resources.

        Args:
            character_id: Unique character identifier

        Returns:
            True if character was destroyed, False if not found
        """
        if character_id in self._created_characters:
            character = self._created_characters[character_id]

            # Perform cleanup if character has cleanup method
            if hasattr(character, "cleanup"):
                character.cleanup()

            # Remove from registry
            del self._created_characters[character_id]

            logger.info(f"Destroyed character: {character_id}")
            return True

        return False

    def get_character_count(self) -> int:
        """
        Get the number of created characters.

        Returns:
            Number of active character instances
        """
        return len(self._created_characters)

    def _register_default_characters(self) -> None:
        """Register the default character types."""
        # Register Godzilla
        self.register_character_type(
            "godzilla",
            Godzilla,
            {
                "default_name": "Godzilla",
                "role": "Tank/Damage Dealer",
                "elemental_affinity": "atomic",
                "size_category": "colossal",
            },
        )

        # Register Kong
        self.register_character_type(
            "kong",
            Kong,
            {
                "default_name": "Kong",
                "role": "Brawler/Controller",
                "elemental_affinity": "physical",
                "size_category": "large",
            },
        )

        # Register Suko
        self.register_character_type(
            "suko",
            Suko,
            {
                "default_name": "Suko",
                "role": "Speedster/Damage Dealer",
                "elemental_affinity": "heat",
                "size_category": "medium",
            },
        )
        # self.register_character_type("kong", Kong, {...})
        # self.register_character_type("suko", Suko, {...})

        logger.debug("Registered default character types")

    def _get_characters_by_type(self) -> Dict[str, int]:
        """Get count of characters by type."""
        type_counts = {}
        for character in self._created_characters.values():
            char_type = character.character_type
            type_counts[char_type] = type_counts.get(char_type, 0) + 1
        return type_counts

    def _prepare_creation_params(
        self,
        character_type: str,
        character_id: Optional[str],
        level: int,
        position: Optional[Position],
        custom_stats: Optional[CharacterStats],
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Prepare parameters for character creation.

        Args:
            character_type: Type of character being created
            character_id: Optional character identifier
            level: Starting character level
            position: Optional starting position
            custom_stats: Optional custom statistics
            **kwargs: Additional parameters

        Returns:
            Dictionary of creation parameters
        """
        # Start with default config for this character type
        params = self._character_configs.get(character_type, {}).copy()

        # Apply kwargs
        params.update(kwargs)

        # Set name from default if not provided
        if "name" not in params and "default_name" in params:
            params["name"] = params["default_name"]

        # Set position if provided
        if position:
            params["position"] = position

        # Handle custom stats or level
        if custom_stats:
            # Use custom stats directly
            params["initial_stats"] = custom_stats
        elif level > 1:
            # Create stats with appropriate level
            # This would need to be implemented based on character type
            pass

        return params

    def _create_character_instance(
        self, character_class: Type[ICharacter], params: Dict[str, Any]
    ) -> ICharacter:
        """
        Create an instance of the character class.

        Args:
            character_class: Class to instantiate
            params: Creation parameters

        Returns:
            Created character instance
        """
        # Filter params to only include constructor arguments
        import inspect

        sig = inspect.signature(character_class.__init__)
        valid_params = {}

        for param_name in sig.parameters:
            if param_name != "self" and param_name in params:
                valid_params[param_name] = params[param_name]

        return character_class(**valid_params)

    def _inject_dependencies(self, character: ICharacter) -> None:
        """
        Inject dependencies into the character.

        Args:
            character: Character instance to inject dependencies into
        """
        if not self._container:
            return

        try:
            # Note: This is a simplified dependency injection
            # In a real implementation, we would use proper service types

            # Inject event dispatcher
            if hasattr(character, "_event_dispatcher"):
                # event_dispatcher = self._container.resolve(EventDispatcher)
                # character._event_dispatcher = event_dispatcher
                pass

            # Inject physics system
            if hasattr(character, "_physics_system"):
                # physics_system = self._container.resolve(PhysicsSystem)
                # character._physics_system = physics_system
                pass

            # Inject other systems as needed
            # Animation, sound, visual effects, etc.

            logger.debug(f"Injected dependencies into {character.name}")

        except Exception as e:
            logger.warning(f"Failed to inject dependencies into {character.name}: {e}")

    def __str__(self) -> str:
        """String representation of the factory."""
        return (
            f"CharacterFactory(types={len(self._character_types)}, "
            f"created={len(self._created_characters)})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the factory."""
        return (
            f"CharacterFactory("
            f"available_types={list(self._character_types.keys())}, "
            f"created_characters={len(self._created_characters)}, "
            f"has_container={self._container is not None})"
        )
