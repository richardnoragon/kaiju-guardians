"""Base JSON repository for accounts system.

This module provides a base class for JSON file-based repositories with
file locking, caching, schema validation, and backup management.

The BaseJSONRepository class serves as the foundation for all JSON-based
data persistence in the accounts system. It provides:

- **File Locking**: Prevents concurrent access issues with JSONFileLock
- **In-Memory Caching**: Fast lookups with automatic cache invalidation
- **Schema Validation**: Optional JSON schema validation on load/save
- **Backup Management**: Automatic backup creation with rotation
- **Async Operations**: Full async support for non-blocking I/O

Example:
    ```python
    repo = BaseJSONRepository(
        file_path=Path("data/users.json"),
        schema_name="user",
        backup_count=5
    )
    await repo.ensure_file_exists()
    await repo.create({"id": "123", "name": "test"})
    ```

Implementation Notes (2025-12-26):
    - Uses asyncio.Lock for thread-safe file operations
    - JSONFileLock provides file-based locking for multi-process safety
    - Schema validation uses SchemaValidator from accounts.schemas module
    - Backup rotation keeps N most recent backups (default: 5)
    - Cache is lazily loaded on first access
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Optional

from kaiju_guardians.accounts.exceptions import SchemaValidationError

if TYPE_CHECKING:
    from kaiju_guardians.accounts.schemas.validators import SchemaValidator


# Module-level logger
logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class RepositoryError(Exception):
    """Base exception for repository operations.

    Attributes:
        message: Human-readable error description.
        operation: The operation that failed (e.g., 'load', 'save', 'delete').
        file_path: Path to the affected file, if applicable.
    """

    def __init__(
        self,
        message: str,
        operation: str = "unknown",
        file_path: Optional[Path] = None,
    ):
        """Initialize RepositoryError.

        Args:
            message: Human-readable error description.
            operation: The operation that failed.
            file_path: Path to the affected file.
        """
        self.message = message
        self.operation = operation
        self.file_path = file_path
        super().__init__(message)


class FileLockError(RepositoryError):
    """Exception raised when file lock cannot be acquired.

    Attributes:
        timeout: Lock acquisition timeout in seconds.
    """

    def __init__(
        self,
        message: str,
        file_path: Optional[Path] = None,
        timeout: float = 0.0,
    ):
        """Initialize FileLockError.

        Args:
            message: Human-readable error description.
            file_path: Path to the file that couldn't be locked.
            timeout: Lock acquisition timeout in seconds.
        """
        super().__init__(message, operation="lock", file_path=file_path)
        self.timeout = timeout


class DataCorruptionError(RepositoryError):
    """Exception raised when data file is corrupted or invalid."""

    def __init__(self, message: str, file_path: Optional[Path] = None):
        """Initialize DataCorruptionError.

        Args:
            message: Human-readable error description.
            file_path: Path to the corrupted file.
        """
        super().__init__(message, operation="read", file_path=file_path)


class JSONFileLock:
    """File-based lock for concurrent access to JSON files.

    This class implements a simple file-based locking mechanism that
    creates a .lock file alongside the target file. It supports both
    context manager and explicit acquire/release patterns.

    The lock uses exponential backoff when waiting for an existing lock
    to be released, starting at 10ms and capping at 500ms between retries.

    Attributes:
        file_path: Path to the file being locked.
        lock_path: Path to the lock file (.lock suffix).
        timeout: Maximum time to wait for lock acquisition in seconds.
        _acquired: Whether the lock is currently held.

    Example:
        ```python
        lock = JSONFileLock(Path("data/users.json"), timeout=5.0)

        # Using context manager (recommended)
        async with lock:
            # File is locked, safe to read/write
            pass

        # Using explicit acquire/release
        if await lock.acquire():
            try:
                # File is locked
                pass
            finally:
                lock.release()
        ```

    Note:
        This lock is advisory and only works if all processes use the same
        locking mechanism. It does not use OS-level file locking.
    """

    def __init__(self, file_path: Path, timeout: float = 10.0):
        """Initialize the file lock.

        Args:
            file_path: Path to the file to lock.
            timeout: Maximum time to wait for lock in seconds. Default is 10.0.

        Raises:
            ValueError: If timeout is negative.
        """
        if timeout < 0:
            raise ValueError("Timeout must be non-negative")
        self.file_path = Path(file_path)
        self.lock_path = self.file_path.with_suffix(self.file_path.suffix + ".lock")
        self.timeout = timeout
        self._acquired = False
        self._lock_time: Optional[datetime] = None

    async def acquire(self) -> bool:
        """Acquire the lock with exponential backoff.

        Attempts to acquire the lock, waiting up to `timeout` seconds
        if another process holds the lock. Uses exponential backoff
        between retry attempts.

        Returns:
            True if lock acquired successfully, False if timeout reached.

        Note:
            After successful acquisition, call release() when done.
            Consider using the context manager pattern instead.
        """
        start = asyncio.get_event_loop().time()
        delay = 0.01  # Start with 10ms delay
        max_delay = 0.5  # Cap at 500ms delay

        while True:
            # Check for stale lock (older than 60 seconds)
            if self.lock_path.exists():
                try:
                    lock_age = (
                        asyncio.get_event_loop().time() - self.lock_path.stat().st_mtime
                    )
                    if lock_age > 60.0:
                        # Stale lock, remove it
                        logger.warning(f"Removing stale lock file: {self.lock_path}")
                        self.lock_path.unlink()
                except OSError:
                    pass

            # Try to create lock file
            if not self.lock_path.exists():
                try:
                    # Create lock file with process info
                    self.lock_path.write_text(
                        f"locked_at={_utcnow().isoformat()}",
                        encoding="utf-8",
                    )
                    self._acquired = True
                    self._lock_time = _utcnow()
                    return True
                except OSError:
                    # Another process beat us to it
                    pass

            # Check timeout
            elapsed = asyncio.get_event_loop().time() - start
            if elapsed >= self.timeout:
                return False

            # Wait with exponential backoff
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)

    def release(self) -> None:
        """Release the lock.

        Removes the lock file if it exists and was acquired by this instance.
        Safe to call multiple times.
        """
        if self._acquired:
            try:
                if self.lock_path.exists():
                    self.lock_path.unlink()
            except OSError as e:
                logger.warning(f"Failed to release lock {self.lock_path}: {e}")
            finally:
                self._acquired = False
                self._lock_time = None

    @property
    def is_locked(self) -> bool:
        """Check if this instance holds the lock.

        Returns:
            True if lock is currently held by this instance.
        """
        return self._acquired

    async def __aenter__(self) -> "JSONFileLock":
        """Async context manager entry.

        Raises:
            FileLockError: If lock cannot be acquired within timeout.
        """
        if not await self.acquire():
            raise FileLockError(
                f"Failed to acquire lock within {self.timeout}s",
                file_path=self.file_path,
                timeout=self.timeout,
            )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        self.release()


class BaseJSONRepository:
    """Base class for JSON file-based repositories.

    This class provides the core functionality for JSON-based data persistence
    including file I/O, caching, schema validation, and backup management.
    Subclasses implement specific entity operations.

    Attributes:
        file_path: Path to the JSON data file.
        schema_name: Name of the JSON schema for validation (optional).
        backup_count: Number of backup files to keep.
        enable_validation: Whether schema validation is enabled.
        _cache: In-memory cache of loaded data.
        _cache_by_id: Index of items by ID for fast lookup.
        _dirty: Whether the cache has unsaved changes.
        _lock: File lock for concurrent access.
        _schema_validator: Cached schema validator instance.
        _async_lock: Asyncio lock for thread-safe cache operations.

    Example:
        ```python
        class JSONUserRepository(BaseJSONRepository):
            def __init__(self, file_path: Path):
                super().__init__(file_path, schema_name="user")

            async def get_by_username(self, username: str) -> Optional[dict]:
                await self._ensure_cache()
                for item in self._cache:
                    if item.get("username") == username:
                        return item
                return None
        ```
    """

    # Default configuration
    DEFAULT_BACKUP_COUNT = 5
    DEFAULT_LOCK_TIMEOUT = 10.0

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = None,
        backup_count: int = DEFAULT_BACKUP_COUNT,
        enable_validation: bool = True,
        schema_directory: Optional[Path] = None,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the JSON data file.
            schema_name: Name of the JSON schema for validation.
                If None, schema validation is disabled.
            backup_count: Number of backup files to keep. Default is 5.
                Set to 0 to disable backups.
            enable_validation: Whether to enable schema validation.
                Default is True. Even if True, validation only occurs
                if schema_name is provided.
            schema_directory: Path to directory containing schema files.
                Default is "config/accounts/schemas".

        Raises:
            ValueError: If backup_count is negative.
        """
        if backup_count < 0:
            raise ValueError("backup_count must be non-negative")

        self.file_path = Path(file_path)
        self.schema_name = schema_name
        self.backup_count = backup_count
        self.enable_validation = enable_validation
        self.schema_directory = schema_directory or Path("config/accounts/schemas")

        # Cache state
        self._cache: list[dict[str, Any]] = []
        self._cache_by_id: dict[str, dict[str, Any]] = {}
        self._dirty = False
        self._cache_loaded = False

        # Locks
        self._lock = JSONFileLock(self.file_path)
        self._async_lock = asyncio.Lock()

        # Lazy-loaded validator
        self._schema_validator: Optional["SchemaValidator"] = None

    def _get_schema_validator(self) -> Optional["SchemaValidator"]:
        """Get or create the schema validator.

        Returns:
            SchemaValidator instance, or None if validation is disabled.

        Note:
            The validator is lazily loaded on first use and cached.
        """
        if not self.enable_validation or not self.schema_name:
            return None

        if self._schema_validator is None:
            try:
                # Import here to avoid circular imports
                from kaiju_guardians.accounts.schemas.validators import (
                    SchemaValidator,
                )

                if self.schema_directory.exists():
                    self._schema_validator = SchemaValidator(self.schema_directory)
                else:
                    logger.warning(
                        f"Schema directory not found: {self.schema_directory}. "
                        "Validation disabled."
                    )
            except ImportError:
                logger.warning("SchemaValidator not available. Validation disabled.")
            except Exception as e:
                logger.warning(f"Failed to initialize SchemaValidator: {e}")

        return self._schema_validator

    def _validate_item(self, item: dict[str, Any]) -> None:
        """Validate an item against the schema.

        Args:
            item: Dictionary to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        validator = self._get_schema_validator()
        if validator and self.schema_name:
            validator.validate(self.schema_name, item)

    def _validate_items(self, items: list[dict[str, Any]]) -> None:
        """Validate multiple items against the schema.

        Args:
            items: List of dictionaries to validate.

        Raises:
            SchemaValidationError: If validation fails for any item.
        """
        validator = self._get_schema_validator()
        if validator and self.schema_name:
            for i, item in enumerate(items):
                try:
                    validator.validate(self.schema_name, item)
                except SchemaValidationError as e:
                    raise SchemaValidationError(
                        f"Validation failed for item {i}: {e}"
                    ) from e

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Creates parent directories and an empty JSON array file
        if the file doesn't exist.

        Raises:
            RepositoryError: If file creation fails.
        """
        try:
            if not self.file_path.parent.exists():
                self.file_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.file_path.exists():
                await self._save_json([])
        except OSError as e:
            raise RepositoryError(
                f"Failed to ensure file exists: {e}",
                operation="create",
                file_path=self.file_path,
            ) from e

    async def _load_json(self) -> list[dict[str, Any]]:
        """Load JSON data from file.

        Reads the JSON file and returns its contents. If validation is
        enabled, validates each item against the schema.

        Returns:
            List of dictionaries from the JSON file.
            Empty list if file doesn't exist or is empty.

        Raises:
            DataCorruptionError: If file contains invalid JSON.
            SchemaValidationError: If validation fails.
            FileLockError: If lock cannot be acquired.
        """
        if not self.file_path.exists():
            return []

        try:
            async with self._lock:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if not isinstance(data, list):
                    raise DataCorruptionError(
                        f"Expected JSON array, got {type(data).__name__}",
                        file_path=self.file_path,
                    )

                # Validate loaded data
                if self.enable_validation and self.schema_name:
                    self._validate_items(data)

                return data
        except json.JSONDecodeError as e:
            raise DataCorruptionError(
                f"Invalid JSON in file: {e}",
                file_path=self.file_path,
            ) from e
        except FileLockError:
            raise
        except SchemaValidationError:
            raise
        except OSError as e:
            raise RepositoryError(
                f"Failed to read file: {e}",
                operation="load",
                file_path=self.file_path,
            ) from e

    async def _save_json(
        self,
        data: list[dict[str, Any]],
        create_backup: bool = True,
    ) -> None:
        """Save JSON data to file with optional backup.

        Args:
            data: List of dictionaries to save.
            create_backup: Whether to create a backup before saving.
                Default is True.

        Raises:
            SchemaValidationError: If validation fails.
            FileLockError: If lock cannot be acquired.
            RepositoryError: If save fails.
        """
        # Validate before saving
        if self.enable_validation and self.schema_name:
            self._validate_items(data)

        # Create backup of existing file
        if create_backup and self.file_path.exists() and self.backup_count > 0:
            try:
                self._create_backup()
            except OSError as e:
                logger.warning(f"Failed to create backup: {e}")

        # Ensure parent directory exists
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            async with self._lock:
                with open(self.file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
        except FileLockError:
            raise
        except OSError as e:
            raise RepositoryError(
                f"Failed to write file: {e}",
                operation="save",
                file_path=self.file_path,
            ) from e

    def _create_backup(self) -> Path:
        """Create a backup of the current data file.

        Creates a timestamped backup and manages backup rotation.

        Returns:
            Path to the created backup file.

        Raises:
            OSError: If backup creation fails.
        """
        if not self.file_path.exists() or self.backup_count <= 0:
            return self.file_path

        # Generate timestamped backup name
        timestamp = _utcnow().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{self.file_path.stem}_{timestamp}.bak"
        backup_path = self.file_path.parent / backup_name

        # Copy file to backup
        shutil.copy2(self.file_path, backup_path)
        logger.debug(f"Created backup: {backup_path}")

        # Rotate old backups
        self._cleanup_old_backups()

        return backup_path

    def _get_backup_files(self) -> list[Path]:
        """Get list of backup files sorted by modification time.

        Returns:
            List of backup file paths, newest first.
        """
        pattern = f"{self.file_path.stem}_*.bak"
        backups = list(self.file_path.parent.glob(pattern))

        # Also check for legacy .bak1, .bak2, etc. format
        legacy_pattern = f"{self.file_path.stem}.bak*"
        for f in self.file_path.parent.glob(legacy_pattern):
            if f.suffix.startswith(".bak"):
                backups.append(f)

        # Sort by modification time, newest first
        return sorted(
            backups,
            key=lambda f: f.stat().st_mtime if f.exists() else 0,
            reverse=True,
        )

    def _cleanup_old_backups(self) -> None:
        """Remove old backups exceeding the backup_count limit.

        Keeps the N most recent backups where N is backup_count.
        """
        if self.backup_count <= 0:
            return

        backups = self._get_backup_files()

        # Remove backups beyond the limit
        for backup in backups[self.backup_count :]:
            try:
                backup.unlink()
                logger.debug(f"Removed old backup: {backup}")
            except OSError as e:
                logger.warning(f"Failed to remove backup {backup}: {e}")

    async def restore_from_backup(self, backup_index: int = 0) -> bool:
        """Restore data from a backup file.

        Args:
            backup_index: Index of backup to restore (0 = most recent).

        Returns:
            True if restore succeeded, False if backup not found.

        Raises:
            DataCorruptionError: If backup file is corrupted.
        """
        backups = self._get_backup_files()
        if backup_index >= len(backups):
            return False

        backup_path = backups[backup_index]
        try:
            async with self._lock:
                shutil.copy2(backup_path, self.file_path)
            await self._invalidate_cache()
            logger.info(f"Restored from backup: {backup_path}")
            return True
        except OSError as e:
            raise RepositoryError(
                f"Failed to restore from backup: {e}",
                operation="restore",
                file_path=backup_path,
            ) from e

    async def _invalidate_cache(self) -> None:
        """Invalidate and reload the cache from disk.

        Forces a reload of the cache from the data file.
        Thread-safe operation.
        """
        async with self._async_lock:
            self._cache = await self._load_json()
            self._cache_by_id = {
                item.get("id", ""): item for item in self._cache if item.get("id")
            }
            self._dirty = False
            self._cache_loaded = True

    async def _ensure_cache(self) -> None:
        """Ensure cache is loaded.

        Loads cache from disk if not already loaded.
        Thread-safe operation.
        """
        if not self._cache_loaded:
            await self._invalidate_cache()

    def _mark_dirty(self) -> None:
        """Mark cache as having unsaved changes."""
        self._dirty = True

    @property
    def is_dirty(self) -> bool:
        """Check if cache has unsaved changes.

        Returns:
            True if there are unsaved changes.
        """
        return self._dirty

    @property
    def is_cache_loaded(self) -> bool:
        """Check if cache has been loaded.

        Returns:
            True if cache has been loaded from disk.
        """
        return self._cache_loaded

    async def save_cache(self) -> None:
        """Save the current cache to file.

        Only writes to disk if there are unsaved changes.
        """
        if self._dirty:
            async with self._async_lock:
                await self._save_json(self._cache)
                self._dirty = False

    async def flush(self) -> None:
        """Alias for save_cache(). Save unsaved changes to disk."""
        await self.save_cache()

    async def reload(self) -> None:
        """Force reload cache from disk, discarding unsaved changes."""
        await self._invalidate_cache()

    async def load_all(self) -> list[dict[str, Any]]:
        """Load all items from the repository.

        Returns:
            List of all items as dictionaries (copy of cache).
        """
        await self._ensure_cache()
        return self._cache.copy()

    async def get_by_id(self, item_id: str) -> Optional[dict[str, Any]]:
        """Get an item by ID.

        Args:
            item_id: The item's unique identifier.

        Returns:
            The item if found, None otherwise.
        """
        await self._ensure_cache()
        return self._cache_by_id.get(item_id)

    async def exists(self, item_id: str) -> bool:
        """Check if an item exists by ID.

        Args:
            item_id: The item's unique identifier.

        Returns:
            True if item exists, False otherwise.
        """
        await self._ensure_cache()
        return item_id in self._cache_by_id

    async def create(self, item: dict[str, Any]) -> dict[str, Any]:
        """Create a new item.

        Validates the item, adds it to the cache, and saves to disk.

        Args:
            item: The item to create. Must have an "id" field.

        Returns:
            The created item.

        Raises:
            ValueError: If item has no "id" field or ID already exists.
            SchemaValidationError: If validation fails.
        """
        item_id = item.get("id")
        if not item_id:
            raise ValueError("Item must have an 'id' field")

        await self._ensure_cache()

        if item_id in self._cache_by_id:
            raise ValueError(f"Item with id '{item_id}' already exists")

        # Validate before adding
        if self.enable_validation and self.schema_name:
            self._validate_item(item)

        async with self._async_lock:
            self._cache.append(item)
            self._cache_by_id[item_id] = item
            self._mark_dirty()

        await self.save_cache()
        return item

    async def update(
        self,
        item: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Update an existing item.

        Args:
            item: The item with updated data. Must have an "id" field.

        Returns:
            The updated item if found, None otherwise.

        Raises:
            SchemaValidationError: If validation fails.
        """
        item_id = item.get("id")
        if not item_id:
            return None

        await self._ensure_cache()

        # Validate before updating
        if self.enable_validation and self.schema_name:
            self._validate_item(item)

        async with self._async_lock:
            for i, existing in enumerate(self._cache):
                if existing.get("id") == item_id:
                    self._cache[i] = item
                    self._cache_by_id[item_id] = item
                    self._mark_dirty()
                    break
            else:
                return None

        await self.save_cache()
        return item

    async def upsert(self, item: dict[str, Any]) -> dict[str, Any]:
        """Create or update an item.

        If item with same ID exists, updates it. Otherwise, creates new.

        Args:
            item: The item to upsert. Must have an "id" field.

        Returns:
            The created or updated item.

        Raises:
            ValueError: If item has no "id" field.
            SchemaValidationError: If validation fails.
        """
        item_id = item.get("id")
        if not item_id:
            raise ValueError("Item must have an 'id' field")

        await self._ensure_cache()

        if item_id in self._cache_by_id:
            result = await self.update(item)
            return result if result else item
        else:
            return await self.create(item)

    async def delete(self, item_id: str) -> bool:
        """Delete an item by ID.

        Args:
            item_id: The item's unique identifier.

        Returns:
            True if deleted, False if not found.
        """
        await self._ensure_cache()

        async with self._async_lock:
            for i, item in enumerate(self._cache):
                if item.get("id") == item_id:
                    del self._cache[i]
                    self._cache_by_id.pop(item_id, None)
                    self._mark_dirty()
                    break
            else:
                return False

        await self.save_cache()
        return True

    async def delete_many(
        self,
        predicate: Callable[[dict[str, Any]], bool],
    ) -> int:
        """Delete multiple items matching a predicate.

        Args:
            predicate: Function that returns True for items to delete.

        Returns:
            Number of items deleted.
        """
        await self._ensure_cache()

        deleted_count = 0
        async with self._async_lock:
            items_to_keep = []
            for item in self._cache:
                if predicate(item):
                    self._cache_by_id.pop(item.get("id", ""), None)
                    deleted_count += 1
                else:
                    items_to_keep.append(item)

            if deleted_count > 0:
                self._cache = items_to_keep
                self._mark_dirty()

        if deleted_count > 0:
            await self.save_cache()

        return deleted_count

    async def list_all(self) -> list[dict[str, Any]]:
        """List all items.

        Returns:
            List of all items (copy of cache).
        """
        await self._ensure_cache()
        return self._cache.copy()

    async def find(
        self,
        predicate: Callable[[dict[str, Any]], bool],
    ) -> list[dict[str, Any]]:
        """Find items matching a predicate.

        Args:
            predicate: Function that returns True for matching items.

        Returns:
            List of matching items.
        """
        await self._ensure_cache()
        return [item for item in self._cache if predicate(item)]

    async def find_one(
        self,
        predicate: Callable[[dict[str, Any]], bool],
    ) -> Optional[dict[str, Any]]:
        """Find first item matching a predicate.

        Args:
            predicate: Function that returns True for matching items.

        Returns:
            First matching item, or None if no match.
        """
        await self._ensure_cache()
        for item in self._cache:
            if predicate(item):
                return item
        return None

    async def search(
        self,
        query: str,
        field: str = "name",
    ) -> list[dict[str, Any]]:
        """Search items by a field value (case-insensitive).

        Args:
            query: The search query.
            field: The field to search in. Default is "name".

        Returns:
            List of items where field contains query.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        return [
            item
            for item in self._cache
            if query_lower in str(item.get(field, "")).lower()
        ]

    async def count(self) -> int:
        """Get the count of items.

        Returns:
            Number of items in the repository.
        """
        await self._ensure_cache()
        return len(self._cache)

    async def clear(self) -> None:
        """Clear all items from the repository.

        Removes all items and saves to disk.
        """
        async with self._async_lock:
            self._cache = []
            self._cache_by_id = {}
            self._mark_dirty()
        await self.save_cache()

    async def get_by_field(
        self,
        field: str,
        value: Any,
    ) -> Optional[dict[str, Any]]:
        """Get first item with a specific field value.

        Args:
            field: The field name to match.
            value: The value to match.

        Returns:
            First matching item, or None if no match.
        """
        await self._ensure_cache()
        for item in self._cache:
            if item.get(field) == value:
                return item
        return None

    async def get_all_by_field(
        self,
        field: str,
        value: Any,
    ) -> list[dict[str, Any]]:
        """Get all items with a specific field value.

        Args:
            field: The field name to match.
            value: The value to match.

        Returns:
            List of matching items.
        """
        await self._ensure_cache()
        return [item for item in self._cache if item.get(field) == value]

    def __repr__(self) -> str:
        """Return string representation."""
        return (
            f"{self.__class__.__name__}("
            f"file_path={self.file_path!r}, "
            f"schema_name={self.schema_name!r}, "
            f"items={len(self._cache)})"
        )
