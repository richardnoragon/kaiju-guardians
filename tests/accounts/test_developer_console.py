"""Unit tests for DeveloperConsole.

This module provides comprehensive unit tests for the DeveloperConsole,
including tests for:
- Console initialization and configuration
- Visibility control
- Command parsing
- Command registration and execution
- Command history and navigation
- Input handling
- Output management
- User context and permissions
- Built-in commands
- Error handling

Test Coverage:
    - Service initialization and configuration
    - Visibility toggle (show/hide)
    - Command parsing (/command args --flags)
    - Command registration and unregistration
    - Command execution with permission checks
    - Command history navigation (up/down)
    - Input buffer manipulation
    - Output buffer management
    - User context and roles
    - Built-in commands (help, clear, echo, etc.)
    - Edge cases and error handling
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest

from kaiju_guardians.accounts.developer.console import (
    BaseCommandHandler,
    CommandContext,
    CommandExecutionError,
    CommandHistoryEntry,
    CommandPermissionLevel,
    CommandResult,
    ConfirmationRequiredError,
    ConsoleCommand,
    ConsoleError,
    ConsoleOutput,
    ConsoleOutputType,
    DeveloperConsole,
    DeveloperConsoleConfig,
    EnvironmentMode,
    HelpCommand,
    InvalidCommandError,
    PendingConfirmation,
    PermissionDeniedError,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def config():
    """Create a default console configuration."""
    return DeveloperConsoleConfig()


@pytest.fixture
def console(config):
    """Create a DeveloperConsole instance with default configuration."""
    return DeveloperConsole(config=config)


@pytest.fixture
def console_with_services():
    """Create a DeveloperConsole with mock services."""
    mock_audit = MagicMock()
    mock_session = MagicMock()
    mock_account = MagicMock()
    mock_permission = MagicMock()

    return DeveloperConsole(
        audit_repository=mock_audit,
        session_manager=mock_session,
        account_service=mock_account,
        permission_service=mock_permission,
    )


@pytest.fixture
def developer_console():
    """Create a DeveloperConsole with developer permissions."""
    console = DeveloperConsole()
    console.set_user_context(
        user_id="dev_user_001",
        is_developer=True,
        is_admin=False,
    )
    return console


@pytest.fixture
def admin_console():
    """Create a DeveloperConsole with admin permissions."""
    console = DeveloperConsole()
    console.set_user_context(
        user_id="admin_user_001",
        is_developer=True,
        is_admin=True,
    )
    return console


class MockCommandHandler(BaseCommandHandler):
    """Mock command handler for testing."""

    def __init__(
        self,
        name: str = "test",
        description: str = "Test command",
        permission_level: CommandPermissionLevel = CommandPermissionLevel.PUBLIC,
        aliases: Optional[List[str]] = None,
        requires_confirmation: bool = False,
        is_destructive: bool = False,
    ):
        self._name = name
        self._description = description
        self._permission_level = permission_level
        self._aliases = aliases or []
        self._requires_confirmation = requires_confirmation
        self._is_destructive = is_destructive
        self.execute_called = False
        self.last_command: Optional[ConsoleCommand] = None
        self.last_context: Optional[CommandContext] = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def permission_level(self) -> CommandPermissionLevel:
        return self._permission_level

    @property
    def aliases(self) -> List[str]:
        return self._aliases

    @property
    def requires_confirmation(self) -> bool:
        return self._requires_confirmation

    @property
    def is_destructive(self) -> bool:
        return self._is_destructive

    def execute(
        self,
        command: ConsoleCommand,
        context: CommandContext,
    ) -> CommandResult:
        self.execute_called = True
        self.last_command = command
        self.last_context = context
        result = CommandResult(success=True)
        result.add_output(f"Executed {self.name} with args: {command.args}")
        return result


# =============================================================================
# Test: _utcnow Helper
# =============================================================================


class TestUtcnow:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self):
        """Test that _utcnow returns a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_returns_utc_timezone(self):
        """Test that _utcnow returns UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc

    def test_returns_current_time(self):
        """Test that _utcnow returns approximately current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


# =============================================================================
# Test: Exception Classes
# =============================================================================


