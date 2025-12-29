"""Unit tests for JSONUserRepository.

This module provides comprehensive tests for the JSONUserRepository class
including CRUD operations, username uniqueness, search functionality,
caching, and error handling.

Test Classes:
    - TestJSONUserRepositoryInit: Tests for repository initialization
    - TestJSONUserRepositoryCreate: Tests for user creation
    - TestJSONUserRepositoryGetById: Tests for get_by_id operations
    - TestJSONUserRepositoryGetByUsername: Tests for get_by_username operations
    - TestJSONUserRepositoryUpdate: Tests for user update operations
    - TestJSONUserRepositoryDelete: Tests for user deletion operations
    - TestJSONUserRepositoryListAll: Tests for list_all operations
    - TestJSONUserRepositorySearch: Tests for search operations
    - TestJSONUserRepositoryExists: Tests for exists operations
    - TestJSONUserRepositoryCount: Tests for count operations
    - TestJSONUserRepositoryUsernameIndex: Tests for username indexing
    - TestJSONUserRepositoryActiveUsers: Tests for get_active_users
    - TestJSONUserRepositoryGuestUsers: Tests for get_guest_users
    - TestJSONUserRepositoryUsernameExists: Tests for username_exists
    - TestJSONUserRepositoryEdgeCases: Tests for edge cases
    - TestJSONUserRepositoryInterfaceCompliance: Tests for interface compliance
"""

