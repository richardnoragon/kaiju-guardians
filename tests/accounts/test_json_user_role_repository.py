"""Unit tests for JSONUserRoleRepository.

This module provides comprehensive tests for the JSONUserRoleRepository class
including CRUD operations, duplicate prevention, developer role protection,
index management, search functionality, and error handling.

Test Classes:
    - TestJSONUserRoleRepositoryInit: Tests for repository initialization
    - TestJSONUserRoleRepositoryEnsureFileExists: Tests for file creation
    - TestJSONUserRoleRepositoryAssignRole: Tests for role assignment
    - TestJSONUserRoleRepositoryRemoveRole: Tests for role removal
    - TestJSONUserRoleRepositoryGetUserRoles: Tests for getting user's roles
    - TestJSONUserRoleRepositoryGetUsersWithRole: Tests for getting users with role
    - TestJSONUserRoleRepositoryListAll: Tests for list_all operations
    - TestJSONUserRoleRepositoryHasRole: Tests for has_role checks
    - TestJSONUserRoleRepositoryCount: Tests for count operations
    - TestJSONUserRoleRepositoryIndexes: Tests for index management
    - TestJSONUserRoleRepositoryDeveloperProtection: Tests for developer role protection
    - TestJSONUserRoleRepositoryBulkOperations: Tests for bulk operations
    - TestJSONUserRoleRepositorySearch: Tests for search operations
    - TestJSONUserRoleRepositoryEdgeCases: Tests for edge cases
    - TestJSONUserRoleRepositoryInterfaceCompliance: Tests for interface compliance
    - TestJSONUserRoleRepositoryUseCases: Tests for common use cases
"""

import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import Role, User, UserRole
from kaiju_guardians.accounts.repositories import IUserRoleRepository
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
)
from kaiju_guardians.accounts.repositories.json_user_role_repository import (
    DeveloperRoleProtectedError,
    DuplicateAssignmentError,
    JSONUserRoleRepository,
    RoleAssignmentNotFoundError,
    _utcnow,
)

# =============================================================================
# Helper Functions
# =============================================================================


def create_test_assignment(
    assignment_id: str | None = None,
    user_id: str | None = None,
    role_id: str = "player",
    assigned_by: str | None = None,
) -> dict[str, Any]:
    """Create a test assignment dict with default values."""
    return {
        "id": assignment_id or str(uuid.uuid4()),
        "user_id": user_id or str(uuid.uuid4()),
        "role_id": role_id,
        "assigned_at": _utcnow().isoformat(),
        "assigned_by": assigned_by,
    }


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
    return temp_dir / "user_roles.json"


@pytest.fixture
def sample_user_id():
    """Generate a sample user ID."""
    return str(uuid.uuid4())


@pytest.fixture
def sample_role_ids():
    """Sample role IDs for testing."""
    return ["player", "admin", "developer", "tester"]


@pytest.fixture
def sample_assignments(sample_user_id, sample_role_ids):
    """Sample assignments for testing."""
    user1 = sample_user_id
    user2 = str(uuid.uuid4())
    user3 = str(uuid.uuid4())

    return [
        create_test_assignment(user_id=user1, role_id="player"),
        create_test_assignment(user_id=user1, role_id="admin"),
        create_test_assignment(user_id=user2, role_id="player"),
        create_test_assignment(user_id=user2, role_id="developer"),
        create_test_assignment(user_id=user3, role_id="tester"),
    ]


