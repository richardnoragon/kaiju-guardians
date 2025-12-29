"""
Performance Optimization Package

Provides comprehensive optimization systems for UI rendering, asset loading,
and memory management in Kaiju Guardians.

Modules:
- dirty_rect_renderer: Optimized rendering with dirty rectangle tracking
- texture_atlas: Texture atlas management for reduced draw calls
- asset_loader: Preloading and progressive asset loading
- memory_manager: Memory profiling and optimization utilities

Performance Targets:
- UI rendering: < 2ms per frame at 1080p
- Menu load time: < 200ms
- UI memory footprint: < 100 MB RAM

Author: Kaiju Guardians Performance Team
Version: 1.0.0
Date: December 23, 2025
"""

from .asset_loader import (
    AssetCache,
    AssetLoader,
    AssetPriority,
    LoadingProgress,
)
from .dirty_rect_renderer import DirtyRectRenderer, DirtyRegion
from .memory_manager import (
    MemoryCategory,
    MemoryManager,
    MemoryOptimizer,
    MemoryProfile,
    ResourcePool,
)
from .texture_atlas import AtlasManager, AtlasRegion, TextureAtlas

__all__ = [
    # Rendering
    "DirtyRectRenderer",
    "DirtyRegion",
    # Texture Atlas
    "TextureAtlas",
    "AtlasRegion",
    "AtlasManager",
    # Asset Loading
    "AssetLoader",
    "AssetCache",
    "AssetPriority",
    "LoadingProgress",
    # Memory Management
    "MemoryManager",
    "MemoryProfile",
    "ResourcePool",
    "MemoryOptimizer",
    "MemoryCategory",
]

__version__ = "1.0.0"
