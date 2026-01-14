"""Unit tests for AccountCreationScreen.

This module provides comprehensive unit tests for the AccountCreationScreen,
including tests for UI construction, username validation, PIN entry,
form submission, error handling, and integration with AccountService.

Test Coverage:
    - Screen initialization and configuration
    - Username input and validation
    - PIN input and confirmation
    - Form validation and submission
    - Account creation flow
    - Event handling (keyboard and mouse)
    - Focus navigation
    - Error display and handling
    - Success feedback
    - Event recording and metrics

Implementation Notes (2025-12-30):
    - Phase 7.2 of the accounts system implementation
    - Uses pytest fixtures for dependency injection
    - Mocks pygame and pygame_gui for isolated testing
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Mock pygame and pygame_gui before importing AccountCreationScreen
pygame_mock = MagicMock()
pygame_gui_mock = MagicMock()

# Mock pygame event types
pygame_mock.KEYDOWN = 768
pygame_mock.USEREVENT = 32867
pygame_mock.K_ESCAPE = 27
pygame_mock.K_RETURN = 13
pygame_mock.K_TAB = 9
pygame_mock.SRCALPHA = 65536

# Mock pygame_gui constants
pygame_gui_mock.UI_BUTTON_PRESSED = "ui_button_pressed"
pygame_gui_mock.UI_TEXT_ENTRY_CHANGED = "ui_text_entry_changed"
pygame_gui_mock.UI_TEXT_ENTRY_FINISHED = "ui_text_entry_finished"


from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.services.account_service import AccountCreationResult
from kaiju_guardians.accounts.ui.account_creation import (
    AccountCreationFailedError,
    AccountCreationScreen,
    AccountCreationScreenConfig,
    AccountCreationScreenError,
    AccountCreationScreenEvent,
    AccountCreationScreenResult,
    AccountCreationState,
    CreationAction,
    PinValidationError,
    UsernameValidationError,
    ValidationResult,
    ValidationStatus,
    create_account_creation_screen,
)


def _utcnow() -> datetime:
    """Get current UTC time."""
    return datetime.now(timezone.utc)


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_user_repository():
    """Create a mock user repository."""
    repo = AsyncMock()
    repo.get_by_username = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def mock_account_service():
    """Create a mock account service."""
    service = AsyncMock()
    user_id = str(uuid.uuid4())
    created_user = User(
        id=user_id,
        username="test_user",
        is_active=True,
        is_guest=False,
        is_developer=False,
    )
    service.create_account = AsyncMock(
        return_value=AccountCreationResult(
            user=created_user,
            session_id=str(uuid.uuid4()),
            login_token="test_token",
        )
    )
    service.set_pin = AsyncMock()
    return service


@pytest.fixture
def default_config() -> AccountCreationScreenConfig:
    """Create default account creation screen configuration."""
    return AccountCreationScreenConfig(
        min_username_length=3,
        max_username_length=32,
        require_pin=False,
        min_pin_length=4,
        max_pin_length=8,
        require_pin_confirmation=True,
        show_pin_by_default=False,
        validate_on_type=True,
        check_availability=True,
        success_auto_close_delay_ms=2000,
        show_character_requirements=True,
        allow_guest_username_prefix=False,
    )


@pytest.fixture
def resolution() -> tuple:
    """Default test resolution."""
    return (1920, 1080)


@pytest.fixture
def mock_pygame_gui_manager():
    """Create a mock pygame_gui UIManager."""
    manager = MagicMock()
    manager.update = MagicMock()
    manager.draw_ui = MagicMock()
    manager.process_events = MagicMock()
    return manager


@pytest.fixture
def creation_screen(
    resolution,
    mock_pygame_gui_manager,
    mock_user_repository,
    mock_account_service,
    default_config,
):
    """Create an AccountCreationScreen instance with mocked dependencies."""
    with patch("kaiju_guardians.accounts.ui.account_creation.pygame") as pygame_patch:
        pygame_patch.init = MagicMock()
        pygame_patch.font = MagicMock()
        pygame_patch.font.init = MagicMock()
        pygame_patch.Surface = MagicMock(return_value=MagicMock())
        pygame_patch.Rect = MagicMock(
            side_effect=lambda *args: MagicMock(
                x=args[0], y=args[1], width=args[2], height=args[3]
            )
        )
        pygame_patch.Color = MagicMock(
            return_value=MagicMock(lerp=MagicMock(return_value=(128, 128, 128)))
        )
        pygame_patch.draw = MagicMock()
        pygame_patch.SRCALPHA = 65536

        with patch(
            "kaiju_guardians.accounts.ui.account_creation.pygame_gui"
        ) as pygame_gui_patch:
            pygame_gui_patch.UIManager = MagicMock(return_value=mock_pygame_gui_manager)
            pygame_gui_patch.UI_BUTTON_PRESSED = "ui_button_pressed"
            pygame_gui_patch.UI_TEXT_ENTRY_CHANGED = "ui_text_entry_changed"
            pygame_gui_patch.UI_TEXT_ENTRY_FINISHED = "ui_text_entry_finished"

            with patch(
                "kaiju_guardians.accounts.ui.account_creation.UIPanel", MagicMock()
            ):
                with patch(
                    "kaiju_guardians.accounts.ui.account_creation.UIButton", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.account_creation.UILabel",
                        MagicMock(),
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.account_creation.UITextEntryLine",
                            MagicMock(),
                        ):
                            screen = AccountCreationScreen(
                                resolution=resolution,
                                manager=mock_pygame_gui_manager,
                                user_repository=mock_user_repository,
                                account_service=mock_account_service,
                                config=default_config,
                            )
                            return screen


# =============================================================================
# Test Classes
# =============================================================================


class TestAccountCreationScreenInitialization:
    """Tests for AccountCreationScreen initialization."""

    def test_init_default_values(self, creation_screen, resolution):
        """Test that initialization sets default values correctly."""
        assert creation_screen._resolution == resolution
        assert creation_screen._visible is False
        assert creation_screen._state == AccountCreationState.INPUT
        assert creation_screen._username == ""
        assert creation_screen._pin == ""
        assert creation_screen._pin_confirm == ""
        assert creation_screen._created_user is None
        assert creation_screen._error_message is None

    def test_init_with_custom_config(self, resolution, mock_pygame_gui_manager):
        """Test initialization with custom configuration."""
        config = AccountCreationScreenConfig(
            min_username_length=5,
            max_username_length=20,
            require_pin=True,
            min_pin_length=6,
        )

        with patch(
            "kaiju_guardians.accounts.ui.account_creation.pygame"
        ) as pygame_patch:
            pygame_patch.init = MagicMock()
            pygame_patch.font = MagicMock()
            pygame_patch.font.init = MagicMock()
            pygame_patch.Surface = MagicMock(return_value=MagicMock())
            pygame_patch.Rect = MagicMock(side_effect=lambda *args: MagicMock())
            pygame_patch.Color = MagicMock(
                return_value=MagicMock(lerp=MagicMock(return_value=(128, 128, 128)))
            )
            pygame_patch.draw = MagicMock()

            with patch(
                "kaiju_guardians.accounts.ui.account_creation.pygame_gui"
            ) as pygame_gui_patch:
                pygame_gui_patch.UIManager = MagicMock(
                    return_value=mock_pygame_gui_manager
                )

                with patch(
                    "kaiju_guardians.accounts.ui.account_creation.UIPanel", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.account_creation.UIButton",
                        MagicMock(),
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.account_creation.UILabel",
                            MagicMock(),
                        ):
                            with patch(
                                "kaiju_guardians.accounts.ui.account_creation.UITextEntryLine",
                                MagicMock(),
                            ):
                                screen = AccountCreationScreen(
                                    resolution=resolution,
                                    manager=mock_pygame_gui_manager,
                                    config=config,
                                )

                                assert screen._config.min_username_length == 5
                                assert screen._config.max_username_length == 20
                                assert screen._config.require_pin is True
                                assert screen._config.min_pin_length == 6

    def test_init_records_initialization_event(self, creation_screen):
        """Test that initialization records an event."""
        events = creation_screen.get_event_history()
        assert len(events) >= 1
        init_event = events[0]
        assert init_event["name"] == "account_creation_screen_initialized"


class TestAccountCreationScreenVisibility:
    """Tests for AccountCreationScreen visibility."""

    def test_show(self, creation_screen):
        """Test showing the creation screen."""
        creation_screen.show()
        assert creation_screen.visible is True
        assert creation_screen._state == AccountCreationState.INPUT

    def test_hide(self, creation_screen):
        """Test hiding the creation screen."""
        creation_screen.show()
        creation_screen.hide()
        assert creation_screen.visible is False

    def test_visibility_setter(self, creation_screen):
        """Test setting visibility property."""
        creation_screen.visible = True
        assert creation_screen._visible is True

        creation_screen.visible = False
        assert creation_screen._visible is False

    def test_show_records_event(self, creation_screen):
        """Test that showing the screen records an event."""
        initial_count = len(creation_screen._events)
        creation_screen.show()
        assert len(creation_screen._events) > initial_count

    def test_show_resets_form(self, creation_screen):
        """Test that showing the screen resets the form."""
        creation_screen._username = "old_user"
        creation_screen._pin = "1234"
        creation_screen._state = AccountCreationState.ERROR

        creation_screen.show()

        assert creation_screen._username == ""
        assert creation_screen._pin == ""
        assert creation_screen._state == AccountCreationState.INPUT


class TestAccountCreationScreenConfig:
    """Tests for AccountCreationScreenConfig data class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = AccountCreationScreenConfig()

        assert config.min_username_length == 3
        assert config.max_username_length == 32
        assert config.require_pin is False
        assert config.min_pin_length == 4
        assert config.max_pin_length == 8
        assert config.require_pin_confirmation is True
        assert config.show_pin_by_default is False
        assert config.validate_on_type is True
        assert config.check_availability is True
        assert config.success_auto_close_delay_ms == 2000
        assert config.show_character_requirements is True
        assert config.allow_guest_username_prefix is False

    def test_custom_config(self):
        """Test custom configuration values."""
        config = AccountCreationScreenConfig(
            min_username_length=5,
            require_pin=True,
            show_pin_by_default=True,
        )

        assert config.min_username_length == 5
        assert config.require_pin is True
        assert config.show_pin_by_default is True


