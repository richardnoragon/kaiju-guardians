"""JSON Audit Repository for accounts system.

This module provides the JSON implementation of the audit repository.

The JSONAuditRepository manages audit log entries for tracking actions
performed in the Kaiju Guardians system. It provides comprehensive
logging, querying, and log management capabilities.

The repository inherits from both IAuditRepository (interface) and
BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to IAuditRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.

Features:
    - Event logging with actor, target, and details tracking
    - Multiple filter support (actor, target, event type, date range)
    - Actor index for O(1) lookups by actor_id
    - Target index for O(1) lookups by target_id
    - Event type index for O(1) lookups by event_type
    - Log rotation and archival support
    - Statistics and aggregation methods

Implementation Notes (2025-12-27):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - Three indexes maintained: actor_index, target_index, event_type_index
    - Uses datetime.now(timezone.utc) for Python 3.12+ compatibility
    - Supports log archival with configurable retention policies
    - Entries are immutable once logged (no update method exposed)
"""

import shutil
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from kaiju_guardians.accounts.models import AuditEntry
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import IAuditRepository


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class AuditEntryNotFoundError(Exception):
    """Raised when an audit entry is not found.

    Attributes:
        entry_id: The entry's unique identifier.
    """

    def __init__(self, entry_id: str):
        """Initialize the exception.

        Args:
            entry_id: The entry's unique identifier.
        """
        self.entry_id = entry_id
        super().__init__(f"Audit entry not found: '{entry_id}'")


class InvalidAuditEntryError(Exception):
    """Raised when an audit entry fails validation.

    Attributes:
        reason: The reason for validation failure.
    """

    def __init__(self, reason: str):
        """Initialize the exception.

        Args:
            reason: The reason for validation failure.
        """
        self.reason = reason
        super().__init__(f"Invalid audit entry: {reason}")


class AuditArchiveError(Exception):
    """Raised when audit log archival fails.

    Attributes:
        reason: The reason for archival failure.
    """

    def __init__(self, reason: str):
        """Initialize the exception.

        Args:
            reason: The reason for archival failure.
        """
        self.reason = reason
        super().__init__(f"Audit archive failed: {reason}")


