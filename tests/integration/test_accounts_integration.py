"""Integration tests for accounts system with GameApplication.

This module contains comprehensive integration tests for the accounts
system integration with GameApplication (Phase 8.3), including:
- AccountsGameIntegration initialization and lifecycle
- Login/logout flow integration
- Extended game state transitions
- Developer console toggle (F12)
- Role-based menu integration
- Event handler callbacks
- User context management

Implementation Notes (2025-12-31):
    - Phase 8.3 of the accounts system implementation
    - Tests use temporary directories for isolation
    - Mock pygame_gui UIManager for headless testing
    - Full lifecycle coverage (init → login → play → logout → shutdown)
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, patch

import pygame
import pytest

# Import accounts system components for testing
from kaiju_guardians.accounts import (
    AccountsSystem,
    AccountsSystemState,
    create_test_accounts_system,
)

# Import integration components
from kaiju_guardians.accounts.integration import (
    AccountsEventHandler,
    AccountsGameIntegration,
    AccountsIntegrationConfig,
    AccountsNotInitializedError,
    ExtendedGameStateType,
    GameContext,
    IntegrationError,
    LoginRequiredError,
    UserContext,
    create_accounts_integration,
)

if TYPE_CHECKING:
    from kaiju_guardians.accounts.models import User

logger = logging.getLogger(__name__)


# ==============================================================================
# Helper Functions
# ==============================================================================


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Fixtures
# ==============================================================================


@pytest.fixture
def integration_config() -> AccountsIntegrationConfig:
    """Create integration configuration for tests."""
    return AccountsIntegrationConfig(
        developer_console_key=pygame.K_F12,
        require_login_for_menu=True,
        auto_login_single_user=False,
        show_login_on_startup=True,
        show_role_based_menus=True,
        enable_developer_console=True,
        console_toggle_requires_developer=True,
        logout_on_exit=False,
    )


@pytest.fixture
def event_handler() -> AccountsEventHandler:
    """Create event handler with mock callbacks."""
    return AccountsEventHandler(
        on_login=MagicMock(),
        on_logout=MagicMock(),
        on_account_created=MagicMock(),
        on_achievement_unlocked=MagicMock(),
        on_session_started=MagicMock(),
        on_session_ended=MagicMock(),
    )


@pytest.fixture
def integration(
    integration_config: AccountsIntegrationConfig,
    event_handler: AccountsEventHandler,
) -> AccountsGameIntegration:
    """Create uninitialized integration instance."""
    return AccountsGameIntegration(
        config=integration_config,
        event_handler=event_handler,
    )


@pytest.fixture
async def accounts_system(tmp_path: Path) -> AccountsSystem:
    """Create test accounts system in temp directory."""
    system = await create_test_accounts_system(
        tmp_path,
        enable_audit_logging=False,  # Disable audit logging for faster tests
    )
    yield system
    await system.shutdown()


@pytest.fixture
async def initialized_integration(
    integration: AccountsGameIntegration,
    accounts_system: AccountsSystem,
) -> AccountsGameIntegration:
    """Create initialized integration instance."""
    await integration.initialize(accounts_system)
    yield integration
    await integration.shutdown()


# ==============================================================================
# Test Classes - Extended Game State Type
# ==============================================================================


class TestExtendedGameStateType:
    """Tests for ExtendedGameStateType enum."""

    def test_all_states_defined(self) -> None:
        """Verify all expected states are defined."""
        expected_states = [
            "LOGIN",
            "ACCOUNT_CREATION",
            "MENU",
            "WORLD_MAP",
            "PLAYING",
            "PAUSED",
            "LOADING",
            "GAME_OVER",
            "DEVELOPER_CONSOLE",
        ]
        actual_states = [state.name for state in ExtendedGameStateType]
        for state in expected_states:
            assert state in actual_states

    def test_state_values(self) -> None:
        """Verify state values are lowercase strings."""
        assert ExtendedGameStateType.LOGIN.value == "login"
        assert ExtendedGameStateType.MENU.value == "menu"
        assert ExtendedGameStateType.PLAYING.value == "playing"
        assert ExtendedGameStateType.DEVELOPER_CONSOLE.value == "developer_console"


# ==============================================================================
# Test Classes - Exceptions
# ==============================================================================


class TestIntegrationExceptions:
    """Tests for integration exception classes."""

    def test_integration_error_is_exception(self) -> None:
        """IntegrationError is a base exception."""
        assert issubclass(IntegrationError, Exception)
        error = IntegrationError("Test error")
        assert str(error) == "Test error"

    def test_accounts_not_initialized_error(self) -> None:
        """AccountsNotInitializedError inherits from IntegrationError."""
        assert issubclass(AccountsNotInitializedError, IntegrationError)
        error = AccountsNotInitializedError("Not initialized")
        assert str(error) == "Not initialized"

    def test_login_required_error(self) -> None:
        """LoginRequiredError inherits from IntegrationError."""
        assert issubclass(LoginRequiredError, IntegrationError)
        error = LoginRequiredError("Login required")
        assert str(error) == "Login required"


# ==============================================================================
# Test Classes - Configuration
# ==============================================================================


class TestAccountsIntegrationConfig:
    """Tests for AccountsIntegrationConfig dataclass."""

    def test_default_config(self) -> None:
        """Default configuration uses sensible defaults."""
        config = AccountsIntegrationConfig()
        assert config.developer_console_key == pygame.K_F12
        assert config.require_login_for_menu is True
        assert config.auto_login_single_user is True
        assert config.show_login_on_startup is True
        assert config.show_role_based_menus is True
        assert config.enable_developer_console is True
        assert config.console_toggle_requires_developer is True
        assert config.logout_on_exit is False

    def test_custom_config(self) -> None:
        """Custom configuration values are applied."""
        config = AccountsIntegrationConfig(
            developer_console_key=pygame.K_F11,
            require_login_for_menu=False,
            auto_login_single_user=False,
            show_login_on_startup=False,
            enable_developer_console=False,
        )
        assert config.developer_console_key == pygame.K_F11
        assert config.require_login_for_menu is False
        assert config.auto_login_single_user is False
        assert config.show_login_on_startup is False
        assert config.enable_developer_console is False


# ==============================================================================
# Test Classes - User Context
# ==============================================================================


class TestUserContext:
    """Tests for UserContext dataclass."""

    def test_user_context_creation(self) -> None:
        """UserContext can be created with required fields."""
        context = UserContext(
            user_id="user_123",
            username="TestUser",
        )
        assert context.user_id == "user_123"
        assert context.username == "TestUser"
        assert context.is_guest is False
        assert context.is_developer is False
        assert context.is_admin is False
        assert context.roles == []
        assert context.permissions == set()
        assert context.session_id is None

    def test_user_context_with_roles(self) -> None:
        """UserContext can include role and permission data."""
        context = UserContext(
            user_id="user_456",
            username="DevUser",
            is_developer=True,
            is_admin=True,
            roles=["developer", "admin"],
            permissions={"debug.console", "admin.panel"},
        )
        assert context.is_developer is True
        assert context.is_admin is True
        assert "developer" in context.roles
        assert "debug.console" in context.permissions

    def test_user_context_guest(self) -> None:
        """UserContext can represent a guest user."""
        context = UserContext(
            user_id="guest_789",
            username="Guest_123",
            is_guest=True,
        )
        assert context.is_guest is True


# ==============================================================================
# Test Classes - Game Context
# ==============================================================================


class TestGameContext:
    """Tests for GameContext dataclass."""

    def test_default_game_context(self) -> None:
        """GameContext has appropriate defaults."""
        context = GameContext()
        assert context.user is None
        assert context.accounts_initialized is False
        assert context.developer_console_visible is False
        assert context.current_state == ExtendedGameStateType.LOGIN
        assert context.previous_state is None

    def test_is_logged_in_property(self) -> None:
        """is_logged_in reflects user presence."""
        context = GameContext()
        assert context.is_logged_in is False

        context.user = UserContext(user_id="test", username="Test")
        assert context.is_logged_in is True

    def test_is_developer_property(self) -> None:
        """is_developer reflects user developer status."""
        context = GameContext()
        assert context.is_developer is False

        context.user = UserContext(user_id="test", username="Test")
        assert context.is_developer is False

        context.user = UserContext(user_id="dev", username="Dev", is_developer=True)
        assert context.is_developer is True

    def test_is_admin_property(self) -> None:
        """is_admin reflects user admin status."""
        context = GameContext()
        assert context.is_admin is False

        context.user = UserContext(user_id="admin", username="Admin", is_admin=True)
        assert context.is_admin is True

    def test_has_permission(self) -> None:
        """has_permission checks user permissions."""
        context = GameContext()
        assert context.has_permission("test.permission") is False

        context.user = UserContext(
            user_id="test",
            username="Test",
            permissions={"test.permission", "other.perm"},
        )
        assert context.has_permission("test.permission") is True
        assert context.has_permission("missing.perm") is False


# ==============================================================================
# Test Classes - Accounts Event Handler
# ==============================================================================


class TestAccountsEventHandler:
    """Tests for AccountsEventHandler dataclass."""

    def test_default_event_handler(self) -> None:
        """Default event handler has no callbacks."""
        handler = AccountsEventHandler()
        assert handler.on_login is None
        assert handler.on_logout is None
        assert handler.on_account_created is None
        assert handler.on_achievement_unlocked is None
        assert handler.on_session_started is None
        assert handler.on_session_ended is None

    def test_event_handler_with_callbacks(
        self, event_handler: AccountsEventHandler
    ) -> None:
        """Event handler can have callbacks."""
        assert event_handler.on_login is not None
        assert event_handler.on_logout is not None
        assert event_handler.on_account_created is not None


# ==============================================================================
# Test Classes - Integration Initialization
# ==============================================================================


class TestIntegrationInitialization:
    """Tests for AccountsGameIntegration initialization."""

    def test_create_integration_default(self) -> None:
        """Integration can be created with defaults."""
        integration = AccountsGameIntegration()
        assert integration.is_initialized is False
        assert integration.config is not None
        assert integration.accounts_system is None
        assert integration.current_user is None
        assert integration.is_logged_in is False

    def test_create_integration_with_config(
        self, integration_config: AccountsIntegrationConfig
    ) -> None:
        """Integration can be created with custom config."""
        integration = AccountsGameIntegration(config=integration_config)
        assert integration.config == integration_config

    def test_create_integration_with_event_handler(
        self, event_handler: AccountsEventHandler
    ) -> None:
        """Integration can be created with event handler."""
        integration = AccountsGameIntegration(event_handler=event_handler)
        assert integration._event_handler == event_handler

    @pytest.mark.asyncio
    async def test_initialize_with_accounts_system(
        self,
        integration: AccountsGameIntegration,
        accounts_system: AccountsSystem,
    ) -> None:
        """Integration can be initialized with accounts system."""
        await integration.initialize(accounts_system)
        assert integration.is_initialized is True
        assert integration.accounts_system == accounts_system
        assert integration.game_context.accounts_initialized is True

    @pytest.mark.asyncio
    async def test_initialize_twice_warns(
        self,
        integration: AccountsGameIntegration,
        accounts_system: AccountsSystem,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Initializing twice logs a warning."""
        await integration.initialize(accounts_system)
        await integration.initialize(accounts_system)
        assert "already initialized" in caplog.text.lower()

    @pytest.mark.asyncio
    async def test_shutdown(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Integration can be shut down."""
        await initialized_integration.shutdown()
        assert initialized_integration.is_initialized is False


# ==============================================================================
# Test Classes - Login/Logout Flow
# ==============================================================================


class TestLoginLogoutFlow:
    """Tests for login and logout operations."""

    @pytest.mark.asyncio
    async def test_login_requires_initialization(
        self, integration: AccountsGameIntegration
    ) -> None:
        """Login fails if not initialized."""
        with pytest.raises(AccountsNotInitializedError):
            await integration.login("some_user_id")

    @pytest.mark.asyncio
    async def test_login_by_id(
        self,
        initialized_integration: AccountsGameIntegration,
    ) -> None:
        """User can login by ID."""
        # First create an account
        system = initialized_integration.accounts_system
        assert system is not None
        created_result = await system.create_account("TestUser")
        user_id = (
            created_result.user.id
            if hasattr(created_result, "user")
            else created_result.id
        )

        # Login
        user = await initialized_integration.login(user_id)
        assert user is not None
        assert user.id == user_id
        assert initialized_integration.is_logged_in is True
        assert initialized_integration.current_user == user

    @pytest.mark.asyncio
    async def test_login_by_username(
        self,
        initialized_integration: AccountsGameIntegration,
    ) -> None:
        """User can login by username."""
        # First create an account
        system = initialized_integration.accounts_system
        assert system is not None
        await system.create_account("LoginTest")

        # Login by username
        user = await initialized_integration.login_by_username("LoginTest")
        assert user is not None
        assert user.username == "LoginTest"
        assert initialized_integration.is_logged_in is True

    @pytest.mark.asyncio
    async def test_login_as_guest(
        self,
        initialized_integration: AccountsGameIntegration,
    ) -> None:
        """Guest user can login."""
        user = await initialized_integration.login_as_guest()
        assert user is not None
        assert user.is_guest is True
        assert initialized_integration.is_logged_in is True

    @pytest.mark.asyncio
    async def test_logout(
        self,
        initialized_integration: AccountsGameIntegration,
    ) -> None:
        """Logged in user can logout."""
        await initialized_integration.login_as_guest()
        assert initialized_integration.is_logged_in is True

        success = await initialized_integration.logout()
        assert success is True
        assert initialized_integration.is_logged_in is False
        assert initialized_integration.current_user is None

    @pytest.mark.asyncio
    async def test_logout_when_not_logged_in(
        self,
        initialized_integration: AccountsGameIntegration,
    ) -> None:
        """Logout when not logged in returns False."""
        success = await initialized_integration.logout()
        assert success is False

    @pytest.mark.asyncio
    async def test_login_calls_event_handler(
        self,
        integration_config: AccountsIntegrationConfig,
        event_handler: AccountsEventHandler,
        accounts_system: AccountsSystem,
    ) -> None:
        """Login triggers event handler callback."""
        integration = AccountsGameIntegration(
            config=integration_config,
            event_handler=event_handler,
        )
        await integration.initialize(accounts_system)

        await integration.login_as_guest()

        assert event_handler.on_login is not None
        event_handler.on_login.assert_called_once()

    @pytest.mark.asyncio
    async def test_logout_calls_event_handler(
        self,
        integration_config: AccountsIntegrationConfig,
        event_handler: AccountsEventHandler,
        accounts_system: AccountsSystem,
    ) -> None:
        """Logout triggers event handler callback."""
        integration = AccountsGameIntegration(
            config=integration_config,
            event_handler=event_handler,
        )
        await integration.initialize(accounts_system)

        await integration.login_as_guest()
        await integration.logout()

        assert event_handler.on_logout is not None
        event_handler.on_logout.assert_called_once()


# ==============================================================================
# Test Classes - State Management
# ==============================================================================


class TestStateManagement:
    """Tests for game state management."""

    def test_get_initial_state_with_login(
        self, integration: AccountsGameIntegration
    ) -> None:
        """Initial state is LOGIN when show_login_on_startup is True."""
        state = integration.get_initial_state()
        assert state == ExtendedGameStateType.LOGIN

    def test_get_initial_state_without_login(self) -> None:
        """Initial state is MENU when show_login_on_startup is False."""
        config = AccountsIntegrationConfig(show_login_on_startup=False)
        integration = AccountsGameIntegration(config=config)
        state = integration.get_initial_state()
        assert state == ExtendedGameStateType.MENU

    def test_transition_to(self, integration: AccountsGameIntegration) -> None:
        """Can transition between states."""
        integration.transition_to(ExtendedGameStateType.MENU)
        assert integration.game_context.current_state == ExtendedGameStateType.MENU
        assert integration.game_context.previous_state == ExtendedGameStateType.LOGIN

    def test_push_state(self, integration: AccountsGameIntegration) -> None:
        """Can push states onto stack."""
        integration.push_state(ExtendedGameStateType.PAUSED)
        assert integration.game_context.current_state == ExtendedGameStateType.PAUSED
        assert integration._state_stack == [ExtendedGameStateType.LOGIN]

    def test_pop_state(self, integration: AccountsGameIntegration) -> None:
        """Can pop states from stack."""
        integration.push_state(ExtendedGameStateType.PAUSED)
        state = integration.pop_state()
        assert state == ExtendedGameStateType.LOGIN
        assert integration.game_context.current_state == ExtendedGameStateType.LOGIN

    def test_pop_state_empty_stack(self, integration: AccountsGameIntegration) -> None:
        """Pop returns None for empty stack."""
        state = integration.pop_state()
        assert state is None

    @pytest.mark.asyncio
    async def test_login_transitions_to_menu(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Login transitions state to MENU."""
        await initialized_integration.login_as_guest()
        assert (
            initialized_integration.game_context.current_state
            == ExtendedGameStateType.MENU
        )

    @pytest.mark.asyncio
    async def test_logout_transitions_to_login(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Logout transitions state to LOGIN."""
        await initialized_integration.login_as_guest()
        await initialized_integration.logout()
        assert (
            initialized_integration.game_context.current_state
            == ExtendedGameStateType.LOGIN
        )


# ==============================================================================
# Test Classes - Event Handling
# ==============================================================================


class TestEventHandling:
    """Tests for pygame event handling."""

    @pytest.mark.asyncio
    async def test_f12_toggle_denied_without_developer(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """F12 is denied when not logged in as developer."""
        # Login as regular user (guest)
        await initialized_integration.login_as_guest()

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12)
        consumed = initialized_integration.handle_event(event)

        assert consumed is False
        assert initialized_integration.developer_console_visible is False

    @pytest.mark.asyncio
    async def test_f12_toggle_allowed_without_developer_requirement(
        self, accounts_system: AccountsSystem
    ) -> None:
        """F12 works when developer requirement disabled."""
        config = AccountsIntegrationConfig(
            enable_developer_console=True,
            console_toggle_requires_developer=False,
        )
        integration = AccountsGameIntegration(config=config)
        await integration.initialize(accounts_system)
        await integration.login_as_guest()

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12)
        consumed = integration.handle_event(event)

        assert consumed is True
        assert integration.developer_console_visible is True

    def test_console_toggle_disabled(self) -> None:
        """F12 ignored when developer console disabled."""
        config = AccountsIntegrationConfig(enable_developer_console=False)
        integration = AccountsGameIntegration(config=config)

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12)
        consumed = integration.handle_event(event)

        assert consumed is False

    def test_non_f12_key_not_consumed(
        self, integration: AccountsGameIntegration
    ) -> None:
        """Non-F12 key events are not consumed."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
        consumed = integration.handle_event(event)
        assert consumed is False


# ==============================================================================
# Test Classes - User Context Updates
# ==============================================================================


class TestUserContextUpdates:
    """Tests for user context management."""

    @pytest.mark.asyncio
    async def test_update_user_context_after_login(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """User context is updated after login."""
        await initialized_integration.login_as_guest()
        context = initialized_integration.game_context

        assert context.user is not None
        assert context.user.is_guest is True
        assert context.is_logged_in is True

    @pytest.mark.asyncio
    async def test_user_context_cleared_after_logout(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """User context is cleared after logout."""
        await initialized_integration.login_as_guest()
        await initialized_integration.logout()

        context = initialized_integration.game_context
        assert context.user is None
        assert context.is_logged_in is False

    def test_update_user_context_when_not_logged_in(
        self, integration: AccountsGameIntegration
    ) -> None:
        """User context update handles not logged in state."""
        integration.update_user_context()
        assert integration.game_context.user is None


# ==============================================================================
# Test Classes - Menu Integration
# ==============================================================================


class TestMenuIntegration:
    """Tests for role-based menu integration."""

    @pytest.mark.asyncio
    async def test_get_menu_for_current_user_not_logged_in(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Returns None when not logged in."""
        menu = await initialized_integration.get_menu_for_current_user()
        assert menu is None

    def test_get_menu_sync_not_logged_in(
        self, integration: AccountsGameIntegration
    ) -> None:
        """Sync menu access returns None when not logged in."""
        menu = integration.get_menu_for_current_user_sync()
        assert menu is None

    @pytest.mark.asyncio
    async def test_get_menu_disabled(self, accounts_system: AccountsSystem) -> None:
        """Returns None when role-based menus disabled."""
        config = AccountsIntegrationConfig(show_role_based_menus=False)
        integration = AccountsGameIntegration(config=config)
        await integration.initialize(accounts_system)
        await integration.login_as_guest()

        menu = await integration.get_menu_for_current_user()
        assert menu is None


# ==============================================================================
# Test Classes - Update and Render
# ==============================================================================


class TestUpdateAndRender:
    """Tests for update and render methods."""

    def test_update_not_initialized(self, integration: AccountsGameIntegration) -> None:
        """Update does nothing when not initialized."""
        # Should not raise
        integration.update(0.016)

    @pytest.mark.asyncio
    async def test_update_initialized(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Update runs without error when initialized."""
        initialized_integration.update(0.016)

    def test_render_not_initialized(self, integration: AccountsGameIntegration) -> None:
        """Render does nothing when not initialized."""
        surface = MagicMock()
        integration.render(surface)
        # Should not call any surface methods
        surface.blit.assert_not_called()

    @pytest.mark.asyncio
    async def test_render_initialized(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Render runs without error when initialized."""
        surface = MagicMock()
        initialized_integration.render(surface)


# ==============================================================================
# Test Classes - Factory Function
# ==============================================================================


class TestFactoryFunction:
    """Tests for create_accounts_integration factory."""

    def test_create_accounts_integration_default(self) -> None:
        """Factory creates default integration."""
        integration = create_accounts_integration()
        assert integration is not None
        assert isinstance(integration, AccountsGameIntegration)

    def test_create_accounts_integration_with_config(
        self, integration_config: AccountsIntegrationConfig
    ) -> None:
        """Factory accepts custom config."""
        integration = create_accounts_integration(config=integration_config)
        assert integration.config == integration_config

    def test_create_accounts_integration_with_handler(
        self, event_handler: AccountsEventHandler
    ) -> None:
        """Factory accepts event handler."""
        integration = create_accounts_integration(event_handler=event_handler)
        assert integration._event_handler == event_handler


# ==============================================================================
# Test Classes - String Representations
# ==============================================================================


class TestStringRepresentations:
    """Tests for string representations."""

    def test_integration_str(self, integration: AccountsGameIntegration) -> None:
        """String representation shows initialized status."""
        assert "initialized=False" in str(integration)

    @pytest.mark.asyncio
    async def test_integration_str_initialized(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """String representation shows initialized status."""
        assert "initialized=True" in str(initialized_integration)

    def test_integration_repr(self, integration: AccountsGameIntegration) -> None:
        """Detailed representation shows all state."""
        repr_str = repr(integration)
        assert "AccountsGameIntegration" in repr_str
        assert "initialized=False" in repr_str
        assert "logged_in=False" in repr_str


# ==============================================================================
# Test Classes - Full Integration Scenarios
# ==============================================================================


class TestFullIntegrationScenarios:
    """End-to-end integration tests for complete user flows."""

    @pytest.mark.asyncio
    async def test_full_user_lifecycle(self, tmp_path: Path) -> None:
        """Test complete user lifecycle: create → login → play → logout."""
        # Setup
        system = await create_test_accounts_system(tmp_path, enable_audit_logging=False)
        integration = create_accounts_integration()
        await integration.initialize(system)

        try:
            # Verify initial state
            assert integration.game_context.current_state == ExtendedGameStateType.LOGIN
            assert not integration.is_logged_in

            # Create account via accounts system
            created_result = await system.create_account("Player1")
            user_id = (
                created_result.user.id
                if hasattr(created_result, "user")
                else created_result.id
            )

            # Login
            await integration.login(user_id)
            assert integration.is_logged_in
            assert integration.game_context.current_state == ExtendedGameStateType.MENU
            assert integration.game_context.user is not None
            assert integration.game_context.user.username == "Player1"

            # Simulate playing (transition states)
            integration.transition_to(ExtendedGameStateType.PLAYING)
            assert (
                integration.game_context.current_state == ExtendedGameStateType.PLAYING
            )

            # Pause game
            integration.push_state(ExtendedGameStateType.PAUSED)
            assert (
                integration.game_context.current_state == ExtendedGameStateType.PAUSED
            )

            # Resume
            integration.pop_state()
            assert (
                integration.game_context.current_state == ExtendedGameStateType.PLAYING
            )

            # Return to menu
            integration.transition_to(ExtendedGameStateType.MENU)

            # Logout
            await integration.logout()
            assert not integration.is_logged_in
            assert integration.game_context.current_state == ExtendedGameStateType.LOGIN
            assert integration.game_context.user is None

        finally:
            await integration.shutdown()
            await system.shutdown()

    @pytest.mark.asyncio
    async def test_guest_mode_flow(self, tmp_path: Path) -> None:
        """Test guest user flow."""
        system = await create_test_accounts_system(tmp_path, enable_audit_logging=False)
        integration = create_accounts_integration()
        await integration.initialize(system)

        try:
            # Login as guest
            user = await integration.login_as_guest()
            assert user.is_guest is True
            assert integration.is_logged_in
            assert integration.game_context.user is not None
            assert integration.game_context.user.is_guest is True

            # Guest can play
            integration.transition_to(ExtendedGameStateType.PLAYING)
            assert (
                integration.game_context.current_state == ExtendedGameStateType.PLAYING
            )

            # Logout
            await integration.logout()
            assert not integration.is_logged_in

        finally:
            await integration.shutdown()
            await system.shutdown()

    @pytest.mark.asyncio
    async def test_multiple_users_sequence(self, tmp_path: Path) -> None:
        """Test switching between multiple users."""
        system = await create_test_accounts_system(tmp_path, enable_audit_logging=False)
        integration = create_accounts_integration()
        await integration.initialize(system)

        try:
            # Create two users
            result1 = await system.create_account("User1")
            result2 = await system.create_account("User2")
            user1_id = result1.user.id if hasattr(result1, "user") else result1.id
            user2_id = result2.user.id if hasattr(result2, "user") else result2.id

            # Login as User1
            await integration.login(user1_id)
            assert integration.game_context.user is not None
            assert integration.game_context.user.username == "User1"

            # Logout
            await integration.logout()

            # Login as User2
            await integration.login(user2_id)
            assert integration.game_context.user is not None
            assert integration.game_context.user.username == "User2"

            await integration.logout()

        finally:
            await integration.shutdown()
            await system.shutdown()


# ==============================================================================
# Test Classes - Edge Cases
# ==============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_login_invalid_user_id(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Login with invalid user ID raises error."""
        with pytest.raises(LoginRequiredError):
            await initialized_integration.login("nonexistent_user_id")

    @pytest.mark.asyncio
    async def test_login_by_invalid_username(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Login with invalid username raises error."""
        with pytest.raises(LoginRequiredError):
            await initialized_integration.login_by_username("NonexistentUser")

    @pytest.mark.asyncio
    async def test_double_login_requires_logout(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Second login while already logged in requires logout first."""
        await initialized_integration.login_as_guest()
        first_user = initialized_integration.current_user

        # Create another account
        system = initialized_integration.accounts_system
        assert system is not None
        result = await system.create_account("SecondUser")
        second_user_id = result.user.id if hasattr(result, "user") else result.id

        # Attempting to login while already logged in raises error
        with pytest.raises(LoginRequiredError, match="already logged in"):
            await initialized_integration.login(second_user_id)

        # First user should still be logged in
        assert initialized_integration.current_user == first_user

    @pytest.mark.asyncio
    async def test_login_switch_users(
        self, initialized_integration: AccountsGameIntegration
    ) -> None:
        """Can switch users by logging out then logging in as another."""
        await initialized_integration.login_as_guest()
        first_user = initialized_integration.current_user

        # Create another account
        system = initialized_integration.accounts_system
        assert system is not None
        result = await system.create_account("SecondUser")
        second_user_id = result.user.id if hasattr(result, "user") else result.id

        # Logout first, then login as second user
        await initialized_integration.logout()
        await initialized_integration.login(second_user_id)
        assert initialized_integration.current_user != first_user
        assert initialized_integration.current_user is not None
        assert initialized_integration.current_user.username == "SecondUser"

    def test_get_game_context_returns_same_object(
        self, integration: AccountsGameIntegration
    ) -> None:
        """get_game_context returns the same object each time."""
        context1 = integration.get_game_context()
        context2 = integration.get_game_context()
        assert context1 is context2

    @pytest.mark.asyncio
    async def test_shutdown_without_logout(
        self, accounts_system: AccountsSystem
    ) -> None:
        """Shutdown without explicit logout should work."""
        integration = AccountsGameIntegration()
        await integration.initialize(accounts_system)
        await integration.login_as_guest()

        # Shutdown without logout (logout_on_exit=False by default)
        await integration.shutdown()
        assert not integration.is_initialized

    @pytest.mark.asyncio
    async def test_shutdown_with_logout_on_exit(self, tmp_path: Path) -> None:
        """Shutdown with logout_on_exit logs out user."""
        system = await create_test_accounts_system(tmp_path, enable_audit_logging=False)
        config = AccountsIntegrationConfig(logout_on_exit=True)
        integration = AccountsGameIntegration(config=config)

        await integration.initialize(system)
        await integration.login_as_guest()

        # Shutdown should trigger logout
        await integration.shutdown()
        # Note: User context is cleared during shutdown
