#!/usr/bin/env python3
"""
State Management Events
Event definitions for state management system integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
import time

# Import the existing event base classes
from ....characters.events.character_events import BaseEvent, GameEvent
from ..models.game_state_data import GameState, StateContext
from ..models.validation_result import ValidationResult


@dataclass
class StateTransitionEvent(GameEvent):
    """Event fired when state transitions occur."""

    from_state: GameState = field(default=GameState.MENU)
    to_state: GameState = field(default=GameState.MENU)
    context: StateContext = field(default_factory=StateContext)
    success: bool = True
    transition_time_ms: float = 0.0
    error_message: Optional[str] = None

    class Meta:
        cross_language = True
        typescript_interface = "IStateTransitionEvent"
        event_category = "state_management"
        priority = "high"


@dataclass
class StateSaveEvent(GameEvent):
    """Event fired when state is saved."""

    slot_name: str = ""
    success: bool = True
    save_time_ms: float = 0.0
    file_size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    class Meta:
        cross_language = True
        typescript_interface = "IStateSaveEvent"
        event_category = "state_management"
        priority = "medium"


@dataclass
class StateLoadEvent(GameEvent):
    """Event fired when state is loaded."""

    slot_name: str = ""
    success: bool = True
    load_time_ms: float = 0.0
    state_version: str = "1.0.0"
    metadata: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    class Meta:
        cross_language = True
        typescript_interface = "IStateLoadEvent"
        event_category = "state_management"
        priority = "medium"


@dataclass
class StateValidationEvent(GameEvent):
    """Event fired when state validation occurs."""

    validation_result: ValidationResult = field(
        default_factory=lambda: ValidationResult(is_valid=True)
    )
    state: GameState = field(default=GameState.MENU)
    validation_type: str = (
        "integrity"  # "integrity", "transition", "schema", "initialization"
    )

    class Meta:
        cross_language = True
        typescript_interface = "IStateValidationEvent"
        event_category = "state_management"
        priority = "low"


@dataclass
class StateDataChangedEvent(GameEvent):
    """Event fired when state data is modified."""

    changed_fields: List[str] = field(default_factory=list)
    previous_values: Dict[str, Any] = field(default_factory=dict)
    new_values: Dict[str, Any] = field(default_factory=dict)
    change_source: str = "system"  # "user", "system", "load", "auto"

    class Meta:
        cross_language = True
        typescript_interface = "IStateDataChangedEvent"
        event_category = "state_management"
        priority = "low"


@dataclass
class StateSnapshotCreatedEvent(GameEvent):
    """Event fired when a state snapshot is created."""

    snapshot_id: str = ""
    snapshot_name: str = ""
    creation_time_ms: float = 0.0
    snapshot_size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    class Meta:
        cross_language = True
        typescript_interface = "IStateSnapshotCreatedEvent"
        event_category = "state_management"
        priority = "low"


@dataclass
class StateSnapshotRestoredEvent(GameEvent):
    """Event fired when a state snapshot is restored."""

    snapshot_id: str = ""
    snapshot_name: str = ""
    restoration_time_ms: float = 0.0
    previous_state: GameState = field(default=GameState.MENU)
    restored_state: GameState = field(default=GameState.MENU)

    class Meta:
        cross_language = True
        typescript_interface = "IStateSnapshotRestoredEvent"
        event_category = "state_management"
        priority = "medium"


@dataclass
class StateCompressionEvent(GameEvent):
    """Event fired when state compression occurs."""

    operation: str = "compress"  # "compress", "decompress"
    original_size_bytes: int = 0
    compressed_size_bytes: int = 0
    compression_ratio: float = 0.0
    compression_time_ms: float = 0.0
    algorithm: str = "gzip"

    class Meta:
        cross_language = True
        typescript_interface = "IStateCompressionEvent"
        event_category = "state_management"
        priority = "low"


@dataclass
class StateHistoryEvent(GameEvent):
    """Event fired when state history is updated."""

    operation: str = "add"  # "add", "clear", "trim"
    history_size: int = 0
    max_history_size: int = 100
    oldest_entry_timestamp: Optional[float] = None
    newest_entry_timestamp: Optional[float] = None

    class Meta:
        cross_language = True
        typescript_interface = "IStateHistoryEvent"
        event_category = "state_management"
        priority = "low"


@dataclass
class StatePersistenceEvent(GameEvent):
    """Event fired for persistence operations."""

    operation: str = "save"  # "save", "load", "delete", "list"
    backend: str = "filesystem"  # "filesystem", "database", "cloud", "memory"
    slot_name: Optional[str] = None
    success: bool = True
    operation_time_ms: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    class Meta:
        cross_language = True
        typescript_interface = "IStatePersistenceEvent"
        event_category = "state_management"
        priority = "medium"


@dataclass
class StateManagerInitializedEvent(GameEvent):
    """Event fired when the state manager is initialized."""

    initialization_time_ms: float = 0.0
    initial_state: GameState = field(default=GameState.MENU)
    components_initialized: List[str] = field(default_factory=list)
    success: bool = True
    error_message: Optional[str] = None

    class Meta:
        cross_language = True
        typescript_interface = "IStateManagerInitializedEvent"
        event_category = "state_management"
        priority = "high"


@dataclass
class StateManagerShutdownEvent(GameEvent):
    """Event fired when the state manager is shut down."""

    shutdown_time_ms: float = 0.0
    final_state: GameState = field(default=GameState.MENU)
    auto_save_performed: bool = False
    cleanup_performed: bool = True

    class Meta:
        cross_language = True
        typescript_interface = "IStateManagerShutdownEvent"
        event_category = "state_management"
        priority = "medium"


# Event factory functions for convenience
def create_transition_event(
    from_state: GameState,
    to_state: GameState,
    context: StateContext,
    success: bool,
    transition_time_ms: float,
    error_message: Optional[str] = None,
) -> StateTransitionEvent:
    """Create a state transition event."""
    return StateTransitionEvent(
        from_state=from_state,
        to_state=to_state,
        context=context,
        success=success,
        transition_time_ms=transition_time_ms,
        error_message=error_message,
    )


def create_save_event(
    slot_name: str,
    success: bool,
    save_time_ms: float,
    file_size_bytes: int,
    metadata: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> StateSaveEvent:
    """Create a state save event."""
    return StateSaveEvent(
        slot_name=slot_name,
        success=success,
        save_time_ms=save_time_ms,
        file_size_bytes=file_size_bytes,
        metadata=metadata or {},
        error_message=error_message,
    )


def create_load_event(
    slot_name: str,
    success: bool,
    load_time_ms: float,
    state_version: str,
    metadata: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> StateLoadEvent:
    """Create a state load event."""
    return StateLoadEvent(
        slot_name=slot_name,
        success=success,
        load_time_ms=load_time_ms,
        state_version=state_version,
        metadata=metadata or {},
        error_message=error_message,
    )


def create_validation_event(
    validation_result: ValidationResult, state: GameState, validation_type: str
) -> StateValidationEvent:
    """Create a state validation event."""
    return StateValidationEvent(
        validation_result=validation_result,
        state=state,
        validation_type=validation_type,
    )


def create_data_changed_event(
    changed_fields: List[str],
    previous_values: Dict[str, Any],
    new_values: Dict[str, Any],
    change_source: str,
) -> StateDataChangedEvent:
    """Create a state data changed event."""
    return StateDataChangedEvent(
        changed_fields=changed_fields,
        previous_values=previous_values,
        new_values=new_values,
        change_source=change_source,
    )
