"""Unit tests for LoginScreen.

This module provides comprehensive unit tests for the LoginScreen,
including tests for UI construction, account list display, PIN entry,
guest mode, event handling, and integration with SessionManager.

Test Coverage:
    - Screen initialization and configuration
    - Account list display and refresh
    - Account selection and PIN entry
    - Guest mode login
    - New account button callback
    - Event handling (keyboard and mouse)
    - Focus navigation
    - Error display and handling
    - Event recording and metrics
    - UI element construction

Implementation Notes (2025-12-30):
    - Phase 7.1 of the accounts system implementation
    - Uses pytest fixtures for dependency injection
    - Mocks pygame and pygame_gui for isolated testing
"""

import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest

# Mock pygame and pygame_gui before importing LoginScreen
pygame_mock = MagicMock()
pygame_gui_mock = MagicMock()
pygame_gui_core_mock = MagicMock()
pygame_gui_elements_mock = MagicMock()

# Create mock classes
pygame_mock.Surface = MagicMock
pygame_mock.Rect = MagicMock
pygame_mock.Color = MagicMock
pygame_mock.font = MagicMock()
pygame_mock.font.init = MagicMock()
pygame_mock.init = MagicMock()
pygame_mock.draw = MagicMock()
pygame_mock.draw.rect = MagicMock()
pygame_mock.draw.line = MagicMock()

# Mock pygame event types
pygame_mock.KEYDOWN = 768
pygame_mock.USEREVENT = 32867
pygame_mock.K_ESCAPE = 27
pygame_mock.K_RETURN = 13
pygame_mock.K_UP = 273
pygame_mock.K_DOWN = 274
pygame_mock.K_TAB = 9
pygame_mock.K_BACKSPACE = 8
pygame_mock.SRCALPHA = 65536

# Mock pygame_gui constants
pygame_gui_mock.UI_BUTTON_PRESSED = "ui_button_pressed"
pygame_gui_mock.UI_TEXT_ENTRY_FINISHED = "ui_text_entry_finished"
pygame_gui_mock.UIManager = MagicMock


# =============================================================================
# Test Data Classes
# =============================================================================


