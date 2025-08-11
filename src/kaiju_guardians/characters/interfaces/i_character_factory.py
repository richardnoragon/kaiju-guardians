#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Factory Interface
Interface for character factory implementations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .i_character import ICharacter
    from ..base.character_stats import CharacterStats, Position


class ICharacterFactory(ABC):
    """
    Interface for character factory implementations.

    Defines the contract for creating character instances with proper
    dependency injection, configuration, and system integration.
    """

    @abstractmethod
    def create_character(
        self,
        character_type: str,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        custom_stats: Optional["CharacterStats"] = None,
        **kwargs,
    ) -> "ICharacter":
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
        pass

    @abstractmethod
    def get_supported_types(self) -> List[str]:
        """
        Get list of supported character types.

        Returns:
            List of character type strings that can be created
        """
        pass

    @abstractmethod
    def get_character_config(self, character_type: str) -> Dict[str, Any]:
        """
        Get configuration for a specific character type.

        Args:
            character_type: Character type to get configuration for

        Returns:
            Dictionary containing character type configuration
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_creation_statistics(self) -> Dict[str, Any]:
        """
        Get factory creation statistics for monitoring.

        Returns:
            Dictionary containing creation metrics and statistics
        """
        pass


class IKaijuFactory(ICharacterFactory):
    """
    Specialized interface for Kaiju character creation.

    Extends the base character factory with Kaiju-specific
    creation methods and configuration options.
    """

    @abstractmethod
    def create_godzilla(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
    ) -> "ICharacter":
        """
        Create Godzilla character with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock

        Returns:
            Godzilla character instance
        """
        pass

    @abstractmethod
    def create_kong(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
    ) -> "ICharacter":
        """
        Create Kong character with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock

        Returns:
            Kong character instance
        """
        pass

    @abstractmethod
    def create_suko(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional["Position"] = None,
        abilities: Optional[List[str]] = None,
    ) -> "ICharacter":
        """
        Create Suko character with specific configuration.

        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock

        Returns:
            Suko character instance
        """
        pass
