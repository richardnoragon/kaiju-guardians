"""JSON Achievement Repository for accounts system.

This module provides JSON file-based implementations of achievement repositories.

The repositories inherit from both the interface (ABC) and BaseJSONRepository
(implementation). Due to Python's MRO, super() calls would go to the interface
first (abstract), so we explicitly call BaseJSONRepository methods instead.

Features:
    - JSONAchievementRepository: Manages achievement definitions
        - Name-based index for O(1) lookups
        - Category-based filtering
        - Active/inactive achievement filtering
        - Point-based queries
        - Search functionality

    - JSONUserAchievementRepository: Manages user achievement unlocks
        - User index and achievement index for fast queries
        - Duplicate unlock prevention
        - Progress tracking support
        - Statistical queries

Implementation Notes (2025-12-27):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - Name index maps lowercase names to achievement IDs for fast lookups
    - User index maps user_ids to lists of unlock record IDs
    - Achievement index maps achievement_ids to lists of unlock record IDs
    - Compound index for user_id+achievement_id prevents duplicate unlocks
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from kaiju_guardians.accounts.models import AchievementDefinition, UserAchievement
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import (
    IAchievementRepository,
    IUserAchievementRepository,
)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.
    """
    return datetime.now(timezone.utc)


class DuplicateAchievementNameError(Exception):
    """Raised when attempting to create an achievement with a name that already exists."""

    def __init__(self, name: str):
        """Initialize the exception.

        Args:
            name: The duplicate achievement name.
        """
        self.name = name
        super().__init__(f"Achievement with name '{name}' already exists")


class AchievementAlreadyUnlockedError(Exception):
    """Raised when attempting to unlock an achievement that's already unlocked."""

    def __init__(self, user_id: str, achievement_id: str):
        """Initialize the exception.

        Args:
            user_id: The user's unique identifier.
            achievement_id: The achievement's unique identifier.
        """
        self.user_id = user_id
        self.achievement_id = achievement_id
        super().__init__(
            f"User '{user_id}' has already unlocked achievement '{achievement_id}'"
        )


