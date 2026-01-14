"""Unit tests for Debug Commands.

This module provides comprehensive unit tests for the debug commands,
including tests for:
- Command initialization and properties
- Command execution with valid arguments
- Command execution with invalid arguments
- Permission checks
- Service integration
- Debug state management
- Error handling

Test Coverage:
    - All 15 debug commands
    - Command validation
    - Argument parsing
    - Flag handling
    - Debug state manager
    - Command registration
    - Edge cases and error handling
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.developer.commands import (
    CommandExecutionStats,
    DebugCommandError,
    DebugFlagCommand,
    DebugState,
    DebugStateManager,
    DumpDbCommand,
    ForceRoleCommand,
    GodModeCommand,
    GrantCommand,
    InvalidArgumentError,
    ListUsersCommand,
    ResetUserCommand,
    RevokeCommand,
    RoleNotFoundCommandError,
    SetLevelCommand,
    SkipLevelsCommand,
    SpawnCommand,
    TeleportCommand,
    TimeScaleCommand,
    UnlockAllCommand,
    UserInfoCommand,
    UserNotFoundCommandError,
    _utcnow,
    get_all_debug_commands,
    get_debug_state_manager,
    register_debug_commands,
)
from kaiju_guardians.accounts.developer.console import (
    BaseCommandHandler,
    CommandContext,
    CommandPermissionLevel,
    CommandResult,
    ConsoleCommand,
    ConsoleOutputType,
    DeveloperConsole,
    EnvironmentMode,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def console():
    """Create a DeveloperConsole instance."""
    return DeveloperConsole()


@pytest.fixture
def developer_context(console):
    """Create a CommandContext with developer permissions."""
    console.set_user_context(
        user_id="dev_user_001",
        is_developer=True,
        is_admin=False,
    )
    return CommandContext(
        console=console,
        user_id="dev_user_001",
        environment=EnvironmentMode.SANDBOX,
        is_developer=True,
        is_admin=False,
        services={},
    )


@pytest.fixture
def admin_context(console):
    """Create a CommandContext with admin permissions."""
    console.set_user_context(
        user_id="admin_user_001",
        is_developer=True,
        is_admin=True,
    )
    return CommandContext(
        console=console,
        user_id="admin_user_001",
        environment=EnvironmentMode.SANDBOX,
        is_developer=True,
        is_admin=True,
        services={},
    )


@pytest.fixture
def mock_user():
    """Create a mock user object."""
    user = MagicMock()
    user.id = str(uuid.uuid4())
    user.username = "testuser"
    user.level = 5
    user.is_active = True
    user.is_guest = False
    user.is_developer = False
    user.pin_hash = None
    user.created_at = _utcnow()
    user.last_login = _utcnow()
    user.total_playtime_minutes = 120
    return user


@pytest.fixture
def mock_account_service(mock_user):
    """Create a mock account service."""
    service = MagicMock()
    service.get_account = AsyncMock(return_value=mock_user)
    service.get_account_by_username = AsyncMock(return_value=mock_user)
    service.update_account = AsyncMock(return_value=MagicMock(user=mock_user))
    service.list_accounts = AsyncMock(return_value=[mock_user])
    service.get_active_accounts = AsyncMock(return_value=[mock_user])
    service.get_statistics = AsyncMock(
        return_value={"total": 10, "active": 8, "guests": 2}
    )
    return service


@pytest.fixture
def mock_achievement_service():
    """Create a mock achievement service."""
    service = MagicMock()
    service.unlock_all_achievements = AsyncMock(
        return_value={"unlocked_count": 5, "already_unlocked": 2, "total": 7}
    )
    return service


@pytest.fixture
def context_with_services(console, mock_account_service, mock_achievement_service):
    """Create a CommandContext with mock services."""
    console.set_user_context(
        user_id="dev_user_001",
        is_developer=True,
        is_admin=True,
    )
    console.add_service("account_service", mock_account_service)
    console.add_service("achievement_service", mock_achievement_service)
    return CommandContext(
        console=console,
        user_id="dev_user_001",
        environment=EnvironmentMode.SANDBOX,
        is_developer=True,
        is_admin=True,
        services={
            "account_service": mock_account_service,
            "achievement_service": mock_achievement_service,
        },
    )


@pytest.fixture
def state_manager():
    """Create a fresh DebugStateManager."""
    manager = DebugStateManager()
    yield manager
    manager.reset_all_states()


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcnow:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self):
        """Test that _utcnow returns a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_has_timezone(self):
        """Test that the datetime has timezone info."""
        result = _utcnow()
        assert result.tzinfo is not None
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test Exceptions
# =============================================================================