class TestExceptions:
    """Tests for console exception classes."""

    def test_console_error_is_exception(self):
        """Test that ConsoleError is an Exception."""
        error = ConsoleError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"

    def test_invalid_command_error(self):
        """Test InvalidCommandError with basic message."""
        error = InvalidCommandError("foo")
        assert error.command == "foo"
        assert "Unknown command: 'foo'" in str(error)
        assert error.suggestions == []

    def test_invalid_command_error_with_suggestions(self):
        """Test InvalidCommandError with suggestions."""
        error = InvalidCommandError("hel", suggestions=["help", "hello"])
        assert error.suggestions == ["help", "hello"]
        assert "Did you mean:" in str(error)

    def test_permission_denied_error(self):
        """Test PermissionDeniedError."""
        error = PermissionDeniedError("admin", required_role="ADMIN")
        assert error.command == "admin"
        assert error.required_role == "ADMIN"
        assert "Permission denied" in str(error)

    def test_command_execution_error(self):
        """Test CommandExecutionError."""
        original = ValueError("original error")
        error = CommandExecutionError("test", "Something went wrong", original)
        assert error.command == "test"
        assert error.reason == "Something went wrong"
        assert error.original_error == original

    def test_confirmation_required_error(self):
        """Test ConfirmationRequiredError."""
        error = ConfirmationRequiredError("delete", "Are you sure?", "ABC123")
        assert error.command == "delete"
        assert error.message == "Are you sure?"
        assert error.confirmation_code == "ABC123"


# =============================================================================
# Test: Data Classes
# =============================================================================


class TestConsoleOutput:
    """Tests for ConsoleOutput dataclass."""

    def test_default_values(self):
        """Test ConsoleOutput with default values."""
        output = ConsoleOutput(message="Test message")
        assert output.message == "Test message"
        assert output.output_type == ConsoleOutputType.INFO
        assert isinstance(output.timestamp, datetime)
        assert output.metadata == {}

    def test_custom_values(self):
        """Test ConsoleOutput with custom values."""
        output = ConsoleOutput(
            message="Error occurred",
            output_type=ConsoleOutputType.ERROR,
            metadata={"code": 500},
        )
        assert output.message == "Error occurred"
        assert output.output_type == ConsoleOutputType.ERROR
        assert output.metadata == {"code": 500}

    def test_str_format_info(self):
        """Test string formatting for INFO type."""
        output = ConsoleOutput(message="Test", output_type=ConsoleOutputType.INFO)
        assert str(output) == "[INFO] Test"

    def test_str_format_error(self):
        """Test string formatting for ERROR type."""
        output = ConsoleOutput(message="Error", output_type=ConsoleOutputType.ERROR)
        assert str(output) == "[ERROR] Error"

    def test_str_format_command(self):
        """Test string formatting for COMMAND type."""
        output = ConsoleOutput(message="/help", output_type=ConsoleOutputType.COMMAND)
        assert str(output) == "> /help"


class TestConsoleCommand:
    """Tests for ConsoleCommand dataclass."""

    def test_default_values(self):
        """Test ConsoleCommand with default values."""
        cmd = ConsoleCommand(name="test")
        assert cmd.name == "test"
        assert cmd.args == []
        assert cmd.raw_input == ""
        assert cmd.flags == {}
        assert isinstance(cmd.timestamp, datetime)

    def test_with_args_and_flags(self):
        """Test ConsoleCommand with args and flags."""
        cmd = ConsoleCommand(
            name="setlevel",
            args=["player1", "5"],
            flags={"force": True, "reason": "testing"},
        )
        assert cmd.name == "setlevel"
        assert cmd.args == ["player1", "5"]
        assert cmd.flags["force"] is True
        assert cmd.flags["reason"] == "testing"

    def test_full_command_property(self):
        """Test full_command property."""
        cmd = ConsoleCommand(
            name="test",
            args=["arg1", "arg2"],
            flags={"verbose": True, "output": "file.txt"},
        )
        full = cmd.full_command
        assert full.startswith("/test")
        assert "arg1" in full
        assert "arg2" in full
        assert "--verbose" in full
        assert "--output=file.txt" in full


class TestCommandResult:
    """Tests for CommandResult dataclass."""

    def test_default_values(self):
        """Test CommandResult with default values."""
        result = CommandResult(success=True)
        assert result.success is True
        assert result.outputs == []
        assert result.data is None
        assert result.error is None
        assert result.execution_time_ms == 0.0

    def test_add_output(self):
        """Test adding output to result."""
        result = CommandResult(success=True)
        result.add_output("Test message", ConsoleOutputType.INFO, key="value")

        assert len(result.outputs) == 1
        assert result.outputs[0].message == "Test message"
        assert result.outputs[0].output_type == ConsoleOutputType.INFO
        assert result.outputs[0].metadata == {"key": "value"}


class TestDeveloperConsoleConfig:
    """Tests for DeveloperConsoleConfig dataclass."""

    def test_default_values(self):
        """Test DeveloperConsoleConfig default values."""
        config = DeveloperConsoleConfig()
        assert config.max_history_size == 100
        assert config.max_output_lines == 50
        assert config.default_environment == EnvironmentMode.SANDBOX
        assert config.require_confirmation_for_production is True
        assert config.enable_auto_complete is True
        assert config.font_size == 16
        assert config.background_alpha == 200

    def test_custom_values(self):
        """Test DeveloperConsoleConfig with custom values."""
        config = DeveloperConsoleConfig(
            max_history_size=50,
            font_size=18,
            background_alpha=180,
        )
        assert config.max_history_size == 50
        assert config.font_size == 18
        assert config.background_alpha == 180