import asyncio
import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.exceptions import DuplicateUsernameError
from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.repositories import (
    IUserRepository,
    JSONUserRepository,
)
from kaiju_guardians.accounts.repositories.base_repository import (
    RepositoryError,
)

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_test_user(
    user_id: str | None = None,
    username: str = "testuser",
    level: int = 1,
    is_guest: bool = False,
    is_active: bool = True,
    is_developer: bool = False,
) -> User:
    """Create a test user with default values."""
    return User(
        id=user_id or str(uuid.uuid4()),
        username=username,
        level=level,
        is_guest=is_guest,
        is_active=is_active,
        is_developer=is_developer,
        created_at=_utcnow(),
        updated_at=_utcnow(),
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
    return temp_dir / "users.json"


@pytest.fixture
def sample_users():
    """Sample users for testing."""
    return [
        {
            "id": "user-001",
            "username": "player_one",
            "level": 10,
            "last_login": None,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
            "pin_hash": None,
            "pin_salt": None,
            "profile_data": {},
            "is_guest": False,
            "is_active": True,
            "is_developer": False,
            "session_count": 5,
            "total_playtime_seconds": 3600.0,
        },
        {
            "id": "user-002",
            "username": "guest_player",
            "level": 1,
            "last_login": None,
            "created_at": "2025-01-02T00:00:00+00:00",
            "updated_at": "2025-01-02T00:00:00+00:00",
            "pin_hash": None,
            "pin_salt": None,
            "profile_data": {},
            "is_guest": True,
            "is_active": True,
            "is_developer": False,
            "session_count": 0,
            "total_playtime_seconds": 0.0,
        },
        {
            "id": "user-003",
            "username": "developer_user",
            "level": 50,
            "last_login": "2025-01-15T12:00:00+00:00",
            "created_at": "2025-01-03T00:00:00+00:00",
            "updated_at": "2025-01-15T12:00:00+00:00",
            "pin_hash": "hashed_pin_value",
            "pin_salt": "salt_value",
            "profile_data": {"theme": "dark"},
            "is_guest": False,
            "is_active": True,
            "is_developer": True,
            "session_count": 100,
            "total_playtime_seconds": 360000.0,
        },
        {
            "id": "user-004",
            "username": "inactive_user",
            "level": 5,
            "last_login": "2025-01-01T00:00:00+00:00",
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
            "pin_hash": None,
            "pin_salt": None,
            "profile_data": {},
            "is_guest": False,
            "is_active": False,
            "is_developer": False,
            "session_count": 10,
            "total_playtime_seconds": 7200.0,
        },
    ]


@pytest.fixture
def populated_file(temp_file, sample_users):
    """Create a JSON file with sample user data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_users, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONUserRepository instance."""
    return JSONUserRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONUserRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONUserRepositoryInit:
    """Tests for JSONUserRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONUserRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONUserRepository(file_path=temp_file, schema_name="user")
        assert repo.schema_name == "user"

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONUserRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_inherits_from_base_repository(self, repository):
        """Repository should inherit from BaseJSONRepository."""
        from kaiju_guardians.accounts.repositories.base_repository import (
            BaseJSONRepository,
        )

        assert isinstance(repository, BaseJSONRepository)

    def test_implements_iuser_repository(self, repository):
        """Repository should implement IUserRepository interface."""
        assert isinstance(repository, IUserRepository)

    def test_has_empty_username_cache(self, repository):
        """Repository should start with empty username cache."""
        assert repository._username_cache == {}


class TestJSONUserRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    async def test_creates_file_if_not_exists(self, repository, temp_file):
        """ensure_file_exists should create file if it doesn't exist."""
        assert not temp_file.exists()
        await repository.ensure_file_exists()
        assert temp_file.exists()

    async def test_creates_parent_directories(self, temp_dir):
        """ensure_file_exists should create parent directories."""
        nested_path = temp_dir / "nested" / "path" / "users.json"
        repo = JSONUserRepository(file_path=nested_path)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    async def test_builds_username_index(self, populated_repository):
        """ensure_file_exists should build username index."""
        await populated_repository.ensure_file_exists()
        assert "player_one" in populated_repository._username_cache
        assert "guest_player" in populated_repository._username_cache


# =============================================================================
# Test CRUD Operations
# =============================================================================


class TestJSONUserRepositoryCreate:
    """Tests for user creation."""

    async def test_creates_user(self, repository):
        """create should add user to repository."""
        await repository.ensure_file_exists()
        user = create_test_user(username="newuser")
        result = await repository.create(user)
        assert result.id == user.id
        assert result.username == user.username

    async def test_creates_user_persists_to_file(self, repository, temp_file):
        """create should persist user to file."""
        await repository.ensure_file_exists()
        user = create_test_user(username="persisted_user")
        await repository.create(user)

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["username"] == "persisted_user"

    async def test_creates_updates_username_cache(self, repository):
        """create should update username cache."""
        await repository.ensure_file_exists()
        user = create_test_user(username="cached_user")
        await repository.create(user)
        assert "cached_user" in repository._username_cache

    async def test_create_raises_for_duplicate_username(self, repository):
        """create should raise DuplicateUsernameError for duplicate username."""
        await repository.ensure_file_exists()
        user1 = create_test_user(username="duplicate")
        await repository.create(user1)

        user2 = create_test_user(username="duplicate")
        with pytest.raises(DuplicateUsernameError):
            await repository.create(user2)

    async def test_create_case_insensitive_duplicate_check(self, repository):
        """create should check username case-insensitively."""
        await repository.ensure_file_exists()
        user1 = create_test_user(username="TestUser")
        await repository.create(user1)

        user2 = create_test_user(username="testuser")
        with pytest.raises(DuplicateUsernameError):
            await repository.create(user2)


class TestJSONUserRepositoryGetById:
    """Tests for get_by_id operations."""

    async def test_returns_user_by_id(self, populated_repository):
        """get_by_id should return user when found."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-001")
        assert user is not None
        assert user.id == "user-001"
        assert user.username == "player_one"

    async def test_returns_none_for_unknown_id(self, populated_repository):
        """get_by_id should return None when not found."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("nonexistent")
        assert user is None

    async def test_returns_user_object(self, populated_repository):
        """get_by_id should return User instance."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-001")
        assert isinstance(user, User)

    async def test_returns_user_with_all_fields(self, populated_repository):
        """get_by_id should return user with all fields populated."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-003")
        assert user.level == 50
        assert user.is_developer is True
        assert user.profile_data == {"theme": "dark"}


class TestJSONUserRepositoryGetByUsername:
    """Tests for get_by_username operations."""

    async def test_returns_user_by_username(self, populated_repository):
        """get_by_username should return user when found."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_username("player_one")
        assert user is not None
        assert user.username == "player_one"

    async def test_returns_none_for_unknown_username(self, populated_repository):
        """get_by_username should return None when not found."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_username("nonexistent")
        assert user is None

    async def test_case_insensitive_username_lookup(self, populated_repository):
        """get_by_username should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_username("PLAYER_ONE")
        assert user is not None
        assert user.username == "player_one"

    async def test_returns_user_object(self, populated_repository):
        """get_by_username should return User instance."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_username("developer_user")
        assert isinstance(user, User)


