"""Unit tests for PermissionService.

This module provides comprehensive unit tests for the PermissionService,
including tests for permission aggregation, caching, decorators, and
role-based access control.

Test Coverage:
    - Service initialization and configuration
    - Permission aggregation from multiple roles
    - Permission checking (single, any, all)
    - Effective role determination
    - Permission caching with TTL
    - require_permission decorator
    - require_any_permission decorator
    - Cache invalidation
    - Developer and admin role checks
    - Edge cases and error handling
"""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.exceptions import PermissionDeniedError
from kaiju_guardians.accounts.models import Permission, Role
from kaiju_guardians.accounts.services.permission_service import (
    CachedPermissions,
    PermissionService,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_user_role_repository():
    """Create a mock user role repository."""
    repo = AsyncMock()
    repo.get_user_roles = AsyncMock(return_value=[])
    repo.has_role = AsyncMock(return_value=False)
    return repo


@pytest.fixture
def mock_role_repository():
    """Create a mock role repository."""
    repo = AsyncMock()
    repo.get_by_id = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def permission_service(mock_user_role_repository, mock_role_repository):
    """Create a PermissionService instance with mocked dependencies."""
    return PermissionService(
        user_role_repository=mock_user_role_repository,
        role_repository=mock_role_repository,
        cache_ttl=300.0,
    )


@pytest.fixture
def player_role():
    """Create a basic player role."""
    return Role(
        id="player",
        name="Player",
        permissions=[
            Permission.PLAY_GAME,
            Permission.VIEW_ACHIEVEMENTS,
            Permission.VIEW_PROGRESS,
        ],
        is_system_role=True,
        priority=10,
    )


@pytest.fixture
def admin_role():
    """Create an admin role."""
    return Role(
        id="admin",
        name="Administrator",
        permissions=[
            Permission.PLAY_GAME,
            Permission.VIEW_ACHIEVEMENTS,
            Permission.VIEW_PROGRESS,
            Permission.VIEW_ALL_USERS,
            Permission.MANAGE_ROLES,
            Permission.TOGGLE_FEATURES,
            Permission.VIEW_AUDIT_LOG,
            Permission.SIMULATE_ROLES,
        ],
        is_system_role=True,
        priority=100,
    )


@pytest.fixture
def developer_role():
    """Create a developer role."""
    return Role(
        id="developer",
        name="Developer",
        permissions=[Permission.ACCESS_DEBUG_MENU, Permission.ACCESS_CONSOLE],
        is_system_role=True,
        priority=1000,
    )


# =============================================================================
# Test: _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for the _utcnow helper function."""

    def test_utcnow_returns_datetime(self):
        """Test that _utcnow returns a datetime object."""
        result = _utcnow()
        from datetime import datetime

        assert isinstance(result, datetime)

    def test_utcnow_has_timezone_info(self):
        """Test that _utcnow returns timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_utcnow_is_utc(self):
        """Test that _utcnow returns UTC time."""
        from datetime import timezone

        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test: CachedPermissions
# =============================================================================


class TestCachedPermissions:
    """Tests for the CachedPermissions dataclass."""

    def test_cached_permissions_creation(self):
        """Test creating CachedPermissions."""
        cached = CachedPermissions(
            user_id="user-123",
            permissions={Permission.PLAY_GAME, Permission.VIEW_PROGRESS},
        )

        assert cached.user_id == "user-123"
        assert Permission.PLAY_GAME in cached.permissions
        assert Permission.VIEW_PROGRESS in cached.permissions
        assert cached.roles == []
        assert cached.effective_role is None
        assert cached.cached_at > 0

    def test_cached_permissions_with_role(self, player_role):
        """Test CachedPermissions with roles."""
        cached = CachedPermissions(
            user_id="user-123",
            permissions=set(player_role.permissions),
            roles=[player_role],
            effective_role=player_role,
        )

        assert cached.roles == [player_role]
        assert cached.effective_role == player_role


# =============================================================================
# Test: PermissionService Initialization
# =============================================================================


class TestPermissionServiceInit:
    """Tests for PermissionService initialization."""

    def test_init_with_defaults(self, mock_user_role_repository, mock_role_repository):
        """Test initialization with default values."""
        service = PermissionService(
            user_role_repository=mock_user_role_repository,
            role_repository=mock_role_repository,
        )

        assert service._user_role_repository == mock_user_role_repository
        assert service._role_repository == mock_role_repository
        assert service._cache_ttl == 300.0
        assert service._cache == {}

    def test_init_with_custom_ttl(
        self, mock_user_role_repository, mock_role_repository
    ):
        """Test initialization with custom cache TTL."""
        service = PermissionService(
            user_role_repository=mock_user_role_repository,
            role_repository=mock_role_repository,
            cache_ttl=600.0,
        )

        assert service._cache_ttl == 600.0

    def test_init_with_zero_ttl_disables_cache(
        self, mock_user_role_repository, mock_role_repository
    ):
        """Test that TTL of 0 disables caching."""
        service = PermissionService(
            user_role_repository=mock_user_role_repository,
            role_repository=mock_role_repository,
            cache_ttl=0,
        )

        assert service._cache_ttl == 0


# =============================================================================
# Test: get_user_permissions
# =============================================================================


class TestGetUserPermissions:
    """Tests for get_user_permissions method."""

    @pytest.mark.asyncio
    async def test_get_permissions_empty_roles(self, permission_service):
        """Test getting permissions for user with no roles."""
        permissions = await permission_service.get_user_permissions("user-123")

        assert permissions == set()

    @pytest.mark.asyncio
    async def test_get_permissions_single_role(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test getting permissions for user with single role."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        permissions = await permission_service.get_user_permissions("user-123")

        assert Permission.PLAY_GAME in permissions
        assert Permission.VIEW_ACHIEVEMENTS in permissions
        assert Permission.VIEW_PROGRESS in permissions
        assert len(permissions) == 3

    @pytest.mark.asyncio
    async def test_get_permissions_multiple_roles(
        self,
        permission_service,
        player_role,
        admin_role,
        mock_user_role_repository,
    ):
        """Test aggregating permissions from multiple roles."""
        mock_user_role_repository.get_user_roles.return_value = [
            player_role,
            admin_role,
        ]

        permissions = await permission_service.get_user_permissions("user-123")

        # Should have all permissions from both roles
        assert Permission.PLAY_GAME in permissions
        assert Permission.VIEW_ALL_USERS in permissions
        assert Permission.MANAGE_ROLES in permissions

    @pytest.mark.asyncio
    async def test_get_permissions_developer_role_grants_all(
        self,
        permission_service,
        developer_role,
        mock_user_role_repository,
    ):
        """Test that developer role grants all permissions."""
        mock_user_role_repository.get_user_roles.return_value = [developer_role]

        permissions = await permission_service.get_user_permissions("user-123")

        # Developer should have all permissions
        assert permissions == set(PermissionService.ALL_PERMISSIONS)

    @pytest.mark.asyncio
    async def test_get_permissions_caches_result(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test that permissions are cached."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        # First call
        await permission_service.get_user_permissions("user-123")
        # Second call
        await permission_service.get_user_permissions("user-123")

        # Should only call repository once due to caching
        assert mock_user_role_repository.get_user_roles.call_count == 1

    @pytest.mark.asyncio
    async def test_get_permissions_bypass_cache(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test bypassing cache with use_cache=False."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        # First call
        await permission_service.get_user_permissions("user-123")
        # Second call bypassing cache
        await permission_service.get_user_permissions("user-123", use_cache=False)

        # Should call repository twice
        assert mock_user_role_repository.get_user_roles.call_count == 2


# =============================================================================
# Test: has_permission
# =============================================================================


class TestHasPermission:
    """Tests for has_permission method."""

    @pytest.mark.asyncio
    async def test_has_permission_true(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_permission returns True for granted permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_permission(
            "user-123", Permission.PLAY_GAME
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_has_permission_false(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_permission returns False for denied permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_permission(
            "user-123", Permission.ACCESS_CONSOLE
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_has_permission_no_roles(self, permission_service):
        """Test has_permission returns False for user with no roles."""
        result = await permission_service.has_permission(
            "user-123", Permission.PLAY_GAME
        )

        assert result is False


# =============================================================================
# Test: has_any_permission
# =============================================================================


class TestHasAnyPermission:
    """Tests for has_any_permission method."""

    @pytest.mark.asyncio
    async def test_has_any_permission_true(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_any_permission returns True when user has one permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_any_permission(
            "user-123",
            [Permission.ACCESS_CONSOLE, Permission.PLAY_GAME],
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_has_any_permission_false(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_any_permission returns False when user lacks all permissions."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_any_permission(
            "user-123",
            [Permission.ACCESS_CONSOLE, Permission.EDIT_DATABASE],
        )

        assert result is False


# =============================================================================
# Test: has_all_permissions
# =============================================================================


class TestHasAllPermissions:
    """Tests for has_all_permissions method."""

    @pytest.mark.asyncio
    async def test_has_all_permissions_true(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_all_permissions returns True when user has all permissions."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_all_permissions(
            "user-123",
            [Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_has_all_permissions_false(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test has_all_permissions returns False when user lacks one permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        result = await permission_service.has_all_permissions(
            "user-123",
            [Permission.PLAY_GAME, Permission.ACCESS_CONSOLE],
        )

        assert result is False


# =============================================================================
# Test: require_permission Decorator
# =============================================================================


class TestRequirePermissionDecorator:
    """Tests for require_permission decorator."""

    @pytest.mark.asyncio
    async def test_require_permission_allows_access(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator allows access when user has permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_permission(Permission.PLAY_GAME)
        async def play_game(user_id: str):
            return "Playing game!"

        result = await play_game("user-123")
        assert result == "Playing game!"

    @pytest.mark.asyncio
    async def test_require_permission_denies_access(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator raises PermissionDeniedError when user lacks permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_permission(Permission.ACCESS_CONSOLE)
        async def access_console(user_id: str):
            return "Console access!"

        with pytest.raises(PermissionDeniedError):
            await access_console("user-123")

    @pytest.mark.asyncio
    async def test_require_permission_custom_param_name(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator with custom user_id parameter name."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_permission(
            Permission.PLAY_GAME, user_id_param="player_id"
        )
        async def play_game(player_id: str, level: int):
            return f"Playing level {level}!"

        result = await play_game("user-123", 5)
        assert result == "Playing level 5!"

    @pytest.mark.asyncio
    async def test_require_permission_positional_arg(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator with user_id as positional argument."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_permission(Permission.PLAY_GAME)
        async def play_game(user_id: str):
            return "Playing!"

        # Pass user_id as positional arg
        result = await play_game("user-123")
        assert result == "Playing!"

    @pytest.mark.asyncio
    async def test_require_permission_missing_param_raises_error(
        self, permission_service
    ):
        """Test decorator raises ValueError when user_id param is missing."""

        @permission_service.require_permission(Permission.PLAY_GAME)
        async def play_game(game_id: str):
            return "Playing!"

        with pytest.raises(ValueError, match="Could not find 'user_id'"):
            await play_game("game-1")


# =============================================================================
# Test: require_any_permission Decorator
# =============================================================================


class TestRequireAnyPermissionDecorator:
    """Tests for require_any_permission decorator."""

    @pytest.mark.asyncio
    async def test_require_any_permission_allows_with_one(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator allows access when user has at least one permission."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_any_permission(
            [Permission.ACCESS_CONSOLE, Permission.PLAY_GAME]
        )
        async def some_action(user_id: str):
            return "Action done!"

        result = await some_action("user-123")
        assert result == "Action done!"

    @pytest.mark.asyncio
    async def test_require_any_permission_denies_with_none(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test decorator denies access when user has no required permissions."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        @permission_service.require_any_permission(
            [Permission.ACCESS_CONSOLE, Permission.EDIT_DATABASE]
        )
        async def admin_action(user_id: str):
            return "Admin action!"

        with pytest.raises(PermissionDeniedError):
            await admin_action("user-123")


# =============================================================================
# Test: get_effective_role
# =============================================================================


class TestGetEffectiveRole:
    """Tests for get_effective_role method."""

    @pytest.mark.asyncio
    async def test_get_effective_role_single_role(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test effective role with single role."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        effective = await permission_service.get_effective_role("user-123")

        assert effective == player_role

    @pytest.mark.asyncio
    async def test_get_effective_role_highest_priority(
        self,
        permission_service,
        player_role,
        admin_role,
        mock_user_role_repository,
    ):
        """Test effective role is highest priority role."""
        mock_user_role_repository.get_user_roles.return_value = [
            player_role,
            admin_role,
        ]

        effective = await permission_service.get_effective_role("user-123")

        assert effective == admin_role
        assert effective.priority > player_role.priority

    @pytest.mark.asyncio
    async def test_get_effective_role_no_roles(self, permission_service):
        """Test effective role returns None for user with no roles."""
        effective = await permission_service.get_effective_role("user-123")

        assert effective is None

    @pytest.mark.asyncio
    async def test_get_effective_role_developer_always_highest(
        self,
        permission_service,
        admin_role,
        developer_role,
        mock_user_role_repository,
    ):
        """Test that developer role is always effective when assigned."""
        mock_user_role_repository.get_user_roles.return_value = [
            admin_role,
            developer_role,
        ]

        effective = await permission_service.get_effective_role("user-123")

        assert effective == developer_role


# =============================================================================
# Test: get_user_roles
# =============================================================================


class TestGetUserRoles:
    """Tests for get_user_roles method."""

    @pytest.mark.asyncio
    async def test_get_user_roles_returns_list(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test get_user_roles returns list of roles."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        roles = await permission_service.get_user_roles("user-123")

        assert len(roles) == 1
        assert roles[0] == player_role

    @pytest.mark.asyncio
    async def test_get_user_roles_empty(self, permission_service):
        """Test get_user_roles returns empty list for user with no roles."""
        roles = await permission_service.get_user_roles("user-123")

        assert roles == []


# =============================================================================
# Test: is_developer / is_admin
# =============================================================================


class TestRoleChecks:
    """Tests for is_developer and is_admin methods."""

    @pytest.mark.asyncio
    async def test_is_developer_true(
        self, permission_service, mock_user_role_repository
    ):
        """Test is_developer returns True for developer."""
        mock_user_role_repository.has_role.return_value = True

        result = await permission_service.is_developer("user-123")

        assert result is True
        mock_user_role_repository.has_role.assert_called_with("user-123", "developer")

    @pytest.mark.asyncio
    async def test_is_developer_false(
        self, permission_service, mock_user_role_repository
    ):
        """Test is_developer returns False for non-developer."""
        mock_user_role_repository.has_role.return_value = False

        result = await permission_service.is_developer("user-123")

        assert result is False

    @pytest.mark.asyncio
    async def test_is_admin_true_for_admin(
        self, permission_service, mock_user_role_repository
    ):
        """Test is_admin returns True for admin."""
        mock_user_role_repository.has_role.side_effect = lambda uid, rid: rid == "admin"

        result = await permission_service.is_admin("user-123")

        assert result is True

    @pytest.mark.asyncio
    async def test_is_admin_true_for_developer(
        self, permission_service, mock_user_role_repository
    ):
        """Test is_admin returns True for developer."""
        mock_user_role_repository.has_role.side_effect = (
            lambda uid, rid: rid == "developer"
        )

        result = await permission_service.is_admin("user-123")

        assert result is True

    @pytest.mark.asyncio
    async def test_is_admin_false_for_player(
        self, permission_service, mock_user_role_repository
    ):
        """Test is_admin returns False for regular player."""
        mock_user_role_repository.has_role.return_value = False

        result = await permission_service.is_admin("user-123")

        assert result is False


# =============================================================================
# Test: get_missing_permissions
# =============================================================================


class TestGetMissingPermissions:
    """Tests for get_missing_permissions method."""

    @pytest.mark.asyncio
    async def test_get_missing_permissions_all_present(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test returns empty list when user has all required permissions."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        missing = await permission_service.get_missing_permissions(
            "user-123",
            [Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
        )

        assert missing == []

    @pytest.mark.asyncio
    async def test_get_missing_permissions_some_missing(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test returns list of missing permissions."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        missing = await permission_service.get_missing_permissions(
            "user-123",
            [Permission.PLAY_GAME, Permission.ACCESS_CONSOLE],
        )

        assert missing == [Permission.ACCESS_CONSOLE]


# =============================================================================
# Test: Cache Invalidation
# =============================================================================


class TestCacheInvalidation:
    """Tests for cache invalidation."""

    @pytest.mark.asyncio
    async def test_invalidate_cache_single_user(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test invalidating cache for a single user."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        # Populate cache
        await permission_service.get_user_permissions("user-123")
        await permission_service.get_user_permissions("user-456")

        # Invalidate single user
        permission_service.invalidate_cache("user-123")

        assert "user-123" not in permission_service._cache
        assert "user-456" in permission_service._cache

    @pytest.mark.asyncio
    async def test_invalidate_cache_all_users(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test invalidating cache for all users."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        # Populate cache
        await permission_service.get_user_permissions("user-123")
        await permission_service.get_user_permissions("user-456")

        # Invalidate all
        permission_service.invalidate_cache()

        assert permission_service._cache == {}

    @pytest.mark.asyncio
    async def test_cache_expires_after_ttl(
        self, mock_user_role_repository, mock_role_repository, player_role
    ):
        """Test that cache expires after TTL."""
        service = PermissionService(
            user_role_repository=mock_user_role_repository,
            role_repository=mock_role_repository,
            cache_ttl=0.1,  # 100ms TTL
        )
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        # Populate cache
        await service.get_user_permissions("user-123")
        assert mock_user_role_repository.get_user_roles.call_count == 1

        # Wait for TTL to expire
        await asyncio.sleep(0.15)

        # Should fetch again
        await service.get_user_permissions("user-123")
        assert mock_user_role_repository.get_user_roles.call_count == 2


# =============================================================================
# Test: get_permissions_by_role
# =============================================================================


class TestGetPermissionsByRole:
    """Tests for get_permissions_by_role method."""

    @pytest.mark.asyncio
    async def test_get_permissions_by_role(
        self, permission_service, player_role, mock_role_repository
    ):
        """Test getting permissions for a specific role."""
        mock_role_repository.get_by_id.return_value = player_role

        permissions = await permission_service.get_permissions_by_role("player")

        assert Permission.PLAY_GAME in permissions
        assert Permission.VIEW_ACHIEVEMENTS in permissions

    @pytest.mark.asyncio
    async def test_get_permissions_by_role_developer(
        self, permission_service, developer_role, mock_role_repository
    ):
        """Test that developer role returns all permissions."""
        mock_role_repository.get_by_id.return_value = developer_role

        permissions = await permission_service.get_permissions_by_role("developer")

        assert permissions == set(PermissionService.ALL_PERMISSIONS)

    @pytest.mark.asyncio
    async def test_get_permissions_by_role_not_found(
        self, permission_service, mock_role_repository
    ):
        """Test returns empty set for non-existent role."""
        mock_role_repository.get_by_id.return_value = None

        permissions = await permission_service.get_permissions_by_role("nonexistent")

        assert permissions == set()


# =============================================================================
# Test: compare_permissions
# =============================================================================


class TestComparePermissions:
    """Tests for compare_permissions method."""

    @pytest.mark.asyncio
    async def test_compare_permissions(
        self,
        permission_service,
        player_role,
        admin_role,
        mock_user_role_repository,
    ):
        """Test comparing permissions between two users."""
        # User A has player role
        # User B has admin role

        async def mock_get_roles(user_id):
            if user_id == "user-a":
                return [player_role]
            return [admin_role]

        mock_user_role_repository.get_user_roles.side_effect = mock_get_roles

        comparison = await permission_service.compare_permissions("user-a", "user-b")

        # Player has some that admin doesn't (none in this case)
        # Admin has some that player doesn't
        assert Permission.MANAGE_ROLES in comparison["only_b"]
        assert Permission.PLAY_GAME in comparison["common"]


# =============================================================================
# Test: get_cache_stats
# =============================================================================


class TestGetCacheStats:
    """Tests for get_cache_stats method."""

    @pytest.mark.asyncio
    async def test_get_cache_stats_empty(self, permission_service):
        """Test cache stats with empty cache."""
        stats = permission_service.get_cache_stats()

        assert stats["size"] == 0
        assert stats["ttl"] == 300.0
        assert stats["users"] == []
        assert stats["oldest_age"] == 0
        assert stats["newest_age"] == 0

    @pytest.mark.asyncio
    async def test_get_cache_stats_populated(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test cache stats with populated cache."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        await permission_service.get_user_permissions("user-123")
        await permission_service.get_user_permissions("user-456")

        stats = permission_service.get_cache_stats()

        assert stats["size"] == 2
        assert "user-123" in stats["users"]
        assert "user-456" in stats["users"]
        assert stats["oldest_age"] >= 0
        assert stats["newest_age"] >= 0


# =============================================================================
# Test: Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_empty_user_id(self, permission_service):
        """Test handling of empty user ID."""
        permissions = await permission_service.get_user_permissions("")

        assert permissions == set()

    @pytest.mark.asyncio
    async def test_role_with_no_permissions(
        self, permission_service, mock_user_role_repository
    ):
        """Test handling role with empty permissions list."""
        empty_role = Role(
            id="empty",
            name="Empty Role",
            permissions=[],
            priority=1,
        )
        mock_user_role_repository.get_user_roles.return_value = [empty_role]

        permissions = await permission_service.get_user_permissions("user-123")

        assert permissions == set()

    @pytest.mark.asyncio
    async def test_duplicate_permissions_deduped(
        self, permission_service, mock_user_role_repository
    ):
        """Test that duplicate permissions from multiple roles are deduped."""
        role1 = Role(
            id="role1",
            name="Role 1",
            permissions=[Permission.PLAY_GAME, Permission.VIEW_PROGRESS],
            priority=10,
        )
        role2 = Role(
            id="role2",
            name="Role 2",
            permissions=[Permission.PLAY_GAME, Permission.VIEW_ACHIEVEMENTS],
            priority=20,
        )
        mock_user_role_repository.get_user_roles.return_value = [role1, role2]

        permissions = await permission_service.get_user_permissions("user-123")

        # PLAY_GAME appears in both but should only appear once
        assert Permission.PLAY_GAME in permissions
        assert len(permissions) == 3


# =============================================================================
# Test: Integration with Repository
# =============================================================================


class TestRepositoryIntegration:
    """Tests for integration with repositories."""

    @pytest.mark.asyncio
    async def test_caches_roles_from_repository(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test that roles from repository are cached."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        await permission_service.get_user_permissions("user-123")

        cached = permission_service._cache.get("user-123")
        assert cached is not None
        assert len(cached.roles) == 1
        assert cached.roles[0] == player_role

    @pytest.mark.asyncio
    async def test_handles_repository_exceptions(
        self, permission_service, mock_user_role_repository
    ):
        """Test handling of repository exceptions."""
        mock_user_role_repository.get_user_roles.side_effect = Exception(
            "Database error"
        )

        with pytest.raises(Exception, match="Database error"):
            await permission_service.get_user_permissions("user-123")


# =============================================================================
# Test: Use Cases
# =============================================================================


class TestUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_player_can_play_game(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test that a player can play the game."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        can_play = await permission_service.has_permission(
            "player-123", Permission.PLAY_GAME
        )

        assert can_play is True

    @pytest.mark.asyncio
    async def test_player_cannot_access_console(
        self, permission_service, player_role, mock_user_role_repository
    ):
        """Test that a player cannot access dev console."""
        mock_user_role_repository.get_user_roles.return_value = [player_role]

        can_access = await permission_service.has_permission(
            "player-123", Permission.ACCESS_CONSOLE
        )

        assert can_access is False

    @pytest.mark.asyncio
    async def test_admin_can_manage_roles(
        self, permission_service, admin_role, mock_user_role_repository
    ):
        """Test that admin can manage roles."""
        mock_user_role_repository.get_user_roles.return_value = [admin_role]

        can_manage = await permission_service.has_permission(
            "admin-123", Permission.MANAGE_ROLES
        )

        assert can_manage is True

    @pytest.mark.asyncio
    async def test_developer_can_do_everything(
        self, permission_service, developer_role, mock_user_role_repository
    ):
        """Test that developer has all permissions."""
        mock_user_role_repository.get_user_roles.return_value = [developer_role]

        # Check various permissions
        assert await permission_service.has_permission("dev-123", Permission.PLAY_GAME)
        assert await permission_service.has_permission(
            "dev-123", Permission.ACCESS_CONSOLE
        )
        assert await permission_service.has_permission("dev-123", Permission.GOD_MODE)
        assert await permission_service.has_permission(
            "dev-123", Permission.EDIT_DATABASE
        )
