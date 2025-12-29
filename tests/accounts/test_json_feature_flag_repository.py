"""Unit tests for JSONFeatureFlagRepository.

This module provides comprehensive tests for the JSONFeatureFlagRepository class
including CRUD operations, name uniqueness, toggle operations, role-based access,
search functionality, caching, and error handling.

Test Classes:
    - TestJSONFeatureFlagRepositoryInit: Tests for repository initialization
    - TestJSONFeatureFlagRepositoryEnsureFileExists: Tests for file creation
    - TestJSONFeatureFlagRepositoryCreate: Tests for flag creation
    - TestJSONFeatureFlagRepositoryGetById: Tests for get_by_id operations
    - TestJSONFeatureFlagRepositoryGetByName: Tests for get_by_name operations
    - TestJSONFeatureFlagRepositoryUpdate: Tests for flag update operations
    - TestJSONFeatureFlagRepositoryDelete: Tests for flag deletion operations
    - TestJSONFeatureFlagRepositoryListAll: Tests for list_all operations
    - TestJSONFeatureFlagRepositoryIsEnabled: Tests for is_enabled operations
    - TestJSONFeatureFlagRepositoryToggle: Tests for toggle operations
    - TestJSONFeatureFlagRepositoryNameIndex: Tests for name indexing
    - TestJSONFeatureFlagRepositoryExists: Tests for exists operations
    - TestJSONFeatureFlagRepositoryCount: Tests for count operations
    - TestJSONFeatureFlagRepositoryEnabledDisabled: Tests for enabled/disabled filters
    - TestJSONFeatureFlagRepositoryEnableDisable: Tests for enable/disable operations
    - TestJSONFeatureFlagRepositorySearch: Tests for search operations
    - TestJSONFeatureFlagRepositoryRoleAccess: Tests for role-based access
    - TestJSONFeatureFlagRepositoryBulkOperations: Tests for bulk operations
    - TestJSONFeatureFlagRepositoryStatistics: Tests for statistics
    - TestJSONFeatureFlagRepositoryMetadata: Tests for metadata operations
    - TestJSONFeatureFlagRepositoryEdgeCases: Tests for edge cases
    - TestJSONFeatureFlagRepositoryInterfaceCompliance: Tests for interface compliance
    - TestJSONFeatureFlagRepositoryExceptions: Tests for exception handling
    - TestJSONFeatureFlagRepositoryUseCases: Tests for common use cases
"""

import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import FeatureFlag
from kaiju_guardians.accounts.repositories import IFeatureFlagRepository
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
)
from kaiju_guardians.accounts.repositories.json_feature_flag_repository import (
    DuplicateFeatureFlagNameError,
    FeatureFlagNotFoundError,
    JSONFeatureFlagRepository,
)

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_test_flag(
    flag_id: str | None = None,
    name: str = "test_flag",
    description: str = "Test flag description",
    is_enabled: bool = False,
    role_override: str | None = None,
    metadata: dict[str, Any] | None = None,
    modified_by: str | None = None,
) -> FeatureFlag:
    """Create a test feature flag with default values."""
    return FeatureFlag(
        id=flag_id or f"flag_{uuid.uuid4().hex[:8]}",
        name=name,
        description=description,
        is_enabled=is_enabled,
        role_override=role_override,
        metadata=metadata or {},
        created_at=_utcnow(),
        updated_at=_utcnow(),
        modified_by=modified_by,
    )


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_file(temp_dir):
    """Create a temporary JSON file path."""
    return temp_dir / "feature_flags.json"


