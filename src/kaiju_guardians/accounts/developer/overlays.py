"""Debug Overlays for the Developer Console.

This module provides debug overlay implementations for visual debugging in
the Kaiju Guardians system. Overlays display real-time information during
gameplay for development and testing purposes.

Debug Overlays:
    - FPSOverlay: Displays frames per second and frame time
    - CollisionOverlay: Visualizes collision boxes and hit detection
    - EventLogOverlay: Shows recent game events in real-time
    - SessionInfoOverlay: Displays current session information

Design Decision:
    Debug overlays use a Manager pattern where OverlayManager controls
    registration, toggle state, and rendering order. Individual overlays
    implement the DebugOverlay base class for consistency.

Implementation Notes (2025-12-29):
    - Uses pygame rendering when available
    - Overlays can be toggled individually or in groups
    - Position anchoring supports all corners and edges
    - Rendering is optimized to minimize performance impact
    - Overlays respect visibility and z-order settings
"""

import logging
from abc import ABC, abstractmethod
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

# Optional pygame import for type hints and rendering
try:
    import pygame

    PYGAME_AVAILABLE = True
except ImportError:
    pygame = None  # type: ignore
    PYGAME_AVAILABLE = False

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
# Exceptions
# =============================================================================


class OverlayError(Exception):
    """Base exception for overlay-related errors."""

    pass


class OverlayNotFoundError(OverlayError):
    """Raised when an overlay cannot be found by name."""

    def __init__(self, overlay_name: str):
        self.overlay_name = overlay_name
        super().__init__(f"Overlay not found: '{overlay_name}'")


class OverlayAlreadyExistsError(OverlayError):
    """Raised when trying to register an overlay with a duplicate name."""

    def __init__(self, overlay_name: str):
        self.overlay_name = overlay_name
        super().__init__(f"Overlay already exists: '{overlay_name}'")


class OverlayRenderError(OverlayError):
    """Raised when an overlay fails to render."""

    def __init__(
        self,
        overlay_name: str,
        reason: str,
        original_error: Optional[Exception] = None,
    ):
        self.overlay_name = overlay_name
        self.reason = reason
        self.original_error = original_error
        super().__init__(f"Failed to render overlay '{overlay_name}': {reason}")


class OverlayConfigError(OverlayError):
    """Raised when overlay configuration is invalid."""

    def __init__(self, message: str):
        super().__init__(f"Invalid overlay configuration: {message}")


# =============================================================================
# Enums
# =============================================================================


class OverlayPosition(Enum):
    """Position anchor for overlays on screen."""

    TOP_LEFT = auto()
    TOP_CENTER = auto()
    TOP_RIGHT = auto()
    CENTER_LEFT = auto()
    CENTER = auto()
    CENTER_RIGHT = auto()
    BOTTOM_LEFT = auto()
    BOTTOM_CENTER = auto()
    BOTTOM_RIGHT = auto()


class OverlayLayer(Enum):
    """Layer order for overlay rendering (higher = rendered later/on top)."""

    BACKGROUND = 0
    GAME_DEBUG = 10
    UI_DEBUG = 20
    INFO = 30
    ALERTS = 40
    SYSTEM = 50


class EventSeverity(Enum):
    """Severity level for logged events."""

    DEBUG = auto()
    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CRITICAL = auto()


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class OverlayConfig:
    """Configuration for an individual overlay.

    Attributes:
        enabled: Whether the overlay is currently visible.
        position: Screen position anchor.
        offset_x: Horizontal offset from anchor position.
        offset_y: Vertical offset from anchor position.
        layer: Rendering layer (z-order).
        opacity: Transparency (0.0 to 1.0).
        font_size: Font size for text.
        padding: Padding around overlay content.
        background_color: RGBA background color tuple.
        text_color: RGBA text color tuple.
        show_border: Whether to draw a border.
        border_color: RGBA border color tuple.
    """

    enabled: bool = True
    position: OverlayPosition = OverlayPosition.TOP_LEFT
    offset_x: int = 10
    offset_y: int = 10
    layer: OverlayLayer = OverlayLayer.INFO
    opacity: float = 0.8
    font_size: int = 14
    padding: int = 5
    background_color: Tuple[int, int, int, int] = (0, 0, 0, 180)
    text_color: Tuple[int, int, int, int] = (255, 255, 255, 255)
    show_border: bool = True
    border_color: Tuple[int, int, int, int] = (100, 100, 100, 200)


@dataclass
class OverlayBounds:
    """Calculated bounds for an overlay on screen.

    Attributes:
        x: Left edge position.
        y: Top edge position.
        width: Width of overlay.
        height: Height of overlay.
    """

    x: int = 0
    y: int = 0
    width: int = 100
    height: int = 50


@dataclass
class FPSData:
    """Data for FPS overlay.

    Attributes:
        current_fps: Current frames per second.
        average_fps: Average FPS over sample window.
        min_fps: Minimum FPS in sample window.
        max_fps: Maximum FPS in sample window.
        frame_time_ms: Last frame time in milliseconds.
        target_fps: Target FPS (if set).
        frame_count: Total frames rendered.
        sample_count: Number of samples in average.
    """

    current_fps: float = 0.0
    average_fps: float = 0.0
    min_fps: float = float("inf")
    max_fps: float = 0.0
    frame_time_ms: float = 0.0
    target_fps: Optional[int] = 60
    frame_count: int = 0
    sample_count: int = 0


