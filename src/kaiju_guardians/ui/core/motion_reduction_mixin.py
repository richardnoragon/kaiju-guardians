"""
Motion Reduction Mixin for UI Components.

Provides standardized `prefers-reduced-motion` support for all UI components,
enabling WCAG 2.1 AA compliance for motion accessibility (WCAG 2.3.3).

This mixin integrates with the existing MotionReductionSystem to provide:
- Automatic animation speed adjustment
- Transition duration reduction
- Instant transitions option for MINIMAL motion level
- Event logging for accessibility audits

Usage:
    class MyUIComponent(MotionReductionMixin):
        def __init__(self, ...):
            super().__init__()
            self._init_motion_reduction()

        def _animate_transition(self, target, duration_ms):
            # Get motion-reduced duration
            actual_duration = self._get_reduced_duration(duration_ms)
            if actual_duration == 0:
                # Apply instant transition
                self._apply_instant_state(target)
            else:
                # Animate with reduced duration
                self._animate_over_time(target, actual_duration)
"""

from __future__ import annotations

import logging
import time
from abc import ABC
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from kaiju_guardians.rendering.accessibility.motion_reduction import (
    AnimationBehavior,
    MotionCategory,
    MotionReductionSystem,
    get_default_system,
)
from kaiju_guardians.telemetry.ux.models import MotionReductionLevel

logger = logging.getLogger(__name__)


class TransitionType(Enum):
    """Types of UI transitions that can be motion-reduced."""

    FADE = auto()  # Opacity changes
    SLIDE = auto()  # Position-based movement
    SCALE = auto()  # Size changes
    HOVER = auto()  # Hover state changes
    FOCUS = auto()  # Focus indicator changes
    TAB_SWITCH = auto()  # Tab/panel switching
    MENU_OPEN = auto()  # Menu/dropdown opening
    MENU_CLOSE = auto()  # Menu/dropdown closing
    PAGE_TRANSITION = auto()  # Full page transitions
    ELEMENT_APPEAR = auto()  # Element appearing
    ELEMENT_DISAPPEAR = auto()  # Element disappearing
    TEXT_REVEAL = auto()  # Character-by-character text
    PROGRESS_UPDATE = auto()  # Progress bar updates
    COLOR_CHANGE = auto()  # Color state transitions


