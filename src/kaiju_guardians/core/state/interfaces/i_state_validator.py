#!/usr/bin/env python3
"""
State Validator Interface
Interface for state validation operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from ..models.game_state_data import GameState
from ..models.validation_result import ValidationResult


class IStateValidator(ABC):
    """Interface for state validation operations."""

    @abstractmethod
    async def validate_state(self, state_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate state data integrity.

        Args:
            state_data: State data dictionary to validate

        Returns:
            ValidationResult with validation details
        """
        pass

    @abstractmethod
    async def validate_transition(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]] = None,
    ) -> ValidationResult:
        """
        Validate state transition.

        Args:
            from_state: Current state
            to_state: Target state
            context: Optional transition context

        Returns:
            ValidationResult with validation details
        """
        pass

    @abstractmethod
    def get_validation_schema(self) -> Dict[str, Any]:
        """
        Get the validation schema for state data.

        Returns:
            Schema dictionary defining validation rules
        """
        pass

    @abstractmethod
    async def validate_field(
        self, field_path: str, value: Any, schema: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """
        Validate a specific field.

        Args:
            field_path: Dot-notation path to the field
            value: Value to validate
            schema: Optional schema for the field

        Returns:
            ValidationResult for the field
        """
        pass

    @abstractmethod
    async def validate_character_data(
        self, character_data: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate character-specific data.

        Args:
            character_data: Character data to validate

        Returns:
            ValidationResult for character data
        """
        pass

    @abstractmethod
    async def validate_puzzle_data(
        self, puzzle_data: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate puzzle-specific data.

        Args:
            puzzle_data: Puzzle data to validate

        Returns:
            ValidationResult for puzzle data
        """
        pass

    @abstractmethod
    async def validate_zone_data(self, zone_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate zone-specific data.

        Args:
            zone_data: Zone data to validate

        Returns:
            ValidationResult for zone data
        """
        pass

    @abstractmethod
    async def validate_version_compatibility(
        self, state_version: str, game_version: str
    ) -> ValidationResult:
        """
        Validate version compatibility.

        Args:
            state_version: Version of the state data
            game_version: Current game version

        Returns:
            ValidationResult for version compatibility
        """
        pass

    @abstractmethod
    async def validate_checksum(
        self, data: bytes, expected_checksum: str
    ) -> ValidationResult:
        """
        Validate data checksum.

        Args:
            data: Data to validate
            expected_checksum: Expected checksum value

        Returns:
            ValidationResult for checksum validation
        """
        pass

    @abstractmethod
    def add_custom_validator(self, field_path: str, validator_func: callable) -> None:
        """
        Add a custom validator for a specific field.

        Args:
            field_path: Dot-notation path to the field
            validator_func: Function to validate the field
        """
        pass

    @abstractmethod
    def remove_custom_validator(self, field_path: str) -> bool:
        """
        Remove a custom validator.

        Args:
            field_path: Dot-notation path to the field

        Returns:
            True if validator was removed, False otherwise
        """
        pass

    @abstractmethod
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get all validation rules.

        Returns:
            Dictionary of validation rules
        """
        pass

    @abstractmethod
    def update_validation_rules(self, rules: Dict[str, Any]) -> None:
        """
        Update validation rules.

        Args:
            rules: New validation rules to apply
        """
        pass

    @abstractmethod
    def get_validation_statistics(self) -> Dict[str, Any]:
        """
        Get validation performance statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    # Properties
    @property
    @abstractmethod
    def strict_mode(self) -> bool:
        """Check if strict validation mode is enabled."""
        pass

    @property
    @abstractmethod
    def schema_version(self) -> str:
        """Get the validation schema version."""
        pass

    @property
    @abstractmethod
    def supports_custom_validators(self) -> bool:
        """Check if custom validators are supported."""
        pass
