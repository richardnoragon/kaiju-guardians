"""JSON Role Repository for accounts system.

This module provides the JSON implementation of the role repository.

The JSONRoleRepository inherits from both IRoleRepository (interface) and
BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to IRoleRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.

Features:
    - System role protection (cannot delete system roles)
    - Name-based index for O(1) lookups
    - Case-insensitive name matching
    - Duplicate name prevention
    - Priority-based role ordering

Implementation Notes (2025-12-27):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - Name index maps lowercase names to role IDs for fast lookups
    - System roles (is_system_role=True) cannot be deleted
    - Name uniqueness enforced on create (case-insensitive)
"""

from pathlib import Path
from typing import Optional

from kaiju_guardians.accounts.exceptions import RoleProtectedError
from kaiju_guardians.accounts.models import Role
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import IRoleRepository


class DuplicateRoleNameError(Exception):
    """Raised when attempting to create a role with a name that already exists."""

    def __init__(self, name: str):
        """Initialize the exception.

        Args:
            name: The duplicate role name.
        """
        self.name = name
        super().__init__(f"Role with name '{name}' already exists")


class JSONRoleRepository(IRoleRepository, BaseJSONRepository):
    """JSON file-based role repository implementation.

    This repository stores role data in a JSON file and provides CRUD
    operations with additional features like name indexing and system
    role protection.

    Attributes:
        file_path: Path to the roles JSON file.
        _name_cache: Index mapping lowercase names to role IDs.

    Example:
        ```python
        repo = JSONRoleRepository(
            file_path=Path("data/roles.json"),
            schema_name="role",
        )
        await repo.ensure_file_exists()

        # Create a role
        role = Role(id="admin", name="Administrator", is_system_role=True)
        await repo.create(role)

        # Get by name
        admin = await repo.get_by_name("administrator")
        ```
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "role",
        backup_count: int = 5,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the roles JSON file.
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

        Maps lowercase role names to their IDs. Called after file load
        and after operations that may change role names.
        """
        await self._ensure_cache()
        self._name_cache = {
            item.get("name", "").lower(): item.get("id", "")
            for item in self._cache
            if item.get("name")
        }

    async def get_by_id(self, role_id: str) -> Optional[Role]:
        """Get role by ID.

        Args:
            role_id: Role's unique identifier.

        Returns:
            Role if found, None otherwise.
        """
        # Call BaseJSONRepository.get_by_id explicitly to avoid MRO issues
        data = await BaseJSONRepository.get_by_id(self, role_id)
        if data:
            return Role.from_dict(data)
        return None

    async def get_by_name(self, name: str) -> Optional[Role]:
        """Get role by name (case-insensitive).

        Uses the name index for O(1) lookups.

        Args:
            name: Role name to search for.

        Returns:
            Role if found, None otherwise.
        """
        await self._ensure_cache()
        name_lower = name.lower()
        role_id = self._name_cache.get(name_lower)
        if role_id:
            return await self.get_by_id(role_id)
        return None

    async def create(self, role: Role) -> Role:
        """Create a new role.

        Validates that the role name is unique (case-insensitive)
        before creating.

        Args:
            role: Role to create.

        Returns:
            Created role.

        Raises:
            DuplicateRoleNameError: If a role with the same name exists.
        """
        # Check for duplicate name
        existing = await self.get_by_name(role.name)
        if existing:
            raise DuplicateRoleNameError(role.name)

        await self._ensure_cache()
        role_dict = role.to_dict()
        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, role_dict)
        # Update name index
        self._name_cache[role.name.lower()] = role.id
        return role

    async def update(self, role: Role) -> Optional[Role]:
        """Update an existing role.

        Rebuilds the name index after update to account for
        potential name changes.

        Args:
            role: Role with updated data.

        Returns:
            Updated role if found, None otherwise.
        """
        role_dict = role.to_dict()
        # Call BaseJSONRepository.update explicitly
        result = await BaseJSONRepository.update(self, role_dict)
        if result:
            await self._build_name_index()
            return Role.from_dict(result)
        return None

    async def delete(self, role_id: str) -> bool:
        """Delete a role.

        System roles (is_system_role=True) cannot be deleted.

        Args:
            role_id: Role to delete.

        Returns:
            True if deleted, False if not found.

        Raises:
            RoleProtectedError: If attempting to delete a system role.
        """
        # Check if role is a system role
        role = await self.get_by_id(role_id)
        if role:
            if role.is_system_role:
                raise RoleProtectedError(f"Cannot delete system role: {role.name}")
            # Remove from name cache
            self._name_cache.pop(role.name.lower(), None)

        # Call BaseJSONRepository.delete explicitly
        return await BaseJSONRepository.delete(self, role_id)

    async def list_all(self) -> list[Role]:
        """List all roles.

        Returns:
            List of all roles.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [Role.from_dict(data) for data in data_list]

    async def exists(self, role_id: str) -> bool:
        """Check if a role exists.

        Args:
            role_id: Role's unique identifier.

        Returns:
            True if role exists, False otherwise.
        """
        role = await self.get_by_id(role_id)
        return role is not None

    # --- Additional Helper Methods ---

    async def get_system_roles(self) -> list[Role]:
        """Get all system roles.

        Returns:
            List of roles where is_system_role is True.
        """
        await self._ensure_cache()
        system_roles = [
            item for item in self._cache if item.get("is_system_role", False)
        ]
        return [Role.from_dict(data) for data in system_roles]

    async def get_custom_roles(self) -> list[Role]:
        """Get all custom (non-system) roles.

        Returns:
            List of roles where is_system_role is False.
        """
        await self._ensure_cache()
        custom_roles = [
            item for item in self._cache if not item.get("is_system_role", False)
        ]
        return [Role.from_dict(data) for data in custom_roles]

    async def get_roles_by_priority(self, min_priority: int = 0) -> list[Role]:
        """Get roles with priority at or above a minimum level.

        Args:
            min_priority: Minimum priority level (inclusive).

        Returns:
            List of roles with priority >= min_priority, sorted by priority descending.
        """
        await self._ensure_cache()
        matching = [
            item for item in self._cache if item.get("priority", 0) >= min_priority
        ]
        # Sort by priority descending
        matching.sort(key=lambda x: x.get("priority", 0), reverse=True)
        return [Role.from_dict(data) for data in matching]

    async def name_exists(self, name: str) -> bool:
        """Check if a role name already exists (case-insensitive).

        Args:
            name: Role name to check.

        Returns:
            True if name exists, False otherwise.
        """
        await self._ensure_cache()
        return name.lower() in self._name_cache

    async def count(self) -> int:
        """Get total number of roles.

        Returns:
            Total role count.
        """
        await self._ensure_cache()
        return len(self._cache)

    async def get_highest_priority_role(self) -> Optional[Role]:
        """Get the role with the highest priority.

        Returns:
            Role with highest priority, or None if no roles exist.
        """
        await self._ensure_cache()
        if not self._cache:
            return None

        highest = max(self._cache, key=lambda x: x.get("priority", 0))
        return Role.from_dict(highest)

    async def search(self, query: str) -> list[Role]:
        """Search roles by name (case-insensitive substring match).

        Args:
            query: Search query.

        Returns:
            List of roles whose name contains the query.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        matches = [
            item for item in self._cache if query_lower in item.get("name", "").lower()
        ]
        return [Role.from_dict(data) for data in matches]

    async def get_roles_with_permission(self, permission: str) -> list[Role]:
        """Get all roles that have a specific permission.

        Args:
            permission: Permission identifier to search for.

        Returns:
            List of roles containing the permission.
        """
        await self._ensure_cache()
        matching = [
            item for item in self._cache if permission in item.get("permissions", [])
        ]
        return [Role.from_dict(data) for data in matching]