class TestDebugCommandExceptions:
    """Tests for debug command exceptions."""

    def test_debug_command_error(self):
        """Test base DebugCommandError."""
        error = DebugCommandError("test error")
        assert str(error) == "test error"

    def test_user_not_found_command_error(self):
        """Test UserNotFoundCommandError."""
        error = UserNotFoundCommandError("testuser")
        assert error.user_identifier == "testuser"
        assert "testuser" in str(error)
        assert "not found" in str(error).lower()

    def test_role_not_found_command_error(self):
        """Test RoleNotFoundCommandError."""
        error = RoleNotFoundCommandError("admin")
        assert error.role_identifier == "admin"
        assert "admin" in str(error)
        assert "not found" in str(error).lower()

    def test_invalid_argument_error(self):
        """Test InvalidArgumentError."""
        error = InvalidArgumentError("level", "must be a number")
        assert error.argument == "level"
        assert error.reason == "must be a number"
        assert "level" in str(error)
        assert "must be a number" in str(error)


# =============================================================================
# Test Data Classes
# =============================================================================


class TestCommandExecutionStats:
    """Tests for CommandExecutionStats dataclass."""

    def test_default_values(self):
        """Test default values are set correctly."""
        stats = CommandExecutionStats(command_name="test")
        assert stats.command_name == "test"
        assert stats.execution_count == 0
        assert stats.success_count == 0
        assert stats.failure_count == 0
        assert stats.last_executed is None
        assert stats.total_execution_time_ms == 0.0

    def test_custom_values(self):
        """Test custom values are set correctly."""
        now = _utcnow()
        stats = CommandExecutionStats(
            command_name="setlevel",
            execution_count=10,
            success_count=8,
            failure_count=2,
            last_executed=now,
            total_execution_time_ms=150.5,
        )
        assert stats.command_name == "setlevel"
        assert stats.execution_count == 10
        assert stats.success_count == 8
        assert stats.failure_count == 2
        assert stats.last_executed == now
        assert stats.total_execution_time_ms == 150.5


class TestDebugState:
    """Tests for DebugState dataclass."""

    def test_default_values(self):
        """Test default values are set correctly."""
        state = DebugState(user_id="user_001")
        assert state.user_id == "user_001"
        assert state.god_mode is False
        assert state.skip_levels is False
        assert state.infinite_resources is False
        assert state.invincibility is False
        assert state.debug_overlays_enabled == set()
        assert state.custom_flags == {}

    def test_custom_values(self):
        """Test custom values are set correctly."""
        state = DebugState(
            user_id="user_001",
            god_mode=True,
            skip_levels=True,
            custom_flags={"test": True},
        )
        assert state.god_mode is True
        assert state.skip_levels is True
        assert state.custom_flags == {"test": True}


# =============================================================================
# Test DebugStateManager
# =============================================================================


