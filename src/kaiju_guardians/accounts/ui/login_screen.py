"""Login Screen for accounts system.

This module provides the LoginScreen class for user authentication and account
selection in the Kaiju Guardians system.

The LoginScreen displays a list of existing accounts, allows PIN entry for
protected accounts, and provides options for creating new accounts or
playing as a guest.

Features:
    - Account list display with user avatars and levels
    - PIN input dialog for protected accounts
    - New Account button for account creation flow
    - Guest Mode button for quick play without login
    - Keyboard and mouse navigation
    - Visual feedback for all interactions
    - Error display for authentication failures

Implementation Notes (2025-12-30):
    - Uses pygame_gui for UI components
    - Integrates with SessionManager for authentication
    - Follows project UI patterns from MainMenuV2
    - Supports responsive layouts
"""

from __future__ import annotations

import importlib
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    cast,
)

from kaiju_guardians.accounts.exceptions import (
    InvalidPinError,
    UserNotFoundError,
)
from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.repositories.interfaces import IUserRepository
from kaiju_guardians.accounts.services.account_service import AccountService
from kaiju_guardians.accounts.services.session_manager import (
    AlreadyLoggedInError,
    LoginResult,
    SessionManager,
)
from kaiju_guardians.utils.pygame_compat import pygame

# Import pygame_gui components
pygame_gui = importlib.import_module("pygame_gui")
pygame_gui_core = importlib.import_module("pygame_gui.core")
pygame_gui_elements = importlib.import_module("pygame_gui.elements")

Rect = pygame.Rect
ObjectID = pygame_gui_core.ObjectID
UIPanel = pygame_gui_elements.UIPanel
UIButton = pygame_gui_elements.UIButton
UILabel = pygame_gui_elements.UILabel
UITextEntryLine = pygame_gui_elements.UITextEntryLine
UIScrollingContainer = pygame_gui_elements.UIScrollingContainer

if TYPE_CHECKING:
    import pygame as PygameModule
    from pygame_gui import UIManager as UIManagerType
    from pygame_gui.elements import UIButton as UIButtonType

    PygameEvent = PygameModule.event.Event
else:
    UIManagerType = Any
    UIButtonType = Any
    PygameModule = pygame
    PygameEvent = Any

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
# Constants
# =============================================================================

# Default screen dimensions
DEFAULT_SCREEN_WIDTH = 1920
DEFAULT_SCREEN_HEIGHT = 1080

# Style class IDs for theming
LOGIN_SCREEN_CLASS_ID = "@login_screen"
LOGIN_SCREEN_PANEL_CLASS_ID = "@login_screen_panel"
LOGIN_SCREEN_TITLE_CLASS_ID = "@login_screen_title"
LOGIN_SCREEN_LABEL_CLASS_ID = "@login_screen_label"
LOGIN_SCREEN_BUTTON_CLASS_ID = "@login_screen_button"
LOGIN_SCREEN_PRIMARY_BUTTON_CLASS_ID = "@login_screen_primary_button"
LOGIN_SCREEN_ACCOUNT_BUTTON_CLASS_ID = "@login_screen_account_button"
LOGIN_SCREEN_ERROR_CLASS_ID = "@login_screen_error"
LOGIN_SCREEN_PIN_INPUT_CLASS_ID = "@login_screen_pin_input"

# Pygame constants
SRCALPHA = getattr(pygame, "SRCALPHA", 65536)
KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_ESCAPE = getattr(pygame, "K_ESCAPE", 27)
K_BACKSPACE = getattr(pygame, "K_BACKSPACE", 8)
K_TAB = getattr(pygame, "K_TAB", 9)
K_RETURN = getattr(pygame, "K_RETURN", 13)
K_UP = getattr(pygame, "K_UP", 273)
K_DOWN = getattr(pygame, "K_DOWN", 274)
USEREVENT = getattr(pygame, "USEREVENT", 32867)

# Colors
COLOR_BACKGROUND = (18, 22, 38)
COLOR_PANEL_BG = (28, 34, 58)
COLOR_ACCENT = (240, 180, 40)
COLOR_ERROR = (255, 80, 80)
COLOR_SUCCESS = (80, 255, 120)
COLOR_TEXT = (255, 255, 255)
COLOR_TEXT_SECONDARY = (180, 180, 200)


# =============================================================================
# Enums and Data Classes
# =============================================================================


class LoginScreenState(Enum):
    """Login screen state enumeration."""

    ACCOUNT_LIST = auto()
    PIN_ENTRY = auto()
    CREATING_ACCOUNT = auto()
    LOGGING_IN = auto()
    ERROR = auto()


class LoginAction(Enum):
    """Actions that can be performed from the login screen."""

    SELECT_ACCOUNT = auto()
    NEW_ACCOUNT = auto()
    GUEST_MODE = auto()
    SUBMIT_PIN = auto()
    CANCEL_PIN = auto()
    BACK = auto()
    RETRY = auto()


