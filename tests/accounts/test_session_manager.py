"""Unit tests for SessionManager.

This module provides comprehensive unit tests for the SessionManager,
including tests for login, logout, session tracking, PIN verification,
guest mode, timeout handling, and audit logging.

Test Coverage:
    - Service initialization and configuration
    - Login methods (by ID, by username, force login)
    - Guest login
    - Logout methods (normal and forced)
    - Current user/session access
    - Session timeout handling
    - Session history and statistics
    - Audit logging
    - Edge cases and error handling
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.exceptions import (
    InvalidPinError,
    UserNotFoundError,
)
from kaiju_guardians.accounts.models import (
    AuditAction,
    AuditEntry,
    AuditEventType,
    Session,
    User,
)
from kaiju_guardians.accounts.services.session_manager import (
    AccountInactiveError,
    AlreadyLoggedInError,
    LoginResult,
    LogoutResult,
    NotLoggedInError,
    SessionError,
    SessionExpiredError,
    SessionManager,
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
    return repo


@pytest.fixture
def mock_session_repository():
    """Create a mock session repository."""
    repo = AsyncMock()
    repo.get_by_id = AsyncMock(return_value=None)
    repo.create_session = AsyncMock()
    repo.end_session = AsyncMock()
    repo.get_active_session = AsyncMock(return_value=None)
    repo.get_user_sessions = AsyncMock(return_value=[])
    repo.list_all = AsyncMock(return_value=[])
    return repo


@pytest.fixture
def mock_audit_repository():
    """Create a mock audit repository."""
    repo = AsyncMock()
    repo.log_event = AsyncMock(side_effect=lambda e: e)
    return repo


@pytest.fixture
def mock_account_service():
    """Create a mock account service."""
    service = AsyncMock()
    service.verify_pin = AsyncMock(return_value=True)
    service.update_last_login = AsyncMock()
    service.add_playtime = AsyncMock()
    service.create_guest_account = AsyncMock()
    return service


@pytest.fixture
def session_manager(mock_user_repository, mock_session_repository):
    """Create a SessionManager instance with minimal mocked dependencies."""
    return SessionManager(
        user_repository=mock_user_repository,
        session_repository=mock_session_repository,
    )


@pytest.fixture
def session_manager_full(
    mock_user_repository,
    mock_session_repository,
    mock_audit_repository,
    mock_account_service,
):
    """Create a SessionManager with all dependencies."""
    return SessionManager(
        user_repository=mock_user_repository,
        session_repository=mock_session_repository,
        audit_repository=mock_audit_repository,
        account_service=mock_account_service,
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


@pytest.fixture
def sample_developer_user():
    """Create a sample developer user."""
    return User(
        id=str(uuid.uuid4()),
        username="devuser",
        level=1,
        is_active=True,
        is_guest=False,
        is_developer=True,
    )


@pytest.fixture
def sample_user_with_pin():
    """Create a sample user with PIN."""
    return User(
        id=str(uuid.uuid4()),
        username="pinuser",
        level=1,
        is_active=True,
        is_guest=False,
        is_developer=False,
        pin_hash="somehash",
        pin_salt="somesalt",
    )


@pytest.fixture
def sample_inactive_user():
    """Create a sample inactive user."""
    return User(
        id=str(uuid.uuid4()),
        username="inactiveuser",
        level=1,
        is_active=False,
        is_guest=False,
        is_developer=False,
    )


@pytest.fixture
def sample_session(sample_user):
    """Create a sample session."""
    return Session(
        id=str(uuid.uuid4()),
        user_id=sample_user.id,
        is_active=True,
        metadata={},
    )


@pytest.fixture
def sample_ended_session(sample_user):
    """Create a sample ended session."""
    session = Session(
        id=str(uuid.uuid4()),
        user_id=sample_user.id,
        is_active=False,
        duration_seconds=3600.0,
    )
    session.ended_at = _utcnow()
    return session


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
# Test Exception Classes
# =============================================================================


class TestSessionError:
    """Tests for SessionError exception."""

    def test_base_exception(self):
        """SessionError should be a valid exception."""
        with pytest.raises(SessionError):
            raise SessionError("Test error")


class TestNotLoggedInError:
    """Tests for NotLoggedInError exception."""

    def test_default_message(self):
        """Should have default message."""
        error = NotLoggedInError()
        assert "No user is currently logged in" in str(error)

    def test_custom_message(self):
        """Should accept custom message."""
        error = NotLoggedInError("Custom message")
        assert "Custom message" in str(error)


class TestAlreadyLoggedInError:
    """Tests for AlreadyLoggedInError exception."""

    def test_with_user_id(self):
        """Should include user_id in message."""
        error = AlreadyLoggedInError("user-123")
        assert "user-123" in str(error)
        assert error.user_id == "user-123"

    def test_custom_message(self):
        """Should accept custom message."""
        error = AlreadyLoggedInError("user-123", "Custom message")
        assert "Custom message" in str(error)


class TestSessionExpiredError:
    """Tests for SessionExpiredError exception."""

    def test_with_session_id(self):
        """Should include session_id."""
        error = SessionExpiredError("session-123")
        assert "session-123" in str(error)
        assert error.session_id == "session-123"

    def test_custom_message(self):
        """Should accept custom message."""
        error = SessionExpiredError("session-123", "Custom message")
        assert "Custom message" in str(error)


class TestAccountInactiveError:
    """Tests for AccountInactiveError exception."""

    def test_with_user_id(self):
        """Should include user_id."""
        error = AccountInactiveError("user-123")
        assert "user-123" in str(error)
        assert error.user_id == "user-123"

    def test_custom_message(self):
        """Should accept custom message."""
        error = AccountInactiveError("user-123", "Custom message")
        assert "Custom message" in str(error)


# =============================================================================
# Test LoginResult
# =============================================================================


class TestLoginResult:
    """Tests for LoginResult dataclass."""

    def test_creation_with_all_fields(self, sample_user, sample_session):
        """Should create result with all fields."""
        result = LoginResult(
            user=sample_user,
            session=sample_session,
            is_guest=False,
            was_existing_session=True,
            audit_entry_id="audit-123",
        )
        assert result.user == sample_user
        assert result.session == sample_session
        assert result.is_guest is False
        assert result.was_existing_session is True
        assert result.audit_entry_id == "audit-123"

    def test_creation_with_defaults(self, sample_user, sample_session):
        """Should create result with default values."""
        result = LoginResult(
            user=sample_user,
            session=sample_session,
        )
        assert result.is_guest is False
        assert result.was_existing_session is False
        assert result.audit_entry_id is None


# =============================================================================
# Test LogoutResult
# =============================================================================


class TestLogoutResult:
    """Tests for LogoutResult dataclass."""

    def test_creation_with_all_fields(self):
        """Should create result with all fields."""
        result = LogoutResult(
            user_id="user-123",
            session_id="session-456",
            session_duration_seconds=3600.0,
            playtime_added=True,
            audit_entry_id="audit-789",
        )
        assert result.user_id == "user-123"
        assert result.session_id == "session-456"
        assert result.session_duration_seconds == 3600.0
        assert result.playtime_added is True
        assert result.audit_entry_id == "audit-789"

    def test_creation_with_defaults(self):
        """Should create result with default values."""
        result = LogoutResult(
            user_id="user-123",
            session_id="session-456",
            session_duration_seconds=1800.0,
        )
        assert result.playtime_added is False
        assert result.audit_entry_id is None


# =============================================================================
# Test SessionManager Initialization
# =============================================================================


class TestSessionManagerInit:
    """Tests for SessionManager initialization."""

    def test_init_with_required_dependencies(
        self,
        mock_user_repository,
        mock_session_repository,
    ):
        """Should initialize with required dependencies."""
        manager = SessionManager(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
        )
        assert manager._user_repository == mock_user_repository
        assert manager._session_repository == mock_session_repository
        assert manager._audit_repository is None
        assert manager._account_service is None
        assert manager._session_timeout == 0
        assert manager._current_session is None
        assert manager._current_user is None

    def test_init_with_all_dependencies(
        self,
        mock_user_repository,
        mock_session_repository,
        mock_audit_repository,
        mock_account_service,
    ):
        """Should initialize with all dependencies."""
        manager = SessionManager(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
            audit_repository=mock_audit_repository,
            account_service=mock_account_service,
            session_timeout=3600,
        )
        assert manager._audit_repository == mock_audit_repository
        assert manager._account_service == mock_account_service
        assert manager._session_timeout == 3600

    def test_default_timeout(self, session_manager):
        """Should have default timeout of 0 (no timeout)."""
        assert session_manager._session_timeout == 0


# =============================================================================
# Test Login
# =============================================================================


class TestLogin:
    """Tests for login functionality."""

    @pytest.mark.asyncio
    async def test_login_by_user_id(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should login by user_id."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login(user_id=sample_user.id)

        assert result.user == sample_user
        assert result.session == sample_session
        assert result.is_guest is False
        assert session_manager.is_logged_in()
        mock_user_repository.get_by_id.assert_called_once_with(sample_user.id)

    @pytest.mark.asyncio
    async def test_login_by_username(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should login by username."""
        mock_user_repository.get_by_username.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login(username=sample_user.username)

        assert result.user == sample_user
        mock_user_repository.get_by_username.assert_called_once_with(
            sample_user.username
        )

    @pytest.mark.asyncio
    async def test_login_no_identifier_raises_error(self, session_manager):
        """Should raise ValueError if no identifier provided."""
        with pytest.raises(
            ValueError, match="Either user_id or username must be provided"
        ):
            await session_manager.login()

    @pytest.mark.asyncio
    async def test_login_user_not_found(
        self,
        session_manager,
        mock_user_repository,
    ):
        """Should raise UserNotFoundError if user doesn't exist."""
        mock_user_repository.get_by_id.return_value = None

        with pytest.raises(UserNotFoundError):
            await session_manager.login(user_id="nonexistent")

    @pytest.mark.asyncio
    async def test_login_inactive_account(
        self,
        session_manager,
        mock_user_repository,
        sample_inactive_user,
    ):
        """Should raise AccountInactiveError for inactive accounts."""
        mock_user_repository.get_by_id.return_value = sample_inactive_user

        with pytest.raises(AccountInactiveError):
            await session_manager.login(user_id=sample_inactive_user.id)

    @pytest.mark.asyncio
    async def test_login_already_logged_in_raises_error(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should raise AlreadyLoggedInError if already logged in."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        await session_manager.login(user_id=sample_user.id)

        with pytest.raises(AlreadyLoggedInError):
            await session_manager.login(user_id=sample_user.id)

    @pytest.mark.asyncio
    async def test_login_force_ends_existing_session(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should end existing session when force=True."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        # First login
        await session_manager.login(user_id=sample_user.id)
        first_session = session_manager.get_current_session()

        # Force login again
        result = await session_manager.login(user_id=sample_user.id, force=True)

        assert result.user == sample_user
        mock_session_repository.end_session.assert_called()

    @pytest.mark.asyncio
    async def test_login_with_existing_active_session_for_user(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should end existing active session for the same user."""
        existing_session = Session(
            id=str(uuid.uuid4()),
            user_id=sample_user.id,
            is_active=True,
        )
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.get_active_session.return_value = existing_session
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login(user_id=sample_user.id)

        assert result.was_existing_session is True
        mock_session_repository.end_session.assert_called_once_with(existing_session.id)


class TestLoginWithPin:
    """Tests for login with PIN verification."""

    @pytest.mark.asyncio
    async def test_login_with_pin_success(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_account_service,
        sample_user_with_pin,
        sample_session,
    ):
        """Should login successfully with valid PIN."""
        mock_user_repository.get_by_id.return_value = sample_user_with_pin
        mock_session_repository.create_session.return_value = sample_session
        mock_account_service.verify_pin.return_value = True

        result = await session_manager_full.login(
            user_id=sample_user_with_pin.id,
            pin="1234",
        )

        assert result.user == sample_user_with_pin
        mock_account_service.verify_pin.assert_called_once_with(
            sample_user_with_pin.id, "1234"
        )

    @pytest.mark.asyncio
    async def test_login_pin_required_but_not_provided(
        self,
        session_manager_full,
        mock_user_repository,
        sample_user_with_pin,
    ):
        """Should raise InvalidPinError if PIN required but not provided."""
        mock_user_repository.get_by_id.return_value = sample_user_with_pin

        with pytest.raises(InvalidPinError, match="PIN is required"):
            await session_manager_full.login(user_id=sample_user_with_pin.id)

    @pytest.mark.asyncio
    async def test_login_invalid_pin(
        self,
        session_manager_full,
        mock_user_repository,
        mock_account_service,
        sample_user_with_pin,
    ):
        """Should raise InvalidPinError for invalid PIN."""
        mock_user_repository.get_by_id.return_value = sample_user_with_pin
        mock_account_service.verify_pin.return_value = False

        with pytest.raises(InvalidPinError, match="Invalid PIN"):
            await session_manager_full.login(
                user_id=sample_user_with_pin.id,
                pin="wrong",
            )

    @pytest.mark.asyncio
    async def test_login_pin_no_account_service(
        self,
        session_manager,
        mock_user_repository,
        sample_user_with_pin,
    ):
        """Should raise InvalidPinError if no AccountService configured."""
        mock_user_repository.get_by_id.return_value = sample_user_with_pin

        with pytest.raises(InvalidPinError, match="AccountService not configured"):
            await session_manager.login(
                user_id=sample_user_with_pin.id,
                pin="1234",
            )


# =============================================================================
# Test Guest Login
# =============================================================================


class TestGuestLogin:
    """Tests for guest login functionality."""

    @pytest.mark.asyncio
    async def test_login_as_guest_with_account_service(
        self,
        session_manager_full,
        mock_session_repository,
        mock_account_service,
        sample_guest_user,
        sample_session,
    ):
        """Should create guest via AccountService."""
        from kaiju_guardians.accounts.services.account_service import (
            AccountCreationResult,
        )

        mock_account_service.create_guest_account.return_value = AccountCreationResult(
            user=sample_guest_user,
            is_new=True,
        )
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager_full.login_as_guest()

        assert result.user == sample_guest_user
        assert result.is_guest is True
        mock_account_service.create_guest_account.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_as_guest_without_account_service(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_session,
    ):
        """Should create guest directly without AccountService."""
        mock_user_repository.create.side_effect = lambda u: u
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login_as_guest()

        assert result.is_guest is True
        assert result.user.is_guest is True
        assert result.user.username.startswith("Guest_")

    @pytest.mark.asyncio
    async def test_login_as_guest_already_logged_in(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should raise AlreadyLoggedInError if already logged in."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        await session_manager.login(user_id=sample_user.id)

        with pytest.raises(AlreadyLoggedInError):
            await session_manager.login_as_guest()

    @pytest.mark.asyncio
    async def test_login_as_guest_force(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should allow force guest login."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_user_repository.create.side_effect = lambda u: u
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager.login(user_id=sample_user.id)
        result = await session_manager.login_as_guest(force=True)

        assert result.is_guest is True


class TestLoginByUsername:
    """Tests for login_by_username convenience method."""

    @pytest.mark.asyncio
    async def test_login_by_username(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should login by username."""
        mock_user_repository.get_by_username.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login_by_username(sample_user.username)

        assert result.user == sample_user
        mock_user_repository.get_by_username.assert_called_with(sample_user.username)


# =============================================================================
# Test Logout
# =============================================================================


class TestLogout:
    """Tests for logout functionality."""

    @pytest.mark.asyncio
    async def test_logout_success(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should logout successfully."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager.login(user_id=sample_user.id)
        result = await session_manager.logout()

        assert result.user_id == sample_user.id
        assert result.session_id == sample_session.id
        assert not session_manager.is_logged_in()

    @pytest.mark.asyncio
    async def test_logout_not_logged_in(self, session_manager):
        """Should raise NotLoggedInError if not logged in."""
        with pytest.raises(NotLoggedInError):
            await session_manager.logout()

    @pytest.mark.asyncio
    async def test_logout_adds_playtime(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_account_service,
        sample_user,
        sample_session,
    ):
        """Should add playtime on logout when account_service available."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager_full.login(user_id=sample_user.id)
        result = await session_manager_full.logout(add_playtime=True)

        assert result.playtime_added is True
        mock_account_service.add_playtime.assert_called()

    @pytest.mark.asyncio
    async def test_logout_skip_playtime(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_account_service,
        sample_user,
        sample_session,
    ):
        """Should skip playtime if add_playtime=False."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager_full.login(user_id=sample_user.id)
        result = await session_manager_full.logout(add_playtime=False)

        assert result.playtime_added is False
        mock_account_service.add_playtime.assert_not_called()


class TestForceLogout:
    """Tests for force logout functionality."""

    @pytest.mark.asyncio
    async def test_force_logout_with_active_session(
        self,
        session_manager,
        mock_session_repository,
        sample_session,
    ):
        """Should force logout user with active session."""
        mock_session_repository.get_active_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        result = await session_manager.force_logout(
            user_id=sample_session.user_id,
            reason="Admin action",
        )

        assert result is not None
        assert result.user_id == sample_session.user_id
        mock_session_repository.end_session.assert_called_once_with(sample_session.id)

    @pytest.mark.asyncio
    async def test_force_logout_no_active_session(
        self,
        session_manager,
        mock_session_repository,
    ):
        """Should return None if user has no active session."""
        mock_session_repository.get_active_session.return_value = None

        result = await session_manager.force_logout(user_id="nonexistent")

        assert result is None

    @pytest.mark.asyncio
    async def test_force_logout_clears_current_if_same_user(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should clear current state if forcing logout of current user."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.get_active_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager.login(user_id=sample_user.id)
        assert session_manager.is_logged_in()

        await session_manager.force_logout(user_id=sample_user.id)

        assert not session_manager.is_logged_in()


# =============================================================================
# Test Current User/Session Access
# =============================================================================


class TestCurrentUserAccess:
    """Tests for current user access methods."""

    def test_get_current_user_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return current user when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.get_current_user()

        assert result == sample_user

    def test_get_current_user_not_logged_in(self, session_manager):
        """Should return None when not logged in."""
        result = session_manager.get_current_user()
        assert result is None

    def test_require_current_user_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return user when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.require_current_user()

        assert result == sample_user

    def test_require_current_user_not_logged_in(self, session_manager):
        """Should raise NotLoggedInError when not logged in."""
        with pytest.raises(NotLoggedInError):
            session_manager.require_current_user()


class TestCurrentSessionAccess:
    """Tests for current session access methods."""

    def test_get_current_session_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return current session when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.get_current_session()

        assert result == sample_session

    def test_get_current_session_not_logged_in(self, session_manager):
        """Should return None when not logged in."""
        result = session_manager.get_current_session()
        assert result is None

    def test_require_current_session_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return session when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.require_current_session()

        assert result == sample_session

    def test_require_current_session_not_logged_in(self, session_manager):
        """Should raise NotLoggedInError when not logged in."""
        with pytest.raises(NotLoggedInError):
            session_manager.require_current_session()


class TestLoginStateChecks:
    """Tests for login state check methods."""

    def test_is_logged_in_true(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return True when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        assert session_manager.is_logged_in() is True

    def test_is_logged_in_false(self, session_manager):
        """Should return False when not logged in."""
        assert session_manager.is_logged_in() is False

    def test_is_guest_true(
        self,
        session_manager,
        sample_guest_user,
        sample_session,
    ):
        """Should return True for guest user."""
        session_manager._current_user = sample_guest_user
        session_manager._current_session = sample_session

        assert session_manager.is_guest() is True

    def test_is_guest_false(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return False for non-guest user."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        assert session_manager.is_guest() is False

    def test_is_guest_not_logged_in(self, session_manager):
        """Should return False when not logged in."""
        assert session_manager.is_guest() is False

    def test_is_developer_true(
        self,
        session_manager,
        sample_developer_user,
        sample_session,
    ):
        """Should return True for developer user."""
        session_manager._current_user = sample_developer_user
        session_manager._current_session = sample_session

        assert session_manager.is_developer() is True

    def test_is_developer_false(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return False for non-developer user."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        assert session_manager.is_developer() is False

    def test_is_developer_not_logged_in(self, session_manager):
        """Should return False when not logged in."""
        assert session_manager.is_developer() is False


# =============================================================================
# Test Session Timeout Handling
# =============================================================================


class TestSessionTimeout:
    """Tests for session timeout handling."""

    @pytest.mark.asyncio
    async def test_is_session_valid_true(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return True for valid session."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = await session_manager.is_session_valid()

        assert result is True

    @pytest.mark.asyncio
    async def test_is_session_valid_not_logged_in(self, session_manager):
        """Should return False when not logged in."""
        result = await session_manager.is_session_valid()
        assert result is False

    @pytest.mark.asyncio
    async def test_is_session_valid_inactive_session(
        self,
        session_manager,
        sample_user,
        sample_ended_session,
    ):
        """Should return False for inactive session."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_ended_session

        result = await session_manager.is_session_valid()

        assert result is False

    @pytest.mark.asyncio
    async def test_is_session_valid_timeout_exceeded(
        self,
        mock_user_repository,
        mock_session_repository,
        sample_user,
    ):
        """Should return False when timeout exceeded."""
        # Create session that started a long time ago
        old_session = Session(
            id=str(uuid.uuid4()),
            user_id=sample_user.id,
            started_at=_utcnow() - timedelta(hours=2),
            is_active=True,
        )

        manager = SessionManager(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
            session_timeout=3600,  # 1 hour timeout
        )
        manager._current_user = sample_user
        manager._current_session = old_session

        result = await manager.is_session_valid()

        assert result is False

    @pytest.mark.asyncio
    async def test_check_session_timeout_valid(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return True for valid session."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = await session_manager.check_session_timeout()

        assert result is True

    @pytest.mark.asyncio
    async def test_check_session_timeout_not_logged_in(self, session_manager):
        """Should raise NotLoggedInError."""
        with pytest.raises(NotLoggedInError):
            await session_manager.check_session_timeout()

    @pytest.mark.asyncio
    async def test_check_session_timeout_expired(
        self,
        mock_user_repository,
        mock_session_repository,
        sample_user,
    ):
        """Should logout and raise SessionExpiredError when expired."""
        old_session = Session(
            id=str(uuid.uuid4()),
            user_id=sample_user.id,
            started_at=_utcnow() - timedelta(hours=2),
            is_active=True,
        )
        mock_session_repository.end_session.return_value = old_session

        manager = SessionManager(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
            session_timeout=3600,
        )
        manager._current_user = sample_user
        manager._current_session = old_session

        with pytest.raises(SessionExpiredError):
            await manager.check_session_timeout()

        assert not manager.is_logged_in()


class TestTimeoutConfiguration:
    """Tests for timeout configuration methods."""

    def test_get_session_timeout(self, session_manager):
        """Should return configured timeout."""
        session_manager._session_timeout = 3600

        assert session_manager.get_session_timeout() == 3600

    def test_set_session_timeout(self, session_manager):
        """Should set timeout."""
        session_manager.set_session_timeout(7200)

        assert session_manager._session_timeout == 7200

    def test_set_session_timeout_negative_raises_error(self, session_manager):
        """Should raise ValueError for negative timeout."""
        with pytest.raises(ValueError, match="cannot be negative"):
            session_manager.set_session_timeout(-1)

    def test_set_session_timeout_zero(self, session_manager):
        """Should allow zero timeout (no timeout)."""
        session_manager.set_session_timeout(0)

        assert session_manager._session_timeout == 0


class TestSessionDuration:
    """Tests for session duration methods."""

    def test_get_session_duration_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return session duration when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.get_session_duration()

        assert result is not None
        assert result >= 0

    def test_get_session_duration_not_logged_in(self, session_manager):
        """Should return None when not logged in."""
        result = session_manager.get_session_duration()
        assert result is None

    def test_get_time_remaining_with_timeout(
        self,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should return time remaining with timeout configured."""
        manager = SessionManager(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
            session_timeout=3600,
        )
        manager._current_user = sample_user
        manager._current_session = sample_session

        result = manager.get_time_remaining()

        assert result is not None
        assert result > 0

    def test_get_time_remaining_no_timeout(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should return None when no timeout configured."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = session_manager.get_time_remaining()

        assert result is None

    def test_get_time_remaining_not_logged_in(self, session_manager):
        """Should return None when not logged in."""
        result = session_manager.get_time_remaining()
        assert result is None


class TestRefreshSession:
    """Tests for session refresh."""

    @pytest.mark.asyncio
    async def test_refresh_session_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should update session metadata."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = await session_manager.refresh_session()

        assert result == sample_session
        assert "last_activity" in sample_session.metadata

    @pytest.mark.asyncio
    async def test_refresh_session_not_logged_in(self, session_manager):
        """Should return None when not logged in."""
        result = await session_manager.refresh_session()
        assert result is None


# =============================================================================
# Test Session History
# =============================================================================


class TestSessionHistory:
    """Tests for session history methods."""

    @pytest.mark.asyncio
    async def test_get_user_sessions_current_user(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should get sessions for current user."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = [sample_session]

        result = await session_manager.get_user_sessions()

        assert len(result) == 1
        mock_session_repository.get_user_sessions.assert_called_with(sample_user.id)

    @pytest.mark.asyncio
    async def test_get_user_sessions_specific_user(
        self,
        session_manager,
        mock_session_repository,
        sample_session,
    ):
        """Should get sessions for specific user."""
        mock_session_repository.get_user_sessions.return_value = [sample_session]

        result = await session_manager.get_user_sessions(user_id="specific-user")

        mock_session_repository.get_user_sessions.assert_called_with("specific-user")

    @pytest.mark.asyncio
    async def test_get_user_sessions_not_logged_in(self, session_manager):
        """Should raise NotLoggedInError if no user_id and not logged in."""
        with pytest.raises(NotLoggedInError):
            await session_manager.get_user_sessions()

    @pytest.mark.asyncio
    async def test_get_user_sessions_with_limit(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should respect limit parameter."""
        sessions = [sample_session] * 10
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = sessions

        result = await session_manager.get_user_sessions(limit=5)

        assert len(result) == 5

    @pytest.mark.asyncio
    async def test_get_active_sessions(
        self,
        session_manager,
        mock_session_repository,
        sample_session,
        sample_ended_session,
    ):
        """Should return only active sessions."""
        mock_session_repository.list_all.return_value = [
            sample_session,
            sample_ended_session,
        ]

        result = await session_manager.get_active_sessions()

        assert len(result) == 1
        assert result[0].is_active is True

    @pytest.mark.asyncio
    async def test_get_session_count(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should return session count."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = [
            sample_session,
            sample_session,
        ]

        result = await session_manager.get_session_count()

        assert result == 2


# =============================================================================
# Test Statistics
# =============================================================================


class TestSessionStatistics:
    """Tests for session statistics methods."""

    @pytest.mark.asyncio
    async def test_get_session_statistics(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
        sample_ended_session,
    ):
        """Should return session statistics."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = [
            sample_session,
            sample_ended_session,
        ]

        result = await session_manager.get_session_statistics()

        assert "total_sessions" in result
        assert result["total_sessions"] == 2
        assert "total_playtime_seconds" in result
        assert "average_session_seconds" in result
        assert "longest_session_seconds" in result
        assert "shortest_session_seconds" in result
        assert "first_session" in result
        assert "last_session" in result

    @pytest.mark.asyncio
    async def test_get_session_statistics_empty(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should return empty statistics for user with no sessions."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = []

        result = await session_manager.get_session_statistics()

        assert result["total_sessions"] == 0
        assert result["total_playtime_seconds"] == 0.0
        assert result["first_session"] is None
        assert result["last_session"] is None

    @pytest.mark.asyncio
    async def test_get_global_session_statistics(
        self,
        session_manager,
        mock_session_repository,
        sample_session,
        sample_ended_session,
    ):
        """Should return global statistics."""
        mock_session_repository.list_all.return_value = [
            sample_session,
            sample_ended_session,
        ]

        result = await session_manager.get_global_session_statistics()

        assert "total_sessions" in result
        assert result["total_sessions"] == 2
        assert "active_sessions" in result
        assert result["active_sessions"] == 1
        assert "unique_users" in result
        assert "total_playtime_seconds" in result
        assert "average_session_seconds" in result


# =============================================================================
# Test Audit Logging
# =============================================================================


class TestAuditLogging:
    """Tests for audit logging."""

    @pytest.mark.asyncio
    async def test_login_logs_audit_event(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_audit_repository,
        sample_user,
        sample_session,
    ):
        """Should log audit event on login."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager_full.login(user_id=sample_user.id)

        mock_audit_repository.log_event.assert_called_once()
        assert result.audit_entry_id is not None

    @pytest.mark.asyncio
    async def test_logout_logs_audit_event(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_audit_repository,
        sample_user,
        sample_session,
    ):
        """Should log audit event on logout."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager_full.login(user_id=sample_user.id)
        mock_audit_repository.reset_mock()

        result = await session_manager_full.logout()

        mock_audit_repository.log_event.assert_called_once()
        assert result.audit_entry_id is not None

    @pytest.mark.asyncio
    async def test_no_audit_without_repository(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should not fail without audit repository."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        result = await session_manager.login(user_id=sample_user.id)

        assert result.audit_entry_id is None


# =============================================================================
# Test Context Management
# =============================================================================


class TestContextManagement:
    """Tests for async context management."""

    @pytest.mark.asyncio
    async def test_context_manager_entry(
        self,
        session_manager,
    ):
        """Should return self on entry."""
        async with session_manager as manager:
            assert manager is session_manager

    @pytest.mark.asyncio
    async def test_context_manager_logout_on_exit(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should logout on exit if logged in."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        async with session_manager as manager:
            await manager.login(user_id=sample_user.id)
            assert manager.is_logged_in()

        assert not session_manager.is_logged_in()


# =============================================================================
# Test __repr__
# =============================================================================


class TestRepr:
    """Tests for __repr__ method."""

    def test_repr_not_logged_in(self, session_manager):
        """Should show no user/session when not logged in."""
        result = repr(session_manager)

        assert "no user" in result
        assert "no session" in result

    def test_repr_logged_in(
        self,
        session_manager,
        sample_user,
        sample_session,
    ):
        """Should show user and session when logged in."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session

        result = repr(session_manager)

        assert sample_user.username in result
        assert sample_session.id[:8] in result


# =============================================================================
# Test Integration Scenarios
# =============================================================================


class TestIntegrationScenarios:
    """Integration-style tests for common usage scenarios."""

    @pytest.mark.asyncio
    async def test_full_login_logout_cycle(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_account_service,
        sample_user,
        sample_session,
    ):
        """Should handle full login/logout cycle."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        # Login
        login_result = await session_manager_full.login(user_id=sample_user.id)
        assert login_result.user == sample_user
        assert session_manager_full.is_logged_in()

        # Check current state
        assert session_manager_full.get_current_user() == sample_user
        assert session_manager_full.get_current_session() == sample_session

        # Logout
        logout_result = await session_manager_full.logout()
        assert logout_result.user_id == sample_user.id
        assert not session_manager_full.is_logged_in()

    @pytest.mark.asyncio
    async def test_guest_to_regular_user_switch(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should allow switching from guest to regular user."""
        mock_user_repository.create.side_effect = lambda u: u
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        # Login as guest
        guest_result = await session_manager.login_as_guest()
        assert guest_result.is_guest is True

        # Switch to regular user (force)
        user_result = await session_manager.login(
            user_id=sample_user.id,
            force=True,
        )
        assert user_result.user == sample_user
        assert not session_manager.is_guest()

    @pytest.mark.asyncio
    async def test_multiple_session_scenario(
        self,
        session_manager_full,
        mock_user_repository,
        mock_session_repository,
        mock_account_service,
        sample_user,
    ):
        """Should handle multiple login/logout cycles."""
        mock_user_repository.get_by_id.return_value = sample_user

        session_count = 0

        def create_new_session(user_id, metadata=None):
            nonlocal session_count
            session_count += 1
            return Session(
                id=str(uuid.uuid4()),
                user_id=user_id,
                is_active=True,
                metadata=metadata or {},
            )

        mock_session_repository.create_session.side_effect = create_new_session
        mock_session_repository.end_session.side_effect = lambda sid: Session(
            id=sid,
            user_id=sample_user.id,
            is_active=False,
            duration_seconds=100.0,
        )

        # Three login/logout cycles
        for _ in range(3):
            await session_manager_full.login(user_id=sample_user.id)
            assert session_manager_full.is_logged_in()
            await session_manager_full.logout()
            assert not session_manager_full.is_logged_in()

        assert session_count == 3


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_login_with_metadata(
        self,
        session_manager,
        mock_user_repository,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should pass metadata to session creation."""
        mock_user_repository.get_by_id.return_value = sample_user
        mock_session_repository.create_session.return_value = sample_session

        metadata = {"device": "desktop", "version": "1.0.0"}
        await session_manager.login(user_id=sample_user.id, metadata=metadata)

        call_args = mock_session_repository.create_session.call_args
        # Check kwargs first, then positional args
        passed_metadata = call_args.kwargs.get("metadata", {})
        assert "login_method" in passed_metadata
        assert "device" in passed_metadata
        assert passed_metadata["device"] == "desktop"

    @pytest.mark.asyncio
    async def test_force_logout_adds_playtime(
        self,
        session_manager_full,
        mock_session_repository,
        mock_account_service,
        sample_session,
    ):
        """Should add playtime on force logout."""
        mock_session_repository.get_active_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session

        await session_manager_full.force_logout(
            user_id=sample_session.user_id,
        )

        mock_account_service.add_playtime.assert_called()

    @pytest.mark.asyncio
    async def test_force_logout_handles_user_not_found(
        self,
        session_manager_full,
        mock_session_repository,
        mock_account_service,
        sample_session,
    ):
        """Should handle UserNotFoundError during force logout playtime."""
        mock_session_repository.get_active_session.return_value = sample_session
        mock_session_repository.end_session.return_value = sample_session
        mock_account_service.add_playtime.side_effect = UserNotFoundError("user")

        # Should not raise
        result = await session_manager_full.force_logout(
            user_id=sample_session.user_id,
        )

        assert result is not None
        assert result.playtime_added is False

    @pytest.mark.asyncio
    async def test_statistics_with_only_active_sessions(
        self,
        session_manager,
        mock_session_repository,
        sample_user,
        sample_session,
    ):
        """Should calculate stats correctly with only active sessions."""
        session_manager._current_user = sample_user
        session_manager._current_session = sample_session
        mock_session_repository.get_user_sessions.return_value = [sample_session]

        result = await session_manager.get_session_statistics()

        assert result["total_sessions"] == 1
        # Active session should still calculate duration
        assert result["total_playtime_seconds"] >= 0
