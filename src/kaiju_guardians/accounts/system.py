"""Accounts System Facade module.

This module provides the AccountsSystem class which serves as the main
entry point and facade for the entire accounts system. It provides a
simplified interface to all account-related functionality including
services, UI screens, and developer tools.

Example:
    ```python
    from kaiju_guardians.accounts import AccountsSystem, AccountsConfig

    # Create the accounts system
    system = AccountsSystem()

    # Initialize with configuration
    await system.initialize()

    # Access services
    user = await system.create_account("player1")
    await system.login("player1")

    # Check current user
    current = system.current_user
    if current:
        print(f"Logged in as: {current.username}")

    # Shutdown when done
    await system.shutdown()
    ```

Implementation Notes (2025-12-31):
    - Phase 8.2 of the accounts system implementation
    - Facade pattern provides simplified API for the accounts system
    - Integrates with game event bus for account-related events
    - Manages lifecycle of all accounts components
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Callable

from kaiju_guardians.accounts.config import AccountsConfig
from kaiju_guardians.accounts.factory import (
    AccountsFactory,
    AccountsSystemComponents,
    ComponentNotInitializedError,
    ConfigurationError,
    FactoryStatistics,
    InitializationError,
)

if TYPE_CHECKING:
    import pygame
    import pygame_gui

    from kaiju_guardians.accounts.models import Session, User
    from kaiju_guardians.core.events import EventBus

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Enums
# ==============================================================================


class AccountsSystemState(Enum):
    """State of the accounts system.

    Attributes:
        UNINITIALIZED: System has not been initialized yet
        INITIALIZING: System is currently initializing
        READY: System is initialized and ready for use
        SHUTTING_DOWN: System is in the process of shutting down
        SHUTDOWN: System has been shut down
        ERROR: System encountered an error
    """

    UNINITIALIZED = auto()
    INITIALIZING = auto()
    READY = auto()
    SHUTTING_DOWN = auto()
    SHUTDOWN = auto()
    ERROR = auto()


class AccountsEventType(Enum):
    """Types of account-related events published to the event bus.

    Attributes:
        USER_LOGGED_IN: User successfully logged in
        USER_LOGGED_OUT: User logged out
        USER_CREATED: New user account created
        USER_DELETED: User account deleted
        SESSION_STARTED: Game session started
        SESSION_ENDED: Game session ended
        ACHIEVEMENT_UNLOCKED: Achievement unlocked
        ROLE_CHANGED: User role changed
        FEATURE_FLAG_CHANGED: Feature flag toggled
        SYSTEM_INITIALIZED: Accounts system initialized
        SYSTEM_SHUTDOWN: Accounts system shut down
    """

    USER_LOGGED_IN = "accounts.user_logged_in"
    USER_LOGGED_OUT = "accounts.user_logged_out"
    USER_CREATED = "accounts.user_created"
    USER_DELETED = "accounts.user_deleted"
    SESSION_STARTED = "accounts.session_started"
    SESSION_ENDED = "accounts.session_ended"
    ACHIEVEMENT_UNLOCKED = "accounts.achievement_unlocked"
    ROLE_CHANGED = "accounts.role_changed"
    FEATURE_FLAG_CHANGED = "accounts.feature_flag_changed"
    SYSTEM_INITIALIZED = "accounts.system_initialized"
    SYSTEM_SHUTDOWN = "accounts.system_shutdown"


# ==============================================================================
# Exceptions
# ==============================================================================


class AccountsSystemError(Exception):
    """Base exception for accounts system errors."""

    pass


class SystemNotInitializedError(AccountsSystemError):
    """Raised when accessing system before initialization."""

    pass


class SystemAlreadyInitializedError(AccountsSystemError):
    """Raised when trying to initialize an already initialized system."""

    pass


class SystemShutdownError(AccountsSystemError):
    """Raised when operation attempted on shutdown system."""

    pass


class EventBusIntegrationError(AccountsSystemError):
    """Raised when event bus integration fails."""

    pass


# ==============================================================================
# Data Classes
# ==============================================================================


@dataclass
class AccountsSystemEvent:
    """Represents an event emitted by the accounts system.

    Attributes:
        event_type: The type of event
        timestamp: When the event occurred
        user_id: ID of the user involved (if applicable)
        data: Additional event data
    """

    event_type: AccountsEventType
    timestamp: datetime = field(default_factory=_utcnow)
    user_id: str | None = None
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id,
            "data": self.data,
        }


@dataclass
class AccountsSystemStatistics:
    """Statistics about the accounts system.

    Attributes:
        state: Current system state
        initialized_at: When the system was initialized
        uptime_seconds: How long the system has been running
        total_users: Total number of user accounts
        active_sessions: Number of currently active sessions
        factory_stats: Statistics from the factory
        current_user_id: ID of the currently logged in user
    """

    state: AccountsSystemState
    initialized_at: datetime | None = None
    uptime_seconds: float = 0.0
    total_users: int = 0
    active_sessions: int = 0
    factory_stats: FactoryStatistics | None = None
    current_user_id: str | None = None


# ==============================================================================
# Event Listener Types
# ==============================================================================


AccountsEventCallback = Callable[[AccountsSystemEvent], None]


# ==============================================================================
# AccountsSystem Facade
# ==============================================================================


class AccountsSystem:
    """Main facade for the accounts system.

    This class provides a simplified interface to all account-related
    functionality. It manages the lifecycle of the accounts system
    components and provides easy access to common operations.

    Attributes:
        config: The accounts configuration
        state: Current state of the system

    Example:
        ```python
        system = AccountsSystem()
        await system.initialize()

        # Create and login user
        user = await system.create_account("player1")
        await system.login(user.id)

        # Access current user
        print(f"Current user: {system.current_user.username}")

        # Shutdown
        await system.shutdown()
        ```
    """

    def __init__(
        self,
        config: AccountsConfig | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        """Initialize the accounts system facade.

        Args:
            config: Configuration settings. Uses defaults if None.
            event_bus: Optional event bus for game integration.

        Raises:
            ConfigurationError: If the configuration is invalid.
        """
        self._config = config or AccountsConfig()
        self._event_bus = event_bus
        self._state = AccountsSystemState.UNINITIALIZED
        self._factory: AccountsFactory | None = None
        self._components: AccountsSystemComponents | None = None
        self._initialized_at: datetime | None = None
        self._event_listeners: list[AccountsEventCallback] = []

        logger.debug("AccountsSystem created with config: %s", self._config)

    # --------------------------------------------------------------------------
    # Properties
    # --------------------------------------------------------------------------

    @property
    def config(self) -> AccountsConfig:
        """Get the accounts configuration."""
        return self._config

    @property
    def state(self) -> AccountsSystemState:
        """Get the current system state."""
        return self._state

    @property
    def is_initialized(self) -> bool:
        """Check if the system is initialized and ready."""
        return self._state == AccountsSystemState.READY

    @property
    def is_shutdown(self) -> bool:
        """Check if the system has been shutdown."""
        return self._state in (
            AccountsSystemState.SHUTDOWN,
            AccountsSystemState.SHUTTING_DOWN,
        )

    @property
    def components(self) -> AccountsSystemComponents:
        """Get the system components.

        Returns:
            The accounts system components container.

        Raises:
            SystemNotInitializedError: If system not initialized.
        """
        if self._components is None:
            raise SystemNotInitializedError(
                "System not initialized. Call initialize() first."
            )
        return self._components

    @property
    def event_bus(self) -> EventBus | None:
        """Get the event bus (if configured)."""
        return self._event_bus

    # --------------------------------------------------------------------------
    # Service Accessors
    # --------------------------------------------------------------------------

    @property
    def account_service(self) -> Any:
        """Get the account service for user management."""
        return self.components.account_service

    @property
    def session_manager(self) -> Any:
        """Get the session manager for login/logout."""
        return self.components.session_manager

    @property
    def permission_service(self) -> Any:
        """Get the permission service for access control."""
        return self.components.permission_service

    @property
    def achievement_service(self) -> Any:
        """Get the achievement service (if enabled)."""
        return self.components.achievement_service

    @property
    def audit_service(self) -> Any:
        """Get the audit service (if enabled)."""
        return self.components.audit_service

    @property
    def feature_flag_service(self) -> Any:
        """Get the feature flag service (if enabled)."""
        return self.components.feature_flag_service

    # --------------------------------------------------------------------------
    # Developer Tool Accessors
    # --------------------------------------------------------------------------

    @property
    def developer_console(self) -> Any:
        """Get the developer console."""
        return self.components.developer_console

    @property
    def overlay_manager(self) -> Any:
        """Get the debug overlay manager."""
        return self.components.overlay_manager

    @property
    def debug_state_manager(self) -> Any:
        """Get the debug state manager."""
        return self.components.debug_state_manager

    # --------------------------------------------------------------------------
    # Admin Tool Accessors
    # --------------------------------------------------------------------------

    @property
    def admin_panel(self) -> Any:
        """Get the admin panel."""
        return self.components.admin_panel

    # --------------------------------------------------------------------------
    # UI Screen Accessors
    # --------------------------------------------------------------------------

    @property
    def login_screen(self) -> Any:
        """Get the login screen (if UI initialized)."""
        return self.components.login_screen

    @property
    def account_creation_screen(self) -> Any:
        """Get the account creation screen (if UI initialized)."""
        return self.components.account_creation_screen

    @property
    def menu_manager(self) -> Any:
        """Get the menu manager (if UI initialized)."""
        return self.components.menu_manager

    # --------------------------------------------------------------------------
    # Current User Properties
    # --------------------------------------------------------------------------

    @property
    def current_user(self) -> User | None:
        """Get the currently logged in user.

        Returns:
            The current User object, or None if no user logged in.
        """
        if not self.is_initialized or self.session_manager is None:
            return None
        return self.session_manager.get_current_user()

    @property
    def current_session(self) -> Session | None:
        """Get the current session.

        Returns:
            The current Session object, or None if no active session.
        """
        if not self.is_initialized or self.session_manager is None:
            return None
        return self.session_manager.get_current_session()

    @property
    def is_logged_in(self) -> bool:
        """Check if a user is currently logged in."""
        return self.current_user is not None

    # --------------------------------------------------------------------------
    # Lifecycle Methods
    # --------------------------------------------------------------------------

    async def initialize(
        self,
        *,
        ensure_directories: bool = True,
        ensure_files: bool = True,
        initialize_ui: bool = False,
        ui_manager: pygame_gui.UIManager | None = None,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> None:
        """Initialize the accounts system.

        This method creates and wires together all components of the
        accounts system. It must be called before using any other
        system functionality.

        Args:
            ensure_directories: Whether to create data directories
            ensure_files: Whether to ensure JSON files exist
            initialize_ui: Whether to initialize UI components
            ui_manager: The pygame_gui UIManager for UI components
            resolution: Screen resolution for UI components

        Raises:
            SystemAlreadyInitializedError: If already initialized.
            InitializationError: If initialization fails.
        """
        if self._state == AccountsSystemState.READY:
            raise SystemAlreadyInitializedError(
                "System already initialized. Call shutdown() first."
            )

        if self._state == AccountsSystemState.SHUTDOWN:
            raise SystemShutdownError(
                "Cannot reinitialize a shutdown system. Create a new instance."
            )

        try:
            self._state = AccountsSystemState.INITIALIZING
            logger.info("Initializing accounts system...")

            # Create factory and system
            self._factory = AccountsFactory(self._config)
            self._components = await self._factory.create_json_system(
                ensure_directories=ensure_directories,
                ensure_files=ensure_files,
                initialize_ui=initialize_ui,
                ui_manager=ui_manager,
                resolution=resolution,
            )

            self._initialized_at = _utcnow()
            self._state = AccountsSystemState.READY

            logger.info("Accounts system initialized successfully")

            # Emit initialization event
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.SYSTEM_INITIALIZED,
                    data={
                        "components": self._components.statistics.total_components,
                        "initialization_time_ms": (
                            self._components.statistics.initialization_time_ms
                        ),
                    },
                )
            )

        except Exception as e:
            self._state = AccountsSystemState.ERROR
            logger.error("Failed to initialize accounts system: %s", e)
            raise InitializationError(
                f"Failed to initialize accounts system: {e}"
            ) from e

    async def shutdown(self) -> None:
        """Shutdown the accounts system.

        This method properly cleans up all resources and components.
        After shutdown, the system cannot be reinitialized - create
        a new instance instead.
        """
        if self._state in (
            AccountsSystemState.UNINITIALIZED,
            AccountsSystemState.SHUTDOWN,
        ):
            logger.debug("System already shutdown or never initialized")
            return

        try:
            self._state = AccountsSystemState.SHUTTING_DOWN
            logger.info("Shutting down accounts system...")

            # Logout current user if logged in
            if self.is_logged_in and self.session_manager is not None:
                try:
                    await self.session_manager.logout()
                except Exception as e:
                    logger.warning("Failed to logout during shutdown: %s", e)

            # Shutdown factory components
            if self._factory is not None:
                await self._factory.shutdown()

            self._state = AccountsSystemState.SHUTDOWN
            logger.info("Accounts system shutdown complete")

            # Emit shutdown event
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.SYSTEM_SHUTDOWN,
                )
            )

        except Exception as e:
            self._state = AccountsSystemState.ERROR
            logger.error("Error during shutdown: %s", e)

    # --------------------------------------------------------------------------
    # Account Management Methods (Facade)
    # --------------------------------------------------------------------------

    async def create_account(
        self,
        username: str,
        *,
        pin: str | None = None,
        is_guest: bool = False,
    ) -> User:
        """Create a new user account.

        Args:
            username: The username for the new account
            pin: Optional PIN for account protection
            is_guest: Whether this is a guest account

        Returns:
            The newly created User object.

        Raises:
            SystemNotInitializedError: If system not initialized.
            Various: From AccountService on creation failure.
        """
        self._require_initialized()

        result = await self.account_service.create_account(
            username=username,
            is_guest=is_guest,
        )

        user = result.user

        # Set PIN if provided
        if pin is not None and user is not None:
            await self.account_service.set_pin(user.id, pin)
            # Refetch user to get updated pin_hash
            user = await self.account_service.get_account(user.id)

        # Emit event
        if user is not None:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_CREATED,
                    user_id=user.id,
                    data={"username": user.username, "is_guest": user.is_guest},
                )
            )

        return user

    async def create_guest_account(self) -> User:
        """Create a guest account with auto-generated name.

        Returns:
            The newly created guest User object.

        Raises:
            SystemNotInitializedError: If system not initialized.
        """
        self._require_initialized()

        result = await self.account_service.create_guest_account()
        user = result.user

        if user is not None:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_CREATED,
                    user_id=user.id,
                    data={"username": user.username, "is_guest": True},
                )
            )

        return user

    async def delete_account(self, user_id: str) -> bool:
        """Delete a user account.

        Args:
            user_id: The ID of the user to delete.

        Returns:
            True if deletion was successful.

        Raises:
            SystemNotInitializedError: If system not initialized.
        """
        self._require_initialized()

        success = await self.account_service.delete_account(user_id)

        if success:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_DELETED,
                    user_id=user_id,
                )
            )

        return success

    async def get_account(self, user_id: str) -> User | None:
        """Get a user account by ID.

        Args:
            user_id: The user ID to look up.

        Returns:
            The User object, or None if not found.
        """
        self._require_initialized()
        return await self.account_service.get_account(user_id)

    async def get_account_by_username(self, username: str) -> User | None:
        """Get a user account by username.

        Args:
            username: The username to look up.

        Returns:
            The User object, or None if not found.
        """
        self._require_initialized()
        return await self.account_service.get_account_by_username(username)

    async def list_accounts(self) -> list[User]:
        """List all user accounts.

        Returns:
            List of all User objects.
        """
        self._require_initialized()
        return await self.account_service.list_accounts()

    # --------------------------------------------------------------------------
    # Session Management Methods (Facade)
    # --------------------------------------------------------------------------

    async def login(
        self,
        user_id: str,
        *,
        pin: str | None = None,
    ) -> User:
        """Login as a user.

        Args:
            user_id: The ID of the user to login as.
            pin: PIN if the account is protected.

        Returns:
            The logged in User object.

        Raises:
            SystemNotInitializedError: If system not initialized.
            Various: From SessionManager on login failure.
        """
        self._require_initialized()

        if self.session_manager is None:
            raise SystemNotInitializedError("Session management not enabled")

        result = await self.session_manager.login(user_id, pin=pin)
        user = result.user

        if user is not None:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_LOGGED_IN,
                    user_id=user.id,
                    data={
                        "username": user.username,
                        "session_id": result.session.id if result.session else None,
                    },
                )
            )

        return user

    async def login_by_username(
        self,
        username: str,
        *,
        pin: str | None = None,
    ) -> User:
        """Login using username.

        Args:
            username: The username to login as.
            pin: PIN if the account is protected.

        Returns:
            The logged in User object.
        """
        self._require_initialized()

        if self.session_manager is None:
            raise SystemNotInitializedError("Session management not enabled")

        result = await self.session_manager.login_by_username(username, pin=pin)
        user = result.user

        if user is not None:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_LOGGED_IN,
                    user_id=user.id,
                    data={
                        "username": user.username,
                        "session_id": result.session.id if result.session else None,
                    },
                )
            )

        return user

    async def login_as_guest(self) -> User:
        """Login as a new guest user.

        Creates a guest account and immediately logs in.

        Returns:
            The logged in guest User object.
        """
        self._require_initialized()

        if self.session_manager is None:
            raise SystemNotInitializedError("Session management not enabled")

        result = await self.session_manager.login_as_guest()
        user = result.user

        if user is not None:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_CREATED,
                    user_id=user.id,
                    data={"username": user.username, "is_guest": True},
                )
            )
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_LOGGED_IN,
                    user_id=user.id,
                    data={
                        "username": user.username,
                        "session_id": result.session.id if result.session else None,
                    },
                )
            )

        return user

    async def logout(self) -> bool:
        """Logout the current user.

        Returns:
            True if logout was successful.
        """
        if not self.is_initialized or self.session_manager is None:
            return False

        current_user = self.current_user
        if current_user is None:
            return False

        try:
            result = await self.session_manager.logout()

            # Logout successful - LogoutResult returned means success
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.USER_LOGGED_OUT,
                    user_id=current_user.id,
                    data={
                        "username": current_user.username,
                        "playtime_seconds": result.session_duration_seconds,
                    },
                )
            )

            return True
        except Exception:
            # Logout failed
            return False

    # --------------------------------------------------------------------------
    # Permission Methods (Facade)
    # --------------------------------------------------------------------------

    async def has_permission(self, permission: str) -> bool:
        """Check if current user has a permission.

        Args:
            permission: The permission to check.

        Returns:
            True if user has the permission.
        """
        if not self.is_logged_in or self.permission_service is None:
            return False

        current = self.current_user
        if current is None:
            return False

        return await self.permission_service.has_permission(current.id, permission)

    async def get_user_permissions(self) -> set[str]:
        """Get all permissions for the current user.

        Returns:
            Set of permission strings.
        """
        if not self.is_logged_in or self.permission_service is None:
            return set()

        current = self.current_user
        if current is None:
            return set()

        return await self.permission_service.get_user_permissions(current.id)

    async def is_admin(self) -> bool:
        """Check if current user is an admin."""
        if not self.is_logged_in or self.permission_service is None:
            return False

        current = self.current_user
        if current is None:
            return False

        return await self.permission_service.is_admin(current.id)

    async def is_developer(self) -> bool:
        """Check if current user is a developer."""
        if not self.is_logged_in or self.permission_service is None:
            return False

        current = self.current_user
        if current is None:
            return False

        return await self.permission_service.is_developer(current.id)

    # --------------------------------------------------------------------------
    # Achievement Methods (Facade)
    # --------------------------------------------------------------------------

    async def unlock_achievement(
        self,
        achievement_id: str,
        *,
        user_id: str | None = None,
    ) -> bool:
        """Unlock an achievement for a user.

        Args:
            achievement_id: The ID of the achievement to unlock.
            user_id: User ID. If None, uses current logged in user.

        Returns:
            True if achievement was unlocked.
        """
        if self.achievement_service is None:
            return False

        target_user_id = user_id
        if target_user_id is None:
            current = self.current_user
            if current is None:
                return False
            target_user_id = current.id

        result = await self.achievement_service.unlock_achievement(
            target_user_id, achievement_id
        )

        if result.success:
            self._emit_event(
                AccountsSystemEvent(
                    event_type=AccountsEventType.ACHIEVEMENT_UNLOCKED,
                    user_id=target_user_id,
                    data={
                        "achievement_id": achievement_id,
                        "points": result.points_earned,
                    },
                )
            )

        return result.success

    async def get_user_achievements(
        self,
        user_id: str | None = None,
    ) -> list[Any]:
        """Get achievements for a user.

        Args:
            user_id: User ID. If None, uses current logged in user.

        Returns:
            List of user achievements.
        """
        if self.achievement_service is None:
            return []

        target_user_id = user_id
        if target_user_id is None:
            current = self.current_user
            if current is None:
                return []
            target_user_id = current.id

        return await self.achievement_service.get_user_achievements(target_user_id)

    # --------------------------------------------------------------------------
    # Feature Flag Methods (Facade)
    # --------------------------------------------------------------------------

    async def is_feature_enabled(self, feature_name: str) -> bool:
        """Check if a feature flag is enabled.

        Args:
            feature_name: The name of the feature flag.

        Returns:
            True if the feature is enabled.
        """
        if self.feature_flag_service is None:
            return False

        return await self.feature_flag_service.is_enabled(feature_name)

    async def check_feature_access(self, feature_name: str) -> bool:
        """Check if current user can access a feature.

        Considers both feature flag state and role-based access.

        Args:
            feature_name: The name of the feature flag.

        Returns:
            True if user can access the feature.
        """
        if self.feature_flag_service is None:
            return False

        user_id = None
        if self.current_user is not None:
            user_id = self.current_user.id

        return await self.feature_flag_service.is_accessible(
            feature_name, user_id=user_id
        )

    # --------------------------------------------------------------------------
    # Event Bus Integration
    # --------------------------------------------------------------------------

    def set_event_bus(self, event_bus: EventBus) -> None:
        """Set the event bus for game integration.

        Args:
            event_bus: The game's event bus instance.
        """
        self._event_bus = event_bus
        logger.debug("Event bus configured for accounts system")

    def add_event_listener(self, callback: AccountsEventCallback) -> None:
        """Add a listener for accounts system events.

        Args:
            callback: Function to call when events occur.
        """
        if callback not in self._event_listeners:
            self._event_listeners.append(callback)

    def remove_event_listener(self, callback: AccountsEventCallback) -> None:
        """Remove an event listener.

        Args:
            callback: The callback to remove.
        """
        if callback in self._event_listeners:
            self._event_listeners.remove(callback)

    def _emit_event(self, event: AccountsSystemEvent) -> None:
        """Emit an event to all listeners and the event bus.

        Args:
            event: The event to emit.
        """
        # Notify local listeners
        for listener in self._event_listeners:
            try:
                listener(event)
            except Exception as e:
                logger.error("Event listener error: %s", e)

        # Publish to event bus if available
        if self._event_bus is not None:
            try:
                self._publish_to_event_bus(event)
            except Exception as e:
                logger.error("Failed to publish to event bus: %s", e)

    def _publish_to_event_bus(self, event: AccountsSystemEvent) -> None:
        """Publish an event to the game event bus.

        Args:
            event: The accounts system event to publish.
        """
        if self._event_bus is None:
            return

        # Import here to avoid circular imports
        try:
            from kaiju_guardians.core.events import GameEvent

            game_event = GameEvent(
                event_type=event.event_type.value,
                data=event.to_dict(),
            )

            # Publish to 'accounts' domain if it exists
            if "accounts" in self._event_bus.get_domains():
                self._event_bus.publish("accounts", game_event)
            else:
                # Broadcast if no accounts domain
                self._event_bus.broadcast(game_event)

        except ImportError:
            logger.debug("Core events module not available")
        except Exception as e:
            logger.warning("Could not publish to event bus: %s", e)

    # --------------------------------------------------------------------------
    # Statistics Methods
    # --------------------------------------------------------------------------

    def get_statistics(self) -> AccountsSystemStatistics:
        """Get system statistics.

        Returns:
            Statistics about the accounts system.
        """
        stats = AccountsSystemStatistics(state=self._state)

        if self._initialized_at is not None:
            stats.initialized_at = self._initialized_at
            stats.uptime_seconds = (_utcnow() - self._initialized_at).total_seconds()

        if self._components is not None:
            stats.factory_stats = self._components.statistics

        if self.current_user is not None:
            stats.current_user_id = self.current_user.id

        return stats

    # --------------------------------------------------------------------------
    # Event Handlers (for game integration)
    # --------------------------------------------------------------------------

    def on_user_logged_in(self, user: User) -> None:
        """Handler called when a user logs in.

        Override this method or add listeners to handle login events.

        Args:
            user: The user that logged in.
        """
        logger.info("User logged in: %s", user.username)

    def on_user_logged_out(self, user: User) -> None:
        """Handler called when a user logs out.

        Override this method or add listeners to handle logout events.

        Args:
            user: The user that logged out.
        """
        logger.info("User logged out: %s", user.username)

    # --------------------------------------------------------------------------
    # Helper Methods
    # --------------------------------------------------------------------------

    def _require_initialized(self) -> None:
        """Ensure system is initialized.

        Raises:
            SystemNotInitializedError: If not initialized.
            SystemShutdownError: If system is shutdown.
        """
        if self._state == AccountsSystemState.UNINITIALIZED:
            raise SystemNotInitializedError(
                "System not initialized. Call initialize() first."
            )
        if self._state in (
            AccountsSystemState.SHUTDOWN,
            AccountsSystemState.SHUTTING_DOWN,
        ):
            raise SystemShutdownError("System has been shutdown.")
        if self._state == AccountsSystemState.ERROR:
            raise SystemNotInitializedError(
                "System in error state. Check logs and create new instance."
            )

    # --------------------------------------------------------------------------
    # Context Manager Support
    # --------------------------------------------------------------------------

    async def __aenter__(self) -> AccountsSystem:
        """Async context manager entry."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.shutdown()

    # --------------------------------------------------------------------------
    # String Representation
    # --------------------------------------------------------------------------

    def __str__(self) -> str:
        """String representation."""
        return f"AccountsSystem(state={self._state.name})"

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (
            f"AccountsSystem("
            f"state={self._state.name}, "
            f"initialized={self.is_initialized}, "
            f"logged_in={self.is_logged_in})"
        )


