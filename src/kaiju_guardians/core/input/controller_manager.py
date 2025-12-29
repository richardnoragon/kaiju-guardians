"""
Controller Support Manager

Comprehensive gamepad support for Xbox, PlayStation, Nintendo Switch, and generic controllers.

Features:
- Multi-controller detection and profiles
- Custom button remapping
- Sensitivity/dead zone adjustment
- On-screen button prompts (dynamic based on controller)
- Haptic feedback (rumble) support
- Hot-plugging support

Supported Controllers:
- Xbox One/Series X|S controllers
- PlayStation DualShock 4 / DualSense
- Nintendo Switch Pro Controller
- Generic XInput/DirectInput gamepads

WCAG Compliance:
- Provides alternative input method for motor accessibility
- Configurable sensitivity for users with limited dexterity
"""

from __future__ import annotations

import logging
import math
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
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

logger = logging.getLogger(__name__)


# =============================================================================
# Enums and Constants
# =============================================================================


class ControllerType(Enum):
    """Recognized controller types."""

    UNKNOWN = auto()
    XBOX_360 = auto()
    XBOX_ONE = auto()
    XBOX_SERIES = auto()
    PLAYSTATION_3 = auto()
    PLAYSTATION_4 = auto()
    PLAYSTATION_5 = auto()
    SWITCH_PRO = auto()
    SWITCH_JOYCON_LEFT = auto()
    SWITCH_JOYCON_RIGHT = auto()
    SWITCH_JOYCON_PAIR = auto()
    GENERIC = auto()


class ControllerButton(Enum):
    """Standardized controller button names."""

    # Face buttons
    A = auto()  # Xbox: A, PS: Cross, Switch: B
    B = auto()  # Xbox: B, PS: Circle, Switch: A
    X = auto()  # Xbox: X, PS: Square, Switch: Y
    Y = auto()  # Xbox: Y, PS: Triangle, Switch: X

    # Shoulder buttons
    LEFT_BUMPER = auto()  # LB / L1 / L
    RIGHT_BUMPER = auto()  # RB / R1 / R
    LEFT_TRIGGER = auto()  # LT / L2 / ZL
    RIGHT_TRIGGER = auto()  # RT / R2 / ZR

    # Stick buttons
    LEFT_STICK = auto()  # LS / L3
    RIGHT_STICK = auto()  # RS / R3

    # Menu buttons
    START = auto()  # Start / Options / +
    BACK = auto()  # Back / Share / -
    HOME = auto()  # Xbox / PS / Home

    # D-Pad
    DPAD_UP = auto()
    DPAD_DOWN = auto()
    DPAD_LEFT = auto()
    DPAD_RIGHT = auto()

    # Special buttons (controller-specific)
    TOUCHPAD = auto()  # PS4/PS5 only
    CAPTURE = auto()  # Switch only
    MUTE = auto()  # PS5 only


class ControllerAxis(Enum):
    """Standardized controller axis names."""

    LEFT_STICK_X = auto()
    LEFT_STICK_Y = auto()
    RIGHT_STICK_X = auto()
    RIGHT_STICK_Y = auto()
    LEFT_TRIGGER = auto()
    RIGHT_TRIGGER = auto()


class HapticEffect(Enum):
    """Types of haptic feedback effects."""

    NONE = auto()
    LIGHT = auto()
    MEDIUM = auto()
    HEAVY = auto()
    PULSE = auto()
    DOUBLE_PULSE = auto()
    RAMP_UP = auto()
    RAMP_DOWN = auto()


class PromptStyle(Enum):
    """Button prompt display styles."""

    XBOX = auto()
    PLAYSTATION = auto()
    NINTENDO = auto()
    GENERIC = auto()


@dataclass
class ControllerEvent:
    """Diagnostic event from controller manager."""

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
class AxisConfig:
    """Configuration for an analog axis."""

    deadzone: float = 0.15  # Inner deadzone (0.0 - 1.0)
    outer_deadzone: float = 0.95  # Outer deadzone (values above are clamped to 1.0)
    sensitivity: float = 1.0  # Sensitivity multiplier
    inverted: bool = False  # Invert axis direction
    curve: float = 1.0  # Response curve (1.0 = linear, >1.0 = exponential)


@dataclass
class ControllerProfile:
    """Configuration profile for a controller type."""

    controller_type: ControllerType
    display_name: str
    prompt_style: PromptStyle

    # Button mapping: pygame button index -> ControllerButton
    button_map: Dict[int, ControllerButton] = field(default_factory=dict)

    # Axis mapping: pygame axis index -> ControllerAxis
    axis_map: Dict[int, ControllerAxis] = field(default_factory=dict)

    # Hat (D-pad) mapping
    hat_index: int = 0

    # Axis configurations
    axis_configs: Dict[ControllerAxis, AxisConfig] = field(default_factory=dict)

    # Features
    has_rumble: bool = True
    has_gyro: bool = False
    has_touchpad: bool = False

    def get_axis_config(self, axis: ControllerAxis) -> AxisConfig:
        """Get axis config, creating default if needed."""
        if axis not in self.axis_configs:
            self.axis_configs[axis] = AxisConfig()
        return self.axis_configs[axis]


