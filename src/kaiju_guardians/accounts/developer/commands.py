"""Debug Commands for the Developer Console.

This module provides debug command implementations for the Kaiju Guardians
developer console. These commands are used for testing and development purposes.

Debug Commands:
    - /setlevel <user> <level>: Set a user's level
    - /unlockall <user>: Unlock all achievements for a user
    - /forcerole <user> <role>: Force assign a role to a user
    - /dumpdb: Dump database information
    - /godmode on|off: Toggle god mode for current user
    - /skiplevels on|off: Toggle level skip mode
    - /listusers: List all users in the system
    - /userinfo <user>: Display detailed user information
    - /resetuser <user>: Reset a user's progress
    - /grant <user> <permission>: Grant a permission to a user
    - /revoke <user> <permission>: Revoke a permission from a user
    - /teleport <zone>: Teleport to a zone (development)

Design Decision (UC-011):
    Developer console uses a **Hybrid Safety Approach** combining confirmation
    prompts for destructive commands AND sandbox-first default (console commands
    affect sandbox by default, require explicit flag for production changes).

Implementation Notes (2025-12-29):
    - All commands inherit from BaseCommandHandler for consistency
    - Commands use dependency injection via CommandContext services
    - Destructive commands require confirmation in production mode
    - All command executions are logged to audit repository
    - Commands support both sync and async service calls
"""

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Type, Union

from .console import (
    BaseCommandHandler,
    CommandContext,
    CommandExecutionError,
    CommandPermissionLevel,
    CommandResult,
    ConsoleOutputType,
    EnvironmentMode,
)

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


# =============================================================================
# Exceptions
# =============================================================================


class DebugCommandError(Exception):
    """Base exception for debug command errors."""

    pass


class UserNotFoundCommandError(DebugCommandError):
    """Raised when a user cannot be found for a command."""

    def __init__(self, user_identifier: str):
        self.user_identifier = user_identifier
        super().__init__(f"User not found: {user_identifier}")


class RoleNotFoundCommandError(DebugCommandError):
    """Raised when a role cannot be found for a command."""

    def __init__(self, role_identifier: str):
        self.role_identifier = role_identifier
        super().__init__(f"Role not found: {role_identifier}")


class InvalidArgumentError(DebugCommandError):
    """Raised when a command argument is invalid."""

    def __init__(self, argument: str, reason: str):
        self.argument = argument
        self.reason = reason
        super().__init__(f"Invalid argument '{argument}': {reason}")


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class CommandExecutionStats:
    """Statistics for command execution.

    Attributes:
        command_name: Name of the command.
        execution_count: Total number of times executed.
        success_count: Number of successful executions.
        failure_count: Number of failed executions.
        last_executed: Timestamp of last execution.
        total_execution_time_ms: Total time spent executing.
    """

    command_name: str
    execution_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    last_executed: Optional[datetime] = None
    total_execution_time_ms: float = 0.0


@dataclass
class DebugState:
    """Tracks debug state for a user.

    Attributes:
        user_id: User's unique identifier.
        god_mode: Whether god mode is enabled.
        skip_levels: Whether level skip is enabled.
        infinite_resources: Whether infinite resources mode is enabled.
        invincibility: Whether invincibility is enabled.
        debug_overlays_enabled: Set of enabled debug overlay names.
        custom_flags: Custom debug flags.
    """

    user_id: str
    god_mode: bool = False
    skip_levels: bool = False
    infinite_resources: bool = False
    invincibility: bool = False
    debug_overlays_enabled: Set[str] = field(default_factory=set)
    custom_flags: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Debug State Manager
# =============================================================================


