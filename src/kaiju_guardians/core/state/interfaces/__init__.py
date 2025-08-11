#!/usr/bin/env python3
"""
Game State Management Interfaces
Core interfaces for state management system components.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from .i_game_state_manager import IGameStateManager
from .i_state_serializer import IStateSerializer, SerializationFormat
from .i_state_validator import IStateValidator
from .i_state_persistence import IStatePersistence, StorageBackend, SaveSlot
from .i_state_transition import IStateTransition
from .i_state_snapshot import IStateSnapshot
from .i_state_history import IStateHistory
from .i_state_compression import IStateCompression

__all__ = [
    "IGameStateManager",
    "IStateSerializer",
    "SerializationFormat",
    "IStateValidator",
    "IStatePersistence",
    "StorageBackend",
    "SaveSlot",
    "IStateTransition",
    "IStateSnapshot",
    "IStateHistory",
    "IStateCompression",
]
