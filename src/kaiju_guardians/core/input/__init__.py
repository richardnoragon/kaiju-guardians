"""
Input Management Package.

This package provides comprehensive input handling for the game:
- InputModalityDetector: Automatic detection of keyboard/controller input
- KeyboardNavigationManager: Full keyboard navigation for accessibility
- ControllerManager: Gamepad support with profiles and haptics
- KeybindingManager: Remappable controls with profiles and persistence

Phase 3.2 Accessibility Enhancement (Input Accessibility)
"""

from kaiju_guardians.core.input.controller_manager import (
    AxisConfig,
    ControllerAxis,
    ControllerButton,
    ControllerEvent,
    ControllerManager,
    ControllerProfile,
    ControllerState,
    ControllerType,
    HapticEffect,
    HapticState,
    get_default_controller_manager,
    reset_default_controller_manager,
)
from kaiju_guardians.core.input.keybinding_manager import (
    ActionCategory,
    BindingConflict,
    BindingConflictSeverity,
    BindingContext,
    BindingProfile,
    GameAction,
    InputBinding,
    InputType,
    KeybindingManager,
    get_default_keybinding_manager,
    reset_default_keybinding_manager,
)
from kaiju_guardians.core.input.keyboard_navigation import (
    FocusableElement,
    FocusAction,
    KeyboardNavigationManager,
    NavigationDirection,
    NavigationMode,
    get_default_navigation_manager,
    reset_default_navigation_manager,
)
from kaiju_guardians.core.input.modality_detector import (
    InputModalityDetector,
    ModalityEvent,
)

# Re-export InputModality from telemetry for convenience
from kaiju_guardians.telemetry.ux.models import InputModality

__all__ = [
    # Modality Detection
    "InputModality",
    "InputModalityDetector",
    "ModalityEvent",
    # Keyboard Navigation
    "KeyboardNavigationManager",
    "FocusableElement",
    "NavigationDirection",
    "FocusAction",
    "NavigationMode",
    "get_default_navigation_manager",
    "reset_default_navigation_manager",
    # Controller Support
    "ControllerManager",
    "ControllerType",
    "ControllerButton",
    "ControllerAxis",
    "ControllerState",
    "ControllerProfile",
    "ControllerEvent",
    "AxisConfig",
    "HapticEffect",
    "HapticState",
    "get_default_controller_manager",
    "reset_default_controller_manager",
    # Keybinding Management
    "KeybindingManager",
    "ActionCategory",
    "InputType",
    "InputBinding",
    "GameAction",
    "BindingContext",
    "BindingConflict",
    "BindingConflictSeverity",
    "BindingProfile",
    "get_default_keybinding_manager",
    "reset_default_keybinding_manager",
]
