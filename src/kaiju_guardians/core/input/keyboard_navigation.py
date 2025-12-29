"""
Keyboard Navigation System

Provides comprehensive keyboard-only navigation for all game features,
ensuring 100% accessibility without mouse/controller requirement.

Features:
- Tab/Shift+Tab: Navigate UI elements
- Enter/Space: Confirm actions
- Escape: Cancel/back
- Arrow keys: Directional navigation
- Focus trap management for modals
- Spatial navigation for grids/menus
- Skip links for long pages
- Focus memory per screen

WCAG Compliance:
- 2.1.1 Keyboard (Level A)
- 2.1.2 No Keyboard Trap (Level A)
- 2.1.4 Character Key Shortcuts (Level A)
- 2.4.3 Focus Order (Level A)
- 2.4.7 Focus Visible (Level AA)
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Deque,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
)

import pygame

if TYPE_CHECKING:
    from kaiju_guardians.ui.interfaces import IUIComponent

logger = logging.getLogger(__name__)


# =============================================================================
# Enums and Constants
# =============================================================================


class NavigationDirection(Enum):
    """Direction for spatial navigation."""

    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    NEXT = auto()  # Tab-like forward
    PREVIOUS = auto()  # Shift+Tab-like backward


class FocusAction(Enum):
    """Actions that can be performed on focused element."""

    ACTIVATE = auto()  # Enter/Space - primary action
    CANCEL = auto()  # Escape - cancel/back
    CONTEXT = auto()  # Context menu / secondary action
    DELETE = auto()  # Delete key action
    HOME = auto()  # Jump to first
    END = auto()  # Jump to last
    PAGE_UP = auto()  # Page navigation
    PAGE_DOWN = auto()  # Page navigation


class NavigationMode(Enum):
    """Navigation mode for different contexts."""

    LINEAR = auto()  # Simple tab order
    GRID = auto()  # 2D grid navigation
    ROVING = auto()  # Roving tabindex within group
    COMPOSITE = auto()  # Mixed mode for complex widgets


class FocusTrapMode(Enum):
    """How focus trapping behaves."""

    NONE = auto()  # No trapping
    MODAL = auto()  # Trap in modal, Escape to close
    PERSISTENT = auto()  # Trap until explicit release


@dataclass
class NavigationEvent:
    """Diagnostic event emitted by navigation system."""

    name: str
    timestamp: datetime
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


@dataclass
class FocusableElement:
    """Represents a focusable UI element in the navigation system."""

    component_id: str
    position: Tuple[int, int]
    size: Tuple[int, int]
    tab_index: int = 0  # Explicit tab order (-1 = not tabbable)
    group_id: Optional[str] = None  # For roving tabindex groups
    skip_link_target: bool = False  # Is this a skip link destination?
    is_enabled: bool = True
    is_visible: bool = True
    navigation_mode: NavigationMode = NavigationMode.LINEAR

    @property
    def center(self) -> Tuple[int, int]:
        """Get center point of element."""
        return (
            self.position[0] + self.size[0] // 2,
            self.position[1] + self.size[1] // 2,
        )

    @property
    def bounds(self) -> pygame.Rect:
        """Get bounding rectangle."""
        return pygame.Rect(
            self.position[0],
            self.position[1],
            self.size[0],
            self.size[1],
        )


@dataclass
class FocusHistory:
    """Tracks focus history for screen memory."""

    screen_id: str
    last_focused_id: Optional[str] = None
    scroll_position: Tuple[int, int] = (0, 0)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# =============================================================================
# Default Key Mappings
# =============================================================================


DEFAULT_NAVIGATION_KEYS: Dict[int, NavigationDirection] = {
    pygame.K_TAB: NavigationDirection.NEXT,  # Tab for next (Shift+Tab handled separately)
    pygame.K_UP: NavigationDirection.UP,
    pygame.K_DOWN: NavigationDirection.DOWN,
    pygame.K_LEFT: NavigationDirection.LEFT,
    pygame.K_RIGHT: NavigationDirection.RIGHT,
    pygame.K_w: NavigationDirection.UP,
    pygame.K_s: NavigationDirection.DOWN,
    pygame.K_a: NavigationDirection.LEFT,
    pygame.K_d: NavigationDirection.RIGHT,
}

DEFAULT_ACTION_KEYS: Dict[int, FocusAction] = {
    pygame.K_RETURN: FocusAction.ACTIVATE,
    pygame.K_KP_ENTER: FocusAction.ACTIVATE,
    pygame.K_SPACE: FocusAction.ACTIVATE,
    pygame.K_ESCAPE: FocusAction.CANCEL,
    pygame.K_DELETE: FocusAction.DELETE,
    pygame.K_BACKSPACE: FocusAction.DELETE,
    pygame.K_HOME: FocusAction.HOME,
    pygame.K_END: FocusAction.END,
    pygame.K_PAGEUP: FocusAction.PAGE_UP,
    pygame.K_PAGEDOWN: FocusAction.PAGE_DOWN,
}

_MAX_EVENT_HISTORY = 200


# =============================================================================
# Listener Types
# =============================================================================

FocusChangeListener = Callable[[Optional[str], Optional[str]], None]
ActionListener = Callable[[str, FocusAction], bool]


# =============================================================================
# Keyboard Navigation Manager
# =============================================================================


class KeyboardNavigationManager:
    """
    Central manager for keyboard-only navigation throughout the game.

    Provides:
    - Focus management across all UI elements
    - Tab order and spatial navigation
    - Focus trapping for modals
    - Screen-based focus memory
    - Skip links for accessibility
    - Configurable key mappings

    Usage:
        nav = KeyboardNavigationManager()
        nav.register_element("button_play", position=(100, 100), size=(200, 50))
        nav.register_element("button_quit", position=(100, 170), size=(200, 50))

        # In event loop:
        if nav.handle_event(event):
            # Event was handled by navigation system
            pass
    """

    def __init__(
        self,
        *,
        navigation_keys: Optional[Dict[int, NavigationDirection]] = None,
        action_keys: Optional[Dict[int, FocusAction]] = None,
        enable_spatial_navigation: bool = True,
        enable_focus_memory: bool = True,
        enable_skip_links: bool = True,
        event_logger: Optional[Callable[[NavigationEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        """
        Initialize the keyboard navigation manager.

        Args:
            navigation_keys: Custom key mappings for directions
            action_keys: Custom key mappings for actions
            enable_spatial_navigation: Allow arrow key grid navigation
            enable_focus_memory: Remember focus per screen
            enable_skip_links: Enable skip link functionality
            event_logger: Optional callback for diagnostic events
            history_size: Maximum number of events to keep in history
        """
        # Configuration
        self._navigation_keys = navigation_keys or DEFAULT_NAVIGATION_KEYS.copy()
        self._action_keys = action_keys or DEFAULT_ACTION_KEYS.copy()
        self._enable_spatial = enable_spatial_navigation
        self._enable_memory = enable_focus_memory
        self._enable_skip_links = enable_skip_links

        # Element tracking
        self._elements: Dict[str, FocusableElement] = {}
        self._groups: Dict[str, List[str]] = {}  # group_id -> element_ids
        self._ordered_elements: List[str] = []  # Tab order

        # Focus state
        self._focused_id: Optional[str] = None
        self._previous_focused_id: Optional[str] = None

        # Focus trapping
        self._focus_trap_stack: List[Tuple[str, Set[str], FocusTrapMode]] = []

        # Screen memory
        self._screen_history: Dict[str, FocusHistory] = {}
        self._current_screen: Optional[str] = None

        # Skip links
        self._skip_link_targets: List[str] = []

        # Listeners
        self._focus_listeners: Dict[str, FocusChangeListener] = {}
        self._action_listeners: Dict[str, ActionListener] = {}
        self._listener_seq = 0

        # Diagnostic logging
        self._event_logger = event_logger
        self._events: Deque[NavigationEvent] = deque(maxlen=history_size)

        # State tracking
        self._is_enabled = True
        self._last_navigation_time: Optional[datetime] = None

        self._record_event(
            "manager_initialized",
            {
                "spatial_enabled": enable_spatial_navigation,
                "memory_enabled": enable_focus_memory,
                "skip_links_enabled": enable_skip_links,
            },
        )

    # =========================================================================
    # Element Registration
    # =========================================================================

    def register_element(
        self,
        component_id: str,
        position: Tuple[int, int],
        size: Tuple[int, int],
        tab_index: int = 0,
        group_id: Optional[str] = None,
        skip_link_target: bool = False,
        is_enabled: bool = True,
        is_visible: bool = True,
        navigation_mode: NavigationMode = NavigationMode.LINEAR,
    ) -> None:
        """
        Register a focusable element.

        Args:
            component_id: Unique identifier for the element
            position: (x, y) screen position
            size: (width, height) dimensions
            tab_index: Tab order (negative = not tabbable by tab key)
            group_id: Group for roving tabindex
            skip_link_target: Can be jumped to via skip link
            is_enabled: Whether element is enabled
            is_visible: Whether element is visible
            navigation_mode: How navigation behaves within element
        """
        element = FocusableElement(
            component_id=component_id,
            position=position,
            size=size,
            tab_index=tab_index,
            group_id=group_id,
            skip_link_target=skip_link_target,
            is_enabled=is_enabled,
            is_visible=is_visible,
            navigation_mode=navigation_mode,
        )

        self._elements[component_id] = element

        # Update group tracking
        if group_id:
            if group_id not in self._groups:
                self._groups[group_id] = []
            if component_id not in self._groups[group_id]:
                self._groups[group_id].append(component_id)

        # Update skip link targets
        if skip_link_target:
            if component_id not in self._skip_link_targets:
                self._skip_link_targets.append(component_id)

        # Rebuild tab order
        self._rebuild_tab_order()

        self._record_event(
            "element_registered",
            {
                "component_id": component_id,
                "position": position,
                "tab_index": tab_index,
                "group_id": group_id,
            },
        )

    def unregister_element(self, component_id: str) -> bool:
        """
        Remove a focusable element.

        Args:
            component_id: ID of element to remove

        Returns:
            True if element was found and removed
        """
        if component_id not in self._elements:
            return False

        element = self._elements.pop(component_id)

        # Clean up group membership
        if element.group_id and element.group_id in self._groups:
            if component_id in self._groups[element.group_id]:
                self._groups[element.group_id].remove(component_id)
            if not self._groups[element.group_id]:
                del self._groups[element.group_id]

        # Clean up skip links
        if component_id in self._skip_link_targets:
            self._skip_link_targets.remove(component_id)

        # Clear focus if focused
        if self._focused_id == component_id:
            self._focused_id = None
            self._focus_next()

        # Rebuild tab order
        self._rebuild_tab_order()

        self._record_event("element_unregistered", {"component_id": component_id})
        return True

    def update_element(
        self,
        component_id: str,
        position: Optional[Tuple[int, int]] = None,
        size: Optional[Tuple[int, int]] = None,
        is_enabled: Optional[bool] = None,
        is_visible: Optional[bool] = None,
        tab_index: Optional[int] = None,
    ) -> bool:
        """
        Update an existing element's properties.

        Args:
            component_id: ID of element to update
            position: New position (optional)
            size: New size (optional)
            is_enabled: New enabled state (optional)
            is_visible: New visibility state (optional)
            tab_index: New tab index (optional)

        Returns:
            True if element was found and updated
        """
        if component_id not in self._elements:
            return False

        element = self._elements[component_id]

        if position is not None:
            element.position = position
        if size is not None:
            element.size = size
        if is_enabled is not None:
            element.is_enabled = is_enabled
        if is_visible is not None:
            element.is_visible = is_visible
        if tab_index is not None:
            element.tab_index = tab_index
            self._rebuild_tab_order()

        return True

    def clear_elements(self) -> None:
        """Remove all registered elements."""
        self._elements.clear()
        self._groups.clear()
        self._ordered_elements.clear()
        self._skip_link_targets.clear()
        self._focused_id = None
        self._previous_focused_id = None
        self._focus_trap_stack.clear()

        self._record_event("elements_cleared", {})

    # =========================================================================
    # Focus Management
    # =========================================================================

    def get_focused_id(self) -> Optional[str]:
        """Get the currently focused element ID."""
        return self._focused_id

    def get_focused_element(self) -> Optional[FocusableElement]:
        """Get the currently focused element."""
        if self._focused_id:
            return self._elements.get(self._focused_id)
        return None

    def set_focus(self, component_id: Optional[str]) -> bool:
        """
        Set focus to a specific element.

        Args:
            component_id: ID of element to focus (None to clear)

        Returns:
            True if focus was successfully changed
        """
        if component_id is None:
            # Clear focus
            old_id = self._focused_id
            self._previous_focused_id = old_id
            self._focused_id = None
            self._notify_focus_change(old_id, None)
            return True

        if component_id not in self._elements:
            return False

        element = self._elements[component_id]

        if not element.is_enabled or not element.is_visible:
            return False

        # Check focus trap
        if self._focus_trap_stack:
            _, allowed_ids, _ = self._focus_trap_stack[-1]
            if component_id not in allowed_ids:
                self._record_event(
                    "focus_blocked_by_trap",
                    {
                        "requested_id": component_id,
                        "trap_id": self._focus_trap_stack[-1][0],
                    },
                )
                return False

        old_id = self._focused_id
        self._previous_focused_id = old_id
        self._focused_id = component_id

        self._notify_focus_change(old_id, component_id)
        return True

    def focus_first(self) -> bool:
        """Focus the first focusable element."""
        for element_id in self._ordered_elements:
            if self._is_focusable(element_id):
                return self.set_focus(element_id)
        return False

    def focus_last(self) -> bool:
        """Focus the last focusable element."""
        for element_id in reversed(self._ordered_elements):
            if self._is_focusable(element_id):
                return self.set_focus(element_id)
        return False

    def _focus_next(self) -> bool:
        """Focus the next element in tab order."""
        return self._navigate_linear(NavigationDirection.NEXT)

    def _focus_previous(self) -> bool:
        """Focus the previous element in tab order."""
        return self._navigate_linear(NavigationDirection.PREVIOUS)

    def _is_focusable(self, element_id: str) -> bool:
        """Check if an element can receive focus."""
        if element_id not in self._elements:
            return False

        element = self._elements[element_id]

        if not element.is_enabled or not element.is_visible:
            return False

        # Check focus trap
        if self._focus_trap_stack:
            _, allowed_ids, _ = self._focus_trap_stack[-1]
            if element_id not in allowed_ids:
                return False

        return True

    # =========================================================================
    # Navigation
    # =========================================================================

    def _navigate_linear(self, direction: NavigationDirection) -> bool:
        """Navigate forward or backward in tab order."""
        if not self._ordered_elements:
            return False

        focusable = [eid for eid in self._ordered_elements if self._is_focusable(eid)]
        if not focusable:
            return False

        if self._focused_id is None:
            # Focus first or last
            target = (
                focusable[0] if direction == NavigationDirection.NEXT else focusable[-1]
            )
            return self.set_focus(target)

        try:
            current_index = focusable.index(self._focused_id)
        except ValueError:
            # Current focus not in focusable list, focus first
            return self.set_focus(focusable[0])

        if direction == NavigationDirection.NEXT:
            next_index = (current_index + 1) % len(focusable)
        else:  # PREVIOUS
            next_index = (current_index - 1) % len(focusable)

        return self.set_focus(focusable[next_index])

    def _navigate_spatial(self, direction: NavigationDirection) -> bool:
        """Navigate using spatial (arrow key) navigation."""
        if not self._enable_spatial:
            return False

        if self._focused_id is None:
            return self.focus_first()

        current_element = self._elements.get(self._focused_id)
        if not current_element:
            return self.focus_first()

        # Find best candidate in direction
        current_center = current_element.center
        candidates: List[Tuple[str, float]] = []

        for element_id, element in self._elements.items():
            if element_id == self._focused_id:
                continue
            if not self._is_focusable(element_id):
                continue

            candidate_center = element.center
            dx = candidate_center[0] - current_center[0]
            dy = candidate_center[1] - current_center[1]

            # Check if candidate is in the right direction
            is_valid = False
            if direction == NavigationDirection.UP and dy < 0:
                is_valid = abs(dx) < abs(dy) * 2  # Prefer vertical alignment
            elif direction == NavigationDirection.DOWN and dy > 0:
                is_valid = abs(dx) < abs(dy) * 2
            elif direction == NavigationDirection.LEFT and dx < 0:
                is_valid = abs(dy) < abs(dx) * 2  # Prefer horizontal alignment
            elif direction == NavigationDirection.RIGHT and dx > 0:
                is_valid = abs(dy) < abs(dx) * 2

            if is_valid:
                # Calculate distance (using Manhattan distance with alignment bonus)
                distance = abs(dx) + abs(dy)
                candidates.append((element_id, distance))

        if not candidates:
            # No valid candidates in direction, wrap around
            return self._navigate_wrap(direction)

        # Sort by distance and pick closest
        candidates.sort(key=lambda x: x[1])
        return self.set_focus(candidates[0][0])

    def _navigate_wrap(self, direction: NavigationDirection) -> bool:
        """Wrap navigation when reaching edges."""
        if direction == NavigationDirection.UP:
            return self.focus_last()
        elif direction == NavigationDirection.DOWN:
            return self.focus_first()
        elif direction == NavigationDirection.LEFT:
            return self._focus_previous()
        elif direction == NavigationDirection.RIGHT:
            return self._focus_next()
        return False

    # =========================================================================
    # Focus Trapping
    # =========================================================================

    def push_focus_trap(
        self,
        trap_id: str,
        element_ids: Set[str],
        mode: FocusTrapMode = FocusTrapMode.MODAL,
        initial_focus: Optional[str] = None,
    ) -> None:
        """
        Push a focus trap onto the stack (for modals, dialogs).

        Args:
            trap_id: Unique identifier for this trap
            element_ids: Set of element IDs that can receive focus
            mode: How the trap behaves
            initial_focus: Element to focus initially (uses first if None)
        """
        self._focus_trap_stack.append((trap_id, element_ids, mode))

        # Focus initial element
        if initial_focus and initial_focus in element_ids:
            self.set_focus(initial_focus)
        elif element_ids:
            for eid in self._ordered_elements:
                if eid in element_ids and self._is_focusable(eid):
                    self.set_focus(eid)
                    break

        self._record_event(
            "focus_trap_pushed",
            {
                "trap_id": trap_id,
                "element_count": len(element_ids),
                "mode": mode.name,
            },
        )

    def pop_focus_trap(self, trap_id: Optional[str] = None) -> bool:
        """
        Pop a focus trap from the stack.

        Args:
            trap_id: Optional ID to verify (pops top if matches or None)

        Returns:
            True if a trap was popped
        """
        if not self._focus_trap_stack:
            return False

        top_id, _, _ = self._focus_trap_stack[-1]

        if trap_id is not None and trap_id != top_id:
            return False

        self._focus_trap_stack.pop()

        # Restore previous focus
        if self._previous_focused_id:
            self.set_focus(self._previous_focused_id)
        else:
            self.focus_first()

        self._record_event("focus_trap_popped", {"trap_id": top_id})
        return True

    def get_active_trap(self) -> Optional[str]:
        """Get the ID of the currently active focus trap."""
        if self._focus_trap_stack:
            return self._focus_trap_stack[-1][0]
        return None

    # =========================================================================
    # Screen Memory
    # =========================================================================

    def enter_screen(self, screen_id: str) -> None:
        """
        Enter a new screen, restoring focus memory if available.

        Args:
            screen_id: Unique identifier for the screen
        """
        if self._enable_memory:
            # Save current screen state
            if self._current_screen and self._focused_id:
                self._screen_history[self._current_screen] = FocusHistory(
                    screen_id=self._current_screen,
                    last_focused_id=self._focused_id,
                    timestamp=datetime.now(timezone.utc),
                )

        self._current_screen = screen_id

        # Restore focus from history
        if self._enable_memory and screen_id in self._screen_history:
            history = self._screen_history[screen_id]
            if history.last_focused_id and self._is_focusable(history.last_focused_id):
                self.set_focus(history.last_focused_id)
                self._record_event(
                    "focus_restored_from_memory",
                    {
                        "screen_id": screen_id,
                        "focused_id": history.last_focused_id,
                    },
                )
                return

        # Focus first element as fallback
        self.focus_first()
        self._record_event("screen_entered", {"screen_id": screen_id})

    def exit_screen(self, screen_id: str) -> None:
        """
        Exit a screen, saving focus state.

        Args:
            screen_id: Screen being exited
        """
        if self._enable_memory and self._focused_id:
            self._screen_history[screen_id] = FocusHistory(
                screen_id=screen_id,
                last_focused_id=self._focused_id,
                timestamp=datetime.now(timezone.utc),
            )

        self._record_event("screen_exited", {"screen_id": screen_id})

    # =========================================================================
    # Skip Links
    # =========================================================================

    def get_skip_link_targets(self) -> List[str]:
        """Get list of available skip link target IDs."""
        return [eid for eid in self._skip_link_targets if self._is_focusable(eid)]

    def jump_to_skip_link(self, target_id: str) -> bool:
        """
        Jump to a skip link target.

        Args:
            target_id: ID of skip link target

        Returns:
            True if jump was successful
        """
        if target_id not in self._skip_link_targets:
            return False

        if not self._is_focusable(target_id):
            return False

        success = self.set_focus(target_id)
        if success:
            self._record_event("skip_link_activated", {"target_id": target_id})
        return success

    # =========================================================================
    # Event Handling
    # =========================================================================

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Process a pygame event for keyboard navigation.

        Args:
            event: pygame event to handle

        Returns:
            True if event was handled by navigation system
        """
        if not self._is_enabled:
            return False

        if event.type != pygame.KEYDOWN:
            return False

        key = event.key
        mods = pygame.key.get_mods()
        shift_held = bool(mods & pygame.KMOD_SHIFT)

        # Check for Shift+Tab
        if key == pygame.K_TAB:
            if shift_held:
                handled = self._focus_previous()
            else:
                handled = self._focus_next()

            if handled:
                self._record_event(
                    "tab_navigation",
                    {
                        "direction": "previous" if shift_held else "next",
                        "focused_id": self._focused_id,
                    },
                )
            return handled

        # Check action keys
        if key in self._action_keys:
            action = self._action_keys[key]

            # Handle cancel action for focus trap
            if action == FocusAction.CANCEL and self._focus_trap_stack:
                _, _, mode = self._focus_trap_stack[-1]
                if mode == FocusTrapMode.MODAL:
                    self.pop_focus_trap()
                    return True

            # Notify action listeners
            if self._focused_id:
                handled = self._notify_action(self._focused_id, action)
                if handled:
                    self._record_event(
                        "action_triggered",
                        {
                            "action": action.name,
                            "component_id": self._focused_id,
                        },
                    )
                    return True

            # Handle home/end
            if action == FocusAction.HOME:
                return self.focus_first()
            elif action == FocusAction.END:
                return self.focus_last()

        # Check navigation keys
        if key in self._navigation_keys:
            direction = self._navigation_keys[key]

            if direction in (NavigationDirection.NEXT, NavigationDirection.PREVIOUS):
                handled = self._navigate_linear(direction)
            else:
                handled = self._navigate_spatial(direction)

            if handled:
                self._last_navigation_time = datetime.now(timezone.utc)
                self._record_event(
                    "directional_navigation",
                    {
                        "direction": direction.name,
                        "focused_id": self._focused_id,
                    },
                )
            return handled

        return False

    # =========================================================================
    # Listeners
    # =========================================================================

    def add_focus_listener(self, callback: FocusChangeListener) -> str:
        """
        Add a listener for focus changes.

        Args:
            callback: Function called with (old_id, new_id) on focus change

        Returns:
            Listener ID for removal
        """
        listener_id = f"focus-{self._listener_seq}"
        self._listener_seq += 1
        self._focus_listeners[listener_id] = callback
        return listener_id

    def remove_focus_listener(self, listener_id: str) -> bool:
        """Remove a focus change listener."""
        return self._focus_listeners.pop(listener_id, None) is not None

    def add_action_listener(self, callback: ActionListener) -> str:
        """
        Add a listener for focus actions.

        Args:
            callback: Function called with (component_id, action) -> handled

        Returns:
            Listener ID for removal
        """
        listener_id = f"action-{self._listener_seq}"
        self._listener_seq += 1
        self._action_listeners[listener_id] = callback
        return listener_id

    def remove_action_listener(self, listener_id: str) -> bool:
        """Remove an action listener."""
        return self._action_listeners.pop(listener_id, None) is not None

    def _notify_focus_change(
        self, old_id: Optional[str], new_id: Optional[str]
    ) -> None:
        """Notify listeners of focus change."""
        for callback in self._focus_listeners.values():
            try:
                callback(old_id, new_id)
            except Exception as e:
                logger.warning(f"Focus listener error: {e}")

        self._record_event(
            "focus_changed",
            {
                "old_id": old_id,
                "new_id": new_id,
            },
        )

    def _notify_action(self, component_id: str, action: FocusAction) -> bool:
        """Notify listeners of an action."""
        for callback in self._action_listeners.values():
            try:
                if callback(component_id, action):
                    return True
            except Exception as e:
                logger.warning(f"Action listener error: {e}")
        return False

    # =========================================================================
    # Configuration
    # =========================================================================

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable keyboard navigation."""
        self._is_enabled = enabled
        self._record_event("enabled_changed", {"enabled": enabled})

    def is_enabled(self) -> bool:
        """Check if keyboard navigation is enabled."""
        return self._is_enabled

    def set_navigation_key(self, key: int, direction: NavigationDirection) -> None:
        """Set a custom key mapping for navigation."""
        self._navigation_keys[key] = direction
        self._record_event(
            "navigation_key_changed",
            {
                "key": pygame.key.name(key),
                "direction": direction.name,
            },
        )

    def set_action_key(self, key: int, action: FocusAction) -> None:
        """Set a custom key mapping for actions."""
        self._action_keys[key] = action
        self._record_event(
            "action_key_changed",
            {
                "key": pygame.key.name(key),
                "action": action.name,
            },
        )

    def get_navigation_keys(self) -> Dict[int, NavigationDirection]:
        """Get current navigation key mappings."""
        return self._navigation_keys.copy()

    def get_action_keys(self) -> Dict[int, FocusAction]:
        """Get current action key mappings."""
        return self._action_keys.copy()

    # =========================================================================
    # Internal Helpers
    # =========================================================================

    def _rebuild_tab_order(self) -> None:
        """Rebuild the tab order list based on tab indices and positions."""
        # Sort elements by:
        # 1. Tab index (negative = not included in tab order)
        # 2. Y position (top to bottom)
        # 3. X position (left to right)
        tabbable = [
            (eid, elem) for eid, elem in self._elements.items() if elem.tab_index >= 0
        ]

        tabbable.sort(
            key=lambda x: (
                x[1].tab_index,
                x[1].position[1],
                x[1].position[0],
            )
        )

        self._ordered_elements = [eid for eid, _ in tabbable]

    def _record_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record a diagnostic event."""
        event = NavigationEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)

    # =========================================================================
    # Diagnostic Methods
    # =========================================================================

    def get_event_history(self) -> Deque[Dict[str, Any]]:
        """Get event history for debugging."""
        return deque(event.to_dict() for event in self._events)

    def get_statistics(self) -> Dict[str, Any]:
        """Get navigation statistics."""
        return {
            "element_count": len(self._elements),
            "group_count": len(self._groups),
            "skip_link_count": len(self._skip_link_targets),
            "focus_trap_depth": len(self._focus_trap_stack),
            "current_focus": self._focused_id,
            "current_screen": self._current_screen,
            "is_enabled": self._is_enabled,
            "last_navigation": (
                self._last_navigation_time.isoformat()
                if self._last_navigation_time
                else None
            ),
        }


# =============================================================================
# Default Instance
# =============================================================================

_default_manager: Optional[KeyboardNavigationManager] = None


def get_default_navigation_manager() -> KeyboardNavigationManager:
    """Get the default keyboard navigation manager instance."""
    global _default_manager
    if _default_manager is None:
        _default_manager = KeyboardNavigationManager()
    return _default_manager


def reset_default_navigation_manager() -> None:
    """Reset the default manager instance (for testing)."""
    global _default_manager
    _default_manager = None


__all__ = [
    "KeyboardNavigationManager",
    "NavigationDirection",
    "FocusAction",
    "NavigationMode",
    "FocusTrapMode",
    "NavigationEvent",
    "FocusableElement",
    "FocusHistory",
    "FocusChangeListener",
    "ActionListener",
    "get_default_navigation_manager",
    "reset_default_navigation_manager",
    "DEFAULT_NAVIGATION_KEYS",
    "DEFAULT_ACTION_KEYS",
]
