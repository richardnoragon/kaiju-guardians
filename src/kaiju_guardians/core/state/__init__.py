#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Game State Management System
Comprehensive state management framework with persistence, validation, and event integration.

This module provides a complete game state management system with:
- Hierarchical state machine with event-driven transitions
- Multiple serialization formats (JSON, Binary, Compressed)
- Schema-based validation with integrity checking
- Multi-backend persistence (file, database, cloud, memory)
- State versioning and history tracking
- Performance optimization with compression and caching
- Full DI Container and Event System integration

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

# Core interfaces
from .interfaces.i_game_state_manager import IGameStateManager
from .interfaces.i_state_serializer import IStateSerializer, SerializationFormat
from .interfaces.i_state_validator import IStateValidator
from .interfaces.i_state_persistence import IStatePersistence, StorageBackend, SaveSlot
from .interfaces.i_state_transition import IStateTransition
from .interfaces.i_state_snapshot import IStateSnapshot
from .interfaces.i_state_history import IStateHistory
from .interfaces.i_state_compression import IStateCompression

# Data models
from .models.game_state_data import (
    GameState,
    GameStateData,
    StateContext,
    CharacterStateData,
    PuzzleStateData,
    ZoneStateData,
)
from .models.validation_result import (
    ValidationResult,
    ValidationIssue,
    ValidationSeverity,
)

# Events
from .events.state_events import (
    StateTransitionEvent,
    StateSaveEvent,
    StateLoadEvent,
    StateValidationEvent,
    StateDataChangedEvent,
)

# Exceptions
from .exceptions.state_exceptions import (
    StateManagementException,
    StateTransitionException,
    StateValidationException,
    StatePersistenceException,
    StateSerializationException,
    StateCorruptionException,
    StateVersionMismatchException,
)

# Implementations
from .implementations.game_state_manager import GameStateManager
from .implementations.state_serializer import StateSerializer
from .implementations.state_validator import StateValidator
from .implementations.state_persistence import StatePersistence
from .implementations.state_transition import StateTransition
from .implementations.state_snapshot import StateSnapshot
from .implementations.state_history import StateHistory
from .implementations.state_compression import StateCompression

# DI Container
from .container.game_state_container import GameStateContainer

# Utilities
from .utils.state_utils import StateUtils
from .utils.checksum_utils import ChecksumUtils

__all__ = [
    # Core interfaces
    "IGameStateManager",
    "IStateSerializer",
    "IStateValidator",
    "IStatePersistence",
    "IStateTransition",
    "IStateSnapshot",
    "IStateHistory",
    "IStateCompression",
    # Enums and data classes
    "SerializationFormat",
    "StorageBackend",
    "SaveSlot",
    "GameState",
    "GameStateData",
    "StateContext",
    "CharacterStateData",
    "PuzzleStateData",
    "ZoneStateData",
    "ValidationResult",
    "ValidationIssue",
    "ValidationSeverity",
    # Events
    "StateTransitionEvent",
    "StateSaveEvent",
    "StateLoadEvent",
    "StateValidationEvent",
    "StateDataChangedEvent",
    # Exceptions
    "StateManagementException",
    "StateTransitionException",
    "StateValidationException",
    "StatePersistenceException",
    "StateSerializationException",
    "StateCorruptionException",
    "StateVersionMismatchException",
    # Implementations
    "GameStateManager",
    "StateSerializer",
    "StateValidator",
    "StatePersistence",
    "StateTransition",
    "StateSnapshot",
    "StateHistory",
    "StateCompression",
    # DI Container
    "GameStateContainer",
    # Utilities
    "StateUtils",
    "ChecksumUtils",
]

# Version information
__version__ = "1.0.0"
__author__ = "Kaiju Guardians Development Team"
__email__ = "dev@kaijuguardians.com"
__status__ = "Production"
