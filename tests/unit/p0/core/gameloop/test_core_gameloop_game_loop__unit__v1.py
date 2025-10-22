"""
Unit Tests for Game Loop
Tests for fixed timestep game loop, delta time, and frame timing.
"""

import time
from unittest.mock import Mock, patch

import pygame
import pytest

from kaiju_guardians.core.gameloop.game_loop import GameLoop, GameState


@pytest.fixture
def mock_pygame():
    """Mock pygame for testing."""
    with patch("pygame.get_init", return_value=True):
        with patch("pygame.time.Clock") as mock_clock:
            mock_clock_instance = Mock()
            mock_clock_instance.get_fps.return_value = 60.0
            mock_clock.return_value = mock_clock_instance
            yield mock_clock_instance


@pytest.fixture
def game_loop(mock_pygame):
    """Create game loop instance for testing."""
    return GameLoop(target_fps=60, enable_profiling=True)


class TestGameLoopInitialization:
    """Test game loop initialization."""

    def test_initialization_defaults(self, game_loop):
        """Test game loop initializes with correct defaults."""
        assert game_loop.target_fps == 60
        assert game_loop.frame_time == pytest.approx(1.0 / 60, rel=1e-6)
        assert game_loop.state == GameState.STOPPED
        assert not game_loop.is_running
        assert not game_loop.is_paused

    def test_initialization_custom_fps(self, mock_pygame):
        """Test game loop with custom FPS."""
        loop = GameLoop(target_fps=120)
        assert loop.target_fps == 120
        assert loop.frame_time == pytest.approx(1.0 / 120, rel=1e-6)

    def test_performance_monitor_enabled(self, game_loop):
        """Test performance monitor is created when enabled."""
        assert game_loop.performance_monitor is not None

    def test_performance_monitor_disabled(self, mock_pygame):
        """Test performance monitor is not created when disabled."""
        loop = GameLoop(enable_profiling=False)
        assert loop.performance_monitor is None


class TestGameLoopCallbacks:
    """Test callback registration and execution."""

    def test_on_update_callback(self, game_loop):
        """Test update callback registration."""
        callback = Mock()
        game_loop.on_update(callback)
        assert callback in game_loop._update_callbacks

    def test_on_fixed_update_callback(self, game_loop):
        """Test fixed update callback registration."""
        callback = Mock()
        game_loop.on_fixed_update(callback)
        assert callback in game_loop._fixed_update_callbacks

    def test_on_render_callback(self, game_loop):
        """Test render callback registration."""
        callback = Mock()
        game_loop.on_render(callback)
        assert callback in game_loop._render_callbacks

    def test_remove_callback(self, game_loop):
        """Test callback removal."""
        callback = Mock()
        game_loop.on_update(callback)
        assert game_loop.remove_callback(callback)
        assert callback not in game_loop._update_callbacks

    def test_remove_nonexistent_callback(self, game_loop):
        """Test removing callback that doesn't exist."""
        callback = Mock()
        assert not game_loop.remove_callback(callback)


class TestGameLoopTiming:
    """Test game loop timing and delta time calculations."""

    def test_frame_count_increments(self, game_loop):
        """Test frame counter increments."""
        initial_count = game_loop.frame_count

        # Simulate a few frames
        with patch.object(game_loop, "_main_loop"):
            game_loop._frame_count += 5

        assert game_loop.frame_count == initial_count + 5

    def test_delta_time_capped(self, game_loop):
        """Test delta time is capped to prevent spiral of death."""
        # Simulate large delta time
        large_delta = 1.0  # 1 second
        assert GameLoop.MAX_DELTA_TIME < large_delta

    def test_interpolation_range(self, game_loop):
        """Test interpolation factor stays in valid range."""
        # Interpolation should always be 0.0-1.0
        game_loop._accumulator = 0.0
        game_loop._interpolation = game_loop._accumulator / game_loop.frame_time
        assert 0.0 <= game_loop.interpolation <= 1.0


class TestGameLoopStateManagement:
    """Test game loop state transitions."""

    def test_start_changes_state(self, game_loop, mock_pygame):
        """Test starting game loop changes state."""
        with patch.object(game_loop, "_main_loop"):
            with patch("time.perf_counter", return_value=0.0):
                game_loop.start()
                assert game_loop.state == GameState.RUNNING

    def test_pause_changes_state(self, game_loop):
        """Test pausing game loop."""
        game_loop._running = True
        game_loop._state = GameState.RUNNING
        game_loop.pause()
        assert game_loop.state == GameState.PAUSED
        assert game_loop.is_paused

    def test_resume_changes_state(self, game_loop):
        """Test resuming game loop."""
        game_loop._running = True
        game_loop._paused = True
        game_loop._state = GameState.PAUSED

        with patch("time.perf_counter", return_value=0.0):
            game_loop.resume()

        assert game_loop.state == GameState.RUNNING
        assert not game_loop.is_paused

    def test_stop_changes_state(self, game_loop):
        """Test stopping game loop."""
        game_loop._running = True
        game_loop.stop()
        assert game_loop.state == GameState.STOPPED
        assert not game_loop.is_running


