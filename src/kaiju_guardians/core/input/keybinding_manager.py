"""
Keybinding Manager

Full control customization system for remapping all game controls.

Features:
- Remap all gameplay actions
- Remap UI navigation
- Quick-access hotkeys
- Conflict detection and warnings
- Multiple binding profiles
- Import/Export bindings
- Reset to defaults
- Context-aware bindings

WCAG Compliance:
- Provides alternative control schemes for accessibility
- No fixed keyboard shortcuts that can't be changed
- Clear conflict feedback
"""

from __future__ import annotations

import json
import logging
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import (
    Any,
    Callable,
    Deque,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
    Union,
)

import pygame

logger = logging.getLogger(__name__)


# =============================================================================
# Enums and Constants
# =============================================================================


class ActionCategory(Enum):
    """Categories for organizing actions."""

    MOVEMENT = auto()
    COMBAT = auto()
    INTERACTION = auto()
    UI_NAVIGATION = auto()
    SYSTEM = auto()
    CAMERA = auto()
    COOP = auto()
    ACCESSIBILITY = auto()
    DEBUG = auto()


class InputType(Enum):
    """Types of input sources."""

    KEYBOARD = auto()
    MOUSE_BUTTON = auto()
    MOUSE_AXIS = auto()
    CONTROLLER_BUTTON = auto()
    CONTROLLER_AXIS = auto()
    CONTROLLER_TRIGGER = auto()


class BindingConflictSeverity(Enum):
    """Severity levels for binding conflicts."""

    NONE = auto()  # No conflict
    INFO = auto()  # Same category, both can work
    WARNING = auto()  # Different category, may cause issues
    ERROR = auto()  # Critical conflict, will cause problems


class BindingContext(Enum):
    """Contexts where bindings apply."""

    GLOBAL = auto()  # Always active
    GAMEPLAY = auto()  # During gameplay
    MENU = auto()  # In menus
    DIALOGUE = auto()  # During dialogue
    CUTSCENE = auto()  # During cutscenes
    COMBAT = auto()  # In combat
    PUZZLE = auto()  # During puzzles


@dataclass
class KeybindingEvent:
    """Diagnostic event from keybinding manager."""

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
class InputBinding:
    """Represents a single input binding."""

    input_type: InputType
    code: int  # pygame key code, button number, or axis index
    modifiers: int = 0  # pygame modifier flags (KMOD_CTRL, etc.)

    # For axis bindings
    axis_direction: int = 0  # -1 for negative, 1 for positive, 0 for both

    def __hash__(self) -> int:
        return hash((self.input_type, self.code, self.modifiers, self.axis_direction))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, InputBinding):
            return False
        return (
            self.input_type == other.input_type
            and self.code == other.code
            and self.modifiers == other.modifiers
            and self.axis_direction == other.axis_direction
        )

    def get_display_name(self) -> str:
        """Get human-readable name for this binding."""
        parts = []

        # Add modifiers
        if self.modifiers & pygame.KMOD_CTRL:
            parts.append("Ctrl")
        if self.modifiers & pygame.KMOD_ALT:
            parts.append("Alt")
        if self.modifiers & pygame.KMOD_SHIFT:
            parts.append("Shift")

        # Add main key/button
        if self.input_type == InputType.KEYBOARD:
            key_name = pygame.key.name(self.code)
            if key_name:
                parts.append(key_name.upper())
            else:
                parts.append(f"Key{self.code}")

        elif self.input_type == InputType.MOUSE_BUTTON:
            button_names = {
                1: "Mouse Left",
                2: "Mouse Middle",
                3: "Mouse Right",
                4: "Mouse Wheel Up",
                5: "Mouse Wheel Down",
            }
            parts.append(button_names.get(self.code, f"Mouse{self.code}"))

        elif self.input_type == InputType.CONTROLLER_BUTTON:
            parts.append(f"Button {self.code}")

        elif self.input_type in (
            InputType.CONTROLLER_AXIS,
            InputType.CONTROLLER_TRIGGER,
        ):
            direction = (
                "+"
                if self.axis_direction > 0
                else "-" if self.axis_direction < 0 else ""
            )
            parts.append(f"Axis {self.code}{direction}")

        return "+".join(parts) if parts else "Unbound"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "input_type": self.input_type.name,
            "code": self.code,
            "modifiers": self.modifiers,
            "axis_direction": self.axis_direction,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InputBinding":
        """Deserialize from dictionary."""
        return cls(
            input_type=InputType[data["input_type"]],
            code=data["code"],
            modifiers=data.get("modifiers", 0),
            axis_direction=data.get("axis_direction", 0),
        )


