#!/usr/bin/env python3
"""
State Snapshot Implementation
Concrete implementation of state snapshot operations for versioning.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
import uuid
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict
from ..interfaces.i_state_snapshot import IStateSnapshot
from ..interfaces.i_state_serializer import SerializationFormat
from ..models.game_state_data import GameStateData
from ..exceptions.state_exceptions import StateSnapshotException
from ..utils.checksum_utils import ChecksumUtils
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@dataclass
class SnapshotMetadata:
    """Metadata for a state snapshot."""

    snapshot_id: str
    name: str
    description: str
    timestamp: float
    version: str
    checksum: str
    size_bytes: int
    format: SerializationFormat
    tags: List[str] = field(default_factory=list)
    user_data: Dict[str, Any] = field(default_factory=dict)


@injectable
class StateSnapshot(IStateSnapshot):
    """
    Concrete implementation of state snapshots.

    Provides versioning, rollback capabilities, and snapshot management
    with metadata and integrity checking.
    """

    def __init__(self):
        """Initialize the state snapshot manager."""
        self._snapshots: Dict[str, bytes] = {}
        self._metadata: Dict[str, SnapshotMetadata] = {}
        self._max_snapshots = 100
        self._auto_cleanup_enabled = True
        self._default_format = SerializationFormat.COMPRESSED_JSON

        # Performance tracking
        self._snapshot_count = 0
        self._restore_count = 0
        self._total_snapshot_time = 0.0
        self._total_restore_time = 0.0

        logger.debug("StateSnapshot initialized")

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
        start_time = time.perf_counter()

        try:
            # Generate unique snapshot ID
            snapshot_id = str(uuid.uuid4())

            # Convert GameStateData to dictionary for serialization
            state_dict = asdict(state_data)

            # Serialize the state data
            serialized_data = await self._serialize_state_data(state_dict)

            # Calculate checksum
            checksum = ChecksumUtils.calculate_sha256(serialized_data)

            # Create snapshot metadata
            snapshot_metadata = SnapshotMetadata(
                snapshot_id=snapshot_id,
                name=snapshot_name,
                description=metadata.get("description", "") if metadata else "",
                timestamp=time.time(),
                version="1.0.0",
                checksum=checksum,
                size_bytes=len(serialized_data),
                format=self._default_format,
                tags=metadata.get("tags", []) if metadata else [],
                user_data=metadata or {},
            )

            # Store snapshot and metadata
            self._snapshots[snapshot_id] = serialized_data
            self._metadata[snapshot_id] = snapshot_metadata

            # Auto-cleanup if needed
            if self._auto_cleanup_enabled:
                await self._cleanup_old_snapshots()

            # Update statistics
            snapshot_time = (time.perf_counter() - start_time) * 1000
            self._snapshot_count += 1
            self._total_snapshot_time += snapshot_time

            logger.info(
                f"Snapshot created: '{snapshot_name}' ({snapshot_id}) "
                f"in {snapshot_time:.2f}ms ({len(serialized_data)} bytes)"
            )

            return snapshot_id

        except Exception as e:
            snapshot_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to create snapshot after {snapshot_time:.2f}ms: {e}")
            raise StateSnapshotException(
                operation="create",
                snapshot_id="",
                reason=str(e),
                snapshot_name=snapshot_name,
            ) from e

    async def restore_snapshot(self, snapshot_id: str) -> Optional[GameStateData]:
        """
        Restore state from snapshot.

        Args:
            snapshot_id: ID of the snapshot to restore

        Returns:
            Restored state data or None if not found
        """
        start_time = time.perf_counter()

        try:
            if snapshot_id not in self._snapshots:
                logger.warning(f"Snapshot not found: {snapshot_id}")
                return None

            # Get snapshot data and metadata
            serialized_data = self._snapshots[snapshot_id]
            metadata = self._metadata[snapshot_id]

            # Verify integrity
            calculated_checksum = ChecksumUtils.calculate_sha256(serialized_data)
            if calculated_checksum != metadata.checksum:
                raise StateSnapshotException(
                    operation="restore",
                    snapshot_id=snapshot_id,
                    reason="Checksum verification failed - snapshot corrupted",
                    snapshot_name=metadata.name,
                )

            # Deserialize the state data
            state_dict = await self._deserialize_state_data(
                serialized_data, metadata.format
            )

            # Convert dictionary back to GameStateData
            state_data = self._dict_to_game_state_data(state_dict)

            # Update statistics
            restore_time = (time.perf_counter() - start_time) * 1000
            self._restore_count += 1
            self._total_restore_time += restore_time

            logger.info(
                f"Snapshot restored: '{metadata.name}' ({snapshot_id}) "
                f"in {restore_time:.2f}ms ({len(serialized_data)} bytes)"
            )

            return state_data

        except StateSnapshotException:
            raise
        except Exception as e:
            restore_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to restore snapshot after {restore_time:.2f}ms: {e}")
            raise StateSnapshotException(
                operation="restore", snapshot_id=snapshot_id, reason=str(e)
            ) from e

    async def delete_snapshot(self, snapshot_id: str) -> bool:
        """
        Delete a snapshot.

        Args:
            snapshot_id: ID of the snapshot to delete

        Returns:
            True if deletion successful, False otherwise
        """
        try:
            if snapshot_id not in self._snapshots:
                return False

            metadata = self._metadata[snapshot_id]

            # Remove snapshot and metadata
            del self._snapshots[snapshot_id]
            del self._metadata[snapshot_id]

            logger.info(f"Snapshot deleted: '{metadata.name}' ({snapshot_id})")
            return True

        except Exception as e:
            logger.error(f"Failed to delete snapshot: {e}")
            raise StateSnapshotException(
                operation="delete", snapshot_id=snapshot_id, reason=str(e)
            ) from e

    async def list_snapshots(self) -> List[Dict[str, Any]]:
        """
        List all snapshots.

        Returns:
            List of snapshot information dictionaries
        """
        try:
            snapshots = []

            for snapshot_id, metadata in self._metadata.items():
                snapshot_info = {
                    "snapshot_id": snapshot_id,
                    "name": metadata.name,
                    "description": metadata.description,
                    "timestamp": metadata.timestamp,
                    "version": metadata.version,
                    "size_bytes": metadata.size_bytes,
                    "format": metadata.format.value,
                    "tags": metadata.tags,
                    "checksum": metadata.checksum,
                }
                snapshots.append(snapshot_info)

            # Sort by timestamp (newest first)
            snapshots.sort(key=lambda x: x["timestamp"], reverse=True)

            logger.debug(f"Listed {len(snapshots)} snapshots")
            return snapshots

        except Exception as e:
            logger.error(f"Failed to list snapshots: {e}")
            raise StateSnapshotException(
                operation="list", snapshot_id="", reason=str(e)
            ) from e

    async def get_snapshot_metadata(self, snapshot_id: str) -> Optional[Dict[str, Any]]:
        """
        Get snapshot metadata.

        Args:
            snapshot_id: ID of the snapshot

        Returns:
            Metadata dictionary or None if not found
        """
        if snapshot_id not in self._metadata:
            return None

        metadata = self._metadata[snapshot_id]
        return {
            "snapshot_id": metadata.snapshot_id,
            "name": metadata.name,
            "description": metadata.description,
            "timestamp": metadata.timestamp,
            "version": metadata.version,
            "size_bytes": metadata.size_bytes,
            "format": metadata.format.value,
            "tags": metadata.tags,
            "checksum": metadata.checksum,
            "user_data": metadata.user_data,
        }

    async def update_snapshot_metadata(
        self,
        snapshot_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        user_data: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Update snapshot metadata.

        Args:
            snapshot_id: ID of the snapshot
            name: New name (optional)
            description: New description (optional)
            tags: New tags (optional)
            user_data: New user data (optional)

        Returns:
            True if update successful, False if snapshot not found
        """
        try:
            if snapshot_id not in self._metadata:
                return False

            metadata = self._metadata[snapshot_id]

            # Update fields if provided
            if name is not None:
                metadata.name = name
            if description is not None:
                metadata.description = description
            if tags is not None:
                metadata.tags = tags
            if user_data is not None:
                metadata.user_data = user_data

            logger.debug(f"Updated metadata for snapshot: {snapshot_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to update snapshot metadata: {e}")
            raise StateSnapshotException(
                operation="update_metadata", snapshot_id=snapshot_id, reason=str(e)
            ) from e

    async def verify_snapshot_integrity(self, snapshot_id: str) -> bool:
        """
        Verify the integrity of a snapshot.

        Args:
            snapshot_id: ID of the snapshot to verify

        Returns:
            True if snapshot is valid, False otherwise
        """
        try:
            if snapshot_id not in self._snapshots:
                return False

            serialized_data = self._snapshots[snapshot_id]
            metadata = self._metadata[snapshot_id]

            # Verify checksum
            calculated_checksum = ChecksumUtils.calculate_sha256(serialized_data)
            if calculated_checksum != metadata.checksum:
                logger.warning(f"Checksum mismatch for snapshot {snapshot_id}")
                return False

            # Verify size
            if len(serialized_data) != metadata.size_bytes:
                logger.warning(f"Size mismatch for snapshot {snapshot_id}")
                return False

            # Try to deserialize to ensure data is valid
            try:
                await self._deserialize_state_data(serialized_data, metadata.format)
            except Exception:
                logger.warning(f"Deserialization failed for snapshot {snapshot_id}")
                return False

            return True

        except Exception as e:
            logger.error(f"Failed to verify snapshot integrity: {e}")
            return False

    async def compare_snapshots(
        self, snapshot_id1: str, snapshot_id2: str
    ) -> Dict[str, Any]:
        """
        Compare two snapshots.

        Args:
            snapshot_id1: ID of the first snapshot
            snapshot_id2: ID of the second snapshot

        Returns:
            Comparison result dictionary
        """
        try:
            # Check if both snapshots exist
            if snapshot_id1 not in self._snapshots:
                raise StateSnapshotException(
                    operation="compare",
                    snapshot_id=snapshot_id1,
                    reason="First snapshot not found",
                )

            if snapshot_id2 not in self._snapshots:
                raise StateSnapshotException(
                    operation="compare",
                    snapshot_id=snapshot_id2,
                    reason="Second snapshot not found",
                )

            # Get metadata
            metadata1 = self._metadata[snapshot_id1]
            metadata2 = self._metadata[snapshot_id2]

            # Compare checksums
            identical = metadata1.checksum == metadata2.checksum

            # Calculate size difference
            size_diff = metadata2.size_bytes - metadata1.size_bytes

            # Calculate time difference
            time_diff = metadata2.timestamp - metadata1.timestamp

            comparison = {
                "snapshot1": {
                    "id": snapshot_id1,
                    "name": metadata1.name,
                    "timestamp": metadata1.timestamp,
                    "size_bytes": metadata1.size_bytes,
                    "checksum": metadata1.checksum,
                },
                "snapshot2": {
                    "id": snapshot_id2,
                    "name": metadata2.name,
                    "timestamp": metadata2.timestamp,
                    "size_bytes": metadata2.size_bytes,
                    "checksum": metadata2.checksum,
                },
                "identical": identical,
                "size_difference_bytes": size_diff,
                "time_difference_seconds": time_diff,
                "comparison_timestamp": time.time(),
            }

            logger.debug(f"Compared snapshots {snapshot_id1} and {snapshot_id2}")
            return comparison

        except StateSnapshotException:
            raise
        except Exception as e:
            logger.error(f"Failed to compare snapshots: {e}")
            raise StateSnapshotException(
                operation="compare", snapshot_id=snapshot_id1, reason=str(e)
            ) from e

    async def cleanup_snapshots(
        self, max_age_days: Optional[int] = None, max_count: Optional[int] = None
    ) -> int:
        """
        Clean up old snapshots.

        Args:
            max_age_days: Maximum age in days (optional)
            max_count: Maximum number of snapshots to keep (optional)

        Returns:
            Number of snapshots cleaned up
        """
        try:
            cleaned_count = 0
            current_time = time.time()

            # Get sorted list of snapshots (oldest first)
            sorted_snapshots = sorted(
                self._metadata.items(), key=lambda x: x[1].timestamp
            )

            # Clean up by age
            if max_age_days is not None:
                cutoff_time = current_time - (max_age_days * 24 * 60 * 60)

                for snapshot_id, metadata in sorted_snapshots:
                    if metadata.timestamp < cutoff_time:
                        await self.delete_snapshot(snapshot_id)
                        cleaned_count += 1

            # Clean up by count
            if max_count is not None:
                remaining_snapshots = [
                    (sid, meta)
                    for sid, meta in sorted_snapshots
                    if sid in self._snapshots  # Still exists after age cleanup
                ]

                if len(remaining_snapshots) > max_count:
                    excess_count = len(remaining_snapshots) - max_count

                    for i in range(excess_count):
                        snapshot_id = remaining_snapshots[i][0]
                        await self.delete_snapshot(snapshot_id)
                        cleaned_count += 1

            logger.info(f"Cleaned up {cleaned_count} snapshots")
            return cleaned_count

        except Exception as e:
            logger.error(f"Failed to cleanup snapshots: {e}")
            return 0

    def get_snapshot_statistics(self) -> Dict[str, Any]:
        """
        Get snapshot performance statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_snapshot_time = (
            self._total_snapshot_time / self._snapshot_count
            if self._snapshot_count > 0
            else 0.0
        )

        avg_restore_time = (
            self._total_restore_time / self._restore_count
            if self._restore_count > 0
            else 0.0
        )

        total_size = sum(metadata.size_bytes for metadata in self._metadata.values())

        return {
            "snapshot_count": self._snapshot_count,
            "restore_count": self._restore_count,
            "total_snapshot_time_ms": self._total_snapshot_time,
            "total_restore_time_ms": self._total_restore_time,
            "avg_snapshot_time_ms": avg_snapshot_time,
            "avg_restore_time_ms": avg_restore_time,
            "active_snapshots": len(self._snapshots),
            "total_size_bytes": total_size,
            "max_snapshots": self._max_snapshots,
            "auto_cleanup_enabled": self._auto_cleanup_enabled,
            "default_format": self._default_format.value,
        }

    def configure_snapshot_manager(
        self,
        max_snapshots: Optional[int] = None,
        auto_cleanup_enabled: Optional[bool] = None,
        default_format: Optional[SerializationFormat] = None,
    ) -> None:
        """
        Configure snapshot manager settings.

        Args:
            max_snapshots: Maximum number of snapshots to keep
            auto_cleanup_enabled: Whether to enable automatic cleanup
            default_format: Default serialization format
        """
        if max_snapshots is not None:
            self._max_snapshots = max_snapshots
            logger.debug(f"Max snapshots set to: {max_snapshots}")

        if auto_cleanup_enabled is not None:
            self._auto_cleanup_enabled = auto_cleanup_enabled
            logger.debug(f"Auto cleanup enabled: {auto_cleanup_enabled}")

        if default_format is not None:
            self._default_format = default_format
            logger.debug(f"Default format set to: {default_format.value}")

    # Properties
    @property
    def snapshot_count(self) -> int:
        """Get the number of active snapshots."""
        return len(self._snapshots)

    @property
    def max_snapshots(self) -> int:
        """Get the maximum number of snapshots."""
        return self._max_snapshots

    @property
    def auto_cleanup_enabled(self) -> bool:
        """Check if auto cleanup is enabled."""
        return self._auto_cleanup_enabled

    @property
    def default_format(self) -> SerializationFormat:
        """Get the default serialization format."""
        return self._default_format

    # Private helper methods
    async def _serialize_state_data(self, state_dict: Dict[str, Any]) -> bytes:
        """Serialize state data using the configured format."""
        # Import here to avoid circular imports
        from .state_serializer import StateSerializer

        serializer = StateSerializer()
        return await serializer.serialize(state_dict, self._default_format)

    async def _deserialize_state_data(
        self, data: bytes, format: SerializationFormat
    ) -> Dict[str, Any]:
        """Deserialize state data using the specified format."""
        # Import here to avoid circular imports
        from .state_serializer import StateSerializer

        serializer = StateSerializer()
        return await serializer.deserialize(data, format)

    def _dict_to_game_state_data(self, state_dict: Dict[str, Any]) -> GameStateData:
        """Convert a dictionary back to GameStateData object."""
        # This is a simplified conversion - in a full implementation,
        # we would need to properly reconstruct all nested dataclass objects

        # For now, create a new GameStateData and update its fields
        from ..models.game_state_data import (
            GameState,
            StateContext,
            CharacterStateData,
            PuzzleStateData,
            ZoneStateData,
        )

        # Create base GameStateData
        game_state_data = GameStateData()

        # Update basic fields
        if "current_state" in state_dict:
            game_state_data.current_state = GameState(state_dict["current_state"])

        # Update other fields as needed
        for key, value in state_dict.items():
            if hasattr(game_state_data, key) and not key.startswith("_"):
                setattr(game_state_data, key, value)

        return game_state_data

    async def _cleanup_old_snapshots(self) -> None:
        """Automatically cleanup old snapshots if limit exceeded."""
        if len(self._snapshots) > self._max_snapshots:
            excess_count = len(self._snapshots) - self._max_snapshots
            await self.cleanup_snapshots(max_count=self._max_snapshots)
            logger.debug(f"Auto-cleaned {excess_count} old snapshots")