# =============================================================================
# Test: Console Initialization
# =============================================================================


class TestConsoleInitialization:
    """Tests for DeveloperConsole initialization."""

    def test_default_initialization(self):
        """Test console initialization with defaults."""
        console = DeveloperConsole()
        assert console.is_visible is False
        assert console.input_text == ""
        assert console.cursor_position == 0
        assert console.environment == EnvironmentMode.SANDBOX
        assert len(console.output_lines) > 0  # Welcome message

    def test_initialization_with_config(self, config):
        """Test console initialization with custom config."""
        config.max_history_size = 50
        console = DeveloperConsole(config=config)
        assert console.config.max_history_size == 50

    def test_initialization_with_services(self, console_with_services):
        """Test console initialization with services."""
        assert console_with_services.get_service("audit_repository") is not None
        assert console_with_services.get_service("session_manager") is not None
        assert console_with_services.get_service("account_service") is not None
        assert console_with_services.get_service("permission_service") is not None

    def test_builtin_commands_registered(self, console):
        """Test that built-in commands are registered."""
        assert console.get_command_handler("help") is not None
        assert console.get_command_handler("clear") is not None
        assert console.get_command_handler("history") is not None
        assert console.get_command_handler("echo") is not None
        assert console.get_command_handler("env") is not None
        assert console.get_command_handler("version") is not None
        assert console.get_command_handler("confirm") is not None


# =============================================================================
# Test: Visibility Control
# =============================================================================


class TestVisibilityControl:
    """Tests for console visibility control."""

    def test_initial_visibility(self, console):
        """Test initial visibility state."""
        assert console.is_visible is False

    def test_toggle_visibility(self, console):
        """Test toggling visibility."""
        assert console.toggle_visibility() is True
        assert console.is_visible is True
        assert console.toggle_visibility() is False
        assert console.is_visible is False

    def test_show(self, console):
        """Test show method."""
        console.show()
        assert console.is_visible is True
        console.show()  # Should remain visible
        assert console.is_visible is True

    def test_hide(self, console):
        """Test hide method."""
        console.show()
        console.hide()
        assert console.is_visible is False
        console.hide()  # Should remain hidden
        assert console.is_visible is False


# =============================================================================
# Test: Command Parsing
# =============================================================================


class TestCommandParsing:
    """Tests for command parsing."""

    def test_parse_simple_command(self, console):
        """Test parsing a simple command."""
        cmd = console.parse_command("/help")
        assert cmd is not None
        assert cmd.name == "help"
        assert cmd.args == []
        assert cmd.flags == {}

    def test_parse_command_with_args(self, console):
        """Test parsing a command with arguments."""
        cmd = console.parse_command("/setlevel player1 5")
        assert cmd is not None
        assert cmd.name == "setlevel"
        assert cmd.args == ["player1", "5"]

    def test_parse_command_with_flags(self, console):
        """Test parsing a command with flags."""
        cmd = console.parse_command("/delete --force --reason=testing")
        assert cmd is not None
        assert cmd.name == "delete"
        assert cmd.flags["force"] is True
        assert cmd.flags["reason"] == "testing"

    def test_parse_command_with_args_and_flags(self, console):
        """Test parsing a command with both args and flags."""
        cmd = console.parse_command("/setlevel player1 5 --force")
        assert cmd is not None
        assert cmd.name == "setlevel"
        assert cmd.args == ["player1", "5"]
        assert cmd.flags["force"] is True

    def test_parse_command_case_insensitive(self, console):
        """Test that command names are case-insensitive."""
        cmd = console.parse_command("/HELP")
        assert cmd is not None
        assert cmd.name == "help"

    def test_parse_invalid_format(self, console):
        """Test parsing invalid command format."""
        cmd = console.parse_command("help")  # Missing slash
        assert cmd is None

    def test_parse_empty_input(self, console):
        """Test parsing empty input."""
        cmd = console.parse_command("")
        assert cmd is None

    def test_parse_whitespace_input(self, console):
        """Test parsing whitespace-only input."""
        cmd = console.parse_command("   ")
        assert cmd is None

    def test_parse_quoted_args(self, console):
        """Test parsing arguments with quotes."""
        cmd = console.parse_command('/echo "hello world"')
        assert cmd is not None
        assert "hello world" in cmd.args


# =============================================================================
# Test: Command Registration
# =============================================================================