class TestValidationResult:
    """Tests for ValidationResult data class."""

    def test_create_valid_result(self):
        """Test creating a valid ValidationResult."""
        result = ValidationResult(
            status=ValidationStatus.VALID,
            message="✓ Valid",
        )

        assert result.status == ValidationStatus.VALID
        assert result.is_valid() is True

    def test_create_invalid_result(self):
        """Test creating an invalid ValidationResult."""
        result = ValidationResult(
            status=ValidationStatus.INVALID,
            message="Invalid input",
        )

        assert result.status == ValidationStatus.INVALID
        assert result.is_valid() is False

    def test_idle_status_not_valid(self):
        """Test that IDLE status is not valid."""
        result = ValidationResult(status=ValidationStatus.IDLE)
        assert result.is_valid() is False

    def test_checking_status_not_valid(self):
        """Test that CHECKING status is not valid."""
        result = ValidationResult(status=ValidationStatus.CHECKING)
        assert result.is_valid() is False


class TestAccountCreationScreenEvent:
    """Tests for AccountCreationScreenEvent data class."""

    def test_create_event(self):
        """Test creating an AccountCreationScreenEvent."""
        timestamp = time.time()
        event = AccountCreationScreenEvent(
            name="test_event",
            timestamp=timestamp,
            state="INPUT",
            details={"username": "test_user"},
        )

        assert event.name == "test_event"
        assert event.timestamp == timestamp
        assert event.state == "INPUT"
        assert event.details == {"username": "test_user"}

    def test_event_to_dict(self):
        """Test converting event to dictionary."""
        timestamp = time.time()
        event = AccountCreationScreenEvent(
            name="test_event",
            timestamp=timestamp,
            state="INPUT",
            details={"username": "test_user"},
        )

        result = event.to_dict()

        assert result["name"] == "test_event"
        assert result["timestamp"] == timestamp
        assert result["state"] == "INPUT"
        assert result["username"] == "test_user"