class JSONAchievementRepository(IAchievementRepository, BaseJSONRepository):
    """JSON file-based achievement definition repository implementation.

    This repository stores achievement definition data in a JSON file and provides
    CRUD operations with additional features like name indexing and category filtering.

    Attributes:
        file_path: Path to the achievements JSON file.
        _name_cache: Index mapping lowercase names to achievement IDs.

    Example:
        ```python
        repo = JSONAchievementRepository(
            file_path=Path("data/achievements.json"),
            schema_name="achievement",
        )
        await repo.ensure_file_exists()

        # Create an achievement
        achievement = AchievementDefinition(
            id="first-blood",
            name="First Blood",
            category=AchievementCategory.COMBAT,
            points=25,
        )
        await repo.create(achievement)

        # Get by name
        first_blood = await repo.get_by_name("first blood")

        # Get by category
        combat_achievements = await repo.get_by_category("combat")
        ```
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "achievement",
        backup_count: int = 5,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the achievements JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._name_cache: dict[str, str] = {}

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds the name index after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_name_index()

    async def _build_name_index(self) -> None:
        """Build the name to ID index for fast lookups.

        Maps lowercase achievement names to their IDs. Called after file load
        and after operations that may change achievement names.
        """
        await self._ensure_cache()
        self._name_cache = {
            item.get("name", "").lower(): item.get("id", "")
            for item in self._cache
            if item.get("name")
        }

    async def get_by_id(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement by ID.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            AchievementDefinition if found, None otherwise.
        """
        # Call BaseJSONRepository.get_by_id explicitly to avoid MRO issues
        data = await BaseJSONRepository.get_by_id(self, achievement_id)
        if data:
            return AchievementDefinition.from_dict(data)
        return None

    async def get_by_name(self, name: str) -> Optional[AchievementDefinition]:
        """Get achievement by name (case-insensitive).

        Uses the name index for O(1) lookups.

        Args:
            name: Achievement name to search for.

        Returns:
            AchievementDefinition if found, None otherwise.
        """
        await self._ensure_cache()
        name_lower = name.lower()
        achievement_id = self._name_cache.get(name_lower)
        if achievement_id:
            return await self.get_by_id(achievement_id)
        return None

    async def create(self, achievement: AchievementDefinition) -> AchievementDefinition:
        """Create a new achievement definition.

        Validates that the achievement name is unique (case-insensitive)
        before creating.

        Args:
            achievement: Achievement to create.

        Returns:
            Created achievement.

        Raises:
            DuplicateAchievementNameError: If an achievement with the same name exists.
        """
        # Check for duplicate name
        existing = await self.get_by_name(achievement.name)
        if existing:
            raise DuplicateAchievementNameError(achievement.name)

        await self._ensure_cache()
        achievement_dict = achievement.to_dict()
        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, achievement_dict)
        # Update name index
        self._name_cache[achievement.name.lower()] = achievement.id
        return achievement

    async def update(
        self, achievement: AchievementDefinition
    ) -> Optional[AchievementDefinition]:
        """Update an existing achievement definition.

        Rebuilds the name index after update to account for
        potential name changes.

        Args:
            achievement: Achievement with updated data.

        Returns:
            Updated achievement if found, None otherwise.
        """
        achievement_dict = achievement.to_dict()
        # Call BaseJSONRepository.update explicitly
        result = await BaseJSONRepository.update(self, achievement_dict)
        if result:
            await self._build_name_index()
            return AchievementDefinition.from_dict(result)
        return None

    async def delete(self, achievement_id: str) -> bool:
        """Delete an achievement definition.

        Args:
            achievement_id: Achievement to delete.

        Returns:
            True if deleted, False if not found.
        """
        # Get achievement first to remove from name cache
        achievement = await self.get_by_id(achievement_id)
        if achievement:
            self._name_cache.pop(achievement.name.lower(), None)

        # Call BaseJSONRepository.delete explicitly
        return await BaseJSONRepository.delete(self, achievement_id)

    async def list_all(self) -> List[AchievementDefinition]:
        """List all achievement definitions.

        Returns:
            List of all achievements.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [AchievementDefinition.from_dict(data) for data in data_list]

    async def get_by_category(self, category: str) -> List[AchievementDefinition]:
        """Get achievements by category.

        Args:
            category: Achievement category (e.g., "combat", "exploration").

        Returns:
            List of achievements in the category.
        """
        await self._ensure_cache()
        category_lower = category.lower()
        matching = [
            item
            for item in self._cache
            if item.get("category", "").lower() == category_lower
        ]
        return [AchievementDefinition.from_dict(data) for data in matching]

    async def exists(self, achievement_id: str) -> bool:
        """Check if an achievement exists.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            True if achievement exists, False otherwise.
        """
        achievement = await self.get_by_id(achievement_id)
        return achievement is not None

    async def name_exists(self, name: str) -> bool:
        """Check if an achievement name already exists (case-insensitive).

        Args:
            name: Achievement name to check.

        Returns:
            True if name exists, False otherwise.
        """
        await self._ensure_cache()
        return name.lower() in self._name_cache

    async def count(self) -> int:
        """Get total number of achievements.

        Returns:
            Total achievement count.
        """
        await self._ensure_cache()
        return len(self._cache)

    # --- Additional Helper Methods ---

    async def get_active_achievements(self) -> List[AchievementDefinition]:
        """Get all active achievements.

        Returns:
            List of achievements where is_active is True.
        """
        await self._ensure_cache()
        active = [item for item in self._cache if item.get("is_active", True)]
        return [AchievementDefinition.from_dict(data) for data in active]

    async def get_inactive_achievements(self) -> List[AchievementDefinition]:
        """Get all inactive achievements.

        Returns:
            List of achievements where is_active is False.
        """
        await self._ensure_cache()
        inactive = [item for item in self._cache if not item.get("is_active", True)]
        return [AchievementDefinition.from_dict(data) for data in inactive]

    async def get_hidden_achievements(self) -> List[AchievementDefinition]:
        """Get all hidden achievements.

        Returns:
            List of achievements where is_hidden is True.
        """
        await self._ensure_cache()
        hidden = [item for item in self._cache if item.get("is_hidden", False)]
        return [AchievementDefinition.from_dict(data) for data in hidden]

    async def get_visible_achievements(self) -> List[AchievementDefinition]:
        """Get all visible (non-hidden) achievements.

        Returns:
            List of achievements where is_hidden is False.
        """
        await self._ensure_cache()
        visible = [item for item in self._cache if not item.get("is_hidden", False)]
        return [AchievementDefinition.from_dict(data) for data in visible]

    async def get_by_points_range(
        self, min_points: int = 0, max_points: int = 1000
    ) -> List[AchievementDefinition]:
        """Get achievements within a point range.

        Args:
            min_points: Minimum points (inclusive). Default 0.
            max_points: Maximum points (inclusive). Default 1000.

        Returns:
            List of achievements with points in the range.
        """
        await self._ensure_cache()
        matching = [
            item
            for item in self._cache
            if min_points <= item.get("points", 0) <= max_points
        ]
        return [AchievementDefinition.from_dict(data) for data in matching]

    async def get_highest_point_achievement(
        self,
    ) -> Optional[AchievementDefinition]:
        """Get the achievement with the highest point value.

        Returns:
            Achievement with highest points, or None if no achievements exist.
        """
        await self._ensure_cache()
        if not self._cache:
            return None

        highest = max(self._cache, key=lambda x: x.get("points", 0))
        return AchievementDefinition.from_dict(highest)

    async def search(self, query: str) -> List[AchievementDefinition]:
        """Search achievements by name or description (case-insensitive substring match).

        Args:
            query: Search query.

        Returns:
            List of achievements matching the query.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        matches = [
            item
            for item in self._cache
            if query_lower in item.get("name", "").lower()
            or query_lower in item.get("description", "").lower()
        ]
        return [AchievementDefinition.from_dict(data) for data in matches]

    async def get_total_points(self) -> int:
        """Get total points available from all active achievements.

        Returns:
            Sum of points from all active achievements.
        """
        await self._ensure_cache()
        return sum(
            item.get("points", 0) for item in self._cache if item.get("is_active", True)
        )

    async def get_categories(self) -> List[str]:
        """Get list of all unique categories.

        Returns:
            List of unique category strings.
        """
        await self._ensure_cache()
        categories = set(item.get("category", "") for item in self._cache)
        return sorted(cat for cat in categories if cat)

    async def count_by_category(self) -> Dict[str, int]:
        """Get count of achievements per category.

        Returns:
            Dictionary mapping category names to counts.
        """
        await self._ensure_cache()
        counts: Dict[str, int] = {}
        for item in self._cache:
            category = item.get("category", "uncategorized")
            counts[category] = counts.get(category, 0) + 1
        return counts


