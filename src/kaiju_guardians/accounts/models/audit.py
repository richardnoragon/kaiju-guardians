"""Audit entry model for accounts system.

This module defines the AuditEntry dataclass for audit logging
in the Kaiju Guardians system.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


def _utcnow() -> datetime:
    """Return current UTC time as timezone-aware datetime.

    Returns:
        Current UTC datetime with timezone info.
    """
    return datetime.now(timezone.utc)


class AuditEventType(str, Enum):
    """Audit event type constants.

    These constants represent the different types of events that can be
    logged in the audit system.
    """

    # User events
    USER_CREATED = "USER_CREATED"
    USER_UPDATED = "USER_UPDATED"
    USER_DELETED = "USER_DELETED"
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"

    # Role events
    ROLE_CREATED = "ROLE_CREATED"
    ROLE_UPDATED = "ROLE_UPDATED"
    ROLE_DELETED = "ROLE_DELETED"
    ROLE_ASSIGNED = "ROLE_ASSIGNED"
    ROLE_REMOVED = "ROLE_REMOVED"

    # Feature flag events
    FEATURE_CREATED = "FEATURE_CREATED"
    FEATURE_TOGGLED = "FEATURE_TOGGLED"
    FEATURE_DELETED = "FEATURE_DELETED"

    # Achievement events
    ACHIEVEMENT_CREATED = "ACHIEVEMENT_CREATED"
    ACHIEVEMENT_UNLOCKED = "ACHIEVEMENT_UNLOCKED"
    ACHIEVEMENT_REVOKED = "ACHIEVEMENT_REVOKED"

    # Session events
    SESSION_STARTED = "SESSION_STARTED"
    SESSION_ENDED = "SESSION_ENDED"

    # Admin/Debug events
    DEBUG_COMMAND = "DEBUG_COMMAND"
    ADMIN_ACTION = "ADMIN_ACTION"

    # System events
    SYSTEM_STARTUP = "SYSTEM_STARTUP"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    DATA_MIGRATION = "DATA_MIGRATION"


class AuditAction(str, Enum):
    """Audit action constants.

    These constants represent the different CRUD and other actions
    that can be performed on entities.
    """

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXECUTE = "execute"
    ENABLE = "enable"
    DISABLE = "disable"
    ASSIGN = "assign"
    REVOKE = "revoke"


@dataclass
class AuditEntry:
    """Audit log entry model.

    This class represents an entry in the audit log, tracking actions
    performed in the Kaiju Guardians system for security, debugging,
    and compliance purposes.

    Attributes:
        id: Unique entry identifier (UUID v4)
        timestamp: When the event occurred (timezone-aware)
        event_type: Type of event (from AuditEventType enum)
        actor_id: User who performed the action (None if system action)
        target_id: ID of affected entity
        target_type: Type of affected entity (e.g., 'user', 'role')
        action: Action performed (from AuditAction enum)
        details: Additional event details
        old_value: Previous state (for updates)
        new_value: New state (for updates)
    """

    # Primary key - UUID string
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Timestamp
    timestamp: datetime = field(default_factory=_utcnow)

    # Event classification
    event_type: Optional[str] = None
    action: Optional[str] = None

    # Actor information
    actor_id: Optional[str] = None

    # Target information
    target_id: Optional[str] = None
    target_type: Optional[str] = None

    # Event details
    details: Dict[str, Any] = field(default_factory=dict)

    # Change tracking (for update events)
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the audit entry compatible
            with JSON schema.
        """
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": str(self.event_type) if self.event_type else None,
            "actor_id": self.actor_id,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "action": str(self.action) if self.action else None,
            "details": self.details,
            "old_value": self.old_value,
            "new_value": self.new_value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEntry":
        """Create AuditEntry from dictionary.

        Args:
            data: Dictionary containing audit entry data.

        Returns:
            A new AuditEntry instance populated from the dictionary.
        """
        timestamp = _utcnow()
        if data.get("timestamp"):
            timestamp = datetime.fromisoformat(data["timestamp"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            timestamp=timestamp,
            event_type=data.get("event_type"),
            actor_id=data.get("actor_id"),
            target_id=data.get("target_id"),
            target_type=data.get("target_type"),
            action=data.get("action"),
            details=data.get("details", {}),
            old_value=data.get("old_value"),
            new_value=data.get("new_value"),
        )

    @classmethod
    def create(
        cls,
        event_type: str,
        action: str,
        actor_id: Optional[str] = None,
        target_id: Optional[str] = None,
        target_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
    ) -> "AuditEntry":
        """Factory method to create an audit entry.

        This is a convenience method for creating audit entries with
        commonly used parameters.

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
            A new AuditEntry instance.
        """
        # Convert enum instances to strings if needed
        event_type_str = str(event_type) if event_type else None
        action_str = str(action) if action else None

        return cls(
            event_type=event_type_str,
            action=action_str,
            actor_id=actor_id,
            target_id=target_id,
            target_type=target_type,
            details=details or {},
            old_value=old_value,
            new_value=new_value,
        )

    @classmethod
    def for_user_action(
        cls,
        event_type: str,
        action: str,
        actor_id: str,
        target_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> "AuditEntry":
        """Factory method for user-related audit entries.

        Args:
            event_type: Type of event.
            action: Action performed.
            actor_id: User who performed the action.
            target_id: Target user ID.
            details: Additional event details.

        Returns:
            A new AuditEntry instance for a user action.
        """
        # Convert enum instances to strings if needed
        event_type_str = str(event_type) if event_type else None
        action_str = str(action) if action else None

        return cls(
            event_type=event_type_str,
            action=action_str,
            actor_id=actor_id,
            target_id=target_id,
            target_type="user",
            details=details or {},
        )

    @classmethod
    def for_system_action(
        cls,
        event_type: str,
        action: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> "AuditEntry":
        """Factory method for system-initiated audit entries.

        Args:
            event_type: Type of event.
            action: Action performed.
            details: Additional event details.

        Returns:
            A new AuditEntry instance for a system action.
        """
        # Convert enum instances to strings if needed
        event_type_str = str(event_type) if event_type else None
        action_str = str(action) if action else None

        return cls(
            event_type=event_type_str,
            action=action_str,
            actor_id=None,
            target_id=None,
            target_type="system",
            details=details or {},
        )

    def is_user_action(self) -> bool:
        """Check if this entry represents a user-initiated action.

        Returns:
            True if actor_id is set, False otherwise.
        """
        return self.actor_id is not None

    def is_system_action(self) -> bool:
        """Check if this entry represents a system-initiated action.

        Returns:
            True if actor_id is None, False otherwise.
        """
        return self.actor_id is None

    def has_changes(self) -> bool:
        """Check if this entry tracks state changes.

        Returns:
            True if old_value or new_value is set, False otherwise.
        """
        return self.old_value is not None or self.new_value is not None

    def validate(self) -> bool:
        """Validate audit entry data.

        Checks that:
        - id is not empty (any non-empty string is valid)
        - event_type is set and is a valid AuditEventType (required)
        - action is set and is a valid AuditAction (required)
        - actor_id, if set, is not empty
        - target_id, if set, is not empty

        Note: ID validation is lenient - accepts any non-empty string.
        This allows for UUIDs, short IDs from test fixtures, and
        legacy ID formats from external systems.

        Returns:
            True if all validation checks pass, False otherwise.
        """
        # Validate id is not empty (lenient - accepts any non-empty string)
        if not self.id or not isinstance(self.id, str) or len(self.id.strip()) == 0:
            return False

        # Validate required fields - convert enum to string for validation
        event_type_str = str(self.event_type) if self.event_type else None
        action_str = str(self.action) if self.action else None

        if not event_type_str:
            return False

        if not action_str:
            return False

        # Validate event_type is a valid AuditEventType
        valid_event_types = [e.value for e in AuditEventType]
        if event_type_str not in valid_event_types:
            return False

        # Validate action is a valid AuditAction
        valid_actions = [a.value for a in AuditAction]
        if action_str not in valid_actions:
            return False

        # Validate actor_id if set is not empty
        if self.actor_id is not None:
            if (
                not self.actor_id
                or not isinstance(self.actor_id, str)
                or len(self.actor_id.strip()) == 0
            ):
                return False

        # Validate target_id if set is not empty
        if self.target_id is not None:
            if (
                not self.target_id
                or not isinstance(self.target_id, str)
                or len(self.target_id.strip()) == 0
            ):
                return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another AuditEntry.

        Two AuditEntry instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, AuditEntry):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the audit entry.

        Returns:
            Hash value based on the audit entry ID.
        """
        return hash(self.id)