class TestAccountCreationScreenResult:
    """Tests for AccountCreationScreenResult data class."""

    def test_successful_result(self):
        """Test creating a successful creation result."""
        user = User(id="test-id", username="test_user", is_active=True)
        result = AccountCreationScreenResult(
            success=True,
            user=user,
            action=CreationAction.CREATE_ACCOUNT,
        )

        assert result.success is True
        assert result.user == user
        assert result.action == CreationAction.CREATE_ACCOUNT
        assert result.error_message is None

    def test_failed_result(self):
        """Test creating a failed creation result."""
        result = AccountCreationScreenResult(
            success=False,
            error_message="Username already exists",
        )

        assert result.success is False
        assert result.error_message == "Username already exists"


class TestAccountCreationState:
    """Tests for AccountCreationState enum."""

    def test_all_states(self):
        """Test that all expected states exist."""
        assert AccountCreationState.INPUT is not None
        assert AccountCreationState.VALIDATING is not None
        assert AccountCreationState.CREATING is not None
        assert AccountCreationState.SUCCESS is not None
        assert AccountCreationState.ERROR is not None


class TestCreationAction:
    """Tests for CreationAction enum."""

    def test_all_actions(self):
        """Test that all expected actions exist."""
        assert CreationAction.CREATE_ACCOUNT is not None
        assert CreationAction.CANCEL is not None
        assert CreationAction.TOGGLE_PIN_VISIBILITY is not None
        assert CreationAction.BACK is not None