class TestCommandRegistration:
    """Tests for command registration."""

    def test_register_command(self, console):
        """Test registering a new command."""
        handler = MockCommandHandler(name="custom", description="Custom command")
        console.register_command(handler)
        assert console.get_command_handler("custom") is handler

    def test_register_command_with_alias(self, console):
        """Test registering a command with aliases."""
        handler = MockCommandHandler(
            name="test",
            description="Test command",
            aliases=["t", "tst"],
        )
        console.register_command(handler)
        assert console.get_command_handler("test") is handler
        assert console.get_command_handler("t") is handler
        assert console.get_command_handler("tst") is handler

    def test_unregister_command(self, console):
        """Test unregistering a command."""
        handler = MockCommandHandler(name="temp")
        console.register_command(handler)
        assert console.unregister_command("temp") is True
        assert console.get_command_handler("temp") is None

    def test_unregister_nonexistent_command(self, console):
        """Test unregistering a command that doesn't exist."""
        assert console.unregister_command("nonexistent") is False

    def test_get_all_command_handlers(self, console):
        """Test getting all registered command handlers."""
        handlers = console.get_all_command_handlers()
        assert len(handlers) >= 7  # Built-in commands
        names = [h.name for h in handlers]
        assert "help" in names
        assert "clear" in names

    def test_get_command_names(self, console):
        """Test getting all command names including aliases."""
        handler = MockCommandHandler(name="test", aliases=["t"])
        console.register_command(handler)
        names = console.get_command_names()
        assert "test" in names
        assert "t" in names
        assert "help" in names


# =============================================================================
# Test: Command Execution
# =============================================================================


class TestCommandExecution:
    """Tests for command execution."""

    def test_execute_valid_command(self, console):
        """Test executing a valid command."""
        result = console.execute_input("/help")
        assert result.success is True
        assert len(result.outputs) > 0

    def test_execute_unknown_command(self, console):
        """Test executing an unknown command."""
        result = console.execute_input("/unknowncommand")
        assert result.success is False
        assert any(o.output_type == ConsoleOutputType.ERROR for o in result.outputs)

    def test_execute_command_with_handler(self, console):
        """Test that custom handler is called."""
        handler = MockCommandHandler(name="custom")
        console.register_command(handler)
        result = console.execute_input("/custom arg1 arg2")
        assert handler.execute_called is True
        assert handler.last_command.name == "custom"
        assert handler.last_command.args == ["arg1", "arg2"]

    def test_execute_invalid_format(self, console):
        """Test executing invalid command format."""
        result = console.execute_input("not a command")
        assert result.success is False
        assert any("Invalid command format" in o.message for o in result.outputs)

    def test_execute_empty_input(self, console):
        """Test executing empty input."""
        result = console.execute_input("")
        assert result is not None

    def test_execution_time_tracked(self, console):
        """Test that execution time is tracked."""
        result = console.execute_input("/help")
        assert result.execution_time_ms > 0


class TestPermissionChecks:
    """Tests for permission checking during command execution."""

    def test_public_command_no_permissions(self, console):
        """Test public command can be executed without permissions."""
        result = console.execute_input("/help")
        assert result.success is True

    def test_developer_command_without_permission(self, console):
        """Test developer command denied without permission."""
        handler = MockCommandHandler(
            name="devonly",
            permission_level=CommandPermissionLevel.DEVELOPER,
        )
        console.register_command(handler)
        # No user context set
        result = console.execute_input("/devonly")
        assert result.success is False
        assert handler.execute_called is False

    def test_developer_command_with_permission(self, developer_console):
        """Test developer command allowed with developer permission."""
        handler = MockCommandHandler(
            name="devonly",
            permission_level=CommandPermissionLevel.DEVELOPER,
        )
        developer_console.register_command(handler)
        result = developer_console.execute_input("/devonly")
        assert result.success is True
        assert handler.execute_called is True

    def test_admin_command_with_developer(self, developer_console):
        """Test admin command denied for developer."""
        handler = MockCommandHandler(
            name="adminonly",
            permission_level=CommandPermissionLevel.ADMIN,
        )
        developer_console.register_command(handler)
        result = developer_console.execute_input("/adminonly")
        assert result.success is False
        assert handler.execute_called is False

    def test_admin_command_with_admin(self, admin_console):
        """Test admin command allowed for admin."""
        handler = MockCommandHandler(
            name="adminonly",
            permission_level=CommandPermissionLevel.ADMIN,
        )
        admin_console.register_command(handler)
        result = admin_console.execute_input("/adminonly")
        assert result.success is True
        assert handler.execute_called is True


# =============================================================================
# Test: Command History
# =============================================================================


