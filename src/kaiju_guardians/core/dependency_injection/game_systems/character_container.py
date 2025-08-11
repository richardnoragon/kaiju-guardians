#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Container
Specialized container for character system dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Type, TypeVar, Optional, Dict, Any

from .game_system_container import GameSystemContainer, IGameSystemComponent
from ..interfaces.i_container import IContainer

T = TypeVar("T")
logger = logging.getLogger(__name__)


class CharacterContainer(GameSystemContainer):
    """
    Specialized container for character system components.

    Manages character-related services including:
    - Character factories
    - Ability systems
    - Character state management
    - Character progression systems
    """

    def __init__(self, parent: Optional[IContainer] = None):
        """
        Initialize the character container.

        Args:
            parent: Optional parent container
        """
        super().__init__("character_system", parent)
        self._character_instances: Dict[str, Any] = {}

        logger.info("Character container initialized")

    def register_character_factory(
        self,
        character_type: str,
        factory_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
    ) -> "CharacterContainer":
        """
        Register a character factory for a specific character type.

        Args:
            character_type: Type of character (e.g., "kaiju", "human")
            factory_type: Factory interface type
            implementation_type: Factory implementation type

        Returns:
            Self for method chaining
        """
        factory_name = f"{character_type}_factory"
        self.register_system_component(
            factory_name,
            factory_type,
            implementation_type,
            initialization_order=10,  # Factories first
        )

        logger.debug(f"Registered character factory: {factory_name}")
        return self

    def register_ability_system(
        self,
        ability_type: str,
        system_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
    ) -> "CharacterContainer":
        """
        Register an ability system for character abilities.

        Args:
            ability_type: Type of ability (e.g., "gravity", "energy")
            system_type: Ability system interface type
            implementation_type: System implementation type

        Returns:
            Self for method chaining
        """
        system_name = f"{ability_type}_ability_system"
        self.register_system_component(
            system_name,
            system_type,
            implementation_type,
            initialization_order=20,  # After factories
        )

        logger.debug(f"Registered ability system: {system_name}")
        return self

    def register_character_manager(
        self, manager_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "CharacterContainer":
        """
        Register the main character manager.

        Args:
            manager_type: Character manager interface type
            implementation_type: Manager implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "character_manager",
            manager_type,
            implementation_type,
            initialization_order=30,  # After systems
        )

        logger.debug("Registered character manager")
        return self

    def create_character(self, character_type: str, character_id: str, **kwargs) -> Any:
        """
        Create a character instance using the appropriate factory.

        Args:
            character_type: Type of character to create
            character_id: Unique identifier for the character
            **kwargs: Additional parameters for character creation

        Returns:
            Created character instance

        Raises:
            ServiceNotFoundException: If factory not found
        """
        factory_name = f"{character_type}_factory"

        try:
            factory = self.resolve(object, factory_name)  # Generic resolution
            character = factory.create_character(character_id, **kwargs)

            # Store character instance for management
            self._character_instances[character_id] = character

            logger.info(f"Created character: {character_id} ({character_type})")
            return character

        except Exception as e:
            logger.error(f"Failed to create character {character_id}: {e}")
            raise

    def get_character(self, character_id: str) -> Optional[Any]:
        """
        Get a character instance by ID.

        Args:
            character_id: Character identifier

        Returns:
            Character instance or None if not found
        """
        return self._character_instances.get(character_id)

    def remove_character(self, character_id: str) -> bool:
        """
        Remove a character instance.

        Args:
            character_id: Character identifier

        Returns:
            True if character was removed, False if not found
        """
        if character_id in self._character_instances:
            character = self._character_instances.pop(character_id)

            # Call cleanup if available
            if hasattr(character, "cleanup"):
                character.cleanup()

            logger.info(f"Removed character: {character_id}")
            return True

        return False

    def get_active_characters(self) -> Dict[str, Any]:
        """
        Get all active character instances.

        Returns:
            Dictionary of character ID to character instance
        """
        return self._character_instances.copy()

    def get_character_count(self) -> int:
        """
        Get the number of active characters.

        Returns:
            Number of active characters
        """
        return len(self._character_instances)


class ICharacterFactory(IGameSystemComponent):
    """
    Interface for character factories.

    Character factories are responsible for creating character instances
    with proper initialization and dependency injection.
    """

    def create_character(self, character_id: str, **kwargs) -> Any:
        """
        Create a character instance.

        Args:
            character_id: Unique identifier for the character
            **kwargs: Additional parameters for character creation

        Returns:
            Created character instance
        """
        raise NotImplementedError

    def get_supported_types(self) -> list:
        """
        Get list of character types this factory supports.

        Returns:
            List of supported character type strings
        """
        raise NotImplementedError


class IAbilitySystem(IGameSystemComponent):
    """
    Interface for ability systems.

    Ability systems manage character abilities including
    activation, cooldowns, and effects.
    """

    def activate_ability(self, character_id: str, ability_name: str, **kwargs) -> bool:
        """
        Activate an ability for a character.

        Args:
            character_id: Character identifier
            ability_name: Name of the ability to activate
            **kwargs: Additional parameters for ability activation

        Returns:
            True if ability was activated successfully
        """
        raise NotImplementedError

    def get_available_abilities(self, character_id: str) -> list:
        """
        Get list of available abilities for a character.

        Args:
            character_id: Character identifier

        Returns:
            List of available ability names
        """
        raise NotImplementedError

    def is_ability_ready(self, character_id: str, ability_name: str) -> bool:
        """
        Check if an ability is ready to use (not on cooldown).

        Args:
            character_id: Character identifier
            ability_name: Name of the ability to check

        Returns:
            True if ability is ready to use
        """
        raise NotImplementedError


class ICharacterManager(IGameSystemComponent):
    """
    Interface for character managers.

    Character managers coordinate character lifecycle,
    state management, and interactions.
    """

    def register_character(self, character: Any) -> None:
        """
        Register a character with the manager.

        Args:
            character: Character instance to register
        """
        raise NotImplementedError

    def unregister_character(self, character_id: str) -> None:
        """
        Unregister a character from the manager.

        Args:
            character_id: Character identifier
        """
        raise NotImplementedError

    def update_characters(self, delta_time: float) -> None:
        """
        Update all managed characters.

        Args:
            delta_time: Time elapsed since last update
        """
        raise NotImplementedError

    def get_character_state(self, character_id: str) -> Dict[str, Any]:
        """
        Get the current state of a character.

        Args:
            character_id: Character identifier

        Returns:
            Dictionary containing character state information
        """
        raise NotImplementedError
