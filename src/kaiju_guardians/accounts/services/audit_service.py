"""Audit Service for accounts system.

This module provides the AuditService class for managing audit logging
in the Kaiju Guardians system.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict

from kaiju_guardians.accounts.exceptions import (
    AuditLogError,
    AuditQueryError,
    AuditValidationError,
)
from kaiju_guardians.accounts.models.audit import (
    AuditAction,
    AuditEntry,
    AuditEventType,
)
from kaiju_guardians.accounts.repositories.interfaces import IAuditRepository

logger = logging.getLogger(__name__)


class AuditServiceError(Exception):
    """Base exception for Audit Service errors."""

    pass


class AuditQueryResult(TypedDict):
    """Result of an audit query.

    Attributes:
        entries: List of audit entries matching the query.
        total_count: Total number of entries matching the query.
        has_more: Whether there are more entries beyond the limit.
    """

    entries: List[AuditEntry]
    total_count: int
    has_more: bool


@dataclass
class AuditStatistics:
    """Statistics for audit logs.

    Attributes:
        total_entries: Total number of audit entries.
        by_event_type: Dictionary of counts by event type.
        by_action: Dictionary of counts by action.
        by_target_type: Dictionary of counts by target type.
        user_actions: Number of user-initiated actions.
        system_actions: Number of system-initiated actions.
    """

    total_entries: int
    by_event_type: Dict[str, int]
    by_action: Dict[str, int]
    by_target_type: Dict[str, int]
    user_actions: int
    system_actions: int

    def __getitem__(self, key: str) -> Any:
        """Support dictionary-style access."""
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def __contains__(self, key: str) -> bool:
        """Support 'in' operator."""
        return hasattr(self, key)

    def keys(self) -> List[str]:
        """Return list of attribute names."""
        return list(self.__dataclass_fields__.keys())

    def values(self) -> List[Any]:
        """Return list of attribute values."""
        return [getattr(self, k) for k in self.keys()]

    def items(self) -> List[tuple]:
        """Return list of (key, value) tuples."""
        return [(k, getattr(self, k)) for k in self.keys()]


@dataclass
class UserActivitySummary:
    """Summary of a user's activity in the system.

    Attributes:
        user_id: The user's identifier.
        total_events: Total number of events involving this user.
        events_as_actor: Number of events where user was the actor.
        events_as_target: Number of events where user was the target.
        last_activity: Timestamp of most recent activity.
        event_types: Dictionary of counts by event type.
        actions: Dictionary of counts by action.
    """

    user_id: str
    total_events: int
    events_as_actor: int
    events_as_target: int
    last_activity: Optional[datetime]
    event_types: Dict[str, int]
    actions: Dict[str, int]


class AuditService:
    """Service for managing audit logs.

    This service provides methods for creating, querying, and managing
    audit log entries in the Kaiju Guardians system.

    Attributes:
        repository: The audit repository for data persistence.
    """

    def __init__(self, repository: IAuditRepository) -> None:
        """Initialize the audit service.

        Args:
            repository: The audit repository for data persistence.
        """
        self.repository = repository

    def log_event(
        self,
        event_type: str,
        action: str,
        actor_id: Optional[str] = None,
        target_id: Optional[str] = None,
        target_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an audit event.

        This method creates and persists an audit entry for the specified event.

        Args:
            event_type: Type of event (use AuditEventType constants).
            action: Action performed (use AuditAction constants).
            actor_id: User who performed the action (None for system).
            target_id: ID of affected entity.
            target_type: Type of affected entity.
            details: Additional event details.
            old_value: Previous state (for updates).
            new_value: New state (for updates).

        Returns:
            The created audit entry.

        Raises:
            AuditValidationError: If the audit entry data is invalid.
            AuditLogError: If the audit entry cannot be saved.
        """
        # Extract enum values if enums are passed
        event_type_str = (
            event_type.value if hasattr(event_type, "value") else str(event_type)
        )
        action_str = action.value if hasattr(action, "value") else str(action)

        # Create audit entry
        entry = AuditEntry.create(
            event_type=event_type_str,
            action=action_str,
            actor_id=actor_id,
            target_id=target_id,
            target_type=target_type,
            details=details,
            old_value=old_value,
            new_value=new_value,
        )

        # Validate entry
        if not entry.validate():
            raise AuditValidationError(
                f"Invalid audit entry: event_type={event_type}, action={action}"
            )

        # Save entry
        try:
            saved_entry = self.repository.save(entry)
            logger.info(
                f"Audit event logged: {event_type} {action} by {actor_id or 'system'}"
            )
            return saved_entry
        except Exception as e:
            logger.error(f"Failed to save audit entry: {e}")
            raise AuditLogError(f"Failed to save audit entry: {e}") from e

    def log_user_created(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a user creation event.

        Args:
            user_id: ID of the created user.
            actor_id: User who performed the action (None for system).
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details=details,
        )

    def log_user_updated(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a user update event.

        Args:
            user_id: ID of the updated user.
            actor_id: User who performed the action.
            old_value: Previous user state.
            new_value: New user state.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            old_value=old_value,
            new_value=new_value,
            details=details,
        )

    def log_user_deleted(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a user deletion event.

        Args:
            user_id: ID of the deleted user.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.USER_DELETED,
            action=AuditAction.DELETE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user",
            details=details,
        )

    def log_user_login(
        self,
        user_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a user login event.

        Args:
            user_id: ID of the user who logged in.
            details: Additional event details (e.g., IP address, user agent).

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.USER_LOGIN,
            action=AuditAction.LOGIN,
            actor_id=user_id,
            target_id=user_id,
            target_type="user",
            details=details,
        )

    def log_user_logout(
        self,
        user_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a user logout event.

        Args:
            user_id: ID of the user who logged out.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.USER_LOGOUT,
            action=AuditAction.LOGOUT,
            actor_id=user_id,
            target_id=user_id,
            target_type="user",
            details=details,
        )

    def log_role_created(
        self,
        role_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a role creation event.

        Args:
            role_id: ID of the created role.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ROLE_CREATED,
            action=AuditAction.CREATE,
            actor_id=actor_id,
            target_id=role_id,
            target_type="role",
            details=details,
        )

    def log_role_updated(
        self,
        role_id: str,
        actor_id: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a role update event.

        Args:
            role_id: ID of the updated role.
            actor_id: User who performed the action.
            old_value: Previous role state.
            new_value: New role state.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ROLE_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=actor_id,
            target_id=role_id,
            target_type="role",
            old_value=old_value,
            new_value=new_value,
            details=details,
        )

    def log_role_deleted(
        self,
        role_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a role deletion event.

        Args:
            role_id: ID of the deleted role.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ROLE_DELETED,
            action=AuditAction.DELETE,
            actor_id=actor_id,
            target_id=role_id,
            target_type="role",
            details=details,
        )

    def log_role_assigned(
        self,
        user_id: str,
        role_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a role assignment event.

        Args:
            user_id: ID of the user.
            role_id: ID of the assigned role.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ROLE_ASSIGNED,
            action=AuditAction.ASSIGN,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user_role",
            details={"role_id": role_id, **(details or {})},
        )

    def log_role_removed(
        self,
        user_id: str,
        role_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a role removal event.

        Args:
            user_id: ID of the user.
            role_id: ID of the removed role.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ROLE_REMOVED,
            action=AuditAction.REVOKE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user_role",
            details={"role_id": role_id, **(details or {})},
        )

    def log_feature_created(
        self,
        feature_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a feature flag creation event.

        Args:
            feature_id: ID of the created feature flag.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.FEATURE_CREATED,
            action=AuditAction.CREATE,
            actor_id=actor_id,
            target_id=feature_id,
            target_type="feature_flag",
            details=details,
        )

    def log_feature_toggled(
        self,
        feature_id: str,
        enabled: bool,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a feature flag toggle event.

        Args:
            feature_id: ID of the toggled feature flag.
            enabled: New enabled state.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.FEATURE_TOGGLED,
            action=AuditAction.ENABLE if enabled else AuditAction.DISABLE,
            actor_id=actor_id,
            target_id=feature_id,
            target_type="feature_flag",
            details={"enabled": enabled, **(details or {})},
        )

    def log_feature_deleted(
        self,
        feature_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a feature flag deletion event.

        Args:
            feature_id: ID of the deleted feature flag.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.FEATURE_DELETED,
            action=AuditAction.DELETE,
            actor_id=actor_id,
            target_id=feature_id,
            target_type="feature_flag",
            details=details,
        )

    def log_achievement_created(
        self,
        achievement_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an achievement creation event.

        Args:
            achievement_id: ID of the created achievement.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ACHIEVEMENT_CREATED,
            action=AuditAction.CREATE,
            actor_id=actor_id,
            target_id=achievement_id,
            target_type="achievement",
            details=details,
        )

    def log_achievement_unlocked(
        self,
        user_id: str,
        achievement_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an achievement unlock event.

        Args:
            user_id: ID of the user who unlocked the achievement.
            achievement_id: ID of the unlocked achievement.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ACHIEVEMENT_UNLOCKED,
            action=AuditAction.ASSIGN,
            actor_id=user_id,
            target_id=user_id,
            target_type="user_achievement",
            details={"achievement_id": achievement_id, **(details or {})},
        )

    def log_achievement_revoked(
        self,
        user_id: str,
        achievement_id: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an achievement revocation event.

        Args:
            user_id: ID of the user.
            achievement_id: ID of the revoked achievement.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ACHIEVEMENT_REVOKED,
            action=AuditAction.REVOKE,
            actor_id=actor_id,
            target_id=user_id,
            target_type="user_achievement",
            details={"achievement_id": achievement_id, **(details or {})},
        )

    def log_session_started(
        self,
        user_id: str,
        session_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a session start event.

        Args:
            user_id: ID of the user.
            session_id: ID of the session.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.SESSION_STARTED,
            action=AuditAction.CREATE,
            actor_id=user_id,
            target_id=session_id,
            target_type="session",
            details={"user_id": user_id, **(details or {})},
        )

    def log_session_ended(
        self,
        user_id: str,
        session_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a session end event.

        Args:
            user_id: ID of the user.
            session_id: ID of the session.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.SESSION_ENDED,
            action=AuditAction.DELETE,
            actor_id=user_id,
            target_id=session_id,
            target_type="session",
            details={"user_id": user_id, **(details or {})},
        )

    def log_debug_command(
        self,
        command: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a debug command execution event.

        Args:
            command: The debug command that was executed.
            actor_id: User who executed the command.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.DEBUG_COMMAND,
            action=AuditAction.EXECUTE,
            actor_id=actor_id,
            details={"command": command, **(details or {})},
        )

    def log_admin_action(
        self,
        action: str,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an admin action event.

        Args:
            action: Description of the admin action.
            actor_id: User who performed the action.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.ADMIN_ACTION,
            action=AuditAction.EXECUTE,
            actor_id=actor_id,
            details={"action": action, **(details or {})},
        )

    def log_system_startup(
        self,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a system startup event.

        Args:
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.SYSTEM_STARTUP,
            action=AuditAction.EXECUTE,
            details=details,
        )

    def log_system_shutdown(
        self,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a system shutdown event.

        Args:
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.SYSTEM_SHUTDOWN,
            action=AuditAction.EXECUTE,
            details=details,
        )

    def log_data_migration(
        self,
        migration_name: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a data migration event.

        Args:
            migration_name: Name of the migration.
            details: Additional event details.

        Returns:
            The created audit entry.
        """
        return self.log_event(
            event_type=AuditEventType.DATA_MIGRATION,
            action=AuditAction.EXECUTE,
            details={"migration": migration_name, **(details or {})},
        )

    def get_by_id(self, entry_id: str) -> Optional[AuditEntry]:
        """Get an audit entry by ID.

        Args:
            entry_id: The ID of the audit entry.

        Returns:
            The audit entry if found, None otherwise.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_by_id(entry_id)
        except Exception as e:
            logger.error(f"Failed to get audit entry {entry_id}: {e}")
            raise AuditQueryError(f"Failed to get audit entry: {e}") from e

    def get_by_actor(
        self,
        actor_id: str,
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Get audit entries for a specific actor.

        Args:
            actor_id: The ID of the actor.
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries for the actor.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_by_actor(actor_id, limit=limit)
        except Exception as e:
            logger.error(f"Failed to get audit entries for actor {actor_id}: {e}")
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def get_by_target(
        self,
        target_id: str,
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Get audit entries for a specific target.

        Args:
            target_id: The ID of the target.
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries for the target.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_by_target(target_id, limit=limit)
        except Exception as e:
            logger.error(f"Failed to get audit entries for target {target_id}: {e}")
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def get_by_event_type(
        self,
        event_type: str,
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Get audit entries by event type.

        Args:
            event_type: The event type to filter by.
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries matching the event type.

        Raises:
            AuditQueryError: If the query fails.
        """
        # Convert enum to string if needed
        if hasattr(event_type, "value"):
            event_type_str = event_type.value
        else:
            event_type_str = str(event_type)
        try:
            return self.repository.find_by_event_type(event_type_str, limit=limit)
        except Exception as e:
            logger.error(
                f"Failed to get audit entries for event type {event_type}: {e}"
            )
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Get audit entries within a date range.

        Args:
            start_date: Start of the date range (inclusive).
            end_date: End of the date range (inclusive).
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries within the date range.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_by_date_range(start_date, end_date, limit=limit)
        except Exception as e:
            logger.error(f"Failed to get audit entries for date range: {e}")
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def get_recent(
        self,
        limit: int = 100,
    ) -> List[AuditEntry]:
        """Get recent audit entries.

        Args:
            limit: Maximum number of entries to return.

        Returns:
            List of recent audit entries.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_recent(limit=limit)
        except Exception as e:
            logger.error(f"Failed to get recent audit entries: {e}")
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def search(
        self,
        filters: Dict[str, Any],
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Search audit entries with custom filters.

        Args:
            filters: Dictionary of filter criteria.
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries matching the filters.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.search(filters, limit=limit)
        except Exception as e:
            logger.error(f"Failed to search audit entries: {e}")
            raise AuditQueryError(f"Failed to search audit entries: {e}") from e

    def get_all(
        self,
        limit: Optional[int] = None,
    ) -> List[AuditEntry]:
        """Get all audit entries.

        Args:
            limit: Maximum number of entries to return.

        Returns:
            List of all audit entries.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.find_all(limit=limit)
        except Exception as e:
            logger.error(f"Failed to get all audit entries: {e}")
            raise AuditQueryError(f"Failed to get audit entries: {e}") from e

    def count(self) -> int:
        """Count all audit entries.

        Returns:
            Total number of audit entries.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            return self.repository.count()
        except Exception as e:
            logger.error(f"Failed to count audit entries: {e}")
            raise AuditQueryError(f"Failed to count audit entries: {e}") from e

    def delete_old_entries(
        self,
        before_date: datetime,
    ) -> int:
        """Delete audit entries older than a specified date.

        Args:
            before_date: Delete entries older than this date.

        Returns:
            Number of entries deleted.

        Raises:
            AuditLogError: If the deletion fails.
        """
        try:
            count = self.repository.delete_before_date(before_date)
            logger.info(f"Deleted {count} audit entries older than {before_date}")
            return count
        except Exception as e:
            logger.error(f"Failed to delete old audit entries: {e}")
            raise AuditLogError(f"Failed to delete old audit entries: {e}") from e

    def get_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> AuditStatistics:
        """Get audit statistics.

        Args:
            start_date: Start of the date range (optional).
            end_date: End of the date range (optional).

        Returns:
            AuditStatistics dataclass containing audit statistics.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            entries = self.get_all()

            # Filter by date range if specified
            if start_date or end_date:
                entries = [
                    e
                    for e in entries
                    if (not start_date or e.timestamp >= start_date)
                    and (not end_date or e.timestamp <= end_date)
                ]

            # Calculate statistics
            by_event_type: Dict[str, int] = {}
            by_action: Dict[str, int] = {}
            by_target_type: Dict[str, int] = {}
            user_actions = 0
            system_actions = 0

            for entry in entries:
                # Count by event type
                event_type = entry.event_type or "unknown"
                by_event_type[event_type] = by_event_type.get(event_type, 0) + 1

                # Count by action
                action = entry.action or "unknown"
                by_action[action] = by_action.get(action, 0) + 1

                # Count by target type
                target_type = entry.target_type or "unknown"
                by_target_type[target_type] = by_target_type.get(target_type, 0) + 1

                # Count user vs system actions
                if entry.is_user_action():
                    user_actions += 1
                else:
                    system_actions += 1

            return AuditStatistics(
                total_entries=len(entries),
                by_event_type=by_event_type,
                by_action=by_action,
                by_target_type=by_target_type,
                user_actions=user_actions,
                system_actions=system_actions,
            )
        except Exception as e:
            logger.error(f"Failed to get audit statistics: {e}")
            raise AuditQueryError(f"Failed to get audit statistics: {e}") from e

    def get_audit_trail(
        self,
        actor_id: Optional[str] = None,
        target_id: Optional[str] = None,
        event_type: Optional[str] = None,
        action: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
    ) -> AuditQueryResult:
        """Get a comprehensive audit trail with filters.

        This method provides a convenient way to query audit entries
        with multiple filter criteria.

        Args:
            actor_id: Filter by actor ID.
            target_id: Filter by target ID.
            event_type: Filter by event type.
            action: Filter by action.
            start_date: Start of date range (inclusive).
            end_date: End of date range (inclusive).
            limit: Maximum number of entries to return.

        Returns:
            AuditQueryResult with entries and metadata.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            # Build filters dictionary
            filters: Dict[str, Any] = {}
            if actor_id:
                filters["actor_id"] = actor_id
            if target_id:
                filters["target_id"] = target_id
            if event_type:
                event_type_str = (
                    event_type.value
                    if hasattr(event_type, "value")
                    else str(event_type)
                )
                filters["event_type"] = event_type_str
            if action:
                action_str = action.value if hasattr(action, "value") else str(action)
                filters["action"] = action_str

            # Get entries
            entries = self.repository.search(filters, limit=limit)

            # Apply date range filtering if needed
            if start_date or end_date:
                entries = [
                    e
                    for e in entries
                    if (not start_date or e.timestamp >= start_date)
                    and (not end_date or e.timestamp <= end_date)
                ]

            # Get total count
            total_count = self.repository.count()

            return AuditQueryResult(
                entries=entries,
                total_count=total_count,
                has_more=len(entries) >= limit,
            )
        except Exception as e:
            logger.error(f"Failed to get audit trail: {e}")
            raise AuditQueryError(f"Failed to get audit trail: {e}") from e

    def get_user_activity(
        self,
        user_id: str,
        include_as_target: bool = True,
        limit: int = 100,
    ) -> UserActivitySummary:
        """Get a summary of user activity.

        This method aggregates all audit entries where the user
        was either the actor or the target.

        Args:
            user_id: The user to get activity for.
            include_as_target: Include entries where user is target.
            limit: Maximum number of entries to consider.

        Returns:
            UserActivitySummary with activity statistics.

        Raises:
            AuditQueryError: If the query fails.
        """
        try:
            # Get entries where user is actor
            actor_entries = self.repository.find_by_actor(user_id, limit=limit)

            # Get entries where user is target
            if include_as_target:
                target_entries = self.repository.find_by_target(user_id, limit=limit)
            else:
                target_entries = []

            # Combine and deduplicate entries
            all_entries = actor_entries + target_entries
            entry_dict = {e.id: e for e in all_entries}
            unique_entries = list(entry_dict.values())

            # Sort by timestamp descending
            unique_entries.sort(key=lambda e: e.timestamp, reverse=True)

            # Calculate statistics
            event_types: Dict[str, int] = {}
            actions: Dict[str, int] = {}
            last_activity: Optional[datetime] = None

            for entry in unique_entries:
                # Count event types
                event_type = entry.event_type or "unknown"
                event_types[event_type] = event_types.get(event_type, 0) + 1

                # Count actions
                action = entry.action or "unknown"
                actions[action] = actions.get(action, 0) + 1

                # Track last activity
                if last_activity is None or entry.timestamp > last_activity:
                    last_activity = entry.timestamp

            return UserActivitySummary(
                user_id=user_id,
                total_events=len(unique_entries),
                events_as_actor=len(actor_entries),
                events_as_target=len(target_entries),
                last_activity=last_activity,
                event_types=event_types,
                actions=actions,
            )
        except Exception as e:
            logger.error(f"Failed to get user activity for {user_id}: {e}")
            raise AuditQueryError(f"Failed to get user activity: {e}") from e

    async def log_event_async(
        self,
        event_type: str,
        action: str,
        actor_id: Optional[str] = None,
        target_id: Optional[str] = None,
        target_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Asynchronously log an audit event.

        This method provides non-blocking audit logging by running
        the logging operation in a background task.

        Args:
            event_type: Type of event (use AuditEventType constants).
            action: Action performed (use AuditAction constants).
            actor_id: User who performed the action (None for system).
            target_id: ID of affected entity.
            target_type: Type of affected entity.
            details: Additional event details.
            old_value: Previous state (for updates).
            new_value: New state (for updates).

        Returns:
            The created audit entry.

        Raises:
            AuditValidationError: If the audit entry data is invalid.
            AuditLogError: If the audit entry cannot be saved.
        """
        import asyncio

        # Run the synchronous log_event in a thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.log_event(
                event_type=event_type,
                action=action,
                actor_id=actor_id,
                target_id=target_id,
                target_type=target_type,
                details=details,
                old_value=old_value,
                new_value=new_value,
            ),
        )