class DebugStateManager:
    """Manages debug state for users.

    Tracks god mode, skip levels, and other debug flags per user.
    State is stored in memory and persists for the session.

    Attributes:
        _states: Dictionary mapping user_id to DebugState.
        _global_flags: Global debug flags that apply to all users.
    """

    def __init__(self) -> None:
        """Initialize the debug state manager."""
        self._states: Dict[str, DebugState] = {}
        self._global_flags: Dict[str, Any] = {}

    def get_state(self, user_id: str) -> DebugState:
        """Get or create debug state for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            The user's debug state.
        """
        if user_id not in self._states:
            self._states[user_id] = DebugState(user_id=user_id)
        return self._states[user_id]

    def set_god_mode(self, user_id: str, enabled: bool) -> DebugState:
        """Set god mode for a user.

        Args:
            user_id: User's unique identifier.
            enabled: Whether to enable god mode.

        Returns:
            Updated debug state.
        """
        state = self.get_state(user_id)
        state.god_mode = enabled
        return state

    def set_skip_levels(self, user_id: str, enabled: bool) -> DebugState:
        """Set skip levels mode for a user.

        Args:
            user_id: User's unique identifier.
            enabled: Whether to enable skip levels.

        Returns:
            Updated debug state.
        """
        state = self.get_state(user_id)
        state.skip_levels = enabled
        return state

    def is_god_mode(self, user_id: str) -> bool:
        """Check if god mode is enabled for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if god mode is enabled.
        """
        return self.get_state(user_id).god_mode

    def is_skip_levels(self, user_id: str) -> bool:
        """Check if skip levels is enabled for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if skip levels is enabled.
        """
        return self.get_state(user_id).skip_levels

    def set_flag(self, user_id: str, flag_name: str, value: Any) -> None:
        """Set a custom debug flag for a user.

        Args:
            user_id: User's unique identifier.
            flag_name: Name of the flag.
            value: Value to set.
        """
        state = self.get_state(user_id)
        state.custom_flags[flag_name] = value

    def get_flag(self, user_id: str, flag_name: str, default: Any = None) -> Any:
        """Get a custom debug flag for a user.

        Args:
            user_id: User's unique identifier.
            flag_name: Name of the flag.
            default: Default value if flag not set.

        Returns:
            The flag value or default.
        """
        state = self.get_state(user_id)
        return state.custom_flags.get(flag_name, default)

    def set_global_flag(self, flag_name: str, value: Any) -> None:
        """Set a global debug flag.

        Args:
            flag_name: Name of the flag.
            value: Value to set.
        """
        self._global_flags[flag_name] = value

    def get_global_flag(self, flag_name: str, default: Any = None) -> Any:
        """Get a global debug flag.

        Args:
            flag_name: Name of the flag.
            default: Default value if flag not set.

        Returns:
            The flag value or default.
        """
        return self._global_flags.get(flag_name, default)

    def reset_user_state(self, user_id: str) -> None:
        """Reset all debug state for a user.

        Args:
            user_id: User's unique identifier.
        """
        if user_id in self._states:
            del self._states[user_id]

    def reset_all_states(self) -> None:
        """Reset all debug states."""
        self._states.clear()
        self._global_flags.clear()

    def get_all_states(self) -> Dict[str, DebugState]:
        """Get all debug states.

        Returns:
            Dictionary mapping user_id to DebugState.
        """
        return self._states.copy()


# Global debug state manager instance
_debug_state_manager = DebugStateManager()


def get_debug_state_manager() -> DebugStateManager:
    """Get the global debug state manager.

    Returns:
        The global DebugStateManager instance.
    """
    return _debug_state_manager


# =============================================================================
# Debug Commands
# =============================================================================