@dataclass
class CollisionBox:
    """Represents a collision box for rendering.

    Attributes:
        entity_id: ID of the entity this box belongs to.
        entity_type: Type of entity (player, enemy, projectile, etc.).
        rect: Rectangle bounds (x, y, width, height).
        color: RGBA color for rendering.
        is_active: Whether collision is currently active.
        layer: Collision layer name.
        last_collision_time: Timestamp of last collision.
    """

    entity_id: str
    entity_type: str
    rect: Tuple[int, int, int, int]
    color: Tuple[int, int, int, int] = (0, 255, 0, 128)
    is_active: bool = True
    layer: str = "default"
    last_collision_time: Optional[datetime] = None


@dataclass
class GameEvent:
    """A game event for the event log.

    Attributes:
        event_id: Unique identifier for the event.
        event_type: Type of event (collision, damage, spawn, etc.).
        message: Human-readable event description.
        severity: Event severity level.
        timestamp: When the event occurred.
        data: Additional event data.
        source_entity: Entity that triggered the event.
        target_entity: Entity affected by the event (if any).
    """

    event_id: str
    event_type: str
    message: str
    severity: EventSeverity = EventSeverity.INFO
    timestamp: datetime = field(default_factory=_utcnow)
    data: Dict[str, Any] = field(default_factory=dict)
    source_entity: Optional[str] = None
    target_entity: Optional[str] = None


@dataclass
class SessionInfo:
    """Session information data.

    Attributes:
        session_id: Unique session identifier.
        user_id: Current user ID.
        username: Current username.
        roles: List of user roles.
        login_time: When the session started.
        play_time_seconds: Total play time in seconds.
        current_zone: Current game zone/level.
        game_state: Current game state.
        is_developer: Whether user is a developer.
        is_admin: Whether user is an admin.
        debug_flags: Active debug flags.
    """

    session_id: Optional[str] = None
    user_id: Optional[str] = None
    username: Optional[str] = None
    roles: List[str] = field(default_factory=list)
    login_time: Optional[datetime] = None
    play_time_seconds: float = 0.0
    current_zone: Optional[str] = None
    game_state: Optional[str] = None
    is_developer: bool = False
    is_admin: bool = False
    debug_flags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OverlayStatistics:
    """Statistics for overlay manager.

    Attributes:
        total_overlays: Total number of registered overlays.
        enabled_overlays: Number of currently enabled overlays.
        total_renders: Total render calls.
        total_render_time_ms: Total time spent rendering.
        average_render_time_ms: Average render time per frame.
        last_render_time_ms: Time of last render call.
    """

    total_overlays: int = 0
    enabled_overlays: int = 0
    total_renders: int = 0
    total_render_time_ms: float = 0.0
    average_render_time_ms: float = 0.0
    last_render_time_ms: float = 0.0


# =============================================================================
# Overlay Protocol and Base Class
# =============================================================================


class IDebugOverlay(Protocol):
    """Protocol for debug overlays.

    Debug overlays display visual debugging information on screen.
    """

    @property
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        ...

    @property
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        ...

    @property
    def config(self) -> OverlayConfig:
        """Current configuration for the overlay."""
        ...

    @config.setter
    def config(self, value: OverlayConfig) -> None:
        """Set overlay configuration."""
        ...

    def update(self, delta_time: float) -> None:
        """Update overlay state.

        Args:
            delta_time: Time since last update in seconds.
        """
        ...

    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the overlay to a surface.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay.
        """
        ...

    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        Returns:
            Tuple of (width, height) in pixels.
        """
        ...


