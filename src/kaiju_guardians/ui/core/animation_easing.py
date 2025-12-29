"""
Animation Easing Constants and Utilities.

Provides standardized animation timing, easing functions, and best practices
for consistent animation polish across all UI components.

Design System v2.0 Animation Standards:
- All animations should use easing (not linear) for organic feel
- Anticipation (25-50ms) before major movements for polish
- Follow-through (50-100ms) for bouncy/energetic effects
- Motion reduction support via MotionReductionMixin

Animation Timing Guidelines:
- Micro-interactions: 100-150ms (hover, focus)
- Standard transitions: 200-300ms (tab switch, panel show/hide)
- Page transitions: 300-400ms (full screen changes)
- Emphasized actions: Include anticipation + follow-through

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 23, 2025
VIS-007: Animation Easing Standardization
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, Final, Optional

# -----------------------------------------------------------------------------
# Easing Functions
# -----------------------------------------------------------------------------


class EasingType(Enum):
    """Supported easing function types."""

    LINEAR = auto()
    EASE_IN = auto()
    EASE_OUT = auto()
    EASE_IN_OUT = auto()
    EASE_OUT_BACK = auto()  # Slight overshoot
    EASE_OUT_ELASTIC = auto()  # Springy bounce
    EASE_OUT_BOUNCE = auto()  # Ball bounce


def linear(t: float) -> float:
    """Linear interpolation (no easing)."""
    return t


def ease_in(t: float) -> float:
    """Ease-in (slow start, accelerate)."""
    return t * t


def ease_out(t: float) -> float:
    """Ease-out (fast start, decelerate)."""
    return 1.0 - (1.0 - t) ** 2


def ease_in_out(t: float) -> float:
    """Ease-in-out (slow start and end)."""
    if t < 0.5:
        return 2.0 * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Ease-out with slight overshoot (for bouncy feel)."""
    c1 = overshoot
    c3 = c1 + 1.0
    return 1.0 + c3 * pow(t - 1.0, 3) + c1 * pow(t - 1.0, 2)


def ease_out_elastic(t: float) -> float:
    """Elastic ease-out (springy oscillation)."""
    if t == 0 or t == 1:
        return t
    c4 = (2.0 * math.pi) / 3.0
    return pow(2.0, -10.0 * t) * math.sin((t * 10.0 - 0.75) * c4) + 1.0


def ease_out_bounce(t: float) -> float:
    """Bounce ease-out (ball bounce effect)."""
    n1 = 7.5625
    d1 = 2.75

    if t < 1.0 / d1:
        return n1 * t * t
    elif t < 2.0 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    elif t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    else:
        t -= 2.625 / d1
        return n1 * t * t + 0.984375


# Easing function lookup
EASING_FUNCTIONS: dict[EasingType, Callable[[float], float]] = {
    EasingType.LINEAR: linear,
    EasingType.EASE_IN: ease_in,
    EasingType.EASE_OUT: ease_out,
    EasingType.EASE_IN_OUT: ease_in_out,
    EasingType.EASE_OUT_BACK: ease_out_back,
    EasingType.EASE_OUT_ELASTIC: ease_out_elastic,
    EasingType.EASE_OUT_BOUNCE: ease_out_bounce,
}


def get_easing_function(easing_type: EasingType) -> Callable[[float], float]:
    """Get the easing function for a given type."""
    return EASING_FUNCTIONS.get(easing_type, linear)


def apply_easing(t: float, easing_type: EasingType) -> float:
    """Apply easing to a progress value (0.0 to 1.0)."""
    t = max(0.0, min(1.0, t))
    return get_easing_function(easing_type)(t)


# -----------------------------------------------------------------------------
# Standard Animation Durations (milliseconds)
# -----------------------------------------------------------------------------


