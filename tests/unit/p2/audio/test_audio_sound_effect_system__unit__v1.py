#!/usr/bin/env python3
"""
Unit Tests for Sound Effect System
Tests for sound effect loading, caching, and playback.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import unittest
from unittest.mock import Mock, patch

import pygame

from kaiju_guardians.audio import (
    SoundCategory,
    SoundEffect,
    SoundEffectSystem,
)


class TestSoundEffect(unittest.TestCase):
    """Test SoundEffect class."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        # Create a minimal sound for testing
        self.mock_sound = Mock(spec=pygame.mixer.Sound)
        self.mock_sound.get_volume.return_value = 1.0
        self.mock_sound.stop.return_value = None
        self.sound = SoundEffect("test_sound", self.mock_sound, SoundCategory.SFX)

    def tearDown(self):
        """Clean up after tests."""
        pygame.mixer.quit()

    def test_properties(self):
        """Test sound effect properties."""
        self.assertEqual(self.sound.sound_id, "test_sound")
        self.assertEqual(self.sound.category, SoundCategory.SFX)
        self.assertTrue(self.sound.is_loaded)

    def test_volume_control(self):
        """Test volume get/set."""
        self.sound.set_volume(0.5)
        # Check that pygame sound set_volume was called
        self.mock_sound.set_volume.assert_called()

    def test_stop(self):
        """Test stopping sound."""
        self.sound.stop()
        self.mock_sound.stop.assert_called_once()

    def test_repr(self):
        """Test string representation."""
        repr_str = repr(self.sound)
        self.assertIn("test_sound", repr_str)
        self.assertIn("sfx", repr_str)


class TestSoundEffectSystem(unittest.TestCase):
    """Test SoundEffectSystem class."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.system = SoundEffectSystem(max_cache_size=10)

    def tearDown(self):
        """Clean up after tests."""
        self.system.clear_cache()
        pygame.mixer.quit()

    def test_initialization(self):
        """Test system initialization."""
        self.assertEqual(self.system.get_cache_size(), 0)
        self.assertEqual(self.system._max_cache_size, 10)

    def test_cache_operations(self):
        """Test cache size and clearing."""
        initial_size = self.system.get_cache_size()
        self.assertEqual(initial_size, 0)

        # Clear empty cache should work
        self.system.clear_cache()
        self.assertEqual(self.system.get_cache_size(), 0)

    def test_is_sound_cached(self):
        """Test checking if sound is cached."""
        self.assertFalse(self.system.is_sound_cached("nonexistent"))

    def test_get_nonexistent_sound(self):
        """Test getting non-existent sound."""
        sound = self.system.get_sound("nonexistent")
        self.assertIsNone(sound)

    def test_unload_nonexistent_sound(self):
        """Test unloading non-existent sound."""
        # Should not raise exception
        self.system.unload_sound("nonexistent")

    def test_reload_unknown_sound(self):
        """Test reloading sound with unknown path."""
        success = self.system.reload_sound("unknown")
        self.assertFalse(success)

    def test_get_cached_sounds(self):
        """Test getting all cached sounds."""
        cached = self.system.get_cached_sounds()
        self.assertIsInstance(cached, dict)
        self.assertEqual(len(cached), 0)

    def test_preload_from_nonexistent_directory(self):
        """Test preloading from non-existent directory."""
        count = self.system.preload_sounds_from_directory("/nonexistent/path")
        self.assertEqual(count, 0)

    def test_repr(self):
        """Test string representation."""
        repr_str = repr(self.system)
        self.assertIn("SoundEffectSystem", repr_str)
        self.assertIn("cached=0/10", repr_str)


if __name__ == "__main__":
    unittest.main()
