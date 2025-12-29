"""
Game Application
Main application class integrating game loop, rendering, and state management.

This is the central coordinator for all game systems.
"""

import logging
from enum import Enum
from typing import Any, Dict, List, Optional

import pygame

from kaiju_guardians.characters.base.character_stats import Position
from kaiju_guardians.characters.factory.character_factory import CharacterFactory
from kaiju_guardians.characters.integration import CharacterGameLoopIntegration
from kaiju_guardians.core.gameloop import GameLoop, InputHandler, PerformanceMonitor
from kaiju_guardians.rendering import Camera, CameraMode, Renderer
from kaiju_guardians.rendering.render_layer import RenderLayerType
from kaiju_guardians.ui.screens.world_map import (
    CharacterData,
    WorldMapScreen,
    WorldRegion,
)

logger = logging.getLogger(__name__)


class GameStateType(Enum):
    """Game application states."""

    MENU = "menu"
    WORLD_MAP = "world_map"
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

        # Character system
        self.character_factory: Optional[CharacterFactory] = None
        self.character_integration: Optional[CharacterGameLoopIntegration] = None
        self._characters = []  # List of active characters

        # Character selection state (for menu)
        self._available_characters = ["godzilla", "kong", "suko"]
        self._selected_character_index = -1  # -1 = no selection

        # World map screen
        self._world_map_screen: Optional[WorldMapScreen] = None
        self._selected_zone: Optional[str] = None
        self._selected_region: Optional[WorldRegion] = None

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
            self._initialize_characters()
            self._initialize_world_map()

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
        self.input_handler.on_key_pressed(pygame.K_RETURN, self._on_enter_pressed)
        self.input_handler.on_key_pressed(pygame.K_KP_ENTER, self._on_enter_pressed)

        # Character selection controls (for menu) - Arrow keys
        self.input_handler.on_key_pressed(pygame.K_LEFT, self._on_left_pressed)
        self.input_handler.on_key_pressed(pygame.K_RIGHT, self._on_right_pressed)
        self.input_handler.on_key_pressed(pygame.K_UP, self._on_up_pressed)
        self.input_handler.on_key_pressed(pygame.K_DOWN, self._on_down_pressed)

        # Character selection controls (for menu) - WASD keys (identical to arrow keys)
        self.input_handler.on_key_pressed(pygame.K_a, self._on_left_pressed)
        self.input_handler.on_key_pressed(pygame.K_d, self._on_right_pressed)
        self.input_handler.on_key_pressed(pygame.K_w, self._on_up_pressed)
        self.input_handler.on_key_pressed(pygame.K_s, self._on_down_pressed)

        logger.info("Input handler initialized")

    def _initialize_characters(self) -> None:
        """Initialize character system without pre-selecting any character.

        Characters are created on-demand when the player selects one from
        the character selection screen in the main menu.
        """
        if not self.game_loop or not self.renderer:
            raise RuntimeError("Game loop and renderer must be initialized first")

        try:
            # Create character factory - but don't pre-select any character
            self.character_factory = CharacterFactory()

            # Initialize empty character list - player must select a character
            # from the main menu before starting gameplay
            self._characters = []
            self._selected_character_type: Optional[str] = None

            logger.info("Character system initialized - awaiting character selection")

        except Exception as e:
            logger.error(f"Failed to initialize character system: {e}")
            # Don't fail - continue without characters
            self._characters = []

    def _initialize_world_map(self) -> None:
        """Initialize the world map screen."""
        self._world_map_screen = WorldMapScreen(
            resolution=self.resolution,
            on_zone_selected=self._on_zone_selected,
            on_back_to_menu=self._on_world_map_back,
        )
        logger.info("World map screen initialized")

    def _setup_world_map_input(self) -> None:
        """Register input handlers for world map navigation."""
        if not self.input_handler or not self._world_map_screen:
            return

        from kaiju_guardians.core.gameloop.input_handler import MouseButton

        # Store references to callbacks for later removal
        # NOTE: We use wrapper functions for Enter/KP_Enter to check state,
        # preventing immediate door activation when transitioning from menu
        self._world_map_input_callbacks = {
            pygame.K_UP: self._world_map_screen._navigate_up,
            pygame.K_DOWN: self._world_map_screen._navigate_down,
            pygame.K_LEFT: self._world_map_screen._navigate_up,
            pygame.K_RIGHT: self._world_map_screen._navigate_down,
            pygame.K_RETURN: self._world_map_activate_door_safe,
            pygame.K_KP_ENTER: self._world_map_activate_door_safe,
            pygame.K_w: self._world_map_screen._navigate_up,
            pygame.K_s: self._world_map_screen._navigate_down,
            pygame.K_a: self._world_map_screen._navigate_up,
            pygame.K_d: self._world_map_screen._navigate_down,
        }

        for key, callback in self._world_map_input_callbacks.items():
            self.input_handler.on_key_pressed(key, callback)

        # Register mouse click handler for world map
        self._world_map_mouse_callback = self._handle_world_map_click
        self.input_handler.on_mouse_clicked(
            MouseButton.LEFT, self._world_map_mouse_callback
        )

        # Set flag to block immediate door activation on first Enter press
        # This prevents the Enter key from menu transition from also activating a door
        self._world_map_ready_for_input = False

        logger.debug("World map input handlers registered")

    def _world_map_activate_door_safe(self) -> None:
        """Safely activate the selected door in world map.

        This wrapper prevents immediate door activation when first entering
        the world map from the menu, avoiding the Enter key from the menu
        transition also triggering a door selection.
        """
        if self._state != GameStateType.WORLD_MAP:
            return

        if not getattr(self, "_world_map_ready_for_input", True):
            # Skip the first Enter press that transitioned us here
            return

        if self._world_map_screen:
            self._world_map_screen._activate_selected_door()

    def _handle_world_map_click(self, pos: tuple) -> None:
        """Handle mouse click on world map.

        Args:
            pos: Mouse position (x, y)
        """
        if self._state != GameStateType.WORLD_MAP or not self._world_map_screen:
            return

        # Check back button
        if (
            self._world_map_screen._back_button_rect
            and self._world_map_screen._back_button_rect.collidepoint(pos)
        ):
            self._world_map_screen._handle_back()
            return

        # Check doors
        for door in self._world_map_screen._doors:
            if door.check_click(pos):
                self._world_map_screen._on_door_selected(door)
                return

    def _teardown_world_map_input(self) -> None:
        """Unregister input handlers for world map navigation."""
        if not self.input_handler:
            return

        from kaiju_guardians.core.gameloop.input_handler import MouseButton

        # Remove key callbacks if they exist
        if hasattr(self, "_world_map_input_callbacks"):
            for key, callback in self._world_map_input_callbacks.items():
                if key in self.input_handler._key_pressed_callbacks:
                    if callback in self.input_handler._key_pressed_callbacks[key]:
                        self.input_handler._key_pressed_callbacks[key].remove(callback)
            del self._world_map_input_callbacks

        # Remove mouse callback if it exists
        if hasattr(self, "_world_map_mouse_callback"):
            button_key = MouseButton.LEFT.value
            if button_key in self.input_handler._mouse_clicked_callbacks:
                callbacks = self.input_handler._mouse_clicked_callbacks[button_key]
                if self._world_map_mouse_callback in callbacks:
                    callbacks.remove(self._world_map_mouse_callback)
            del self._world_map_mouse_callback

        # Reset the world map input ready flag
        if hasattr(self, "_world_map_ready_for_input"):
            del self._world_map_ready_for_input

        logger.debug("World map input handlers unregistered")

    def _on_zone_selected(self, zone_id: str, region: WorldRegion) -> None:
        """Handle zone selection from world map."""
        self._selected_zone = zone_id
        self._selected_region = region
        logger.info(f"Zone selected: {zone_id} in {region.value}")

        # Teardown world map input handlers
        self._teardown_world_map_input()

        # Transition to gameplay
        if self._world_map_screen:
            self._world_map_screen.hide()
        self._state = GameStateType.PLAYING
        logger.info("Transitioning from world map to gameplay")

    def _on_world_map_back(self) -> None:
        """Handle back button from world map."""
        # Teardown world map input handlers
        self._teardown_world_map_input()

        if self._world_map_screen:
            self._world_map_screen.hide()
        self._return_to_main_menu()
        logger.info("Returning to main menu from world map")

    def select_character(
        self, character_type: str, character_id: Optional[str] = None
    ) -> bool:
        """
        Select and create a character for gameplay.

        Args:
            character_type: Type of character to create (e.g., 'godzilla', 'kong', 'suko')
            character_id: Optional custom ID for the character

        Returns:
            True if character was created successfully
        """
        if not self.character_factory:
            logger.error("Character factory not initialized")
            return False

        try:
            # Generate ID if not provided
            if character_id is None:
                character_id = f"player_{character_type}"

            # Create the selected character
            character = self.character_factory.create_character(
                character_type=character_type,
                character_id=character_id,
                position=Position(400.0, 500.0),  # Default screen position
            )

            # Store the character
            self._characters = [character]
            self._selected_character_type = character_type

            logger.info(f"Character selected: {character_type} (ID: {character_id})")
            return True

        except Exception as e:
            logger.error(f"Failed to create character {character_type}: {e}")
            return False

    def get_selected_character(self):
        """Get the currently selected character, if any."""
        return self._characters[0] if self._characters else None

    def get_selected_character_type(self) -> Optional[str]:
        """Get the type of the currently selected character."""
        return getattr(self, "_selected_character_type", None)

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
        # Keep the MENU state - don't override to PLAYING
        # Player must select a character from the menu first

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

        # Update world map
        if self._state == GameStateType.WORLD_MAP and self._world_map_screen:
            self._world_map_screen.update(delta_time)
            # Enable world map input after the first update frame
            # This prevents the Enter key from menu transition from also activating a door
            if not getattr(self, "_world_map_ready_for_input", True):
                self._world_map_ready_for_input = True

        # Update characters with input (only when playing)
        if self._state == GameStateType.PLAYING:
            self._update_characters(delta_time)

    def _render(self, interpolation: float) -> None:
        """Render frame with interpolation."""
        if not self.renderer:
            return

        # Begin frame
        self.renderer.begin_frame()

        # Render game state
        if self._state == GameStateType.MENU:
            self._render_menu()
        elif self._state == GameStateType.WORLD_MAP:
            self._render_world_map()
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
        """Render main menu with character selection."""
        if not self.renderer:
            return

        # Get UI layer
        ui_layer = self.renderer.get_layer("ui")
        if not ui_layer:
            return

        # Draw menu background
        ui_layer.surface.fill((20, 30, 50))

        # Create fonts
        title_font = pygame.font.Font(None, 72)
        menu_font = pygame.font.Font(None, 36)
        char_font = pygame.font.Font(None, 48)

        # Draw title
        title = title_font.render("KAIJU GUARDIANS", True, (255, 200, 50))
        title_rect = title.get_rect(center=(self.resolution[0] // 2, 100))
        ui_layer.surface.blit(title, title_rect)

        # Draw subtitle
        subtitle = menu_font.render("Earth's Protectors", True, (200, 200, 200))
        subtitle_rect = subtitle.get_rect(center=(self.resolution[0] // 2, 160))
        ui_layer.surface.blit(subtitle, subtitle_rect)

        # Draw character selection section
        select_label = menu_font.render("Select Your Guardian:", True, (150, 200, 255))
        select_rect = select_label.get_rect(center=(self.resolution[0] // 2, 240))
        ui_layer.surface.blit(select_label, select_rect)

        # Draw character options
        y_pos = 300
        for i, char_type in enumerate(self._available_characters):
            # Highlight selected character
            if i == self._selected_character_index:
                color = (100, 255, 100)  # Green for selected
                prefix = "► "
                suffix = " ◄"
            else:
                color = (200, 200, 200)  # Gray for unselected
                prefix = "  "
                suffix = "  "

            char_name = char_type.title()
            text = char_font.render(f"{prefix}{char_name}{suffix}", True, color)
            text_rect = text.get_rect(center=(self.resolution[0] // 2, y_pos))
            ui_layer.surface.blit(text, text_rect)
            y_pos += 60

        # Draw instructions
        y_pos += 40
        if self._selected_character_index >= 0:
            start_text = menu_font.render("Press ENTER to Start", True, (100, 255, 100))
        else:
            start_text = menu_font.render(
                "WASD/Arrows to Select Character", True, (255, 200, 100)
            )
        start_rect = start_text.get_rect(center=(self.resolution[0] // 2, y_pos))
        ui_layer.surface.blit(start_text, start_rect)

        quit_text = menu_font.render("Press ESC to Quit", True, (255, 255, 255))
        quit_rect = quit_text.get_rect(center=(self.resolution[0] // 2, y_pos + 40))
        ui_layer.surface.blit(quit_text, quit_rect)

    def _render_world_map(self) -> None:
        """Render the world map screen."""
        if not self.renderer or not self._world_map_screen:
            return

        # Get UI layer for world map rendering
        ui_layer = self.renderer.get_layer("ui")
        if ui_layer:
            # Render world map to the UI layer
            self._world_map_screen.render(ui_layer.surface)

    def _render_game(self, interpolation: float) -> None:
        """Render gameplay."""
        if not self.renderer:
            return

        # Get layers
        bg_layer = self.renderer.get_layer("background")
        char_layer = self.renderer.get_layer("characters")
        ui_layer = self.renderer.get_layer("ui")

        if bg_layer:
            # Draw a gradient-like background
            bg_layer.surface.fill((30, 50, 80))

            # Draw a simple ground
            ground_rect = pygame.Rect(
                0, self.resolution[1] - 100, self.resolution[0], 100
            )
            pygame.draw.rect(bg_layer.surface, (40, 80, 40), ground_rect)

        # Render characters on the character layer
        if char_layer and hasattr(self, "_characters"):
            self._render_characters(char_layer)

        if ui_layer:
            # Create fonts
            title_font = pygame.font.Font(None, 48)
            info_font = pygame.font.Font(None, 28)

            # Draw game title
            title = title_font.render("KAIJU GUARDIANS", True, (255, 220, 100))
            ui_layer.surface.blit(title, (20, 20))

            # Draw instructions
            instructions = [
                "Game is running!",
                "",
                "Controls:",
                "  WASD/Arrows - Move character",
                "  P - Pause/Resume",
                "  F3 - Show Debug Info",
                "  F11 - Toggle Fullscreen",
                "  ESC - Quit to Menu",
            ]
            y_pos = 100
            for line in instructions:
                text = info_font.render(line, True, (200, 200, 200))
                ui_layer.surface.blit(text, (20, y_pos))
                y_pos += 30

            # Draw character count
            if hasattr(self, "_characters"):
                char_info = info_font.render(
                    f"Characters: {len(self._characters)}", True, (100, 200, 255)
                )
                ui_layer.surface.blit(char_info, (self.resolution[0] - 200, 20))

            # Draw status
            status_text = info_font.render(
                f"State: {self._state.value.upper()}", True, (100, 255, 100)
            )
            ui_layer.surface.blit(status_text, (20, self.resolution[1] - 40))

    def _render_characters(self, layer) -> None:
        """Render all characters with placeholder shapes."""
        if not hasattr(self, "_characters") or not self._characters:
            return

        for character in self._characters:
            # Get character position
            pos = character.position
            screen_x = int(pos.x)
            screen_y = int(pos.y)

            # Character placeholder dimensions
            char_width = 64
            char_height = 80

            # Determine color based on character name or type
            char_name = character.name.lower() if hasattr(character, "name") else ""
            char_type = (
                character.character_type.lower()
                if hasattr(character, "character_type")
                else ""
            )

            # Check both name and type for character identification
            if (
                "godzilla" in char_name
                or "godzilla" in char_type
                or "abyssal" in char_type
            ):
                base_color = (100, 150, 255)  # Blue for Godzilla
                accent_color = (50, 100, 200)
            elif "kong" in char_name or "kong" in char_type or "primal" in char_type:
                base_color = (150, 100, 50)  # Brown for Kong
                accent_color = (100, 70, 30)
            elif "suko" in char_name or "suko" in char_type or "tunnel" in char_type:
                base_color = (255, 150, 50)  # Orange for Suko
                accent_color = (200, 100, 30)
            else:
                base_color = (150, 150, 150)  # Gray default
                accent_color = (100, 100, 100)

            # Draw character body (main rectangle)
            body_rect = pygame.Rect(
                screen_x - char_width // 2,
                screen_y - char_height,
                char_width,
                char_height,
            )
            pygame.draw.rect(layer.surface, base_color, body_rect)
            pygame.draw.rect(layer.surface, accent_color, body_rect, 3)

            # Draw character head (circle on top)
            head_radius = 20
            head_center = (screen_x, screen_y - char_height - head_radius + 5)
            pygame.draw.circle(layer.surface, base_color, head_center, head_radius)
            pygame.draw.circle(layer.surface, accent_color, head_center, head_radius, 2)

            # Draw eyes
            eye_offset = 7
            eye_radius = 4
            left_eye = (head_center[0] - eye_offset, head_center[1] - 3)
            right_eye = (head_center[0] + eye_offset, head_center[1] - 3)
            pygame.draw.circle(layer.surface, (255, 255, 255), left_eye, eye_radius)
            pygame.draw.circle(layer.surface, (255, 255, 255), right_eye, eye_radius)
            pygame.draw.circle(layer.surface, (0, 0, 0), left_eye, eye_radius // 2)
            pygame.draw.circle(layer.surface, (0, 0, 0), right_eye, eye_radius // 2)

            # Draw name tag above character
            try:
                name_font = pygame.font.Font(None, 22)
                name_text = name_font.render(character.name, True, (255, 255, 255))
                name_rect = name_text.get_rect(
                    center=(screen_x, screen_y - char_height - head_radius * 2 - 15)
                )
                # Draw shadow
                shadow_text = name_font.render(character.name, True, (0, 0, 0))
                layer.surface.blit(shadow_text, (name_rect.x + 1, name_rect.y + 1))
                layer.surface.blit(name_text, name_rect)
            except Exception:
                pass  # Skip name if font fails

            # Draw health bar above name
            health_pct = character.health_percentage
            bar_width = 60
            bar_height = 8
            bar_x = screen_x - bar_width // 2
            bar_y = screen_y - char_height - head_radius * 2 - 30

            # Background
            pygame.draw.rect(
                layer.surface, (60, 0, 0), (bar_x, bar_y, bar_width, bar_height)
            )
            # Health fill
            fill_width = int(bar_width * health_pct)
            if fill_width > 0:
                if health_pct > 0.6:
                    health_color = (0, 200, 0)
                elif health_pct > 0.3:
                    health_color = (200, 200, 0)
                else:
                    health_color = (200, 0, 0)
                pygame.draw.rect(
                    layer.surface, health_color, (bar_x, bar_y, fill_width, bar_height)
                )
            # Border
            pygame.draw.rect(
                layer.surface, (255, 255, 255), (bar_x, bar_y, bar_width, bar_height), 1
            )

    def _update_characters(self, delta_time: float) -> None:
        """Update character positions based on input."""
        if not hasattr(self, "_characters") or not self._characters:
            return

        # Get keyboard state for movement
        keys = pygame.key.get_pressed()

        # Movement speed (pixels per second)
        move_speed = 200.0 * delta_time

        for character in self._characters:
            # Calculate movement vector
            dx, dy = 0.0, 0.0

            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx -= move_speed
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx += move_speed
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                dy -= move_speed
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy += move_speed

            # Apply movement to character position
            if dx != 0 or dy != 0:
                new_x = character.position.x + dx
                new_y = character.position.y + dy

                # Clamp to screen bounds (with some padding for character size)
                padding = 40
                new_x = max(padding, min(new_x, self.resolution[0] - padding))
                new_y = max(padding + 100, min(new_y, self.resolution[1] - 20))

                # Update character position directly
                character._position.x = new_x
                character._position.y = new_y

            # Update character state
            if hasattr(character, "update"):
                character.update(delta_time)

    def _render_pause_overlay(self) -> None:
        """Render pause menu overlay."""
        if not self.renderer:
            return

        ui_layer = self.renderer.get_layer("ui")
        if not ui_layer:
            return

        # Draw semi-transparent overlay
        overlay = pygame.Surface(self.resolution, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        ui_layer.surface.blit(overlay, (0, 0))

        # Draw pause text
        font = pygame.font.Font(None, 72)
        pause_text = font.render("PAUSED", True, (255, 255, 255))
        pause_rect = pause_text.get_rect(
            center=(self.resolution[0] // 2, self.resolution[1] // 2 - 50)
        )
        ui_layer.surface.blit(pause_text, pause_rect)

        # Draw resume instruction
        small_font = pygame.font.Font(None, 36)
        resume_text = small_font.render("Press P to Resume", True, (200, 200, 200))
        resume_rect = resume_text.get_rect(
            center=(self.resolution[0] // 2, self.resolution[1] // 2 + 10)
        )
        ui_layer.surface.blit(resume_text, resume_rect)

        # Draw quit instruction
        quit_text = small_font.render(
            "Press ESC to Quit to Menu", True, (200, 200, 200)
        )
        quit_rect = quit_text.get_rect(
            center=(self.resolution[0] // 2, self.resolution[1] // 2 + 50)
        )
        ui_layer.surface.blit(quit_text, quit_rect)

    def _render_loading(self) -> None:
        """Render loading screen."""
        if not self.renderer:
            return

        ui_layer = self.renderer.get_layer("ui")
        if not ui_layer:
            return

        ui_layer.surface.fill((20, 20, 40))

        font = pygame.font.Font(None, 48)
        loading_text = font.render("Loading...", True, (255, 255, 255))
        loading_rect = loading_text.get_rect(
            center=(self.resolution[0] // 2, self.resolution[1] // 2)
        )
        ui_layer.surface.blit(loading_text, loading_rect)

    def _render_game_over(self) -> None:
        """Render game over screen."""
        if not self.renderer:
            return

        ui_layer = self.renderer.get_layer("ui")
        if not ui_layer:
            return

        ui_layer.surface.fill((40, 20, 20))

        font = pygame.font.Font(None, 72)
        game_over_text = font.render("GAME OVER", True, (255, 50, 50))
        game_over_rect = game_over_text.get_rect(
            center=(self.resolution[0] // 2, self.resolution[1] // 2)
        )
        ui_layer.surface.blit(game_over_text, game_over_rect)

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
        """Handle ESC key press.

        Behavior by game state:
        - PLAYING: Immediately quit to main menu
        - PAUSED: Resume game and quit to main menu
        - MENU: Exit the application entirely
        - WORLD_MAP: Return to main menu
        - GAME_OVER: Return to main menu
        - LOADING: No action (prevent interrupting loads)
        """
        if self._state == GameStateType.PLAYING:
            # Quit gameplay and return to main menu
            self._return_to_main_menu()
            logger.info("ESC pressed during gameplay - returning to main menu")
        elif self._state == GameStateType.PAUSED:
            # Resume first, then return to main menu
            if self.game_loop:
                self.game_loop.resume()
            self._return_to_main_menu()
            logger.info("ESC pressed while paused - returning to main menu")
        elif self._state == GameStateType.MENU:
            # Exit the application
            if self.game_loop:
                self.game_loop.stop()
            logger.info("ESC pressed in menu - exiting application")
        elif self._state == GameStateType.WORLD_MAP:
            # Return to main menu from world map
            self._on_world_map_back()
            logger.info("ESC pressed in world map - returning to main menu")
        elif self._state == GameStateType.GAME_OVER:
            # Return to main menu
            self._return_to_main_menu()
            logger.info("ESC pressed at game over - returning to main menu")
        # LOADING state: ignore ESC to prevent interrupting loads

    def _return_to_main_menu(self) -> None:
        """Return to the main menu, resetting game state."""
        # Reset game state
        self._state = GameStateType.MENU

        # Clear selected character
        self._characters = []
        self._selected_character_type = None
        self._selected_character_index = -1

        # Ensure game loop is not paused
        if self.game_loop and self.game_loop.is_paused:
            self.game_loop.resume()

        # Reset camera if available
        if self.camera:
            self.camera.reset()

        logger.info("Returned to main menu")

    def _on_enter_pressed(self) -> None:
        """Handle ENTER key press to start game from menu."""
        if self._state == GameStateType.MENU:
            # Check if a character has been selected
            if not self._characters:
                logger.warning("Cannot start game - no character selected")
                return

            # Get selected character info to pass to world map
            selected_type = self._available_characters[self._selected_character_index]

            # Update world map with selected character data
            if self._world_map_screen:
                self._world_map_screen.set_character(
                    character_id=selected_type.lower(),
                    name=selected_type.title(),
                    abilities=[],  # TODO: Get from character factory
                    level=1,
                    unlocked_zones=[
                        "temple_of_titans",
                        "crystal_caverns",
                    ],  # Starting zones
                )
                self._world_map_screen.show()

            # Setup world map input handlers
            self._setup_world_map_input()

            # Transition to world map instead of directly to gameplay
            self._state = GameStateType.WORLD_MAP
            logger.info(f"Transitioned to world map with character: {selected_type}")

    def _on_left_pressed(self) -> None:
        """Handle LEFT arrow key - previous character in menu."""
        if self._state == GameStateType.MENU:
            self._cycle_character(-1)

    def _on_right_pressed(self) -> None:
        """Handle RIGHT arrow key - next character in menu."""
        if self._state == GameStateType.MENU:
            self._cycle_character(1)

    def _on_up_pressed(self) -> None:
        """Handle UP arrow key - previous character in menu."""
        if self._state == GameStateType.MENU:
            self._cycle_character(-1)

    def _on_down_pressed(self) -> None:
        """Handle DOWN arrow key - next character in menu."""
        if self._state == GameStateType.MENU:
            self._cycle_character(1)

    def _cycle_character(self, direction: int) -> None:
        """Cycle through available characters.

        Args:
            direction: -1 for previous, +1 for next
        """
        if not self._available_characters:
            return

        num_chars = len(self._available_characters)

        if self._selected_character_index < 0:
            # No selection yet - start at first (if going forward) or last (if going back)
            self._selected_character_index = 0 if direction > 0 else num_chars - 1
        else:
            # Cycle through characters with wrap-around
            self._selected_character_index = (
                self._selected_character_index + direction
            ) % num_chars

        # Create the selected character
        selected_type = self._available_characters[self._selected_character_index]
        if self.select_character(selected_type):
            logger.info(f"Character selected: {selected_type}")
        else:
            logger.error(f"Failed to select character: {selected_type}")

    def _toggle_fullscreen(self) -> None:
        """Toggle fullscreen mode.

        Works in all game states (gameplay, menus, character selection, etc.).
        Maintains game resolution and aspect ratio during mode transitions.
        UI elements scale and position properly in both display modes.
        """
        try:
            self.fullscreen = not self.fullscreen
            logger.info(f"Toggling fullscreen to: {self.fullscreen}")

            flags = pygame.DOUBLEBUF | pygame.HWSURFACE
            if self.fullscreen:
                flags |= pygame.FULLSCREEN
                # Get the display info for proper fullscreen resolution
                display_info = pygame.display.Info()
                logger.info(
                    f"Fullscreen mode: {display_info.current_w}x{display_info.current_h}"
                )

            # Re-create the display with new mode
            self.screen = pygame.display.set_mode(self.resolution, flags)
            pygame.display.set_caption(self.title)  # Restore window title

            # Update renderer with new screen surface
            if self.renderer:
                self.renderer.screen = self.screen
                # Force renderer to reinitialize layers with new screen
                if hasattr(self.renderer, "_initialize_layers"):
                    self.renderer._initialize_layers()

            # Update camera viewport if available
            if self.camera:
                self.camera.viewport_width = self.resolution[0]
                self.camera.viewport_height = self.resolution[1]

            logger.info(f"Fullscreen mode changed to: {self.fullscreen}")
        except pygame.error as e:
            logger.error(f"Failed to toggle fullscreen: {e}")
            # Revert the flag if toggle failed
            self.fullscreen = not self.fullscreen

    def _toggle_pause(self) -> None:
        """Toggle pause state.

        Only works during active gameplay (PLAYING or PAUSED states).
        Has no effect during menus, character selection, loading, or game over screens.
        """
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
        # P key has no effect in MENU, LOADING, or GAME_OVER states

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
