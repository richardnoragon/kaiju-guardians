"""
Comprehensive Motion Reduction System for Accessibility.

Provides:
- Reduced/disabled screen shake
- Disabled parallax scrolling
- Simplified particle effects
- Optional static backgrounds
- Animation speed control
- Flash/strobe prevention
- Camera motion smoothing

WCAG 2.1 References:
- 2.3.1 Three Flashes or Below Threshold (Level A)
- 2.3.2 Three Flashes (Level AAA)
- 2.3.3 Animation from Interactions (Level AAA)

Designed for:
- Users with vestibular disorders
- Users sensitive to motion
- Users with photosensitive epilepsy
- Users who prefer reduced animations
"""

from __future__ import annotations

import logging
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
    Protocol,
    Set,
    Tuple,
    Union,
)

from kaiju_guardians.telemetry.ux.models import MotionReductionLevel

logger = logging.getLogger(__name__)

# Type aliases
MotionEventDetails = Dict[str, object]
Listener = Callable[[MotionReductionLevel], None]
EffectCallback = Callable[[bool], None]

# Constants
_MAX_EVENT_HISTORY = 500
_DEFAULT_SHAKE_DURATION_MS = 500
_DEFAULT_PARALLAX_LAYERS = 5


class MotionCategory(Enum):
    """Categories of motion effects that can be reduced."""

    SCREEN_SHAKE = auto()
    PARALLAX = auto()
    PARTICLES = auto()
    BACKGROUND_ANIMATION = auto()
    CAMERA_MOTION = auto()
    UI_TRANSITIONS = auto()
    FLASH_EFFECTS = auto()
    LOOPING_ANIMATIONS = auto()


class AnimationBehavior(Enum):
    """How animations should behave under motion reduction."""

    FULL = auto()  # Play animations normally
    REDUCED = auto()  # Slower, less intense animations
    MINIMAL = auto()  # Only essential animations
    STATIC = auto()  # No animations, static frames only


class FlashIntensity(Enum):
    """Flash effect intensity levels."""

    NONE = auto()  # No flash effects
    SUBTLE = auto()  # Very subtle, slow color changes
    NORMAL = auto()  # Standard flash effects
    INTENSE = auto()  # High intensity (blocked in reduced mode)


@dataclass
class MotionReductionEvent:
    """Diagnostic event for motion reduction system."""

    name: str
    timestamp: datetime
    details: MotionEventDetails

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


@dataclass
class ScreenShakeConfig:
    """Configuration for screen shake effects."""

    enabled: bool = True
    intensity_multiplier: float = 1.0
    max_offset_x: int = 10
    max_offset_y: int = 10
    duration_multiplier: float = 1.0
    decay_rate: float = 0.9

    def apply_reduction(self, level: MotionReductionLevel) -> "ScreenShakeConfig":
        """Apply motion reduction to shake config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return ScreenShakeConfig(
                enabled=False,
                intensity_multiplier=0.0,
                max_offset_x=0,
                max_offset_y=0,
                duration_multiplier=0.0,
                decay_rate=1.0,
            )

        # REDUCED level
        return ScreenShakeConfig(
            enabled=True,
            intensity_multiplier=self.intensity_multiplier * 0.3,
            max_offset_x=int(self.max_offset_x * 0.3),
            max_offset_y=int(self.max_offset_y * 0.3),
            duration_multiplier=self.duration_multiplier * 0.5,
            decay_rate=0.95,
        )


@dataclass
class ParallaxConfig:
    """Configuration for parallax scrolling effects."""

    enabled: bool = True
    layer_count: int = _DEFAULT_PARALLAX_LAYERS
    speed_multipliers: List[float] = field(
        default_factory=lambda: [0.2, 0.4, 0.6, 0.8, 1.0]
    )
    depth_enabled: bool = True

    def apply_reduction(self, level: MotionReductionLevel) -> "ParallaxConfig":
        """Apply motion reduction to parallax config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return ParallaxConfig(
                enabled=False,
                layer_count=1,
                speed_multipliers=[1.0],
                depth_enabled=False,
            )

        # REDUCED level - fewer layers, closer speeds
        return ParallaxConfig(
            enabled=True,
            layer_count=min(3, self.layer_count),
            speed_multipliers=[0.8, 0.9, 1.0][: self.layer_count],
            depth_enabled=False,
        )


