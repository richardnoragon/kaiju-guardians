"""Unit tests for JSONUserAchievementRepository.

Tests cover:
- Initialization and configuration
- Interface compliance
- CRUD operations
- Index management (user, achievement, unlock)
- Duplicate unlock prevention
- Progress tracking
- Statistical queries
- Edge cases and error handling
"""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Generator

import pytest

from kaiju_guardians.accounts.models.achievement import UserAchievement
from kaiju_guardians.accounts.repositories.interfaces import IUserAchievementRepository
from kaiju_guardians.accounts.repositories.json_achievement_repository import (
    AchievementAlreadyUnlockedError,
    JSONUserAchievementRepository,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_user_achievement_file(tmp_path: Path) -> Path:
    """Return a temporary path for user achievement data."""
    return tmp_path / "user_achievements.json"


@pytest.fixture
def user_achievement_repo(
    temp_user_achievement_file: Path,
) -> JSONUserAchievementRepository:
    """Return a JSONUserAchievementRepository instance."""
    return JSONUserAchievementRepository(
        file_path=temp_user_achievement_file,
        schema_name=None,  # Disable validation for tests
        backup_count=3,
    )


@pytest.fixture
def sample_user_id() -> str:
    """Return a sample user UUID."""
    return "user0001-1111-2222-3333-444444444444"


@pytest.fixture
def sample_achievement_id() -> str:
    """Return a sample achievement UUID."""
    return "achv0001-1111-2222-3333-444444444444"


@pytest.fixture
def second_user_id() -> str:
    """Return a second sample user UUID."""
    return "user0002-1111-2222-3333-444444444444"


@pytest.fixture
def second_achievement_id() -> str:
    """Return a second sample achievement UUID."""
    return "achv0002-1111-2222-3333-444444444444"


@pytest.fixture
def sample_user_achievement(
    sample_user_id: str, sample_achievement_id: str
) -> UserAchievement:
    """Return a sample UserAchievement."""
    return UserAchievement(
        id="record01-1111-2222-3333-444444444444",
        user_id=sample_user_id,
        achievement_id=sample_achievement_id,
    )


# =============================================================================
# Test Initialization
# =============================================================================


class TestJSONUserAchievementRepositoryInit:
    """Tests for JSONUserAchievementRepository initialization."""

    def test_init_with_defaults(self, temp_user_achievement_file: Path) -> None:
        """Should initialize with default parameters."""
        repo = JSONUserAchievementRepository(file_path=temp_user_achievement_file)
        assert repo.file_path == temp_user_achievement_file
        assert repo.schema_name == "user_achievement"
        assert repo.backup_count == 5

    def test_init_with_custom_params(self, temp_user_achievement_file: Path) -> None:
        """Should accept custom parameters."""
        repo = JSONUserAchievementRepository(
            file_path=temp_user_achievement_file,
            schema_name=None,
            backup_count=10,
        )
        assert repo.schema_name is None
        assert repo.backup_count == 10

    def test_init_creates_indexes(
        self, user_achievement_repo: JSONUserAchievementRepository
    ) -> None:
        """Should initialize empty indexes."""
        assert hasattr(user_achievement_repo, "_user_index")
        assert hasattr(user_achievement_repo, "_achievement_index")
        assert hasattr(user_achievement_repo, "_unlock_index")
        assert user_achievement_repo._user_index == {}
        assert user_achievement_repo._achievement_index == {}
        assert user_achievement_repo._unlock_index == {}


class TestJSONUserAchievementRepositoryInheritance:
    """Tests for proper inheritance and interface compliance."""

    def test_inherits_from_interface(
        self, user_achievement_repo: JSONUserAchievementRepository
    ) -> None:
        """Should inherit from IUserAchievementRepository."""
        assert isinstance(user_achievement_repo, IUserAchievementRepository)

    def test_has_required_interface_methods(
        self, user_achievement_repo: JSONUserAchievementRepository
    ) -> None:
        """Should have all required interface methods."""
        assert hasattr(user_achievement_repo, "unlock_achievement")
        assert hasattr(user_achievement_repo, "get_user_achievements")
        assert hasattr(user_achievement_repo, "has_unlocked")
        assert hasattr(user_achievement_repo, "list_all")


# =============================================================================
# Test ensure_file_exists
# =============================================================================


class TestJSONUserAchievementRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    @pytest.mark.asyncio
    async def test_creates_file_if_not_exists(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        temp_user_achievement_file: Path,
    ) -> None:
        """Should create file if it doesn't exist."""
        assert not temp_user_achievement_file.exists()
        await user_achievement_repo.ensure_file_exists()
        assert temp_user_achievement_file.exists()

    @pytest.mark.asyncio
    async def test_creates_parent_directories(self, tmp_path: Path) -> None:
        """Should create parent directories."""
        nested_path = tmp_path / "nested" / "path" / "user_achievements.json"
        repo = JSONUserAchievementRepository(file_path=nested_path, schema_name=None)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    @pytest.mark.asyncio
    async def test_builds_indexes(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should build indexes after file creation."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        # Rebuild indexes
        await user_achievement_repo._build_indexes()

        assert sample_user_id in user_achievement_repo._user_index
        assert sample_achievement_id in user_achievement_repo._achievement_index
        assert (
            sample_user_id,
            sample_achievement_id,
        ) in user_achievement_repo._unlock_index


# =============================================================================
# Test Unlock Achievement
# =============================================================================


class TestJSONUserAchievementRepositoryUnlockAchievement:
    """Tests for unlock_achievement method."""

    @pytest.mark.asyncio
    async def test_unlock_achievement(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should unlock an achievement."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        assert result.user_id == sample_user_id
        assert result.achievement_id == sample_achievement_id
        assert len(result.id) == 36  # UUID length

    @pytest.mark.asyncio
    async def test_unlock_updates_user_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update user index on unlock."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        assert sample_user_id in user_achievement_repo._user_index
        assert result.id in user_achievement_repo._user_index[sample_user_id]

    @pytest.mark.asyncio
    async def test_unlock_updates_achievement_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update achievement index on unlock."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        assert sample_achievement_id in user_achievement_repo._achievement_index
        assert (
            result.id in user_achievement_repo._achievement_index[sample_achievement_id]
        )

    @pytest.mark.asyncio
    async def test_unlock_updates_unlock_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update unlock index on unlock."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        key = (sample_user_id, sample_achievement_id)
        assert key in user_achievement_repo._unlock_index
        assert user_achievement_repo._unlock_index[key] == result.id

    @pytest.mark.asyncio
    async def test_unlock_persists_to_file(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should persist unlock to file."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        # Create new repo instance to verify persistence
        new_repo = JSONUserAchievementRepository(
            file_path=user_achievement_repo.file_path, schema_name=None
        )
        await new_repo.ensure_file_exists()

        has_it = await new_repo.has_unlocked(sample_user_id, sample_achievement_id)
        assert has_it is True

    @pytest.mark.asyncio
    async def test_unlock_duplicate_raises_error(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should raise AchievementAlreadyUnlockedError for duplicate unlock."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        with pytest.raises(AchievementAlreadyUnlockedError) as exc_info:
            await user_achievement_repo.unlock_achievement(
                sample_user_id, sample_achievement_id
            )

        assert sample_user_id in str(exc_info.value)
        assert sample_achievement_id in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_unlock_with_progress_metadata(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should store progress from metadata."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id, metadata={"progress": 100}
        )

        assert result.progress == 100


# =============================================================================
# Test Get User Achievements
# =============================================================================


class TestJSONUserAchievementRepositoryGetUserAchievements:
    """Tests for get_user_achievements method."""

    @pytest.mark.asyncio
    async def test_get_user_achievements_empty(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
    ) -> None:
        """Should return empty list when user has no achievements."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.get_user_achievements(sample_user_id)
        assert result == []

    @pytest.mark.asyncio
    async def test_get_user_achievements_single(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return user's single achievement."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_user_achievements(sample_user_id)

        assert len(result) == 1
        assert result[0].achievement_id == sample_achievement_id

    @pytest.mark.asyncio
    async def test_get_user_achievements_multiple(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should return all user's achievements."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )

        result = await user_achievement_repo.get_user_achievements(sample_user_id)

        assert len(result) == 2
        achievement_ids = {r.achievement_id for r in result}
        assert sample_achievement_id in achievement_ids
        assert second_achievement_id in achievement_ids

    @pytest.mark.asyncio
    async def test_get_user_achievements_returns_user_achievement_instances(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return UserAchievement instances."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_user_achievements(sample_user_id)

        assert all(isinstance(ua, UserAchievement) for ua in result)


# =============================================================================
# Test Has Unlocked
# =============================================================================


class TestJSONUserAchievementRepositoryHasUnlocked:
    """Tests for has_unlocked method."""

    @pytest.mark.asyncio
    async def test_has_unlocked_true(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return True when user has unlocked."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.has_unlocked(
            sample_user_id, sample_achievement_id
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_has_unlocked_false(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return False when user hasn't unlocked."""
        await user_achievement_repo.ensure_file_exists()

        result = await user_achievement_repo.has_unlocked(
            sample_user_id, sample_achievement_id
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_has_unlocked_different_user(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return False for different user."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.has_unlocked(
            second_user_id, sample_achievement_id
        )

        assert result is False


# =============================================================================
# Test List All
# =============================================================================


class TestJSONUserAchievementRepositoryListAll:
    """Tests for list_all method."""

    @pytest.mark.asyncio
    async def test_list_all_empty(
        self, user_achievement_repo: JSONUserAchievementRepository
    ) -> None:
        """Should return empty list when no records."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.list_all()
        assert result == []

    @pytest.mark.asyncio
    async def test_list_all_multiple(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return all records."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.list_all()

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_list_all_returns_user_achievement_instances(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return UserAchievement instances."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.list_all()

        assert all(isinstance(ua, UserAchievement) for ua in result)


# =============================================================================
# Test Get By ID
# =============================================================================


class TestJSONUserAchievementRepositoryGetById:
    """Tests for get_by_id method."""

    @pytest.mark.asyncio
    async def test_get_by_id_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return record when found."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_by_id(created.id)

        assert result is not None
        assert result.id == created.id

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should return None when not found."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.get_by_id("nonexistent-id")
        assert result is None


# =============================================================================
# Test Delete
# =============================================================================


class TestJSONUserAchievementRepositoryDelete:
    """Tests for delete method."""

    @pytest.mark.asyncio
    async def test_delete_record(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should delete a record."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.delete(created.id)

        assert result is True
        assert await user_achievement_repo.get_by_id(created.id) is None

    @pytest.mark.asyncio
    async def test_delete_updates_user_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update user index on delete."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        await user_achievement_repo.delete(created.id)

        assert created.id not in user_achievement_repo._user_index.get(
            sample_user_id, []
        )

    @pytest.mark.asyncio
    async def test_delete_updates_achievement_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update achievement index on delete."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        await user_achievement_repo.delete(created.id)

        assert created.id not in user_achievement_repo._achievement_index.get(
            sample_achievement_id, []
        )

    @pytest.mark.asyncio
    async def test_delete_updates_unlock_index(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update unlock index on delete."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        # Get the record ID first
        record = await user_achievement_repo.get_unlock_record(
            sample_user_id, sample_achievement_id
        )
        assert record is not None

        await user_achievement_repo.delete(record.id)

        key = (sample_user_id, sample_achievement_id)
        assert key not in user_achievement_repo._unlock_index

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_false(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should return False when deleting nonexistent record."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.delete("nonexistent-id")
        assert result is False


# =============================================================================
# Test Helper Methods
# =============================================================================


class TestJSONUserAchievementRepositoryHelperMethods:
    """Tests for helper methods."""

    @pytest.mark.asyncio
    async def test_exists_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return True when record exists."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.exists(created.id)

        assert result is True

    @pytest.mark.asyncio
    async def test_exists_not_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should return False when record doesn't exist."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.exists("nonexistent-id")
        assert result is False

    @pytest.mark.asyncio
    async def test_count(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return correct count."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.count()

        assert result == 2

    @pytest.mark.asyncio
    async def test_count_empty(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should return 0 for empty repository."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.count()
        assert result == 0


# =============================================================================
# Test User/Achievement Queries
# =============================================================================


class TestJSONUserAchievementRepositoryQueries:
    """Tests for query methods."""

    @pytest.mark.asyncio
    async def test_get_users_with_achievement(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return all users with an achievement."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_users_with_achievement(
            sample_achievement_id
        )

        assert len(result) == 2
        assert sample_user_id in result
        assert second_user_id in result

    @pytest.mark.asyncio
    async def test_get_unlock_record(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return unlock record for user and achievement."""
        await user_achievement_repo.ensure_file_exists()
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_unlock_record(
            sample_user_id, sample_achievement_id
        )

        assert result is not None
        assert result.id == created.id

    @pytest.mark.asyncio
    async def test_get_unlock_record_not_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return None when no unlock record."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.get_unlock_record(
            sample_user_id, sample_achievement_id
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_count_user_achievements(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should return count of user's achievements."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )

        result = await user_achievement_repo.count_user_achievements(sample_user_id)

        assert result == 2

    @pytest.mark.asyncio
    async def test_count_achievement_unlocks(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return count of users with achievement."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.count_achievement_unlocks(
            sample_achievement_id
        )

        assert result == 2


# =============================================================================
# Test Recent Unlocks
# =============================================================================


class TestJSONUserAchievementRepositoryRecentUnlocks:
    """Tests for recent unlock methods."""

    @pytest.mark.asyncio
    async def test_get_recent_unlocks(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should return recent unlocks sorted by time."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )

        result = await user_achievement_repo.get_recent_unlocks(limit=10)

        assert len(result) == 2
        # Most recent should be first
        assert result[0].achievement_id == second_achievement_id

    @pytest.mark.asyncio
    async def test_get_recent_unlocks_with_limit(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
    ) -> None:
        """Should respect limit parameter."""
        await user_achievement_repo.ensure_file_exists()

        # Create 5 unlocks
        for i in range(5):
            await user_achievement_repo.unlock_achievement(
                sample_user_id, f"achv{i:04d}-1111-2222-3333-444444444444"
            )

        result = await user_achievement_repo.get_recent_unlocks(limit=3)

        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_get_user_recent_unlocks(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should return user's recent unlocks."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )

        result = await user_achievement_repo.get_user_recent_unlocks(
            sample_user_id, limit=10
        )

        assert len(result) == 2


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestJSONUserAchievementRepositoryBulkOperations:
    """Tests for bulk operation methods."""

    @pytest.mark.asyncio
    async def test_remove_user_achievements(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should remove all user's achievements."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )

        result = await user_achievement_repo.remove_user_achievements(sample_user_id)

        assert result == 2
        remaining = await user_achievement_repo.get_user_achievements(sample_user_id)
        assert len(remaining) == 0

    @pytest.mark.asyncio
    async def test_remove_achievement_unlocks(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should remove all unlocks for an achievement."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.remove_achievement_unlocks(
            sample_achievement_id
        )

        assert result == 2
        users = await user_achievement_repo.get_users_with_achievement(
            sample_achievement_id
        )
        assert len(users) == 0


# =============================================================================
# Test Progress Update
# =============================================================================


class TestJSONUserAchievementRepositoryProgressUpdate:
    """Tests for progress update methods."""

    @pytest.mark.asyncio
    async def test_update_progress(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should update progress for a user achievement."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.update_progress(
            sample_user_id, sample_achievement_id, 75
        )

        assert result is not None
        assert result.progress == 75

    @pytest.mark.asyncio
    async def test_update_progress_not_found(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return None when record not found."""
        await user_achievement_repo.ensure_file_exists()
        result = await user_achievement_repo.update_progress(
            sample_user_id, sample_achievement_id, 75
        )
        assert result is None


# =============================================================================
# Test Statistics
# =============================================================================


class TestJSONUserAchievementRepositoryStatistics:
    """Tests for statistics methods."""

    @pytest.mark.asyncio
    async def test_get_leaderboard(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
    ) -> None:
        """Should return leaderboard of users."""
        await user_achievement_repo.ensure_file_exists()

        # User 1 gets 3 achievements
        for i in range(3):
            await user_achievement_repo.unlock_achievement(
                sample_user_id, f"achv{i:04d}-1111-2222-3333-444444444444"
            )

        # User 2 gets 1 achievement
        await user_achievement_repo.unlock_achievement(
            second_user_id, "achvX000-1111-2222-3333-444444444444"
        )

        result = await user_achievement_repo.get_leaderboard(limit=10)

        assert len(result) == 2
        assert result[0]["user_id"] == sample_user_id
        assert result[0]["count"] == 3
        assert result[1]["user_id"] == second_user_id
        assert result[1]["count"] == 1

    @pytest.mark.asyncio
    async def test_get_achievement_statistics(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        second_user_id: str,
        sample_achievement_id: str,
        second_achievement_id: str,
    ) -> None:
        """Should return achievement statistics."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            sample_user_id, second_achievement_id
        )
        await user_achievement_repo.unlock_achievement(
            second_user_id, sample_achievement_id
        )

        result = await user_achievement_repo.get_achievement_statistics()

        assert result["total_unlocks"] == 3
        assert result["unique_users"] == 2
        assert result["unique_achievements"] == 2


# =============================================================================
# Test Date Range Queries
# =============================================================================


class TestJSONUserAchievementRepositoryDateRangeQueries:
    """Tests for date range query methods."""

    @pytest.mark.asyncio
    async def test_get_unlocks_in_date_range(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should return unlocks in date range."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        now = datetime.now(timezone.utc)
        start = now - timedelta(hours=1)
        end = now + timedelta(hours=1)

        result = await user_achievement_repo.get_unlocks_in_date_range(start, end)

        assert len(result) == 1
        assert result[0].user_id == sample_user_id


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONUserAchievementRepositoryEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_multiple_achievements_same_user(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
    ) -> None:
        """Should handle multiple achievements for same user."""
        await user_achievement_repo.ensure_file_exists()

        # Unlock 10 achievements for same user
        for i in range(10):
            await user_achievement_repo.unlock_achievement(
                sample_user_id, f"achv{i:04d}-1111-2222-3333-444444444444"
            )

        achievements = await user_achievement_repo.get_user_achievements(sample_user_id)
        assert len(achievements) == 10

    @pytest.mark.asyncio
    async def test_same_achievement_multiple_users(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_achievement_id: str,
    ) -> None:
        """Should handle same achievement for multiple users."""
        await user_achievement_repo.ensure_file_exists()

        # Unlock achievement for 10 users
        for i in range(10):
            await user_achievement_repo.unlock_achievement(
                f"user{i:04d}-1111-2222-3333-444444444444", sample_achievement_id
            )

        users = await user_achievement_repo.get_users_with_achievement(
            sample_achievement_id
        )
        assert len(users) == 10

    @pytest.mark.asyncio
    async def test_reload_preserves_data(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should preserve data after reload."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        await user_achievement_repo.reload()
        await user_achievement_repo._build_indexes()

        has_it = await user_achievement_repo.has_unlocked(
            sample_user_id, sample_achievement_id
        )
        assert has_it is True


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONUserAchievementRepositoryInterfaceCompliance:
    """Tests for IUserAchievementRepository interface compliance."""

    @pytest.mark.asyncio
    async def test_unlock_achievement_signature(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """unlock_achievement should match interface signature."""
        await user_achievement_repo.ensure_file_exists()

        result = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id, metadata={}
        )

        assert isinstance(result, UserAchievement)

    @pytest.mark.asyncio
    async def test_get_user_achievements_signature(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
    ) -> None:
        """get_user_achievements should match interface signature."""
        await user_achievement_repo.ensure_file_exists()

        result = await user_achievement_repo.get_user_achievements(sample_user_id)

        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_has_unlocked_signature(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """has_unlocked should match interface signature."""
        await user_achievement_repo.ensure_file_exists()

        result = await user_achievement_repo.has_unlocked(
            sample_user_id, sample_achievement_id
        )

        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_list_all_signature(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """list_all should match interface signature."""
        await user_achievement_repo.ensure_file_exists()

        result = await user_achievement_repo.list_all()

        assert isinstance(result, list)
        assert all(isinstance(ua, UserAchievement) for ua in result)


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONUserAchievementRepositoryUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_lifecycle(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Should support full CRUD lifecycle."""
        await user_achievement_repo.ensure_file_exists()

        # Unlock
        created = await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )
        assert created.user_id == sample_user_id

        # Read
        retrieved = await user_achievement_repo.get_by_id(created.id)
        assert retrieved is not None
        assert retrieved.achievement_id == sample_achievement_id

        # Update progress
        updated = await user_achievement_repo.update_progress(
            sample_user_id, sample_achievement_id, 100
        )
        assert updated is not None
        assert updated.progress == 100

        # Delete
        deleted = await user_achievement_repo.delete(created.id)
        assert deleted is True

        # Verify deletion
        final = await user_achievement_repo.get_by_id(created.id)
        assert final is None

    @pytest.mark.asyncio
    async def test_multi_instance_consistency(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
        sample_user_id: str,
        sample_achievement_id: str,
    ) -> None:
        """Multiple repo instances should see same data."""
        await user_achievement_repo.ensure_file_exists()
        await user_achievement_repo.unlock_achievement(
            sample_user_id, sample_achievement_id
        )

        # Create second instance
        repo2 = JSONUserAchievementRepository(
            file_path=user_achievement_repo.file_path, schema_name=None
        )
        await repo2.ensure_file_exists()

        # Should see the unlock
        has_it = await repo2.has_unlocked(sample_user_id, sample_achievement_id)
        assert has_it is True

    @pytest.mark.asyncio
    async def test_game_achievement_tracking(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should support typical game achievement tracking."""
        await user_achievement_repo.ensure_file_exists()

        # Player completes achievements
        player_id = "player1-0000-0000-0000-000000000000"

        achievements_to_unlock = [
            "first-blood-0000-0000-000000000000",
            "explorer-00-0000-0000-000000000000",
            "collector-0-0000-0000-000000000000",
        ]

        for achievement_id in achievements_to_unlock:
            await user_achievement_repo.unlock_achievement(player_id, achievement_id)

        # Check progress
        count = await user_achievement_repo.count_user_achievements(player_id)
        assert count == 3

        # Get recent unlocks
        recent = await user_achievement_repo.get_user_recent_unlocks(player_id, limit=2)
        assert len(recent) == 2

        # Verify specific achievement
        has_first = await user_achievement_repo.has_unlocked(
            player_id, "first-blood-0000-0000-000000000000"
        )
        assert has_first is True

    @pytest.mark.asyncio
    async def test_leaderboard_tracking(
        self,
        user_achievement_repo: JSONUserAchievementRepository,
    ) -> None:
        """Should support leaderboard tracking."""
        await user_achievement_repo.ensure_file_exists()

        # Multiple players with different achievement counts
        players = {
            "player1-0000-0000-0000-000000000000": 5,
            "player2-0000-0000-0000-000000000000": 3,
            "player3-0000-0000-0000-000000000000": 10,
            "player4-0000-0000-0000-000000000000": 1,
        }

        for player_id, count in players.items():
            for i in range(count):
                await user_achievement_repo.unlock_achievement(
                    player_id, f"{player_id[:8]}-achv{i:04d}-000000000000"
                )

        # Get leaderboard
        leaderboard = await user_achievement_repo.get_leaderboard(limit=3)

        assert len(leaderboard) == 3
        assert leaderboard[0]["count"] == 10  # player3
        assert leaderboard[1]["count"] == 5  # player1
        assert leaderboard[2]["count"] == 3  # player2
