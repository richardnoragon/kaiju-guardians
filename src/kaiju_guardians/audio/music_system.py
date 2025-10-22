#!/usr/bin/env python3
"""
Music System
Manages music track loading, playback, and crossfading.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
from typing import Dict, List, Optional

import pygame

from .interfaces import AudioState, IMusicTrack

logger = logging.getLogger(__name__)


class MusicTrack(IMusicTrack):
    """Implementation of music track."""

    def __init__(self, track_id: str, file_path: str):
        """
        Initialize music track.

        Args:
            track_id: Unique identifier
            file_path: Path to music file
        """
        self._track_id = track_id
        self._file_path = file_path
        self._state = AudioState.STOPPED
        self._volume = 1.0
        self._duration = 0.0

        # Try to load music to get duration
        try:
            pygame.mixer.music.load(file_path)
            # Note: pygame doesn't provide easy duration access
            # Would need additional library like mutagen for this
            self._duration = 0.0
        except Exception as e:
            logger.error(f"Error loading music track: {e}")

    def play(self, loops: int = -1, start_pos: float = 0.0, fade_ms: int = 0) -> bool:
        """Play the music track."""
        try:
            # Load music
            pygame.mixer.music.load(self._file_path)

            # Set volume
            pygame.mixer.music.set_volume(self._volume)

            # Start playback
            if fade_ms > 0:
                pygame.mixer.music.play(loops, 0, fade_ms)
            else:
                pygame.mixer.music.play(loops, start_pos)

            self._state = AudioState.PLAYING
            logger.debug(f"Playing music track: {self._track_id}")
            return True

        except Exception as e:
            logger.error(f"Error playing music {self._track_id}: {e}")
            self._state = AudioState.STOPPED
            return False

    def stop(self, fade_ms: int = 0) -> None:
        """Stop music playback."""
        if fade_ms > 0:
            pygame.mixer.music.fadeout(fade_ms)
        else:
            pygame.mixer.music.stop()
        self._state = AudioState.STOPPED
        logger.debug(f"Stopped music track: {self._track_id}")

    def pause(self) -> None:
        """Pause music playback."""
        pygame.mixer.music.pause()
        self._state = AudioState.PAUSED
        logger.debug(f"Paused music track: {self._track_id}")

    def unpause(self) -> None:
        """Resume paused music playback."""
        pygame.mixer.music.unpause()
        self._state = AudioState.PLAYING
        logger.debug(f"Unpaused music track: {self._track_id}")

    def set_volume(self, volume: float) -> None:
        """Set the music volume."""
        self._volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self._volume)

    def get_volume(self) -> float:
        """Get the current music volume."""
        return pygame.mixer.music.get_volume()

    def get_position(self) -> float:
        """Get the current playback position in seconds."""
        # pygame.mixer.music.get_pos() returns milliseconds
        pos_ms = pygame.mixer.music.get_pos()
        return pos_ms / 1000.0 if pos_ms >= 0 else 0.0

    def set_position(self, position: float) -> None:
        """Set the playback position."""
        # pygame doesn't support direct position setting easily
        # Would need to stop and restart with start_pos
        try:
            pygame.mixer.music.set_pos(position)
        except Exception as e:
            logger.warning(f"Could not set position: {e}")

    @property
    def track_id(self) -> str:
        """Get the unique track ID."""
        return self._track_id

    @property
    def state(self) -> AudioState:
        """Get the current playback state."""
        # Update state based on pygame status
        if pygame.mixer.music.get_busy():
            if self._state == AudioState.PAUSED:
                return AudioState.PAUSED
            return AudioState.PLAYING
        return AudioState.STOPPED

    @property
    def duration(self) -> float:
        """Get the track duration in seconds."""
        return self._duration

    def __repr__(self) -> str:
        """String representation."""
        return f"MusicTrack(id='{self._track_id}', " f"state={self._state.value})"


class MusicSystem:
    """
    Music management system.

    Handles music track loading, playback, crossfading,
    and playlist management.
    """

    def __init__(self):
        """Initialize music system."""
        self._tracks: Dict[str, MusicTrack] = {}
        self._current_track: Optional[MusicTrack] = None
        self._next_track: Optional[MusicTrack] = None
        self._crossfade_duration: float = 0.0
        self._crossfade_elapsed: float = 0.0
        self._is_crossfading: bool = False
        self._playlist: List[str] = []
        self._playlist_index: int = 0
        self._playlist_repeat: bool = False

        logger.info("MusicSystem initialized")

    def load_track(self, track_id: str, file_path: str) -> bool:
        """
        Load a music track.

        Args:
            track_id: Unique identifier
            file_path: Path to music file

        Returns:
            True if loaded successfully
        """
        try:
            track = MusicTrack(track_id, file_path)
            self._tracks[track_id] = track
            logger.info(f"Loaded music track: {track_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to load music track {track_id}: {e}")
            return False

    def unload_track(self, track_id: str) -> None:
        """Unload a music track."""
        if track_id in self._tracks:
            # Stop if currently playing
            if self._current_track and self._current_track.track_id == track_id:
                self.stop()

            del self._tracks[track_id]
            logger.debug(f"Unloaded music track: {track_id}")

    def play_track(
        self,
        track_id: str,
        loops: int = -1,
        start_pos: float = 0.0,
        fade_ms: int = 0,
    ) -> bool:
        """
        Play a music track.

        Args:
            track_id: Track identifier
            loops: Number of loops (-1 = infinite)
            start_pos: Starting position in seconds
            fade_ms: Fade in duration in milliseconds

        Returns:
            True if playback started successfully
        """
        if track_id not in self._tracks:
            logger.error(f"Music track not found: {track_id}")
            return False

        track = self._tracks[track_id]

        # Stop current track if playing
        if self._current_track:
            self.stop(fade_ms if fade_ms > 0 else 0)

        # Play new track
        success = track.play(loops, start_pos, fade_ms)
        if success:
            self._current_track = track

        return success

    def crossfade_to(self, track_id: str, duration_ms: int = 2000) -> bool:
        """
        Crossfade to a new music track.

        Args:
            track_id: Track identifier
            duration_ms: Crossfade duration in milliseconds

        Returns:
            True if crossfade started successfully
        """
        if track_id not in self._tracks:
            logger.error(f"Music track not found: {track_id}")
            return False

        next_track = self._tracks[track_id]

        if not self._current_track:
            # No current track, just play the new one
            return self.play_track(track_id, fade_ms=duration_ms)

        # Start crossfade
        self._next_track = next_track
        self._crossfade_duration = duration_ms / 1000.0
        self._crossfade_elapsed = 0.0
        self._is_crossfading = True

        # Fade out current track
        pygame.mixer.music.fadeout(duration_ms)

        logger.debug(f"Starting crossfade to {track_id} " f"({duration_ms}ms)")
        return True

    def stop(self, fade_ms: int = 0) -> None:
        """Stop music playback."""
        if self._current_track:
            self._current_track.stop(fade_ms)
            self._current_track = None
        self._is_crossfading = False
        self._next_track = None

    def pause(self) -> None:
        """Pause music playback."""
        if self._current_track:
            self._current_track.pause()

    def unpause(self) -> None:
        """Resume paused music."""
        if self._current_track:
            self._current_track.unpause()

    def set_volume(self, volume: float) -> None:
        """Set music volume."""
        if self._current_track:
            self._current_track.set_volume(volume)

    def get_volume(self) -> float:
        """Get current music volume."""
        if self._current_track:
            return self._current_track.get_volume()
        return 0.0

    def update(self, delta_time: float) -> None:
        """
        Update music system.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        # Handle crossfade
        if self._is_crossfading:
            self._crossfade_elapsed += delta_time

            # Check if fade out complete
            if not pygame.mixer.music.get_busy():
                # Start next track
                if self._next_track:
                    fade_in_ms = int(
                        (self._crossfade_duration - self._crossfade_elapsed) * 1000
                    )
                    fade_in_ms = max(0, fade_in_ms)

                    self._next_track.play(fade_ms=fade_in_ms)
                    self._current_track = self._next_track
                    self._next_track = None

                self._is_crossfading = False
                self._crossfade_elapsed = 0.0

        # Handle playlist
        if (
            self._playlist
            and not pygame.mixer.music.get_busy()
            and not self._is_crossfading
        ):
            self._play_next_in_playlist()

    def set_playlist(self, track_ids: List[str], repeat: bool = False) -> None:
        """
        Set a playlist.

        Args:
            track_ids: List of track identifiers
            repeat: Whether to repeat the playlist
        """
        self._playlist = track_ids
        self._playlist_index = 0
        self._playlist_repeat = repeat
        logger.info(f"Playlist set: {len(track_ids)} tracks, " f"repeat={repeat}")

    def play_playlist(self, start_index: int = 0) -> bool:
        """
        Start playing the playlist.

        Args:
            start_index: Index to start from

        Returns:
            True if playback started
        """
        if not self._playlist:
            logger.warning("Cannot play playlist: empty")
            return False

        self._playlist_index = start_index % len(self._playlist)
        track_id = self._playlist[self._playlist_index]
        return self.play_track(track_id)

    def clear_playlist(self) -> None:
        """Clear the playlist."""
        self._playlist.clear()
        self._playlist_index = 0
        logger.debug("Playlist cleared")

    def clear_tracks(self) -> None:
        """Clear all loaded tracks."""
        self.stop()
        self._tracks.clear()
        logger.info("All music tracks cleared")

    def get_current_track(self) -> Optional[MusicTrack]:
        """Get the currently playing track."""
        return self._current_track

    def is_playing(self) -> bool:
        """Check if music is currently playing."""
        return pygame.mixer.music.get_busy()

    def _play_next_in_playlist(self) -> None:
        """Play the next track in the playlist."""
        if not self._playlist:
            return

        self._playlist_index += 1

        # Check if end of playlist
        if self._playlist_index >= len(self._playlist):
            if self._playlist_repeat:
                self._playlist_index = 0
            else:
                logger.debug("Playlist ended")
                return

        # Play next track
        track_id = self._playlist[self._playlist_index]
        self.play_track(track_id)
        logger.debug(
            f"Playing next in playlist: {track_id} "
            f"({self._playlist_index + 1}/{len(self._playlist)})"
        )

    def __repr__(self) -> str:
        """String representation."""
        status = "playing" if self.is_playing() else "stopped"
        return f"MusicSystem(tracks={len(self._tracks)}, " f"status={status})"
