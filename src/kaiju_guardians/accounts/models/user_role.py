"""UserRole model for accounts system.

This module defines the UserRole dataclass which represents
a user-role assignment linking users to roles in the Kaiju Guardians system.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


def _utcnow() -> datetime:
    """Return current UTC time as timezone-aware datetime.

    Returns:
        Current UTC datetime with timezone info.
    """
    return datetime.now(timezone.utc)


@dataclass
class UserRole:
    """User-Role assignment model.

    This class represents the assignment of a role to a user in the
    Kaiju Guardians system. Each assignment has a unique ID and tracks
    when and by whom the role was assigned.

    Attributes:
        id: Unique identifier for the user-role association (UUID v4)
        user_id: Reference to user ID (UUID format)
        role_id: Reference to role ID
        assigned_at: Timestamp when the role was assigned to the user
        assigned_by: User ID who assigned this role (None if system-assigned)
    """

    # Primary key - UUID string for MySQL compatibility
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Foreign keys
    user_id: str = ""
    role_id: str = ""

    # Metadata
    assigned_at: datetime = field(default_factory=_utcnow)
    assigned_by: Optional[str] = None  # User ID who assigned

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the user-role assignment.
        """
        return {
            "id": self.id,
            "user_id": self.user_id,
            "role_id": self.role_id,
            "assigned_at": self.assigned_at.isoformat(),
            "assigned_by": self.assigned_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserRole":
        """Create UserRole from dictionary.

        Args:
            data: Dictionary containing user-role data.

        Returns:
            A new UserRole instance populated from the dictionary.
        """
        assigned_at = _utcnow()
        if data.get("assigned_at"):
            assigned_at = datetime.fromisoformat(data["assigned_at"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            user_id=data.get("user_id", ""),
            role_id=data.get("role_id", ""),
            assigned_at=assigned_at,
            assigned_by=data.get("assigned_by"),
        )

    def validate(self) -> bool:
        """Validate user-role data.

        Checks that:
        - id is a valid UUID (36 characters)
        - user_id is a valid UUID (36 characters)
        - role_id is between 1-50 characters and valid format
        - assigned_by is either None or a valid UUID (36 characters)

        Returns:
            True if validation passes, False otherwise.
        """
        # Validate id
        if len(self.id) != 36:
            return False

        # Validate user_id (UUID format)
        if len(self.user_id) != 36:
            return False

        # Validate role_id (non-empty, max 50 chars)
        if not (1 <= len(self.role_id) <= 50):
            return False

        # Validate assigned_by (None or UUID format)
        if self.assigned_by is not None and len(self.assigned_by) != 36:
            return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another UserRole.

        Two UserRole instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, UserRole):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the user-role assignment.

        Returns:
            Hash value based on the assignment ID.
        """
        return hash(self.id)
