"""
Dirty Rectangle Renderer

Optimized UI rendering system that tracks changed regions and only redraws
areas that have been modified, significantly reducing rendering overhead.

Performance Features:
- Dirty region tracking with region merging
- Layer-based invalidation
- Lazy redraw optimization
- Frame skip for static content
- Automatic region coalescing

Performance Targets:
- 60+ FPS with full UI displayed
- UI rendering < 2ms per frame (at 1080p)
- 80%+ reduction in unnecessary pixel operations

Author: Kaiju Guardians Performance Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

import pygame

logger = logging.getLogger(__name__)


class InvalidationType(Enum):
    """Types of region invalidation."""

    FULL = auto()  # Full region needs complete redraw
    PARTIAL = auto()  # Only part of region changed
    CONTENT = auto()  # Content changed (text, image)
    TRANSFORM = auto()  # Position/size/rotation changed
    VISIBILITY = auto()  # Visibility toggled


@dataclass
class DirtyRegion:
    """
    Represents a region of the screen that needs redrawing.

    Attributes:
        rect: The rectangular area that is dirty
        layer_id: Identifier for the rendering layer
        component_id: Identifier for the UI component
        invalidation_type: Type of change that caused dirtiness
        priority: Rendering priority (lower = higher priority)
        timestamp: When the region was marked dirty
    """

    rect: pygame.Rect
    layer_id: str = "default"
    component_id: str = ""
    invalidation_type: InvalidationType = InvalidationType.FULL
    priority: int = 0
    timestamp: float = field(default_factory=time.time)

    def overlaps(self, other: "DirtyRegion") -> bool:
        """Check if this region overlaps with another."""
        return self.rect.colliderect(other.rect)

    def contains(self, other: "DirtyRegion") -> bool:
        """Check if this region fully contains another."""
        return self.rect.contains(other.rect)

    def merge_with(self, other: "DirtyRegion") -> "DirtyRegion":
        """Create a new region that encompasses both regions."""
        merged_rect = self.rect.union(other.rect)
        return DirtyRegion(
            rect=merged_rect,
            layer_id=self.layer_id,
            component_id=f"{self.component_id}+{other.component_id}",
            invalidation_type=InvalidationType.FULL,
            priority=min(self.priority, other.priority),
            timestamp=max(self.timestamp, other.timestamp),
        )

    def area(self) -> int:
        """Calculate the area of this region."""
        return self.rect.width * self.rect.height

    def __hash__(self) -> int:
        return hash(
            (self.rect.x, self.rect.y, self.rect.width, self.rect.height, self.layer_id)
        )


@dataclass
class RenderStatistics:
    """Statistics for render performance tracking."""

    frame_count: int = 0
    total_render_time_ms: float = 0.0
    dirty_regions_processed: int = 0
    pixels_rendered: int = 0
    pixels_skipped: int = 0
    full_redraws: int = 0
    partial_redraws: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    region_merges: int = 0

    @property
    def average_render_time_ms(self) -> float:
        """Get average render time per frame."""
        if self.frame_count == 0:
            return 0.0
        return self.total_render_time_ms / self.frame_count

    @property
    def skip_ratio(self) -> float:
        """Get ratio of skipped to total pixels."""
        total = self.pixels_rendered + self.pixels_skipped
        if total == 0:
            return 0.0
        return self.pixels_skipped / total

    def reset(self) -> None:
        """Reset all statistics."""
        self.frame_count = 0
        self.total_render_time_ms = 0.0
        self.dirty_regions_processed = 0
        self.pixels_rendered = 0
        self.pixels_skipped = 0
        self.full_redraws = 0
        self.partial_redraws = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.region_merges = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert statistics to dictionary."""
        return {
            "frame_count": self.frame_count,
            "average_render_time_ms": round(self.average_render_time_ms, 4),
            "total_render_time_ms": round(self.total_render_time_ms, 4),
            "dirty_regions_processed": self.dirty_regions_processed,
            "pixels_rendered": self.pixels_rendered,
            "pixels_skipped": self.pixels_skipped,
            "skip_ratio": round(self.skip_ratio, 4),
            "full_redraws": self.full_redraws,
            "partial_redraws": self.partial_redraws,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "region_merges": self.region_merges,
        }


