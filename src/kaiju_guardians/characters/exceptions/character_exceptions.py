#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Exceptions
Custom exception classes for the character system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from typing import Optional, Any


class CharacterException(Exception):
    """
    Base exception class for all character-related errors.

    Provides a common base for all character system exceptions
    with enhanced error reporting and context information.
    """

    def __init__(
        self,
        message: str,
        character_id: Optional[str] = None,
        error_code: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> None:
        """
        Initialize character exception.

        Args:
            message: Human-readable error message
            character_id: Optional character identifier for context
            error_code: Optional error code for programmatic handling
            context: Optional additional context information
        """
        super().__init__(message)
        self.character_id = character_id
        self.error_code = error_code
        self.context = context or {}

    def __str__(self) -> str:
        """Get formatted error message with context."""
        base_message = super().__str__()

        if self.character_id:
            base_message = f"[Character: {self.character_id}] {base_message}"

        if self.error_code:
            base_message = f"[{self.error_code}] {base_message}"

        return base_message


class CharacterCreationException(CharacterException):
    """
    Exception raised when character creation fails.

    This exception is thrown when there are issues during
    character instantiation, dependency injection, or
    initial configuration.
    """

    def __init__(
        self,
        message: str,
        character_type: Optional[str] = None,
        creation_parameters: Optional[dict] = None,
        **kwargs,
    ) -> None:
        """
        Initialize character creation exception.

        Args:
            message: Error message describing the creation failure
            character_type: Type of character that failed to create
            creation_parameters: Parameters used during creation attempt
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "character_type": character_type,
                "creation_parameters": creation_parameters,
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "CHARACTER_CREATION_FAILED")

        super().__init__(message, **kwargs)
        self.character_type = character_type
        self.creation_parameters = creation_parameters


class AbilityException(CharacterException):
    """
    Exception raised when ability operations fail.

    This exception covers all ability-related errors including
    usage failures, cooldown violations, and invalid targets.
    """

    def __init__(
        self,
        message: str,
        ability_name: Optional[str] = None,
        ability_target: Optional[Any] = None,
        **kwargs,
    ) -> None:
        """
        Initialize ability exception.

        Args:
            message: Error message describing the ability failure
            ability_name: Name of the ability that failed
            ability_target: Target that was used with the ability
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "ability_name": ability_name,
                "ability_target": str(ability_target) if ability_target else None,
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "ABILITY_FAILED")

        super().__init__(message, **kwargs)
        self.ability_name = ability_name
        self.ability_target = ability_target


class InvalidCharacterStateException(CharacterException):
    """
    Exception raised when character is in an invalid state for an operation.

    This exception is thrown when attempting operations that are not
    valid for the character's current state (e.g., using abilities while dead).
    """

    def __init__(
        self,
        message: str,
        current_state: Optional[str] = None,
        required_state: Optional[str] = None,
        operation: Optional[str] = None,
        **kwargs,
    ) -> None:
        """
        Initialize invalid character state exception.

        Args:
            message: Error message describing the state violation
            current_state: Current character state
            required_state: Required state for the operation
            operation: Operation that was attempted
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "current_state": current_state,
                "required_state": required_state,
                "operation": operation,
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "INVALID_CHARACTER_STATE")

        super().__init__(message, **kwargs)
        self.current_state = current_state
        self.required_state = required_state
        self.operation = operation


class CharacterNotFoundException(CharacterException):
    """
    Exception raised when a character cannot be found.

    This exception is thrown when attempting to access or manipulate
    a character that doesn't exist in the system.
    """

    def __init__(
        self, message: str, search_criteria: Optional[dict] = None, **kwargs
    ) -> None:
        """
        Initialize character not found exception.

        Args:
            message: Error message describing what character was not found
            search_criteria: Criteria used to search for the character
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update({"search_criteria": search_criteria})
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "CHARACTER_NOT_FOUND")

        super().__init__(message, **kwargs)
        self.search_criteria = search_criteria


class AbilityNotAvailableException(AbilityException):
    """
    Exception raised when an ability is not available to a character.

    This exception is thrown when attempting to use an ability that
    the character doesn't have or hasn't unlocked yet.
    """

    def __init__(
        self,
        message: str,
        available_abilities: Optional[list] = None,
        level_requirement: Optional[int] = None,
        **kwargs,
    ) -> None:
        """
        Initialize ability not available exception.

        Args:
            message: Error message describing why ability is not available
            available_abilities: List of abilities that are available
            level_requirement: Level required to unlock the ability
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "available_abilities": available_abilities,
                "level_requirement": level_requirement,
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "ABILITY_NOT_AVAILABLE")

        super().__init__(message, **kwargs)
        self.available_abilities = available_abilities
        self.level_requirement = level_requirement


class InsufficientEnergyException(AbilityException):
    """
    Exception raised when character doesn't have enough energy for an ability.

    This exception is thrown when attempting to use an ability that
    costs more energy than the character currently has.
    """

    def __init__(
        self,
        message: str,
        required_energy: Optional[float] = None,
        current_energy: Optional[float] = None,
        **kwargs,
    ) -> None:
        """
        Initialize insufficient energy exception.

        Args:
            message: Error message describing the energy shortage
            required_energy: Energy required for the ability
            current_energy: Character's current energy level
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "required_energy": required_energy,
                "current_energy": current_energy,
                "energy_deficit": (
                    (required_energy - current_energy)
                    if required_energy and current_energy
                    else None
                ),
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "INSUFFICIENT_ENERGY")

        super().__init__(message, **kwargs)
        self.required_energy = required_energy
        self.current_energy = current_energy


class AbilityOnCooldownException(AbilityException):
    """
    Exception raised when an ability is still on cooldown.

    This exception is thrown when attempting to use an ability
    that is still cooling down from a previous use.
    """

    def __init__(
        self,
        message: str,
        cooldown_remaining: Optional[float] = None,
        total_cooldown: Optional[float] = None,
        **kwargs,
    ) -> None:
        """
        Initialize ability on cooldown exception.

        Args:
            message: Error message describing the cooldown status
            cooldown_remaining: Time remaining on cooldown in seconds
            total_cooldown: Total cooldown time for the ability
            **kwargs: Additional arguments passed to base exception
        """
        context = kwargs.get("context", {})
        context.update(
            {
                "cooldown_remaining": cooldown_remaining,
                "total_cooldown": total_cooldown,
                "cooldown_progress": (
                    1.0 - (cooldown_remaining / total_cooldown)
                    if cooldown_remaining and total_cooldown and total_cooldown > 0
                    else 0.0
                ),
            }
        )
        kwargs["context"] = context
        kwargs["error_code"] = kwargs.get("error_code", "ABILITY_ON_COOLDOWN")

        super().__init__(message, **kwargs)
        self.cooldown_remaining = cooldown_remaining
        self.total_cooldown = total_cooldown