class AnimationDuration:
    """
    Standardized animation durations in milliseconds.

    Design System v2.0 Animation Timing:
    - INSTANT: 0ms - For accessibility instant mode
    - MICRO: 100ms - Micro-interactions (hover state)
    - FAST: 150ms - Quick feedback (button press, focus)
    - STANDARD: 200ms - Normal transitions (fade, tooltip)
    - MEDIUM: 250ms - Panel transitions, slide
    - SLOW: 300ms - Tab switch, view transitions
    - EMPHASIZED: 350ms - Page transitions, important changes
    - DRAMATIC: 500ms - Portrait reveal, major state changes
    """

    INSTANT: Final[int] = 0
    MICRO: Final[int] = 100
    FAST: Final[int] = 150
    STANDARD: Final[int] = 200
    MEDIUM: Final[int] = 250
    SLOW: Final[int] = 300
    EMPHASIZED: Final[int] = 350
    DRAMATIC: Final[int] = 500

    # Specific use cases (mapped to base durations)
    HOVER_TRANSITION: Final[int] = FAST  # 150ms
    FOCUS_TRANSITION: Final[int] = MICRO  # 100ms
    BUTTON_PRESS: Final[int] = MICRO  # 100ms
    TOOLTIP_FADE: Final[int] = STANDARD  # 200ms
    TAB_SWITCH: Final[int] = SLOW  # 300ms
    PANEL_EXPAND: Final[int] = MEDIUM  # 250ms
    MENU_OPEN: Final[int] = STANDARD  # 200ms
    MENU_CLOSE: Final[int] = FAST  # 150ms
    VIEW_TRANSITION: Final[int] = SLOW  # 300ms
    PAGE_TRANSITION: Final[int] = EMPHASIZED  # 350ms
    PORTRAIT_REVEAL: Final[int] = SLOW  # 300ms (was 500ms, reduced)
    TEXT_REVEAL_PER_CHAR: Final[int] = 30  # 30ms per character
    COOLDOWN_LERP: Final[int] = FAST  # 150ms
    HEALTH_LERP: Final[int] = FAST  # 150ms
    PROGRESS_UPDATE: Final[int] = FAST  # 150ms
    COMBO_SCALE: Final[int] = STANDARD  # 200ms
    MINIMAP_ZOOM: Final[int] = STANDARD  # 200ms
    DAMAGE_POP: Final[int] = MEDIUM  # 250ms

    # Anticipation and follow-through
    ANTICIPATION_SMALL: Final[int] = 25
    ANTICIPATION_MEDIUM: Final[int] = 50
    FOLLOW_THROUGH_SMALL: Final[int] = 50
    FOLLOW_THROUGH_MEDIUM: Final[int] = 100


# -----------------------------------------------------------------------------
# Animation Presets
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class AnimationPreset:
    """
    Preset animation configuration.

    Combines duration, easing, and optional anticipation/follow-through
    for consistent animation behavior across components.
    """

    duration_ms: int
    easing: EasingType
    anticipation_ms: int = 0
    follow_through_ms: int = 0
    description: str = ""


class AnimationPresets:
    """
    Standard animation presets for common UI interactions.

    Usage:
        preset = AnimationPresets.HOVER
        duration = preset.duration_ms
        easing_fn = get_easing_function(preset.easing)
    """

    # Micro-interactions
    HOVER: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.HOVER_TRANSITION,
        easing=EasingType.EASE_OUT,
        description="Button/item hover state transition",
    )

    FOCUS: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.FOCUS_TRANSITION,
        easing=EasingType.EASE_OUT,
        description="Focus indicator appearance",
    )

    BUTTON_PRESS: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.BUTTON_PRESS,
        easing=EasingType.EASE_OUT,
        anticipation_ms=AnimationDuration.ANTICIPATION_SMALL,
        description="Button press feedback",
    )

    # Transitions
    TAB_SWITCH: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.TAB_SWITCH,
        easing=EasingType.EASE_IN_OUT,
        description="Tab/panel switching animation",
    )

    PANEL_EXPAND: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.PANEL_EXPAND,
        easing=EasingType.EASE_OUT,
        anticipation_ms=AnimationDuration.ANTICIPATION_MEDIUM,
        description="Panel expand/collapse",
    )

    VIEW_TRANSITION: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.VIEW_TRANSITION,
        easing=EasingType.EASE_IN_OUT,
        description="View/page transition",
    )

    MENU_OPEN: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.MENU_OPEN,
        easing=EasingType.EASE_OUT,
        anticipation_ms=AnimationDuration.ANTICIPATION_SMALL,
        description="Menu/dropdown opening",
    )

    MENU_CLOSE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.MENU_CLOSE,
        easing=EasingType.EASE_IN,
        description="Menu/dropdown closing",
    )

    RESUME_ANTICIPATION: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.FAST,
        easing=EasingType.EASE_OUT,
        anticipation_ms=AnimationDuration.ANTICIPATION_MEDIUM,
        description="Pause menu resume with anticipation",
    )

    # HUD Animations
    COMBO_SCALE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.COMBO_SCALE,
        easing=EasingType.EASE_OUT,
        follow_through_ms=AnimationDuration.FOLLOW_THROUGH_SMALL,
        description="Combo meter scale pop",
    )

    COOLDOWN_UPDATE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.COOLDOWN_LERP,
        easing=EasingType.EASE_OUT,
        description="Smooth ability cooldown update",
    )

    HEALTH_UPDATE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.HEALTH_LERP,
        easing=EasingType.EASE_OUT,
        description="Smooth health bar transition",
    )

    PROGRESS_UPDATE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.PROGRESS_UPDATE,
        easing=EasingType.EASE_OUT,
        description="Progress bar animation",
    )

    MINIMAP_ZOOM: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.MINIMAP_ZOOM,
        easing=EasingType.EASE_OUT,
        description="Minimap zoom level change",
    )

    # Dialogue
    PORTRAIT_REVEAL: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.PORTRAIT_REVEAL,
        easing=EasingType.EASE_OUT,
        description="Character portrait appearance",
    )

    TEXT_REVEAL: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.TEXT_REVEAL_PER_CHAR,
        easing=EasingType.LINEAR,
        description="Per-character text reveal timing",
    )

    # Feedback
    TOOLTIP_FADE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.TOOLTIP_FADE,
        easing=EasingType.EASE_OUT,
        description="Tooltip fade in/out",
    )

    SUBMIT_BOUNCE: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.MICRO,
        easing=EasingType.EASE_OUT_BOUNCE,
        follow_through_ms=AnimationDuration.FOLLOW_THROUGH_MEDIUM,
        description="Form submit success bounce",
    )

    DAMAGE_POP: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.DAMAGE_POP,
        easing=EasingType.EASE_OUT,
        anticipation_ms=AnimationDuration.ANTICIPATION_SMALL,
        description="Damage number pop animation",
    )

    STEP_TRANSITION: Final[AnimationPreset] = AnimationPreset(
        duration_ms=AnimationDuration.SLOW,
        easing=EasingType.EASE_IN_OUT,
        description="Tutorial step transition",
    )