class TestCommandHistory:
    """Tests for command history."""

    def test_command_added_to_history(self, console):
        """Test that executed commands are added to history."""
        console.execute_input("/help")
        history = console.get_command_history()
        assert len(history) == 1
        assert history[0].command.name == "help"

    def test_history_limit(self, console):
        """Test that history respects size limit."""
        console._config.max_history_size = 5
        for i in range(10):
            console.execute_input(f"/echo test{i}")
        history = console.get_command_history()
        assert len(history) == 5

    def test_get_history_with_count(self, console):
        """Test getting limited history."""
        for i in range(10):
            console.execute_input(f"/echo test{i}")
        history = console.get_command_history(3)
        assert len(history) == 3

    def test_clear_history(self, console):
        """Test clearing history."""
        console.execute_input("/help")
        console.execute_input("/echo test")
        console.clear_history()
        assert len(console.get_command_history()) == 0


class TestHistoryNavigation:
    """Tests for history navigation."""

    def test_navigate_up_empty_history(self, console):
        """Test navigating up with empty history."""
        result = console.navigate_history_up()
        assert result is None

    def test_navigate_up_single_entry(self, console):
        """Test navigating up with single entry."""
        console.execute_input("/help")
        result = console.navigate_history_up()
        assert result == "/help"

    def test_navigate_up_multiple_entries(self, console):
        """Test navigating up through multiple entries."""
        console.execute_input("/help")
        console.execute_input("/echo test")
        console.execute_input("/version")

        # Most recent first
        assert console.navigate_history_up() == "/version"
        assert console.navigate_history_up() == "/echo test"
        assert console.navigate_history_up() == "/help"
        assert console.navigate_history_up() is None  # At the beginning

    def test_navigate_down(self, console):
        """Test navigating down in history."""
        console.execute_input("/help")
        console.execute_input("/echo test")

        # Go up
        console.navigate_history_up()
        console.navigate_history_up()

        # Go down
        assert console.navigate_history_down() == "/echo test"

    def test_navigate_down_restores_input(self, console):
        """Test that navigating down restores original input."""
        console.execute_input("/help")
        console.set_input("partial")
        console.navigate_history_up()
        result = console.navigate_history_down()
        assert result == "partial"


# =============================================================================
# Test: Input Handling
# =============================================================================


class TestInputHandling:
    """Tests for input handling."""

    def test_handle_text_input(self, console):
        """Test handling text input."""
        console.handle_text_input("h")
        console.handle_text_input("e")
        console.handle_text_input("l")
        console.handle_text_input("p")
        assert console.input_text == "help"
        assert console.cursor_position == 4

    def test_handle_backspace(self, console):
        """Test handling backspace."""
        console.set_input("hello")
        console.handle_backspace()
        assert console.input_text == "hell"
        assert console.cursor_position == 4

    def test_handle_backspace_empty(self, console):
        """Test backspace on empty input."""
        console.handle_backspace()
        assert console.input_text == ""
        assert console.cursor_position == 0

    def test_handle_delete(self, console):
        """Test handling delete."""
        console.set_input("hello")
        console._cursor_position = 2  # After "he"
        console.handle_delete()
        assert console.input_text == "helo"

    def test_handle_left_arrow(self, console):
        """Test handling left arrow."""
        console.set_input("hello")
        console.handle_left_arrow()
        assert console.cursor_position == 4

    def test_handle_right_arrow(self, console):
        """Test handling right arrow."""
        console.set_input("hello")
        console._cursor_position = 2
        console.handle_right_arrow()
        assert console.cursor_position == 3

    def test_handle_home(self, console):
        """Test handling home key."""
        console.set_input("hello")
        console.handle_home()
        assert console.cursor_position == 0

    def test_handle_end(self, console):
        """Test handling end key."""
        console.set_input("hello")
        console._cursor_position = 0
        console.handle_end()
        assert console.cursor_position == 5

    def test_handle_enter(self, console):
        """Test handling enter key."""
        console.set_input("/help")
        result = console.handle_enter()
        assert result is not None
        assert result.success is True
        assert console.input_text == ""
        assert console.cursor_position == 0

    def test_handle_enter_empty(self, console):
        """Test enter on empty input."""
        result = console.handle_enter()
        assert result is None

    def test_set_input(self, console):
        """Test setting input directly."""
        console.set_input("test input")
        assert console.input_text == "test input"
        assert console.cursor_position == 10

    def test_clear_input(self, console):
        """Test clearing input."""
        console.set_input("test")
        console.clear_input()
        assert console.input_text == ""
        assert console.cursor_position == 0


# =============================================================================
# Test: Output Management
# =============================================================================


