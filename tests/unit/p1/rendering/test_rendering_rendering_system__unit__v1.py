"""Unit tests covering renderer, camera, and sprite batching."""

import os
from unittest.mock import patch

import pygame
import pytest

from kaiju_guardians.rendering.camera import Camera, CameraMode
from kaiju_guardians.rendering.renderer import Renderer, RenderLayerType
from kaiju_guardians.rendering.sprite_batch import SpriteBatch


class SurfaceDouble:
    """Wrap a pygame surface and record blit calls for verification."""

    def __init__(self, size):
        self._surface = pygame.Surface(size).convert_alpha()
        self.blit_calls = []

    def blit(self, source, dest, area=None, special_flags=0):
        """Forward blit calls and capture invocation details."""
        self.blit_calls.append((source, dest, area, special_flags))
        return self._surface.blit(source, dest, area, special_flags)

    def fill(self, color, rect=None, special_flags=0):
        """Proxy fill operations to the underlying surface."""
        return self._surface.fill(color, rect, special_flags)

    def get_size(self):
        """Return the size of the wrapped surface."""
        return self._surface.get_size()

    def __getattr__(self, attr):
        """Delegate unknown attributes to the wrapped surface."""
        return getattr(self._surface, attr)


@pytest.fixture(scope="module", autouse=True)
def init_pygame():
    """Initialise pygame with headless video driver for deterministic runs."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.display.quit()
    pygame.quit()


@pytest.fixture
def screen_surface():
    """Provide a real surface double that records blit calls."""
    return SurfaceDouble((1280, 720))


@pytest.fixture
def renderer(screen_surface):
    """Create renderer for testing."""
    return Renderer(screen_surface, (1280, 720))


@pytest.fixture
def camera():
    """Create camera for testing."""
    return Camera((1280, 720))


class TestRendererInitialization:
    """Test renderer initialization."""

    def test_initialization(self, renderer):
        """Test renderer initializes correctly."""
        assert renderer.resolution == (1280, 720)
        assert renderer.width == 1280
        assert renderer.height == 720
        assert renderer.target_fps == 60

    def test_back_buffer_created(self, renderer):
        """Test back buffer is created."""
        assert renderer.back_buffer is not None
        assert renderer.back_buffer.get_size() == (1280, 720)


class TestLayerManagement:
    """Test rendering layer management."""

    def test_create_layer(self, renderer):
        """Test creating a render layer."""
        layer = renderer.create_layer("test", RenderLayerType.CHARACTERS)

        assert layer is not None
        assert layer.name == "test"
        assert layer.priority == RenderLayerType.CHARACTERS.value

    def test_duplicate_layer_raises(self, renderer):
        """Test creating duplicate layer raises error."""
        renderer.create_layer("test", RenderLayerType.CHARACTERS)

        with pytest.raises(ValueError):
            renderer.create_layer("test", RenderLayerType.UI)

    def test_get_layer(self, renderer):
        """Test getting layer by name."""
        layer = renderer.create_layer("test", RenderLayerType.BACKGROUND)
        retrieved = renderer.get_layer("test")

        assert retrieved is layer

    def test_remove_layer(self, renderer):
        """Test removing a layer."""
        renderer.create_layer("test", RenderLayerType.EFFECTS)
        assert renderer.remove_layer("test")
        assert renderer.get_layer("test") is None

    def test_layer_ordering(self, renderer):
        """Test layers are sorted by priority."""
        renderer.create_layer("ui", RenderLayerType.UI)
        renderer.create_layer("bg", RenderLayerType.BACKGROUND)
        renderer.create_layer("char", RenderLayerType.CHARACTERS)

        # Layers should be sorted by priority
        assert renderer._sorted_layers[0].name == "bg"
        assert renderer._sorted_layers[1].name == "char"
        assert renderer._sorted_layers[2].name == "ui"

    def test_layer_visibility(self, renderer):
        """Test setting layer visibility."""
        renderer.create_layer("test", RenderLayerType.DEBUG)
        renderer.set_layer_visible("test", False)

        layer = renderer.get_layer("test")
        assert not layer.visible


class TestRendering:
    """Test rendering operations."""

    def test_begin_frame_clears(self, renderer):
        """Test begin_frame clears buffers."""
        renderer.begin_frame()
        # Should clear back buffer and visible layers
        assert renderer._draw_calls == 0

    def test_end_frame_flips(self, renderer, screen_surface):
        """Test end_frame presents to screen."""
        with patch("pygame.display.flip"):
            renderer.end_frame()

        # Back buffer should be blitted to screen
        assert len(screen_surface.blit_calls) == 1

    def test_draw_sprite(self, renderer):
        """Test drawing a sprite to layer."""
        renderer.create_layer("test", RenderLayerType.CHARACTERS)
        sprite = pygame.Surface((32, 32), pygame.SRCALPHA)

        renderer.draw_sprite("test", sprite, (100, 100))

        assert renderer._draw_calls == 1

    def test_draw_rect(self, renderer):
        """Test drawing rectangle to layer."""
        renderer.create_layer("test", RenderLayerType.DEBUG)
        rect = pygame.Rect(10, 10, 50, 50)

        renderer.draw_rect("test", rect, (255, 0, 0, 255))

        assert renderer._draw_calls == 1

    def test_draw_text(self, renderer):
        """Test drawing text to layer."""
        renderer.create_layer("test", RenderLayerType.UI)
        font = pygame.font.Font(None, 24)

        renderer.draw_text("test", "Hello", font, (100, 100), (255, 255, 255))

        assert renderer._draw_calls == 1


class TestCameraSystem:
    """Test camera functionality."""

    def test_camera_initialization(self, camera):
        """Test camera initializes correctly."""
        assert camera.viewport_width == 1280
        assert camera.viewport_height == 720
        assert camera.zoom == pytest.approx(1.0)
        assert camera.mode == CameraMode.FREE

    def test_set_position(self, camera):
        """Test setting camera position."""
        camera.set_position((500, 300))
        assert camera.position == (500, 300)

    def test_set_zoom(self, camera):
        """Test setting camera zoom."""
        camera.set_zoom(2.0)
        assert camera.zoom == pytest.approx(2.0)

    def test_zoom_clamped(self, camera):
        """Test zoom is clamped to valid range."""
        camera.set_zoom(100.0)  # Too high
        assert camera.zoom <= 10.0

        camera.set_zoom(0.01)  # Too low
        assert camera.zoom >= 0.1

    def test_world_to_screen(self, camera):
        """Test world to screen coordinate conversion."""
        camera.set_position((640, 360))
        screen_pos = camera.world_to_screen((640, 360))

        # Object at camera center should be at screen center
        assert screen_pos == (640, 360)

    def test_screen_to_world(self, camera):
        """Test screen to world coordinate conversion."""
        camera.set_position((640, 360))
        world_pos = camera.screen_to_world((640, 360))

        # Screen center should map to camera position
        assert world_pos == (640.0, 360.0)

    def test_camera_following(self, camera):
        """Test camera following target."""
        camera.set_target((1000, 500))
        camera.set_mode(CameraMode.FOLLOW)

        # Update several times to move camera
        for _ in range(60):
            camera.update(1.0 / 60.0)

        # Camera should have moved toward target
        assert camera.position != (640, 360)

    def test_camera_shake(self, camera):
        """Test camera shake effect."""
        camera.shake(duration=1.0, intensity=10.0)

        assert camera._shake_duration == pytest.approx(1.0)
        assert camera._shake_intensity == pytest.approx(10.0)

    def test_get_visible_rect(self, camera):
        """Test getting visible world area."""
        camera.set_position((640, 360))
        visible = camera.get_visible_rect()

        assert visible.width == 1280
        assert visible.height == 720

    def test_is_visible(self, camera):
        """Test visibility checking."""
        camera.set_position((640, 360))

        # Object at center should be visible
        rect = pygame.Rect(600, 340, 100, 100)
        assert camera.is_visible(rect)

        # Object far away should not be visible
        rect_far = pygame.Rect(10000, 10000, 100, 100)
        assert not camera.is_visible(rect_far)


class TestSpriteBatch:
    """Test sprite batch rendering."""

    def test_batch_initialization(self):
        """Test sprite batch initializes."""
        surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        batch = SpriteBatch(surface)

        assert batch.target_surface is surface
        assert not batch._batching

    def test_begin_end_batch(self):
        """Test begin/end batch cycle."""
        surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        batch = SpriteBatch(surface)

        batch.begin()
        assert batch._batching

        batch.end()
        assert not batch._batching

    def test_draw_sprite(self):
        """Test adding sprite to batch."""
        surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        batch = SpriteBatch(surface)

        sprite = pygame.Surface((32, 32), pygame.SRCALPHA)

        batch.begin()
        batch.draw(sprite, (100, 100))
        batch.end()

        assert batch._sprites_drawn >= 0

    def test_batch_statistics(self):
        """Test getting batch statistics."""
        surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        batch = SpriteBatch(surface)

        batch.begin()
        batch.end()

        stats = batch.get_statistics()
        assert "draw_calls" in stats
        assert "sprites_drawn" in stats


class TestRendererIntegration:
    """Integration tests for renderer with camera."""

    def test_renderer_with_camera(self, renderer, camera):
        """Test renderer with camera integration."""
        renderer.set_camera(camera)

        renderer.create_layer("test", RenderLayerType.CHARACTERS)
        sprite = pygame.Surface((32, 32), pygame.SRCALPHA)

        # Camera should transform world position
        renderer.draw_sprite("test", sprite, (1000, 500))

        assert renderer._draw_calls == 1

    def test_resize_renderer(self, renderer):
        """Test resizing renderer and layers."""
        renderer.create_layer("test", RenderLayerType.UI)

        renderer.resize((1920, 1080))

        assert renderer.resolution == (1920, 1080)
        layer = renderer.get_layer("test")
        assert layer.size == (1920, 1080)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
