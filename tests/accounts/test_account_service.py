"""Unit tests for AccountService.

This module provides comprehensive unit tests for the AccountService,
including tests for account creation, retrieval, updates, deletion,
PIN management, and audit logging.

Test Coverage:
    - Service initialization and configuration
    - Account creation with username validation
    - Guest account creation
    - Account retrieval (by ID, by username)
    - Account updates (username, level, profile_data, etc.)
    - Account deletion (hard delete, soft delete)
    - PIN management (set, verify, remove)
    - Account listing and search
    - Statistics
    - Bulk operations
    - Audit logging
    - Edge cases and error handling
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.exceptions import (
    DuplicateUsernameError,
    InvalidPinError,
    UserNotFoundError,
)
from kaiju_guardians.accounts.models import (
    AuditAction,
    AuditEntry,
    AuditEventType,
    User,
)
from kaiju_guardians.accounts.services.account_service import (
    AccountCreationResult,
    AccountService,
    AccountUpdateResult,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_user_repository():
    """Create a mock user repository."""
    repo = AsyncMock()
    repo.get_by_id = AsyncMock(return_value=None)
    repo.get_by_username = AsyncMock(return_value=None)
    repo.create = AsyncMock(side_effect=lambda u: u)
    repo.update = AsyncMock(side_effect=lambda u: u)
    repo.delete = AsyncMock(return_value=True)
    repo.list_all = AsyncMock(return_value=[])
    repo.search = AsyncMock(return_value=[])
    repo.exists = AsyncMock(return_value=False)
    repo.count = AsyncMock(return_value=0)
    return repo


@pytest.fixture
def mock_audit_repository():
    """Create a mock audit repository."""
    repo = AsyncMock()
    repo.log_event = AsyncMock(side_effect=lambda e: e)  # Return the entry as-is
    return repo


@pytest.fixture
def mock_user_role_repository():
    """Create a mock user role repository."""
    repo = AsyncMock()
    repo.remove_role = AsyncMock(return_value=True)
    return repo


@pytest.fixture
def account_service(mock_user_repository, mock_audit_repository):
    """Create an AccountService instance with mocked dependencies."""
    return AccountService(
        user_repository=mock_user_repository,
        audit_repository=mock_audit_repository,
    )


@pytest.fixture
def account_service_no_audit(mock_user_repository):
    """Create an AccountService without audit repository."""
    return AccountService(
        user_repository=mock_user_repository,
        audit_repository=None,
    )


@pytest.fixture
def account_service_full(
    mock_user_repository,
    mock_audit_repository,
    mock_user_role_repository,
):
    """Create an AccountService with all dependencies."""
    return AccountService(
        user_repository=mock_user_repository,
        audit_repository=mock_audit_repository,
        user_role_repository=mock_user_role_repository,
    )


@pytest.fixture
def sample_user():
    """Create a sample user."""
    return User(
        id=str(uuid.uuid4()),
        username="testuser",
        level=1,
        is_active=True,
        is_guest=False,
        is_developer=False,
    )


@pytest.fixture
def sample_guest_user():
    """Create a sample guest user."""
    return User(
        id=str(uuid.uuid4()),
        username="Guest_abc123",
        level=1,
        is_active=True,
        is_guest=True,
        is_developer=False,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcnow:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self):
        """_utcnow should return a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_returns_timezone_aware(self):
        """_utcnow should return a timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_returns_utc_timezone(self):
        """_utcnow should return datetime in UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test AccountCreationResult
# =============================================================================


class TestAccountCreationResult:
    """Tests for AccountCreationResult dataclass."""

    def test_creation_with_all_fields(self, sample_user):
        """Should create result with all fields."""
        result = AccountCreationResult(
            user=sample_user,
            is_new=True,
            audit_entry_id="audit-123",
        )
        assert result.user == sample_user
        assert result.is_new is True
        assert result.audit_entry_id == "audit-123"

    def test_creation_without_audit_id(self, sample_user):
        """Should create result without audit_entry_id."""
        result = AccountCreationResult(
            user=sample_user,
            is_new=True,
        )
        assert result.user == sample_user
        assert result.is_new is True
        assert result.audit_entry_id is None


# =============================================================================
# Test AccountUpdateResult
# =============================================================================