@dataclass
class HapticState:
    """Current haptic/rumble state for a controller."""

    low_frequency: float = 0.0  # Left motor (0.0 - 1.0)
    high_frequency: float = 0.0  # Right motor (0.0 - 1.0)
    duration_remaining: float = 0.0  # Seconds remaining
    effect: HapticEffect = HapticEffect.NONE


@dataclass
class ControllerState:
    """Complete state snapshot of a controller."""

    controller_id: int
    controller_type: ControllerType
    name: str
    is_connected: bool = True

    # Button states (True = pressed)
    buttons: Dict[ControllerButton, bool] = field(default_factory=dict)

    # Axis values (-1.0 to 1.0, with deadzone applied)
    axes: Dict[ControllerAxis, float] = field(default_factory=dict)

    # D-Pad state
    dpad: Tuple[int, int] = (0, 0)  # (x, y) where -1, 0, 1

    # Previous frame state for edge detection
    prev_buttons: Dict[ControllerButton, bool] = field(default_factory=dict)

    # Haptic state
    haptic: HapticState = field(default_factory=HapticState)

    def is_button_pressed(self, button: ControllerButton) -> bool:
        """Check if button is currently pressed."""
        return self.buttons.get(button, False)

    def is_button_just_pressed(self, button: ControllerButton) -> bool:
        """Check if button was just pressed this frame."""
        return self.buttons.get(button, False) and not self.prev_buttons.get(
            button, False
        )

    def is_button_just_released(self, button: ControllerButton) -> bool:
        """Check if button was just released this frame."""
        return not self.buttons.get(button, False) and self.prev_buttons.get(
            button, False
        )

    def get_axis(self, axis: ControllerAxis) -> float:
        """Get axis value with deadzone applied."""
        return self.axes.get(axis, 0.0)

    def get_left_stick(self) -> Tuple[float, float]:
        """Get left stick position as (x, y)."""
        return (
            self.get_axis(ControllerAxis.LEFT_STICK_X),
            self.get_axis(ControllerAxis.LEFT_STICK_Y),
        )

    def get_right_stick(self) -> Tuple[float, float]:
        """Get right stick position as (x, y)."""
        return (
            self.get_axis(ControllerAxis.RIGHT_STICK_X),
            self.get_axis(ControllerAxis.RIGHT_STICK_Y),
        )


# =============================================================================
# Button Prompt Icons
# =============================================================================

# Button prompt text for different controller types
BUTTON_PROMPTS: Dict[PromptStyle, Dict[ControllerButton, str]] = {
    PromptStyle.XBOX: {
        ControllerButton.A: "A",
        ControllerButton.B: "B",
        ControllerButton.X: "X",
        ControllerButton.Y: "Y",
        ControllerButton.LEFT_BUMPER: "LB",
        ControllerButton.RIGHT_BUMPER: "RB",
        ControllerButton.LEFT_TRIGGER: "LT",
        ControllerButton.RIGHT_TRIGGER: "RT",
        ControllerButton.LEFT_STICK: "LS",
        ControllerButton.RIGHT_STICK: "RS",
        ControllerButton.START: "Menu",
        ControllerButton.BACK: "View",
        ControllerButton.HOME: "Xbox",
        ControllerButton.DPAD_UP: "D-Up",
        ControllerButton.DPAD_DOWN: "D-Down",
        ControllerButton.DPAD_LEFT: "D-Left",
        ControllerButton.DPAD_RIGHT: "D-Right",
    },
    PromptStyle.PLAYSTATION: {
        ControllerButton.A: "✕",  # Cross
        ControllerButton.B: "○",  # Circle
        ControllerButton.X: "□",  # Square
        ControllerButton.Y: "△",  # Triangle
        ControllerButton.LEFT_BUMPER: "L1",
        ControllerButton.RIGHT_BUMPER: "R1",
        ControllerButton.LEFT_TRIGGER: "L2",
        ControllerButton.RIGHT_TRIGGER: "R2",
        ControllerButton.LEFT_STICK: "L3",
        ControllerButton.RIGHT_STICK: "R3",
        ControllerButton.START: "Options",
        ControllerButton.BACK: "Share",
        ControllerButton.HOME: "PS",
        ControllerButton.DPAD_UP: "↑",
        ControllerButton.DPAD_DOWN: "↓",
        ControllerButton.DPAD_LEFT: "←",
        ControllerButton.DPAD_RIGHT: "→",
        ControllerButton.TOUCHPAD: "Touch",
    },
    PromptStyle.NINTENDO: {
        ControllerButton.A: "B",  # Nintendo layout is swapped
        ControllerButton.B: "A",
        ControllerButton.X: "Y",
        ControllerButton.Y: "X",
        ControllerButton.LEFT_BUMPER: "L",
        ControllerButton.RIGHT_BUMPER: "R",
        ControllerButton.LEFT_TRIGGER: "ZL",
        ControllerButton.RIGHT_TRIGGER: "ZR",
        ControllerButton.LEFT_STICK: "LS",
        ControllerButton.RIGHT_STICK: "RS",
        ControllerButton.START: "+",
        ControllerButton.BACK: "-",
        ControllerButton.HOME: "Home",
        ControllerButton.DPAD_UP: "↑",
        ControllerButton.DPAD_DOWN: "↓",
        ControllerButton.DPAD_LEFT: "←",
        ControllerButton.DPAD_RIGHT: "→",
        ControllerButton.CAPTURE: "Capture",
    },
    PromptStyle.GENERIC: {
        ControllerButton.A: "1",
        ControllerButton.B: "2",
        ControllerButton.X: "3",
        ControllerButton.Y: "4",
        ControllerButton.LEFT_BUMPER: "L1",
        ControllerButton.RIGHT_BUMPER: "R1",
        ControllerButton.LEFT_TRIGGER: "L2",
        ControllerButton.RIGHT_TRIGGER: "R2",
        ControllerButton.LEFT_STICK: "L3",
        ControllerButton.RIGHT_STICK: "R3",
        ControllerButton.START: "Start",
        ControllerButton.BACK: "Select",
        ControllerButton.HOME: "Home",
        ControllerButton.DPAD_UP: "Up",
        ControllerButton.DPAD_DOWN: "Down",
        ControllerButton.DPAD_LEFT: "Left",
        ControllerButton.DPAD_RIGHT: "Right",
    },
}