class TestDebugStateManager:
    """Tests for DebugStateManager class."""

    def test_get_state_creates_new(self, state_manager):
        """Test that get_state creates a new state if not exists."""
        state = state_manager.get_state("new_user")
        assert state.user_id == "new_user"
        assert state.god_mode is False

    def test_get_state_returns_existing(self, state_manager):
        """Test that get_state returns existing state."""
        state_manager.set_god_mode("user_001", True)
        state = state_manager.get_state("user_001")
        assert state.god_mode is True

    def test_set_god_mode(self, state_manager):
        """Test setting god mode."""
        state_manager.set_god_mode("user_001", True)
        assert state_manager.is_god_mode("user_001") is True

        state_manager.set_god_mode("user_001", False)
        assert state_manager.is_god_mode("user_001") is False

    def test_set_skip_levels(self, state_manager):
        """Test setting skip levels."""
        state_manager.set_skip_levels("user_001", True)
        assert state_manager.is_skip_levels("user_001") is True

        state_manager.set_skip_levels("user_001", False)
        assert state_manager.is_skip_levels("user_001") is False

    def test_set_custom_flag(self, state_manager):
        """Test setting custom flags."""
        state_manager.set_flag("user_001", "test_flag", True)
        assert state_manager.get_flag("user_001", "test_flag") is True

    def test_get_custom_flag_default(self, state_manager):
        """Test getting custom flag with default."""
        result = state_manager.get_flag("user_001", "nonexistent", "default")
        assert result == "default"

    def test_set_global_flag(self, state_manager):
        """Test setting global flags."""
        state_manager.set_global_flag("time_scale", 2.0)
        assert state_manager.get_global_flag("time_scale") == 2.0

    def test_get_global_flag_default(self, state_manager):
        """Test getting global flag with default."""
        result = state_manager.get_global_flag("nonexistent", 1.0)
        assert result == 1.0

    def test_reset_user_state(self, state_manager):
        """Test resetting user state."""
        state_manager.set_god_mode("user_001", True)
        state_manager.reset_user_state("user_001")
        assert state_manager.is_god_mode("user_001") is False

    def test_reset_all_states(self, state_manager):
        """Test resetting all states."""
        state_manager.set_god_mode("user_001", True)
        state_manager.set_global_flag("test", True)
        state_manager.reset_all_states()

        assert state_manager.is_god_mode("user_001") is False
        assert state_manager.get_global_flag("test") is None

    def test_get_all_states(self, state_manager):
        """Test getting all states."""
        state_manager.set_god_mode("user_001", True)
        state_manager.set_god_mode("user_002", False)

        states = state_manager.get_all_states()
        assert len(states) == 2
        assert "user_001" in states
        assert "user_002" in states


class TestGlobalDebugStateManager:
    """Tests for the global debug state manager."""

    def test_get_debug_state_manager(self):
        """Test getting the global state manager."""
        manager1 = get_debug_state_manager()
        manager2 = get_debug_state_manager()
        assert manager1 is manager2


# =============================================================================
# Test SetLevelCommand
# =============================================================================


class TestSetLevelCommand:
    """Tests for SetLevelCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = SetLevelCommand()
        assert cmd.name == "setlevel"
        assert "level" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert cmd.requires_confirmation is True
        assert cmd.is_destructive is False

    def test_missing_arguments(self, developer_context):
        """Test with missing arguments."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("error" in o.message.lower() for o in result.outputs)

    def test_invalid_level_format(self, developer_context):
        """Test with invalid level format."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=["player1", "abc"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("invalid" in o.message.lower() for o in result.outputs)

    def test_level_out_of_range_low(self, developer_context):
        """Test with level below minimum."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=["player1", "0"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("between" in o.message.lower() for o in result.outputs)

    def test_level_out_of_range_high(self, developer_context):
        """Test with level above maximum."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=["player1", "101"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("between" in o.message.lower() for o in result.outputs)

    def test_no_account_service(self, developer_context):
        """Test without account service available."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=["player1", "10"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("service" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test UnlockAllCommand
# =============================================================================