@pytest.fixture
def sample_flags():
    """Sample feature flags for testing."""
    return [
        {
            "id": "flag_001",
            "name": "new_ui",
            "description": "Enable new UI features",
            "is_enabled": True,
            "role_override": None,
            "metadata": {"version": "2.0"},
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
            "modified_by": None,
        },
        {
            "id": "flag_002",
            "name": "beta_features",
            "description": "Beta features for testing",
            "is_enabled": False,
            "role_override": "developer",
            "metadata": {"beta_version": "0.1"},
            "created_at": "2025-01-02T00:00:00+00:00",
            "updated_at": "2025-01-02T12:00:00+00:00",
            "modified_by": "user_admin",
        },
        {
            "id": "flag_003",
            "name": "dark_mode",
            "description": "Dark mode theme support",
            "is_enabled": True,
            "role_override": None,
            "metadata": {},
            "created_at": "2025-01-03T00:00:00+00:00",
            "updated_at": "2025-01-03T00:00:00+00:00",
            "modified_by": None,
        },
        {
            "id": "flag_004",
            "name": "experimental",
            "description": "Experimental features",
            "is_enabled": False,
            "role_override": "admin",
            "metadata": {"priority": "low"},
            "created_at": "2025-01-04T00:00:00+00:00",
            "updated_at": "2025-01-05T00:00:00+00:00",
            "modified_by": "user_dev",
        },
    ]


@pytest.fixture
def populated_file(temp_file, sample_flags):
    """Create a JSON file with sample flag data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_flags, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONFeatureFlagRepository instance."""
    return JSONFeatureFlagRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONFeatureFlagRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONFeatureFlagRepositoryInit:
    """Tests for JSONFeatureFlagRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONFeatureFlagRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONFeatureFlagRepository(
            file_path=temp_file, schema_name="feature_flag"
        )
        assert repo.schema_name == "feature_flag"

    def test_creates_with_default_schema_name(self, temp_file):
        """Repository should default schema_name to 'feature_flag'."""
        repo = JSONFeatureFlagRepository(file_path=temp_file)
        assert repo.schema_name == "feature_flag"

    def test_creates_with_none_schema_name(self, temp_file):
        """Repository should accept None schema_name."""
        repo = JSONFeatureFlagRepository(file_path=temp_file, schema_name=None)
        assert repo.schema_name is None

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONFeatureFlagRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_empty_name_cache_on_init(self, temp_file):
        """Repository should start with empty name cache."""
        repo = JSONFeatureFlagRepository(file_path=temp_file, schema_name=None)
        assert repo._name_cache == {}

    def test_inherits_from_base_json_repository(self, repository):
        """Repository should inherit from BaseJSONRepository."""
        assert isinstance(repository, BaseJSONRepository)


# =============================================================================
# Test Ensure File Exists
# =============================================================================


class TestJSONFeatureFlagRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    @pytest.mark.asyncio
    async def test_creates_file_if_not_exists(self, repository, temp_file):
        """Should create file if it doesn't exist."""
        assert not temp_file.exists()
        await repository.ensure_file_exists()
        assert temp_file.exists()

    @pytest.mark.asyncio
    async def test_creates_empty_json_array(self, repository, temp_file):
        """Should create file with empty JSON array."""
        await repository.ensure_file_exists()
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == []

    @pytest.mark.asyncio
    async def test_does_not_overwrite_existing_file(
        self, populated_repository, populated_file, sample_flags
    ):
        """Should not overwrite existing file."""
        await populated_repository.ensure_file_exists()
        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == len(sample_flags)

    @pytest.mark.asyncio
    async def test_builds_name_index_after_creation(self, populated_repository):
        """Should build name index after ensuring file exists."""
        await populated_repository.ensure_file_exists()
        assert "new_ui" in populated_repository._name_cache
        assert "beta_features" in populated_repository._name_cache