# =============================================================================
# Default Controller Profiles
# =============================================================================


def _create_xbox_profile() -> ControllerProfile:
    """Create default Xbox controller profile."""
    return ControllerProfile(
        controller_type=ControllerType.XBOX_ONE,
        display_name="Xbox Controller",
        prompt_style=PromptStyle.XBOX,
        button_map={
            0: ControllerButton.A,
            1: ControllerButton.B,
            2: ControllerButton.X,
            3: ControllerButton.Y,
            4: ControllerButton.LEFT_BUMPER,
            5: ControllerButton.RIGHT_BUMPER,
            6: ControllerButton.BACK,
            7: ControllerButton.START,
            8: ControllerButton.LEFT_STICK,
            9: ControllerButton.RIGHT_STICK,
            10: ControllerButton.HOME,
        },
        axis_map={
            0: ControllerAxis.LEFT_STICK_X,
            1: ControllerAxis.LEFT_STICK_Y,
            2: ControllerAxis.RIGHT_STICK_X,
            3: ControllerAxis.RIGHT_STICK_Y,
            4: ControllerAxis.LEFT_TRIGGER,
            5: ControllerAxis.RIGHT_TRIGGER,
        },
        has_rumble=True,
        has_gyro=False,
    )


def _create_playstation_profile() -> ControllerProfile:
    """Create default PlayStation controller profile."""
    return ControllerProfile(
        controller_type=ControllerType.PLAYSTATION_4,
        display_name="PlayStation Controller",
        prompt_style=PromptStyle.PLAYSTATION,
        button_map={
            0: ControllerButton.A,  # Cross
            1: ControllerButton.B,  # Circle
            2: ControllerButton.X,  # Square
            3: ControllerButton.Y,  # Triangle
            4: ControllerButton.LEFT_BUMPER,
            5: ControllerButton.RIGHT_BUMPER,
            8: ControllerButton.BACK,
            9: ControllerButton.START,
            10: ControllerButton.LEFT_STICK,
            11: ControllerButton.RIGHT_STICK,
            12: ControllerButton.HOME,
            13: ControllerButton.TOUCHPAD,
        },
        axis_map={
            0: ControllerAxis.LEFT_STICK_X,
            1: ControllerAxis.LEFT_STICK_Y,
            2: ControllerAxis.RIGHT_STICK_X,
            3: ControllerAxis.RIGHT_STICK_Y,
            4: ControllerAxis.LEFT_TRIGGER,
            5: ControllerAxis.RIGHT_TRIGGER,
        },
        has_rumble=True,
        has_gyro=True,
        has_touchpad=True,
    )


