"""GameApplication integration for the accounts system.

This module provides the integration layer between the accounts system
and the main GameApplication class, including:
- AccountsGameIntegration class for managing accounts within the game
- Extended game state types with LOGIN state
- Event handlers for account lifecycle events
- Developer console key binding (F12)
- Role-based menu display logic

Example:
    ```python
    from kaiju_guardians.accounts.integration import (
        AccountsGameIntegration,
        create_accounts_integration,
    )

    # In GameApplication.__init__
    self.accounts_integration = create_accounts_integration()

    # In GameApplication.initialize
    await self.accounts_integration.initialize()

    # In GameApplication._update
    self.accounts_integration.update(delta_time)

    # In GameApplication._render
    self.accounts_integration.render(surface)

    # In GameApplication.shutdown
    await self.accounts_integration.shutdown()
    ```

Implementation Notes (2025-12-31):
    - Phase 8.3 of the accounts system implementation
    - Provides non-invasive integration via composition pattern
    - Supports gradual migration from existing menu system
    - F12 toggles developer console (when logged in as developer)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Any, Callable

# Optional pygame import for key constants
try:
    import pygame

    PYGAME_AVAILABLE = True
except ImportError:
    pygame = None  # type: ignore
    PYGAME_AVAILABLE = False

if TYPE_CHECKING:
    from pygame import Surface
    from pygame.event import Event as PygameEvent

    from kaiju_guardians.accounts.models import User
    from kaiju_guardians.accounts.system import AccountsSystem
    from kaiju_guardians.core.events import EventBus

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Extended Game State Types
# ==============================================================================


class ExtendedGameStateType(Enum):
    """Extended game application states including login flow.

    This extends the base GameStateType with account-related states.

    Attributes:
        LOGIN: User selection / login screen
        ACCOUNT_CREATION: New account creation screen
        MENU: Main menu (after login)
        WORLD_MAP: World map / zone selection
        PLAYING: Active gameplay
        PAUSED: Game is paused
        LOADING: Loading screen
        GAME_OVER: Game over screen
        DEVELOPER_CONSOLE: Developer console is active
    """

    LOGIN = "login"
    ACCOUNT_CREATION = "account_creation"
    MENU = "menu"
    WORLD_MAP = "world_map"
    PLAYING = "playing"
    PAUSED = "paused"
    LOADING = "loading"
    GAME_OVER = "game_over"
    DEVELOPER_CONSOLE = "developer_console"


# ==============================================================================
# Exceptions
# ==============================================================================


class IntegrationError(Exception):
    """Base exception for accounts integration errors."""

    pass


class AccountsNotInitializedError(IntegrationError):
    """Raised when accounts system is not initialized."""

    pass


class LoginRequiredError(IntegrationError):
    """Raised when operation requires logged-in user."""

    pass


# ==============================================================================
# Configuration
# ==============================================================================


# Default F12 key code (pygame.K_F12 = 293)
_DEFAULT_CONSOLE_KEY = 293


@dataclass
class AccountsIntegrationConfig:
    """Configuration for accounts integration.

    Attributes:
        developer_console_key: Key to toggle developer console (default F12 = 293)
        require_login_for_menu: Whether login is required to access menu
        auto_login_single_user: Auto-login if only one user account exists
        show_login_on_startup: Show login screen on game startup
        show_role_based_menus: Use role-based menu display
        enable_developer_console: Enable developer console feature
        console_toggle_requires_developer: Require developer role to toggle
        logout_on_exit: Log out user when exiting to menu
    """

    developer_console_key: int = _DEFAULT_CONSOLE_KEY
    require_login_for_menu: bool = True
    auto_login_single_user: bool = True
    show_login_on_startup: bool = True
    show_role_based_menus: bool = True
    enable_developer_console: bool = True
    console_toggle_requires_developer: bool = True
    logout_on_exit: bool = False


# ==============================================================================
# Context Classes
# ==============================================================================


@dataclass
class UserContext:
    """Context information about the current user.

    Attributes:
        user_id: The user's unique ID
        username: The user's display name
        is_guest: Whether user is a guest account
        is_developer: Whether user has developer privileges
        is_admin: Whether user has admin privileges
        roles: List of role names assigned to user
        permissions: Set of permission strings
        login_time: When the user logged in
        session_id: Current session ID
    """

    user_id: str
    username: str
    is_guest: bool = False
    is_developer: bool = False
    is_admin: bool = False
    roles: list[str] = field(default_factory=list)
    permissions: set[str] = field(default_factory=set)
    login_time: datetime = field(default_factory=_utcnow)
    session_id: str | None = None


@dataclass
class GameContext:
    """Extended game context with user information.

    This class provides a context object that can be passed to various
    game systems to provide user and account information.

    Attributes:
        user: Current user context (None if not logged in)
        accounts_initialized: Whether accounts system is ready
        developer_console_visible: Whether dev console is shown
        current_state: Current extended game state
        previous_state: Previous extended game state
    """

    user: UserContext | None = None
    accounts_initialized: bool = False
    developer_console_visible: bool = False
    current_state: ExtendedGameStateType = ExtendedGameStateType.LOGIN
    previous_state: ExtendedGameStateType | None = None

    @property
    def is_logged_in(self) -> bool:
        """Check if a user is currently logged in."""
        return self.user is not None

    @property
    def is_developer(self) -> bool:
        """Check if current user is a developer."""
        return self.user is not None and self.user.is_developer

    @property
    def is_admin(self) -> bool:
        """Check if current user is an admin."""
        return self.user is not None and self.user.is_admin

    def has_permission(self, permission: str) -> bool:
        """Check if current user has a specific permission."""
        if self.user is None:
            return False
        return permission in self.user.permissions


# ==============================================================================
# Event Handler
# ==============================================================================


@dataclass
class AccountsEventHandler:
    """Handler for accounts system events.

    This class manages callbacks for various account events and
    provides hooks for the game application to respond to login,
    logout, and other account-related events.

    Attributes:
        on_login: Callback when user logs in
        on_logout: Callback when user logs out
        on_account_created: Callback when new account created
        on_achievement_unlocked: Callback when achievement unlocked
        on_session_started: Callback when session starts
        on_session_ended: Callback when session ends
    """

    on_login: Callable[[User], None] | None = None
    on_logout: Callable[[User], None] | None = None
    on_account_created: Callable[[User], None] | None = None
    on_achievement_unlocked: Callable[[str, str], None] | None = None
    on_session_started: Callable[[str], None] | None = None
    on_session_ended: Callable[[str, float], None] | None = None


# ==============================================================================
# Main Integration Class
# ==============================================================================


class AccountsGameIntegration:
    """Integrates the accounts system with GameApplication.

    This class provides the bridge between the accounts system and the
    main game application. It manages:
    - Login flow and state transitions
    - Developer console toggle (F12)
    - Role-based menu display
    - User context for game systems
    - Event handling for account lifecycle

    Example:
        ```python
        # Create integration
        integration = AccountsGameIntegration(config=AccountsIntegrationConfig())

        # Initialize with accounts system
        await integration.initialize(accounts_system)

        # In game loop
        integration.handle_event(pygame_event)
        integration.update(delta_time)
        integration.render(screen)

        # Get user context for game logic
        context = integration.get_game_context()
        if context.is_developer:
            show_debug_info()

        # Shutdown
        await integration.shutdown()
        ```
    """

    def __init__(
        self,
        config: AccountsIntegrationConfig | None = None,
        event_handler: AccountsEventHandler | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        """Initialize the accounts integration.

        Args:
            config: Integration configuration settings.
            event_handler: Optional event handler with callbacks.
            event_bus: Optional game event bus for event publishing.
        """
        self._config = config or AccountsIntegrationConfig()
        self._event_handler = event_handler or AccountsEventHandler()
        self._event_bus = event_bus

        # State
        self._accounts_system: AccountsSystem | None = None
        self._initialized: bool = False
        self._game_context = GameContext()
        self._developer_console_visible: bool = False

        # State transition tracking
        self._state_stack: list[ExtendedGameStateType] = []

        # Login screen callback tracking
        self._pending_login_callback: Callable[[User], None] | None = None
        self._pending_logout_callback: Callable[[], None] | None = None

        logger.debug("AccountsGameIntegration created")

    # --------------------------------------------------------------------------
    # Properties
    # --------------------------------------------------------------------------

    @property
    def config(self) -> AccountsIntegrationConfig:
        """Get the integration configuration."""
        return self._config

    @property
    def is_initialized(self) -> bool:
        """Check if the integration is initialized."""
        return self._initialized

    @property
    def accounts_system(self) -> AccountsSystem | None:
        """Get the accounts system (if initialized)."""
        return self._accounts_system

    @property
    def current_user(self) -> User | None:
        """Get the currently logged in user."""
        if self._accounts_system is None:
            return None
        return self._accounts_system.current_user

    @property
    def is_logged_in(self) -> bool:
        """Check if a user is logged in."""
        return self.current_user is not None

    @property
    def game_context(self) -> GameContext:
        """Get the current game context."""
        return self._game_context

    @property
    def developer_console_visible(self) -> bool:
        """Check if developer console is visible."""
        return self._developer_console_visible

    # --------------------------------------------------------------------------
    # Lifecycle Methods
    # --------------------------------------------------------------------------

    async def initialize(
        self,
        accounts_system: AccountsSystem | None = None,
        *,
        ui_manager: Any | None = None,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> None:
        """Initialize the accounts integration.

        This method sets up the accounts system and prepares the
        integration for use. If no accounts_system is provided, a new
        one will be created and initialized.

        Args:
            accounts_system: Optional pre-configured AccountsSystem.
            ui_manager: pygame_gui UIManager for UI screens.
            resolution: Screen resolution for UI components.

        Raises:
            IntegrationError: If initialization fails.
        """
        if self._initialized:
            logger.warning("Accounts integration already initialized")
            return

        try:
            logger.info("Initializing accounts integration...")

            # Use provided system or create new one
            if accounts_system is not None:
                self._accounts_system = accounts_system
            else:
                # Create and initialize a new accounts system
                from kaiju_guardians.accounts import (
                    AccountsConfig,
                    AccountsSystem,
                )

                self._accounts_system = AccountsSystem(
                    config=AccountsConfig(),
                    event_bus=self._event_bus,
                )
                await self._accounts_system.initialize(
                    initialize_ui=ui_manager is not None,
                    ui_manager=ui_manager,
                    resolution=resolution,
                )

            # Register event listeners
            self._register_event_listeners()

            # Update game context
            self._game_context.accounts_initialized = True
            if self._config.show_login_on_startup:
                self._game_context.current_state = ExtendedGameStateType.LOGIN

            self._initialized = True
            logger.info("Accounts integration initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize accounts integration: {e}")
            raise IntegrationError(f"Initialization failed: {e}") from e

    async def shutdown(self) -> None:
        """Shutdown the accounts integration.

        This method properly cleans up resources and optionally logs
        out the current user.
        """
        if not self._initialized:
            return

        logger.info("Shutting down accounts integration...")

        try:
            # Logout if configured
            if self._config.logout_on_exit and self.is_logged_in:
                await self.logout()

            # Shutdown accounts system if we own it
            if self._accounts_system is not None:
                await self._accounts_system.shutdown()

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

        self._initialized = False
        logger.info("Accounts integration shutdown complete")

    # --------------------------------------------------------------------------
    # Login/Logout Methods
    # --------------------------------------------------------------------------

    async def login(
        self,
        user_id: str,
        *,
        pin: str | None = None,
    ) -> User:
        """Login a user.

        Args:
            user_id: The ID of the user to login.
            pin: Optional PIN for protected accounts.

        Returns:
            The logged in User object.

        Raises:
            AccountsNotInitializedError: If accounts system not ready.
            LoginRequiredError: On login failure.
        """
        self._require_initialized()

        if self._accounts_system is None:
            raise AccountsNotInitializedError("Accounts system not available")

        try:
            user = await self._accounts_system.login(user_id, pin=pin)
            self._on_user_logged_in(user)
            return user
        except Exception as e:
            logger.error(f"Login failed for user {user_id}: {e}")
            raise LoginRequiredError(f"Login failed: {e}") from e

    async def login_by_username(
        self,
        username: str,
        *,
        pin: str | None = None,
    ) -> User:
        """Login a user by username.

        Args:
            username: The username to login.
            pin: Optional PIN for protected accounts.

        Returns:
            The logged in User object.
        """
        self._require_initialized()

        if self._accounts_system is None:
            raise AccountsNotInitializedError("Accounts system not available")

        try:
            user = await self._accounts_system.login_by_username(username, pin=pin)
            self._on_user_logged_in(user)
            return user
        except Exception as e:
            logger.error(f"Login failed for username {username}: {e}")
            raise LoginRequiredError(f"Login failed: {e}") from e

    async def login_as_guest(self) -> User:
        """Login as a guest user.

        Returns:
            The guest User object.
        """
        self._require_initialized()

        if self._accounts_system is None:
            raise AccountsNotInitializedError("Accounts system not available")

        try:
            user = await self._accounts_system.login_as_guest()
            self._on_user_logged_in(user)
            return user
        except Exception as e:
            logger.error(f"Guest login failed: {e}")
            raise LoginRequiredError(f"Guest login failed: {e}") from e

    async def logout(self) -> bool:
        """Logout the current user.

        Returns:
            True if logout was successful.
        """
        if not self.is_logged_in:
            return False

        current_user = self.current_user
        if self._accounts_system is None or current_user is None:
            return False

        try:
            success = await self._accounts_system.logout()
            if success:
                self._on_user_logged_out(current_user)
            return success
        except Exception as e:
            logger.error(f"Logout failed: {e}")
            return False

    # --------------------------------------------------------------------------
    # State Management
    # --------------------------------------------------------------------------

    def get_initial_state(self) -> ExtendedGameStateType:
        """Get the initial game state based on configuration.

        Returns:
            LOGIN if login required, MENU otherwise.
        """
        if self._config.show_login_on_startup:
            return ExtendedGameStateType.LOGIN
        return ExtendedGameStateType.MENU

    def transition_to(self, new_state: ExtendedGameStateType) -> None:
        """Transition to a new game state.

        Args:
            new_state: The target state.
        """
        old_state = self._game_context.current_state
        self._game_context.previous_state = old_state
        self._game_context.current_state = new_state

        logger.debug(f"State transition: {old_state.value} -> {new_state.value}")

    def push_state(self, new_state: ExtendedGameStateType) -> None:
        """Push current state and transition to new state.

        This allows returning to the previous state later.

        Args:
            new_state: The target state.
        """
        self._state_stack.append(self._game_context.current_state)
        self.transition_to(new_state)

    def pop_state(self) -> ExtendedGameStateType | None:
        """Pop and return to the previous state.

        Returns:
            The state that was returned to, or None if stack empty.
        """
        if not self._state_stack:
            return None

        previous_state = self._state_stack.pop()
        self.transition_to(previous_state)
        return previous_state

    # --------------------------------------------------------------------------
    # Event Handling
    # --------------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle pygame events for accounts integration.

        This method should be called from GameApplication's event loop.
        It handles:
        - F12 key for developer console toggle
        - Login/logout related events

        Args:
            event: The pygame event to handle.

        Returns:
            True if the event was consumed.
        """
        if event.type == pygame.KEYDOWN:
            # Developer console toggle (F12)
            if event.key == self._config.developer_console_key:
                return self._handle_developer_console_toggle()

        return False

    def _handle_developer_console_toggle(self) -> bool:
        """Handle developer console toggle request.

        Returns:
            True if the toggle was handled.
        """
        if not self._config.enable_developer_console:
            return False

        # Check if developer role required
        if self._config.console_toggle_requires_developer:
            if not self._game_context.is_developer:
                logger.debug("Developer console toggle denied - not developer")
                return False

        # Toggle console visibility
        self._developer_console_visible = not self._developer_console_visible
        self._game_context.developer_console_visible = self._developer_console_visible

        # Update state if console shown
        if self._developer_console_visible:
            self.push_state(ExtendedGameStateType.DEVELOPER_CONSOLE)
        else:
            self.pop_state()

        logger.info(
            f"Developer console {'shown' if self._developer_console_visible else 'hidden'}"
        )
        return True

    # --------------------------------------------------------------------------
    # Update and Render
    # --------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update the accounts integration.

        This method should be called from GameApplication's update loop.

        Args:
            delta_time: Time since last update in seconds.
        """
        if not self._initialized:
            return

        # Update developer console if visible
        if self._developer_console_visible:
            if self._accounts_system and self._accounts_system.developer_console:
                # Developer console update would go here
                pass

    def render(self, surface: pygame.Surface) -> None:
        """Render accounts-related UI components.

        This method should be called from GameApplication's render loop.
        It renders:
        - Developer console (if visible)
        - Debug overlays (if enabled)

        Args:
            surface: The surface to render to.
        """
        if not self._initialized:
            return

        # Render developer console if visible
        if self._developer_console_visible:
            if self._accounts_system:
                try:
                    console = self._accounts_system.developer_console
                    if console and hasattr(console, "render"):
                        console.render(surface)
                except Exception as e:
                    logger.error(f"Error rendering developer console: {e}")

    # --------------------------------------------------------------------------
    # Menu Integration
    # --------------------------------------------------------------------------

    async def get_menu_for_current_user(self) -> Any | None:
        """Get the appropriate menu for the current user.

        Returns the role-based menu matching the current user's role.

        Returns:
            The appropriate menu instance, or None.
        """
        if not self._config.show_role_based_menus:
            return None

        if self._accounts_system is None:
            return None

        try:
            menu_manager = self._accounts_system.menu_manager
            if menu_manager:
                return await menu_manager.get_menu_for_user(self.current_user)
        except Exception as e:
            logger.error(f"Error getting menu for user: {e}")

        return None

    def get_menu_for_current_user_sync(self) -> Any | None:
        """Get the appropriate menu synchronously.

        This is a convenience method for non-async contexts.

        Returns:
            The appropriate menu instance, or None.
        """
        if not self._config.show_role_based_menus:
            return None

        if self._accounts_system is None:
            return None

        try:
            menu_manager = self._accounts_system.menu_manager
            if menu_manager and hasattr(menu_manager, "get_menu_for_user_sync"):
                user = self.current_user
                if user:
                    return menu_manager.get_menu_for_user_sync(user)
        except Exception as e:
            logger.error(f"Error getting menu for user: {e}")

        return None

    # --------------------------------------------------------------------------
    # User Context Methods
    # --------------------------------------------------------------------------

    def get_game_context(self) -> GameContext:
        """Get the current game context.

        This returns a context object with user information that can be
        passed to game systems.

        Returns:
            The current game context.
        """
        return self._game_context

    def update_user_context(self) -> None:
        """Update the user context from the accounts system.

        This should be called after login/logout or permission changes.
        """
        if self._accounts_system is None or not self.is_logged_in:
            self._game_context.user = None
            return

        user = self.current_user
        if user is None:
            self._game_context.user = None
            return

        # Build user context
        session = self._accounts_system.current_session
        user_context = UserContext(
            user_id=user.id,
            username=user.username,
            is_guest=user.is_guest,
            is_developer=user.is_developer,
            is_admin=False,  # Will be updated below
            login_time=session.started_at if session else _utcnow(),
            session_id=session.id if session else None,
        )

        # Update permissions asynchronously would be ideal, but for
        # sync access we'll check basic properties
        # In practice, these should be cached by the permission service

        self._game_context.user = user_context

    # --------------------------------------------------------------------------
    # Event Handlers
    # --------------------------------------------------------------------------

    def _on_user_logged_in(self, user: User) -> None:
        """Handle user login event.

        Args:
            user: The user that logged in.
        """
        logger.info(f"User logged in: {user.username}")

        # Update context
        self.update_user_context()

        # Transition to menu state
        self.transition_to(ExtendedGameStateType.MENU)

        # Call handler callback
        if self._event_handler.on_login:
            try:
                self._event_handler.on_login(user)
            except Exception as e:
                logger.error(f"Error in on_login handler: {e}")

    def _on_user_logged_out(self, user: User) -> None:
        """Handle user logout event.

        Args:
            user: The user that logged out.
        """
        logger.info(f"User logged out: {user.username}")

        # Clear context
        self._game_context.user = None

        # Transition to login state
        self.transition_to(ExtendedGameStateType.LOGIN)

        # Hide developer console
        self._developer_console_visible = False
        self._game_context.developer_console_visible = False

        # Call handler callback
        if self._event_handler.on_logout:
            try:
                self._event_handler.on_logout(user)
            except Exception as e:
                logger.error(f"Error in on_logout handler: {e}")

    def _register_event_listeners(self) -> None:
        """Register listeners with the accounts system."""
        if self._accounts_system is None:
            return

        # Add listener for system events
        from kaiju_guardians.accounts.system import AccountsSystemEvent

        def handle_accounts_event(event: AccountsSystemEvent) -> None:
            """Handle accounts system events."""
            from kaiju_guardians.accounts.system import AccountsEventType

            try:
                if event.event_type == AccountsEventType.ACHIEVEMENT_UNLOCKED:
                    if self._event_handler.on_achievement_unlocked:
                        self._event_handler.on_achievement_unlocked(
                            event.user_id or "",
                            event.data.get("achievement_id", ""),
                        )
                elif event.event_type == AccountsEventType.SESSION_STARTED:
                    if self._event_handler.on_session_started:
                        self._event_handler.on_session_started(
                            event.data.get("session_id", ""),
                        )
                elif event.event_type == AccountsEventType.SESSION_ENDED:
                    if self._event_handler.on_session_ended:
                        self._event_handler.on_session_ended(
                            event.data.get("session_id", ""),
                            event.data.get("playtime_seconds", 0.0),
                        )
            except Exception as e:
                logger.error(f"Error handling accounts event: {e}")

        self._accounts_system.add_event_listener(handle_accounts_event)

    # --------------------------------------------------------------------------
    # Helper Methods
    # --------------------------------------------------------------------------

    def _require_initialized(self) -> None:
        """Ensure the integration is initialized.

        Raises:
            AccountsNotInitializedError: If not initialized.
        """
        if not self._initialized:
            raise AccountsNotInitializedError(
                "Accounts integration not initialized. Call initialize() first."
            )

    # --------------------------------------------------------------------------
    # String Representation
    # --------------------------------------------------------------------------

    def __str__(self) -> str:
        """String representation."""
        return f"AccountsGameIntegration(initialized={self._initialized})"

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (
            f"AccountsGameIntegration("
            f"initialized={self._initialized}, "
            f"logged_in={self.is_logged_in}, "
            f"state={self._game_context.current_state.value})"
        )


# ==============================================================================
# Factory Function
# ==============================================================================


def create_accounts_integration(
    config: AccountsIntegrationConfig | None = None,
    event_handler: AccountsEventHandler | None = None,
    event_bus: EventBus | None = None,
) -> AccountsGameIntegration:
    """Create an AccountsGameIntegration instance.

    This is the recommended way to create the integration.

    Args:
        config: Optional configuration settings.
        event_handler: Optional event handler with callbacks.
        event_bus: Optional game event bus.

    Returns:
        A new AccountsGameIntegration instance.
    """
    return AccountsGameIntegration(
        config=config,
        event_handler=event_handler,
        event_bus=event_bus,
    )


__all__ = [
    # Main integration class
    "AccountsGameIntegration",
    # Extended game state type
    "ExtendedGameStateType",
    # Configuration
    "AccountsIntegrationConfig",
    # Event handlers
    "AccountsEventHandler",
    # Exceptions
    "IntegrationError",
    "AccountsNotInitializedError",
    "LoginRequiredError",
    # Context
    "GameContext",
    "UserContext",
    # Factory function
    "create_accounts_integration",
]