# =============================================================================
# Test Create Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryCreate:
    """Tests for create method."""

    @pytest.mark.asyncio
    async def test_creates_new_flag(self, repository):
        """Should create a new feature flag."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="test_feature")
        result = await repository.create(flag)
        assert result.id == flag.id
        assert result.name == flag.name

    @pytest.mark.asyncio
    async def test_persists_flag_to_file(self, repository, temp_file):
        """Should persist flag to file."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="persistent_flag")
        await repository.create(flag)

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["name"] == "persistent_flag"

    @pytest.mark.asyncio
    async def test_raises_on_duplicate_name(self, repository):
        """Should raise error on duplicate name."""
        await repository.ensure_file_exists()
        flag1 = create_test_flag(name="duplicate_name")
        await repository.create(flag1)

        flag2 = create_test_flag(name="duplicate_name")
        with pytest.raises(DuplicateFeatureFlagNameError) as exc_info:
            await repository.create(flag2)
        assert exc_info.value.name == "duplicate_name"

    @pytest.mark.asyncio
    async def test_duplicate_name_case_insensitive(self, repository):
        """Should detect duplicate names case-insensitively."""
        await repository.ensure_file_exists()
        flag1 = create_test_flag(name="MyFlag")
        await repository.create(flag1)

        flag2 = create_test_flag(name="myflag")
        with pytest.raises(DuplicateFeatureFlagNameError):
            await repository.create(flag2)

    @pytest.mark.asyncio
    async def test_updates_name_cache_on_create(self, repository):
        """Should update name cache after creation."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="cached_flag")
        await repository.create(flag)
        assert "cached_flag" in repository._name_cache
        assert repository._name_cache["cached_flag"] == flag.id


# =============================================================================
# Test Get By ID Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryGetById:
    """Tests for get_by_id method."""

    @pytest.mark.asyncio
    async def test_returns_flag_by_id(self, populated_repository):
        """Should return flag by ID."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        assert flag is not None
        assert flag.id == "flag_001"
        assert flag.name == "new_ui"

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent_id(self, populated_repository):
        """Should return None for non-existent ID."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("nonexistent")
        assert flag is None

    @pytest.mark.asyncio
    async def test_returns_correct_flag_data(self, populated_repository):
        """Should return flag with correct data."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_002")
        assert flag.name == "beta_features"
        assert flag.description == "Beta features for testing"
        assert flag.is_enabled is False
        assert flag.role_override == "developer"


# =============================================================================
# Test Get By Name Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryGetByName:
    """Tests for get_by_name method."""

    @pytest.mark.asyncio
    async def test_returns_flag_by_name(self, populated_repository):
        """Should return flag by name."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_name("dark_mode")
        assert flag is not None
        assert flag.name == "dark_mode"

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent_name(self, populated_repository):
        """Should return None for non-existent name."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_name("nonexistent")
        assert flag is None

    @pytest.mark.asyncio
    async def test_case_insensitive_lookup(self, populated_repository):
        """Should find flag regardless of case."""
        await populated_repository.ensure_file_exists()
        flag1 = await populated_repository.get_by_name("NEW_UI")
        flag2 = await populated_repository.get_by_name("new_ui")
        flag3 = await populated_repository.get_by_name("New_Ui")
        assert flag1 is not None
        assert flag2 is not None
        assert flag3 is not None
        assert flag1.id == flag2.id == flag3.id


# =============================================================================
# Test Update Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryUpdate:
    """Tests for update method."""

    @pytest.mark.asyncio
    async def test_updates_existing_flag(self, populated_repository):
        """Should update existing flag."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        flag.description = "Updated description"
        result = await populated_repository.update(flag)
        assert result.description == "Updated description"

    @pytest.mark.asyncio
    async def test_persists_update_to_file(self, populated_repository, populated_file):
        """Should persist update to file."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        flag.description = "File persisted update"
        await populated_repository.update(flag)

        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        updated = next(item for item in data if item["id"] == "flag_001")
        assert updated["description"] == "File persisted update"

    @pytest.mark.asyncio
    async def test_raises_on_nonexistent_flag(self, repository):
        """Should raise error for non-existent flag."""
        await repository.ensure_file_exists()
        flag = create_test_flag(flag_id="nonexistent")
        with pytest.raises(FeatureFlagNotFoundError) as exc_info:
            await repository.update(flag)
        assert exc_info.value.identifier == "nonexistent"

    @pytest.mark.asyncio
    async def test_raises_on_duplicate_name_change(self, populated_repository):
        """Should raise error when changing to existing name."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        flag.name = "dark_mode"  # Already exists
        with pytest.raises(DuplicateFeatureFlagNameError):
            await populated_repository.update(flag)

    @pytest.mark.asyncio
    async def test_allows_same_name_update(self, populated_repository):
        """Should allow updating flag with same name."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        flag.description = "Same name, new description"
        result = await populated_repository.update(flag)
        assert result.description == "Same name, new description"

    @pytest.mark.asyncio
    async def test_rebuilds_name_index_after_update(self, populated_repository):
        """Should rebuild name index after update."""
        await populated_repository.ensure_file_exists()
        flag = await populated_repository.get_by_id("flag_001")
        old_name = flag.name
        flag.name = "renamed_flag"
        await populated_repository.update(flag)

        assert old_name.lower() not in populated_repository._name_cache
        assert "renamed_flag" in populated_repository._name_cache


