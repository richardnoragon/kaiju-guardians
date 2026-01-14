"""Role-Based Menus for accounts system.

This module provides role-based menu classes for the Kaiju Guardians system.
Different menus are displayed based on user roles (Player, Admin, Developer)
with permission-based item visibility.

Features:
    - BaseRoleMenu: Abstract base class for role-based menus
    - PlayerMenu: Standard player menu items
    - AdminMenu: Administrative menu items
    - DeveloperMenu: Developer-only menu items
    - MenuManager: Central menu selection and management
    - Permission-based menu item visibility
    - Keyboard and mouse navigation
    - pygame_gui integration

Implementation Notes (2025-12-30):
    - Phase 7.3 of the accounts system implementation
    - Uses pygame_gui for UI components
    - Integrates with PermissionService for permission checking
    - Follows project UI patterns from LoginScreen and AccountCreationScreen
    - Supports responsive layouts
"""

from __future__ import annotations

import importlib
import logging
import time
import uuid
from abc import ABC, abstractmethod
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
    Set,
    Tuple,
    Type,
    Union,
    cast,
)

from kaiju_guardians.accounts.exceptions import PermissionDeniedError
from kaiju_guardians.accounts.models import Permission, Role, User
from kaiju_guardians.accounts.repositories.interfaces import (
    IRoleRepository,
    IUserRoleRepository,
)
from kaiju_guardians.accounts.services.permission_service import PermissionService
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
MENU_CLASS_ID = "@role_menu"
MENU_PANEL_CLASS_ID = "@role_menu_panel"
MENU_TITLE_CLASS_ID = "@role_menu_title"
MENU_BUTTON_CLASS_ID = "@role_menu_button"
MENU_LABEL_CLASS_ID = "@role_menu_label"
MENU_SEPARATOR_CLASS_ID = "@role_menu_separator"
MENU_DISABLED_CLASS_ID = "@role_menu_disabled"

# Pygame constants
SRCALPHA = getattr(pygame, "SRCALPHA", 65536)
KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_ESCAPE = getattr(pygame, "K_ESCAPE", 27)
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
COLOR_DISABLED = (100, 100, 110)


# =============================================================================
# Enums and Data Classes
# =============================================================================


class MenuItemType(Enum):
    """Types of menu items."""

    BUTTON = auto()  # Clickable button
    SEPARATOR = auto()  # Visual separator line
    LABEL = auto()  # Non-clickable label
    SUBMENU = auto()  # Opens a submenu


class MenuSection(Enum):
    """Menu sections for organizing items."""

    MAIN = auto()  # Main game actions
    ACCOUNT = auto()  # Account-related actions
    SETTINGS = auto()  # Settings and configuration
    ADMIN = auto()  # Admin tools
    DEVELOPER = auto()  # Developer tools
    SYSTEM = auto()  # System actions (quit, etc.)


class MenuState(Enum):
    """Menu state enumeration."""

    IDLE = auto()  # Menu is idle/visible
    TRANSITIONING = auto()  # Transitioning between menus
    SUBMENU_OPEN = auto()  # A submenu is open
    HIDDEN = auto()  # Menu is hidden


@dataclass
class MenuItem:
    """Data class representing a menu item.

    Attributes:
        id: Unique identifier for the menu item.
        label: Display text for the item.
        item_type: Type of menu item (button, separator, etc.).
        section: Section this item belongs to.
        icon: Optional icon string (emoji or path).
        tooltip: Optional tooltip text.
        action: Optional action identifier for callbacks.
        required_permissions: Permissions required to see this item.
        shortcut: Optional keyboard shortcut display text.
        enabled: Whether the item is enabled.
        visible: Whether the item is visible.
        priority: Sort priority within section (lower = higher).
        submenu_id: ID of submenu to open (if item_type is SUBMENU).
        metadata: Additional item metadata.
    """

    id: str
    label: str
    item_type: MenuItemType = MenuItemType.BUTTON
    section: MenuSection = MenuSection.MAIN
    icon: Optional[str] = None
    tooltip: Optional[str] = None
    action: Optional[str] = None
    required_permissions: List[str] = field(default_factory=list)
    shortcut: Optional[str] = None
    enabled: bool = True
    visible: bool = True
    priority: int = 100
    submenu_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_display_text(self) -> str:
        """Get the full display text including icon."""
        if self.icon:
            return f"{self.icon} {self.label}"
        return self.label

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "label": self.label,
            "item_type": self.item_type.name,
            "section": self.section.name,
            "icon": self.icon,
            "tooltip": self.tooltip,
            "action": self.action,
            "required_permissions": self.required_permissions,
            "shortcut": self.shortcut,
            "enabled": self.enabled,
            "visible": self.visible,
            "priority": self.priority,
            "submenu_id": self.submenu_id,
            "metadata": self.metadata,
        }


@dataclass
class MenuConfig:
    """Configuration for role-based menus.

    Attributes:
        show_icons: Whether to show item icons.
        show_shortcuts: Whether to show keyboard shortcuts.
        show_tooltips: Whether to enable tooltips.
        animate_transitions: Whether to animate menu transitions.
        group_by_section: Whether to group items by section.
        show_section_headers: Whether to show section headers.
        max_visible_items: Maximum items visible without scrolling.
        hide_disabled_items: Whether to hide disabled items.
        button_height: Height of menu buttons in pixels.
        button_spacing: Spacing between buttons in pixels.
    """

    show_icons: bool = True
    show_shortcuts: bool = True
    show_tooltips: bool = True
    animate_transitions: bool = True
    group_by_section: bool = True
    show_section_headers: bool = True
    max_visible_items: int = 10
    hide_disabled_items: bool = False
    button_height: int = 50
    button_spacing: int = 8


