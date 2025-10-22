#!/usr/bin/env python3
"""
Integration Tests for Audio System
End-to-end tests for audio system workflows.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import time
import unittest

import pygame

from kaiju_guardians.audio import (
    AudioConfig,
    AudioManager,
    SoundCategory,
)


class TestAudioSystemIntegration(unittest.TestCase):
    """Integration tests for complete audio workflows."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.manager = AudioManager(AudioConfig())

    def tearDown(self):
        """Clean up after tests."""
        if self.manager.is_initialized:
            self.manager.shutdown()
        pygame.mixer.quit()

    def test_full_initialization_workflow(self):
        """Test complete initialization and shutdown workflow."""
        # Initialize
        self.assertFalse(self.manager.is_initialized)
        success = self.manager.initialize()
        self.assertTrue(success)
        self.assertTrue(self.manager.is_initialized)

        # Verify subsystems
        stats = self.manager.get_stats()
        self.assertTrue(stats["is_initialized"])

        # Shutdown
        self.manager.shutdown()
        self.assertFalse(self.manager.is_initialized)

    def test_volume_control_workflow(self):
        """Test volume control across categories."""
        self.manager.initialize()

        # Set various volumes
        self.manager.set_master_volume(0.8)
        self.manager.set_music_volume(0.6)
        self.manager.set_sfx_volume(0.7)
        self.manager.set_category_volume(SoundCategory.UI, 0.9)

        # Verify volumes
        self.assertEqual(self.manager.get_master_volume(), 0.8)
        self.assertEqual(self.manager.get_music_volume(), 0.6)
        self.assertEqual(self.manager.get_sfx_volume(), 0.7)
        self.assertEqual(self.manager.get_category_volume(SoundCategory.UI), 0.9)

    def test_update_loop_simulation(self):
        """Test update loop over time."""
        self.manager.initialize()

        # Simulate 1 second of updates at 60 FPS
        for _ in range(60):
            self.manager.update(1.0 / 60.0)
            time.sleep(0.001)  # Small delay

        # Check stats
        stats = self.manager.get_stats()
        self.assertEqual(stats["update_count"], 60)
        self.assertIn("avg_update_time_ms", stats)

    def test_audio_state_queries(self):
        """Test various state query methods."""
        self.manager.initialize()

        # Test queries
        self.assertFalse(self.manager.is_music_playing())
        active = self.manager.get_active_channels()
        self.assertGreaterEqual(active, 0)

        # Get stats
        stats = self.manager.get_stats()
        self.assertIsInstance(stats, dict)
        self.assertGreater(len(stats), 0)


class TestAudioEventIntegration(unittest.TestCase):
    """Integration tests for audio event handling."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.manager = AudioManager()
        self.manager.initialize()

    def tearDown(self):
        """Clean up after tests."""
        self.manager.shutdown()
        pygame.mixer.quit()

    def test_spatial_audio_workflow(self):
        """Test spatial audio with positions."""
        # Test that spatial audio can be requested
        # (will fail since no sound loaded, but shouldn't crash)
        channel = self.manager.play_sound("test", position=(100.0, 200.0))
        self.assertIsNone(channel)  # No sound loaded


if __name__ == "__main__":
    unittest.main()
