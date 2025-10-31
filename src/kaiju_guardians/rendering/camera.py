"""
Camera System
Provides camera movement, following, and screen-to-world coordinate transformation.

Performance Targets:
- Transformation overhead < 0.1ms per frame
- Smooth following with configurable smoothing
- Support for zoom and rotation
"""

import logging
from enum import Enum
from typing import Optional, Tuple

import pygame

logger = logging.getLogger(__name__)


class CameraMode(Enum):
    """Camera operation modes."""

    FREE = "free"  # Manual camera control
    FOLLOW = "follow"  # Follow a target
    LOCKED = "locked"  # Camera position locked


class Camera:
    """
    2D camera system with following, zooming, and bounds.

    Features:
    - World to screen coordinate transformation
    - Target following with smoothing
    - Zoom support
    - Camera bounds/constraints
    - Shake effects

    Example:
        ```python
        camera = Camera(
            viewport_size=(1280, 720),
            world_bounds=(0, 0, 5000, 3000)
        )

        # Follow player
        camera.set_target(player.position)
        camera.set_mode(CameraMode.FOLLOW)

        # Update camera
        camera.update(delta_time)

        # Transform world to screen coordinates
        screen_pos = camera.world_to_screen(world_pos)
        ```
    """

    def __init__(
        self,
        viewport_size: Tuple[int, int],
        world_bounds: Optional[Tuple[int, int, int, int]] = None,
        zoom: float = 1.0,
        follow_smoothing: float = 0.1,
    ) -> None:
        """
        Initialize camera.

        Args:
            viewport_size: Size of viewport (width, height)
            world_bounds: World bounds (x, y, width, height) or None for unbounded
            zoom: Initial zoom level (1.0 = normal)
            follow_smoothing: Smoothing factor for following (0.0-1.0)
        """
        self.viewport_width, self.viewport_height = viewport_size
        self.world_bounds = world_bounds

        # Camera position (center of viewport in world coordinates)
        self._position: Tuple[float, float] = (
            self.viewport_width / 2,
            self.viewport_height / 2,
        )

        # Camera properties
        self._zoom: float = zoom
        self._rotation: float = 0.0

        # Following
        self._mode: CameraMode = CameraMode.FREE
        self._target_position: Optional[Tuple[float, float]] = None
        self._follow_smoothing: float = follow_smoothing

        # Camera shake
        self._shake_offset: Tuple[float, float] = (0.0, 0.0)
        self._shake_duration: float = 0.0
        self._shake_intensity: float = 0.0

        logger.info(
            f"Camera initialized: viewport={viewport_size}, "
            f"zoom={zoom}, smoothing={follow_smoothing}"
        )

    @property
    def position(self) -> Tuple[float, float]:
        """Current camera position (center of viewport)."""
        return self._position

    @property
    def zoom(self) -> float:
        """Current zoom level."""
        return self._zoom

    @property
    def mode(self) -> CameraMode:
        """Current camera mode."""
        return self._mode

    def set_position(self, position: Tuple[float, float]) -> None:
        """
        Set camera position directly.

        Args:
            position: New camera position (x, y)
        """
        self._position = self._clamp_position(position)
        logger.debug(f"Camera position set to {self._position}")

    def set_zoom(self, zoom: float) -> None:
        """
        Set camera zoom level.

        Args:
            zoom: Zoom level (1.0 = normal, >1.0 = zoomed in, <1.0 = zoomed out)
        """
        self._zoom = max(0.1, min(10.0, zoom))
        logger.debug(f"Camera zoom set to {self._zoom}")

    def set_mode(self, mode: CameraMode) -> None:
        """
        Set camera operation mode.

        Args:
            mode: Camera mode
        """
        self._mode = mode
        logger.debug(f"Camera mode set to {mode.value}")

    def set_target(self, target: Optional[Tuple[float, float]]) -> None:
        """
        Set target position for following.

        Args:
            target: Target position (x, y) or None
        """
        self._target_position = target

        if target and self._mode == CameraMode.FREE:
            self._mode = CameraMode.FOLLOW

    def set_world_bounds(self, bounds: Optional[Tuple[int, int, int, int]]) -> None:
        """
        Set world bounds for camera constraints.

        Args:
            bounds: World bounds (x, y, width, height) or None for unbounded
        """
        self.world_bounds = bounds

    def update(self, delta_time: float) -> None:
        """
        Update camera position and effects.

        Args:
            delta_time: Time since last update in seconds
        """
        # Update following
        if self._mode == CameraMode.FOLLOW and self._target_position:
            self._update_follow(delta_time)

        # Update shake
        if self._shake_duration > 0:
            self._update_shake(delta_time)

    def _update_follow(self, delta_time: float) -> None:
        """
        Update camera position to follow target.

        Args:
            delta_time: Time since last update
        """
        if not self._target_position:
            return

        target_x, target_y = self._target_position
        cam_x, cam_y = self._position

        # Calculate desired position (target at center)
        desired_x = target_x
        desired_y = target_y

        # Smooth interpolation
        lerp_factor = min(1.0, self._follow_smoothing * 60.0 * delta_time)

        new_x = cam_x + (desired_x - cam_x) * lerp_factor
        new_y = cam_y + (desired_y - cam_y) * lerp_factor

        # Apply position with clamping
        self._position = self._clamp_position((new_x, new_y))

    def _update_shake(self, delta_time: float) -> None:
        """
        Update camera shake effect.

        Args:
            delta_time: Time since last update
        """
        import random

        self._shake_duration -= delta_time

        if self._shake_duration <= 0:
            self._shake_offset = (0.0, 0.0)
            self._shake_duration = 0.0
        else:
            # Random offset based on intensity
            offset_x = random.uniform(-1, 1) * self._shake_intensity
            offset_y = random.uniform(-1, 1) * self._shake_intensity
            self._shake_offset = (offset_x, offset_y)

    def _clamp_position(self, position: Tuple[float, float]) -> Tuple[float, float]:
        """
        Clamp camera position to world bounds.

        Args:
            position: Desired position

        Returns:
            Clamped position
        """
        if not self.world_bounds:
            return position

        x, y = position
        bound_x, bound_y, bound_w, bound_h = self.world_bounds

        # Calculate visible area at current zoom
        visible_w = self.viewport_width / self._zoom
        visible_h = self.viewport_height / self._zoom

        # Clamp to bounds
        min_x = bound_x + visible_w / 2
        max_x = bound_x + bound_w - visible_w / 2
        min_y = bound_y + visible_h / 2
        max_y = bound_y + bound_h - visible_h / 2

        clamped_x = max(min_x, min(max_x, x))
        clamped_y = max(min_y, min(max_y, y))

        return (clamped_x, clamped_y)

    def world_to_screen(self, world_pos: Tuple[float, float]) -> Tuple[int, int]:
        """
        Convert world coordinates to screen coordinates.

        Args:
            world_pos: World position (x, y)

        Returns:
            Screen position (x, y)
        """
        world_x, world_y = world_pos
        cam_x, cam_y = self._position
        shake_x, shake_y = self._shake_offset

        # Apply camera transform
        screen_x = (world_x - cam_x) * self._zoom + self.viewport_width / 2 + shake_x
        screen_y = (world_y - cam_y) * self._zoom + self.viewport_height / 2 + shake_y

        return (int(screen_x), int(screen_y))

    def screen_to_world(self, screen_pos: Tuple[int, int]) -> Tuple[float, float]:
        """
        Convert screen coordinates to world coordinates.

        Args:
            screen_pos: Screen position (x, y)

        Returns:
            World position (x, y)
        """
        screen_x, screen_y = screen_pos
        cam_x, cam_y = self._position
        shake_x, shake_y = self._shake_offset

        # Reverse camera transform
        world_x = (screen_x - self.viewport_width / 2 - shake_x) / self._zoom + cam_x
        world_y = (screen_y - self.viewport_height / 2 - shake_y) / self._zoom + cam_y

        return (world_x, world_y)

    def get_offset(self) -> Tuple[int, int]:
        """
        Get camera offset for simple blitting.

        Returns:
            Offset (x, y) to apply to world positions
        """
        cam_x, cam_y = self._position
        shake_x, shake_y = self._shake_offset

        offset_x = int(-cam_x + self.viewport_width / 2 + shake_x)
        offset_y = int(-cam_y + self.viewport_height / 2 + shake_y)

        return (offset_x, offset_y)

    def get_visible_rect(self) -> pygame.Rect:
        """
        Get the visible world area as a rectangle.

        Returns:
            Pygame Rect representing visible world area
        """
        visible_w = self.viewport_width / self._zoom
        visible_h = self.viewport_height / self._zoom

        cam_x, cam_y = self._position

        rect_x = cam_x - visible_w / 2
        rect_y = cam_y - visible_h / 2

        return pygame.Rect(int(rect_x), int(rect_y), int(visible_w), int(visible_h))

    def is_visible(self, world_rect: pygame.Rect) -> bool:
        """
        Check if a world rectangle is visible.

        Args:
            world_rect: Rectangle in world coordinates

        Returns:
            True if rectangle is at least partially visible
        """
        visible_rect = self.get_visible_rect()
        return visible_rect.colliderect(world_rect)

    def shake(self, duration: float, intensity: float) -> None:
        """
        Apply camera shake effect.

        Args:
            duration: Shake duration in seconds
            intensity: Shake intensity in pixels
        """
        self._shake_duration = duration
        self._shake_intensity = intensity
        logger.debug(f"Camera shake: duration={duration}s, intensity={intensity}px")

    def move(self, delta: Tuple[float, float]) -> None:
        """
        Move camera by delta amount.

        Args:
            delta: Movement delta (dx, dy)
        """
        if self._mode != CameraMode.FREE:
            return

        x, y = self._position
        dx, dy = delta
        self._position = self._clamp_position((x + dx, y + dy))

    def zoom_in(self, amount: float = 0.1) -> None:
        """
        Zoom camera in.

        Args:
            amount: Zoom amount
        """
        self.set_zoom(self._zoom + amount)

    def zoom_out(self, amount: float = 0.1) -> None:
        """
        Zoom camera out.

        Args:
            amount: Zoom amount
        """
        self.set_zoom(self._zoom - amount)

    def reset(self) -> None:
        """Reset camera to default state."""
        self._position = (self.viewport_width / 2, self.viewport_height / 2)
        self._zoom = 1.0
        self._rotation = 0.0
        self._mode = CameraMode.FREE
        self._target_position = None
        self._shake_offset = (0.0, 0.0)
        self._shake_duration = 0.0
        logger.info("Camera reset to default state")