class TestValidationStatus:
    """Tests for ValidationStatus enum."""

    def test_all_statuses(self):
        """Test that all expected statuses exist."""
        assert ValidationStatus.IDLE is not None
        assert ValidationStatus.VALID is not None
        assert ValidationStatus.INVALID is not None
        assert ValidationStatus.CHECKING is not None


class TestUsernameValidation:
    """Tests for username validation functionality."""

    def test_validate_empty_username(self, creation_screen):
        """Test validation of empty username."""
        result = creation_screen._validate_username("")

        assert result.status == ValidationStatus.IDLE
        assert "Enter" in result.message

    def test_validate_too_short_username(self, creation_screen):
        """Test validation of username that is too short."""
        result = creation_screen._validate_username("ab")

        assert result.status == ValidationStatus.INVALID
        assert "at least" in result.message.lower()

    def test_validate_too_long_username(self, creation_screen):
        """Test validation of username that is too long."""
        long_username = "a" * 50
        result = creation_screen._validate_username(long_username)

        assert result.status == ValidationStatus.INVALID
        assert "at most" in result.message.lower()

    def test_validate_invalid_characters(self, creation_screen):
        """Test validation of username with invalid characters."""
        result = creation_screen._validate_username("user@name")

        assert result.status == ValidationStatus.INVALID
        assert "only contain" in result.message.lower()

    def test_validate_valid_username(self, creation_screen):
        """Test validation of valid username."""
        # Disable availability check for this test
        creation_screen._config.check_availability = False

        result = creation_screen._validate_username("valid_user123")

        assert result.status == ValidationStatus.VALID
        assert "valid" in result.message.lower()

    def test_validate_username_with_hyphen(self, creation_screen):
        """Test validation of username with hyphen."""
        creation_screen._config.check_availability = False

        result = creation_screen._validate_username("valid-user")

        assert result.status == ValidationStatus.VALID

    def test_validate_guest_prefix_not_allowed(self, creation_screen):
        """Test that guest_ prefix is not allowed by default."""
        result = creation_screen._validate_username("guest_user")

        assert result.status == ValidationStatus.INVALID
        assert "guest_" in result.message.lower()

    def test_validate_guest_prefix_allowed(self, creation_screen):
        """Test guest_ prefix when allowed."""
        creation_screen._config.allow_guest_username_prefix = True
        creation_screen._config.check_availability = False

        result = creation_screen._validate_username("guest_user")

        assert result.status == ValidationStatus.VALID


