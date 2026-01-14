"""Tests for Feature Flag Service.

This module contains comprehensive tests for the FeatureFlagService class,
covering all methods and edge cases.
"""

import asyncio
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.models import FeatureFlag
from kaiju_guardians.accounts.models.audit import (
    AuditAction,
    AuditEntry,
    AuditEventType,
)
from kaiju_guardians.accounts.services.feature_flag_service import (
    CachedFeatureFlags,
    FeatureAccessResult,
    FeatureDisabledError,
    FeatureFlagService,
    FeatureFlagServiceError,
    FeatureFlagStatistics,
    FeatureNotFoundError,
    FeatureToggleResult,
    _utcnow,
)

# =============================================================================
# Fixtures
# =============================================================================


def create_test_flag(
    id: Optional[str] = None,
    name: str = "test_flag",
    description: str = "Test feature flag",
    is_enabled: bool = False,
    role_override: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> FeatureFlag:
    """Create a test feature flag."""
    return FeatureFlag(
        id=id or str(uuid.uuid4()),
        name=name,
        description=description,
        is_enabled=is_enabled,
        role_override=role_override,
        metadata=metadata or {},
    )


@pytest.fixture
def mock_feature_flag_repository():
    """Create a mock feature flag repository."""
    repo = AsyncMock()
    repo.get_by_id = AsyncMock(return_value=None)
    repo.get_by_name = AsyncMock(return_value=None)
    repo.create = AsyncMock()
    repo.update = AsyncMock()
    repo.delete = AsyncMock(return_value=False)
    repo.list_all = AsyncMock(return_value=[])
    repo.is_enabled = AsyncMock(return_value=False)
    repo.toggle = AsyncMock(return_value=None)
    repo.enable = AsyncMock(return_value=None)
    repo.disable = AsyncMock(return_value=None)
    repo.get_enabled = AsyncMock(return_value=[])
    repo.get_disabled = AsyncMock(return_value=[])
    repo.search = AsyncMock(return_value=[])
    repo.get_flags_with_metadata = AsyncMock(return_value=[])
    repo.get_recently_modified = AsyncMock(return_value=[])
    repo.enable_all = AsyncMock(return_value=0)
    repo.disable_all = AsyncMock(return_value=0)
    return repo


@pytest.fixture
def mock_audit_repository():
    """Create a mock audit repository."""
    repo = AsyncMock()
    repo.log_event = AsyncMock(
        return_value=AuditEntry(
            id=str(uuid.uuid4()),
            event_type=AuditEventType.FEATURE_TOGGLED,
            action=AuditAction.UPDATE,
        )
    )
    return repo


@pytest.fixture
def mock_user_role_repository():
    """Create a mock user role repository."""
    repo = AsyncMock()
    repo.has_role = AsyncMock(return_value=False)
    return repo


@pytest.fixture
def feature_flag_service(mock_feature_flag_repository):
    """Create a basic feature flag service."""
    return FeatureFlagService(
        repository=mock_feature_flag_repository,
        cache_ttl=60,
    )


@pytest.fixture
def full_service(
    mock_feature_flag_repository,
    mock_audit_repository,
    mock_user_role_repository,
):
    """Create a feature flag service with all dependencies."""
    return FeatureFlagService(
        repository=mock_feature_flag_repository,
        audit_repository=mock_audit_repository,
        user_role_repository=mock_user_role_repository,
        cache_ttl=60,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for _utcnow helper function."""

    def test_returns_datetime(self):
        """Test that _utcnow returns a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_returns_timezone_aware(self):
        """Test that _utcnow returns timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_returns_utc_timezone(self):
        """Test that _utcnow returns UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc

    def test_is_approximately_now(self):
        """Test that _utcnow returns approximately current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


# =============================================================================
# Test Data Classes
# =============================================================================


class TestCachedFeatureFlags:
    """Tests for CachedFeatureFlags dataclass."""

    def test_default_values(self):
        """Test default values."""
        cached = CachedFeatureFlags()
        assert cached.flags == {}
        assert cached.flags_by_id == {}
        assert isinstance(cached.cached_at, float)

    def test_with_values(self):
        """Test with provided values."""
        flag = create_test_flag(name="test")
        cached = CachedFeatureFlags(
            flags={flag.name.lower(): flag},
            flags_by_id={flag.id: flag},
            cached_at=100.0,
        )
        assert "test" in cached.flags
        assert flag.id in cached.flags_by_id
        assert cached.cached_at == 100.0


class TestFeatureToggleResult:
    """Tests for FeatureToggleResult dataclass."""

    def test_success_result(self):
        """Test successful result."""
        flag = create_test_flag()
        result = FeatureToggleResult(
            success=True,
            flag=flag,
            previous_state=False,
            new_state=True,
            message="Toggled",
        )
        assert result.success
        assert result.flag == flag
        assert result.previous_state is False
        assert result.new_state is True

    def test_failure_result(self):
        """Test failure result."""
        result = FeatureToggleResult(
            success=False,
            message="Not found",
        )
        assert not result.success
        assert result.flag is None
        assert result.message == "Not found"


class TestFeatureAccessResult:
    """Tests for FeatureAccessResult dataclass."""

    def test_accessible_result(self):
        """Test accessible result."""
        flag = create_test_flag()
        result = FeatureAccessResult(
            is_accessible=True,
            feature=flag,
            reason="Enabled",
        )
        assert result.is_accessible
        assert result.feature == flag
        assert result.reason == "Enabled"

    def test_not_accessible_result(self):
        """Test not accessible result."""
        result = FeatureAccessResult(
            is_accessible=False,
            reason="Disabled",
        )
        assert not result.is_accessible


class TestFeatureFlagStatistics:
    """Tests for FeatureFlagStatistics dataclass."""

    def test_statistics(self):
        """Test statistics data."""
        stats = FeatureFlagStatistics(
            total=10,
            enabled=6,
            disabled=4,
            with_role_override=2,
            recently_modified=3,
            by_category={"ui": 5, "backend": 5},
        )
        assert stats.total == 10
        assert stats.enabled == 6
        assert stats.disabled == 4

    def test_dict_access(self):
        """Test dictionary-style access."""
        stats = FeatureFlagStatistics(
            total=10,
            enabled=6,
            disabled=4,
            with_role_override=2,
            recently_modified=3,
        )
        assert stats["total"] == 10
        assert stats["enabled"] == 6

    def test_contains(self):
        """Test 'in' operator."""
        stats = FeatureFlagStatistics(
            total=10,
            enabled=6,
            disabled=4,
            with_role_override=2,
            recently_modified=3,
        )
        assert "total" in stats
        assert "enabled" in stats
        assert "nonexistent" not in stats


# =============================================================================
# Test Exceptions
# =============================================================================


class TestExceptions:
    """Tests for exception classes."""

    def test_feature_flag_service_error(self):
        """Test FeatureFlagServiceError."""
        error = FeatureFlagServiceError("Test error")
        assert str(error) == "Test error"

    def test_feature_not_found_error(self):
        """Test FeatureNotFoundError."""
        error = FeatureNotFoundError("new_ui")
        assert error.identifier == "new_ui"
        assert "new_ui" in str(error)

    def test_feature_disabled_error_without_user(self):
        """Test FeatureDisabledError without user."""
        error = FeatureDisabledError("new_ui")
        assert error.feature_name == "new_ui"
        assert error.user_id is None
        assert "new_ui" in str(error)

    def test_feature_disabled_error_with_user(self):
        """Test FeatureDisabledError with user."""
        user_id = str(uuid.uuid4())
        error = FeatureDisabledError("new_ui", user_id)
        assert error.feature_name == "new_ui"
        assert error.user_id == user_id
        assert "new_ui" in str(error)
        assert user_id in str(error)


# =============================================================================
# Test Service Initialization
# =============================================================================


class TestServiceInitialization:
    """Tests for FeatureFlagService initialization."""

    def test_basic_init(self, mock_feature_flag_repository):
        """Test basic initialization."""
        service = FeatureFlagService(
            repository=mock_feature_flag_repository,
        )
        assert service._repository == mock_feature_flag_repository
        assert service._audit_repository is None
        assert service._user_role_repository is None
        assert service._cache_ttl == 60.0  # default

    def test_full_init(
        self,
        mock_feature_flag_repository,
        mock_audit_repository,
        mock_user_role_repository,
    ):
        """Test initialization with all dependencies."""
        service = FeatureFlagService(
            repository=mock_feature_flag_repository,
            audit_repository=mock_audit_repository,
            user_role_repository=mock_user_role_repository,
            cache_ttl=120,
        )
        assert service._repository == mock_feature_flag_repository
        assert service._audit_repository == mock_audit_repository
        assert service._user_role_repository == mock_user_role_repository
        assert service._cache_ttl == 120

    def test_disable_caching(self, mock_feature_flag_repository):
        """Test caching can be disabled."""
        service = FeatureFlagService(
            repository=mock_feature_flag_repository,
            cache_ttl=0,
        )
        assert service._cache_ttl == 0


# =============================================================================
# Test is_enabled
# =============================================================================


class TestIsEnabled:
    """Tests for is_enabled method."""

    @pytest.mark.asyncio
    async def test_enabled_flag_by_id(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test checking enabled flag by ID."""
        flag = create_test_flag(is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.is_enabled(flag.id)
        assert result is True

    @pytest.mark.asyncio
    async def test_disabled_flag_by_id(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test checking disabled flag by ID."""
        flag = create_test_flag(is_enabled=False)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.is_enabled(flag.id)
        assert result is False

    @pytest.mark.asyncio
    async def test_enabled_flag_by_name(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test checking enabled flag by name."""
        flag = create_test_flag(name="new_ui", is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag

        result = await feature_flag_service.is_enabled("new_ui")
        assert result is True

    @pytest.mark.asyncio
    async def test_nonexistent_flag(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test checking nonexistent flag."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        result = await feature_flag_service.is_enabled("nonexistent")
        assert result is False


# =============================================================================
# Test is_accessible
# =============================================================================


class TestIsAccessible:
    """Tests for is_accessible method."""

    @pytest.mark.asyncio
    async def test_enabled_flag_accessible(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test enabled flag is accessible."""
        flag = create_test_flag(is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.is_accessible(flag.id)
        assert result is True

    @pytest.mark.asyncio
    async def test_disabled_flag_not_accessible(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test disabled flag is not accessible."""
        flag = create_test_flag(is_enabled=False)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.is_accessible(flag.id)
        assert result is False

    @pytest.mark.asyncio
    async def test_developer_role_bypass(
        self, full_service, mock_feature_flag_repository, mock_user_role_repository
    ):
        """Test developer role bypasses disabled flag."""
        flag = create_test_flag(is_enabled=False)
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_user_role_repository.has_role.return_value = True  # Has developer role

        result = await full_service.is_accessible(flag.id, user_id)
        assert result is True
        mock_user_role_repository.has_role.assert_called_with(
            user_id, FeatureFlagService.DEVELOPER_ROLE_ID
        )

    @pytest.mark.asyncio
    async def test_role_override_access(
        self, full_service, mock_feature_flag_repository, mock_user_role_repository
    ):
        """Test role override grants access."""
        role_id = str(uuid.uuid4())
        flag = create_test_flag(is_enabled=False, role_override=role_id)
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.get_by_id.return_value = flag

        # Not developer, but has override role
        def has_role_side_effect(uid, rid):
            if rid == role_id:
                return True
            return False

        mock_user_role_repository.has_role.side_effect = has_role_side_effect

        result = await full_service.is_accessible(flag.id, user_id)
        assert result is True


# =============================================================================
# Test check_access
# =============================================================================


class TestCheckAccess:
    """Tests for check_access method."""

    @pytest.mark.asyncio
    async def test_feature_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test result when feature not found."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        result = await feature_flag_service.check_access("nonexistent")
        assert result.is_accessible is False
        assert result.feature is None
        assert "not found" in result.reason.lower()

    @pytest.mark.asyncio
    async def test_feature_enabled_result(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test result when feature enabled."""
        flag = create_test_flag(is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.check_access(flag.id)
        assert result.is_accessible is True
        assert result.feature == flag
        assert "enabled" in result.reason.lower()

    @pytest.mark.asyncio
    async def test_developer_bypass_result(
        self, full_service, mock_feature_flag_repository, mock_user_role_repository
    ):
        """Test result when developer bypasses."""
        flag = create_test_flag(is_enabled=False)
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_user_role_repository.has_role.return_value = True

        result = await full_service.check_access(flag.id, user_id)
        assert result.is_accessible is True
        assert result.checked_by_role is True
        assert "developer" in result.reason.lower()


# =============================================================================
# Test toggle
# =============================================================================


class TestToggle:
    """Tests for toggle method."""

    @pytest.mark.asyncio
    async def test_toggle_success(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test successful toggle."""
        flag = create_test_flag(is_enabled=False)
        toggled_flag = create_test_flag(id=flag.id, name=flag.name, is_enabled=True)
        user_id = str(uuid.uuid4())

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.toggle.return_value = toggled_flag

        result = await full_service.toggle(flag.id, modified_by=user_id)

        assert result.success is True
        assert result.flag == toggled_flag
        assert result.previous_state is False
        assert result.new_state is True
        assert result.audit_entry_id is not None

    @pytest.mark.asyncio
    async def test_toggle_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test toggle when flag not found."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        result = await feature_flag_service.toggle("nonexistent")

        assert result.success is False
        assert "not found" in result.message.lower()

    @pytest.mark.asyncio
    async def test_toggle_invalidates_cache(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test toggle invalidates cache."""
        flag = create_test_flag(is_enabled=False)
        toggled_flag = create_test_flag(id=flag.id, name=flag.name, is_enabled=True)

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.toggle.return_value = toggled_flag

        # Set up cache
        feature_flag_service._cache = CachedFeatureFlags()

        await feature_flag_service.toggle(flag.id)

        assert feature_flag_service._cache is None


# =============================================================================
# Test enable
# =============================================================================


class TestEnable:
    """Tests for enable method."""

    @pytest.mark.asyncio
    async def test_enable_success(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test successful enable."""
        flag = create_test_flag(is_enabled=False)
        enabled_flag = create_test_flag(id=flag.id, name=flag.name, is_enabled=True)
        user_id = str(uuid.uuid4())

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.enable.return_value = enabled_flag

        result = await full_service.enable(flag.id, modified_by=user_id)

        assert result.success is True
        assert result.previous_state is False
        assert result.new_state is True

    @pytest.mark.asyncio
    async def test_enable_already_enabled(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test enable when already enabled."""
        flag = create_test_flag(is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.enable(flag.id)

        assert result.success is True
        assert "already enabled" in result.message.lower()


# =============================================================================
# Test disable
# =============================================================================


class TestDisable:
    """Tests for disable method."""

    @pytest.mark.asyncio
    async def test_disable_success(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test successful disable."""
        flag = create_test_flag(is_enabled=True)
        disabled_flag = create_test_flag(id=flag.id, name=flag.name, is_enabled=False)
        user_id = str(uuid.uuid4())

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.disable.return_value = disabled_flag

        result = await full_service.disable(flag.id, modified_by=user_id)

        assert result.success is True
        assert result.previous_state is True
        assert result.new_state is False

    @pytest.mark.asyncio
    async def test_disable_already_disabled(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test disable when already disabled."""
        flag = create_test_flag(is_enabled=False)
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.disable(flag.id)

        assert result.success is True
        assert "already disabled" in result.message.lower()


# =============================================================================
# Test create_flag
# =============================================================================


class TestCreateFlag:
    """Tests for create_flag method."""

    @pytest.mark.asyncio
    async def test_create_flag_success(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test successful flag creation."""
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.create.side_effect = lambda f: f

        flag = await full_service.create_flag(
            name="new_feature",
            description="A new feature",
            is_enabled=True,
            created_by=user_id,
        )

        assert flag.name == "new_feature"
        assert flag.description == "A new feature"
        assert flag.is_enabled is True
        mock_audit_repository.log_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_flag_with_metadata(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test flag creation with metadata."""
        mock_feature_flag_repository.create.side_effect = lambda f: f

        flag = await feature_flag_service.create_flag(
            name="new_feature",
            metadata={"category": "ui", "version": "2.0"},
        )

        assert flag.metadata["category"] == "ui"
        assert flag.metadata["version"] == "2.0"

    @pytest.mark.asyncio
    async def test_create_flag_with_role_override(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test flag creation with role override."""
        role_id = str(uuid.uuid4())
        mock_feature_flag_repository.create.side_effect = lambda f: f

        flag = await feature_flag_service.create_flag(
            name="beta_feature",
            role_override=role_id,
        )

        assert flag.role_override == role_id


# =============================================================================
# Test get_flag and require_flag
# =============================================================================


class TestGetFlag:
    """Tests for get_flag method."""

    @pytest.mark.asyncio
    async def test_get_flag_by_id(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test getting flag by ID."""
        flag = create_test_flag()
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.get_flag(flag.id)
        assert result == flag

    @pytest.mark.asyncio
    async def test_get_flag_by_name(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test getting flag by name."""
        flag = create_test_flag(name="my_feature")
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag

        result = await feature_flag_service.get_flag("my_feature")
        assert result == flag

    @pytest.mark.asyncio
    async def test_get_flag_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test getting nonexistent flag."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        result = await feature_flag_service.get_flag("nonexistent")
        assert result is None


class TestRequireFlag:
    """Tests for require_flag method."""

    @pytest.mark.asyncio
    async def test_require_flag_exists(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test require_flag when flag exists."""
        flag = create_test_flag()
        mock_feature_flag_repository.get_by_id.return_value = flag

        result = await feature_flag_service.require_flag(flag.id)
        assert result == flag

    @pytest.mark.asyncio
    async def test_require_flag_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test require_flag when flag not found."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        with pytest.raises(FeatureNotFoundError):
            await feature_flag_service.require_flag("nonexistent")


# =============================================================================
# Test update_flag
# =============================================================================


class TestUpdateFlag:
    """Tests for update_flag method."""

    @pytest.mark.asyncio
    async def test_update_flag_name(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test updating flag name."""
        flag = create_test_flag(name="old_name")
        updated = create_test_flag(id=flag.id, name="new_name")

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.update.return_value = updated

        result = await full_service.update_flag(flag.id, name="new_name")
        assert result.name == "new_name"

    @pytest.mark.asyncio
    async def test_update_flag_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test updating nonexistent flag."""
        mock_feature_flag_repository.get_by_id.return_value = None

        with pytest.raises(FeatureNotFoundError):
            await feature_flag_service.update_flag("nonexistent", name="test")

    @pytest.mark.asyncio
    async def test_update_clear_role_override(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test clearing role override with empty string."""
        role_id = str(uuid.uuid4())
        flag = create_test_flag(role_override=role_id)

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.update.side_effect = lambda f: f

        result = await feature_flag_service.update_flag(flag.id, role_override="")
        assert result.role_override is None


# =============================================================================
# Test delete_flag
# =============================================================================


class TestDeleteFlag:
    """Tests for delete_flag method."""

    @pytest.mark.asyncio
    async def test_delete_flag_success(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test successful flag deletion."""
        flag = create_test_flag()
        user_id = str(uuid.uuid4())

        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.delete.return_value = True

        result = await full_service.delete_flag(flag.id, deleted_by=user_id)

        assert result is True
        mock_audit_repository.log_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_flag_not_found(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test deleting nonexistent flag."""
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = None

        result = await feature_flag_service.delete_flag("nonexistent")
        assert result is False


# =============================================================================
# Test Query Operations
# =============================================================================


class TestQueryOperations:
    """Tests for query methods."""

    @pytest.mark.asyncio
    async def test_list_all(self, feature_flag_service, mock_feature_flag_repository):
        """Test listing all flags."""
        flags = [create_test_flag(name=f"flag_{i}") for i in range(3)]
        mock_feature_flag_repository.list_all.return_value = flags

        result = await feature_flag_service.list_all(use_cache=False)
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_get_enabled_flags(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test getting enabled flags."""
        flags = [create_test_flag(is_enabled=True) for _ in range(2)]
        mock_feature_flag_repository.get_enabled.return_value = flags

        result = await feature_flag_service.get_enabled_flags()
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_disabled_flags(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test getting disabled flags."""
        flags = [create_test_flag(is_enabled=False) for _ in range(2)]
        mock_feature_flag_repository.get_disabled.return_value = flags

        result = await feature_flag_service.get_disabled_flags()
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_search(self, feature_flag_service, mock_feature_flag_repository):
        """Test searching flags."""
        flags = [create_test_flag(name="ui_feature")]
        mock_feature_flag_repository.search.return_value = flags

        result = await feature_flag_service.search("ui")
        assert len(result) == 1
        mock_feature_flag_repository.search.assert_called_with("ui")


# =============================================================================
# Test Statistics
# =============================================================================


class TestStatistics:
    """Tests for get_statistics method."""

    @pytest.mark.asyncio
    async def test_statistics(self, feature_flag_service, mock_feature_flag_repository):
        """Test getting statistics."""
        now = _utcnow()
        flags = [
            create_test_flag(name="flag_1", is_enabled=True),
            create_test_flag(name="flag_2", is_enabled=True),
            create_test_flag(name="flag_3", is_enabled=False),
            create_test_flag(
                name="flag_4",
                is_enabled=False,
                role_override=str(uuid.uuid4()),
            ),
        ]
        # Set updated_at for recently modified check
        for flag in flags:
            flag.updated_at = now

        mock_feature_flag_repository.list_all.return_value = flags

        stats = await feature_flag_service.get_statistics()

        assert stats.total == 4
        assert stats.enabled == 2
        assert stats.disabled == 2
        assert stats.with_role_override == 1
        assert stats.recently_modified == 4  # All recent


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestBulkOperations:
    """Tests for bulk operations."""

    @pytest.mark.asyncio
    async def test_enable_all(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test enabling all flags."""
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.enable_all.return_value = 3

        count = await full_service.enable_all(modified_by=user_id)

        assert count == 3
        mock_audit_repository.log_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_disable_all(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test disabling all flags."""
        user_id = str(uuid.uuid4())
        mock_feature_flag_repository.disable_all.return_value = 5

        count = await full_service.disable_all(modified_by=user_id)

        assert count == 5
        mock_audit_repository.log_event.assert_called_once()


# =============================================================================
# Test require_feature Decorator
# =============================================================================


class TestRequireFeatureDecorator:
    """Tests for require_feature decorator."""

    @pytest.mark.asyncio
    async def test_decorator_allows_when_enabled(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test decorator allows access when feature enabled."""
        flag = create_test_flag(name="new_combat", is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag

        @feature_flag_service.require_feature("new_combat")
        async def use_combat(user_id: str):
            return "success"

        result = await use_combat(user_id=str(uuid.uuid4()))
        assert result == "success"

    @pytest.mark.asyncio
    async def test_decorator_blocks_when_disabled(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test decorator blocks access when feature disabled."""
        flag = create_test_flag(name="new_combat", is_enabled=False)
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag

        @feature_flag_service.require_feature("new_combat")
        async def use_combat(user_id: str):
            return "success"

        with pytest.raises(FeatureDisabledError) as exc_info:
            await use_combat(user_id=str(uuid.uuid4()))

        assert exc_info.value.feature_name == "new_combat"

    @pytest.mark.asyncio
    async def test_decorator_with_role_bypass(
        self, full_service, mock_feature_flag_repository, mock_user_role_repository
    ):
        """Test decorator allows developer bypass."""
        flag = create_test_flag(name="new_combat", is_enabled=False)
        user_id = str(uuid.uuid4())

        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag
        mock_user_role_repository.has_role.return_value = True  # Is developer

        @full_service.require_feature("new_combat")
        async def use_combat(user_id: str):
            return "success"

        result = await use_combat(user_id=user_id)
        assert result == "success"

    @pytest.mark.asyncio
    async def test_decorator_custom_param(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test decorator with custom user_id parameter."""
        flag = create_test_flag(name="beta", is_enabled=True)
        mock_feature_flag_repository.get_by_id.return_value = None
        mock_feature_flag_repository.get_by_name.return_value = flag

        @feature_flag_service.require_feature("beta", user_id_param="player_id")
        async def play(player_id: str):
            return "playing"

        result = await play(player_id=str(uuid.uuid4()))
        assert result == "playing"


# =============================================================================
# Test Cache Management
# =============================================================================


class TestCacheManagement:
    """Tests for cache management methods."""

    def test_invalidate_cache(self, feature_flag_service):
        """Test cache invalidation."""
        feature_flag_service._cache = CachedFeatureFlags()
        feature_flag_service.invalidate_cache()
        assert feature_flag_service._cache is None

    @pytest.mark.asyncio
    async def test_warm_cache(self, feature_flag_service, mock_feature_flag_repository):
        """Test cache warming."""
        flags = [create_test_flag(name=f"flag_{i}") for i in range(3)]
        mock_feature_flag_repository.list_all.return_value = flags

        await feature_flag_service.warm_cache()

        assert feature_flag_service._cache is not None
        assert len(feature_flag_service._cache.flags) == 3
        assert len(feature_flag_service._cache.flags_by_id) == 3

    def test_get_cache_stats_empty(self, feature_flag_service):
        """Test cache stats when cache is empty."""
        stats = feature_flag_service.get_cache_stats()

        assert stats["is_valid"] is False
        assert stats["size"] == 0

    def test_get_cache_stats_populated(self, feature_flag_service):
        """Test cache stats when cache is populated."""
        flag = create_test_flag()
        feature_flag_service._cache = CachedFeatureFlags(
            flags={flag.name.lower(): flag},
            flags_by_id={flag.id: flag},
            cached_at=time.time(),
        )

        stats = feature_flag_service.get_cache_stats()

        assert stats["is_valid"] is True
        assert stats["size"] == 1
        assert stats["age"] >= 0


class TestCacheUsage:
    """Tests for cache usage in queries."""

    @pytest.mark.asyncio
    async def test_is_enabled_uses_cache(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test is_enabled uses cache when available."""
        flag = create_test_flag(name="cached_flag", is_enabled=True)
        feature_flag_service._cache = CachedFeatureFlags(
            flags={flag.name.lower(): flag},
            flags_by_id={flag.id: flag},
            cached_at=time.time(),
        )

        result = await feature_flag_service.is_enabled(flag.id)

        assert result is True
        # Should not call repository because cache is used
        mock_feature_flag_repository.get_by_id.assert_not_called()

    @pytest.mark.asyncio
    async def test_is_enabled_bypasses_cache(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test is_enabled bypasses cache when use_cache=False."""
        cached_flag = create_test_flag(name="cached_flag", is_enabled=True)
        repo_flag = create_test_flag(
            id=cached_flag.id, name="cached_flag", is_enabled=False
        )

        feature_flag_service._cache = CachedFeatureFlags(
            flags={cached_flag.name.lower(): cached_flag},
            flags_by_id={cached_flag.id: cached_flag},
            cached_at=time.time(),
        )

        mock_feature_flag_repository.get_by_id.return_value = repo_flag

        result = await feature_flag_service.is_enabled(cached_flag.id, use_cache=False)

        assert result is False  # Got repo value, not cached
        mock_feature_flag_repository.get_by_id.assert_called()


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases."""

    @pytest.mark.asyncio
    async def test_toggle_repository_returns_none(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test toggle when repository returns None."""
        flag = create_test_flag()
        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.toggle.return_value = None

        result = await feature_flag_service.toggle(flag.id)

        assert result.success is False
        assert "failed" in result.message.lower()

    @pytest.mark.asyncio
    async def test_enable_repository_returns_none(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test enable when repository returns None."""
        flag = create_test_flag(is_enabled=False)
        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.enable.return_value = None

        result = await feature_flag_service.enable(flag.id)

        assert result.success is False

    @pytest.mark.asyncio
    async def test_create_flag_exception(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test create_flag handling of repository exception."""
        mock_feature_flag_repository.create.side_effect = Exception("Database error")

        with pytest.raises(FeatureFlagServiceError) as exc_info:
            await feature_flag_service.create_flag(name="test")

        assert "database error" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_empty_flag_list(
        self, feature_flag_service, mock_feature_flag_repository
    ):
        """Test statistics with empty flag list."""
        mock_feature_flag_repository.list_all.return_value = []

        stats = await feature_flag_service.get_statistics()

        assert stats.total == 0
        assert stats.enabled == 0
        assert stats.disabled == 0


# =============================================================================
# Test Use Cases
# =============================================================================


class TestUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_feature_rollout_workflow(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test typical feature rollout workflow."""
        user_id = str(uuid.uuid4())
        role_id = str(uuid.uuid4())

        # Create flag (disabled by default)
        mock_feature_flag_repository.create.side_effect = lambda f: f

        flag = await full_service.create_flag(
            name="new_ui",
            description="New user interface",
            role_override=role_id,  # Beta testers can access
            created_by=user_id,
        )

        # Check it's disabled
        mock_feature_flag_repository.get_by_id.return_value = flag
        mock_feature_flag_repository.get_by_name.return_value = flag

        is_enabled = await full_service.is_enabled("new_ui")
        assert is_enabled is False

        # Enable for everyone
        enabled_flag = create_test_flag(id=flag.id, name="new_ui", is_enabled=True)
        mock_feature_flag_repository.enable.return_value = enabled_flag

        result = await full_service.enable("new_ui", modified_by=user_id)
        assert result.success is True
        assert result.new_state is True

    @pytest.mark.asyncio
    async def test_emergency_disable_workflow(
        self, full_service, mock_feature_flag_repository, mock_audit_repository
    ):
        """Test emergency feature disable workflow."""
        admin_id = str(uuid.uuid4())

        # Multiple enabled flags
        flags = [
            create_test_flag(name=f"feature_{i}", is_enabled=True) for i in range(5)
        ]
        mock_feature_flag_repository.list_all.return_value = flags
        mock_feature_flag_repository.disable_all.return_value = 5

        # Emergency disable all
        count = await full_service.disable_all(modified_by=admin_id)

        assert count == 5
        mock_audit_repository.log_event.assert_called()

    def test_service_repr(self, feature_flag_service):
        """Test service string representation."""
        repr_str = repr(feature_flag_service)
        assert "FeatureFlagService" in repr_str
        assert "cache_ttl" in repr_str