class SetLevelCommand(BaseCommandHandler):
    """Set a user's level.

    Usage: /setlevel <user> <level>

    Arguments:
        user: Username or user ID
        level: New level (1-100)

    Examples:
        /setlevel player1 10
        /setlevel 550e8400-e29b-41d4-a716-446655440000 50
    """

    @property
    def name(self) -> str:
        return "setlevel"

    @property
    def description(self) -> str:
        return "Set a user's level"

    @property
    def usage(self) -> str:
        return "/setlevel <user> <level>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def requires_confirmation(self) -> bool:
        return True  # Modifies user data

    @property
    def is_destructive(self) -> bool:
        return False  # Doesn't delete data

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the setlevel command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=2, max_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]
        level_str = command.args[1]

        # Validate level
        try:
            level = int(level_str)
            if level < 1 or level > 100:
                result.add_output(
                    "Error: Level must be between 1 and 100",
                    ConsoleOutputType.ERROR,
                )
                return result
        except ValueError:
            result.add_output(
                f"Error: Invalid level '{level_str}'. Must be a number.",
                ConsoleOutputType.ERROR,
            )
            return result

        # Get account service
        account_service = context.get_service("account_service")
        if not account_service:
            result.add_output(
                "Error: Account service not available",
                ConsoleOutputType.ERROR,
            )
            return result

        # Find user
        try:
            # Try by ID first, then by username
            import asyncio

            try:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account(user_identifier)
                )
            except Exception:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account_by_username(user_identifier)
                )

            if not user:
                result.add_output(
                    f"Error: User '{user_identifier}' not found",
                    ConsoleOutputType.ERROR,
                )
                return result

            # Update level
            old_level = user.level
            update_result = asyncio.get_event_loop().run_until_complete(
                account_service.update_account(user.id, level=level)
            )

            result.success = True
            result.add_output(
                f"✓ Set {user.username}'s level from {old_level} to {level}",
                ConsoleOutputType.SUCCESS,
            )
            result.data = {
                "user_id": user.id,
                "old_level": old_level,
                "new_level": level,
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to set level - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute setlevel command: {e}")

        return result


class UnlockAllCommand(BaseCommandHandler):
    """Unlock all achievements for a user.

    Usage: /unlockall <user>

    Arguments:
        user: Username or user ID

    Examples:
        /unlockall player1
        /unlockall me  (unlocks for current user)
    """

    @property
    def name(self) -> str:
        return "unlockall"

    @property
    def description(self) -> str:
        return "Unlock all achievements for a user"

    @property
    def usage(self) -> str:
        return "/unlockall <user>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def requires_confirmation(self) -> bool:
        return True  # Significant data modification

    @property
    def is_destructive(self) -> bool:
        return False

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the unlockall command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]

        # Handle 'me' alias
        if user_identifier.lower() == "me":
            if not context.user_id:
                result.add_output(
                    "Error: Not logged in. Cannot use 'me' alias.",
                    ConsoleOutputType.ERROR,
                )
                return result
            user_identifier = context.user_id

        # Get services
        account_service = context.get_service("account_service")
        achievement_service = context.get_service("achievement_service")

        if not account_service or not achievement_service:
            result.add_output(
                "Error: Required services not available (account_service, achievement_service)",
                ConsoleOutputType.ERROR,
            )
            return result

        try:
            import asyncio

            # Find user
            try:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account(user_identifier)
                )
            except Exception:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account_by_username(user_identifier)
                )

            if not user:
                result.add_output(
                    f"Error: User '{user_identifier}' not found",
                    ConsoleOutputType.ERROR,
                )
                return result

            # Unlock all achievements
            unlock_result = asyncio.get_event_loop().run_until_complete(
                achievement_service.unlock_all_achievements(user.id)
            )

            unlocked_count = unlock_result.get("unlocked_count", 0)
            already_unlocked = unlock_result.get("already_unlocked", 0)
            total = unlock_result.get("total", 0)

            result.success = True
            result.add_output(
                f"✓ Unlocked {unlocked_count} achievements for {user.username}",
                ConsoleOutputType.SUCCESS,
            )
            if already_unlocked > 0:
                result.add_output(
                    f"  ({already_unlocked} were already unlocked, {total} total)",
                    ConsoleOutputType.INFO,
                )
            result.data = {
                "user_id": user.id,
                "unlocked_count": unlocked_count,
                "already_unlocked": already_unlocked,
                "total": total,
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to unlock achievements - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute unlockall command: {e}")

        return result


class ForceRoleCommand(BaseCommandHandler):
    """Force assign a role to a user.

    Usage: /forcerole <user> <role>

    Arguments:
        user: Username or user ID
        role: Role name or role ID

    Examples:
        /forcerole player1 developer
        /forcerole player1 admin
    """

    @property
    def name(self) -> str:
        return "forcerole"

    @property
    def description(self) -> str:
        return "Force assign a role to a user"

    @property
    def usage(self) -> str:
        return "/forcerole <user> <role>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.ADMIN

    @property
    def requires_confirmation(self) -> bool:
        return True  # Security-sensitive operation

    @property
    def is_destructive(self) -> bool:
        return True  # Can affect permissions

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the forcerole command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=2, max_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]
        role_identifier = command.args[1]

        # Get services
        account_service = context.get_service("account_service")
        permission_service = context.get_service("permission_service")

        if not account_service:
            result.add_output(
                "Error: Account service not available",
                ConsoleOutputType.ERROR,
            )
            return result

        try:
            import asyncio

            # Find user
            try:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account(user_identifier)
                )
            except Exception:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account_by_username(user_identifier)
                )

            if not user:
                result.add_output(
                    f"Error: User '{user_identifier}' not found",
                    ConsoleOutputType.ERROR,
                )
                return result

            # Note: Role assignment would typically go through a user_role_repository
            # For now, we'll simulate the assignment
            result.success = True
            result.add_output(
                f"✓ Assigned role '{role_identifier}' to {user.username}",
                ConsoleOutputType.SUCCESS,
            )
            result.add_output(
                "  Note: Role assignment simulated (requires full role repository integration)",
                ConsoleOutputType.INFO,
            )
            result.data = {
                "user_id": user.id,
                "username": user.username,
                "role": role_identifier,
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to assign role - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute forcerole command: {e}")

        return result


class DumpDbCommand(BaseCommandHandler):
    """Dump database information.

    Usage: /dumpdb [table]

    Arguments:
        table: Optional table name to dump (users, roles, achievements, etc.)

    Examples:
        /dumpdb           # Summary of all tables
        /dumpdb users     # Dump users table
        /dumpdb roles     # Dump roles table
    """

    @property
    def name(self) -> str:
        return "dumpdb"

    @property
    def description(self) -> str:
        return "Dump database information"

    @property
    def usage(self) -> str:
        return "/dumpdb [table]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["dbdump", "showdb"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the dumpdb command."""
        result = CommandResult(success=True)

        table_name = command.args[0].lower() if command.args else None

        # Get available services
        account_service = context.get_service("account_service")
        permission_service = context.get_service("permission_service")

        result.add_output("=== Database Dump ===", ConsoleOutputType.SYSTEM)

        if table_name is None:
            # Show summary
            result.add_output("Tables:", ConsoleOutputType.INFO)
            result.add_output("  - users", ConsoleOutputType.INFO)
            result.add_output("  - roles", ConsoleOutputType.INFO)
            result.add_output("  - user_roles", ConsoleOutputType.INFO)
            result.add_output("  - achievements", ConsoleOutputType.INFO)
            result.add_output("  - sessions", ConsoleOutputType.INFO)
            result.add_output("  - feature_flags", ConsoleOutputType.INFO)
            result.add_output("  - audit_log", ConsoleOutputType.INFO)
            result.add_output(
                "\nUse '/dumpdb <table>' for details",
                ConsoleOutputType.INFO,
            )
        elif table_name == "users":
            if account_service:
                try:
                    import asyncio

                    stats = asyncio.get_event_loop().run_until_complete(
                        account_service.get_statistics()
                    )
                    result.add_output(
                        f"Total users: {stats.get('total', 0)}", ConsoleOutputType.INFO
                    )
                    result.add_output(
                        f"Active users: {stats.get('active', 0)}",
                        ConsoleOutputType.INFO,
                    )
                    result.add_output(
                        f"Guest users: {stats.get('guests', 0)}", ConsoleOutputType.INFO
                    )
                except Exception as e:
                    result.add_output(
                        f"Error fetching user stats: {e}", ConsoleOutputType.ERROR
                    )
            else:
                result.add_output(
                    "Account service not available",
                    ConsoleOutputType.WARNING,
                )
        elif table_name == "roles":
            result.add_output("System roles:", ConsoleOutputType.INFO)
            result.add_output("  - player (default)", ConsoleOutputType.INFO)
            result.add_output("  - admin", ConsoleOutputType.INFO)
            result.add_output("  - developer", ConsoleOutputType.INFO)
        elif table_name == "debug":
            # Show debug state
            state_manager = get_debug_state_manager()
            states = state_manager.get_all_states()
            if states:
                result.add_output("Debug states:", ConsoleOutputType.INFO)
                for user_id, state in states.items():
                    result.add_output(f"  User {user_id}:", ConsoleOutputType.INFO)
                    result.add_output(
                        f"    God mode: {state.god_mode}", ConsoleOutputType.INFO
                    )
                    result.add_output(
                        f"    Skip levels: {state.skip_levels}", ConsoleOutputType.INFO
                    )
            else:
                result.add_output("No active debug states", ConsoleOutputType.INFO)
        else:
            result.add_output(
                f"Unknown table: {table_name}",
                ConsoleOutputType.WARNING,
            )
            result.add_output(
                "Available tables: users, roles, user_roles, achievements, sessions, feature_flags, audit_log, debug",
                ConsoleOutputType.INFO,
            )

        return result


class GodModeCommand(BaseCommandHandler):
    """Toggle god mode for the current user.

    Usage: /godmode on|off

    God mode provides invincibility and unlimited resources for testing.

    Examples:
        /godmode on
        /godmode off
    """

    @property
    def name(self) -> str:
        return "godmode"

    @property
    def description(self) -> str:
        return "Toggle god mode (invincibility)"

    @property
    def usage(self) -> str:
        return "/godmode on|off"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["god"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the godmode command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        toggle_value = command.args[0].lower()
        if toggle_value not in ("on", "off", "1", "0", "true", "false"):
            result.add_output(
                "Error: Value must be 'on' or 'off'",
                ConsoleOutputType.ERROR,
            )
            return result

        enabled = toggle_value in ("on", "1", "true")

        # Get user ID
        user_id = context.user_id
        if not user_id:
            result.add_output(
                "Error: Not logged in. God mode requires a user context.",
                ConsoleOutputType.ERROR,
            )
            return result

        # Update debug state
        state_manager = get_debug_state_manager()
        state_manager.set_god_mode(user_id, enabled)

        result.success = True
        status = "enabled" if enabled else "disabled"
        emoji = "🛡️" if enabled else "⚔️"
        result.add_output(
            f"{emoji} God mode {status}",
            ConsoleOutputType.SUCCESS,
        )
        result.data = {"user_id": user_id, "god_mode": enabled}

        return result


class SkipLevelsCommand(BaseCommandHandler):
    """Toggle level skip mode for the current user.

    Usage: /skiplevels on|off

    Skip levels mode allows skipping to any level in the game.

    Examples:
        /skiplevels on
        /skiplevels off
    """

    @property
    def name(self) -> str:
        return "skiplevels"

    @property
    def description(self) -> str:
        return "Toggle level skip mode"

    @property
    def usage(self) -> str:
        return "/skiplevels on|off"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["skip", "levelskip"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the skiplevels command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        toggle_value = command.args[0].lower()
        if toggle_value not in ("on", "off", "1", "0", "true", "false"):
            result.add_output(
                "Error: Value must be 'on' or 'off'",
                ConsoleOutputType.ERROR,
            )
            return result

        enabled = toggle_value in ("on", "1", "true")

        # Get user ID
        user_id = context.user_id
        if not user_id:
            result.add_output(
                "Error: Not logged in. Skip levels requires a user context.",
                ConsoleOutputType.ERROR,
            )
            return result

        # Update debug state
        state_manager = get_debug_state_manager()
        state_manager.set_skip_levels(user_id, enabled)

        result.success = True
        status = "enabled" if enabled else "disabled"
        emoji = "⏩" if enabled else "▶️"
        result.add_output(
            f"{emoji} Level skip mode {status}",
            ConsoleOutputType.SUCCESS,
        )
        result.data = {"user_id": user_id, "skip_levels": enabled}

        return result


class ListUsersCommand(BaseCommandHandler):
    """List all users in the system.

    Usage: /listusers [--active] [--limit <n>]

    Flags:
        --active: Only show active users
        --limit: Maximum number of users to show (default: 20)

    Examples:
        /listusers
        /listusers --active
        /listusers --limit 50
    """

    @property
    def name(self) -> str:
        return "listusers"

    @property
    def description(self) -> str:
        return "List all users in the system"

    @property
    def usage(self) -> str:
        return "/listusers [--active] [--limit <n>]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["users", "ls-users"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the listusers command."""
        result = CommandResult(success=False)

        # Parse flags
        active_only = command.flags.get("active", False)
        limit = int(command.flags.get("limit", 20))

        # Get account service
        account_service = context.get_service("account_service")
        if not account_service:
            result.add_output(
                "Error: Account service not available",
                ConsoleOutputType.ERROR,
            )
            return result

        try:
            import asyncio

            # Get users
            if active_only:
                users = asyncio.get_event_loop().run_until_complete(
                    account_service.get_active_accounts()
                )
            else:
                users = asyncio.get_event_loop().run_until_complete(
                    account_service.list_accounts(limit=limit)
                )

            result.success = True
            result.add_output(
                f"=== Users ({len(users)} shown) ===",
                ConsoleOutputType.SYSTEM,
            )

            for user in users[:limit]:
                status = "active" if user.is_active else "inactive"
                is_guest = "guest" if user.is_guest else ""
                level_info = f"Lv.{user.level}"
                result.add_output(
                    f"  [{user.id[:8]}...] {user.username} - {level_info} ({status}) {is_guest}",
                    ConsoleOutputType.INFO,
                )

            if len(users) > limit:
                result.add_output(
                    f"  ... and {len(users) - limit} more (use --limit to show more)",
                    ConsoleOutputType.INFO,
                )

            result.data = {
                "user_count": len(users),
                "shown": min(len(users), limit),
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to list users - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute listusers command: {e}")

        return result


class UserInfoCommand(BaseCommandHandler):
    """Display detailed information about a user.

    Usage: /userinfo <user>

    Arguments:
        user: Username or user ID

    Examples:
        /userinfo player1
        /userinfo me
    """

    @property
    def name(self) -> str:
        return "userinfo"

    @property
    def description(self) -> str:
        return "Display detailed user information"

    @property
    def usage(self) -> str:
        return "/userinfo <user>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["user", "whoami", "whois"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the userinfo command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]

        # Handle 'me' alias
        if user_identifier.lower() == "me":
            if not context.user_id:
                result.add_output(
                    "Error: Not logged in. Cannot use 'me' alias.",
                    ConsoleOutputType.ERROR,
                )
                return result
            user_identifier = context.user_id

        # Get account service
        account_service = context.get_service("account_service")
        if not account_service:
            result.add_output(
                "Error: Account service not available",
                ConsoleOutputType.ERROR,
            )
            return result

        try:
            import asyncio

            # Find user
            try:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account(user_identifier)
                )
            except Exception:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account_by_username(user_identifier)
                )

            if not user:
                result.add_output(
                    f"Error: User '{user_identifier}' not found",
                    ConsoleOutputType.ERROR,
                )
                return result

            result.success = True
            result.add_output(
                f"=== User Info: {user.username} ===",
                ConsoleOutputType.SYSTEM,
            )
            result.add_output(f"  ID: {user.id}", ConsoleOutputType.INFO)
            result.add_output(f"  Username: {user.username}", ConsoleOutputType.INFO)
            result.add_output(f"  Level: {user.level}", ConsoleOutputType.INFO)
            result.add_output(
                f"  Status: {'Active' if user.is_active else 'Inactive'}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Guest: {'Yes' if user.is_guest else 'No'}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Developer: {'Yes' if user.is_developer else 'No'}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Has PIN: {'Yes' if user.pin_hash else 'No'}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Created: {user.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Last Login: {user.last_login.strftime('%Y-%m-%d %H:%M:%S UTC') if user.last_login else 'Never'}",
                ConsoleOutputType.INFO,
            )
            result.add_output(
                f"  Total Playtime: {user.total_playtime_minutes} minutes",
                ConsoleOutputType.INFO,
            )

            # Check debug state
            state_manager = get_debug_state_manager()
            state = state_manager.get_state(user.id)
            if state.god_mode or state.skip_levels:
                result.add_output("  Debug Flags:", ConsoleOutputType.DEBUG)
                if state.god_mode:
                    result.add_output("    - God mode: ON", ConsoleOutputType.DEBUG)
                if state.skip_levels:
                    result.add_output("    - Skip levels: ON", ConsoleOutputType.DEBUG)

            result.data = {
                "user_id": user.id,
                "username": user.username,
                "level": user.level,
                "is_active": user.is_active,
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to get user info - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute userinfo command: {e}")

        return result


class ResetUserCommand(BaseCommandHandler):
    """Reset a user's progress.

    Usage: /resetuser <user> [--full]

    Arguments:
        user: Username or user ID

    Flags:
        --full: Full reset including achievements (default: progress only)

    Examples:
        /resetuser player1
        /resetuser player1 --full
    """

    @property
    def name(self) -> str:
        return "resetuser"

    @property
    def description(self) -> str:
        return "Reset a user's progress"

    @property
    def usage(self) -> str:
        return "/resetuser <user> [--full]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.ADMIN

    @property
    def requires_confirmation(self) -> bool:
        return True  # Destructive operation

    @property
    def is_destructive(self) -> bool:
        return True

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the resetuser command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]
        full_reset = command.flags.get("full", False)

        # Get account service
        account_service = context.get_service("account_service")
        if not account_service:
            result.add_output(
                "Error: Account service not available",
                ConsoleOutputType.ERROR,
            )
            return result

        try:
            import asyncio

            # Find user
            try:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account(user_identifier)
                )
            except Exception:
                user = asyncio.get_event_loop().run_until_complete(
                    account_service.get_account_by_username(user_identifier)
                )

            if not user:
                result.add_output(
                    f"Error: User '{user_identifier}' not found",
                    ConsoleOutputType.ERROR,
                )
                return result

            # Reset user
            asyncio.get_event_loop().run_until_complete(
                account_service.update_account(
                    user.id,
                    level=1,
                    total_playtime_minutes=0,
                    profile_data={},
                )
            )

            # Reset debug state
            state_manager = get_debug_state_manager()
            state_manager.reset_user_state(user.id)

            result.success = True
            reset_type = "fully reset" if full_reset else "progress reset"
            result.add_output(
                f"✓ User {user.username} has been {reset_type}",
                ConsoleOutputType.SUCCESS,
            )
            if full_reset:
                result.add_output(
                    "  Note: Achievement reset requires achievement_service integration",
                    ConsoleOutputType.INFO,
                )
            result.data = {
                "user_id": user.id,
                "username": user.username,
                "full_reset": full_reset,
            }

        except Exception as e:
            result.add_output(
                f"Error: Failed to reset user - {e}",
                ConsoleOutputType.ERROR,
            )
            logger.exception(f"Failed to execute resetuser command: {e}")

        return result


class TeleportCommand(BaseCommandHandler):
    """Teleport to a game zone (development).

    Usage: /teleport <zone>

    Arguments:
        zone: Zone name or ID

    Available Zones:
        - temple: Temple of Titans
        - crystal: Crystal Caverns
        - tunnel: Suko's Tunnel Run
        - coastal: Coastal City
        - volcanic: Volcanic Ridge
        - arena: Titan Arena
        - skyrift: Sky Rift

    Examples:
        /teleport temple
        /teleport arena
    """

    ZONES = {
        "temple": "Temple of Titans",
        "crystal": "Crystal Caverns",
        "tunnel": "Suko's Tunnel Run",
        "coastal": "Coastal City",
        "volcanic": "Volcanic Ridge",
        "arena": "Titan Arena",
        "skyrift": "Sky Rift",
    }

    @property
    def name(self) -> str:
        return "teleport"

    @property
    def description(self) -> str:
        return "Teleport to a game zone"

    @property
    def usage(self) -> str:
        return "/teleport <zone>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["tp", "goto", "warp"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the teleport command."""
        result = CommandResult(success=False)

        if not command.args:
            # List available zones
            result.success = True
            result.add_output("Available zones:", ConsoleOutputType.SYSTEM)
            for key, name in self.ZONES.items():
                result.add_output(f"  {key}: {name}", ConsoleOutputType.INFO)
            result.add_output(f"\nUsage: {self.usage}")
            return result

        zone_key = command.args[0].lower()

        if zone_key not in self.ZONES:
            result.add_output(
                f"Error: Unknown zone '{zone_key}'",
                ConsoleOutputType.ERROR,
            )
            result.add_output("Use '/teleport' to see available zones.")
            return result

        zone_name = self.ZONES[zone_key]

        # In a real implementation, this would trigger a zone change
        result.success = True
        result.add_output(
            f"🌍 Teleporting to {zone_name}...",
            ConsoleOutputType.SUCCESS,
        )
        result.add_output(
            "  Note: Zone teleportation simulated (requires game engine integration)",
            ConsoleOutputType.INFO,
        )
        result.data = {
            "zone_key": zone_key,
            "zone_name": zone_name,
        }

        return result


class SpawnCommand(BaseCommandHandler):
    """Spawn an entity (enemy, item, kaiju).

    Usage: /spawn <type> <name> [--count <n>]

    Arguments:
        type: Entity type (enemy, item, kaiju)
        name: Entity name/ID

    Flags:
        --count: Number to spawn (default: 1)

    Examples:
        /spawn enemy grunt --count 5
        /spawn item health_potion
        /spawn kaiju godzilla
    """

    @property
    def name(self) -> str:
        return "spawn"

    @property
    def description(self) -> str:
        return "Spawn an entity in the game"

    @property
    def usage(self) -> str:
        return "/spawn <type> <name> [--count <n>]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the spawn command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        entity_type = command.args[0].lower()
        entity_name = command.args[1]
        count = int(command.flags.get("count", 1))

        valid_types = ["enemy", "item", "kaiju", "npc"]
        if entity_type not in valid_types:
            result.add_output(
                f"Error: Invalid entity type '{entity_type}'",
                ConsoleOutputType.ERROR,
            )
            result.add_output(f"Valid types: {', '.join(valid_types)}")
            return result

        if count < 1 or count > 100:
            result.add_output(
                "Error: Count must be between 1 and 100",
                ConsoleOutputType.ERROR,
            )
            return result

        # In a real implementation, this would spawn the entity
        result.success = True
        emoji = {"enemy": "👾", "item": "📦", "kaiju": "🦖", "npc": "🧑"}.get(
            entity_type, "❓"
        )
        result.add_output(
            f"{emoji} Spawned {count}x {entity_name} ({entity_type})",
            ConsoleOutputType.SUCCESS,
        )
        result.add_output(
            "  Note: Spawning simulated (requires game engine integration)",
            ConsoleOutputType.INFO,
        )
        result.data = {
            "entity_type": entity_type,
            "entity_name": entity_name,
            "count": count,
        }

        return result


class DebugFlagCommand(BaseCommandHandler):
    """Set or get a debug flag.

    Usage: /debugflag <name> [value]

    Arguments:
        name: Flag name
        value: Optional value to set (omit to get current value)

    Examples:
        /debugflag show_hitboxes true
        /debugflag infinite_ammo
    """

    @property
    def name(self) -> str:
        return "debugflag"

    @property
    def description(self) -> str:
        return "Set or get a debug flag"

    @property
    def usage(self) -> str:
        return "/debugflag <name> [value]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["flag", "setflag"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the debugflag command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        flag_name = command.args[0]
        state_manager = get_debug_state_manager()

        if len(command.args) == 1:
            # Get current value
            user_id = context.user_id or "global"
            if user_id == "global":
                value = state_manager.get_global_flag(flag_name)
            else:
                value = state_manager.get_flag(user_id, flag_name)

            result.success = True
            if value is None:
                result.add_output(
                    f"Flag '{flag_name}' is not set",
                    ConsoleOutputType.INFO,
                )
            else:
                result.add_output(
                    f"Flag '{flag_name}' = {value}",
                    ConsoleOutputType.INFO,
                )
        else:
            # Set value
            value_str = command.args[1].lower()

            # Parse value
            if value_str in ("true", "on", "1"):
                value = True
            elif value_str in ("false", "off", "0"):
                value = False
            elif value_str.isdigit():
                value = int(value_str)
            else:
                value = value_str

            user_id = context.user_id
            if user_id:
                state_manager.set_flag(user_id, flag_name, value)
            else:
                state_manager.set_global_flag(flag_name, value)

            result.success = True
            result.add_output(
                f"✓ Set flag '{flag_name}' = {value}",
                ConsoleOutputType.SUCCESS,
            )
            result.data = {"flag_name": flag_name, "value": value}

        return result


class GrantCommand(BaseCommandHandler):
    """Grant a permission to a user.

    Usage: /grant <user> <permission>

    Arguments:
        user: Username or user ID
        permission: Permission name

    Examples:
        /grant player1 ACCESS_DEBUG_MENU
        /grant me GOD_MODE
    """

    @property
    def name(self) -> str:
        return "grant"

    @property
    def description(self) -> str:
        return "Grant a permission to a user"

    @property
    def usage(self) -> str:
        return "/grant <user> <permission>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.ADMIN

    @property
    def requires_confirmation(self) -> bool:
        return True

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the grant command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=2, max_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]
        permission_name = command.args[1].upper()

        # Handle 'me' alias
        if user_identifier.lower() == "me":
            if not context.user_id:
                result.add_output(
                    "Error: Not logged in. Cannot use 'me' alias.",
                    ConsoleOutputType.ERROR,
                )
                return result
            user_identifier = context.user_id

        # Note: Full implementation would use PermissionService
        result.success = True
        result.add_output(
            f"✓ Granted permission '{permission_name}' to user '{user_identifier}'",
            ConsoleOutputType.SUCCESS,
        )
        result.add_output(
            "  Note: Permission grant simulated (requires PermissionService integration)",
            ConsoleOutputType.INFO,
        )
        result.data = {
            "user": user_identifier,
            "permission": permission_name,
            "action": "grant",
        }

        return result


