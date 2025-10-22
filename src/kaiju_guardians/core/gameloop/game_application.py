"""
Game Application
Main application class integrating game loop, rendering, and state management.

This is the central coordinator for all game systems.
"""

import logging
from enum import Enum
from typing import Any, Dict, Optional

import pygame

from kaiju_guardians.core.gameloop import GameLoop, InputHandler, PerformanceMonitor
from kaiju_guardians.rendering import Camera, CameraMode, Renderer

logger = logging.getLogger(__name__)


class GameStateType(Enum):
    """Game application states."""

    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    LOADING = "loading"
    GAME_OVER = "game_over"


class GameApplication:
    """
    Main game application integrating loop, rendering, and state management.

    Example:
        ```python
        app = GameApplication(
            title="Kaiju Guardians",
            resolution=(1280, 720),
            target_fps=60
        )

        # Setup game systems
        app.initialize()

        # Run game
        app.run()

        # Clean shutdown
        app.shutdown()
        ```
    """

    def __init__(
        self,
        title: str = "Kaiju Guardians",
        resolution: tuple[int, int] = (1280, 720),
        target_fps: int = 60,
        enable_vsync: bool = True,
        fullscreen: bool = False,
    ) -> None:
        """
        Initialize game application.

        Args:
            title: Window title
            resolution: Screen resolution (width, height)
            target_fps: Target frames per second
            enable_vsync: Enable vertical sync
            fullscreen: Start in fullscreen mode
        """
        self.title = title
        self.resolution = resolution
        self.target_fps = target_fps
        self.enable_vsync = enable_vsync
        self.fullscreen = fullscreen

        # Pygame initialization
        self.screen: Optional[pygame.Surface] = None

        # Core systems
        self.game_loop: Optional[GameLoop] = None
        self.renderer: Optional[Renderer] = None
        self.camera: Optional[Camera] = None
        self.input_handler: Optional[InputHandler] = None

        # Application state
        self._state: GameStateType = GameStateType.MENU
        self._initialized: bool = False
        self._running: bool = False

        logger.info(
            f"GameApplication created: {title} "
            f"({resolution[0]}x{resolution[1]}) @ {target_fps} FPS"
        )

    def initialize(self) -> None:
        """
        Initialize all game systems.

        Raises:
            RuntimeError: If initialization fails
        """
        if self._initialized:
            logger.warning("GameApplication already initialized")
            return

        try:
            logger.info("Initializing game application...")

            # Initialize Pygame
            pygame.init()
            pygame.display.set_caption(self.title)

            # Create display
            flags = pygame.DOUBLEBUF | pygame.HWSURFACE
            if self.fullscreen:
                flags |= pygame.FULLSCREEN

            self.screen = pygame.display.set_mode(self.resolution, flags)
            logger.info(f"Display created: {self.resolution}")

            # Initialize core systems
            self._initialize_game_loop()
            self._initialize_renderer()
            self._initialize_camera()
            self._initialize_input()

            self._initialized = True
            logger.info("Game application initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize game application: {e}", exc_info=True)
            raise RuntimeError(f"Initialization failed: {e}")

    def _initialize_game_loop(self) -> None:
        """Initialize game loop system."""
        self.game_loop = GameLoop(
            target_fps=self.target_fps,
            max_frame_skip=5,
            enable_vsync=self.enable_vsync,
            enable_profiling=True,
        )

        # Register update and render callbacks
        self.game_loop.on_fixed_update(self._fixed_update)
        self.game_loop.on_update(self._update)
        self.game_loop.on_render(self._render)

        logger.info("Game loop initialized")

    def _initialize_renderer(self) -> None:
        """Initialize rendering system."""
        if not self.screen:
            raise RuntimeError("Screen not initialized")

        self.renderer = Renderer(
            screen=self.screen,
            resolution=self.resolution,
            enable_vsync=self.enable_vsync,
            target_fps=self.target_fps,
        )

        # Create default rendering layers
        self.renderer.create_layer("background", RenderLayerType.BACKGROUND)
        self.renderer.create_layer("environment", RenderLayerType.ENVIRONMENT)
        self.renderer.create_layer("characters", RenderLayerType.CHARACTERS)
        self.renderer.create_layer("effects", RenderLayerType.EFFECTS)
        self.renderer.create_layer("ui", RenderLayerType.UI)
        self.renderer.create_layer("debug", RenderLayerType.DEBUG)

        logger.info("Renderer initialized with 6 layers")

    def _initialize_camera(self) -> None:
        """Initialize camera system."""
        self.camera = Camera(
            viewport_size=self.resolution,
            world_bounds=(0, 0, 5000, 3000),  # Default world bounds
            zoom=1.0,
            follow_smoothing=0.1,
        )

        if self.renderer:
            self.renderer.set_camera(self.camera)

        logger.info("Camera initialized")

    def _initialize_input(self) -> None:
        """Initialize input handling."""
        self.input_handler = InputHandler(enable_buffering=True)

        if self.game_loop:
            self.game_loop.input_handler = self.input_handler

        # Register default input callbacks
        self.input_handler.on_key_pressed(pygame.K_ESCAPE, self._on_escape_pressed)
        self.input_handler.on_key_pressed(pygame.K_F11, self._toggle_fullscreen)
        self.input_handler.on_key_pressed(pygame.K_p, self._toggle_pause)

        logger.info("Input handler initialized")

    def run(self) -> None:
        """
        Run the game application.

        Raises:
            RuntimeError: If not initialized
        """
        if not self._initialized:
            raise RuntimeError("GameApplication must be initialized before running")

        if self._running:
            logger.warning("GameApplication already running")
            return

        logger.info("Starting game application...")
        self._running = True
        self._state = GameStateType.PLAYING

        try:
            # Start game loop (blocking call)
            if self.game_loop:
                self.game_loop.start()
        except KeyboardInterrupt:
            logger.info("Game interrupted by user")
        except Exception as e:
            logger.error(f"Game error: {e}", exc_info=True)
            raise
        finally:
            self._running = False

    def shutdown(self) -> None:
        """Shutdown game application and cleanup resources."""
        logger.info("Shutting down game application...")

        if self.game_loop and self.game_loop.is_running:
            self.game_loop.stop()

        pygame.quit()
        logger.info("Game application shutdown complete")

    def _fixed_update(self) -> None:
        """Fixed timestep update (60 Hz)."""
        # Update camera
        if self.camera and self.game_loop:
            self.camera.update(self.game_loop.frame_time)

        # TODO: Update game systems at fixed rate
        # - Physics
        # - AI
        # - Game logic

    def _update(self, delta_time: float) -> None:
        """Variable timestep update (every frame)."""
        # Check for quit request
        if self.input_handler and self.input_handler.quit_requested:
            if self.game_loop:
                self.game_loop.stop()

        # TODO: Update frame-dependent systems
        # - Animations
        # - Particles
        # - UI

    def _render(self, interpolation: float) -> None:
        """Render frame with interpolation."""
        if not self.renderer:
            return

        # Begin frame
        self.renderer.begin_frame()

        # Render game state
        if self._state == GameStateType.MENU:
            self._render_menu()
        elif self._state == GameStateType.PLAYING:
            self._render_game(interpolation)
        elif self._state == GameStateType.PAUSED:
            self._render_game(interpolation)
            self._render_pause_overlay()
        elif self._state == GameStateType.LOADING:
            self._render_loading()
        elif self._state == GameStateType.GAME_OVER:
            self._render_game_over()

        # Render debug info
        if pygame.K_F3 in (
            self.input_handler._keys_held if self.input_handler else set()
        ):
            self._render_debug_info()

        # End frame
        self.renderer.end_frame()

    def _render_menu(self) -> None:
        """Render main menu."""
        # TODO: Implement menu rendering
        pass

    def _render_game(self, interpolation: float) -> None:
        """Render gameplay."""
        # TODO: Render game entities with interpolation
        pass

    def _render_pause_overlay(self) -> None:
        """Render pause menu overlay."""
        # TODO: Implement pause overlay
        pass

    def _render_loading(self) -> None:
        """Render loading screen."""
        # TODO: Implement loading screen
        pass

    def _render_game_over(self) -> None:
        """Render game over screen."""
        # TODO: Implement game over screen
        pass

    def _render_debug_info(self) -> None:
        """Render debug information."""
        if not self.renderer or not self.game_loop:
            return

        # Get performance stats
        stats = self.game_loop.get_statistics()

        # Create debug font
        font = pygame.font.Font(None, 24)

        # Render debug text
        debug_layer = self.renderer.get_layer("debug")
        if debug_layer:
            y_offset = 10
            debug_info = [
                f"FPS: {stats['actual_fps']:.1f} / {stats['target_fps']}",
                f"Frame: {stats['frame_count']}",
                f"Updates: {stats['update_count']}",
                f"Delta: {stats['delta_time']*1000:.2f}ms",
                f"Interpolation: {stats['interpolation']:.3f}",
                f"State: {self._state.value}",
            ]

            for line in debug_info:
                text_surface = font.render(line, True, (0, 255, 0))
                debug_layer.surface.blit(text_surface, (10, y_offset))
                y_offset += 25

    def _on_escape_pressed(self) -> None:
        """Handle ESC key press."""
        if self._state == GameStateType.PLAYING:
            self._toggle_pause()
        elif self._state == GameStateType.PAUSED:
            self._toggle_pause()
        elif self._state == GameStateType.MENU:
            if self.game_loop:
                self.game_loop.stop()

    def _toggle_fullscreen(self) -> None:
        """Toggle fullscreen mode."""
        self.fullscreen = not self.fullscreen

        flags = pygame.DOUBLEBUF | pygame.HWSURFACE
        if self.fullscreen:
            flags |= pygame.FULLSCREEN

        self.screen = pygame.display.set_mode(self.resolution, flags)

        if self.renderer:
            self.renderer.screen = self.screen

        logger.info(f"Fullscreen: {self.fullscreen}")

    def _toggle_pause(self) -> None:
        """Toggle pause state."""
        if self._state == GameStateType.PLAYING:
            self._state = GameStateType.PAUSED
            if self.game_loop:
                self.game_loop.pause()
            logger.info("Game paused")
        elif self._state == GameStateType.PAUSED:
            self._state = GameStateType.PLAYING
            if self.game_loop:
                self.game_loop.resume()
            logger.info("Game resumed")

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get application statistics.

        Returns:
            Dictionary with application metrics
        """
        stats = {
            "state": self._state.value,
            "initialized": self._initialized,
            "running": self._running,
            "resolution": self.resolution,
            "fullscreen": self.fullscreen,
        }

        if self.game_loop:
            stats["game_loop"] = self.game_loop.get_statistics()

        if self.renderer:
            stats["renderer"] = self.renderer.get_statistics()

        return stats