@pytest.fixture
def populated_file(temp_file, sample_assignments):
    """Create a JSON file with sample assignment data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_assignments, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONUserRoleRepository instance."""
    return JSONUserRoleRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONUserRoleRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for _utcnow helper function."""

    def test_returns_datetime(self):
        """_utcnow should return a datetime."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_is_timezone_aware(self):
        """_utcnow should return timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_is_utc(self):
        """_utcnow should return UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONUserRoleRepositoryInit:
    """Tests for JSONUserRoleRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONUserRoleRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONUserRoleRepository(file_path=temp_file, schema_name="user_role")
        assert repo.schema_name == "user_role"

    def test_creates_with_default_schema_name(self, temp_file):
        """Repository should default schema_name to 'user_role'."""
        repo = JSONUserRoleRepository(file_path=temp_file)
        assert repo.schema_name == "user_role"

    def test_creates_with_none_schema(self, temp_file):
        """Repository should accept None for schema_name."""
        repo = JSONUserRoleRepository(file_path=temp_file, schema_name=None)
        assert repo.schema_name is None

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONUserRoleRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_inherits_from_interface(self, temp_file):
        """Repository should implement IUserRoleRepository."""
        repo = JSONUserRoleRepository(file_path=temp_file)
        assert isinstance(repo, IUserRoleRepository)

    def test_inherits_from_base_repository(self, temp_file):
        """Repository should inherit from BaseJSONRepository."""
        repo = JSONUserRoleRepository(file_path=temp_file)
        assert isinstance(repo, BaseJSONRepository)

    def test_initializes_empty_indexes(self, temp_file):
        """Repository should initialize with empty indexes."""
        repo = JSONUserRoleRepository(file_path=temp_file)
        assert repo._user_index == {}
        assert repo._role_index == {}
        assert repo._assignment_index == {}

    def test_accepts_repository_references(self, temp_file):
        """Repository should accept user and role repository references."""
        repo = JSONUserRoleRepository(
            file_path=temp_file,
            user_repository=None,
            role_repository=None,
        )
        assert repo._user_repository is None
        assert repo._role_repository is None


# =============================================================================
# Test ensure_file_exists
# =============================================================================


class TestJSONUserRoleRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    async def test_creates_file(self, repository):
        """ensure_file_exists should create file if it doesn't exist."""
        await repository.ensure_file_exists()
        assert repository.file_path.exists()

    async def test_creates_parent_directories(self, temp_dir):
        """ensure_file_exists should create parent directories."""
        nested_path = temp_dir / "nested" / "dirs" / "user_roles.json"
        repo = JSONUserRoleRepository(file_path=nested_path, schema_name=None)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    async def test_builds_indexes(self, populated_repository):
        """ensure_file_exists should build indexes."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._user_index) > 0
        assert len(populated_repository._role_index) > 0
        assert len(populated_repository._assignment_index) > 0


# =============================================================================
# Test assign_role
# =============================================================================


class TestJSONUserRoleRepositoryAssignRole:
    """Tests for assign_role method."""

    async def test_assigns_role(self, repository, sample_user_id):
        """assign_role should create assignment."""
        await repository.ensure_file_exists()
        result = await repository.assign_role(sample_user_id, "player")
        assert isinstance(result, UserRole)
        assert result.user_id == sample_user_id
        assert result.role_id == "player"

    async def test_generates_uuid(self, repository, sample_user_id):
        """assign_role should generate UUID for assignment."""
        await repository.ensure_file_exists()
        result = await repository.assign_role(sample_user_id, "player")
        assert len(result.id) == 36

    async def test_sets_assigned_at(self, repository, sample_user_id):
        """assign_role should set assigned_at timestamp."""
        await repository.ensure_file_exists()
        result = await repository.assign_role(sample_user_id, "player")
        assert result.assigned_at is not None

    async def test_sets_assigned_by(self, repository, sample_user_id):
        """assign_role should set assigned_by if provided."""
        await repository.ensure_file_exists()
        assigner_id = str(uuid.uuid4())
        result = await repository.assign_role(
            sample_user_id, "admin", assigned_by=assigner_id
        )
        assert result.assigned_by == assigner_id

    async def test_persists_assignment(self, repository, sample_user_id):
        """assign_role should persist to file."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        with open(repository.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["user_id"] == sample_user_id

    async def test_raises_on_duplicate(self, repository, sample_user_id):
        """assign_role should raise DuplicateAssignmentError on duplicate."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        with pytest.raises(DuplicateAssignmentError) as exc_info:
            await repository.assign_role(sample_user_id, "player")

        assert exc_info.value.user_id == sample_user_id
        assert exc_info.value.role_id == "player"

    async def test_updates_user_index(self, repository, sample_user_id):
        """assign_role should update user index."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        assert "player" in repository._user_index[sample_user_id]

    async def test_updates_role_index(self, repository, sample_user_id):
        """assign_role should update role index."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        assert sample_user_id in repository._role_index["player"]

    async def test_updates_assignment_index(self, repository, sample_user_id):
        """assign_role should update assignment index."""
        await repository.ensure_file_exists()
        assignment = await repository.assign_role(sample_user_id, "player")
        key = f"{sample_user_id}:player"
        assert repository._assignment_index[key] == assignment.id


# =============================================================================
# Test remove_role
# =============================================================================


class TestJSONUserRoleRepositoryRemoveRole:
    """Tests for remove_role method."""

    async def test_removes_role(self, repository, sample_user_id):
        """remove_role should remove assignment."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "admin")
        result = await repository.remove_role(sample_user_id, "admin")
        assert result is True

    async def test_returns_false_if_not_found(self, repository, sample_user_id):
        """remove_role should return False if not found."""
        await repository.ensure_file_exists()
        result = await repository.remove_role(sample_user_id, "nonexistent")
        assert result is False

    async def test_removes_from_file(self, repository, sample_user_id):
        """remove_role should remove from file."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "admin")
        await repository.remove_role(sample_user_id, "admin")

        with open(repository.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 0

    async def test_updates_user_index(self, repository, sample_user_id):
        """remove_role should update user index."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "admin")
        await repository.remove_role(sample_user_id, "admin")

        # User should not have the role anymore
        assert (
            sample_user_id not in repository._user_index
            or "admin" not in repository._user_index.get(sample_user_id, [])
        )

    async def test_updates_role_index(self, repository, sample_user_id):
        """remove_role should update role index."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "admin")
        await repository.remove_role(sample_user_id, "admin")

        assert (
            "admin" not in repository._role_index
            or sample_user_id not in repository._role_index.get("admin", [])
        )

    async def test_updates_assignment_index(self, repository, sample_user_id):
        """remove_role should update assignment index."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "admin")
        await repository.remove_role(sample_user_id, "admin")

        key = f"{sample_user_id}:admin"
        assert key not in repository._assignment_index


