#!/usr/bin/env python3
"""
Unit Tests for Audio Manager
Comprehensive tests for the audio management system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

import pygame

from kaiju_guardians.audio import (
    AudioConfig,
    AudioManager,
    SoundCategory,
)


class TestAudioConfig(unittest.TestCase):
    """Test AudioConfig dataclass."""

    def test_default_config(self):
        """Test default configuration values."""
        config = AudioConfig()
        self.assertEqual(config.frequency, 44100)
        self.assertEqual(config.channels, 2)
        self.assertEqual(config.num_channels, 32)
        self.assertEqual(config.master_volume, 1.0)
        self.assertIsNotNone(config.supported_formats)
        self.assertIn(".ogg", config.supported_formats)

    def test_custom_config(self):
        """Test custom configuration values."""
        config = AudioConfig(
            frequency=48000,
            channels=1,
            master_volume=0.5,
        )
        self.assertEqual(config.frequency, 48000)
        self.assertEqual(config.channels, 1)
        self.assertEqual(config.master_volume, 0.5)


class TestAudioManager(unittest.TestCase):
    """Test AudioManager class."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.config = AudioConfig()
        self.manager = AudioManager(self.config)

    def tearDown(self):
        """Clean up after tests."""
        if self.manager.is_initialized:
            self.manager.shutdown()
        pygame.mixer.quit()

    def test_initialization(self):
        """Test audio manager initialization."""
        self.assertFalse(self.manager.is_initialized)
        success = self.manager.initialize()
        self.assertTrue(success)
        self.assertTrue(self.manager.is_initialized)

    def test_double_initialization(self):
        """Test that double initialization is handled gracefully."""
        self.manager.initialize()
        # Second initialization should return True but log warning
        success = self.manager.initialize()
        self.assertTrue(success)
        self.assertTrue(self.manager.is_initialized)

    def test_shutdown(self):
        """Test audio manager shutdown."""
        self.manager.initialize()
        self.assertTrue(self.manager.is_initialized)
        self.manager.shutdown()
        self.assertFalse(self.manager.is_initialized)

    def test_shutdown_without_init(self):
        """Test shutdown without initialization."""
        # Should not raise exception
        self.manager.shutdown()
        self.assertFalse(self.manager.is_initialized)

    def test_config_property(self):
        """Test config property access."""
        config = self.manager.config
        self.assertIsInstance(config, AudioConfig)
        self.assertEqual(config.frequency, self.config.frequency)

    def test_master_volume(self):
        """Test master volume control."""
        self.manager.initialize()

        # Test setting volume
        self.manager.set_master_volume(0.5)
        self.assertEqual(self.manager.get_master_volume(), 0.5)

        # Test volume clamping
        self.manager.set_master_volume(1.5)
        self.assertEqual(self.manager.get_master_volume(), 1.0)

        self.manager.set_master_volume(-0.5)
        self.assertEqual(self.manager.get_master_volume(), 0.0)

    def test_music_volume(self):
        """Test music volume control."""
        self.manager.initialize()

        self.manager.set_music_volume(0.6)
        self.assertEqual(self.manager.get_music_volume(), 0.6)

    def test_sfx_volume(self):
        """Test SFX volume control."""
        self.manager.initialize()

        self.manager.set_sfx_volume(0.7)
        self.assertEqual(self.manager.get_sfx_volume(), 0.7)

    def test_category_volume(self):
        """Test category-based volume control."""
        self.manager.initialize()

        self.manager.set_category_volume(SoundCategory.AMBIENT, 0.4)
        self.assertEqual(self.manager.get_category_volume(SoundCategory.AMBIENT), 0.4)

    def test_update(self):
        """Test update method."""
        self.manager.initialize()

        # Update should not raise exception
        self.manager.update(0.016)  # ~60 FPS
        self.manager.update(0.033)  # ~30 FPS

        # Check that stats are updated
        stats = self.manager.get_stats()
        self.assertGreater(stats["update_count"], 0)

    def test_get_stats(self):
        """Test statistics gathering."""
        self.manager.initialize()

        stats = self.manager.get_stats()

        self.assertIn("sounds_played", stats)
        self.assertIn("music_tracks_played", stats)
        self.assertIn("active_channels", stats)
        self.assertIn("is_initialized", stats)
        self.assertTrue(stats["is_initialized"])

    def test_get_active_channels(self):
        """Test active channel counting."""
        self.manager.initialize()

        # Initially should be 0
        active = self.manager.get_active_channels()
        self.assertGreaterEqual(active, 0)
        self.assertLessEqual(active, self.config.num_channels)

    def test_stop_all_sounds(self):
        """Test stopping all sounds."""
        self.manager.initialize()

        # Should not raise exception
        self.manager.stop_all_sounds()

    def test_is_music_playing(self):
        """Test music playback state check."""
        self.manager.initialize()

        # Initially should not be playing
        self.assertFalse(self.manager.is_music_playing())

    def test_play_music_without_init(self):
        """Test that playing music without init fails gracefully."""
        success = self.manager.play_music("test_music")
        self.assertFalse(success)

    def test_play_sound_without_init(self):
        """Test that playing sound without init fails gracefully."""
        channel = self.manager.play_sound("test_sound")
        self.assertIsNone(channel)

    def test_load_sound_without_init(self):
        """Test loading sound without initialization."""
        success = self.manager.load_sound("test", "fake_path.ogg")
        self.assertFalse(success)

    def test_load_music_without_init(self):
        """Test loading music without initialization."""
        success = self.manager.load_music("test", "fake_path.ogg")
        self.assertFalse(success)

    def test_unload_operations(self):
        """Test unload operations."""
        self.manager.initialize()

        # Should not raise exceptions
        self.manager.unload_sound("nonexistent")
        self.manager.unload_music("nonexistent")

    def test_preload_sounds_empty_list(self):
        """Test preloading with empty list."""
        self.manager.initialize()

        count = self.manager.preload_sounds([])
        self.assertEqual(count, 0)

    def test_pause_unpause_music(self):
        """Test music pause and unpause."""
        self.manager.initialize()

        # Should not raise exceptions even without music playing
        self.manager.pause_music()
        self.manager.unpause_music()

    def test_stop_music(self):
        """Test stopping music."""
        self.manager.initialize()

        # Should not raise exception
        self.manager.stop_music()
        self.manager.stop_music(fade_ms=1000)


class TestAudioManagerIntegration(unittest.TestCase):
    """Integration tests with actual audio files."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.manager = AudioManager()
        self.manager.initialize()

        # Create temporary test audio files
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up after tests."""
        self.manager.shutdown()
        pygame.mixer.quit()

        # Clean up temp files
        import shutil

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_load_nonexistent_file(self):
        """Test loading non-existent audio file."""
        fake_path = os.path.join(self.temp_dir, "nonexistent.ogg")
        success = self.manager.load_sound("test", fake_path)
        self.assertFalse(success)

    def test_spatial_audio_application(self):
        """Test spatial audio with position."""
        # This tests that spatial audio doesn't crash
        channel = self.manager.play_sound("test_sound", position=(100.0, 200.0))
        # Will be None since sound doesn't exist, but shouldn't crash
        self.assertIsNone(channel)


if __name__ == "__main__":
    unittest.main()