class DebugOverlay(ABC):
    """Abstract base class for debug overlays.

    Provides common functionality for all debug overlays including
    configuration management, position calculation, and basic rendering.
    """

    def __init__(
        self,
        config: Optional[OverlayConfig] = None,
    ) -> None:
        """Initialize the debug overlay.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self._config = config or OverlayConfig()
        self._font: Optional[Any] = None
        self._last_update: datetime = _utcnow()
        self._is_initialized: bool = False

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        pass

    @property
    def config(self) -> OverlayConfig:
        """Current configuration for the overlay."""
        return self._config

    @config.setter
    def config(self, value: OverlayConfig) -> None:
        """Set overlay configuration."""
        self._config = value
        self._font = None  # Reset font when config changes

    @property
    def is_enabled(self) -> bool:
        """Whether the overlay is currently visible."""
        return self._config.enabled

    @is_enabled.setter
    def is_enabled(self, value: bool) -> None:
        """Enable or disable the overlay."""
        self._config.enabled = value

    def toggle(self) -> bool:
        """Toggle overlay visibility.

        Returns:
            New enabled state.
        """
        self._config.enabled = not self._config.enabled
        return self._config.enabled

    def _get_font(self, size: Optional[int] = None) -> Optional[Any]:
        """Get or create a font for rendering.

        Args:
            size: Font size (uses config default if None).

        Returns:
            Pygame font object or None if pygame unavailable.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return None

        size = size or self._config.font_size
        if self._font is None:
            try:
                pygame.font.init()
                self._font = pygame.font.SysFont("monospace", size)
            except Exception as e:
                logger.warning(f"Failed to create font: {e}")
                return None
        return self._font

    def _calculate_bounds(
        self,
        screen_width: int,
        screen_height: int,
        content_width: int,
        content_height: int,
    ) -> OverlayBounds:
        """Calculate overlay bounds based on position and config.

        Args:
            screen_width: Screen width in pixels.
            screen_height: Screen height in pixels.
            content_width: Content width in pixels.
            content_height: Content height in pixels.

        Returns:
            Calculated bounds for the overlay.
        """
        pos = self._config.position
        offset_x = self._config.offset_x
        offset_y = self._config.offset_y
        padding = self._config.padding

        # Calculate width and height with padding
        width = content_width + padding * 2
        height = content_height + padding * 2

        # Calculate x position
        if pos in (
            OverlayPosition.TOP_LEFT,
            OverlayPosition.CENTER_LEFT,
            OverlayPosition.BOTTOM_LEFT,
        ):
            x = offset_x
        elif pos in (
            OverlayPosition.TOP_CENTER,
            OverlayPosition.CENTER,
            OverlayPosition.BOTTOM_CENTER,
        ):
            x = (screen_width - width) // 2 + offset_x
        else:  # RIGHT positions
            x = screen_width - width - offset_x

        # Calculate y position
        if pos in (
            OverlayPosition.TOP_LEFT,
            OverlayPosition.TOP_CENTER,
            OverlayPosition.TOP_RIGHT,
        ):
            y = offset_y
        elif pos in (
            OverlayPosition.CENTER_LEFT,
            OverlayPosition.CENTER,
            OverlayPosition.CENTER_RIGHT,
        ):
            y = (screen_height - height) // 2 + offset_y
        else:  # BOTTOM positions
            y = screen_height - height - offset_y

        return OverlayBounds(x=x, y=y, width=width, height=height)

    def _render_background(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render overlay background and border.

        Args:
            surface: Pygame surface to render on.
            bounds: Overlay bounds.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Create background surface with alpha
        bg_surface = pygame.Surface((bounds.width, bounds.height), pygame.SRCALPHA)
        bg_surface.fill(self._config.background_color)
        surface.blit(bg_surface, (bounds.x, bounds.y))

        # Draw border if enabled
        if self._config.show_border:
            pygame.draw.rect(
                surface,
                self._config.border_color[:3],
                (bounds.x, bounds.y, bounds.width, bounds.height),
                1,
            )

    def _render_text(
        self,
        surface: Any,
        text: str,
        x: int,
        y: int,
        color: Optional[Tuple[int, int, int, int]] = None,
    ) -> int:
        """Render a line of text.

        Args:
            surface: Pygame surface to render on.
            text: Text to render.
            x: X position.
            y: Y position.
            color: Optional text color (uses config default if None).

        Returns:
            Height of rendered text (for positioning next line).
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return 0

        font = self._get_font()
        if font is None:
            return 0

        color = color or self._config.text_color
        text_surface = font.render(text, True, color[:3])
        surface.blit(text_surface, (x, y))
        return text_surface.get_height()

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update overlay state.

        Args:
            delta_time: Time since last update in seconds.
        """
        pass

    @abstractmethod
    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the overlay to a surface.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay.
        """
        pass

    @abstractmethod
    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        Returns:
            Tuple of (width, height) in pixels.
        """
        pass


# =============================================================================
# FPS Overlay
# =============================================================================


class FPSOverlay(DebugOverlay):
    """Displays frames per second and frame timing information.

    Shows current FPS, average FPS, min/max FPS, and frame time.
    Useful for performance monitoring during development.
    """

    def __init__(
        self,
        config: Optional[OverlayConfig] = None,
        sample_window: int = 60,
        target_fps: int = 60,
    ) -> None:
        """Initialize the FPS overlay.

        Args:
            config: Optional overlay configuration.
            sample_window: Number of frames to average over.
            target_fps: Target FPS for comparison.
        """
        super().__init__(config)
        self._sample_window = sample_window
        self._target_fps = target_fps
        self._frame_times: Deque[float] = deque(maxlen=sample_window)
        self._data = FPSData(target_fps=target_fps)
        self._last_frame_time: float = 0.0
        self._show_detailed: bool = True

    @property
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        return "fps"

    @property
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        return "Displays FPS and frame timing information"

    @property
    def data(self) -> FPSData:
        """Current FPS data."""
        return self._data

    @property
    def show_detailed(self) -> bool:
        """Whether to show detailed FPS information."""
        return self._show_detailed

    @show_detailed.setter
    def show_detailed(self, value: bool) -> None:
        """Set whether to show detailed FPS information."""
        self._show_detailed = value

    def update(self, delta_time: float) -> None:
        """Update FPS calculations.

        Args:
            delta_time: Time since last frame in seconds.
        """
        if delta_time <= 0:
            return

        # Calculate current FPS
        current_fps = 1.0 / delta_time if delta_time > 0 else 0.0
        frame_time_ms = delta_time * 1000.0

        # Add to samples
        self._frame_times.append(delta_time)
        self._data.frame_count += 1
        self._data.sample_count = len(self._frame_times)

        # Update current values
        self._data.current_fps = current_fps
        self._data.frame_time_ms = frame_time_ms

        # Calculate statistics
        if self._frame_times:
            avg_frame_time = sum(self._frame_times) / len(self._frame_times)
            self._data.average_fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0.0

            min_frame_time = min(self._frame_times)
            max_frame_time = max(self._frame_times)
            self._data.max_fps = 1.0 / min_frame_time if min_frame_time > 0 else 0.0
            self._data.min_fps = 1.0 / max_frame_time if max_frame_time > 0 else 0.0

        self._last_frame_time = delta_time

    def reset(self) -> None:
        """Reset FPS statistics."""
        self._frame_times.clear()
        self._data = FPSData(target_fps=self._target_fps)

    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        Returns:
            Tuple of (width, height) in pixels.
        """
        if self._show_detailed:
            return (150, 80)  # Detailed view
        return (80, 20)  # Compact view

    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the FPS overlay.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Render background
        self._render_background(surface, bounds)

        # Determine text color based on FPS
        fps_color = self._get_fps_color(self._data.current_fps)

        # Starting position for text
        x = bounds.x + self._config.padding
        y = bounds.y + self._config.padding

        if self._show_detailed:
            # Detailed view
            y += self._render_text(
                surface,
                f"FPS: {self._data.current_fps:.1f}",
                x,
                y,
                fps_color,
            )
            y += self._render_text(
                surface,
                f"Avg: {self._data.average_fps:.1f}",
                x,
                y,
            )
            y += self._render_text(
                surface,
                f"Min: {self._data.min_fps:.1f} Max: {self._data.max_fps:.1f}",
                x,
                y,
            )
            y += self._render_text(
                surface,
                f"Frame: {self._data.frame_time_ms:.2f}ms",
                x,
                y,
            )
        else:
            # Compact view
            self._render_text(
                surface,
                f"FPS: {self._data.current_fps:.0f}",
                x,
                y,
                fps_color,
            )

    def _get_fps_color(self, fps: float) -> Tuple[int, int, int, int]:
        """Get color based on FPS value.

        Args:
            fps: Current FPS value.

        Returns:
            RGBA color tuple.
        """
        target = self._target_fps or 60
        if fps >= target * 0.9:
            return (0, 255, 0, 255)  # Green - good
        elif fps >= target * 0.5:
            return (255, 255, 0, 255)  # Yellow - warning
        else:
            return (255, 0, 0, 255)  # Red - bad


# =============================================================================
# Collision Overlay
# =============================================================================


class CollisionOverlay(DebugOverlay):
    """Displays collision boxes and hit detection visualization.

    Shows collision rectangles for entities, highlights active collisions,
    and displays collision layer information.
    """

    def __init__(
        self,
        config: Optional[OverlayConfig] = None,
        show_labels: bool = True,
        show_inactive: bool = False,
    ) -> None:
        """Initialize the collision overlay.

        Args:
            config: Optional overlay configuration.
            show_labels: Whether to show entity labels.
            show_inactive: Whether to show inactive collision boxes.
        """
        super().__init__(config)
        self._collision_boxes: Dict[str, CollisionBox] = {}
        self._show_labels = show_labels
        self._show_inactive = show_inactive
        self._collision_count = 0
        self._layer_colors: Dict[str, Tuple[int, int, int, int]] = {
            "player": (0, 255, 0, 128),
            "enemy": (255, 0, 0, 128),
            "projectile": (255, 255, 0, 128),
            "item": (0, 255, 255, 128),
            "trigger": (255, 0, 255, 128),
            "default": (255, 255, 255, 128),
        }

    @property
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        return "collision"

    @property
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        return "Displays collision boxes and hit detection"

    @property
    def show_labels(self) -> bool:
        """Whether to show entity labels."""
        return self._show_labels

    @show_labels.setter
    def show_labels(self, value: bool) -> None:
        """Set whether to show entity labels."""
        self._show_labels = value

    @property
    def show_inactive(self) -> bool:
        """Whether to show inactive collision boxes."""
        return self._show_inactive

    @show_inactive.setter
    def show_inactive(self, value: bool) -> None:
        """Set whether to show inactive collision boxes."""
        self._show_inactive = value

    @property
    def collision_count(self) -> int:
        """Number of registered collision boxes."""
        return len(self._collision_boxes)

    def add_collision_box(self, box: CollisionBox) -> None:
        """Add or update a collision box.

        Args:
            box: CollisionBox to add.
        """
        self._collision_boxes[box.entity_id] = box

    def remove_collision_box(self, entity_id: str) -> bool:
        """Remove a collision box.

        Args:
            entity_id: ID of the entity to remove.

        Returns:
            True if removed, False if not found.
        """
        if entity_id in self._collision_boxes:
            del self._collision_boxes[entity_id]
            return True
        return False

    def clear_collision_boxes(self) -> None:
        """Remove all collision boxes."""
        self._collision_boxes.clear()

    def set_layer_color(
        self,
        layer: str,
        color: Tuple[int, int, int, int],
    ) -> None:
        """Set the color for a collision layer.

        Args:
            layer: Layer name.
            color: RGBA color tuple.
        """
        self._layer_colors[layer] = color

    def mark_collision(
        self,
        entity_id: str,
        collision_time: Optional[datetime] = None,
    ) -> None:
        """Mark an entity as having a recent collision.

        Args:
            entity_id: ID of the entity.
            collision_time: Time of collision (uses now if None).
        """
        if entity_id in self._collision_boxes:
            self._collision_boxes[entity_id].last_collision_time = (
                collision_time or _utcnow()
            )
            self._collision_count += 1

    def update(self, delta_time: float) -> None:
        """Update collision overlay state.

        Args:
            delta_time: Time since last update in seconds.
        """
        # Could implement collision box aging/cleanup here
        pass

    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        This overlay renders directly to game space, so the info
        panel size is returned here.

        Returns:
            Tuple of (width, height) in pixels.
        """
        return (180, 60)

    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the collision overlay.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay info panel.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Render collision boxes
        for entity_id, box in self._collision_boxes.items():
            if not box.is_active and not self._show_inactive:
                continue

            self._render_collision_box(surface, box)

        # Render info panel
        self._render_info_panel(surface, bounds)

    def _render_collision_box(
        self,
        surface: Any,
        box: CollisionBox,
    ) -> None:
        """Render a single collision box.

        Args:
            surface: Pygame surface to render on.
            box: CollisionBox to render.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Get color for this layer
        color = self._layer_colors.get(
            box.layer,
            self._layer_colors.get(box.entity_type, self._layer_colors["default"]),
        )

        # Modify color if inactive
        if not box.is_active:
            color = (color[0] // 2, color[1] // 2, color[2] // 2, color[3] // 2)

        # Check for recent collision (flash effect)
        if box.last_collision_time:
            time_since = (_utcnow() - box.last_collision_time).total_seconds()
            if time_since < 0.2:  # Flash for 200ms
                color = (255, 255, 255, 200)

        # Draw the collision box
        rect = pygame.Rect(*box.rect)

        # Draw filled rectangle with alpha
        box_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        box_surface.fill(color)
        surface.blit(box_surface, rect.topleft)

        # Draw border
        pygame.draw.rect(surface, color[:3], rect, 2)

        # Draw label if enabled
        if self._show_labels:
            font = self._get_font(10)
            if font:
                label = f"{box.entity_type}:{box.entity_id[:8]}"
                label_surface = font.render(label, True, (255, 255, 255))
                surface.blit(label_surface, (rect.x, rect.y - 12))

    def _render_info_panel(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the info panel.

        Args:
            surface: Pygame surface to render on.
            bounds: Panel bounds.
        """
        # Render background
        self._render_background(surface, bounds)

        x = bounds.x + self._config.padding
        y = bounds.y + self._config.padding

        y += self._render_text(
            surface,
            f"Collision Boxes: {len(self._collision_boxes)}",
            x,
            y,
        )
        active_count = sum(1 for b in self._collision_boxes.values() if b.is_active)
        y += self._render_text(
            surface,
            f"Active: {active_count}",
            x,
            y,
        )
        y += self._render_text(
            surface,
            f"Total Collisions: {self._collision_count}",
            x,
            y,
        )


# =============================================================================
# Event Log Overlay
# =============================================================================


class EventLogOverlay(DebugOverlay):
    """Displays recent game events in real-time.

    Shows a scrollable log of game events with filtering by type and severity.
    """

    def __init__(
        self,
        config: Optional[OverlayConfig] = None,
        max_events: int = 50,
        visible_lines: int = 10,
    ) -> None:
        """Initialize the event log overlay.

        Args:
            config: Optional overlay configuration.
            max_events: Maximum events to keep in buffer.
            visible_lines: Number of visible log lines.
        """
        super().__init__(config)
        self._max_events = max_events
        self._visible_lines = visible_lines
        self._events: Deque[GameEvent] = deque(maxlen=max_events)
        self._scroll_offset: int = 0
        self._filter_severity: Optional[EventSeverity] = None
        self._filter_types: Set[str] = set()
        self._paused: bool = False
        self._event_count: int = 0

        # Colors for severity levels
        self._severity_colors: Dict[EventSeverity, Tuple[int, int, int, int]] = {
            EventSeverity.DEBUG: (128, 128, 128, 255),
            EventSeverity.INFO: (255, 255, 255, 255),
            EventSeverity.WARNING: (255, 255, 0, 255),
            EventSeverity.ERROR: (255, 100, 100, 255),
            EventSeverity.CRITICAL: (255, 0, 0, 255),
        }

    @property
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        return "eventlog"

    @property
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        return "Displays recent game events in real-time"

    @property
    def event_count(self) -> int:
        """Total number of events received."""
        return self._event_count

    @property
    def visible_events(self) -> List[GameEvent]:
        """Currently visible events after filtering."""
        filtered = self._get_filtered_events()
        start = self._scroll_offset
        end = start + self._visible_lines
        return list(filtered)[start:end]

    @property
    def is_paused(self) -> bool:
        """Whether event logging is paused."""
        return self._paused

    @is_paused.setter
    def is_paused(self, value: bool) -> None:
        """Set whether event logging is paused."""
        self._paused = value

    def log_event(self, event: GameEvent) -> None:
        """Log a new game event.

        Args:
            event: Event to log.
        """
        if not self._paused:
            self._events.append(event)
            self._event_count += 1
            # Auto-scroll to bottom
            self._scroll_to_bottom()

    def log(
        self,
        event_type: str,
        message: str,
        severity: EventSeverity = EventSeverity.INFO,
        **data: Any,
    ) -> GameEvent:
        """Convenience method to log an event.

        Args:
            event_type: Type of event.
            message: Event message.
            severity: Event severity.
            **data: Additional event data.

        Returns:
            The created event.
        """
        import uuid

        event = GameEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            message=message,
            severity=severity,
            data=data,
        )
        self.log_event(event)
        return event

    def clear(self) -> None:
        """Clear all events."""
        self._events.clear()
        self._scroll_offset = 0

    def set_filter_severity(
        self,
        severity: Optional[EventSeverity],
    ) -> None:
        """Set minimum severity filter.

        Args:
            severity: Minimum severity to show (None for all).
        """
        self._filter_severity = severity
        self._scroll_offset = 0

    def add_type_filter(self, event_type: str) -> None:
        """Add an event type to filter.

        Args:
            event_type: Event type to include in filter.
        """
        self._filter_types.add(event_type)

    def remove_type_filter(self, event_type: str) -> None:
        """Remove an event type from filter.

        Args:
            event_type: Event type to remove from filter.
        """
        self._filter_types.discard(event_type)

    def clear_filters(self) -> None:
        """Clear all filters."""
        self._filter_severity = None
        self._filter_types.clear()

    def scroll_up(self, lines: int = 1) -> None:
        """Scroll the log up.

        Args:
            lines: Number of lines to scroll.
        """
        self._scroll_offset = max(0, self._scroll_offset - lines)

    def scroll_down(self, lines: int = 1) -> None:
        """Scroll the log down.

        Args:
            lines: Number of lines to scroll.
        """
        filtered = self._get_filtered_events()
        max_offset = max(0, len(filtered) - self._visible_lines)
        self._scroll_offset = min(max_offset, self._scroll_offset + lines)

    def _scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the log."""
        filtered = self._get_filtered_events()
        self._scroll_offset = max(0, len(filtered) - self._visible_lines)

    def _get_filtered_events(self) -> List[GameEvent]:
        """Get events after applying filters.

        Returns:
            Filtered list of events.
        """
        events = list(self._events)

        # Apply severity filter
        if self._filter_severity is not None:
            severity_order = list(EventSeverity)
            min_index = severity_order.index(self._filter_severity)
            events = [
                e for e in events if severity_order.index(e.severity) >= min_index
            ]

        # Apply type filter
        if self._filter_types:
            events = [e for e in events if e.event_type in self._filter_types]

        return events

    def update(self, delta_time: float) -> None:
        """Update event log overlay state.

        Args:
            delta_time: Time since last update in seconds.
        """
        pass

    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        Returns:
            Tuple of (width, height) in pixels.
        """
        line_height = self._config.font_size + 2
        height = line_height * self._visible_lines + 20  # Extra for header
        return (350, height)

    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the event log overlay.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Render background
        self._render_background(surface, bounds)

        x = bounds.x + self._config.padding
        y = bounds.y + self._config.padding

        # Header
        header = f"Events ({len(self._events)}/{self._max_events})"
        if self._paused:
            header += " [PAUSED]"
        y += self._render_text(surface, header, x, y)

        # Separator
        y += 2

        # Render visible events
        line_height = self._config.font_size + 2
        for event in self.visible_events:
            color = self._severity_colors.get(event.severity, self._config.text_color)

            # Format: [TIME] TYPE: message
            time_str = event.timestamp.strftime("%H:%M:%S")
            line = f"[{time_str}] {event.event_type}: {event.message}"

            # Truncate if too long
            max_chars = 45
            if len(line) > max_chars:
                line = line[: max_chars - 3] + "..."

            y += self._render_text(surface, line, x, y, color)


