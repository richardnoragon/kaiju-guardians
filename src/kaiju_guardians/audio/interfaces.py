#!/usr/bin/env python3
"""
Audio System Interfaces
Core interfaces for audio management in Kaiju Guardians.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import pygame


class AudioState(Enum):
    """Audio playback states."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    FADING_IN = "fading_in"
    FADING_OUT = "fading_out"


class SoundCategory(Enum):
    """Sound effect categories for organization and mixing."""

    MASTER = "master"
    MUSIC = "music"
    SFX = "sfx"
    AMBIENT = "ambient"
    UI = "ui"
    VOICE = "voice"
    CHARACTER = "character"
    COMBAT = "combat"
    PUZZLE = "puzzle"


@dataclass
class AudioConfig:
    """Configuration for audio system initialization."""

    # Pygame mixer settings
    frequency: int = 44100  # Sample rate in Hz
    size: int = -16  # Sample size in bits (negative = signed)
    channels: int = 2  # Audio channels: 1=Mono, 2=Stereo
    buffer_size: int = 512  # Buffer size for audio chunks

    # Channel allocation
    num_channels: int = 32  # Total mixer channels available
    reserved_music_channels: int = 2  # Channels reserved for music
    reserved_ambient_channels: int = 4  # Channels for ambient sounds

    # Volume settings (0.0 to 1.0)
    master_volume: float = 1.0
    music_volume: float = 0.7
    sfx_volume: float = 0.8
    ambient_volume: float = 0.5
    ui_volume: float = 0.9
    voice_volume: float = 1.0

    # Performance settings
    max_sound_cache_size: int = 100  # Maximum cached sound effects
    enable_spatial_audio: bool = True
    spatial_max_distance: float = 1000.0  # Maximum distance for 3D
    spatial_reference_distance: float = 100.0  # Reference distance

    # File format support
    supported_formats: Optional[List[str]] = None

    def __post_init__(self):
        """Initialize default supported formats."""
        if self.supported_formats is None:
            self.supported_formats = [".ogg", ".mp3", ".wav", ".flac"]


class ISoundEffect(ABC):
    """Interface for sound effect objects."""

    @abstractmethod
    def play(
        self,
        loops: int = 0,
        max_time: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
    ) -> Optional[pygame.mixer.Channel]:
        """
        Play the sound effect.

        Args:
            loops: Number of times to loop (-1 = infinite)
            max_time: Stop after this many milliseconds
            fade_ms: Fade in duration in milliseconds
            volume: Playback volume (0.0 to 1.0)

        Returns:
            Channel playing the sound, or None if failed
        """
        pass

    @abstractmethod
    def stop(self) -> None:
        """Stop all instances of this sound."""
        pass

    @abstractmethod
    def set_volume(self, volume: float) -> None:
        """
        Set the volume for this sound effect.

        Args:
            volume: Volume level (0.0 to 1.0)
        """
        pass

    @abstractmethod
    def get_volume(self) -> float:
        """Get the current volume level."""
        pass

    @property
    @abstractmethod
    def sound_id(self) -> str:
        """Get the unique sound ID."""
        pass

    @property
    @abstractmethod
    def category(self) -> SoundCategory:
        """Get the sound category."""
        pass

    @property
    @abstractmethod
    def is_loaded(self) -> bool:
        """Check if sound is loaded in memory."""
        pass


class IMusicTrack(ABC):
    """Interface for music track objects."""

    @abstractmethod
    def play(self, loops: int = -1, start_pos: float = 0.0, fade_ms: int = 0) -> bool:
        """
        Play the music track.

        Args:
            loops: Number of times to loop (-1 = infinite)
            start_pos: Starting position in seconds
            fade_ms: Fade in duration in milliseconds

        Returns:
            True if playback started successfully
        """
        pass

    @abstractmethod
    def stop(self, fade_ms: int = 0) -> None:
        """
        Stop music playback.

        Args:
            fade_ms: Fade out duration in milliseconds
        """
        pass

    @abstractmethod
    def pause(self) -> None:
        """Pause music playback."""
        pass

    @abstractmethod
    def unpause(self) -> None:
        """Resume paused music playback."""
        pass

    @abstractmethod
    def set_volume(self, volume: float) -> None:
        """
        Set the music volume.

        Args:
            volume: Volume level (0.0 to 1.0)
        """
        pass

    @abstractmethod
    def get_volume(self) -> float:
        """Get the current music volume."""
        pass

    @abstractmethod
    def get_position(self) -> float:
        """
        Get the current playback position.

        Returns:
            Position in seconds
        """
        pass

    @abstractmethod
    def set_position(self, position: float) -> None:
        """
        Set the playback position.

        Args:
            position: Position in seconds
        """
        pass

    @property
    @abstractmethod
    def track_id(self) -> str:
        """Get the unique track ID."""
        pass

    @property
    @abstractmethod
    def state(self) -> AudioState:
        """Get the current playback state."""
        pass

    @property
    @abstractmethod
    def duration(self) -> float:
        """Get the track duration in seconds."""
        pass