class TestOutputManagement:
    """Tests for output management."""

    def test_output_added_on_command(self, console):
        """Test that output is added when commands execute."""
        initial_count = len(console.output_lines)
        console.execute_input("/help")
        assert len(console.output_lines) > initial_count

    def test_output_limit(self, console):
        """Test that output respects size limit."""
        console._config.max_output_lines = 10
        for i in range(20):
            console.execute_input(f"/echo test{i}")
        assert len(console.output_lines) <= 10

    def test_clear_output(self, console):
        """Test clearing output."""
        console.execute_input("/help")
        console.clear_output()
        assert len(console.output_lines) == 0


# =============================================================================
# Test: Built-in Commands
# =============================================================================


class TestHelpCommand:
    """Tests for the /help command."""

    def test_help_lists_commands(self, console):
        """Test that /help lists available commands."""
        result = console.execute_input("/help")
        assert result.success is True
        # Should mention some commands
        output_text = " ".join(o.message for o in result.outputs)
        assert "help" in output_text.lower()
        assert "clear" in output_text.lower()

    def test_help_for_specific_command(self, console):
        """Test /help for a specific command."""
        result = console.execute_input("/help clear")
        assert result.success is True
        output_text = " ".join(o.message for o in result.outputs)
        assert "clear" in output_text.lower()

    def test_help_for_unknown_command(self, console):
        """Test /help for unknown command."""
        result = console.execute_input("/help unknowncommand")
        assert result.success is False


class TestClearCommand:
    """Tests for the /clear command."""

    def test_clear_clears_output(self, console):
        """Test that /clear clears the output."""
        console.execute_input("/help")  # Generate some output
        console.execute_input("/clear")
        # Output should only contain the clear message
        assert len(console.output_lines) <= 3  # Command echo + result

    def test_clear_alias_cls(self, console):
        """Test that /cls works as alias for /clear."""
        console.execute_input("/help")
        result = console.execute_input("/cls")
        assert result.success is True


class TestHistoryCommandClass:
    """Tests for the /history command."""

    def test_history_shows_entries(self, console):
        """Test that /history shows command entries."""
        console.execute_input("/help")
        console.execute_input("/echo test")
        result = console.execute_input("/history")
        assert result.success is True
        output_text = " ".join(o.message for o in result.outputs)
        assert "help" in output_text.lower()

    def test_history_with_count(self, console):
        """Test /history with count parameter."""
        for i in range(10):
            console.execute_input(f"/echo test{i}")
        result = console.execute_input("/history 3")
        assert result.success is True

    def test_history_invalid_count(self, console):
        """Test /history with invalid count."""
        result = console.execute_input("/history abc")
        assert result.success is False


class TestEchoCommand:
    """Tests for the /echo command."""

    def test_echo_message(self, console):
        """Test that /echo outputs the message."""
        result = console.execute_input("/echo Hello World")
        assert result.success is True
        output_text = " ".join(o.message for o in result.outputs)
        assert "Hello World" in output_text

    def test_echo_empty(self, console):
        """Test /echo with no arguments."""
        result = console.execute_input("/echo")
        assert result.success is True


class TestEnvironmentCommand:
    """Tests for the /env command."""

    def test_env_shows_current(self, developer_console):
        """Test that /env shows current environment."""
        result = developer_console.execute_input("/env")
        assert result.success is True
        output_text = " ".join(o.message for o in result.outputs)
        assert "sandbox" in output_text.lower()

    def test_env_switch_to_production(self, developer_console):
        """Test switching to production environment."""
        developer_console.execute_input("/env production")
        assert developer_console.environment == EnvironmentMode.PRODUCTION

    def test_env_switch_to_sandbox(self, developer_console):
        """Test switching to sandbox environment."""
        developer_console._environment = EnvironmentMode.PRODUCTION
        developer_console.execute_input("/env sandbox")
        assert developer_console.environment == EnvironmentMode.SANDBOX

    def test_env_invalid_mode(self, developer_console):
        """Test /env with invalid mode."""
        result = developer_console.execute_input("/env invalid")
        assert result.success is False


class TestVersionCommand:
    """Tests for the /version command."""

    def test_version_shows_info(self, console):
        """Test that /version shows version info."""
        result = console.execute_input("/version")
        assert result.success is True
        output_text = " ".join(o.message for o in result.outputs)
        assert "Developer Console" in output_text
        assert "Version" in output_text


# =============================================================================
# Test: User Context
# =============================================================================


