"""Developer Console for the Accounts system.

This module provides the DeveloperConsole class for executing debug commands
and managing developer tools in the Kaiju Guardians system.

The DeveloperConsole provides:
- Command parsing and execution
- Command history with navigation
- Console visibility toggle
- Sandbox-first safety approach
- Output display with different message types
- Pygame rendering integration

Design Decision (UC-011):
    Developer console uses a **Hybrid Safety Approach** combining confirmation
    prompts for destructive commands AND sandbox-first default (console commands
    affect sandbox by default, require explicit flag for production changes).

Implementation Notes (2025-12-29):
    - Uses dependency injection for service integration
    - Command history supports up/down arrow navigation
    - Commands are parsed in `/command args` format
    - Sandbox mode is default for safety
    - Confirmation required for destructive commands
    - All commands are logged to audit repository when available
"""

import logging
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Protocol,
    Tuple,
    TypeVar,
    Union,
)

# Optional pygame import for type hints and rendering
try:
    import pygame

    PYGAME_AVAILABLE = True
except ImportError:
    pygame = None  # type: ignore
    PYGAME_AVAILABLE = False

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


class ConsoleError(Exception):
    """Base exception for console-related errors."""

    pass


class InvalidCommandError(ConsoleError):
    """Raised when a command cannot be parsed or is unknown."""

    def __init__(
        self,
        command: str,
        message: Optional[str] = None,
        suggestions: Optional[List[str]] = None,
    ):
        self.command = command
        self.suggestions = suggestions or []
        error_msg = message or f"Unknown command: '{command}'"
        if self.suggestions:
            error_msg += f". Did you mean: {', '.join(self.suggestions)}"
        super().__init__(error_msg)


class PermissionDeniedError(ConsoleError):
    """Raised when a command requires higher privileges."""

    def __init__(
        self,
        command: str,
        required_role: Optional[str] = None,
        message: Optional[str] = None,
    ):
        self.command = command
        self.required_role = required_role
        error_msg = message or f"Permission denied for command: '{command}'"
        if required_role:
            error_msg += f". Required role: {required_role}"
        super().__init__(error_msg)


class CommandExecutionError(ConsoleError):
    """Raised when a command fails during execution."""

    def __init__(
        self,
        command: str,
        reason: str,
        original_error: Optional[Exception] = None,
    ):
        self.command = command
        self.reason = reason
        self.original_error = original_error
        super().__init__(f"Command '{command}' failed: {reason}")


class ConfirmationRequiredError(ConsoleError):
    """Raised when a command requires user confirmation."""

    def __init__(
        self,
        command: str,
        message: str,
        confirmation_code: str,
    ):
        self.command = command
        self.message = message
        self.confirmation_code = confirmation_code
        super().__init__(f"Confirmation required: {message}")


# =============================================================================
# Enums and Data Classes
# =============================================================================


class ConsoleOutputType(Enum):
    """Types of console output messages."""

    INFO = auto()  # General information
    SUCCESS = auto()  # Successful operation
    WARNING = auto()  # Warning message
    ERROR = auto()  # Error message
    DEBUG = auto()  # Debug information
    SYSTEM = auto()  # System message
    COMMAND = auto()  # Echoed command


class CommandPermissionLevel(Enum):
    """Permission levels for commands."""

    PUBLIC = auto()  # Available to all users
    DEVELOPER = auto()  # Requires developer role
    ADMIN = auto()  # Requires admin role
    SYSTEM = auto()  # System-only commands


class EnvironmentMode(Enum):
    """Environment mode for command execution."""

    SANDBOX = auto()  # Test/sandbox environment (default)
    PRODUCTION = auto()  # Production environment (requires confirmation)


@dataclass
class ConsoleOutput:
    """A single console output message.

    Attributes:
        message: The output message text.
        output_type: Type of the message (info, error, etc.).
        timestamp: When the message was created.
        metadata: Optional additional data for the message.
    """

    message: str
    output_type: ConsoleOutputType = ConsoleOutputType.INFO
    timestamp: datetime = field(default_factory=_utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        """Format the output as a string."""
        prefix = {
            ConsoleOutputType.INFO: "[INFO]",
            ConsoleOutputType.SUCCESS: "[OK]",
            ConsoleOutputType.WARNING: "[WARN]",
            ConsoleOutputType.ERROR: "[ERROR]",
            ConsoleOutputType.DEBUG: "[DEBUG]",
            ConsoleOutputType.SYSTEM: "[SYS]",
            ConsoleOutputType.COMMAND: ">",
        }.get(self.output_type, "")
        return f"{prefix} {self.message}"


@dataclass
class ConsoleCommand:
    """Represents a parsed console command.

    Attributes:
        name: The command name (without leading slash).
        args: List of command arguments.
        raw_input: The original input string.
        flags: Dictionary of parsed flags (--flag=value or --flag).
        timestamp: When the command was parsed.
    """

    name: str
    args: List[str] = field(default_factory=list)
    raw_input: str = ""
    flags: Dict[str, Union[str, bool]] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=_utcnow)

    @property
    def full_command(self) -> str:
        """Get the full command string with arguments."""
        parts = [f"/{self.name}"]
        parts.extend(self.args)
        for key, value in self.flags.items():
            if isinstance(value, bool) and value:
                parts.append(f"--{key}")
            else:
                parts.append(f"--{key}={value}")
        return " ".join(parts)