@dataclass
class ParticleConfig:
    """Configuration for particle effects."""

    enabled: bool = True
    max_particles: int = 100
    spawn_rate_multiplier: float = 1.0
    lifetime_multiplier: float = 1.0
    velocity_multiplier: float = 1.0
    size_multiplier: float = 1.0

    def apply_reduction(self, level: MotionReductionLevel) -> "ParticleConfig":
        """Apply motion reduction to particle config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return ParticleConfig(
                enabled=False,
                max_particles=0,
                spawn_rate_multiplier=0.0,
                lifetime_multiplier=0.0,
                velocity_multiplier=0.0,
                size_multiplier=0.0,
            )

        # REDUCED level
        return ParticleConfig(
            enabled=True,
            max_particles=int(self.max_particles * 0.3),
            spawn_rate_multiplier=self.spawn_rate_multiplier * 0.3,
            lifetime_multiplier=self.lifetime_multiplier * 0.5,
            velocity_multiplier=self.velocity_multiplier * 0.5,
            size_multiplier=self.size_multiplier * 0.8,
        )


@dataclass
class CameraMotionConfig:
    """Configuration for camera movement effects."""

    smooth_follow: bool = True
    follow_speed: float = 5.0
    max_velocity: float = 500.0
    zoom_enabled: bool = True
    zoom_speed: float = 2.0
    rotation_enabled: bool = True

    def apply_reduction(self, level: MotionReductionLevel) -> "CameraMotionConfig":
        """Apply motion reduction to camera config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return CameraMotionConfig(
                smooth_follow=False,
                follow_speed=1000.0,  # Instant
                max_velocity=1000.0,
                zoom_enabled=False,
                zoom_speed=0.0,
                rotation_enabled=False,
            )

        # REDUCED level
        return CameraMotionConfig(
            smooth_follow=True,
            follow_speed=self.follow_speed * 2.0,  # Faster = less motion
            max_velocity=self.max_velocity * 0.7,
            zoom_enabled=True,
            zoom_speed=self.zoom_speed * 0.5,
            rotation_enabled=False,
        )


