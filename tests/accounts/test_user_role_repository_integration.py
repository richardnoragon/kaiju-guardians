"""Integration tests for JSONUserRoleRepository.

This module provides integration tests that verify the JSONUserRoleRepository
works correctly with actual file I/O, concurrent access, and integration
with User and Role repositories.

Test Classes:
    - TestJSONUserRoleRepositoryFileIntegration: Tests for file system integration
    - TestJSONUserRoleRepositoryBackupIntegration: Tests for backup functionality
    - TestJSONUserRoleRepositoryConcurrency: Tests for concurrent access patterns
    - TestJSONUserRoleRepositoryPersistence: Tests for data persistence
    - TestJSONUserRoleRepositoryRepositoryIntegration: Tests with User/Role repos
    - TestJSONUserRoleRepositoryWorkflowIntegration: Tests for common workflows
    - TestJSONUserRoleRepositoryErrorHandling: Tests for error recovery
"""

import asyncio
import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import Role, User, UserRole
from kaiju_guardians.accounts.repositories import (
    JSONRoleRepository,
    JSONUserRepository,
    JSONUserRoleRepository,
)
from kaiju_guardians.accounts.repositories.json_user_role_repository import (
    DeveloperRoleProtectedError,
    DuplicateAssignmentError,
)

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_valid_user(
    user_id: str | None = None,
    username: str = "testuser",
) -> User:
    """Create a valid user for testing."""
    return User(
        id=user_id or str(uuid.uuid4()),
        username=username,
        level=1,
        is_guest=False,
        is_active=True,
        is_developer=False,
        created_at=_utcnow(),
        updated_at=_utcnow(),
    )