# ==============================================================================
# Factory Functions
# ==============================================================================


def create_accounts_system(
    config: AccountsConfig | None = None,
    event_bus: EventBus | None = None,
) -> AccountsSystem:
    """Create an AccountsSystem instance.

    Args:
        config: Optional configuration. Uses defaults if None.
        event_bus: Optional event bus for game integration.

    Returns:
        A new AccountsSystem instance.
    """
    return AccountsSystem(config=config, event_bus=event_bus)


async def create_initialized_system(
    config: AccountsConfig | None = None,
    event_bus: EventBus | None = None,
    *,
    initialize_ui: bool = False,
    ui_manager: pygame_gui.UIManager | None = None,
    resolution: tuple[int, int] = (1920, 1080),
) -> AccountsSystem:
    """Create and initialize an AccountsSystem.

    This is a convenience function that creates and initializes
    the system in one call.

    Args:
        config: Optional configuration. Uses defaults if None.
        event_bus: Optional event bus for game integration.
        initialize_ui: Whether to initialize UI components
        ui_manager: The pygame_gui UIManager for UI components
        resolution: Screen resolution for UI components

    Returns:
        An initialized AccountsSystem instance.
    """
    system = AccountsSystem(config=config, event_bus=event_bus)
    await system.initialize(
        initialize_ui=initialize_ui,
        ui_manager=ui_manager,
        resolution=resolution,
    )
    return system


