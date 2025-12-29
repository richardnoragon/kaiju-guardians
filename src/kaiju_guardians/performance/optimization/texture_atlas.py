"""
Texture Atlas System

Efficient texture atlas management for combining small textures into larger
atlases, reducing draw calls and improving rendering performance.

Performance Features:
- Automatic atlas packing with bin-packing algorithm
- Dynamic atlas generation at runtime
- Texture region lookup with O(1) access
- Atlas resizing and reorganization
- Multiple atlas support for different texture types

Performance Targets:
- Draw call reduction: > 80%
- Atlas utilization: > 85% efficiency
- Lookup time: O(1)

Author: Kaiju Guardians Performance Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple

import pygame

logger = logging.getLogger(__name__)


class AtlasPackingStrategy(Enum):
    """Strategies for packing textures into atlases."""

    SHELF = auto()  # Simple shelf-based packing (fast)
    GUILLOTINE = auto()  # Guillotine bin packing (balanced)
    MAX_RECTS = auto()  # MaxRects algorithm (best utilization)
    SKYLINE = auto()  # Skyline algorithm (good for UI icons)


@dataclass
class AtlasRegion:
    """
    Represents a region within a texture atlas.

    Attributes:
        name: Unique identifier for this region
        x: X position in atlas
        y: Y position in atlas
        width: Region width
        height: Region height
        rotated: Whether the texture was rotated 90° for better fit
        atlas_id: ID of the atlas containing this region
        padding: Padding added around the texture
        original_width: Original texture width before any scaling
        original_height: Original texture height before any scaling
    """

    name: str
    x: int
    y: int
    width: int
    height: int
    rotated: bool = False
    atlas_id: str = "default"
    padding: int = 1
    original_width: int = 0
    original_height: int = 0

    def __post_init__(self) -> None:
        if self.original_width == 0:
            self.original_width = self.width
        if self.original_height == 0:
            self.original_height = self.height

    @property
    def rect(self) -> pygame.Rect:
        """Get the region as a pygame Rect."""
        return pygame.Rect(self.x, self.y, self.width, self.height)

    @property
    def inner_rect(self) -> pygame.Rect:
        """Get the region without padding."""
        return pygame.Rect(
            self.x + self.padding,
            self.y + self.padding,
            self.width - self.padding * 2,
            self.height - self.padding * 2,
        )

    def get_uv_coords(
        self, atlas_width: int, atlas_height: int
    ) -> Tuple[float, float, float, float]:
        """
        Get UV coordinates for this region.

        Args:
            atlas_width: Total atlas width
            atlas_height: Total atlas height

        Returns:
            Tuple of (u1, v1, u2, v2) normalized coordinates
        """
        u1 = self.x / atlas_width
        v1 = self.y / atlas_height
        u2 = (self.x + self.width) / atlas_width
        v2 = (self.y + self.height) / atlas_height
        return (u1, v1, u2, v2)


@dataclass
class ShelfNode:
    """Node for shelf-based packing."""

    x: int
    y: int
    width: int
    height: int
    used: bool = False


@dataclass
class TextureAtlasStats:
    """Statistics for texture atlas utilization."""

    total_area: int = 0
    used_area: int = 0
    texture_count: int = 0
    wasted_area: int = 0
    resize_count: int = 0

    @property
    def utilization(self) -> float:
        """Get atlas utilization percentage."""
        if self.total_area == 0:
            return 0.0
        return self.used_area / self.total_area

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_area": self.total_area,
            "used_area": self.used_area,
            "texture_count": self.texture_count,
            "wasted_area": self.wasted_area,
            "utilization": round(self.utilization, 4),
            "resize_count": self.resize_count,
        }


class TextureAtlas:
    """
    Manages a single texture atlas surface.

    Combines multiple small textures into a single large texture,
    reducing draw calls and improving rendering performance.

    Example:
        ```python
        atlas = TextureAtlas("ui_icons", (1024, 1024))

        # Add textures
        atlas.add_texture("play_button", play_button_surface)
        atlas.add_texture("pause_button", pause_button_surface)

        # Get region for rendering
        region = atlas.get_region("play_button")
        screen.blit(atlas.surface, (x, y), region.rect)
        ```
    """

    # Default padding between textures
    DEFAULT_PADDING = 1

    # Maximum atlas size
    MAX_SIZE = 4096

    def __init__(
        self,
        atlas_id: str,
        size: Tuple[int, int],
        padding: int = DEFAULT_PADDING,
        strategy: AtlasPackingStrategy = AtlasPackingStrategy.SHELF,
        allow_resize: bool = True,
    ) -> None:
        """
        Initialize a texture atlas.

        Args:
            atlas_id: Unique identifier for this atlas
            size: Initial size (width, height)
            padding: Padding between textures
            strategy: Packing strategy to use
            allow_resize: Allow atlas to grow if needed
        """
        self.atlas_id = atlas_id
        self.width, self.height = size
        self.padding = padding
        self.strategy = strategy
        self.allow_resize = allow_resize

        # Create the atlas surface with alpha
        self.surface = pygame.Surface(size, pygame.SRCALPHA)
        self.surface.fill((0, 0, 0, 0))

        # Region tracking
        self._regions: Dict[str, AtlasRegion] = {}

        # Shelf packing state
        self._shelves: List[ShelfNode] = []
        self._current_y = 0
        self._current_x = 0
        self._current_shelf_height = 0

        # Statistics
        self._stats = TextureAtlasStats()
        self._stats.total_area = self.width * self.height

        logger.info(
            f"TextureAtlas '{atlas_id}' created: size={size}, "
            f"strategy={strategy.name}, padding={padding}"
        )

    def add_texture(
        self,
        name: str,
        texture: pygame.Surface,
        allow_rotation: bool = False,
    ) -> Optional[AtlasRegion]:
        """
        Add a texture to the atlas.

        Args:
            name: Unique name for the texture
            texture: Pygame surface to add
            allow_rotation: Allow 90° rotation for better fit

        Returns:
            AtlasRegion if successful, None if atlas is full
        """
        if name in self._regions:
            logger.warning(
                f"Texture '{name}' already exists in atlas '{self.atlas_id}'"
            )
            return self._regions[name]

        tex_width = texture.get_width() + self.padding * 2
        tex_height = texture.get_height() + self.padding * 2

        # Find a position for the texture
        position = self._find_position(tex_width, tex_height, allow_rotation)

        if position is None:
            if self.allow_resize:
                if self._resize_atlas():
                    return self.add_texture(name, texture, allow_rotation)
            logger.warning(f"No space in atlas '{self.atlas_id}' for texture '{name}'")
            return None

        x, y, rotated = position

        # Handle rotation
        if rotated:
            texture = pygame.transform.rotate(texture, 90)
            tex_width, tex_height = tex_height, tex_width

        # Blit texture to atlas (with padding offset)
        self.surface.blit(texture, (x + self.padding, y + self.padding))

        # Create region record
        region = AtlasRegion(
            name=name,
            x=x,
            y=y,
            width=tex_width,
            height=tex_height,
            rotated=rotated,
            atlas_id=self.atlas_id,
            padding=self.padding,
            original_width=texture.get_width(),
            original_height=texture.get_height(),
        )

        self._regions[name] = region

        # Update statistics
        self._stats.texture_count += 1
        self._stats.used_area += texture.get_width() * texture.get_height()

        logger.debug(f"Added texture '{name}' to atlas '{self.atlas_id}' at ({x}, {y})")
        return region

    def _find_position(
        self,
        width: int,
        height: int,
        allow_rotation: bool,
    ) -> Optional[Tuple[int, int, bool]]:
        """
        Find a position for a texture using the current packing strategy.

        Returns:
            Tuple of (x, y, rotated) or None if no space
        """
        if self.strategy == AtlasPackingStrategy.SHELF:
            return self._find_shelf_position(width, height, allow_rotation)
        else:
            # Fall back to shelf for now
            return self._find_shelf_position(width, height, allow_rotation)

    def _find_shelf_position(
        self,
        width: int,
        height: int,
        allow_rotation: bool,
    ) -> Optional[Tuple[int, int, bool]]:
        """
        Find position using shelf packing algorithm.

        Simple but fast algorithm that places textures in horizontal "shelves".
        """
        # Try to fit on current shelf
        if self._current_x + width <= self.width:
            if self._current_y + height <= self.height:
                x = self._current_x
                y = self._current_y
                self._current_x += width
                self._current_shelf_height = max(self._current_shelf_height, height)
                return (x, y, False)

        # Start a new shelf
        new_y = self._current_y + self._current_shelf_height
        if new_y + height <= self.height:
            if width <= self.width:
                self._current_y = new_y
                self._current_x = width
                self._current_shelf_height = height
                return (0, new_y, False)

        # Try rotation if allowed
        if allow_rotation:
            rotated_result = self._find_shelf_position(height, width, False)
            if rotated_result:
                return (rotated_result[0], rotated_result[1], True)

        return None

    def _resize_atlas(self) -> bool:
        """
        Resize the atlas to accommodate more textures.

        Returns:
            True if resize was successful
        """
        new_width = min(self.width * 2, self.MAX_SIZE)
        new_height = min(self.height * 2, self.MAX_SIZE)

        if new_width == self.width and new_height == self.height:
            logger.warning(f"Atlas '{self.atlas_id}' at maximum size, cannot resize")
            return False

        # Create new surface
        old_surface = self.surface
        self.surface = pygame.Surface((new_width, new_height), pygame.SRCALPHA)
        self.surface.fill((0, 0, 0, 0))
        self.surface.blit(old_surface, (0, 0))

        self.width = new_width
        self.height = new_height
        self._stats.total_area = new_width * new_height
        self._stats.resize_count += 1

        logger.info(f"Atlas '{self.atlas_id}' resized to {new_width}x{new_height}")
        return True

    def get_region(self, name: str) -> Optional[AtlasRegion]:
        """
        Get a texture region by name.

        Args:
            name: Name of the texture

        Returns:
            AtlasRegion or None if not found
        """
        return self._regions.get(name)

    def has_texture(self, name: str) -> bool:
        """Check if a texture exists in this atlas."""
        return name in self._regions

    def remove_texture(self, name: str) -> bool:
        """
        Remove a texture from the atlas.

        Note: This marks the region as available but doesn't compact the atlas.

        Args:
            name: Name of texture to remove

        Returns:
            True if texture was removed
        """
        if name in self._regions:
            region = self._regions[name]
            # Clear the region in the atlas
            self.surface.fill((0, 0, 0, 0), region.rect)
            del self._regions[name]
            self._stats.texture_count -= 1
            self._stats.wasted_area += region.width * region.height
            logger.debug(f"Removed texture '{name}' from atlas '{self.atlas_id}'")
            return True
        return False

    def blit_region(
        self,
        target: pygame.Surface,
        name: str,
        dest: Tuple[int, int],
    ) -> bool:
        """
        Blit a texture region to a target surface.

        Args:
            target: Target surface to blit to
            name: Name of the texture region
            dest: Destination position (x, y)

        Returns:
            True if blit was successful
        """
        region = self._regions.get(name)
        if region is None:
            return False

        # Blit using inner rect (without padding)
        target.blit(self.surface, dest, region.inner_rect)
        return True

    def get_subsurface(self, name: str) -> Optional[pygame.Surface]:
        """
        Get a subsurface for a texture region.

        Args:
            name: Name of the texture

        Returns:
            Pygame subsurface or None
        """
        region = self._regions.get(name)
        if region is None:
            return None

        try:
            return self.surface.subsurface(region.inner_rect)
        except ValueError:
            logger.error(f"Failed to get subsurface for '{name}'")
            return None

    def get_statistics(self) -> Dict[str, Any]:
        """Get atlas statistics."""
        stats = self._stats.to_dict()
        stats["atlas_id"] = self.atlas_id
        stats["size"] = (self.width, self.height)
        stats["region_count"] = len(self._regions)
        return stats

    def clear(self) -> None:
        """Clear all textures from the atlas."""
        self.surface.fill((0, 0, 0, 0))
        self._regions.clear()
        self._current_x = 0
        self._current_y = 0
        self._current_shelf_height = 0
        self._stats = TextureAtlasStats()
        self._stats.total_area = self.width * self.height


class AtlasManager:
    """
    Manages multiple texture atlases.

    Provides a unified interface for working with multiple atlases,
    automatically creating new atlases when needed and optimizing
    texture placement across atlases.

    Example:
        ```python
        manager = AtlasManager()

        # Add textures (automatically placed in appropriate atlas)
        manager.add_texture("icons", "play", play_surface)
        manager.add_texture("icons", "pause", pause_surface)
        manager.add_texture("backgrounds", "menu_bg", bg_surface)

        # Render using atlas
        manager.blit_texture("icons", "play", screen, (100, 100))
        ```
    """

    # Default atlas size
    DEFAULT_ATLAS_SIZE = (1024, 1024)

    # Maximum atlases per category
    MAX_ATLASES_PER_CATEGORY = 4

    def __init__(
        self,
        default_size: Tuple[int, int] = DEFAULT_ATLAS_SIZE,
        default_padding: int = TextureAtlas.DEFAULT_PADDING,
        default_strategy: AtlasPackingStrategy = AtlasPackingStrategy.SHELF,
    ) -> None:
        """
        Initialize the atlas manager.

        Args:
            default_size: Default size for new atlases
            default_padding: Default padding between textures
            default_strategy: Default packing strategy
        """
        self.default_size = default_size
        self.default_padding = default_padding
        self.default_strategy = default_strategy

        # Atlases organized by category
        self._atlases: Dict[str, List[TextureAtlas]] = {}

        # Quick lookup: texture_name -> (category, atlas_index)
        self._texture_lookup: Dict[str, Tuple[str, int]] = {}

        logger.info(f"AtlasManager initialized: default_size={default_size}")

    def create_atlas(
        self,
        category: str,
        size: Optional[Tuple[int, int]] = None,
        padding: Optional[int] = None,
        strategy: Optional[AtlasPackingStrategy] = None,
    ) -> TextureAtlas:
        """
        Create a new atlas in a category.

        Args:
            category: Category name for the atlas
            size: Atlas size (uses default if None)
            padding: Texture padding (uses default if None)
            strategy: Packing strategy (uses default if None)

        Returns:
            Created TextureAtlas
        """
        if category not in self._atlases:
            self._atlases[category] = []

        atlas_count = len(self._atlases[category])
        atlas_id = f"{category}_{atlas_count}"

        atlas = TextureAtlas(
            atlas_id=atlas_id,
            size=size or self.default_size,
            padding=padding if padding is not None else self.default_padding,
            strategy=strategy or self.default_strategy,
        )

        self._atlases[category].append(atlas)
        logger.info(f"Created atlas '{atlas_id}' in category '{category}'")

        return atlas

    def add_texture(
        self,
        category: str,
        name: str,
        texture: pygame.Surface,
        allow_rotation: bool = False,
    ) -> Optional[AtlasRegion]:
        """
        Add a texture to a category's atlas.

        Creates a new atlas if needed.

        Args:
            category: Category for the texture
            name: Unique name for the texture
            texture: Pygame surface to add
            allow_rotation: Allow 90° rotation

        Returns:
            AtlasRegion or None if failed
        """
        # Check if texture already exists
        if name in self._texture_lookup:
            cat, idx = self._texture_lookup[name]
            return self._atlases[cat][idx].get_region(name)

        # Ensure category has at least one atlas
        if category not in self._atlases or not self._atlases[category]:
            self.create_atlas(category)

        # Try to add to existing atlases
        for idx, atlas in enumerate(self._atlases[category]):
            region = atlas.add_texture(name, texture, allow_rotation)
            if region:
                self._texture_lookup[name] = (category, idx)
                return region

        # Create new atlas and try again
        if len(self._atlases[category]) < self.MAX_ATLASES_PER_CATEGORY:
            new_atlas = self.create_atlas(category)
            region = new_atlas.add_texture(name, texture, allow_rotation)
            if region:
                self._texture_lookup[name] = (
                    category,
                    len(self._atlases[category]) - 1,
                )
                return region

        logger.error(f"Failed to add texture '{name}' to category '{category}'")
        return None

    def get_region(self, name: str) -> Optional[AtlasRegion]:
        """Get a texture region by name."""
        if name not in self._texture_lookup:
            return None
        category, idx = self._texture_lookup[name]
        return self._atlases[category][idx].get_region(name)

    def get_atlas(self, name: str) -> Optional[TextureAtlas]:
        """Get the atlas containing a texture."""
        if name not in self._texture_lookup:
            return None
        category, idx = self._texture_lookup[name]
        return self._atlases[category][idx]

    def blit_texture(
        self,
        name: str,
        target: pygame.Surface,
        dest: Tuple[int, int],
    ) -> bool:
        """
        Blit a texture from its atlas to a target surface.

        Args:
            name: Texture name
            target: Target surface
            dest: Destination position

        Returns:
            True if successful
        """
        if name not in self._texture_lookup:
            return False

        category, idx = self._texture_lookup[name]
        atlas = self._atlases[category][idx]
        return atlas.blit_region(target, name, dest)

    def get_atlases_by_category(self, category: str) -> List[TextureAtlas]:
        """Get all atlases in a category."""
        return self._atlases.get(category, [])

    def get_all_atlases(self) -> Dict[str, List[TextureAtlas]]:
        """Get all atlases organized by category."""
        return self._atlases

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics for all atlases."""
        stats: Dict[str, Any] = {
            "total_atlases": sum(len(atlases) for atlases in self._atlases.values()),
            "total_textures": len(self._texture_lookup),
            "categories": {},
        }

        for category, atlases in self._atlases.items():
            category_stats = {
                "atlas_count": len(atlases),
                "atlases": [atlas.get_statistics() for atlas in atlases],
            }
            stats["categories"][category] = category_stats

        return stats

    def clear_category(self, category: str) -> None:
        """Clear all atlases in a category."""
        if category in self._atlases:
            for atlas in self._atlases[category]:
                atlas.clear()
            self._atlases[category] = []
            # Remove lookup entries for this category
            self._texture_lookup = {
                name: loc
                for name, loc in self._texture_lookup.items()
                if loc[0] != category
            }

    def clear_all(self) -> None:
        """Clear all atlases."""
        for category in list(self._atlases.keys()):
            self.clear_category(category)
        self._atlases.clear()
        self._texture_lookup.clear()
