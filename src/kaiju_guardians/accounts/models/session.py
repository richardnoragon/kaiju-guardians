"""Session model for accounts system.

This module defines the Session dataclass for user game session tracking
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
class Session:
    """User game session model.

    This class represents a user's game session in the Kaiju Guardians system,
    tracking when users play and for how long.

    Attributes:
        id: Unique session identifier (UUID v4)
        user_id: Reference to user who owns this session (UUID format)
        started_at: Session start timestamp (timezone-aware)
        ended_at: Session end timestamp (None if active)
        duration_seconds: Calculated session duration in seconds
        is_active: Whether session is currently active
        metadata: Additional session metadata (e.g., game mode, zone)
    """

    # Primary key - UUID string for MySQL compatibility
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Foreign key
    user_id: str = ""

    # Timestamps
    started_at: datetime = field(default_factory=_utcnow)
    ended_at: Optional[datetime] = None

    # Session tracking
    duration_seconds: float = 0.0
    is_active: bool = True

    # Additional data
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the session compatible with JSON schema.
        """
        ended_at_str = None
        if self.ended_at:
            ended_at_str = self.ended_at.isoformat()

        return {
            "id": self.id,
            "user_id": self.user_id,
            "started_at": self.started_at.isoformat(),
            "ended_at": ended_at_str,
            "duration_seconds": self.duration_seconds,
            "is_active": self.is_active,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        """Create Session from dictionary.

        Args:
            data: Dictionary containing session data.

        Returns:
            A new Session instance populated from the dictionary.
        """
        started_at = _utcnow()
        ended_at = None

        if data.get("started_at"):
            started_at = datetime.fromisoformat(data["started_at"])
        if data.get("ended_at"):
            ended_at = datetime.fromisoformat(data["ended_at"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            user_id=data.get("user_id", ""),
            started_at=started_at,
            ended_at=ended_at,
            duration_seconds=data.get("duration_seconds", 0.0),
            is_active=data.get("is_active", True),
            metadata=data.get("metadata", {}),
        )

    def calculate_duration(self) -> float:
        """Calculate session duration based on start and end times.

        If the session has ended, returns the duration between start and end.
        If the session is active, returns the duration from start until now.
        Otherwise, returns the stored duration_seconds value.

        Returns:
            Duration in seconds.
        """
        if self.ended_at:
            delta = self.ended_at - self.started_at
            return delta.total_seconds()
        elif self.is_active:
            delta = _utcnow() - self.started_at
            return delta.total_seconds()
        return self.duration_seconds

    def end(self) -> None:
        """End the session and calculate final duration.

        Sets ended_at to current time, marks session as inactive,
        and calculates the final duration_seconds.
        """
        self.ended_at = _utcnow()
        self.is_active = False
        self.duration_seconds = self.calculate_duration()

    def validate(self) -> bool:
        """Validate session data.

        Checks that:
        - id is a valid UUID (36 characters)
        - user_id is a valid UUID (36 characters)
        - duration_seconds is non-negative
        - If ended_at is set, it must be after started_at

        Returns:
            True if all validation checks pass, False otherwise.
        """
        # Validate id (UUID format)
        if len(self.id) != 36:
            return False

        # Validate user_id (UUID format)
        if len(self.user_id) != 36:
            return False

        # Validate duration is non-negative
        if self.duration_seconds < 0:
            return False

        # Validate ended_at is after started_at if set
        if self.ended_at is not None and self.ended_at < self.started_at:
            return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another Session.

        Two Session instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, Session):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the session.

        Returns:
            Hash value based on the session ID.
        """
        return hash(self.id)