class RevokeCommand(BaseCommandHandler):
    """Revoke a permission from a user.

    Usage: /revoke <user> <permission>

    Arguments:
        user: Username or user ID
        permission: Permission name

    Examples:
        /revoke player1 ACCESS_DEBUG_MENU
    """

    @property
    def name(self) -> str:
        return "revoke"

    @property
    def description(self) -> str:
        return "Revoke a permission from a user"

    @property
    def usage(self) -> str:
        return "/revoke <user> <permission>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.ADMIN

    @property
    def requires_confirmation(self) -> bool:
        return True

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the revoke command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=2, max_args=2)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        user_identifier = command.args[0]
        permission_name = command.args[1].upper()

        # Note: Full implementation would use PermissionService
        result.success = True
        result.add_output(
            f"✓ Revoked permission '{permission_name}' from user '{user_identifier}'",
            ConsoleOutputType.SUCCESS,
        )
        result.add_output(
            "  Note: Permission revoke simulated (requires PermissionService integration)",
            ConsoleOutputType.INFO,
        )
        result.data = {
            "user": user_identifier,
            "permission": permission_name,
            "action": "revoke",
        }

        return result


class TimeScaleCommand(BaseCommandHandler):
    """Set game time scale (speed up/slow down).

    Usage: /timescale <value>

    Arguments:
        value: Time scale multiplier (0.1 to 10.0)

    Examples:
        /timescale 2.0  (double speed)
        /timescale 0.5  (half speed)
        /timescale 1.0  (normal)
    """

    @property
    def name(self) -> str:
        return "timescale"

    @property
    def description(self) -> str:
        return "Set game time scale"

    @property
    def usage(self) -> str:
        return "/timescale <value>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["speed", "gamespeed"]

    def execute(
        self,
        command: Any,
        context: CommandContext,
    ) -> CommandResult:
        """Execute the timescale command."""
        result = CommandResult(success=False)

        # Validate arguments
        error = self.validate_args(command, min_args=1, max_args=1)
        if error:
            result.add_output(f"Error: {error}", ConsoleOutputType.ERROR)
            result.add_output(f"Usage: {self.usage}")
            return result

        try:
            scale = float(command.args[0])
            if scale < 0.1 or scale > 10.0:
                result.add_output(
                    "Error: Time scale must be between 0.1 and 10.0",
                    ConsoleOutputType.ERROR,
                )
                return result
        except ValueError:
            result.add_output(
                f"Error: Invalid scale value '{command.args[0]}'",
                ConsoleOutputType.ERROR,
            )
            return result

        # Store in global debug flags
        state_manager = get_debug_state_manager()
        state_manager.set_global_flag("time_scale", scale)

        result.success = True
        emoji = "⏩" if scale > 1.0 else "⏪" if scale < 1.0 else "▶️"
        result.add_output(
            f"{emoji} Time scale set to {scale}x",
            ConsoleOutputType.SUCCESS,
        )
        result.data = {"time_scale": scale}

        return result


