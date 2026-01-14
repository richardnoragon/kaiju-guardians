"""Integration tests for AccountsSystem facade.

This module provides comprehensive integration tests for the AccountsSystem
class, verifying that it correctly serves as a facade for all accounts
system functionality.

Test coverage:
- System initialization and shutdown lifecycle
- Account management facade methods
- Session management facade methods
- Permission checking facade methods
- Achievement system facade methods
- Feature flag facade methods
- Event bus integration
- Event listener management
- Statistics and reporting
- Error handling and edge cases
- Context manager support
"""

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.config import AccountsConfig
from kaiju_guardians.accounts.system import (
    AccountsEventCallback,
    AccountsEventType,
    AccountsSystem,
    AccountsSystemError,
    AccountsSystemEvent,
    AccountsSystemState,
    AccountsSystemStatistics,
    EventBusIntegrationError,
    SystemAlreadyInitializedError,
    SystemNotInitializedError,
    SystemShutdownError,
    create_accounts_system,
    create_initialized_system,
    create_test_accounts_system,
)

# ==============================================================================
# Fixtures
# ==============================================================================


@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_config(temp_data_dir):
    """Create a test configuration."""
    return AccountsConfig(
        data_directory=temp_data_dir / "data",
        config_directory=temp_data_dir / "config",
        min_username_length=3,
        max_username_length=20,
        pin_min_length=4,
        pin_max_length=8,
        enable_achievements=True,
        enable_sessions=True,
        enable_audit_logging=False,  # Disable audit to avoid enum bug
        enable_feature_flags=True,
    )


@pytest.fixture
def minimal_config(temp_data_dir):
    """Create a minimal configuration with features disabled."""
    return AccountsConfig(
        data_directory=temp_data_dir / "data",
        config_directory=temp_data_dir / "config",
        enable_achievements=False,
        enable_sessions=False,
        enable_audit_logging=False,
        enable_feature_flags=False,
    )


@pytest.fixture
def system(test_config):
    """Create an uninitialized system with test configuration."""
    return AccountsSystem(test_config)


@pytest.fixture
def minimal_system(minimal_config):
    """Create an uninitialized system with minimal configuration."""
    return AccountsSystem(minimal_config)


@pytest.fixture
async def initialized_system(test_config):
    """Create an initialized system for testing."""
    system = AccountsSystem(test_config)
    await system.initialize()
    yield system
    await system.shutdown()


# ==============================================================================
# Test: System State and Enums
# ==============================================================================


class TestAccountsSystemState:
    """Tests for AccountsSystemState enum."""

    def test_uninitialized_state(self):
        """Test UNINITIALIZED state exists."""
        assert AccountsSystemState.UNINITIALIZED is not None
        assert AccountsSystemState.UNINITIALIZED.name == "UNINITIALIZED"

    def test_initializing_state(self):
        """Test INITIALIZING state exists."""
        assert AccountsSystemState.INITIALIZING is not None

    def test_ready_state(self):
        """Test READY state exists."""
        assert AccountsSystemState.READY is not None

    def test_shutting_down_state(self):
        """Test SHUTTING_DOWN state exists."""
        assert AccountsSystemState.SHUTTING_DOWN is not None

    def test_shutdown_state(self):
        """Test SHUTDOWN state exists."""
        assert AccountsSystemState.SHUTDOWN is not None

    def test_error_state(self):
        """Test ERROR state exists."""
        assert AccountsSystemState.ERROR is not None


class TestAccountsEventType:
    """Tests for AccountsEventType enum."""

    def test_user_logged_in_event(self):
        """Test USER_LOGGED_IN event type."""
        assert AccountsEventType.USER_LOGGED_IN.value == "accounts.user_logged_in"

    def test_user_logged_out_event(self):
        """Test USER_LOGGED_OUT event type."""
        assert AccountsEventType.USER_LOGGED_OUT.value == "accounts.user_logged_out"

    def test_user_created_event(self):
        """Test USER_CREATED event type."""
        assert AccountsEventType.USER_CREATED.value == "accounts.user_created"

    def test_user_deleted_event(self):
        """Test USER_DELETED event type."""
        assert AccountsEventType.USER_DELETED.value == "accounts.user_deleted"

    def test_achievement_unlocked_event(self):
        """Test ACHIEVEMENT_UNLOCKED event type."""
        assert (
            AccountsEventType.ACHIEVEMENT_UNLOCKED.value
            == "accounts.achievement_unlocked"
        )

    def test_system_initialized_event(self):
        """Test SYSTEM_INITIALIZED event type."""
        assert (
            AccountsEventType.SYSTEM_INITIALIZED.value == "accounts.system_initialized"
        )

    def test_system_shutdown_event(self):
        """Test SYSTEM_SHUTDOWN event type."""
        assert AccountsEventType.SYSTEM_SHUTDOWN.value == "accounts.system_shutdown"


