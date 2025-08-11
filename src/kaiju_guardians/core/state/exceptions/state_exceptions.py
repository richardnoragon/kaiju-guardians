#!/usr/bin/env python3
"""
State Management Exceptions
Custom exceptions for state management operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from typing import Optional, List, Any
from ..models.game_state_data import GameState


class StateManagementException(Exception):
    """Base exception for state management errors."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        metadata: Optional[dict] = None,
    ):
        super().__init__(message)
        self.error_code = error_code
        self.metadata = metadata or {}
        self.message = message

    def __str__(self) -> str:
        """String representation of the exception."""
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        return {
            "exception_type": self.__class__.__name__,
            "message": self.message,
            "error_code": self.error_code,
            "metadata": self.metadata,
        }


class StateTransitionException(StateManagementException):
    """Raised when state transition fails."""

    def __init__(
        self,
        from_state: GameState,
        to_state: GameState,
        reason: str,
        error_code: Optional[str] = None,
    ):
        message = (
            f"Cannot transition from {from_state.value} to {to_state.value}: {reason}"
        )
        super().__init__(message, error_code or "STATE_TRANSITION_FAILED")
        self.from_state = from_state
        self.to_state = to_state
        self.reason = reason

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "from_state": self.from_state.value,
                "to_state": self.to_state.value,
                "reason": self.reason,
            }
        )
        return result


class StateValidationException(StateManagementException):
    """Raised when state validation fails."""

    def __init__(
        self,
        validation_errors: List[str],
        field_path: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State validation failed: {'; '.join(validation_errors)}"
        super().__init__(message, error_code or "STATE_VALIDATION_FAILED")
        self.validation_errors = validation_errors
        self.field_path = field_path

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {"validation_errors": self.validation_errors, "field_path": self.field_path}
        )
        return result


class StatePersistenceException(StateManagementException):
    """Raised when save/load operations fail."""

    def __init__(
        self,
        operation: str,
        slot_name: str,
        reason: str,
        backend: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State {operation} failed for slot '{slot_name}': {reason}"
        super().__init__(message, error_code or f"STATE_{operation.upper()}_FAILED")
        self.operation = operation
        self.slot_name = slot_name
        self.reason = reason
        self.backend = backend

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "operation": self.operation,
                "slot_name": self.slot_name,
                "reason": self.reason,
                "backend": self.backend,
            }
        )
        return result


class StateSerializationException(StateManagementException):
    """Raised when serialization/deserialization fails."""

    def __init__(
        self,
        operation: str,
        format_type: str,
        reason: str,
        data_size: Optional[int] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State {operation} failed for format '{format_type}': {reason}"
        super().__init__(message, error_code or f"STATE_{operation.upper()}_FAILED")
        self.operation = operation
        self.format_type = format_type
        self.reason = reason
        self.data_size = data_size

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "operation": self.operation,
                "format_type": self.format_type,
                "reason": self.reason,
                "data_size": self.data_size,
            }
        )
        return result


class StateCorruptionException(StateManagementException):
    """Raised when state data is corrupted."""

    def __init__(
        self,
        corruption_type: str,
        details: str,
        checksum_expected: Optional[str] = None,
        checksum_actual: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State corruption detected ({corruption_type}): {details}"
        super().__init__(message, error_code or "STATE_CORRUPTION_DETECTED")
        self.corruption_type = corruption_type
        self.details = details
        self.checksum_expected = checksum_expected
        self.checksum_actual = checksum_actual

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "corruption_type": self.corruption_type,
                "details": self.details,
                "checksum_expected": self.checksum_expected,
                "checksum_actual": self.checksum_actual,
            }
        )
        return result


class StateVersionMismatchException(StateManagementException):
    """Raised when state version doesn't match game version."""

    def __init__(
        self,
        state_version: str,
        game_version: str,
        migration_available: bool = False,
        error_code: Optional[str] = None,
    ):
        message = f"State version mismatch: state={state_version}, game={game_version}"
        super().__init__(message, error_code or "STATE_VERSION_MISMATCH")
        self.state_version = state_version
        self.game_version = game_version
        self.migration_available = migration_available

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "state_version": self.state_version,
                "game_version": self.game_version,
                "migration_available": self.migration_available,
            }
        )
        return result


