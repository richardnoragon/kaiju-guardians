"""Permission Service for accounts system.

This module provides the PermissionService class for managing and checking
user permissions in the Kaiju Guardians system.

The PermissionService aggregates permissions from all roles assigned to a user,
provides efficient permission checking with caching, and offers a decorator
for permission-based access control.

Features:
    - Aggregate permissions across all user roles
    - O(1) permission checking with cached permissions
    - Decorator for enforcing permissions on functions/methods
    - Role priority handling for effective role determination
    - Configurable cache with TTL support

Implementation Notes (2025-12-27):
    - Uses asyncio for async compatibility with repository layer
    - Permission cache can be invalidated manually or via TTL
    - Developer role automatically grants all permissions
    - Administrator role grants all non-developer permissions
"""

import asyncio
import functools
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set, TypeVar, Union

from kaiju_guardians.accounts.exceptions import PermissionDeniedError
from kaiju_guardians.accounts.models import Permission, Role, User
from kaiju_guardians.accounts.repositories.interfaces import (
    IRoleRepository,
    IUserRoleRepository,
)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


# Type variable for generic function decorators
F = TypeVar("F", bound=Callable[..., Any])


@dataclass
class CachedPermissions:
    """Cached permission data for a user.

    Attributes:
        user_id: User's unique identifier.
        permissions: Set of permission strings.
        roles: List of Role objects assigned to the user.
        effective_role: The highest priority role for the user.
        cached_at: Timestamp when permissions were cached.
    """

    user_id: str
    permissions: Set[str] = field(default_factory=set)
    roles: List[Role] = field(default_factory=list)
    effective_role: Optional[Role] = None
    cached_at: float = field(default_factory=time.time)