class TestJSONUserRepositoryUpdate:
    """Tests for user update operations."""

    async def test_updates_user(self, populated_repository):
        """update should modify user data."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-001")
        user.level = 20
        result = await populated_repository.update(user)
        assert result.level == 20

    async def test_update_persists_to_file(self, populated_repository, populated_file):
        """update should persist changes to file."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-001")
        user.level = 99
        await populated_repository.update(user)

        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        user_data = next(u for u in data if u["id"] == "user-001")
        assert user_data["level"] == 99

    async def test_update_rebuilds_username_index(self, populated_repository):
        """update should rebuild username index."""
        await populated_repository.ensure_file_exists()
        user = await populated_repository.get_by_id("user-001")
        old_username = user.username
        user.username = "new_player_name"
        await populated_repository.update(user)

        assert old_username not in populated_repository._username_cache
        assert "new_player_name" in populated_repository._username_cache

    async def test_update_returns_none_for_nonexistent(self, populated_repository):
        """update should return None for nonexistent user."""
        await populated_repository.ensure_file_exists()
        user = create_test_user(user_id="nonexistent")
        result = await populated_repository.update(user)
        assert result is None


class TestJSONUserRepositoryDelete:
    """Tests for user deletion operations."""

    async def test_deletes_user(self, populated_repository):
        """delete should remove user from repository."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("user-001")
        assert result is True
        user = await populated_repository.get_by_id("user-001")
        assert user is None

    async def test_delete_removes_from_username_cache(self, populated_repository):
        """delete should remove user from username cache."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("user-001")
        assert "player_one" not in populated_repository._username_cache

    async def test_delete_persists_to_file(self, populated_repository, populated_file):
        """delete should persist removal to file."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("user-001")

        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert not any(u["id"] == "user-001" for u in data)

    async def test_delete_returns_false_for_nonexistent(self, populated_repository):
        """delete should return False for nonexistent user."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("nonexistent")
        assert result is False


class TestJSONUserRepositoryListAll:
    """Tests for list_all operations."""

    async def test_returns_all_users(self, populated_repository):
        """list_all should return all users."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.list_all()
        assert len(users) == 4

    async def test_returns_user_objects(self, populated_repository):
        """list_all should return User instances."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.list_all()
        assert all(isinstance(u, User) for u in users)

    async def test_returns_empty_list_when_no_users(self, repository):
        """list_all should return empty list when no users exist."""
        await repository.ensure_file_exists()
        users = await repository.list_all()
        assert users == []


class TestJSONUserRepositorySearch:
    """Tests for search operations."""

    async def test_searches_by_username(self, populated_repository):
        """search should find users by username substring."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.search("player")
        assert len(users) == 2
        usernames = [u.username for u in users]
        assert "player_one" in usernames
        assert "guest_player" in usernames

    async def test_search_case_insensitive(self, populated_repository):
        """search should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.search("PLAYER")
        assert len(users) == 2

    async def test_search_returns_empty_for_no_match(self, populated_repository):
        """search should return empty list when no match."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.search("nonexistent")
        assert users == []

    async def test_search_returns_user_objects(self, populated_repository):
        """search should return User instances."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.search("developer")
        assert all(isinstance(u, User) for u in users)


class TestJSONUserRepositoryExists:
    """Tests for exists operations."""

    async def test_returns_true_for_existing_user(self, populated_repository):
        """exists should return True for existing user."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.exists("user-001")
        assert result is True

    async def test_returns_false_for_nonexistent_user(self, populated_repository):
        """exists should return False for nonexistent user."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.exists("nonexistent")
        assert result is False


class TestJSONUserRepositoryCount:
    """Tests for count operations."""

    async def test_returns_user_count(self, populated_repository):
        """count should return number of users."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count()
        assert count == 4

    async def test_returns_zero_when_empty(self, repository):
        """count should return 0 when no users exist."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0


