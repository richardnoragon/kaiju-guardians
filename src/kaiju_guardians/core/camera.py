"""Camera system for zone exploration and following."""

import logging
from enum import Enum, auto
from typing import Optional, Tuple

import pygame

logger = logging.getLogger(__name__)


class CameraMode(Enum):
    """Camera following modes."""

    FREE = auto()  # Free camera, manual control
    FOLLOW = auto()  # Follow target with smooth interpolation
    LOCKED = auto()  # Locked to target, no interpolation


class Camera:
    """
    Camera system for zone exploration.

    Provides smooth following, bounds constraint, and zoom support.
    """

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        world_width: float = 3200,
        world_height: float = 2400,
    ):
        """
        Initialize camera.

        Args:
            screen_width: Screen width in pixels
            screen_height: Screen height in pixels
            world_width: World/zone width
            world_height: World/zone height
        """
        self._screen_width = screen_width
        self._screen_height = screen_height
        self._world_width = world_width
        self._world_height = world_height

        # Camera position (top-left corner of view)
        self._x = 0.0
        self._y = 0.0

        # Target to follow
        self._target_x: Optional[float] = None
        self._target_y: Optional[float] = None

        # Camera settings
        self._mode = CameraMode.FOLLOW
        self._zoom = 1.0
        self._follow_speed = 5.0  # Higher = faster following
        self._bounds_enabled = True

        # Camera shake
        self._shake_intensity = 0.0
        self._shake_duration = 0.0
        self._shake_time = 0.0

        logger.info("Camera initialized")

    def set_mode(self, mode: CameraMode) -> None:
        """Set camera following mode."""
        self._mode = mode
        logger.debug(f"Camera mode set to {mode.name}")

    def get_mode(self) -> CameraMode:
        """Get current camera mode."""
        return self._mode

    def set_target(self, x: Optional[float], y: Optional[float]) -> None:
        """Set the target position for the camera to follow."""
        self._target_x = x
        self._target_y = y

    def set_position(self, x: float, y: float) -> None:
        """Set camera position directly."""
        self._x = x
        self._y = y
        self._apply_bounds()

    def get_position(self) -> Tuple[float, float]:
        """Get camera position (top-left corner)."""
        return (self._x, self._y)

    def get_center(self) -> Tuple[float, float]:
        """Get camera center position."""
        return (
            self._x + self._screen_width / 2,
            self._y + self._screen_height / 2,
        )

    def set_zoom(self, zoom: float) -> None:
        """Set camera zoom level (0.1 - 10.0)."""
        self._zoom = max(0.1, min(10.0, zoom))

    def get_zoom(self) -> float:
        """Get current zoom level."""
        return self._zoom

    def set_bounds(self, width: float, height: float) -> None:
        """Set world bounds for camera constraint."""
        self._world_width = width
        self._world_height = height
        self._apply_bounds()

    def enable_bounds(self, enabled: bool) -> None:
        """Enable or disable bounds constraint."""
        self._bounds_enabled = enabled

    def shake(self, intensity: float, duration: float) -> None:
        """
        Trigger camera shake effect.

        Args:
            intensity: Shake intensity in pixels
            duration: Shake duration in seconds
        """
        self._shake_intensity = intensity
        self._shake_duration = duration
        self._shake_time = 0.0

    def update(self, delta_time: float) -> None:
        """Update camera position and effects."""
        if self._mode == CameraMode.FOLLOW and self._target_x is not None:
            self._update_follow(delta_time)
        elif self._mode == CameraMode.LOCKED and self._target_x is not None:
            self._update_locked()

        # Update camera shake
        if self._shake_time < self._shake_duration:
            self._shake_time += delta_time

        self._apply_bounds()

    def _update_follow(self, delta_time: float) -> None:
        """Update camera following with smooth interpolation."""
        if self._target_x is None or self._target_y is None:
            return

        # Calculate target camera position (center on target)
        target_cam_x = self._target_x - self._screen_width / 2
        target_cam_y = self._target_y - self._screen_height / 2

        # Smoothly interpolate towards target
        lerp_factor = min(1.0, self._follow_speed * delta_time)
        self._x += (target_cam_x - self._x) * lerp_factor
        self._y += (target_cam_y - self._y) * lerp_factor

    def _update_locked(self) -> None:
        """Update camera locked to target (no interpolation)."""
        if self._target_x is None or self._target_y is None:
            return

        self._x = self._target_x - self._screen_width / 2
        self._y = self._target_y - self._screen_height / 2

    def _apply_bounds(self) -> None:
        """Constrain camera to world bounds."""
        if not self._bounds_enabled:
            return

        # Clamp camera position to world bounds
        max_x = max(0, self._world_width - self._screen_width)
        max_y = max(0, self._world_height - self._screen_height)

        self._x = max(0, min(self._x, max_x))
        self._y = max(0, min(self._y, max_y))

    def get_offset(self) -> Tuple[float, float]:
        """
        Get camera offset for rendering.

        Returns:
            (x, y) offset to subtract from world coordinates
        """
        offset_x = self._x
        offset_y = self._y

        # Add shake effect
        if self._shake_time < self._shake_duration:
            import random

            progress = self._shake_time / self._shake_duration
            shake_factor = 1.0 - progress  # Decay over time
            offset_x += (
                random.uniform(-self._shake_intensity, self._shake_intensity)
                * shake_factor
            )
            offset_y += (
                random.uniform(-self._shake_intensity, self._shake_intensity)
                * shake_factor
            )

        return (offset_x, offset_y)

    def world_to_screen(self, world_x: float, world_y: float) -> Tuple[int, int]:
        """
        Convert world coordinates to screen coordinates.

        Args:
            world_x, world_y: World position

        Returns:
            (screen_x, screen_y) screen position
        """
        offset_x, offset_y = self.get_offset()
        screen_x = int((world_x - offset_x) * self._zoom)
        screen_y = int((world_y - offset_y) * self._zoom)
        return (screen_x, screen_y)

    def screen_to_world(self, screen_x: int, screen_y: int) -> Tuple[float, float]:
        """
        Convert screen coordinates to world coordinates.

        Args:
            screen_x, screen_y: Screen position

        Returns:
            (world_x, world_y) world position
        """
        offset_x, offset_y = self.get_offset()
        world_x = (screen_x / self._zoom) + offset_x
        world_y = (screen_y / self._zoom) + offset_y
        return (world_x, world_y)

    def is_visible(self, x: float, y: float, width: float, height: float) -> bool:
        """
        Check if a rectangular area is visible in camera view.

        Args:
            x, y: Top-left position of rectangle
            width, height: Size of rectangle

        Returns:
            True if any part of rectangle is visible
        """
        offset_x, offset_y = self.get_offset()

        # Camera view rectangle
        cam_rect = pygame.Rect(
            int(offset_x), int(offset_y), self._screen_width, self._screen_height
        )

        # Object rectangle
        obj_rect = pygame.Rect(int(x), int(y), int(width), int(height))

        return cam_rect.colliderect(obj_rect)