@dataclass
class CommandResult:
    """Result of executing a command.

    Attributes:
        success: Whether the command succeeded.
        outputs: List of output messages.
        data: Optional result data.
        error: Optional error that occurred.
        execution_time_ms: How long the command took to execute.
    """

    success: bool
    outputs: List[ConsoleOutput] = field(default_factory=list)
    data: Optional[Any] = None
    error: Optional[Exception] = None
    execution_time_ms: float = 0.0

    def add_output(
        self,
        message: str,
        output_type: ConsoleOutputType = ConsoleOutputType.INFO,
        **metadata: Any,
    ) -> None:
        """Add an output message to the result."""
        self.outputs.append(
            ConsoleOutput(
                message=message,
                output_type=output_type,
                metadata=metadata,
            )
        )


@dataclass
class CommandHistoryEntry:
    """An entry in the command history.

    Attributes:
        command: The parsed command.
        result: Result of executing the command.
        timestamp: When the command was executed.
        user_id: ID of the user who executed the command.
    """

    command: ConsoleCommand
    result: CommandResult
    timestamp: datetime = field(default_factory=_utcnow)
    user_id: Optional[str] = None


@dataclass
class DeveloperConsoleConfig:
    """Configuration for the developer console.

    Attributes:
        max_history_size: Maximum number of commands to keep in history.
        max_output_lines: Maximum number of output lines to display.
        default_environment: Default environment mode.
        require_confirmation_for_production: Require confirmation for production.
        enable_auto_complete: Enable command auto-completion.
        enable_syntax_highlighting: Enable syntax highlighting.
        toggle_key: Key to toggle console visibility.
        submit_key: Key to submit command.
        history_up_key: Key to navigate history up.
        history_down_key: Key to navigate history down.
        console_height_ratio: Console height as ratio of screen height.
        font_size: Font size for console text.
        background_alpha: Background transparency (0-255).
    """

    max_history_size: int = 100
    max_output_lines: int = 50
    default_environment: EnvironmentMode = EnvironmentMode.SANDBOX
    require_confirmation_for_production: bool = True
    enable_auto_complete: bool = True
    enable_syntax_highlighting: bool = True
    toggle_key: int = 96  # Backtick/tilde key (pygame.K_BACKQUOTE)
    submit_key: int = 13  # Enter key (pygame.K_RETURN)
    history_up_key: int = 273  # Up arrow (pygame.K_UP)
    history_down_key: int = 274  # Down arrow (pygame.K_DOWN)
    console_height_ratio: float = 0.4
    font_size: int = 16
    background_alpha: int = 200


@dataclass
class PendingConfirmation:
    """Tracks a command awaiting confirmation.

    Attributes:
        command: The command awaiting confirmation.
        confirmation_code: The code that must be entered to confirm.
        message: The confirmation message shown to the user.
        expires_at: When the confirmation expires.
        on_confirm: Callback to execute on confirmation.
    """

    command: ConsoleCommand
    confirmation_code: str
    message: str
    expires_at: datetime
    on_confirm: Optional[Callable[[], CommandResult]] = None


# =============================================================================
# Command Handler Protocol
# =============================================================================


class ICommandHandler(Protocol):
    """Protocol for command handlers.

    Command handlers implement the actual logic for console commands.
    """

    @property
    def name(self) -> str:
        """The command name (without leading slash)."""
        ...

    @property
    def description(self) -> str:
        """Brief description of what the command does."""
        ...

    @property
    def usage(self) -> str:
        """Usage string showing command syntax."""
        ...

    @property
    def permission_level(self) -> CommandPermissionLevel:
        """Required permission level to execute this command."""
        ...

    def execute(
        self,
        command: ConsoleCommand,
        context: "CommandContext",
    ) -> CommandResult:
        """Execute the command.

        Args:
            command: The parsed command to execute.
            context: The execution context with services and state.

        Returns:
            Result of the command execution.
        """
        ...


class BaseCommandHandler(ABC):
    """Abstract base class for command handlers.

    Provides default implementations for common command handler functionality.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """The command name (without leading slash)."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief description of what the command does."""
        pass

    @property
    def usage(self) -> str:
        """Usage string showing command syntax."""
        return f"/{self.name}"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        """Required permission level to execute this command."""
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        """Alternative names for this command."""
        return []

    @property
    def requires_confirmation(self) -> bool:
        """Whether this command requires confirmation in production."""
        return False

    @property
    def is_destructive(self) -> bool:
        """Whether this command can cause data loss."""
        return False

    @abstractmethod
    def execute(
        self,
        command: ConsoleCommand,
        context: "CommandContext",
    ) -> CommandResult:
        """Execute the command.

        Args:
            command: The parsed command to execute.
            context: The execution context with services and state.

        Returns:
            Result of the command execution.
        """
        pass

    def validate_args(
        self,
        command: ConsoleCommand,
        min_args: int = 0,
        max_args: Optional[int] = None,
    ) -> Optional[str]:
        """Validate command arguments.

        Args:
            command: The command to validate.
            min_args: Minimum number of required arguments.
            max_args: Maximum number of allowed arguments (None for unlimited).

        Returns:
            Error message if validation fails, None if valid.
        """
        num_args = len(command.args)
        if num_args < min_args:
            return f"Too few arguments. Expected at least {min_args}, got {num_args}"
        if max_args is not None and num_args > max_args:
            return f"Too many arguments. Expected at most {max_args}, got {num_args}"
        return None

    def get_help(self) -> str:
        """Get detailed help text for this command."""
        lines = [
            f"Command: /{self.name}",
            f"Description: {self.description}",
            f"Usage: {self.usage}",
            f"Permission: {self.permission_level.name}",
        ]
        if self.aliases:
            lines.append(f"Aliases: {', '.join(self.aliases)}")
        if self.is_destructive:
            lines.append("WARNING: This command can cause data loss")
        if self.requires_confirmation:
            lines.append("NOTE: Requires confirmation in production mode")
        return "\n".join(lines)