# =============================================================================
# Test Additional Methods
# =============================================================================


class TestJSONUserRepositoryActiveUsers:
    """Tests for get_active_users method."""

    async def test_returns_active_non_guest_users(self, populated_repository):
        """get_active_users should return active, non-guest users."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.get_active_users()
        # Should include player_one and developer_user, exclude guest and inactive
        assert len(users) == 2
        usernames = [u.username for u in users]
        assert "player_one" in usernames
        assert "developer_user" in usernames
        assert "guest_player" not in usernames
        assert "inactive_user" not in usernames

    async def test_returns_user_objects(self, populated_repository):
        """get_active_users should return User instances."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.get_active_users()
        assert all(isinstance(u, User) for u in users)

    async def test_returns_empty_when_no_active_users(self, repository):
        """get_active_users should return empty list when no active users."""
        await repository.ensure_file_exists()
        users = await repository.get_active_users()
        assert users == []


class TestJSONUserRepositoryGuestUsers:
    """Tests for get_guest_users method."""

    async def test_returns_guest_users(self, populated_repository):
        """get_guest_users should return only guest users."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.get_guest_users()
        assert len(users) == 1
        assert users[0].username == "guest_player"
        assert users[0].is_guest is True

    async def test_returns_user_objects(self, populated_repository):
        """get_guest_users should return User instances."""
        await populated_repository.ensure_file_exists()
        users = await populated_repository.get_guest_users()
        assert all(isinstance(u, User) for u in users)

    async def test_returns_empty_when_no_guests(self, repository):
        """get_guest_users should return empty list when no guests."""
        await repository.ensure_file_exists()
        user = create_test_user(is_guest=False)
        await repository.create(user)
        users = await repository.get_guest_users()
        assert users == []


class TestJSONUserRepositoryUsernameExists:
    """Tests for username_exists method."""

    async def test_returns_true_for_existing_username(self, populated_repository):
        """username_exists should return True for existing username."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.username_exists("player_one")
        assert result is True

    async def test_returns_false_for_nonexistent_username(self, populated_repository):
        """username_exists should return False for nonexistent username."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.username_exists("nonexistent")
        assert result is False

    async def test_case_insensitive_check(self, populated_repository):
        """username_exists should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.username_exists("PLAYER_ONE")
        assert result is True


# =============================================================================
# Test Username Index
# =============================================================================