class TestUserContext:
    """Tests for user context management."""

    def test_set_user_context(self, console):
        """Test setting user context."""
        console.set_user_context(
            user_id="user123",
            is_developer=True,
            is_admin=False,
        )
        assert console._current_user_id == "user123"
        assert console._is_developer is True
        assert console._is_admin is False

    def test_user_context_affects_permissions(self, console):
        """Test that user context affects permissions."""
        handler = MockCommandHandler(
            name="devonly",
            permission_level=CommandPermissionLevel.DEVELOPER,
        )
        console.register_command(handler)

        # Without developer permission
        result1 = console.execute_input("/devonly")
        assert result1.success is False

        # With developer permission
        console.set_user_context(user_id="dev", is_developer=True)
        result2 = console.execute_input("/devonly")
        assert result2.success is True


class TestCommandContext:
    """Tests for CommandContext."""

    def test_has_permission_public(self):
        """Test permission check for PUBLIC level."""
        context = CommandContext(
            console=MagicMock(),
            is_developer=False,
            is_admin=False,
        )
        assert context.has_permission(CommandPermissionLevel.PUBLIC) is True

    def test_has_permission_developer(self):
        """Test permission check for DEVELOPER level."""
        context = CommandContext(
            console=MagicMock(),
            is_developer=True,
            is_admin=False,
        )
        assert context.has_permission(CommandPermissionLevel.DEVELOPER) is True

    def test_has_permission_admin(self):
        """Test permission check for ADMIN level."""
        context = CommandContext(
            console=MagicMock(),
            is_developer=True,
            is_admin=True,
        )
        assert context.has_permission(CommandPermissionLevel.ADMIN) is True

    def test_has_permission_system(self):
        """Test that SYSTEM level is never granted."""
        context = CommandContext(
            console=MagicMock(),
            is_developer=True,
            is_admin=True,
        )
        assert context.has_permission(CommandPermissionLevel.SYSTEM) is False

    def test_get_service(self):
        """Test getting a service from context."""
        mock_service = MagicMock()
        context = CommandContext(
            console=MagicMock(),
            services={"test_service": mock_service},
        )
        assert context.get_service("test_service") is mock_service
        assert context.get_service("nonexistent") is None


# =============================================================================
# Test: Service Management
# =============================================================================


class TestServiceManagement:
    """Tests for service management."""

    def test_add_service(self, console):
        """Test adding a service."""
        service = MagicMock()
        console.add_service("my_service", service)
        assert console.get_service("my_service") is service

    def test_remove_service(self, console):
        """Test removing a service."""
        service = MagicMock()
        console.add_service("my_service", service)
        removed = console.remove_service("my_service")
        assert removed is service
        assert console.get_service("my_service") is None

    def test_remove_nonexistent_service(self, console):
        """Test removing a service that doesn't exist."""
        result = console.remove_service("nonexistent")
        assert result is None


# =============================================================================
# Test: Statistics
# =============================================================================


class TestStatistics:
    """Tests for console statistics."""

    def test_get_statistics(self, console):
        """Test getting console statistics."""
        console.execute_input("/help")
        console.execute_input("/unknowncommand")  # Will fail

        stats = console.get_statistics()
        assert stats["total_commands_executed"] == 2
        assert stats["successful_commands"] == 1
        assert stats["failed_commands"] == 1
        assert stats["registered_commands"] >= 7
        assert stats["environment"] == "SANDBOX"
        assert stats["is_visible"] is False


# =============================================================================
# Test: Command Handler Base Class
# =============================================================================


class TestBaseCommandHandler:
    """Tests for BaseCommandHandler."""

    def test_validate_args_success(self):
        """Test args validation success."""
        handler = MockCommandHandler()
        cmd = ConsoleCommand(name="test", args=["arg1", "arg2"])
        result = handler.validate_args(cmd, min_args=1, max_args=3)
        assert result is None  # No error

    def test_validate_args_too_few(self):
        """Test args validation with too few args."""
        handler = MockCommandHandler()
        cmd = ConsoleCommand(name="test", args=[])
        result = handler.validate_args(cmd, min_args=1)
        assert "Too few arguments" in result

    def test_validate_args_too_many(self):
        """Test args validation with too many args."""
        handler = MockCommandHandler()
        cmd = ConsoleCommand(name="test", args=["a", "b", "c"])
        result = handler.validate_args(cmd, max_args=2)
        assert "Too many arguments" in result

    def test_get_help(self):
        """Test getting help text."""
        handler = MockCommandHandler(
            name="mytest",
            description="My test command",
            aliases=["mt"],
        )
        help_text = handler.get_help()
        assert "mytest" in help_text
        assert "My test command" in help_text
        assert "mt" in help_text


# =============================================================================
# Test: Confirmation Flow
# =============================================================================


