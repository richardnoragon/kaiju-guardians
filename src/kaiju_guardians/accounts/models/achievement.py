"""Achievement model for accounts system.

This module defines the AchievementDefinition and UserAchievement dataclasses
for the achievement system in the Kaiju Guardians accounts module.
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


class AchievementCategory(str, Enum):
    """Achievement category constants.

    These categories help organize achievements into logical groups
    for display and filtering purposes.
    """

    COMBAT = "combat"
    EXPLORATION = "exploration"
    SOCIAL = "social"
    PROGRESSION = "progression"
    SKILL = "skill"
    HIDDEN = "hidden"
    COLLECTION = "collection"


@dataclass
class AchievementDefinition:
    """Achievement definition model.

    This class represents the definition of an achievement that can be
    unlocked by users in the Kaiju Guardians system. Achievements are
    milestones or accomplishments that reward player progress.

    Attributes:
        id: Unique achievement identifier (UUID v4)
        name: Display name for the achievement
        description: Detailed description of achievement requirements
        category: Achievement category for grouping
        points: Point value awarded for unlocking (0-1000)
        is_hidden: Whether hidden from users until unlocked
        is_active: Whether achievement can be unlocked
        icon: Asset path for achievement icon
        unlock_condition: Dict defining unlock conditions/requirements
        created_at: Timestamp when achievement was created
    """

    # Primary key - UUID string for consistency
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Core fields (required by JSON schema)
    name: str = ""
    description: str = ""
    category: AchievementCategory = AchievementCategory.PROGRESSION
    points: int = 10
    is_hidden: bool = False

    # Extended fields
    is_active: bool = True
    icon: str = ""
    unlock_condition: Dict[str, Any] = field(default_factory=dict)

    # Timestamps
    created_at: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the achievement definition
            compatible with the JSON schema.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": (
                self.category.value
                if isinstance(self.category, AchievementCategory)
                else self.category
            ),
            "points": self.points,
            "is_hidden": self.is_hidden,
            "is_active": self.is_active,
            "icon": self.icon,
            "unlock_condition": self.unlock_condition,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AchievementDefinition":
        """Create AchievementDefinition from dictionary.

        Args:
            data: Dictionary containing achievement data.

        Returns:
            A new AchievementDefinition instance populated from the dictionary.
        """
        created_at = _utcnow()
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])

        category = AchievementCategory.PROGRESSION
        if data.get("category"):
            try:
                category = AchievementCategory(data["category"])
            except ValueError:
                # Keep as string if not a valid enum value
                category = AchievementCategory.PROGRESSION

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", ""),
            description=data.get("description", ""),
            category=category,
            points=data.get("points", 10),
            is_hidden=data.get("is_hidden", False),
            is_active=data.get("is_active", True),
            icon=data.get("icon", ""),
            unlock_condition=data.get("unlock_condition", {}),
            created_at=created_at,
        )

    def validate(self) -> bool:
        """Validate achievement definition data.

        Checks that:
        - id is a valid UUID (36 characters)
        - name is between 1-100 characters
        - points is between 0-1000
        - category is a valid AchievementCategory

        Returns:
            True if all validation checks pass, False otherwise.
        """
        # Validate id (UUID format - 36 characters)
        if len(self.id) != 36:
            return False

        # Validate name (non-empty, max 100 chars)
        if not (1 <= len(self.name) <= 100):
            return False

        # Validate points (0-1000 range)
        if not (0 <= self.points <= 1000):
            return False

        # Validate category is valid enum
        if not isinstance(self.category, AchievementCategory):
            return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another AchievementDefinition.

        Two AchievementDefinition instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, AchievementDefinition):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the achievement definition.

        Returns:
            Hash value based on the achievement ID.
        """
        return hash(self.id)


@dataclass
class UserAchievement:
    """User achievement unlock record.

    This class represents a user's unlock of an achievement in the
    Kaiju Guardians system. It tracks when and how an achievement
    was unlocked by a specific user.

    Attributes:
        id: Unique record identifier (UUID v4)
        user_id: Reference to user who unlocked (UUID format)
        achievement_id: Reference to achievement definition (UUID format)
        unlocked_at: Timestamp when achievement was unlocked
        progress: Progress value for multi-stage achievements (optional)
    """

    # Primary key - UUID string for MySQL compatibility
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Foreign keys
    user_id: str = ""
    achievement_id: str = ""

    # Timestamps
    unlocked_at: datetime = field(default_factory=_utcnow)

    # Optional progress tracking (aligns with JSON schema)
    progress: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary.

        Returns:
            Dictionary representation of the user achievement
            compatible with the JSON schema.
        """
        result: Dict[str, Any] = {
            "id": self.id,
            "user_id": self.user_id,
            "achievement_id": self.achievement_id,
            "unlocked_at": self.unlocked_at.isoformat(),
        }
        # Only include progress if set (optional field)
        if self.progress is not None:
            result["progress"] = self.progress
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserAchievement":
        """Create UserAchievement from dictionary.

        Args:
            data: Dictionary containing user achievement data.

        Returns:
            A new UserAchievement instance populated from the dictionary.
        """
        unlocked_at = _utcnow()
        if data.get("unlocked_at"):
            unlocked_at = datetime.fromisoformat(data["unlocked_at"])

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            user_id=data.get("user_id", ""),
            achievement_id=data.get("achievement_id", ""),
            unlocked_at=unlocked_at,
            progress=data.get("progress"),
        )

    def validate(self) -> bool:
        """Validate user achievement data.

        Checks that:
        - id is a valid UUID (36 characters)
        - user_id is a valid UUID (36 characters)
        - achievement_id is a valid UUID (36 characters)
        - progress is None or a non-negative integer

        Returns:
            True if all validation checks pass, False otherwise.
        """
        # Validate id (UUID format)
        if len(self.id) != 36:
            return False

        # Validate user_id (UUID format)
        if len(self.user_id) != 36:
            return False

        # Validate achievement_id (UUID format)
        if len(self.achievement_id) != 36:
            return False

        # Validate progress (optional, but must be non-negative if present)
        if self.progress is not None and self.progress < 0:
            return False

        return True

    def __eq__(self, other: object) -> bool:
        """Check equality with another UserAchievement.

        Two UserAchievement instances are equal if they have the same ID.

        Args:
            other: Object to compare with.

        Returns:
            True if objects are equal (same id), False otherwise.
        """
        if not isinstance(other, UserAchievement):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash of the user achievement.

        Returns:
            Hash value based on the user achievement ID.
        """
        return hash(self.id)
