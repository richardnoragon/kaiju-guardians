"""Role model for accounts system.

This module defines the Role dataclass and Permission constants
for role-based access control.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List


# Permission constants
class Permission:
    """Permission constants for role-based access control."""

    # Basic permissions
    PLAY_GAME = "play_game"
    VIEW_ACHIEVEMENTS = "view_achievements"
    VIEW_PROGRESS = "view_progress"
    CHANGE_SETTINGS = "change_settings"

    # Admin permissions
    VIEW_ALL_USERS = "view_all_users"
    MANAGE_ROLES = "manage_roles"
    TOGGLE_FEATURES = "toggle_features"
    VIEW_AUDIT_LOG = "view_audit_log"
    SIMULATE_ROLES = "simulate_roles"

    # Developer permissions
    ACCESS_DEBUG_MENU = "access_debug_menu"
    ACCESS_CONSOLE = "access_console"
    OVERRIDE_RESTRICTIONS = "override_restrictions"
    EDIT_DATABASE = "edit_database"
    GOD_MODE = "god_mode"
    SKIP_LEVELS = "skip_levels"
    UNLOCK_ALL = "unlock_all"
    VIEW_DEBUG_OVERLAYS = "view_debug_overlays"


@dataclass
class Role:
    """Role definition model.

    This class represents a role with associated permissions in the
    Kaiju Guardians system.

    Attributes:
        id: Unique role identifier (lowercase, underscore)
        name: Display name for the role
        description: Role description
        permissions: List of permission identifiers
        is_system_role: Whether this is a system role (cannot be deleted)
        priority: Role priority (higher = more authority)
        created_at: Timestamp of role creation
    """

    id: str
    name: str
    description: str = ""
    permissions: List[str] = field(default_factory=list)
    is_system_role: bool = False
    priority: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the role.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "permissions": self.permissions,
            "is_system_role": self.is_system_role,
            "priority": self.priority,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Role":
        """Create Role from dictionary.

        Args:
            data: Dictionary containing role data.

        Returns:
            A new Role instance populated from the dictionary.
        """
        created_at = datetime.utcnow()
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])

        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            permissions=data.get("permissions", []),
            is_system_role=data.get("is_system_role", False),
            priority=data.get("priority", 0),
            created_at=created_at,
        )

    def has_permission(self, permission: str) -> bool:
        """Check if role has a specific permission.

        Args:
            permission: Permission identifier to check.

        Returns:
            True if role has the permission, False otherwise.
        """
        return permission in self.permissions

    def validate(self) -> bool:
        """Validate role data.

        Returns:
            True if validation passes, False otherwise.
        """
        return (
            len(self.id) >= 1
            and len(self.id) <= 50
            and self.id.replace("_", "").isalnum()
            and self.id.islower()
            and self.priority >= 0
            and self.priority <= 1000
        )

    @property
    def is_protected(self) -> bool:
        """Alias for is_system_role for schema compatibility.

        Returns:
            True if this is a protected/system role.
        """
        return self.is_system_role

    def __eq__(self, other: object) -> bool:
        """Check equality with another Role.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, Role):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the role.

        Returns:
            Hash value based on role ID.
        """
        return hash(self.id)