class TestConfirmationFlow:
    """Tests for command confirmation flow."""

    def test_confirmation_required_in_production(self, developer_console):
        """Test that confirmation is required in production mode."""
        handler = MockCommandHandler(
            name="dangerous",
            permission_level=CommandPermissionLevel.DEVELOPER,
            requires_confirmation=True,
        )
        developer_console.register_command(handler)
        developer_console._environment = EnvironmentMode.PRODUCTION

        result = developer_console.execute_input("/dangerous")
        # Should request confirmation, not execute
        assert handler.execute_called is False
        output_text = " ".join(o.message for o in result.outputs)
        assert "confirm" in output_text.lower()

    def test_confirmation_not_required_in_sandbox(self, developer_console):
        """Test that confirmation is not required in sandbox mode."""
        handler = MockCommandHandler(
            name="dangerous",
            permission_level=CommandPermissionLevel.DEVELOPER,
            requires_confirmation=True,
        )
        developer_console.register_command(handler)
        developer_console._environment = EnvironmentMode.SANDBOX

        result = developer_console.execute_input("/dangerous")
        # Should execute without confirmation
        assert handler.execute_called is True

    def test_process_invalid_confirmation(self, console):
        """Test processing invalid confirmation code."""
        result = console.process_confirmation("INVALID")
        assert result is None


# =============================================================================
# Test: Error Handling
# =============================================================================


class TestErrorHandling:
    """Tests for error handling."""

    def test_command_execution_error_caught(self, console):
        """Test that command execution errors are caught."""

        class FailingHandler(BaseCommandHandler):
            @property
            def name(self) -> str:
                return "fail"

            @property
            def description(self) -> str:
                return "Always fails"

            def execute(self, command, context):
                raise RuntimeError("Intentional failure")

        console.register_command(FailingHandler())
        result = console.execute_input("/fail")
        assert result.success is False
        assert any(o.output_type == ConsoleOutputType.ERROR for o in result.outputs)

    def test_similar_command_suggestions(self, console):
        """Test that similar commands are suggested for typos."""
        result = console.execute_input("/hel")  # Typo of /help
        output_text = " ".join(o.message for o in result.outputs)
        # Should suggest "help"
        assert "help" in output_text.lower()


# =============================================================================
# Test: Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases."""

    def test_command_with_special_characters(self, console):
        """Test command with special characters in args."""
        result = console.execute_input("/echo test@#$%")
        assert result.success is True

    def test_very_long_input(self, console):
        """Test handling very long input."""
        long_text = "x" * 1000
        console.set_input(long_text)
        assert len(console.input_text) == 1000

    def test_rapid_history_navigation(self, console):
        """Test rapid up/down history navigation."""
        console.execute_input("/help")
        console.execute_input("/echo test")

        # Rapidly navigate
        console.navigate_history_up()
        console.navigate_history_down()
        console.navigate_history_up()
        console.navigate_history_up()
        console.navigate_history_down()
        console.navigate_history_down()

        # Should not crash and history index should be valid
        assert console._history_index >= -1

    def test_concurrent_pending_confirmations(self, developer_console):
        """Test that only one pending confirmation exists."""
        handler = MockCommandHandler(
            name="dangerous",
            permission_level=CommandPermissionLevel.DEVELOPER,
            requires_confirmation=True,
        )
        developer_console.register_command(handler)
        developer_console._environment = EnvironmentMode.PRODUCTION

        # First command
        developer_console.execute_input("/dangerous arg1")
        first_code = developer_console._pending_confirmation.confirmation_code

        # Second command (should replace first)
        developer_console.execute_input("/dangerous arg2")
        second_code = developer_console._pending_confirmation.confirmation_code

        # Should only have one pending confirmation
        assert first_code != second_code


# =============================================================================
# Test: Integration Scenarios
# =============================================================================


class TestIntegrationScenarios:
    """Tests for integration scenarios."""

    def test_typical_developer_workflow(self, developer_console):
        """Test a typical developer workflow."""
        # Show console
        developer_console.show()
        assert developer_console.is_visible is True

        # Execute some commands
        result1 = developer_console.execute_input("/version")
        assert result1.success is True

        result2 = developer_console.execute_input("/env")
        assert result2.success is True

        # Check history
        result3 = developer_console.execute_input("/history")
        assert result3.success is True

        # Clear console
        result4 = developer_console.execute_input("/clear")
        assert result4.success is True

        # Hide console
        developer_console.hide()
        assert developer_console.is_visible is False

    def test_use_case_debug_session(self, admin_console):
        """Test a debug session use case."""
        # Register a mock command for debugging
        debug_handler = MockCommandHandler(
            name="debug_info",
            description="Show debug information",
            permission_level=CommandPermissionLevel.ADMIN,
        )
        admin_console.register_command(debug_handler)

        # Execute debug commands
        admin_console.execute_input("/debug_info")
        assert debug_handler.execute_called is True

        # Verify statistics
        stats = admin_console.get_statistics()
        assert stats["successful_commands"] >= 1
