"""
Kaiju Guardians: Game Loop and Rendering System Integration Example

Demonstrates how to integrate the game loop, rendering system, camera,
and input handler to create a complete game application.

Author: Kaiju Guardians Development Team
Date: October 3, 2025
"""

import pygame

from kaiju_guardians.core.gameloop.game_application import GameApplication
from kaiju_guardians.core.gameloop.game_loop import GameLoop
from kaiju_guardians.core.gameloop.input_handler import InputHandler
from kaiju_guardians.core.gameloop.performance_monitor import PerformanceMonitor
from kaiju_guardians.rendering.camera import Camera, CameraMode
from kaiju_guardians.rendering.render_layer import RenderLayerType
from kaiju_guardians.rendering.renderer import Renderer
from kaiju_guardians.rendering.sprite_batch import SpriteBatch

# ============================================================================
# Example 1: Basic Game Application Setup
# ============================================================================


def example_basic_setup():
    """Basic game application with rendering."""

    # Create application with target resolution
    app = GameApplication(
        resolution=(1280, 720), title="Kaiju Guardians", target_fps=60
    )

    # Initialize all systems
    app.initialize()

    # Define game state
    class GameState:
        def __init__(self):
            self.player_pos = [640, 360]
            self.enemies = []

    game_state = GameState()

    # Fixed update callback (60 FPS, deterministic)
    def fixed_update(delta_time):
        # Move player based on input
        if app.input_handler.is_key_held(pygame.K_w):
            game_state.player_pos[1] -= 200 * delta_time
        if app.input_handler.is_key_held(pygame.K_s):
            game_state.player_pos[1] += 200 * delta_time
        if app.input_handler.is_key_held(pygame.K_a):
            game_state.player_pos[0] -= 200 * delta_time
        if app.input_handler.is_key_held(pygame.K_d):
            game_state.player_pos[0] += 200 * delta_time

    # Render callback (variable FPS, uses interpolation)
    def render(interpolation):
        # Clear frame
        app.renderer.begin_frame()

        # Render player sprite
        player_layer = app.renderer.get_layer("characters")
        player_rect = pygame.Rect(
            game_state.player_pos[0], game_state.player_pos[1], 64, 64
        )
        pygame.draw.rect(player_layer.surface, (0, 255, 0), player_rect)

        # End frame (composite and flip)
        app.renderer.end_frame()

    # Register callbacks
    app.game_loop.on_fixed_update(fixed_update)
    app.game_loop.on_render(render)

    # Run application
    app.run()


# ============================================================================
# Example 2: Camera System Integration
# ============================================================================


def example_camera_system():
    """Game with camera following player."""

    app = GameApplication(resolution=(1280, 720))
    app.initialize()

    # Create camera
    camera = Camera(viewport_size=(1280, 720), world_bounds=(0, 0, 4000, 3000))
    camera.set_mode(CameraMode.FOLLOW)
    camera.smoothing = 0.1  # Smooth following
    app.renderer.set_camera(camera)

    class GameState:
        def __init__(self):
            self.player_pos = pygame.Vector2(2000, 1500)
            self.velocity = pygame.Vector2(0, 0)

    game_state = GameState()

    def fixed_update(delta_time):
        # Input handling
        game_state.velocity = pygame.Vector2(0, 0)
        if app.input_handler.is_key_held(pygame.K_w):
            game_state.velocity.y = -300
        if app.input_handler.is_key_held(pygame.K_s):
            game_state.velocity.y = 300
        if app.input_handler.is_key_held(pygame.K_a):
            game_state.velocity.x = -300
        if app.input_handler.is_key_held(pygame.K_d):
            game_state.velocity.x = 300

        # Update player position
        game_state.player_pos += game_state.velocity * delta_time

        # Update camera to follow player
        camera.set_target(game_state.player_pos)
        camera.update(delta_time)

    def render(interpolation):
        app.renderer.begin_frame()

        # Draw world grid
        env_layer = app.renderer.get_layer("environment")
        for x in range(0, 4000, 100):
            for y in range(0, 3000, 100):
                world_pos = pygame.Vector2(x, y)
                screen_pos = camera.world_to_screen(world_pos)
                pygame.draw.circle(
                    env_layer.surface,
                    (100, 100, 100),
                    (int(screen_pos.x), int(screen_pos.y)),
                    2,
                )

        # Draw player (always centered due to camera)
        char_layer = app.renderer.get_layer("characters")
        screen_pos = camera.world_to_screen(game_state.player_pos)
        player_rect = pygame.Rect(screen_pos.x - 32, screen_pos.y - 32, 64, 64)
        pygame.draw.rect(char_layer.surface, (0, 255, 0), player_rect)

        # Draw UI (world position)
        ui_layer = app.renderer.get_layer("ui")
        font = pygame.font.Font(None, 36)
        pos_text = font.render(
            f"Position: ({int(game_state.player_pos.x)}, {int(game_state.player_pos.y)})",
            True,
            (255, 255, 255),
        )
        ui_layer.surface.blit(pos_text, (10, 10))

        app.renderer.end_frame()

    app.game_loop.on_fixed_update(fixed_update)
    app.game_loop.on_render(render)
    app.run()


