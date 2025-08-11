#!/usr/bin/env python3
"""
State History Implementation
Concrete implementation of state history operations for tracking.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
import uuid
import asyncio
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict
from collections import deque
from ..interfaces.i_state_history import IStateHistory
from ..interfaces.i_state_serializer import SerializationFormat
from ..models.game_state_data import GameStateData
from ..exceptions.state_exceptions import StateHistoryException
from ..utils.checksum_utils import ChecksumUtils
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@dataclass
class HistoryEntry:
    """Represents a single history entry."""

    entry_id: str
    timestamp: float
    checksum: str
    size_bytes: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)


@injectable
class StateHistory(IStateHistory):
    """
    Concrete implementation of state history.

    Provides circular buffer history tracking with configurable
    size limits and efficient storage management.
    """

    def __init__(self, max_entries: int = 1000):
        """
        Initialize the state history manager.

        Args:
            max_entries: Maximum number of history entries to keep
        """
        self._max_entries = max_entries
        self._auto_trim_enabled = True
        self._compression_enabled = True

        # Use deque for efficient circular buffer operations
        self._entries: deque = deque(maxlen=max_entries)
        self._entry_data: Dict[str, bytes] = {}
        self._entry_metadata: Dict[str, HistoryEntry] = {}

        # Performance tracking
        self._add_count = 0
        self._get_count = 0
        self._total_add_time = 0.0
        self._total_get_time = 0.0
        self._total_size_bytes = 0

        logger.debug(f"StateHistory initialized with max_entries={max_entries}")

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
        start_time = time.perf_counter()

        try:
            # Generate unique entry ID
            entry_id = str(uuid.uuid4())

            # Convert GameStateData to dictionary for serialization
            state_dict = asdict(state_data)

            # Serialize the state data
            serialized_data = await self._serialize_state_data(state_dict)

            # Calculate checksum
            checksum = ChecksumUtils.calculate_sha256(serialized_data)

            # Create history entry metadata
            entry = HistoryEntry(
                entry_id=entry_id,
                timestamp=time.time(),
                checksum=checksum,
                size_bytes=len(serialized_data),
                metadata=metadata or {},
                tags=metadata.get("tags", []) if metadata else [],
            )

            # Check if we need to remove old entries (circular buffer)
            if len(self._entries) >= self._max_entries:
                # Remove oldest entry
                oldest_entry_id = self._entries[0]
                self._remove_entry_data(oldest_entry_id)

            # Add new entry
            self._entries.append(entry_id)
            self._entry_data[entry_id] = serialized_data
            self._entry_metadata[entry_id] = entry

            # Update statistics
            add_time = (time.perf_counter() - start_time) * 1000
            self._add_count += 1
            self._total_add_time += add_time
            self._total_size_bytes += len(serialized_data)

            logger.debug(
                f"History entry added: {entry_id} "
                f"in {add_time:.2f}ms ({len(serialized_data)} bytes)"
            )

            return entry_id

        except Exception as e:
            add_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to add history entry after {add_time:.2f}ms: {e}")
            raise StateHistoryException(operation="add_entry", reason=str(e)) from e

    async def get_entry(self, entry_id: str) -> Optional[GameStateData]:
        """
        Get a specific history entry.

        Args:
            entry_id: ID of the entry

        Returns:
            State data or None if not found
        """
        start_time = time.perf_counter()

        try:
            if entry_id not in self._entry_data:
                logger.debug(f"History entry not found: {entry_id}")
                return None

            # Get serialized data and metadata
            serialized_data = self._entry_data[entry_id]
            entry_metadata = self._entry_metadata[entry_id]

            # Verify integrity
            calculated_checksum = ChecksumUtils.calculate_sha256(serialized_data)
            if calculated_checksum != entry_metadata.checksum:
                logger.warning(f"Checksum mismatch for entry {entry_id}")
                raise StateHistoryException(
                    operation="get_entry",
                    reason="Checksum verification failed - entry corrupted",
                )

            # Deserialize the state data
            state_dict = await self._deserialize_state_data(serialized_data)

            # Convert dictionary back to GameStateData
            state_data = self._dict_to_game_state_data(state_dict)

            # Update statistics
            get_time = (time.perf_counter() - start_time) * 1000
            self._get_count += 1
            self._total_get_time += get_time

            logger.debug(
                f"History entry retrieved: {entry_id} "
                f"in {get_time:.2f}ms ({len(serialized_data)} bytes)"
            )

            return state_data

        except StateHistoryException:
            raise
        except Exception as e:
            get_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to get history entry after {get_time:.2f}ms: {e}")
            raise StateHistoryException(operation="get_entry", reason=str(e)) from e

    async def get_recent_entries(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent history entries.

        Args:
            count: Number of entries to retrieve

        Returns:
            List of history entries
        """
        try:
            recent_entries = []

            # Get the most recent entries (from the end of deque)
            recent_entry_ids = list(self._entries)[-count:]

            for entry_id in reversed(recent_entry_ids):  # Most recent first
                if entry_id in self._entry_metadata:
                    entry_metadata = self._entry_metadata[entry_id]

                    entry_info = {
                        "entry_id": entry_id,
                        "timestamp": entry_metadata.timestamp,
                        "checksum": entry_metadata.checksum,
                        "size_bytes": entry_metadata.size_bytes,
                        "metadata": entry_metadata.metadata,
                        "tags": entry_metadata.tags,
                    }
                    recent_entries.append(entry_info)

            logger.debug(f"Retrieved {len(recent_entries)} recent history entries")
            return recent_entries

        except Exception as e:
            logger.error(f"Failed to get recent entries: {e}")
            raise StateHistoryException(
                operation="get_recent_entries", reason=str(e)
            ) from e

    async def clear_history(self) -> None:
        """Clear all history entries."""
        try:
            # Clear all data structures
            self._entries.clear()
            self._entry_data.clear()
            self._entry_metadata.clear()

            # Reset statistics
            self._total_size_bytes = 0

            logger.info("History cleared - all entries removed")

        except Exception as e:
            logger.error(f"Failed to clear history: {e}")
            raise StateHistoryException(operation="clear_history", reason=str(e)) from e

    async def trim_history(self, max_entries: int) -> int:
        """
        Trim history to maximum number of entries.

        Args:
            max_entries: Maximum entries to keep

        Returns:
            Number of entries removed
        """
        try:
            current_size = len(self._entries)

            if current_size <= max_entries:
                return 0

            entries_to_remove = current_size - max_entries
            removed_count = 0

            # Remove oldest entries
            for _ in range(entries_to_remove):
                if self._entries:
                    oldest_entry_id = self._entries.popleft()
                    self._remove_entry_data(oldest_entry_id)
                    removed_count += 1

            logger.info(f"Trimmed history: removed {removed_count} entries")
            return removed_count

        except Exception as e:
            logger.error(f"Failed to trim history: {e}")
            raise StateHistoryException(operation="trim_history", reason=str(e)) from e

    def get_history_size(self) -> int:
        """
        Get the current history size.

        Returns:
            Number of entries in history
        """
        return len(self._entries)

    def get_history_statistics(self) -> Dict[str, Any]:
        """
        Get history performance statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_add_time = (
            self._total_add_time / self._add_count if self._add_count > 0 else 0.0
        )

        avg_get_time = (
            self._total_get_time / self._get_count if self._get_count > 0 else 0.0
        )

        avg_entry_size = (
            self._total_size_bytes / len(self._entries)
            if len(self._entries) > 0
            else 0.0
        )

        return {
            "add_count": self._add_count,
            "get_count": self._get_count,
            "total_add_time_ms": self._total_add_time,
            "total_get_time_ms": self._total_get_time,
            "avg_add_time_ms": avg_add_time,
            "avg_get_time_ms": avg_get_time,
            "current_entries": len(self._entries),
            "max_entries": self._max_entries,
            "total_size_bytes": self._total_size_bytes,
            "avg_entry_size_bytes": avg_entry_size,
            "auto_trim_enabled": self._auto_trim_enabled,
            "compression_enabled": self._compression_enabled,
        }

    def configure_history(
        self,
        max_entries: Optional[int] = None,
        auto_trim_enabled: Optional[bool] = None,
        compression_enabled: Optional[bool] = None,
    ) -> None:
        """
        Configure history settings.

        Args:
            max_entries: Maximum number of entries to keep
            auto_trim_enabled: Whether to enable automatic trimming
            compression_enabled: Whether to enable compression
        """
        if max_entries is not None:
            old_max = self._max_entries
            self._max_entries = max_entries
            self._entries = deque(self._entries, maxlen=max_entries)

            # Trim if new limit is smaller
            if max_entries < old_max and len(self._entries) > max_entries:
                asyncio.create_task(self.trim_history(max_entries))

            logger.debug(f"Max entries updated: {old_max} -> {max_entries}")

        if auto_trim_enabled is not None:
            self._auto_trim_enabled = auto_trim_enabled
            logger.debug(f"Auto trim enabled: {auto_trim_enabled}")

        if compression_enabled is not None:
            self._compression_enabled = compression_enabled
            logger.debug(f"Compression enabled: {compression_enabled}")

    async def search_entries(
        self,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Search history entries by criteria.

        Args:
            start_time: Start timestamp (optional)
            end_time: End timestamp (optional)
            tags: Tags to filter by (optional)
            limit: Maximum number of results

        Returns:
            List of matching history entries
        """
        try:
            matching_entries = []

            for entry_id in reversed(self._entries):  # Most recent first
                if len(matching_entries) >= limit:
                    break

                if entry_id not in self._entry_metadata:
                    continue

                entry_metadata = self._entry_metadata[entry_id]

                # Apply time filters
                if start_time and entry_metadata.timestamp < start_time:
                    continue
                if end_time and entry_metadata.timestamp > end_time:
                    continue

                # Apply tag filters
                if tags and not any(tag in entry_metadata.tags for tag in tags):
                    continue

                entry_info = {
                    "entry_id": entry_id,
                    "timestamp": entry_metadata.timestamp,
                    "checksum": entry_metadata.checksum,
                    "size_bytes": entry_metadata.size_bytes,
                    "metadata": entry_metadata.metadata,
                    "tags": entry_metadata.tags,
                }
                matching_entries.append(entry_info)

            logger.debug(f"Found {len(matching_entries)} matching history entries")
            return matching_entries

        except Exception as e:
            logger.error(f"Failed to search entries: {e}")
            raise StateHistoryException(
                operation="search_entries", reason=str(e)
            ) from e

    async def get_entry_metadata(self, entry_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a specific entry.

        Args:
            entry_id: ID of the entry

        Returns:
            Entry metadata or None if not found
        """
        if entry_id not in self._entry_metadata:
            return None

        entry_metadata = self._entry_metadata[entry_id]
        return {
            "entry_id": entry_id,
            "timestamp": entry_metadata.timestamp,
            "checksum": entry_metadata.checksum,
            "size_bytes": entry_metadata.size_bytes,
            "metadata": entry_metadata.metadata,
            "tags": entry_metadata.tags,
        }

    async def verify_entry_integrity(self, entry_id: str) -> bool:
        """
        Verify the integrity of a history entry.

        Args:
            entry_id: ID of the entry to verify

        Returns:
            True if entry is valid, False otherwise
        """
        try:
            if entry_id not in self._entry_data:
                return False

            serialized_data = self._entry_data[entry_id]
            entry_metadata = self._entry_metadata[entry_id]

            # Verify checksum
            calculated_checksum = ChecksumUtils.calculate_sha256(serialized_data)
            if calculated_checksum != entry_metadata.checksum:
                return False

            # Verify size
            if len(serialized_data) != entry_metadata.size_bytes:
                return False

            # Try to deserialize to ensure data is valid
            try:
                await self._deserialize_state_data(serialized_data)
            except Exception:
                return False

            return True

        except Exception as e:
            logger.error(f"Failed to verify entry integrity: {e}")
            return False

    # Properties
    @property
    def max_entries(self) -> int:
        """Get the maximum number of entries."""
        return self._max_entries

    @property
    def auto_trim_enabled(self) -> bool:
        """Check if auto trim is enabled."""
        return self._auto_trim_enabled

    @property
    def compression_enabled(self) -> bool:
        """Check if compression is enabled."""
        return self._compression_enabled

    @property
    def current_size(self) -> int:
        """Get the current number of entries."""
        return len(self._entries)

    @property
    def total_size_bytes(self) -> int:
        """Get the total size of all entries in bytes."""
        return self._total_size_bytes

    # Private helper methods
    async def _serialize_state_data(self, state_dict: Dict[str, Any]) -> bytes:
        """Serialize state data using compression if enabled."""
        # Import here to avoid circular imports
        from .state_serializer import StateSerializer

        serializer = StateSerializer()
        format_type = (
            SerializationFormat.COMPRESSED_JSON
            if self._compression_enabled
            else SerializationFormat.JSON
        )
        return await serializer.serialize(state_dict, format_type)

    async def _deserialize_state_data(self, data: bytes) -> Dict[str, Any]:
        """Deserialize state data, auto-detecting format."""
        # Import here to avoid circular imports
        from .state_serializer import StateSerializer

        serializer = StateSerializer()
        # Auto-detect format
        format_type = serializer.detect_format(data)
        return await serializer.deserialize(data, format_type)

    def _dict_to_game_state_data(self, state_dict: Dict[str, Any]) -> GameStateData:
        """Convert a dictionary back to GameStateData object."""
        # This is a simplified conversion - in a full implementation,
        # we would need to properly reconstruct all nested dataclass objects

        # For now, create a new GameStateData and update its fields
        from ..models.game_state_data import GameState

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

    def _remove_entry_data(self, entry_id: str) -> None:
        """Remove entry data and update statistics."""
        if entry_id in self._entry_data:
            # Update total size
            entry_size = len(self._entry_data[entry_id])
            self._total_size_bytes -= entry_size

            # Remove data
            del self._entry_data[entry_id]

        if entry_id in self._entry_metadata:
            del self._entry_metadata[entry_id]
