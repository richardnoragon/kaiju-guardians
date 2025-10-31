"""
Unit Tests for Performance Monitor
Tests for FPS tracking, frame timing, and performance metrics.
"""

import time
from unittest.mock import Mock, patch

import pytest

from kaiju_guardians.core.gameloop.performance_monitor import (
    FrameStatistics,
    PerformanceMetrics,
    PerformanceMonitor,
)


@pytest.fixture
def monitor():
    """Create performance monitor for testing."""
    return PerformanceMonitor(history_size=100, target_fps=60.0)


class TestPerformanceMonitorInitialization:
    """Test performance monitor initialization."""

    def test_initialization(self, monitor):
        """Test monitor initializes correctly."""
        assert monitor.history_size == 100
        assert monitor.target_fps == 60.0
        assert monitor.target_frame_time == pytest.approx(1.0 / 60.0)
        assert not monitor._running

    def test_start_stop(self, monitor):
        """Test starting and stopping monitor."""
        with patch("time.perf_counter", return_value=0.0):
            monitor.start()
        assert monitor._running

        monitor.stop()
        assert not monitor._running


class TestFrameTiming:
    """Test frame timing measurements."""

    def test_begin_end_frame(self, monitor):
        """Test frame timing measurement."""
        monitor.start()

        with patch("time.perf_counter", side_effect=[0.0, 0.016]):
            monitor.begin_frame()
            monitor.end_frame()

        assert len(monitor._frame_times) == 1
        assert monitor._frame_times[0] == pytest.approx(0.016)

    def test_update_timing(self, monitor):
        """Test update phase timing."""
        with patch("time.perf_counter", side_effect=[0.0, 0.005]):
            monitor.begin_update()
            monitor.end_update()

        assert monitor._current_update_time == pytest.approx(0.005)

    def test_render_timing(self, monitor):
        """Test render phase timing."""
        with patch("time.perf_counter", side_effect=[0.0, 0.010]):
            monitor.begin_render()
            monitor.end_render()

        assert monitor._current_render_time == pytest.approx(0.010)


class TestStatistics:
    """Test statistics calculation."""

    def test_basic_statistics(self, monitor):
        """Test basic statistics collection."""
        monitor.start()

        # Simulate several frames
        for i in range(10):
            with patch("time.perf_counter", side_effect=[i * 0.016, (i + 1) * 0.016]):
                monitor.begin_frame()
                monitor.end_frame()

        stats = monitor.get_statistics()

        assert "fps" in stats
        assert "avg_frame_time_ms" in stats
        assert "total_frames" in stats
        assert stats["total_frames"] == 10

    def test_dropped_frames(self, monitor):
        """Test dropped frame detection."""
        monitor.start()

        # Simulate frame that exceeds target time
        with patch("time.perf_counter", side_effect=[0.0, 0.030]):  # 30ms > 16.67ms
            monitor.begin_frame()
            monitor.end_frame()

        assert monitor._dropped_frames >= 1

    def test_percentile_calculations(self, monitor):
        """Test percentile timing calculations."""
        monitor.start()

        # Add enough frames for percentile calculation
        frame_times = [0.010, 0.012, 0.015, 0.016, 0.020, 0.025, 0.030]

        for ft in frame_times:
            monitor._frame_times.append(ft)

        monitor._update_cached_metrics()
        stats = monitor.get_statistics()

        assert "p99_frame_time_ms" in stats
        assert "p95_frame_time_ms" in stats
        assert "p50_frame_time_ms" in stats


class TestPerformanceTargets:
    """Test performance target validation."""

    def test_target_met(self, monitor):
        """Test checking if performance target is met."""
        monitor.start()

        # Simulate frames at 60 FPS
        for _ in range(60):
            monitor._frame_times.append(1.0 / 60.0)

        monitor._update_cached_metrics()
        assert monitor.is_target_met(tolerance=0.9)

    def test_target_not_met(self, monitor):
        """Test detecting when performance target is not met."""
        monitor.start()

        # Simulate frames at 30 FPS
        for _ in range(30):
            monitor._frame_times.append(1.0 / 30.0)

        monitor._update_cached_metrics()
        assert not monitor.is_target_met(tolerance=0.9)

    def test_performance_grade(self, monitor):
        """Test performance grading system."""
        monitor.start()

        # Simulate excellent performance
        for _ in range(60):
            monitor._frame_times.append(1.0 / 60.0)

        monitor._total_frames = 60
        monitor._dropped_frames = 0
        monitor._update_cached_metrics()

        grade = monitor.get_performance_grade()
        assert grade == "Excellent"


class TestMemoryManagement:
    """Test memory and history management."""

    def test_history_size_limit(self, monitor):
        """Test frame history is limited to max size."""
        monitor.start()

        # Add more frames than history size
        for i in range(monitor.history_size + 50):
            monitor._frame_times.append(0.016)

        assert len(monitor._frame_times) == monitor.history_size

    def test_reset_clears_data(self, monitor):
        """Test reset clears all data."""
        monitor.start()

        # Add some data
        for _ in range(10):
            monitor._frame_times.append(0.016)
            monitor._update_times.append(0.008)
            monitor._render_times.append(0.008)

        monitor._total_frames = 10
        monitor.reset()

        assert len(monitor._frame_times) == 0
        assert monitor._total_frames == 0


class TestDetailedProfiling:
    """Test detailed frame profiling."""

    def test_frame_history_collection(self):
        """Test detailed frame history when enabled."""
        monitor = PerformanceMonitor(history_size=50, enable_detailed_profiling=True)
        monitor.start()

        with patch("time.perf_counter", side_effect=[0.0, 0.005, 0.010, 0.016]):
            monitor.begin_frame()
            monitor.begin_update()
            monitor.end_update()
            monitor.begin_render()
            monitor.end_render()
            monitor.end_frame()

        history = monitor.get_frame_history()
        assert len(history) == 1

        frame_stat = history[0]
        assert isinstance(frame_stat, FrameStatistics)
        assert frame_stat.update_time == pytest.approx(0.005)
        assert frame_stat.render_time == pytest.approx(0.010)


class TestCachedMetrics:
    """Test metrics caching."""

    def test_metrics_updated_periodically(self, monitor):
        """Test cached metrics are updated periodically."""
        monitor.start()

        # Add frame data
        for _ in range(10):
            monitor._frame_times.append(0.016)
            monitor._update_times.append(0.008)
            monitor._render_times.append(0.008)

        # Force cache update
        with patch("time.perf_counter", return_value=10.0):
            monitor._last_stats_update = 0.0
            monitor._update_cached_metrics()

        assert monitor._cached_metrics is not None
        assert isinstance(monitor._cached_metrics, PerformanceMetrics)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