# =============================================================================
# Test Developer Role Protection
# =============================================================================


class TestJSONUserRoleRepositoryDeveloperProtection:
    """Tests for developer role protection."""

    async def test_cannot_remove_developer_role(self, repository, sample_user_id):
        """remove_role should raise error for developer role."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "developer")

        with pytest.raises(DeveloperRoleProtectedError) as exc_info:
            await repository.remove_role(sample_user_id, "developer")

        assert exc_info.value.user_id == sample_user_id

    async def test_developer_role_constant(self, repository):
        """Repository should have DEVELOPER_ROLE_ID constant."""
        assert repository.DEVELOPER_ROLE_ID == "developer"

    async def test_remove_all_skips_developer(self, repository, sample_user_id):
        """remove_all_roles should skip developer role."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")
        await repository.assign_role(sample_user_id, "developer")

        removed = await repository.remove_all_roles(sample_user_id)
        assert removed == 2  # player and admin, not developer

        # Developer should still be assigned
        assert await repository.has_role(sample_user_id, "developer")

    async def test_remove_from_all_users_raises_for_developer(self, repository):
        """remove_role_from_all_users should raise for developer role."""
        await repository.ensure_file_exists()

        with pytest.raises(DeveloperRoleProtectedError):
            await repository.remove_role_from_all_users("developer")


# =============================================================================
# Test get_user_roles
# =============================================================================


