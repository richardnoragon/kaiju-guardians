"""
Renderer
Core rendering system with double buffering, layer management,
and performance optimization.

Performance Targets:
- 60 FPS rendering
- Frame draw time < 16ms
- Layer compositing < 2ms
- Memory usage < 50MB for render buffers
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

import pygame

from .render_layer import RenderLayer, RenderLayerType

logger = logging.getLogger(__name__)


class Renderer:
    """
    Core rendering system with double buffering and layer management.

    Features:
    - Double buffering for smooth rendering
    - Layer-based rendering with priority ordering
    - Camera system integration
    - Sprite batch rendering
    - Performance monitoring
    - Screen clearing and flipping

    Example:
        ```python
        renderer = Renderer(screen, (1280, 720))

        # Create layers
        bg_layer = renderer.create_layer("background", RenderLayerType.BACKGROUND)
        char_layer = renderer.create_layer("characters", RenderLayerType.CHARACTERS)

        # Render loop
        def render(interpolation):
            renderer.begin_frame()

            # Draw to layers
            bg_layer.surface.blit(background_image, (0, 0))
            char_layer.surface.blit(character_sprite, character_pos)

            renderer.end_frame()
        ```
    """

    def __init__(
        self,
        screen: pygame.Surface,
        resolution: Tuple[int, int],
        enable_vsync: bool = True,
        target_fps: int = 60,
    ) -> None:
        """
        Initialize renderer.

        Args:
            screen: Main pygame display surface
            resolution: Screen resolution (width, height)
            enable_vsync: Enable vertical sync
            target_fps: Target FPS for performance monitoring
        """
        self.screen = screen
        self.resolution = resolution
        self.width, self.height = resolution
        self.enable_vsync = enable_vsync
        self.target_fps = target_fps

        # Create back buffer for double buffering
        self.back_buffer = pygame.Surface(resolution)

        # Rendering layers
        self._layers: Dict[str, RenderLayer] = {}
        self._sorted_layers: List[RenderLayer] = []

        # Camera system
        self._camera: Optional[Any] = None  # Will be Camera instance

        # Performance tracking
        self._frame_count: int = 0
        self._draw_calls: int = 0

        # Clear color
        self._clear_color: Tuple[int, int, int] = (0, 0, 0)

        logger.info(
            f"Renderer initialized: resolution={resolution}, "
            f"vsync={enable_vsync}, target_fps={target_fps}"
        )

    def create_layer(
        self, name: str, layer_type: RenderLayerType, alpha_enabled: bool = True
    ) -> RenderLayer:
        """
        Create a new render layer.

        Args:
            name: Layer name (must be unique)
            layer_type: Layer type (determines priority)
            alpha_enabled: Enable alpha blending

        Returns:
            Created RenderLayer instance

        Raises:
            ValueError: If layer with name already exists
        """
        if name in self._layers:
            raise ValueError(f"Layer '{name}' already exists")

        layer = RenderLayer(
            name=name,
            priority=layer_type.value,
            size=self.resolution,
            alpha_enabled=alpha_enabled,
        )

        self._layers[name] = layer
        self._update_layer_order()

        logger.info(f"Created render layer: {name} (type={layer_type.name})")
        return layer

    def get_layer(self, name: str) -> Optional[RenderLayer]:
        """
        Get layer by name.

        Args:
            name: Layer name

        Returns:
            RenderLayer instance or None if not found
        """
        return self._layers.get(name)

    def remove_layer(self, name: str) -> bool:
        """
        Remove a layer.

        Args:
            name: Layer name

        Returns:
            True if layer was removed
        """
        if name in self._layers:
            del self._layers[name]
            self._update_layer_order()
            logger.info(f"Removed render layer: {name}")
            return True
        return False

    def set_layer_visible(self, name: str, visible: bool) -> None:
        """
        Set layer visibility.

        Args:
            name: Layer name
            visible: Visibility flag
        """
        layer = self._layers.get(name)
        if layer:
            layer.visible = visible

    def _update_layer_order(self) -> None:
        """Update sorted layer list based on priorities."""
        self._sorted_layers = sorted(
            self._layers.values(), key=lambda layer: layer.priority
        )

    def set_camera(self, camera: Any) -> None:
        """
        Set active camera.

        Args:
            camera: Camera instance
        """
        self._camera = camera
        logger.info(f"Set active camera: {camera}")

    def set_clear_color(self, color: Tuple[int, int, int]) -> None:
        """
        Set background clear color.

        Args:
            color: RGB color tuple
        """
        self._clear_color = color

    def begin_frame(self) -> None:
        """
        Begin rendering a new frame.

        Clears back buffer and all visible layers.
        """
        # Clear back buffer
        self.back_buffer.fill(self._clear_color)

        # Clear all visible layers
        for layer in self._sorted_layers:
            if layer.visible:
                layer.clear()

        # Reset draw call counter
        self._draw_calls = 0

    def end_frame(self) -> None:
        """
        End frame rendering and present to screen.

        Composites all visible layers to back buffer,
        then flips to front buffer.
        """
        # Composite layers to back buffer
        for layer in self._sorted_layers:
            if layer.visible:
                if self._camera:
                    # Apply camera transformation
                    offset = self._camera.get_offset()
                    self.back_buffer.blit(layer.surface, offset)
                else:
                    self.back_buffer.blit(layer.surface, (0, 0))

        # Flip back buffer to screen
        self.screen.blit(self.back_buffer, (0, 0))
        pygame.display.flip()

        self._frame_count += 1

    def draw_sprite(
        self,
        layer_name: str,
        sprite: pygame.Surface,
        position: Tuple[float, float],
        rotation: float = 0.0,
        scale: float = 1.0,
        alpha: int = 255,
    ) -> None:
        """
        Draw a sprite to a layer.

        Args:
            layer_name: Target layer name
            sprite: Sprite surface to draw
            position: World position (x, y)
            rotation: Rotation angle in degrees
            scale: Scale factor
            alpha: Alpha value (0-255)
        """
        layer = self._layers.get(layer_name)
        if not layer or not layer.visible:
            return

        # Apply transformations
        transformed_sprite = sprite

        if scale != 1.0:
            new_size = (
                int(sprite.get_width() * scale),
                int(sprite.get_height() * scale),
            )
            transformed_sprite = pygame.transform.scale(sprite, new_size)

        if rotation != 0.0:
            transformed_sprite = pygame.transform.rotate(transformed_sprite, rotation)

        if alpha != 255:
            transformed_sprite = transformed_sprite.copy()
            transformed_sprite.set_alpha(alpha)

        # Apply camera transform to position
        screen_pos = position
        if self._camera:
            screen_pos = self._camera.world_to_screen(position)

        # Draw to layer
        layer.surface.blit(transformed_sprite, screen_pos)
        self._draw_calls += 1

    def draw_rect(
        self,
        layer_name: str,
        rect: pygame.Rect,
        color: Tuple[int, int, int, int],
        width: int = 0,
    ) -> None:
        """
        Draw a rectangle to a layer.

        Args:
            layer_name: Target layer name
            rect: Rectangle to draw
            color: RGBA color
            width: Line width (0 for filled)
        """
        layer = self._layers.get(layer_name)
        if not layer or not layer.visible:
            return

        # Apply camera transform
        if self._camera:
            offset = self._camera.get_offset()
            screen_rect = rect.move(offset)
        else:
            screen_rect = rect

        pygame.draw.rect(layer.surface, color, screen_rect, width)
        self._draw_calls += 1

    def draw_text(
        self,
        layer_name: str,
        text: str,
        font: pygame.font.Font,
        position: Tuple[int, int],
        color: Tuple[int, int, int],
        center: bool = False,
    ) -> None:
        """
        Draw text to a layer.

        Args:
            layer_name: Target layer name
            text: Text to render
            font: Pygame font
            position: Screen position
            color: RGB color
            center: Center text at position
        """
        layer = self._layers.get(layer_name)
        if not layer or not layer.visible:
            return

        text_surface = font.render(text, True, color)

        if center:
            text_rect = text_surface.get_rect(center=position)
            position = text_rect.topleft

        layer.surface.blit(text_surface, position)
        self._draw_calls += 1

    def resize(self, new_resolution: Tuple[int, int]) -> None:
        """
        Resize renderer and all layers.

        Args:
            new_resolution: New resolution (width, height)
        """
        self.resolution = new_resolution
        self.width, self.height = new_resolution

        # Resize back buffer
        self.back_buffer = pygame.Surface(new_resolution)

        # Resize all layers
        for layer in self._layers.values():
            layer.resize(new_resolution)

        logger.info(f"Renderer resized to {new_resolution}")

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get rendering statistics.

        Returns:
            Dictionary with rendering metrics
        """
        return {
            "frame_count": self._frame_count,
            "draw_calls": self._draw_calls,
            "layer_count": len(self._layers),
            "visible_layers": sum(1 for l in self._layers.values() if l.visible),
            "resolution": self.resolution,
            "vsync_enabled": self.enable_vsync,
        }

    def clear(self) -> None:
        """Clear all rendering data."""
        for layer in self._layers.values():
            layer.clear()
        self.back_buffer.fill(self._clear_color)