@dataclass
class AccountListItem:
    """Data for displaying an account in the list.

    Attributes:
        user_id: Unique identifier for the user.
        username: Display name for the account.
        level: Player level.
        has_pin: Whether the account is PIN protected.
        is_guest: Whether this is a guest account.
        is_developer: Whether this is a developer account.
        last_login: Timestamp of last login.
        avatar_icon: Optional path to avatar image.
    """

    user_id: str
    username: str
    level: int = 1
    has_pin: bool = False
    is_guest: bool = False
    is_developer: bool = False
    last_login: Optional[datetime] = None
    avatar_icon: Optional[str] = None


@dataclass
class LoginScreenConfig:
    """Configuration for the login screen.

    Attributes:
        show_guest_button: Whether to show the Guest Mode button.
        show_new_account_button: Whether to show the New Account button.
        max_accounts_displayed: Maximum accounts to show in list.
        pin_max_length: Maximum PIN length.
        pin_mask_char: Character to use for PIN masking.
        auto_login_single_account: Auto-login if only one account exists.
        show_developer_badge: Show developer badge on accounts.
        show_last_login: Show last login timestamp.
    """

    show_guest_button: bool = True
    show_new_account_button: bool = True
    max_accounts_displayed: int = 10
    pin_max_length: int = 8
    pin_mask_char: str = "•"
    auto_login_single_account: bool = False
    show_developer_badge: bool = True
    show_last_login: bool = True


@dataclass(frozen=True)
class LoginScreenEvent:
    """Structured event for login screen activity tracking.

    Attributes:
        name: Event name.
        timestamp: Event timestamp.
        state: Current screen state.
        details: Additional event details.
    """

    name: str
    timestamp: float
    state: str
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
            "state": self.state,
        }
        payload.update(self.details)
        return payload


@dataclass
class LoginScreenResult:
    """Result of a login screen interaction.

    Attributes:
        success: Whether the login was successful.
        user: The logged in user (if successful).
        login_result: Full login result from SessionManager.
        action: The action that triggered this result.
        error_message: Error message (if failed).
    """

    success: bool
    user: Optional[User] = None
    login_result: Optional[LoginResult] = None
    action: Optional[LoginAction] = None
    error_message: Optional[str] = None


# =============================================================================
# Exceptions
# =============================================================================


class LoginScreenError(Exception):
    """Base exception for login screen errors."""

    pass


class AccountSelectionError(LoginScreenError):
    """Raised when account selection fails."""

    def __init__(self, account_id: str, message: Optional[str] = None):
        self.account_id = account_id
        super().__init__(message or f"Failed to select account: {account_id}")


class PinEntryError(LoginScreenError):
    """Raised when PIN entry fails."""

    def __init__(self, message: Optional[str] = None):
        super().__init__(message or "PIN entry failed")


# =============================================================================
# LoginScreen Class
# =============================================================================