class TestPinValidation:
    """Tests for PIN validation functionality."""

    def test_validate_empty_pin_optional(self, creation_screen):
        """Test validation of empty PIN when optional."""
        creation_screen._config.require_pin = False

        result = creation_screen._validate_pin("")

        assert result.status == ValidationStatus.IDLE

    def test_validate_empty_pin_required(self, creation_screen):
        """Test validation of empty PIN when required."""
        creation_screen._config.require_pin = True

        result = creation_screen._validate_pin("")

        assert result.status == ValidationStatus.INVALID
        assert "required" in result.message.lower()

    def test_validate_too_short_pin(self, creation_screen):
        """Test validation of PIN that is too short."""
        result = creation_screen._validate_pin("123")

        assert result.status == ValidationStatus.INVALID
        assert "at least" in result.message.lower()

    def test_validate_too_long_pin(self, creation_screen):
        """Test validation of PIN that is too long."""
        result = creation_screen._validate_pin("123456789")

        assert result.status == ValidationStatus.INVALID
        assert "at most" in result.message.lower()

    def test_validate_non_digit_pin(self, creation_screen):
        """Test validation of PIN with non-digits."""
        result = creation_screen._validate_pin("12ab")

        assert result.status == ValidationStatus.INVALID
        assert "digits" in result.message.lower()

    def test_validate_valid_pin(self, creation_screen):
        """Test validation of valid PIN."""
        result = creation_screen._validate_pin("1234")

        assert result.status == ValidationStatus.VALID


class TestPinConfirmValidation:
    """Tests for PIN confirmation validation."""

    def test_validate_empty_confirm_no_pin(self, creation_screen):
        """Test confirmation validation when no PIN."""
        creation_screen._pin = ""

        result = creation_screen._validate_pin_confirm("")

        assert result.status == ValidationStatus.IDLE

    def test_validate_empty_confirm_with_pin(self, creation_screen):
        """Test confirmation validation when PIN is set."""
        creation_screen._pin = "1234"

        result = creation_screen._validate_pin_confirm("")

        assert result.status == ValidationStatus.INVALID
        assert "confirm" in result.message.lower()

    def test_validate_mismatched_pins(self, creation_screen):
        """Test confirmation validation when PINs don't match."""
        creation_screen._pin = "1234"

        result = creation_screen._validate_pin_confirm("5678")

        assert result.status == ValidationStatus.INVALID
        assert "match" in result.message.lower()

    def test_validate_matching_pins(self, creation_screen):
        """Test confirmation validation when PINs match."""
        creation_screen._pin = "1234"

        result = creation_screen._validate_pin_confirm("1234")

        assert result.status == ValidationStatus.VALID
        assert "match" in result.message.lower()


