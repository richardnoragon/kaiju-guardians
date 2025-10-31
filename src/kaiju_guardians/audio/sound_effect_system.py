#!/usr/bin/env python3
"""
Sound Effect System
Manages sound effect loading, caching, and playback.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
from pathlib import Path
from typing import Dict, Optional

import pygame

from .interfaces import ISoundEffect, SoundCategory

logger = logging.getLogger(__name__)


class SoundEffect(ISoundEffect):
    """Implementation of sound effect."""

    def __init__(
        self,
        sound_id: str,
        sound: pygame.mixer.Sound,
        category: SoundCategory = SoundCategory.SFX,
    ):
        """
        Initialize sound effect.

        Args:
            sound_id: Unique identifier
            sound: Pygame Sound object
            category: Sound category
        """
        self._sound_id = sound_id
        self._sound = sound
        self._category = category
        self._base_volume = 1.0

    def play(
        self,
        loops: int = 0,
        max_time: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
    ) -> Optional[pygame.mixer.Channel]:
        """Play the sound effect."""
        try:
            # Set volume
            self._sound.set_volume(volume * self._base_volume)

            # Play sound
            channel = self._sound.play(loops=loops, maxtime=max_time, fade_ms=fade_ms)
            return channel

        except Exception as e:
            logger.error(f"Error playing sound {self._sound_id}: {e}")
            return None

    def stop(self) -> None:
        """Stop all instances of this sound."""
        self._sound.stop()

    def set_volume(self, volume: float) -> None:
        """Set the volume for this sound effect."""
        self._base_volume = max(0.0, min(1.0, volume))
        self._sound.set_volume(self._base_volume)

    def get_volume(self) -> float:
        """Get the current volume level."""
        return self._sound.get_volume()

    @property
    def sound_id(self) -> str:
        """Get the unique sound ID."""
        return self._sound_id

    @property
    def category(self) -> SoundCategory:
        """Get the sound category."""
        return self._category

    @property
    def is_loaded(self) -> bool:
        """Check if sound is loaded in memory."""
        return self._sound is not None

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"SoundEffect(id='{self._sound_id}', " f"category={self._category.value})"
        )


class SoundEffectSystem:
    """
    Sound effect management system.

    Handles loading, caching, and playback of sound effects
    with category-based organization.
    """

    def __init__(self, max_cache_size: int = 100):
        """
        Initialize sound effect system.

        Args:
            max_cache_size: Maximum number of cached sounds
        """
        self._max_cache_size = max_cache_size
        self._sound_cache: Dict[str, SoundEffect] = {}
        self._sound_paths: Dict[str, str] = {}
        self._sound_categories: Dict[str, SoundCategory] = {}

        logger.info(f"SoundEffectSystem initialized " f"(max cache: {max_cache_size})")

    def load_sound(
        self,
        sound_id: str,
        file_path: str,
        category: SoundCategory = SoundCategory.SFX,
    ) -> bool:
        """
        Load a sound effect.

        Args:
            sound_id: Unique identifier
            file_path: Path to sound file
            category: Sound category

        Returns:
            True if loaded successfully
        """
        try:
            # Check cache size
            if (
                len(self._sound_cache) >= self._max_cache_size
                and sound_id not in self._sound_cache
            ):
                logger.warning(
                    f"Sound cache full ({self._max_cache_size}), "
                    "removing oldest entry"
                )
                self._evict_oldest()

            # Load sound
            sound = pygame.mixer.Sound(file_path)
            sound_effect = SoundEffect(sound_id, sound, category)

            # Cache sound
            self._sound_cache[sound_id] = sound_effect
            self._sound_paths[sound_id] = file_path
            self._sound_categories[sound_id] = category

            logger.debug(f"Loaded sound: {sound_id} ({category.value})")
            return True

        except Exception as e:
            logger.error(f"Failed to load sound {sound_id}: {e}")
            return False

    def unload_sound(self, sound_id: str) -> None:
        """
        Unload a sound effect from cache.

        Args:
            sound_id: Sound identifier
        """
        if sound_id in self._sound_cache:
            del self._sound_cache[sound_id]
            self._sound_paths.pop(sound_id, None)
            self._sound_categories.pop(sound_id, None)
            logger.debug(f"Unloaded sound: {sound_id}")

    def get_sound(self, sound_id: str) -> Optional[SoundEffect]:
        """
        Get a sound effect.

        Args:
            sound_id: Sound identifier

        Returns:
            SoundEffect instance or None if not found
        """
        # Check cache first
        if sound_id in self._sound_cache:
            return self._sound_cache[sound_id]

        # Try to load from stored path
        if sound_id in self._sound_paths:
            file_path = self._sound_paths[sound_id]
            category = self._sound_categories.get(sound_id, SoundCategory.SFX)
            if self.load_sound(sound_id, file_path, category):
                return self._sound_cache[sound_id]

        logger.warning(f"Sound not found: {sound_id}")
        return None

    def reload_sound(self, sound_id: str) -> bool:
        """
        Reload a sound effect from disk.

        Args:
            sound_id: Sound identifier

        Returns:
            True if reloaded successfully
        """
        if sound_id not in self._sound_paths:
            logger.warning(f"Cannot reload sound {sound_id}: path unknown")
            return False

        file_path = self._sound_paths[sound_id]
        category = self._sound_categories.get(sound_id, SoundCategory.SFX)

        # Unload and reload
        self.unload_sound(sound_id)
        return self.load_sound(sound_id, file_path, category)

    def clear_cache(self) -> None:
        """Clear all cached sounds."""
        self._sound_cache.clear()
        logger.info("Sound cache cleared")

    def get_cached_sounds(self) -> Dict[str, SoundEffect]:
        """Get all cached sounds."""
        return self._sound_cache.copy()

    def get_cache_size(self) -> int:
        """Get current cache size."""
        return len(self._sound_cache)

    def is_sound_cached(self, sound_id: str) -> bool:
        """Check if a sound is cached."""
        return sound_id in self._sound_cache

    def preload_sounds_from_directory(
        self,
        directory: str,
        category: SoundCategory = SoundCategory.SFX,
        recursive: bool = False,
    ) -> int:
        """
        Preload all sounds from a directory.

        Args:
            directory: Directory path
            category: Sound category for all sounds
            recursive: Whether to search subdirectories

        Returns:
            Number of sounds loaded
        """
        path = Path(directory)
        if not path.exists() or not path.is_dir():
            logger.error(f"Directory not found: {directory}")
            return 0

        loaded_count = 0
        pattern = "**/*" if recursive else "*"

        for file_path in path.glob(pattern):
            if file_path.is_file():
                # Check if supported audio format
                ext = file_path.suffix.lower()
                if ext in [".ogg", ".wav", ".mp3", ".flac"]:
                    sound_id = file_path.stem
                    if self.load_sound(sound_id, str(file_path), category):
                        loaded_count += 1

        logger.info(f"Preloaded {loaded_count} sounds from {directory}")
        return loaded_count

    def _evict_oldest(self) -> None:
        """Evict the oldest sound from cache."""
        if not self._sound_cache:
            return

        # For simplicity, just remove the first item
        # In production, could track access times for LRU
        oldest_id = next(iter(self._sound_cache))
        self.unload_sound(oldest_id)
        logger.debug(f"Evicted sound from cache: {oldest_id}")

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"SoundEffectSystem("
            f"cached={len(self._sound_cache)}/{self._max_cache_size})"
        )