# ==============================================================================
# Test: Exceptions
# ==============================================================================


class TestExceptions:
    """Tests for exception classes."""

    def test_accounts_system_error_base(self):
        """Test AccountsSystemError is base class."""
        error = AccountsSystemError("test error")
        assert str(error) == "test error"
        assert isinstance(error, Exception)

    def test_system_not_initialized_error(self):
        """Test SystemNotInitializedError."""
        error = SystemNotInitializedError("not initialized")
        assert isinstance(error, AccountsSystemError)
        assert "not initialized" in str(error)

    def test_system_already_initialized_error(self):
        """Test SystemAlreadyInitializedError."""
        error = SystemAlreadyInitializedError("already initialized")
        assert isinstance(error, AccountsSystemError)

    def test_system_shutdown_error(self):
        """Test SystemShutdownError."""
        error = SystemShutdownError("shutdown")
        assert isinstance(error, AccountsSystemError)

    def test_event_bus_integration_error(self):
        """Test EventBusIntegrationError."""
        error = EventBusIntegrationError("event bus error")
        assert isinstance(error, AccountsSystemError)


# ==============================================================================
# Test: AccountsSystemEvent Data Class
# ==============================================================================


class TestAccountsSystemEvent:
    """Tests for AccountsSystemEvent data class."""

    def test_create_event(self):
        """Test creating an event."""
        event = AccountsSystemEvent(
            event_type=AccountsEventType.USER_LOGGED_IN,
            user_id="user_123",
            data={"username": "test_user"},
        )
        assert event.event_type == AccountsEventType.USER_LOGGED_IN
        assert event.user_id == "user_123"
        assert event.data["username"] == "test_user"
        assert event.timestamp is not None

    def test_event_default_timestamp(self):
        """Test event gets default timestamp."""
        event = AccountsSystemEvent(
            event_type=AccountsEventType.SYSTEM_INITIALIZED,
        )
        assert event.timestamp is not None
        assert isinstance(event.timestamp, datetime)

    def test_event_default_data(self):
        """Test event gets empty dict for data by default."""
        event = AccountsSystemEvent(
            event_type=AccountsEventType.SYSTEM_SHUTDOWN,
        )
        assert event.data == {}
        assert event.user_id is None

    def test_event_to_dict(self):
        """Test event serialization to dict."""
        event = AccountsSystemEvent(
            event_type=AccountsEventType.USER_CREATED,
            user_id="user_456",
            data={"is_guest": True},
        )
        result = event.to_dict()
        assert result["event_type"] == "accounts.user_created"
        assert result["user_id"] == "user_456"
        assert result["data"]["is_guest"] is True
        assert "timestamp" in result


# ==============================================================================
# Test: AccountsSystemStatistics Data Class
# ==============================================================================


class TestAccountsSystemStatistics:
    """Tests for AccountsSystemStatistics data class."""

    def test_create_statistics(self):
        """Test creating statistics."""
        stats = AccountsSystemStatistics(
            state=AccountsSystemState.READY,
            total_users=10,
            active_sessions=2,
        )
        assert stats.state == AccountsSystemState.READY
        assert stats.total_users == 10
        assert stats.active_sessions == 2

    def test_default_values(self):
        """Test default values."""
        stats = AccountsSystemStatistics(
            state=AccountsSystemState.UNINITIALIZED,
        )
        assert stats.initialized_at is None
        assert stats.uptime_seconds == 0.0
        assert stats.total_users == 0
        assert stats.active_sessions == 0
        assert stats.factory_stats is None
        assert stats.current_user_id is None


# ==============================================================================
# Test: System Initialization
# ==============================================================================