def _create_switch_profile() -> ControllerProfile:
    """Create default Nintendo Switch Pro Controller profile."""
    return ControllerProfile(
        controller_type=ControllerType.SWITCH_PRO,
        display_name="Switch Pro Controller",
        prompt_style=PromptStyle.NINTENDO,
        button_map={
            0: ControllerButton.B,  # Nintendo B is in A position
            1: ControllerButton.A,  # Nintendo A is in B position
            2: ControllerButton.Y,
            3: ControllerButton.X,
            4: ControllerButton.LEFT_BUMPER,
            5: ControllerButton.RIGHT_BUMPER,
            6: ControllerButton.LEFT_TRIGGER,
            7: ControllerButton.RIGHT_TRIGGER,
            8: ControllerButton.BACK,
            9: ControllerButton.START,
            10: ControllerButton.LEFT_STICK,
            11: ControllerButton.RIGHT_STICK,
            12: ControllerButton.HOME,
            13: ControllerButton.CAPTURE,
        },
        axis_map={
            0: ControllerAxis.LEFT_STICK_X,
            1: ControllerAxis.LEFT_STICK_Y,
            2: ControllerAxis.RIGHT_STICK_X,
            3: ControllerAxis.RIGHT_STICK_Y,
        },
        has_rumble=True,
        has_gyro=True,
    )


def _create_generic_profile() -> ControllerProfile:
    """Create generic controller profile."""
    return ControllerProfile(
        controller_type=ControllerType.GENERIC,
        display_name="Generic Controller",
        prompt_style=PromptStyle.GENERIC,
        button_map={
            0: ControllerButton.A,
            1: ControllerButton.B,
            2: ControllerButton.X,
            3: ControllerButton.Y,
            4: ControllerButton.LEFT_BUMPER,
            5: ControllerButton.RIGHT_BUMPER,
            6: ControllerButton.BACK,
            7: ControllerButton.START,
            8: ControllerButton.LEFT_STICK,
            9: ControllerButton.RIGHT_STICK,
        },
        axis_map={
            0: ControllerAxis.LEFT_STICK_X,
            1: ControllerAxis.LEFT_STICK_Y,
            2: ControllerAxis.RIGHT_STICK_X,
            3: ControllerAxis.RIGHT_STICK_Y,
            4: ControllerAxis.LEFT_TRIGGER,
            5: ControllerAxis.RIGHT_TRIGGER,
        },
        has_rumble=False,
    )


# =============================================================================
# Listener Types
# =============================================================================

ControllerConnectedListener = Callable[[int, ControllerType], None]
ControllerDisconnectedListener = Callable[[int], None]
ButtonListener = Callable[[int, ControllerButton, bool], None]  # id, button, pressed
AxisListener = Callable[[int, ControllerAxis, float], None]  # id, axis, value

_MAX_EVENT_HISTORY = 200


# =============================================================================
# Controller Manager
# =============================================================================


