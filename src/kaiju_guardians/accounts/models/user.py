"""User model for accounts system.

This module defines the User dataclass which represents a player or user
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
class User:
    """User account model.

    This class represents a user account in the Kaiju Guardians system,
    including authentication, profile data, and statistics.

    Attributes:
        id: Unique identifier (UUID v4)
        username: Unique username for the account
        level: Player level (1-999)
        last_login: Timestamp of last login
        created_at: Timestamp of account creation
        updated_at: Timestamp of last account update
        pin_hash: SHA-256 hash of PIN with salt (or None if no PIN)
        pin_salt: Random salt for PIN hashing (or None if no PIN)
        profile_data: Additional profile metadata
        is_guest: Whether this is a guest account
        is_active: Whether account is active
        is_developer: Whether user has developer privileges
        session_count: Total number of sessions
        total_playtime_seconds: Total playtime in seconds
    """

    # Primary key - UUID string for MySQL compatibility
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Core fields (Basic level)
    username: str = ""
    level: int = 1

    # Extended fields (Intermediate level)
    last_login: Optional[datetime] = None
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)

    # Advanced fields
    pin_hash: Optional[str] = None  # SHA-256 hash with salt
    pin_salt: Optional[str] = None  # Random salt for PIN
    profile_data: Dict[str, Any] = field(default_factory=dict)
    is_guest: bool = False
    is_active: bool = True
    is_developer: bool = False

    # Statistics (Advanced level)
    session_count: int = 0
    total_playtime_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the user suitable for JSON.
        """
        last_login_str = None
        if self.last_login:
            last_login_str = self.last_login.isoformat()

        return {
            "id": self.id,
            "username": self.username,
            "level": self.level,
            "last_login": last_login_str,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "pin_hash": self.pin_hash,
            "pin_salt": self.pin_salt,
            "profile_data": self.profile_data,
            "is_guest": self.is_guest,
            "is_active": self.is_active,
            "is_developer": self.is_developer,
            "session_count": self.session_count,
            "total_playtime_seconds": self.total_playtime_seconds,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """Create User from dictionary.

        Args:
            data: Dictionary containing user data.

        Returns:
            A new User instance populated from the dictionary.
        """
        last_login = None
        if data.get("last_login"):
            last_login = datetime.fromisoformat(data["last_login"])

        now = _utcnow()
        created_at = now
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])

        updated_at = now
        if data.get("updated_at"):
            updated_at = datetime.fromisoformat(data["updated_at"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            username=data.get("username", ""),
            level=data.get("level", 1),
            last_login=last_login,
            created_at=created_at,
            updated_at=updated_at,
            pin_hash=data.get("pin_hash"),
            pin_salt=data.get("pin_salt"),
            profile_data=data.get("profile_data", {}),
            is_guest=data.get("is_guest", False),
            is_active=data.get("is_active", True),
            is_developer=data.get("is_developer", False),
            session_count=data.get("session_count", 0),
            total_playtime_seconds=data.get("total_playtime_seconds", 0.0),
        )

    def validate(self) -> bool:
        """Validate user data.

        Returns:
            True if all validation checks pass, False otherwise.
        """
        return (
            len(self.id) == 36  # UUID length
            and 3 <= len(self.username) <= 32
            and self.level >= 1
            and self.level <= 999
            and self.session_count >= 0
            and self.total_playtime_seconds >= 0.0
        )

    def __eq__(self, other: object) -> bool:
        """Check equality with another User.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal, False otherwise.
        """
        if not isinstance(other, User):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the user.

        Returns:
            Hash value based on user ID.
        """
        return hash(self.id)