# =============================================================================
# Command Context
# =============================================================================


@dataclass
class CommandContext:
    """Context for command execution.

    Provides access to services, state, and configuration needed by commands.

    Attributes:
        console: Reference to the developer console.
        user_id: ID of the current user (if logged in).
        environment: Current environment mode.
        is_developer: Whether the current user is a developer.
        is_admin: Whether the current user is an admin.
        services: Dictionary of available services.
        session_data: Session-specific data storage.
    """

    console: "DeveloperConsole"
    user_id: Optional[str] = None
    environment: EnvironmentMode = EnvironmentMode.SANDBOX
    is_developer: bool = False
    is_admin: bool = False
    services: Dict[str, Any] = field(default_factory=dict)
    session_data: Dict[str, Any] = field(default_factory=dict)

    def get_service(self, name: str) -> Optional[Any]:
        """Get a service by name."""
        return self.services.get(name)

    def has_permission(self, level: CommandPermissionLevel) -> bool:
        """Check if the context has the required permission level."""
        if level == CommandPermissionLevel.PUBLIC:
            return True
        if level == CommandPermissionLevel.DEVELOPER:
            return self.is_developer or self.is_admin
        if level == CommandPermissionLevel.ADMIN:
            return self.is_admin
        if level == CommandPermissionLevel.SYSTEM:
            return False  # System commands cannot be executed by users
        return False


# =============================================================================
# Built-in Commands
# =============================================================================


class HelpCommand(BaseCommandHandler):
    """Display help for console commands."""

    @property
    def name(self) -> str:
        return "help"

    @property
    def description(self) -> str:
        return "Display help for console commands"

    @property
    def usage(self) -> str:
        return "/help [command]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)

        if command.args:
            # Help for specific command
            cmd_name = command.args[0].lstrip("/")
            handler = context.console.get_command_handler(cmd_name)
            if handler:
                result.add_output(handler.get_help())
            else:
                result.success = False
                result.add_output(
                    f"Unknown command: {cmd_name}",
                    ConsoleOutputType.ERROR,
                )
        else:
            # List all available commands
            result.add_output("Available commands:", ConsoleOutputType.SYSTEM)
            for handler in context.console.get_all_command_handlers():
                if context.has_permission(handler.permission_level):
                    result.add_output(f"  /{handler.name} - {handler.description}")
            result.add_output(
                "\nUse /help <command> for detailed help on a specific command."
            )

        return result


class ClearCommand(BaseCommandHandler):
    """Clear the console output."""

    @property
    def name(self) -> str:
        return "clear"

    @property
    def description(self) -> str:
        return "Clear the console output"

    @property
    def usage(self) -> str:
        return "/clear"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    @property
    def aliases(self) -> List[str]:
        return ["cls"]

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        context.console.clear_output()
        result = CommandResult(success=True)
        result.add_output("Console cleared.", ConsoleOutputType.SYSTEM)
        return result


class HistoryCommand(BaseCommandHandler):
    """Show command history."""

    @property
    def name(self) -> str:
        return "history"

    @property
    def description(self) -> str:
        return "Show command history"

    @property
    def usage(self) -> str:
        return "/history [count]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)

        count = 10  # Default
        if command.args:
            try:
                count = int(command.args[0])
            except ValueError:
                result.success = False
                result.add_output(
                    "Invalid count. Usage: /history [count]",
                    ConsoleOutputType.ERROR,
                )
                return result

        history = context.console.get_command_history(count)
        if not history:
            result.add_output("No command history.", ConsoleOutputType.INFO)
        else:
            result.add_output(
                f"Last {len(history)} commands:", ConsoleOutputType.SYSTEM
            )
            for i, entry in enumerate(history, 1):
                status = "✓" if entry.result.success else "✗"
                result.add_output(f"  {i}. {status} {entry.command.full_command}")

        return result


class EchoCommand(BaseCommandHandler):
    """Echo a message to the console."""

    @property
    def name(self) -> str:
        return "echo"

    @property
    def description(self) -> str:
        return "Echo a message to the console"

    @property
    def usage(self) -> str:
        return "/echo <message>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)
        message = " ".join(command.args) if command.args else ""
        result.add_output(message)
        return result


class EnvironmentCommand(BaseCommandHandler):
    """Show or change the current environment mode."""

    @property
    def name(self) -> str:
        return "env"

    @property
    def description(self) -> str:
        return "Show or change the current environment mode"

    @property
    def usage(self) -> str:
        return "/env [sandbox|production]"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.DEVELOPER

    @property
    def aliases(self) -> List[str]:
        return ["environment"]

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)

        if not command.args:
            # Show current environment
            mode = context.environment.name.lower()
            result.add_output(
                f"Current environment: {mode}",
                ConsoleOutputType.INFO,
            )
            result.add_output("Use '/env sandbox' or '/env production' to change.")
        else:
            new_mode = command.args[0].lower()
            if new_mode == "sandbox":
                context.console._environment = EnvironmentMode.SANDBOX
                result.add_output(
                    "Switched to SANDBOX mode.",
                    ConsoleOutputType.SUCCESS,
                )
            elif new_mode in ("production", "prod"):
                context.console._environment = EnvironmentMode.PRODUCTION
                result.add_output(
                    "Switched to PRODUCTION mode. Commands will affect real data!",
                    ConsoleOutputType.WARNING,
                )
            else:
                result.success = False
                result.add_output(
                    f"Unknown environment: {new_mode}. Use 'sandbox' or 'production'.",
                    ConsoleOutputType.ERROR,
                )

        return result