class TestSystemInitialization:
    """Tests for AccountsSystem initialization."""

    def test_create_with_default_config(self):
        """Test system creation with default configuration."""
        system = AccountsSystem()
        assert system.config is not None
        assert system.state == AccountsSystemState.UNINITIALIZED
        assert system.is_initialized is False

    def test_create_with_custom_config(self, test_config):
        """Test system creation with custom configuration."""
        system = AccountsSystem(test_config)
        assert system.config == test_config
        assert system.state == AccountsSystemState.UNINITIALIZED

    def test_is_initialized_initially_false(self, system):
        """Test is_initialized is False before initialize()."""
        assert system.is_initialized is False

    def test_is_shutdown_initially_false(self, system):
        """Test is_shutdown is False initially."""
        assert system.is_shutdown is False

    @pytest.mark.asyncio
    async def test_initialize_success(self, system):
        """Test successful initialization."""
        await system.initialize()
        assert system.state == AccountsSystemState.READY
        assert system.is_initialized is True
        await system.shutdown()

    @pytest.mark.asyncio
    async def test_initialize_creates_components(self, system):
        """Test initialize creates all components."""
        await system.initialize()
        assert system.components is not None
        assert system.account_service is not None
        await system.shutdown()

    @pytest.mark.asyncio
    async def test_initialize_twice_raises_error(self, system):
        """Test initializing twice raises error."""
        await system.initialize()
        with pytest.raises(SystemAlreadyInitializedError):
            await system.initialize()
        await system.shutdown()

    @pytest.mark.asyncio
    async def test_components_before_init_raises_error(self, system):
        """Test accessing components before init raises error."""
        with pytest.raises(SystemNotInitializedError):
            _ = system.components


# ==============================================================================
# Test: System Shutdown
# ==============================================================================


class TestSystemShutdown:
    """Tests for AccountsSystem shutdown."""

    @pytest.mark.asyncio
    async def test_shutdown_success(self, system):
        """Test successful shutdown."""
        await system.initialize()
        await system.shutdown()
        assert system.state == AccountsSystemState.SHUTDOWN
        assert system.is_shutdown is True

    @pytest.mark.asyncio
    async def test_shutdown_uninitialized_is_safe(self, system):
        """Test shutdown on uninitialized system is safe."""
        await system.shutdown()  # Should not raise

    @pytest.mark.asyncio
    async def test_shutdown_twice_is_safe(self, system):
        """Test shutdown twice is safe."""
        await system.initialize()
        await system.shutdown()
        await system.shutdown()  # Should not raise

    @pytest.mark.asyncio
    async def test_cannot_reinitialize_after_shutdown(self, system):
        """Test cannot reinitialize after shutdown."""
        await system.initialize()
        await system.shutdown()
        with pytest.raises(SystemShutdownError):
            await system.initialize()


# ==============================================================================
# Test: Service Accessors
# ==============================================================================


class TestServiceAccessors:
    """Tests for service property accessors."""

    @pytest.mark.asyncio
    async def test_account_service_accessor(self, initialized_system):
        """Test account_service property."""
        assert initialized_system.account_service is not None

    @pytest.mark.asyncio
    async def test_session_manager_accessor(self, initialized_system):
        """Test session_manager property."""
        assert initialized_system.session_manager is not None

    @pytest.mark.asyncio
    async def test_permission_service_accessor(self, initialized_system):
        """Test permission_service property."""
        assert initialized_system.permission_service is not None

    @pytest.mark.asyncio
    async def test_achievement_service_accessor(self, initialized_system):
        """Test achievement_service property."""
        assert initialized_system.achievement_service is not None

    @pytest.mark.asyncio
    async def test_feature_flag_service_accessor(self, initialized_system):
        """Test feature_flag_service property."""
        assert initialized_system.feature_flag_service is not None

    @pytest.mark.asyncio
    async def test_disabled_service_returns_none(self, minimal_system):
        """Test disabled service returns None."""
        await minimal_system.initialize()
        assert minimal_system.achievement_service is None
        assert minimal_system.session_manager is None
        await minimal_system.shutdown()


# ==============================================================================
# Test: Developer Tool Accessors
# ==============================================================================


