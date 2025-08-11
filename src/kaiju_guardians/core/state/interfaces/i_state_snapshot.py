#!/usr/bin/env python3
"""
State Snapshot Interface
Interface for state snapshot operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from ..models.game_state_data import GameStateData


class IStateSnapshot(ABC):
    """Interface for state snapshot operations."""

    @abstractmethod
    async def create_snapshot(
        self,
        snapshot_name: str,
        state_data: GameStateData,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Create a state snapshot.

        Args:
            snapshot_name: Name for the snapshot
            state_data: State data to snapshot
            metadata: Optional metadata

        Returns:
            Snapshot ID
        """
        pass

    @abstractmethod
    async def restore_snapshot(self, snapshot_id: str) -> Optional[GameStateData]:
        """
        Restore state from snapshot.

        Args:
            snapshot_id: ID of the snapshot to restore

        Returns:
            Restored state data or None if not found
        """
        pass

    @abstractmethod
    async def delete_snapshot(self, snapshot_id: str) -> bool:
        """
        Delete a snapshot.

        Args:
            snapshot_id: ID of the snapshot to delete

        Returns:
            True if deletion successful, False otherwise
        """
        pass

    @abstractmethod
    async def list_snapshots(self) -> List[Dict[str, Any]]:
        """
        List all snapshots.

        Returns:
            List of snapshot information dictionaries
        """
        pass

    @abstractmethod
    async def get_snapshot_metadata(self, snapshot_id: str) -> Optional[Dict[str, Any]]:
        """
        Get snapshot metadata.

        Args:
            snapshot_id: ID of the snapshot

        Returns:
            Metadata dictionary or None if not found
        """
        pass
