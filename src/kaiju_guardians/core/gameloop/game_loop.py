"""
Game Loop Implementation
Provides fixed timestep game loop with delta time calculations and frame timing controls.

Performance Targets:
- Consistent 60 FPS (16.67ms per frame)
- Frame time variance < 2ms
- Update step accuracy < 0.1ms
- Memory overhead < 10MB
"""

import logging
import time
from enum import Enum
from typing import Any, Callable, Dict, Optional

import pygame

from .input_handler import InputHandler
from .performance_monitor import PerformanceMonitor

logger = logging.getLogger(__name__)


class GameState(Enum):
    """Game loop states."""

    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    TRANSITIONING = "transitioning"


class GameLoop:
    """
    Fixed timestep game loop implementation with accurate timing and performance monitoring.

    Uses a fixed timestep for updates (60 FPS) while rendering as fast as possible,
    with frame interpolation for smooth rendering between updates.

    Architecture:
    - Fixed update rate (60 Hz / 16.67ms per update)
    - Variable render rate (capped at monitor refresh rate)
    - Delta time accumulation for consistent physics
    - Frame interpolation for smooth rendering
    - Performance monitoring and profiling

    Example:
        ```python
        loop = GameLoop(
            target_fps=60,
            max_frame_skip=5,
            enable_vsync=True
        )

        loop.on_update(my_update_function)
        loop.on_render(my_render_function)

        loop.start()
        ```
    """

    # Target frame timings (60 FPS)
    TARGET_FPS: int = 60
    TARGET_FRAME_TIME: float = 1.0 / TARGET_FPS  # 16.67ms
    MAX_DELTA_TIME: float = 0.25  # Cap delta to prevent spiral of death

    def __init__(
        self,
        target_fps: int = TARGET_FPS,
        max_frame_skip: int = 5,
        enable_vsync: bool = True,
        enable_profiling: bool = True,
    ) -> None:
        """
        Initialize game loop.

        Args:
            target_fps: Target frames per second for updates (default: 60)
            max_frame_skip: Maximum number of update steps to skip before forcing render
            enable_vsync: Enable vertical sync for rendering
            enable_profiling: Enable performance profiling and monitoring
        """
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self.max_frame_skip = max_frame_skip
        self.enable_vsync = enable_vsync

        # State management
        self._state = GameState.STOPPED
        self._running = False
        self._paused = False

        # Timing variables
        self._current_time: float = 0.0
        self._accumulator: float = 0.0
        self._frame_count: int = 0
        self._update_count: int = 0
        self._last_fps_update: float = 0.0

        # Delta time tracking
        self._delta_time: float = 0.0
        self._interpolation: float = 0.0

        # Callbacks
        self._update_callbacks: list[Callable[[float], None]] = []
        self._render_callbacks: list[Callable[[float], None]] = []
        self._fixed_update_callbacks: list[Callable[[], None]] = []

        # Performance monitoring
        self.performance_monitor: Optional[PerformanceMonitor] = None
        self._profiling_active: bool = False
        if enable_profiling:
            self.performance_monitor = PerformanceMonitor()

        # Input handling
        self.input_handler: Optional[InputHandler] = None

        # Clock for timing
        self._clock = pygame.time.Clock()

        logger.info(
            f"GameLoop initialized: target_fps={target_fps}, "
            f"frame_time={self.frame_time:.4f}s, vsync={enable_vsync}"
        )

    @property
    def state(self) -> GameState:
        """Current game loop state."""
        return self._state

    @property
    def is_running(self) -> bool:
        """Check if game loop is running."""
        return self._running

    @property
    def is_paused(self) -> bool:
        """Check if game loop is paused."""
        return self._paused

    @property
    def delta_time(self) -> float:
        """Delta time for current frame in seconds."""
        return self._delta_time

    @property
    def frame_count(self) -> int:
        """Total frames rendered."""
        return self._frame_count

    @property
    def update_count(self) -> int:
        """Total fixed updates executed."""
        return self._update_count

    @property
    def interpolation(self) -> float:
        """Interpolation factor between fixed updates (0.0-1.0)."""
        return self._interpolation

    def on_update(self, callback: Callable[[float], None]) -> None:
        """
        Register update callback (called every frame with delta time).

        Args:
            callback: Function taking delta_time as parameter
        """
        self._update_callbacks.append(callback)
        logger.debug(
            "Registered update callback: %s",
            self._callback_name(callback),
        )

    def on_fixed_update(self, callback: Callable[[], None]) -> None:
        """
        Register fixed update callback (called at fixed timestep, 60 Hz).

        Args:
            callback: Function called at fixed rate
        """
        self._fixed_update_callbacks.append(callback)
        logger.debug(
            "Registered fixed update callback: %s",
            self._callback_name(callback),
        )

    def on_render(self, callback: Callable[[float], None]) -> None:
        """
        Register render callback (called each frame with interpolation factor).

        Args:
            callback: Function taking interpolation factor as parameter
        """
        self._render_callbacks.append(callback)
        logger.debug(
            "Registered render callback: %s",
            self._callback_name(callback),
        )

    def remove_callback(self, callback: Callable) -> bool:
        """
        Remove a registered callback.

        Args:
            callback: Callback function to remove

        Returns:
            True if callback was found and removed
        """
        removed = False
        for callback_list in [
            self._update_callbacks,
            self._fixed_update_callbacks,
            self._render_callbacks,
        ]:
            if callback in callback_list:
                callback_list.remove(callback)
                removed = True

        if removed:
            logger.debug(
                "Removed callback: %s",
                self._callback_name(callback),
            )
        return removed

    @staticmethod
    def _callback_name(callback: Callable) -> str:
        """Return readable callback names even when mocks hide __name__."""

        # Spec mocks may raise AttributeError when probing name attributes.
        for attr in ("__name__", "__qualname__"):
            try:
                value = getattr(callback, attr)
            except AttributeError:
                value = None
            except Exception:
                return repr(callback)
            if value:
                return str(value)
        return repr(callback)

    def start(self) -> None:
        """
        Start the game loop.

        Raises:
            RuntimeError: If pygame is not initialized
        """
        if not pygame.get_init():
            raise RuntimeError("Pygame must be initialized before starting the loop")

        if self._running:
            logger.warning("Game loop already running")
            return

        logger.info("Starting game loop")
        self._running = True
        self._state = GameState.RUNNING
        self._current_time = time.perf_counter()

        if self.performance_monitor:
            self.performance_monitor.start()
            self._profiling_active = True

        try:
            self._main_loop()
        except KeyboardInterrupt:
            logger.info("Game loop interrupted by user")
            self.stop()
        except Exception as e:
            logger.error(f"Game loop error: {e}", exc_info=True)
            self.stop()
            raise

    def stop(self) -> None:
        """Stop the game loop."""
        if not self._running:
            return

        logger.info("Stopping game loop")
        self._running = False
        self._state = GameState.STOPPED

        if self.performance_monitor:
            self.performance_monitor.stop()
            stats = self.performance_monitor.get_statistics()
            logger.info(f"Final performance: {stats}")

        self._profiling_active = False

    def pause(self) -> None:
        """Pause the game loop."""
        if not self._running or self._paused:
            return

        logger.info("Pausing game loop")
        self._paused = True
        self._state = GameState.PAUSED

    def resume(self) -> None:
        """Resume the game loop."""
        if not self._running or not self._paused:
            return

        logger.info("Resuming game loop")
        self._paused = False
        self._state = GameState.RUNNING

        # Reset timing to prevent large delta time spike
        self._current_time = time.perf_counter()
        self._accumulator = 0.0

    def _main_loop(self) -> None:
        """
        Main game loop using fixed timestep with frame interpolation.

        Algorithm:
        1. Calculate delta time since last frame
        2. Accumulate delta time
        3. While accumulated time >= fixed timestep:
           - Execute fixed update
           - Subtract timestep from accumulator
        4. Calculate interpolation factor
        5. Render frame with interpolation
        6. Limit frame rate with clock
        """
        while self._running:
            # Start frame profiling
            monitor = self.performance_monitor if self._profiling_active else None
            if monitor:
                monitor.begin_frame()

            # Calculate delta time
            new_time = time.perf_counter()
            frame_time = new_time - self._current_time
            self._current_time = new_time

            # Cap delta time to prevent spiral of death
            if frame_time > self.MAX_DELTA_TIME:
                frame_time = self.MAX_DELTA_TIME
                logger.warning(
                    "Frame time exceeded maximum: %.4fs",
                    frame_time,
                )

            self._delta_time = frame_time

            # Process input events
            if self.input_handler:
                self.input_handler.process_events()

                # Check for quit request immediately after processing input
                # This ensures quit works even when paused
                if self.input_handler.quit_requested:
                    logger.info("Quit requested via input handler")
                    self.stop()
                    break

            # Check if loop was stopped (e.g., by ESC key callback)
            if not self._running:
                break

            # Skip updates if paused
            if not self._paused:
                # Accumulate frame time
                self._accumulator += frame_time

                # Fixed update loop
                update_steps = 0
                while self._accumulator >= self.frame_time:
                    # Execute fixed updates
                    self._fixed_update()
                    self._accumulator -= self.frame_time
                    self._update_count += 1
                    update_steps += 1

                    # Prevent spiral of death
                    if update_steps >= self.max_frame_skip:
                        self._accumulator = 0.0
                        logger.warning(
                            "Skipped %s updates to maintain frame rate",
                            update_steps,
                        )
                        break

                # Calculate interpolation for rendering
                self._interpolation = self._accumulator / self.frame_time

                # Variable update (called every frame)
                self._update(self._delta_time)
            else:
                # When paused, still need interpolation for smooth rendering
                self._interpolation = 0.0

            # Render frame
            self._render(self._interpolation)

            # Update frame counter
            self._frame_count += 1

            # End frame profiling
            if monitor:
                monitor.end_frame()

            # Limit frame rate
            if self.enable_vsync:
                self._clock.tick(self.target_fps)
            else:
                self._clock.tick()  # Uncapped

    def _fixed_update(self) -> None:
        """Execute all fixed update callbacks (60 Hz)."""
        monitor = self.performance_monitor if self._profiling_active else None
        if monitor:
            monitor.begin_update()

        for callback in self._fixed_update_callbacks:
            try:
                callback()
            except Exception as e:
                logger.error(
                    "Error in fixed update callback: %s",
                    e,
                    exc_info=True,
                )

        if monitor:
            monitor.end_update()

    def _update(self, delta_time: float) -> None:
        """
        Execute all variable update callbacks.

        Args:
            delta_time: Time since last frame in seconds
        """
        for callback in self._update_callbacks:
            try:
                callback(delta_time)
            except Exception as e:
                logger.error(f"Error in update callback: {e}", exc_info=True)

    def _render(self, interpolation: float) -> None:
        """
        Execute all render callbacks.

        Args:
            interpolation: Interpolation factor between fixed updates (0.0-1.0)
        """
        monitor = self.performance_monitor if self._profiling_active else None
        if monitor:
            monitor.begin_render()

        for callback in self._render_callbacks:
            try:
                callback(interpolation)
            except Exception as e:
                logger.error(f"Error in render callback: {e}", exc_info=True)

        if monitor:
            monitor.end_render()

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get current game loop statistics.

        Returns:
            Dictionary with timing and performance statistics
        """
        stats = {
            "state": self._state.value,
            "running": self._running,
            "paused": self._paused,
            "frame_count": self._frame_count,
            "update_count": self._update_count,
            "delta_time": self._delta_time,
            "accumulator": self._accumulator,
            "interpolation": self._interpolation,
            "target_fps": self.target_fps,
            "actual_fps": self._clock.get_fps(),
        }

        if self.performance_monitor:
            stats["performance"] = self.performance_monitor.get_statistics()

        return stats