# ============================================================================
# Example 3: Sprite Batch Optimization
# ============================================================================


def example_sprite_batching():
    """Render many sprites efficiently with batching."""

    app = GameApplication(resolution=(1280, 720))
    app.initialize()

    camera = Camera(viewport_size=(1280, 720), world_bounds=(0, 0, 2000, 2000))
    app.renderer.set_camera(camera)

    # Create sprite batch
    char_layer = app.renderer.get_layer("characters")
    sprite_batch = SpriteBatch(char_layer.surface, camera, enable_culling=True)

    class Enemy:
        def __init__(self, x, y):
            self.position = pygame.Vector2(x, y)
            self.velocity = pygame.Vector2(0, 0)
            self.texture = create_enemy_texture()

    # Create 1000 enemies
    enemies = []
    for i in range(1000):
        x = (i % 40) * 50
        y = (i // 40) * 50
        enemies.append(Enemy(x, y))

    def fixed_update(delta_time):
        # Update enemies
        for enemy in enemies:
            enemy.velocity.x = 50 * delta_time
            enemy.position += enemy.velocity

            # Wrap around
            if enemy.position.x > 2000:
                enemy.position.x = 0

    def render(interpolation):
        app.renderer.begin_frame()

        # Batch render all enemies
        sprite_batch.begin()
        for enemy in enemies:
            sprite_batch.draw(enemy.texture, enemy.position)
        sprite_batch.end()

        # Show batch statistics
        stats = sprite_batch.get_statistics()
        ui_layer = app.renderer.get_layer("ui")
        font = pygame.font.Font(None, 24)
        stats_text = font.render(
            f"Drawn: {stats['sprites_drawn']} | Culled: {stats['sprites_culled']} | Batches: {stats['batch_count']}",
            True,
            (255, 255, 0),
        )
        ui_layer.surface.blit(stats_text, (10, 10))

        app.renderer.end_frame()

    app.game_loop.on_fixed_update(fixed_update)
    app.game_loop.on_render(render)
    app.run()


# ============================================================================
# Example 4: Performance Monitoring
# ============================================================================


def example_performance_monitoring():
    """Monitor game performance with debug overlay."""

    app = GameApplication(resolution=(1280, 720))
    app.initialize()

    # Enable debug overlay (F3 key)
    show_debug = [False]

    def toggle_debug():
        show_debug[0] = not show_debug[0]

    app.input_handler.on_key_pressed(pygame.K_F3, toggle_debug)

    def render(interpolation):
        app.renderer.begin_frame()

        # Render game content here...

        # Show performance overlay
        if show_debug[0]:
            debug_layer = app.renderer.get_layer("debug")
            perf = app.performance_monitor

            font = pygame.font.Font(None, 24)
            y_offset = 10

            # FPS
            fps_text = font.render(
                f"FPS: {perf.get_current_fps():.1f}", True, (255, 255, 0)
            )
            debug_layer.surface.blit(fps_text, (10, y_offset))
            y_offset += 30

            # Frame time
            frame_time = perf.get_average_frame_time() * 1000
            ft_text = font.render(
                f"Frame Time: {frame_time:.2f}ms", True, (255, 255, 0)
            )
            debug_layer.surface.blit(ft_text, (10, y_offset))
            y_offset += 30

            # P95/P99
            stats = perf.get_statistics()
            p95_text = font.render(
                f"P95: {stats['p95_frame_time']*1000:.2f}ms", True, (255, 255, 0)
            )
            debug_layer.surface.blit(p95_text, (10, y_offset))
            y_offset += 30

            p99_text = font.render(
                f"P99: {stats['p99_frame_time']*1000:.2f}ms", True, (255, 255, 0)
            )
            debug_layer.surface.blit(p99_text, (10, y_offset))

        app.renderer.end_frame()

    app.game_loop.on_render(render)
    app.run()


# ============================================================================
# Helper Functions
# ============================================================================


def create_enemy_texture():
    """Create a simple enemy sprite texture."""
    surface = pygame.Surface((32, 32))
    surface.fill((255, 0, 0))
    pygame.draw.circle(surface, (255, 255, 0), (16, 16), 12)
    return surface


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    # Run desired example
    print("Kaiju Guardians - Game Loop and Rendering Integration Examples")
    print("1. Basic Setup")
    print("2. Camera System")
    print("3. Sprite Batching")
    print("4. Performance Monitoring")

    choice = input("Select example (1-4): ")

    if choice == "1":
        example_basic_setup()
    elif choice == "2":
        example_camera_system()
    elif choice == "3":
        example_sprite_batching()
    elif choice == "4":
        example_performance_monitoring()
    else:
        print("Invalid choice")