class TestUnlockAllCommand:
    """Tests for UnlockAllCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = UnlockAllCommand()
        assert cmd.name == "unlockall"
        assert "achievement" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert cmd.requires_confirmation is True

    def test_missing_user(self, developer_context):
        """Test with missing user argument."""
        cmd = UnlockAllCommand()
        command = ConsoleCommand(name="unlockall", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is False

    def test_me_alias_not_logged_in(self, console):
        """Test 'me' alias when not logged in."""
        context = CommandContext(
            console=console,
            user_id=None,  # Not logged in
            environment=EnvironmentMode.SANDBOX,
            is_developer=True,
            is_admin=False,
        )
        cmd = UnlockAllCommand()
        command = ConsoleCommand(name="unlockall", args=["me"])
        result = cmd.execute(command, context)

        assert result.success is False
        assert any("not logged in" in o.message.lower() for o in result.outputs)

    def test_no_services(self, developer_context):
        """Test without required services."""
        cmd = UnlockAllCommand()
        command = ConsoleCommand(name="unlockall", args=["player1"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("service" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test ForceRoleCommand
# =============================================================================


class TestForceRoleCommand:
    """Tests for ForceRoleCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = ForceRoleCommand()
        assert cmd.name == "forcerole"
        assert "role" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.ADMIN
        assert cmd.requires_confirmation is True
        assert cmd.is_destructive is True

    def test_missing_arguments(self, admin_context):
        """Test with missing arguments."""
        cmd = ForceRoleCommand()
        command = ConsoleCommand(name="forcerole", args=["player1"])
        result = cmd.execute(command, admin_context)

        assert result.success is False

    def test_no_account_service(self, admin_context):
        """Test without account service."""
        cmd = ForceRoleCommand()
        command = ConsoleCommand(name="forcerole", args=["player1", "developer"])
        result = cmd.execute(command, admin_context)

        assert result.success is False


# =============================================================================
# Test DumpDbCommand
# =============================================================================


