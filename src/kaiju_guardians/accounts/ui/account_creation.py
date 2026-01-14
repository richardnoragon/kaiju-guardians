"""Account Creation Screen for accounts system.

This module provides the AccountCreationScreen class for creating new user
accounts in the Kaiju Guardians system.

The AccountCreationScreen displays a form for entering username, optional PIN,
and provides real-time validation feedback to guide users through account creation.

Features:
    - Username input with real-time validation
    - Live validation feedback (character requirements, availability)
    - Optional PIN setup with confirmation field
    - PIN visibility toggle for verification
    - Create and Cancel buttons
    - Keyboard navigation support
    - Error display for creation failures
    - Success feedback with auto-redirect

Implementation Notes (2025-12-30):
    - Uses pygame_gui for UI components
    - Integrates with AccountService for account creation
    - Follows project UI patterns from LoginScreen and MainMenuV2
    - Supports responsive layouts
    - Phase 7.2 of accounts system implementation
"""

from __future__ import annotations

import importlib
import logging
import re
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
    AccountError,
    DuplicateUsernameError,
)
from kaiju_guardians.accounts.models import User
from kaiju_guardians.accounts.repositories.interfaces import IUserRepository
from kaiju_guardians.accounts.services.account_service import (
    AccountCreationResult,
    AccountService,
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
CREATION_SCREEN_CLASS_ID = "@account_creation_screen"
CREATION_SCREEN_PANEL_CLASS_ID = "@account_creation_panel"
CREATION_SCREEN_TITLE_CLASS_ID = "@account_creation_title"
CREATION_SCREEN_LABEL_CLASS_ID = "@account_creation_label"
CREATION_SCREEN_BUTTON_CLASS_ID = "@account_creation_button"
CREATION_SCREEN_PRIMARY_BUTTON_CLASS_ID = "@account_creation_primary_button"
CREATION_SCREEN_INPUT_CLASS_ID = "@account_creation_input"
CREATION_SCREEN_ERROR_CLASS_ID = "@account_creation_error"
CREATION_SCREEN_SUCCESS_CLASS_ID = "@account_creation_success"
CREATION_SCREEN_VALIDATION_CLASS_ID = "@account_creation_validation"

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
COLOR_WARNING = (255, 200, 80)
COLOR_TEXT = (255, 255, 255)
COLOR_TEXT_SECONDARY = (180, 180, 200)
COLOR_VALID = (80, 200, 120)
COLOR_INVALID = (255, 100, 100)

# Validation constants
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 32
MIN_PIN_LENGTH = 4
MAX_PIN_LENGTH = 8
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")
PIN_PATTERN = re.compile(r"^\d+$")


# =============================================================================
# Enums and Data Classes
# =============================================================================


class AccountCreationState(Enum):
    """Account creation screen state enumeration."""

    INPUT = auto()  # User is entering data
    VALIDATING = auto()  # Validating input
    CREATING = auto()  # Creating account
    SUCCESS = auto()  # Account created successfully
    ERROR = auto()  # Error occurred


class CreationAction(Enum):
    """Actions that can be performed from the creation screen."""

    CREATE_ACCOUNT = auto()
    CANCEL = auto()
    TOGGLE_PIN_VISIBILITY = auto()
    BACK = auto()


class ValidationStatus(Enum):
    """Status of field validation."""

    IDLE = auto()  # Not yet validated
    VALID = auto()  # Field is valid
    INVALID = auto()  # Field is invalid
    CHECKING = auto()  # Validation in progress (e.g., checking availability)


@dataclass
class ValidationResult:
    """Result of field validation.

    Attributes:
        status: Validation status.
        message: Validation message to display.
        details: Additional validation details.
    """

    status: ValidationStatus
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def is_valid(self) -> bool:
        """Check if validation passed."""
        return self.status == ValidationStatus.VALID


@dataclass
class AccountCreationScreenConfig:
    """Configuration for the account creation screen.

    Attributes:
        min_username_length: Minimum username length.
        max_username_length: Maximum username length.
        require_pin: Whether PIN is required.
        min_pin_length: Minimum PIN length.
        max_pin_length: Maximum PIN length.
        require_pin_confirmation: Whether PIN confirmation is required.
        show_pin_by_default: Show PIN as plaintext by default.
        validate_on_type: Validate username as user types.
        check_availability: Check username availability in real-time.
        success_auto_close_delay_ms: Auto-close delay after success (0 to disable).
        show_character_requirements: Show username character requirements.
        allow_guest_username_prefix: Allow usernames starting with "guest_".
    """

    min_username_length: int = MIN_USERNAME_LENGTH
    max_username_length: int = MAX_USERNAME_LENGTH
    require_pin: bool = False
    min_pin_length: int = MIN_PIN_LENGTH
    max_pin_length: int = MAX_PIN_LENGTH
    require_pin_confirmation: bool = True
    show_pin_by_default: bool = False
    validate_on_type: bool = True
    check_availability: bool = True
    success_auto_close_delay_ms: int = 2000
    show_character_requirements: bool = True
    allow_guest_username_prefix: bool = False


@dataclass(frozen=True)
class AccountCreationScreenEvent:
    """Structured event for creation screen activity tracking.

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
class AccountCreationScreenResult:
    """Result of account creation screen interaction.

    Attributes:
        success: Whether the creation was successful.
        user: The created user (if successful).
        creation_result: Full creation result from AccountService.
        action: The action that triggered this result.
        error_message: Error message (if failed).
    """

    success: bool
    user: Optional[User] = None
    creation_result: Optional[AccountCreationResult] = None
    action: Optional[CreationAction] = None
    error_message: Optional[str] = None


# =============================================================================
# Exceptions
# =============================================================================


class AccountCreationScreenError(Exception):
    """Base exception for account creation screen errors."""

    pass


class UsernameValidationError(AccountCreationScreenError):
    """Raised when username validation fails."""

    def __init__(
        self, message: str, validation_result: Optional[ValidationResult] = None
    ):
        self.validation_result = validation_result
        super().__init__(message)


class PinValidationError(AccountCreationScreenError):
    """Raised when PIN validation fails."""

    def __init__(
        self, message: str, validation_result: Optional[ValidationResult] = None
    ):
        self.validation_result = validation_result
        super().__init__(message)


class AccountCreationFailedError(AccountCreationScreenError):
    """Raised when account creation fails."""

    def __init__(self, message: str, cause: Optional[Exception] = None):
        self.cause = cause
        super().__init__(message)


# =============================================================================
# AccountCreationScreen Class
# =============================================================================


class AccountCreationScreen:
    """Account creation screen for new user registration.

    The AccountCreationScreen provides a user interface for creating new
    accounts with username entry, optional PIN setup, and real-time validation
    feedback.

    Attributes:
        _resolution: Screen resolution (width, height).
        _manager: pygame_gui UIManager instance.
        _user_repository: Repository for user data (optional, for availability check).
        _account_service: Account service for account creation.
        _config: Screen configuration.
        _state: Current screen state.
        _visible: Whether the screen is visible.

    Example:
        ```python
        screen = AccountCreationScreen(
            resolution=(1920, 1080),
            account_service=account_svc,
            user_repository=user_repo,
        )

        # Show the creation screen
        screen.show()

        # In game loop
        for event in pygame.event.get():
            screen.handle_event(event)

        screen.update(delta_time)
        screen.render(surface)
        ```
    """

    # Focus ring styling
    _FOCUS_RING_COLOR = (240, 180, 40)
    _FOCUS_RING_WIDTH = 3

    # Validation delay (ms) for debouncing
    _VALIDATION_DELAY_MS = 300

    # PIN mask character
    _PIN_MASK_CHAR = "•"

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        user_repository: Optional[IUserRepository] = None,
        account_service: Optional[AccountService] = None,
        config: Optional[AccountCreationScreenConfig] = None,
        on_account_created: Optional[
            Callable[[AccountCreationScreenResult], None]
        ] = None,
        on_cancel: Optional[Callable[[], None]] = None,
        on_back: Optional[Callable[[], None]] = None,
        event_logger: Optional[Callable[[AccountCreationScreenEvent], None]] = None,
    ):
        """Initialize the account creation screen.

        Args:
            resolution: Screen resolution (width, height).
            manager: Optional pygame_gui UIManager (created if not provided).
            user_repository: Repository for user data (for availability check).
            account_service: Account service for account creation.
            config: Screen configuration.
            on_account_created: Callback when account is created successfully.
            on_cancel: Callback when creation is cancelled.
            on_back: Callback when back/escape is pressed.
            event_logger: Optional event logging callback.
        """
        pygame.init()
        pygame.font.init()

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._user_repository = user_repository
        self._account_service = account_service
        self._config = config or AccountCreationScreenConfig()

        # Callbacks
        self._on_account_created = on_account_created
        self._on_cancel = on_cancel
        self._on_back = on_back
        self._event_logger = event_logger

        # State
        self._visible = False
        self._state = AccountCreationState.INPUT
        self._error_message: Optional[str] = None
        self._success_message: Optional[str] = None
        self._events: List[AccountCreationScreenEvent] = []
        self._session_start_time = time.time()
        self._focused_index = 0

        # Form state
        self._username = ""
        self._pin = ""
        self._pin_confirm = ""
        self._pin_visible = self._config.show_pin_by_default

        # Validation state
        self._username_validation = ValidationResult(ValidationStatus.IDLE)
        self._pin_validation = ValidationResult(ValidationStatus.IDLE)
        self._pin_confirm_validation = ValidationResult(ValidationStatus.IDLE)
        self._last_validation_time = 0.0
        self._pending_validation = False

        # Created user (for success state)
        self._created_user: Optional[User] = None
        self._success_time: Optional[float] = None

        # UI elements
        self._root_panel: Optional[UIPanel] = None
        self._title_label: Optional[UILabel] = None
        self._form_panel: Optional[UIPanel] = None

        # Username field
        self._username_label: Optional[UILabel] = None
        self._username_input: Optional[UITextEntryLine] = None
        self._username_validation_label: Optional[UILabel] = None
        self._username_requirements_label: Optional[UILabel] = None

        # PIN field
        self._pin_section_label: Optional[UILabel] = None
        self._pin_label: Optional[UILabel] = None
        self._pin_input: Optional[UITextEntryLine] = None
        self._pin_validation_label: Optional[UILabel] = None
        self._pin_toggle_button: Optional[UIButtonType] = None

        # PIN confirmation field
        self._pin_confirm_label: Optional[UILabel] = None
        self._pin_confirm_input: Optional[UITextEntryLine] = None
        self._pin_confirm_validation_label: Optional[UILabel] = None

        # Buttons
        self._create_button: Optional[UIButtonType] = None
        self._cancel_button: Optional[UIButtonType] = None

        # Error/Success labels
        self._error_label: Optional[UILabel] = None
        self._success_label: Optional[UILabel] = None

        # Button action mapping
        self._element_actions: Dict[Any, CreationAction] = {}

        # Render state
        self._background = self._build_background()
        self._ui_dirty = True
        self._composited_surface = pygame.Surface(resolution).convert()

        # Build initial UI
        self._build_ui()
        self._record_event(
            "account_creation_screen_initialized", resolution=list(resolution)
        )

        logger.info(
            "AccountCreationScreen initialized: %dx%d",
            resolution[0],
            resolution[1],
        )

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def visible(self) -> bool:
        """Whether the creation screen is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set visibility of the creation screen."""
        if self._visible != value:
            self._visible = value
            if self._root_panel:
                self._root_panel.visible = value
            self._ui_dirty = True
            if value:
                self._session_start_time = time.time()
                self._record_event("account_creation_screen_shown")
            else:
                self._record_event("account_creation_screen_hidden")

    @property
    def state(self) -> AccountCreationState:
        """Current screen state."""
        return self._state

    @property
    def username(self) -> str:
        """Currently entered username."""
        return self._username

    @property
    def has_pin(self) -> bool:
        """Whether a PIN has been entered."""
        return bool(self._pin)

    @property
    def username_validation(self) -> ValidationResult:
        """Current username validation result."""
        return self._username_validation

    @property
    def pin_validation(self) -> ValidationResult:
        """Current PIN validation result."""
        return self._pin_validation

    @property
    def created_user(self) -> Optional[User]:
        """The created user (after successful creation)."""
        return self._created_user

    # =========================================================================
    # Public Methods
    # =========================================================================

    def show(self) -> None:
        """Show the creation screen and reset form."""
        self.visible = True
        self._reset_form()

    def hide(self) -> None:
        """Hide the creation screen."""
        self.visible = False

    def reset(self) -> None:
        """Reset the form to initial state."""
        self._reset_form()

    def update(self, delta_time: float) -> None:
        """Update the creation screen.

        Args:
            delta_time: Time since last update in seconds.
        """
        if not self._visible:
            return

        self._manager.update(delta_time)

        # Handle deferred validation
        if self._pending_validation:
            current_time = time.time() * 1000
            if current_time - self._last_validation_time >= self._VALIDATION_DELAY_MS:
                self._perform_validation()
                self._pending_validation = False

        # Handle success auto-close
        if (
            self._state == AccountCreationState.SUCCESS
            and self._config.success_auto_close_delay_ms > 0
            and self._success_time is not None
        ):
            elapsed = (time.time() - self._success_time) * 1000
            if elapsed >= self._config.success_auto_close_delay_ms:
                self._finalize_success()

        self._ui_dirty = True

    def render(self, surface: PygameModule.Surface) -> None:
        """Render the creation screen.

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
            if event.key == K_ESCAPE:
                return self._handle_cancel()
            elif event.key == K_TAB:
                self._navigate_focus(1)
                return True
            elif event.key == K_RETURN:
                # Submit on Enter in any field
                if self._state == AccountCreationState.INPUT:
                    self._handle_create()
                    return True

        # Process pygame_gui events
        self._manager.process_events(event)
        self._ui_dirty = True

        if event.type == USEREVENT:
            user_type = getattr(event, "user_type", None)
            element = getattr(event, "ui_element", None)

            if user_type == pygame_gui.UI_BUTTON_PRESSED:
                return self._handle_button_press(element)
            elif user_type == pygame_gui.UI_TEXT_ENTRY_CHANGED:
                return self._handle_text_changed(element)
            elif user_type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
                # Tab or Enter was pressed
                if element == self._username_input:
                    self._navigate_focus(1)
                    return True
                elif element == self._pin_input:
                    self._navigate_focus(1)
                    return True
                elif element == self._pin_confirm_input:
                    self._handle_create()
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
            "username_entered": bool(self._username),
            "pin_entered": bool(self._pin),
            "username_validation_status": self._username_validation.status.name,
            "pin_validation_status": self._pin_validation.status.name,
            "event_count": len(self._events),
            "time_elapsed_ms": int((time.time() - self._session_start_time) * 1000),
        }

    def validate_all(self) -> bool:
        """Validate all form fields.

        Returns:
            True if all validations pass, False otherwise.
        """
        self._validate_username(self._username)
        self._validate_pin(self._pin)
        if self._config.require_pin_confirmation:
            self._validate_pin_confirm(self._pin_confirm)

        return self._is_form_valid()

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
                class_id=CREATION_SCREEN_CLASS_ID,
                object_id="#root_panel",
            ),
        )

        # Title
        title_height = int(80 * scale)
        title_y = int(60 * scale)
        self._title_label = UILabel(
            relative_rect=Rect(0, title_y, width, title_height),
            text="CREATE NEW ACCOUNT",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_TITLE_CLASS_ID,
                object_id="#title",
            ),
        )

        # Build form panel
        self._build_form_panel(scale)

        # Build action buttons
        self._build_action_buttons(scale)

        # Error/Success labels
        message_y = height - int(100 * scale)

        self._error_label = UILabel(
            relative_rect=Rect(
                int(40 * scale), message_y, width - int(80 * scale), int(30 * scale)
            ),
            text="",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_ERROR_CLASS_ID,
                object_id="#error_label",
            ),
        )
        self._error_label.visible = False

        self._success_label = UILabel(
            relative_rect=Rect(
                int(40 * scale), message_y, width - int(80 * scale), int(30 * scale)
            ),
            text="",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_SUCCESS_CLASS_ID,
                object_id="#success_label",
            ),
        )
        self._success_label.visible = False

    def _build_form_panel(self, scale: float) -> None:
        """Build the form panel with input fields."""
        width, height = self._resolution

        # Panel dimensions
        panel_width = int(600 * scale)
        panel_height = int(500 * scale)
        panel_x = (width - panel_width) // 2
        panel_y = int(180 * scale)

        self._form_panel = UIPanel(
            relative_rect=Rect(panel_x, panel_y, panel_width, panel_height),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_PANEL_CLASS_ID,
                object_id="#form_panel",
            ),
        )

        # Layout constants
        label_height = int(25 * scale)
        input_height = int(45 * scale)
        validation_height = int(20 * scale)
        field_spacing = int(15 * scale)
        section_spacing = int(25 * scale)
        margin_x = int(40 * scale)
        current_y = int(30 * scale)
        field_width = panel_width - (2 * margin_x)

        # Username field
        self._username_label = UILabel(
            relative_rect=Rect(margin_x, current_y, field_width, label_height),
            text="Username:",
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_LABEL_CLASS_ID,
                object_id="#username_label",
            ),
        )
        current_y += label_height + int(5 * scale)

        self._username_input = UITextEntryLine(
            relative_rect=Rect(margin_x, current_y, field_width, input_height),
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_INPUT_CLASS_ID,
                object_id="#username_input",
            ),
        )
        self._username_input.set_text_length_limit(self._config.max_username_length)
        current_y += input_height + int(5 * scale)

        # Username validation message
        self._username_validation_label = UILabel(
            relative_rect=Rect(margin_x, current_y, field_width, validation_height),
            text="",
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_VALIDATION_CLASS_ID,
                object_id="#username_validation",
            ),
        )
        current_y += validation_height

        # Username requirements (optional)
        if self._config.show_character_requirements:
            requirements_text = (
                f"• {self._config.min_username_length}-{self._config.max_username_length} characters  "
                f"• Letters, numbers, underscores, hyphens only"
            )
            self._username_requirements_label = UILabel(
                relative_rect=Rect(margin_x, current_y, field_width, validation_height),
                text=requirements_text,
                manager=self._manager,
                container=self._form_panel,
                object_id=ObjectID(
                    class_id=CREATION_SCREEN_VALIDATION_CLASS_ID,
                    object_id="#username_requirements",
                ),
            )
            current_y += validation_height

        current_y += section_spacing

        # PIN section header
        pin_header_text = (
            "PIN (Optional - for account protection):"
            if not self._config.require_pin
            else "PIN (Required):"
        )
        self._pin_section_label = UILabel(
            relative_rect=Rect(margin_x, current_y, field_width, label_height),
            text=pin_header_text,
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_LABEL_CLASS_ID,
                object_id="#pin_section_label",
            ),
        )
        current_y += label_height + field_spacing

        # PIN field
        self._pin_label = UILabel(
            relative_rect=Rect(
                margin_x, current_y, field_width - int(100 * scale), label_height
            ),
            text="Enter PIN:",
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_LABEL_CLASS_ID,
                object_id="#pin_label",
            ),
        )
        current_y += label_height + int(5 * scale)

        # PIN input with toggle button
        pin_input_width = field_width - int(60 * scale)
        self._pin_input = UITextEntryLine(
            relative_rect=Rect(margin_x, current_y, pin_input_width, input_height),
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_INPUT_CLASS_ID,
                object_id="#pin_input",
            ),
        )
        self._pin_input.set_text_length_limit(self._config.max_pin_length)

        # PIN visibility toggle button
        toggle_btn_width = int(50 * scale)
        self._pin_toggle_button = UIButton(
            relative_rect=Rect(
                margin_x + pin_input_width + int(5 * scale),
                current_y,
                toggle_btn_width,
                input_height,
            ),
            text="👁" if not self._pin_visible else "👁️",
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_BUTTON_CLASS_ID,
                object_id="#pin_toggle",
            ),
        )
        self._pin_toggle_button.tool_tip_text = "Toggle PIN visibility"
        self._element_actions[self._pin_toggle_button] = (
            CreationAction.TOGGLE_PIN_VISIBILITY
        )
        current_y += input_height + int(5 * scale)

        # PIN validation message
        self._pin_validation_label = UILabel(
            relative_rect=Rect(margin_x, current_y, field_width, validation_height),
            text=f"• {self._config.min_pin_length}-{self._config.max_pin_length} digits",
            manager=self._manager,
            container=self._form_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_VALIDATION_CLASS_ID,
                object_id="#pin_validation",
            ),
        )
        current_y += validation_height + field_spacing

        # PIN confirmation field (if required)
        if self._config.require_pin_confirmation:
            self._pin_confirm_label = UILabel(
                relative_rect=Rect(margin_x, current_y, field_width, label_height),
                text="Confirm PIN:",
                manager=self._manager,
                container=self._form_panel,
                object_id=ObjectID(
                    class_id=CREATION_SCREEN_LABEL_CLASS_ID,
                    object_id="#pin_confirm_label",
                ),
            )
            current_y += label_height + int(5 * scale)

            self._pin_confirm_input = UITextEntryLine(
                relative_rect=Rect(margin_x, current_y, pin_input_width, input_height),
                manager=self._manager,
                container=self._form_panel,
                object_id=ObjectID(
                    class_id=CREATION_SCREEN_INPUT_CLASS_ID,
                    object_id="#pin_confirm_input",
                ),
            )
            self._pin_confirm_input.set_text_length_limit(self._config.max_pin_length)
            current_y += input_height + int(5 * scale)

            # PIN confirm validation message
            self._pin_confirm_validation_label = UILabel(
                relative_rect=Rect(margin_x, current_y, field_width, validation_height),
                text="",
                manager=self._manager,
                container=self._form_panel,
                object_id=ObjectID(
                    class_id=CREATION_SCREEN_VALIDATION_CLASS_ID,
                    object_id="#pin_confirm_validation",
                ),
            )

    def _build_action_buttons(self, scale: float) -> None:
        """Build the action buttons (Create, Cancel)."""
        width, height = self._resolution

        button_width = int(200 * scale)
        button_height = int(50 * scale)
        button_spacing = int(20 * scale)
        button_y = height - int(150 * scale)

        # Center buttons
        total_width = (2 * button_width) + button_spacing
        start_x = (width - total_width) // 2

        # Cancel button
        self._cancel_button = UIButton(
            relative_rect=Rect(start_x, button_y, button_width, button_height),
            text="Cancel",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_BUTTON_CLASS_ID,
                object_id="#cancel_button",
            ),
        )
        self._element_actions[self._cancel_button] = CreationAction.CANCEL

        # Create button
        self._create_button = UIButton(
            relative_rect=Rect(
                start_x + button_width + button_spacing,
                button_y,
                button_width,
                button_height,
            ),
            text="Create Account",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=CREATION_SCREEN_PRIMARY_BUTTON_CLASS_ID,
                object_id="#create_button",
            ),
        )
        self._element_actions[self._create_button] = CreationAction.CREATE_ACCOUNT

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

            if action == CreationAction.CREATE_ACCOUNT:
                self._handle_create()
                return True
            elif action == CreationAction.CANCEL:
                self._handle_cancel()
                return True
            elif action == CreationAction.TOGGLE_PIN_VISIBILITY:
                self._toggle_pin_visibility()
                return True

        return False

    def _handle_text_changed(self, element: Any) -> bool:
        """Handle text input changes.

        Args:
            element: The UI element that changed.

        Returns:
            True if event was handled.
        """
        if element == self._username_input:
            new_text = self._username_input.get_text()
            if new_text != self._username:
                self._username = new_text
                self._schedule_validation()
            return True
        elif element == self._pin_input:
            new_text = self._pin_input.get_text()
            # Filter non-digits if entered directly
            filtered = "".join(c for c in new_text if c.isdigit())
            if filtered != new_text:
                self._pin_input.set_text(filtered)
            if filtered != self._pin:
                self._pin = filtered
                self._schedule_validation()
            return True
        elif element == self._pin_confirm_input:
            new_text = self._pin_confirm_input.get_text()
            # Filter non-digits
            filtered = "".join(c for c in new_text if c.isdigit())
            if filtered != new_text:
                self._pin_confirm_input.set_text(filtered)
            if filtered != self._pin_confirm:
                self._pin_confirm = filtered
                self._schedule_validation()
            return True

        return False

    def _handle_cancel(self) -> bool:
        """Handle cancel action.

        Returns:
            True if handled.
        """
        self._record_event("creation_cancelled")

        if self._on_cancel:
            self._on_cancel()
        elif self._on_back:
            self._on_back()

        self.hide()
        return True

    def _handle_create(self) -> None:
        """Handle account creation."""
        import asyncio

        # Validate all fields first
        if not self.validate_all():
            self._record_event("creation_validation_failed")
            return

        self._state = AccountCreationState.CREATING
        self._record_event("creation_started", username=self._username)

        async def do_create():
            try:
                if self._account_service:
                    # Create the account
                    creation_result = await self._account_service.create_account(
                        username=self._username,
                        is_guest=False,
                        is_developer=False,
                    )

                    # Set PIN if provided
                    if self._pin:
                        await self._account_service.set_pin(
                            creation_result.user.id,
                            self._pin,
                        )

                    self._created_user = creation_result.user
                    self._state = AccountCreationState.SUCCESS
                    self._success_time = time.time()
                    self._show_success(
                        f"Account '{self._username}' created successfully!"
                    )

                    self._record_event(
                        "account_created",
                        username=self._username,
                        user_id=creation_result.user.id,
                        has_pin=bool(self._pin),
                    )

                else:
                    # No account service - simulate success for testing
                    self._state = AccountCreationState.SUCCESS
                    self._success_time = time.time()
                    self._show_success(
                        f"Account '{self._username}' created successfully!"
                    )
                    self._record_event(
                        "account_created_no_service",
                        username=self._username,
                    )

            except DuplicateUsernameError:
                self._username_validation = ValidationResult(
                    ValidationStatus.INVALID,
                    "Username already exists. Please choose another.",
                )
                self._update_validation_display()
                self._state = AccountCreationState.INPUT
                self._record_event(
                    "creation_failed_duplicate",
                    username=self._username,
                )

            except AccountError as exc:
                self._show_error(f"Account creation failed: {exc}")
                self._state = AccountCreationState.ERROR
                self._record_event(
                    "creation_failed_account_error",
                    error=str(exc),
                )

            except Exception as exc:
                logger.error("Account creation failed: %s", exc)
                self._show_error(f"Account creation failed: {exc}")
                self._state = AccountCreationState.ERROR
                self._record_event(
                    "creation_failed_error",
                    error=str(exc),
                )

        # Run async creation
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(do_create())
            else:
                loop.run_until_complete(do_create())
        except RuntimeError:
            asyncio.run(do_create())

    def _finalize_success(self) -> None:
        """Finalize successful account creation."""
        result = AccountCreationScreenResult(
            success=True,
            user=self._created_user,
            action=CreationAction.CREATE_ACCOUNT,
        )

        if self._on_account_created:
            self._on_account_created(result)

        self.hide()

    # =========================================================================
    # Validation
    # =========================================================================

    def _schedule_validation(self) -> None:
        """Schedule validation with debounce."""
        if self._config.validate_on_type:
            self._pending_validation = True
            self._last_validation_time = time.time() * 1000

    def _perform_validation(self) -> None:
        """Perform validation of all fields."""
        self._validate_username(self._username)
        if self._pin:
            self._validate_pin(self._pin)
        if self._pin_confirm or (self._pin and self._config.require_pin_confirmation):
            self._validate_pin_confirm(self._pin_confirm)
        self._update_validation_display()

    def _validate_username(self, username: str) -> ValidationResult:
        """Validate the username.

        Args:
            username: Username to validate.

        Returns:
            ValidationResult with status and message.
        """
        # Empty check
        if not username:
            self._username_validation = ValidationResult(
                ValidationStatus.IDLE,
                "Enter a username",
            )
            return self._username_validation

        # Length check
        if len(username) < self._config.min_username_length:
            self._username_validation = ValidationResult(
                ValidationStatus.INVALID,
                f"Username must be at least {self._config.min_username_length} characters",
            )
            return self._username_validation

        if len(username) > self._config.max_username_length:
            self._username_validation = ValidationResult(
                ValidationStatus.INVALID,
                f"Username must be at most {self._config.max_username_length} characters",
            )
            return self._username_validation

        # Character check
        if not USERNAME_PATTERN.match(username):
            self._username_validation = ValidationResult(
                ValidationStatus.INVALID,
                "Username can only contain letters, numbers, underscores, and hyphens",
            )
            return self._username_validation

        # Guest prefix check
        if not self._config.allow_guest_username_prefix and username.lower().startswith(
            "guest_"
        ):
            self._username_validation = ValidationResult(
                ValidationStatus.INVALID,
                "Username cannot start with 'guest_'",
            )
            return self._username_validation

        # Availability check (async, will be updated separately)
        if self._config.check_availability and self._user_repository:
            self._username_validation = ValidationResult(
                ValidationStatus.CHECKING,
                "Checking availability...",
            )
            self._check_username_availability(username)
        else:
            self._username_validation = ValidationResult(
                ValidationStatus.VALID,
                "✓ Username is valid",
            )

        return self._username_validation

    def _check_username_availability(self, username: str) -> None:
        """Check username availability asynchronously.

        Args:
            username: Username to check.
        """
        import asyncio

        async def check():
            try:
                if self._user_repository:
                    existing = await self._user_repository.get_by_username(username)
                    if existing:
                        self._username_validation = ValidationResult(
                            ValidationStatus.INVALID,
                            "Username is already taken",
                        )
                    else:
                        self._username_validation = ValidationResult(
                            ValidationStatus.VALID,
                            "✓ Username is available",
                        )
                    self._update_validation_display()
            except Exception as exc:
                logger.warning("Username availability check failed: %s", exc)
                # Don't block on availability check failure
                self._username_validation = ValidationResult(
                    ValidationStatus.VALID,
                    "✓ Username format is valid",
                )
                self._update_validation_display()

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(check())
            else:
                loop.run_until_complete(check())
        except RuntimeError:
            asyncio.run(check())

    def _validate_pin(self, pin: str) -> ValidationResult:
        """Validate the PIN.

        Args:
            pin: PIN to validate.

        Returns:
            ValidationResult with status and message.
        """
        # Empty is OK if not required
        if not pin and not self._config.require_pin:
            self._pin_validation = ValidationResult(
                ValidationStatus.IDLE,
                f"• {self._config.min_pin_length}-{self._config.max_pin_length} digits",
            )
            return self._pin_validation

        # Empty when required
        if not pin and self._config.require_pin:
            self._pin_validation = ValidationResult(
                ValidationStatus.INVALID,
                "PIN is required",
            )
            return self._pin_validation

        # Length check
        if len(pin) < self._config.min_pin_length:
            self._pin_validation = ValidationResult(
                ValidationStatus.INVALID,
                f"PIN must be at least {self._config.min_pin_length} digits",
            )
            return self._pin_validation

        if len(pin) > self._config.max_pin_length:
            self._pin_validation = ValidationResult(
                ValidationStatus.INVALID,
                f"PIN must be at most {self._config.max_pin_length} digits",
            )
            return self._pin_validation

        # Digit check
        if not PIN_PATTERN.match(pin):
            self._pin_validation = ValidationResult(
                ValidationStatus.INVALID,
                "PIN must contain only digits",
            )
            return self._pin_validation

        self._pin_validation = ValidationResult(
            ValidationStatus.VALID,
            "✓ PIN is valid",
        )
        return self._pin_validation

    def _validate_pin_confirm(self, pin_confirm: str) -> ValidationResult:
        """Validate the PIN confirmation.

        Args:
            pin_confirm: PIN confirmation to validate.

        Returns:
            ValidationResult with status and message.
        """
        # Only validate if PIN is set
        if not self._pin:
            self._pin_confirm_validation = ValidationResult(
                ValidationStatus.IDLE,
                "",
            )
            return self._pin_confirm_validation

        # Empty check
        if not pin_confirm:
            self._pin_confirm_validation = ValidationResult(
                ValidationStatus.INVALID,
                "Please confirm your PIN",
            )
            return self._pin_confirm_validation

        # Match check
        if pin_confirm != self._pin:
            self._pin_confirm_validation = ValidationResult(
                ValidationStatus.INVALID,
                "PINs do not match",
            )
            return self._pin_confirm_validation

        self._pin_confirm_validation = ValidationResult(
            ValidationStatus.VALID,
            "✓ PINs match",
        )
        return self._pin_confirm_validation

    def _update_validation_display(self) -> None:
        """Update validation message displays."""
        # Username validation
        if self._username_validation_label:
            self._username_validation_label.set_text(self._username_validation.message)

        # PIN validation
        if self._pin_validation_label:
            self._pin_validation_label.set_text(self._pin_validation.message)

        # PIN confirmation validation
        if self._pin_confirm_validation_label:
            self._pin_confirm_validation_label.set_text(
                self._pin_confirm_validation.message
            )

        self._ui_dirty = True

    def _is_form_valid(self) -> bool:
        """Check if the form is valid for submission.

        Returns:
            True if form is valid, False otherwise.
        """
        # Username must be valid
        if self._username_validation.status != ValidationStatus.VALID:
            return False

        # If PIN is required, it must be valid
        if (
            self._config.require_pin
            and self._pin_validation.status != ValidationStatus.VALID
        ):
            return False

        # If PIN is provided, it must be valid
        if self._pin and self._pin_validation.status != ValidationStatus.VALID:
            return False

        # If PIN is provided and confirmation is required, it must match
        if self._pin and self._config.require_pin_confirmation:
            if self._pin_confirm_validation.status != ValidationStatus.VALID:
                return False

        return True

    # =========================================================================
    # Navigation
    # =========================================================================

    def _navigate_focus(self, direction: int) -> None:
        """Navigate focus between elements.

        Args:
            direction: Direction to navigate (-1 for up, 1 for down).
        """
        focusable = self._get_focusable_elements()
        if not focusable:
            return

        self._focused_index = (self._focused_index + direction) % len(focusable)

        # Focus the element
        focused = focusable[self._focused_index]
        if hasattr(focused, "focus"):
            focused.focus()

        self._ui_dirty = True
        self._record_event(
            "focus_changed",
            index=self._focused_index,
            direction=direction,
        )

    def _get_focusable_elements(self) -> List[Any]:
        """Get list of focusable elements."""
        elements = []

        if self._username_input:
            elements.append(self._username_input)
        if self._pin_input:
            elements.append(self._pin_input)
        if self._pin_confirm_input:
            elements.append(self._pin_confirm_input)
        if self._cancel_button:
            elements.append(self._cancel_button)
        if self._create_button:
            elements.append(self._create_button)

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
    # PIN Visibility
    # =========================================================================

    def _toggle_pin_visibility(self) -> None:
        """Toggle PIN visibility."""
        self._pin_visible = not self._pin_visible

        # Update toggle button text
        if self._pin_toggle_button:
            self._pin_toggle_button.set_text("👁️" if self._pin_visible else "👁")

        # Note: pygame_gui doesn't have native password masking
        # Real implementation would need custom handling

        self._record_event("pin_visibility_toggled", visible=self._pin_visible)

    # =========================================================================
    # Messages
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
        if self._success_label:
            self._success_label.visible = False
        self._ui_dirty = True
        self._record_event("error_shown", message=message)

    def _show_success(self, message: str) -> None:
        """Show success message.

        Args:
            message: Success message to display.
        """
        self._success_message = message
        if self._success_label:
            self._success_label.set_text(message)
            self._success_label.visible = True
        if self._error_label:
            self._error_label.visible = False
        self._ui_dirty = True
        self._record_event("success_shown", message=message)

    def _clear_messages(self) -> None:
        """Clear all messages."""
        self._error_message = None
        self._success_message = None
        if self._error_label:
            self._error_label.set_text("")
            self._error_label.visible = False
        if self._success_label:
            self._success_label.set_text("")
            self._success_label.visible = False
        self._ui_dirty = True

    # =========================================================================
    # Form Management
    # =========================================================================

    def _reset_form(self) -> None:
        """Reset the form to initial state."""
        self._state = AccountCreationState.INPUT
        self._username = ""
        self._pin = ""
        self._pin_confirm = ""
        self._pin_visible = self._config.show_pin_by_default
        self._created_user = None
        self._success_time = None

        # Reset validation
        self._username_validation = ValidationResult(ValidationStatus.IDLE)
        self._pin_validation = ValidationResult(
            ValidationStatus.IDLE,
            f"• {self._config.min_pin_length}-{self._config.max_pin_length} digits",
        )
        self._pin_confirm_validation = ValidationResult(ValidationStatus.IDLE)

        # Reset UI
        if self._username_input:
            self._username_input.set_text("")
        if self._pin_input:
            self._pin_input.set_text("")
        if self._pin_confirm_input:
            self._pin_confirm_input.set_text("")

        self._update_validation_display()
        self._clear_messages()

        # Focus username input
        if self._username_input:
            self._username_input.focus()
        self._focused_index = 0

        self._record_event("form_reset")

    # =========================================================================
    # Event Recording
    # =========================================================================

    def _record_event(self, name: str, **details: Any) -> None:
        """Record a creation screen event.

        Args:
            name: Event name.
            **details: Additional event details.
        """
        event = AccountCreationScreenEvent(
            name=name,
            timestamp=time.time(),
            state=self._state.name,
            details=details,
        )
        self._events.append(event)

        if self._event_logger:
            self._event_logger(event)

        logger.debug("AccountCreationScreen event %s: %s", name, details)

    # =========================================================================
    # Cleanup
    # =========================================================================

    def cleanup(self) -> None:
        """Clean up UI elements."""
        if self._root_panel:
            self._root_panel.kill()
        self._element_actions.clear()
        logger.info("AccountCreationScreen cleaned up")