async def create_test_accounts_system(
    data_directory: Any | None = None,
    *,
    enable_achievements: bool = True,
    enable_sessions: bool = True,
    enable_audit_logging: bool = False,
    enable_feature_flags: bool = True,
) -> AccountsSystem:
    """Create an accounts system for testing.

    This function creates an isolated accounts system suitable
    for testing, with configurable features.

    Args:
        data_directory: Optional custom data directory (Path or tempdir)
        enable_achievements: Whether to enable achievements
        enable_sessions: Whether to enable sessions
        enable_audit_logging: Whether to enable audit logging
        enable_feature_flags: Whether to enable feature flags

    Returns:
        An initialized AccountsSystem for testing.
    """
    import tempfile
    from pathlib import Path

    # Use temp directory if not specified
    if data_directory is None:
        data_directory = Path(tempfile.mkdtemp(prefix="kaiju_test_system_"))
    elif not isinstance(data_directory, Path):
        data_directory = Path(data_directory)

    config = AccountsConfig(
        data_directory=data_directory,
        config_directory=data_directory / "config",
        enable_achievements=enable_achievements,
        enable_sessions=enable_sessions,
        enable_audit_logging=enable_audit_logging,
        enable_feature_flags=enable_feature_flags,
    )

    system = AccountsSystem(config=config)
    await system.initialize()
    return system


__all__ = [
    # Enums
    "AccountsSystemState",
    "AccountsEventType",
    # Exceptions
    "AccountsSystemError",
    "SystemNotInitializedError",
    "SystemAlreadyInitializedError",
    "SystemShutdownError",
    "EventBusIntegrationError",
    # Data Classes
    "AccountsSystemEvent",
    "AccountsSystemStatistics",
    # Types
    "AccountsEventCallback",
    # Main Class
    "AccountsSystem",
    # Factory Functions
    "create_accounts_system",
    "create_initialized_system",
    "create_test_accounts_system",
]
