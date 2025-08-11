#!/usr/bin/env python3
"""
State History Interface
Interface for state history operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from ..models.game_state_data import GameStateData


class IStateHistory(ABC):
    """Interface for state history operations."""

    @abstractmethod
    async def add_entry(
        self, state_data: GameStateData, metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a state entry to history.

        Args:
            state_data: State data to add
            metadata: Optional metadata

        Returns:
            Entry ID
        """
        pass

    @abstractmethod
    async def get_entry(self, entry_id: str) -> Optional[GameStateData]:
        """
        Get a specific history entry.

        Args:
            entry_id: ID of the entry

        Returns:
            State data or None if not found
        """
        pass

    @abstractmethod
    async def get_recent_entries(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent history entries.

        Args:
            count: Number of entries to retrieve

        Returns:
            List of history entries
        """
        pass

    @abstractmethod
    async def clear_history(self) -> None:
        """Clear all history entries."""
        pass

    @abstractmethod
    async def trim_history(self, max_entries: int) -> int:
        """
        Trim history to maximum number of entries.

        Args:
            max_entries: Maximum entries to keep

        Returns:
            Number of entries removed
        """
        pass

    @abstractmethod
    def get_history_size(self) -> int:
        """
        Get the current history size.

        Returns:
            Number of entries in history
        """
        pass
