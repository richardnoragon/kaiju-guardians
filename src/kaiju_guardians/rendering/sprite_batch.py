"""
Sprite Batch Renderer
Optimized batch rendering for sprites with automatic batching and instancing.

Performance Targets:
- > 1000 sprites per frame at 60 FPS
- Batch setup overhead < 1ms
- Draw call reduction > 80%
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

logger = logging.getLogger(__name__)


@dataclass
class SpriteInstance:
    """Data for a single sprite instance."""

    texture: pygame.Surface
    position: Tuple[float, float]
    rotation: float = 0.0
    scale: Tuple[float, float] = (1.0, 1.0)
    alpha: int = 255
    tint: Tuple[int, int, int] = (255, 255, 255)


class SpriteBatch:
    """
    Batch sprite renderer for performance optimization.

    Automatically batches sprites with the same texture to reduce draw calls.
    Supports transformations, alpha blending, and tinting.

    Example:
        ```python
        batch = SpriteBatch(layer_surface, camera)

        # Begin batch
        batch.begin()

        # Add sprites
        for enemy in enemies:
            batch.draw(
                enemy_texture,
                enemy.position,
                rotation=enemy.rotation,
                scale=(1.0, 1.0)
            )

        # End batch (flushes all draws)
        batch.end()
        ```
    """

    def __init__(
        self,
        target_surface: pygame.Surface,
        camera: Optional[object] = None,
        enable_culling: bool = True,
    ) -> None:
        """
        Initialize sprite batch.

        Args:
            target_surface: Surface to render to
            camera: Camera for culling and transforms (optional)
            enable_culling: Enable frustum culling
        """
        self.target_surface = target_surface
        self.camera = camera
        self.enable_culling = enable_culling

        # Batch state
        self._batching: bool = False
        self._sprite_queue: List[SpriteInstance] = []
        self._batches: Dict[int, List[SpriteInstance]] = {}

        # Statistics
        self._draw_calls: int = 0
        self._sprites_drawn: int = 0
        self._sprites_culled: int = 0

        logger.info(f"SpriteBatch initialized: culling={enable_culling}")

    def begin(self) -> None:
        """Begin batching sprites."""
        if self._batching:
            logger.warning("SpriteBatch.begin() called while already batching")
            return

        self._batching = True
        self._sprite_queue.clear()
        self._batches.clear()
        self._draw_calls = 0
        self._sprites_drawn = 0
        self._sprites_culled = 0

    def end(self) -> None:
        """End batching and flush all sprites."""
        if not self._batching:
            logger.warning("SpriteBatch.end() called without begin()")
            return

        self._flush()
        self._batching = False

    def draw(
        self,
        texture: pygame.Surface,
        position: Tuple[float, float],
        rotation: float = 0.0,
        scale: Tuple[float, float] = (1.0, 1.0),
        alpha: int = 255,
        tint: Tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        """
        Add a sprite to the batch.

        Args:
            texture: Sprite texture surface
            position: World position (x, y)
            rotation: Rotation angle in degrees
            scale: Scale factor (sx, sy)
            alpha: Alpha value (0-255)
            tint: Color tint (RGB)
        """
        if not self._batching:
            logger.warning("draw() called outside begin()/end() block")
            return

        # Create sprite instance
        sprite = SpriteInstance(
            texture=texture,
            position=position,
            rotation=rotation,
            scale=scale,
            alpha=alpha,
            tint=tint,
        )

        # Add to appropriate batch (group by texture)
        texture_id = id(texture)
        if texture_id not in self._batches:
            self._batches[texture_id] = []
        self._batches[texture_id].append(sprite)

    def _flush(self) -> None:
        """Flush all batched sprites to target surface."""
        for texture_id, sprites in self._batches.items():
            self._draw_batch(sprites)

        logger.debug(
            f"SpriteBatch flushed: {self._sprites_drawn} sprites, "
            f"{self._draw_calls} draw calls, {self._sprites_culled} culled"
        )

    def _draw_batch(self, sprites: List[SpriteInstance]) -> None:
        """
        Draw a batch of sprites with the same texture.

        Args:
            sprites: List of sprite instances
        """
        for sprite in sprites:
            # Perform culling if enabled
            if self.enable_culling and self.camera:
                if not self._is_visible(sprite):
                    self._sprites_culled += 1
                    continue

            # Transform and draw sprite
            self._draw_sprite(sprite)
            self._sprites_drawn += 1

        self._draw_calls += 1

    def _is_visible(self, sprite: SpriteInstance) -> bool:
        """
        Check if sprite is visible in camera frustum.

        Args:
            sprite: Sprite instance to check

        Returns:
            True if sprite is visible
        """
        if not self.camera:
            return True

        # Get sprite bounds
        width = sprite.texture.get_width() * sprite.scale[0]
        height = sprite.texture.get_height() * sprite.scale[1]

        sprite_rect = pygame.Rect(
            int(sprite.position[0] - width / 2),
            int(sprite.position[1] - height / 2),
            int(width),
            int(height),
        )

        # Check against camera visible rect
        return self.camera.is_visible(sprite_rect)

    def _draw_sprite(self, sprite: SpriteInstance) -> None:
        """
        Draw a single sprite with transformations.

        Args:
            sprite: Sprite instance to draw
        """
        # Start with original texture
        transformed = sprite.texture

        # Apply scale
        if sprite.scale != (1.0, 1.0):
            new_size = (
                int(transformed.get_width() * sprite.scale[0]),
                int(transformed.get_height() * sprite.scale[1]),
            )
            if new_size[0] > 0 and new_size[1] > 0:
                transformed = pygame.transform.scale(transformed, new_size)

        # Apply rotation
        if abs(sprite.rotation) > 0.01:
            transformed = pygame.transform.rotate(transformed, sprite.rotation)

        # Apply alpha and tint
        if sprite.alpha != 255 or sprite.tint != (255, 255, 255):
            transformed = transformed.copy()

            if sprite.alpha != 255:
                transformed.set_alpha(sprite.alpha)

            if sprite.tint != (255, 255, 255):
                # Apply color tint
                tint_surface = pygame.Surface(transformed.get_size(), pygame.SRCALPHA)
                tint_surface.fill((*sprite.tint, 255))
                transformed.blit(tint_surface, (0, 0), special_flags=pygame.BLEND_MULT)

        # Calculate screen position
        screen_pos = sprite.position
        if self.camera:
            screen_pos = self.camera.world_to_screen(sprite.position)

        # Center the sprite at position
        x = screen_pos[0] - transformed.get_width() // 2
        y = screen_pos[1] - transformed.get_height() // 2

        # Draw to target surface
        self.target_surface.blit(transformed, (x, y))

    def get_statistics(self) -> Dict[str, int]:
        """
        Get batch rendering statistics.

        Returns:
            Dictionary with rendering metrics
        """
        return {
            "draw_calls": self._draw_calls,
            "sprites_drawn": self._sprites_drawn,
            "sprites_culled": self._sprites_culled,
            "batches": len(self._batches),
        }

    def clear(self) -> None:
        """Clear all batched sprites without drawing."""
        self._sprite_queue.clear()
        self._batches.clear()
        self._batching = False