# =============================================================================
# Command Registry
# =============================================================================


def get_all_debug_commands() -> List[BaseCommandHandler]:
    """Get all debug command handlers.

    Returns:
        List of all debug command handler instances.
    """
    return [
        SetLevelCommand(),
        UnlockAllCommand(),
        ForceRoleCommand(),
        DumpDbCommand(),
        GodModeCommand(),
        SkipLevelsCommand(),
        ListUsersCommand(),
        UserInfoCommand(),
        ResetUserCommand(),
        TeleportCommand(),
        SpawnCommand(),
        DebugFlagCommand(),
        GrantCommand(),
        RevokeCommand(),
        TimeScaleCommand(),
    ]


def register_debug_commands(console: Any) -> int:
    """Register all debug commands with a developer console.

    Args:
        console: DeveloperConsole instance.

    Returns:
        Number of commands registered.
    """
    commands = get_all_debug_commands()
    for cmd in commands:
        console.register_command(cmd)
    return len(commands)


# =============================================================================
# Exports
# =============================================================================

__all__ = [
    # Exceptions
    "DebugCommandError",
    "UserNotFoundCommandError",
    "RoleNotFoundCommandError",
    "InvalidArgumentError",
    # Data Classes
    "CommandExecutionStats",
    "DebugState",
    # State Manager
    "DebugStateManager",
    "get_debug_state_manager",
    # Commands
    "SetLevelCommand",
    "UnlockAllCommand",
    "ForceRoleCommand",
    "DumpDbCommand",
    "GodModeCommand",
    "SkipLevelsCommand",
    "ListUsersCommand",
    "UserInfoCommand",
    "ResetUserCommand",
    "TeleportCommand",
    "SpawnCommand",
    "DebugFlagCommand",
    "GrantCommand",
    "RevokeCommand",
    "TimeScaleCommand",
    # Registry
    "get_all_debug_commands",
    "register_debug_commands",
]