class TestJSONUserRoleRepositoryGetUserRoles:
    """Tests for get_user_roles method."""

    async def test_returns_empty_for_no_roles(self, repository, sample_user_id):
        """get_user_roles should return empty list if no roles."""
        await repository.ensure_file_exists()
        result = await repository.get_user_roles(sample_user_id)
        assert result == []

    async def test_returns_roles(self, repository, sample_user_id):
        """get_user_roles should return all user's roles."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")

        result = await repository.get_user_roles(sample_user_id)
        assert len(result) == 2
        role_ids = [r.id for r in result]
        assert "player" in role_ids
        assert "admin" in role_ids

    async def test_returns_role_objects(self, repository, sample_user_id):
        """get_user_roles should return Role objects."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        result = await repository.get_user_roles(sample_user_id)
        assert all(isinstance(r, Role) for r in result)


# =============================================================================
# Test get_users_with_role
# =============================================================================


class TestJSONUserRoleRepositoryGetUsersWithRole:
    """Tests for get_users_with_role method."""

    async def test_returns_empty_for_no_users(self, repository):
        """get_users_with_role should return empty list if no users."""
        await repository.ensure_file_exists()
        result = await repository.get_users_with_role("admin")
        assert result == []

    async def test_returns_users(self, repository):
        """get_users_with_role should return all users with role."""
        await repository.ensure_file_exists()
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())
        await repository.assign_role(user1, "admin")
        await repository.assign_role(user2, "admin")

        result = await repository.get_users_with_role("admin")
        assert len(result) == 2
        user_ids = [u.id for u in result]
        assert user1 in user_ids
        assert user2 in user_ids

    async def test_returns_user_objects(self, repository, sample_user_id):
        """get_users_with_role should return User objects."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        result = await repository.get_users_with_role("player")
        assert all(isinstance(u, User) for u in result)


# =============================================================================
# Test list_all
# =============================================================================


class TestJSONUserRoleRepositoryListAll:
    """Tests for list_all method."""

    async def test_returns_empty_list(self, repository):
        """list_all should return empty list if no assignments."""
        await repository.ensure_file_exists()
        result = await repository.list_all()
        assert result == []

    async def test_returns_all_assignments(
        self, populated_repository, sample_assignments
    ):
        """list_all should return all assignments."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.list_all()
        assert len(result) == len(sample_assignments)

    async def test_returns_user_role_objects(self, repository, sample_user_id):
        """list_all should return UserRole objects."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        result = await repository.list_all()
        assert all(isinstance(ur, UserRole) for ur in result)


# =============================================================================
# Test has_role
# =============================================================================


class TestJSONUserRoleRepositoryHasRole:
    """Tests for has_role method."""

    async def test_returns_true_if_has_role(self, repository, sample_user_id):
        """has_role should return True if user has role."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        result = await repository.has_role(sample_user_id, "player")
        assert result is True

    async def test_returns_false_if_no_role(self, repository, sample_user_id):
        """has_role should return False if user doesn't have role."""
        await repository.ensure_file_exists()
        result = await repository.has_role(sample_user_id, "admin")
        assert result is False

    async def test_uses_index_for_lookup(self, repository, sample_user_id):
        """has_role should use assignment index for O(1) lookup."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")

        # Verify key exists in index
        key = f"{sample_user_id}:player"
        assert key in repository._assignment_index


# =============================================================================
# Test Count Operations
# =============================================================================


class TestJSONUserRoleRepositoryCount:
    """Tests for count operations."""

    async def test_count_returns_zero(self, repository):
        """count should return 0 for empty repository."""
        await repository.ensure_file_exists()
        result = await repository.count()
        assert result == 0

    async def test_count_returns_total(self, populated_repository, sample_assignments):
        """count should return total assignments."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.count()
        assert result == len(sample_assignments)

    async def test_count_user_roles(self, repository, sample_user_id):
        """count_user_roles should return count for user."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")

        result = await repository.count_user_roles(sample_user_id)
        assert result == 2

    async def test_count_role_users(self, repository):
        """count_role_users should return user count for role."""
        await repository.ensure_file_exists()
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())
        await repository.assign_role(user1, "admin")
        await repository.assign_role(user2, "admin")

        result = await repository.count_role_users("admin")
        assert result == 2


# =============================================================================
# Test Index Management
# =============================================================================


class TestJSONUserRoleRepositoryIndexes:
    """Tests for index management."""

    async def test_builds_user_index(self, populated_repository):
        """Repository should build user index on load."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._user_index) > 0

    async def test_builds_role_index(self, populated_repository):
        """Repository should build role index on load."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._role_index) > 0

    async def test_builds_assignment_index(self, populated_repository):
        """Repository should build assignment index on load."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._assignment_index) > 0

    async def test_user_index_maps_to_role_ids(self, repository, sample_user_id):
        """User index should map user_id to list of role_ids."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")

        assert repository._user_index[sample_user_id] == ["player", "admin"]

    async def test_role_index_maps_to_user_ids(self, repository):
        """Role index should map role_id to list of user_ids."""
        await repository.ensure_file_exists()
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())
        await repository.assign_role(user1, "admin")
        await repository.assign_role(user2, "admin")

        assert user1 in repository._role_index["admin"]
        assert user2 in repository._role_index["admin"]


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestJSONUserRoleRepositoryBulkOperations:
    """Tests for bulk operations."""

    async def test_remove_all_roles(self, repository, sample_user_id):
        """remove_all_roles should remove all non-developer roles."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")
        await repository.assign_role(sample_user_id, "tester")

        removed = await repository.remove_all_roles(sample_user_id)
        assert removed == 3

        # Verify all removed
        roles = await repository.get_user_roles(sample_user_id)
        assert len(roles) == 0

    async def test_remove_role_from_all_users(self, repository):
        """remove_role_from_all_users should remove role from all."""
        await repository.ensure_file_exists()
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())
        await repository.assign_role(user1, "tester")
        await repository.assign_role(user2, "tester")

        removed = await repository.remove_role_from_all_users("tester")
        assert removed == 2

        # Verify all removed
        users = await repository.get_users_with_role("tester")
        assert len(users) == 0

    async def test_clear_all_assignments(
        self, populated_repository, sample_assignments
    ):
        """clear_all_assignments should remove all."""
        await populated_repository.ensure_file_exists()
        cleared = await populated_repository.clear_all_assignments()
        assert cleared == len(sample_assignments)

        # Verify cleared
        result = await populated_repository.list_all()
        assert len(result) == 0