class TestAccountUpdateResult:
    """Tests for AccountUpdateResult dataclass."""

    def test_creation_with_all_fields(self, sample_user):
        """Should create result with all fields."""
        changes = {"username": ("old", "new")}
        result = AccountUpdateResult(
            user=sample_user,
            changes=changes,
            audit_entry_id="audit-456",
        )
        assert result.user == sample_user
        assert result.changes == changes
        assert result.audit_entry_id == "audit-456"

    def test_creation_with_empty_changes(self, sample_user):
        """Should create result with empty changes."""
        result = AccountUpdateResult(
            user=sample_user,
            changes={},
        )
        assert result.changes == {}
        assert result.audit_entry_id is None


# =============================================================================
# Test AccountService Initialization
# =============================================================================


class TestAccountServiceInit:
    """Tests for AccountService initialization."""

    def test_init_with_required_dependencies(self, mock_user_repository):
        """Should initialize with only required dependencies."""
        service = AccountService(user_repository=mock_user_repository)
        assert service._user_repository == mock_user_repository
        assert service._audit_repository is None
        assert service._user_role_repository is None

    def test_init_with_all_dependencies(
        self,
        mock_user_repository,
        mock_audit_repository,
        mock_user_role_repository,
    ):
        """Should initialize with all dependencies."""
        service = AccountService(
            user_repository=mock_user_repository,
            audit_repository=mock_audit_repository,
            user_role_repository=mock_user_role_repository,
        )
        assert service._user_repository == mock_user_repository
        assert service._audit_repository == mock_audit_repository
        assert service._user_role_repository == mock_user_role_repository

    def test_init_with_custom_constraints(self, mock_user_repository):
        """Should initialize with custom constraints."""
        service = AccountService(
            user_repository=mock_user_repository,
            min_username_length=5,
            max_username_length=20,
            min_pin_length=6,
            max_pin_length=10,
        )
        assert service._min_username_length == 5
        assert service._max_username_length == 20
        assert service._min_pin_length == 6
        assert service._max_pin_length == 10

    def test_init_with_default_constraints(self, mock_user_repository):
        """Should initialize with default constraints."""
        service = AccountService(user_repository=mock_user_repository)
        assert service._min_username_length == 3
        assert service._max_username_length == 32
        assert service._min_pin_length == 4
        assert service._max_pin_length == 8


# =============================================================================
# Test Account Creation
# =============================================================================