# =============================================================================
# Test Delete Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryDelete:
    """Tests for delete method."""

    @pytest.mark.asyncio
    async def test_deletes_existing_flag(self, populated_repository):
        """Should delete existing flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("flag_001")
        assert result is True
        flag = await populated_repository.get_by_id("flag_001")
        assert flag is None

    @pytest.mark.asyncio
    async def test_returns_false_for_nonexistent_flag(self, populated_repository):
        """Should return False for non-existent flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_removes_from_name_cache(self, populated_repository):
        """Should remove from name cache on delete."""
        await populated_repository.ensure_file_exists()
        assert "new_ui" in populated_repository._name_cache
        await populated_repository.delete("flag_001")
        assert "new_ui" not in populated_repository._name_cache


# =============================================================================
# Test List All Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryListAll:
    """Tests for list_all method."""

    @pytest.mark.asyncio
    async def test_returns_all_flags(self, populated_repository, sample_flags):
        """Should return all flags."""
        await populated_repository.ensure_file_exists()
        flags = await populated_repository.list_all()
        assert len(flags) == len(sample_flags)

    @pytest.mark.asyncio
    async def test_returns_empty_list_for_empty_repo(self, repository):
        """Should return empty list for empty repository."""
        await repository.ensure_file_exists()
        flags = await repository.list_all()
        assert flags == []

    @pytest.mark.asyncio
    async def test_returns_feature_flag_instances(self, populated_repository):
        """Should return FeatureFlag instances."""
        await populated_repository.ensure_file_exists()
        flags = await populated_repository.list_all()
        assert all(isinstance(f, FeatureFlag) for f in flags)


# =============================================================================
# Test Is Enabled Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryIsEnabled:
    """Tests for is_enabled method."""

    @pytest.mark.asyncio
    async def test_returns_true_for_enabled_flag(self, populated_repository):
        """Should return True for enabled flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.is_enabled("flag_001")
        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_for_disabled_flag(self, populated_repository):
        """Should return False for disabled flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.is_enabled("flag_002")
        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_for_nonexistent_flag(self, populated_repository):
        """Should return False for non-existent flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.is_enabled("nonexistent")
        assert result is False


# =============================================================================
# Test Toggle Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryToggle:
    """Tests for toggle method."""

    @pytest.mark.asyncio
    async def test_toggles_enabled_to_disabled(self, populated_repository):
        """Should toggle enabled flag to disabled."""
        await populated_repository.ensure_file_exists()
        # flag_001 is enabled
        result = await populated_repository.toggle("flag_001")
        assert result is not None
        assert result.is_enabled is False

    @pytest.mark.asyncio
    async def test_toggles_disabled_to_enabled(self, populated_repository):
        """Should toggle disabled flag to enabled."""
        await populated_repository.ensure_file_exists()
        # flag_002 is disabled
        result = await populated_repository.toggle("flag_002")
        assert result is not None
        assert result.is_enabled is True

    @pytest.mark.asyncio
    async def test_tracks_modified_by(self, populated_repository):
        """Should track who modified the flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.toggle("flag_001", modified_by="user_123")
        assert result.modified_by == "user_123"

    @pytest.mark.asyncio
    async def test_updates_timestamp(self, populated_repository):
        """Should update the updated_at timestamp."""
        await populated_repository.ensure_file_exists()
        flag_before = await populated_repository.get_by_id("flag_001")
        original_updated = flag_before.updated_at

        result = await populated_repository.toggle("flag_001")
        assert result.updated_at >= original_updated

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent_flag(self, populated_repository):
        """Should return None for non-existent flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.toggle("nonexistent")
        assert result is None


# =============================================================================
# Test Name Index
# =============================================================================


class TestJSONFeatureFlagRepositoryNameIndex:
    """Tests for name index functionality."""

    @pytest.mark.asyncio
    async def test_builds_index_on_ensure_file_exists(self, populated_repository):
        """Should build name index when ensuring file exists."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._name_cache) == 4

    @pytest.mark.asyncio
    async def test_index_maps_lowercase_names(self, populated_repository):
        """Should map lowercase names to IDs."""
        await populated_repository.ensure_file_exists()
        assert populated_repository._name_cache.get("new_ui") == "flag_001"
        assert populated_repository._name_cache.get("beta_features") == "flag_002"

    @pytest.mark.asyncio
    async def test_name_exists_uses_index(self, populated_repository):
        """name_exists should use index for fast lookup."""
        await populated_repository.ensure_file_exists()
        assert await populated_repository.name_exists("new_ui")
        assert await populated_repository.name_exists("NEW_UI")
        assert not await populated_repository.name_exists("nonexistent")