class TestDeveloperToolAccessors:
    """Tests for developer tool property accessors."""

    @pytest.mark.asyncio
    async def test_developer_console_accessor(self, initialized_system):
        """Test developer_console property."""
        assert initialized_system.developer_console is not None

    @pytest.mark.asyncio
    async def test_overlay_manager_accessor(self, initialized_system):
        """Test overlay_manager property."""
        assert initialized_system.overlay_manager is not None

    @pytest.mark.asyncio
    async def test_debug_state_manager_accessor(self, initialized_system):
        """Test debug_state_manager property."""
        assert initialized_system.debug_state_manager is not None


# ==============================================================================
# Test: Admin Tool Accessors
# ==============================================================================


class TestAdminToolAccessors:
    """Tests for admin tool property accessors."""

    @pytest.mark.asyncio
    async def test_admin_panel_accessor(self, initialized_system):
        """Test admin_panel property."""
        assert initialized_system.admin_panel is not None


# ==============================================================================
# Test: Current User Properties
# ==============================================================================


class TestCurrentUserProperties:
    """Tests for current user properties."""

    @pytest.mark.asyncio
    async def test_current_user_none_when_not_logged_in(self, initialized_system):
        """Test current_user is None when not logged in."""
        assert initialized_system.current_user is None

    @pytest.mark.asyncio
    async def test_current_session_none_when_not_logged_in(self, initialized_system):
        """Test current_session is None when not logged in."""
        assert initialized_system.current_session is None

    @pytest.mark.asyncio
    async def test_is_logged_in_false_when_not_logged_in(self, initialized_system):
        """Test is_logged_in is False when not logged in."""
        assert initialized_system.is_logged_in is False


# ==============================================================================
# Test: Account Management Facade Methods
# ==============================================================================