@dataclass
class TransitionConfig:
    """Configuration for a single transition type."""

    base_duration_ms: int
    easing: str  # "linear", "ease-in", "ease-out", "ease-in-out"
    anticipation_ms: int = 0  # Pre-animation delay for polish
    follow_through_ms: int = 0  # Post-animation overshoot
    can_skip: bool = True  # If True, can be skipped in minimal mode

    def apply_reduction(self, level: MotionReductionLevel) -> "TransitionConfig":
        """Create a new config with motion reduction applied."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return TransitionConfig(
                base_duration_ms=(
                    0 if self.can_skip else max(50, self.base_duration_ms // 4)
                ),
                easing="linear",
                anticipation_ms=0,
                follow_through_ms=0,
                can_skip=self.can_skip,
            )

        # REDUCED level
        return TransitionConfig(
            base_duration_ms=max(50, int(self.base_duration_ms * 0.5)),
            easing="linear",
            anticipation_ms=0,
            follow_through_ms=0,
            can_skip=self.can_skip,
        )


# Default transition configurations for common UI operations
DEFAULT_TRANSITIONS: Dict[TransitionType, TransitionConfig] = {
    TransitionType.FADE: TransitionConfig(
        base_duration_ms=200,
        easing="ease-out",
    ),
    TransitionType.SLIDE: TransitionConfig(
        base_duration_ms=250,
        easing="ease-out",
        anticipation_ms=25,
    ),
    TransitionType.SCALE: TransitionConfig(
        base_duration_ms=200,
        easing="ease-out",
        follow_through_ms=50,
    ),
    TransitionType.HOVER: TransitionConfig(
        base_duration_ms=150,
        easing="ease-out",
    ),
    TransitionType.FOCUS: TransitionConfig(
        base_duration_ms=100,
        easing="linear",
        can_skip=False,  # Focus indicators should always be visible
    ),
    TransitionType.TAB_SWITCH: TransitionConfig(
        base_duration_ms=300,
        easing="ease-in-out",
    ),
    TransitionType.MENU_OPEN: TransitionConfig(
        base_duration_ms=200,
        easing="ease-out",
        anticipation_ms=25,
    ),
    TransitionType.MENU_CLOSE: TransitionConfig(
        base_duration_ms=150,
        easing="ease-in",
    ),
    TransitionType.PAGE_TRANSITION: TransitionConfig(
        base_duration_ms=350,
        easing="ease-in-out",
    ),
    TransitionType.ELEMENT_APPEAR: TransitionConfig(
        base_duration_ms=200,
        easing="ease-out",
    ),
    TransitionType.ELEMENT_DISAPPEAR: TransitionConfig(
        base_duration_ms=150,
        easing="ease-in",
    ),
    TransitionType.TEXT_REVEAL: TransitionConfig(
        base_duration_ms=30,  # Per character
        easing="linear",
    ),
    TransitionType.PROGRESS_UPDATE: TransitionConfig(
        base_duration_ms=150,
        easing="ease-out",
    ),
    TransitionType.COLOR_CHANGE: TransitionConfig(
        base_duration_ms=200,
        easing="ease-out",
    ),
}


@dataclass
class MotionReductionState:
    """Current state of motion reduction for a component."""

    level: MotionReductionLevel
    transitions_enabled: bool
    scale_factor: float
    behavior: AnimationBehavior
    instant_transitions: bool


class MotionReductionMixin(ABC):
    """
    Mixin providing motion reduction support for UI components.

    Integrates with the global MotionReductionSystem to provide:
    - Automatic detection of motion reduction preference
    - Duration and intensity scaling for animations
    - Instant transition support for MINIMAL level
    - Event logging for accessibility compliance

    Subclasses should:
    1. Call `_init_motion_reduction()` during initialization
    2. Use `_get_reduced_duration()` for all timed animations
    3. Check `_is_motion_reduced()` before starting animations
    4. Call `_cleanup_motion_reduction()` during cleanup
    """

    # Class-level defaults
    _motion_system: Optional[MotionReductionSystem] = None
    _motion_listener_id: Optional[str] = None
    _motion_level: MotionReductionLevel = MotionReductionLevel.OFF
    _motion_transitions: Dict[TransitionType, TransitionConfig] = {}
    _motion_events: List[Dict[str, Any]] = []

    def _init_motion_reduction(
        self,
        *,
        system: Optional[MotionReductionSystem] = None,
        custom_transitions: Optional[Dict[TransitionType, TransitionConfig]] = None,
    ) -> None:
        """
        Initialize motion reduction support.

        Args:
            system: Optional custom MotionReductionSystem (uses default if None)
            custom_transitions: Optional custom transition configs to override defaults
        """
        self._motion_system = system or get_default_system()
        self._motion_level = self._motion_system.get_level()
        self._motion_events = []

        # Set up transitions with any custom overrides
        self._motion_transitions = dict(DEFAULT_TRANSITIONS)
        if custom_transitions:
            self._motion_transitions.update(custom_transitions)

        # Register for level change notifications
        self._motion_listener_id = self._motion_system.add_listener(
            self._on_motion_level_changed
        )

        self._record_motion_event(
            "motion_reduction_initialized",
            {
                "level": self._motion_level.value,
                "component": self.__class__.__name__,
            },
        )

    def _cleanup_motion_reduction(self) -> None:
        """Clean up motion reduction resources."""
        if self._motion_system and self._motion_listener_id:
            self._motion_system.remove_listener(self._motion_listener_id)
            self._motion_listener_id = None

    def _on_motion_level_changed(self, level: MotionReductionLevel) -> None:
        """Handle motion reduction level changes."""
        previous = self._motion_level
        self._motion_level = level

        self._record_motion_event(
            "motion_level_changed",
            {
                "previous": previous.value,
                "current": level.value,
                "component": self.__class__.__name__,
            },
        )

        # Notify subclass of change
        self._handle_motion_level_change(previous, level)

    def _handle_motion_level_change(
        self,
        previous: MotionReductionLevel,
        current: MotionReductionLevel,
    ) -> None:
        """
        Called when motion level changes. Override in subclass for custom handling.

        Args:
            previous: Previous motion reduction level
            current: New motion reduction level
        """
        pass

    def _is_motion_reduced(self) -> bool:
        """Check if motion reduction is currently active."""
        return self._motion_level != MotionReductionLevel.OFF

    def _is_minimal_motion(self) -> bool:
        """Check if minimal motion mode is active (skip most animations)."""
        return self._motion_level == MotionReductionLevel.MINIMAL

    def _get_motion_state(self) -> MotionReductionState:
        """Get current motion reduction state."""
        if not self._motion_system:
            return MotionReductionState(
                level=MotionReductionLevel.OFF,
                transitions_enabled=True,
                scale_factor=1.0,
                behavior=AnimationBehavior.FULL,
                instant_transitions=False,
            )

        return MotionReductionState(
            level=self._motion_level,
            transitions_enabled=self._motion_system.is_category_enabled(
                MotionCategory.UI_TRANSITIONS
            ),
            scale_factor=self._motion_system.get_scale_factor(),
            behavior=self._motion_system.get_animation_behavior(),
            instant_transitions=self._motion_level == MotionReductionLevel.MINIMAL,
        )

    def _get_reduced_duration(
        self,
        base_duration_ms: int,
        transition_type: Optional[TransitionType] = None,
    ) -> int:
        """
        Get motion-reduced duration for an animation.

        Args:
            base_duration_ms: Original duration in milliseconds
            transition_type: Optional type for type-specific reduction

        Returns:
            Reduced duration in milliseconds (may be 0 for instant transition)
        """
        if not self._motion_system:
            return base_duration_ms

        # Use system's transition duration calculator
        return self._motion_system.get_transition_duration(base_duration_ms)

    def _get_transition_config(
        self,
        transition_type: TransitionType,
    ) -> TransitionConfig:
        """
        Get the transition configuration for a specific type.

        The config is automatically adjusted based on current motion level.

        Args:
            transition_type: Type of transition

        Returns:
            TransitionConfig with motion reduction applied
        """
        base_config = self._motion_transitions.get(
            transition_type,
            DEFAULT_TRANSITIONS[TransitionType.FADE],  # Fallback
        )
        return base_config.apply_reduction(self._motion_level)

    def _should_animate(self, transition_type: TransitionType) -> bool:
        """
        Check if an animation should be performed.

        Args:
            transition_type: Type of transition to check

        Returns:
            True if animation should be performed, False for instant transition
        """
        if self._motion_level == MotionReductionLevel.OFF:
            return True

        config = self._get_transition_config(transition_type)
        return config.base_duration_ms > 0

    def _apply_instant_transition(
        self,
        target_state: Any,
        transition_type: TransitionType,
    ) -> None:
        """
        Apply an instant transition (for accessibility).

        Override in subclass to implement specific transition logic.

        Args:
            target_state: The target state to transition to
            transition_type: Type of transition being skipped
        """
        self._record_motion_event(
            "instant_transition_applied",
            {
                "component": self.__class__.__name__,
                "transition_type": transition_type.name,
                "level": self._motion_level.value,
            },
        )

    def _get_animation_speed_multiplier(self) -> float:
        """
        Get speed multiplier for animations.

        Returns:
            Multiplier (>1 = faster, <1 = slower, 0 = instant)
        """
        if not self._motion_system:
            return 1.0

        scale = self._motion_system.get_scale_factor()
        if scale == 0:
            return 0.0
        # Inverse relationship for speed (lower motion scale = faster animations)
        return 1.0 / scale if scale < 1.0 else 1.0

    def _lerp(
        self,
        start: float,
        end: float,
        t: float,
        respect_motion_reduction: bool = True,
    ) -> float:
        """
        Linear interpolation with optional motion reduction.

        Args:
            start: Starting value
            end: Ending value
            t: Progress (0.0 to 1.0)
            respect_motion_reduction: If True, may return end value directly

        Returns:
            Interpolated value
        """
        if respect_motion_reduction and self._is_minimal_motion():
            return end

        return start + (end - start) * t

    def _lerp_color(
        self,
        start: Tuple[int, int, int],
        end: Tuple[int, int, int],
        t: float,
    ) -> Tuple[int, int, int]:
        """
        Interpolate between two RGB colors.

        Args:
            start: Starting RGB color
            end: Ending RGB color
            t: Progress (0.0 to 1.0)

        Returns:
            Interpolated RGB color
        """
        if self._is_minimal_motion():
            return end

        return (
            int(self._lerp(start[0], end[0], t, False)),
            int(self._lerp(start[1], end[1], t, False)),
            int(self._lerp(start[2], end[2], t, False)),
        )

    def _ease_out(self, t: float) -> float:
        """Ease-out timing function."""
        if self._is_motion_reduced():
            return t  # Linear for reduced motion
        return 1 - (1 - t) ** 2

    def _ease_in(self, t: float) -> float:
        """Ease-in timing function."""
        if self._is_motion_reduced():
            return t  # Linear for reduced motion
        return t**2

    def _ease_in_out(self, t: float) -> float:
        """Ease-in-out timing function."""
        if self._is_motion_reduced():
            return t  # Linear for reduced motion
        return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2

    def _record_motion_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record a motion-related event for diagnostics."""
        event = {
            "name": name,
            "timestamp": time.time(),
            "details": details,
        }
        self._motion_events.append(event)
        logger.debug("Motion event: %s - %s", name, details)

    def _get_motion_events(self) -> List[Dict[str, Any]]:
        """Get recorded motion events."""
        return list(self._motion_events)

    def _clear_motion_events(self) -> None:
        """Clear recorded motion events."""
        self._motion_events.clear()


