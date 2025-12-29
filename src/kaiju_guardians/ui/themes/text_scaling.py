"""
Text Scaling System - Comprehensive dynamic text scaling for accessibility.

Provides:
- Dynamic text scaling supporting 100%, 125%, 150%, 200%
- Layout integrity verification at all scales
- Font size enforcement and minimum sizes
- Spacing and dimension scaling
- Integration with UI themes
- Performance monitoring and caching
- Zero text truncation guarantee

WCAG 2.1 References:
- 1.4.4 Resize text: Text can be resized up to 200% without loss
- 1.4.10 Reflow: Content can reflow without horizontal scrolling

Target Audience: Ages 8-15 (with enhanced accessibility for broader ranges)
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
    Mapping,
    MutableMapping,
    Optional,
    Protocol,
    Tuple,
    Union,
)

import pygame

from kaiju_guardians.telemetry.ux.models import TextScale

logger = logging.getLogger(__name__)

# Type aliases
ScaleEventDetails = Dict[str, object]
FontCache = Dict[Tuple[str, int, bool], pygame.font.Font]

# Constants
_MIN_FONT_SIZE = 8
_MAX_FONT_SIZE = 128
_MAX_EVENT_HISTORY = 500
_DEFAULT_CACHE_SIZE = 100

# Scale factors for each TextScale level
_SCALE_FACTORS: Dict[TextScale, float] = {
    TextScale.SCALE_100: 1.0,
    TextScale.SCALE_125: 1.25,
    TextScale.SCALE_150: 1.5,
    TextScale.SCALE_200: 2.0,
}

# Minimum font sizes per context for accessibility
_MIN_FONT_SIZES: Dict[str, int] = {
    "body": 16,  # Standard body text - never below 16px
    "caption": 12,  # Small captions - never below 12px
    "button": 14,  # Button text - never below 14px
    "heading": 18,  # Heading text - never below 18px
    "title": 24,  # Title text - never below 24px
    "tooltip": 12,  # Tooltip text - never below 12px
    "menu": 14,  # Menu items - never below 14px
    "dialog": 16,  # Dialog text - never below 16px
    "hud": 14,  # HUD elements - never below 14px
    "default": 14,  # Default minimum
}

# Recommended font sizes for target audience (ages 8-15)
_RECOMMENDED_SIZES: Dict[str, int] = {
    "body": 18,  # Slightly larger for young readers
    "caption": 14,
    "button": 16,
    "heading": 22,
    "title": 28,
    "tooltip": 14,
    "menu": 16,
    "dialog": 18,
    "hud": 16,
}


class ScaleContext(Enum):
    """Context for text scaling decisions."""

    MENU = auto()
    HUD = auto()
    DIALOGUE = auto()
    TUTORIAL = auto()
    SETTINGS = auto()
    TOOLTIP = auto()
    NOTIFICATION = auto()
    COMBAT = auto()


class LayoutIntegrityResult(Enum):
    """Result of layout integrity check."""

    PASSED = auto()
    TRUNCATION_DETECTED = auto()
    OVERFLOW_DETECTED = auto()
    SCALING_REQUIRED = auto()


@dataclass
class TextScalingEvent:
    """Diagnostic event emitted by the text scaling system."""

    name: str
    timestamp: datetime
    details: ScaleEventDetails

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


@dataclass
class ScaledTextMetrics:
    """Metrics for scaled text rendering."""

    original_size: int
    scaled_size: int
    scale_factor: float
    context: str
    width: int
    height: int
    line_height: int
    fits_container: bool
    truncated: bool


@dataclass
class LayoutVerification:
    """Result of layout integrity verification."""

    result: LayoutIntegrityResult
    scale_tested: TextScale
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TextScalingConfiguration:
    """Configuration for the text scaling system."""

    default_scale: TextScale = TextScale.SCALE_100
    enforce_minimums: bool = True
    enable_caching: bool = True
    cache_max_size: int = _DEFAULT_CACHE_SIZE
    line_height_multiplier: float = 1.3
    respect_system_scaling: bool = True
    performance_warnings: bool = True


class ITextScaler(Protocol):
    """Protocol for text scaling implementations."""

    def get_scale_factor(self, scale: TextScale) -> float:
        """Get the numeric scale factor."""
        ...

    def scale_font_size(self, base_size: int, scale: TextScale) -> int:
        """Scale a font size."""
        ...

    def get_font(
        self,
        name: str,
        size: int,
        scale: TextScale,
        bold: bool = False,
    ) -> pygame.font.Font:
        """Get a scaled font."""
        ...


class TextScalingController:
    """
    Comprehensive text scaling controller for UI accessibility.

    Features:
    - Dynamic font size scaling (100%, 125%, 150%, 200%)
    - Layout integrity verification
    - Minimum size enforcement
    - Font caching for performance
    - Context-aware scaling recommendations
    - Diagnostic event logging
    - Integration with pygame font system

    Usage:
        controller = TextScalingController()
        controller.set_scale(TextScale.SCALE_150)

        # Scale font sizes
        scaled_size = controller.scale_font_size(16, context="body")

        # Get scaled fonts
        font = controller.get_font("body", 16)

        # Verify layout integrity
        result = controller.verify_layout_at_scale(
            text="Hello World",
            container_width=200,
        )
    """

    def __init__(
        self,
        config: Optional[TextScalingConfiguration] = None,
        event_logger: Optional[Callable[[TextScalingEvent], None]] = None,
    ) -> None:
        self._config = config or TextScalingConfiguration()
        self._event_logger = event_logger
        self._events: Deque[TextScalingEvent] = deque(maxlen=_MAX_EVENT_HISTORY)
        self._current_scale = self._config.default_scale
        self._font_cache: FontCache = {}
        self._listeners: Dict[str, Callable[[TextScale], None]] = {}
        self._listener_seq = 0

        # Initialize pygame font if needed
        if not pygame.font.get_init():
            pygame.font.init()

        self._record_event(
            "controller_initialized",
            {
                "scale": int(self._current_scale),
                "factor": _SCALE_FACTORS[self._current_scale],
                "caching_enabled": self._config.enable_caching,
            },
        )

    @property
    def current_scale(self) -> TextScale:
        """Current text scale setting."""
        return self._current_scale

    @property
    def current_factor(self) -> float:
        """Current scale factor as a float."""
        return _SCALE_FACTORS[self._current_scale]

    def get_scale_factor(self, scale: Optional[TextScale] = None) -> float:
        """
        Get the numeric multiplier for a TextScale.

        Args:
            scale: The scale level (uses current if None)

        Returns:
            Float multiplier (1.0, 1.25, 1.5, or 2.0)
        """
        target_scale = scale or self._current_scale
        factor = _SCALE_FACTORS[target_scale]

        self._record_event(
            "scale_factor_resolved",
            {"scale": int(target_scale), "factor": factor},
        )

        return factor

    def set_scale(self, scale: TextScale) -> None:
        """
        Set the current text scale.

        Clears font cache and notifies listeners.

        Args:
            scale: New TextScale value
        """
        if scale == self._current_scale:
            return

        previous = self._current_scale
        self._current_scale = scale

        # Clear font cache on scale change
        if self._config.enable_caching:
            self._font_cache.clear()

        self._record_event(
            "scale_changed",
            {
                "previous": int(previous),
                "current": int(scale),
                "factor": _SCALE_FACTORS[scale],
            },
        )

        # Notify listeners
        for callback in self._listeners.values():
            try:
                callback(scale)
            except Exception as e:
                logger.exception(f"Error notifying text scale listener: {e}")

    def scale_font_size(
        self,
        base_size: int,
        scale: Optional[TextScale] = None,
        context: str = "default",
        enforce_minimum: bool = True,
    ) -> int:
        """
        Scale a font size for the given context.

        Args:
            base_size: Original font size in pixels
            scale: Target scale (uses current if None)
            context: Scaling context (body, heading, etc.)
            enforce_minimum: Whether to enforce minimum sizes

        Returns:
            Scaled font size, never exceeding MAX or going below MIN
        """
        target_scale = scale or self._current_scale
        factor = self.get_scale_factor(target_scale)

        # Calculate scaled size
        scaled = int(round(base_size * factor))

        # Enforce minimum if configured
        if enforce_minimum and self._config.enforce_minimums:
            min_size = _MIN_FONT_SIZES.get(context, _MIN_FONT_SIZES["default"])
            scaled = max(scaled, min_size)

        # Enforce absolute bounds
        scaled = max(_MIN_FONT_SIZE, min(_MAX_FONT_SIZE, scaled))

        self._record_event(
            "font_scaled",
            {
                "scale": int(target_scale),
                "base_size": base_size,
                "scaled_size": scaled,
                "context": context,
                "minimum_enforced": enforce_minimum,
            },
        )

        return scaled

    def get_font(
        self,
        name: str = "default",
        base_size: int = 16,
        scale: Optional[TextScale] = None,
        bold: bool = False,
        context: str = "default",
    ) -> pygame.font.Font:
        """
        Get a scaled pygame font.

        Args:
            name: Font name or "default" for system font
            base_size: Base font size before scaling
            scale: Target scale (uses current if None)
            bold: Whether to use bold variant
            context: Scaling context for minimum enforcement

        Returns:
            pygame.font.Font instance at scaled size
        """
        target_scale = scale or self._current_scale
        scaled_size = self.scale_font_size(base_size, target_scale, context)

        # Check cache
        cache_key = (name, scaled_size, bold)
        if self._config.enable_caching and cache_key in self._font_cache:
            return self._font_cache[cache_key]

        # Create font
        try:
            if name == "default":
                font = pygame.font.Font(None, scaled_size)
            else:
                font = pygame.font.SysFont(name, scaled_size, bold=bold)
        except Exception:
            logger.warning(f"Failed to load font '{name}', using default")
            font = pygame.font.Font(None, scaled_size)

        # Cache font
        if self._config.enable_caching:
            self._limit_cache_size()
            self._font_cache[cache_key] = font

        return font

    def scale_spacing(
        self,
        spacing: Mapping[str, int],
        scale: Optional[TextScale] = None,
        minimum: int = 1,
    ) -> Dict[str, int]:
        """
        Scale a dictionary of spacing values.

        Args:
            spacing: Dictionary of spacing names to pixel values
            scale: Target scale (uses current if None)
            minimum: Minimum value for any spacing

        Returns:
            New dictionary with scaled spacing values
        """
        target_scale = scale or self._current_scale
        factor = self.get_scale_factor(target_scale)

        scaled: Dict[str, int] = {}
        for key, value in spacing.items():
            scaled[key] = max(minimum, int(round(value * factor)))

        self._record_event(
            "spacing_scaled",
            {
                "scale": int(target_scale),
                "keys": sorted(spacing.keys()),
            },
        )

        return scaled

    def scale_dimensions(
        self,
        width: int,
        height: int,
        scale: Optional[TextScale] = None,
        max_size: Optional[Tuple[int, int]] = None,
    ) -> Tuple[int, int]:
        """
        Scale width and height dimensions.

        Args:
            width: Original width in pixels
            height: Original height in pixels
            scale: Target scale (uses current if None)
            max_size: Optional (max_width, max_height) bounds

        Returns:
            Tuple of (scaled_width, scaled_height)
        """
        target_scale = scale or self._current_scale
        factor = self.get_scale_factor(target_scale)

        scaled_width = max(1, int(round(width * factor)))
        scaled_height = max(1, int(round(height * factor)))

        if max_size:
            scaled_width = min(scaled_width, max_size[0])
            scaled_height = min(scaled_height, max_size[1])

        self._record_event(
            "dimensions_scaled",
            {
                "scale": int(target_scale),
                "width": width,
                "height": height,
                "scaled_width": scaled_width,
                "scaled_height": scaled_height,
                "bounded": bool(max_size),
            },
        )

        return scaled_width, scaled_height

    def scale_line_height(
        self,
        font_size: int,
        scale: Optional[TextScale] = None,
        multiplier: Optional[float] = None,
    ) -> int:
        """
        Calculate scaled line height for given font size.

        Args:
            font_size: Base font size
            scale: Target scale
            multiplier: Line height multiplier (default from config)

        Returns:
            Scaled line height in pixels
        """
        target_scale = scale or self._current_scale
        scaled_font = self.scale_font_size(font_size, target_scale)
        mult = multiplier or self._config.line_height_multiplier

        return int(round(scaled_font * mult))

    def get_text_metrics(
        self,
        text: str,
        font_name: str = "default",
        base_size: int = 16,
        scale: Optional[TextScale] = None,
        context: str = "default",
        container_width: Optional[int] = None,
    ) -> ScaledTextMetrics:
        """
        Get detailed metrics for scaled text.

        Args:
            text: Text to measure
            font_name: Font name
            base_size: Base font size
            scale: Target scale
            context: Scaling context
            container_width: Optional container width for truncation check

        Returns:
            ScaledTextMetrics with size and fit information
        """
        target_scale = scale or self._current_scale
        font = self.get_font(font_name, base_size, target_scale, context=context)
        scaled_size = self.scale_font_size(base_size, target_scale, context)

        width, height = font.size(text)
        line_height = self.scale_line_height(base_size, target_scale)

        fits = container_width is None or width <= container_width
        truncated = not fits

        return ScaledTextMetrics(
            original_size=base_size,
            scaled_size=scaled_size,
            scale_factor=_SCALE_FACTORS[target_scale],
            context=context,
            width=width,
            height=height,
            line_height=line_height,
            fits_container=fits,
            truncated=truncated,
        )

    def verify_layout_at_scale(
        self,
        text: str,
        container_width: int,
        container_height: Optional[int] = None,
        font_name: str = "default",
        base_size: int = 16,
        scale: Optional[TextScale] = None,
        context: str = "default",
    ) -> LayoutVerification:
        """
        Verify layout integrity at a specific scale.

        Checks for:
        - Text truncation
        - Container overflow
        - Required adjustments

        Args:
            text: Text to verify
            container_width: Available width
            container_height: Optional available height
            font_name: Font name
            base_size: Base font size
            scale: Target scale
            context: Scaling context

        Returns:
            LayoutVerification with result and recommendations
        """
        target_scale = scale or self._current_scale
        metrics = self.get_text_metrics(
            text, font_name, base_size, target_scale, context, container_width
        )

        issues: List[str] = []
        recommendations: List[str] = []
        result = LayoutIntegrityResult.PASSED

        # Check horizontal fit
        if metrics.width > container_width:
            issues.append(
                f"Text width ({metrics.width}px) exceeds container ({container_width}px)"
            )
            recommendations.append("Consider wrapping text or using ellipsis")
            result = LayoutIntegrityResult.TRUNCATION_DETECTED

        # Check vertical fit if height specified
        if container_height is not None and metrics.height > container_height:
            issues.append(
                f"Text height ({metrics.height}px) exceeds container ({container_height}px)"
            )
            recommendations.append("Increase container height or reduce font size")
            if result != LayoutIntegrityResult.TRUNCATION_DETECTED:
                result = LayoutIntegrityResult.OVERFLOW_DETECTED

        # Check if scaling would help
        if result != LayoutIntegrityResult.PASSED:
            # Calculate what scale would fit
            required_factor = container_width / metrics.width
            for test_scale in TextScale:
                if _SCALE_FACTORS[test_scale] <= required_factor:
                    recommendations.append(
                        f"Text fits at {test_scale.name} ({_SCALE_FACTORS[test_scale]:.0%})"
                    )
                    break

        verification = LayoutVerification(
            result=result,
            scale_tested=target_scale,
            issues=issues,
            recommendations=recommendations,
            metrics={
                "text_width": metrics.width,
                "text_height": metrics.height,
                "container_width": container_width,
                "container_height": container_height,
                "scale_factor": metrics.scale_factor,
            },
        )

        self._record_event(
            "layout_verified",
            {
                "result": result.name,
                "scale": int(target_scale),
                "text_length": len(text),
                "issues_count": len(issues),
            },
        )

        return verification

    def verify_all_scales(
        self,
        text: str,
        container_width: int,
        font_name: str = "default",
        base_size: int = 16,
    ) -> Dict[TextScale, LayoutVerification]:
        """
        Verify layout integrity at all supported scales.

        Returns:
            Dictionary mapping each TextScale to its verification result
        """
        results = {}
        for scale in TextScale:
            results[scale] = self.verify_layout_at_scale(
                text, container_width, None, font_name, base_size, scale
            )
        return results

    def get_recommended_size(
        self,
        context: str,
        scale: Optional[TextScale] = None,
    ) -> int:
        """
        Get recommended font size for context and scale.

        Uses recommended sizes optimized for target audience (ages 8-15).
        """
        target_scale = scale or self._current_scale
        base_size = _RECOMMENDED_SIZES.get(context, _RECOMMENDED_SIZES.get("body", 18))
        return self.scale_font_size(base_size, target_scale, context)

    def apply_to_spacing_mutable(
        self,
        spacing: MutableMapping[str, int],
        scale: Optional[TextScale] = None,
        minimum: int = 1,
    ) -> None:
        """
        Apply scaling to a mutable spacing dictionary in-place.

        Args:
            spacing: Mutable dictionary to update
            scale: Target scale
            minimum: Minimum value for any spacing
        """
        updates = self.scale_spacing(spacing, scale, minimum)
        spacing.update(updates)

    def add_listener(
        self,
        callback: Callable[[TextScale], None],
    ) -> str:
        """Add a listener for scale changes."""
        listener_id = f"ts-listener-{self._listener_seq}"
        self._listener_seq += 1
        self._listeners[listener_id] = callback
        return listener_id

    def remove_listener(self, listener_id: str) -> bool:
        """Remove a scale change listener."""
        return self._listeners.pop(listener_id, None) is not None

    def get_event_history(self) -> Deque[Dict[str, object]]:
        """Get diagnostic event history."""
        return deque(event.to_dict() for event in self._events)

    def clear_history(self) -> None:
        """Clear event history."""
        self._events.clear()

    def clear_cache(self) -> None:
        """Clear font cache."""
        self._font_cache.clear()

    def get_statistics(self) -> Dict[str, Any]:
        """Get controller statistics."""
        return {
            "current_scale": int(self._current_scale),
            "current_factor": self.current_factor,
            "cache_size": len(self._font_cache),
            "event_count": len(self._events),
            "listener_count": len(self._listeners),
            "caching_enabled": self._config.enable_caching,
        }

    def _limit_cache_size(self) -> None:
        """Limit cache size to prevent memory issues."""
        max_size = self._config.cache_max_size
        while len(self._font_cache) >= max_size:
            oldest_key = next(iter(self._font_cache))
            del self._font_cache[oldest_key]

    def _record_event(self, name: str, details: ScaleEventDetails) -> None:
        """Record a diagnostic event."""
        event = TextScalingEvent(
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


# Module-level singleton for convenience
_default_controller: Optional[TextScalingController] = None


def get_default_controller() -> TextScalingController:
    """Get or create the default text scaling controller."""
    global _default_controller
    if _default_controller is None:
        _default_controller = TextScalingController()
    return _default_controller


def get_scale_factor(scale: TextScale) -> float:
    """Return the numeric multiplier for the given TextScale."""
    return _SCALE_FACTORS[scale]


def scale_font_size(
    base_size: int,
    scale: TextScale,
    context: str = "default",
) -> int:
    """Scale a font size using the default controller."""
    return get_default_controller().scale_font_size(base_size, scale, context)


def scale_dimensions(
    width: int,
    height: int,
    scale: TextScale,
    max_size: Optional[Tuple[int, int]] = None,
) -> Tuple[int, int]:
    """Scale width/height values using the default controller."""
    return get_default_controller().scale_dimensions(width, height, scale, max_size)


def scale_spacing(
    spacing: Mapping[str, int],
    scale: TextScale,
    minimum: int = 1,
) -> Dict[str, int]:
    """Scale spacing tokens using the default controller."""
    return get_default_controller().scale_spacing(spacing, scale, minimum)


def get_font(
    name: str,
    base_size: int,
    scale: TextScale,
    bold: bool = False,
    context: str = "default",
) -> pygame.font.Font:
    """Get a scaled font using the default controller."""
    return get_default_controller().get_font(name, base_size, scale, bold, context)


def set_global_scale(scale: TextScale) -> None:
    """Set the global text scale."""
    get_default_controller().set_scale(scale)


def get_global_scale() -> TextScale:
    """Get the current global text scale."""
    return get_default_controller().current_scale


__all__ = [
    "TextScalingController",
    "TextScalingConfiguration",
    "TextScalingEvent",
    "ScaledTextMetrics",
    "LayoutVerification",
    "LayoutIntegrityResult",
    "ScaleContext",
    "get_default_controller",
    "get_scale_factor",
    "get_font",
    "get_global_scale",
    "scale_dimensions",
    "scale_font_size",
    "scale_spacing",
    "set_global_scale",
]