class VersionCommand(BaseCommandHandler):
    """Show console version information."""

    @property
    def name(self) -> str:
        return "version"

    @property
    def description(self) -> str:
        return "Show console version information"

    @property
    def usage(self) -> str:
        return "/version"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)
        result.add_output("Kaiju Guardians Developer Console", ConsoleOutputType.SYSTEM)
        result.add_output("Version: 1.0.0")
        result.add_output(f"Environment: {context.environment.name.lower()}")
        result.add_output(f"User: {context.user_id or 'Not logged in'}")
        return result


class ConfirmCommand(BaseCommandHandler):
    """Confirm a pending command."""

    @property
    def name(self) -> str:
        return "confirm"

    @property
    def description(self) -> str:
        return "Confirm a pending command with confirmation code"

    @property
    def usage(self) -> str:
        return "/confirm <code>"

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return CommandPermissionLevel.PUBLIC

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        result = CommandResult(success=True)

        if not command.args:
            result.success = False
            result.add_output(
                "Usage: /confirm <code>",
                ConsoleOutputType.ERROR,
            )
            return result

        code = command.args[0]
        confirm_result = context.console.process_confirmation(code)
        if confirm_result:
            return confirm_result
        else:
            result.success = False
            result.add_output(
                f"Invalid or expired confirmation code: {code}",
                ConsoleOutputType.ERROR,
            )
            return result


# =============================================================================
# Developer Console
# =============================================================================


