"""
Render Layer
Layer management for organized rendering with priority ordering.
"""

import logging
from enum import Enum
from typing import Tuple

import pygame

logger = logging.getLogger(__name__)


class RenderLayerType(Enum):
    """Render layer types with default ordering."""

    BACKGROUND = 0
    ENVIRONMENT = 10
    CHARACTERS = 20
    EFFECTS = 30
    UI = 40
    DEBUG = 50


class RenderLayer:
    """
    Rendering layer for organizing draw calls.

    Layers are rendered in order of their priority (lower first).
    Each layer maintains its own surface for efficient compositing.
    """

    def __init__(
        self,
        name: str,
        priority: int,
        size: Tuple[int, int],
        alpha_enabled: bool = True,
    ) -> None:
        """
        Initialize render layer.

        Args:
            name: Layer name
            priority: Render priority (lower renders first)
            size: Layer surface size (width, height)
            alpha_enabled: Enable alpha blending for this layer
        """
        self.name = name
        self.priority = priority
        self.alpha_enabled = alpha_enabled
        self.visible = True

        # Create layer surface
        if alpha_enabled:
            self.surface = pygame.Surface(size, pygame.SRCALPHA)
        else:
            self.surface = pygame.Surface(size)

        self.size = size

        logger.debug(
            f"Created render layer: {name} "
            f"(priority={priority}, alpha={alpha_enabled})"
        )

    def clear(self, color: Tuple[int, int, int, int] = (0, 0, 0, 0)) -> None:
        """
        Clear the layer surface.

        Args:
            color: Clear color (RGBA)
        """
        if self.alpha_enabled:
            self.surface.fill(color)
        else:
            self.surface.fill(color[:3])

    def resize(self, new_size: Tuple[int, int]) -> None:
        """
        Resize layer surface.

        Args:
            new_size: New size (width, height)
        """
        old_surface = self.surface

        if self.alpha_enabled:
            self.surface = pygame.Surface(new_size, pygame.SRCALPHA)
        else:
            self.surface = pygame.Surface(new_size)

        # Copy old content (scaled)
        pygame.transform.scale(old_surface, new_size, self.surface)
        self.size = new_size

        logger.debug(f"Resized layer {self.name} to {new_size}")