@dataclass(frozen=True)
class MenuEvent:
    """Structured event for menu activity tracking.

    Attributes:
        name: Event name.
        timestamp: Event timestamp.
        menu_type: Type of menu that generated the event.
        item_id: ID of menu item involved (if applicable).
        details: Additional event details.
    """

    name: str
    timestamp: float
    menu_type: str
    item_id: Optional[str]
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
            "menu_type": self.menu_type,
            "item_id": self.item_id,
        }
        payload.update(self.details)
        return payload


@dataclass
class MenuSelectionResult:
    """Result of a menu item selection.

    Attributes:
        item: The selected menu item.
        action: Action identifier from the item.
        user_id: ID of user who made the selection.
        menu_type: Type of menu the selection was made from.
        timestamp: Time of selection.
    """

    item: MenuItem
    action: Optional[str]
    user_id: Optional[str] = None
    menu_type: str = ""
    timestamp: float = field(default_factory=time.time)


# =============================================================================
# Exceptions
# =============================================================================


class MenuError(Exception):
    """Base exception for menu errors."""

    pass


class MenuItemNotFoundError(MenuError):
    """Raised when a menu item is not found."""

    def __init__(self, item_id: str):
        self.item_id = item_id
        super().__init__(f"Menu item not found: {item_id}")


class MenuPermissionError(MenuError):
    """Raised when user lacks permission for a menu item."""

    def __init__(self, item_id: str, missing_permissions: List[str]):
        self.item_id = item_id
        self.missing_permissions = missing_permissions
        super().__init__(
            f"Permission denied for menu item '{item_id}': "
            f"missing {', '.join(missing_permissions)}"
        )


class MenuStateError(MenuError):
    """Raised for invalid menu state operations."""

    pass


class MenuNotRegisteredError(MenuError):
    """Raised when a menu type is not registered."""

    def __init__(self, menu_type: str):
        self.menu_type = menu_type
        super().__init__(f"Menu type not registered: {menu_type}")


# =============================================================================
# BaseRoleMenu Class
# =============================================================================