# =============================================================================
# Test Exists Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryExists:
    """Tests for exists method."""

    @pytest.mark.asyncio
    async def test_returns_true_for_existing_flag(self, populated_repository):
        """Should return True for existing flag."""
        await populated_repository.ensure_file_exists()
        assert await populated_repository.exists("flag_001")

    @pytest.mark.asyncio
    async def test_returns_false_for_nonexistent_flag(self, populated_repository):
        """Should return False for non-existent flag."""
        await populated_repository.ensure_file_exists()
        assert not await populated_repository.exists("nonexistent")


# =============================================================================
# Test Count Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryCount:
    """Tests for count method."""

    @pytest.mark.asyncio
    async def test_returns_correct_count(self, populated_repository, sample_flags):
        """Should return correct flag count."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count()
        assert count == len(sample_flags)

    @pytest.mark.asyncio
    async def test_returns_zero_for_empty_repo(self, repository):
        """Should return 0 for empty repository."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0


# =============================================================================
# Test Enabled/Disabled Filters
# =============================================================================


class TestJSONFeatureFlagRepositoryEnabledDisabled:
    """Tests for get_enabled and get_disabled methods."""

    @pytest.mark.asyncio
    async def test_get_enabled_returns_only_enabled(self, populated_repository):
        """Should return only enabled flags."""
        await populated_repository.ensure_file_exists()
        enabled = await populated_repository.get_enabled()
        assert len(enabled) == 2  # flag_001, flag_003
        assert all(f.is_enabled for f in enabled)

    @pytest.mark.asyncio
    async def test_get_disabled_returns_only_disabled(self, populated_repository):
        """Should return only disabled flags."""
        await populated_repository.ensure_file_exists()
        disabled = await populated_repository.get_disabled()
        assert len(disabled) == 2  # flag_002, flag_004
        assert all(not f.is_enabled for f in disabled)


# =============================================================================
# Test Enable/Disable Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryEnableDisable:
    """Tests for enable and disable methods."""

    @pytest.mark.asyncio
    async def test_enable_enables_disabled_flag(self, populated_repository):
        """Should enable a disabled flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.enable("flag_002", modified_by="admin")
        assert result is not None
        assert result.is_enabled is True
        assert result.modified_by == "admin"

    @pytest.mark.asyncio
    async def test_enable_on_already_enabled_flag(self, populated_repository):
        """Should handle enabling already enabled flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.enable("flag_001")
        assert result is not None
        assert result.is_enabled is True

    @pytest.mark.asyncio
    async def test_disable_disables_enabled_flag(self, populated_repository):
        """Should disable an enabled flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.disable("flag_001", modified_by="admin")
        assert result is not None
        assert result.is_enabled is False
        assert result.modified_by == "admin"

    @pytest.mark.asyncio
    async def test_enable_returns_none_for_nonexistent(self, populated_repository):
        """Should return None for non-existent flag."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.enable("nonexistent")
        assert result is None