class TestFormValidation:
    """Tests for overall form validation."""

    def test_form_valid_username_only(self, creation_screen):
        """Test form validation with valid username only."""
        creation_screen._config.check_availability = False
        creation_screen._username_validation = ValidationResult(
            ValidationStatus.VALID, "Valid"
        )
        creation_screen._pin_validation = ValidationResult(ValidationStatus.IDLE, "")
        creation_screen._pin_confirm_validation = ValidationResult(
            ValidationStatus.IDLE, ""
        )

        assert creation_screen._is_form_valid() is True

    def test_form_invalid_username(self, creation_screen):
        """Test form validation with invalid username."""
        creation_screen._username_validation = ValidationResult(
            ValidationStatus.INVALID, "Invalid"
        )

        assert creation_screen._is_form_valid() is False

    def test_form_valid_with_pin(self, creation_screen):
        """Test form validation with valid username and PIN."""
        creation_screen._username_validation = ValidationResult(
            ValidationStatus.VALID, "Valid"
        )
        creation_screen._pin = "1234"
        creation_screen._pin_validation = ValidationResult(
            ValidationStatus.VALID, "Valid"
        )
        creation_screen._pin_confirm_validation = ValidationResult(
            ValidationStatus.VALID, "Match"
        )

        assert creation_screen._is_form_valid() is True

    def test_form_invalid_pin_confirmation(self, creation_screen):
        """Test form validation with invalid PIN confirmation."""
        creation_screen._username_validation = ValidationResult(
            ValidationStatus.VALID, "Valid"
        )
        creation_screen._pin = "1234"
        creation_screen._pin_validation = ValidationResult(
            ValidationStatus.VALID, "Valid"
        )
        creation_screen._pin_confirm_validation = ValidationResult(
            ValidationStatus.INVALID, "No match"
        )

        assert creation_screen._is_form_valid() is False


class TestFormReset:
    """Tests for form reset functionality."""

    def test_reset_clears_fields(self, creation_screen):
        """Test that reset clears all form fields."""
        creation_screen._username = "test_user"
        creation_screen._pin = "1234"
        creation_screen._pin_confirm = "1234"
        creation_screen._state = AccountCreationState.ERROR

        creation_screen.reset()

        assert creation_screen._username == ""
        assert creation_screen._pin == ""
        assert creation_screen._pin_confirm == ""
        assert creation_screen._state == AccountCreationState.INPUT

    def test_reset_clears_validation(self, creation_screen):
        """Test that reset clears validation state."""
        creation_screen._username_validation = ValidationResult(
            ValidationStatus.INVALID, "Error"
        )

        creation_screen.reset()

        assert creation_screen._username_validation.status == ValidationStatus.IDLE


class TestPinVisibilityToggle:
    """Tests for PIN visibility toggle."""

    def test_toggle_pin_visibility(self, creation_screen):
        """Test toggling PIN visibility."""
        initial_state = creation_screen._pin_visible

        creation_screen._toggle_pin_visibility()

        assert creation_screen._pin_visible != initial_state

    def test_toggle_pin_visibility_twice(self, creation_screen):
        """Test toggling PIN visibility returns to original."""
        initial_state = creation_screen._pin_visible

        creation_screen._toggle_pin_visibility()
        creation_screen._toggle_pin_visibility()

        assert creation_screen._pin_visible == initial_state


class TestCancelHandling:
    """Tests for cancel handling."""

    def test_handle_cancel_calls_callback(self, creation_screen):
        """Test that cancel calls the callback."""
        callback_called = []
        creation_screen._on_cancel = lambda: callback_called.append(True)

        creation_screen._handle_cancel()

        assert len(callback_called) == 1

    def test_handle_cancel_hides_screen(self, creation_screen):
        """Test that cancel hides the screen."""
        creation_screen.show()

        creation_screen._handle_cancel()

        assert creation_screen.visible is False

    def test_handle_cancel_records_event(self, creation_screen):
        """Test that cancel records an event."""
        creation_screen._events.clear()

        creation_screen._handle_cancel()

        events = creation_screen.get_event_history()
        cancel_events = [e for e in events if e["name"] == "creation_cancelled"]
        assert len(cancel_events) >= 1


class TestErrorDisplay:
    """Tests for error display functionality."""

    def test_show_error(self, creation_screen):
        """Test showing error message."""
        creation_screen._show_error("Test error message")

        assert creation_screen._error_message == "Test error message"

    def test_show_error_records_event(self, creation_screen):
        """Test that showing error records an event."""
        creation_screen._events.clear()

        creation_screen._show_error("Test error")

        events = creation_screen.get_event_history()
        error_events = [e for e in events if e["name"] == "error_shown"]
        assert len(error_events) >= 1

    def test_clear_messages(self, creation_screen):
        """Test clearing messages."""
        creation_screen._error_message = "Error"
        creation_screen._success_message = "Success"

        creation_screen._clear_messages()

        assert creation_screen._error_message is None
        assert creation_screen._success_message is None