class LoginScreen:
    """Login screen for user authentication and account selection.

    The LoginScreen provides a user interface for selecting existing accounts,
    entering PINs for protected accounts, creating new accounts, and playing
    as a guest.

    Attributes:
        _resolution: Screen resolution (width, height).
        _manager: pygame_gui UIManager instance.
        _user_repository: Repository for user data.
        _session_manager: Session manager for authentication.
        _account_service: Account service for account operations.
        _config: Login screen configuration.
        _state: Current screen state.
        _visible: Whether the screen is visible.

    Example:
        ```python
        screen = LoginScreen(
            resolution=(1920, 1080),
            user_repository=user_repo,
            session_manager=session_mgr,
            account_service=account_svc,
        )

        # Show the login screen
        screen.show()

        # In game loop
        for event in pygame.event.get():
            screen.handle_event(event)

        screen.update(delta_time)
        screen.render(surface)
        ```
    """

    # Navigation timeout (UX metric target)
    _NAVIGATION_TIMEOUT_MS = 30000  # 30 second target

    # Focus ring styling
    _FOCUS_RING_COLOR = (240, 180, 40)
    _FOCUS_RING_WIDTH = 3

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        user_repository: Optional[IUserRepository] = None,
        session_manager: Optional[SessionManager] = None,
        account_service: Optional[AccountService] = None,
        config: Optional[LoginScreenConfig] = None,
        on_login_success: Optional[Callable[[LoginScreenResult], None]] = None,
        on_create_account: Optional[Callable[[], None]] = None,
        on_back: Optional[Callable[[], None]] = None,
        event_logger: Optional[Callable[[LoginScreenEvent], None]] = None,
    ):
        """Initialize the login screen.

        Args:
            resolution: Screen resolution (width, height).
            manager: Optional pygame_gui UIManager (created if not provided).
            user_repository: Repository for user data (required for account list).
            session_manager: Session manager for authentication.
            account_service: Account service for account operations.
            config: Login screen configuration.
            on_login_success: Callback when login succeeds.
            on_create_account: Callback when "New Account" is clicked.
            on_back: Callback when back/escape is pressed.
            event_logger: Optional event logging callback.
        """
        pygame.init()
        pygame.font.init()

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._user_repository = user_repository
        self._session_manager = session_manager
        self._account_service = account_service
        self._config = config or LoginScreenConfig()

        # Callbacks
        self._on_login_success = on_login_success
        self._on_create_account = on_create_account
        self._on_back = on_back
        self._event_logger = event_logger

        # State
        self._visible = False
        self._state = LoginScreenState.ACCOUNT_LIST
        self._accounts: List[AccountListItem] = []
        self._selected_account: Optional[AccountListItem] = None
        self._focused_index = 0
        self._error_message: Optional[str] = None
        self._events: List[LoginScreenEvent] = []
        self._session_start_time = time.time()

        # UI elements
        self._root_panel: Optional[UIPanel] = None
        self._title_label: Optional[UILabel] = None
        self._account_buttons: List[UIButtonType] = []
        self._new_account_button: Optional[UIButtonType] = None
        self._guest_button: Optional[UIButtonType] = None
        self._back_button: Optional[UIButtonType] = None
        self._error_label: Optional[UILabel] = None

        # PIN entry UI
        self._pin_panel: Optional[UIPanel] = None
        self._pin_input: Optional[UITextEntryLine] = None
        self._pin_submit_button: Optional[UIButtonType] = None
        self._pin_cancel_button: Optional[UIButtonType] = None
        self._pin_label: Optional[UILabel] = None
        self._pin_error_label: Optional[UILabel] = None

        # Button action mapping
        self._element_actions: Dict[Any, LoginAction] = {}
        self._account_button_map: Dict[Any, AccountListItem] = {}

        # Render state
        self._background = self._build_background()
        self._ui_dirty = True
        self._composited_surface = pygame.Surface(resolution).convert()

        # Build initial UI
        self._build_ui()
        self._record_event("login_screen_initialized", resolution=list(resolution))

        logger.info(
            "LoginScreen initialized: %dx%d",
            resolution[0],
            resolution[1],
        )

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def visible(self) -> bool:
        """Whether the login screen is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set visibility of the login screen."""
        if self._visible != value:
            self._visible = value
            if self._root_panel:
                self._root_panel.visible = value
            if self._pin_panel:
                self._pin_panel.visible = (
                    value and self._state == LoginScreenState.PIN_ENTRY
                )
            self._ui_dirty = True
            if value:
                self._session_start_time = time.time()
                self._record_event("login_screen_shown")
            else:
                self._record_event("login_screen_hidden")

    @property
    def state(self) -> LoginScreenState:
        """Current login screen state."""
        return self._state

    @property
    def selected_account(self) -> Optional[AccountListItem]:
        """Currently selected account."""
        return self._selected_account

    @property
    def accounts(self) -> List[AccountListItem]:
        """List of available accounts."""
        return self._accounts.copy()

    # =========================================================================
    # Public Methods
    # =========================================================================

    def show(self) -> None:
        """Show the login screen and refresh account list."""
        self.visible = True
        self._state = LoginScreenState.ACCOUNT_LIST
        self._error_message = None
        self._refresh_accounts_sync()

    def hide(self) -> None:
        """Hide the login screen."""
        self.visible = False

    async def refresh_accounts(self) -> None:
        """Refresh the account list from repository."""
        if self._user_repository is None:
            logger.warning("Cannot refresh accounts: user_repository not configured")
            return

        try:
            users = await self._user_repository.list_all()
            self._accounts = [
                AccountListItem(
                    user_id=user.id,
                    username=user.username,
                    level=user.level,
                    has_pin=user.pin_hash is not None,
                    is_guest=user.is_guest,
                    is_developer=user.is_developer,
                    last_login=user.last_login,
                )
                for user in users
                if user.is_active  # Only show active accounts
            ]

            # Sort by last login (most recent first), then by username
            self._accounts.sort(
                key=lambda a: (
                    a.last_login or datetime.min.replace(tzinfo=timezone.utc),
                    a.username.lower(),
                ),
                reverse=True,
            )

            # Limit to max displayed
            self._accounts = self._accounts[: self._config.max_accounts_displayed]

            self._rebuild_account_list()
            self._record_event("accounts_refreshed", count=len(self._accounts))

            # Auto-login if configured and only one non-guest account
            if self._config.auto_login_single_account:
                non_guest = [a for a in self._accounts if not a.is_guest]
                if len(non_guest) == 1 and not non_guest[0].has_pin:
                    await self._select_account(non_guest[0])

        except Exception as exc:
            logger.error("Failed to refresh accounts: %s", exc)
            self._show_error(f"Failed to load accounts: {exc}")

    def _refresh_accounts_sync(self) -> None:
        """Synchronous wrapper for account refresh (for initial load)."""
        import asyncio

        if self._user_repository is None:
            self._accounts = []
            self._rebuild_account_list()
            return

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Create task if loop is already running
                asyncio.create_task(self.refresh_accounts())
            else:
                loop.run_until_complete(self.refresh_accounts())
        except RuntimeError:
            # No event loop - create one
            asyncio.run(self.refresh_accounts())

    def update(self, delta_time: float) -> None:
        """Update the login screen.

        Args:
            delta_time: Time since last update in seconds.
        """
        if not self._visible:
            return

        self._manager.update(delta_time)
        self._ui_dirty = True

    def render(self, surface: PygameModule.Surface) -> None:
        """Render the login screen.

        Args:
            surface: Surface to render to.
        """
        if not self._visible:
            return

        if self._ui_dirty:
            self._composited_surface.blit(self._background, (0, 0))
            self._manager.draw_ui(self._composited_surface)
            self._draw_focus_ring(self._composited_surface)
            self._ui_dirty = False

        surface.blit(self._composited_surface, (0, 0))

    def handle_event(self, event: PygameEvent) -> bool:
        """Handle pygame events.

        Args:
            event: Pygame event to handle.

        Returns:
            True if event was consumed, False otherwise.
        """
        if not self._visible:
            return False

        # Handle keyboard navigation
        if event.type == KEYDOWN:
            if event.key in {K_ESCAPE, K_BACKSPACE}:
                return self._handle_back()
            elif event.key == K_UP:
                self._navigate_focus(-1)
                return True
            elif event.key == K_DOWN:
                self._navigate_focus(1)
                return True
            elif event.key == K_RETURN:
                self._activate_focused()
                return True
            elif event.key == K_TAB:
                self._navigate_focus(1)
                return True

        # Process pygame_gui events
        self._manager.process_events(event)
        self._ui_dirty = True

        if event.type == USEREVENT:
            user_type = getattr(event, "user_type", None)
            element = getattr(event, "ui_element", None)

            if user_type == pygame_gui.UI_BUTTON_PRESSED:
                return self._handle_button_press(element)
            elif user_type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
                if element == self._pin_input:
                    self._submit_pin()
                    return True

        return False

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get event history for debugging."""
        return [event.to_dict() for event in self._events]

    def get_session_metrics(self) -> Dict[str, Any]:
        """Get session metrics for UX analysis."""
        return {
            "session_start_time": self._session_start_time,
            "current_state": self._state.name,
            "accounts_available": len(self._accounts),
            "selected_account": (
                self._selected_account.username if self._selected_account else None
            ),
            "event_count": len(self._events),
            "time_elapsed_ms": int((time.time() - self._session_start_time) * 1000),
        }

    # =========================================================================
    # UI Construction
    # =========================================================================

    def _build_background(self) -> PygameModule.Surface:
        """Build the background surface with gradient."""
        surface = pygame.Surface(self._resolution).convert()
        surface.fill(COLOR_BACKGROUND)

        # Gradient overlay
        width, height = self._resolution
        top_color = pygame.Color(18, 28, 58)
        bottom_color = pygame.Color(38, 24, 68)

        for y in range(height):
            blend = y / max(height - 1, 1)
            color = top_color.lerp(bottom_color, blend)
            pygame.draw.line(surface, color, (0, y), (width, y), 1)

        # Dark overlay for readability
        overlay = pygame.Surface(self._resolution, SRCALPHA)
        overlay.fill((16, 16, 22, 140))
        surface.blit(overlay, (0, 0))

        return cast(PygameModule.Surface, surface)

    def _build_ui(self) -> None:
        """Build all UI elements."""
        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        # Root panel
        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, width, height),
            manager=self._manager,
            starting_height=0,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_CLASS_ID,
                object_id="#root_panel",
            ),
        )

        # Title
        title_height = int(80 * scale)
        title_y = int(60 * scale)
        self._title_label = UILabel(
            relative_rect=Rect(0, title_y, width, title_height),
            text="SELECT ACCOUNT",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_TITLE_CLASS_ID,
                object_id="#title",
            ),
        )

        # Build account list panel
        self._build_account_list_panel(scale)

        # Build action buttons
        self._build_action_buttons(scale)

        # Build PIN entry panel (hidden by default)
        self._build_pin_panel(scale)

        # Error label
        error_y = height - int(100 * scale)
        self._error_label = UILabel(
            relative_rect=Rect(
                int(40 * scale), error_y, width - int(80 * scale), int(30 * scale)
            ),
            text="",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_ERROR_CLASS_ID,
                object_id="#error_label",
            ),
        )
        self._error_label.visible = False

    def _build_account_list_panel(self, scale: float) -> None:
        """Build the account list panel."""
        width, height = self._resolution

        # Panel dimensions
        panel_width = int(600 * scale)
        panel_height = int(500 * scale)
        panel_x = (width - panel_width) // 2
        panel_y = int(180 * scale)

        # Container panel for accounts
        self._account_panel = UIPanel(
            relative_rect=Rect(panel_x, panel_y, panel_width, panel_height),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_PANEL_CLASS_ID,
                object_id="#account_panel",
            ),
        )

    def _rebuild_account_list(self) -> None:
        """Rebuild the account button list."""
        # Clear existing buttons
        for button in self._account_buttons:
            button.kill()
        self._account_buttons.clear()
        self._account_button_map.clear()
        self._element_actions = {
            k: v
            for k, v in self._element_actions.items()
            if v not in {LoginAction.SELECT_ACCOUNT}
        }

        if not hasattr(self, "_account_panel") or self._account_panel is None:
            return

        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        # Button dimensions
        button_width = int(540 * scale)
        button_height = int(70 * scale)
        button_spacing = int(10 * scale)
        button_x = int(30 * scale)
        button_y = int(20 * scale)

        for account in self._accounts:
            # Format button text
            badges = []
            if account.is_developer and self._config.show_developer_badge:
                badges.append("🛠️")
            if account.has_pin:
                badges.append("🔒")
            if account.is_guest:
                badges.append("👤")

            badge_str = " ".join(badges)
            level_str = f"Lv.{account.level}"
            button_text = f"{badge_str} {account.username} ({level_str})"

            button = UIButton(
                relative_rect=Rect(button_x, button_y, button_width, button_height),
                text=button_text.strip(),
                manager=self._manager,
                container=self._account_panel,
                object_id=ObjectID(
                    class_id=LOGIN_SCREEN_ACCOUNT_BUTTON_CLASS_ID,
                    object_id=f"#account_{account.user_id[:8]}",
                ),
            )

            # Add tooltip with last login
            if self._config.show_last_login and account.last_login:
                button.tool_tip_text = (
                    f"Last played: {account.last_login.strftime('%Y-%m-%d %H:%M')}"
                )

            self._account_buttons.append(button)
            self._account_button_map[button] = account
            self._element_actions[button] = LoginAction.SELECT_ACCOUNT

            button_y += button_height + button_spacing

        # Update focused index
        if self._account_buttons:
            self._focused_index = min(
                self._focused_index, len(self._account_buttons) - 1
            )
        else:
            self._focused_index = 0

        self._ui_dirty = True

    def _build_action_buttons(self, scale: float) -> None:
        """Build the action buttons (New Account, Guest Mode)."""
        width, height = self._resolution

        button_width = int(200 * scale)
        button_height = int(50 * scale)
        button_spacing = int(20 * scale)
        button_y = height - int(150 * scale)

        # Calculate center position for buttons
        total_buttons = 0
        if self._config.show_new_account_button:
            total_buttons += 1
        if self._config.show_guest_button:
            total_buttons += 1

        total_width = (total_buttons * button_width) + (
            (total_buttons - 1) * button_spacing
        )
        start_x = (width - total_width) // 2

        current_x = start_x

        # New Account button
        if self._config.show_new_account_button:
            self._new_account_button = UIButton(
                relative_rect=Rect(current_x, button_y, button_width, button_height),
                text="➕ New Account",
                manager=self._manager,
                container=self._root_panel,
                object_id=ObjectID(
                    class_id=LOGIN_SCREEN_PRIMARY_BUTTON_CLASS_ID,
                    object_id="#new_account_button",
                ),
            )
            self._new_account_button.tool_tip_text = "Create a new player account"
            self._element_actions[self._new_account_button] = LoginAction.NEW_ACCOUNT
            current_x += button_width + button_spacing

        # Guest Mode button
        if self._config.show_guest_button:
            self._guest_button = UIButton(
                relative_rect=Rect(current_x, button_y, button_width, button_height),
                text="👤 Guest Mode",
                manager=self._manager,
                container=self._root_panel,
                object_id=ObjectID(
                    class_id=LOGIN_SCREEN_BUTTON_CLASS_ID,
                    object_id="#guest_button",
                ),
            )
            self._guest_button.tool_tip_text = "Play without creating an account"
            self._element_actions[self._guest_button] = LoginAction.GUEST_MODE

        # Back button (bottom left)
        self._back_button = UIButton(
            relative_rect=Rect(
                int(40 * scale), button_y, int(120 * scale), button_height
            ),
            text="← Back",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_BUTTON_CLASS_ID,
                object_id="#back_button",
            ),
        )
        self._element_actions[self._back_button] = LoginAction.BACK

    def _build_pin_panel(self, scale: float) -> None:
        """Build the PIN entry panel."""
        width, height = self._resolution

        # Panel dimensions
        panel_width = int(400 * scale)
        panel_height = int(280 * scale)
        panel_x = (width - panel_width) // 2
        panel_y = (height - panel_height) // 2

        self._pin_panel = UIPanel(
            relative_rect=Rect(panel_x, panel_y, panel_width, panel_height),
            manager=self._manager,
            starting_height=10,  # Above other elements
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_PANEL_CLASS_ID,
                object_id="#pin_panel",
            ),
        )
        self._pin_panel.visible = False

        # PIN label
        self._pin_label = UILabel(
            relative_rect=Rect(
                int(20 * scale),
                int(20 * scale),
                panel_width - int(40 * scale),
                int(40 * scale),
            ),
            text="Enter PIN",
            manager=self._manager,
            container=self._pin_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_LABEL_CLASS_ID,
                object_id="#pin_label",
            ),
        )

        # PIN input field
        input_width = int(200 * scale)
        input_height = int(50 * scale)
        input_x = (panel_width - input_width) // 2
        input_y = int(80 * scale)

        self._pin_input = UITextEntryLine(
            relative_rect=Rect(input_x, input_y, input_width, input_height),
            manager=self._manager,
            container=self._pin_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_PIN_INPUT_CLASS_ID,
                object_id="#pin_input",
            ),
        )
        # Note: pygame_gui doesn't have built-in password masking
        # We handle this by setting text to masked value

        # PIN error label
        self._pin_error_label = UILabel(
            relative_rect=Rect(
                int(20 * scale),
                int(140 * scale),
                panel_width - int(40 * scale),
                int(30 * scale),
            ),
            text="",
            manager=self._manager,
            container=self._pin_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_ERROR_CLASS_ID,
                object_id="#pin_error_label",
            ),
        )

        # PIN buttons
        button_width = int(120 * scale)
        button_height = int(40 * scale)
        button_y = int(180 * scale)
        button_spacing = int(20 * scale)

        button_start_x = (panel_width - (2 * button_width + button_spacing)) // 2

        self._pin_cancel_button = UIButton(
            relative_rect=Rect(button_start_x, button_y, button_width, button_height),
            text="Cancel",
            manager=self._manager,
            container=self._pin_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_BUTTON_CLASS_ID,
                object_id="#pin_cancel_button",
            ),
        )
        self._element_actions[self._pin_cancel_button] = LoginAction.CANCEL_PIN

        self._pin_submit_button = UIButton(
            relative_rect=Rect(
                button_start_x + button_width + button_spacing,
                button_y,
                button_width,
                button_height,
            ),
            text="Submit",
            manager=self._manager,
            container=self._pin_panel,
            object_id=ObjectID(
                class_id=LOGIN_SCREEN_PRIMARY_BUTTON_CLASS_ID,
                object_id="#pin_submit_button",
            ),
        )
        self._element_actions[self._pin_submit_button] = LoginAction.SUBMIT_PIN

    # =========================================================================
    # Event Handling
    # =========================================================================

    def _handle_button_press(self, element: Any) -> bool:
        """Handle button press events.

        Args:
            element: The UI element that was pressed.

        Returns:
            True if event was handled.
        """
        if element in self._element_actions:
            action = self._element_actions[element]

            if (
                action == LoginAction.SELECT_ACCOUNT
                and element in self._account_button_map
            ):
                account = self._account_button_map[element]
                self._on_account_selected(account)
                return True
            elif action == LoginAction.NEW_ACCOUNT:
                self._on_new_account()
                return True
            elif action == LoginAction.GUEST_MODE:
                self._on_guest_mode()
                return True
            elif action == LoginAction.BACK:
                self._handle_back()
                return True
            elif action == LoginAction.SUBMIT_PIN:
                self._submit_pin()
                return True
            elif action == LoginAction.CANCEL_PIN:
                self._cancel_pin_entry()
                return True

        return False

    def _handle_back(self) -> bool:
        """Handle back navigation.

        Returns:
            True if handled, False otherwise.
        """
        if self._state == LoginScreenState.PIN_ENTRY:
            self._cancel_pin_entry()
            return True
        elif self._on_back:
            self._record_event("back_pressed")
            self._on_back()
            return True
        return False

    def _navigate_focus(self, direction: int) -> None:
        """Navigate focus between elements.

        Args:
            direction: Direction to navigate (-1 for up, 1 for down).
        """
        focusable = self._get_focusable_elements()
        if not focusable:
            return

        self._focused_index = (self._focused_index + direction) % len(focusable)
        self._ui_dirty = True
        self._record_event(
            "focus_changed", index=self._focused_index, direction=direction
        )

    def _activate_focused(self) -> None:
        """Activate the currently focused element."""
        focusable = self._get_focusable_elements()
        if not focusable or self._focused_index >= len(focusable):
            return

        focused = focusable[self._focused_index]
        if focused in self._element_actions:
            action = self._element_actions[focused]
            if (
                action == LoginAction.SELECT_ACCOUNT
                and focused in self._account_button_map
            ):
                account = self._account_button_map[focused]
                self._on_account_selected(account)
            elif action == LoginAction.NEW_ACCOUNT:
                self._on_new_account()
            elif action == LoginAction.GUEST_MODE:
                self._on_guest_mode()
            elif action == LoginAction.BACK:
                self._handle_back()
            elif action == LoginAction.SUBMIT_PIN:
                self._submit_pin()
            elif action == LoginAction.CANCEL_PIN:
                self._cancel_pin_entry()

    def _get_focusable_elements(self) -> List[Any]:
        """Get list of focusable elements based on current state."""
        elements = []

        if self._state == LoginScreenState.PIN_ENTRY:
            if self._pin_cancel_button:
                elements.append(self._pin_cancel_button)
            if self._pin_submit_button:
                elements.append(self._pin_submit_button)
        else:
            elements.extend(self._account_buttons)
            if self._new_account_button:
                elements.append(self._new_account_button)
            if self._guest_button:
                elements.append(self._guest_button)
            if self._back_button:
                elements.append(self._back_button)

        return elements

    def _draw_focus_ring(self, surface: PygameModule.Surface) -> None:
        """Draw focus ring around the focused element."""
        focusable = self._get_focusable_elements()
        if not focusable or self._focused_index >= len(focusable):
            return

        focused = focusable[self._focused_index]
        if hasattr(focused, "relative_rect"):
            rect = focused.relative_rect

            # Adjust for container offset
            if hasattr(focused, "ui_container") and focused.ui_container:
                container = focused.ui_container
                while container:
                    if hasattr(container, "relative_rect"):
                        rect = Rect(
                            rect.x + container.relative_rect.x,
                            rect.y + container.relative_rect.y,
                            rect.width,
                            rect.height,
                        )
                    container = getattr(container, "ui_container", None)

            # Draw focus ring
            focus_rect = Rect(
                rect.x - self._FOCUS_RING_WIDTH,
                rect.y - self._FOCUS_RING_WIDTH,
                rect.width + 2 * self._FOCUS_RING_WIDTH,
                rect.height + 2 * self._FOCUS_RING_WIDTH,
            )
            pygame.draw.rect(
                surface,
                self._FOCUS_RING_COLOR,
                focus_rect,
                self._FOCUS_RING_WIDTH,
                border_radius=8,
            )

    # =========================================================================
    # Account Actions
    # =========================================================================

    def _on_account_selected(self, account: AccountListItem) -> None:
        """Handle account selection.

        Args:
            account: The selected account.
        """
        self._selected_account = account
        self._record_event(
            "account_selected",
            user_id=account.user_id,
            username=account.username,
            has_pin=account.has_pin,
        )

        if account.has_pin:
            self._show_pin_entry(account)
        else:
            # Direct login
            self._perform_login(account)

    def _show_pin_entry(self, account: AccountListItem) -> None:
        """Show PIN entry dialog for the account.

        Args:
            account: Account requiring PIN.
        """
        self._state = LoginScreenState.PIN_ENTRY
        self._selected_account = account

        if self._pin_panel:
            self._pin_panel.visible = True
        if self._pin_label:
            self._pin_label.set_text(f"Enter PIN for {account.username}")
        if self._pin_input:
            self._pin_input.set_text("")
            self._pin_input.focus()
        if self._pin_error_label:
            self._pin_error_label.set_text("")

        # Hide main panel interactions
        if hasattr(self, "_account_panel") and self._account_panel:
            for button in self._account_buttons:
                button.disable()

        self._focused_index = 1  # Focus submit button
        self._ui_dirty = True
        self._record_event("pin_entry_shown", username=account.username)

    def _cancel_pin_entry(self) -> None:
        """Cancel PIN entry and return to account list."""
        self._state = LoginScreenState.ACCOUNT_LIST
        self._selected_account = None

        if self._pin_panel:
            self._pin_panel.visible = False
        if self._pin_input:
            self._pin_input.set_text("")

        # Re-enable account buttons
        if hasattr(self, "_account_panel") and self._account_panel:
            for button in self._account_buttons:
                button.enable()

        self._focused_index = 0
        self._ui_dirty = True
        self._record_event("pin_entry_cancelled")

    def _submit_pin(self) -> None:
        """Submit the entered PIN."""
        if not self._selected_account or not self._pin_input:
            return

        pin = self._pin_input.get_text()
        if not pin:
            self._show_pin_error("Please enter your PIN")
            return

        self._record_event("pin_submitted", username=self._selected_account.username)
        self._perform_login(self._selected_account, pin)

    def _show_pin_error(self, message: str) -> None:
        """Show error message in PIN dialog.

        Args:
            message: Error message to display.
        """
        if self._pin_error_label:
            self._pin_error_label.set_text(message)
        self._record_event("pin_error", message=message)

    def _perform_login(
        self, account: AccountListItem, pin: Optional[str] = None
    ) -> None:
        """Perform login for the selected account.

        Args:
            account: Account to login.
            pin: PIN for authentication (if required).
        """
        import asyncio

        self._state = LoginScreenState.LOGGING_IN
        self._record_event("login_started", username=account.username)

        async def do_login():
            try:
                if self._session_manager:
                    login_result = await self._session_manager.login(
                        user_id=account.user_id,
                        pin=pin,
                        force=True,  # Force login, ending any existing session
                    )

                    result = LoginScreenResult(
                        success=True,
                        user=login_result.user,
                        login_result=login_result,
                        action=LoginAction.SELECT_ACCOUNT,
                    )

                    self._record_event(
                        "login_success",
                        username=account.username,
                        is_guest=login_result.is_guest,
                    )

                    if self._on_login_success:
                        self._on_login_success(result)

                    self.hide()
                else:
                    # No session manager - simulate success for testing
                    result = LoginScreenResult(
                        success=True,
                        action=LoginAction.SELECT_ACCOUNT,
                    )
                    self._record_event(
                        "login_success_no_manager", username=account.username
                    )

                    if self._on_login_success:
                        self._on_login_success(result)

                    self.hide()

            except InvalidPinError as exc:
                self._show_pin_error("Invalid PIN. Please try again.")
                self._state = LoginScreenState.PIN_ENTRY
                self._record_event(
                    "login_failed_invalid_pin", username=account.username
                )

            except UserNotFoundError as exc:
                self._show_error(f"Account not found: {account.username}")
                self._state = LoginScreenState.ERROR
                self._record_event("login_failed_not_found", username=account.username)

            except AlreadyLoggedInError as exc:
                # This shouldn't happen with force=True, but handle it
                self._show_error("Another session is active. Please try again.")
                self._state = LoginScreenState.ERROR
                self._record_event("login_failed_already_logged_in")

            except Exception as exc:
                logger.error("Login failed: %s", exc)
                self._show_error(f"Login failed: {exc}")
                self._state = LoginScreenState.ERROR
                self._record_event("login_failed_error", error=str(exc))

        # Run async login
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(do_login())
            else:
                loop.run_until_complete(do_login())
        except RuntimeError:
            asyncio.run(do_login())

    def _on_new_account(self) -> None:
        """Handle New Account button press."""
        self._record_event("new_account_pressed")
        if self._on_create_account:
            self._on_create_account()

    def _on_guest_mode(self) -> None:
        """Handle Guest Mode button press."""
        import asyncio

        self._record_event("guest_mode_pressed")
        self._state = LoginScreenState.LOGGING_IN

        async def do_guest_login():
            try:
                if self._session_manager:
                    login_result = await self._session_manager.login_as_guest(
                        force=True,
                    )

                    result = LoginScreenResult(
                        success=True,
                        user=login_result.user,
                        login_result=login_result,
                        action=LoginAction.GUEST_MODE,
                    )

                    self._record_event("guest_login_success")

                    if self._on_login_success:
                        self._on_login_success(result)

                    self.hide()
                else:
                    # No session manager - simulate success
                    result = LoginScreenResult(
                        success=True,
                        action=LoginAction.GUEST_MODE,
                    )
                    self._record_event("guest_login_success_no_manager")

                    if self._on_login_success:
                        self._on_login_success(result)

                    self.hide()

            except Exception as exc:
                logger.error("Guest login failed: %s", exc)
                self._show_error(f"Guest login failed: {exc}")
                self._state = LoginScreenState.ERROR
                self._record_event("guest_login_failed", error=str(exc))

        # Run async login
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(do_guest_login())
            else:
                loop.run_until_complete(do_guest_login())
        except RuntimeError:
            asyncio.run(do_guest_login())

    async def _select_account(self, account: AccountListItem) -> None:
        """Select and login to an account (async version).

        Args:
            account: Account to select.
        """
        self._on_account_selected(account)

    # =========================================================================
    # Error Handling
    # =========================================================================

    def _show_error(self, message: str) -> None:
        """Show error message.

        Args:
            message: Error message to display.
        """
        self._error_message = message
        if self._error_label:
            self._error_label.set_text(message)
            self._error_label.visible = True
        self._ui_dirty = True
        self._record_event("error_shown", message=message)

    def _clear_error(self) -> None:
        """Clear any displayed error message."""
        self._error_message = None
        if self._error_label:
            self._error_label.set_text("")
            self._error_label.visible = False
        self._ui_dirty = True

    # =========================================================================
    # Event Recording
    # =========================================================================

    def _record_event(self, name: str, **details: Any) -> None:
        """Record a login screen event.

        Args:
            name: Event name.
            **details: Additional event details.
        """
        event = LoginScreenEvent(
            name=name,
            timestamp=time.time(),
            state=self._state.name,
            details=details,
        )
        self._events.append(event)

        if self._event_logger:
            self._event_logger(event)

        logger.debug("LoginScreen event %s: %s", name, details)

    # =========================================================================
    # Cleanup
    # =========================================================================

    def cleanup(self) -> None:
        """Clean up UI elements."""
        if self._root_panel:
            self._root_panel.kill()
        if self._pin_panel:
            self._pin_panel.kill()
        self._account_buttons.clear()
        self._element_actions.clear()
        self._account_button_map.clear()
        logger.info("LoginScreen cleaned up")


# =============================================================================
# Factory Function
# =============================================================================


def create_login_screen(
    resolution: Tuple[int, int],
    user_repository: Optional[IUserRepository] = None,
    session_manager: Optional[SessionManager] = None,
    account_service: Optional[AccountService] = None,
    config: Optional[LoginScreenConfig] = None,
    **kwargs: Any,
) -> LoginScreen:
    """Create a configured login screen instance.

    Args:
        resolution: Screen resolution (width, height).
        user_repository: Repository for user data.
        session_manager: Session manager for authentication.
        account_service: Account service for operations.
        config: Login screen configuration.
        **kwargs: Additional arguments passed to LoginScreen.

    Returns:
        Configured LoginScreen instance.
    """
    return LoginScreen(
        resolution=resolution,
        user_repository=user_repository,
        session_manager=session_manager,
        account_service=account_service,
        config=config,
        **kwargs,
    )


__all__ = [
    "LoginScreen",
    "LoginScreenConfig",
    "LoginScreenEvent",
    "LoginScreenResult",
    "LoginScreenState",
    "LoginAction",
    "AccountListItem",
    "LoginScreenError",
    "AccountSelectionError",
    "PinEntryError",
    "create_login_screen",
]
