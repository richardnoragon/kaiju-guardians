"""JSON Session Repository for accounts system.

This module provides the JSON implementation of the session repository.

The JSONSessionRepository manages user game sessions, tracking when users
play and for how long. It handles session creation, ending, and querying
of session history.

The repository inherits from both ISessionRepository (interface) and
BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to ISessionRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.

Features:
    - Session creation with optional metadata
    - Session ending with automatic duration calculation
    - Active session lookup (one per user)
    - User session history with pagination
    - User index for O(1) lookups by user_id
    - Active session index for fast active session queries
    - Statistics aggregation (total play time, session counts)

Implementation Notes (2025-12-27):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - User index maps user_id to list of session_ids for fast lookups
    - Active index maps user_id to active session_id (max one per user)
    - Uses datetime.now(timezone.utc) for Python 3.12+ compatibility
    - Automatically ends previous active session when creating new one
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from kaiju_guardians.accounts.models import Session
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import ISessionRepository


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class SessionNotFoundError(Exception):
    """Raised when a session is not found.

    Attributes:
        session_id: The session's unique identifier.
    """

    def __init__(self, session_id: str):
        """Initialize the exception.

        Args:
            session_id: The session's unique identifier.
        """
        self.session_id = session_id
        super().__init__(f"Session not found: '{session_id}'")


class SessionAlreadyEndedError(Exception):
    """Raised when attempting to end a session that has already ended.

    Attributes:
        session_id: The session's unique identifier.
    """

    def __init__(self, session_id: str):
        """Initialize the exception.

        Args:
            session_id: The session's unique identifier.
        """
        self.session_id = session_id
        super().__init__(f"Session '{session_id}' has already ended")


class MultipleActiveSessionsError(Exception):
    """Raised when multiple active sessions are found for a user.

    This should not happen in normal operation, but can occur if
    data integrity is compromised.

    Attributes:
        user_id: The user's unique identifier.
        session_count: Number of active sessions found.
    """

    def __init__(self, user_id: str, session_count: int):
        """Initialize the exception.

        Args:
            user_id: The user's unique identifier.
            session_count: Number of active sessions found.
        """
        self.user_id = user_id
        self.session_count = session_count
        super().__init__(
            f"User '{user_id}' has {session_count} active sessions. "
            "Expected at most 1."
        )


class JSONSessionRepository(ISessionRepository, BaseJSONRepository):
    """JSON file-based session repository implementation.

    This repository manages user game sessions in a JSON file and provides
    operations for creating, ending, and querying sessions.

    Attributes:
        file_path: Path to the sessions JSON file.
        _user_index: Index mapping user_ids to lists of session_ids.
        _active_index: Index mapping user_ids to active session_ids.
        _user_repository: Optional reference to user repository for lookups.

    Example:
        ```python
        repo = JSONSessionRepository(
            file_path=Path("data/sessions.json"),
            schema_name="session",
        )
        await repo.ensure_file_exists()

        # Create a new session
        session = await repo.create_session(
            user_id="user-123",
            metadata={"game_mode": "story", "zone": "temple_of_titans"}
        )

        # End the session
        ended = await repo.end_session(session.id)
        print(f"Session lasted {ended.duration_seconds} seconds")

        # Get user's session history
        history = await repo.get_user_sessions("user-123")
        ```
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "session",
        backup_count: int = 5,
        user_repository: Optional[Any] = None,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the sessions JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
            user_repository: Optional user repository for user lookups.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._user_index: dict[str, list[str]] = {}  # user_id -> [session_ids]
        self._active_index: dict[str, str] = {}  # user_id -> active session_id
        self._user_repository = user_repository

    def set_user_repository(self, user_repository: Any) -> None:
        """Set the user repository for user lookups.

        Args:
            user_repository: User repository instance.
        """
        self._user_repository = user_repository

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds the indexes after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_indexes()

    async def _build_indexes(self) -> None:
        """Build the user and active session indexes for fast lookups.

        Creates two indexes:
        - _user_index: Maps user_id to list of session_ids
        - _active_index: Maps user_id to active session_id

        Called after file load and after operations that modify sessions.
        """
        await self._ensure_cache()

        # Reset indexes
        self._user_index = {}
        self._active_index = {}

        for item in self._cache:
            user_id = item.get("user_id", "")
            session_id = item.get("id", "")
            is_active = item.get("is_active", False)

            if user_id and session_id:
                # Update user index
                if user_id not in self._user_index:
                    self._user_index[user_id] = []
                if session_id not in self._user_index[user_id]:
                    self._user_index[user_id].append(session_id)

                # Update active index
                if is_active:
                    self._active_index[user_id] = session_id

    async def create_session(
        self,
        user_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Session:
        """Create a new session for a user.

        If the user has an existing active session, it will be ended
        automatically before creating the new one.

        Args:
            user_id: User's unique identifier.
            metadata: Optional session metadata (e.g., game mode, zone).

        Returns:
            The created Session object.
        """
        await self._ensure_cache()

        # End any existing active session for this user
        existing_active = await self.get_active_session(user_id)
        if existing_active:
            await self.end_session(existing_active.id)

        # Create the new session
        session = Session(
            id=str(uuid.uuid4()),
            user_id=user_id,
            started_at=_utcnow(),
            ended_at=None,
            duration_seconds=0.0,
            is_active=True,
            metadata=metadata or {},
        )

        session_dict = session.to_dict()

        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, session_dict)

        # Update indexes
        if user_id not in self._user_index:
            self._user_index[user_id] = []
        self._user_index[user_id].append(session.id)
        self._active_index[user_id] = session.id

        return session

    async def end_session(self, session_id: str) -> Optional[Session]:
        """End a session.

        Sets the ended_at timestamp, marks as inactive, and calculates
        the final duration.

        Args:
            session_id: Session's unique identifier.

        Returns:
            The ended Session if found, None otherwise.

        Raises:
            SessionAlreadyEndedError: If the session has already ended.
        """
        await self._ensure_cache()

        # Get the session data
        session_data = await BaseJSONRepository.get_by_id(self, session_id)
        if not session_data:
            return None

        # Check if already ended
        if not session_data.get("is_active", True):
            raise SessionAlreadyEndedError(session_id)

        # End the session
        session = Session.from_dict(session_data)
        session.end()  # Sets ended_at, is_active=False, calculates duration

        # Update in repository
        session_dict = session.to_dict()
        await BaseJSONRepository.update(self, session_dict)

        # Update active index
        user_id = session.user_id
        if user_id in self._active_index:
            if self._active_index[user_id] == session_id:
                del self._active_index[user_id]

        return session

    async def get_active_session(self, user_id: str) -> Optional[Session]:
        """Get user's current active session.

        Uses the active session index for O(1) lookup.

        Args:
            user_id: User's unique identifier.

        Returns:
            The active Session if found, None otherwise.
        """
        await self._ensure_cache()

        session_id = self._active_index.get(user_id)
        if not session_id:
            return None

        return await self.get_by_id(session_id)

    async def get_user_sessions(
        self,
        user_id: str,
        limit: Optional[int] = None,
        include_active: bool = True,
    ) -> list[Session]:
        """Get all sessions for a user.

        Args:
            user_id: User's unique identifier.
            limit: Maximum number of sessions to return (newest first).
            include_active: Whether to include the active session.

        Returns:
            List of Sessions, sorted by started_at descending.
        """
        await self._ensure_cache()

        session_ids = self._user_index.get(user_id, [])
        if not session_ids:
            return []

        # Gather sessions
        sessions = []
        for item in self._cache:
            if item.get("id") in session_ids:
                if not include_active and item.get("is_active", False):
                    continue
                sessions.append(Session.from_dict(item))

        # Sort by started_at descending (newest first)
        sessions.sort(key=lambda s: s.started_at, reverse=True)

        if limit:
            sessions = sessions[:limit]

        return sessions

    async def list_all(self) -> list[Session]:
        """List all sessions.

        Returns:
            List of all Sessions.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [Session.from_dict(data) for data in data_list]

    async def get_by_id(self, session_id: str) -> Optional[Session]:
        """Get session by ID.

        Args:
            session_id: Session's unique identifier.

        Returns:
            Session if found, None otherwise.
        """
        # Call BaseJSONRepository.get_by_id explicitly
        data = await BaseJSONRepository.get_by_id(self, session_id)
        if data:
            return Session.from_dict(data)
        return None

    # --- Additional Helper Methods ---

    async def exists(self, session_id: str) -> bool:
        """Check if a session exists by ID.

        Args:
            session_id: Session's unique identifier.

        Returns:
            True if session exists, False otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, session_id)
        return data is not None

    async def count(self) -> int:
        """Get total number of sessions.

        Returns:
            Total session count.
        """
        await self._ensure_cache()
        return len(self._cache)

    async def count_user_sessions(self, user_id: str) -> int:
        """Get number of sessions for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of sessions for the user.
        """
        await self._ensure_cache()
        return len(self._user_index.get(user_id, []))

    async def count_active_sessions(self) -> int:
        """Get number of currently active sessions.

        Returns:
            Number of active sessions across all users.
        """
        await self._ensure_cache()
        return len(self._active_index)

    async def get_all_active_sessions(self) -> list[Session]:
        """Get all currently active sessions.

        Returns:
            List of all active Sessions.
        """
        await self._ensure_cache()
        active = [item for item in self._cache if item.get("is_active", False)]
        return [Session.from_dict(data) for data in active]

    async def get_user_session_ids(self, user_id: str) -> list[str]:
        """Get list of session IDs for a user.

        Faster than get_user_sessions() when you only need the IDs.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of session IDs for the user.
        """
        await self._ensure_cache()
        return self._user_index.get(user_id, []).copy()

    async def has_active_session(self, user_id: str) -> bool:
        """Check if a user has an active session.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user has an active session, False otherwise.
        """
        await self._ensure_cache()
        return user_id in self._active_index

    async def get_total_play_time(self, user_id: str) -> float:
        """Get total play time for a user in seconds.

        Only counts ended sessions (not including active session).

        Args:
            user_id: User's unique identifier.

        Returns:
            Total play time in seconds.
        """
        await self._ensure_cache()

        total = 0.0
        session_ids = self._user_index.get(user_id, [])

        for item in self._cache:
            if item.get("id") in session_ids and not item.get("is_active", False):
                total += item.get("duration_seconds", 0.0)

        return total

    async def get_average_session_duration(self, user_id: str) -> float:
        """Get average session duration for a user in seconds.

        Only counts ended sessions.

        Args:
            user_id: User's unique identifier.

        Returns:
            Average session duration in seconds, or 0.0 if no ended sessions.
        """
        await self._ensure_cache()

        total = 0.0
        count = 0
        session_ids = self._user_index.get(user_id, [])

        for item in self._cache:
            if item.get("id") in session_ids and not item.get("is_active", False):
                total += item.get("duration_seconds", 0.0)
                count += 1

        if count == 0:
            return 0.0
        return total / count

    async def get_recent_sessions(
        self,
        limit: int = 10,
        include_active: bool = True,
    ) -> list[Session]:
        """Get the most recent sessions across all users.

        Args:
            limit: Maximum number of sessions to return.
            include_active: Whether to include active sessions.

        Returns:
            List of Sessions, sorted by started_at descending.
        """
        await self._ensure_cache()

        sessions = []
        for item in self._cache:
            if not include_active and item.get("is_active", False):
                continue
            sessions.append(Session.from_dict(item))

        # Sort by started_at descending
        sessions.sort(key=lambda s: s.started_at, reverse=True)

        return sessions[:limit]

    async def get_sessions_in_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        user_id: Optional[str] = None,
    ) -> list[Session]:
        """Get sessions within a date range.

        Args:
            start_date: Start of date range (inclusive).
            end_date: End of date range (inclusive).
            user_id: Optional user ID to filter by.

        Returns:
            List of Sessions within the date range.
        """
        await self._ensure_cache()

        sessions = []
        for item in self._cache:
            # Filter by user if specified
            if user_id and item.get("user_id") != user_id:
                continue

            # Parse started_at
            started_at_str = item.get("started_at", "")
            if not started_at_str:
                continue

            started_at = datetime.fromisoformat(started_at_str)

            # Check date range
            if start_date <= started_at <= end_date:
                sessions.append(Session.from_dict(item))

        # Sort by started_at descending
        sessions.sort(key=lambda s: s.started_at, reverse=True)

        return sessions

    async def get_sessions_by_metadata(
        self,
        key: str,
        value: Any,
    ) -> list[Session]:
        """Get sessions with specific metadata value.

        Args:
            key: Metadata key to search.
            value: Metadata value to match.

        Returns:
            List of Sessions matching the metadata.
        """
        await self._ensure_cache()

        sessions = []
        for item in self._cache:
            metadata = item.get("metadata", {})
            if metadata.get(key) == value:
                sessions.append(Session.from_dict(item))

        return sessions

    async def update_metadata(
        self,
        session_id: str,
        metadata: dict[str, Any],
        merge: bool = True,
    ) -> Optional[Session]:
        """Update session metadata.

        Args:
            session_id: Session's unique identifier.
            metadata: New metadata values.
            merge: If True, merge with existing metadata. If False, replace.

        Returns:
            Updated Session if found, None otherwise.
        """
        await self._ensure_cache()

        session_data = await BaseJSONRepository.get_by_id(self, session_id)
        if not session_data:
            return None

        session = Session.from_dict(session_data)

        if merge:
            session.metadata.update(metadata)
        else:
            session.metadata = metadata

        session_dict = session.to_dict()
        await BaseJSONRepository.update(self, session_dict)

        return session

    async def delete(self, session_id: str) -> bool:
        """Delete a session by ID.

        Args:
            session_id: Session's unique identifier.

        Returns:
            True if deleted, False if not found.
        """
        await self._ensure_cache()

        # Get session first to update indexes
        session_data = await BaseJSONRepository.get_by_id(self, session_id)
        if not session_data:
            return False

        user_id = session_data.get("user_id", "")

        # Delete using BaseJSONRepository
        deleted = await BaseJSONRepository.delete(self, session_id)

        if deleted:
            # Update user index
            if user_id in self._user_index:
                if session_id in self._user_index[user_id]:
                    self._user_index[user_id].remove(session_id)
                if not self._user_index[user_id]:
                    del self._user_index[user_id]

            # Update active index
            if user_id in self._active_index:
                if self._active_index[user_id] == session_id:
                    del self._active_index[user_id]

        return deleted

    async def delete_user_sessions(self, user_id: str) -> int:
        """Delete all sessions for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of sessions deleted.
        """
        await self._ensure_cache()

        session_ids = self._user_index.get(user_id, []).copy()
        deleted_count = 0

        for session_id in session_ids:
            if await self.delete(session_id):
                deleted_count += 1

        return deleted_count

    async def end_all_active_sessions(self) -> int:
        """End all currently active sessions.

        Useful for system shutdown or maintenance.

        Returns:
            Number of sessions ended.
        """
        await self._ensure_cache()

        active_session_ids = list(self._active_index.values())
        ended_count = 0

        for session_id in active_session_ids:
            try:
                if await self.end_session(session_id):
                    ended_count += 1
            except SessionAlreadyEndedError:
                # Already ended, skip
                pass

        return ended_count

    async def get_user_statistics(self, user_id: str) -> dict[str, Any]:
        """Get session statistics for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Dictionary with session statistics:
            - total_sessions: Total number of sessions
            - active_sessions: Number of active sessions (0 or 1)
            - ended_sessions: Number of ended sessions
            - total_play_time: Total play time in seconds
            - average_duration: Average session duration in seconds
            - longest_session: Longest session duration in seconds
            - shortest_session: Shortest session duration in seconds
        """
        await self._ensure_cache()

        session_ids = self._user_index.get(user_id, [])

        total = len(session_ids)
        active = 1 if user_id in self._active_index else 0
        ended = total - active

        durations = []
        for item in self._cache:
            if item.get("id") in session_ids and not item.get("is_active", False):
                durations.append(item.get("duration_seconds", 0.0))

        total_time = sum(durations)
        avg_duration = total_time / ended if ended > 0 else 0.0
        longest = max(durations) if durations else 0.0
        shortest = min(durations) if durations else 0.0

        return {
            "total_sessions": total,
            "active_sessions": active,
            "ended_sessions": ended,
            "total_play_time": total_time,
            "average_duration": avg_duration,
            "longest_session": longest,
            "shortest_session": shortest,
        }

    async def get_global_statistics(self) -> dict[str, Any]:
        """Get global session statistics.

        Returns:
            Dictionary with global statistics:
            - total_sessions: Total number of sessions
            - active_sessions: Number of active sessions
            - ended_sessions: Number of ended sessions
            - unique_users: Number of unique users with sessions
            - total_play_time: Total play time across all users
            - average_duration: Average session duration
        """
        await self._ensure_cache()

        total = len(self._cache)
        active = len(self._active_index)
        ended = total - active
        unique_users = len(self._user_index)

        total_time = 0.0
        for item in self._cache:
            if not item.get("is_active", False):
                total_time += item.get("duration_seconds", 0.0)

        avg_duration = total_time / ended if ended > 0 else 0.0

        return {
            "total_sessions": total,
            "active_sessions": active,
            "ended_sessions": ended,
            "unique_users": unique_users,
            "total_play_time": total_time,
            "average_duration": avg_duration,
        }

    async def clear_all_sessions(self) -> int:
        """Clear all sessions from the repository.

        Returns:
            Number of sessions removed.
        """
        await self._ensure_cache()
        count = len(self._cache)

        await BaseJSONRepository.clear(self)

        # Reset indexes
        self._user_index = {}
        self._active_index = {}

        return count