class StateInitializationException(StateManagementException):
    """Raised when state manager initialization fails."""

    def __init__(
        self,
        component: str,
        reason: str,
        initialization_step: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State manager initialization failed for {component}: {reason}"
        super().__init__(message, error_code or "STATE_INITIALIZATION_FAILED")
        self.component = component
        self.reason = reason
        self.initialization_step = initialization_step

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "component": self.component,
                "reason": self.reason,
                "initialization_step": self.initialization_step,
            }
        )
        return result


class StateSnapshotException(StateManagementException):
    """Raised when snapshot operations fail."""

    def __init__(
        self,
        operation: str,
        snapshot_id: str,
        reason: str,
        snapshot_name: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        message = f"Snapshot {operation} failed for '{snapshot_id}': {reason}"
        super().__init__(message, error_code or f"SNAPSHOT_{operation.upper()}_FAILED")
        self.operation = operation
        self.snapshot_id = snapshot_id
        self.reason = reason
        self.snapshot_name = snapshot_name

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "operation": self.operation,
                "snapshot_id": self.snapshot_id,
                "reason": self.reason,
                "snapshot_name": self.snapshot_name,
            }
        )
        return result


class StateCompressionException(StateManagementException):
    """Raised when compression/decompression operations fail."""

    def __init__(
        self,
        operation: str,
        algorithm: str,
        reason: str,
        data_size: Optional[int] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State {operation} failed with {algorithm}: {reason}"
        super().__init__(message, error_code or f"STATE_{operation.upper()}_FAILED")
        self.operation = operation
        self.algorithm = algorithm
        self.reason = reason
        self.data_size = data_size

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "operation": self.operation,
                "algorithm": self.algorithm,
                "reason": self.reason,
                "data_size": self.data_size,
            }
        )
        return result


class StateHistoryException(StateManagementException):
    """Raised when state history operations fail."""

    def __init__(
        self,
        operation: str,
        reason: str,
        history_size: Optional[int] = None,
        error_code: Optional[str] = None,
    ):
        message = f"State history {operation} failed: {reason}"
        super().__init__(
            message, error_code or f"STATE_HISTORY_{operation.upper()}_FAILED"
        )
        self.operation = operation
        self.reason = reason
        self.history_size = history_size

    def to_dict(self) -> dict:
        """Convert exception to dictionary for serialization."""
        result = super().to_dict()
        result.update(
            {
                "operation": self.operation,
                "reason": self.reason,
                "history_size": self.history_size,
            }
        )
        return result


# Exception factory functions for convenience
def create_transition_exception(
    from_state: GameState, to_state: GameState, reason: str
) -> StateTransitionException:
    """Create a state transition exception."""
    return StateTransitionException(from_state, to_state, reason)


def create_validation_exception(
    validation_errors: List[str], field_path: Optional[str] = None
) -> StateValidationException:
    """Create a state validation exception."""
    return StateValidationException(validation_errors, field_path)


def create_persistence_exception(
    operation: str, slot_name: str, reason: str, backend: Optional[str] = None
) -> StatePersistenceException:
    """Create a state persistence exception."""
    return StatePersistenceException(operation, slot_name, reason, backend)


def create_serialization_exception(
    operation: str, format_type: str, reason: str, data_size: Optional[int] = None
) -> StateSerializationException:
    """Create a state serialization exception."""
    return StateSerializationException(operation, format_type, reason, data_size)


def create_corruption_exception(
    corruption_type: str,
    details: str,
    checksum_expected: Optional[str] = None,
    checksum_actual: Optional[str] = None,
) -> StateCorruptionException:
    """Create a state corruption exception."""
    return StateCorruptionException(
        corruption_type, details, checksum_expected, checksum_actual
    )


def create_version_mismatch_exception(
    state_version: str, game_version: str, migration_available: bool = False
) -> StateVersionMismatchException:
    """Create a state version mismatch exception."""
    return StateVersionMismatchException(
        state_version, game_version, migration_available
    )