class DirtyRectRenderer:
    """
    Optimized renderer using dirty rectangle tracking.

    Only redraws regions of the screen that have changed, dramatically
    reducing GPU/CPU overhead for UI rendering.

    Features:
    - Dirty region tracking and merging
    - Layer-based rendering with caching
    - Automatic region coalescing
    - Per-component invalidation
    - Frame statistics tracking

    Example:
        ```python
        renderer = DirtyRectRenderer(screen, (1920, 1080))

        # Mark a component as dirty
        renderer.invalidate_region(
            rect=button.rect,
            component_id="start_button",
            layer_id="ui"
        )

        # Render only changed regions
        def on_render_region(surface, region):
            button.render(surface, region.rect)

        renderer.render_frame(on_render_region)
        ```
    """

    # Minimum region size to avoid overhead of tracking tiny regions
    MIN_REGION_SIZE = 16

    # Maximum regions before forcing coalesce
    MAX_DIRTY_REGIONS = 32

    # Threshold for merging overlapping regions (0.5 = 50% overlap)
    MERGE_OVERLAP_THRESHOLD = 0.3

    # Threshold for forcing full redraw (0.7 = 70% of screen dirty)
    FULL_REDRAW_THRESHOLD = 0.7

    def __init__(
        self,
        screen: pygame.Surface,
        resolution: Tuple[int, int],
        enable_caching: bool = True,
        enable_statistics: bool = True,
        merge_regions: bool = True,
    ) -> None:
        """
        Initialize the dirty rectangle renderer.

        Args:
            screen: Target pygame surface for rendering
            resolution: Screen resolution (width, height)
            enable_caching: Enable layer caching for static content
            enable_statistics: Enable performance statistics tracking
            merge_regions: Enable automatic region merging
        """
        self.screen = screen
        self.resolution = resolution
        self.width, self.height = resolution
        self.total_pixels = self.width * self.height

        self.enable_caching = enable_caching
        self.enable_statistics = enable_statistics
        self.merge_regions = merge_regions

        # Dirty region tracking
        self._dirty_regions: List[DirtyRegion] = []
        self._full_redraw_needed: bool = True  # Start with full redraw

        # Layer cache for static content
        self._layer_cache: Dict[str, pygame.Surface] = {}
        self._layer_dirty: Dict[str, bool] = {}

        # Component tracking
        self._component_regions: Dict[str, pygame.Rect] = {}

        # Background buffer for clean pixels
        self._background_buffer: Optional[pygame.Surface] = None
        self._background_color: Tuple[int, int, int] = (0, 0, 0)

        # Statistics
        self._stats = RenderStatistics()

        # Render callbacks per layer
        self._layer_renderers: Dict[
            str, Callable[[pygame.Surface, pygame.Rect], None]
        ] = {}

        logger.info(
            f"DirtyRectRenderer initialized: resolution={resolution}, "
            f"caching={enable_caching}, statistics={enable_statistics}"
        )

    def set_background_color(self, color: Tuple[int, int, int]) -> None:
        """Set the background clear color."""
        self._background_color = color
        if self._background_buffer:
            self._background_buffer.fill(color)

    def register_layer(
        self,
        layer_id: str,
        renderer: Callable[[pygame.Surface, pygame.Rect], None],
        priority: int = 0,
    ) -> None:
        """
        Register a layer with its render callback.

        Args:
            layer_id: Unique identifier for the layer
            renderer: Callback to render the layer (surface, clip_rect) -> None
            priority: Render priority (lower = rendered first)
        """
        self._layer_renderers[layer_id] = renderer
        if self.enable_caching:
            self._layer_cache[layer_id] = pygame.Surface(
                self.resolution, pygame.SRCALPHA
            )
            self._layer_dirty[layer_id] = True
        logger.debug(f"Registered layer: {layer_id} with priority {priority}")

    def unregister_layer(self, layer_id: str) -> None:
        """Remove a layer from rendering."""
        self._layer_renderers.pop(layer_id, None)
        self._layer_cache.pop(layer_id, None)
        self._layer_dirty.pop(layer_id, None)

    def invalidate_region(
        self,
        rect: pygame.Rect,
        component_id: str = "",
        layer_id: str = "default",
        invalidation_type: InvalidationType = InvalidationType.FULL,
        priority: int = 0,
    ) -> None:
        """
        Mark a region as dirty (needs redraw).

        Args:
            rect: Rectangle area to invalidate
            component_id: Identifier for the component
            layer_id: Layer containing the component
            invalidation_type: Type of invalidation
            priority: Render priority
        """
        # Clamp rect to screen bounds
        clamped = rect.clip(pygame.Rect(0, 0, self.width, self.height))

        if (
            clamped.width < self.MIN_REGION_SIZE
            or clamped.height < self.MIN_REGION_SIZE
        ):
            # Too small, expand to minimum
            clamped.width = max(clamped.width, self.MIN_REGION_SIZE)
            clamped.height = max(clamped.height, self.MIN_REGION_SIZE)

        if clamped.width <= 0 or clamped.height <= 0:
            return  # Invalid region

        region = DirtyRegion(
            rect=clamped,
            layer_id=layer_id,
            component_id=component_id,
            invalidation_type=invalidation_type,
            priority=priority,
        )

        self._dirty_regions.append(region)

        # Track component region
        if component_id:
            self._component_regions[component_id] = clamped.copy()

        # Mark layer as dirty
        if layer_id in self._layer_dirty:
            self._layer_dirty[layer_id] = True

        # Check if we need to coalesce
        if len(self._dirty_regions) > self.MAX_DIRTY_REGIONS:
            self._coalesce_regions()

    def invalidate_component(self, component_id: str) -> None:
        """
        Invalidate a previously tracked component.

        Args:
            component_id: Identifier for the component to invalidate
        """
        if component_id in self._component_regions:
            self.invalidate_region(
                rect=self._component_regions[component_id],
                component_id=component_id,
            )

    def invalidate_layer(self, layer_id: str) -> None:
        """
        Invalidate an entire layer.

        Args:
            layer_id: Layer to invalidate
        """
        self.invalidate_region(
            rect=pygame.Rect(0, 0, self.width, self.height),
            layer_id=layer_id,
        )
        if layer_id in self._layer_dirty:
            self._layer_dirty[layer_id] = True

    def invalidate_all(self) -> None:
        """Force a full screen redraw."""
        self._full_redraw_needed = True
        self._dirty_regions.clear()
        for layer_id in self._layer_dirty:
            self._layer_dirty[layer_id] = True

    def _coalesce_regions(self) -> None:
        """
        Merge overlapping dirty regions to reduce draw calls.

        Uses spatial heuristics to combine nearby or overlapping regions.
        """
        if len(self._dirty_regions) <= 1:
            return

        # Sort by position for spatial locality
        self._dirty_regions.sort(key=lambda r: (r.rect.y, r.rect.x))

        merged: List[DirtyRegion] = []
        i = 0

        while i < len(self._dirty_regions):
            current = self._dirty_regions[i]

            # Look for regions to merge
            j = i + 1
            while j < len(self._dirty_regions):
                other = self._dirty_regions[j]

                # Check if regions should be merged
                if self._should_merge(current, other):
                    current = current.merge_with(other)
                    self._dirty_regions.pop(j)
                    if self.enable_statistics:
                        self._stats.region_merges += 1
                else:
                    j += 1

            merged.append(current)
            i += 1

        self._dirty_regions = merged

        # Check if total dirty area exceeds threshold for full redraw
        total_dirty_area = sum(r.area() for r in self._dirty_regions)
        if total_dirty_area > self.total_pixels * self.FULL_REDRAW_THRESHOLD:
            self._full_redraw_needed = True
            self._dirty_regions.clear()

    def _should_merge(self, a: DirtyRegion, b: DirtyRegion) -> bool:
        """Determine if two regions should be merged."""
        if a.layer_id != b.layer_id:
            return False

        if not a.overlaps(b):
            # Check if merging would be efficient (close together)
            merged = a.rect.union(b.rect)
            merged_area = merged.width * merged.height
            individual_area = a.area() + b.area()

            # Merge if combined area is less than 1.5x individual areas
            return merged_area < individual_area * 1.5

        # Calculate overlap ratio
        intersection = a.rect.clip(b.rect)
        intersection_area = intersection.width * intersection.height
        smaller_area = min(a.area(), b.area())

        if smaller_area == 0:
            return True

        overlap_ratio = intersection_area / smaller_area
        return overlap_ratio >= self.MERGE_OVERLAP_THRESHOLD

    def render_frame(
        self,
        default_renderer: Optional[
            Callable[[pygame.Surface, pygame.Rect], None]
        ] = None,
    ) -> None:
        """
        Render the frame, only redrawing dirty regions.

        Args:
            default_renderer: Optional default render callback for unregistered layers
        """
        start_time = time.perf_counter()

        if self._full_redraw_needed:
            self._render_full_frame(default_renderer)
        elif self._dirty_regions:
            if self.merge_regions:
                self._coalesce_regions()
            self._render_dirty_regions(default_renderer)
        else:
            # Nothing to render (static frame)
            if self.enable_statistics:
                self._stats.pixels_skipped += self.total_pixels

        # Update statistics
        if self.enable_statistics:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            self._stats.frame_count += 1
            self._stats.total_render_time_ms += elapsed_ms

    def _render_full_frame(
        self,
        default_renderer: Optional[Callable[[pygame.Surface, pygame.Rect], None]],
    ) -> None:
        """Perform a full frame redraw."""
        # Clear screen
        self.screen.fill(self._background_color)

        full_rect = pygame.Rect(0, 0, self.width, self.height)

        # Render all layers
        for layer_id, renderer in self._layer_renderers.items():
            if self.enable_caching:
                cache = self._layer_cache[layer_id]
                cache.fill((0, 0, 0, 0))
                renderer(cache, full_rect)
                self.screen.blit(cache, (0, 0))
                self._layer_dirty[layer_id] = False
            else:
                renderer(self.screen, full_rect)

        # Use default renderer if provided
        if default_renderer:
            default_renderer(self.screen, full_rect)

        pygame.display.flip()

        # Reset state
        self._full_redraw_needed = False
        self._dirty_regions.clear()

        # Update statistics
        if self.enable_statistics:
            self._stats.full_redraws += 1
            self._stats.pixels_rendered += self.total_pixels
            self._stats.dirty_regions_processed += 1

    def _render_dirty_regions(
        self,
        default_renderer: Optional[Callable[[pygame.Surface, pygame.Rect], None]],
    ) -> None:
        """Render only the dirty regions."""
        # Sort by priority (lower = rendered first)
        self._dirty_regions.sort(key=lambda r: r.priority)

        # Collect update rects for pygame.display.update()
        update_rects: List[pygame.Rect] = []

        for region in self._dirty_regions:
            rect = region.rect

            # Clear the dirty region with background color
            self.screen.fill(self._background_color, rect)

            # Render layer content for this region
            layer_id = region.layer_id
            if layer_id in self._layer_renderers:
                renderer = self._layer_renderers[layer_id]
                if self.enable_caching and self._layer_dirty.get(layer_id, True):
                    cache = self._layer_cache[layer_id]
                    # Clear region in cache
                    cache.fill((0, 0, 0, 0), rect)
                    renderer(cache, rect)
                    self.screen.blit(cache, rect.topleft, rect)
                else:
                    renderer(self.screen, rect)
            elif default_renderer:
                default_renderer(self.screen, rect)

            update_rects.append(rect)

            # Statistics
            if self.enable_statistics:
                self._stats.dirty_regions_processed += 1
                self._stats.pixels_rendered += region.area()
                self._stats.partial_redraws += 1

        # Update only dirty regions instead of full flip
        pygame.display.update(update_rects)

        # Calculate skipped pixels
        if self.enable_statistics:
            rendered_pixels = sum(r.area() for r in self._dirty_regions)
            self._stats.pixels_skipped += self.total_pixels - rendered_pixels

        # Clear dirty regions
        self._dirty_regions.clear()

    def has_dirty_regions(self) -> bool:
        """Check if there are any pending dirty regions."""
        return self._full_redraw_needed or len(self._dirty_regions) > 0

    def get_dirty_region_count(self) -> int:
        """Get the number of pending dirty regions."""
        return len(self._dirty_regions)

    def get_statistics(self) -> Dict[str, Any]:
        """Get render statistics."""
        return self._stats.to_dict()

    def reset_statistics(self) -> None:
        """Reset render statistics."""
        self._stats.reset()

    def resize(self, new_resolution: Tuple[int, int]) -> None:
        """
        Handle screen resize.

        Args:
            new_resolution: New resolution (width, height)
        """
        self.resolution = new_resolution
        self.width, self.height = new_resolution
        self.total_pixels = self.width * self.height

        # Recreate layer caches
        for layer_id in self._layer_cache:
            self._layer_cache[layer_id] = pygame.Surface(
                new_resolution, pygame.SRCALPHA
            )
            self._layer_dirty[layer_id] = True

        # Force full redraw
        self.invalidate_all()

        logger.info(f"DirtyRectRenderer resized to {new_resolution}")

    def clear(self) -> None:
        """Clear all dirty regions and caches."""
        self._dirty_regions.clear()
        self._full_redraw_needed = True
        for layer_id in self._layer_dirty:
            self._layer_dirty[layer_id] = True
        self._component_regions.clear()


