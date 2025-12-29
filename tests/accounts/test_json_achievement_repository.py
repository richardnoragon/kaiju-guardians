"""Unit tests for JSONAchievementRepository.

Tests cover:
- Initialization and configuration
- Interface compliance
- CRUD operations (create, read, update, delete)
- Name indexing and case-insensitive lookups
- Category filtering
- Active/inactive/hidden filtering
- Point-based queries
- Search functionality
- Edge cases and error handling
"""

import asyncio
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator

import pytest

from kaiju_guardians.accounts.models.achievement import (
    AchievementCategory,
    AchievementDefinition,
)
from kaiju_guardians.accounts.repositories.interfaces import IAchievementRepository
from kaiju_guardians.accounts.repositories.json_achievement_repository import (
    DuplicateAchievementNameError,
    JSONAchievementRepository,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_achievement_file(tmp_path: Path) -> Path:
    """Return a temporary path for achievement data."""
    return tmp_path / "achievements.json"


@pytest.fixture
def achievement_repo(temp_achievement_file: Path) -> JSONAchievementRepository:
    """Return a JSONAchievementRepository instance."""
    return JSONAchievementRepository(
        file_path=temp_achievement_file,
        schema_name=None,  # Disable validation for tests
        backup_count=3,
    )


@pytest.fixture
def sample_achievement() -> AchievementDefinition:
    """Return a sample AchievementDefinition."""
    return AchievementDefinition(
        id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        name="First Victory",
        description="Win your first battle",
        category=AchievementCategory.COMBAT,
        points=25,
        is_hidden=False,
        is_active=True,
    )


@pytest.fixture
def hidden_achievement() -> AchievementDefinition:
    """Return a hidden achievement."""
    return AchievementDefinition(
        id="hidden11-2222-3333-4444-555555555555",
        name="Secret Discovery",
        description="Find the hidden easter egg",
        category=AchievementCategory.HIDDEN,
        points=100,
        is_hidden=True,
        is_active=True,
    )


@pytest.fixture
def inactive_achievement() -> AchievementDefinition:
    """Return an inactive achievement."""
    return AchievementDefinition(
        id="inactive-2222-3333-4444-555555555555",
        name="Deprecated Quest",
        description="This achievement is no longer available",
        category=AchievementCategory.PROGRESSION,
        points=50,
        is_hidden=False,
        is_active=False,
    )


@pytest.fixture
def multiple_achievements() -> list[AchievementDefinition]:
    """Return a list of multiple achievements."""
    return [
        AchievementDefinition(
            id="combat-01-0000-0000-000000000001",
            name="First Blood",
            description="Defeat your first enemy",
            category=AchievementCategory.COMBAT,
            points=10,
        ),
        AchievementDefinition(
            id="combat-02-0000-0000-000000000002",
            name="Warrior",
            description="Defeat 100 enemies",
            category=AchievementCategory.COMBAT,
            points=50,
        ),
        AchievementDefinition(
            id="explore-01-0000-0000-000000000001",
            name="Explorer",
            description="Visit all zones",
            category=AchievementCategory.EXPLORATION,
            points=100,
        ),
        AchievementDefinition(
            id="social-01-0000-0000-000000000001",
            name="Friend Maker",
            description="Make 10 friends",
            category=AchievementCategory.SOCIAL,
            points=30,
        ),
    ]


# =============================================================================
# Test Initialization
# =============================================================================


class TestJSONAchievementRepositoryInit:
    """Tests for JSONAchievementRepository initialization."""

    def test_init_with_defaults(self, temp_achievement_file: Path) -> None:
        """Should initialize with default parameters."""
        repo = JSONAchievementRepository(file_path=temp_achievement_file)
        assert repo.file_path == temp_achievement_file
        assert repo.schema_name == "achievement"
        assert repo.backup_count == 5

    def test_init_with_custom_params(self, temp_achievement_file: Path) -> None:
        """Should accept custom parameters."""
        repo = JSONAchievementRepository(
            file_path=temp_achievement_file,
            schema_name=None,
            backup_count=10,
        )
        assert repo.schema_name is None
        assert repo.backup_count == 10

    def test_init_creates_name_cache(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should initialize empty name cache."""
        assert hasattr(achievement_repo, "_name_cache")
        assert achievement_repo._name_cache == {}


class TestJSONAchievementRepositoryInheritance:
    """Tests for proper inheritance and interface compliance."""

    def test_inherits_from_interface(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should inherit from IAchievementRepository."""
        assert isinstance(achievement_repo, IAchievementRepository)

    def test_has_required_interface_methods(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should have all required interface methods."""
        assert hasattr(achievement_repo, "get_by_id")
        assert hasattr(achievement_repo, "create")
        assert hasattr(achievement_repo, "update")
        assert hasattr(achievement_repo, "delete")
        assert hasattr(achievement_repo, "list_all")
        assert hasattr(achievement_repo, "get_by_category")


# =============================================================================
# Test ensure_file_exists
# =============================================================================


class TestJSONAchievementRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    @pytest.mark.asyncio
    async def test_creates_file_if_not_exists(
        self, achievement_repo: JSONAchievementRepository, temp_achievement_file: Path
    ) -> None:
        """Should create file if it doesn't exist."""
        assert not temp_achievement_file.exists()
        await achievement_repo.ensure_file_exists()
        assert temp_achievement_file.exists()

    @pytest.mark.asyncio
    async def test_creates_parent_directories(self, tmp_path: Path) -> None:
        """Should create parent directories."""
        nested_path = tmp_path / "nested" / "path" / "achievements.json"
        repo = JSONAchievementRepository(file_path=nested_path, schema_name=None)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    @pytest.mark.asyncio
    async def test_builds_name_index(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should build name index after file creation."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Rebuild index
        await achievement_repo._build_name_index()

        assert sample_achievement.name.lower() in achievement_repo._name_cache


# =============================================================================
# Test Create Operations
# =============================================================================


class TestJSONAchievementRepositoryCreate:
    """Tests for create method."""

    @pytest.mark.asyncio
    async def test_create_achievement(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should create an achievement."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.create(sample_achievement)

        assert result.id == sample_achievement.id
        assert result.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_create_updates_name_cache(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should update name cache on create."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        assert sample_achievement.name.lower() in achievement_repo._name_cache
        assert (
            achievement_repo._name_cache[sample_achievement.name.lower()]
            == sample_achievement.id
        )

    @pytest.mark.asyncio
    async def test_create_persists_to_file(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should persist achievement to file."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Create new repo instance to verify persistence
        new_repo = JSONAchievementRepository(
            file_path=achievement_repo.file_path, schema_name=None
        )
        await new_repo.ensure_file_exists()

        retrieved = await new_repo.get_by_id(sample_achievement.id)
        assert retrieved is not None
        assert retrieved.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_create_duplicate_name_raises_error(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should raise DuplicateAchievementNameError for duplicate names."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Try to create another achievement with same name
        duplicate = AchievementDefinition(
            id=str(uuid.uuid4()),
            name=sample_achievement.name,
            description="Different description",
        )

        with pytest.raises(DuplicateAchievementNameError) as exc_info:
            await achievement_repo.create(duplicate)

        assert sample_achievement.name in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_create_duplicate_name_case_insensitive(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should detect duplicate names case-insensitively."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Try to create with different case
        duplicate = AchievementDefinition(
            id=str(uuid.uuid4()),
            name=sample_achievement.name.upper(),
        )

        with pytest.raises(DuplicateAchievementNameError):
            await achievement_repo.create(duplicate)


# =============================================================================
# Test Read Operations
# =============================================================================


class TestJSONAchievementRepositoryGetById:
    """Tests for get_by_id method."""

    @pytest.mark.asyncio
    async def test_get_by_id_found(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return achievement when found."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_id(sample_achievement.id)

        assert result is not None
        assert result.id == sample_achievement.id
        assert result.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return None when not found."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.get_by_id("nonexistent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_id_returns_achievement_definition(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return AchievementDefinition instance."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_id(sample_achievement.id)

        assert isinstance(result, AchievementDefinition)


class TestJSONAchievementRepositoryGetByName:
    """Tests for get_by_name method."""

    @pytest.mark.asyncio
    async def test_get_by_name_found(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return achievement when found by name."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_name(sample_achievement.name)

        assert result is not None
        assert result.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_get_by_name_case_insensitive(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should find achievement with different case."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_name(sample_achievement.name.upper())

        assert result is not None
        assert result.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_get_by_name_not_found(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return None when name not found."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.get_by_name("Nonexistent Achievement")
        assert result is None


# =============================================================================
# Test Update Operations
# =============================================================================


class TestJSONAchievementRepositoryUpdate:
    """Tests for update method."""

    @pytest.mark.asyncio
    async def test_update_achievement(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should update an achievement."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Update achievement
        sample_achievement.description = "Updated description"
        sample_achievement.points = 100

        result = await achievement_repo.update(sample_achievement)

        assert result is not None
        assert result.description == "Updated description"
        assert result.points == 100

    @pytest.mark.asyncio
    async def test_update_rebuilds_name_index(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should rebuild name index after update."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Update with new name
        old_name = sample_achievement.name
        sample_achievement.name = "New Name"

        await achievement_repo.update(sample_achievement)

        assert old_name.lower() not in achievement_repo._name_cache
        assert "new name" in achievement_repo._name_cache

    @pytest.mark.asyncio
    async def test_update_nonexistent_returns_none(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return None when updating nonexistent achievement."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.update(sample_achievement)
        assert result is None


# =============================================================================
# Test Delete Operations
# =============================================================================


class TestJSONAchievementRepositoryDelete:
    """Tests for delete method."""

    @pytest.mark.asyncio
    async def test_delete_achievement(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should delete an achievement."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.delete(sample_achievement.id)

        assert result is True
        assert await achievement_repo.get_by_id(sample_achievement.id) is None

    @pytest.mark.asyncio
    async def test_delete_updates_name_cache(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should update name cache on delete."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        await achievement_repo.delete(sample_achievement.id)

        assert sample_achievement.name.lower() not in achievement_repo._name_cache

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_false(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return False when deleting nonexistent achievement."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.delete("nonexistent-id")
        assert result is False


# =============================================================================
# Test List Operations
# =============================================================================


class TestJSONAchievementRepositoryListAll:
    """Tests for list_all method."""

    @pytest.mark.asyncio
    async def test_list_all_empty(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return empty list when no achievements."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.list_all()
        assert result == []

    @pytest.mark.asyncio
    async def test_list_all_multiple(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return all achievements."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.list_all()

        assert len(result) == len(multiple_achievements)

    @pytest.mark.asyncio
    async def test_list_all_returns_achievement_instances(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return AchievementDefinition instances."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.list_all()

        assert all(isinstance(a, AchievementDefinition) for a in result)


# =============================================================================
# Test Category Filtering
# =============================================================================


class TestJSONAchievementRepositoryGetByCategory:
    """Tests for get_by_category method."""

    @pytest.mark.asyncio
    async def test_get_by_category(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return achievements in specified category."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_by_category("combat")

        assert len(result) == 2
        assert all(a.category == AchievementCategory.COMBAT for a in result)

    @pytest.mark.asyncio
    async def test_get_by_category_case_insensitive(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should match category case-insensitively."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_by_category("COMBAT")

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_by_category_empty(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return empty list for empty category."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.get_by_category("nonexistent")
        assert result == []


# =============================================================================
# Test Active/Inactive/Hidden Filtering
# =============================================================================


class TestJSONAchievementRepositoryActiveFiltering:
    """Tests for active/inactive/hidden filtering methods."""

    @pytest.mark.asyncio
    async def test_get_active_achievements(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
        inactive_achievement: AchievementDefinition,
    ) -> None:
        """Should return only active achievements."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)
        await achievement_repo.create(inactive_achievement)

        result = await achievement_repo.get_active_achievements()

        assert len(result) == 1
        assert result[0].id == sample_achievement.id

    @pytest.mark.asyncio
    async def test_get_inactive_achievements(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
        inactive_achievement: AchievementDefinition,
    ) -> None:
        """Should return only inactive achievements."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)
        await achievement_repo.create(inactive_achievement)

        result = await achievement_repo.get_inactive_achievements()

        assert len(result) == 1
        assert result[0].id == inactive_achievement.id

    @pytest.mark.asyncio
    async def test_get_hidden_achievements(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
        hidden_achievement: AchievementDefinition,
    ) -> None:
        """Should return only hidden achievements."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)
        await achievement_repo.create(hidden_achievement)

        result = await achievement_repo.get_hidden_achievements()

        assert len(result) == 1
        assert result[0].id == hidden_achievement.id

    @pytest.mark.asyncio
    async def test_get_visible_achievements(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
        hidden_achievement: AchievementDefinition,
    ) -> None:
        """Should return only visible achievements."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)
        await achievement_repo.create(hidden_achievement)

        result = await achievement_repo.get_visible_achievements()

        assert len(result) == 1
        assert result[0].id == sample_achievement.id


# =============================================================================
# Test Point-Based Queries
# =============================================================================


class TestJSONAchievementRepositoryPointQueries:
    """Tests for point-based query methods."""

    @pytest.mark.asyncio
    async def test_get_by_points_range(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return achievements within point range."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_by_points_range(
            min_points=25, max_points=75
        )

        assert len(result) == 2  # Warrior (50) and Friend Maker (30)
        assert all(25 <= a.points <= 75 for a in result)

    @pytest.mark.asyncio
    async def test_get_highest_point_achievement(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return achievement with highest points."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_highest_point_achievement()

        assert result is not None
        assert result.points == 100  # Explorer has 100 points

    @pytest.mark.asyncio
    async def test_get_highest_point_achievement_empty(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return None when no achievements."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.get_highest_point_achievement()
        assert result is None

    @pytest.mark.asyncio
    async def test_get_total_points(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return total points from active achievements."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_total_points()

        expected = sum(a.points for a in multiple_achievements)
        assert result == expected


# =============================================================================
# Test Search and Query Methods
# =============================================================================


class TestJSONAchievementRepositorySearch:
    """Tests for search method."""

    @pytest.mark.asyncio
    async def test_search_by_name(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should find achievements by name."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.search("blood")

        assert len(result) == 1
        assert result[0].name == "First Blood"

    @pytest.mark.asyncio
    async def test_search_by_description(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should find achievements by description."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        # Search for "Defeat" which appears in both "First Blood" and "Warrior"
        result = await achievement_repo.search("Defeat")

        assert len(result) == 2  # First Blood and Warrior

    @pytest.mark.asyncio
    async def test_search_case_insensitive(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should search case-insensitively."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.search("VICTORY")

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_search_no_results(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return empty list when no matches."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.search("nonexistent")

        assert result == []


# =============================================================================
# Test Helper Methods
# =============================================================================


class TestJSONAchievementRepositoryHelperMethods:
    """Tests for helper methods."""

    @pytest.mark.asyncio
    async def test_exists_found(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return True when achievement exists."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.exists(sample_achievement.id)

        assert result is True

    @pytest.mark.asyncio
    async def test_exists_not_found(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return False when achievement doesn't exist."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.exists("nonexistent-id")
        assert result is False

    @pytest.mark.asyncio
    async def test_name_exists_found(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should return True when name exists."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.name_exists(sample_achievement.name)

        assert result is True

    @pytest.mark.asyncio
    async def test_name_exists_not_found(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return False when name doesn't exist."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.name_exists("Nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_count(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return correct count."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.count()

        assert result == len(multiple_achievements)

    @pytest.mark.asyncio
    async def test_count_empty(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should return 0 for empty repository."""
        await achievement_repo.ensure_file_exists()
        result = await achievement_repo.count()
        assert result == 0


# =============================================================================
# Test Category Statistics
# =============================================================================


class TestJSONAchievementRepositoryCategoryStats:
    """Tests for category-related statistics methods."""

    @pytest.mark.asyncio
    async def test_get_categories(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return list of unique categories."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.get_categories()

        assert "combat" in result
        assert "exploration" in result
        assert "social" in result
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_count_by_category(
        self,
        achievement_repo: JSONAchievementRepository,
        multiple_achievements: list[AchievementDefinition],
    ) -> None:
        """Should return count per category."""
        await achievement_repo.ensure_file_exists()

        for achievement in multiple_achievements:
            await achievement_repo.create(achievement)

        result = await achievement_repo.count_by_category()

        assert result["combat"] == 2
        assert result["exploration"] == 1
        assert result["social"] == 1


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONAchievementRepositoryEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_empty_name_allowed(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should allow empty name in create."""
        await achievement_repo.ensure_file_exists()

        achievement = AchievementDefinition(
            id=str(uuid.uuid4()),
            name="",  # Empty name
        )

        result = await achievement_repo.create(achievement)
        assert result.name == ""

    @pytest.mark.asyncio
    async def test_unicode_name(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should handle unicode in names."""
        await achievement_repo.ensure_file_exists()

        achievement = AchievementDefinition(
            id=str(uuid.uuid4()),
            name="日本語の達成",  # Japanese
            description="こんにちは世界",
        )

        result = await achievement_repo.create(achievement)

        retrieved = await achievement_repo.get_by_name("日本語の達成")
        assert retrieved is not None
        assert retrieved.description == "こんにちは世界"

    @pytest.mark.asyncio
    async def test_special_characters_in_name(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should handle special characters in names."""
        await achievement_repo.ensure_file_exists()

        achievement = AchievementDefinition(
            id=str(uuid.uuid4()),
            name="Achievement #1 - Special!",
        )

        result = await achievement_repo.create(achievement)

        retrieved = await achievement_repo.get_by_name("Achievement #1 - Special!")
        assert retrieved is not None

    @pytest.mark.asyncio
    async def test_reload_preserves_data(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Should preserve data after reload."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        await achievement_repo.reload()
        await achievement_repo._build_name_index()

        result = await achievement_repo.get_by_id(sample_achievement.id)
        assert result is not None
        assert result.name == sample_achievement.name


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONAchievementRepositoryInterfaceCompliance:
    """Tests for IAchievementRepository interface compliance."""

    @pytest.mark.asyncio
    async def test_get_by_id_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """get_by_id should match interface signature."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_id(sample_achievement.id)

        assert result is None or isinstance(result, AchievementDefinition)

    @pytest.mark.asyncio
    async def test_create_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """create should match interface signature."""
        await achievement_repo.ensure_file_exists()

        result = await achievement_repo.create(sample_achievement)

        assert isinstance(result, AchievementDefinition)

    @pytest.mark.asyncio
    async def test_update_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """update should match interface signature."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.update(sample_achievement)

        assert result is None or isinstance(result, AchievementDefinition)

    @pytest.mark.asyncio
    async def test_delete_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """delete should match interface signature."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.delete(sample_achievement.id)

        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_list_all_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """list_all should match interface signature."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.list_all()

        assert isinstance(result, list)
        assert all(isinstance(a, AchievementDefinition) for a in result)

    @pytest.mark.asyncio
    async def test_get_by_category_signature(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """get_by_category should match interface signature."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        result = await achievement_repo.get_by_category("combat")

        assert isinstance(result, list)
        assert all(isinstance(a, AchievementDefinition) for a in result)


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONAchievementRepositoryUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_lifecycle(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should support full CRUD lifecycle."""
        await achievement_repo.ensure_file_exists()

        # Create
        achievement = AchievementDefinition(
            id=str(uuid.uuid4()),
            name="Test Achievement",
            description="For testing",
            category=AchievementCategory.COMBAT,
            points=50,
        )
        created = await achievement_repo.create(achievement)
        assert created.name == "Test Achievement"

        # Read
        retrieved = await achievement_repo.get_by_id(achievement.id)
        assert retrieved is not None
        assert retrieved.name == "Test Achievement"

        # Update
        achievement.points = 100
        updated = await achievement_repo.update(achievement)
        assert updated is not None
        assert updated.points == 100

        # Delete
        deleted = await achievement_repo.delete(achievement.id)
        assert deleted is True

        # Verify deletion
        final = await achievement_repo.get_by_id(achievement.id)
        assert final is None

    @pytest.mark.asyncio
    async def test_multi_instance_consistency(
        self,
        achievement_repo: JSONAchievementRepository,
        sample_achievement: AchievementDefinition,
    ) -> None:
        """Multiple repo instances should see same data."""
        await achievement_repo.ensure_file_exists()
        await achievement_repo.create(sample_achievement)

        # Create second instance
        repo2 = JSONAchievementRepository(
            file_path=achievement_repo.file_path, schema_name=None
        )
        await repo2.ensure_file_exists()

        # Should see the achievement
        result = await repo2.get_by_id(sample_achievement.id)
        assert result is not None
        assert result.name == sample_achievement.name

    @pytest.mark.asyncio
    async def test_game_achievement_setup(
        self, achievement_repo: JSONAchievementRepository
    ) -> None:
        """Should support typical game achievement setup."""
        await achievement_repo.ensure_file_exists()

        # Create various achievements
        combat_achievements = [
            AchievementDefinition(
                id=str(uuid.uuid4()),
                name=f"Combat Tier {i}",
                category=AchievementCategory.COMBAT,
                points=i * 25,
            )
            for i in range(1, 5)
        ]

        for achievement in combat_achievements:
            await achievement_repo.create(achievement)

        # Query combat achievements
        combat = await achievement_repo.get_by_category("combat")
        assert len(combat) == 4

        # Get total points
        total = await achievement_repo.get_total_points()
        assert total == sum(a.points for a in combat_achievements)

        # Search
        tier_3 = await achievement_repo.search("Tier 3")
        assert len(tier_3) == 1
        assert tier_3[0].points == 75