class TestDumpDbCommand:
    """Tests for DumpDbCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = DumpDbCommand()
        assert cmd.name == "dumpdb"
        assert "database" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "dbdump" in cmd.aliases
        assert "showdb" in cmd.aliases

    def test_no_arguments_shows_tables(self, developer_context):
        """Test with no arguments shows table list."""
        cmd = DumpDbCommand()
        command = ConsoleCommand(name="dumpdb", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert any("tables" in o.message.lower() for o in result.outputs)
        assert any("users" in o.message.lower() for o in result.outputs)

    def test_users_table(self, developer_context):
        """Test dumping users table."""
        cmd = DumpDbCommand()
        command = ConsoleCommand(name="dumpdb", args=["users"])
        result = cmd.execute(command, developer_context)

        assert result.success is True

    def test_roles_table(self, developer_context):
        """Test dumping roles table."""
        cmd = DumpDbCommand()
        command = ConsoleCommand(name="dumpdb", args=["roles"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert any("system roles" in o.message.lower() for o in result.outputs)

    def test_debug_table(self, developer_context):
        """Test dumping debug state table."""
        cmd = DumpDbCommand()
        command = ConsoleCommand(name="dumpdb", args=["debug"])
        result = cmd.execute(command, developer_context)

        assert result.success is True

    def test_unknown_table(self, developer_context):
        """Test with unknown table name."""
        cmd = DumpDbCommand()
        command = ConsoleCommand(name="dumpdb", args=["unknown"])
        result = cmd.execute(command, developer_context)

        assert result.success is True  # Returns warning, not error
        assert any("unknown" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test GodModeCommand
# =============================================================================


class TestGodModeCommand:
    """Tests for GodModeCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = GodModeCommand()
        assert cmd.name == "godmode"
        assert "god" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "god" in cmd.aliases

    def test_enable_god_mode(self, developer_context):
        """Test enabling god mode."""
        cmd = GodModeCommand()
        command = ConsoleCommand(name="godmode", args=["on"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["god_mode"] is True

        # Verify state manager was updated
        state_manager = get_debug_state_manager()
        assert state_manager.is_god_mode(developer_context.user_id) is True

    def test_disable_god_mode(self, developer_context):
        """Test disabling god mode."""
        # Enable first
        state_manager = get_debug_state_manager()
        state_manager.set_god_mode(developer_context.user_id, True)

        cmd = GodModeCommand()
        command = ConsoleCommand(name="godmode", args=["off"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["god_mode"] is False
        assert state_manager.is_god_mode(developer_context.user_id) is False

    def test_invalid_toggle_value(self, developer_context):
        """Test with invalid toggle value."""
        cmd = GodModeCommand()
        command = ConsoleCommand(name="godmode", args=["maybe"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any(
            "on" in o.message.lower() and "off" in o.message.lower()
            for o in result.outputs
        )

    def test_no_user_context(self, console):
        """Test without user context."""
        context = CommandContext(
            console=console,
            user_id=None,
            environment=EnvironmentMode.SANDBOX,
            is_developer=True,
            is_admin=False,
        )
        cmd = GodModeCommand()
        command = ConsoleCommand(name="godmode", args=["on"])
        result = cmd.execute(command, context)

        assert result.success is False
        assert any("not logged in" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test SkipLevelsCommand
# =============================================================================


class TestSkipLevelsCommand:
    """Tests for SkipLevelsCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = SkipLevelsCommand()
        assert cmd.name == "skiplevels"
        assert "skip" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "skip" in cmd.aliases
        assert "levelskip" in cmd.aliases

    def test_enable_skip_levels(self, developer_context):
        """Test enabling skip levels."""
        cmd = SkipLevelsCommand()
        command = ConsoleCommand(name="skiplevels", args=["on"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["skip_levels"] is True

    def test_disable_skip_levels(self, developer_context):
        """Test disabling skip levels."""
        cmd = SkipLevelsCommand()
        command = ConsoleCommand(name="skiplevels", args=["off"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["skip_levels"] is False

    def test_alternative_values(self, developer_context):
        """Test alternative toggle values."""
        cmd = SkipLevelsCommand()

        # Test "1" for on
        command = ConsoleCommand(name="skiplevels", args=["1"])
        result = cmd.execute(command, developer_context)
        assert result.success is True
        assert result.data["skip_levels"] is True

        # Test "0" for off
        command = ConsoleCommand(name="skiplevels", args=["0"])
        result = cmd.execute(command, developer_context)
        assert result.success is True
        assert result.data["skip_levels"] is False

        # Test "true" for on
        command = ConsoleCommand(name="skiplevels", args=["true"])
        result = cmd.execute(command, developer_context)
        assert result.success is True
        assert result.data["skip_levels"] is True


# =============================================================================
# Test ListUsersCommand
# =============================================================================


class TestListUsersCommand:
    """Tests for ListUsersCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = ListUsersCommand()
        assert cmd.name == "listusers"
        assert "user" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "users" in cmd.aliases

    def test_no_service(self, developer_context):
        """Test without account service."""
        cmd = ListUsersCommand()
        command = ConsoleCommand(name="listusers", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("service" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test UserInfoCommand
# =============================================================================


class TestUserInfoCommand:
    """Tests for UserInfoCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = UserInfoCommand()
        assert cmd.name == "userinfo"
        assert "user" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "whoami" in cmd.aliases
        assert "whois" in cmd.aliases

    def test_missing_user(self, developer_context):
        """Test with missing user argument."""
        cmd = UserInfoCommand()
        command = ConsoleCommand(name="userinfo", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is False

    def test_me_alias_not_logged_in(self, console):
        """Test 'me' alias when not logged in."""
        context = CommandContext(
            console=console,
            user_id=None,
            environment=EnvironmentMode.SANDBOX,
            is_developer=True,
            is_admin=False,
        )
        cmd = UserInfoCommand()
        command = ConsoleCommand(name="userinfo", args=["me"])
        result = cmd.execute(command, context)

        assert result.success is False

    def test_no_service(self, developer_context):
        """Test without account service."""
        cmd = UserInfoCommand()
        command = ConsoleCommand(name="userinfo", args=["player1"])
        result = cmd.execute(command, developer_context)

        assert result.success is False


# =============================================================================
# Test ResetUserCommand
# =============================================================================


class TestResetUserCommand:
    """Tests for ResetUserCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = ResetUserCommand()
        assert cmd.name == "resetuser"
        assert "reset" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.ADMIN
        assert cmd.requires_confirmation is True
        assert cmd.is_destructive is True

    def test_missing_user(self, admin_context):
        """Test with missing user argument."""
        cmd = ResetUserCommand()
        command = ConsoleCommand(name="resetuser", args=[])
        result = cmd.execute(command, admin_context)

        assert result.success is False

    def test_no_service(self, admin_context):
        """Test without account service."""
        cmd = ResetUserCommand()
        command = ConsoleCommand(name="resetuser", args=["player1"])
        result = cmd.execute(command, admin_context)

        assert result.success is False


# =============================================================================
# Test TeleportCommand
# =============================================================================


class TestTeleportCommand:
    """Tests for TeleportCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = TeleportCommand()
        assert cmd.name == "teleport"
        assert "zone" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "tp" in cmd.aliases
        assert "goto" in cmd.aliases
        assert "warp" in cmd.aliases

    def test_no_args_lists_zones(self, developer_context):
        """Test with no arguments lists available zones."""
        cmd = TeleportCommand()
        command = ConsoleCommand(name="teleport", args=[])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert any("available" in o.message.lower() for o in result.outputs)
        assert any("temple" in o.message.lower() for o in result.outputs)

    def test_valid_zone(self, developer_context):
        """Test teleporting to a valid zone."""
        cmd = TeleportCommand()
        command = ConsoleCommand(name="teleport", args=["temple"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["zone_key"] == "temple"
        assert result.data["zone_name"] == "Temple of Titans"

    def test_invalid_zone(self, developer_context):
        """Test teleporting to an invalid zone."""
        cmd = TeleportCommand()
        command = ConsoleCommand(name="teleport", args=["invalid"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("unknown" in o.message.lower() for o in result.outputs)

    def test_all_zones(self, developer_context):
        """Test that all expected zones exist."""
        cmd = TeleportCommand()
        expected_zones = [
            "temple",
            "crystal",
            "tunnel",
            "coastal",
            "volcanic",
            "arena",
            "skyrift",
        ]

        for zone in expected_zones:
            command = ConsoleCommand(name="teleport", args=[zone])
            result = cmd.execute(command, developer_context)
            assert result.success is True, f"Zone '{zone}' should be valid"


# =============================================================================
# Test SpawnCommand
# =============================================================================


class TestSpawnCommand:
    """Tests for SpawnCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = SpawnCommand()
        assert cmd.name == "spawn"
        assert "spawn" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER

    def test_missing_arguments(self, developer_context):
        """Test with missing arguments."""
        cmd = SpawnCommand()
        command = ConsoleCommand(name="spawn", args=["enemy"])
        result = cmd.execute(command, developer_context)

        assert result.success is False

    def test_invalid_entity_type(self, developer_context):
        """Test with invalid entity type."""
        cmd = SpawnCommand()
        command = ConsoleCommand(name="spawn", args=["invalid", "test"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("invalid" in o.message.lower() for o in result.outputs)

    def test_spawn_enemy(self, developer_context):
        """Test spawning an enemy."""
        cmd = SpawnCommand()
        command = ConsoleCommand(name="spawn", args=["enemy", "grunt"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["entity_type"] == "enemy"
        assert result.data["entity_name"] == "grunt"
        assert result.data["count"] == 1

    def test_spawn_with_count(self, developer_context):
        """Test spawning with count flag."""
        cmd = SpawnCommand()
        command = ConsoleCommand(
            name="spawn",
            args=["enemy", "grunt"],
            flags={"count": "5"},
        )
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["count"] == 5

    def test_spawn_count_out_of_range(self, developer_context):
        """Test spawning with count out of range."""
        cmd = SpawnCommand()
        command = ConsoleCommand(
            name="spawn",
            args=["enemy", "grunt"],
            flags={"count": "200"},
        )
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("between" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test DebugFlagCommand
# =============================================================================


class TestDebugFlagCommand:
    """Tests for DebugFlagCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = DebugFlagCommand()
        assert cmd.name == "debugflag"
        assert "flag" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "flag" in cmd.aliases
        assert "setflag" in cmd.aliases

    def test_get_unset_flag(self, developer_context):
        """Test getting an unset flag."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["test_flag"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert any("not set" in o.message.lower() for o in result.outputs)

    def test_set_boolean_flag_true(self, developer_context):
        """Test setting a boolean flag to true."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["test_flag", "true"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["value"] is True

    def test_set_boolean_flag_false(self, developer_context):
        """Test setting a boolean flag to false."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["test_flag", "false"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["value"] is False

    def test_set_numeric_flag(self, developer_context):
        """Test setting a numeric flag."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["damage_mult", "100"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["value"] == 100

    def test_set_string_flag(self, developer_context):
        """Test setting a string flag."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["test_string", "hello"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["value"] == "hello"


# =============================================================================
# Test GrantCommand
# =============================================================================


class TestGrantCommand:
    """Tests for GrantCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = GrantCommand()
        assert cmd.name == "grant"
        assert "permission" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.ADMIN
        assert cmd.requires_confirmation is True

    def test_missing_arguments(self, admin_context):
        """Test with missing arguments."""
        cmd = GrantCommand()
        command = ConsoleCommand(name="grant", args=["player1"])
        result = cmd.execute(command, admin_context)

        assert result.success is False

    def test_grant_permission(self, admin_context):
        """Test granting a permission."""
        cmd = GrantCommand()
        command = ConsoleCommand(name="grant", args=["player1", "ACCESS_DEBUG_MENU"])
        result = cmd.execute(command, admin_context)

        assert result.success is True
        assert result.data["permission"] == "ACCESS_DEBUG_MENU"
        assert result.data["action"] == "grant"


# =============================================================================
# Test RevokeCommand
# =============================================================================


class TestRevokeCommand:
    """Tests for RevokeCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = RevokeCommand()
        assert cmd.name == "revoke"
        assert "permission" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.ADMIN
        assert cmd.requires_confirmation is True

    def test_missing_arguments(self, admin_context):
        """Test with missing arguments."""
        cmd = RevokeCommand()
        command = ConsoleCommand(name="revoke", args=["player1"])
        result = cmd.execute(command, admin_context)

        assert result.success is False

    def test_revoke_permission(self, admin_context):
        """Test revoking a permission."""
        cmd = RevokeCommand()
        command = ConsoleCommand(name="revoke", args=["player1", "ACCESS_DEBUG_MENU"])
        result = cmd.execute(command, admin_context)

        assert result.success is True
        assert result.data["permission"] == "ACCESS_DEBUG_MENU"
        assert result.data["action"] == "revoke"


# =============================================================================
# Test TimeScaleCommand
# =============================================================================


class TestTimeScaleCommand:
    """Tests for TimeScaleCommand."""

    def test_properties(self):
        """Test command properties."""
        cmd = TimeScaleCommand()
        assert cmd.name == "timescale"
        assert "time" in cmd.description.lower()
        assert cmd.permission_level == CommandPermissionLevel.DEVELOPER
        assert "speed" in cmd.aliases
        assert "gamespeed" in cmd.aliases

    def test_set_time_scale(self, developer_context):
        """Test setting time scale."""
        cmd = TimeScaleCommand()
        command = ConsoleCommand(name="timescale", args=["2.0"])
        result = cmd.execute(command, developer_context)

        assert result.success is True
        assert result.data["time_scale"] == 2.0

        # Verify in state manager
        state_manager = get_debug_state_manager()
        assert state_manager.get_global_flag("time_scale") == 2.0

    def test_time_scale_too_low(self, developer_context):
        """Test setting time scale too low."""
        cmd = TimeScaleCommand()
        command = ConsoleCommand(name="timescale", args=["0.05"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("between" in o.message.lower() for o in result.outputs)

    def test_time_scale_too_high(self, developer_context):
        """Test setting time scale too high."""
        cmd = TimeScaleCommand()
        command = ConsoleCommand(name="timescale", args=["15.0"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("between" in o.message.lower() for o in result.outputs)

    def test_invalid_time_scale(self, developer_context):
        """Test setting invalid time scale."""
        cmd = TimeScaleCommand()
        command = ConsoleCommand(name="timescale", args=["fast"])
        result = cmd.execute(command, developer_context)

        assert result.success is False
        assert any("invalid" in o.message.lower() for o in result.outputs)


# =============================================================================
# Test Command Registry
# =============================================================================


class TestCommandRegistry:
    """Tests for command registry functions."""

    def test_get_all_debug_commands(self):
        """Test getting all debug commands."""
        commands = get_all_debug_commands()

        assert len(commands) == 15
        assert all(isinstance(cmd, BaseCommandHandler) for cmd in commands)

        # Check expected commands are present
        command_names = {cmd.name for cmd in commands}
        expected_names = {
            "setlevel",
            "unlockall",
            "forcerole",
            "dumpdb",
            "godmode",
            "skiplevels",
            "listusers",
            "userinfo",
            "resetuser",
            "teleport",
            "spawn",
            "debugflag",
            "grant",
            "revoke",
            "timescale",
        }
        assert command_names == expected_names

    def test_register_debug_commands(self, console):
        """Test registering all debug commands."""
        initial_count = len(console.get_all_command_handlers())
        registered_count = register_debug_commands(console)

        assert registered_count == 15
        assert (
            len(console.get_all_command_handlers()) == initial_count + registered_count
        )

    def test_registered_commands_work(self, console):
        """Test that registered commands can be executed."""
        console.set_user_context(
            user_id="dev_user_001",
            is_developer=True,
            is_admin=False,
        )
        register_debug_commands(console)

        # Test help for debug command
        handler = console.get_command_handler("godmode")
        assert handler is not None
        assert handler.name == "godmode"


# =============================================================================
# Test Integration
# =============================================================================


class TestDebugCommandIntegration:
    """Integration tests for debug commands."""

    def test_full_workflow_god_mode(self, console):
        """Test full workflow: register, enable god mode, check state."""
        console.set_user_context(
            user_id="test_user",
            is_developer=True,
            is_admin=False,
        )
        register_debug_commands(console)

        # Enable god mode
        result = console.execute_input("/godmode on")
        assert result.success is True

        # Verify state
        state_manager = get_debug_state_manager()
        assert state_manager.is_god_mode("test_user") is True

        # Disable god mode
        result = console.execute_input("/godmode off")
        assert result.success is True
        assert state_manager.is_god_mode("test_user") is False

    def test_full_workflow_teleport_and_spawn(self, console):
        """Test full workflow: teleport and spawn entities."""
        console.set_user_context(
            user_id="test_user",
            is_developer=True,
            is_admin=False,
        )
        register_debug_commands(console)

        # Teleport to zone
        result = console.execute_input("/teleport arena")
        assert result.success is True

        # Spawn enemies
        result = console.execute_input("/spawn enemy boss")
        assert result.success is True

    def test_command_aliases(self, console):
        """Test that command aliases work correctly."""
        console.set_user_context(
            user_id="test_user",
            is_developer=True,
            is_admin=False,
        )
        register_debug_commands(console)

        # Test alias for godmode
        result = console.execute_input("/god on")
        assert result.success is True

        # Test alias for teleport
        result = console.execute_input("/tp temple")
        assert result.success is True

        # Test alias for timescale
        result = console.execute_input("/speed 1.5")
        assert result.success is True


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Test edge cases for debug commands."""

    def test_empty_args(self, developer_context):
        """Test commands with empty arguments list."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=[])
        result = cmd.execute(command, developer_context)
        assert result.success is False

    def test_whitespace_args(self, developer_context):
        """Test commands with whitespace arguments."""
        cmd = SetLevelCommand()
        command = ConsoleCommand(name="setlevel", args=["  ", "10"])
        # Should handle gracefully
        result = cmd.execute(command, developer_context)
        assert result.success is False  # Invalid user "  "

    def test_unicode_arguments(self, developer_context):
        """Test commands with unicode arguments."""
        cmd = TeleportCommand()
        command = ConsoleCommand(name="teleport", args=["寺院"])
        result = cmd.execute(command, developer_context)
        # Should fail gracefully with unknown zone
        assert result.success is False

    def test_very_long_arguments(self, developer_context):
        """Test commands with very long arguments."""
        cmd = DebugFlagCommand()
        long_value = "a" * 10000
        command = ConsoleCommand(name="debugflag", args=["test", long_value])
        result = cmd.execute(command, developer_context)
        # Should handle gracefully
        assert result.success is True
        assert result.data["value"] == long_value

    def test_special_characters_in_args(self, developer_context):
        """Test commands with special characters in arguments."""
        cmd = DebugFlagCommand()
        command = ConsoleCommand(name="debugflag", args=["test!@#$%", "value"])
        result = cmd.execute(command, developer_context)
        # Should handle gracefully
        assert result.success is True


# =============================================================================
# Test Cleanup
# =============================================================================


@pytest.fixture(autouse=True)
def cleanup_debug_state():
    """Clean up debug state after each test."""
    yield
    # Reset global debug state manager after each test
    get_debug_state_manager().reset_all_states()