# =============================================================================
# Test Search Operations
# =============================================================================


class TestJSONUserRoleRepositorySearch:
    """Tests for search operations."""

    async def test_search_by_user(self, repository):
        """search_by_user should find by user_id substring."""
        await repository.ensure_file_exists()
        user_id = "user-abc-123"
        await repository.assign_role(user_id, "player")

        result = await repository.search_by_user("abc")
        assert len(result) == 1
        assert result[0].user_id == user_id

    async def test_search_case_insensitive(self, repository):
        """search_by_user should be case-insensitive."""
        await repository.ensure_file_exists()
        user_id = "USER-ABC-123"
        await repository.assign_role(user_id, "player")

        result = await repository.search_by_user("abc")
        assert len(result) == 1

    async def test_get_recent_assignments(self, repository, sample_user_id):
        """get_recent_assignments should return newest first."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")

        result = await repository.get_recent_assignments(limit=1)
        assert len(result) == 1
        assert result[0].role_id == "admin"

    async def test_get_assignments_by_assigner(self, repository, sample_user_id):
        """get_assignments_by_assigner should filter by assigned_by."""
        await repository.ensure_file_exists()
        assigner = str(uuid.uuid4())
        await repository.assign_role(sample_user_id, "player", assigned_by=assigner)
        await repository.assign_role(sample_user_id, "admin", assigned_by=None)

        result = await repository.get_assignments_by_assigner(assigner)
        assert len(result) == 1
        assert result[0].role_id == "player"


# =============================================================================
# Test Helper Methods
# =============================================================================


class TestJSONUserRoleRepositoryHelperMethods:
    """Tests for helper methods."""

    async def test_get_assignment(self, repository, sample_user_id):
        """get_assignment should return specific assignment."""
        await repository.ensure_file_exists()
        created = await repository.assign_role(sample_user_id, "player")

        result = await repository.get_assignment(sample_user_id, "player")
        assert result is not None
        assert result.id == created.id

    async def test_get_assignment_returns_none(self, repository, sample_user_id):
        """get_assignment should return None if not found."""
        await repository.ensure_file_exists()
        result = await repository.get_assignment(sample_user_id, "nonexistent")
        assert result is None

    async def test_get_user_role_ids(self, repository, sample_user_id):
        """get_user_role_ids should return list of role IDs."""
        await repository.ensure_file_exists()
        await repository.assign_role(sample_user_id, "player")
        await repository.assign_role(sample_user_id, "admin")

        result = await repository.get_user_role_ids(sample_user_id)
        assert result == ["player", "admin"]

    async def test_get_role_user_ids(self, repository):
        """get_role_user_ids should return list of user IDs."""
        await repository.ensure_file_exists()
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())
        await repository.assign_role(user1, "admin")
        await repository.assign_role(user2, "admin")

        result = await repository.get_role_user_ids("admin")
        assert user1 in result
        assert user2 in result

    async def test_exists(self, repository, sample_user_id):
        """exists should check if assignment exists by ID."""
        await repository.ensure_file_exists()
        assignment = await repository.assign_role(sample_user_id, "player")

        assert await repository.exists(assignment.id) is True
        assert await repository.exists("nonexistent") is False

    async def test_get_by_id(self, repository, sample_user_id):
        """get_by_id should return assignment by ID."""
        await repository.ensure_file_exists()
        created = await repository.assign_role(sample_user_id, "player")

        result = await repository.get_by_id(created.id)
        assert result is not None
        assert result.id == created.id

    async def test_set_user_repository(self, repository):
        """set_user_repository should set user repository."""
        mock_repo = object()
        repository.set_user_repository(mock_repo)
        assert repository._user_repository == mock_repo

    async def test_set_role_repository(self, repository):
        """set_role_repository should set role repository."""
        mock_repo = object()
        repository.set_role_repository(mock_repo)
        assert repository._role_repository == mock_repo


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONUserRoleRepositoryEdgeCases:
    """Tests for edge cases."""

    async def test_empty_user_id(self, repository):
        """Should handle empty user_id."""
        await repository.ensure_file_exists()
        # Empty user_id is technically allowed
        await repository.assign_role("", "player")
        assert await repository.has_role("", "player")

    async def test_unicode_ids(self, repository):
        """Should handle unicode IDs."""
        await repository.ensure_file_exists()
        user_id = "用户-123"
        await repository.assign_role(user_id, "player")
        assert await repository.has_role(user_id, "player")

    async def test_special_chars_in_ids(self, repository):
        """Should handle special characters in IDs."""
        await repository.ensure_file_exists()
        user_id = "user-!@#$%"
        await repository.assign_role(user_id, "player")
        assert await repository.has_role(user_id, "player")

    async def test_multiple_repositories_same_file(self, temp_file):
        """Multiple repos on same file should see same data."""
        repo1 = JSONUserRoleRepository(file_path=temp_file, schema_name=None)
        repo2 = JSONUserRoleRepository(file_path=temp_file, schema_name=None)

        await repo1.ensure_file_exists()
        user_id = str(uuid.uuid4())
        await repo1.assign_role(user_id, "player")

        # Reload repo2
        await repo2.ensure_file_exists()
        assert await repo2.has_role(user_id, "player")


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONUserRoleRepositoryInterfaceCompliance:
    """Tests for interface compliance."""

    async def test_has_assign_role(self, repository):
        """Should have assign_role method."""
        assert hasattr(repository, "assign_role")
        assert callable(repository.assign_role)

    async def test_has_remove_role(self, repository):
        """Should have remove_role method."""
        assert hasattr(repository, "remove_role")
        assert callable(repository.remove_role)

    async def test_has_get_user_roles(self, repository):
        """Should have get_user_roles method."""
        assert hasattr(repository, "get_user_roles")
        assert callable(repository.get_user_roles)

    async def test_has_get_users_with_role(self, repository):
        """Should have get_users_with_role method."""
        assert hasattr(repository, "get_users_with_role")
        assert callable(repository.get_users_with_role)

    async def test_has_list_all(self, repository):
        """Should have list_all method."""
        assert hasattr(repository, "list_all")
        assert callable(repository.list_all)

    async def test_has_has_role(self, repository):
        """Should have has_role method."""
        assert hasattr(repository, "has_role")
        assert callable(repository.has_role)


# =============================================================================
# Test Exceptions
# =============================================================================


class TestJSONUserRoleRepositoryExceptions:
    """Tests for exception classes."""

    def test_duplicate_assignment_error(self):
        """DuplicateAssignmentError should store user_id and role_id."""
        err = DuplicateAssignmentError("user-1", "admin")
        assert err.user_id == "user-1"
        assert err.role_id == "admin"
        assert "user-1" in str(err)
        assert "admin" in str(err)

    def test_role_assignment_not_found_error(self):
        """RoleAssignmentNotFoundError should store user_id and role_id."""
        err = RoleAssignmentNotFoundError("user-1", "admin")
        assert err.user_id == "user-1"
        assert err.role_id == "admin"
        assert "user-1" in str(err)
        assert "admin" in str(err)

    def test_developer_role_protected_error(self):
        """DeveloperRoleProtectedError should store user_id."""
        err = DeveloperRoleProtectedError("user-1")
        assert err.user_id == "user-1"
        assert "user-1" in str(err)
        assert "developer" in str(err).lower()


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONUserRoleRepositoryUseCases:
    """Tests for common use cases."""

    async def test_role_assignment_workflow(self, repository):
        """Test complete role assignment workflow."""
        await repository.ensure_file_exists()

        # Create user and assign roles
        user_id = str(uuid.uuid4())
        admin_id = str(uuid.uuid4())

        # Assign initial role
        await repository.assign_role(user_id, "player")
        assert await repository.has_role(user_id, "player")

        # Promote to admin
        await repository.assign_role(user_id, "admin", assigned_by=admin_id)
        assert await repository.has_role(user_id, "admin")

        # Verify multiple roles
        roles = await repository.get_user_role_ids(user_id)
        assert len(roles) == 2
        assert "player" in roles
        assert "admin" in roles

    async def test_role_revocation_workflow(self, repository):
        """Test role revocation workflow."""
        await repository.ensure_file_exists()
        user_id = str(uuid.uuid4())

        # Assign multiple roles
        await repository.assign_role(user_id, "player")
        await repository.assign_role(user_id, "admin")
        await repository.assign_role(user_id, "tester")

        # Remove admin role
        removed = await repository.remove_role(user_id, "admin")
        assert removed is True
        assert not await repository.has_role(user_id, "admin")

        # Other roles remain
        assert await repository.has_role(user_id, "player")
        assert await repository.has_role(user_id, "tester")

    async def test_multi_user_role_query(self, repository):
        """Test querying users with same role."""
        await repository.ensure_file_exists()

        # Assign admin role to multiple users
        users = [str(uuid.uuid4()) for _ in range(5)]
        for user_id in users:
            await repository.assign_role(user_id, "admin")

        # Query all admins
        admins = await repository.get_users_with_role("admin")
        assert len(admins) == 5
        admin_ids = [a.id for a in admins]
        for user_id in users:
            assert user_id in admin_ids

    async def test_persistence_across_instances(self, temp_file):
        """Test data persists across repository instances."""
        user_id = str(uuid.uuid4())

        # Create and populate first instance
        repo1 = JSONUserRoleRepository(file_path=temp_file, schema_name=None)
        await repo1.ensure_file_exists()
        await repo1.assign_role(user_id, "admin")

        # Create new instance and verify data
        repo2 = JSONUserRoleRepository(file_path=temp_file, schema_name=None)
        await repo2.ensure_file_exists()

        assert await repo2.has_role(user_id, "admin")
        roles = await repo2.get_user_role_ids(user_id)
        assert "admin" in roles