class IAudioChannel(ABC):
    """Interface for audio channel management."""

    @abstractmethod
    def play_sound(self, sound: ISoundEffect, loops: int = 0, fade_ms: int = 0) -> bool:
        """
        Play a sound on this channel.

        Args:
            sound: Sound effect to play
            loops: Number of times to loop
            fade_ms: Fade in duration

        Returns:
            True if sound started playing
        """
        pass

    @abstractmethod
    def stop(self, fade_ms: int = 0) -> None:
        """
        Stop channel playback.

        Args:
            fade_ms: Fade out duration in milliseconds
        """
        pass

    @abstractmethod
    def pause(self) -> None:
        """Pause channel playback."""
        pass

    @abstractmethod
    def unpause(self) -> None:
        """Resume paused channel."""
        pass

    @abstractmethod
    def set_volume(self, volume: float) -> None:
        """Set channel volume."""
        pass

    @abstractmethod
    def get_volume(self) -> float:
        """Get channel volume."""
        pass

    @property
    @abstractmethod
    def is_busy(self) -> bool:
        """Check if channel is currently playing."""
        pass

    @property
    @abstractmethod
    def channel_id(self) -> int:
        """Get the channel ID."""
        pass


class IAudioManager(ABC):
    """
    Core audio manager interface.

    The audio manager is the central hub for all audio operations,
    managing music, sound effects, channels, and spatial audio.
    """

    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialize the audio system.

        Returns:
            True if initialization successful
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the audio system and cleanup resources."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update the audio system.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    # Music management
    @abstractmethod
    def play_music(
        self,
        music_id: str,
        loops: int = -1,
        fade_ms: int = 0,
        start_pos: float = 0.0,
    ) -> bool:
        """
        Play background music.

        Args:
            music_id: Music track identifier
            loops: Number of loops (-1 = infinite)
            fade_ms: Fade in duration
            start_pos: Starting position in seconds

        Returns:
            True if music started playing
        """
        pass

    @abstractmethod
    def stop_music(self, fade_ms: int = 0) -> None:
        """
        Stop current music.

        Args:
            fade_ms: Fade out duration in milliseconds
        """
        pass

    @abstractmethod
    def pause_music(self) -> None:
        """Pause music playback."""
        pass

    @abstractmethod
    def unpause_music(self) -> None:
        """Resume paused music."""
        pass

    # Sound effect management
    @abstractmethod
    def play_sound(
        self,
        sound_id: str,
        loops: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
        position: Optional[Tuple[float, float]] = None,
    ) -> Optional[pygame.mixer.Channel]:
        """
        Play a sound effect.

        Args:
            sound_id: Sound effect identifier
            loops: Number of loops
            fade_ms: Fade in duration
            volume: Playback volume
            position: 2D position for spatial audio (x, y)

        Returns:
            Channel playing the sound, or None
        """
        pass

    @abstractmethod
    def stop_sound(self, sound_id: str) -> None:
        """
        Stop all instances of a sound.

        Args:
            sound_id: Sound effect identifier
        """
        pass

    @abstractmethod
    def stop_all_sounds(self) -> None:
        """Stop all playing sounds."""
        pass

    # Volume control
    @abstractmethod
    def set_master_volume(self, volume: float) -> None:
        """Set master volume (0.0 to 1.0)."""
        pass

    @abstractmethod
    def set_music_volume(self, volume: float) -> None:
        """Set music volume (0.0 to 1.0)."""
        pass

    @abstractmethod
    def set_sfx_volume(self, volume: float) -> None:
        """Set sound effects volume (0.0 to 1.0)."""
        pass

    @abstractmethod
    def set_category_volume(self, category: SoundCategory, volume: float) -> None:
        """
        Set volume for a sound category.

        Args:
            category: Sound category
            volume: Volume level (0.0 to 1.0)
        """
        pass

    @abstractmethod
    def get_master_volume(self) -> float:
        """Get master volume."""
        pass

    @abstractmethod
    def get_music_volume(self) -> float:
        """Get music volume."""
        pass

    @abstractmethod
    def get_sfx_volume(self) -> float:
        """Get sound effects volume."""
        pass

    @abstractmethod
    def get_category_volume(self, category: SoundCategory) -> float:
        """Get volume for a sound category."""
        pass

    # Asset management
    @abstractmethod
    def load_sound(self, sound_id: str, file_path: str) -> bool:
        """
        Load a sound effect into cache.

        Args:
            sound_id: Unique identifier
            file_path: Path to sound file

        Returns:
            True if loaded successfully
        """
        pass

    @abstractmethod
    def load_music(self, music_id: str, file_path: str) -> bool:
        """
        Load a music track.

        Args:
            music_id: Unique identifier
            file_path: Path to music file

        Returns:
            True if loaded successfully
        """
        pass

    @abstractmethod
    def unload_sound(self, sound_id: str) -> None:
        """Unload a sound effect from cache."""
        pass

    @abstractmethod
    def unload_music(self, music_id: str) -> None:
        """Unload a music track."""
        pass

    @abstractmethod
    def preload_sounds(self, sound_ids: List[str]) -> int:
        """
        Preload multiple sounds into cache.

        Args:
            sound_ids: List of sound identifiers to preload

        Returns:
            Number of sounds successfully preloaded
        """
        pass

    # State queries
    @abstractmethod
    def is_music_playing(self) -> bool:
        """Check if music is currently playing."""
        pass

    @abstractmethod
    def is_sound_playing(self, sound_id: str) -> bool:
        """Check if a specific sound is playing."""
        pass

    @abstractmethod
    def get_active_channels(self) -> int:
        """Get number of currently active channels."""
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """
        Get audio system statistics.

        Returns:
            Dictionary with performance and state information
        """
        pass

    @property
    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if audio system is initialized."""
        pass

    @property
    @abstractmethod
    def config(self) -> AudioConfig:
        """Get the audio configuration."""
        pass
