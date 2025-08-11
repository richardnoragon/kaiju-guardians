#!/usr/bin/env python3
"""
State Validator Implementation
Concrete implementation of state validation operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
from typing import Dict, Any, Optional, Callable, List
from ..interfaces.i_state_validator import IStateValidator
from ..models.game_state_data import GameState
from ..models.validation_result import (
    ValidationResult,
    ValidationIssue,
    ValidationSeverity,
    create_success_result,
    create_error_result,
)
from ..exceptions.state_exceptions import StateValidationException
from ..utils.checksum_utils import ChecksumUtils
from ..utils.state_utils import StateUtils
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@injectable
class StateValidator(IStateValidator):
    """
    Concrete implementation of state validation.

    Provides comprehensive validation including schema validation,
    integrity checking, and custom validation rules.
    """

    def __init__(self):
        """Initialize the state validator."""
        self._strict_mode = True
        self._schema_version = "1.0.0"
        self._supports_custom_validators = True

        # Custom validators
        self._custom_validators: Dict[str, Callable] = {}

        # Validation statistics
        self._validation_count = 0
        self._validation_errors = 0
        self._total_validation_time = 0.0

        # Initialize validation schema
        self._validation_schema = self._create_validation_schema()

        logger.debug("StateValidator initialized")

    async def validate_state(self, state_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate state data integrity.

        Args:
            state_data: State data dictionary to validate

        Returns:
            ValidationResult with validation details
        """
        start_time = time.perf_counter()
        result = ValidationResult(is_valid=True)

        try:
            # Basic structure validation
            await self._validate_basic_structure(state_data, result)

            # Schema validation
            await self._validate_against_schema(state_data, result)

            # Data integrity validation
            await self._validate_data_integrity(state_data, result)

            # Custom validation rules
            await self._apply_custom_validators(state_data, result)

            # Cross-reference validation
            await self._validate_cross_references(state_data, result)

            # Update statistics
            validation_time = (time.perf_counter() - start_time) * 1000
            result.validation_time_ms = validation_time

            self._validation_count += 1
            self._total_validation_time += validation_time

            if not result.is_valid:
                self._validation_errors += 1

            logger.debug(
                f"State validation completed in {validation_time:.2f}ms: "
                f"{'VALID' if result.is_valid else 'INVALID'} "
                f"({len(result.issues)} issues)"
            )

            return result

        except Exception as e:
            validation_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"State validation failed after {validation_time:.2f}ms: {e}")

            error_result = create_error_result(
                f"Validation failed: {str(e)}",
                error_code="VALIDATION_ERROR",
                validation_time_ms=validation_time,
            )
            return error_result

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
        start_time = time.perf_counter()
        result = ValidationResult(is_valid=True)

        try:
            # Check if transition is allowed
            if not StateUtils.is_valid_transition(from_state, to_state):
                result.add_error(
                    f"Invalid transition from {from_state.value} to {to_state.value}",
                    field_path="state_transition",
                    error_code="INVALID_TRANSITION",
                )

            # Validate transition context if provided
            if context:
                await self._validate_transition_context(context, result)

            # Check for state-specific transition rules
            await self._validate_state_specific_rules(
                from_state, to_state, context, result
            )

            validation_time = (time.perf_counter() - start_time) * 1000
            result.validation_time_ms = validation_time

            logger.debug(
                f"Transition validation ({from_state.value} -> {to_state.value}) "
                f"completed in {validation_time:.2f}ms: "
                f"{'VALID' if result.is_valid else 'INVALID'}"
            )

            return result

        except Exception as e:
            validation_time = (time.perf_counter() - start_time) * 1000
            logger.error(
                f"Transition validation failed after {validation_time:.2f}ms: {e}"
            )

            return create_error_result(
                f"Transition validation failed: {str(e)}",
                error_code="TRANSITION_VALIDATION_ERROR",
                validation_time_ms=validation_time,
            )

    def get_validation_schema(self) -> Dict[str, Any]:
        """
        Get the validation schema for state data.

        Returns:
            Schema dictionary defining validation rules
        """
        return self._validation_schema.copy()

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
        result = ValidationResult(is_valid=True)

        try:
            # Use provided schema or get from main schema
            field_schema = schema or self._get_field_schema(field_path)

            if field_schema:
                await self._validate_field_against_schema(
                    field_path, value, field_schema, result
                )

            # Apply custom validator if exists
            if field_path in self._custom_validators:
                try:
                    custom_result = self._custom_validators[field_path](value)
                    if not custom_result:
                        result.add_error(
                            f"Custom validation failed for field {field_path}",
                            field_path=field_path,
                            error_code="CUSTOM_VALIDATION_FAILED",
                        )
                except Exception as e:
                    result.add_error(
                        f"Custom validator error for {field_path}: {str(e)}",
                        field_path=field_path,
                        error_code="CUSTOM_VALIDATOR_ERROR",
                    )

            return result

        except Exception as e:
            return create_error_result(
                f"Field validation failed for {field_path}: {str(e)}",
                field_path=field_path,
                error_code="FIELD_VALIDATION_ERROR",
            )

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
        result = ValidationResult(is_valid=True)

        # Required fields
        required_fields = ["character_id", "level", "health", "energy"]
        for field in required_fields:
            if field not in character_data:
                result.add_error(
                    f"Missing required character field: {field}",
                    field_path=f"character.{field}",
                    error_code="MISSING_REQUIRED_FIELD",
                )

        # Validate field values
        if "level" in character_data:
            level = character_data["level"]
            if not isinstance(level, int) or level < 1:
                result.add_error(
                    "Character level must be a positive integer",
                    field_path="character.level",
                    error_code="INVALID_LEVEL",
                )

        if "health" in character_data:
            health = character_data["health"]
            if not isinstance(health, (int, float)) or health < 0:
                result.add_error(
                    "Character health must be a non-negative number",
                    field_path="character.health",
                    error_code="INVALID_HEALTH",
                )

        if "energy" in character_data:
            energy = character_data["energy"]
            if not isinstance(energy, (int, float)) or energy < 0:
                result.add_error(
                    "Character energy must be a non-negative number",
                    field_path="character.energy",
                    error_code="INVALID_ENERGY",
                )

        return result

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
        result = ValidationResult(is_valid=True)

        # Required fields
        required_fields = ["puzzle_id", "completed", "attempts"]
        for field in required_fields:
            if field not in puzzle_data:
                result.add_error(
                    f"Missing required puzzle field: {field}",
                    field_path=f"puzzle.{field}",
                    error_code="MISSING_REQUIRED_FIELD",
                )

        # Validate field values
        if "attempts" in puzzle_data:
            attempts = puzzle_data["attempts"]
            if not isinstance(attempts, int) or attempts < 0:
                result.add_error(
                    "Puzzle attempts must be a non-negative integer",
                    field_path="puzzle.attempts",
                    error_code="INVALID_ATTEMPTS",
                )

        if "best_time" in puzzle_data and puzzle_data["best_time"] is not None:
            best_time = puzzle_data["best_time"]
            if not isinstance(best_time, (int, float)) or best_time <= 0:
                result.add_error(
                    "Puzzle best time must be a positive number",
                    field_path="puzzle.best_time",
                    error_code="INVALID_BEST_TIME",
                )

        return result

    async def validate_zone_data(self, zone_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate zone-specific data.

        Args:
            zone_data: Zone data to validate

        Returns:
            ValidationResult for zone data
        """
        result = ValidationResult(is_valid=True)

        # Required fields
        required_fields = ["zone_id", "unlocked", "visited"]
        for field in required_fields:
            if field not in zone_data:
                result.add_error(
                    f"Missing required zone field: {field}",
                    field_path=f"zone.{field}",
                    error_code="MISSING_REQUIRED_FIELD",
                )

        # Validate completion percentage
        if "completion_percentage" in zone_data:
            completion = zone_data["completion_percentage"]
            if not isinstance(completion, (int, float)) or not 0 <= completion <= 100:
                result.add_error(
                    "Zone completion percentage must be between 0 and 100",
                    field_path="zone.completion_percentage",
                    error_code="INVALID_COMPLETION",
                )

        return result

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
        result = ValidationResult(is_valid=True)

        if not StateUtils.is_compatible_version(state_version, game_version):
            result.add_error(
                f"Incompatible versions: state={state_version}, game={game_version}",
                field_path="version",
                error_code="VERSION_INCOMPATIBLE",
            )

        return result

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
        result = ValidationResult(is_valid=True)

        if not ChecksumUtils.verify_checksum(data, expected_checksum):
            result.add_error(
                "Checksum validation failed - data may be corrupted",
                field_path="checksum",
                error_code="CHECKSUM_MISMATCH",
            )

        return result

    def add_custom_validator(self, field_path: str, validator_func: Callable) -> None:
        """
        Add a custom validator for a specific field.

        Args:
            field_path: Dot-notation path to the field
            validator_func: Function to validate the field
        """
        self._custom_validators[field_path] = validator_func
        logger.debug(f"Added custom validator for field: {field_path}")

    def remove_custom_validator(self, field_path: str) -> bool:
        """
        Remove a custom validator.

        Args:
            field_path: Dot-notation path to the field

        Returns:
            True if validator was removed, False otherwise
        """
        if field_path in self._custom_validators:
            del self._custom_validators[field_path]
            logger.debug(f"Removed custom validator for field: {field_path}")
            return True
        return False

    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get all validation rules.

        Returns:
            Dictionary of validation rules
        """
        return {
            "schema": self._validation_schema,
            "custom_validators": list(self._custom_validators.keys()),
            "strict_mode": self._strict_mode,
            "schema_version": self._schema_version,
        }

    def update_validation_rules(self, rules: Dict[str, Any]) -> None:
        """
        Update validation rules.

        Args:
            rules: New validation rules to apply
        """
        if "schema" in rules:
            self._validation_schema.update(rules["schema"])

        if "strict_mode" in rules:
            self._strict_mode = rules["strict_mode"]

        logger.debug("Validation rules updated")

    def get_validation_statistics(self) -> Dict[str, Any]:
        """
        Get validation performance statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_validation_time = (
            self._total_validation_time / self._validation_count
            if self._validation_count > 0
            else 0.0
        )

        error_rate = (
            self._validation_errors / self._validation_count
            if self._validation_count > 0
            else 0.0
        )

        return {
            "validation_count": self._validation_count,
            "validation_errors": self._validation_errors,
            "error_rate": error_rate,
            "total_validation_time_ms": self._total_validation_time,
            "avg_validation_time_ms": avg_validation_time,
            "custom_validators": len(self._custom_validators),
            "strict_mode": self._strict_mode,
            "schema_version": self._schema_version,
        }

    # Properties
    @property
    def strict_mode(self) -> bool:
        """Check if strict validation mode is enabled."""
        return self._strict_mode

    @property
    def schema_version(self) -> str:
        """Get the validation schema version."""
        return self._schema_version

    @property
    def supports_custom_validators(self) -> bool:
        """Check if custom validators are supported."""
        return self._supports_custom_validators

    # Private helper methods
    def _create_validation_schema(self) -> Dict[str, Any]:
        """Create the validation schema."""
        return {
            "current_state": {"type": "string", "required": True},
            "characters": {"type": "dict", "required": True},
            "puzzles": {"type": "dict", "required": True},
            "zones": {"type": "dict", "required": True},
            "version": {"type": "string", "required": True},
            "checksum": {"type": "string", "required": False},
            "session_start_time": {"type": "number", "required": True},
            "total_play_time": {"type": "number", "required": True, "min": 0},
            "save_count": {"type": "integer", "required": True, "min": 0},
        }

    async def _validate_basic_structure(
        self, state_data: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Validate basic state data structure."""
        if not isinstance(state_data, dict):
            result.add_critical(
                "State data must be a dictionary", error_code="INVALID_STRUCTURE"
            )
            return

        # Check for required top-level fields
        required_fields = ["current_state", "characters", "puzzles", "zones", "version"]
        for field in required_fields:
            if field not in state_data:
                result.add_error(
                    f"Missing required field: {field}",
                    field_path=field,
                    error_code="MISSING_REQUIRED_FIELD",
                )

    async def _validate_against_schema(
        self, state_data: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Validate state data against schema."""
        for field_name, field_schema in self._validation_schema.items():
            if field_name in state_data:
                await self._validate_field_against_schema(
                    field_name, state_data[field_name], field_schema, result
                )
            elif field_schema.get("required", False):
                result.add_error(
                    f"Required field missing: {field_name}",
                    field_path=field_name,
                    error_code="MISSING_REQUIRED_FIELD",
                )

    async def _validate_field_against_schema(
        self,
        field_path: str,
        value: Any,
        schema: Dict[str, Any],
        result: ValidationResult,
    ) -> None:
        """Validate a field against its schema."""
        field_type = schema.get("type")

        # Type validation
        if field_type == "string" and not isinstance(value, str):
            result.add_error(
                f"Field {field_path} must be a string",
                field_path=field_path,
                error_code="INVALID_TYPE",
            )
        elif field_type == "integer" and not isinstance(value, int):
            result.add_error(
                f"Field {field_path} must be an integer",
                field_path=field_path,
                error_code="INVALID_TYPE",
            )
        elif field_type == "number" and not isinstance(value, (int, float)):
            result.add_error(
                f"Field {field_path} must be a number",
                field_path=field_path,
                error_code="INVALID_TYPE",
            )
        elif field_type == "dict" and not isinstance(value, dict):
            result.add_error(
                f"Field {field_path} must be a dictionary",
                field_path=field_path,
                error_code="INVALID_TYPE",
            )

        # Range validation
        if "min" in schema and isinstance(value, (int, float)):
            if value < schema["min"]:
                result.add_error(
                    f"Field {field_path} must be >= {schema['min']}",
                    field_path=field_path,
                    error_code="VALUE_TOO_LOW",
                )

        if "max" in schema and isinstance(value, (int, float)):
            if value > schema["max"]:
                result.add_error(
                    f"Field {field_path} must be <= {schema['max']}",
                    field_path=field_path,
                    error_code="VALUE_TOO_HIGH",
                )

    async def _validate_data_integrity(
        self, state_data: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Validate data integrity and consistency."""
        # Validate character data
        if "characters" in state_data:
            for char_id, char_data in state_data["characters"].items():
                char_result = await self.validate_character_data(char_data)
                result.merge(char_result)

        # Validate puzzle data
        if "puzzles" in state_data:
            for puzzle_id, puzzle_data in state_data["puzzles"].items():
                puzzle_result = await self.validate_puzzle_data(puzzle_data)
                result.merge(puzzle_result)

        # Validate zone data
        if "zones" in state_data:
            for zone_id, zone_data in state_data["zones"].items():
                zone_result = await self.validate_zone_data(zone_data)
                result.merge(zone_result)

    async def _apply_custom_validators(
        self, state_data: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Apply custom validation rules."""
        for field_path, validator in self._custom_validators.items():
            try:
                field_value = self._get_nested_field(state_data, field_path)
                if field_value is not None:
                    if not validator(field_value):
                        result.add_error(
                            f"Custom validation failed for {field_path}",
                            field_path=field_path,
                            error_code="CUSTOM_VALIDATION_FAILED",
                        )
            except Exception as e:
                result.add_warning(
                    f"Custom validator error for {field_path}: {str(e)}",
                    field_path=field_path,
                )

    async def _validate_cross_references(
        self, state_data: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Validate cross-references between data."""
        # Validate active character exists
        if "active_character" in state_data and state_data["active_character"]:
            active_char = state_data["active_character"]
            if (
                "characters" not in state_data
                or active_char not in state_data["characters"]
            ):
                result.add_error(
                    f"Active character '{active_char}' not found in characters",
                    field_path="active_character",
                    error_code="INVALID_REFERENCE",
                )

        # Validate completed puzzles exist
        if "completed_puzzles" in state_data and "puzzles" in state_data:
            for puzzle_id in state_data["completed_puzzles"]:
                if puzzle_id not in state_data["puzzles"]:
                    result.add_warning(
                        f"Completed puzzle '{puzzle_id}' not found in puzzles",
                        field_path="completed_puzzles",
                    )

    async def _validate_transition_context(
        self, context: Dict[str, Any], result: ValidationResult
    ) -> None:
        """Validate transition context data."""
        if not isinstance(context, dict):
            result.add_error(
                "Transition context must be a dictionary",
                field_path="context",
                error_code="INVALID_CONTEXT",
            )

    async def _validate_state_specific_rules(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]],
        result: ValidationResult,
    ) -> None:
        """Validate state-specific transition rules."""
        # Example: Combat state requires enemy_id in context
        if to_state == GameState.IN_COMBAT:
            if not context or "enemy_id" not in context:
                result.add_warning(
                    "Combat transition should include enemy_id in context",
                    field_path="context.enemy_id",
                )

    def _get_field_schema(self, field_path: str) -> Optional[Dict[str, Any]]:
        """Get schema for a specific field path."""
        return self._validation_schema.get(field_path)

    def _get_nested_field(self, data: Dict[str, Any], field_path: str) -> Any:
        """Get a nested field value using dot notation."""
        keys = field_path.split(".")
        current = data

        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None

        return current