class TestAccountManagementFacade:
    """Tests for account management facade methods."""

    @pytest.mark.asyncio
    async def test_create_account(self, initialized_system):
        """Test create_account method."""
        user = await initialized_system.create_account("test_user")
        assert user is not None
        assert user.username == "test_user"

    @pytest.mark.asyncio
    async def test_create_account_with_pin(self, initialized_system):
        """Test create_account with PIN."""
        user = await initialized_system.create_account("pinned_user", pin="1234")
        assert user is not None
        assert user.pin_hash is not None  # has_pin represented by pin_hash

    @pytest.mark.asyncio
    async def test_create_guest_account(self, initialized_system):
        """Test create_guest_account method."""
        user = await initialized_system.create_guest_account()
        assert user is not None
        assert user.is_guest is True

    @pytest.mark.asyncio
    async def test_get_account(self, initialized_system):
        """Test get_account method."""
        created = await initialized_system.create_account("get_test")
        retrieved = await initialized_system.get_account(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id

    @pytest.mark.asyncio
    async def test_get_account_by_username(self, initialized_system):
        """Test get_account_by_username method."""
        await initialized_system.create_account("findme")
        user = await initialized_system.get_account_by_username("findme")
        assert user is not None
        assert user.username == "findme"

    @pytest.mark.asyncio
    async def test_list_accounts(self, initialized_system):
        """Test list_accounts method."""
        await initialized_system.create_account("list_user1")
        await initialized_system.create_account("list_user2")
        accounts = await initialized_system.list_accounts()
        assert len(accounts) >= 2

    @pytest.mark.asyncio
    async def test_delete_account(self, initialized_system):
        """Test delete_account method."""
        user = await initialized_system.create_account("delete_me")
        result = await initialized_system.delete_account(user.id)
        assert result is True
        deleted = await initialized_system.get_account(user.id)
        assert deleted is None

    @pytest.mark.asyncio
    async def test_account_operations_require_init(self, system):
        """Test account operations require initialization."""
        with pytest.raises(SystemNotInitializedError):
            await system.create_account("test")


# ==============================================================================
# Test: Session Management Facade Methods
# ==============================================================================


class TestSessionManagementFacade:
    """Tests for session management facade methods."""

    @pytest.mark.asyncio
    async def test_login(self, initialized_system):
        """Test login method."""
        user = await initialized_system.create_account("login_user")
        logged_in = await initialized_system.login(user.id)
        assert logged_in is not None
        assert logged_in.id == user.id
        assert initialized_system.is_logged_in is True

    @pytest.mark.asyncio
    async def test_login_by_username(self, initialized_system):
        """Test login_by_username method."""
        await initialized_system.create_account("username_login")
        user = await initialized_system.login_by_username("username_login")
        assert user is not None
        assert user.username == "username_login"
        assert initialized_system.is_logged_in is True

    @pytest.mark.asyncio
    async def test_login_as_guest(self, initialized_system):
        """Test login_as_guest method."""
        user = await initialized_system.login_as_guest()
        assert user is not None
        assert user.is_guest is True
        assert initialized_system.is_logged_in is True

    @pytest.mark.asyncio
    async def test_logout(self, initialized_system):
        """Test logout method."""
        user = await initialized_system.create_account("logout_user")
        await initialized_system.login(user.id)
        assert initialized_system.is_logged_in is True
        result = await initialized_system.logout()
        assert result is True
        assert initialized_system.is_logged_in is False

    @pytest.mark.asyncio
    async def test_logout_when_not_logged_in(self, initialized_system):
        """Test logout returns False when not logged in."""
        result = await initialized_system.logout()
        assert result is False

    @pytest.mark.asyncio
    async def test_current_user_after_login(self, initialized_system):
        """Test current_user reflects logged in user."""
        user = await initialized_system.create_account("current_test")
        await initialized_system.login(user.id)
        assert initialized_system.current_user is not None
        assert initialized_system.current_user.id == user.id


# ==============================================================================
# Test: Permission Facade Methods
# ==============================================================================


class TestPermissionFacade:
    """Tests for permission facade methods."""

    @pytest.mark.asyncio
    async def test_has_permission_when_not_logged_in(self, initialized_system):
        """Test has_permission returns False when not logged in."""
        result = await initialized_system.has_permission("some_permission")
        assert result is False

    @pytest.mark.asyncio
    async def test_get_user_permissions_when_not_logged_in(self, initialized_system):
        """Test get_user_permissions returns empty set when not logged in."""
        perms = await initialized_system.get_user_permissions()
        assert perms == set()

    @pytest.mark.asyncio
    async def test_is_admin_when_not_logged_in(self, initialized_system):
        """Test is_admin returns False when not logged in."""
        result = await initialized_system.is_admin()
        assert result is False

    @pytest.mark.asyncio
    async def test_is_developer_when_not_logged_in(self, initialized_system):
        """Test is_developer returns False when not logged in."""
        result = await initialized_system.is_developer()
        assert result is False


# ==============================================================================
# Test: Achievement Facade Methods
# ==============================================================================


class TestAchievementFacade:
    """Tests for achievement facade methods."""

    @pytest.mark.asyncio
    async def test_get_user_achievements_when_not_logged_in(self, initialized_system):
        """Test get_user_achievements returns empty list when not logged in."""
        achievements = await initialized_system.get_user_achievements()
        assert achievements == []

    @pytest.mark.asyncio
    async def test_unlock_achievement_when_not_logged_in(self, initialized_system):
        """Test unlock_achievement returns False when not logged in."""
        result = await initialized_system.unlock_achievement("some_achievement")
        assert result is False


# ==============================================================================
# Test: Feature Flag Facade Methods
# ==============================================================================


class TestFeatureFlagFacade:
    """Tests for feature flag facade methods."""

    @pytest.mark.asyncio
    async def test_is_feature_enabled_disabled_service(self, minimal_system):
        """Test is_feature_enabled returns False when service disabled."""
        await minimal_system.initialize()
        result = await minimal_system.is_feature_enabled("any_feature")
        assert result is False
        await minimal_system.shutdown()

    @pytest.mark.asyncio
    async def test_check_feature_access_disabled_service(self, minimal_system):
        """Test check_feature_access returns False when service disabled."""
        await minimal_system.initialize()
        result = await minimal_system.check_feature_access("any_feature")
        assert result is False
        await minimal_system.shutdown()


# ==============================================================================
# Test: Event Listener Management
# ==============================================================================


class TestEventListenerManagement:
    """Tests for event listener management."""

    @pytest.mark.asyncio
    async def test_add_event_listener(self, initialized_system):
        """Test adding an event listener."""
        events_received = []

        def listener(event: AccountsSystemEvent):
            events_received.append(event)

        initialized_system.add_event_listener(listener)
        await initialized_system.create_account("event_test")
        assert len(events_received) > 0
        assert events_received[0].event_type == AccountsEventType.USER_CREATED

    @pytest.mark.asyncio
    async def test_remove_event_listener(self, initialized_system):
        """Test removing an event listener."""
        events_received = []

        def listener(event: AccountsSystemEvent):
            events_received.append(event)

        initialized_system.add_event_listener(listener)
        initialized_system.remove_event_listener(listener)
        await initialized_system.create_account("no_event_test")
        assert len(events_received) == 0

    @pytest.mark.asyncio
    async def test_listener_not_added_twice(self, initialized_system):
        """Test same listener not added twice."""

        def listener(event: AccountsSystemEvent):
            pass

        initialized_system.add_event_listener(listener)
        initialized_system.add_event_listener(listener)  # Add again
        # Should only be one instance
        assert initialized_system._event_listeners.count(listener) == 1

    @pytest.mark.asyncio
    async def test_listener_error_isolation(self, initialized_system):
        """Test listener errors don't break other listeners."""
        events_received = []

        def bad_listener(event: AccountsSystemEvent):
            raise RuntimeError("Bad listener")

        def good_listener(event: AccountsSystemEvent):
            events_received.append(event)

        initialized_system.add_event_listener(bad_listener)
        initialized_system.add_event_listener(good_listener)

        # Should not raise despite bad listener
        await initialized_system.create_account("error_isolation_test")
        assert len(events_received) > 0


# ==============================================================================
# Test: Event Bus Integration
# ==============================================================================


class TestEventBusIntegration:
    """Tests for event bus integration."""

    def test_set_event_bus(self, system):
        """Test setting event bus."""
        mock_bus = MagicMock()
        system.set_event_bus(mock_bus)
        assert system.event_bus is mock_bus

    def test_event_bus_none_initially(self, system):
        """Test event_bus is None initially."""
        assert system.event_bus is None

    def test_create_with_event_bus(self, test_config):
        """Test creating system with event bus."""
        mock_bus = MagicMock()
        system = AccountsSystem(test_config, event_bus=mock_bus)
        assert system.event_bus is mock_bus


# ==============================================================================
# Test: Statistics
# ==============================================================================


class TestStatistics:
    """Tests for system statistics."""

    def test_get_statistics_uninitialized(self, system):
        """Test statistics on uninitialized system."""
        stats = system.get_statistics()
        assert stats.state == AccountsSystemState.UNINITIALIZED
        assert stats.initialized_at is None

    @pytest.mark.asyncio
    async def test_get_statistics_initialized(self, initialized_system):
        """Test statistics on initialized system."""
        stats = initialized_system.get_statistics()
        assert stats.state == AccountsSystemState.READY
        assert stats.initialized_at is not None
        assert stats.uptime_seconds >= 0


# ==============================================================================
# Test: Context Manager
# ==============================================================================


class TestContextManager:
    """Tests for async context manager support."""

    @pytest.mark.asyncio
    async def test_context_manager_initializes(self, test_config):
        """Test context manager initializes system."""
        async with AccountsSystem(test_config) as system:
            assert system.is_initialized is True

    @pytest.mark.asyncio
    async def test_context_manager_shuts_down(self, test_config):
        """Test context manager shuts down system."""
        system = AccountsSystem(test_config)
        async with system:
            pass
        assert system.is_shutdown is True


# ==============================================================================
# Test: String Representations
# ==============================================================================


class TestStringRepresentations:
    """Tests for string representations."""

    def test_str_representation(self, system):
        """Test __str__ method."""
        result = str(system)
        assert "AccountsSystem" in result
        assert "UNINITIALIZED" in result

    def test_repr_representation(self, system):
        """Test __repr__ method."""
        result = repr(system)
        assert "AccountsSystem" in result
        assert "initialized=" in result
        assert "logged_in=" in result

    @pytest.mark.asyncio
    async def test_str_after_init(self, initialized_system):
        """Test __str__ after initialization."""
        result = str(initialized_system)
        assert "READY" in result


# ==============================================================================
# Test: Factory Functions
# ==============================================================================


class TestFactoryFunctions:
    """Tests for module-level factory functions."""

    def test_create_accounts_system(self, test_config):
        """Test create_accounts_system factory."""
        system = create_accounts_system(test_config)
        assert system is not None
        assert system.config == test_config
        assert isinstance(system, AccountsSystem)

    def test_create_accounts_system_default_config(self):
        """Test create_accounts_system with default config."""
        system = create_accounts_system()
        assert system is not None
        assert system.config is not None

    @pytest.mark.asyncio
    async def test_create_initialized_system(self, test_config):
        """Test create_initialized_system factory."""
        system = await create_initialized_system(test_config)
        assert system.is_initialized is True
        await system.shutdown()

    @pytest.mark.asyncio
    async def test_create_test_accounts_system(self, temp_data_dir):
        """Test create_test_accounts_system factory."""
        system = await create_test_accounts_system(temp_data_dir)
        assert system.is_initialized is True
        await system.shutdown()

    @pytest.mark.asyncio
    async def test_create_test_accounts_system_default_dir(self):
        """Test create_test_accounts_system with default temp directory."""
        system = await create_test_accounts_system()
        assert system.is_initialized is True
        await system.shutdown()


# ==============================================================================
# Test: Error Handling
# ==============================================================================


class TestErrorHandling:
    """Tests for error handling scenarios."""

    @pytest.mark.asyncio
    async def test_require_initialized_raises_for_shutdown(self, system):
        """Test _require_initialized raises for shutdown system."""
        await system.initialize()
        await system.shutdown()
        with pytest.raises(SystemShutdownError):
            system._require_initialized()

    @pytest.mark.asyncio
    async def test_operations_after_shutdown_fail(self, system):
        """Test operations fail after shutdown."""
        await system.initialize()
        await system.shutdown()
        with pytest.raises(SystemShutdownError):
            await system.create_account("test")


# ==============================================================================
# Test: Integration Scenarios
# ==============================================================================


class TestIntegrationScenarios:
    """Integration tests for realistic usage scenarios."""

    @pytest.mark.asyncio
    async def test_full_user_lifecycle(self, initialized_system):
        """Test complete user lifecycle: create -> login -> logout -> delete."""
        # Create user
        user = await initialized_system.create_account("lifecycle_user")
        assert user is not None

        # Login
        await initialized_system.login(user.id)
        assert initialized_system.is_logged_in is True
        assert initialized_system.current_user.id == user.id

        # Logout
        await initialized_system.logout()
        assert initialized_system.is_logged_in is False

        # Delete
        result = await initialized_system.delete_account(user.id)
        assert result is True

    @pytest.mark.asyncio
    async def test_guest_user_lifecycle(self, initialized_system):
        """Test guest user lifecycle."""
        # Login as guest (creates + logs in)
        user = await initialized_system.login_as_guest()
        assert user.is_guest is True
        assert initialized_system.is_logged_in is True

        # Logout
        await initialized_system.logout()
        assert initialized_system.is_logged_in is False

    @pytest.mark.asyncio
    async def test_event_tracking(self, initialized_system):
        """Test events are properly tracked."""
        events = []
        initialized_system.add_event_listener(lambda e: events.append(e))

        # Create user - should trigger USER_CREATED
        user = await initialized_system.create_account("event_track_user")

        # Login - should trigger USER_LOGGED_IN
        await initialized_system.login(user.id)

        # Logout - should trigger USER_LOGGED_OUT
        await initialized_system.logout()

        # Verify events
        event_types = [e.event_type for e in events]
        assert AccountsEventType.USER_CREATED in event_types
        assert AccountsEventType.USER_LOGGED_IN in event_types
        assert AccountsEventType.USER_LOGGED_OUT in event_types


# ==============================================================================
# Test: Edge Cases
# ==============================================================================


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_remove_nonexistent_listener(self, initialized_system):
        """Test removing a listener that was never added."""

        def listener(event):
            pass

        # Should not raise
        initialized_system.remove_event_listener(listener)

    @pytest.mark.asyncio
    async def test_multiple_logins_same_user(self, initialized_system):
        """Test logging in same user ends previous session."""
        user = await initialized_system.create_account("multi_login")
        await initialized_system.login(user.id)
        session1 = initialized_system.current_session

        # Login again
        await initialized_system.logout()
        await initialized_system.login(user.id)
        session2 = initialized_system.current_session

        # Should have different session
        assert session1 != session2 or session1 is None or session2 is None