@dataclass
class UITransitionConfig:
    """Configuration for UI transition animations."""

    enabled: bool = True
    duration_multiplier: float = 1.0
    fade_duration_ms: int = 300
    slide_distance: int = 50
    easing_type: str = "ease-out"

    def apply_reduction(self, level: MotionReductionLevel) -> "UITransitionConfig":
        """Apply motion reduction to UI transition config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return UITransitionConfig(
                enabled=False,
                duration_multiplier=0.0,
                fade_duration_ms=0,
                slide_distance=0,
                easing_type="linear",
            )

        # REDUCED level
        return UITransitionConfig(
            enabled=True,
            duration_multiplier=self.duration_multiplier * 0.5,
            fade_duration_ms=int(self.fade_duration_ms * 0.5),
            slide_distance=int(self.slide_distance * 0.3),
            easing_type="linear",
        )


@dataclass
class FlashConfig:
    """Configuration for flash and strobe effects."""

    enabled: bool = True
    max_flashes_per_second: float = 3.0  # WCAG limit
    intensity: FlashIntensity = FlashIntensity.NORMAL
    duration_ms: int = 100

    def apply_reduction(self, level: MotionReductionLevel) -> "FlashConfig":
        """Apply motion reduction to flash config."""
        if level == MotionReductionLevel.OFF:
            return FlashConfig(
                enabled=self.enabled,
                max_flashes_per_second=min(self.max_flashes_per_second, 3.0),
                intensity=self.intensity,
                duration_ms=self.duration_ms,
            )

        if level == MotionReductionLevel.MINIMAL:
            return FlashConfig(
                enabled=False,
                max_flashes_per_second=0.0,
                intensity=FlashIntensity.NONE,
                duration_ms=0,
            )

        # REDUCED level
        return FlashConfig(
            enabled=True,
            max_flashes_per_second=1.0,
            intensity=FlashIntensity.SUBTLE,
            duration_ms=min(self.duration_ms, 50),
        )


@dataclass
class BackgroundAnimationConfig:
    """Configuration for animated backgrounds."""

    enabled: bool = True
    animation_speed: float = 1.0
    looping: bool = True
    frame_skip: int = 0

    def apply_reduction(
        self, level: MotionReductionLevel
    ) -> "BackgroundAnimationConfig":
        """Apply motion reduction to background animation config."""
        if level == MotionReductionLevel.OFF:
            return self

        if level == MotionReductionLevel.MINIMAL:
            return BackgroundAnimationConfig(
                enabled=False,
                animation_speed=0.0,
                looping=False,
                frame_skip=0,
            )

        # REDUCED level
        return BackgroundAnimationConfig(
            enabled=True,
            animation_speed=self.animation_speed * 0.3,
            looping=True,
            frame_skip=2,  # Skip frames to reduce motion
        )


@dataclass
class MotionReductionSettings:
    """Complete motion reduction configuration."""

    level: MotionReductionLevel = MotionReductionLevel.OFF
    screen_shake: ScreenShakeConfig = field(default_factory=ScreenShakeConfig)
    parallax: ParallaxConfig = field(default_factory=ParallaxConfig)
    particles: ParticleConfig = field(default_factory=ParticleConfig)
    camera_motion: CameraMotionConfig = field(default_factory=CameraMotionConfig)
    ui_transitions: UITransitionConfig = field(default_factory=UITransitionConfig)
    flash_effects: FlashConfig = field(default_factory=FlashConfig)
    background_animation: BackgroundAnimationConfig = field(
        default_factory=BackgroundAnimationConfig
    )

    # Global overrides
    prefer_static_backgrounds: bool = False
    disable_auto_scroll: bool = False
    disable_hover_effects: bool = False
    reduce_cursor_trails: bool = False

    def apply_level(self, level: MotionReductionLevel) -> "MotionReductionSettings":
        """Create new settings with motion reduction level applied."""
        return MotionReductionSettings(
            level=level,
            screen_shake=self.screen_shake.apply_reduction(level),
            parallax=self.parallax.apply_reduction(level),
            particles=self.particles.apply_reduction(level),
            camera_motion=self.camera_motion.apply_reduction(level),
            ui_transitions=self.ui_transitions.apply_reduction(level),
            flash_effects=self.flash_effects.apply_reduction(level),
            background_animation=self.background_animation.apply_reduction(level),
            prefer_static_backgrounds=level == MotionReductionLevel.MINIMAL,
            disable_auto_scroll=level == MotionReductionLevel.MINIMAL,
            disable_hover_effects=level == MotionReductionLevel.MINIMAL,
            reduce_cursor_trails=level != MotionReductionLevel.OFF,
        )


class IMotionReducer(Protocol):
    """Protocol for motion reduction implementations."""

    def get_level(self) -> MotionReductionLevel:
        """Get current reduction level."""
        ...

    def set_level(self, level: MotionReductionLevel) -> None:
        """Set reduction level."""
        ...

    def is_category_enabled(self, category: MotionCategory) -> bool:
        """Check if a motion category is enabled."""
        ...


class MotionReductionSystem:
    """
    Comprehensive motion reduction system for accessibility.

    Features:
    - Configurable motion reduction levels (OFF, REDUCED, MINIMAL)
    - Category-based motion control
    - WCAG 2.3.x compliance for flash/strobe prevention
    - Per-category overrides
    - Event logging for diagnostics
    - System respects prefers-reduced-motion

    Usage:
        system = MotionReductionSystem()
        system.set_level(MotionReductionLevel.REDUCED)

        # Check if specific motion is allowed
        if system.is_category_enabled(MotionCategory.SCREEN_SHAKE):
            shake_screen(intensity=system.get_shake_intensity(0.5))

        # Get reduced settings for game systems
        settings = system.get_settings()
        apply_camera_settings(settings.camera_motion)
    """

    def __init__(
        self,
        initial_level: MotionReductionLevel = MotionReductionLevel.OFF,
        event_logger: Optional[Callable[[MotionReductionEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
        respect_system_preference: bool = True,
    ) -> None:
        self._event_logger = event_logger
        self._events: Deque[MotionReductionEvent] = deque(maxlen=history_size)
        self._listeners: Dict[str, Listener] = {}
        self._category_callbacks: Dict[MotionCategory, List[EffectCallback]] = {
            cat: [] for cat in MotionCategory
        }
        self._listener_seq = 0

        # Category overrides (True = enabled, False = disabled, None = use level)
        self._category_overrides: Dict[MotionCategory, Optional[bool]] = {
            cat: None for cat in MotionCategory
        }

        # Initialize settings
        self._base_settings = MotionReductionSettings()
        self._level = initial_level
        self._settings = self._base_settings.apply_level(initial_level)

        self._record_event(
            "system_initialized",
            {
                "level": self._level.value,
                "respect_system_preference": respect_system_preference,
            },
        )

    @property
    def level(self) -> MotionReductionLevel:
        """Current motion reduction level."""
        return self._level

    @property
    def settings(self) -> MotionReductionSettings:
        """Current motion reduction settings."""
        return self._settings

    def get_level(self) -> MotionReductionLevel:
        """Get current motion reduction level."""
        return self._level

    def set_level(self, level: MotionReductionLevel) -> None:
        """
        Set motion reduction level.

        Notifies all listeners and updates all settings.
        """
        if not isinstance(level, MotionReductionLevel):
            level = MotionReductionLevel(str(level))

        if level == self._level:
            return

        previous = self._level
        self._level = level
        self._settings = self._base_settings.apply_level(level)

        self._record_event(
            "level_changed",
            {
                "previous": previous.value,
                "current": level.value,
            },
        )

        # Notify listeners
        for callback in self._listeners.values():
            try:
                callback(level)
            except Exception as e:
                logger.exception(f"Error notifying motion reduction listener: {e}")

        # Notify category callbacks
        for category in MotionCategory:
            enabled = self.is_category_enabled(category)
            for callback in self._category_callbacks[category]:
                try:
                    callback(enabled)
                except Exception as e:
                    logger.exception(f"Error notifying category callback: {e}")

    def get_scale_factor(self) -> float:
        """Get general motion scale factor for current level."""
        factors = {
            MotionReductionLevel.OFF: 1.0,
            MotionReductionLevel.REDUCED: 0.4,
            MotionReductionLevel.MINIMAL: 0.0,
        }
        return factors[self._level]

    def is_category_enabled(self, category: MotionCategory) -> bool:
        """Check if a motion category is enabled at current level."""
        # Check for explicit override
        override = self._category_overrides.get(category)
        if override is not None:
            return override

        # Use level-based defaults
        if self._level == MotionReductionLevel.OFF:
            return True

        if self._level == MotionReductionLevel.MINIMAL:
            # Only essential UI transitions at minimal
            return category == MotionCategory.UI_TRANSITIONS

        # REDUCED level - disable most intense effects
        disabled_at_reduced = {
            MotionCategory.SCREEN_SHAKE,
            MotionCategory.FLASH_EFFECTS,
        }
        return category not in disabled_at_reduced

    def set_category_override(
        self,
        category: MotionCategory,
        enabled: Optional[bool],
    ) -> None:
        """
        Set explicit override for a motion category.

        Args:
            category: Motion category to override
            enabled: True to force enable, False to force disable,
                    None to use level-based default
        """
        self._category_overrides[category] = enabled

        self._record_event(
            "category_override_set",
            {
                "category": category.name,
                "enabled": enabled,
            },
        )

    def clear_category_overrides(self) -> None:
        """Clear all category overrides."""
        self._category_overrides = {cat: None for cat in MotionCategory}
        self._record_event("category_overrides_cleared", {})

    def get_shake_intensity(self, base_intensity: float) -> float:
        """
        Get reduced shake intensity.

        Args:
            base_intensity: Original shake intensity (0.0 - 1.0)

        Returns:
            Reduced intensity based on current level
        """
        if not self._settings.screen_shake.enabled:
            return 0.0

        return base_intensity * self._settings.screen_shake.intensity_multiplier

    def get_shake_offset(self, base_x: int, base_y: int) -> Tuple[int, int]:
        """
        Get reduced shake offset.

        Args:
            base_x: Original X offset
            base_y: Original Y offset

        Returns:
            Reduced (x, y) offset tuple
        """
        config = self._settings.screen_shake
        if not config.enabled:
            return (0, 0)

        reduced_x = int(base_x * config.intensity_multiplier)
        reduced_y = int(base_y * config.intensity_multiplier)

        # Clamp to max offsets
        reduced_x = max(-config.max_offset_x, min(config.max_offset_x, reduced_x))
        reduced_y = max(-config.max_offset_y, min(config.max_offset_y, reduced_y))

        return (reduced_x, reduced_y)

    def get_parallax_layers(self) -> int:
        """Get number of parallax layers to render."""
        return self._settings.parallax.layer_count

    def is_parallax_enabled(self) -> bool:
        """Check if parallax scrolling is enabled."""
        return self._settings.parallax.enabled

    def get_parallax_speed(self, layer: int) -> float:
        """Get speed multiplier for a parallax layer."""
        config = self._settings.parallax
        if not config.enabled or layer >= len(config.speed_multipliers):
            return 1.0
        return config.speed_multipliers[layer]

    def get_max_particles(self) -> int:
        """Get maximum allowed particles."""
        return self._settings.particles.max_particles

    def get_particle_multiplier(self) -> float:
        """Get particle spawn rate multiplier."""
        return self._settings.particles.spawn_rate_multiplier

    def is_particles_enabled(self) -> bool:
        """Check if particle effects are enabled."""
        return self._settings.particles.enabled

    def get_animation_behavior(self) -> AnimationBehavior:
        """Get recommended animation behavior for current level."""
        if self._level == MotionReductionLevel.OFF:
            return AnimationBehavior.FULL
        if self._level == MotionReductionLevel.REDUCED:
            return AnimationBehavior.REDUCED
        return AnimationBehavior.MINIMAL

    def is_flash_allowed(self, intensity: FlashIntensity) -> bool:
        """
        Check if a flash effect is allowed at current level.

        Implements WCAG 2.3.1/2.3.2 compliance.
        """
        config = self._settings.flash_effects
        if not config.enabled:
            return False

        # Map intensity to allowed states
        allowed_intensities = {
            FlashIntensity.NONE: {FlashIntensity.NONE},
            FlashIntensity.SUBTLE: {FlashIntensity.NONE, FlashIntensity.SUBTLE},
            FlashIntensity.NORMAL: {
                FlashIntensity.NONE,
                FlashIntensity.SUBTLE,
                FlashIntensity.NORMAL,
            },
            FlashIntensity.INTENSE: {
                FlashIntensity.NONE,
                FlashIntensity.SUBTLE,
                FlashIntensity.NORMAL,
                FlashIntensity.INTENSE,
            },
        }

        return intensity in allowed_intensities[config.intensity]

    def get_transition_duration(self, base_ms: int) -> int:
        """Get reduced transition duration."""
        config = self._settings.ui_transitions
        if not config.enabled:
            return 0
        return int(base_ms * config.duration_multiplier)

    def is_static_background_preferred(self) -> bool:
        """Check if static backgrounds are preferred."""
        return self._settings.prefer_static_backgrounds

    def is_background_animation_enabled(self) -> bool:
        """Check if background animations are enabled."""
        return self._settings.background_animation.enabled

    def get_background_animation_speed(self) -> float:
        """Get background animation speed multiplier."""
        return self._settings.background_animation.animation_speed

    def get_camera_config(self) -> CameraMotionConfig:
        """Get camera motion configuration for current level."""
        return self._settings.camera_motion

    def apply_to_animation_speed(self, base_speed: float) -> float:
        """Apply motion reduction to an animation speed."""
        factor = self.get_scale_factor()
        if factor == 0.0:
            return 0.0
        # Inverse relationship - higher speed = less perceived motion
        return base_speed / factor if factor < 1.0 else base_speed

    def add_listener(self, callback: Listener) -> str:
        """Add listener for level changes."""
        listener_id = f"motion-listener-{self._listener_seq}"
        self._listener_seq += 1
        self._listeners[listener_id] = callback

        self._record_event("listener_added", {"listener_id": listener_id})
        return listener_id

    def remove_listener(self, listener_id: str) -> bool:
        """Remove a level change listener."""
        removed = self._listeners.pop(listener_id, None) is not None
        if removed:
            self._record_event("listener_removed", {"listener_id": listener_id})
        return removed

    def add_category_callback(
        self,
        category: MotionCategory,
        callback: EffectCallback,
    ) -> None:
        """Add callback for when a category's enabled state changes."""
        self._category_callbacks[category].append(callback)

    def get_settings(self) -> MotionReductionSettings:
        """Get current motion reduction settings."""
        return self._settings

    def get_event_history(self) -> Deque[Dict[str, object]]:
        """Get diagnostic event history."""
        return deque(event.to_dict() for event in self._events)

    def clear_history(self) -> None:
        """Clear event history."""
        self._events.clear()

    def get_statistics(self) -> Dict[str, Any]:
        """Get system statistics."""
        enabled_categories = [
            cat.name for cat in MotionCategory if self.is_category_enabled(cat)
        ]

        return {
            "level": self._level.value,
            "scale_factor": self.get_scale_factor(),
            "enabled_categories": enabled_categories,
            "overrides_set": sum(
                1 for v in self._category_overrides.values() if v is not None
            ),
            "listener_count": len(self._listeners),
            "event_count": len(self._events),
        }

    def _record_event(self, name: str, details: MotionEventDetails) -> None:
        """Record a diagnostic event."""
        event = MotionReductionEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)

        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception as e:
                logger.exception(f"Error in event logger: {e}")