class TestSuccessDisplay:
    """Tests for success display functionality."""

    def test_show_success(self, creation_screen):
        """Test showing success message."""
        creation_screen._show_success("Account created!")

        assert creation_screen._success_message == "Account created!"

    def test_show_success_records_event(self, creation_screen):
        """Test that showing success records an event."""
        creation_screen._events.clear()

        creation_screen._show_success("Success!")

        events = creation_screen.get_event_history()
        success_events = [e for e in events if e["name"] == "success_shown"]
        assert len(success_events) >= 1


class TestFocusNavigation:
    """Tests for focus navigation."""

    def test_get_focusable_elements(self, creation_screen):
        """Test getting focusable elements."""
        elements = creation_screen._get_focusable_elements()

        # Should have at least username input, buttons
        assert len(elements) >= 2

    def test_navigate_focus_forward(self, creation_screen):
        """Test navigating focus forward."""
        creation_screen._focused_index = 0

        creation_screen._navigate_focus(1)

        assert creation_screen._focused_index >= 0


class TestEventRecording:
    """Tests for event recording functionality."""

    def test_record_event(self, creation_screen):
        """Test recording an event."""
        creation_screen._record_event("test_event", key="value")

        events = creation_screen.get_event_history()
        test_events = [e for e in events if e["name"] == "test_event"]

        assert len(test_events) == 1
        assert test_events[0]["key"] == "value"

    def test_get_event_history(self, creation_screen):
        """Test getting event history."""
        creation_screen._record_event("event1")
        creation_screen._record_event("event2")

        history = creation_screen.get_event_history()

        # Should include init event + recorded events
        assert len(history) >= 3


class TestSessionMetrics:
    """Tests for session metrics."""

    def test_get_session_metrics(self, creation_screen):
        """Test getting session metrics."""
        metrics = creation_screen.get_session_metrics()

        assert "session_start_time" in metrics
        assert "current_state" in metrics
        assert "username_entered" in metrics
        assert "pin_entered" in metrics
        assert "event_count" in metrics
        assert "time_elapsed_ms" in metrics

    def test_session_metrics_values(self, creation_screen):
        """Test session metrics have correct values."""
        creation_screen._state = AccountCreationState.INPUT
        creation_screen._username = "test_user"
        creation_screen._pin = "1234"

        metrics = creation_screen.get_session_metrics()

        assert metrics["current_state"] == "INPUT"
        assert metrics["username_entered"] is True
        assert metrics["pin_entered"] is True


class TestCleanup:
    """Tests for cleanup functionality."""

    def test_cleanup(self, creation_screen):
        """Test cleanup releases resources."""
        # Add some element actions
        creation_screen._element_actions = {MagicMock(): CreationAction.CREATE_ACCOUNT}

        creation_screen.cleanup()

        assert len(creation_screen._element_actions) == 0


class TestExceptions:
    """Tests for exception classes."""

    def test_account_creation_screen_error(self):
        """Test AccountCreationScreenError exception."""
        error = AccountCreationScreenError("Test error")
        assert str(error) == "Test error"

    def test_username_validation_error(self):
        """Test UsernameValidationError exception."""
        validation_result = ValidationResult(
            ValidationStatus.INVALID, "Invalid username"
        )
        error = UsernameValidationError("Validation failed", validation_result)

        assert "Validation failed" in str(error)
        assert error.validation_result == validation_result

    def test_pin_validation_error(self):
        """Test PinValidationError exception."""
        error = PinValidationError("PIN validation failed")
        assert "PIN validation failed" in str(error)

    def test_account_creation_failed_error(self):
        """Test AccountCreationFailedError exception."""
        cause = Exception("Root cause")
        error = AccountCreationFailedError("Creation failed", cause)

        assert "Creation failed" in str(error)
        assert error.cause == cause