# =============================================================================
# Test Search Operations
# =============================================================================


class TestJSONFeatureFlagRepositorySearch:
    """Tests for search method."""

    @pytest.mark.asyncio
    async def test_searches_by_name(self, populated_repository):
        """Should search by name."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.search("ui")
        assert len(results) == 1
        assert results[0].name == "new_ui"

    @pytest.mark.asyncio
    async def test_searches_by_description(self, populated_repository):
        """Should search by description."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.search("testing")
        assert len(results) == 1
        assert results[0].name == "beta_features"

    @pytest.mark.asyncio
    async def test_case_insensitive_search(self, populated_repository):
        """Should search case-insensitively."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.search("DARK")
        assert len(results) == 1
        assert results[0].name == "dark_mode"

    @pytest.mark.asyncio
    async def test_returns_empty_for_no_match(self, populated_repository):
        """Should return empty list for no matches."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.search("zzzznonexistent")
        assert results == []


# =============================================================================
# Test Role Access Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryRoleAccess:
    """Tests for role-based access operations."""

    @pytest.mark.asyncio
    async def test_get_by_role_override(self, populated_repository):
        """Should get flags with specific role override."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_by_role_override("developer")
        assert len(results) == 1
        assert results[0].id == "flag_002"

    @pytest.mark.asyncio
    async def test_is_accessible_by_role_enabled_flag(self, populated_repository):
        """Should return True for enabled flag regardless of role."""
        await populated_repository.ensure_file_exists()
        # flag_001 is enabled, no role override
        assert await populated_repository.is_accessible_by_role("flag_001", "player")
        assert await populated_repository.is_accessible_by_role("flag_001", None)

    @pytest.mark.asyncio
    async def test_is_accessible_by_role_override(self, populated_repository):
        """Should return True for role with override."""
        await populated_repository.ensure_file_exists()
        # flag_002 is disabled, role_override = "developer"
        assert await populated_repository.is_accessible_by_role("flag_002", "developer")
        assert not await populated_repository.is_accessible_by_role(
            "flag_002", "player"
        )

    @pytest.mark.asyncio
    async def test_is_accessible_nonexistent_flag(self, populated_repository):
        """Should return False for non-existent flag."""
        await populated_repository.ensure_file_exists()
        assert not await populated_repository.is_accessible_by_role(
            "nonexistent", "admin"
        )


# =============================================================================
# Test By Name Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryByName:
    """Tests for operations by name."""

    @pytest.mark.asyncio
    async def test_is_enabled_by_name(self, populated_repository):
        """Should check enabled status by name."""
        await populated_repository.ensure_file_exists()
        assert await populated_repository.is_enabled_by_name("new_ui")
        assert not await populated_repository.is_enabled_by_name("beta_features")

    @pytest.mark.asyncio
    async def test_toggle_by_name(self, populated_repository):
        """Should toggle by name."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.toggle_by_name("new_ui")
        assert result is not None
        assert result.is_enabled is False

    @pytest.mark.asyncio
    async def test_toggle_by_name_nonexistent(self, populated_repository):
        """Should return None for non-existent name."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.toggle_by_name("nonexistent")
        assert result is None


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryBulkOperations:
    """Tests for bulk operations."""

    @pytest.mark.asyncio
    async def test_enable_all(self, populated_repository):
        """Should enable all flags."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.enable_all(modified_by="bulk_admin")
        assert count == 2  # Two were disabled
        enabled = await populated_repository.get_enabled()
        assert len(enabled) == 4

    @pytest.mark.asyncio
    async def test_disable_all(self, populated_repository):
        """Should disable all flags."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.disable_all(modified_by="bulk_admin")
        assert count == 2  # Two were enabled
        disabled = await populated_repository.get_disabled()
        assert len(disabled) == 4

    @pytest.mark.asyncio
    async def test_clear_all_flags(self, populated_repository):
        """Should clear all flags."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.clear_all_flags()
        assert count == 4
        flags = await populated_repository.list_all()
        assert len(flags) == 0