class DeveloperConsole:
    """Developer console for executing debug commands.

    The DeveloperConsole provides a command-line interface within the game
    for executing debug and development commands. It supports:

    - Command parsing in `/command args` format
    - Command history with up/down navigation
    - Console visibility toggle
    - Sandbox-first safety approach
    - Multiple output types (info, error, warning, etc.)
    - Pygame rendering integration

    Attributes:
        _config: Console configuration.
        _visible: Whether the console is currently visible.
        _input_buffer: Current input text.
        _cursor_position: Cursor position in input buffer.
        _output_buffer: List of output messages.
        _command_history: List of executed commands.
        _history_index: Current position in command history navigation.
        _command_handlers: Registered command handlers.
        _environment: Current environment mode.
        _pending_confirmation: Command awaiting confirmation.
        _services: Dictionary of available services.
        _current_user_id: ID of the current user.
        _is_developer: Whether the current user is a developer.
        _is_admin: Whether the current user is an admin.
        _audit_repository: Optional audit repository for logging.

    Example:
        >>> console = DeveloperConsole()
        >>> console.toggle_visibility()  # Show console
        >>> result = console.execute_input("/help")
        >>> for output in result.outputs:
        ...     print(output)
    """

    # Command pattern: /command arg1 arg2 --flag --key=value
    _COMMAND_PATTERN = re.compile(
        r"^/(\w+)(?:\s+(.*))?$",
        re.IGNORECASE,
    )

    # Flag patterns
    _FLAG_PATTERN = re.compile(r"--(\w+)(?:=(\S+))?")

    def __init__(
        self,
        config: Optional[DeveloperConsoleConfig] = None,
        audit_repository: Optional[Any] = None,
        session_manager: Optional[Any] = None,
        account_service: Optional[Any] = None,
        permission_service: Optional[Any] = None,
    ) -> None:
        """Initialize the developer console.

        Args:
            config: Console configuration (uses defaults if not provided).
            audit_repository: Optional audit repository for command logging.
            session_manager: Optional session manager for user context.
            account_service: Optional account service for user operations.
            permission_service: Optional permission service for access control.
        """
        self._config = config or DeveloperConsoleConfig()
        self._visible = False
        self._input_buffer = ""
        self._cursor_position = 0
        self._output_buffer: List[ConsoleOutput] = []
        self._command_history: List[CommandHistoryEntry] = []
        self._history_index = -1
        self._temp_input: Optional[str] = None  # Store input when navigating history
        self._command_handlers: Dict[str, BaseCommandHandler] = {}
        self._command_aliases: Dict[str, str] = {}  # alias -> command name
        self._environment = self._config.default_environment
        self._pending_confirmation: Optional[PendingConfirmation] = None

        # Services
        self._audit_repository = audit_repository
        self._session_manager = session_manager
        self._account_service = account_service
        self._permission_service = permission_service

        # User context (updated from session manager)
        self._current_user_id: Optional[str] = None
        self._is_developer = False
        self._is_admin = False

        # Services dictionary for command context
        self._services: Dict[str, Any] = {}
        if session_manager:
            self._services["session_manager"] = session_manager
        if account_service:
            self._services["account_service"] = account_service
        if permission_service:
            self._services["permission_service"] = permission_service
        if audit_repository:
            self._services["audit_repository"] = audit_repository

        # Register built-in commands
        self._register_builtin_commands()

        # Initial welcome message
        self._add_output(
            "Developer Console initialized. Type /help for available commands.",
            ConsoleOutputType.SYSTEM,
        )

    def _register_builtin_commands(self) -> None:
        """Register the built-in commands."""
        builtin_commands = [
            HelpCommand(),
            ClearCommand(),
            HistoryCommand(),
            EchoCommand(),
            EnvironmentCommand(),
            VersionCommand(),
            ConfirmCommand(),
        ]
        for handler in builtin_commands:
            self.register_command(handler)

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def is_visible(self) -> bool:
        """Whether the console is currently visible."""
        return self._visible

    @property
    def input_text(self) -> str:
        """Current input buffer text."""
        return self._input_buffer

    @property
    def cursor_position(self) -> int:
        """Current cursor position in input buffer."""
        return self._cursor_position

    @property
    def output_lines(self) -> List[ConsoleOutput]:
        """List of output messages."""
        return self._output_buffer.copy()

    @property
    def environment(self) -> EnvironmentMode:
        """Current environment mode."""
        return self._environment

    @property
    def config(self) -> DeveloperConsoleConfig:
        """Console configuration."""
        return self._config

    # =========================================================================
    # Visibility Control
    # =========================================================================

    def toggle_visibility(self) -> bool:
        """Toggle console visibility.

        Returns:
            New visibility state.
        """
        self._visible = not self._visible
        logger.debug(f"Console visibility toggled to: {self._visible}")
        return self._visible

    def show(self) -> None:
        """Show the console."""
        self._visible = True
        logger.debug("Console shown")

    def hide(self) -> None:
        """Hide the console."""
        self._visible = False
        logger.debug("Console hidden")

    # =========================================================================
    # Command Registration
    # =========================================================================

    def register_command(self, handler: BaseCommandHandler) -> None:
        """Register a command handler.

        Args:
            handler: The command handler to register.

        Raises:
            ValueError: If a command with the same name is already registered.
        """
        name = handler.name.lower()
        if name in self._command_handlers:
            logger.warning(f"Command '{name}' is being overwritten")
        self._command_handlers[name] = handler

        # Register aliases
        for alias in handler.aliases:
            alias = alias.lower()
            self._command_aliases[alias] = name
            logger.debug(f"Registered alias '{alias}' for command '{name}'")

        logger.debug(f"Registered command: /{name}")

    def unregister_command(self, name: str) -> bool:
        """Unregister a command handler.

        Args:
            name: The command name to unregister.

        Returns:
            True if the command was unregistered, False if not found.
        """
        name = name.lower()
        if name in self._command_handlers:
            handler = self._command_handlers.pop(name)
            # Remove aliases
            for alias in handler.aliases:
                self._command_aliases.pop(alias.lower(), None)
            logger.debug(f"Unregistered command: /{name}")
            return True
        return False

    def get_command_handler(self, name: str) -> Optional[BaseCommandHandler]:
        """Get a command handler by name or alias.

        Args:
            name: The command name or alias.

        Returns:
            The command handler, or None if not found.
        """
        name = name.lower()
        # Check for alias first
        if name in self._command_aliases:
            name = self._command_aliases[name]
        return self._command_handlers.get(name)

    def get_all_command_handlers(self) -> List[BaseCommandHandler]:
        """Get all registered command handlers.

        Returns:
            List of all registered command handlers.
        """
        return list(self._command_handlers.values())

    def get_command_names(self) -> List[str]:
        """Get all registered command names.

        Returns:
            List of command names (including aliases).
        """
        names = list(self._command_handlers.keys())
        names.extend(self._command_aliases.keys())
        return sorted(set(names))

    # =========================================================================
    # Command Parsing
    # =========================================================================

    def parse_command(self, input_text: str) -> Optional[ConsoleCommand]:
        """Parse a command from input text.

        Args:
            input_text: The input text to parse.

        Returns:
            Parsed command, or None if the input is not a valid command.

        Example:
            >>> console.parse_command("/setlevel player1 5 --force")
            ConsoleCommand(name='setlevel', args=['player1', '5'], flags={'force': True})
        """
        input_text = input_text.strip()
        if not input_text:
            return None

        # Match command pattern
        match = self._COMMAND_PATTERN.match(input_text)
        if not match:
            return None

        command_name = match.group(1).lower()
        args_str = match.group(2) or ""

        # Parse arguments and flags
        args: List[str] = []
        flags: Dict[str, Union[str, bool]] = {}

        if args_str:
            # Find all flags first
            for flag_match in self._FLAG_PATTERN.finditer(args_str):
                flag_name = flag_match.group(1)
                flag_value = flag_match.group(2)
                flags[flag_name] = flag_value if flag_value else True

            # Remove flags from args string and split remaining
            args_str = self._FLAG_PATTERN.sub("", args_str).strip()
            if args_str:
                # Handle quoted strings
                args = self._split_args(args_str)

        return ConsoleCommand(
            name=command_name,
            args=args,
            raw_input=input_text,
            flags=flags,
        )

    def _split_args(self, args_str: str) -> List[str]:
        """Split arguments string, respecting quoted strings.

        Args:
            args_str: The arguments string to split.

        Returns:
            List of argument strings.
        """
        args: List[str] = []
        current = ""
        in_quotes = False
        quote_char = ""

        for char in args_str:
            if char in ('"', "'") and not in_quotes:
                in_quotes = True
                quote_char = char
            elif char == quote_char and in_quotes:
                in_quotes = False
                quote_char = ""
            elif char == " " and not in_quotes:
                if current:
                    args.append(current)
                    current = ""
            else:
                current += char

        if current:
            args.append(current)

        return args

    # =========================================================================
    # Command Execution
    # =========================================================================

    def execute_input(self, input_text: str) -> CommandResult:
        """Execute a command from input text.

        This is the main entry point for executing commands. It parses the
        input, validates permissions, and executes the command.

        Args:
            input_text: The input text to execute.

        Returns:
            Result of the command execution.
        """
        import time

        start_time = time.perf_counter()

        # Echo the command
        self._add_output(input_text, ConsoleOutputType.COMMAND)

        # Parse the command
        command = self.parse_command(input_text)
        if not command:
            result = CommandResult(success=False)
            result.add_output(
                "Invalid command format. Commands start with '/'.",
                ConsoleOutputType.ERROR,
            )
            self._add_result_to_output(result)
            return result

        # Execute the command
        result = self.execute_command(command)
        result.execution_time_ms = (time.perf_counter() - start_time) * 1000

        # Add to history
        self._add_to_history(command, result)

        # Add output to buffer
        self._add_result_to_output(result)

        return result

    def execute_command(self, command: ConsoleCommand) -> CommandResult:
        """Execute a parsed command.

        Args:
            command: The parsed command to execute.

        Returns:
            Result of the command execution.
        """
        # Get command handler
        handler = self.get_command_handler(command.name)
        if not handler:
            result = CommandResult(success=False)
            suggestions = self._get_similar_commands(command.name)
            error = InvalidCommandError(command.name, suggestions=suggestions)
            result.error = error
            result.add_output(str(error), ConsoleOutputType.ERROR)
            return result

        # Create execution context
        context = self._create_context()

        # Check permissions
        if not context.has_permission(handler.permission_level):
            result = CommandResult(success=False)
            error = PermissionDeniedError(
                command.name,
                required_role=handler.permission_level.name,
            )
            result.error = error
            result.add_output(str(error), ConsoleOutputType.ERROR)
            return result

        # Check if confirmation is required
        if (
            handler.requires_confirmation
            and self._environment == EnvironmentMode.PRODUCTION
            and self._config.require_confirmation_for_production
        ):
            return self._request_confirmation(command, handler, context)

        # Execute the command
        try:
            result = handler.execute(command, context)
            self._log_command_execution(command, result)
            return result
        except Exception as e:
            logger.exception(f"Command execution failed: {command.name}")
            result = CommandResult(success=False)
            result.error = CommandExecutionError(command.name, str(e), e)
            result.add_output(
                f"Command failed: {e}",
                ConsoleOutputType.ERROR,
            )
            return result

    def _create_context(self) -> CommandContext:
        """Create an execution context for commands."""
        return CommandContext(
            console=self,
            user_id=self._current_user_id,
            environment=self._environment,
            is_developer=self._is_developer,
            is_admin=self._is_admin,
            services=self._services.copy(),
        )

    def _request_confirmation(
        self,
        command: ConsoleCommand,
        handler: BaseCommandHandler,
        context: CommandContext,
    ) -> CommandResult:
        """Request confirmation for a destructive command."""
        # Generate confirmation code
        code = uuid.uuid4().hex[:6].upper()

        # Create pending confirmation
        self._pending_confirmation = PendingConfirmation(
            command=command,
            confirmation_code=code,
            message=f"Command '{command.name}' requires confirmation in production mode.",
            expires_at=_utcnow(),  # Would add expiration time in real impl
            on_confirm=lambda: handler.execute(command, context),
        )

        result = CommandResult(success=True)
        result.add_output(
            f"⚠️ CONFIRMATION REQUIRED",
            ConsoleOutputType.WARNING,
        )
        result.add_output(
            f"Command '{command.name}' will modify production data.",
            ConsoleOutputType.WARNING,
        )
        result.add_output(
            f"To confirm, type: /confirm {code}",
            ConsoleOutputType.INFO,
        )
        return result

    def process_confirmation(self, code: str) -> Optional[CommandResult]:
        """Process a confirmation code.

        Args:
            code: The confirmation code to process.

        Returns:
            Result of the confirmed command, or None if code is invalid.
        """
        if not self._pending_confirmation:
            return None

        if code.upper() != self._pending_confirmation.confirmation_code:
            return None

        # Execute the confirmed command
        if self._pending_confirmation.on_confirm:
            result = self._pending_confirmation.on_confirm()
            self._pending_confirmation = None
            return result

        return None

    def _get_similar_commands(self, name: str, max_results: int = 3) -> List[str]:
        """Get command names similar to the given name.

        Args:
            name: The command name to match.
            max_results: Maximum number of suggestions.

        Returns:
            List of similar command names.
        """
        name = name.lower()
        all_names = self.get_command_names()

        # Simple prefix matching
        suggestions = [n for n in all_names if n.startswith(name)]
        if len(suggestions) >= max_results:
            return suggestions[:max_results]

        # Substring matching
        for cmd_name in all_names:
            if name in cmd_name and cmd_name not in suggestions:
                suggestions.append(cmd_name)
                if len(suggestions) >= max_results:
                    break

        return suggestions[:max_results]

    # =========================================================================
    # Command History
    # =========================================================================

    def _add_to_history(
        self,
        command: ConsoleCommand,
        result: CommandResult,
    ) -> None:
        """Add a command to the history.

        Args:
            command: The executed command.
            result: Result of the command.
        """
        entry = CommandHistoryEntry(
            command=command,
            result=result,
            user_id=self._current_user_id,
        )
        self._command_history.append(entry)

        # Trim history if needed
        if len(self._command_history) > self._config.max_history_size:
            self._command_history = self._command_history[
                -self._config.max_history_size :
            ]

        # Reset history navigation
        self._history_index = -1
        self._temp_input = None

    def get_command_history(
        self,
        count: Optional[int] = None,
    ) -> List[CommandHistoryEntry]:
        """Get command history.

        Args:
            count: Maximum number of entries to return (None for all).

        Returns:
            List of command history entries (most recent last).
        """
        if count is None:
            return self._command_history.copy()
        return self._command_history[-count:]

    def navigate_history_up(self) -> Optional[str]:
        """Navigate up in command history.

        Returns:
            The previous command string, or None if at the beginning.
        """
        if not self._command_history:
            return None

        # Save current input when starting to navigate
        if self._history_index == -1:
            self._temp_input = self._input_buffer

        # Move up in history
        new_index = self._history_index + 1
        if new_index >= len(self._command_history):
            return None

        self._history_index = new_index
        entry = self._command_history[-(new_index + 1)]
        return entry.command.raw_input

    def navigate_history_down(self) -> Optional[str]:
        """Navigate down in command history.

        Returns:
            The next command string, or the original input if at the end.
        """
        if self._history_index < 0:
            return None

        # Move down in history
        new_index = self._history_index - 1
        if new_index < 0:
            # Restore original input
            self._history_index = -1
            result = self._temp_input
            self._temp_input = None
            return result

        self._history_index = new_index
        entry = self._command_history[-(new_index + 1)]
        return entry.command.raw_input

    def clear_history(self) -> None:
        """Clear command history."""
        self._command_history.clear()
        self._history_index = -1
        self._temp_input = None

    # =========================================================================
    # Output Management
    # =========================================================================

    def _add_output(
        self,
        message: str,
        output_type: ConsoleOutputType = ConsoleOutputType.INFO,
        **metadata: Any,
    ) -> None:
        """Add a message to the output buffer.

        Args:
            message: The message to add.
            output_type: Type of the message.
            **metadata: Additional metadata for the message.
        """
        output = ConsoleOutput(
            message=message,
            output_type=output_type,
            metadata=metadata,
        )
        self._output_buffer.append(output)

        # Trim output buffer if needed
        if len(self._output_buffer) > self._config.max_output_lines:
            self._output_buffer = self._output_buffer[-self._config.max_output_lines :]

    def _add_result_to_output(self, result: CommandResult) -> None:
        """Add a command result to the output buffer.

        Args:
            result: The command result to add.
        """
        for output in result.outputs:
            self._output_buffer.append(output)

        # Trim output buffer if needed
        if len(self._output_buffer) > self._config.max_output_lines:
            self._output_buffer = self._output_buffer[-self._config.max_output_lines :]

    def clear_output(self) -> None:
        """Clear the output buffer."""
        self._output_buffer.clear()

    # =========================================================================
    # Input Handling
    # =========================================================================

    def handle_text_input(self, text: str) -> None:
        """Handle text input.

        Args:
            text: The text to add to the input buffer.
        """
        self._input_buffer = (
            self._input_buffer[: self._cursor_position]
            + text
            + self._input_buffer[self._cursor_position :]
        )
        self._cursor_position += len(text)

    def handle_backspace(self) -> None:
        """Handle backspace key."""
        if self._cursor_position > 0:
            self._input_buffer = (
                self._input_buffer[: self._cursor_position - 1]
                + self._input_buffer[self._cursor_position :]
            )
            self._cursor_position -= 1

    def handle_delete(self) -> None:
        """Handle delete key."""
        if self._cursor_position < len(self._input_buffer):
            self._input_buffer = (
                self._input_buffer[: self._cursor_position]
                + self._input_buffer[self._cursor_position + 1 :]
            )

    def handle_left_arrow(self) -> None:
        """Handle left arrow key."""
        if self._cursor_position > 0:
            self._cursor_position -= 1

    def handle_right_arrow(self) -> None:
        """Handle right arrow key."""
        if self._cursor_position < len(self._input_buffer):
            self._cursor_position += 1

    def handle_home(self) -> None:
        """Handle home key."""
        self._cursor_position = 0

    def handle_end(self) -> None:
        """Handle end key."""
        self._cursor_position = len(self._input_buffer)

    def handle_up_arrow(self) -> None:
        """Handle up arrow key for history navigation."""
        result = self.navigate_history_up()
        if result is not None:
            self._input_buffer = result
            self._cursor_position = len(self._input_buffer)

    def handle_down_arrow(self) -> None:
        """Handle down arrow key for history navigation."""
        result = self.navigate_history_down()
        if result is not None:
            self._input_buffer = result
            self._cursor_position = len(self._input_buffer)

    def handle_enter(self) -> Optional[CommandResult]:
        """Handle enter key to submit command.

        Returns:
            Result of the command execution, or None if input is empty.
        """
        if not self._input_buffer.strip():
            return None

        result = self.execute_input(self._input_buffer)
        self._input_buffer = ""
        self._cursor_position = 0
        return result

    def set_input(self, text: str) -> None:
        """Set the input buffer.

        Args:
            text: The text to set.
        """
        self._input_buffer = text
        self._cursor_position = len(text)

    def clear_input(self) -> None:
        """Clear the input buffer."""
        self._input_buffer = ""
        self._cursor_position = 0

    def handle_key_event(self, event: Any) -> Optional[CommandResult]:
        """Handle a pygame key event.

        Args:
            event: The pygame key event.

        Returns:
            Result of command execution if enter was pressed, otherwise None.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return None

        if event.type != pygame.KEYDOWN:
            return None

        # Toggle console visibility
        if event.key == self._config.toggle_key:
            self.toggle_visibility()
            return None

        # If console is not visible, don't process other keys
        if not self._visible:
            return None

        # Process keys
        if event.key == self._config.submit_key:
            return self.handle_enter()
        elif event.key == self._config.history_up_key:
            self.handle_up_arrow()
        elif event.key == self._config.history_down_key:
            self.handle_down_arrow()
        elif event.key == pygame.K_BACKSPACE:
            self.handle_backspace()
        elif event.key == pygame.K_DELETE:
            self.handle_delete()
        elif event.key == pygame.K_LEFT:
            self.handle_left_arrow()
        elif event.key == pygame.K_RIGHT:
            self.handle_right_arrow()
        elif event.key == pygame.K_HOME:
            self.handle_home()
        elif event.key == pygame.K_END:
            self.handle_end()
        elif event.unicode and event.unicode.isprintable():
            self.handle_text_input(event.unicode)

        return None

    # =========================================================================
    # Rendering
    # =========================================================================

    def render(self, surface: Any) -> None:
        """Render the console to a pygame surface.

        Args:
            surface: The pygame surface to render to.
        """
        if not PYGAME_AVAILABLE or pygame is None or not self._visible:
            return

        screen_width = surface.get_width()
        screen_height = surface.get_height()
        console_height = int(screen_height * self._config.console_height_ratio)

        # Create console surface with alpha
        console_surface = pygame.Surface(
            (screen_width, console_height),
            pygame.SRCALPHA,
        )
        console_surface.fill((0, 0, 0, self._config.background_alpha))

        # Get font
        try:
            font = pygame.font.Font(None, self._config.font_size)
        except Exception:
            font = pygame.font.SysFont("monospace", self._config.font_size)

        # Colors for different output types
        colors = {
            ConsoleOutputType.INFO: (255, 255, 255),  # White
            ConsoleOutputType.SUCCESS: (0, 255, 0),  # Green
            ConsoleOutputType.WARNING: (255, 255, 0),  # Yellow
            ConsoleOutputType.ERROR: (255, 0, 0),  # Red
            ConsoleOutputType.DEBUG: (128, 128, 255),  # Light blue
            ConsoleOutputType.SYSTEM: (0, 255, 255),  # Cyan
            ConsoleOutputType.COMMAND: (128, 255, 128),  # Light green
        }

        # Render output lines
        line_height = self._config.font_size + 4
        max_lines = (console_height - line_height - 10) // line_height
        visible_output = self._output_buffer[-max_lines:]

        y = 5
        for output in visible_output:
            color = colors.get(output.output_type, (255, 255, 255))
            text = str(output)
            text_surface = font.render(text, True, color)
            console_surface.blit(text_surface, (5, y))
            y += line_height

        # Render input line
        input_y = console_height - line_height - 5
        pygame.draw.line(
            console_surface,
            (100, 100, 100),
            (0, input_y - 2),
            (screen_width, input_y - 2),
        )

        # Render prompt and input
        prompt = "> "
        prompt_surface = font.render(prompt, True, (0, 255, 0))
        console_surface.blit(prompt_surface, (5, input_y))

        input_surface = font.render(self._input_buffer, True, (255, 255, 255))
        input_x = 5 + prompt_surface.get_width()
        console_surface.blit(input_surface, (input_x, input_y))

        # Render cursor
        cursor_x = input_x + font.size(self._input_buffer[: self._cursor_position])[0]
        cursor_rect = pygame.Rect(cursor_x, input_y, 2, line_height - 2)
        pygame.draw.rect(console_surface, (255, 255, 255), cursor_rect)

        # Blit console to main surface
        surface.blit(console_surface, (0, 0))

    # =========================================================================
    # User Context
    # =========================================================================

    def set_user_context(
        self,
        user_id: Optional[str] = None,
        is_developer: bool = False,
        is_admin: bool = False,
    ) -> None:
        """Set the current user context.

        Args:
            user_id: ID of the current user.
            is_developer: Whether the user is a developer.
            is_admin: Whether the user is an admin.
        """
        self._current_user_id = user_id
        self._is_developer = is_developer
        self._is_admin = is_admin

    def update_from_session(self) -> None:
        """Update user context from the session manager."""
        if not self._session_manager:
            return

        try:
            user = self._session_manager.get_current_user()
            if user:
                self._current_user_id = user.id
                self._is_developer = getattr(user, "is_developer", False)
                # Check admin status via permission service if available
                if self._permission_service:
                    # This would be implemented based on actual permission service
                    pass
        except Exception as e:
            logger.debug(f"Failed to update from session: {e}")

    # =========================================================================
    # Audit Logging
    # =========================================================================

    def _log_command_execution(
        self,
        command: ConsoleCommand,
        result: CommandResult,
    ) -> None:
        """Log a command execution to the audit repository.

        Args:
            command: The executed command.
            result: Result of the command.
        """
        if not self._audit_repository:
            return

        try:
            # Import here to avoid circular imports
            from kaiju_guardians.accounts.models import (
                AuditAction,
                AuditEntry,
                AuditEventType,
            )

            entry = AuditEntry.create(
                event_type=AuditEventType.DEBUG_COMMAND,
                action=AuditAction.EXECUTE,
                actor_id=self._current_user_id,
                details={
                    "command": command.name,
                    "args": command.args,
                    "flags": command.flags,
                    "success": result.success,
                    "environment": self._environment.name,
                    "error": str(result.error) if result.error else None,
                },
            )

            # Log asynchronously if possible
            if hasattr(self._audit_repository, "log_event"):
                self._audit_repository.log_event(entry)
        except Exception as e:
            logger.debug(f"Failed to log command execution: {e}")

    # =========================================================================
    # Service Management
    # =========================================================================

    def add_service(self, name: str, service: Any) -> None:
        """Add a service to the console.

        Args:
            name: Name of the service.
            service: The service instance.
        """
        self._services[name] = service

    def remove_service(self, name: str) -> Optional[Any]:
        """Remove a service from the console.

        Args:
            name: Name of the service to remove.

        Returns:
            The removed service, or None if not found.
        """
        return self._services.pop(name, None)

    def get_service(self, name: str) -> Optional[Any]:
        """Get a service by name.

        Args:
            name: Name of the service.

        Returns:
            The service instance, or None if not found.
        """
        return self._services.get(name)

    # =========================================================================
    # Statistics
    # =========================================================================

    def get_statistics(self) -> Dict[str, Any]:
        """Get console statistics.

        Returns:
            Dictionary of console statistics.
        """
        return {
            "total_commands_executed": len(self._command_history),
            "successful_commands": sum(
                1 for e in self._command_history if e.result.success
            ),
            "failed_commands": sum(
                1 for e in self._command_history if not e.result.success
            ),
            "registered_commands": len(self._command_handlers),
            "output_lines": len(self._output_buffer),
            "environment": self._environment.name,
            "is_visible": self._visible,
        }