class AnimatedPropertyMixin(MotionReductionMixin):
    """
    Extended mixin for components with animated properties.

    Provides automatic property animation with motion reduction support.
    """

    def __init__(self) -> None:
        super().__init__()
        self._animated_properties: Dict[str, _AnimatedProperty] = {}

    def _init_animated_properties(self) -> None:
        """Initialize animated property tracking."""
        self._animated_properties = {}

    def _animate_property(
        self,
        property_name: str,
        target_value: float,
        duration_ms: int,
        transition_type: TransitionType = TransitionType.FADE,
        on_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        """
        Start animating a property to a target value.

        Args:
            property_name: Name of the property to animate
            target_value: Target value to animate to
            duration_ms: Animation duration in milliseconds
            transition_type: Type of transition for motion reduction
            on_complete: Optional callback when animation completes
        """
        actual_duration = self._get_reduced_duration(duration_ms, transition_type)

        current_value = self._animated_properties.get(property_name)
        start_value = current_value.current if current_value else target_value

        if actual_duration == 0:
            # Instant transition
            self._animated_properties[property_name] = _AnimatedProperty(
                start=target_value,
                target=target_value,
                current=target_value,
                duration_ms=0,
                elapsed_ms=0,
                on_complete=None,
            )
            if on_complete:
                on_complete()
            return

        self._animated_properties[property_name] = _AnimatedProperty(
            start=start_value,
            target=target_value,
            current=start_value,
            duration_ms=actual_duration,
            elapsed_ms=0,
            on_complete=on_complete,
        )

    def _update_animated_properties(self, delta_ms: float) -> None:
        """
        Update all animated properties.

        Call this from your component's update method.

        Args:
            delta_ms: Time elapsed since last update in milliseconds
        """
        completed = []

        for name, prop in self._animated_properties.items():
            if prop.duration_ms == 0:
                continue

            prop.elapsed_ms += delta_ms
            progress = min(1.0, prop.elapsed_ms / prop.duration_ms)

            # Apply easing (already simplified by motion reduction)
            eased_progress = self._ease_out(progress)
            prop.current = self._lerp(prop.start, prop.target, eased_progress, False)

            if progress >= 1.0:
                prop.current = prop.target
                completed.append(name)

        # Invoke completion callbacks
        for name in completed:
            prop = self._animated_properties[name]
            if prop.on_complete:
                prop.on_complete()

    def _get_animated_value(self, property_name: str, default: float = 0.0) -> float:
        """Get the current value of an animated property."""
        prop = self._animated_properties.get(property_name)
        return prop.current if prop else default

    def _is_property_animating(self, property_name: str) -> bool:
        """Check if a property is currently animating."""
        prop = self._animated_properties.get(property_name)
        if not prop:
            return False
        return prop.elapsed_ms < prop.duration_ms


@dataclass
class _AnimatedProperty:
    """Internal class for tracking animated property state."""

    start: float
    target: float
    current: float
    duration_ms: int
    elapsed_ms: float
    on_complete: Optional[Callable[[], None]] = None


__all__ = [
    "MotionReductionMixin",
    "AnimatedPropertyMixin",
    "TransitionType",
    "TransitionConfig",
    "MotionReductionState",
    "DEFAULT_TRANSITIONS",
]