class JSONAuditRepository(IAuditRepository, BaseJSONRepository):
    """JSON file-based audit repository implementation.

    This repository manages audit log entries in a JSON file and provides
    operations for logging events, querying entries, and managing logs.

    Attributes:
        file_path: Path to the audit log JSON file.
        archive_path: Path to the archive directory.
        max_entries: Maximum number of entries before rotation.
        retention_days: Number of days to retain entries.
        _actor_index: Index mapping actor_ids to lists of entry_ids.
        _target_index: Index mapping target_ids to lists of entry_ids.
        _event_type_index: Index mapping event_types to lists of entry_ids.

    Example:
        ```python
        repo = JSONAuditRepository(
            file_path=Path("data/audit.json"),
            schema_name="audit",
            max_entries=10000,
            retention_days=90,
        )
        await repo.ensure_file_exists()

        # Log an event
        entry = await repo.log_event(AuditEntry.create(
            event_type="USER_CREATED",
            action="create",
            actor_id="admin-123",
            target_id="user-456",
            target_type="user",
            details={"username": "newuser"}
        ))

        # Query entries
        user_actions = await repo.get_by_actor("admin-123")
        user_events = await repo.get_by_target("user-456")
        login_events = await repo.get_by_event_type("USER_LOGIN")
        ```
    """

    # Default configuration
    DEFAULT_MAX_ENTRIES = 10000
    DEFAULT_RETENTION_DAYS = 90

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "audit",
        backup_count: int = 5,
        archive_path: Optional[Path] = None,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        retention_days: int = DEFAULT_RETENTION_DAYS,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the audit log JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
            archive_path: Path to the archive directory.
                Defaults to `file_path.parent / "archive"`.
            max_entries: Maximum entries before rotation.
            retention_days: Days to retain entries before archival.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)

        # Archive configuration
        self.archive_path = archive_path or (file_path.parent / "archive")
        self.max_entries = max_entries
        self.retention_days = retention_days

        # Indexes for fast lookups
        self._actor_index: dict[str, list[str]] = {}  # actor_id -> [entry_ids]
        self._target_index: dict[str, list[str]] = {}  # target_id -> [entry_ids]
        self._event_type_index: dict[str, list[str]] = {}  # event_type -> [entry_ids]

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds the indexes after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_indexes()

    async def _build_indexes(self) -> None:
        """Build indexes for fast lookups.

        Creates three indexes:
        - _actor_index: Maps actor_id to list of entry_ids
        - _target_index: Maps target_id to list of entry_ids
        - _event_type_index: Maps event_type to list of entry_ids

        Called after file load and after operations that modify entries.
        """
        await self._ensure_cache()

        # Reset indexes
        self._actor_index = {}
        self._target_index = {}
        self._event_type_index = {}

        for item in self._cache:
            entry_id = item.get("id", "")
            actor_id = item.get("actor_id")
            target_id = item.get("target_id")
            event_type = item.get("event_type", "")

            if entry_id:
                # Update actor index
                if actor_id:
                    if actor_id not in self._actor_index:
                        self._actor_index[actor_id] = []
                    if entry_id not in self._actor_index[actor_id]:
                        self._actor_index[actor_id].append(entry_id)

                # Update target index
                if target_id:
                    if target_id not in self._target_index:
                        self._target_index[target_id] = []
                    if entry_id not in self._target_index[target_id]:
                        self._target_index[target_id].append(entry_id)

                # Update event type index
                if event_type:
                    if event_type not in self._event_type_index:
                        self._event_type_index[event_type] = []
                    if entry_id not in self._event_type_index[event_type]:
                        self._event_type_index[event_type].append(entry_id)

    def _update_indexes_for_entry(self, entry_dict: dict[str, Any]) -> None:
        """Update indexes for a new entry.

        Args:
            entry_dict: Dictionary representation of the entry.
        """
        entry_id = entry_dict.get("id", "")
        actor_id = entry_dict.get("actor_id")
        target_id = entry_dict.get("target_id")
        event_type = entry_dict.get("event_type", "")

        if entry_id:
            # Update actor index
            if actor_id:
                if actor_id not in self._actor_index:
                    self._actor_index[actor_id] = []
                if entry_id not in self._actor_index[actor_id]:
                    self._actor_index[actor_id].append(entry_id)

            # Update target index
            if target_id:
                if target_id not in self._target_index:
                    self._target_index[target_id] = []
                if entry_id not in self._target_index[target_id]:
                    self._target_index[target_id].append(entry_id)

            # Update event type index
            if event_type:
                if event_type not in self._event_type_index:
                    self._event_type_index[event_type] = []
                if entry_id not in self._event_type_index[event_type]:
                    self._event_type_index[event_type].append(entry_id)

    def _remove_from_indexes(self, entry_dict: dict[str, Any]) -> None:
        """Remove an entry from all indexes.

        Args:
            entry_dict: Dictionary representation of the entry.
        """
        entry_id = entry_dict.get("id", "")
        actor_id = entry_dict.get("actor_id")
        target_id = entry_dict.get("target_id")
        event_type = entry_dict.get("event_type", "")

        if entry_id:
            # Remove from actor index
            if actor_id and actor_id in self._actor_index:
                if entry_id in self._actor_index[actor_id]:
                    self._actor_index[actor_id].remove(entry_id)
                if not self._actor_index[actor_id]:
                    del self._actor_index[actor_id]

            # Remove from target index
            if target_id and target_id in self._target_index:
                if entry_id in self._target_index[target_id]:
                    self._target_index[target_id].remove(entry_id)
                if not self._target_index[target_id]:
                    del self._target_index[target_id]

            # Remove from event type index
            if event_type and event_type in self._event_type_index:
                if entry_id in self._event_type_index[event_type]:
                    self._event_type_index[event_type].remove(entry_id)
                if not self._event_type_index[event_type]:
                    del self._event_type_index[event_type]

    # =========================================================================
    # IAuditRepository Interface Methods
    # =========================================================================

    async def log_event(self, entry: AuditEntry) -> AuditEntry:
        """Log an audit event.

        Validates the entry, adds it to the repository, and updates indexes.
        May trigger log rotation if max_entries is exceeded.

        Args:
            entry: Audit entry to log.

        Returns:
            The logged AuditEntry with generated ID and timestamp.

        Raises:
            InvalidAuditEntryError: If entry validation fails.
        """
        await self._ensure_cache()

        # Ensure entry has an ID
        if not entry.id:
            entry.id = str(uuid.uuid4())

        # Ensure timestamp is set
        if not entry.timestamp:
            entry.timestamp = _utcnow()

        # Validate the entry
        if not entry.validate():
            raise InvalidAuditEntryError("Entry failed validation")

        entry_dict = entry.to_dict()

        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, entry_dict)

        # Update indexes
        self._update_indexes_for_entry(entry_dict)

        # Check if rotation is needed
        await self._check_rotation()

        return entry

    async def get_entries(
        self,
        filters: Optional[dict[str, Any]] = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries with optional filters.

        Supports filtering by: actor_id, target_id, target_type,
        event_type, action, start_date, end_date.

        Args:
            filters: Optional filters to apply.
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects matching filters, newest first.
        """
        await self._ensure_cache()

        filters = filters or {}

        # Start with all entries
        entries = []
        for item in self._cache:
            if self._matches_filters(item, filters):
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending (newest first)
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        # Apply limit
        return entries[:limit]

    def _matches_filters(
        self,
        item: dict[str, Any],
        filters: dict[str, Any],
    ) -> bool:
        """Check if an item matches the given filters.

        Args:
            item: Dictionary representation of an entry.
            filters: Filters to apply.

        Returns:
            True if item matches all filters, False otherwise.
        """
        # Filter by actor_id
        if "actor_id" in filters:
            if item.get("actor_id") != filters["actor_id"]:
                return False

        # Filter by target_id
        if "target_id" in filters:
            if item.get("target_id") != filters["target_id"]:
                return False

        # Filter by target_type
        if "target_type" in filters:
            if item.get("target_type") != filters["target_type"]:
                return False

        # Filter by event_type
        if "event_type" in filters:
            if item.get("event_type") != filters["event_type"]:
                return False

        # Filter by action
        if "action" in filters:
            if item.get("action") != filters["action"]:
                return False

        # Filter by date range
        if "start_date" in filters or "end_date" in filters:
            timestamp_str = item.get("timestamp", "")
            if not timestamp_str:
                return False

            timestamp = datetime.fromisoformat(timestamp_str)

            if "start_date" in filters:
                if timestamp < filters["start_date"]:
                    return False

            if "end_date" in filters:
                if timestamp > filters["end_date"]:
                    return False

        return True

    async def get_by_actor(
        self,
        actor_id: str,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries by actor.

        Uses the actor index for efficient lookups.

        Args:
            actor_id: Actor's unique identifier.
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects for the actor, newest first.
        """
        await self._ensure_cache()

        entry_ids = self._actor_index.get(actor_id, [])
        if not entry_ids:
            return []

        # Gather entries
        entries = []
        for item in self._cache:
            if item.get("id") in entry_ids:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_by_target(
        self,
        target_id: str,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries by target.

        Uses the target index for efficient lookups.

        Args:
            target_id: Target's unique identifier.
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects for the target, newest first.
        """
        await self._ensure_cache()

        entry_ids = self._target_index.get(target_id, [])
        if not entry_ids:
            return []

        # Gather entries
        entries = []
        for item in self._cache:
            if item.get("id") in entry_ids:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_user_activity(
        self,
        user_id: str,
        limit: int = 50,
    ) -> list[AuditEntry]:
        """Get audit entries for a user as actor.

        This is an alias for get_by_actor() with a different default limit.

        Args:
            user_id: User's unique identifier.
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects for the user, newest first.
        """
        return await self.get_by_actor(user_id, limit)

    async def count(
        self,
        filters: Optional[dict[str, Any]] = None,
    ) -> int:
        """Get total number of audit entries.

        Args:
            filters: Optional filters to apply.

        Returns:
            Total entry count matching filters.
        """
        await self._ensure_cache()

        if not filters:
            return len(self._cache)

        # Count matching entries
        count = 0
        for item in self._cache:
            if self._matches_filters(item, filters):
                count += 1

        return count

    async def get_by_event_type(
        self,
        event_type: str,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries by event type.

        Uses the event type index for efficient lookups.

        Args:
            event_type: Type of audit event.
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects of the event type, newest first.
        """
        await self._ensure_cache()

        entry_ids = self._event_type_index.get(event_type, [])
        if not entry_ids:
            return []

        # Gather entries
        entries = []
        for item in self._cache:
            if item.get("id") in entry_ids:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries within a date range.

        Args:
            start_date: Start of date range (inclusive).
            end_date: End of date range (inclusive).
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects within the date range, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            timestamp_str = item.get("timestamp", "")
            if not timestamp_str:
                continue

            timestamp = datetime.fromisoformat(timestamp_str)
            if start_date <= timestamp <= end_date:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    # =========================================================================
    # Additional Helper Methods
    # =========================================================================

    async def get_by_id(self, entry_id: str) -> Optional[AuditEntry]:
        """Get an audit entry by ID.

        Args:
            entry_id: Entry's unique identifier.

        Returns:
            AuditEntry if found, None otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, entry_id)
        if data:
            return AuditEntry.from_dict(data)
        return None

    async def exists(self, entry_id: str) -> bool:
        """Check if an audit entry exists by ID.

        Args:
            entry_id: Entry's unique identifier.

        Returns:
            True if entry exists, False otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, entry_id)
        return data is not None

    async def list_all(self) -> list[AuditEntry]:
        """List all audit entries.

        Returns:
            List of all AuditEntry objects, newest first.
        """
        data_list = await BaseJSONRepository.list_all(self)
        entries = [AuditEntry.from_dict(data) for data in data_list]
        entries.sort(key=lambda e: e.timestamp, reverse=True)
        return entries

    async def get_by_action(
        self,
        action: str,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries by action type.

        Args:
            action: Action type (create, update, delete, etc.).
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects with the action, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            if item.get("action") == action:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_by_target_type(
        self,
        target_type: str,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Get audit entries by target type.

        Args:
            target_type: Type of target (user, role, achievement, etc.).
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects for the target type, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            if item.get("target_type") == target_type:
                entries.append(AuditEntry.from_dict(item))

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_recent_entries(self, limit: int = 100) -> list[AuditEntry]:
        """Get the most recent audit entries.

        Args:
            limit: Maximum number of entries to return.

        Returns:
            List of AuditEntry objects, newest first.
        """
        await self._ensure_cache()

        entries = [AuditEntry.from_dict(item) for item in self._cache]
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_system_events(self, limit: int = 100) -> list[AuditEntry]:
        """Get audit entries for system-initiated actions.

        System events have no actor_id.

        Args:
            limit: Maximum number of entries to return.

        Returns:
            List of system AuditEntry objects, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            if item.get("actor_id") is None:
                entries.append(AuditEntry.from_dict(item))

        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_user_events(self, limit: int = 100) -> list[AuditEntry]:
        """Get audit entries for user-initiated actions.

        User events have an actor_id set.

        Args:
            limit: Maximum number of entries to return.

        Returns:
            List of user AuditEntry objects, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            if item.get("actor_id") is not None:
                entries.append(AuditEntry.from_dict(item))

        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def search_details(
        self,
        key: str,
        value: Any,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Search audit entries by details field.

        Args:
            key: Key to search in details.
            value: Value to match.
            limit: Maximum number of entries to return.

        Returns:
            List of matching AuditEntry objects, newest first.
        """
        await self._ensure_cache()

        entries = []
        for item in self._cache:
            details = item.get("details", {})
            if details.get(key) == value:
                entries.append(AuditEntry.from_dict(item))

        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    async def get_unique_actors(self) -> list[str]:
        """Get all unique actor IDs.

        Returns:
            List of unique actor IDs.
        """
        await self._ensure_cache()
        return list(self._actor_index.keys())

    async def get_unique_targets(self) -> list[str]:
        """Get all unique target IDs.

        Returns:
            List of unique target IDs.
        """
        await self._ensure_cache()
        return list(self._target_index.keys())

    async def get_unique_event_types(self) -> list[str]:
        """Get all unique event types.

        Returns:
            List of unique event types.
        """
        await self._ensure_cache()
        return list(self._event_type_index.keys())

    async def count_by_actor(self, actor_id: str) -> int:
        """Get count of entries for an actor.

        Args:
            actor_id: Actor's unique identifier.

        Returns:
            Number of entries for the actor.
        """
        await self._ensure_cache()
        return len(self._actor_index.get(actor_id, []))

    async def count_by_target(self, target_id: str) -> int:
        """Get count of entries for a target.

        Args:
            target_id: Target's unique identifier.

        Returns:
            Number of entries for the target.
        """
        await self._ensure_cache()
        return len(self._target_index.get(target_id, []))

    async def count_by_event_type(self, event_type: str) -> int:
        """Get count of entries for an event type.

        Args:
            event_type: Event type.

        Returns:
            Number of entries for the event type.
        """
        await self._ensure_cache()
        return len(self._event_type_index.get(event_type, []))

    # =========================================================================
    # Statistics Methods
    # =========================================================================

    async def get_statistics(self) -> dict[str, Any]:
        """Get audit log statistics.

        Returns:
            Dictionary with statistics:
            - total_entries: Total number of entries
            - unique_actors: Number of unique actors
            - unique_targets: Number of unique targets
            - unique_event_types: Number of unique event types
            - oldest_entry: Timestamp of oldest entry
            - newest_entry: Timestamp of newest entry
            - entries_by_event_type: Count per event type
        """
        await self._ensure_cache()

        if not self._cache:
            return {
                "total_entries": 0,
                "unique_actors": 0,
                "unique_targets": 0,
                "unique_event_types": 0,
                "oldest_entry": None,
                "newest_entry": None,
                "entries_by_event_type": {},
            }

        # Get timestamps
        timestamps = []
        for item in self._cache:
            ts_str = item.get("timestamp")
            if ts_str:
                timestamps.append(datetime.fromisoformat(ts_str))

        oldest = min(timestamps) if timestamps else None
        newest = max(timestamps) if timestamps else None

        # Count by event type
        entries_by_type = {
            event_type: len(ids) for event_type, ids in self._event_type_index.items()
        }

        return {
            "total_entries": len(self._cache),
            "unique_actors": len(self._actor_index),
            "unique_targets": len(self._target_index),
            "unique_event_types": len(self._event_type_index),
            "oldest_entry": oldest.isoformat() if oldest else None,
            "newest_entry": newest.isoformat() if newest else None,
            "entries_by_event_type": entries_by_type,
        }

    async def get_actor_statistics(self, actor_id: str) -> dict[str, Any]:
        """Get statistics for a specific actor.

        Args:
            actor_id: Actor's unique identifier.

        Returns:
            Dictionary with actor statistics.
        """
        await self._ensure_cache()

        entry_ids = self._actor_index.get(actor_id, [])
        if not entry_ids:
            return {
                "total_actions": 0,
                "event_types": {},
                "actions": {},
                "first_action": None,
                "last_action": None,
            }

        # Gather stats
        event_types: dict[str, int] = {}
        actions: dict[str, int] = {}
        timestamps = []

        for item in self._cache:
            if item.get("id") in entry_ids:
                # Count event types
                et = item.get("event_type", "")
                event_types[et] = event_types.get(et, 0) + 1

                # Count actions
                act = item.get("action", "")
                actions[act] = actions.get(act, 0) + 1

                # Collect timestamps
                ts_str = item.get("timestamp")
                if ts_str:
                    timestamps.append(datetime.fromisoformat(ts_str))

        first = min(timestamps) if timestamps else None
        last = max(timestamps) if timestamps else None

        return {
            "total_actions": len(entry_ids),
            "event_types": event_types,
            "actions": actions,
            "first_action": first.isoformat() if first else None,
            "last_action": last.isoformat() if last else None,
        }

    # =========================================================================
    # Log Rotation and Archival
    # =========================================================================

    async def _check_rotation(self) -> None:
        """Check if log rotation is needed and perform it if necessary."""
        await self._ensure_cache()

        if len(self._cache) >= self.max_entries:
            await self.rotate_log()

    async def rotate_log(self) -> Path:
        """Rotate the current log to archive.

        Creates a timestamped archive file and clears the current log.

        Returns:
            Path to the created archive file.

        Raises:
            AuditArchiveError: If rotation fails.
        """
        await self._ensure_cache()

        if not self._cache:
            return self.archive_path

        try:
            # Create archive directory
            self.archive_path.mkdir(parents=True, exist_ok=True)

            # Generate archive filename
            timestamp = _utcnow().strftime("%Y%m%d_%H%M%S")
            archive_file = self.archive_path / f"audit_{timestamp}.json"

            # Copy current file to archive
            if self.file_path.exists():
                shutil.copy2(self.file_path, archive_file)

            # Clear current log
            await self.clear_all_entries()

            # Clean up old archives
            await self._cleanup_old_archives()

            return archive_file

        except Exception as e:
            raise AuditArchiveError(f"Failed to rotate log: {e}") from e

    async def _cleanup_old_archives(self) -> int:
        """Clean up archives older than retention_days.

        Returns:
            Number of archives removed.
        """
        if not self.archive_path.exists():
            return 0

        cutoff = _utcnow() - timedelta(days=self.retention_days)
        removed = 0

        for archive_file in self.archive_path.glob("audit_*.json"):
            try:
                # Get file modification time
                mtime = datetime.fromtimestamp(
                    archive_file.stat().st_mtime,
                    tz=timezone.utc,
                )
                if mtime < cutoff:
                    archive_file.unlink()
                    removed += 1
            except OSError:
                pass

        return removed

    async def get_archive_files(self) -> list[Path]:
        """Get list of archive files.

        Returns:
            List of archive file paths, newest first.
        """
        if not self.archive_path.exists():
            return []

        archives = list(self.archive_path.glob("audit_*.json"))
        archives.sort(
            key=lambda f: f.stat().st_mtime if f.exists() else 0,
            reverse=True,
        )

        return archives

    async def get_archive_count(self) -> int:
        """Get number of archive files.

        Returns:
            Number of archive files.
        """
        archives = await self.get_archive_files()
        return len(archives)

    # =========================================================================
    # Bulk Operations
    # =========================================================================

    async def delete(self, entry_id: str) -> bool:
        """Delete an audit entry by ID.

        Args:
            entry_id: Entry's unique identifier.

        Returns:
            True if deleted, False if not found.
        """
        await self._ensure_cache()

        # Get entry first to update indexes
        entry_data = await BaseJSONRepository.get_by_id(self, entry_id)
        if not entry_data:
            return False

        # Delete using BaseJSONRepository
        deleted = await BaseJSONRepository.delete(self, entry_id)

        if deleted:
            self._remove_from_indexes(entry_data)

        return deleted

    async def delete_by_actor(self, actor_id: str) -> int:
        """Delete all entries for an actor.

        Args:
            actor_id: Actor's unique identifier.

        Returns:
            Number of entries deleted.
        """
        await self._ensure_cache()

        entry_ids = self._actor_index.get(actor_id, []).copy()
        deleted_count = 0

        for entry_id in entry_ids:
            if await self.delete(entry_id):
                deleted_count += 1

        return deleted_count

    async def delete_by_target(self, target_id: str) -> int:
        """Delete all entries for a target.

        Args:
            target_id: Target's unique identifier.

        Returns:
            Number of entries deleted.
        """
        await self._ensure_cache()

        entry_ids = self._target_index.get(target_id, []).copy()
        deleted_count = 0

        for entry_id in entry_ids:
            if await self.delete(entry_id):
                deleted_count += 1

        return deleted_count

    async def delete_older_than(self, days: int) -> int:
        """Delete entries older than a specified number of days.

        Args:
            days: Number of days. Entries older than this will be deleted.

        Returns:
            Number of entries deleted.
        """
        await self._ensure_cache()

        cutoff = _utcnow() - timedelta(days=days)
        deleted_count = 0

        # Find entries to delete
        entries_to_delete = []
        for item in self._cache:
            ts_str = item.get("timestamp")
            if ts_str:
                timestamp = datetime.fromisoformat(ts_str)
                if timestamp < cutoff:
                    entries_to_delete.append(item.get("id"))

        # Delete entries
        for entry_id in entries_to_delete:
            if await self.delete(entry_id):
                deleted_count += 1

        return deleted_count

    async def clear_all_entries(self) -> int:
        """Clear all audit entries.

        Returns:
            Number of entries removed.
        """
        await self._ensure_cache()
        count = len(self._cache)

        await BaseJSONRepository.clear(self)

        # Reset indexes
        self._actor_index = {}
        self._target_index = {}
        self._event_type_index = {}

        return count

    # =========================================================================
    # Convenience Factory Methods
    # =========================================================================

    async def log_user_created(
        self,
        actor_id: Optional[str],
        user_id: str,
        username: str,
    ) -> AuditEntry:
        """Log a user creation event.

        Args:
            actor_id: ID of user who created the account (None for self-reg).
            user_id: ID of the created user.
            username: Username of the created user.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="USER_CREATED",
            action="create",
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details={"username": username},
        )
        return await self.log_event(entry)

    async def log_user_login(
        self,
        user_id: str,
        session_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log a user login event.

        Args:
            user_id: ID of the logging in user.
            session_id: Optional session ID created.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="USER_LOGIN",
            action="login",
            actor_id=user_id,
            target_id=user_id,
            target_type="user",
            details={"session_id": session_id} if session_id else {},
        )
        return await self.log_event(entry)

    async def log_user_logout(
        self,
        user_id: str,
        session_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log a user logout event.

        Args:
            user_id: ID of the logging out user.
            session_id: Optional session ID ended.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="USER_LOGOUT",
            action="logout",
            actor_id=user_id,
            target_id=user_id,
            target_type="user",
            details={"session_id": session_id} if session_id else {},
        )
        return await self.log_event(entry)

    async def log_role_assigned(
        self,
        actor_id: str,
        user_id: str,
        role_id: str,
        role_name: str,
    ) -> AuditEntry:
        """Log a role assignment event.

        Args:
            actor_id: ID of user assigning the role.
            user_id: ID of user receiving the role.
            role_id: ID of the assigned role.
            role_name: Name of the assigned role.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="ROLE_ASSIGNED",
            action="assign",
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details={"role_id": role_id, "role_name": role_name},
        )
        return await self.log_event(entry)

    async def log_feature_toggled(
        self,
        actor_id: str,
        flag_id: str,
        flag_name: str,
        new_state: bool,
    ) -> AuditEntry:
        """Log a feature flag toggle event.

        Args:
            actor_id: ID of user toggling the flag.
            flag_id: ID of the feature flag.
            flag_name: Name of the feature flag.
            new_state: New enabled state of the flag.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="FEATURE_TOGGLED",
            action="enable" if new_state else "disable",
            actor_id=actor_id,
            target_id=flag_id,
            target_type="feature_flag",
            details={"flag_name": flag_name, "is_enabled": new_state},
        )
        return await self.log_event(entry)

    async def log_achievement_unlocked(
        self,
        user_id: str,
        achievement_id: str,
        achievement_name: str,
    ) -> AuditEntry:
        """Log an achievement unlock event.

        Args:
            user_id: ID of user unlocking the achievement.
            achievement_id: ID of the achievement.
            achievement_name: Name of the achievement.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.create(
            event_type="ACHIEVEMENT_UNLOCKED",
            action="execute",
            actor_id=user_id,
            target_id=achievement_id,
            target_type="achievement",
            details={"achievement_name": achievement_name},
        )
        return await self.log_event(entry)

    async def log_system_event(
        self,
        event_type: str,
        action: str,
        details: Optional[dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a system-initiated event.

        Args:
            event_type: Type of system event.
            action: Action performed.
            details: Additional event details.

        Returns:
            The logged AuditEntry.
        """
        entry = AuditEntry.for_system_action(
            event_type=event_type,
            action=action,
            details=details,
        )
        return await self.log_event(entry)
