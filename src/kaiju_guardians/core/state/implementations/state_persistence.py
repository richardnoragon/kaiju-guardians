#!/usr/bin/env python3
"""
State Persistence Implementation
Concrete implementation of state persistence operations with multi-backend support.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import os
import json
import time
import logging
import sqlite3
from pathlib import Path
from typing import Dict, Any, Optional, List
from ..interfaces.i_state_persistence import IStatePersistence, SaveSlot, StorageBackend
from ..exceptions.state_exceptions import (
    StatePersistenceException,
    StateSerializationException,
)
from ..utils.checksum_utils import ChecksumUtils
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@injectable
class StatePersistence(IStatePersistence):
    """
    Concrete implementation of state persistence.

    Supports multiple storage backends including file system,
    SQLite database, and memory storage.
    """

    def __init__(self, backend: StorageBackend = StorageBackend.FILE_SYSTEM):
        """Initialize the state persistence manager."""
        self._backend_type = backend
        self._compression_enabled = True
        self._metadata_support = True

        # Performance tracking
        self._save_count = 0
        self._load_count = 0
        self._total_save_time = 0.0
        self._total_load_time = 0.0

        # Initialize backend implementation
        self._backend_impl = self._create_backend_implementation()

        logger.debug(f"StatePersistence initialized with {backend.value} backend")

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
        """
        start_time = time.perf_counter()

        try:
            # Prepare storage data
            storage_data = {
                "data": state_data,
                "metadata": metadata or {},
                "timestamp": time.time(),
                "size": len(state_data),
                "checksum": ChecksumUtils.calculate_sha256(state_data),
            }

            # Save using backend
            success = await self._backend_impl.save_data(slot_name, storage_data)

            # Update statistics
            save_time = (time.perf_counter() - start_time) * 1000
            self._save_count += 1
            self._total_save_time += save_time

            logger.info(
                f"State saved to slot '{slot_name}' "
                f"in {save_time:.2f}ms ({len(state_data)} bytes)"
            )

            return success

        except Exception as e:
            save_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to save state after {save_time:.2f}ms: {e}")
            raise StatePersistenceException(
                operation="save", slot_name=slot_name, reason=str(e)
            ) from e

    async def load(self, slot_name: str) -> Optional[bytes]:
        """
        Load state data from storage.

        Args:
            slot_name: Name of the save slot

        Returns:
            Serialized state data or None if not found
        """
        start_time = time.perf_counter()

        try:
            # Load from backend
            storage_data = await self._backend_impl.load_data(slot_name)

            if storage_data is None:
                logger.warning(f"No state found in slot '{slot_name}'")
                return None

            # Extract and verify data
            state_data = storage_data.get("data")
            if state_data is None:
                raise StatePersistenceException(
                    operation="load",
                    slot_name=slot_name,
                    reason="Invalid storage format - missing data",
                )

            # Verify checksum if present
            stored_checksum = storage_data.get("checksum")
            if stored_checksum:
                calculated_checksum = ChecksumUtils.calculate_sha256(state_data)
                if stored_checksum != calculated_checksum:
                    raise StatePersistenceException(
                        operation="load",
                        slot_name=slot_name,
                        reason="Checksum verification failed - data corrupted",
                    )

            # Update statistics
            load_time = (time.perf_counter() - start_time) * 1000
            self._load_count += 1
            self._total_load_time += load_time

            logger.info(
                f"State loaded from slot '{slot_name}' "
                f"in {load_time:.2f}ms ({len(state_data)} bytes)"
            )

            return state_data

        except StatePersistenceException:
            raise
        except Exception as e:
            load_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Failed to load state after {load_time:.2f}ms: {e}")
            raise StatePersistenceException(
                operation="load", slot_name=slot_name, reason=str(e)
            ) from e

    async def delete(self, slot_name: str) -> bool:
        """
        Delete saved state.

        Args:
            slot_name: Name of the save slot to delete

        Returns:
            True if deletion successful, False otherwise
        """
        try:
            success = await self._backend_impl.delete_data(slot_name)

            if success:
                logger.info(f"State deleted from slot '{slot_name}'")

            return success

        except Exception as e:
            logger.error(f"Failed to delete state: {e}")
            raise StatePersistenceException(
                operation="delete", slot_name=slot_name, reason=str(e)
            ) from e

    async def exists(self, slot_name: str) -> bool:
        """
        Check if a save slot exists.

        Args:
            slot_name: Name of the save slot

        Returns:
            True if save slot exists, False otherwise
        """
        try:
            return await self._backend_impl.exists(slot_name)
        except Exception as e:
            logger.error(f"Failed to check slot existence: {e}")
            return False

    async def list_saves(self) -> List[SaveSlot]:
        """
        List all available save slots.

        Returns:
            List of SaveSlot objects
        """
        try:
            saves_data = await self._backend_impl.list_all()
            saves = []

            for save_data in saves_data:
                save_slot = SaveSlot(
                    name=save_data["name"],
                    timestamp=save_data.get("timestamp", 0.0),
                    size_bytes=save_data.get("size", 0),
                    metadata=save_data.get("metadata", {}),
                    backend=self._backend_type,
                    checksum=save_data.get("checksum"),
                    version=save_data.get("version"),
                    compressed=save_data.get("compressed", False),
                )
                saves.append(save_slot)

            logger.debug(f"Listed {len(saves)} saves")
            return saves

        except Exception as e:
            logger.error(f"Failed to list saves: {e}")
            raise StatePersistenceException(
                operation="list_saves", slot_name="", reason=str(e)
            ) from e

    async def get_save_metadata(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a save slot.

        Args:
            slot_name: Name of the save slot

        Returns:
            Metadata dictionary or None if not found
        """
        try:
            storage_data = await self._backend_impl.load_data(slot_name)

            if storage_data is None:
                return None

            return storage_data.get("metadata", {})

        except Exception as e:
            logger.error(f"Failed to get metadata: {e}")
            raise StatePersistenceException(
                operation="get_metadata", slot_name=slot_name, reason=str(e)
            ) from e

    async def update_metadata(self, slot_name: str, metadata: Dict[str, Any]) -> bool:
        """
        Update metadata for a save slot.

        Args:
            slot_name: Name of the save slot
            metadata: New metadata to set

        Returns:
            True if update successful, False otherwise
        """
        try:
            return await self._backend_impl.update_metadata(slot_name, metadata)

        except Exception as e:
            logger.error(f"Failed to update metadata: {e}")
            raise StatePersistenceException(
                operation="update_metadata", slot_name=slot_name, reason=str(e)
            ) from e

    async def copy_save(self, source_slot: str, target_slot: str) -> bool:
        """
        Copy a save slot to another slot.

        Args:
            source_slot: Name of the source save slot
            target_slot: Name of the target save slot

        Returns:
            True if copy successful, False otherwise
        """
        try:
            # Load source data
            source_data = await self._backend_impl.load_data(source_slot)

            if source_data is None:
                return False

            # Update metadata for copy
            if "metadata" in source_data:
                source_data["metadata"]["copied_from"] = source_slot
                source_data["metadata"]["copy_timestamp"] = time.time()

            # Save to target slot
            return await self._backend_impl.save_data(target_slot, source_data)

        except Exception as e:
            logger.error(f"Failed to copy save: {e}")
            raise StatePersistenceException(
                operation="copy_save", slot_name=source_slot, reason=str(e)
            ) from e

    async def get_save_size(self, slot_name: str) -> Optional[int]:
        """
        Get the size of a save slot in bytes.

        Args:
            slot_name: Name of the save slot

        Returns:
            Size in bytes or None if not found
        """
        try:
            storage_data = await self._backend_impl.load_data(slot_name)

            if storage_data is None:
                return None

            return storage_data.get("size", 0)

        except Exception as e:
            logger.error(f"Failed to get save size: {e}")
            return None

    async def validate_save(self, slot_name: str) -> bool:
        """
        Validate the integrity of a save slot.

        Args:
            slot_name: Name of the save slot

        Returns:
            True if save is valid, False otherwise
        """
        try:
            storage_data = await self._backend_impl.load_data(slot_name)

            if storage_data is None:
                return False

            # Check required fields
            if "data" not in storage_data:
                return False

            # Verify checksum if present
            stored_checksum = storage_data.get("checksum")
            if stored_checksum:
                state_data = storage_data["data"]
                calculated_checksum = ChecksumUtils.calculate_sha256(state_data)
                return stored_checksum == calculated_checksum

            return True

        except Exception as e:
            logger.error(f"Failed to validate save: {e}")
            return False

    async def backup_save(self, slot_name: str, backup_name: str) -> bool:
        """
        Create a backup of a save slot.

        Args:
            slot_name: Name of the save slot to backup
            backup_name: Name for the backup

        Returns:
            True if backup successful, False otherwise
        """
        try:
            return await self.copy_save(slot_name, f"backup_{backup_name}")

        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            raise StatePersistenceException(
                operation="backup_save", slot_name=slot_name, reason=str(e)
            ) from e

    async def restore_backup(self, backup_name: str, slot_name: str) -> bool:
        """
        Restore a save slot from backup.

        Args:
            backup_name: Name of the backup to restore
            slot_name: Name of the save slot to restore to

        Returns:
            True if restore successful, False otherwise
        """
        try:
            return await self.copy_save(f"backup_{backup_name}", slot_name)

        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            raise StatePersistenceException(
                operation="restore_backup", slot_name=backup_name, reason=str(e)
            ) from e

    async def cleanup_old_saves(self, max_age_days: int) -> int:
        """
        Clean up old save files.

        Args:
            max_age_days: Maximum age in days for saves to keep

        Returns:
            Number of saves cleaned up
        """
        try:
            cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)
            saves = await self.list_saves()

            cleanup_count = 0
            for save in saves:
                if save.timestamp < cutoff_time:
                    if await self.delete(save.name):
                        cleanup_count += 1

            logger.info(f"Cleaned up {cleanup_count} old saves")
            return cleanup_count

        except Exception as e:
            logger.error(f"Failed to cleanup old saves: {e}")
            return 0

    def get_storage_info(self) -> Dict[str, Any]:
        """
        Get information about the storage backend.

        Returns:
            Dictionary with storage information
        """
        return {
            "backend_type": self._backend_type.value,
            "supports_metadata": self._metadata_support,
            "supports_compression": self._compression_enabled,
            "is_available": self.is_available,
            "max_save_size": self.max_save_size,
            "backend_info": self._backend_impl.get_info(),
        }

    def get_persistence_statistics(self) -> Dict[str, Any]:
        """
        Get persistence operation statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_save_time = (
            self._total_save_time / self._save_count if self._save_count > 0 else 0.0
        )

        avg_load_time = (
            self._total_load_time / self._load_count if self._load_count > 0 else 0.0
        )

        return {
            "save_count": self._save_count,
            "load_count": self._load_count,
            "total_save_time_ms": self._total_save_time,
            "total_load_time_ms": self._total_load_time,
            "avg_save_time_ms": avg_save_time,
            "avg_load_time_ms": avg_load_time,
            "backend_type": self._backend_type.value,
        }

    # Properties
    @property
    def backend_type(self) -> StorageBackend:
        """Get the storage backend type."""
        return self._backend_type

    @property
    def is_available(self) -> bool:
        """Check if the storage backend is available."""
        return self._backend_impl.is_available()

    @property
    def supports_metadata(self) -> bool:
        """Check if the backend supports metadata storage."""
        return self._metadata_support

    @property
    def supports_compression(self) -> bool:
        """Check if the backend supports compression."""
        return self._compression_enabled

    @property
    def max_save_size(self) -> Optional[int]:
        """Get the maximum save size supported by the backend."""
        return self._backend_impl.get_max_size()

    # Private helper methods
    def _create_backend_implementation(self):
        """Create the appropriate backend implementation."""
        if self._backend_type == StorageBackend.FILE_SYSTEM:
            return FileSystemBackend()
        elif self._backend_type == StorageBackend.DATABASE:
            return DatabaseBackend()
        elif self._backend_type == StorageBackend.MEMORY:
            return MemoryBackend()
        else:
            raise StatePersistenceException(
                operation="initialization",
                slot_name="",
                reason=f"Unsupported backend type: {self._backend_type}",
            )


class FileSystemBackend:
    """File system storage backend."""

    def __init__(self):
        self._base_path = Path("saves")
        self._base_path.mkdir(exist_ok=True)

    async def save_data(self, slot_name: str, data: Dict[str, Any]) -> bool:
        """Save data to file system."""
        try:
            file_path = self._base_path / f"{slot_name}.json"
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Convert bytes to base64 for JSON serialization
            if isinstance(data.get("data"), bytes):
                import base64

                data = data.copy()
                data["data"] = base64.b64encode(data["data"]).decode("utf-8")
                data["_is_base64"] = True

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            return True
        except Exception as e:
            logger.error(f"File system save failed: {e}")
            return False

    async def load_data(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """Load data from file system."""
        try:
            file_path = self._base_path / f"{slot_name}.json"

            if not file_path.exists():
                return None

            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Convert base64 back to bytes
            if data.get("_is_base64"):
                import base64

                data["data"] = base64.b64decode(data["data"])
                del data["_is_base64"]

            return data
        except Exception as e:
            logger.error(f"File system load failed: {e}")
            return None

    async def delete_data(self, slot_name: str) -> bool:
        """Delete data from file system."""
        try:
            file_path = self._base_path / f"{slot_name}.json"

            if file_path.exists():
                file_path.unlink()
                return True

            return False
        except Exception as e:
            logger.error(f"File system delete failed: {e}")
            return False

    async def exists(self, slot_name: str) -> bool:
        """Check if slot exists in file system."""
        file_path = self._base_path / f"{slot_name}.json"
        return file_path.exists()

    async def list_all(self) -> List[Dict[str, Any]]:
        """List all saves in file system."""
        saves = []

        try:
            for file_path in self._base_path.rglob("*.json"):
                stat = file_path.stat()
                slot_name = str(file_path.relative_to(self._base_path))
                slot_name = slot_name.replace(".json", "")

                saves.append(
                    {
                        "name": slot_name,
                        "timestamp": stat.st_mtime,
                        "size": stat.st_size,
                    }
                )
        except Exception as e:
            logger.error(f"Failed to list file system saves: {e}")

        return saves

    async def update_metadata(self, slot_name: str, metadata: Dict[str, Any]) -> bool:
        """Update metadata for a slot."""
        try:
            data = await self.load_data(slot_name)
            if data is None:
                return False

            data["metadata"] = metadata
            return await self.save_data(slot_name, data)
        except Exception as e:
            logger.error(f"Failed to update metadata: {e}")
            return False

    def is_available(self) -> bool:
        """Check if backend is available."""
        return self._base_path.exists() and os.access(self._base_path, os.W_OK)

    def get_max_size(self) -> Optional[int]:
        """Get maximum save size."""
        return None  # No limit for file system

    def get_info(self) -> Dict[str, Any]:
        """Get backend information."""
        return {
            "name": "file_system",
            "base_path": str(self._base_path),
            "available": self.is_available(),
        }


class DatabaseBackend:
    """SQLite database storage backend."""

    def __init__(self):
        self._db_path = "saves/game_states.db"
        self._init_database()

    def _init_database(self) -> None:
        """Initialize the database."""
        os.makedirs(os.path.dirname(self._db_path), exist_ok=True)

        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS game_states (
                    slot_name TEXT PRIMARY KEY,
                    data BLOB NOT NULL,
                    metadata TEXT,
                    timestamp REAL NOT NULL,
                    size INTEGER NOT NULL,
                    checksum TEXT
                )
            """
            )
            conn.commit()

    async def save_data(self, slot_name: str, data: Dict[str, Any]) -> bool:
        """Save data to database."""
        try:
            state_data = data.get("data", b"")
            metadata_json = json.dumps(data.get("metadata", {}))
            timestamp = data.get("timestamp", time.time())
            size = data.get("size", len(state_data))
            checksum = data.get("checksum", "")

            with sqlite3.connect(self._db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO game_states 
                    (slot_name, data, metadata, timestamp, size, checksum)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (slot_name, state_data, metadata_json, timestamp, size, checksum),
                )
                conn.commit()

            return True
        except Exception as e:
            logger.error(f"Database save failed: {e}")
            return False

    async def load_data(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """Load data from database."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT data, metadata, timestamp, size, checksum 
                    FROM game_states WHERE slot_name = ?
                """,
                    (slot_name,),
                )
                row = cursor.fetchone()

                if row is None:
                    return None

                return {
                    "data": row[0],
                    "metadata": json.loads(row[1]) if row[1] else {},
                    "timestamp": row[2],
                    "size": row[3],
                    "checksum": row[4],
                }
        except Exception as e:
            logger.error(f"Database load failed: {e}")
            return None

    async def delete_data(self, slot_name: str) -> bool:
        """Delete data from database."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute(
                    "DELETE FROM game_states WHERE slot_name = ?", (slot_name,)
                )
                conn.commit()

                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Database delete failed: {e}")
            return False

    async def exists(self, slot_name: str) -> bool:
        """Check if slot exists in database."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute(
                    "SELECT 1 FROM game_states WHERE slot_name = ?", (slot_name,)
                )
                return cursor.fetchone() is not None
        except Exception:
            return False

    async def list_all(self) -> List[Dict[str, Any]]:
        """List all saves in database."""
        saves = []

        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT slot_name, timestamp, size, checksum 
                    FROM game_states 
                    ORDER BY timestamp DESC
                """
                )

                for row in cursor.fetchall():
                    saves.append(
                        {
                            "name": row[0],
                            "timestamp": row[1],
                            "size": row[2],
                            "checksum": row[3],
                        }
                    )
        except Exception as e:
            logger.error(f"Failed to list database saves: {e}")

        return saves

    async def update_metadata(self, slot_name: str, metadata: Dict[str, Any]) -> bool:
        """Update metadata for a slot."""
        try:
            metadata_json = json.dumps(metadata)

            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute(
                    "UPDATE game_states SET metadata = ? WHERE slot_name = ?",
                    (metadata_json, slot_name),
                )
                conn.commit()

                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to update metadata: {e}")
            return False

    def is_available(self) -> bool:
        """Check if backend is available."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    def get_max_size(self) -> Optional[int]:
        """Get maximum save size."""
        return 1024 * 1024 * 1024  # 1GB limit for SQLite

    def get_info(self) -> Dict[str, Any]:
        """Get backend information."""
        return {
            "name": "database",
            "db_path": self._db_path,
            "available": self.is_available(),
        }


class MemoryBackend:
    """In-memory storage backend for testing."""

    def __init__(self):
        self._storage: Dict[str, Dict[str, Any]] = {}

    async def save_data(self, slot_name: str, data: Dict[str, Any]) -> bool:
        """Save data to memory."""
        try:
            self._storage[slot_name] = data.copy()
            return True
        except Exception as e:
            logger.error(f"Memory save failed: {e}")
            return False

    async def load_data(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """Load data from memory."""
        return self._storage.get(slot_name)

    async def delete_data(self, slot_name: str) -> bool:
        """Delete data from memory."""
        if slot_name in self._storage:
            del self._storage[slot_name]
            return True
        return False

    async def exists(self, slot_name: str) -> bool:
        """Check if slot exists in memory."""
        return slot_name in self._storage

    async def list_all(self) -> List[Dict[str, Any]]:
        """List all saves in memory."""
        saves = []

        for slot_name, data in self._storage.items():
            saves.append(
                {
                    "name": slot_name,
                    "timestamp": data.get("timestamp", 0.0),
                    "size": data.get("size", 0),
                }
            )

        return saves

    async def update_metadata(self, slot_name: str, metadata: Dict[str, Any]) -> bool:
        """Update metadata for a slot."""
        if slot_name in self._storage:
            self._storage[slot_name]["metadata"] = metadata
            return True
        return False

    def is_available(self) -> bool:
        """Check if backend is available."""
        return True

    def get_max_size(self) -> Optional[int]:
        """Get maximum save size."""
        return None  # No limit for memory

    def get_info(self) -> Dict[str, Any]:
        """Get backend information."""
        return {
            "name": "memory",
            "storage_count": len(self._storage),
            "available": True,
        }