# =============================================================================
# Session Info Overlay
# =============================================================================


class SessionInfoOverlay(DebugOverlay):
    """Displays current session information.

    Shows user info, session data, roles, and debug flags.
    """

    def __init__(
        self,
        config: Optional[OverlayConfig] = None,
    ) -> None:
        """Initialize the session info overlay.

        Args:
            config: Optional overlay configuration.
        """
        super().__init__(config)
        self._session_info = SessionInfo()
        self._start_time = _utcnow()
        self._show_debug_flags: bool = True

    @property
    def name(self) -> str:
        """Unique name identifier for the overlay."""
        return "sessioninfo"

    @property
    def description(self) -> str:
        """Brief description of what the overlay displays."""
        return "Displays current session information"

    @property
    def session_info(self) -> SessionInfo:
        """Current session information."""
        return self._session_info

    @session_info.setter
    def session_info(self, value: SessionInfo) -> None:
        """Set session information."""
        self._session_info = value

    @property
    def show_debug_flags(self) -> bool:
        """Whether to show debug flags."""
        return self._show_debug_flags

    @show_debug_flags.setter
    def show_debug_flags(self, value: bool) -> None:
        """Set whether to show debug flags."""
        self._show_debug_flags = value

    def update_session(
        self,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        username: Optional[str] = None,
        roles: Optional[List[str]] = None,
        is_developer: Optional[bool] = None,
        is_admin: Optional[bool] = None,
        current_zone: Optional[str] = None,
        game_state: Optional[str] = None,
        debug_flags: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update session information.

        Args:
            session_id: Session ID.
            user_id: User ID.
            username: Username.
            roles: User roles.
            is_developer: Developer flag.
            is_admin: Admin flag.
            current_zone: Current zone.
            game_state: Game state.
            debug_flags: Debug flags.
        """
        if session_id is not None:
            self._session_info.session_id = session_id
        if user_id is not None:
            self._session_info.user_id = user_id
        if username is not None:
            self._session_info.username = username
        if roles is not None:
            self._session_info.roles = roles
        if is_developer is not None:
            self._session_info.is_developer = is_developer
        if is_admin is not None:
            self._session_info.is_admin = is_admin
        if current_zone is not None:
            self._session_info.current_zone = current_zone
        if game_state is not None:
            self._session_info.game_state = game_state
        if debug_flags is not None:
            self._session_info.debug_flags = debug_flags

    def set_debug_flag(self, key: str, value: Any) -> None:
        """Set a debug flag.

        Args:
            key: Flag key.
            value: Flag value.
        """
        self._session_info.debug_flags[key] = value

    def clear_debug_flag(self, key: str) -> bool:
        """Clear a debug flag.

        Args:
            key: Flag key.

        Returns:
            True if flag was cleared, False if not found.
        """
        if key in self._session_info.debug_flags:
            del self._session_info.debug_flags[key]
            return True
        return False

    def update(self, delta_time: float) -> None:
        """Update session overlay state.

        Args:
            delta_time: Time since last update in seconds.
        """
        # Update play time
        self._session_info.play_time_seconds += delta_time

    def get_content_size(self) -> Tuple[int, int]:
        """Get the required size for the overlay content.

        Returns:
            Tuple of (width, height) in pixels.
        """
        base_height = 140
        if self._show_debug_flags and self._session_info.debug_flags:
            base_height += len(self._session_info.debug_flags) * 16
        return (220, base_height)

    def render(
        self,
        surface: Any,
        bounds: OverlayBounds,
    ) -> None:
        """Render the session info overlay.

        Args:
            surface: Pygame surface to render on.
            bounds: Calculated bounds for the overlay.
        """
        if not PYGAME_AVAILABLE or pygame is None:
            return

        # Render background
        self._render_background(surface, bounds)

        x = bounds.x + self._config.padding
        y = bounds.y + self._config.padding
        info = self._session_info

        # Session info
        y += self._render_text(
            surface,
            f"User: {info.username or 'Guest'}",
            x,
            y,
        )

        # Roles
        role_str = ", ".join(info.roles) if info.roles else "None"
        y += self._render_text(surface, f"Roles: {role_str}", x, y)

        # Status flags
        flags = []
        if info.is_developer:
            flags.append("DEV")
        if info.is_admin:
            flags.append("ADMIN")
        if flags:
            y += self._render_text(
                surface,
                f"Flags: {', '.join(flags)}",
                x,
                y,
                (0, 255, 255, 255),
            )

        # Game state
        y += self._render_text(
            surface,
            f"Zone: {info.current_zone or 'N/A'}",
            x,
            y,
        )
        y += self._render_text(
            surface,
            f"State: {info.game_state or 'N/A'}",
            x,
            y,
        )

        # Play time
        hours = int(info.play_time_seconds // 3600)
        minutes = int((info.play_time_seconds % 3600) // 60)
        seconds = int(info.play_time_seconds % 60)
        y += self._render_text(
            surface,
            f"Play Time: {hours:02d}:{minutes:02d}:{seconds:02d}",
            x,
            y,
        )

        # Debug flags
        if self._show_debug_flags and info.debug_flags:
            y += self._render_text(surface, "--- Debug Flags ---", x, y)
            for key, value in info.debug_flags.items():
                y += self._render_text(
                    surface,
                    f"  {key}: {value}",
                    x,
                    y,
                    (200, 200, 200, 255),
                )


# =============================================================================
# Overlay Manager
# =============================================================================


class OverlayManager:
    """Manages registration, toggle state, and rendering of debug overlays.

    The OverlayManager is the main entry point for the overlay system.
    It handles:
    - Overlay registration and lookup
    - Toggle state management (show/hide)
    - Rendering order based on layers
    - Screen position management
    - Global overlay statistics
    """

    def __init__(
        self,
        screen_width: int = 1280,
        screen_height: int = 720,
    ) -> None:
        """Initialize the overlay manager.

        Args:
            screen_width: Screen width in pixels.
            screen_height: Screen height in pixels.
        """
        self._overlays: Dict[str, DebugOverlay] = {}
        self._render_order: List[str] = []
        self._screen_width = screen_width
        self._screen_height = screen_height
        self._global_enabled: bool = True
        self._statistics = OverlayStatistics()
        self._last_render_time: float = 0.0

    @property
    def screen_width(self) -> int:
        """Screen width in pixels."""
        return self._screen_width

    @screen_width.setter
    def screen_width(self, value: int) -> None:
        """Set screen width."""
        self._screen_width = value

    @property
    def screen_height(self) -> int:
        """Screen height in pixels."""
        return self._screen_height

    @screen_height.setter
    def screen_height(self, value: int) -> None:
        """Set screen height."""
        self._screen_height = value

    @property
    def global_enabled(self) -> bool:
        """Whether overlays are globally enabled."""
        return self._global_enabled

    @global_enabled.setter
    def global_enabled(self, value: bool) -> None:
        """Set global enabled state."""
        self._global_enabled = value

    @property
    def statistics(self) -> OverlayStatistics:
        """Current overlay statistics."""
        self._update_statistics()
        return self._statistics

    def _update_statistics(self) -> None:
        """Update overlay statistics."""
        self._statistics.total_overlays = len(self._overlays)
        self._statistics.enabled_overlays = sum(
            1 for o in self._overlays.values() if o.is_enabled
        )
        if self._statistics.total_renders > 0:
            self._statistics.average_render_time_ms = (
                self._statistics.total_render_time_ms / self._statistics.total_renders
            )

    def register(self, overlay: DebugOverlay) -> None:
        """Register an overlay.

        Args:
            overlay: Overlay to register.

        Raises:
            OverlayAlreadyExistsError: If an overlay with this name exists.
        """
        if overlay.name in self._overlays:
            raise OverlayAlreadyExistsError(overlay.name)

        self._overlays[overlay.name] = overlay
        self._update_render_order()
        logger.debug(f"Registered overlay: {overlay.name}")

    def unregister(self, name: str) -> bool:
        """Unregister an overlay.

        Args:
            name: Name of overlay to unregister.

        Returns:
            True if removed, False if not found.
        """
        if name in self._overlays:
            del self._overlays[name]
            self._update_render_order()
            logger.debug(f"Unregistered overlay: {name}")
            return True
        return False

    def get(self, name: str) -> Optional[DebugOverlay]:
        """Get an overlay by name.

        Args:
            name: Overlay name.

        Returns:
            Overlay or None if not found.
        """
        return self._overlays.get(name)

    def get_overlay(self, name: str) -> DebugOverlay:
        """Get an overlay by name (raises if not found).

        Args:
            name: Overlay name.

        Returns:
            The overlay.

        Raises:
            OverlayNotFoundError: If overlay not found.
        """
        overlay = self._overlays.get(name)
        if overlay is None:
            raise OverlayNotFoundError(name)
        return overlay

    def has_overlay(self, name: str) -> bool:
        """Check if an overlay is registered.

        Args:
            name: Overlay name.

        Returns:
            True if registered.
        """
        return name in self._overlays

    def get_all_overlays(self) -> List[DebugOverlay]:
        """Get all registered overlays.

        Returns:
            List of all overlays.
        """
        return list(self._overlays.values())

    def get_overlay_names(self) -> List[str]:
        """Get names of all registered overlays.

        Returns:
            List of overlay names.
        """
        return list(self._overlays.keys())

    def _update_render_order(self) -> None:
        """Update the rendering order based on overlay layers."""
        self._render_order = sorted(
            self._overlays.keys(),
            key=lambda n: self._overlays[n].config.layer.value,
        )

    def enable(self, name: str) -> bool:
        """Enable an overlay.

        Args:
            name: Overlay name.

        Returns:
            True if enabled, False if not found.
        """
        overlay = self._overlays.get(name)
        if overlay:
            overlay.is_enabled = True
            return True
        return False

    def disable(self, name: str) -> bool:
        """Disable an overlay.

        Args:
            name: Overlay name.

        Returns:
            True if disabled, False if not found.
        """
        overlay = self._overlays.get(name)
        if overlay:
            overlay.is_enabled = False
            return True
        return False

    def toggle(self, name: str) -> Optional[bool]:
        """Toggle an overlay.

        Args:
            name: Overlay name.

        Returns:
            New enabled state, or None if not found.
        """
        overlay = self._overlays.get(name)
        if overlay:
            return overlay.toggle()
        return None

    def enable_all(self) -> None:
        """Enable all overlays."""
        for overlay in self._overlays.values():
            overlay.is_enabled = True

    def disable_all(self) -> None:
        """Disable all overlays."""
        for overlay in self._overlays.values():
            overlay.is_enabled = False

    def toggle_global(self) -> bool:
        """Toggle global overlay visibility.

        Returns:
            New global enabled state.
        """
        self._global_enabled = not self._global_enabled
        return self._global_enabled

    def set_screen_size(self, width: int, height: int) -> None:
        """Set screen dimensions.

        Args:
            width: Screen width in pixels.
            height: Screen height in pixels.
        """
        self._screen_width = width
        self._screen_height = height

    def update(self, delta_time: float) -> None:
        """Update all enabled overlays.

        Args:
            delta_time: Time since last update in seconds.
        """
        if not self._global_enabled:
            return

        for overlay in self._overlays.values():
            if overlay.is_enabled:
                try:
                    overlay.update(delta_time)
                except Exception as e:
                    logger.error(f"Error updating overlay {overlay.name}: {e}")

    def render(self, surface: Any) -> None:
        """Render all enabled overlays.

        Args:
            surface: Pygame surface to render on.
        """
        if not self._global_enabled:
            return

        import time

        start_time = time.perf_counter()

        for name in self._render_order:
            overlay = self._overlays[name]
            if not overlay.is_enabled:
                continue

            try:
                # Calculate bounds
                content_width, content_height = overlay.get_content_size()
                bounds = overlay._calculate_bounds(
                    self._screen_width,
                    self._screen_height,
                    content_width,
                    content_height,
                )

                # Render
                overlay.render(surface, bounds)

            except Exception as e:
                logger.error(f"Error rendering overlay {name}: {e}")

        # Update statistics
        render_time = (time.perf_counter() - start_time) * 1000
        self._statistics.total_renders += 1
        self._statistics.total_render_time_ms += render_time
        self._statistics.last_render_time_ms = render_time


# =============================================================================
# Factory Functions
# =============================================================================


def create_default_overlays() -> List[DebugOverlay]:
    """Create the default set of debug overlays.

    Returns:
        List of default overlay instances.
    """
    return [
        FPSOverlay(
            config=OverlayConfig(
                position=OverlayPosition.TOP_LEFT,
                layer=OverlayLayer.INFO,
            )
        ),
        CollisionOverlay(
            config=OverlayConfig(
                position=OverlayPosition.TOP_RIGHT,
                layer=OverlayLayer.GAME_DEBUG,
            )
        ),
        EventLogOverlay(
            config=OverlayConfig(
                position=OverlayPosition.BOTTOM_LEFT,
                layer=OverlayLayer.INFO,
            )
        ),
        SessionInfoOverlay(
            config=OverlayConfig(
                position=OverlayPosition.TOP_RIGHT,
                offset_y=80,
                layer=OverlayLayer.INFO,
            )
        ),
    ]


def create_overlay_manager(
    screen_width: int = 1280,
    screen_height: int = 720,
    register_defaults: bool = True,
) -> OverlayManager:
    """Create an overlay manager with optional default overlays.

    Args:
        screen_width: Screen width in pixels.
        screen_height: Screen height in pixels.
        register_defaults: Whether to register default overlays.

    Returns:
        Configured OverlayManager instance.
    """
    manager = OverlayManager(
        screen_width=screen_width,
        screen_height=screen_height,
    )

    if register_defaults:
        for overlay in create_default_overlays():
            manager.register(overlay)

    return manager


def get_overlay_by_type(
    manager: OverlayManager,
    overlay_type: type,
) -> Optional[DebugOverlay]:
    """Get an overlay by its class type.

    Args:
        manager: Overlay manager to search.
        overlay_type: Class type to find.

    Returns:
        First overlay of the given type, or None.
    """
    for overlay in manager.get_all_overlays():
        if isinstance(overlay, overlay_type):
            return overlay
    return None