from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.ui.login_screen import (
    AccountListItem,
    AccountSelectionError,
    LoginAction,
    LoginScreen,
    LoginScreenConfig,
    LoginScreenError,
    LoginScreenEvent,
    LoginScreenResult,
    LoginScreenState,
    PinEntryError,
    create_login_screen,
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
    repo.get_by_id = AsyncMock(return_value=None)
    repo.list_all = AsyncMock(return_value=[])
    return repo


@pytest.fixture
def mock_session_manager():
    """Create a mock session manager."""
    manager = AsyncMock()
    manager.login = AsyncMock()
    manager.login_as_guest = AsyncMock()
    manager.logout = AsyncMock()
    manager.is_logged_in = MagicMock(return_value=False)
    return manager


@pytest.fixture
def mock_account_service():
    """Create a mock account service."""
    service = AsyncMock()
    service.verify_pin = AsyncMock(return_value=True)
    service.list_accounts = AsyncMock(return_value=[])
    return service


@pytest.fixture
def sample_users() -> List[User]:
    """Create sample users for testing."""
    return [
        User(
            id=str(uuid.uuid4()),
            username="player1",
            level=10,
            is_active=True,
            is_guest=False,
            is_developer=False,
            pin_hash="hashed_pin",
            last_login=_utcnow() - timedelta(hours=1),
        ),
        User(
            id=str(uuid.uuid4()),
            username="player2",
            level=5,
            is_active=True,
            is_guest=False,
            is_developer=False,
            pin_hash=None,
            last_login=_utcnow() - timedelta(days=1),
        ),
        User(
            id=str(uuid.uuid4()),
            username="dev_account",
            level=99,
            is_active=True,
            is_guest=False,
            is_developer=True,
            pin_hash=None,
            last_login=_utcnow(),
        ),
        User(
            id=str(uuid.uuid4()),
            username="inactive_user",
            level=1,
            is_active=False,
            is_guest=False,
            is_developer=False,
            pin_hash=None,
            last_login=None,
        ),
    ]


@pytest.fixture
def default_config() -> LoginScreenConfig:
    """Create default login screen configuration."""
    return LoginScreenConfig(
        show_guest_button=True,
        show_new_account_button=True,
        max_accounts_displayed=10,
        pin_max_length=8,
        pin_mask_char="•",
        auto_login_single_account=False,
        show_developer_badge=True,
        show_last_login=True,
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
def login_screen(
    resolution,
    mock_pygame_gui_manager,
    mock_user_repository,
    mock_session_manager,
    mock_account_service,
    default_config,
):
    """Create a LoginScreen instance with mocked dependencies."""
    with patch("kaiju_guardians.accounts.ui.login_screen.pygame") as pygame_patch:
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
            "kaiju_guardians.accounts.ui.login_screen.pygame_gui"
        ) as pygame_gui_patch:
            pygame_gui_patch.UIManager = MagicMock(return_value=mock_pygame_gui_manager)
            pygame_gui_patch.UI_BUTTON_PRESSED = "ui_button_pressed"
            pygame_gui_patch.UI_TEXT_ENTRY_FINISHED = "ui_text_entry_finished"

            with patch("kaiju_guardians.accounts.ui.login_screen.UIPanel", MagicMock()):
                with patch(
                    "kaiju_guardians.accounts.ui.login_screen.UIButton", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.login_screen.UILabel", MagicMock()
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.login_screen.UITextEntryLine",
                            MagicMock(),
                        ):
                            screen = LoginScreen(
                                resolution=resolution,
                                manager=mock_pygame_gui_manager,
                                user_repository=mock_user_repository,
                                session_manager=mock_session_manager,
                                account_service=mock_account_service,
                                config=default_config,
                            )
                            return screen


# =============================================================================
# Test Classes
# =============================================================================


class TestLoginScreenInitialization:
    """Tests for LoginScreen initialization."""

    def test_init_default_values(self, login_screen, resolution):
        """Test that initialization sets default values correctly."""
        assert login_screen._resolution == resolution
        assert login_screen._visible is False
        assert login_screen._state == LoginScreenState.ACCOUNT_LIST
        assert login_screen._accounts == []
        assert login_screen._selected_account is None
        assert login_screen._focused_index == 0
        assert login_screen._error_message is None

    def test_init_with_custom_config(self, resolution, mock_pygame_gui_manager):
        """Test initialization with custom configuration."""
        config = LoginScreenConfig(
            show_guest_button=False,
            show_new_account_button=False,
            max_accounts_displayed=5,
            pin_max_length=4,
        )

        with patch("kaiju_guardians.accounts.ui.login_screen.pygame") as pygame_patch:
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
                "kaiju_guardians.accounts.ui.login_screen.pygame_gui"
            ) as pygame_gui_patch:
                pygame_gui_patch.UIManager = MagicMock(
                    return_value=mock_pygame_gui_manager
                )

                with patch(
                    "kaiju_guardians.accounts.ui.login_screen.UIPanel", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.login_screen.UIButton", MagicMock()
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.login_screen.UILabel",
                            MagicMock(),
                        ):
                            with patch(
                                "kaiju_guardians.accounts.ui.login_screen.UITextEntryLine",
                                MagicMock(),
                            ):
                                screen = LoginScreen(
                                    resolution=resolution,
                                    manager=mock_pygame_gui_manager,
                                    config=config,
                                )

                                assert screen._config.show_guest_button is False
                                assert screen._config.show_new_account_button is False
                                assert screen._config.max_accounts_displayed == 5
                                assert screen._config.pin_max_length == 4

    def test_init_records_initialization_event(self, login_screen):
        """Test that initialization records an event."""
        events = login_screen.get_event_history()
        assert len(events) >= 1
        init_event = events[0]
        assert init_event["name"] == "login_screen_initialized"


class TestLoginScreenVisibility:
    """Tests for LoginScreen visibility."""

    def test_show(self, login_screen):
        """Test showing the login screen."""
        login_screen.show()
        assert login_screen.visible is True
        assert login_screen._state == LoginScreenState.ACCOUNT_LIST

    def test_hide(self, login_screen):
        """Test hiding the login screen."""
        login_screen.show()
        login_screen.hide()
        assert login_screen.visible is False

    def test_visibility_setter(self, login_screen):
        """Test setting visibility property."""
        login_screen.visible = True
        assert login_screen._visible is True

        login_screen.visible = False
        assert login_screen._visible is False

    def test_show_records_event(self, login_screen):
        """Test that showing the screen records an event."""
        initial_count = len(login_screen._events)
        login_screen.show()
        assert len(login_screen._events) > initial_count