class JSONUserAchievementRepository(IUserAchievementRepository, BaseJSONRepository):
    """JSON file-based user achievement repository implementation.

    This repository stores user achievement unlock records in a JSON file
    and provides efficient queries through multiple indexes.

    Attributes:
        file_path: Path to the user_achievements JSON file.
        _user_index: Index mapping user_ids to lists of unlock record IDs.
        _achievement_index: Index mapping achievement_ids to lists of unlock record IDs.
        _unlock_index: Compound index (user_id, achievement_id) -> record ID for dedup.

    Example:
        ```python
        repo = JSONUserAchievementRepository(
            file_path=Path("data/user_achievements.json"),
        )
        await repo.ensure_file_exists()

        # Unlock an achievement
        unlock = await repo.unlock_achievement(
            user_id="user-123",
            achievement_id="first-blood",
        )

        # Check if unlocked
        has_it = await repo.has_unlocked("user-123", "first-blood")

        # Get all user achievements
        user_unlocks = await repo.get_user_achievements("user-123")
        ```
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "user_achievement",
        backup_count: int = 5,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the user_achievements JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._user_index: dict[str, list[str]] = {}
        self._achievement_index: dict[str, list[str]] = {}
        self._unlock_index: dict[tuple[str, str], str] = {}

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds all indexes after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_indexes()

    async def _build_indexes(self) -> None:
        """Build all indexes for fast lookups.

        Builds user_index, achievement_index, and unlock_index.
        """
        await self._ensure_cache()
        self._user_index = {}
        self._achievement_index = {}
        self._unlock_index = {}

        for item in self._cache:
            record_id = item.get("id", "")
            user_id = item.get("user_id", "")
            achievement_id = item.get("achievement_id", "")

            if user_id:
                if user_id not in self._user_index:
                    self._user_index[user_id] = []
                self._user_index[user_id].append(record_id)

            if achievement_id:
                if achievement_id not in self._achievement_index:
                    self._achievement_index[achievement_id] = []
                self._achievement_index[achievement_id].append(record_id)

            if user_id and achievement_id:
                self._unlock_index[(user_id, achievement_id)] = record_id

    async def unlock_achievement(
        self,
        user_id: str,
        achievement_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> UserAchievement:
        """Unlock an achievement for a user.

        Creates a new UserAchievement record if the user hasn't already
        unlocked this achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            metadata: Additional unlock data (stored in progress field if int).

        Returns:
            UserAchievement record.

        Raises:
            AchievementAlreadyUnlockedError: If user already has this achievement.
        """
        # Check for duplicate unlock
        if await self.has_unlocked(user_id, achievement_id):
            raise AchievementAlreadyUnlockedError(user_id, achievement_id)

        # Extract progress from metadata if provided
        progress = None
        if metadata and isinstance(metadata.get("progress"), int):
            progress = metadata["progress"]

        user_achievement = UserAchievement(
            user_id=user_id,
            achievement_id=achievement_id,
            progress=progress,
        )

        await self._ensure_cache()
        record_dict = user_achievement.to_dict()

        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, record_dict)

        # Update indexes
        record_id = user_achievement.id
        if user_id not in self._user_index:
            self._user_index[user_id] = []
        self._user_index[user_id].append(record_id)

        if achievement_id not in self._achievement_index:
            self._achievement_index[achievement_id] = []
        self._achievement_index[achievement_id].append(record_id)

        self._unlock_index[(user_id, achievement_id)] = record_id

        return user_achievement

    async def get_user_achievements(self, user_id: str) -> List[UserAchievement]:
        """Get all achievements unlocked by a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of UserAchievement records for the user.
        """
        await self._ensure_cache()
        record_ids = self._user_index.get(user_id, [])
        results = []
        for record_id in record_ids:
            data = self._cache_by_id.get(record_id)
            if data:
                results.append(UserAchievement.from_dict(data))
        return results

    async def has_unlocked(self, user_id: str, achievement_id: str) -> bool:
        """Check if a user has unlocked a specific achievement.

        Uses the compound unlock_index for O(1) lookup.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.

        Returns:
            True if user has unlocked the achievement, False otherwise.
        """
        await self._ensure_cache()
        return (user_id, achievement_id) in self._unlock_index

    async def list_all(self) -> List[UserAchievement]:
        """List all user achievement records.

        Returns:
            List of all UserAchievement records.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [UserAchievement.from_dict(data) for data in data_list]

    async def get_by_id(self, record_id: str) -> Optional[UserAchievement]:
        """Get a user achievement record by ID.

        Args:
            record_id: Record's unique identifier.

        Returns:
            UserAchievement if found, None otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, record_id)
        if data:
            return UserAchievement.from_dict(data)
        return None

    async def delete(self, record_id: str) -> bool:
        """Delete a user achievement record.

        Args:
            record_id: Record to delete.

        Returns:
            True if deleted, False if not found.
        """
        # Get record first to update indexes
        data = await BaseJSONRepository.get_by_id(self, record_id)
        if data:
            user_id = data.get("user_id", "")
            achievement_id = data.get("achievement_id", "")

            # Remove from indexes
            if user_id and user_id in self._user_index:
                try:
                    self._user_index[user_id].remove(record_id)
                except ValueError:
                    pass

            if achievement_id and achievement_id in self._achievement_index:
                try:
                    self._achievement_index[achievement_id].remove(record_id)
                except ValueError:
                    pass

            self._unlock_index.pop((user_id, achievement_id), None)

        # Call BaseJSONRepository.delete explicitly
        return await BaseJSONRepository.delete(self, record_id)

    async def exists(self, record_id: str) -> bool:
        """Check if a user achievement record exists.

        Args:
            record_id: Record's unique identifier.

        Returns:
            True if record exists, False otherwise.
        """
        record = await self.get_by_id(record_id)
        return record is not None

    async def count(self) -> int:
        """Get total number of user achievement records.

        Returns:
            Total record count.
        """
        await self._ensure_cache()
        return len(self._cache)

    # --- Additional Helper Methods ---

    async def get_users_with_achievement(self, achievement_id: str) -> List[str]:
        """Get all user IDs who have unlocked a specific achievement.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            List of user IDs who have unlocked the achievement.
        """
        await self._ensure_cache()
        record_ids = self._achievement_index.get(achievement_id, [])
        user_ids = []
        for record_id in record_ids:
            data = self._cache_by_id.get(record_id)
            if data:
                user_ids.append(data.get("user_id", ""))
        return user_ids

    async def get_unlock_record(
        self, user_id: str, achievement_id: str
    ) -> Optional[UserAchievement]:
        """Get the unlock record for a specific user and achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.

        Returns:
            UserAchievement if found, None otherwise.
        """
        await self._ensure_cache()
        record_id = self._unlock_index.get((user_id, achievement_id))
        if record_id:
            return await self.get_by_id(record_id)
        return None

    async def count_user_achievements(self, user_id: str) -> int:
        """Get count of achievements unlocked by a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of achievements unlocked by the user.
        """
        await self._ensure_cache()
        return len(self._user_index.get(user_id, []))

    async def count_achievement_unlocks(self, achievement_id: str) -> int:
        """Get count of users who have unlocked an achievement.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            Number of users who have unlocked the achievement.
        """
        await self._ensure_cache()
        return len(self._achievement_index.get(achievement_id, []))

    async def get_recent_unlocks(self, limit: int = 10) -> List[UserAchievement]:
        """Get the most recent achievement unlocks.

        Args:
            limit: Maximum number of records to return.

        Returns:
            List of most recent UserAchievement records, sorted by unlocked_at descending.
        """
        await self._ensure_cache()
        sorted_cache = sorted(
            self._cache,
            key=lambda x: x.get("unlocked_at", ""),
            reverse=True,
        )
        return [UserAchievement.from_dict(data) for data in sorted_cache[:limit]]

    async def get_user_recent_unlocks(
        self, user_id: str, limit: int = 10
    ) -> List[UserAchievement]:
        """Get a user's most recent achievement unlocks.

        Args:
            user_id: User's unique identifier.
            limit: Maximum number of records to return.

        Returns:
            List of user's most recent UserAchievement records, sorted by unlocked_at descending.
        """
        achievements = await self.get_user_achievements(user_id)
        sorted_achievements = sorted(
            achievements, key=lambda x: x.unlocked_at, reverse=True
        )
        return sorted_achievements[:limit]

    async def remove_user_achievements(self, user_id: str) -> int:
        """Remove all achievement records for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of records deleted.
        """
        await self._ensure_cache()
        record_ids = self._user_index.get(user_id, []).copy()
        deleted_count = 0

        for record_id in record_ids:
            if await self.delete(record_id):
                deleted_count += 1

        return deleted_count

    async def remove_achievement_unlocks(self, achievement_id: str) -> int:
        """Remove all unlock records for an achievement.

        Useful when deleting an achievement definition.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            Number of records deleted.
        """
        await self._ensure_cache()
        record_ids = self._achievement_index.get(achievement_id, []).copy()
        deleted_count = 0

        for record_id in record_ids:
            if await self.delete(record_id):
                deleted_count += 1

        return deleted_count

    async def get_unlocks_in_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> List[UserAchievement]:
        """Get unlock records within a date range.

        Args:
            start_date: Start of date range (inclusive).
            end_date: End of date range (inclusive).

        Returns:
            List of UserAchievement records within the date range.
        """
        await self._ensure_cache()
        results = []
        for item in self._cache:
            unlocked_at_str = item.get("unlocked_at", "")
            if unlocked_at_str:
                try:
                    unlocked_at = datetime.fromisoformat(unlocked_at_str)
                    if start_date <= unlocked_at <= end_date:
                        results.append(UserAchievement.from_dict(item))
                except ValueError:
                    continue
        return results

    async def update_progress(
        self, user_id: str, achievement_id: str, progress: int
    ) -> Optional[UserAchievement]:
        """Update the progress for a user's achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            progress: New progress value.

        Returns:
            Updated UserAchievement if found, None otherwise.
        """
        record = await self.get_unlock_record(user_id, achievement_id)
        if not record:
            return None

        record.progress = progress
        result = await BaseJSONRepository.update(self, record.to_dict())
        if result:
            return UserAchievement.from_dict(result)
        return None

    async def get_leaderboard(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get a leaderboard of users with most achievements.

        Args:
            limit: Maximum number of users to return.

        Returns:
            List of dicts with user_id and count, sorted by count descending.
        """
        await self._ensure_cache()
        user_counts = [
            {"user_id": user_id, "count": len(record_ids)}
            for user_id, record_ids in self._user_index.items()
        ]
        sorted_counts = sorted(user_counts, key=lambda x: x["count"], reverse=True)
        return sorted_counts[:limit]

    async def get_achievement_statistics(self) -> Dict[str, int]:
        """Get statistics about achievement unlocks.

        Returns:
            Dictionary with statistics:
            - total_unlocks: Total number of unlock records
            - unique_users: Number of users with at least one unlock
            - unique_achievements: Number of achievements with at least one unlock
        """
        await self._ensure_cache()
        return {
            "total_unlocks": len(self._cache),
            "unique_users": len(self._user_index),
            "unique_achievements": len(self._achievement_index),
        }
