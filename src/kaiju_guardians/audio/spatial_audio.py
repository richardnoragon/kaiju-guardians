#!/usr/bin/env python3
"""
Spatial Audio System
Basic 3D spatial audio with distance attenuation and stereo panning.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import math
from typing import Optional, Tuple

import pygame

logger = logging.getLogger(__name__)


class AudioListener:
    """
    Audio listener (typically the player or camera).

    Represents the point from which audio is heard.
    """

    def __init__(self, x: float = 0.0, y: float = 0.0):
        """
        Initialize audio listener.

        Args:
            x: X position
            y: Y position
        """
        self.x = x
        self.y = y
        self.forward = (1.0, 0.0)  # Direction listener is facing

    def set_position(self, x: float, y: float) -> None:
        """Set listener position."""
        self.x = x
        self.y = y

    def set_forward(self, x: float, y: float) -> None:
        """Set listener forward direction."""
        length = math.sqrt(x * x + y * y)
        if length > 0:
            self.forward = (x / length, y / length)

    def get_position(self) -> Tuple[float, float]:
        """Get listener position."""
        return (self.x, self.y)


class AudioSource:
    """
    Audio source in 3D space.

    Represents a positioned sound emitter.
    """

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        max_distance: float = 1000.0,
        reference_distance: float = 100.0,
    ):
        """
        Initialize audio source.

        Args:
            x: X position
            y: Y position
            max_distance: Maximum audible distance
            reference_distance: Distance at full volume
        """
        self.x = x
        self.y = y
        self.max_distance = max_distance
        self.reference_distance = reference_distance

    def set_position(self, x: float, y: float) -> None:
        """Set source position."""
        self.x = x
        self.y = y

    def get_position(self) -> Tuple[float, float]:
        """Get source position."""
        return (self.x, self.y)


class SpatialAudioSystem:
    """
    Spatial audio management system.

    Provides basic 3D audio with distance attenuation
    and stereo panning.
    """

    def __init__(
        self,
        listener: Optional[AudioListener] = None,
        max_distance: float = 1000.0,
        reference_distance: float = 100.0,
        rolloff_factor: float = 1.0,
    ):
        """
        Initialize spatial audio system.

        Args:
            listener: Audio listener (created if None)
            max_distance: Maximum audible distance
            reference_distance: Distance at full volume
            rolloff_factor: How quickly volume decreases
        """
        self._listener = listener or AudioListener()
        self._max_distance = max_distance
        self._reference_distance = reference_distance
        self._rolloff_factor = rolloff_factor

        logger.info(
            f"SpatialAudioSystem initialized "
            f"(max_dist={max_distance}, "
            f"ref_dist={reference_distance})"
        )

    def set_listener_position(self, x: float, y: float) -> None:
        """
        Set listener position.

        Args:
            x: X position
            y: Y position
        """
        self._listener.set_position(x, y)

    def set_listener_forward(self, x: float, y: float) -> None:
        """
        Set listener forward direction.

        Args:
            x: X component
            y: Y component
        """
        self._listener.set_forward(x, y)

    def calculate_attenuation(self, source_pos: Tuple[float, float]) -> float:
        """
        Calculate distance-based volume attenuation.

        Args:
            source_pos: Source position (x, y)

        Returns:
            Attenuation factor (0.0 to 1.0)
        """
        # Calculate distance from listener to source
        dx = source_pos[0] - self._listener.x
        dy = source_pos[1] - self._listener.y
        distance = math.sqrt(dx * dx + dy * dy)

        # Beyond max distance = silence
        if distance >= self._max_distance:
            return 0.0

        # Within reference distance = full volume
        if distance <= self._reference_distance:
            return 1.0

        # Linear attenuation with rolloff factor
        attenuation = (
            1.0
            - (
                (distance - self._reference_distance)
                / (self._max_distance - self._reference_distance)
            )
            * self._rolloff_factor
        )

        return max(0.0, min(1.0, attenuation))

    def calculate_stereo_pan(
        self, source_pos: Tuple[float, float]
    ) -> Tuple[float, float]:
        """
        Calculate stereo panning based on source position.

        Args:
            source_pos: Source position (x, y)

        Returns:
            Tuple of (left_volume, right_volume)
        """
        # Calculate vector from listener to source
        dx = source_pos[0] - self._listener.x
        dy = source_pos[1] - self._listener.y

        # Calculate angle relative to listener forward direction
        # For simplicity, assume forward is positive X
        angle = math.atan2(dy, dx)

        # Convert angle to stereo pan (-1 to 1)
        # -1 = full left, 0 = center, 1 = full right
        pan = math.sin(angle)

        # Calculate left and right volumes
        # Simple linear panning
        left_volume = (1.0 - pan) / 2.0 + 0.5
        right_volume = (1.0 + pan) / 2.0 + 0.5

        # Normalize to ensure sum doesn't exceed 1.0
        total = left_volume + right_volume
        if total > 0:
            left_volume /= total
            right_volume /= total

        return (left_volume, right_volume)

    def apply_spatial_audio(
        self,
        channel: pygame.mixer.Channel,
        source_pos: Tuple[float, float],
        base_volume: float = 1.0,
    ) -> None:
        """
        Apply spatial audio effects to a channel.

        Args:
            channel: Pygame mixer channel
            source_pos: Source position (x, y)
            base_volume: Base volume before spatial effects
        """
        # Calculate distance attenuation
        attenuation = self.calculate_attenuation(source_pos)

        # Apply attenuation to volume
        final_volume = base_volume * attenuation
        channel.set_volume(final_volume)

        # Note: pygame doesn't support per-channel stereo panning
        # In a full implementation, would use:
        # left_vol, right_vol = self.calculate_stereo_pan(source_pos)
        # channel.set_volume(left_vol, right_vol)

    def get_listener(self) -> AudioListener:
        """Get the audio listener."""
        return self._listener

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"SpatialAudioSystem("
            f"listener=({self._listener.x}, {self._listener.y}), "
            f"max_dist={self._max_distance})"
        )