class BaseRoleMenu(ABC):
    """Abstract base class for role-based menus.

    This class provides the foundation for role-specific menus in the
    Kaiju Guardians system. Subclasses define their specific menu items
    and can customize rendering behavior.

    Attributes:
        _menu_type: Identifier for this menu type.
        _resolution: Screen resolution (width, height).
        _manager: pygame_gui UIManager instance.
        _config: Menu configuration.
        _items: List of menu items.
        _visible: Whether the menu is visible.
        _state: Current menu state.

    Example:
        ```python
        class CustomMenu(BaseRoleMenu):
            def _define_items(self) -> List[MenuItem]:
                return [
                    MenuItem(
                        id="custom_action",
                        label="Custom Action",
                        action="do_custom",
                    ),
                ]
        ```
    """

    # Focus ring styling
    _FOCUS_RING_COLOR = (240, 180, 40)
    _FOCUS_RING_WIDTH = 3

    def __init__(
        self,
        menu_type: str,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        config: Optional[MenuConfig] = None,
        user_permissions: Optional[Set[str]] = None,
        on_item_selected: Optional[Callable[[MenuSelectionResult], None]] = None,
        on_back: Optional[Callable[[], None]] = None,
        event_logger: Optional[Callable[[MenuEvent], None]] = None,
    ):
        """Initialize the base role menu.

        Args:
            menu_type: Identifier for this menu type.
            resolution: Screen resolution (width, height).
            manager: Optional pygame_gui UIManager (created if not provided).
            config: Menu configuration.
            user_permissions: Set of permissions the current user has.
            on_item_selected: Callback when a menu item is selected.
            on_back: Callback when back is pressed.
            event_logger: Optional event logging callback.
        """
        pygame.init()
        pygame.font.init()

        self._menu_type = menu_type
        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._config = config or MenuConfig()
        self._user_permissions = user_permissions or set()

        # Callbacks
        self._on_item_selected = on_item_selected
        self._on_back = on_back
        self._event_logger = event_logger

        # State
        self._visible = False
        self._state = MenuState.HIDDEN
        self._items: List[MenuItem] = []
        self._visible_items: List[MenuItem] = []
        self._focused_index = 0
        self._events: List[MenuEvent] = []

        # User context
        self._current_user_id: Optional[str] = None

        # UI elements
        self._root_panel: Optional[UIPanel] = None
        self._title_label: Optional[UILabel] = None
        self._menu_panel: Optional[UIPanel] = None
        self._item_buttons: List[UIButtonType] = []
        self._section_labels: Dict[MenuSection, UILabel] = {}
        self._separators: List[UIPanel] = []

        # Button mapping
        self._button_to_item: Dict[Any, MenuItem] = {}

        # Render state
        self._ui_dirty = True

        # Define items (subclass responsibility)
        self._items = self._define_items()
        self._update_visible_items()

        logger.info("%s menu initialized", self._menu_type)

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def menu_type(self) -> str:
        """Get the menu type identifier."""
        return self._menu_type

    @property
    def visible(self) -> bool:
        """Whether the menu is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set menu visibility."""
        if self._visible != value:
            self._visible = value
            self._state = MenuState.IDLE if value else MenuState.HIDDEN
            if self._root_panel:
                self._root_panel.visible = value
            self._ui_dirty = True
            if value:
                self._record_event("menu_shown")
            else:
                self._record_event("menu_hidden")

    @property
    def state(self) -> MenuState:
        """Get current menu state."""
        return self._state

    @property
    def items(self) -> List[MenuItem]:
        """Get all menu items."""
        return self._items.copy()

    @property
    def visible_items(self) -> List[MenuItem]:
        """Get visible menu items based on permissions."""
        return self._visible_items.copy()

    @property
    def focused_index(self) -> int:
        """Get the currently focused item index."""
        return self._focused_index

    # =========================================================================
    # Abstract Methods
    # =========================================================================

    @abstractmethod
    def _define_items(self) -> List[MenuItem]:
        """Define the menu items for this role menu.

        Subclasses must implement this method to provide their menu items.

        Returns:
            List of MenuItem objects for this menu.
        """
        pass

    @abstractmethod
    def _get_title(self) -> str:
        """Get the menu title.

        Returns:
            Title string to display.
        """
        pass

    # =========================================================================
    # Public Methods
    # =========================================================================

    def show(self, user_id: Optional[str] = None) -> None:
        """Show the menu.

        Args:
            user_id: Optional user ID for context.
        """
        self._current_user_id = user_id
        self._update_visible_items()
        self._build_ui()
        self.visible = True
        self._focused_index = 0

    def hide(self) -> None:
        """Hide the menu."""
        self.visible = False

    def update(self, delta_time: float) -> None:
        """Update the menu.

        Args:
            delta_time: Time since last update in seconds.
        """
        if not self._visible:
            return

        self._manager.update(delta_time)
        self._ui_dirty = True

    def render(self, surface: PygameModule.Surface) -> None:
        """Render the menu.

        Args:
            surface: Surface to render to.
        """
        if not self._visible:
            return

        self._manager.draw_ui(surface)
        self._draw_focus_ring(surface)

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

        return False

    def set_permissions(self, permissions: Set[str]) -> None:
        """Update the user's permissions and refresh visible items.

        Args:
            permissions: New set of user permissions.
        """
        self._user_permissions = permissions
        self._update_visible_items()
        if self._visible:
            self._rebuild_menu_items()

    def get_item(self, item_id: str) -> Optional[MenuItem]:
        """Get a menu item by ID.

        Args:
            item_id: ID of the item to find.

        Returns:
            MenuItem if found, None otherwise.
        """
        for item in self._items:
            if item.id == item_id:
                return item
        return None

    def set_item_enabled(self, item_id: str, enabled: bool) -> None:
        """Enable or disable a menu item.

        Args:
            item_id: ID of the item to modify.
            enabled: Whether the item should be enabled.
        """
        item = self.get_item(item_id)
        if item:
            item.enabled = enabled
            self._update_visible_items()
            if self._visible:
                self._rebuild_menu_items()

    def set_item_visible(self, item_id: str, visible: bool) -> None:
        """Show or hide a menu item.

        Args:
            item_id: ID of the item to modify.
            visible: Whether the item should be visible.
        """
        item = self.get_item(item_id)
        if item:
            item.visible = visible
            self._update_visible_items()
            if self._visible:
                self._rebuild_menu_items()

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get event history for debugging."""
        return [event.to_dict() for event in self._events]

    # =========================================================================
    # UI Construction
    # =========================================================================

    def _build_ui(self) -> None:
        """Build all UI elements."""
        # Clean up existing UI
        self._cleanup_ui()

        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        # Root panel
        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, width, height),
            manager=self._manager,
            starting_height=0,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id=f"#{self._menu_type}_root",
            ),
        )

        # Title
        title_height = int(60 * scale)
        title_y = int(40 * scale)
        self._title_label = UILabel(
            relative_rect=Rect(0, title_y, width, title_height),
            text=self._get_title(),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_TITLE_CLASS_ID,
                object_id=f"#{self._menu_type}_title",
            ),
        )

        # Build menu panel
        self._build_menu_panel(scale)

    def _build_menu_panel(self, scale: float) -> None:
        """Build the menu items panel.

        Args:
            scale: Scale factor for responsive layout.
        """
        width, height = self._resolution

        # Panel dimensions
        panel_width = int(500 * scale)
        button_height = int(self._config.button_height * scale)
        button_spacing = int(self._config.button_spacing * scale)

        # Calculate panel height based on items
        num_items = len(self._visible_items)
        panel_height = (num_items * (button_height + button_spacing)) + int(40 * scale)
        panel_height = min(panel_height, int(600 * scale))  # Max height

        panel_x = (width - panel_width) // 2
        panel_y = int(140 * scale)

        self._menu_panel = UIPanel(
            relative_rect=Rect(panel_x, panel_y, panel_width, panel_height),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=MENU_PANEL_CLASS_ID,
                object_id=f"#{self._menu_type}_menu_panel",
            ),
        )

        # Build menu items
        self._rebuild_menu_items()

    def _rebuild_menu_items(self) -> None:
        """Rebuild the menu item buttons."""
        # Clear existing buttons
        for button in self._item_buttons:
            button.kill()
        self._item_buttons.clear()
        self._button_to_item.clear()

        for label in self._section_labels.values():
            label.kill()
        self._section_labels.clear()

        for sep in self._separators:
            sep.kill()
        self._separators.clear()

        if not self._menu_panel:
            return

        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        button_width = int(460 * scale)
        button_height = int(self._config.button_height * scale)
        button_spacing = int(self._config.button_spacing * scale)
        margin_x = int(20 * scale)
        current_y = int(20 * scale)

        current_section: Optional[MenuSection] = None

        for item in self._visible_items:
            # Add section header if grouping and section changed
            if self._config.group_by_section and self._config.show_section_headers:
                if item.section != current_section:
                    if current_section is not None:
                        # Add separator
                        separator = UIPanel(
                            relative_rect=Rect(
                                margin_x, current_y, button_width, int(2 * scale)
                            ),
                            manager=self._manager,
                            container=self._menu_panel,
                            object_id=ObjectID(
                                class_id=MENU_SEPARATOR_CLASS_ID,
                                object_id=f"#separator_{item.section.name}",
                            ),
                        )
                        self._separators.append(separator)
                        current_y += int(10 * scale)

                    current_section = item.section

            # Create button for button items
            if item.item_type == MenuItemType.BUTTON:
                display_text = item.get_display_text()
                if self._config.show_shortcuts and item.shortcut:
                    display_text = f"{display_text}  [{item.shortcut}]"

                button = UIButton(
                    relative_rect=Rect(
                        margin_x, current_y, button_width, button_height
                    ),
                    text=display_text,
                    manager=self._manager,
                    container=self._menu_panel,
                    object_id=ObjectID(
                        class_id=(
                            MENU_BUTTON_CLASS_ID
                            if item.enabled
                            else MENU_DISABLED_CLASS_ID
                        ),
                        object_id=f"#menu_item_{item.id}",
                    ),
                )

                if not item.enabled:
                    button.disable()

                if self._config.show_tooltips and item.tooltip:
                    button.tool_tip_text = item.tooltip

                self._item_buttons.append(button)
                self._button_to_item[button] = item
                current_y += button_height + button_spacing

            elif item.item_type == MenuItemType.SEPARATOR:
                separator = UIPanel(
                    relative_rect=Rect(
                        margin_x, current_y, button_width, int(2 * scale)
                    ),
                    manager=self._manager,
                    container=self._menu_panel,
                    object_id=ObjectID(
                        class_id=MENU_SEPARATOR_CLASS_ID,
                        object_id=f"#separator_{item.id}",
                    ),
                )
                self._separators.append(separator)
                current_y += int(10 * scale)

            elif item.item_type == MenuItemType.LABEL:
                label = UILabel(
                    relative_rect=Rect(
                        margin_x, current_y, button_width, int(30 * scale)
                    ),
                    text=item.get_display_text(),
                    manager=self._manager,
                    container=self._menu_panel,
                    object_id=ObjectID(
                        class_id=MENU_LABEL_CLASS_ID,
                        object_id=f"#label_{item.id}",
                    ),
                )
                current_y += int(35 * scale)

    def _cleanup_ui(self) -> None:
        """Clean up UI elements."""
        if self._root_panel:
            self._root_panel.kill()
            self._root_panel = None

        self._item_buttons.clear()
        self._button_to_item.clear()
        self._section_labels.clear()
        self._separators.clear()

    # =========================================================================
    # Item Management
    # =========================================================================

    def _update_visible_items(self) -> None:
        """Update the list of visible items based on permissions."""
        self._visible_items = []

        for item in self._items:
            # Check visibility flag
            if not item.visible:
                continue

            # Check if disabled items should be hidden
            if self._config.hide_disabled_items and not item.enabled:
                continue

            # Check permissions
            if item.required_permissions:
                if not self._user_permissions.issuperset(
                    set(item.required_permissions)
                ):
                    continue

            self._visible_items.append(item)

        # Sort by section and priority
        if self._config.group_by_section:
            self._visible_items.sort(
                key=lambda x: (x.section.value, x.priority, x.label)
            )
        else:
            self._visible_items.sort(key=lambda x: (x.priority, x.label))

    def _can_access_item(self, item: MenuItem) -> bool:
        """Check if the current user can access an item.

        Args:
            item: Menu item to check.

        Returns:
            True if user has required permissions, False otherwise.
        """
        if not item.required_permissions:
            return True
        return self._user_permissions.issuperset(set(item.required_permissions))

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
        if element in self._button_to_item:
            item = self._button_to_item[element]
            return self._select_item(item)
        return False

    def _handle_back(self) -> bool:
        """Handle back navigation.

        Returns:
            True if handled.
        """
        self._record_event("back_pressed")

        if self._on_back:
            self._on_back()
            return True

        self.hide()
        return True

    def _navigate_focus(self, direction: int) -> None:
        """Navigate focus between items.

        Args:
            direction: Direction to navigate (-1 for up, 1 for down).
        """
        if not self._item_buttons:
            return

        self._focused_index = (self._focused_index + direction) % len(
            self._item_buttons
        )
        self._ui_dirty = True
        self._record_event("focus_changed", index=self._focused_index)

    def _activate_focused(self) -> None:
        """Activate the currently focused item."""
        if not self._item_buttons or self._focused_index >= len(self._item_buttons):
            return

        button = self._item_buttons[self._focused_index]
        if button in self._button_to_item:
            item = self._button_to_item[button]
            self._select_item(item)

    def _select_item(self, item: MenuItem) -> bool:
        """Select a menu item.

        Args:
            item: Item to select.

        Returns:
            True if selection was handled.
        """
        if not item.enabled:
            self._record_event("item_disabled", item_id=item.id)
            return False

        self._record_event(
            "item_selected",
            item_id=item.id,
            action=item.action,
        )

        result = MenuSelectionResult(
            item=item,
            action=item.action,
            user_id=self._current_user_id,
            menu_type=self._menu_type,
        )

        if self._on_item_selected:
            self._on_item_selected(result)

        return True

    def _draw_focus_ring(self, surface: PygameModule.Surface) -> None:
        """Draw focus ring around the focused button."""
        if not self._item_buttons or self._focused_index >= len(self._item_buttons):
            return

        button = self._item_buttons[self._focused_index]
        if hasattr(button, "relative_rect"):
            rect = button.relative_rect

            # Adjust for container offset
            if hasattr(button, "ui_container") and button.ui_container:
                container = button.ui_container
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
    # Event Recording
    # =========================================================================

    def _record_event(
        self, name: str, item_id: Optional[str] = None, **details: Any
    ) -> None:
        """Record a menu event.

        Args:
            name: Event name.
            item_id: Optional item ID.
            **details: Additional event details.
        """
        event = MenuEvent(
            name=name,
            timestamp=time.time(),
            menu_type=self._menu_type,
            item_id=item_id,
            details=details,
        )
        self._events.append(event)

        if self._event_logger:
            self._event_logger(event)

        logger.debug(
            "%s event %s: item=%s, %s", self._menu_type, name, item_id, details
        )

    # =========================================================================
    # Cleanup
    # =========================================================================

    def cleanup(self) -> None:
        """Clean up resources."""
        self._cleanup_ui()
        self._events.clear()
        logger.info("%s menu cleaned up", self._menu_type)


# =============================================================================
# PlayerMenu Class
# =============================================================================


class PlayerMenu(BaseRoleMenu):
    """Menu for standard player users.

    Provides access to main game functions, achievements, settings,
    and account management.
    """

    def __init__(
        self,
        resolution: Tuple[int, int],
        **kwargs: Any,
    ):
        """Initialize the player menu.

        Args:
            resolution: Screen resolution (width, height).
            **kwargs: Additional arguments passed to BaseRoleMenu.
        """
        super().__init__("player", resolution, **kwargs)

    def _get_title(self) -> str:
        """Get the menu title."""
        return "MAIN MENU"

    def _define_items(self) -> List[MenuItem]:
        """Define player menu items."""
        return [
            # Main Section
            MenuItem(
                id="continue_game",
                label="Continue Game",
                icon="▶️",
                action="continue_game",
                section=MenuSection.MAIN,
                tooltip="Continue your last saved game",
                priority=10,
            ),
            MenuItem(
                id="new_game",
                label="New Game",
                icon="🎮",
                action="new_game",
                section=MenuSection.MAIN,
                tooltip="Start a new adventure",
                priority=20,
            ),
            MenuItem(
                id="load_game",
                label="Load Game",
                icon="📂",
                action="load_game",
                section=MenuSection.MAIN,
                tooltip="Load a saved game",
                priority=30,
            ),
            MenuItem(
                id="achievements",
                label="Achievements",
                icon="🏆",
                action="view_achievements",
                section=MenuSection.MAIN,
                tooltip="View your achievements and progress",
                required_permissions=[Permission.VIEW_ACHIEVEMENTS],
                priority=40,
            ),
            # Account Section
            MenuItem(
                id="profile",
                label="Profile",
                icon="👤",
                action="view_profile",
                section=MenuSection.ACCOUNT,
                tooltip="View and edit your profile",
                priority=10,
            ),
            MenuItem(
                id="switch_account",
                label="Switch Account",
                icon="🔄",
                action="switch_account",
                section=MenuSection.ACCOUNT,
                tooltip="Log out and switch to a different account",
                priority=20,
            ),
            # Settings Section
            MenuItem(
                id="settings",
                label="Settings",
                icon="⚙️",
                action="open_settings",
                section=MenuSection.SETTINGS,
                shortcut="Esc",
                tooltip="Game settings and options",
                required_permissions=[Permission.CHANGE_SETTINGS],
                priority=10,
            ),
            MenuItem(
                id="controls",
                label="Controls",
                icon="🎮",
                action="view_controls",
                section=MenuSection.SETTINGS,
                tooltip="View and customize controls",
                priority=20,
            ),
            # System Section
            MenuItem(
                id="quit_game",
                label="Quit Game",
                icon="🚪",
                action="quit_game",
                section=MenuSection.SYSTEM,
                tooltip="Exit to desktop",
                priority=100,
            ),
        ]


# =============================================================================
# AdminMenu Class
# =============================================================================


class AdminMenu(BaseRoleMenu):
    """Menu for administrator users.

    Includes all player menu items plus admin-specific functionality
    like user management, role assignment, and feature flags.
    """

    def __init__(
        self,
        resolution: Tuple[int, int],
        **kwargs: Any,
    ):
        """Initialize the admin menu.

        Args:
            resolution: Screen resolution (width, height).
            **kwargs: Additional arguments passed to BaseRoleMenu.
        """
        super().__init__("admin", resolution, **kwargs)

    def _get_title(self) -> str:
        """Get the menu title."""
        return "ADMIN MENU"

    def _define_items(self) -> List[MenuItem]:
        """Define admin menu items."""
        # Start with player items
        items = [
            # Main Section
            MenuItem(
                id="continue_game",
                label="Continue Game",
                icon="▶️",
                action="continue_game",
                section=MenuSection.MAIN,
                tooltip="Continue your last saved game",
                priority=10,
            ),
            MenuItem(
                id="new_game",
                label="New Game",
                icon="🎮",
                action="new_game",
                section=MenuSection.MAIN,
                tooltip="Start a new adventure",
                priority=20,
            ),
            MenuItem(
                id="load_game",
                label="Load Game",
                icon="📂",
                action="load_game",
                section=MenuSection.MAIN,
                tooltip="Load a saved game",
                priority=30,
            ),
            # Admin Section
            MenuItem(
                id="admin_panel",
                label="Admin Panel",
                icon="🛡️",
                action="open_admin_panel",
                section=MenuSection.ADMIN,
                tooltip="Open the administration panel",
                required_permissions=[Permission.VIEW_ALL_USERS],
                shortcut="F10",
                priority=10,
            ),
            MenuItem(
                id="user_management",
                label="User Management",
                icon="👥",
                action="manage_users",
                section=MenuSection.ADMIN,
                tooltip="Manage user accounts",
                required_permissions=[Permission.VIEW_ALL_USERS],
                priority=20,
            ),
            MenuItem(
                id="role_management",
                label="Role Management",
                icon="🎭",
                action="manage_roles",
                section=MenuSection.ADMIN,
                tooltip="Manage user roles and permissions",
                required_permissions=[Permission.MANAGE_ROLES],
                priority=30,
            ),
            MenuItem(
                id="feature_flags",
                label="Feature Flags",
                icon="🚩",
                action="manage_features",
                section=MenuSection.ADMIN,
                tooltip="Toggle feature flags",
                required_permissions=[Permission.TOGGLE_FEATURES],
                priority=40,
            ),
            MenuItem(
                id="audit_log",
                label="Audit Log",
                icon="📋",
                action="view_audit_log",
                section=MenuSection.ADMIN,
                tooltip="View system audit log",
                required_permissions=[Permission.VIEW_AUDIT_LOG],
                priority=50,
            ),
            MenuItem(
                id="simulate_role",
                label="Simulate Role",
                icon="🎭",
                action="simulate_role",
                section=MenuSection.ADMIN,
                tooltip="Test the UI as a different role",
                required_permissions=[Permission.SIMULATE_ROLES],
                priority=60,
            ),
            # Settings Section
            MenuItem(
                id="settings",
                label="Settings",
                icon="⚙️",
                action="open_settings",
                section=MenuSection.SETTINGS,
                shortcut="Esc",
                tooltip="Game settings and options",
                required_permissions=[Permission.CHANGE_SETTINGS],
                priority=10,
            ),
            # System Section
            MenuItem(
                id="quit_game",
                label="Quit Game",
                icon="🚪",
                action="quit_game",
                section=MenuSection.SYSTEM,
                tooltip="Exit to desktop",
                priority=100,
            ),
        ]

        return items


# =============================================================================
# DeveloperMenu Class
# =============================================================================


class DeveloperMenu(BaseRoleMenu):
    """Menu for developer users.

    Includes all admin menu items plus developer-specific tools like
    the developer console, debug overlays, and cheat functions.
    """

    def __init__(
        self,
        resolution: Tuple[int, int],
        **kwargs: Any,
    ):
        """Initialize the developer menu.

        Args:
            resolution: Screen resolution (width, height).
            **kwargs: Additional arguments passed to BaseRoleMenu.
        """
        super().__init__("developer", resolution, **kwargs)

    def _get_title(self) -> str:
        """Get the menu title."""
        return "DEVELOPER MENU"

    def _define_items(self) -> List[MenuItem]:
        """Define developer menu items."""
        items = [
            # Main Section
            MenuItem(
                id="continue_game",
                label="Continue Game",
                icon="▶️",
                action="continue_game",
                section=MenuSection.MAIN,
                tooltip="Continue your last saved game",
                priority=10,
            ),
            MenuItem(
                id="new_game",
                label="New Game",
                icon="🎮",
                action="new_game",
                section=MenuSection.MAIN,
                tooltip="Start a new adventure",
                priority=20,
            ),
            MenuItem(
                id="load_game",
                label="Load Game",
                icon="📂",
                action="load_game",
                section=MenuSection.MAIN,
                tooltip="Load a saved game",
                priority=30,
            ),
            # Developer Section
            MenuItem(
                id="dev_console",
                label="Developer Console",
                icon="💻",
                action="open_dev_console",
                section=MenuSection.DEVELOPER,
                tooltip="Open the developer console",
                required_permissions=[Permission.ACCESS_CONSOLE],
                shortcut="F12",
                priority=10,
            ),
            MenuItem(
                id="debug_overlays",
                label="Debug Overlays",
                icon="🔍",
                action="toggle_debug_overlays",
                section=MenuSection.DEVELOPER,
                tooltip="Toggle debug overlay displays",
                required_permissions=[Permission.VIEW_DEBUG_OVERLAYS],
                shortcut="F3",
                priority=20,
            ),
            MenuItem(
                id="debug_menu",
                label="Debug Menu",
                icon="🐛",
                action="open_debug_menu",
                section=MenuSection.DEVELOPER,
                tooltip="Access debug tools and options",
                required_permissions=[Permission.ACCESS_DEBUG_MENU],
                priority=30,
            ),
            MenuItem(
                id="god_mode",
                label="God Mode",
                icon="⚡",
                action="toggle_god_mode",
                section=MenuSection.DEVELOPER,
                tooltip="Toggle invincibility",
                required_permissions=[Permission.GOD_MODE],
                priority=40,
            ),
            MenuItem(
                id="skip_level",
                label="Skip Level",
                icon="⏭️",
                action="skip_level",
                section=MenuSection.DEVELOPER,
                tooltip="Skip to the next level",
                required_permissions=[Permission.SKIP_LEVELS],
                priority=50,
            ),
            MenuItem(
                id="unlock_all",
                label="Unlock All",
                icon="🔓",
                action="unlock_all",
                section=MenuSection.DEVELOPER,
                tooltip="Unlock all achievements and content",
                required_permissions=[Permission.UNLOCK_ALL],
                priority=60,
            ),
            MenuItem(
                id="edit_database",
                label="Edit Database",
                icon="🗄️",
                action="edit_database",
                section=MenuSection.DEVELOPER,
                tooltip="Directly edit game data",
                required_permissions=[Permission.EDIT_DATABASE],
                priority=70,
            ),
            # Admin Section
            MenuItem(
                id="admin_panel",
                label="Admin Panel",
                icon="🛡️",
                action="open_admin_panel",
                section=MenuSection.ADMIN,
                tooltip="Open the administration panel",
                required_permissions=[Permission.VIEW_ALL_USERS],
                shortcut="F10",
                priority=10,
            ),
            MenuItem(
                id="user_management",
                label="User Management",
                icon="👥",
                action="manage_users",
                section=MenuSection.ADMIN,
                tooltip="Manage user accounts",
                required_permissions=[Permission.VIEW_ALL_USERS],
                priority=20,
            ),
            MenuItem(
                id="feature_flags",
                label="Feature Flags",
                icon="🚩",
                action="manage_features",
                section=MenuSection.ADMIN,
                tooltip="Toggle feature flags",
                required_permissions=[Permission.TOGGLE_FEATURES],
                priority=40,
            ),
            # Settings Section
            MenuItem(
                id="settings",
                label="Settings",
                icon="⚙️",
                action="open_settings",
                section=MenuSection.SETTINGS,
                shortcut="Esc",
                tooltip="Game settings and options",
                required_permissions=[Permission.CHANGE_SETTINGS],
                priority=10,
            ),
            # System Section
            MenuItem(
                id="quit_game",
                label="Quit Game",
                icon="🚪",
                action="quit_game",
                section=MenuSection.SYSTEM,
                tooltip="Exit to desktop",
                priority=100,
            ),
        ]

        return items


# =============================================================================
# MenuManager Class
# =============================================================================


class MenuManager:
    """Central manager for role-based menus.

    The MenuManager handles menu selection based on user roles, manages
    menu lifecycle, and provides a unified interface for menu operations.

    Attributes:
        _resolution: Screen resolution.
        _manager: pygame_gui UIManager instance.
        _permission_service: Service for checking permissions.
        _menus: Dictionary of registered menus.
        _active_menu: Currently active menu.
        _current_user_id: ID of current user.

    Example:
        ```python
        manager = MenuManager(
            resolution=(1920, 1080),
            permission_service=perm_service,
        )

        # Get menu for current user
        menu = await manager.get_menu_for_user(user_id)
        menu.show()
        ```
    """

    # Role ID to menu class mapping
    _ROLE_MENU_MAPPING: Dict[str, Type[BaseRoleMenu]] = {
        "developer": DeveloperMenu,
        "admin": AdminMenu,
        "player": PlayerMenu,
    }

    # Role priority for menu selection
    _ROLE_PRIORITY = {
        "developer": 100,
        "admin": 50,
        "player": 10,
    }

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        permission_service: Optional[PermissionService] = None,
        config: Optional[MenuConfig] = None,
        on_item_selected: Optional[Callable[[MenuSelectionResult], None]] = None,
        on_menu_changed: Optional[Callable[[str], None]] = None,
    ):
        """Initialize the menu manager.

        Args:
            resolution: Screen resolution (width, height).
            manager: Optional pygame_gui UIManager.
            permission_service: Service for checking user permissions.
            config: Menu configuration.
            on_item_selected: Callback when any menu item is selected.
            on_menu_changed: Callback when active menu changes.
        """
        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._permission_service = permission_service
        self._config = config or MenuConfig()
        self._on_item_selected = on_item_selected
        self._on_menu_changed = on_menu_changed

        # Menu registry
        self._menus: Dict[str, BaseRoleMenu] = {}
        self._active_menu: Optional[BaseRoleMenu] = None
        self._current_user_id: Optional[str] = None

        # Create default menus
        self._create_default_menus()

        logger.info("MenuManager initialized")

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def active_menu(self) -> Optional[BaseRoleMenu]:
        """Get the currently active menu."""
        return self._active_menu

    @property
    def active_menu_type(self) -> Optional[str]:
        """Get the type of the currently active menu."""
        return self._active_menu.menu_type if self._active_menu else None

    @property
    def registered_menus(self) -> List[str]:
        """Get list of registered menu types."""
        return list(self._menus.keys())

    # =========================================================================
    # Public Methods
    # =========================================================================

    async def get_menu_for_user(self, user_id: str) -> BaseRoleMenu:
        """Get the appropriate menu for a user based on their roles.

        Args:
            user_id: User's unique identifier.

        Returns:
            The appropriate menu instance for the user's highest role.
        """
        self._current_user_id = user_id

        # Get user's permissions
        permissions: Set[str] = set()
        menu_type = "player"  # Default

        if self._permission_service:
            permissions = await self._permission_service.get_user_permissions(user_id)
            roles = await self._permission_service.get_user_roles(user_id)

            # Find highest priority role
            highest_priority = -1
            for role in roles:
                role_priority = self._ROLE_PRIORITY.get(role.id, 0)
                if role_priority > highest_priority:
                    highest_priority = role_priority
                    if role.id in self._ROLE_MENU_MAPPING:
                        menu_type = role.id

        # Get or create the menu
        if menu_type not in self._menus:
            self._create_menu(menu_type)

        menu = self._menus[menu_type]
        menu.set_permissions(permissions)

        return menu

    def get_menu_for_user_sync(
        self,
        user_id: str,
        permissions: Optional[Set[str]] = None,
        role_id: str = "player",
    ) -> BaseRoleMenu:
        """Synchronous version of get_menu_for_user.

        Args:
            user_id: User's unique identifier.
            permissions: Pre-fetched user permissions.
            role_id: Role ID for menu selection.

        Returns:
            The appropriate menu instance.
        """
        self._current_user_id = user_id

        # Map role to menu type
        menu_type = role_id if role_id in self._ROLE_MENU_MAPPING else "player"

        # Get or create the menu
        if menu_type not in self._menus:
            self._create_menu(menu_type)

        menu = self._menus[menu_type]
        if permissions:
            menu.set_permissions(permissions)

        return menu

    def show_menu(self, menu_type: str, user_id: Optional[str] = None) -> None:
        """Show a specific menu type.

        Args:
            menu_type: Type of menu to show.
            user_id: Optional user ID for context.

        Raises:
            MenuNotRegisteredError: If menu type is not registered.
        """
        if menu_type not in self._menus:
            raise MenuNotRegisteredError(menu_type)

        # Hide current menu
        if self._active_menu:
            self._active_menu.hide()

        # Show new menu
        self._active_menu = self._menus[menu_type]
        self._active_menu.show(user_id)

        if self._on_menu_changed:
            self._on_menu_changed(menu_type)

        logger.info("Showing %s menu", menu_type)

    def hide_active_menu(self) -> None:
        """Hide the currently active menu."""
        if self._active_menu:
            self._active_menu.hide()
            self._active_menu = None

    def register_menu(self, menu: BaseRoleMenu) -> None:
        """Register a custom menu.

        Args:
            menu: Menu instance to register.
        """
        self._menus[menu.menu_type] = menu
        logger.info("Registered custom menu: %s", menu.menu_type)

    def unregister_menu(self, menu_type: str) -> None:
        """Unregister a menu.

        Args:
            menu_type: Type of menu to unregister.
        """
        if menu_type in self._menus:
            menu = self._menus.pop(menu_type)
            menu.cleanup()
            logger.info("Unregistered menu: %s", menu_type)

    def update(self, delta_time: float) -> None:
        """Update the active menu.

        Args:
            delta_time: Time since last update in seconds.
        """
        if self._active_menu:
            self._active_menu.update(delta_time)

    def render(self, surface: PygameModule.Surface) -> None:
        """Render the active menu.

        Args:
            surface: Surface to render to.
        """
        if self._active_menu:
            self._active_menu.render(surface)

    def handle_event(self, event: PygameEvent) -> bool:
        """Handle pygame events.

        Args:
            event: Pygame event to handle.

        Returns:
            True if event was consumed, False otherwise.
        """
        if self._active_menu:
            return self._active_menu.handle_event(event)
        return False

    def cleanup(self) -> None:
        """Clean up all menus."""
        for menu in self._menus.values():
            menu.cleanup()
        self._menus.clear()
        self._active_menu = None
        logger.info("MenuManager cleaned up")

    # =========================================================================
    # Private Methods
    # =========================================================================

    def _create_default_menus(self) -> None:
        """Create the default role-based menus."""
        for role_id, menu_class in self._ROLE_MENU_MAPPING.items():
            self._create_menu(role_id)

    def _create_menu(self, menu_type: str) -> None:
        """Create a menu of the specified type.

        Args:
            menu_type: Type of menu to create.
        """
        if menu_type in self._ROLE_MENU_MAPPING:
            menu_class = self._ROLE_MENU_MAPPING[menu_type]
            menu = menu_class(
                resolution=self._resolution,
                manager=self._manager,
                config=self._config,
                on_item_selected=self._handle_item_selected,
                on_back=self._handle_back,
            )
            self._menus[menu_type] = menu
            logger.debug("Created %s menu", menu_type)

    def _handle_item_selected(self, result: MenuSelectionResult) -> None:
        """Handle menu item selection.

        Args:
            result: Selection result.
        """
        if self._on_item_selected:
            self._on_item_selected(result)

    def _handle_back(self) -> None:
        """Handle back navigation from a menu."""
        self.hide_active_menu()


# =============================================================================
# Factory Functions
# =============================================================================


def create_player_menu(
    resolution: Tuple[int, int],
    permissions: Optional[Set[str]] = None,
    config: Optional[MenuConfig] = None,
    **kwargs: Any,
) -> PlayerMenu:
    """Create a configured player menu instance.

    Args:
        resolution: Screen resolution (width, height).
        permissions: User permissions.
        config: Menu configuration.
        **kwargs: Additional arguments passed to PlayerMenu.

    Returns:
        Configured PlayerMenu instance.
    """
    return PlayerMenu(
        resolution=resolution,
        config=config,
        user_permissions=permissions,
        **kwargs,
    )


def create_admin_menu(
    resolution: Tuple[int, int],
    permissions: Optional[Set[str]] = None,
    config: Optional[MenuConfig] = None,
    **kwargs: Any,
) -> AdminMenu:
    """Create a configured admin menu instance.

    Args:
        resolution: Screen resolution (width, height).
        permissions: User permissions.
        config: Menu configuration.
        **kwargs: Additional arguments passed to AdminMenu.

    Returns:
        Configured AdminMenu instance.
    """
    return AdminMenu(
        resolution=resolution,
        config=config,
        user_permissions=permissions,
        **kwargs,
    )


def create_developer_menu(
    resolution: Tuple[int, int],
    permissions: Optional[Set[str]] = None,
    config: Optional[MenuConfig] = None,
    **kwargs: Any,
) -> DeveloperMenu:
    """Create a configured developer menu instance.

    Args:
        resolution: Screen resolution (width, height).
        permissions: User permissions.
        config: Menu configuration.
        **kwargs: Additional arguments passed to DeveloperMenu.

    Returns:
        Configured DeveloperMenu instance.
    """
    return DeveloperMenu(
        resolution=resolution,
        config=config,
        user_permissions=permissions,
        **kwargs,
    )


def create_menu_manager(
    resolution: Tuple[int, int],
    permission_service: Optional[PermissionService] = None,
    config: Optional[MenuConfig] = None,
    **kwargs: Any,
) -> MenuManager:
    """Create a configured menu manager instance.

    Args:
        resolution: Screen resolution (width, height).
        permission_service: Permission service for role checking.
        config: Menu configuration.
        **kwargs: Additional arguments passed to MenuManager.

    Returns:
        Configured MenuManager instance.
    """
    return MenuManager(
        resolution=resolution,
        permission_service=permission_service,
        config=config,
        **kwargs,
    )


def get_menu_for_role(
    role_id: str,
    resolution: Tuple[int, int],
    permissions: Optional[Set[str]] = None,
    config: Optional[MenuConfig] = None,
    **kwargs: Any,
) -> BaseRoleMenu:
    """Get a menu instance for a specific role.

    Args:
        role_id: Role identifier (player, admin, developer).
        resolution: Screen resolution (width, height).
        permissions: User permissions.
        config: Menu configuration.
        **kwargs: Additional arguments passed to menu constructor.

    Returns:
        Appropriate menu instance for the role.
    """
    menu_mapping: Dict[str, Type[BaseRoleMenu]] = {
        "developer": DeveloperMenu,
        "admin": AdminMenu,
        "player": PlayerMenu,
    }

    menu_class = menu_mapping.get(role_id, PlayerMenu)
    return menu_class(
        resolution=resolution,
        config=config,
        user_permissions=permissions,
        **kwargs,
    )


__all__ = [
    # Enums
    "MenuItemType",
    "MenuSection",
    "MenuState",
    # Data classes
    "MenuItem",
    "MenuConfig",
    "MenuEvent",
    "MenuSelectionResult",
    # Exceptions
    "MenuError",
    "MenuItemNotFoundError",
    "MenuPermissionError",
    "MenuStateError",
    "MenuNotRegisteredError",
    # Base class
    "BaseRoleMenu",
    # Menu classes
    "PlayerMenu",
    "AdminMenu",
    "DeveloperMenu",
    # Manager class
    "MenuManager",
    # Factory functions
    "create_player_menu",
    "create_admin_menu",
    "create_developer_menu",
    "create_menu_manager",
    "get_menu_for_role",
]
