"""Feature flag model for accounts system.

This module defines the FeatureFlag dataclass for feature toggles
in the Kaiju Guardians system.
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
class FeatureFlag:
    """Feature flag model.

    This class represents a feature flag for enabling/disabling features
    in the Kaiju Guardians system.

    Attributes:
        id: Unique flag identifier (UUID v4)
        name: Display name for the flag
        description: Flag description explaining what feature is controlled
        is_enabled: Whether the feature is currently enabled
        role_override: Role that can always access the feature (bypass flag)
        metadata: Additional flag metadata
        created_at: Timestamp of creation (timezone-aware)
        updated_at: Timestamp of last modification (timezone-aware)
        modified_by: User ID who last modified the flag
    """

    # Primary key - UUID string for consistency with other models
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Core fields
    name: str = ""
    description: str = ""
    is_enabled: bool = False

    # Optional role-based override
    role_override: Optional[str] = None

    # Additional data
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timestamps
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)

    # Audit tracking
    modified_by: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the feature flag compatible with JSON schema.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "is_enabled": self.is_enabled,
            "role_override": self.role_override,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "modified_by": self.modified_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureFlag":
        """Create FeatureFlag from dictionary.

        Args:
            data: Dictionary containing flag data.

        Returns:
            A new FeatureFlag instance populated from the dictionary.
        """
        now = _utcnow()
        created_at = now
        updated_at = now

        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])
        if data.get("updated_at"):
            updated_at = datetime.fromisoformat(data["updated_at"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", ""),
            description=data.get("description", ""),
            is_enabled=data.get("is_enabled", False),
            role_override=data.get("role_override"),
            metadata=data.get("metadata", {}),
            created_at=created_at,
            updated_at=updated_at,
            modified_by=data.get("modified_by"),
        )

    def enable(self, modified_by: Optional[str] = None) -> None:
        """Enable the feature flag.

        Args:
            modified_by: User ID who enabled the flag.
        """
        self.is_enabled = True
        self.updated_at = _utcnow()
        self.modified_by = modified_by

    def disable(self, modified_by: Optional[str] = None) -> None:
        """Disable the feature flag.

        Args:
            modified_by: User ID who disabled the flag.
        """
        self.is_enabled = False
        self.updated_at = _utcnow()
        self.modified_by = modified_by

    def toggle(self, modified_by: Optional[str] = None) -> None:
        """Toggle the flag state.

        Args:
            modified_by: User ID who toggled the flag.
        """
        self.is_enabled = not self.is_enabled
        self.updated_at = _utcnow()
        self.modified_by = modified_by

    def is_accessible_by_role(self, role_id: Optional[str]) -> bool:
        """Check if a role can access the feature.

        A feature is accessible if:
        - The feature is enabled, OR
        - The role matches the role_override

        Args:
            role_id: The role ID to check access for.

        Returns:
            True if the feature is accessible by the role, False otherwise.
        """
        if self.is_enabled:
            return True
        if self.role_override and role_id == self.role_override:
            return True
        return False

    def validate(self) -> bool:
        """Validate feature flag data.

        Checks that:
        - id is a valid UUID (36 characters)
        - name is not empty and within length limits (1-100 characters)
        - description is within length limits (0-500 characters)
        - role_override, if set, is a valid UUID (36 characters)
        - modified_by, if set, is a valid UUID (36 characters)

        Returns:
            True if all validation checks pass, False otherwise.
        """
        # Validate id (UUID format - 36 characters)
        if len(self.id) != 36:
            return False

        # Validate name (1-100 characters)
        if not self.name or len(self.name) > 100:
            return False

        # Validate description (0-500 characters)
        if len(self.description) > 500:
            return False

        # Validate role_override if set (UUID format - 36 characters)
        if self.role_override is not None and len(self.role_override) != 36:
            return False

        # Validate modified_by if set (UUID format - 36 characters)
        if self.modified_by is not None and len(self.modified_by) != 36:
            return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another FeatureFlag.

        Two FeatureFlag instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, FeatureFlag):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the feature flag.

        Returns:
            Hash value based on the feature flag ID.
        """
        return hash(self.id)