class PermissionService:
    """Service for managing user permissions.

    The PermissionService provides methods for checking user permissions,
    aggregating permissions from multiple roles, and enforcing permission
    requirements through a decorator.

    Attributes:
        _user_role_repository: Repository for user-role assignments.
        _role_repository: Repository for role definitions.
        _cache: Dictionary mapping user_id to CachedPermissions.
        _cache_ttl: Time-to-live for cached permissions in seconds.

    Example:
        ```python
        service = PermissionService(
            user_role_repository=user_role_repo,
            role_repository=role_repo,
            cache_ttl=300,  # 5 minutes
        )

        # Check a single permission
        can_edit = await service.has_permission(user_id, Permission.EDIT_DATABASE)

        # Get all user permissions
        permissions = await service.get_user_permissions(user_id)

        # Use decorator for function-level access control
        @service.require_permission(Permission.ACCESS_CONSOLE)
        async def access_developer_console(user_id: str):
            ...
        ```
    """

    # Special role IDs
    DEVELOPER_ROLE_ID = "developer"
    ADMIN_ROLE_ID = "admin"
    PLAYER_ROLE_ID = "player"

    # All permissions that non-developer roles can have
    ALL_NON_DEVELOPER_PERMISSIONS = frozenset(
        [
            Permission.PLAY_GAME,
            Permission.VIEW_ACHIEVEMENTS,
            Permission.VIEW_PROGRESS,
            Permission.CHANGE_SETTINGS,
            Permission.VIEW_ALL_USERS,
            Permission.MANAGE_ROLES,
            Permission.TOGGLE_FEATURES,
            Permission.VIEW_AUDIT_LOG,
            Permission.SIMULATE_ROLES,
        ]
    )

    # All permissions including developer-only permissions
    ALL_PERMISSIONS = frozenset(
        [
            *ALL_NON_DEVELOPER_PERMISSIONS,
            Permission.ACCESS_DEBUG_MENU,
            Permission.ACCESS_CONSOLE,
            Permission.OVERRIDE_RESTRICTIONS,
            Permission.EDIT_DATABASE,
            Permission.GOD_MODE,
            Permission.SKIP_LEVELS,
            Permission.UNLOCK_ALL,
            Permission.VIEW_DEBUG_OVERLAYS,
        ]
    )

    def __init__(
        self,
        user_role_repository: IUserRoleRepository,
        role_repository: IRoleRepository,
        cache_ttl: float = 300.0,  # 5 minutes default
    ):
        """Initialize the permission service.

        Args:
            user_role_repository: Repository for user-role assignments.
            role_repository: Repository for role definitions.
            cache_ttl: Time-to-live for cached permissions in seconds.
                Set to 0 to disable caching.
        """
        self._user_role_repository = user_role_repository
        self._role_repository = role_repository
        self._cache: Dict[str, CachedPermissions] = {}
        self._cache_ttl = cache_ttl

    async def get_user_permissions(
        self,
        user_id: str,
        use_cache: bool = True,
    ) -> Set[str]:
        """Get all permissions for a user.

        Aggregates permissions from all roles assigned to the user.
        Developer role grants all permissions automatically.

        Args:
            user_id: User's unique identifier.
            use_cache: Whether to use cached permissions if available.

        Returns:
            Set of permission strings.

        Note:
            If the user has no roles, an empty set is returned.
        """
        # Check cache first
        if use_cache and self._is_cache_valid(user_id):
            return self._cache[user_id].permissions.copy()

        # Fetch user roles from repository
        roles = await self._user_role_repository.get_user_roles(user_id)

        # Aggregate permissions from all roles
        permissions: Set[str] = set()
        effective_role: Optional[Role] = None

        for role in roles:
            # Developer role grants all permissions
            if role.id == self.DEVELOPER_ROLE_ID:
                permissions = set(self.ALL_PERMISSIONS)
                effective_role = role
                break

            # Add permissions from this role
            permissions.update(role.permissions)

            # Track highest priority role
            if effective_role is None or role.priority > effective_role.priority:
                effective_role = role

        # Cache the results
        self._cache[user_id] = CachedPermissions(
            user_id=user_id,
            permissions=permissions.copy(),
            roles=list(roles),
            effective_role=effective_role,
            cached_at=time.time(),
        )

        return permissions

    async def has_permission(
        self,
        user_id: str,
        permission: str,
        use_cache: bool = True,
    ) -> bool:
        """Check if a user has a specific permission.

        Args:
            user_id: User's unique identifier.
            permission: Permission to check.
            use_cache: Whether to use cached permissions if available.

        Returns:
            True if user has the permission, False otherwise.
        """
        permissions = await self.get_user_permissions(user_id, use_cache=use_cache)
        return permission in permissions

    async def has_any_permission(
        self,
        user_id: str,
        permissions: List[str],
        use_cache: bool = True,
    ) -> bool:
        """Check if a user has any of the specified permissions.

        Args:
            user_id: User's unique identifier.
            permissions: List of permissions to check.
            use_cache: Whether to use cached permissions if available.

        Returns:
            True if user has at least one of the permissions, False otherwise.
        """
        user_permissions = await self.get_user_permissions(user_id, use_cache=use_cache)
        return bool(user_permissions & set(permissions))

    async def has_all_permissions(
        self,
        user_id: str,
        permissions: List[str],
        use_cache: bool = True,
    ) -> bool:
        """Check if a user has all of the specified permissions.

        Args:
            user_id: User's unique identifier.
            permissions: List of permissions to check.
            use_cache: Whether to use cached permissions if available.

        Returns:
            True if user has all of the permissions, False otherwise.
        """
        user_permissions = await self.get_user_permissions(user_id, use_cache=use_cache)
        return set(permissions).issubset(user_permissions)

    def require_permission(
        self,
        permission: str,
        user_id_param: str = "user_id",
    ) -> Callable[[F], F]:
        """Decorator to enforce permission requirements on a function.

        The decorated function must have a parameter containing the user_id.
        If the user lacks the required permission, PermissionDeniedError is raised.

        Args:
            permission: Required permission.
            user_id_param: Name of the parameter containing the user_id.
                Defaults to "user_id".

        Returns:
            Decorator function.

        Example:
            ```python
            @service.require_permission(Permission.ACCESS_CONSOLE)
            async def open_console(user_id: str):
                ...

            @service.require_permission(Permission.EDIT_DATABASE, "admin_id")
            async def edit_data(admin_id: str, data: dict):
                ...
            ```

        Raises:
            PermissionDeniedError: If user lacks the required permission.
            ValueError: If user_id_param is not found in function arguments.
        """

        def decorator(func: F) -> F:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Get user_id from kwargs or args
                user_id = kwargs.get(user_id_param)

                if user_id is None:
                    # Try to get from positional args using function signature
                    import inspect

                    sig = inspect.signature(func)
                    params = list(sig.parameters.keys())
                    if user_id_param in params:
                        idx = params.index(user_id_param)
                        if idx < len(args):
                            user_id = args[idx]

                if user_id is None:
                    raise ValueError(
                        f"Could not find '{user_id_param}' in function arguments"
                    )

                # Check permission
                if not await self.has_permission(user_id, permission):
                    raise PermissionDeniedError(
                        f"User '{user_id}' lacks required permission: {permission}"
                    )

                return await func(*args, **kwargs)

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                # Get user_id from kwargs or args
                user_id = kwargs.get(user_id_param)

                if user_id is None:
                    # Try to get from positional args using function signature
                    import inspect

                    sig = inspect.signature(func)
                    params = list(sig.parameters.keys())
                    if user_id_param in params:
                        idx = params.index(user_id_param)
                        if idx < len(args):
                            user_id = args[idx]

                if user_id is None:
                    raise ValueError(
                        f"Could not find '{user_id_param}' in function arguments"
                    )

                # Check permission using asyncio.run for sync functions
                loop = asyncio.get_event_loop()
                has_perm = loop.run_until_complete(
                    self.has_permission(user_id, permission)
                )

                if not has_perm:
                    raise PermissionDeniedError(
                        f"User '{user_id}' lacks required permission: {permission}"
                    )

                return func(*args, **kwargs)

            # Return appropriate wrapper based on function type
            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            else:
                return sync_wrapper  # type: ignore

        return decorator

    def require_any_permission(
        self,
        permissions: List[str],
        user_id_param: str = "user_id",
    ) -> Callable[[F], F]:
        """Decorator to enforce that user has any of the required permissions.

        Similar to require_permission but allows multiple alternative permissions.

        Args:
            permissions: List of permissions (user needs at least one).
            user_id_param: Name of the parameter containing the user_id.

        Returns:
            Decorator function.

        Raises:
            PermissionDeniedError: If user lacks all of the permissions.
        """

        def decorator(func: F) -> F:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                user_id = kwargs.get(user_id_param)

                if user_id is None:
                    import inspect

                    sig = inspect.signature(func)
                    params = list(sig.parameters.keys())
                    if user_id_param in params:
                        idx = params.index(user_id_param)
                        if idx < len(args):
                            user_id = args[idx]

                if user_id is None:
                    raise ValueError(
                        f"Could not find '{user_id_param}' in function arguments"
                    )

                if not await self.has_any_permission(user_id, permissions):
                    raise PermissionDeniedError(
                        f"User '{user_id}' lacks any of required permissions: "
                        f"{', '.join(permissions)}"
                    )

                return await func(*args, **kwargs)

            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            else:
                # For sync functions, wrap in asyncio
                @functools.wraps(func)
                def sync_wrapper(*args, **kwargs):
                    user_id = kwargs.get(user_id_param)
                    if user_id is None:
                        import inspect

                        sig = inspect.signature(func)
                        params = list(sig.parameters.keys())
                        if user_id_param in params:
                            idx = params.index(user_id_param)
                            if idx < len(args):
                                user_id = args[idx]

                    if user_id is None:
                        raise ValueError(
                            f"Could not find '{user_id_param}' in function arguments"
                        )

                    loop = asyncio.get_event_loop()
                    has_perm = loop.run_until_complete(
                        self.has_any_permission(user_id, permissions)
                    )

                    if not has_perm:
                        raise PermissionDeniedError(
                            f"User '{user_id}' lacks any of required permissions: "
                            f"{', '.join(permissions)}"
                        )

                    return func(*args, **kwargs)

                return sync_wrapper  # type: ignore

        return decorator

    async def get_effective_role(
        self,
        user_id: str,
        use_cache: bool = True,
    ) -> Optional[Role]:
        """Get the highest priority role for a user.

        The effective role is the role with the highest priority value
        among all roles assigned to the user.

        Args:
            user_id: User's unique identifier.
            use_cache: Whether to use cached data if available.

        Returns:
            Role with highest priority, or None if user has no roles.
        """
        # Check cache first
        if use_cache and self._is_cache_valid(user_id):
            return self._cache[user_id].effective_role

        # Populate cache by getting permissions (which also determines effective role)
        await self.get_user_permissions(user_id, use_cache=False)

        if user_id in self._cache:
            return self._cache[user_id].effective_role

        return None

    async def get_user_roles(
        self,
        user_id: str,
        use_cache: bool = True,
    ) -> List[Role]:
        """Get all roles assigned to a user.

        Args:
            user_id: User's unique identifier.
            use_cache: Whether to use cached data if available.

        Returns:
            List of Role objects assigned to the user.
        """
        # Check cache first
        if use_cache and self._is_cache_valid(user_id):
            return self._cache[user_id].roles.copy()

        # Populate cache
        await self.get_user_permissions(user_id, use_cache=False)

        if user_id in self._cache:
            return self._cache[user_id].roles.copy()

        return []

    async def is_developer(self, user_id: str) -> bool:
        """Check if user has developer role.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user has developer role, False otherwise.
        """
        return await self._user_role_repository.has_role(
            user_id, self.DEVELOPER_ROLE_ID
        )

    async def is_admin(self, user_id: str) -> bool:
        """Check if user has admin role or higher.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user has admin or developer role, False otherwise.
        """
        has_admin = await self._user_role_repository.has_role(
            user_id, self.ADMIN_ROLE_ID
        )
        if has_admin:
            return True
        return await self.is_developer(user_id)

    async def get_missing_permissions(
        self,
        user_id: str,
        required_permissions: List[str],
    ) -> List[str]:
        """Get list of permissions the user is missing.

        Useful for providing feedback about why access was denied.

        Args:
            user_id: User's unique identifier.
            required_permissions: List of required permissions.

        Returns:
            List of permissions the user lacks.
        """
        user_permissions = await self.get_user_permissions(user_id)
        return [p for p in required_permissions if p not in user_permissions]

    def invalidate_cache(self, user_id: Optional[str] = None) -> None:
        """Invalidate cached permissions.

        Args:
            user_id: If specified, only invalidate cache for this user.
                If None, invalidate all cached permissions.
        """
        if user_id:
            self._cache.pop(user_id, None)
        else:
            self._cache.clear()

    def _is_cache_valid(self, user_id: str) -> bool:
        """Check if cached permissions are still valid.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if cache exists and hasn't expired, False otherwise.
        """
        if user_id not in self._cache:
            return False

        if self._cache_ttl <= 0:
            return False

        cached = self._cache[user_id]
        age = time.time() - cached.cached_at
        return age < self._cache_ttl

    async def get_permissions_by_role(self, role_id: str) -> Set[str]:
        """Get all permissions for a specific role.

        Args:
            role_id: Role's unique identifier.

        Returns:
            Set of permissions for the role.
        """
        role = await self._role_repository.get_by_id(role_id)
        if role:
            # Developer role gets all permissions
            if role.id == self.DEVELOPER_ROLE_ID:
                return set(self.ALL_PERMISSIONS)
            return set(role.permissions)
        return set()

    async def compare_permissions(
        self,
        user_id_a: str,
        user_id_b: str,
    ) -> Dict[str, Set[str]]:
        """Compare permissions between two users.

        Args:
            user_id_a: First user's identifier.
            user_id_b: Second user's identifier.

        Returns:
            Dictionary with keys:
            - 'only_a': Permissions only user A has
            - 'only_b': Permissions only user B has
            - 'common': Permissions both users have
        """
        perms_a = await self.get_user_permissions(user_id_a)
        perms_b = await self.get_user_permissions(user_id_b)

        return {
            "only_a": perms_a - perms_b,
            "only_b": perms_b - perms_a,
            "common": perms_a & perms_b,
        }

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about the permission cache.

        Returns:
            Dictionary containing:
            - 'size': Number of cached entries
            - 'ttl': Cache TTL in seconds
            - 'users': List of user IDs in cache
            - 'oldest_age': Age of oldest cache entry in seconds
            - 'newest_age': Age of newest cache entry in seconds
        """
        now = time.time()
        ages = [now - entry.cached_at for entry in self._cache.values()]

        return {
            "size": len(self._cache),
            "ttl": self._cache_ttl,
            "users": list(self._cache.keys()),
            "oldest_age": max(ages) if ages else 0,
            "newest_age": min(ages) if ages else 0,
        }