class TestCreateAccount:
    """Tests for create_account method."""

    @pytest.mark.asyncio
    async def test_create_basic_account(self, account_service, mock_user_repository):
        """Should create a basic account."""
        result = await account_service.create_account(username="newuser")

        assert result.is_new is True
        assert result.user.username == "newuser"
        assert result.user.is_guest is False
        assert result.user.is_developer is False
        mock_user_repository.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_developer_account(self, account_service):
        """Should create a developer account."""
        result = await account_service.create_account(
            username="devuser",
            is_developer=True,
        )

        assert result.user.is_developer is True

    @pytest.mark.asyncio
    async def test_create_account_with_profile_data(self, account_service):
        """Should create account with profile data."""
        profile = {"avatar": "kaiju_01", "theme": "dark"}
        result = await account_service.create_account(
            username="profileuser",
            profile_data=profile,
        )

        assert result.user.profile_data == profile

    @pytest.mark.asyncio
    async def test_create_account_logs_audit(
        self,
        account_service,
        mock_audit_repository,
    ):
        """Should log audit event on account creation."""
        actor_id = str(uuid.uuid4())
        result = await account_service.create_account(
            username="audituser",
            actor_id=actor_id,
        )

        mock_audit_repository.log_event.assert_called_once()
        call_args = mock_audit_repository.log_event.call_args[0][0]
        assert call_args.event_type == AuditEventType.USER_CREATED
        assert call_args.action == AuditAction.CREATE
        assert call_args.actor_id == actor_id

    @pytest.mark.asyncio
    async def test_create_account_duplicate_username(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for duplicate username."""
        mock_user_repository.get_by_username.return_value = sample_user

        with pytest.raises(DuplicateUsernameError):
            await account_service.create_account(username="testuser")

    @pytest.mark.asyncio
    async def test_create_account_empty_username(self, account_service):
        """Should raise error for empty username."""
        with pytest.raises(ValueError, match="cannot be empty"):
            await account_service.create_account(username="")

    @pytest.mark.asyncio
    async def test_create_account_short_username(self, account_service):
        """Should raise error for short username."""
        with pytest.raises(ValueError, match="at least 3 characters"):
            await account_service.create_account(username="ab")

    @pytest.mark.asyncio
    async def test_create_account_long_username(self, account_service):
        """Should raise error for long username."""
        with pytest.raises(ValueError, match="at most 32 characters"):
            await account_service.create_account(username="a" * 33)

    @pytest.mark.asyncio
    async def test_create_account_invalid_characters(self, account_service):
        """Should raise error for invalid characters in username."""
        with pytest.raises(ValueError, match="only contain"):
            await account_service.create_account(username="user@name")

    @pytest.mark.asyncio
    async def test_create_account_without_audit(
        self,
        account_service_no_audit,
    ):
        """Should create account without audit repository."""
        result = await account_service_no_audit.create_account(username="noaudit")

        assert result.is_new is True
        assert result.audit_entry_id is None


# =============================================================================
# Test Guest Account Creation
# =============================================================================


class TestCreateGuestAccount:
    """Tests for create_guest_account method."""

    @pytest.mark.asyncio
    async def test_create_guest_account_auto_username(self, account_service):
        """Should create guest account with auto-generated username."""
        result = await account_service.create_guest_account()

        assert result.user.is_guest is True
        assert result.user.username.startswith("Guest_")

    @pytest.mark.asyncio
    async def test_create_guest_account_custom_username(self, account_service):
        """Should create guest account with custom username."""
        result = await account_service.create_guest_account(username="Guest_Custom")

        assert result.user.is_guest is True
        assert result.user.username == "Guest_Custom"


# =============================================================================
# Test Account Retrieval
# =============================================================================


class TestGetAccount:
    """Tests for get_account method."""

    @pytest.mark.asyncio
    async def test_get_existing_account(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return user when found."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.get_account(sample_user.id)

        assert result == sample_user
        mock_user_repository.get_by_id.assert_called_once_with(sample_user.id)

    @pytest.mark.asyncio
    async def test_get_nonexistent_account(self, account_service):
        """Should return None for nonexistent account."""
        result = await account_service.get_account("nonexistent-id")
        assert result is None


class TestGetAccountByUsername:
    """Tests for get_account_by_username method."""

    @pytest.mark.asyncio
    async def test_get_by_username_found(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return user when found by username."""
        mock_user_repository.get_by_username.return_value = sample_user

        result = await account_service.get_account_by_username("testuser")

        assert result == sample_user

    @pytest.mark.asyncio
    async def test_get_by_username_not_found(self, account_service):
        """Should return None for nonexistent username."""
        result = await account_service.get_account_by_username("nonexistent")
        assert result is None


class TestRequireAccount:
    """Tests for require_account method."""

    @pytest.mark.asyncio
    async def test_require_existing_account(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return user when found."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.require_account(sample_user.id)

        assert result == sample_user

    @pytest.mark.asyncio
    async def test_require_nonexistent_account(self, account_service):
        """Should raise UserNotFoundError for nonexistent account."""
        with pytest.raises(UserNotFoundError):
            await account_service.require_account("nonexistent-id")


class TestAccountExists:
    """Tests for account_exists method."""

    @pytest.mark.asyncio
    async def test_account_exists_true(
        self,
        account_service,
        mock_user_repository,
    ):
        """Should return True when account exists."""
        mock_user_repository.exists.return_value = True

        result = await account_service.account_exists("existing-id")

        assert result is True

    @pytest.mark.asyncio
    async def test_account_exists_false(self, account_service):
        """Should return False when account doesn't exist."""
        result = await account_service.account_exists("nonexistent-id")
        assert result is False


class TestUsernameExists:
    """Tests for username_exists method."""

    @pytest.mark.asyncio
    async def test_username_exists_true(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return True when username exists."""
        mock_user_repository.get_by_username.return_value = sample_user

        result = await account_service.username_exists("testuser")

        assert result is True

    @pytest.mark.asyncio
    async def test_username_exists_false(self, account_service):
        """Should return False when username doesn't exist."""
        result = await account_service.username_exists("nonexistent")
        assert result is False


# =============================================================================
# Test Account Update
# =============================================================================


class TestUpdateAccount:
    """Tests for update_account method."""

    @pytest.mark.asyncio
    async def test_update_username(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update username."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            username="newusername",
        )

        assert result.user.username == "newusername"
        assert "username" in result.changes
        assert result.changes["username"] == ("testuser", "newusername")

    @pytest.mark.asyncio
    async def test_update_level(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update level."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            level=10,
        )

        assert result.user.level == 10
        assert "level" in result.changes

    @pytest.mark.asyncio
    async def test_update_level_invalid(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for invalid level."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(ValueError, match="between 1 and 999"):
            await account_service.update_account(
                sample_user.id,
                level=1000,
            )

    @pytest.mark.asyncio
    async def test_update_profile_data(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update profile data."""
        mock_user_repository.get_by_id.return_value = sample_user
        new_profile = {"avatar": "new_avatar"}

        result = await account_service.update_account(
            sample_user.id,
            profile_data=new_profile,
        )

        assert result.user.profile_data == new_profile
        assert "profile_data" in result.changes

    @pytest.mark.asyncio
    async def test_update_is_active(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update is_active status."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            is_active=False,
        )

        assert result.user.is_active is False
        assert "is_active" in result.changes

    @pytest.mark.asyncio
    async def test_update_is_developer(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update is_developer status."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            is_developer=True,
        )

        assert result.user.is_developer is True
        assert "is_developer" in result.changes

    @pytest.mark.asyncio
    async def test_update_multiple_fields(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update multiple fields."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            username="newname",
            level=5,
        )

        assert result.user.username == "newname"
        assert result.user.level == 5
        assert len(result.changes) == 2

    @pytest.mark.asyncio
    async def test_update_no_changes(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should handle no changes gracefully."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            username="testuser",  # Same as current
        )

        assert result.changes == {}
        assert result.audit_entry_id is None

    @pytest.mark.asyncio
    async def test_update_logs_audit(
        self,
        account_service,
        mock_user_repository,
        mock_audit_repository,
        sample_user,
    ):
        """Should log audit event on update."""
        mock_user_repository.get_by_id.return_value = sample_user
        actor_id = str(uuid.uuid4())

        await account_service.update_account(
            sample_user.id,
            level=5,
            actor_id=actor_id,
        )

        mock_audit_repository.log_event.assert_called_once()
        call_args = mock_audit_repository.log_event.call_args[0][0]
        assert call_args.event_type == AuditEventType.USER_UPDATED
        assert call_args.actor_id == actor_id

    @pytest.mark.asyncio
    async def test_update_nonexistent_account(self, account_service):
        """Should raise error for nonexistent account."""
        with pytest.raises(UserNotFoundError):
            await account_service.update_account(
                "nonexistent-id",
                level=5,
            )

    @pytest.mark.asyncio
    async def test_update_duplicate_username(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error when changing to existing username."""
        other_user = User(id=str(uuid.uuid4()), username="taken")
        mock_user_repository.get_by_id.return_value = sample_user
        mock_user_repository.get_by_username.return_value = other_user

        with pytest.raises(DuplicateUsernameError):
            await account_service.update_account(
                sample_user.id,
                username="taken",
            )


class TestUpdateLastLogin:
    """Tests for update_last_login method."""

    @pytest.mark.asyncio
    async def test_update_last_login(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update last_login timestamp."""
        mock_user_repository.get_by_id.return_value = sample_user
        original_session_count = sample_user.session_count

        result = await account_service.update_last_login(sample_user.id)

        assert result.last_login is not None
        assert result.session_count == original_session_count + 1

    @pytest.mark.asyncio
    async def test_update_last_login_no_increment(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update last_login without incrementing session count."""
        mock_user_repository.get_by_id.return_value = sample_user
        original_session_count = sample_user.session_count

        result = await account_service.update_last_login(
            sample_user.id,
            increment_session_count=False,
        )

        assert result.session_count == original_session_count


class TestAddPlaytime:
    """Tests for add_playtime method."""

    @pytest.mark.asyncio
    async def test_add_playtime(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should add playtime to total."""
        mock_user_repository.get_by_id.return_value = sample_user
        original_playtime = sample_user.total_playtime_seconds

        result = await account_service.add_playtime(sample_user.id, 3600)

        assert result.total_playtime_seconds == original_playtime + 3600

    @pytest.mark.asyncio
    async def test_add_negative_playtime(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for negative playtime."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(ValueError, match="cannot be negative"):
            await account_service.add_playtime(sample_user.id, -100)


class TestUpdateProfileData:
    """Tests for update_profile_data method."""

    @pytest.mark.asyncio
    async def test_update_single_profile_key(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should update a single profile data key."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_profile_data(
            sample_user.id,
            key="avatar",
            value="kaiju_02",
        )

        assert result.profile_data["avatar"] == "kaiju_02"

    @pytest.mark.asyncio
    async def test_update_profile_data_preserves_existing(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should preserve existing profile data keys."""
        sample_user.profile_data = {"theme": "dark"}
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_profile_data(
            sample_user.id,
            key="avatar",
            value="kaiju_01",
        )

        assert result.profile_data["theme"] == "dark"
        assert result.profile_data["avatar"] == "kaiju_01"


# =============================================================================
# Test Account Deletion
# =============================================================================


class TestDeleteAccount:
    """Tests for delete_account method."""

    @pytest.mark.asyncio
    async def test_delete_existing_account(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should delete existing account."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.delete_account(sample_user.id)

        assert result is True
        mock_user_repository.delete.assert_called_once_with(sample_user.id)

    @pytest.mark.asyncio
    async def test_delete_nonexistent_account(self, account_service):
        """Should return False for nonexistent account."""
        result = await account_service.delete_account("nonexistent-id")
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_logs_audit(
        self,
        account_service,
        mock_user_repository,
        mock_audit_repository,
        sample_user,
    ):
        """Should log audit event on deletion."""
        mock_user_repository.get_by_id.return_value = sample_user
        actor_id = str(uuid.uuid4())

        await account_service.delete_account(sample_user.id, actor_id=actor_id)

        mock_audit_repository.log_event.assert_called_once()
        call_args = mock_audit_repository.log_event.call_args[0][0]
        assert call_args.event_type == AuditEventType.USER_DELETED
        assert call_args.action == AuditAction.DELETE

    @pytest.mark.asyncio
    async def test_delete_removes_role_assignments(
        self,
        account_service_full,
        mock_user_repository,
        mock_user_role_repository,
        sample_user,
    ):
        """Should attempt to remove role assignments on delete."""
        mock_user_repository.get_by_id.return_value = sample_user

        await account_service_full.delete_account(sample_user.id)

        mock_user_role_repository.remove_role.assert_called()


class TestDeactivateAccount:
    """Tests for deactivate_account method."""

    @pytest.mark.asyncio
    async def test_deactivate_account(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should deactivate account."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.deactivate_account(sample_user.id)

        assert result.is_active is False


class TestReactivateAccount:
    """Tests for reactivate_account method."""

    @pytest.mark.asyncio
    async def test_reactivate_account(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should reactivate account."""
        sample_user.is_active = False
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.reactivate_account(sample_user.id)

        assert result.is_active is True


# =============================================================================
# Test PIN Management
# =============================================================================


class TestSetPin:
    """Tests for set_pin method."""

    @pytest.mark.asyncio
    async def test_set_pin_success(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should set PIN successfully."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.set_pin(sample_user.id, "1234")

        assert result is True
        assert sample_user.pin_hash is not None
        assert sample_user.pin_salt is not None

    @pytest.mark.asyncio
    async def test_set_pin_empty(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for empty PIN."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(InvalidPinError, match="cannot be empty"):
            await account_service.set_pin(sample_user.id, "")

    @pytest.mark.asyncio
    async def test_set_pin_non_digits(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for non-digit PIN."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(InvalidPinError, match="only digits"):
            await account_service.set_pin(sample_user.id, "12ab")

    @pytest.mark.asyncio
    async def test_set_pin_too_short(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for short PIN."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(InvalidPinError, match="at least 4 digits"):
            await account_service.set_pin(sample_user.id, "123")

    @pytest.mark.asyncio
    async def test_set_pin_too_long(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error for long PIN."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(InvalidPinError, match="at most 8 digits"):
            await account_service.set_pin(sample_user.id, "123456789")

    @pytest.mark.asyncio
    async def test_set_pin_logs_audit(
        self,
        account_service,
        mock_user_repository,
        mock_audit_repository,
        sample_user,
    ):
        """Should log audit event when setting PIN."""
        mock_user_repository.get_by_id.return_value = sample_user

        await account_service.set_pin(sample_user.id, "1234")

        mock_audit_repository.log_event.assert_called_once()


class TestVerifyPin:
    """Tests for verify_pin method."""

    @pytest.mark.asyncio
    async def test_verify_correct_pin(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return True for correct PIN."""
        # First set the PIN
        mock_user_repository.get_by_id.return_value = sample_user
        await account_service.set_pin(sample_user.id, "1234")

        # Then verify
        result = await account_service.verify_pin(sample_user.id, "1234")

        assert result is True

    @pytest.mark.asyncio
    async def test_verify_incorrect_pin(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return False for incorrect PIN."""
        mock_user_repository.get_by_id.return_value = sample_user
        await account_service.set_pin(sample_user.id, "1234")

        result = await account_service.verify_pin(sample_user.id, "9999")

        assert result is False

    @pytest.mark.asyncio
    async def test_verify_pin_no_pin_set(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should raise error when no PIN is set."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(InvalidPinError, match="no PIN set"):
            await account_service.verify_pin(sample_user.id, "1234")


class TestRemovePin:
    """Tests for remove_pin method."""

    @pytest.mark.asyncio
    async def test_remove_existing_pin(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should remove existing PIN."""
        mock_user_repository.get_by_id.return_value = sample_user
        await account_service.set_pin(sample_user.id, "1234")

        result = await account_service.remove_pin(sample_user.id)

        assert result is True
        assert sample_user.pin_hash is None
        assert sample_user.pin_salt is None

    @pytest.mark.asyncio
    async def test_remove_pin_no_pin(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return False when no PIN to remove."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.remove_pin(sample_user.id)

        assert result is False


class TestHasPin:
    """Tests for has_pin method."""

    @pytest.mark.asyncio
    async def test_has_pin_true(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return True when PIN is set."""
        mock_user_repository.get_by_id.return_value = sample_user
        await account_service.set_pin(sample_user.id, "1234")

        result = await account_service.has_pin(sample_user.id)

        assert result is True

    @pytest.mark.asyncio
    async def test_has_pin_false(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should return False when no PIN is set."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.has_pin(sample_user.id)

        assert result is False


# =============================================================================
# Test Listing and Search
# =============================================================================


class TestListAccounts:
    """Tests for list_accounts method."""

    @pytest.mark.asyncio
    async def test_list_all_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should list all accounts."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]

        result = await account_service.list_accounts()

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_list_accounts_exclude_guests(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should exclude guest accounts."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]

        result = await account_service.list_accounts(include_guests=False)

        assert len(result) == 1
        assert not result[0].is_guest

    @pytest.mark.asyncio
    async def test_list_accounts_exclude_inactive(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should exclude inactive accounts."""
        inactive_user = User(
            id=str(uuid.uuid4()),
            username="inactive",
            is_active=False,
        )
        mock_user_repository.list_all.return_value = [sample_user, inactive_user]

        result = await account_service.list_accounts(include_inactive=False)

        assert len(result) == 1
        assert result[0].is_active


class TestSearchAccounts:
    """Tests for search_accounts method."""

    @pytest.mark.asyncio
    async def test_search_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should search accounts by query."""
        mock_user_repository.search.return_value = [sample_user]

        result = await account_service.search_accounts("test")

        assert len(result) == 1
        mock_user_repository.search.assert_called_once_with("test")


class TestGetAccountCount:
    """Tests for get_account_count method."""

    @pytest.mark.asyncio
    async def test_get_total_count(
        self,
        account_service,
        mock_user_repository,
    ):
        """Should get total account count."""
        mock_user_repository.count.return_value = 10

        result = await account_service.get_account_count()

        assert result == 10

    @pytest.mark.asyncio
    async def test_get_count_filtered(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should get filtered count."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]

        result = await account_service.get_account_count(include_guests=False)

        assert result == 1


class TestGetActiveAccounts:
    """Tests for get_active_accounts method."""

    @pytest.mark.asyncio
    async def test_get_active_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should get only active non-guest accounts."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]

        result = await account_service.get_active_accounts()

        assert len(result) == 1
        assert not result[0].is_guest


class TestGetGuestAccounts:
    """Tests for get_guest_accounts method."""

    @pytest.mark.asyncio
    async def test_get_guest_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should get only guest accounts."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]

        result = await account_service.get_guest_accounts()

        assert len(result) == 1
        assert result[0].is_guest


class TestGetDeveloperAccounts:
    """Tests for get_developer_accounts method."""

    @pytest.mark.asyncio
    async def test_get_developer_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should get only developer accounts."""
        dev_user = User(
            id=str(uuid.uuid4()),
            username="developer",
            is_developer=True,
        )
        mock_user_repository.list_all.return_value = [sample_user, dev_user]

        result = await account_service.get_developer_accounts()

        assert len(result) == 1
        assert result[0].is_developer


# =============================================================================
# Test Statistics
# =============================================================================


class TestGetStatistics:
    """Tests for get_statistics method."""

    @pytest.mark.asyncio
    async def test_get_statistics_empty(
        self,
        account_service,
        mock_user_repository,
    ):
        """Should return zero statistics for empty database."""
        mock_user_repository.list_all.return_value = []

        result = await account_service.get_statistics()

        assert result["total_accounts"] == 0
        assert result["active_accounts"] == 0
        assert result["guest_accounts"] == 0
        assert result["developer_accounts"] == 0
        assert result["accounts_with_pin"] == 0
        assert result["total_playtime_hours"] == 0
        assert result["average_level"] == 0

    @pytest.mark.asyncio
    async def test_get_statistics_with_data(
        self,
        account_service,
        mock_user_repository,
    ):
        """Should calculate statistics correctly."""
        user1 = User(
            id=str(uuid.uuid4()),
            username="user1",
            level=10,
            total_playtime_seconds=3600,
            is_active=True,
        )
        user2 = User(
            id=str(uuid.uuid4()),
            username="guest",
            level=5,
            total_playtime_seconds=7200,
            is_guest=True,
        )
        user3 = User(
            id=str(uuid.uuid4()),
            username="dev",
            level=100,
            total_playtime_seconds=0,
            is_developer=True,
            pin_hash="hash",
        )
        mock_user_repository.list_all.return_value = [user1, user2, user3]

        result = await account_service.get_statistics()

        assert result["total_accounts"] == 3
        assert result["active_accounts"] == 2  # user1 and dev (not guest)
        assert result["guest_accounts"] == 1
        assert result["developer_accounts"] == 1
        assert result["accounts_with_pin"] == 1
        assert result["total_playtime_hours"] == 3  # 10800 seconds = 3 hours
        assert result["average_level"] == 38.33  # (10 + 5 + 100) / 3


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestDeleteGuestAccounts:
    """Tests for delete_guest_accounts method."""

    @pytest.mark.asyncio
    async def test_delete_guest_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
        sample_guest_user,
    ):
        """Should delete all guest accounts."""
        mock_user_repository.list_all.return_value = [sample_user, sample_guest_user]
        mock_user_repository.get_by_id.return_value = sample_guest_user

        result = await account_service.delete_guest_accounts()

        assert result == 1


class TestDeleteInactiveAccounts:
    """Tests for delete_inactive_accounts method."""

    @pytest.mark.asyncio
    async def test_delete_inactive_accounts(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should delete all inactive accounts."""
        inactive_user = User(
            id=str(uuid.uuid4()),
            username="inactive",
            is_active=False,
        )
        mock_user_repository.list_all.return_value = [sample_user, inactive_user]
        mock_user_repository.get_by_id.return_value = inactive_user

        result = await account_service.delete_inactive_accounts()

        assert result == 1


# =============================================================================
# Test Validation Helpers
# =============================================================================


class TestValidateUsername:
    """Tests for _validate_username method."""

    def test_valid_username(self, account_service):
        """Should accept valid username."""
        account_service._validate_username("valid_user")  # No exception

    def test_valid_username_with_numbers(self, account_service):
        """Should accept username with numbers."""
        account_service._validate_username("user123")  # No exception

    def test_valid_username_with_hyphen(self, account_service):
        """Should accept username with hyphen."""
        account_service._validate_username("user-name")  # No exception

    def test_invalid_username_special_chars(self, account_service):
        """Should reject username with special characters."""
        with pytest.raises(ValueError):
            account_service._validate_username("user@name")

    def test_invalid_username_spaces(self, account_service):
        """Should reject username with spaces."""
        with pytest.raises(ValueError):
            account_service._validate_username("user name")


class TestValidatePin:
    """Tests for _validate_pin method."""

    def test_valid_pin(self, account_service):
        """Should accept valid PIN."""
        account_service._validate_pin("1234")  # No exception

    def test_valid_pin_max_length(self, account_service):
        """Should accept maximum length PIN."""
        account_service._validate_pin("12345678")  # No exception

    def test_invalid_pin_letters(self, account_service):
        """Should reject PIN with letters."""
        with pytest.raises(InvalidPinError):
            account_service._validate_pin("12ab")


class TestHashPin:
    """Tests for _hash_pin method."""

    def test_hash_produces_hex_string(self, account_service):
        """Should produce hex string hash."""
        result = account_service._hash_pin("1234", "salt123")
        assert isinstance(result, str)
        assert len(result) == 64  # SHA-256 produces 64 hex chars

    def test_same_input_same_hash(self, account_service):
        """Should produce same hash for same input."""
        hash1 = account_service._hash_pin("1234", "salt")
        hash2 = account_service._hash_pin("1234", "salt")
        assert hash1 == hash2

    def test_different_salt_different_hash(self, account_service):
        """Should produce different hash with different salt."""
        hash1 = account_service._hash_pin("1234", "salt1")
        hash2 = account_service._hash_pin("1234", "salt2")
        assert hash1 != hash2


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_create_account_unicode_username(self, account_service):
        """Should reject unicode characters in username."""
        with pytest.raises(ValueError):
            await account_service.create_account(username="ユーザー")

    @pytest.mark.asyncio
    async def test_update_nonexistent_returns_error(self, account_service):
        """Should raise error when updating nonexistent user."""
        with pytest.raises(UserNotFoundError):
            await account_service.update_account(
                "nonexistent-id",
                level=5,
            )

    @pytest.mark.asyncio
    async def test_level_boundary_min(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should accept minimum level value."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            level=1,
        )

        # No exception, but no changes either since level is already 1
        # Update to different level first to test
        sample_user.level = 10
        result = await account_service.update_account(
            sample_user.id,
            level=1,
        )
        assert result.user.level == 1

    @pytest.mark.asyncio
    async def test_level_boundary_max(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should accept maximum level value."""
        mock_user_repository.get_by_id.return_value = sample_user

        result = await account_service.update_account(
            sample_user.id,
            level=999,
        )

        assert result.user.level == 999

    @pytest.mark.asyncio
    async def test_level_below_min(
        self,
        account_service,
        mock_user_repository,
        sample_user,
    ):
        """Should reject level below minimum."""
        mock_user_repository.get_by_id.return_value = sample_user

        with pytest.raises(ValueError):
            await account_service.update_account(
                sample_user.id,
                level=0,
            )


# =============================================================================
# Test Use Cases
# =============================================================================


class TestUseCases:
    """Integration-style tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_account_lifecycle(
        self,
        account_service,
        mock_user_repository,
    ):
        """Test full account lifecycle: create -> update -> set PIN -> delete."""
        # Create account
        result = await account_service.create_account(username="lifecycle_user")
        user = result.user
        assert user.username == "lifecycle_user"

        # Make repository return the created user
        mock_user_repository.get_by_id.return_value = user

        # Update account
        update_result = await account_service.update_account(
            user.id,
            level=5,
            profile_data={"theme": "dark"},
        )
        assert update_result.user.level == 5

        # Set PIN
        await account_service.set_pin(user.id, "1234")
        assert await account_service.has_pin(user.id)

        # Verify PIN
        assert await account_service.verify_pin(user.id, "1234")
        assert not await account_service.verify_pin(user.id, "9999")

        # Delete account
        deleted = await account_service.delete_account(user.id)
        assert deleted

    @pytest.mark.asyncio
    async def test_guest_to_permanent_conversion(
        self,
        account_service,
        mock_user_repository,
    ):
        """Test converting guest account to permanent."""
        # Create guest account
        result = await account_service.create_guest_account()
        guest = result.user
        assert guest.is_guest

        # Make repository return the guest user
        mock_user_repository.get_by_id.return_value = guest
        mock_user_repository.get_by_username.return_value = None

        # Convert to permanent by updating username and guest status
        # Note: This would typically be a dedicated method, but can be done with updates
        guest.is_guest = False
        await account_service.update_account(
            guest.id,
            username="permanent_user",
        )

        assert guest.username == "permanent_user"