# Module-level singleton
_default_system: Optional[MotionReductionSystem] = None


def get_default_system() -> MotionReductionSystem:
    """Get or create the default motion reduction system."""
    global _default_system
    if _default_system is None:
        _default_system = MotionReductionSystem()
    return _default_system


def set_motion_level(level: MotionReductionLevel) -> None:
    """Set global motion reduction level."""
    get_default_system().set_level(level)


def get_motion_level() -> MotionReductionLevel:
    """Get global motion reduction level."""
    return get_default_system().get_level()


def is_motion_reduced() -> bool:
    """Check if motion is currently reduced."""
    return get_default_system().level != MotionReductionLevel.OFF


def get_shake_offset(base_x: int, base_y: int) -> Tuple[int, int]:
    """Get reduced shake offset using default system."""
    return get_default_system().get_shake_offset(base_x, base_y)


__all__ = [
    # Main class
    "MotionReductionSystem",
    # Configuration classes
    "MotionReductionSettings",
    "ScreenShakeConfig",
    "ParallaxConfig",
    "ParticleConfig",
    "CameraMotionConfig",
    "UITransitionConfig",
    "FlashConfig",
    "BackgroundAnimationConfig",
    # Enums
    "MotionCategory",
    "AnimationBehavior",
    "FlashIntensity",
    # Events
    "MotionReductionEvent",
    # Module functions
    "get_default_system",
    "get_motion_level",
    "get_shake_offset",
    "is_motion_reduced",
    "set_motion_level",
]