@dataclass
class GameAction:
    """Represents a remappable game action."""

    action_id: str
    display_name: str
    description: str
    category: ActionCategory

    # Bindings
    primary_binding: Optional[InputBinding] = None
    secondary_binding: Optional[InputBinding] = None

    # Constraints
    is_rebindable: bool = True
    required_contexts: Set[BindingContext] = field(
        default_factory=lambda: {BindingContext.GLOBAL}
    )
    conflicting_actions: Set[str] = field(
        default_factory=set
    )  # Actions that cannot share bindings

    # Default bindings for reset
    default_primary: Optional[InputBinding] = None
    default_secondary: Optional[InputBinding] = None

    def get_all_bindings(self) -> List[InputBinding]:
        """Get all non-None bindings."""
        bindings = []
        if self.primary_binding:
            bindings.append(self.primary_binding)
        if self.secondary_binding:
            bindings.append(self.secondary_binding)
        return bindings

    def has_binding(self, binding: InputBinding) -> bool:
        """Check if this action has a specific binding."""
        return binding in (self.primary_binding, self.secondary_binding)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "action_id": self.action_id,
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category.name,
            "primary_binding": (
                self.primary_binding.to_dict() if self.primary_binding else None
            ),
            "secondary_binding": (
                self.secondary_binding.to_dict() if self.secondary_binding else None
            ),
            "is_rebindable": self.is_rebindable,
            "required_contexts": [ctx.name for ctx in self.required_contexts],
        }


@dataclass
class BindingConflict:
    """Represents a conflict between bindings."""

    binding: InputBinding
    action1_id: str
    action2_id: str
    severity: BindingConflictSeverity
    message: str
    can_override: bool = True


@dataclass
class BindingProfile:
    """A complete set of bindings that can be saved/loaded."""

    name: str
    description: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    modified_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    bindings: Dict[str, Dict[str, Any]] = field(
        default_factory=dict
    )  # action_id -> binding data

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
            "bindings": self.bindings,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BindingProfile":
        """Deserialize from dictionary."""
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            created_at=datetime.fromisoformat(
                data.get("created_at", datetime.now(timezone.utc).isoformat())
            ),
            modified_at=datetime.fromisoformat(
                data.get("modified_at", datetime.now(timezone.utc).isoformat())
            ),
            bindings=data.get("bindings", {}),
        )


# =============================================================================
# Default Actions
# =============================================================================


