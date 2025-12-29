"""Unit tests for JSONRoleRepository.

This module provides comprehensive tests for the JSONRoleRepository class
including CRUD operations, name uniqueness, system role protection,
search functionality, caching, and error handling.

Test Classes:
    - TestJSONRoleRepositoryInit: Tests for repository initialization
    - TestJSONRoleRepositoryEnsureFileExists: Tests for file creation
    - TestJSONRoleRepositoryCreate: Tests for role creation
    - TestJSONRoleRepositoryGetById: Tests for get_by_id operations
    - TestJSONRoleRepositoryGetByName: Tests for get_by_name operations
    - TestJSONRoleRepositoryUpdate: Tests for role update operations
    - TestJSONRoleRepositoryDelete: Tests for role deletion operations
    - TestJSONRoleRepositoryListAll: Tests for list_all operations
    - TestJSONRoleRepositoryExists: Tests for exists operations
    - TestJSONRoleRepositoryCount: Tests for count operations
    - TestJSONRoleRepositoryNameIndex: Tests for name indexing
    - TestJSONRoleRepositorySystemRoles: Tests for get_system_roles
    - TestJSONRoleRepositoryCustomRoles: Tests for get_custom_roles
    - TestJSONRoleRepositoryPriority: Tests for priority-based queries
    - TestJSONRoleRepositorySearch: Tests for search operations
    - TestJSONRoleRepositoryPermissions: Tests for permission queries
    - TestJSONRoleRepositoryEdgeCases: Tests for edge cases
    - TestJSONRoleRepositoryInterfaceCompliance: Tests for interface compliance
    - TestJSONRoleRepositoryUseCases: Tests for common use cases
"""

