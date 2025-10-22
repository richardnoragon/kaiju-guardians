#!/usr/bin/env python3
"""
Performance Tests for Audio System
Benchmarks for audio system performance validation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import time
import unittest

import pygame

from kaiju_guardians.audio import AudioConfig, AudioManager


class TestAudioPerformance(unittest.TestCase):
    """Performance benchmarks for audio system."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()
        self.manager = AudioManager(AudioConfig())
        self.manager.initialize()

    def tearDown(self):
        """Clean up after tests."""
        self.manager.shutdown()
        pygame.mixer.quit()

    def test_initialization_time(self):
        """Test initialization performance."""
        # Re-create manager for timing
        self.manager.shutdown()
        manager = AudioManager(AudioConfig())

        start_time = time.time()
        success = manager.initialize()
        elapsed = time.time() - start_time

        self.assertTrue(success)
        self.assertLess(elapsed, 0.5, f"Init took {elapsed:.3f}s (target: <0.5s)")

        manager.shutdown()

    def test_update_performance(self):
        """Test update performance."""
        # Warm up
        for _ in range(10):
            self.manager.update(0.016)

        # Measure 100 updates
        start_time = time.time()
        for _ in range(100):
            self.manager.update(0.016)
        elapsed = time.time() - start_time

        avg_update = (elapsed / 100) * 1000  # Convert to ms
        self.assertLess(
            avg_update, 1.0, f"Avg update: {avg_update:.3f}ms (target: <1ms)"
        )

    def test_volume_control_performance(self):
        """Test volume control performance."""
        iterations = 1000

        start_time = time.time()
        for i in range(iterations):
            volume = (i % 100) / 100.0
            self.manager.set_master_volume(volume)
        elapsed = time.time() - start_time

        avg_time = (elapsed / iterations) * 1000000  # Convert to μs
        self.assertLess(
            avg_time, 100, f"Avg volume set: {avg_time:.1f}μs (target: <100μs)"
        )

    def test_stats_gathering_performance(self):
        """Test statistics gathering performance."""
        iterations = 100

        start_time = time.time()
        for _ in range(iterations):
            stats = self.manager.get_stats()
            self.assertIsInstance(stats, dict)
        elapsed = time.time() - start_time

        avg_time = (elapsed / iterations) * 1000  # Convert to ms
        self.assertLess(avg_time, 0.5, f"Avg stats: {avg_time:.3f}ms (target: <0.5ms)")

    def test_channel_query_performance(self):
        """Test channel query performance."""
        iterations = 1000

        start_time = time.time()
        for _ in range(iterations):
            active = self.manager.get_active_channels()
            self.assertGreaterEqual(active, 0)
        elapsed = time.time() - start_time

        avg_time = (elapsed / iterations) * 1000  # Convert to ms
        self.assertLess(avg_time, 0.1, f"Avg query: {avg_time:.3f}ms (target: <0.1ms)")

    def test_memory_footprint(self):
        """Test memory usage (basic check)."""
        import sys

        # Get size of manager
        size = sys.getsizeof(self.manager)

        # Manager itself should be reasonably sized
        # (actual audio data is in pygame mixer)
        self.assertLess(size, 1024 * 1024, f"Manager size: {size} bytes")  # 1MB


class TestAudioSystemScalability(unittest.TestCase):
    """Test audio system scalability."""

    def setUp(self):
        """Set up test fixtures."""
        pygame.mixer.init()

    def tearDown(self):
        """Clean up after tests."""
        pygame.mixer.quit()

    def test_multiple_managers(self):
        """Test creating multiple manager instances."""
        managers = []

        # Create multiple managers (though only one should init pygame)
        for i in range(5):
            manager = AudioManager()
            if i == 0:
                success = manager.initialize()
                self.assertTrue(success)
            managers.append(manager)

        # Clean up
        for manager in managers:
            if manager.is_initialized:
                manager.shutdown()

    def test_rapid_volume_changes(self):
        """Test rapid volume changes."""
        manager = AudioManager()
        manager.initialize()

        # Rapid volume changes should not cause issues
        for _ in range(1000):
            manager.set_master_volume(0.5)
            manager.set_music_volume(0.7)
            manager.set_sfx_volume(0.8)

        # Verify final state
        self.assertEqual(manager.get_master_volume(), 0.5)

        manager.shutdown()


if __name__ == "__main__":
    unittest.main()