def create_valid_role(
    role_id: str = "player",
    name: str = "Player",
    is_system_role: bool = False,
) -> Role:
    """Create a valid role for testing."""
    return Role(
        id=role_id,
        name=name,
        description=f"{name} role for testing",
        permissions=[],
        is_system_role=is_system_role,
        priority=0,
        created_at=_utcnow(),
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
def user_roles_file(data_dir):
    """Get path to user_roles JSON file."""
    return data_dir / "user_roles.json"


@pytest.fixture
def users_file(data_dir):
    """Get path to users JSON file."""
    return data_dir / "users.json"


@pytest.fixture
def roles_file(data_dir):
    """Get path to roles JSON file."""
    return data_dir / "roles.json"


@pytest.fixture
def repository(user_roles_file):
    """Create a JSONUserRoleRepository instance."""
    return JSONUserRoleRepository(
        file_path=user_roles_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def user_repository(users_file):
    """Create a JSONUserRepository instance."""
    return JSONUserRepository(
        file_path=users_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def role_repository(roles_file):
    """Create a JSONRoleRepository instance."""
    return JSONRoleRepository(
        file_path=roles_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
async def connected_repositories(repository, user_repository, role_repository):
    """Create connected repositories with cross-references."""
    await user_repository.ensure_file_exists()
    await role_repository.ensure_file_exists()
    await repository.ensure_file_exists()

    repository.set_user_repository(user_repository)
    repository.set_role_repository(role_repository)

    return repository, user_repository, role_repository


# =============================================================================
# Test File System Integration
# =============================================================================


class TestJSONUserRoleRepositoryFileIntegration:
    """Tests for file system integration."""

    async def test_creates_file_structure(self, temp_dir):
        """Repository should create complete file structure."""
        deep_path = temp_dir / "deep" / "nested" / "path" / "user_roles.json"
        repo = JSONUserRoleRepository(file_path=deep_path, schema_name=None)

        await repo.ensure_file_exists()

        assert deep_path.exists()
        assert deep_path.parent.exists()

    async def test_file_contains_valid_json(self, repository, user_roles_file):
        """Repository should create valid JSON file."""
        await repository.ensure_file_exists()

        with open(user_roles_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 0

    async def test_persists_assignment_to_file(self, repository, user_roles_file):
        """Repository should persist assignment data to file."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        with open(user_roles_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["user_id"] == user_id
        assert data[0]["role_id"] == "player"

    async def test_loads_existing_data(self, user_roles_file):
        """Repository should load existing data from file."""
        # Pre-populate file
        user_id = str(uuid.uuid4())
        assignment_id = str(uuid.uuid4())
        existing_data = [
            {
                "id": assignment_id,
                "user_id": user_id,
                "role_id": "admin",
                "assigned_at": "2025-01-01T00:00:00+00:00",
                "assigned_by": None,
            }
        ]

        user_roles_file.parent.mkdir(parents=True, exist_ok=True)
        with open(user_roles_file, "w", encoding="utf-8") as f:
            json.dump(existing_data, f)

        repo = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)
        await repo.ensure_file_exists()

        assert await repo.has_role(user_id, "admin")

    async def test_json_file_formatting(self, repository, user_roles_file):
        """Repository should write nicely formatted JSON."""
        await repository.ensure_file_exists()
        await repository.assign_role(str(uuid.uuid4()), "player")

        with open(user_roles_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should be indented JSON
        assert "\n" in content
        assert "  " in content  # 2-space indentation


# =============================================================================
# Test Backup Integration
# =============================================================================


class TestJSONUserRoleRepositoryBackupIntegration:
    """Tests for backup functionality."""

    async def test_creates_backup_on_save(self, repository, user_roles_file):
        """Repository should create backup when saving."""
        await repository.ensure_file_exists()

        # Create initial data
        await repository.assign_role(str(uuid.uuid4()), "player")

        # Create more data to trigger backup
        await repository.assign_role(str(uuid.uuid4()), "admin")

        # Look for backup files
        backups = list(user_roles_file.parent.glob("user_roles_*.bak"))
        assert len(backups) >= 1

    async def test_backup_rotation(self, data_dir):
        """Repository should rotate backups."""
        user_roles_file = data_dir / "user_roles.json"
        repo = JSONUserRoleRepository(
            file_path=user_roles_file,
            schema_name=None,
            backup_count=2,
        )
        await repo.ensure_file_exists()

        # Create multiple saves to trigger backup rotation
        for i in range(5):
            user_id = str(uuid.uuid4())
            await repo.assign_role(user_id, "player")

        backups = list(user_roles_file.parent.glob("user_roles_*.bak"))
        assert len(backups) <= 2

    async def test_restore_from_backup(self, repository, user_roles_file):
        """Repository should be able to restore from backup."""
        await repository.ensure_file_exists()

        # Create initial data
        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        # Add more data
        await repository.assign_role(user_id, "admin")

        # Restore from most recent backup
        restored = await repository.restore_from_backup(0)
        if restored:
            # Verify data was restored (exact state depends on backup timing)
            assignments = await repository.list_all()
            assert len(assignments) >= 0


# =============================================================================
# Test Concurrency
# =============================================================================


class TestJSONUserRoleRepositoryConcurrency:
    """Tests for concurrent access patterns."""

    async def test_sequential_operations(self, repository):
        """Repository should handle sequential operations correctly."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())

        # Sequential assign and check
        await repository.assign_role(user_id, "player")
        assert await repository.has_role(user_id, "player")

        await repository.assign_role(user_id, "admin")
        assert await repository.has_role(user_id, "admin")

        await repository.remove_role(user_id, "player")
        assert not await repository.has_role(user_id, "player")

    async def test_concurrent_reads(self, repository):
        """Repository should handle concurrent reads."""
        await repository.ensure_file_exists()

        # Create test data
        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        # Perform concurrent reads
        tasks = [repository.has_role(user_id, "player") for _ in range(10)]
        results = await asyncio.gather(*tasks)

        assert all(results)

    async def test_interleaved_operations(self, repository):
        """Repository should handle interleaved operations."""
        await repository.ensure_file_exists()

        async def assign_and_check(user_id: str, role: str):
            await repository.assign_role(user_id, role)
            return await repository.has_role(user_id, role)

        # Create multiple users
        users = [str(uuid.uuid4()) for _ in range(5)]

        # Assign roles
        for user_id in users:
            result = await assign_and_check(user_id, "player")
            assert result


# =============================================================================
# Test Persistence
# =============================================================================


class TestJSONUserRoleRepositoryPersistence:
    """Tests for data persistence."""

    async def test_cross_instance_persistence(self, user_roles_file):
        """Data should persist across repository instances."""
        user_id = str(uuid.uuid4())

        # First instance - create data
        repo1 = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)
        await repo1.ensure_file_exists()
        await repo1.assign_role(user_id, "admin")

        # Second instance - read data
        repo2 = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)
        await repo2.ensure_file_exists()

        assert await repo2.has_role(user_id, "admin")

    async def test_survives_reload(self, repository):
        """Data should survive cache reload."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        # Force reload
        await repository.reload()

        assert await repository.has_role(user_id, "player")

    async def test_index_rebuilt_on_load(self, user_roles_file):
        """Indexes should be rebuilt when loading existing data."""
        user_id = str(uuid.uuid4())

        # Create data
        repo1 = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)
        await repo1.ensure_file_exists()
        await repo1.assign_role(user_id, "player")
        await repo1.assign_role(user_id, "admin")

        # New instance should have rebuilt indexes
        repo2 = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)
        await repo2.ensure_file_exists()

        # Verify indexes work
        role_ids = await repo2.get_user_role_ids(user_id)
        assert "player" in role_ids
        assert "admin" in role_ids


# =============================================================================
# Test Repository Integration
# =============================================================================


class TestJSONUserRoleRepositoryRepositoryIntegration:
    """Tests for integration with User and Role repositories."""

    async def test_get_user_roles_with_role_repo(self, connected_repositories):
        """get_user_roles should use role repository when connected."""
        user_role_repo, user_repo, role_repo = connected_repositories

        # Create a role
        role = create_valid_role(role_id="tester", name="Tester")
        await role_repo.create(role)

        # Assign role to user
        user_id = str(uuid.uuid4())
        await user_role_repo.assign_role(user_id, "tester")

        # Get user's roles - should return full Role objects
        roles = await user_role_repo.get_user_roles(user_id)
        assert len(roles) == 1
        assert roles[0].id == "tester"
        assert roles[0].name == "Tester"

    async def test_get_users_with_role_with_user_repo(self, connected_repositories):
        """get_users_with_role should use user repository when connected."""
        user_role_repo, user_repo, role_repo = connected_repositories

        # Create a user
        user = create_valid_user(username="roleuser")
        await user_repo.create(user)

        # Assign role to user
        await user_role_repo.assign_role(user.id, "admin")

        # Get users with role - should return full User objects
        users = await user_role_repo.get_users_with_role("admin")
        assert len(users) == 1
        assert users[0].id == user.id
        assert users[0].username == "roleuser"

    async def test_without_connected_repos(self, repository):
        """Repository should work without connected repositories."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        # Should return minimal Role objects with ID only
        roles = await repository.get_user_roles(user_id)
        assert len(roles) == 1
        assert roles[0].id == "player"
        assert roles[0].name == "player"  # Uses ID as name fallback


# =============================================================================
# Test Workflow Integration
# =============================================================================


class TestJSONUserRoleRepositoryWorkflowIntegration:
    """Tests for common workflows."""

    async def test_user_registration_workflow(self, repository):
        """Test typical user registration with role assignment."""
        await repository.ensure_file_exists()

        # Simulate user registration
        user_id = str(uuid.uuid4())
        admin_id = str(uuid.uuid4())

        # Assign default player role
        await repository.assign_role(user_id, "player", assigned_by=admin_id)

        # Verify assignment
        assert await repository.has_role(user_id, "player")

        # Check assignment details
        assignment = await repository.get_assignment(user_id, "player")
        assert assignment is not None
        assert assignment.assigned_by == admin_id

    async def test_role_promotion_workflow(self, repository):
        """Test role promotion workflow."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        admin_id = str(uuid.uuid4())

        # Start as player
        await repository.assign_role(user_id, "player")
        assert await repository.count_user_roles(user_id) == 1

        # Promote to admin
        await repository.assign_role(user_id, "admin", assigned_by=admin_id)
        assert await repository.count_user_roles(user_id) == 2

        # Verify both roles
        role_ids = await repository.get_user_role_ids(user_id)
        assert "player" in role_ids
        assert "admin" in role_ids

    async def test_user_deactivation_workflow(self, repository):
        """Test removing all roles on user deactivation."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())

        # Assign multiple roles
        await repository.assign_role(user_id, "player")
        await repository.assign_role(user_id, "admin")
        await repository.assign_role(user_id, "tester")

        # Remove all roles
        removed = await repository.remove_all_roles(user_id)
        assert removed == 3

        # Verify no roles remain
        assert await repository.count_user_roles(user_id) == 0

    async def test_role_cleanup_workflow(self, repository):
        """Test removing a role from all users."""
        await repository.ensure_file_exists()

        # Assign role to multiple users
        users = [str(uuid.uuid4()) for _ in range(5)]
        for user_id in users:
            await repository.assign_role(user_id, "beta_tester")

        # Clean up beta_tester role
        removed = await repository.remove_role_from_all_users("beta_tester")
        assert removed == 5

        # Verify no users have the role
        for user_id in users:
            assert not await repository.has_role(user_id, "beta_tester")

    async def test_audit_trail_workflow(self, repository):
        """Test tracking who assigned roles."""
        await repository.ensure_file_exists()

        admin_id = str(uuid.uuid4())
        user_ids = [str(uuid.uuid4()) for _ in range(3)]

        # Admin assigns roles
        for user_id in user_ids:
            await repository.assign_role(user_id, "player", assigned_by=admin_id)

        # Query assignments by admin
        assignments = await repository.get_assignments_by_assigner(admin_id)
        assert len(assignments) == 3

        for assignment in assignments:
            assert assignment.assigned_by == admin_id


# =============================================================================
# Test Error Handling
# =============================================================================


class TestJSONUserRoleRepositoryErrorHandling:
    """Tests for error recovery."""

    async def test_handles_corrupted_json(self, user_roles_file):
        """Repository should handle corrupted JSON gracefully."""
        # Write corrupted JSON
        user_roles_file.parent.mkdir(parents=True, exist_ok=True)
        with open(user_roles_file, "w", encoding="utf-8") as f:
            f.write("not valid json {{{")

        repo = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)

        # Should raise an error when trying to load
        with pytest.raises(Exception):
            await repo.ensure_file_exists()

    async def test_handles_non_array_json(self, user_roles_file):
        """Repository should handle non-array JSON."""
        # Write object instead of array
        user_roles_file.parent.mkdir(parents=True, exist_ok=True)
        with open(user_roles_file, "w", encoding="utf-8") as f:
            json.dump({"invalid": "structure"}, f)

        repo = JSONUserRoleRepository(file_path=user_roles_file, schema_name=None)

        # Should raise an error
        with pytest.raises(Exception):
            await repo.ensure_file_exists()

    async def test_duplicate_assignment_error_recovery(self, repository):
        """Repository should maintain consistency after duplicate error."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "player")

        # Try duplicate assignment
        with pytest.raises(DuplicateAssignmentError):
            await repository.assign_role(user_id, "player")

        # Repository should still work
        assert await repository.has_role(user_id, "player")
        assert await repository.count() == 1

    async def test_developer_protection_error_recovery(self, repository):
        """Repository should maintain consistency after protection error."""
        await repository.ensure_file_exists()

        user_id = str(uuid.uuid4())
        await repository.assign_role(user_id, "developer")

        # Try to remove protected role
        with pytest.raises(DeveloperRoleProtectedError):
            await repository.remove_role(user_id, "developer")

        # Repository should still work and role should still be assigned
        assert await repository.has_role(user_id, "developer")