# =============================================================================
# Test Statistics
# =============================================================================


class TestJSONFeatureFlagRepositoryStatistics:
    """Tests for statistics method."""

    @pytest.mark.asyncio
    async def test_returns_correct_statistics(self, populated_repository):
        """Should return correct statistics."""
        await populated_repository.ensure_file_exists()
        stats = await populated_repository.get_statistics()
        assert stats["total"] == 4
        assert stats["enabled"] == 2
        assert stats["disabled"] == 2
        assert stats["with_role_override"] == 2

    @pytest.mark.asyncio
    async def test_empty_repository_statistics(self, repository):
        """Should return zeros for empty repository."""
        await repository.ensure_file_exists()
        stats = await repository.get_statistics()
        assert stats["total"] == 0
        assert stats["enabled"] == 0
        assert stats["disabled"] == 0


# =============================================================================
# Test Metadata Operations
# =============================================================================


class TestJSONFeatureFlagRepositoryMetadata:
    """Tests for metadata operations."""

    @pytest.mark.asyncio
    async def test_get_flags_with_metadata_key(self, populated_repository):
        """Should get flags with metadata key."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_flags_with_metadata("version")
        assert len(results) == 1
        assert results[0].name == "new_ui"

    @pytest.mark.asyncio
    async def test_get_flags_with_metadata_key_value(self, populated_repository):
        """Should get flags with metadata key-value match."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_flags_with_metadata("priority", "low")
        assert len(results) == 1
        assert results[0].name == "experimental"


# =============================================================================
# Test Recently Modified
# =============================================================================