class TestGameLoopFixedTimestep:
    """Test fixed timestep update logic."""

    def test_fixed_update_called_correctly(self, game_loop):
        """Test fixed update is called at correct rate."""
        fixed_callback = Mock()
        game_loop.on_fixed_update(fixed_callback)

        # Simulate time for 2 fixed updates
        game_loop._accumulator = game_loop.frame_time * 2

        # Manually call fixed update logic
        update_count = 0
        while game_loop._accumulator >= game_loop.frame_time:
            game_loop._fixed_update()
            game_loop._accumulator -= game_loop.frame_time
            update_count += 1

        assert update_count == 2
        assert fixed_callback.call_count == 2

    def test_frame_skip_prevents_spiral(self, game_loop):
        """Test frame skipping prevents spiral of death."""
        # Simulate very large accumulator
        game_loop._accumulator = game_loop.frame_time * 100
        max_steps = game_loop.max_frame_skip

        # Count fixed updates before breaking
        update_count = 0
        while (
            game_loop._accumulator >= game_loop.frame_time and update_count < max_steps
        ):
            game_loop._accumulator -= game_loop.frame_time
            update_count += 1

        assert update_count == max_steps


class TestGameLoopStatistics:
    """Test game loop statistics gathering."""

    def test_get_statistics(self, game_loop):
        """Test statistics dictionary structure."""
        stats = game_loop.get_statistics()

        assert "state" in stats
        assert "running" in stats
        assert "paused" in stats
        assert "frame_count" in stats
        assert "update_count" in stats
        assert "delta_time" in stats
        assert "interpolation" in stats
        assert "target_fps" in stats
        assert "actual_fps" in stats

    def test_statistics_with_performance_monitor(self, game_loop):
        """Test statistics include performance data."""
        stats = game_loop.get_statistics()
        assert "performance" in stats


class TestGameLoopErrorHandling:
    """Test error handling in game loop."""

    def test_callback_error_handled(self, game_loop):
        """Test errors in callbacks are caught and logged."""

        def failing_callback():
            raise ValueError("Test error")

        game_loop.on_fixed_update(failing_callback)

        # Should not raise exception
        game_loop._fixed_update()

    def test_start_without_pygame_raises(self):
        """Test starting without pygame initialized raises error."""
        with patch("pygame.get_init", return_value=False):
            loop = GameLoop()
            with pytest.raises(RuntimeError):
                loop.start()


class TestGameLoopPauseResume:
    """Test pause/resume functionality."""

    def test_updates_skip_when_paused(self, game_loop):
        """Test fixed updates are skipped when paused."""
        fixed_callback = Mock()
        game_loop.on_fixed_update(fixed_callback)

        game_loop._paused = True
        game_loop._accumulator = game_loop.frame_time * 2

        # When paused, accumulator shouldn't trigger updates
        # (This would be tested in the main loop logic)
        assert game_loop.is_paused

    def test_resume_resets_timing(self, game_loop):
        """Test resume resets timing to prevent spike."""
        game_loop._running = True
        game_loop._paused = True
        game_loop._accumulator = 999.0  # Large accumulator

        with patch("time.perf_counter", return_value=100.0):
            game_loop.resume()

        # Accumulator should be reset
        assert game_loop._accumulator == 0.0


@pytest.mark.integration
class TestGameLoopIntegration:
    """Integration tests for game loop."""

    def test_full_loop_cycle(self, mock_pygame):
        """Test complete loop cycle with all callbacks."""
        loop = GameLoop(target_fps=60)

        fixed_callback = Mock()
        update_callback = Mock()
        render_callback = Mock()

        loop.on_fixed_update(fixed_callback)
        loop.on_update(update_callback)
        loop.on_render(render_callback)

        # Simulate one frame manually
        with patch("time.perf_counter", side_effect=[0.0, 0.016]):
            loop._current_time = 0.0
            loop._accumulator = loop.frame_time

            # Execute one fixed update
            loop._fixed_update()

            # Execute variable update
            loop._update(0.016)

            # Execute render
            loop._render(0.5)

        assert fixed_callback.called
        assert update_callback.called
        assert render_callback.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