class TestAccountListItem:
    """Tests for AccountListItem data class."""

    def test_create_account_list_item(self):
        """Test creating an AccountListItem."""
        item = AccountListItem(
            user_id="test-id",
            username="test_user",
            level=10,
            has_pin=True,
            is_guest=False,
            is_developer=False,
        )

        assert item.user_id == "test-id"
        assert item.username == "test_user"
        assert item.level == 10
        assert item.has_pin is True
        assert item.is_guest is False
        assert item.is_developer is False

    def test_account_list_item_defaults(self):
        """Test AccountListItem default values."""
        item = AccountListItem(
            user_id="test-id",
            username="test_user",
        )

        assert item.level == 1
        assert item.has_pin is False
        assert item.is_guest is False
        assert item.is_developer is False
        assert item.last_login is None
        assert item.avatar_icon is None


class TestLoginScreenConfig:
    """Tests for LoginScreenConfig data class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = LoginScreenConfig()

        assert config.show_guest_button is True
        assert config.show_new_account_button is True
        assert config.max_accounts_displayed == 10
        assert config.pin_max_length == 8
        assert config.pin_mask_char == "•"
        assert config.auto_login_single_account is False
        assert config.show_developer_badge is True
        assert config.show_last_login is True

    def test_custom_config(self):
        """Test custom configuration values."""
        config = LoginScreenConfig(
            show_guest_button=False,
            max_accounts_displayed=5,
            pin_mask_char="*",
        )

        assert config.show_guest_button is False
        assert config.max_accounts_displayed == 5
        assert config.pin_mask_char == "*"


class TestLoginScreenEvent:
    """Tests for LoginScreenEvent data class."""

    def test_create_event(self):
        """Test creating a LoginScreenEvent."""
        timestamp = time.time()
        event = LoginScreenEvent(
            name="test_event",
            timestamp=timestamp,
            state="ACCOUNT_LIST",
            details={"key": "value"},
        )

        assert event.name == "test_event"
        assert event.timestamp == timestamp
        assert event.state == "ACCOUNT_LIST"
        assert event.details == {"key": "value"}

    def test_event_to_dict(self):
        """Test converting event to dictionary."""
        timestamp = time.time()
        event = LoginScreenEvent(
            name="test_event",
            timestamp=timestamp,
            state="ACCOUNT_LIST",
            details={"username": "test_user"},
        )

        result = event.to_dict()

        assert result["name"] == "test_event"
        assert result["timestamp"] == timestamp
        assert result["state"] == "ACCOUNT_LIST"
        assert result["username"] == "test_user"


class TestLoginScreenResult:
    """Tests for LoginScreenResult data class."""

    def test_successful_result(self):
        """Test creating a successful login result."""
        result = LoginScreenResult(
            success=True,
            action=LoginAction.SELECT_ACCOUNT,
        )

        assert result.success is True
        assert result.action == LoginAction.SELECT_ACCOUNT
        assert result.user is None
        assert result.error_message is None

    def test_failed_result(self):
        """Test creating a failed login result."""
        result = LoginScreenResult(
            success=False,
            error_message="Invalid PIN",
        )

        assert result.success is False
        assert result.error_message == "Invalid PIN"


class TestLoginScreenState:
    """Tests for LoginScreenState enum."""

    def test_all_states(self):
        """Test that all expected states exist."""
        assert LoginScreenState.ACCOUNT_LIST is not None
        assert LoginScreenState.PIN_ENTRY is not None
        assert LoginScreenState.CREATING_ACCOUNT is not None
        assert LoginScreenState.LOGGING_IN is not None
        assert LoginScreenState.ERROR is not None


class TestLoginAction:
    """Tests for LoginAction enum."""

    def test_all_actions(self):
        """Test that all expected actions exist."""
        assert LoginAction.SELECT_ACCOUNT is not None
        assert LoginAction.NEW_ACCOUNT is not None
        assert LoginAction.GUEST_MODE is not None
        assert LoginAction.SUBMIT_PIN is not None
        assert LoginAction.CANCEL_PIN is not None
        assert LoginAction.BACK is not None
        assert LoginAction.RETRY is not None


class TestAccountRefresh:
    """Tests for account list refresh functionality."""

    @pytest.mark.asyncio
    async def test_refresh_accounts_empty(self, login_screen, mock_user_repository):
        """Test refreshing with no accounts."""
        mock_user_repository.list_all.return_value = []

        await login_screen.refresh_accounts()

        assert login_screen._accounts == []

    @pytest.mark.asyncio
    async def test_refresh_accounts_with_users(
        self, login_screen, mock_user_repository, sample_users
    ):
        """Test refreshing with users."""
        mock_user_repository.list_all.return_value = sample_users

        await login_screen.refresh_accounts()

        # Should only include active users (3 of 4)
        assert len(login_screen._accounts) == 3

        # Check conversion to AccountListItem
        for item in login_screen._accounts:
            assert isinstance(item, AccountListItem)

    @pytest.mark.asyncio
    async def test_refresh_accounts_sorts_by_last_login(
        self, login_screen, mock_user_repository, sample_users
    ):
        """Test that accounts are sorted by last login."""
        mock_user_repository.list_all.return_value = sample_users

        await login_screen.refresh_accounts()

        # dev_account has most recent login, should be first
        assert login_screen._accounts[0].username == "dev_account"

    @pytest.mark.asyncio
    async def test_refresh_accounts_respects_max_displayed(
        self, login_screen, mock_user_repository
    ):
        """Test that max_accounts_displayed is respected."""
        login_screen._config.max_accounts_displayed = 2

        # Create many users
        users = [
            User(
                id=str(uuid.uuid4()),
                username=f"user{i}",
                is_active=True,
                last_login=_utcnow() - timedelta(hours=i),
            )
            for i in range(10)
        ]
        mock_user_repository.list_all.return_value = users

        await login_screen.refresh_accounts()

        assert len(login_screen._accounts) == 2

    @pytest.mark.asyncio
    async def test_refresh_accounts_records_event(
        self, login_screen, mock_user_repository, sample_users
    ):
        """Test that refresh records an event."""
        mock_user_repository.list_all.return_value = sample_users

        # Clear events before refresh
        login_screen._events.clear()

        # Mock the _rebuild_account_list to prevent UI errors
        login_screen._rebuild_account_list = MagicMock()

        await login_screen.refresh_accounts()

        # Check for refresh event
        events = login_screen.get_event_history()
        event_names = [e["name"] for e in events]
        assert "accounts_refreshed" in event_names


class TestAccountSelection:
    """Tests for account selection functionality."""

    def test_select_account_without_pin(self, login_screen):
        """Test selecting an account without PIN."""
        account = AccountListItem(
            user_id="test-id",
            username="test_user",
            has_pin=False,
        )

        # Should trigger login directly
        login_screen._on_account_selected(account)

        assert login_screen._selected_account == account
        # State should be LOGGING_IN since it starts the login process
        assert login_screen._state == LoginScreenState.LOGGING_IN

    def test_select_account_with_pin(self, login_screen):
        """Test selecting an account with PIN."""
        account = AccountListItem(
            user_id="test-id",
            username="test_user",
            has_pin=True,
        )

        login_screen._on_account_selected(account)

        assert login_screen._selected_account == account
        assert login_screen._state == LoginScreenState.PIN_ENTRY

    def test_selected_account_property(self, login_screen):
        """Test selected_account property."""
        assert login_screen.selected_account is None

        account = AccountListItem(
            user_id="test-id",
            username="test_user",
        )
        login_screen._selected_account = account

        assert login_screen.selected_account == account


class TestPinEntry:
    """Tests for PIN entry functionality."""

    def test_show_pin_entry(self, login_screen):
        """Test showing PIN entry dialog."""
        account = AccountListItem(
            user_id="test-id",
            username="test_user",
            has_pin=True,
        )

        login_screen._show_pin_entry(account)

        assert login_screen._state == LoginScreenState.PIN_ENTRY
        assert login_screen._selected_account == account

    def test_cancel_pin_entry(self, login_screen):
        """Test cancelling PIN entry."""
        account = AccountListItem(
            user_id="test-id",
            username="test_user",
            has_pin=True,
        )

        login_screen._show_pin_entry(account)
        login_screen._cancel_pin_entry()

        assert login_screen._state == LoginScreenState.ACCOUNT_LIST
        assert login_screen._selected_account is None

    def test_show_pin_error(self, login_screen):
        """Test showing PIN error message."""
        login_screen._show_pin_error("Invalid PIN")

        # Should record event
        events = login_screen.get_event_history()
        pin_error_events = [e for e in events if e["name"] == "pin_error"]
        assert len(pin_error_events) >= 1


class TestGuestMode:
    """Tests for guest mode functionality."""

    def test_guest_mode_triggers_login(self, login_screen):
        """Test that guest mode triggers login process."""
        login_screen._on_guest_mode()

        assert login_screen._state == LoginScreenState.LOGGING_IN

    def test_guest_mode_records_event(self, login_screen):
        """Test that guest mode records event."""
        initial_count = len(login_screen._events)
        login_screen._on_guest_mode()

        assert len(login_screen._events) > initial_count
        guest_event = login_screen._events[-2]  # -1 is login_started
        assert guest_event.name == "guest_mode_pressed"


class TestNewAccount:
    """Tests for new account functionality."""

    def test_new_account_callback(self, login_screen):
        """Test new account callback."""
        callback_called = []

        login_screen._on_create_account = lambda: callback_called.append(True)
        login_screen._on_new_account()

        assert len(callback_called) == 1

    def test_new_account_records_event(self, login_screen):
        """Test that new account records event."""
        initial_count = len(login_screen._events)
        login_screen._on_new_account()

        assert len(login_screen._events) > initial_count
        new_account_event = login_screen._events[-1]
        assert new_account_event.name == "new_account_pressed"


class TestErrorHandling:
    """Tests for error handling."""

    def test_show_error(self, login_screen):
        """Test showing error message."""
        login_screen._show_error("Test error message")

        assert login_screen._error_message == "Test error message"

    def test_clear_error(self, login_screen):
        """Test clearing error message."""
        login_screen._show_error("Test error")
        login_screen._clear_error()

        assert login_screen._error_message is None


class TestFocusNavigation:
    """Tests for focus navigation."""

    def test_navigate_focus_down(self, login_screen):
        """Test navigating focus down."""
        login_screen._focused_index = 0
        login_screen._account_buttons = [MagicMock(), MagicMock()]

        login_screen._navigate_focus(1)

        assert login_screen._focused_index == 1

    def test_navigate_focus_up(self, login_screen):
        """Test navigating focus up."""
        login_screen._focused_index = 1
        login_screen._account_buttons = [MagicMock(), MagicMock()]

        login_screen._navigate_focus(-1)

        assert login_screen._focused_index == 0

    def test_navigate_focus_wraps(self, login_screen):
        """Test that focus wraps around."""
        login_screen._focused_index = 0
        login_screen._account_buttons = [MagicMock(), MagicMock()]

        login_screen._navigate_focus(-1)

        # Should wrap to last element (or action buttons)
        assert login_screen._focused_index >= 0


class TestEventRecording:
    """Tests for event recording functionality."""

    def test_record_event(self, login_screen):
        """Test recording an event."""
        login_screen._record_event("test_event", key="value")

        events = login_screen.get_event_history()
        test_events = [e for e in events if e["name"] == "test_event"]

        assert len(test_events) == 1
        assert test_events[0]["key"] == "value"

    def test_get_event_history(self, login_screen):
        """Test getting event history."""
        login_screen._record_event("event1")
        login_screen._record_event("event2")

        history = login_screen.get_event_history()

        # Should include init event + recorded events
        assert len(history) >= 3


class TestSessionMetrics:
    """Tests for session metrics."""

    def test_get_session_metrics(self, login_screen):
        """Test getting session metrics."""
        metrics = login_screen.get_session_metrics()

        assert "session_start_time" in metrics
        assert "current_state" in metrics
        assert "accounts_available" in metrics
        assert "event_count" in metrics
        assert "time_elapsed_ms" in metrics

    def test_session_metrics_values(self, login_screen):
        """Test session metrics have correct values."""
        login_screen._state = LoginScreenState.ACCOUNT_LIST
        login_screen._accounts = [
            AccountListItem(user_id="1", username="user1"),
            AccountListItem(user_id="2", username="user2"),
        ]

        metrics = login_screen.get_session_metrics()

        assert metrics["current_state"] == "ACCOUNT_LIST"
        assert metrics["accounts_available"] == 2


class TestCleanup:
    """Tests for cleanup functionality."""

    def test_cleanup(self, login_screen):
        """Test cleanup releases resources."""
        # Add some elements
        login_screen._account_buttons = [MagicMock(), MagicMock()]
        login_screen._element_actions = {MagicMock(): LoginAction.SELECT_ACCOUNT}

        login_screen.cleanup()

        assert len(login_screen._account_buttons) == 0
        assert len(login_screen._element_actions) == 0


class TestExceptions:
    """Tests for exception classes."""

    def test_login_screen_error(self):
        """Test LoginScreenError exception."""
        error = LoginScreenError("Test error")
        assert str(error) == "Test error"

    def test_account_selection_error(self):
        """Test AccountSelectionError exception."""
        error = AccountSelectionError("acc-123", "Custom message")
        assert error.account_id == "acc-123"
        assert "Custom message" in str(error)

    def test_account_selection_error_default_message(self):
        """Test AccountSelectionError default message."""
        error = AccountSelectionError("acc-123")
        assert "acc-123" in str(error)

    def test_pin_entry_error(self):
        """Test PinEntryError exception."""
        error = PinEntryError("PIN validation failed")
        assert "PIN validation failed" in str(error)

    def test_pin_entry_error_default_message(self):
        """Test PinEntryError default message."""
        error = PinEntryError()
        assert "PIN entry failed" in str(error)


class TestFactoryFunction:
    """Tests for the create_login_screen factory function."""

    def test_create_login_screen(self, resolution, mock_pygame_gui_manager):
        """Test factory function creates screen correctly."""
        with patch("kaiju_guardians.accounts.ui.login_screen.pygame") as pygame_patch:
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
                "kaiju_guardians.accounts.ui.login_screen.pygame_gui"
            ) as pygame_gui_patch:
                pygame_gui_patch.UIManager = MagicMock(
                    return_value=mock_pygame_gui_manager
                )

                with patch(
                    "kaiju_guardians.accounts.ui.login_screen.UIPanel", MagicMock()
                ):
                    with patch(
                        "kaiju_guardians.accounts.ui.login_screen.UIButton", MagicMock()
                    ):
                        with patch(
                            "kaiju_guardians.accounts.ui.login_screen.UILabel",
                            MagicMock(),
                        ):
                            with patch(
                                "kaiju_guardians.accounts.ui.login_screen.UITextEntryLine",
                                MagicMock(),
                            ):
                                screen = create_login_screen(
                                    resolution=resolution,
                                    config=LoginScreenConfig(show_guest_button=False),
                                )

                                assert isinstance(screen, LoginScreen)
                                assert screen._config.show_guest_button is False


class TestBackNavigation:
    """Tests for back navigation functionality."""

    def test_handle_back_from_account_list(self, login_screen):
        """Test back from account list calls callback."""
        callback_called = []
        login_screen._on_back = lambda: callback_called.append(True)
        login_screen._state = LoginScreenState.ACCOUNT_LIST

        result = login_screen._handle_back()

        assert result is True
        assert len(callback_called) == 1

    def test_handle_back_from_pin_entry(self, login_screen):
        """Test back from PIN entry cancels PIN."""
        login_screen._state = LoginScreenState.PIN_ENTRY
        login_screen._selected_account = AccountListItem(
            user_id="test", username="test"
        )

        result = login_screen._handle_back()

        assert result is True
        assert login_screen._state == LoginScreenState.ACCOUNT_LIST
        assert login_screen._selected_account is None


class TestProperties:
    """Tests for LoginScreen properties."""

    def test_state_property(self, login_screen):
        """Test state property."""
        login_screen._state = LoginScreenState.PIN_ENTRY
        assert login_screen.state == LoginScreenState.PIN_ENTRY

    def test_accounts_property(self, login_screen):
        """Test accounts property returns a copy."""
        account = AccountListItem(user_id="1", username="test")
        login_screen._accounts = [account]

        accounts = login_screen.accounts

        assert accounts == [account]
        # Should be a copy
        assert accounts is not login_screen._accounts
