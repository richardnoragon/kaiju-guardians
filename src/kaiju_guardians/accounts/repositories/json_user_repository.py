"""JSON User Repository for accounts system.

This module provides the JSON implementation of the user repository.

The JSONUserRepository inherits from both IUserRepository (interface) and
BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to IUserRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.
"""

from pathlib import Path
from typing import Optional

from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import IUserRepository


class JSONUserRepository(IUserRepository, BaseJSONRepository):
    """JSON file-based user repository implementation.

    Attributes:
        file_path: Path to the users JSON file.
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "user",
        backup_count: int = 5,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the users JSON file.
            schema_name: Name of the JSON schema for validation.
            backup_count: Number of backup files to keep.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._username_cache: dict[str, str] = {}

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary."""
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_username_index()

    async def _build_username_index(self) -> None:
        """Build the username to ID index for fast lookups."""
        await self._ensure_cache()
        self._username_cache = {
            item.get("username", "").lower(): item.get("id", "")
            for item in self._cache
            if item.get("username")
        }

    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID.

        Args:
            user_id: User's unique identifier.

        Returns:
            User if found, None otherwise.
        """
        # Call BaseJSONRepository.get_by_id explicitly to avoid MRO issues
        data = await BaseJSONRepository.get_by_id(self, user_id)
        if data:
            return User.from_dict(data)
        return None

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username.

        Args:
            username: Username to search for.

        Returns:
            User if found, None otherwise.
        """
        await self._ensure_cache()
        username_lower = username.lower()
        user_id = self._username_cache.get(username_lower)
        if user_id:
            return await self.get_by_id(user_id)
        return None

    async def create(self, user: User) -> User:
        """Create a new user.

        Args:
            user: User to create.

        Returns:
            Created user.

        Raises:
            DuplicateUsernameError: If username already exists.
        """
        # Check for duplicate username
        existing = await self.get_by_username(user.username)
        if existing:
            from kaiju_guardians.accounts.exceptions import DuplicateUsernameError

            raise DuplicateUsernameError(user.username)

        await self._ensure_cache()
        user_dict = user.to_dict()
        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, user_dict)
        # Update username index
        self._username_cache[user.username.lower()] = user.id
        return user

    async def update(self, user: User) -> Optional[User]:
        """Update an existing user.

        Args:
            user: User with updated data.

        Returns:
            Updated user if found, None otherwise.
        """
        user_dict = user.to_dict()
        # Call BaseJSONRepository.update explicitly
        result = await BaseJSONRepository.update(self, user_dict)
        if result:
            await self._build_username_index()
            return User.from_dict(result)
        return None

    async def delete(self, user_id: str) -> bool:
        """Delete a user.

        Args:
            user_id: User to delete.

        Returns:
            True if deleted, False if not found.
        """
        # Get user first to remove from username cache
        user = await self.get_by_id(user_id)
        if user:
            self._username_cache.pop(user.username.lower(), None)

        # Call BaseJSONRepository.delete explicitly
        return await BaseJSONRepository.delete(self, user_id)

    async def list_all(self) -> list[User]:
        """List all users.

        Returns:
            List of all users.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [User.from_dict(data) for data in data_list]

    async def search(self, query: str) -> list[User]:
        """Search users by username.

        Args:
            query: Search query.

        Returns:
            List of matching users.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        matches = [
            item
            for item in self._cache
            if query_lower in item.get("username", "").lower()
        ]
        return [User.from_dict(data) for data in matches]

    async def get_active_users(self) -> list[User]:
        """Get all active (non-guest, active) users.

        Returns:
            List of active users.
        """
        await self._ensure_cache()
        active = [
            item
            for item in self._cache
            if item.get("is_active", True) and not item.get("is_guest", False)
        ]
        return [User.from_dict(data) for data in active]

    async def get_guest_users(self) -> list[User]:
        """Get all guest users.

        Returns:
            List of guest users.
        """
        await self._ensure_cache()
        guests = [item for item in self._cache if item.get("is_guest", False)]
        return [User.from_dict(data) for data in guests]

    async def username_exists(self, username: str) -> bool:
        """Check if a username already exists.

        Args:
            username: Username to check.

        Returns:
            True if username exists, False otherwise.
        """
        await self._ensure_cache()
        return username.lower() in self._username_cache

    async def exists(self, user_id: str) -> bool:
        """Check if a user exists.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user exists, False otherwise.
        """
        user = await self.get_by_id(user_id)
        return user is not None

    async def count(self) -> int:
        """Get total number of users.

        Returns:
            Total user count.
        """
        await self._ensure_cache()
        return len(self._cache)