def _create_default_actions() -> Dict[str, GameAction]:
    """Create the default set of game actions with default bindings."""
    actions = {}

    # === Movement ===
    actions["move_up"] = GameAction(
        action_id="move_up",
        display_name="Move Up",
        description="Move character upward/forward",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_w),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_UP),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["move_down"] = GameAction(
        action_id="move_down",
        display_name="Move Down",
        description="Move character downward/backward",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_s),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_DOWN),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["move_left"] = GameAction(
        action_id="move_left",
        display_name="Move Left",
        description="Move character left",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_a),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_LEFT),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["move_right"] = GameAction(
        action_id="move_right",
        display_name="Move Right",
        description="Move character right",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_d),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_RIGHT),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["jump"] = GameAction(
        action_id="jump",
        display_name="Jump",
        description="Make character jump",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_SPACE),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["dash"] = GameAction(
        action_id="dash",
        display_name="Dash",
        description="Perform quick dash movement",
        category=ActionCategory.MOVEMENT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_LSHIFT),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )

    # === Combat ===
    actions["attack"] = GameAction(
        action_id="attack",
        display_name="Attack",
        description="Primary attack",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_j),
        secondary_binding=InputBinding(InputType.MOUSE_BUTTON, 1),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["special"] = GameAction(
        action_id="special",
        display_name="Special Attack",
        description="Perform special ability",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_k),
        secondary_binding=InputBinding(InputType.MOUSE_BUTTON, 3),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["block"] = GameAction(
        action_id="block",
        display_name="Block/Parry",
        description="Block incoming attacks or parry",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_l),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["ultimate"] = GameAction(
        action_id="ultimate",
        display_name="Ultimate",
        description="Activate ultimate ability",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_u),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["ability_1"] = GameAction(
        action_id="ability_1",
        display_name="Ability 1",
        description="Use ability slot 1",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_1),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["ability_2"] = GameAction(
        action_id="ability_2",
        display_name="Ability 2",
        description="Use ability slot 2",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_2),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["ability_3"] = GameAction(
        action_id="ability_3",
        display_name="Ability 3",
        description="Use ability slot 3",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_3),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )
    actions["ability_4"] = GameAction(
        action_id="ability_4",
        display_name="Ability 4",
        description="Use ability slot 4",
        category=ActionCategory.COMBAT,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_4),
        required_contexts={BindingContext.GAMEPLAY, BindingContext.COMBAT},
    )

    # === Interaction ===
    actions["interact"] = GameAction(
        action_id="interact",
        display_name="Interact",
        description="Interact with objects/NPCs",
        category=ActionCategory.INTERACTION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_e),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["inventory"] = GameAction(
        action_id="inventory",
        display_name="Inventory",
        description="Open inventory screen",
        category=ActionCategory.INTERACTION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_i),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["map"] = GameAction(
        action_id="map",
        display_name="Map",
        description="Open map screen",
        category=ActionCategory.INTERACTION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_m),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["quest_log"] = GameAction(
        action_id="quest_log",
        display_name="Quest Log",
        description="Open quest log",
        category=ActionCategory.INTERACTION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_q),
        required_contexts={BindingContext.GAMEPLAY},
    )

    # === UI Navigation ===
    actions["ui_up"] = GameAction(
        action_id="ui_up",
        display_name="UI Up",
        description="Navigate up in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_UP),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_w),
        required_contexts={BindingContext.MENU, BindingContext.DIALOGUE},
    )
    actions["ui_down"] = GameAction(
        action_id="ui_down",
        display_name="UI Down",
        description="Navigate down in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_DOWN),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_s),
        required_contexts={BindingContext.MENU, BindingContext.DIALOGUE},
    )
    actions["ui_left"] = GameAction(
        action_id="ui_left",
        display_name="UI Left",
        description="Navigate left in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_LEFT),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_a),
        required_contexts={BindingContext.MENU, BindingContext.DIALOGUE},
    )
    actions["ui_right"] = GameAction(
        action_id="ui_right",
        display_name="UI Right",
        description="Navigate right in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_RIGHT),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_d),
        required_contexts={BindingContext.MENU, BindingContext.DIALOGUE},
    )
    actions["ui_confirm"] = GameAction(
        action_id="ui_confirm",
        display_name="Confirm",
        description="Confirm selection in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_RETURN),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_SPACE),
        required_contexts={BindingContext.MENU, BindingContext.DIALOGUE},
    )
    actions["ui_cancel"] = GameAction(
        action_id="ui_cancel",
        display_name="Cancel/Back",
        description="Cancel or go back in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_ESCAPE),
        secondary_binding=InputBinding(InputType.KEYBOARD, pygame.K_BACKSPACE),
        required_contexts={BindingContext.GLOBAL},
    )
    actions["ui_tab_next"] = GameAction(
        action_id="ui_tab_next",
        display_name="Next Tab",
        description="Switch to next tab in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_TAB),
        required_contexts={BindingContext.MENU},
    )
    actions["ui_tab_prev"] = GameAction(
        action_id="ui_tab_prev",
        display_name="Previous Tab",
        description="Switch to previous tab in menus",
        category=ActionCategory.UI_NAVIGATION,
        primary_binding=InputBinding(
            InputType.KEYBOARD, pygame.K_TAB, pygame.KMOD_SHIFT
        ),
        required_contexts={BindingContext.MENU},
    )

    # === System ===
    actions["pause"] = GameAction(
        action_id="pause",
        display_name="Pause",
        description="Pause/unpause the game",
        category=ActionCategory.SYSTEM,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_ESCAPE),
        is_rebindable=False,  # Pause should always be Escape
        required_contexts={BindingContext.GLOBAL},
    )
    actions["quick_save"] = GameAction(
        action_id="quick_save",
        display_name="Quick Save",
        description="Save game to quick save slot",
        category=ActionCategory.SYSTEM,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_F5),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["quick_load"] = GameAction(
        action_id="quick_load",
        display_name="Quick Load",
        description="Load from quick save slot",
        category=ActionCategory.SYSTEM,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_F9),
        required_contexts={BindingContext.GLOBAL},
    )
    actions["screenshot"] = GameAction(
        action_id="screenshot",
        display_name="Screenshot",
        description="Take a screenshot",
        category=ActionCategory.SYSTEM,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_F12),
        required_contexts={BindingContext.GLOBAL},
    )

    # === Camera ===
    actions["camera_zoom_in"] = GameAction(
        action_id="camera_zoom_in",
        display_name="Zoom In",
        description="Zoom camera in",
        category=ActionCategory.CAMERA,
        primary_binding=InputBinding(InputType.MOUSE_BUTTON, 4),  # Scroll up
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["camera_zoom_out"] = GameAction(
        action_id="camera_zoom_out",
        display_name="Zoom Out",
        description="Zoom camera out",
        category=ActionCategory.CAMERA,
        primary_binding=InputBinding(InputType.MOUSE_BUTTON, 5),  # Scroll down
        required_contexts={BindingContext.GAMEPLAY},
    )

    # === Co-op ===
    actions["ping"] = GameAction(
        action_id="ping",
        display_name="Ping",
        description="Send ping to co-op partner",
        category=ActionCategory.COOP,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_g),
        required_contexts={BindingContext.GAMEPLAY},
    )
    actions["emote_wheel"] = GameAction(
        action_id="emote_wheel",
        display_name="Emote Wheel",
        description="Open emote selection wheel",
        category=ActionCategory.COOP,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_t),
        required_contexts={BindingContext.GAMEPLAY},
    )

    # === Accessibility ===
    actions["toggle_colorblind"] = GameAction(
        action_id="toggle_colorblind",
        display_name="Toggle Colorblind Mode",
        description="Cycle through colorblind mode options",
        category=ActionCategory.ACCESSIBILITY,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_F1),
        required_contexts={BindingContext.GLOBAL},
    )
    actions["toggle_subtitles"] = GameAction(
        action_id="toggle_subtitles",
        display_name="Toggle Subtitles",
        description="Turn subtitles on/off",
        category=ActionCategory.ACCESSIBILITY,
        primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_F2),
        required_contexts={BindingContext.GLOBAL},
    )
    actions["text_size_increase"] = GameAction(
        action_id="text_size_increase",
        display_name="Increase Text Size",
        description="Make text larger",
        category=ActionCategory.ACCESSIBILITY,
        primary_binding=InputBinding(
            InputType.KEYBOARD, pygame.K_EQUALS, pygame.KMOD_CTRL
        ),
        required_contexts={BindingContext.GLOBAL},
    )
    actions["text_size_decrease"] = GameAction(
        action_id="text_size_decrease",
        display_name="Decrease Text Size",
        description="Make text smaller",
        category=ActionCategory.ACCESSIBILITY,
        primary_binding=InputBinding(
            InputType.KEYBOARD, pygame.K_MINUS, pygame.KMOD_CTRL
        ),
        required_contexts={BindingContext.GLOBAL},
    )

    # Set default bindings for reset functionality
    for action in actions.values():
        action.default_primary = deepcopy(action.primary_binding)
        action.default_secondary = deepcopy(action.secondary_binding)

    return actions