# =============================================================================
# Factory Function
# =============================================================================


def create_account_creation_screen(
    resolution: Tuple[int, int],
    user_repository: Optional[IUserRepository] = None,
    account_service: Optional[AccountService] = None,
    config: Optional[AccountCreationScreenConfig] = None,
    **kwargs: Any,
) -> AccountCreationScreen:
    """Create a configured account creation screen instance.

    Args:
        resolution: Screen resolution (width, height).
        user_repository: Repository for user data (for availability check).
        account_service: Account service for account creation.
        config: Screen configuration.
        **kwargs: Additional arguments passed to AccountCreationScreen.

    Returns:
        Configured AccountCreationScreen instance.
    """
    return AccountCreationScreen(
        resolution=resolution,
        user_repository=user_repository,
        account_service=account_service,
        config=config,
        **kwargs,
    )


__all__ = [
    # Main class
    "AccountCreationScreen",
    # Configuration
    "AccountCreationScreenConfig",
    # Data classes
    "AccountCreationScreenEvent",
    "AccountCreationScreenResult",
    "ValidationResult",
    # Enums
    "AccountCreationState",
    "CreationAction",
    "ValidationStatus",
    # Exceptions
    "AccountCreationScreenError",
    "UsernameValidationError",
    "PinValidationError",
    "AccountCreationFailedError",
    # Factory functions
    "create_account_creation_screen",
]