import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.exceptions import RoleProtectedError
from kaiju_guardians.accounts.models import Permission, Role
from kaiju_guardians.accounts.repositories import IRoleRepository
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
)
from kaiju_guardians.accounts.repositories.json_role_repository import (
    DuplicateRoleNameError,
    JSONRoleRepository,
)

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_test_role(
    role_id: str | None = None,
    name: str = "test_role",
    description: str = "Test role description",
    permissions: list[str] | None = None,
    is_system_role: bool = False,
    priority: int = 0,
) -> Role:
    """Create a test role with default values."""
    return Role(
        id=role_id or f"role_{uuid.uuid4().hex[:8]}",
        name=name,
        description=description,
        permissions=permissions or [],
        is_system_role=is_system_role,
        priority=priority,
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
def temp_file(temp_dir):
    """Create a temporary JSON file path."""
    return temp_dir / "roles.json"


@pytest.fixture
def sample_roles():
    """Sample roles for testing."""
    return [
        {
            "id": "player",
            "name": "player",
            "description": "Basic player role",
            "permissions": [Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
            "is_system_role": True,
            "priority": 0,
            "created_at": "2025-01-01T00:00:00+00:00",
        },
        {
            "id": "admin",
            "name": "admin",
            "description": "Administrator role",
            "permissions": [
                Permission.PLAY_GAME,
                Permission.VIEW_ALL_USERS,
                Permission.MANAGE_ROLES,
                Permission.TOGGLE_FEATURES,
            ],
            "is_system_role": True,
            "priority": 100,
            "created_at": "2025-01-01T00:00:00+00:00",
        },
        {
            "id": "developer",
            "name": "developer",
            "description": "Developer role with full access",
            "permissions": [
                Permission.PLAY_GAME,
                Permission.ACCESS_DEBUG_MENU,
                Permission.GOD_MODE,
                Permission.SKIP_LEVELS,
            ],
            "is_system_role": True,
            "priority": 1000,
            "created_at": "2025-01-01T00:00:00+00:00",
        },
        {
            "id": "custom_tester",
            "name": "tester",
            "description": "Custom tester role",
            "permissions": [Permission.PLAY_GAME, Permission.VIEW_DEBUG_OVERLAYS],
            "is_system_role": False,
            "priority": 50,
            "created_at": "2025-01-02T00:00:00+00:00",
        },
    ]


@pytest.fixture
def populated_file(temp_file, sample_roles):
    """Create a JSON file with sample role data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_roles, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONRoleRepository instance."""
    return JSONRoleRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONRoleRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONRoleRepositoryInit:
    """Tests for JSONRoleRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONRoleRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONRoleRepository(file_path=temp_file, schema_name="role")
        assert repo.schema_name == "role"

    def test_creates_with_default_schema_name(self, temp_file):
        """Repository should default schema_name to 'role'."""
        repo = JSONRoleRepository(file_path=temp_file)
        assert repo.schema_name == "role"

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONRoleRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_inherits_from_base_repository(self, repository):
        """Repository should inherit from BaseJSONRepository."""
        assert isinstance(repository, BaseJSONRepository)

    def test_implements_irole_repository(self, repository):
        """Repository should implement IRoleRepository interface."""
        assert isinstance(repository, IRoleRepository)

    def test_has_empty_name_cache(self, repository):
        """Repository should start with empty name cache."""
        assert repository._name_cache == {}


# =============================================================================
# Test File Creation
# =============================================================================


class TestJSONRoleRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    async def test_creates_file_if_not_exists(self, repository, temp_file):
        """ensure_file_exists should create file if it doesn't exist."""
        assert not temp_file.exists()
        await repository.ensure_file_exists()
        assert temp_file.exists()

    async def test_creates_parent_directories(self, temp_dir):
        """ensure_file_exists should create parent directories."""
        nested_path = temp_dir / "nested" / "path" / "roles.json"
        repo = JSONRoleRepository(file_path=nested_path)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    async def test_builds_name_index(self, populated_repository):
        """ensure_file_exists should build name index."""
        await populated_repository.ensure_file_exists()
        assert "player" in populated_repository._name_cache
        assert "admin" in populated_repository._name_cache
        assert "developer" in populated_repository._name_cache
        assert "tester" in populated_repository._name_cache


# =============================================================================
# Test CRUD Operations
# =============================================================================


class TestJSONRoleRepositoryCreate:
    """Tests for role creation."""

    async def test_creates_role(self, repository):
        """create should add role to repository."""
        await repository.ensure_file_exists()
        role = create_test_role(name="newrole")
        result = await repository.create(role)
        assert result.id == role.id
        assert result.name == role.name

    async def test_creates_role_persists_to_file(self, repository, temp_file):
        """create should persist role to file."""
        await repository.ensure_file_exists()
        role = create_test_role(name="persisted_role")
        await repository.create(role)

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["name"] == "persisted_role"

    async def test_creates_updates_name_cache(self, repository):
        """create should update name cache."""
        await repository.ensure_file_exists()
        role = create_test_role(name="cached_role")
        await repository.create(role)
        assert "cached_role" in repository._name_cache

    async def test_create_raises_for_duplicate_name(self, repository):
        """create should raise DuplicateRoleNameError for duplicate name."""
        await repository.ensure_file_exists()
        role1 = create_test_role(role_id="role-1", name="duplicate")
        await repository.create(role1)

        role2 = create_test_role(role_id="role-2", name="duplicate")
        with pytest.raises(DuplicateRoleNameError) as exc_info:
            await repository.create(role2)
        assert exc_info.value.name == "duplicate"

    async def test_create_case_insensitive_duplicate_check(self, repository):
        """create should check name case-insensitively."""
        await repository.ensure_file_exists()
        role1 = create_test_role(role_id="role-1", name="TestRole")
        await repository.create(role1)

        role2 = create_test_role(role_id="role-2", name="testrole")
        with pytest.raises(DuplicateRoleNameError):
            await repository.create(role2)

    async def test_create_role_with_permissions(self, repository):
        """create should store permissions correctly."""
        await repository.ensure_file_exists()
        role = create_test_role(
            name="permissioned",
            permissions=[Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
        )
        await repository.create(role)

        retrieved = await repository.get_by_id(role.id)
        assert Permission.PLAY_GAME in retrieved.permissions
        assert Permission.VIEW_ACHIEVEMENTS in retrieved.permissions

    async def test_create_system_role(self, repository):
        """create should allow creating system roles."""
        await repository.ensure_file_exists()
        role = create_test_role(name="system", is_system_role=True)
        result = await repository.create(role)
        assert result.is_system_role is True


class TestJSONRoleRepositoryGetById:
    """Tests for get_by_id operations."""

    async def test_returns_role_by_id(self, populated_repository):
        """get_by_id should return role when found."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("player")
        assert role is not None
        assert role.id == "player"
        assert role.name == "player"

    async def test_returns_none_for_unknown_id(self, populated_repository):
        """get_by_id should return None when not found."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("nonexistent")
        assert role is None

    async def test_returns_role_object(self, populated_repository):
        """get_by_id should return Role instance."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("admin")
        assert isinstance(role, Role)

    async def test_returns_role_with_all_fields(self, populated_repository):
        """get_by_id should return role with all fields populated."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("developer")
        assert role.priority == 1000
        assert role.is_system_role is True
        assert Permission.GOD_MODE in role.permissions


class TestJSONRoleRepositoryGetByName:
    """Tests for get_by_name operations."""

    async def test_returns_role_by_name(self, populated_repository):
        """get_by_name should return role when found."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_name("player")
        assert role is not None
        assert role.name == "player"

    async def test_returns_none_for_unknown_name(self, populated_repository):
        """get_by_name should return None when not found."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_name("nonexistent")
        assert role is None

    async def test_case_insensitive_name_lookup(self, populated_repository):
        """get_by_name should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_name("ADMIN")
        assert role is not None
        assert role.name == "admin"

    async def test_returns_role_object(self, populated_repository):
        """get_by_name should return Role instance."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_name("developer")
        assert isinstance(role, Role)


class TestJSONRoleRepositoryUpdate:
    """Tests for role update operations."""

    async def test_updates_role(self, populated_repository):
        """update should modify role data."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("custom_tester")
        role.description = "Updated description"
        result = await populated_repository.update(role)
        assert result.description == "Updated description"

    async def test_update_persists_to_file(self, populated_repository, populated_file):
        """update should persist changes to file."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("custom_tester")
        role.priority = 75
        await populated_repository.update(role)

        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        role_data = next(r for r in data if r["id"] == "custom_tester")
        assert role_data["priority"] == 75

    async def test_update_rebuilds_name_index(self, populated_repository):
        """update should rebuild name index."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("custom_tester")
        old_name = role.name
        role.name = "new_tester_name"
        await populated_repository.update(role)

        assert old_name not in populated_repository._name_cache
        assert "new_tester_name" in populated_repository._name_cache

    async def test_update_returns_none_for_nonexistent(self, populated_repository):
        """update should return None for nonexistent role."""
        await populated_repository.ensure_file_exists()
        role = create_test_role(role_id="nonexistent")
        result = await populated_repository.update(role)
        assert result is None

    async def test_update_permissions(self, populated_repository):
        """update should modify permissions correctly."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_by_id("custom_tester")
        role.permissions.append(Permission.SKIP_LEVELS)
        await populated_repository.update(role)

        retrieved = await populated_repository.get_by_id("custom_tester")
        assert Permission.SKIP_LEVELS in retrieved.permissions


class TestJSONRoleRepositoryDelete:
    """Tests for role deletion operations."""

    async def test_deletes_custom_role(self, populated_repository):
        """delete should remove custom role from repository."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("custom_tester")
        assert result is True
        role = await populated_repository.get_by_id("custom_tester")
        assert role is None

    async def test_delete_removes_from_name_cache(self, populated_repository):
        """delete should remove role from name cache."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("custom_tester")
        assert "tester" not in populated_repository._name_cache

    async def test_delete_persists_to_file(self, populated_repository, populated_file):
        """delete should persist removal to file."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("custom_tester")

        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert not any(r["id"] == "custom_tester" for r in data)

    async def test_delete_returns_false_for_nonexistent(self, populated_repository):
        """delete should return False for nonexistent role."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.delete("nonexistent")
        assert result is False

    async def test_delete_raises_for_system_role(self, populated_repository):
        """delete should raise RoleProtectedError for system role."""
        await populated_repository.ensure_file_exists()
        with pytest.raises(RoleProtectedError):
            await populated_repository.delete("player")

    async def test_delete_system_role_preserves_data(self, populated_repository):
        """delete should not modify data when RoleProtectedError raised."""
        await populated_repository.ensure_file_exists()
        try:
            await populated_repository.delete("admin")
        except RoleProtectedError:
            pass

        role = await populated_repository.get_by_id("admin")
        assert role is not None


class TestJSONRoleRepositoryListAll:
    """Tests for list_all operations."""

    async def test_returns_all_roles(self, populated_repository):
        """list_all should return all roles."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.list_all()
        assert len(roles) == 4

    async def test_returns_role_objects(self, populated_repository):
        """list_all should return Role instances."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.list_all()
        assert all(isinstance(r, Role) for r in roles)

    async def test_returns_empty_list_when_no_roles(self, repository):
        """list_all should return empty list when no roles exist."""
        await repository.ensure_file_exists()
        roles = await repository.list_all()
        assert roles == []


class TestJSONRoleRepositoryExists:
    """Tests for exists operations."""

    async def test_returns_true_for_existing_role(self, populated_repository):
        """exists should return True for existing role."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.exists("player")
        assert result is True

    async def test_returns_false_for_nonexistent_role(self, populated_repository):
        """exists should return False for nonexistent role."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.exists("nonexistent")
        assert result is False


class TestJSONRoleRepositoryCount:
    """Tests for count operations."""

    async def test_returns_role_count(self, populated_repository):
        """count should return number of roles."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count()
        assert count == 4

    async def test_returns_zero_when_empty(self, repository):
        """count should return 0 when no roles exist."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0


# =============================================================================
# Test Name Index
# =============================================================================


class TestJSONRoleRepositoryNameIndex:
    """Tests for name indexing functionality."""

    async def test_builds_index_on_load(self, populated_repository):
        """Name index should be built on ensure_file_exists."""
        await populated_repository.ensure_file_exists()
        assert len(populated_repository._name_cache) == 4

    async def test_index_maps_lowercase_name_to_id(self, populated_repository):
        """Name index should map lowercase name to role id."""
        await populated_repository.ensure_file_exists()
        assert populated_repository._name_cache.get("player") == "player"
        assert populated_repository._name_cache.get("tester") == "custom_tester"

    async def test_index_updated_on_create(self, repository):
        """Name index should update on create."""
        await repository.ensure_file_exists()
        role = create_test_role(role_id="new-id", name="NewRole")
        await repository.create(role)
        assert repository._name_cache.get("newrole") == "new-id"

    async def test_index_updated_on_delete(self, populated_repository):
        """Name index should update on delete."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("custom_tester")
        assert "tester" not in populated_repository._name_cache


# =============================================================================
# Test System Roles
# =============================================================================


class TestJSONRoleRepositorySystemRoles:
    """Tests for get_system_roles method."""

    async def test_returns_system_roles(self, populated_repository):
        """get_system_roles should return only system roles."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_system_roles()
        assert len(roles) == 3
        names = [r.name for r in roles]
        assert "player" in names
        assert "admin" in names
        assert "developer" in names
        assert "tester" not in names

    async def test_all_returned_roles_are_system_roles(self, populated_repository):
        """get_system_roles should only return roles with is_system_role=True."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_system_roles()
        assert all(r.is_system_role for r in roles)

    async def test_returns_role_objects(self, populated_repository):
        """get_system_roles should return Role instances."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_system_roles()
        assert all(isinstance(r, Role) for r in roles)

    async def test_returns_empty_when_no_system_roles(self, repository):
        """get_system_roles should return empty list when no system roles."""
        await repository.ensure_file_exists()
        role = create_test_role(is_system_role=False)
        await repository.create(role)
        roles = await repository.get_system_roles()
        assert roles == []


# =============================================================================
# Test Custom Roles
# =============================================================================


class TestJSONRoleRepositoryCustomRoles:
    """Tests for get_custom_roles method."""

    async def test_returns_custom_roles(self, populated_repository):
        """get_custom_roles should return only custom roles."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_custom_roles()
        assert len(roles) == 1
        assert roles[0].name == "tester"

    async def test_all_returned_roles_are_custom(self, populated_repository):
        """get_custom_roles should only return roles with is_system_role=False."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_custom_roles()
        assert all(not r.is_system_role for r in roles)

    async def test_returns_role_objects(self, populated_repository):
        """get_custom_roles should return Role instances."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_custom_roles()
        assert all(isinstance(r, Role) for r in roles)

    async def test_returns_empty_when_no_custom_roles(self, repository):
        """get_custom_roles should return empty list when no custom roles."""
        await repository.ensure_file_exists()
        role = create_test_role(is_system_role=True)
        await repository.create(role)
        roles = await repository.get_custom_roles()
        assert roles == []


# =============================================================================
# Test Priority-Based Queries
# =============================================================================


class TestJSONRoleRepositoryPriority:
    """Tests for priority-based queries."""

    async def test_get_roles_by_priority(self, populated_repository):
        """get_roles_by_priority should filter by minimum priority."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_by_priority(min_priority=50)
        assert len(roles) == 3  # developer (1000), admin (100), tester (50)

    async def test_get_roles_by_priority_sorted_descending(self, populated_repository):
        """get_roles_by_priority should return roles sorted by priority descending."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_by_priority(min_priority=0)
        priorities = [r.priority for r in roles]
        assert priorities == sorted(priorities, reverse=True)

    async def test_get_roles_by_priority_returns_empty(self, populated_repository):
        """get_roles_by_priority should return empty if no roles meet threshold."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_by_priority(min_priority=2000)
        assert roles == []

    async def test_get_highest_priority_role(self, populated_repository):
        """get_highest_priority_role should return role with highest priority."""
        await populated_repository.ensure_file_exists()
        role = await populated_repository.get_highest_priority_role()
        assert role is not None
        assert role.name == "developer"
        assert role.priority == 1000

    async def test_get_highest_priority_role_empty_repo(self, repository):
        """get_highest_priority_role should return None for empty repository."""
        await repository.ensure_file_exists()
        role = await repository.get_highest_priority_role()
        assert role is None


# =============================================================================
# Test Search Operations
# =============================================================================


class TestJSONRoleRepositorySearch:
    """Tests for search operations."""

    async def test_searches_by_name(self, populated_repository):
        """search should find roles by name substring."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.search("admin")
        assert len(roles) == 1
        assert roles[0].name == "admin"

    async def test_search_case_insensitive(self, populated_repository):
        """search should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.search("DEVELOPER")
        assert len(roles) == 1
        assert roles[0].name == "developer"

    async def test_search_returns_empty_for_no_match(self, populated_repository):
        """search should return empty list when no match."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.search("nonexistent")
        assert roles == []

    async def test_search_partial_match(self, populated_repository):
        """search should match partial names."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.search(
            "er"
        )  # matchs player, developer, tester
        names = [r.name for r in roles]
        assert "player" in names
        assert "developer" in names
        assert "tester" in names

    async def test_search_returns_role_objects(self, populated_repository):
        """search should return Role instances."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.search("admin")
        assert all(isinstance(r, Role) for r in roles)


# =============================================================================
# Test Permission Queries
# =============================================================================


class TestJSONRoleRepositoryPermissions:
    """Tests for permission-based queries."""

    async def test_get_roles_with_permission(self, populated_repository):
        """get_roles_with_permission should return roles with specified permission."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_with_permission(
            Permission.PLAY_GAME
        )
        # All roles in sample have PLAY_GAME
        assert len(roles) == 4

    async def test_get_roles_with_specific_permission(self, populated_repository):
        """get_roles_with_permission should filter correctly."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_with_permission(
            Permission.GOD_MODE
        )
        assert len(roles) == 1
        assert roles[0].name == "developer"

    async def test_get_roles_with_permission_returns_empty(self, populated_repository):
        """get_roles_with_permission should return empty for missing permission."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_with_permission(
            "nonexistent_permission"
        )
        assert roles == []

    async def test_get_roles_with_permission_returns_role_objects(
        self, populated_repository
    ):
        """get_roles_with_permission should return Role instances."""
        await populated_repository.ensure_file_exists()
        roles = await populated_repository.get_roles_with_permission(
            Permission.MANAGE_ROLES
        )
        assert all(isinstance(r, Role) for r in roles)


