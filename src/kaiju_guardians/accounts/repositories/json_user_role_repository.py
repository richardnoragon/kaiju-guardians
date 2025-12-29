"""JSON UserRole Repository for accounts system.

This module provides the JSON implementation of the user-role repository.

The JSONUserRoleRepository manages user-role assignments, enabling role-based
access control in the Kaiju Guardians system. It handles assignment, removal,
and querying of user-role relationships.

The repository inherits from both IUserRoleRepository (interface) and
BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to IUserRoleRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.

Features:
    - Role assignment with optional assigned_by tracking
    - Role removal with developer role protection
    - User-index for O(1) lookups by user_id
    - Role-index for O(1) lookups by role_id
    - Duplicate assignment prevention

Implementation Notes (2025-12-27):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - User index maps user_id to list of role_ids for fast lookups
    - Role index maps role_id to list of user_ids for fast lookups
    - Developer role cannot be removed (protection for system stability)
    - Assignments are unique by (user_id, role_id) pair
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from kaiju_guardians.accounts.models import Role, User, UserRole
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import IUserRoleRepository


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class DuplicateAssignmentError(Exception):
    """Raised when attempting to assign a role that is already assigned to a user.

    Attributes:
        user_id: The user's unique identifier.
        role_id: The role's unique identifier.
    """

    def __init__(self, user_id: str, role_id: str):
        """Initialize the exception.

        Args:
            user_id: The user's unique identifier.
            role_id: The role's unique identifier.
        """
        self.user_id = user_id
        self.role_id = role_id
        super().__init__(f"Role '{role_id}' is already assigned to user '{user_id}'")


class RoleAssignmentNotFoundError(Exception):
    """Raised when a role assignment is not found.

    Attributes:
        user_id: The user's unique identifier.
        role_id: The role's unique identifier.
    """

    def __init__(self, user_id: str, role_id: str):
        """Initialize the exception.

        Args:
            user_id: The user's unique identifier.
            role_id: The role's unique identifier.
        """
        self.user_id = user_id
        self.role_id = role_id
        super().__init__(f"Role '{role_id}' is not assigned to user '{user_id}'")


class DeveloperRoleProtectedError(Exception):
    """Raised when attempting to remove the developer role from a user.

    The developer role is protected and cannot be removed to ensure
    system stability and prevent lockout scenarios.

    Attributes:
        user_id: The user's unique identifier.
    """

    def __init__(self, user_id: str):
        """Initialize the exception.

        Args:
            user_id: The user's unique identifier.
        """
        self.user_id = user_id
        super().__init__(
            f"Cannot remove developer role from user '{user_id}'. "
            "Developer role is protected."
        )


class JSONUserRoleRepository(IUserRoleRepository, BaseJSONRepository):
    """JSON file-based user-role repository implementation.

    This repository manages user-role assignments in a JSON file and provides
    operations for assigning, removing, and querying role assignments.

    Attributes:
        file_path: Path to the user_roles JSON file.
        _user_index: Index mapping user_ids to lists of role_ids.
        _role_index: Index mapping role_ids to lists of user_ids.
        _user_repository: Optional reference to user repository for lookups.
        _role_repository: Optional reference to role repository for lookups.

    Example:
        ```python
        repo = JSONUserRoleRepository(
            file_path=Path("data/user_roles.json"),
            schema_name="user_role",
        )
        await repo.ensure_file_exists()

        # Assign a role to a user
        assignment = await repo.assign_role(
            user_id="user-123",
            role_id="admin",
            assigned_by="admin-user"
        )

        # Check if user has a role
        has_admin = await repo.has_role("user-123", "admin")

        # Get all roles for a user
        roles = await repo.get_user_roles("user-123")
        ```
    """

    # Developer role ID constant for protection checks
    DEVELOPER_ROLE_ID = "developer"

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "user_role",
        backup_count: int = 5,
        user_repository: Optional["JSONUserRoleRepository"] = None,
        role_repository: Optional["JSONUserRoleRepository"] = None,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the user_roles JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
            user_repository: Optional user repository for user lookups.
            role_repository: Optional role repository for role lookups.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._user_index: dict[str, list[str]] = {}  # user_id -> [role_ids]
        self._role_index: dict[str, list[str]] = {}  # role_id -> [user_ids]
        self._assignment_index: dict[str, str] = (
            {}
        )  # "user_id:role_id" -> assignment_id
        self._user_repository = user_repository
        self._role_repository = role_repository

    def set_user_repository(self, user_repository) -> None:
        """Set the user repository for user lookups.

        Args:
            user_repository: User repository instance.
        """
        self._user_repository = user_repository

    def set_role_repository(self, role_repository) -> None:
        """Set the role repository for role lookups.

        Args:
            role_repository: Role repository instance.
        """
        self._role_repository = role_repository

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds the indexes after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_indexes()

    async def _build_indexes(self) -> None:
        """Build the user and role indexes for fast lookups.

        Creates three indexes:
        - _user_index: Maps user_id to list of role_ids
        - _role_index: Maps role_id to list of user_ids
        - _assignment_index: Maps "user_id:role_id" to assignment id

        Called after file load and after operations that modify assignments.
        """
        await self._ensure_cache()

        # Reset indexes
        self._user_index = {}
        self._role_index = {}
        self._assignment_index = {}

        for item in self._cache:
            user_id = item.get("user_id", "")
            role_id = item.get("role_id", "")
            assignment_id = item.get("id", "")

            if user_id and role_id:
                # Update user index
                if user_id not in self._user_index:
                    self._user_index[user_id] = []
                if role_id not in self._user_index[user_id]:
                    self._user_index[user_id].append(role_id)

                # Update role index
                if role_id not in self._role_index:
                    self._role_index[role_id] = []
                if user_id not in self._role_index[role_id]:
                    self._role_index[role_id].append(user_id)

                # Update assignment index
                key = f"{user_id}:{role_id}"
                self._assignment_index[key] = assignment_id

    async def assign_role(
        self,
        user_id: str,
        role_id: str,
        assigned_by: Optional[str] = None,
    ) -> UserRole:
        """Assign a role to a user.

        Creates a new user-role assignment if one doesn't already exist.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.
            assigned_by: User who assigned the role (optional).

        Returns:
            UserRole assignment object.

        Raises:
            DuplicateAssignmentError: If the role is already assigned to the user.
        """
        await self._ensure_cache()

        # Check for duplicate assignment
        if await self.has_role(user_id, role_id):
            raise DuplicateAssignmentError(user_id, role_id)

        # Create the assignment
        assignment = UserRole(
            id=str(uuid.uuid4()),
            user_id=user_id,
            role_id=role_id,
            assigned_at=_utcnow(),
            assigned_by=assigned_by,
        )

        assignment_dict = assignment.to_dict()

        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, assignment_dict)

        # Update indexes
        if user_id not in self._user_index:
            self._user_index[user_id] = []
        self._user_index[user_id].append(role_id)

        if role_id not in self._role_index:
            self._role_index[role_id] = []
        self._role_index[role_id].append(user_id)

        key = f"{user_id}:{role_id}"
        self._assignment_index[key] = assignment.id

        return assignment

    async def remove_role(self, user_id: str, role_id: str) -> bool:
        """Remove a role from a user.

        The developer role cannot be removed to ensure system stability.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.

        Returns:
            True if removed, False if not found.

        Raises:
            DeveloperRoleProtectedError: If attempting to remove the developer role.
        """
        # Check for developer role protection
        if role_id == self.DEVELOPER_ROLE_ID:
            raise DeveloperRoleProtectedError(user_id)

        await self._ensure_cache()

        # Find the assignment
        key = f"{user_id}:{role_id}"
        assignment_id = self._assignment_index.get(key)

        if not assignment_id:
            return False

        # Delete the assignment using BaseJSONRepository
        deleted = await BaseJSONRepository.delete(self, assignment_id)

        if deleted:
            # Update indexes
            if user_id in self._user_index:
                if role_id in self._user_index[user_id]:
                    self._user_index[user_id].remove(role_id)
                if not self._user_index[user_id]:
                    del self._user_index[user_id]

            if role_id in self._role_index:
                if user_id in self._role_index[role_id]:
                    self._role_index[role_id].remove(user_id)
                if not self._role_index[role_id]:
                    del self._role_index[role_id]

            self._assignment_index.pop(key, None)

        return deleted

    async def get_user_roles(self, user_id: str) -> list[Role]:
        """Get all roles for a user.

        Returns Role objects if role_repository is set, otherwise returns
        minimal Role objects with only the ID populated.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of Role objects assigned to the user.
        """
        await self._ensure_cache()

        role_ids = self._user_index.get(user_id, [])

        if not role_ids:
            return []

        # If we have a role repository, fetch full role objects
        if self._role_repository:
            roles = []
            for role_id in role_ids:
                role = await self._role_repository.get_by_id(role_id)
                if role:
                    roles.append(role)
            return roles

        # Otherwise, return minimal Role objects with just the ID
        return [Role(id=role_id, name=role_id) for role_id in role_ids]

    async def get_users_with_role(self, role_id: str) -> list[User]:
        """Get all users with a specific role.

        Returns User objects if user_repository is set, otherwise returns
        minimal User objects with only the ID populated.

        Args:
            role_id: Role's unique identifier.

        Returns:
            List of User objects with the specified role.
        """
        await self._ensure_cache()

        user_ids = self._role_index.get(role_id, [])

        if not user_ids:
            return []

        # If we have a user repository, fetch full user objects
        if self._user_repository:
            users = []
            for user_id in user_ids:
                user = await self._user_repository.get_by_id(user_id)
                if user:
                    users.append(user)
            return users

        # Otherwise, return minimal User objects with just the ID
        return [User(id=user_id, username=user_id) for user_id in user_ids]

    async def list_all(self) -> list[UserRole]:
        """List all user-role assignments.

        Returns:
            List of all UserRole assignments.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [UserRole.from_dict(data) for data in data_list]

    async def has_role(self, user_id: str, role_id: str) -> bool:
        """Check if a user has a specific role.

        Uses the assignment index for O(1) lookup.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.

        Returns:
            True if user has the role, False otherwise.
        """
        await self._ensure_cache()
        key = f"{user_id}:{role_id}"
        return key in self._assignment_index

    # --- Additional Helper Methods ---

    async def get_assignment(
        self,
        user_id: str,
        role_id: str,
    ) -> Optional[UserRole]:
        """Get a specific user-role assignment.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.

        Returns:
            UserRole if found, None otherwise.
        """
        await self._ensure_cache()
        key = f"{user_id}:{role_id}"
        assignment_id = self._assignment_index.get(key)

        if not assignment_id:
            return None

        data = await BaseJSONRepository.get_by_id(self, assignment_id)
        if data:
            return UserRole.from_dict(data)
        return None

    async def get_user_role_ids(self, user_id: str) -> list[str]:
        """Get list of role IDs for a user.

        Faster than get_user_roles() when you only need the IDs.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of role IDs assigned to the user.
        """
        await self._ensure_cache()
        return self._user_index.get(user_id, []).copy()

    async def get_role_user_ids(self, role_id: str) -> list[str]:
        """Get list of user IDs with a specific role.

        Faster than get_users_with_role() when you only need the IDs.

        Args:
            role_id: Role's unique identifier.

        Returns:
            List of user IDs with the specified role.
        """
        await self._ensure_cache()
        return self._role_index.get(role_id, []).copy()

    async def count(self) -> int:
        """Get total number of role assignments.

        Returns:
            Total assignment count.
        """
        await self._ensure_cache()
        return len(self._cache)

    async def count_user_roles(self, user_id: str) -> int:
        """Get number of roles assigned to a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of roles assigned to the user.
        """
        await self._ensure_cache()
        return len(self._user_index.get(user_id, []))

    async def count_role_users(self, role_id: str) -> int:
        """Get number of users with a specific role.

        Args:
            role_id: Role's unique identifier.

        Returns:
            Number of users with the role.
        """
        await self._ensure_cache()
        return len(self._role_index.get(role_id, []))

    async def remove_all_roles(self, user_id: str) -> int:
        """Remove all roles from a user (except developer role).

        The developer role cannot be removed to ensure system stability.

        Args:
            user_id: User's unique identifier.

        Returns:
            Number of roles removed.
        """
        await self._ensure_cache()

        role_ids = self._user_index.get(user_id, []).copy()
        removed_count = 0

        for role_id in role_ids:
            # Skip developer role (protected)
            if role_id == self.DEVELOPER_ROLE_ID:
                continue
            if await self.remove_role(user_id, role_id):
                removed_count += 1

        return removed_count

    async def remove_role_from_all_users(self, role_id: str) -> int:
        """Remove a role from all users.

        The developer role cannot be removed to ensure system stability.

        Args:
            role_id: Role's unique identifier.

        Returns:
            Number of users the role was removed from.

        Raises:
            DeveloperRoleProtectedError: If attempting to remove the developer role.
        """
        # Check for developer role protection
        if role_id == self.DEVELOPER_ROLE_ID:
            raise DeveloperRoleProtectedError("all users")

        await self._ensure_cache()

        user_ids = self._role_index.get(role_id, []).copy()
        removed_count = 0

        for user_id in user_ids:
            if await self.remove_role(user_id, role_id):
                removed_count += 1

        return removed_count

    async def get_assignments_by_assigner(
        self,
        assigned_by: str,
    ) -> list[UserRole]:
        """Get all assignments made by a specific user.

        Args:
            assigned_by: User ID of the assigner.

        Returns:
            List of UserRole assignments made by the user.
        """
        await self._ensure_cache()
        assignments = [
            item for item in self._cache if item.get("assigned_by") == assigned_by
        ]
        return [UserRole.from_dict(data) for data in assignments]

    async def get_recent_assignments(
        self,
        limit: int = 10,
    ) -> list[UserRole]:
        """Get the most recent role assignments.

        Args:
            limit: Maximum number of assignments to return.

        Returns:
            List of UserRole assignments, newest first.
        """
        await self._ensure_cache()

        # Sort by assigned_at descending
        sorted_items = sorted(
            self._cache,
            key=lambda x: x.get("assigned_at", ""),
            reverse=True,
        )

        return [UserRole.from_dict(data) for data in sorted_items[:limit]]

    async def search_by_user(self, query: str) -> list[UserRole]:
        """Search assignments by user ID (substring match).

        Args:
            query: Search query for user_id.

        Returns:
            List of matching UserRole assignments.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        matches = [
            item
            for item in self._cache
            if query_lower in item.get("user_id", "").lower()
        ]
        return [UserRole.from_dict(data) for data in matches]

    async def exists(self, assignment_id: str) -> bool:
        """Check if an assignment exists by ID.

        Args:
            assignment_id: Assignment's unique identifier.

        Returns:
            True if assignment exists, False otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, assignment_id)
        return data is not None

    async def get_by_id(self, assignment_id: str) -> Optional[UserRole]:
        """Get assignment by ID.

        Args:
            assignment_id: Assignment's unique identifier.

        Returns:
            UserRole if found, None otherwise.
        """
        data = await BaseJSONRepository.get_by_id(self, assignment_id)
        if data:
            return UserRole.from_dict(data)
        return None

    async def clear_all_assignments(self) -> int:
        """Clear all role assignments from the repository.

        Returns:
            Number of assignments removed.
        """
        await self._ensure_cache()
        count = len(self._cache)

        await BaseJSONRepository.clear(self)

        # Reset indexes
        self._user_index = {}
        self._role_index = {}
        self._assignment_index = {}

        return count