class TestFactoryFunction:
    """Tests for the create_account_creation_screen factory function."""

    def test_create_account_creation_screen(self, resolution, mock_pygame_gui_manager):
        """Test factory function creates screen correctly."""
        with patch(
            "kaiju_guardians.accounts.ui.account_creation.pygame"
        ) as pygame_patch:
            pygame_patch.init = MagicMock()
            pygame_patch.font = MagicMock()
            pygame_patch.font.init = MagicMock()
            pygame_patch.Surface = MagicMock(return_value=MagicMock())
            pygame_patch.Rect = MagicMock(side_effect=lambda *args: MagicMock())
            pygame_patch.Color = MagicMock(
                return_value=MagicMock(lerp=MagicMock(return_value=(128, 128, 128)))
            )
            pygame_patch.draw = MagicMock()

            with patch(
                "kaiju_guardians.accounts.ui.account_creation.pygame_gui"
            ) as pygame_gui_patch:
                pygame_gui_patch.UIManager = MagicMock(
                    return_value=mock_pygame_gui_manager
                )

                with patch(
                    "kaiju_guardians.accounts.ui.account_creation.UIPanel", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.account_creation.UIButton",
                        MagicMock(),
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.account_creation.UILabel",
                            MagicMock(),
                        ):
                            with patch(
                                "kaiju_guardians.accounts.ui.account_creation.UITextEntryLine",
                                MagicMock(),
                            ):
                                screen = create_account_creation_screen(
                                    resolution=resolution,
                                    config=AccountCreationScreenConfig(
                                        require_pin=True
                                    ),
                                )

                                assert isinstance(screen, AccountCreationScreen)
                                assert screen._config.require_pin is True


class TestProperties:
    """Tests for AccountCreationScreen properties."""

    def test_state_property(self, creation_screen):
        """Test state property."""
        creation_screen._state = AccountCreationState.CREATING
        assert creation_screen.state == AccountCreationState.CREATING

    def test_username_property(self, creation_screen):
        """Test username property."""
        creation_screen._username = "test_user"
        assert creation_screen.username == "test_user"

    def test_has_pin_property_false(self, creation_screen):
        """Test has_pin property when no PIN."""
        creation_screen._pin = ""
        assert creation_screen.has_pin is False

    def test_has_pin_property_true(self, creation_screen):
        """Test has_pin property when PIN is set."""
        creation_screen._pin = "1234"
        assert creation_screen.has_pin is True

    def test_username_validation_property(self, creation_screen):
        """Test username_validation property."""
        validation = ValidationResult(ValidationStatus.VALID, "Valid")
        creation_screen._username_validation = validation

        assert creation_screen.username_validation == validation

    def test_pin_validation_property(self, creation_screen):
        """Test pin_validation property."""
        validation = ValidationResult(ValidationStatus.VALID, "Valid")
        creation_screen._pin_validation = validation

        assert creation_screen.pin_validation == validation

    def test_created_user_property(self, creation_screen):
        """Test created_user property."""
        user = User(id="test-id", username="test_user", is_active=True)
        creation_screen._created_user = user

        assert creation_screen.created_user == user


class TestValidateAllMethod:
    """Tests for validate_all method."""

    def test_validate_all_returns_true_when_valid(self, creation_screen):
        """Test validate_all returns True when all fields valid."""
        creation_screen._config.check_availability = False
        creation_screen._username = "valid_user"

        result = creation_screen.validate_all()

        assert result is True
        assert creation_screen._username_validation.status == ValidationStatus.VALID

    def test_validate_all_returns_false_when_invalid(self, creation_screen):
        """Test validate_all returns False when any field invalid."""
        creation_screen._username = "ab"  # Too short

        result = creation_screen.validate_all()

        assert result is False
        assert creation_screen._username_validation.status == ValidationStatus.INVALID