class LazyComponent:
    """
    Mixin for UI components to support lazy rendering.

    Components inheriting from this will only be rendered when
    their content has changed.
    """

    def __init__(self) -> None:
        self._is_dirty: bool = True
        self._cached_surface: Optional[pygame.Surface] = None
        self._last_state_hash: int = 0

    def mark_dirty(self) -> None:
        """Mark the component as needing redraw."""
        self._is_dirty = True

    def is_dirty(self) -> bool:
        """Check if component needs redraw."""
        return self._is_dirty

    def get_state_hash(self) -> int:
        """
        Get a hash of the component's current state.

        Override this to return a hash based on relevant state fields.
        """
        return 0

    def check_and_clear_dirty(self) -> bool:
        """
        Check if dirty and clear the flag.

        Also checks state hash for automatic dirty detection.

        Returns:
            True if the component needs redraw
        """
        current_hash = self.get_state_hash()
        if current_hash != self._last_state_hash:
            self._is_dirty = True
            self._last_state_hash = current_hash

        was_dirty = self._is_dirty
        self._is_dirty = False
        return was_dirty

    def get_cached_surface(self) -> Optional[pygame.Surface]:
        """Get the cached render surface."""
        return self._cached_surface

    def set_cached_surface(self, surface: pygame.Surface) -> None:
        """Set the cached render surface."""
        self._cached_surface = surface


# Type alias for render callback
RenderCallback = Callable[[pygame.Surface, pygame.Rect], None]
