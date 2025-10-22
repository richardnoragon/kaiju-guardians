#!/usr/bin/env python3
"""
Audio System for Kaiju Guardians
Comprehensive audio management including music, sound effects, and spatial audio.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

from .audio_events import AudioEventHandler
from .audio_manager import AudioManager
from .interfaces import (
    AudioConfig,
    AudioState,
    IAudioChannel,
    IAudioManager,
    IMusicTrack,
    ISoundEffect,
    SoundCategory,
)
from .music_system import MusicSystem, MusicTrack
from .sound_effect_system import SoundEffect, SoundEffectSystem
from .spatial_audio import AudioListener, AudioSource, SpatialAudioSystem

__all__ = [
    # Interfaces
    "IAudioManager",
    "IAudioChannel",
    "ISoundEffect",
    "IMusicTrack",
    "AudioState",
    "AudioConfig",
    "SoundCategory",
    # Implementations
    "AudioManager",
    "SoundEffectSystem",
    "SoundEffect",
    "MusicSystem",
    "MusicTrack",
    "AudioEventHandler",
    "SpatialAudioSystem",
    "AudioSource",
    "AudioListener",
]
