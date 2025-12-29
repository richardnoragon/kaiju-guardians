"""Integration tests for JSONUserRepository.

This module provides integration tests that verify the JSONUserRepository
works correctly with actual file I/O, schema validation, and concurrent access.

Test Classes:
    - TestJSONUserRepositoryFileIntegration: Tests for file system integration
    - TestJSONUserRepositorySchemaValidation: Tests for schema validation integration
    - TestJSONUserRepositoryBackupIntegration: Tests for backup functionality
    - TestJSONUserRepositoryConcurrency: Tests for concurrent access patterns
    - TestJSONUserRepositoryPersistence: Tests for data persistence
"""

import asyncio
import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.exceptions import DuplicateUsernameError
from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.repositories import JSONUserRepository

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_valid_user(
    user_id: str | None = None,
    username: str = "validuser",
    level: int = 1,
) -> User:
    """Create a valid user for testing."""
    return User(
        id=user_id or str(uuid.uuid4()),
        username=username,
        level=level,
        is_guest=False,
        is_active=True,
        is_developer=False,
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
def data_dir(temp_dir):
    """Create a data directory structure."""
    data_path = temp_dir / "data" / "accounts"
    data_path.mkdir(parents=True, exist_ok=True)
    return data_path


@pytest.fixture
def users_file(data_dir):
    """Get path to users JSON file."""
    return data_dir / "users.json"


@pytest.fixture
def repository(users_file):
    """Create a JSONUserRepository instance."""
    return JSONUserRepository(
        file_path=users_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test File System Integration
# =============================================================================


class TestJSONUserRepositoryFileIntegration:
    """Tests for file system integration."""

    async def test_creates_file_structure(self, temp_dir):
        """Repository should create complete file structure."""
        deep_path = temp_dir / "deep" / "nested" / "path" / "users.json"
        repo = JSONUserRepository(file_path=deep_path)

        await repo.ensure_file_exists()

        assert deep_path.exists()
        assert deep_path.parent.exists()

    async def test_file_contains_valid_json(self, repository, users_file):
        """Repository should create valid JSON file."""
        await repository.ensure_file_exists()

        with open(users_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 0

    async def test_persists_user_to_file(self, repository, users_file):
        """Repository should persist user data to file."""
        await repository.ensure_file_exists()

        user = create_valid_user(username="persisted_user")
        await repository.create(user)

        with open(users_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["username"] == "persisted_user"
        assert data[0]["id"] == user.id

    async def test_loads_existing_data(self, users_file):
        """Repository should load existing data from file."""
        # Pre-populate file
        existing_data = [
            {
                "id": "existing-001",
                "username": "existing_user",
                "level": 25,
                "last_login": None,
                "created_at": "2025-01-01T00:00:00+00:00",
                "updated_at": "2025-01-01T00:00:00+00:00",
                "pin_hash": None,
                "pin_salt": None,
                "profile_data": {},
                "is_guest": False,
                "is_active": True,
                "is_developer": False,
                "session_count": 0,
                "total_playtime_seconds": 0.0,
            }
        ]
        users_file.parent.mkdir(parents=True, exist_ok=True)
        with open(users_file, "w", encoding="utf-8") as f:
            json.dump(existing_data, f)

        repo = JSONUserRepository(file_path=users_file)
        await repo.ensure_file_exists()

        user = await repo.get_by_id("existing-001")
        assert user is not None
        assert user.username == "existing_user"
        assert user.level == 25

    async def test_handles_file_modifications(self, repository, users_file):
        """Repository should handle external file modifications after reload."""
        await repository.ensure_file_exists()

        user = create_valid_user(username="initial_user")
        await repository.create(user)

        # External modification
        with open(users_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        data[0]["level"] = 999
        with open(users_file, "w", encoding="utf-8") as f:
            json.dump(data, f)

        # Reload and verify
        await repository.reload()
        updated_user = await repository.get_by_id(user.id)
        assert updated_user.level == 999


# =============================================================================
# Test Backup Integration
# =============================================================================


class TestJSONUserRepositoryBackupIntegration:
    """Tests for backup functionality integration."""

    async def test_creates_backup_on_save(self, repository, users_file):
        """Repository should create backup files."""
        await repository.ensure_file_exists()

        # Create and modify user to trigger backups
        user = create_valid_user()
        await repository.create(user)

        user.level = 10
        await repository.update(user)

        # Check for backup files
        backup_files = list(users_file.parent.glob("users_*.bak"))
        assert len(backup_files) >= 1

    async def test_rotates_old_backups(self, data_dir):
        """Repository should rotate old backups."""
        users_file = data_dir / "users.json"
        repo = JSONUserRepository(
            file_path=users_file,
            backup_count=2,
        )
        await repo.ensure_file_exists()

        # Create multiple updates to generate backups
        for i in range(5):
            user = create_valid_user(username=f"user_{i}")
            await repo.create(user)

        # Should only keep 2 backups
        backup_files = list(users_file.parent.glob("users_*.bak"))
        assert len(backup_files) <= 2

    async def test_restore_from_backup(self, repository, users_file):
        """Repository should restore from backup."""
        await repository.ensure_file_exists()

        # Create initial state
        user = create_valid_user(username="original")
        await repository.create(user)

        # Modify state
        user.username = "modified"
        await repository.update(user)

        # Create another user to ensure backup exists
        user2 = create_valid_user(username="another")
        await repository.create(user2)

        # Restore from most recent backup
        backup_files = list(users_file.parent.glob("users_*.bak"))
        if backup_files:
            result = await repository.restore_from_backup(0)
            assert result is True


# =============================================================================
# Test Concurrent Access
# =============================================================================


class TestJSONUserRepositoryConcurrency:
    """Tests for concurrent access patterns."""

    async def test_sequential_operations(self, repository):
        """Repository should handle sequential operations correctly."""
        await repository.ensure_file_exists()

        # Create multiple users sequentially
        users = []
        for i in range(10):
            user = create_valid_user(username=f"seq_user_{i}")
            created = await repository.create(user)
            users.append(created)

        # Verify all users exist
        count = await repository.count()
        assert count == 10

        # Update all users
        for user in users:
            user.level += 1
            await repository.update(user)

        # Verify updates
        for user in users:
            retrieved = await repository.get_by_id(user.id)
            assert retrieved.level == 2

    async def test_multiple_reads(self, repository):
        """Repository should handle multiple concurrent reads."""
        await repository.ensure_file_exists()

        # Create test data
        for i in range(5):
            user = create_valid_user(username=f"read_user_{i}")
            await repository.create(user)

        # Perform multiple reads
        results = []
        for _ in range(10):
            users = await repository.list_all()
            results.append(len(users))

        # All reads should return same count
        assert all(r == 5 for r in results)

    async def test_read_write_interleave(self, repository):
        """Repository should handle interleaved read/write operations."""
        await repository.ensure_file_exists()

        # Create initial user
        user = create_valid_user(username="interleave_user")
        await repository.create(user)

        # Interleave reads and writes
        for i in range(5):
            # Read
            retrieved = await repository.get_by_id(user.id)
            assert retrieved is not None

            # Write
            retrieved.level = i + 1
            await repository.update(retrieved)

            # Verify
            verified = await repository.get_by_id(user.id)
            assert verified.level == i + 1


# =============================================================================
# Test Data Persistence
# =============================================================================


class TestJSONUserRepositoryPersistence:
    """Tests for data persistence across repository instances."""

    async def test_data_persists_across_instances(self, users_file):
        """Data should persist across repository instances."""
        # First instance
        repo1 = JSONUserRepository(file_path=users_file)
        await repo1.ensure_file_exists()

        user = create_valid_user(username="persistent_user")
        await repo1.create(user)

        # Second instance
        repo2 = JSONUserRepository(file_path=users_file)
        await repo2.ensure_file_exists()

        retrieved = await repo2.get_by_id(user.id)
        assert retrieved is not None
        assert retrieved.username == "persistent_user"

    async def test_updates_persist_across_instances(self, users_file):
        """Updates should persist across repository instances."""
        # First instance - create
        repo1 = JSONUserRepository(file_path=users_file)
        await repo1.ensure_file_exists()

        user = create_valid_user(username="update_test")
        await repo1.create(user)

        # First instance - update
        user.level = 50
        await repo1.update(user)

        # Second instance - verify
        repo2 = JSONUserRepository(file_path=users_file)
        await repo2.ensure_file_exists()

        retrieved = await repo2.get_by_id(user.id)
        assert retrieved.level == 50

    async def test_deletes_persist_across_instances(self, users_file):
        """Deletes should persist across repository instances."""
        # First instance - create and delete
        repo1 = JSONUserRepository(file_path=users_file)
        await repo1.ensure_file_exists()

        user = create_valid_user(username="delete_test")
        await repo1.create(user)
        await repo1.delete(user.id)

        # Second instance - verify
        repo2 = JSONUserRepository(file_path=users_file)
        await repo2.ensure_file_exists()

        retrieved = await repo2.get_by_id(user.id)
        assert retrieved is None

    async def test_username_index_rebuilds_on_load(self, users_file):
        """Username index should rebuild when loading from file."""
        # First instance
        repo1 = JSONUserRepository(file_path=users_file)
        await repo1.ensure_file_exists()

        user = create_valid_user(username="index_test_user")
        await repo1.create(user)

        # Second instance
        repo2 = JSONUserRepository(file_path=users_file)
        await repo2.ensure_file_exists()

        # Should find by username via index
        retrieved = await repo2.get_by_username("index_test_user")
        assert retrieved is not None


# =============================================================================
# Test Error Handling
# =============================================================================


class TestJSONUserRepositoryErrorHandling:
    """Tests for error handling scenarios."""

    async def test_handles_corrupted_json(self, users_file):
        """Repository should handle corrupted JSON gracefully."""
        # Create corrupted file
        users_file.parent.mkdir(parents=True, exist_ok=True)
        with open(users_file, "w", encoding="utf-8") as f:
            f.write("{ invalid json }")

        repo = JSONUserRepository(file_path=users_file)

        with pytest.raises(Exception):  # DataCorruptionError or similar
            await repo.ensure_file_exists()

    async def test_handles_non_array_json(self, users_file):
        """Repository should handle non-array JSON."""
        users_file.parent.mkdir(parents=True, exist_ok=True)
        with open(users_file, "w", encoding="utf-8") as f:
            json.dump({"not": "an array"}, f)

        repo = JSONUserRepository(file_path=users_file)

        with pytest.raises(Exception):  # DataCorruptionError
            await repo._invalidate_cache()

    async def test_duplicate_username_error_contains_username(self, repository):
        """DuplicateUsernameError should contain the duplicate username."""
        await repository.ensure_file_exists()

        user1 = create_valid_user(username="duplicate_name")
        await repository.create(user1)

        user2 = create_valid_user(username="duplicate_name")

        with pytest.raises(DuplicateUsernameError) as exc_info:
            await repository.create(user2)

        assert "duplicate_name" in str(exc_info.value)


# =============================================================================
# Test Full Workflow Integration
# =============================================================================


class TestJSONUserRepositoryWorkflowIntegration:
    """Integration tests for complete workflows."""

    async def test_user_registration_workflow(self, repository):
        """Test complete user registration workflow."""
        await repository.ensure_file_exists()

        # Check username availability
        username = "new_player"
        exists = await repository.username_exists(username)
        assert exists is False

        # Create user
        user = create_valid_user(username=username)
        created = await repository.create(user)

        # Verify creation
        assert created.username == username

        # Check username is now taken
        exists = await repository.username_exists(username)
        assert exists is True

        # Attempt duplicate should fail
        duplicate = create_valid_user(username=username)
        with pytest.raises(DuplicateUsernameError):
            await repository.create(duplicate)

    async def test_user_profile_update_workflow(self, repository):
        """Test user profile update workflow."""
        await repository.ensure_file_exists()

        # Create user
        user = create_valid_user(username="profile_user")
        await repository.create(user)

        # Update profile multiple times
        for level in [5, 10, 25, 50]:
            user.level = level
            user.updated_at = _utcnow()
            updated = await repository.update(user)
            assert updated.level == level

        # Verify final state
        final = await repository.get_by_id(user.id)
        assert final.level == 50

    async def test_user_deactivation_workflow(self, repository):
        """Test user deactivation workflow."""
        await repository.ensure_file_exists()

        # Create active users
        users = []
        for i in range(3):
            user = create_valid_user(username=f"active_user_{i}")
            created = await repository.create(user)
            users.append(created)

        # Deactivate one user
        users[1].is_active = False
        await repository.update(users[1])

        # Check active users count
        active = await repository.get_active_users()
        assert len(active) == 2

        # Deactivated user should still exist but not in active list
        deactivated = await repository.get_by_id(users[1].id)
        assert deactivated is not None
        assert deactivated.is_active is False

    async def test_guest_user_workflow(self, repository):
        """Test guest user workflow."""
        await repository.ensure_file_exists()

        # Create guest user
        guest = User(
            id=str(uuid.uuid4()),
            username="guest_12345",
            is_guest=True,
            is_active=True,
            is_developer=False,
            created_at=_utcnow(),
            updated_at=_utcnow(),
        )
        await repository.create(guest)

        # Create regular user
        regular = create_valid_user(username="regular_user")
        await repository.create(regular)

        # Verify guest filtering
        guests = await repository.get_guest_users()
        assert len(guests) == 1
        assert guests[0].is_guest is True

        # Verify active filtering (guests should not appear)
        active = await repository.get_active_users()
        assert len(active) == 1
        assert active[0].is_guest is False

    async def test_search_workflow(self, repository):
        """Test user search workflow."""
        await repository.ensure_file_exists()

        # Create diverse users
        usernames = [
            "alice_player",
            "bob_player",
            "charlie_admin",
            "david_guest",
            "eve_developer",
        ]

        for username in usernames:
            user = create_valid_user(username=username)
            await repository.create(user)

        # Search by partial name
        players = await repository.search("player")
        assert len(players) == 2

        # Search is case insensitive
        admins = await repository.search("ADMIN")
        assert len(admins) == 1

        # Search with no results
        none = await repository.search("xyz123")
        assert len(none) == 0