# =============================================================================
# Test Name Exists
# =============================================================================


class TestJSONRoleRepositoryNameExists:
    """Tests for name_exists method."""

    async def test_returns_true_for_existing_name(self, populated_repository):
        """name_exists should return True for existing name."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.name_exists("player")
        assert result is True

    async def test_returns_false_for_nonexistent_name(self, populated_repository):
        """name_exists should return False for nonexistent name."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.name_exists("nonexistent")
        assert result is False

    async def test_case_insensitive_check(self, populated_repository):
        """name_exists should be case-insensitive."""
        await populated_repository.ensure_file_exists()
        result = await populated_repository.name_exists("ADMIN")
        assert result is True


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONRoleRepositoryEdgeCases:
    """Tests for edge cases and error handling."""

    async def test_handles_empty_name(self, repository):
        """Repository should handle role with empty name in file."""
        await repository.ensure_file_exists()
        # Directly write a role with empty name
        with open(repository.file_path, "w", encoding="utf-8") as f:
            json.dump([{"id": "test-id", "name": ""}], f)

        await repository._invalidate_cache()
        await repository._build_name_index()
        # Empty name should not be in cache
        assert "" not in repository._name_cache

    async def test_handles_unicode_name(self, repository):
        """Repository should handle unicode in name."""
        await repository.ensure_file_exists()
        role = create_test_role(name="ロール名_角色")
        result = await repository.create(role)
        assert result.name == "ロール名_角色"

        retrieved = await repository.get_by_name("ロール名_角色")
        assert retrieved is not None

    async def test_handles_special_characters_in_name(self, repository):
        """Repository should handle special characters in name."""
        await repository.ensure_file_exists()
        role = create_test_role(name="role_123-test")
        result = await repository.create(role)
        assert result.name == "role_123-test"

    async def test_get_by_id_after_reload(self, populated_repository):
        """Repository should work after reload."""
        await populated_repository.ensure_file_exists()
        await populated_repository.reload()
        role = await populated_repository.get_by_id("admin")
        assert role is not None

    async def test_create_with_all_permissions(self, repository):
        """Repository should handle role with many permissions."""
        await repository.ensure_file_exists()
        all_perms = [
            Permission.PLAY_GAME,
            Permission.VIEW_ACHIEVEMENTS,
            Permission.VIEW_ALL_USERS,
            Permission.MANAGE_ROLES,
            Permission.ACCESS_DEBUG_MENU,
            Permission.GOD_MODE,
        ]
        role = create_test_role(name="super_role", permissions=all_perms)
        result = await repository.create(role)
        assert len(result.permissions) == 6


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONRoleRepositoryInterfaceCompliance:
    """Tests for IRoleRepository interface compliance."""

    def test_has_get_by_id_method(self, repository):
        """Repository should have get_by_id method."""
        assert hasattr(repository, "get_by_id")
        assert callable(repository.get_by_id)

    def test_has_get_by_name_method(self, repository):
        """Repository should have get_by_name method."""
        assert hasattr(repository, "get_by_name")
        assert callable(repository.get_by_name)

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

    def test_has_exists_method(self, repository):
        """Repository should have exists method."""
        assert hasattr(repository, "exists")
        assert callable(repository.exists)


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONRoleRepositoryUseCases:
    """Tests for common use cases."""

    async def test_full_role_lifecycle(self, repository):
        """Test complete role lifecycle: create, read, update, delete."""
        await repository.ensure_file_exists()

        # Create
        role = create_test_role(name="lifecycle_role")
        created = await repository.create(role)
        assert created.id == role.id

        # Read
        retrieved = await repository.get_by_id(role.id)
        assert retrieved is not None
        assert retrieved.name == "lifecycle_role"

        # Update
        retrieved.description = "Updated description"
        updated = await repository.update(retrieved)
        assert updated.description == "Updated description"

        # Delete
        deleted = await repository.delete(role.id)
        assert deleted is True

        # Verify deleted
        final = await repository.get_by_id(role.id)
        assert final is None

    async def test_permission_management_workflow(self, repository):
        """Test managing permissions on a role."""
        await repository.ensure_file_exists()

        # Create role with basic permissions
        role = create_test_role(
            name="managed_role",
            permissions=[Permission.PLAY_GAME],
        )
        await repository.create(role)

        # Add permissions
        retrieved = await repository.get_by_id(role.id)
        retrieved.permissions.append(Permission.VIEW_ACHIEVEMENTS)
        retrieved.permissions.append(Permission.VIEW_PROGRESS)
        await repository.update(retrieved)

        # Verify permissions
        final = await repository.get_by_id(role.id)
        assert len(final.permissions) == 3
        assert Permission.PLAY_GAME in final.permissions
        assert Permission.VIEW_ACHIEVEMENTS in final.permissions
        assert Permission.VIEW_PROGRESS in final.permissions

    async def test_multiple_repository_instances(self, populated_file):
        """Test multiple repository instances on same file."""
        repo1 = JSONRoleRepository(file_path=populated_file, schema_name=None)
        repo2 = JSONRoleRepository(file_path=populated_file, schema_name=None)

        await repo1.ensure_file_exists()
        await repo2.ensure_file_exists()

        role = await repo1.get_by_id("custom_tester")
        assert role is not None

        # After repo1 modifies, repo2 should see changes after reload
        role.priority = 999
        await repo1.update(role)

        await repo2.reload()
        role_from_repo2 = await repo2.get_by_id("custom_tester")
        assert role_from_repo2.priority == 999

    async def test_system_role_immutability_workflow(self, populated_repository):
        """Test that system roles cannot be deleted but can be updated."""
        await populated_repository.ensure_file_exists()

        # Should not be able to delete system role
        with pytest.raises(RoleProtectedError):
            await populated_repository.delete("admin")

        # But should be able to update it
        role = await populated_repository.get_by_id("admin")
        role.description = "Updated admin description"
        result = await populated_repository.update(role)
        assert result.description == "Updated admin description"