class TestJSONFeatureFlagRepositoryRecentlyModified:
    """Tests for get_recently_modified method."""

    @pytest.mark.asyncio
    async def test_returns_sorted_by_updated_at(self, populated_repository):
        """Should return flags sorted by updated_at descending."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_recently_modified(limit=10)
        assert len(results) == 4
        # Most recently updated should be first
        assert results[0].id == "flag_004"  # Updated 2025-01-05

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_recently_modified(limit=2)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_get_flags_by_modified_by(self, populated_repository):
        """Should get flags by modified_by."""
        await populated_repository.ensure_file_exists()
        results = await populated_repository.get_flags_by_modified_by("user_admin")
        assert len(results) == 1
        assert results[0].name == "beta_features"


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONFeatureFlagRepositoryEdgeCases:
    """Tests for edge cases."""

    @pytest.mark.asyncio
    async def test_empty_name_flag(self, repository):
        """Should handle flag with empty name."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="")
        # Empty names should still be allowed, but not indexed
        result = await repository.create(flag)
        assert result.name == ""

    @pytest.mark.asyncio
    async def test_flag_with_special_characters_in_name(self, repository):
        """Should handle flags with special characters in name."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="test-flag_v2.0")
        result = await repository.create(flag)
        assert result.name == "test-flag_v2.0"

    @pytest.mark.asyncio
    async def test_unicode_in_name(self, repository):
        """Should handle Unicode in flag names."""
        await repository.ensure_file_exists()
        flag = create_test_flag(name="フィーチャー")
        result = await repository.create(flag)
        assert result.name == "フィーチャー"

    @pytest.mark.asyncio
    async def test_large_metadata(self, repository):
        """Should handle large metadata."""
        await repository.ensure_file_exists()
        large_metadata = {f"key_{i}": f"value_{i}" for i in range(100)}
        flag = create_test_flag(metadata=large_metadata)
        result = await repository.create(flag)
        assert len(result.metadata) == 100


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONFeatureFlagRepositoryInterfaceCompliance:
    """Tests for interface compliance."""

    def test_implements_ifeature_flag_repository(self, repository):
        """Should implement IFeatureFlagRepository interface."""
        assert isinstance(repository, IFeatureFlagRepository)

    def test_has_required_interface_methods(self, repository):
        """Should have all required interface methods."""
        assert hasattr(repository, "get_by_id")
        assert hasattr(repository, "get_by_name")
        assert hasattr(repository, "create")
        assert hasattr(repository, "update")
        assert hasattr(repository, "delete")
        assert hasattr(repository, "list_all")
        assert hasattr(repository, "is_enabled")
        assert hasattr(repository, "toggle")

    @pytest.mark.asyncio
    async def test_interface_methods_are_async(self, repository):
        """Interface methods should be async."""
        import asyncio

        await repository.ensure_file_exists()
        assert asyncio.iscoroutinefunction(repository.get_by_id)
        assert asyncio.iscoroutinefunction(repository.create)
        assert asyncio.iscoroutinefunction(repository.toggle)


# =============================================================================
# Test Exception Handling
# =============================================================================


class TestJSONFeatureFlagRepositoryExceptions:
    """Tests for exception handling."""

    def test_duplicate_name_error_message(self):
        """DuplicateFeatureFlagNameError should have correct message."""
        error = DuplicateFeatureFlagNameError("test_flag")
        assert "test_flag" in str(error)
        assert error.name == "test_flag"

    def test_not_found_error_message(self):
        """FeatureFlagNotFoundError should have correct message."""
        error = FeatureFlagNotFoundError("flag_123")
        assert "flag_123" in str(error)
        assert error.identifier == "flag_123"


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONFeatureFlagRepositoryUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_lifecycle(self, repository):
        """Should support full flag lifecycle."""
        await repository.ensure_file_exists()

        # Create
        flag = create_test_flag(name="lifecycle_test")
        created = await repository.create(flag)
        assert created.id == flag.id

        # Read
        retrieved = await repository.get_by_id(flag.id)
        assert retrieved.name == "lifecycle_test"

        # Update
        retrieved.description = "Updated description"
        updated = await repository.update(retrieved)
        assert updated.description == "Updated description"

        # Toggle
        toggled = await repository.toggle(flag.id)
        assert toggled.is_enabled is True

        # Delete
        deleted = await repository.delete(flag.id)
        assert deleted is True

    @pytest.mark.asyncio
    async def test_feature_flag_workflow(self, repository):
        """Should support typical feature flag workflow."""
        await repository.ensure_file_exists()

        # Create a new feature flag (disabled by default)
        flag = FeatureFlag(
            name="new_feature",
            description="A new experimental feature",
            is_enabled=False,
            role_override="developer",
        )
        await repository.create(flag)

        # Check if feature is accessible for different roles
        assert await repository.is_accessible_by_role(flag.id, "developer")
        assert not await repository.is_accessible_by_role(flag.id, "player")

        # Enable feature for everyone
        await repository.enable(flag.id, modified_by="admin")
        assert await repository.is_accessible_by_role(flag.id, "player")

    @pytest.mark.asyncio
    async def test_multi_instance_consistency(self, populated_file):
        """Multiple instances should see same data."""
        repo1 = JSONFeatureFlagRepository(file_path=populated_file, schema_name=None)
        repo2 = JSONFeatureFlagRepository(file_path=populated_file, schema_name=None)

        await repo1.ensure_file_exists()
        await repo2.ensure_file_exists()

        # Change in repo1
        await repo1.toggle("flag_001")

        # Reload repo2 and verify
        await repo2.reload()
        flag = await repo2.get_by_id("flag_001")
        assert flag.is_enabled is False  # Was True, toggled to False

    @pytest.mark.asyncio
    async def test_repr_string(self, repository):
        """__repr__ should return informative string."""
        repr_str = repr(repository)
        assert "JSONFeatureFlagRepository" in repr_str
        assert "file_path" in repr_str