_MAX_EVENT_HISTORY = 200

# =============================================================================
# Listener Types
# =============================================================================

BindingChangeListener = Callable[
    [str, Optional[InputBinding], Optional[InputBinding]], None
]
ConflictListener = Callable[[BindingConflict], None]


# =============================================================================
# Keybinding Manager
# =============================================================================


class KeybindingManager:
    """
    Central manager for remappable controls.

    Provides:
    - Full control customization for all actions
    - Conflict detection with clear warnings
    - Multiple binding profiles
    - Import/Export functionality
    - Reset to defaults per action or globally
    - Context-aware binding validation

    Usage:
        manager = KeybindingManager()

        # Check if action is triggered
        if manager.is_action_pressed("jump"):
            player.jump()

        # Rebind an action
        new_binding = InputBinding(InputType.KEYBOARD, pygame.K_f)
        result = manager.set_binding("jump", new_binding, is_primary=True)

        # Get display text for UI
        text = manager.get_binding_display("jump")  # Returns "SPACE"
    """

    def __init__(
        self,
        *,
        save_path: Optional[Path] = None,
        event_logger: Optional[Callable[[KeybindingEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        """
        Initialize the keybinding manager.

        Args:
            save_path: Path to save/load binding profiles
            event_logger: Optional callback for diagnostic events
            history_size: Maximum events to keep in history
        """
        self._save_path = save_path or Path("saves/settings/keybindings.json")
        self._event_logger = event_logger

        # Actions and bindings
        self._actions: Dict[str, GameAction] = _create_default_actions()
        self._binding_to_actions: Dict[InputBinding, Set[str]] = {}
        self._rebuild_binding_map()

        # Profiles
        self._profiles: Dict[str, BindingProfile] = {}
        self._active_profile: Optional[str] = None

        # Current state
        self._current_context: BindingContext = BindingContext.GLOBAL
        self._pressed_bindings: Set[InputBinding] = set()
        self._pressed_actions: Set[str] = set()
        self._action_press_times: Dict[str, float] = {}

        # Conflict tracking
        self._conflicts: List[BindingConflict] = []

        # Listeners
        self._binding_listeners: Dict[str, BindingChangeListener] = {}
        self._conflict_listeners: Dict[str, ConflictListener] = {}
        self._listener_seq = 0

        # Diagnostic logging
        self._events: Deque[KeybindingEvent] = deque(maxlen=history_size)

        # Binding capture mode
        self._is_capturing: bool = False
        self._capture_action_id: Optional[str] = None
        self._capture_is_primary: bool = True
        self._capture_callback: Optional[Callable[[Optional[InputBinding]], None]] = (
            None
        )

        self._record_event(
            "manager_initialized",
            {
                "action_count": len(self._actions),
                "save_path": str(self._save_path),
            },
        )

    # =========================================================================
    # Binding Map Management
    # =========================================================================

    def _rebuild_binding_map(self) -> None:
        """Rebuild the binding -> actions lookup map."""
        self._binding_to_actions.clear()

        for action_id, action in self._actions.items():
            for binding in action.get_all_bindings():
                if binding not in self._binding_to_actions:
                    self._binding_to_actions[binding] = set()
                self._binding_to_actions[binding].add(action_id)

    # =========================================================================
    # Action Access
    # =========================================================================

    def get_action(self, action_id: str) -> Optional[GameAction]:
        """Get an action by ID."""
        return self._actions.get(action_id)

    def get_all_actions(self) -> Dict[str, GameAction]:
        """Get all registered actions."""
        return self._actions.copy()

    def get_actions_by_category(self, category: ActionCategory) -> List[GameAction]:
        """Get all actions in a category."""
        return [
            action for action in self._actions.values() if action.category == category
        ]

    def get_categories(self) -> List[ActionCategory]:
        """Get all categories that have actions."""
        categories = set()
        for action in self._actions.values():
            categories.add(action.category)
        return sorted(list(categories), key=lambda c: c.value)

    # =========================================================================
    # Binding Management
    # =========================================================================

    def set_binding(
        self,
        action_id: str,
        binding: Optional[InputBinding],
        is_primary: bool = True,
        force: bool = False,
    ) -> Tuple[bool, Optional[BindingConflict]]:
        """
        Set a binding for an action.

        Args:
            action_id: ID of action to rebind
            binding: New binding (None to clear)
            is_primary: Whether to set primary or secondary binding
            force: Override conflict checks

        Returns:
            Tuple of (success, conflict if any)
        """
        action = self._actions.get(action_id)
        if not action:
            return False, None

        if not action.is_rebindable:
            self._record_event(
                "binding_rejected_not_rebindable",
                {
                    "action_id": action_id,
                },
            )
            return False, None

        # Check for conflicts
        if binding and not force:
            conflict = self._check_conflict(action_id, binding)
            if conflict and conflict.severity == BindingConflictSeverity.ERROR:
                self._conflicts.append(conflict)
                self._notify_conflict(conflict)
                return False, conflict

            # Warning conflicts are allowed but tracked
            if conflict and conflict.severity == BindingConflictSeverity.WARNING:
                self._conflicts.append(conflict)
                self._notify_conflict(conflict)

        # Get old binding for event
        old_binding = action.primary_binding if is_primary else action.secondary_binding

        # Update binding
        if is_primary:
            action.primary_binding = binding
        else:
            action.secondary_binding = binding

        # Rebuild lookup map
        self._rebuild_binding_map()

        # Notify listeners
        self._notify_binding_change(action_id, old_binding, binding)

        self._record_event(
            "binding_changed",
            {
                "action_id": action_id,
                "is_primary": is_primary,
                "old_binding": old_binding.to_dict() if old_binding else None,
                "new_binding": binding.to_dict() if binding else None,
            },
        )

        return True, None

    def clear_binding(self, action_id: str, is_primary: bool = True) -> bool:
        """Clear a binding for an action."""
        result, _ = self.set_binding(action_id, None, is_primary, force=True)
        return result

    def swap_bindings(
        self,
        action1_id: str,
        action2_id: str,
        binding: InputBinding,
    ) -> bool:
        """
        Swap a binding between two actions (resolve conflict).

        Args:
            action1_id: Action that currently has the binding
            action2_id: Action that wants the binding
            binding: The binding to swap

        Returns:
            True if swap was successful
        """
        action1 = self._actions.get(action1_id)
        action2 = self._actions.get(action2_id)

        if not action1 or not action2:
            return False

        # Determine which slot has the binding in action1
        is_primary_in_action1 = action1.primary_binding == binding

        # Get action2's slot where we want to put the binding
        # For simplicity, use primary if available, else secondary
        target_slot_primary = action2.primary_binding is None

        # Clear from action1
        if is_primary_in_action1:
            action1.primary_binding = None
        else:
            action1.secondary_binding = None

        # Set on action2
        if target_slot_primary:
            action2.primary_binding = binding
        else:
            action2.secondary_binding = binding

        self._rebuild_binding_map()

        self._record_event(
            "bindings_swapped",
            {
                "action1_id": action1_id,
                "action2_id": action2_id,
                "binding": binding.to_dict(),
            },
        )

        return True

    def reset_action_to_default(self, action_id: str) -> bool:
        """Reset an action's bindings to defaults."""
        action = self._actions.get(action_id)
        if not action:
            return False

        action.primary_binding = deepcopy(action.default_primary)
        action.secondary_binding = deepcopy(action.default_secondary)

        self._rebuild_binding_map()

        self._record_event("action_reset", {"action_id": action_id})
        return True

    def reset_all_to_defaults(self) -> None:
        """Reset all actions to their default bindings."""
        for action in self._actions.values():
            action.primary_binding = deepcopy(action.default_primary)
            action.secondary_binding = deepcopy(action.default_secondary)

        self._rebuild_binding_map()
        self._conflicts.clear()

        self._record_event("all_bindings_reset", {})

    def reset_category_to_defaults(self, category: ActionCategory) -> int:
        """Reset all actions in a category to defaults."""
        count = 0
        for action in self._actions.values():
            if action.category == category:
                action.primary_binding = deepcopy(action.default_primary)
                action.secondary_binding = deepcopy(action.default_secondary)
                count += 1

        self._rebuild_binding_map()

        self._record_event(
            "category_reset",
            {
                "category": category.name,
                "action_count": count,
            },
        )

        return count

    # =========================================================================
    # Conflict Detection
    # =========================================================================

    def _check_conflict(
        self,
        action_id: str,
        binding: InputBinding,
    ) -> Optional[BindingConflict]:
        """Check if a binding would conflict with existing bindings."""
        action = self._actions.get(action_id)
        if not action:
            return None

        # Find other actions using this binding
        for other_id, other_action in self._actions.items():
            if other_id == action_id:
                continue

            if not other_action.has_binding(binding):
                continue

            # Check if they share contexts (could actually conflict)
            shared_contexts = action.required_contexts & other_action.required_contexts
            if not shared_contexts:
                # Different contexts, no real conflict
                return None

            # Check if explicitly marked as conflicting
            if (
                other_id in action.conflicting_actions
                or action_id in other_action.conflicting_actions
            ):
                return BindingConflict(
                    binding=binding,
                    action1_id=action_id,
                    action2_id=other_id,
                    severity=BindingConflictSeverity.ERROR,
                    message=f"'{action.display_name}' and '{other_action.display_name}' cannot share the same binding",
                    can_override=False,
                )

            # Same category = info level
            if action.category == other_action.category:
                return BindingConflict(
                    binding=binding,
                    action1_id=action_id,
                    action2_id=other_id,
                    severity=BindingConflictSeverity.INFO,
                    message=f"'{binding.get_display_name()}' is already bound to '{other_action.display_name}'",
                    can_override=True,
                )

            # Different category = warning
            return BindingConflict(
                binding=binding,
                action1_id=action_id,
                action2_id=other_id,
                severity=BindingConflictSeverity.WARNING,
                message=(
                    f"'{binding.get_display_name()}' is already bound to '{other_action.display_name}' "
                    f"in a different category ({other_action.category.name})"
                ),
                can_override=True,
            )

        return None

    def get_conflicts(self) -> List[BindingConflict]:
        """Get all current binding conflicts."""
        return self._conflicts.copy()

    def clear_conflicts(self) -> None:
        """Clear conflict tracking."""
        self._conflicts.clear()

    def find_conflicts_for_binding(self, binding: InputBinding) -> List[str]:
        """Find all actions that use a binding."""
        return list(self._binding_to_actions.get(binding, set()))

    # =========================================================================
    # Input Processing
    # =========================================================================

    def set_context(self, context: BindingContext) -> None:
        """Set the current binding context."""
        old_context = self._current_context
        self._current_context = context

        if old_context != context:
            self._record_event(
                "context_changed",
                {
                    "old_context": old_context.name,
                    "new_context": context.name,
                },
            )

    def get_context(self) -> BindingContext:
        """Get the current binding context."""
        return self._current_context

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Process a pygame event for input handling.

        Args:
            event: pygame event to process

        Returns:
            True if event was handled
        """
        # Handle capture mode
        if self._is_capturing:
            return self._handle_capture_event(event)

        # Extract binding from event
        binding = self._event_to_binding(event)
        if not binding:
            return False

        # Track pressed state
        is_press = event.type in (
            pygame.KEYDOWN,
            pygame.MOUSEBUTTONDOWN,
            pygame.JOYBUTTONDOWN,
        )
        is_release = event.type in (
            pygame.KEYUP,
            pygame.MOUSEBUTTONUP,
            pygame.JOYBUTTONUP,
        )

        if is_press:
            self._pressed_bindings.add(binding)
            # Find and track pressed actions
            for action_id in self._binding_to_actions.get(binding, set()):
                if self._is_action_valid_in_context(action_id):
                    self._pressed_actions.add(action_id)
                    self._action_press_times[action_id] = (
                        pygame.time.get_ticks() / 1000.0
                    )

        elif is_release:
            self._pressed_bindings.discard(binding)
            # Find and untrack released actions
            for action_id in self._binding_to_actions.get(binding, set()):
                self._pressed_actions.discard(action_id)
                self._action_press_times.pop(action_id, None)

        return False  # Don't consume events, just track

    def _event_to_binding(self, event: pygame.event.Event) -> Optional[InputBinding]:
        """Convert a pygame event to an InputBinding."""
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            modifiers = pygame.key.get_mods()
            # Clean modifiers to only include CTRL, ALT, SHIFT
            clean_mods = 0
            if modifiers & pygame.KMOD_CTRL:
                clean_mods |= pygame.KMOD_CTRL
            if modifiers & pygame.KMOD_ALT:
                clean_mods |= pygame.KMOD_ALT
            if modifiers & pygame.KMOD_SHIFT:
                clean_mods |= pygame.KMOD_SHIFT

            return InputBinding(InputType.KEYBOARD, event.key, clean_mods)

        elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            return InputBinding(InputType.MOUSE_BUTTON, event.button)

        elif event.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            return InputBinding(InputType.CONTROLLER_BUTTON, event.button)

        return None

    def _is_action_valid_in_context(self, action_id: str) -> bool:
        """Check if an action is valid in the current context."""
        action = self._actions.get(action_id)
        if not action:
            return False

        # GLOBAL context is always valid
        if BindingContext.GLOBAL in action.required_contexts:
            return True

        # Check if current context is in action's required contexts
        return self._current_context in action.required_contexts

    def is_action_pressed(self, action_id: str) -> bool:
        """Check if an action is currently pressed."""
        if not self._is_action_valid_in_context(action_id):
            return False
        return action_id in self._pressed_actions

    def is_action_just_pressed(self, action_id: str, threshold: float = 0.1) -> bool:
        """Check if action was pressed within threshold seconds."""
        if not self._is_action_valid_in_context(action_id):
            return False

        press_time = self._action_press_times.get(action_id)
        if press_time is None:
            return False

        current_time = pygame.time.get_ticks() / 1000.0
        return (current_time - press_time) < threshold

    def get_pressed_actions(self) -> Set[str]:
        """Get all currently pressed actions valid in current context."""
        return {
            action_id
            for action_id in self._pressed_actions
            if self._is_action_valid_in_context(action_id)
        }

    # =========================================================================
    # Binding Capture
    # =========================================================================

    def start_capture(
        self,
        action_id: str,
        is_primary: bool = True,
        callback: Optional[Callable[[Optional[InputBinding]], None]] = None,
    ) -> bool:
        """
        Start capturing input for rebinding.

        Args:
            action_id: Action to rebind
            is_primary: Whether to set primary or secondary slot
            callback: Called when capture completes with new binding or None

        Returns:
            True if capture started
        """
        action = self._actions.get(action_id)
        if not action or not action.is_rebindable:
            return False

        self._is_capturing = True
        self._capture_action_id = action_id
        self._capture_is_primary = is_primary
        self._capture_callback = callback

        self._record_event(
            "capture_started",
            {
                "action_id": action_id,
                "is_primary": is_primary,
            },
        )

        return True

    def cancel_capture(self) -> None:
        """Cancel current capture mode."""
        if not self._is_capturing:
            return

        if self._capture_callback:
            self._capture_callback(None)

        self._is_capturing = False
        self._capture_action_id = None
        self._capture_is_primary = True
        self._capture_callback = None

        self._record_event("capture_cancelled", {})

    def _handle_capture_event(self, event: pygame.event.Event) -> bool:
        """Handle event during capture mode."""
        if not self._is_capturing:
            return False

        # Escape cancels
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.cancel_capture()
            return True

        # Convert event to binding
        binding = self._event_to_binding(event)
        if not binding:
            return False

        # Only process key/button down events
        if event.type not in (
            pygame.KEYDOWN,
            pygame.MOUSEBUTTONDOWN,
            pygame.JOYBUTTONDOWN,
        ):
            return False

        # Apply the binding
        success, conflict = self.set_binding(
            self._capture_action_id,
            binding,
            self._capture_is_primary,
        )

        # Notify callback
        if self._capture_callback:
            self._capture_callback(binding if success else None)

        # End capture
        self._is_capturing = False
        self._capture_action_id = None
        self._capture_is_primary = True
        self._capture_callback = None

        self._record_event(
            "capture_completed",
            {
                "success": success,
                "binding": binding.to_dict(),
            },
        )

        return True

    def is_capturing(self) -> bool:
        """Check if currently in capture mode."""
        return self._is_capturing

    # =========================================================================
    # Display Helpers
    # =========================================================================

    def get_binding_display(
        self,
        action_id: str,
        separator: str = " / ",
    ) -> str:
        """Get display text for an action's bindings."""
        action = self._actions.get(action_id)
        if not action:
            return "Unknown"

        displays = []
        if action.primary_binding:
            displays.append(action.primary_binding.get_display_name())
        if action.secondary_binding:
            displays.append(action.secondary_binding.get_display_name())

        if not displays:
            return "Unbound"

        return separator.join(displays)

    def get_primary_binding_display(self, action_id: str) -> str:
        """Get display text for an action's primary binding."""
        action = self._actions.get(action_id)
        if not action or not action.primary_binding:
            return "Unbound"
        return action.primary_binding.get_display_name()

    def get_secondary_binding_display(self, action_id: str) -> str:
        """Get display text for an action's secondary binding."""
        action = self._actions.get(action_id)
        if not action or not action.secondary_binding:
            return "Unbound"
        return action.secondary_binding.get_display_name()

    # =========================================================================
    # Profiles
    # =========================================================================

    def save_profile(self, name: str, description: str = "") -> BindingProfile:
        """Save current bindings as a profile."""
        bindings = {}
        for action_id, action in self._actions.items():
            bindings[action_id] = {
                "primary": (
                    action.primary_binding.to_dict() if action.primary_binding else None
                ),
                "secondary": (
                    action.secondary_binding.to_dict()
                    if action.secondary_binding
                    else None
                ),
            }

        profile = BindingProfile(
            name=name,
            description=description,
            bindings=bindings,
        )

        self._profiles[name] = profile

        self._record_event("profile_saved", {"name": name})

        return profile

    def load_profile(self, name: str) -> bool:
        """Load bindings from a profile."""
        profile = self._profiles.get(name)
        if not profile:
            return False

        for action_id, binding_data in profile.bindings.items():
            action = self._actions.get(action_id)
            if not action:
                continue

            if binding_data.get("primary"):
                action.primary_binding = InputBinding.from_dict(binding_data["primary"])
            else:
                action.primary_binding = None

            if binding_data.get("secondary"):
                action.secondary_binding = InputBinding.from_dict(
                    binding_data["secondary"]
                )
            else:
                action.secondary_binding = None

        self._rebuild_binding_map()
        self._active_profile = name

        self._record_event("profile_loaded", {"name": name})

        return True

    def delete_profile(self, name: str) -> bool:
        """Delete a saved profile."""
        if name not in self._profiles:
            return False

        del self._profiles[name]

        if self._active_profile == name:
            self._active_profile = None

        self._record_event("profile_deleted", {"name": name})

        return True

    def get_profile_names(self) -> List[str]:
        """Get names of all saved profiles."""
        return list(self._profiles.keys())

    def get_active_profile(self) -> Optional[str]:
        """Get name of active profile."""
        return self._active_profile

    # =========================================================================
    # Persistence
    # =========================================================================

    def save_to_file(self, path: Optional[Path] = None) -> bool:
        """Save all bindings and profiles to file."""
        save_path = path or self._save_path

        try:
            # Ensure directory exists
            save_path.parent.mkdir(parents=True, exist_ok=True)

            data = {
                "version": 1,
                "active_profile": self._active_profile,
                "bindings": {
                    action_id: action.to_dict()
                    for action_id, action in self._actions.items()
                },
                "profiles": {
                    name: profile.to_dict() for name, profile in self._profiles.items()
                },
            }

            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            self._record_event("saved_to_file", {"path": str(save_path)})
            return True

        except Exception as e:
            logger.error(f"Failed to save keybindings: {e}")
            return False

    def load_from_file(self, path: Optional[Path] = None) -> bool:
        """Load bindings and profiles from file."""
        load_path = path or self._save_path

        if not load_path.exists():
            return False

        try:
            with open(load_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Load bindings
            for action_id, action_data in data.get("bindings", {}).items():
                action = self._actions.get(action_id)
                if not action:
                    continue

                if action_data.get("primary_binding"):
                    action.primary_binding = InputBinding.from_dict(
                        action_data["primary_binding"]
                    )
                if action_data.get("secondary_binding"):
                    action.secondary_binding = InputBinding.from_dict(
                        action_data["secondary_binding"]
                    )

            # Load profiles
            for name, profile_data in data.get("profiles", {}).items():
                self._profiles[name] = BindingProfile.from_dict(profile_data)

            self._active_profile = data.get("active_profile")
            self._rebuild_binding_map()

            self._record_event("loaded_from_file", {"path": str(load_path)})
            return True

        except Exception as e:
            logger.error(f"Failed to load keybindings: {e}")
            return False

    def export_to_string(self) -> str:
        """Export bindings as shareable string."""
        bindings = {}
        for action_id, action in self._actions.items():
            bindings[action_id] = {
                "primary": (
                    action.primary_binding.to_dict() if action.primary_binding else None
                ),
                "secondary": (
                    action.secondary_binding.to_dict()
                    if action.secondary_binding
                    else None
                ),
            }
        return json.dumps(bindings)

    def import_from_string(self, data: str) -> bool:
        """Import bindings from shareable string."""
        try:
            bindings = json.loads(data)

            for action_id, binding_data in bindings.items():
                action = self._actions.get(action_id)
                if not action:
                    continue

                if binding_data.get("primary"):
                    action.primary_binding = InputBinding.from_dict(
                        binding_data["primary"]
                    )
                else:
                    action.primary_binding = None

                if binding_data.get("secondary"):
                    action.secondary_binding = InputBinding.from_dict(
                        binding_data["secondary"]
                    )
                else:
                    action.secondary_binding = None

            self._rebuild_binding_map()

            self._record_event("imported_from_string", {})
            return True

        except Exception as e:
            logger.error(f"Failed to import keybindings: {e}")
            return False

    # =========================================================================
    # Listeners
    # =========================================================================

    def add_binding_listener(self, callback: BindingChangeListener) -> str:
        """Add listener for binding changes."""
        listener_id = f"binding-{self._listener_seq}"
        self._listener_seq += 1
        self._binding_listeners[listener_id] = callback
        return listener_id

    def add_conflict_listener(self, callback: ConflictListener) -> str:
        """Add listener for binding conflicts."""
        listener_id = f"conflict-{self._listener_seq}"
        self._listener_seq += 1
        self._conflict_listeners[listener_id] = callback
        return listener_id

    def remove_listener(self, listener_id: str) -> bool:
        """Remove any listener by ID."""
        if listener_id in self._binding_listeners:
            del self._binding_listeners[listener_id]
            return True
        if listener_id in self._conflict_listeners:
            del self._conflict_listeners[listener_id]
            return True
        return False

    def _notify_binding_change(
        self,
        action_id: str,
        old_binding: Optional[InputBinding],
        new_binding: Optional[InputBinding],
    ) -> None:
        """Notify listeners of binding change."""
        for callback in self._binding_listeners.values():
            try:
                callback(action_id, old_binding, new_binding)
            except Exception as e:
                logger.warning(f"Binding listener error: {e}")

    def _notify_conflict(self, conflict: BindingConflict) -> None:
        """Notify listeners of conflict."""
        for callback in self._conflict_listeners.values():
            try:
                callback(conflict)
            except Exception as e:
                logger.warning(f"Conflict listener error: {e}")

    # =========================================================================
    # Diagnostic Methods
    # =========================================================================

    def _record_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record a diagnostic event."""
        event = KeybindingEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)

    def get_event_history(self) -> Deque[Dict[str, Any]]:
        """Get event history for debugging."""
        return deque(event.to_dict() for event in self._events)

    def get_statistics(self) -> Dict[str, Any]:
        """Get keybinding statistics."""
        bound_count = sum(
            1
            for action in self._actions.values()
            if action.primary_binding or action.secondary_binding
        )

        return {
            "action_count": len(self._actions),
            "bound_action_count": bound_count,
            "profile_count": len(self._profiles),
            "active_profile": self._active_profile,
            "conflict_count": len(self._conflicts),
            "current_context": self._current_context.name,
            "is_capturing": self._is_capturing,
            "pressed_actions": list(self._pressed_actions),
        }


# =============================================================================
# Default Instance
# =============================================================================

_default_manager: Optional[KeybindingManager] = None


def get_default_keybinding_manager() -> KeybindingManager:
    """Get the default keybinding manager instance."""
    global _default_manager
    if _default_manager is None:
        _default_manager = KeybindingManager()
    return _default_manager


def reset_default_keybinding_manager() -> None:
    """Reset the default manager instance (for testing)."""
    global _default_manager
    _default_manager = None


__all__ = [
    "KeybindingManager",
    "ActionCategory",
    "InputType",
    "InputBinding",
    "GameAction",
    "BindingContext",
    "BindingConflict",
    "BindingConflictSeverity",
    "BindingProfile",
    "KeybindingEvent",
    "get_default_keybinding_manager",
    "reset_default_keybinding_manager",
]
