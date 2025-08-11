#!/usr/bin/env python3
"""
State Persistence Interface
Interface for state persistence operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum


class StorageBackend(Enum):
    """Supported storage backends."""

    FILE_SYSTEM = "filesystem"
    DATABASE = "database"
    CLOUD = "cloud"
    MEMORY = "memory"
    REDIS = "redis"
    S3 = "s3"


@dataclass
class SaveSlot:
    """Represents a save game slot."""

    name: str
    timestamp: float
    size_bytes: int
    metadata: Dict[str, Any]
    backend: StorageBackend
    checksum: Optional[str] = None
    version: Optional[str] = None
    compressed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert save slot to dictionary."""
        return {
            "name": self.name,
            "timestamp": self.timestamp,
            "size_bytes": self.size_bytes,
            "metadata": self.metadata,
            "backend": self.backend.value,
            "checksum": self.checksum,
            "version": self.version,
            "compressed": self.compressed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SaveSlot":
        """Create save slot from dictionary."""
        return cls(
            name=data["name"],
            timestamp=data["timestamp"],
            size_bytes=data["size_bytes"],
            metadata=data.get("metadata", {}),
            backend=StorageBackend(data["backend"]),
            checksum=data.get("checksum"),
            version=data.get("version"),
            compressed=data.get("compressed", False),
        )


class IStatePersistence(ABC):
    """Interface for state persistence operations."""

    @abstractmethod
    async def save(
        self,
        slot_name: str,
        state_data: bytes,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Save state data to storage.

        Args:
            slot_name: Name of the save slot
            state_data: Serialized state data
            metadata: Optional metadata to store with the save

        Returns:
            True if save successful, False otherwise

        Raises:
            StatePersistenceException: If save operation fails
        """
        pass

    @abstractmethod
    async def load(self, slot_name: str) -> Optional[bytes]:
        """
        Load state data from storage.

        Args:
            slot_name: Name of the save slot

        Returns:
            Serialized state data or None if not found

        Raises:
            StatePersistenceException: If load operation fails
        """
        pass

    @abstractmethod
    async def delete(self, slot_name: str) -> bool:
        """
        Delete saved state.

        Args:
            slot_name: Name of the save slot to delete

        Returns:
            True if deletion successful, False otherwise

        Raises:
            StatePersistenceException: If delete operation fails
        """
        pass

    @abstractmethod
    async def exists(self, slot_name: str) -> bool:
        """
        Check if a save slot exists.

        Args:
            slot_name: Name of the save slot

        Returns:
            True if save slot exists, False otherwise
        """
        pass

    @abstractmethod
    async def list_saves(self) -> List[SaveSlot]:
        """
        List all available save slots.

        Returns:
            List of SaveSlot objects

        Raises:
            StatePersistenceException: If listing fails
        """
        pass

    @abstractmethod
    async def get_save_metadata(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a save slot.

        Args:
            slot_name: Name of the save slot

        Returns:
            Metadata dictionary or None if not found

        Raises:
            StatePersistenceException: If metadata retrieval fails
        """
        pass

    @abstractmethod
    async def update_metadata(self, slot_name: str, metadata: Dict[str, Any]) -> bool:
        """
        Update metadata for a save slot.

        Args:
            slot_name: Name of the save slot
            metadata: New metadata to set

        Returns:
            True if update successful, False otherwise

        Raises:
            StatePersistenceException: If metadata update fails
        """
        pass

    @abstractmethod
    async def copy_save(self, source_slot: str, target_slot: str) -> bool:
        """
        Copy a save slot to another slot.

        Args:
            source_slot: Name of the source save slot
            target_slot: Name of the target save slot

        Returns:
            True if copy successful, False otherwise

        Raises:
            StatePersistenceException: If copy operation fails
        """
        pass

    @abstractmethod
    async def get_save_size(self, slot_name: str) -> Optional[int]:
        """
        Get the size of a save slot in bytes.

        Args:
            slot_name: Name of the save slot

        Returns:
            Size in bytes or None if not found
        """
        pass

    @abstractmethod
    async def validate_save(self, slot_name: str) -> bool:
        """
        Validate the integrity of a save slot.

        Args:
            slot_name: Name of the save slot

        Returns:
            True if save is valid, False otherwise
        """
        pass

    @abstractmethod
    async def backup_save(self, slot_name: str, backup_name: str) -> bool:
        """
        Create a backup of a save slot.

        Args:
            slot_name: Name of the save slot to backup
            backup_name: Name for the backup

        Returns:
            True if backup successful, False otherwise

        Raises:
            StatePersistenceException: If backup operation fails
        """
        pass

    @abstractmethod
    async def restore_backup(self, backup_name: str, slot_name: str) -> bool:
        """
        Restore a save slot from backup.

        Args:
            backup_name: Name of the backup to restore
            slot_name: Name of the save slot to restore to

        Returns:
            True if restore successful, False otherwise

        Raises:
            StatePersistenceException: If restore operation fails
        """
        pass

    @abstractmethod
    async def cleanup_old_saves(self, max_age_days: int) -> int:
        """
        Clean up old save files.

        Args:
            max_age_days: Maximum age in days for saves to keep

        Returns:
            Number of saves cleaned up
        """
        pass

    @abstractmethod
    def get_storage_info(self) -> Dict[str, Any]:
        """
        Get information about the storage backend.

        Returns:
            Dictionary with storage information
        """
        pass

    @abstractmethod
    def get_persistence_statistics(self) -> Dict[str, Any]:
        """
        Get persistence operation statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    # Properties
    @property
    @abstractmethod
    def backend_type(self) -> StorageBackend:
        """Get the storage backend type."""
        pass

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the storage backend is available."""
        pass

    @property
    @abstractmethod
    def supports_metadata(self) -> bool:
        """Check if the backend supports metadata storage."""
        pass

    @property
    @abstractmethod
    def supports_compression(self) -> bool:
        """Check if the backend supports compression."""
        pass

    @property
    @abstractmethod
    def max_save_size(self) -> Optional[int]:
        """Get the maximum save size supported by the backend."""
        pass