# -----------------------------------------------------------------------------
# Animation Helper Classes
# -----------------------------------------------------------------------------


@dataclass
class AnimationState:
    """
    Tracks the state of an ongoing animation.

    Usage:
        state = AnimationState(preset=AnimationPresets.HOVER)
        state.start(target_value=1.0)

        # In update loop:
        state.update(delta_time)
        current = state.get_value()
    """

    preset: AnimationPreset
    start_value: float = 0.0
    target_value: float = 0.0
    current_value: float = 0.0
    progress: float = 0.0
    is_playing: bool = False
    elapsed_ms: float = 0.0

    def start(
        self,
        target_value: float,
        from_value: Optional[float] = None,
    ) -> None:
        """Start animation toward target value."""
        self.start_value = from_value if from_value is not None else self.current_value
        self.target_value = target_value
        self.progress = 0.0
        self.elapsed_ms = 0.0
        self.is_playing = True

    def update(self, delta_ms: float) -> None:
        """Update animation state."""
        if not self.is_playing:
            return

        self.elapsed_ms += delta_ms
        total_duration = (
            self.preset.anticipation_ms
            + self.preset.duration_ms
            + self.preset.follow_through_ms
        )

        if total_duration <= 0:
            self.progress = 1.0
            self.current_value = self.target_value
            self.is_playing = False
            return

        self.progress = min(1.0, self.elapsed_ms / total_duration)

        # Apply easing
        eased_progress = apply_easing(self.progress, self.preset.easing)

        # Interpolate value
        self.current_value = (
            self.start_value + (self.target_value - self.start_value) * eased_progress
        )

        if self.progress >= 1.0:
            self.is_playing = False
            self.current_value = self.target_value

    def get_value(self) -> float:
        """Get current interpolated value."""
        return self.current_value

    def is_complete(self) -> bool:
        """Check if animation is complete."""
        return not self.is_playing and self.progress >= 1.0


def lerp_with_easing(
    start: float,
    end: float,
    t: float,
    easing: EasingType = EasingType.EASE_OUT,
) -> float:
    """
    Linear interpolation with easing applied.

    Args:
        start: Starting value
        end: Target value
        t: Progress (0.0 to 1.0)
        easing: Easing function to apply

    Returns:
        Interpolated value with easing applied
    """
    eased_t = apply_easing(t, easing)
    return start + (end - start) * eased_t


def lerp_color_with_easing(
    start: tuple[int, int, int],
    end: tuple[int, int, int],
    t: float,
    easing: EasingType = EasingType.EASE_OUT,
) -> tuple[int, int, int]:
    """
    Color interpolation with easing.

    Args:
        start: Starting RGB color
        end: Target RGB color
        t: Progress (0.0 to 1.0)
        easing: Easing function to apply

    Returns:
        Interpolated RGB color tuple
    """
    eased_t = apply_easing(t, easing)
    return (
        int(start[0] + (end[0] - start[0]) * eased_t),
        int(start[1] + (end[1] - start[1]) * eased_t),
        int(start[2] + (end[2] - start[2]) * eased_t),
    )


__all__ = [
    "EasingType",
    "AnimationDuration",
    "AnimationPreset",
    "AnimationPresets",
    "AnimationState",
    "EASING_FUNCTIONS",
    "linear",
    "ease_in",
    "ease_out",
    "ease_in_out",
    "ease_out_back",
    "ease_out_elastic",
    "ease_out_bounce",
    "get_easing_function",
    "apply_easing",
    "lerp_with_easing",
    "lerp_color_with_easing",
]