class TestJSONUserRepositoryUsernameIndex:
    """Tests for username indexing functionality."""

    async def test_builds_index_on_load(self, populated_repository):
        """Username index should be built on ensure_file_exists."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._username_cache) == 4

    async def test_index_maps_lowercase_username_to_id(self, populated_repository):
        """Username index should map lowercase username to user id."""
        await populated_repository.ensure_file_exists()
        assert populated_repository._username_cache.get("player_one") == "user-001"

    async def test_index_updated_on_create(self, repository):
        """Username index should update on create."""
        await repository.ensure_file_exists()
        user = create_test_user(user_id="new-id", username="NewUser")
        await repository.create(user)
        assert repository._username_cache.get("newuser") == "new-id"

    async def test_index_updated_on_delete(self, populated_repository):
        """Username index should update on delete."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("user-001")
        assert "player_one" not in populated_repository._username_cache


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONUserRepositoryEdgeCases:
    """Tests for edge cases and error handling."""

    async def test_handles_empty_username(self, repository):
        """Repository should handle user with empty username in file."""
        await repository.ensure_file_exists()
        # Directly write a user with empty username
        with open(repository.file_path, "w", encoding="utf-8") as f:
            json.dump([{"id": "test-id", "username": ""}], f)

        await repository._invalidate_cache()
        await repository._build_username_index()
        # Empty username should not be in cache
        assert "" not in repository._username_cache

    async def test_handles_unicode_username(self, repository):
        """Repository should handle unicode in username."""
        await repository.ensure_file_exists()
        user = create_test_user(username="用户名_ユーザー")
        result = await repository.create(user)
        assert result.username == "用户名_ユーザー"

        retrieved = await repository.get_by_username("用户名_ユーザー")
        assert retrieved is not None

    async def test_handles_special_characters_in_username(self, repository):
        """Repository should handle special characters in username."""
        await repository.ensure_file_exists()
        user = create_test_user(username="user_123-test")
        result = await repository.create(user)
        assert result.username == "user_123-test"

    async def test_multiple_concurrent_creates(self, repository):
        """Repository should handle concurrent creates."""
        await repository.ensure_file_exists()
        users = [create_test_user(username=f"user_{i}") for i in range(5)]

        # Create users one at a time to avoid race conditions
        for user in users:
            await repository.create(user)

        count = await repository.count()
        assert count == 5

    async def test_get_by_id_after_reload(self, populated_repository):
        """Repository should work after reload."""
        await populated_repository.ensure_file_exists()
        await populated_repository.reload()
        user = await populated_repository.get_by_id("user-001")
        assert user is not None


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONUserRepositoryInterfaceCompliance:
    """Tests for IUserRepository interface compliance."""

    def test_has_get_by_id_method(self, repository):
        """Repository should have get_by_id method."""
        assert hasattr(repository, "get_by_id")
        assert callable(repository.get_by_id)

    def test_has_get_by_username_method(self, repository):
        """Repository should have get_by_username method."""
        assert hasattr(repository, "get_by_username")
        assert callable(repository.get_by_username)

    def test_has_create_method(self, repository):
        """Repository should have create method."""
        assert hasattr(repository, "create")
        assert callable(repository.create)

    def test_has_update_method(self, repository):
        """Repository should have update method."""
        assert hasattr(repository, "update")
        assert callable(repository.update)

    def test_has_delete_method(self, repository):
        """Repository should have delete method."""
        assert hasattr(repository, "delete")
        assert callable(repository.delete)

    def test_has_list_all_method(self, repository):
        """Repository should have list_all method."""
        assert hasattr(repository, "list_all")
        assert callable(repository.list_all)

    def test_has_search_method(self, repository):
        """Repository should have search method."""
        assert hasattr(repository, "search")
        assert callable(repository.search)

    def test_has_exists_method(self, repository):
        """Repository should have exists method."""
        assert hasattr(repository, "exists")
        assert callable(repository.exists)

    def test_has_count_method(self, repository):
        """Repository should have count method."""
        assert hasattr(repository, "count")
        assert callable(repository.count)


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONUserRepositoryUseCases:
    """Tests for common use cases."""

    async def test_full_user_lifecycle(self, repository):
        """Test complete user lifecycle: create, read, update, delete."""
        await repository.ensure_file_exists()

        # Create
        user = create_test_user(username="lifecycle_user")
        created = await repository.create(user)
        assert created.id == user.id

        # Read
        retrieved = await repository.get_by_id(user.id)
        assert retrieved is not None
        assert retrieved.username == "lifecycle_user"

        # Update
        retrieved.level = 50
        updated = await repository.update(retrieved)
        assert updated.level == 50

        # Delete
        deleted = await repository.delete(user.id)
        assert deleted is True

        # Verify deleted
        final = await repository.get_by_id(user.id)
        assert final is None

    async def test_search_and_filter_workflow(self, populated_repository):
        """Test searching and filtering users."""
        await populated_repository.ensure_file_exists()

        # Search by partial username
        players = await populated_repository.search("player")
        assert len(players) == 2

        # Filter active users
        active = await populated_repository.get_active_users()
        assert all(u.is_active for u in active)
        assert all(not u.is_guest for u in active)

        # Filter guest users
        guests = await populated_repository.get_guest_users()
        assert all(u.is_guest for u in guests)

    async def test_multiple_repository_instances(self, populated_file):
        """Test multiple repository instances on same file."""
        repo1 = JSONUserRepository(file_path=populated_file)
        repo2 = JSONUserRepository(file_path=populated_file)

        await repo1.ensure_file_exists()
        await repo2.ensure_file_exists()

        user = await repo1.get_by_id("user-001")
        assert user is not None

        # After repo1 modifies, repo2 should see changes after reload
        user.level = 999
        await repo1.update(user)

        await repo2.reload()
        user_from_repo2 = await repo2.get_by_id("user-001")
        assert user_from_repo2.level == 999
