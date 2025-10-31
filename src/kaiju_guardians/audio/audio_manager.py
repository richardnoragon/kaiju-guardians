#!/usr/bin/env python3
"""
Audio Manager Implementation
Central audio management system for Kaiju Guardians.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import pygame

from .interfaces import (
    AudioConfig,
    AudioState,
    IAudioManager,
    IMusicTrack,
    ISoundEffect,
    SoundCategory,
)
from .music_system import MusicSystem
from .sound_effect_system import SoundEffect, SoundEffectSystem

logger = logging.getLogger(__name__)


class AudioManager(IAudioManager):
    """
    Central audio management system.

    Manages all audio operations including music, sound effects,
    volume control, and spatial audio integration.
    """

    def __init__(self, config: Optional[AudioConfig] = None):
        """
        Initialize the audio manager.

        Args:
            config: Audio configuration (uses defaults if None)
        """
        self._config = config or AudioConfig()
        self._initialized = False

        # Volume controls
        self._master_volume = self._config.master_volume
        self._category_volumes: Dict[SoundCategory, float] = {
            SoundCategory.MASTER: self._config.master_volume,
            SoundCategory.MUSIC: self._config.music_volume,
            SoundCategory.SFX: self._config.sfx_volume,
            SoundCategory.AMBIENT: self._config.ambient_volume,
            SoundCategory.UI: self._config.ui_volume,
            SoundCategory.VOICE: self._config.voice_volume,
            SoundCategory.CHARACTER: self._config.sfx_volume,
            SoundCategory.COMBAT: self._config.sfx_volume,
            SoundCategory.PUZZLE: self._config.sfx_volume,
        }

        # Subsystems
        self._sound_system: Optional[SoundEffectSystem] = None
        self._music_system: Optional[MusicSystem] = None

        # Statistics
        self._stats = {
            "sounds_played": 0,
            "music_tracks_played": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "active_channels": 0,
            "total_update_time": 0.0,
            "update_count": 0,
        }

        logger.info(
            "AudioManager created with config: "
            f"{self._config.frequency}Hz, "
            f"{self._config.channels}ch, "
            f"{self._config.num_channels} mixer channels"
        )

    def initialize(self) -> bool:
        """
        Initialize the audio system.

        Returns:
            True if initialization successful
        """
        if self._initialized:
            logger.warning("AudioManager already initialized")
            return True

        try:
            # Initialize pygame mixer
            pygame.mixer.pre_init(
                frequency=self._config.frequency,
                size=self._config.size,
                channels=self._config.channels,
                buffer=self._config.buffer_size,
            )
            pygame.mixer.init()

            # Set number of channels
            pygame.mixer.set_num_channels(self._config.num_channels)

            # Reserve channels for music and ambient
            if self._config.reserved_music_channels > 0:
                pygame.mixer.set_reserved(self._config.reserved_music_channels)

            # Initialize subsystems
            self._sound_system = SoundEffectSystem(
                max_cache_size=self._config.max_sound_cache_size
            )
            self._music_system = MusicSystem()

            self._initialized = True
            logger.info("AudioManager initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize AudioManager: {e}")
            self._initialized = False
            return False

    def shutdown(self) -> None:
        """Shutdown the audio system and cleanup resources."""
        if not self._initialized:
            return

        logger.info("Shutting down AudioManager")

        try:
            # Stop all audio
            self.stop_music()
            self.stop_all_sounds()

            # Cleanup subsystems
            if self._sound_system:
                self._sound_system.clear_cache()
            if self._music_system:
                self._music_system.clear_tracks()

            # Quit pygame mixer
            pygame.mixer.quit()

            self._initialized = False
            logger.info("AudioManager shutdown complete")

        except Exception as e:
            logger.error(f"Error during AudioManager shutdown: {e}")

    def update(self, delta_time: float) -> None:
        """
        Update the audio system.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        if not self._initialized:
            return

        import time

        start_time = time.time()

        # Update subsystems
        if self._music_system:
            self._music_system.update(delta_time)

        # Update statistics
        self._stats["active_channels"] = self.get_active_channels()
        self._stats["update_count"] += 1

        elapsed = time.time() - start_time
        self._stats["total_update_time"] += elapsed

    # Music management
    def play_music(
        self,
        music_id: str,
        loops: int = -1,
        fade_ms: int = 0,
        start_pos: float = 0.0,
    ) -> bool:
        """Play background music."""
        if not self._initialized or not self._music_system:
            logger.warning("Cannot play music: system not initialized")
            return False

        try:
            success = self._music_system.play_track(music_id, loops, start_pos, fade_ms)
            if success:
                self._stats["music_tracks_played"] += 1
                logger.debug(f"Playing music: {music_id}")
            return success

        except Exception as e:
            logger.error(f"Error playing music {music_id}: {e}")
            return False

    def stop_music(self, fade_ms: int = 0) -> None:
        """Stop current music."""
        if self._music_system:
            self._music_system.stop(fade_ms)
            logger.debug("Music stopped")

    def pause_music(self) -> None:
        """Pause music playback."""
        if self._music_system:
            self._music_system.pause()
            logger.debug("Music paused")

    def unpause_music(self) -> None:
        """Resume paused music."""
        if self._music_system:
            self._music_system.unpause()
            logger.debug("Music unpaused")

    # Sound effect management
    def play_sound(
        self,
        sound_id: str,
        loops: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
        position: Optional[Tuple[float, float]] = None,
    ) -> Optional[pygame.mixer.Channel]:
        """Play a sound effect."""
        if not self._initialized or not self._sound_system:
            logger.warning("Cannot play sound: system not initialized")
            return None

        try:
            # Get or create sound effect
            sound = self._sound_system.get_sound(sound_id)
            if not sound:
                logger.warning(f"Sound not found: {sound_id}")
                self._stats["cache_misses"] += 1
                return None

            self._stats["cache_hits"] += 1

            # Apply category volume
            category = sound.category
            cat_volume = self._category_volumes.get(category, 1.0)
            final_volume = volume * cat_volume * self._master_volume

            # Play sound
            channel = sound.play(loops=loops, fade_ms=fade_ms, volume=final_volume)

            if channel:
                self._stats["sounds_played"] += 1
                logger.debug(
                    f"Playing sound: {sound_id} " f"(volume={final_volume:.2f})"
                )

                # Apply spatial audio if position provided
                if position and self._config.enable_spatial_audio:
                    self._apply_spatial_audio(channel, position)

            return channel

        except Exception as e:
            logger.error(f"Error playing sound {sound_id}: {e}")
            return None

    def stop_sound(self, sound_id: str) -> None:
        """Stop all instances of a sound."""
        if not self._sound_system:
            return

        sound = self._sound_system.get_sound(sound_id)
        if sound:
            sound.stop()
            logger.debug(f"Stopped sound: {sound_id}")

    def stop_all_sounds(self) -> None:
        """Stop all playing sounds."""
        pygame.mixer.stop()
        logger.debug("Stopped all sounds")

    # Volume control
    def set_master_volume(self, volume: float) -> None:
        """Set master volume (0.0 to 1.0)."""
        self._master_volume = max(0.0, min(1.0, volume))
        self._category_volumes[SoundCategory.MASTER] = self._master_volume
        logger.debug(f"Master volume set to {self._master_volume:.2f}")

    def set_music_volume(self, volume: float) -> None:
        """Set music volume (0.0 to 1.0)."""
        volume = max(0.0, min(1.0, volume))
        self._category_volumes[SoundCategory.MUSIC] = volume

        if self._music_system:
            final_volume = volume * self._master_volume
            self._music_system.set_volume(final_volume)

        logger.debug(f"Music volume set to {volume:.2f}")

    def set_sfx_volume(self, volume: float) -> None:
        """Set sound effects volume (0.0 to 1.0)."""
        volume = max(0.0, min(1.0, volume))
        self._category_volumes[SoundCategory.SFX] = volume
        logger.debug(f"SFX volume set to {volume:.2f}")

    def set_category_volume(self, category: SoundCategory, volume: float) -> None:
        """Set volume for a sound category."""
        volume = max(0.0, min(1.0, volume))
        self._category_volumes[category] = volume
        logger.debug(f"{category.value} volume set to {volume:.2f}")

    def get_master_volume(self) -> float:
        """Get master volume."""
        return self._master_volume

    def get_music_volume(self) -> float:
        """Get music volume."""
        return self._category_volumes.get(SoundCategory.MUSIC, 0.7)

    def get_sfx_volume(self) -> float:
        """Get sound effects volume."""
        return self._category_volumes.get(SoundCategory.SFX, 0.8)

    def get_category_volume(self, category: SoundCategory) -> float:
        """Get volume for a sound category."""
        return self._category_volumes.get(category, 1.0)

    # Asset management
    def load_sound(self, sound_id: str, file_path: str) -> bool:
        """Load a sound effect into cache."""
        if not self._initialized or not self._sound_system:
            logger.warning("Cannot load sound: system not initialized")
            return False

        try:
            if not os.path.exists(file_path):
                logger.error(f"Sound file not found: {file_path}")
                return False

            success = self._sound_system.load_sound(sound_id, file_path)
            if success:
                logger.info(f"Loaded sound: {sound_id} from {file_path}")
            return success

        except Exception as e:
            logger.error(f"Error loading sound {sound_id}: {e}")
            return False

    def load_music(self, music_id: str, file_path: str) -> bool:
        """Load a music track."""
        if not self._initialized or not self._music_system:
            logger.warning("Cannot load music: system not initialized")
            return False

        try:
            if not os.path.exists(file_path):
                logger.error(f"Music file not found: {file_path}")
                return False

            success = self._music_system.load_track(music_id, file_path)
            if success:
                logger.info(f"Loaded music: {music_id} from {file_path}")
            return success

        except Exception as e:
            logger.error(f"Error loading music {music_id}: {e}")
            return False

    def unload_sound(self, sound_id: str) -> None:
        """Unload a sound effect from cache."""
        if self._sound_system:
            self._sound_system.unload_sound(sound_id)
            logger.debug(f"Unloaded sound: {sound_id}")

    def unload_music(self, music_id: str) -> None:
        """Unload a music track."""
        if self._music_system:
            self._music_system.unload_track(music_id)
            logger.debug(f"Unloaded music: {music_id}")

    def preload_sounds(self, sound_ids: List[str]) -> int:
        """Preload multiple sounds into cache."""
        if not self._sound_system:
            return 0

        loaded_count = 0
        for sound_id in sound_ids:
            sound = self._sound_system.get_sound(sound_id)
            if sound and sound.is_loaded:
                loaded_count += 1

        logger.info(f"Preloaded {loaded_count}/{len(sound_ids)} sounds")
        return loaded_count

    # State queries
    def is_music_playing(self) -> bool:
        """Check if music is currently playing."""
        return pygame.mixer.music.get_busy()

    def is_sound_playing(self, sound_id: str) -> bool:
        """Check if a specific sound is playing."""
        if not self._sound_system:
            return False

        sound = self._sound_system.get_sound(sound_id)
        if not sound:
            return False

        # Check all channels for this sound
        for i in range(pygame.mixer.get_num_channels()):
            channel = pygame.mixer.Channel(i)
            if channel.get_busy():
                # Note: pygame doesn't easily allow checking which
                # sound is on a channel, so this is approximate
                return True

        return False

    def get_active_channels(self) -> int:
        """Get number of currently active channels."""
        count = 0
        for i in range(pygame.mixer.get_num_channels()):
            if pygame.mixer.Channel(i).get_busy():
                count += 1
        return count

    def get_stats(self) -> Dict[str, Any]:
        """Get audio system statistics."""
        stats = self._stats.copy()

        # Add current state
        stats["is_initialized"] = self._initialized
        stats["music_playing"] = self.is_music_playing()
        stats["num_channels"] = pygame.mixer.get_num_channels()

        # Calculate average update time
        if stats["update_count"] > 0:
            avg_update = stats["total_update_time"] / stats["update_count"]
            stats["avg_update_time_ms"] = avg_update * 1000

        # Add cache statistics
        if self._sound_system:
            stats["cached_sounds"] = len(self._sound_system._sound_cache)

        return stats

    @property
    def is_initialized(self) -> bool:
        """Check if audio system is initialized."""
        return self._initialized

    @property
    def config(self) -> AudioConfig:
        """Get the audio configuration."""
        return self._config

    def _apply_spatial_audio(
        self, channel: pygame.mixer.Channel, position: Tuple[float, float]
    ) -> None:
        """
        Apply spatial audio effects to a channel.

        Args:
            channel: Channel to apply effects to
            position: 2D position (x, y)
        """
        # This is a basic implementation
        # In a full spatial audio system, this would calculate
        # volume attenuation and stereo panning based on
        # listener position and distance

        # For now, just apply simple distance attenuation
        # Assuming listener at (0, 0)
        distance = (position[0] ** 2 + position[1] ** 2) ** 0.5

        if distance > self._config.spatial_max_distance:
            channel.set_volume(0.0)
            return

        # Linear attenuation based on reference distance
        if distance <= self._config.spatial_reference_distance:
            attenuation = 1.0
        else:
            attenuation = self._config.spatial_reference_distance / distance
            attenuation = max(0.0, min(1.0, attenuation))

        current_volume = channel.get_volume()
        channel.set_volume(current_volume * attenuation)