class ControllerManager:
    """
    Central manager for gamepad/controller support.

    Provides:
    - Auto-detection of connected controllers
    - Controller type identification (Xbox, PlayStation, Switch, Generic)
    - Unified button/axis abstraction
    - Configurable deadzone and sensitivity
    - Button prompt generation based on controller type
    - Haptic feedback (rumble) support
    - Hot-plug support for connecting/disconnecting controllers

    Usage:
        manager = ControllerManager()
        manager.initialize()

        # In update loop:
        manager.update(delta_time)
        state = manager.get_controller_state(0)
        if state and state.is_button_just_pressed(ControllerButton.A):
            print("Jump!")

        # Get appropriate button prompt:
        prompt = manager.get_button_prompt(0, ControllerButton.A)  # Returns "A" or "✕"
    """

    def __init__(
        self,
        *,
        enable_rumble: bool = True,
        default_deadzone: float = 0.15,
        default_sensitivity: float = 1.0,
        event_logger: Optional[Callable[[ControllerEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        """
        Initialize the controller manager.

        Args:
            enable_rumble: Whether to enable haptic feedback
            default_deadzone: Default analog stick deadzone
            default_sensitivity: Default analog sensitivity
            event_logger: Optional callback for diagnostic events
            history_size: Maximum events to keep in history
        """
        self._enable_rumble = enable_rumble
        self._default_deadzone = default_deadzone
        self._default_sensitivity = default_sensitivity
        self._event_logger = event_logger

        # Controller tracking
        self._joysticks: Dict[int, pygame.joystick.Joystick] = {}
        self._profiles: Dict[int, ControllerProfile] = {}
        self._states: Dict[int, ControllerState] = {}

        # Listeners
        self._connected_listeners: Dict[str, ControllerConnectedListener] = {}
        self._disconnected_listeners: Dict[str, ControllerDisconnectedListener] = {}
        self._button_listeners: Dict[str, ButtonListener] = {}
        self._axis_listeners: Dict[str, AxisListener] = {}
        self._listener_seq = 0

        # Diagnostic logging
        self._events: Deque[ControllerEvent] = deque(maxlen=history_size)

        # State
        self._is_initialized = False
        self._primary_controller_id: Optional[int] = None

        self._record_event(
            "manager_created",
            {
                "rumble_enabled": enable_rumble,
                "default_deadzone": default_deadzone,
            },
        )

    # =========================================================================
    # Initialization
    # =========================================================================

    def initialize(self) -> int:
        """
        Initialize controller subsystem and detect connected controllers.

        Returns:
            Number of controllers detected
        """
        if self._is_initialized:
            return len(self._joysticks)

        # Initialize pygame joystick subsystem
        if not pygame.joystick.get_init():
            pygame.joystick.init()

        # Detect controllers
        count = pygame.joystick.get_count()
        for i in range(count):
            self._add_controller(i)

        self._is_initialized = True

        self._record_event("manager_initialized", {"controller_count": count})
        return len(self._joysticks)

    def shutdown(self) -> None:
        """Shut down controller subsystem."""
        # Stop all rumble
        for joystick in self._joysticks.values():
            try:
                joystick.stop_rumble()
            except Exception:
                pass

        self._joysticks.clear()
        self._profiles.clear()
        self._states.clear()
        self._is_initialized = False

        self._record_event("manager_shutdown", {})

    def _add_controller(self, device_index: int) -> Optional[int]:
        """Add a controller at the given device index."""
        try:
            joystick = pygame.joystick.Joystick(device_index)
            joystick.init()

            controller_id = joystick.get_instance_id()
            name = joystick.get_name().lower()

            # Detect controller type and assign profile
            controller_type = self._detect_controller_type(name, joystick)
            profile = self._create_profile_for_type(controller_type)

            # Apply default settings to profile
            for axis in ControllerAxis:
                config = profile.get_axis_config(axis)
                config.deadzone = self._default_deadzone
                config.sensitivity = self._default_sensitivity

            self._joysticks[controller_id] = joystick
            self._profiles[controller_id] = profile
            self._states[controller_id] = ControllerState(
                controller_id=controller_id,
                controller_type=controller_type,
                name=joystick.get_name(),
            )

            # Set primary controller if none set
            if self._primary_controller_id is None:
                self._primary_controller_id = controller_id

            # Notify listeners
            for listener in self._connected_listeners.values():
                try:
                    listener(controller_id, controller_type)
                except Exception as e:
                    logger.warning(f"Connected listener error: {e}")

            self._record_event(
                "controller_connected",
                {
                    "controller_id": controller_id,
                    "name": joystick.get_name(),
                    "type": controller_type.name,
                    "buttons": joystick.get_numbuttons(),
                    "axes": joystick.get_numaxes(),
                    "hats": joystick.get_numhats(),
                },
            )

            return controller_id

        except Exception as e:
            logger.error(f"Failed to add controller at index {device_index}: {e}")
            return None

    def _remove_controller(self, controller_id: int) -> None:
        """Remove a controller."""
        if controller_id not in self._joysticks:
            return

        # Stop rumble
        try:
            self._joysticks[controller_id].stop_rumble()
        except Exception:
            pass

        del self._joysticks[controller_id]
        del self._profiles[controller_id]
        del self._states[controller_id]

        # Update primary controller
        if self._primary_controller_id == controller_id:
            self._primary_controller_id = next(iter(self._joysticks.keys()), None)

        # Notify listeners
        for listener in self._disconnected_listeners.values():
            try:
                listener(controller_id)
            except Exception as e:
                logger.warning(f"Disconnected listener error: {e}")

        self._record_event(
            "controller_disconnected",
            {
                "controller_id": controller_id,
            },
        )

    def _detect_controller_type(
        self, name: str, joystick: pygame.joystick.Joystick
    ) -> ControllerType:
        """Detect controller type from name and properties."""
        name = name.lower()

        # Xbox detection
        if "xbox" in name or "xinput" in name:
            if "series" in name:
                return ControllerType.XBOX_SERIES
            elif "one" in name:
                return ControllerType.XBOX_ONE
            elif "360" in name:
                return ControllerType.XBOX_360
            return ControllerType.XBOX_ONE

        # PlayStation detection
        if (
            "playstation" in name
            or "sony" in name
            or "dualshock" in name
            or "dualsense" in name
        ):
            if "dualsense" in name or "ps5" in name:
                return ControllerType.PLAYSTATION_5
            elif "dualshock 4" in name or "ps4" in name:
                return ControllerType.PLAYSTATION_4
            elif "dualshock 3" in name or "ps3" in name:
                return ControllerType.PLAYSTATION_3
            return ControllerType.PLAYSTATION_4

        # Nintendo detection
        if "nintendo" in name or "switch" in name:
            if "pro" in name:
                return ControllerType.SWITCH_PRO
            elif "joy-con (l)" in name or "left" in name:
                return ControllerType.SWITCH_JOYCON_LEFT
            elif "joy-con (r)" in name or "right" in name:
                return ControllerType.SWITCH_JOYCON_RIGHT
            return ControllerType.SWITCH_PRO

        return ControllerType.GENERIC

    def _create_profile_for_type(
        self, controller_type: ControllerType
    ) -> ControllerProfile:
        """Create a controller profile for the given type."""
        if controller_type in (
            ControllerType.XBOX_360,
            ControllerType.XBOX_ONE,
            ControllerType.XBOX_SERIES,
        ):
            return _create_xbox_profile()
        elif controller_type in (
            ControllerType.PLAYSTATION_3,
            ControllerType.PLAYSTATION_4,
            ControllerType.PLAYSTATION_5,
        ):
            return _create_playstation_profile()
        elif controller_type in (
            ControllerType.SWITCH_PRO,
            ControllerType.SWITCH_JOYCON_LEFT,
            ControllerType.SWITCH_JOYCON_RIGHT,
            ControllerType.SWITCH_JOYCON_PAIR,
        ):
            return _create_switch_profile()
        else:
            return _create_generic_profile()

    # =========================================================================
    # Update Loop
    # =========================================================================

    def update(self, delta_time: float) -> None:
        """
        Update controller states. Call once per frame.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        if not self._is_initialized:
            return

        for controller_id in list(self._joysticks.keys()):
            self._update_controller(controller_id, delta_time)

    def _update_controller(self, controller_id: int, delta_time: float) -> None:
        """Update a single controller's state."""
        joystick = self._joysticks.get(controller_id)
        profile = self._profiles.get(controller_id)
        state = self._states.get(controller_id)

        if not all([joystick, profile, state]):
            return

        # Save previous button states
        state.prev_buttons = state.buttons.copy()

        # Update buttons
        for button_idx, button in profile.button_map.items():
            if button_idx < joystick.get_numbuttons():
                pressed = joystick.get_button(button_idx)
                old_pressed = state.buttons.get(button, False)
                state.buttons[button] = pressed

                # Notify on change
                if pressed != old_pressed:
                    for listener in self._button_listeners.values():
                        try:
                            listener(controller_id, button, pressed)
                        except Exception as e:
                            logger.warning(f"Button listener error: {e}")

        # Update axes
        for axis_idx, axis in profile.axis_map.items():
            if axis_idx < joystick.get_numaxes():
                raw_value = joystick.get_axis(axis_idx)
                config = profile.get_axis_config(axis)
                processed_value = self._process_axis(raw_value, config)
                old_value = state.axes.get(axis, 0.0)
                state.axes[axis] = processed_value

                # Notify on significant change
                if abs(processed_value - old_value) > 0.01:
                    for listener in self._axis_listeners.values():
                        try:
                            listener(controller_id, axis, processed_value)
                        except Exception as e:
                            logger.warning(f"Axis listener error: {e}")

        # Update D-Pad from hat
        if joystick.get_numhats() > profile.hat_index:
            hat = joystick.get_hat(profile.hat_index)
            state.dpad = hat

            # Convert hat to button states
            state.buttons[ControllerButton.DPAD_UP] = hat[1] > 0
            state.buttons[ControllerButton.DPAD_DOWN] = hat[1] < 0
            state.buttons[ControllerButton.DPAD_LEFT] = hat[0] < 0
            state.buttons[ControllerButton.DPAD_RIGHT] = hat[0] > 0

        # Update haptics
        self._update_haptics(controller_id, delta_time)

    def _process_axis(self, raw_value: float, config: AxisConfig) -> float:
        """Apply deadzone, sensitivity, and curve to axis value."""
        # Apply inversion
        if config.inverted:
            raw_value = -raw_value

        # Apply deadzone
        abs_value = abs(raw_value)
        if abs_value < config.deadzone:
            return 0.0

        # Apply outer deadzone
        if abs_value > config.outer_deadzone:
            return 1.0 if raw_value > 0 else -1.0

        # Normalize to 0-1 range after deadzone
        normalized = (abs_value - config.deadzone) / (
            config.outer_deadzone - config.deadzone
        )

        # Apply response curve
        if config.curve != 1.0:
            normalized = math.pow(normalized, config.curve)

        # Apply sensitivity
        normalized *= config.sensitivity
        normalized = min(1.0, normalized)

        # Restore sign
        return normalized if raw_value > 0 else -normalized

    # =========================================================================
    # Haptics (Rumble)
    # =========================================================================

    def play_haptic(
        self,
        controller_id: int,
        effect: HapticEffect,
        duration: float = 0.2,
        intensity: float = 1.0,
    ) -> bool:
        """
        Play a haptic effect on a controller.

        Args:
            controller_id: Controller to play effect on
            effect: Type of haptic effect
            duration: Duration in seconds
            intensity: Effect intensity (0.0 - 1.0)

        Returns:
            True if effect was started
        """
        if not self._enable_rumble:
            return False

        joystick = self._joysticks.get(controller_id)
        profile = self._profiles.get(controller_id)
        state = self._states.get(controller_id)

        if not all([joystick, profile, state]) or not profile.has_rumble:
            return False

        # Calculate motor intensities based on effect
        low, high = self._calculate_haptic_motors(effect, intensity)

        try:
            joystick.rumble(low, high, int(duration * 1000))
            state.haptic = HapticState(
                low_frequency=low,
                high_frequency=high,
                duration_remaining=duration,
                effect=effect,
            )
            self._record_event(
                "haptic_started",
                {
                    "controller_id": controller_id,
                    "effect": effect.name,
                    "duration": duration,
                    "intensity": intensity,
                },
            )
            return True
        except Exception as e:
            logger.warning(f"Failed to play haptic: {e}")
            return False

    def stop_haptic(self, controller_id: int) -> None:
        """Stop haptic effect on a controller."""
        joystick = self._joysticks.get(controller_id)
        state = self._states.get(controller_id)

        if joystick:
            try:
                joystick.stop_rumble()
            except Exception:
                pass

        if state:
            state.haptic = HapticState()

    def _calculate_haptic_motors(
        self, effect: HapticEffect, intensity: float
    ) -> Tuple[float, float]:
        """Calculate low and high frequency motor values for an effect."""
        if effect == HapticEffect.NONE:
            return 0.0, 0.0
        elif effect == HapticEffect.LIGHT:
            return 0.0, intensity * 0.3
        elif effect == HapticEffect.MEDIUM:
            return intensity * 0.3, intensity * 0.5
        elif effect == HapticEffect.HEAVY:
            return intensity * 0.8, intensity * 0.4
        elif effect == HapticEffect.PULSE:
            return intensity * 0.5, intensity * 0.5
        elif effect == HapticEffect.DOUBLE_PULSE:
            return intensity * 0.7, intensity * 0.7
        elif effect == HapticEffect.RAMP_UP:
            return intensity * 0.2, intensity * 0.2
        elif effect == HapticEffect.RAMP_DOWN:
            return intensity * 0.8, intensity * 0.8
        return 0.0, 0.0

    def _update_haptics(self, controller_id: int, delta_time: float) -> None:
        """Update haptic state for a controller."""
        state = self._states.get(controller_id)
        if not state or state.haptic.effect == HapticEffect.NONE:
            return

        state.haptic.duration_remaining -= delta_time
        if state.haptic.duration_remaining <= 0:
            self.stop_haptic(controller_id)

    # =========================================================================
    # State Access
    # =========================================================================

    def get_controller_count(self) -> int:
        """Get number of connected controllers."""
        return len(self._joysticks)

    def get_controller_ids(self) -> List[int]:
        """Get list of connected controller IDs."""
        return list(self._joysticks.keys())

    def get_primary_controller_id(self) -> Optional[int]:
        """Get the primary (first connected) controller ID."""
        return self._primary_controller_id

    def set_primary_controller(self, controller_id: int) -> bool:
        """Set the primary controller."""
        if controller_id not in self._joysticks:
            return False
        self._primary_controller_id = controller_id
        self._record_event(
            "primary_controller_set",
            {
                "controller_id": controller_id,
            },
        )
        return True

    def get_controller_state(self, controller_id: int) -> Optional[ControllerState]:
        """Get current state of a controller."""
        return self._states.get(controller_id)

    def get_primary_state(self) -> Optional[ControllerState]:
        """Get state of the primary controller."""
        if self._primary_controller_id is not None:
            return self._states.get(self._primary_controller_id)
        return None

    def get_controller_type(self, controller_id: int) -> Optional[ControllerType]:
        """Get the type of a controller."""
        profile = self._profiles.get(controller_id)
        return profile.controller_type if profile else None

    def get_controller_profile(self, controller_id: int) -> Optional[ControllerProfile]:
        """Get the profile for a controller."""
        return self._profiles.get(controller_id)

    # =========================================================================
    # Button Prompts
    # =========================================================================

    def get_button_prompt(
        self,
        controller_id: int,
        button: ControllerButton,
    ) -> str:
        """
        Get the display text for a button on a specific controller.

        Args:
            controller_id: Controller ID
            button: Button to get prompt for

        Returns:
            Button prompt text appropriate for controller type
        """
        profile = self._profiles.get(controller_id)
        if not profile:
            return BUTTON_PROMPTS[PromptStyle.GENERIC].get(button, "?")

        prompts = BUTTON_PROMPTS.get(
            profile.prompt_style, BUTTON_PROMPTS[PromptStyle.GENERIC]
        )
        return prompts.get(button, "?")

    def get_prompt_style(self, controller_id: int) -> PromptStyle:
        """Get the prompt style for a controller."""
        profile = self._profiles.get(controller_id)
        return profile.prompt_style if profile else PromptStyle.GENERIC

    def get_active_prompt_style(self) -> PromptStyle:
        """Get prompt style for active (primary) controller."""
        if self._primary_controller_id is not None:
            return self.get_prompt_style(self._primary_controller_id)
        return PromptStyle.GENERIC

    # =========================================================================
    # Configuration
    # =========================================================================

    def set_axis_deadzone(
        self,
        controller_id: int,
        axis: ControllerAxis,
        deadzone: float,
    ) -> bool:
        """Set deadzone for an axis on a controller."""
        profile = self._profiles.get(controller_id)
        if not profile:
            return False

        config = profile.get_axis_config(axis)
        config.deadzone = max(0.0, min(0.5, deadzone))
        return True

    def set_axis_sensitivity(
        self,
        controller_id: int,
        axis: ControllerAxis,
        sensitivity: float,
    ) -> bool:
        """Set sensitivity for an axis on a controller."""
        profile = self._profiles.get(controller_id)
        if not profile:
            return False

        config = profile.get_axis_config(axis)
        config.sensitivity = max(0.1, min(3.0, sensitivity))
        return True

    def set_axis_inverted(
        self,
        controller_id: int,
        axis: ControllerAxis,
        inverted: bool,
    ) -> bool:
        """Set inversion for an axis on a controller."""
        profile = self._profiles.get(controller_id)
        if not profile:
            return False

        config = profile.get_axis_config(axis)
        config.inverted = inverted
        return True

    def set_all_deadzones(self, deadzone: float) -> None:
        """Set deadzone for all controllers and axes."""
        self._default_deadzone = deadzone
        for profile in self._profiles.values():
            for axis in ControllerAxis:
                config = profile.get_axis_config(axis)
                config.deadzone = deadzone

    def set_all_sensitivities(self, sensitivity: float) -> None:
        """Set sensitivity for all controllers and axes."""
        self._default_sensitivity = sensitivity
        for profile in self._profiles.values():
            for axis in ControllerAxis:
                config = profile.get_axis_config(axis)
                config.sensitivity = sensitivity

    def set_rumble_enabled(self, enabled: bool) -> None:
        """Enable or disable rumble globally."""
        self._enable_rumble = enabled
        if not enabled:
            for controller_id in self._joysticks.keys():
                self.stop_haptic(controller_id)

    # =========================================================================
    # Event Handling
    # =========================================================================

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame controller events (hot-plug).

        Args:
            event: pygame event

        Returns:
            True if event was handled
        """
        if event.type == pygame.JOYDEVICEADDED:
            self._add_controller(event.device_index)
            return True

        elif event.type == pygame.JOYDEVICEREMOVED:
            self._remove_controller(event.instance_id)
            return True

        return False

    # =========================================================================
    # Listeners
    # =========================================================================

    def add_connected_listener(self, callback: ControllerConnectedListener) -> str:
        """Add listener for controller connections."""
        listener_id = f"connected-{self._listener_seq}"
        self._listener_seq += 1
        self._connected_listeners[listener_id] = callback
        return listener_id

    def add_disconnected_listener(
        self, callback: ControllerDisconnectedListener
    ) -> str:
        """Add listener for controller disconnections."""
        listener_id = f"disconnected-{self._listener_seq}"
        self._listener_seq += 1
        self._disconnected_listeners[listener_id] = callback
        return listener_id

    def add_button_listener(self, callback: ButtonListener) -> str:
        """Add listener for button state changes."""
        listener_id = f"button-{self._listener_seq}"
        self._listener_seq += 1
        self._button_listeners[listener_id] = callback
        return listener_id

    def add_axis_listener(self, callback: AxisListener) -> str:
        """Add listener for axis value changes."""
        listener_id = f"axis-{self._listener_seq}"
        self._listener_seq += 1
        self._axis_listeners[listener_id] = callback
        return listener_id

    def remove_listener(self, listener_id: str) -> bool:
        """Remove any type of listener by ID."""
        for listeners in [
            self._connected_listeners,
            self._disconnected_listeners,
            self._button_listeners,
            self._axis_listeners,
        ]:
            if listener_id in listeners:
                del listeners[listener_id]
                return True
        return False

    # =========================================================================
    # Diagnostic Methods
    # =========================================================================

    def _record_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record a diagnostic event."""
        event = ControllerEvent(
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
        """Get controller statistics."""
        return {
            "is_initialized": self._is_initialized,
            "controller_count": len(self._joysticks),
            "primary_controller_id": self._primary_controller_id,
            "rumble_enabled": self._enable_rumble,
            "default_deadzone": self._default_deadzone,
            "controllers": {
                cid: {
                    "name": self._states[cid].name,
                    "type": self._profiles[cid].controller_type.name,
                    "prompt_style": self._profiles[cid].prompt_style.name,
                }
                for cid in self._joysticks.keys()
            },
        }


# =============================================================================
# Default Instance
# =============================================================================

_default_manager: Optional[ControllerManager] = None


def get_default_controller_manager() -> ControllerManager:
    """Get the default controller manager instance."""
    global _default_manager
    if _default_manager is None:
        _default_manager = ControllerManager()
    return _default_manager


def reset_default_controller_manager() -> None:
    """Reset the default manager instance (for testing)."""
    global _default_manager
    if _default_manager is not None:
        _default_manager.shutdown()
    _default_manager = None


__all__ = [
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
    "PromptStyle",
    "BUTTON_PROMPTS",
    "get_default_controller_manager",
    "reset_default_controller_manager",
]
