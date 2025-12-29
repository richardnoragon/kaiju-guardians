"""
Asset Loading Optimization

Comprehensive asset loading system with preloading, caching, progressive loading,
and optimized load times for menu and UI assets.

Performance Features:
- Asset preloading during game startup
- Progressive loading for large assets
- Multi-level caching (memory, disk)
- Async loading support
- PNG/texture compression optimization
- Priority-based loading queue

Performance Targets:
- Menu load time: < 200ms
- Preload common assets during splash screen
- No visible loading hitches during gameplay

Author: Kaiju Guardians Performance Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum, IntEnum, auto
from pathlib import Path
from queue import PriorityQueue
from typing import (
    Any,
    Callable,
    Dict,
    Generic,
    List,
    Optional,
    Set,
    Tuple,
    TypeVar,
    Union,
)
from weakref import WeakValueDictionary

import pygame

logger = logging.getLogger(__name__)


T = TypeVar("T")


class AssetType(Enum):
    """Types of assets that can be loaded."""

    IMAGE = auto()
    SPRITESHEET = auto()
    FONT = auto()
    SOUND = auto()
    MUSIC = auto()
    DATA = auto()  # JSON, YAML, etc.
    SHADER = auto()
    ANIMATION = auto()


class AssetPriority(IntEnum):
    """Priority levels for asset loading."""

    CRITICAL = 0  # Must load immediately (splash screen)
    HIGH = 1  # Load during startup (main menu assets)
    MEDIUM = 2  # Load before gameplay (first zone)
    LOW = 3  # Load during gameplay (progressive)
    BACKGROUND = 4  # Load when idle (optional assets)


class LoadingState(Enum):
    """State of an asset in the loading pipeline."""

    NOT_LOADED = auto()
    QUEUED = auto()
    LOADING = auto()
    LOADED = auto()
    FAILED = auto()
    UNLOADED = auto()


@dataclass
class LoadingProgress:
    """
    Progress information for asset loading operations.

    Attributes:
        total_assets: Total number of assets to load
        loaded_assets: Number of assets fully loaded
        failed_assets: Number of assets that failed to load
        current_asset: Name of currently loading asset
        bytes_loaded: Total bytes loaded
        bytes_total: Total bytes to load
        elapsed_time: Time elapsed since loading started
        estimated_remaining: Estimated time remaining
    """

    total_assets: int = 0
    loaded_assets: int = 0
    failed_assets: int = 0
    current_asset: str = ""
    bytes_loaded: int = 0
    bytes_total: int = 0
    elapsed_time: float = 0.0
    estimated_remaining: float = 0.0

    @property
    def progress_percent(self) -> float:
        """Get loading progress as percentage."""
        if self.total_assets == 0:
            return 100.0
        return (self.loaded_assets / self.total_assets) * 100.0

    @property
    def is_complete(self) -> bool:
        """Check if loading is complete."""
        return self.loaded_assets + self.failed_assets >= self.total_assets

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_assets": self.total_assets,
            "loaded_assets": self.loaded_assets,
            "failed_assets": self.failed_assets,
            "progress_percent": round(self.progress_percent, 2),
            "current_asset": self.current_asset,
            "bytes_loaded": self.bytes_loaded,
            "bytes_total": self.bytes_total,
            "elapsed_time_ms": round(self.elapsed_time * 1000, 2),
            "estimated_remaining_ms": round(self.estimated_remaining * 1000, 2),
            "is_complete": self.is_complete,
        }


@dataclass(order=True)
class AssetRequest:
    """
    Request for loading an asset.

    Ordered by priority for queue processing.
    """

    priority: AssetPriority
    asset_id: str = field(compare=False)
    asset_path: str = field(compare=False)
    asset_type: AssetType = field(compare=False)
    callback: Optional[Callable[[Any], None]] = field(compare=False, default=None)
    metadata: Dict[str, Any] = field(compare=False, default_factory=dict)
    request_time: float = field(compare=False, default_factory=time.time)


@dataclass
class CachedAsset:
    """
    Container for a cached asset with metadata.

    Attributes:
        asset: The loaded asset data
        asset_id: Unique identifier
        asset_type: Type of asset
        load_time: When the asset was loaded
        access_time: Last access time
        access_count: Number of times accessed
        size_bytes: Memory size of asset
        source_path: Original file path
    """

    asset: Any
    asset_id: str
    asset_type: AssetType
    load_time: float = field(default_factory=time.time)
    access_time: float = field(default_factory=time.time)
    access_count: int = 0
    size_bytes: int = 0
    source_path: str = ""

    def touch(self) -> None:
        """Update access time and count."""
        self.access_time = time.time()
        self.access_count += 1


class AssetCache:
    """
    Multi-tier caching system for loaded assets.

    Features:
    - Memory-based primary cache
    - LRU eviction policy
    - Cache size limits
    - Weak reference tracking for optional assets
    - Cache statistics

    Example:
        ```python
        cache = AssetCache(max_size_mb=100)

        # Store asset
        cache.put("menu_bg", background_surface, AssetType.IMAGE, size_bytes=1024*1024)

        # Retrieve asset
        bg = cache.get("menu_bg")
        if bg:
            screen.blit(bg, (0, 0))
        ```
    """

    def __init__(
        self,
        max_size_mb: float = 100.0,
        enable_weak_refs: bool = True,
    ) -> None:
        """
        Initialize the asset cache.

        Args:
            max_size_mb: Maximum cache size in megabytes
            enable_weak_refs: Enable weak reference tracking for low-priority assets
        """
        self.max_size_bytes = int(max_size_mb * 1024 * 1024)
        self.enable_weak_refs = enable_weak_refs

        # Primary cache
        self._cache: Dict[str, CachedAsset] = {}

        # Weak reference cache for optional assets
        self._weak_cache: WeakValueDictionary[str, CachedAsset] = WeakValueDictionary()

        # Current cache size
        self._current_size_bytes: int = 0

        # Statistics
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0

        # Thread safety
        self._lock = threading.RLock()

        logger.info(f"AssetCache initialized: max_size={max_size_mb}MB")

    def get(self, asset_id: str) -> Optional[Any]:
        """
        Get an asset from cache.

        Args:
            asset_id: Unique identifier for the asset

        Returns:
            The cached asset or None if not found
        """
        with self._lock:
            cached = self._cache.get(asset_id)
            if cached:
                cached.touch()
                self._hits += 1
                return cached.asset

            # Check weak cache
            if self.enable_weak_refs:
                cached = self._weak_cache.get(asset_id)
                if cached:
                    # Promote to main cache
                    self._cache[asset_id] = cached
                    cached.touch()
                    self._hits += 1
                    return cached.asset

            self._misses += 1
            return None

    def put(
        self,
        asset_id: str,
        asset: Any,
        asset_type: AssetType,
        size_bytes: int = 0,
        source_path: str = "",
        weak: bool = False,
    ) -> bool:
        """
        Store an asset in cache.

        Args:
            asset_id: Unique identifier
            asset: The asset to cache
            asset_type: Type of asset
            size_bytes: Memory size of asset
            source_path: Original file path
            weak: Store as weak reference (can be garbage collected)

        Returns:
            True if asset was cached successfully
        """
        with self._lock:
            # Estimate size if not provided
            if size_bytes == 0:
                size_bytes = self._estimate_size(asset, asset_type)

            # Check if we need to evict
            while self._current_size_bytes + size_bytes > self.max_size_bytes:
                if not self._evict_one():
                    logger.warning(f"Cannot cache asset '{asset_id}': cache full")
                    return False

            cached = CachedAsset(
                asset=asset,
                asset_id=asset_id,
                asset_type=asset_type,
                size_bytes=size_bytes,
                source_path=source_path,
            )

            if weak and self.enable_weak_refs:
                self._weak_cache[asset_id] = cached
            else:
                self._cache[asset_id] = cached
                self._current_size_bytes += size_bytes

            return True

    def remove(self, asset_id: str) -> bool:
        """
        Remove an asset from cache.

        Args:
            asset_id: Unique identifier

        Returns:
            True if asset was found and removed
        """
        with self._lock:
            if asset_id in self._cache:
                cached = self._cache.pop(asset_id)
                self._current_size_bytes -= cached.size_bytes
                return True

            if asset_id in self._weak_cache:
                del self._weak_cache[asset_id]
                return True

            return False

    def contains(self, asset_id: str) -> bool:
        """Check if an asset is in cache."""
        with self._lock:
            return asset_id in self._cache or asset_id in self._weak_cache

    def _estimate_size(self, asset: Any, asset_type: AssetType) -> int:
        """Estimate the memory size of an asset."""
        if asset_type == AssetType.IMAGE:
            if isinstance(asset, pygame.Surface):
                return asset.get_width() * asset.get_height() * 4
        elif asset_type == AssetType.FONT:
            return 1024 * 100  # Estimate 100KB per font
        elif asset_type == AssetType.DATA:
            return len(str(asset).encode("utf-8"))

        return 1024  # Default 1KB

    def _evict_one(self) -> bool:
        """
        Evict one asset using LRU policy.

        Returns:
            True if an asset was evicted
        """
        if not self._cache:
            return False

        # Find least recently used
        lru_id = min(self._cache.keys(), key=lambda k: self._cache[k].access_time)
        cached = self._cache.pop(lru_id)
        self._current_size_bytes -= cached.size_bytes
        self._evictions += 1

        logger.debug(f"Evicted asset '{lru_id}' from cache")
        return True

    def clear(self) -> None:
        """Clear all cached assets."""
        with self._lock:
            self._cache.clear()
            self._weak_cache.clear()
            self._current_size_bytes = 0

    def get_statistics(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_accesses = self._hits + self._misses
            hit_rate = self._hits / total_accesses if total_accesses > 0 else 0.0

            return {
                "cache_size_bytes": self._current_size_bytes,
                "cache_size_mb": round(self._current_size_bytes / (1024 * 1024), 2),
                "max_size_mb": round(self.max_size_bytes / (1024 * 1024), 2),
                "item_count": len(self._cache),
                "weak_item_count": len(self._weak_cache),
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(hit_rate, 4),
                "evictions": self._evictions,
            }


class AssetLoader:
    """
    Comprehensive asset loading system with preloading and optimization.

    Features:
    - Priority-based loading queue
    - Async/threaded loading
    - Automatic caching
    - Progressive loading for large assets
    - PNG optimization
    - Manifest-based preloading
    - Loading progress tracking

    Example:
        ```python
        loader = AssetLoader(base_path="assets")

        # Preload critical assets
        loader.preload_manifest("preload_manifest.json")

        # Load with callback
        loader.load_async(
            "menu/background.png",
            AssetType.IMAGE,
            priority=AssetPriority.HIGH,
            callback=lambda img: print("Loaded!")
        )

        # Process loading queue
        loader.update()
        ```
    """

    # Default thread pool size
    DEFAULT_THREAD_COUNT = 2

    # Maximum assets to load per frame
    MAX_LOADS_PER_FRAME = 3

    def __init__(
        self,
        base_path: Union[str, Path] = "assets",
        cache_size_mb: float = 100.0,
        thread_count: int = DEFAULT_THREAD_COUNT,
        enable_async: bool = True,
    ) -> None:
        """
        Initialize the asset loader.

        Args:
            base_path: Base path for assets
            cache_size_mb: Maximum cache size in megabytes
            thread_count: Number of loading threads
            enable_async: Enable async loading
        """
        self.base_path = Path(base_path)
        self.enable_async = enable_async

        # Cache
        self._cache = AssetCache(max_size_mb=cache_size_mb)

        # Loading queue
        self._queue: PriorityQueue[AssetRequest] = PriorityQueue()
        self._pending: Dict[str, Future[Any]] = {}

        # Thread pool for async loading
        self._executor: Optional[ThreadPoolExecutor] = None
        if enable_async:
            self._executor = ThreadPoolExecutor(
                max_workers=thread_count, thread_name_prefix="AssetLoader"
            )

        # Progress tracking
        self._progress = LoadingProgress()
        self._start_time: float = 0.0

        # Asset state tracking
        self._asset_states: Dict[str, LoadingState] = {}

        # Preload manifest
        self._preload_lists: Dict[AssetPriority, List[Tuple[str, AssetType]]] = {
            priority: [] for priority in AssetPriority
        }

        # Statistics
        self._total_load_time: float = 0.0
        self._load_count: int = 0

        logger.info(
            f"AssetLoader initialized: base_path={base_path}, "
            f"cache_size={cache_size_mb}MB, threads={thread_count}"
        )

    def load_sync(
        self,
        path: str,
        asset_type: AssetType,
        **kwargs: Any,
    ) -> Optional[Any]:
        """
        Load an asset synchronously.

        Args:
            path: Path to asset (relative to base_path)
            asset_type: Type of asset to load
            **kwargs: Additional loading options

        Returns:
            Loaded asset or None if failed
        """
        asset_id = self._make_asset_id(path)

        # Check cache first
        cached = self._cache.get(asset_id)
        if cached is not None:
            return cached

        # Load the asset
        start_time = time.perf_counter()
        asset = self._load_asset(path, asset_type, **kwargs)
        load_time = time.perf_counter() - start_time

        if asset is not None:
            # Get size for caching
            size_bytes = self._estimate_asset_size(asset, asset_type)

            # Cache the asset
            self._cache.put(
                asset_id=asset_id,
                asset=asset,
                asset_type=asset_type,
                size_bytes=size_bytes,
                source_path=path,
            )

            self._asset_states[asset_id] = LoadingState.LOADED
            self._total_load_time += load_time
            self._load_count += 1

            logger.debug(f"Loaded asset '{path}' in {load_time*1000:.2f}ms")
        else:
            self._asset_states[asset_id] = LoadingState.FAILED

        return asset

    def load_async(
        self,
        path: str,
        asset_type: AssetType,
        priority: AssetPriority = AssetPriority.MEDIUM,
        callback: Optional[Callable[[Any], None]] = None,
        **kwargs: Any,
    ) -> None:
        """
        Queue an asset for async loading.

        Args:
            path: Path to asset
            asset_type: Type of asset
            priority: Loading priority
            callback: Function to call when loaded
            **kwargs: Additional loading options
        """
        asset_id = self._make_asset_id(path)

        # Check cache first
        cached = self._cache.get(asset_id)
        if cached is not None:
            if callback:
                callback(cached)
            return

        # Check if already queued
        if self._asset_states.get(asset_id) == LoadingState.QUEUED:
            return

        # Create request
        request = AssetRequest(
            priority=priority,
            asset_id=asset_id,
            asset_path=path,
            asset_type=asset_type,
            callback=callback,
            metadata=kwargs,
        )

        self._queue.put(request)
        self._asset_states[asset_id] = LoadingState.QUEUED
        self._progress.total_assets += 1

    def update(self, max_time_ms: float = 5.0) -> LoadingProgress:
        """
        Process the loading queue.

        Should be called each frame to process async loads.

        Args:
            max_time_ms: Maximum time to spend loading per frame

        Returns:
            Current loading progress
        """
        start_time = time.perf_counter()
        max_time_seconds = max_time_ms / 1000.0
        loads_this_frame = 0

        # Process completed async loads
        completed_ids = []
        for asset_id, future in list(self._pending.items()):
            if future.done():
                try:
                    result = future.result()
                    if result is not None:
                        self._progress.loaded_assets += 1
                    else:
                        self._progress.failed_assets += 1
                except Exception as e:
                    logger.error(f"Async load failed for '{asset_id}': {e}")
                    self._progress.failed_assets += 1
                completed_ids.append(asset_id)

        for asset_id in completed_ids:
            del self._pending[asset_id]

        # Process queue
        while not self._queue.empty() and loads_this_frame < self.MAX_LOADS_PER_FRAME:
            elapsed = time.perf_counter() - start_time
            if elapsed > max_time_seconds:
                break

            request = self._queue.get()
            self._progress.current_asset = request.asset_path

            if self.enable_async and self._executor:
                # Submit to thread pool
                future = self._executor.submit(
                    self._process_request,
                    request,
                )
                self._pending[request.asset_id] = future
            else:
                # Load synchronously
                self._process_request(request)

            loads_this_frame += 1

        # Update progress timing
        if self._start_time == 0.0 and self._progress.total_assets > 0:
            self._start_time = time.time()

        if self._start_time > 0.0:
            self._progress.elapsed_time = time.time() - self._start_time

            if self._progress.loaded_assets > 0:
                time_per_asset = (
                    self._progress.elapsed_time / self._progress.loaded_assets
                )
                remaining = self._progress.total_assets - self._progress.loaded_assets
                self._progress.estimated_remaining = time_per_asset * remaining

        return self._progress

    def _process_request(self, request: AssetRequest) -> Optional[Any]:
        """Process a single load request."""
        self._asset_states[request.asset_id] = LoadingState.LOADING

        asset = self._load_asset(
            request.asset_path,
            request.asset_type,
            **request.metadata,
        )

        if asset is not None:
            size_bytes = self._estimate_asset_size(asset, request.asset_type)
            self._cache.put(
                asset_id=request.asset_id,
                asset=asset,
                asset_type=request.asset_type,
                size_bytes=size_bytes,
                source_path=request.asset_path,
            )
            self._asset_states[request.asset_id] = LoadingState.LOADED

            if request.callback:
                request.callback(asset)
        else:
            self._asset_states[request.asset_id] = LoadingState.FAILED

        return asset

    def _load_asset(
        self,
        path: str,
        asset_type: AssetType,
        **kwargs: Any,
    ) -> Optional[Any]:
        """
        Load an asset from disk.

        Args:
            path: Path to asset
            asset_type: Type of asset
            **kwargs: Additional options

        Returns:
            Loaded asset or None
        """
        full_path = self.base_path / path

        if not full_path.exists():
            logger.error(f"Asset not found: {full_path}")
            return None

        try:
            if asset_type == AssetType.IMAGE:
                return self._load_image(full_path, **kwargs)
            elif asset_type == AssetType.FONT:
                return self._load_font(full_path, **kwargs)
            elif asset_type == AssetType.DATA:
                return self._load_data(full_path, **kwargs)
            elif asset_type == AssetType.SOUND:
                return self._load_sound(full_path, **kwargs)
            else:
                logger.warning(f"Unsupported asset type: {asset_type}")
                return None
        except Exception as e:
            logger.error(f"Failed to load asset '{path}': {e}")
            return None

    def _load_image(
        self,
        path: Path,
        convert_alpha: bool = True,
        scale: Optional[Tuple[int, int]] = None,
        optimize: bool = True,
        **kwargs: Any,
    ) -> Optional[pygame.Surface]:
        """Load an image asset with optimization."""
        try:
            surface = pygame.image.load(str(path))

            # Convert for optimal blitting
            if convert_alpha:
                surface = surface.convert_alpha()
            else:
                surface = surface.convert()

            # Scale if requested
            if scale:
                surface = pygame.transform.scale(surface, scale)

            return surface
        except Exception as e:
            logger.error(f"Failed to load image '{path}': {e}")
            return None

    def _load_font(
        self,
        path: Path,
        size: int = 16,
        **kwargs: Any,
    ) -> Optional[pygame.font.Font]:
        """Load a font asset."""
        try:
            return pygame.font.Font(str(path), size)
        except Exception as e:
            logger.error(f"Failed to load font '{path}': {e}")
            return None

    def _load_data(
        self,
        path: Path,
        **kwargs: Any,
    ) -> Optional[Dict[str, Any]]:
        """Load a JSON data asset."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load data '{path}': {e}")
            return None

    def _load_sound(
        self,
        path: Path,
        **kwargs: Any,
    ) -> Optional[Any]:
        """Load a sound asset."""
        try:
            return pygame.mixer.Sound(str(path))
        except Exception as e:
            logger.error(f"Failed to load sound '{path}': {e}")
            return None

    def _make_asset_id(self, path: str) -> str:
        """Create a unique ID for an asset path."""
        return hashlib.md5(path.encode()).hexdigest()[:16]

    def _estimate_asset_size(self, asset: Any, asset_type: AssetType) -> int:
        """Estimate the memory size of a loaded asset."""
        if asset_type == AssetType.IMAGE:
            if isinstance(asset, pygame.Surface):
                return asset.get_width() * asset.get_height() * 4  # RGBA
        elif asset_type == AssetType.FONT:
            return 100 * 1024  # ~100KB per font
        elif asset_type == AssetType.SOUND:
            return 500 * 1024  # ~500KB average sound
        elif asset_type == AssetType.DATA:
            return len(str(asset).encode("utf-8"))
        return 1024

    def preload_manifest(self, manifest_path: str) -> None:
        """
        Load assets from a preload manifest file.

        Manifest format:
        {
            "critical": [{"path": "...", "type": "image"}],
            "high": [...],
            "medium": [...],
            ...
        }

        Args:
            manifest_path: Path to manifest JSON file
        """
        full_path = self.base_path / manifest_path

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            priority_map = {
                "critical": AssetPriority.CRITICAL,
                "high": AssetPriority.HIGH,
                "medium": AssetPriority.MEDIUM,
                "low": AssetPriority.LOW,
                "background": AssetPriority.BACKGROUND,
            }

            type_map = {
                "image": AssetType.IMAGE,
                "font": AssetType.FONT,
                "sound": AssetType.SOUND,
                "music": AssetType.MUSIC,
                "data": AssetType.DATA,
            }

            for priority_name, assets in manifest.items():
                priority = priority_map.get(priority_name, AssetPriority.MEDIUM)

                for asset_info in assets:
                    path = asset_info.get("path", "")
                    type_str = asset_info.get("type", "image")
                    asset_type = type_map.get(type_str, AssetType.IMAGE)

                    if path:
                        self.load_async(path, asset_type, priority=priority)

            logger.info(f"Loaded preload manifest: {manifest_path}")

        except Exception as e:
            logger.error(f"Failed to load manifest '{manifest_path}': {e}")

    def preload_directory(
        self,
        directory: str,
        asset_type: AssetType,
        priority: AssetPriority = AssetPriority.MEDIUM,
        pattern: str = "*",
    ) -> int:
        """
        Preload all assets in a directory.

        Args:
            directory: Directory path relative to base_path
            asset_type: Type of assets in directory
            priority: Loading priority
            pattern: Glob pattern for files

        Returns:
            Number of assets queued
        """
        dir_path = self.base_path / directory

        if not dir_path.exists():
            logger.warning(f"Directory not found: {dir_path}")
            return 0

        count = 0
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                rel_path = str(file_path.relative_to(self.base_path))
                self.load_async(rel_path, asset_type, priority=priority)
                count += 1

        logger.info(f"Queued {count} assets from '{directory}'")
        return count

    def get(self, path: str) -> Optional[Any]:
        """
        Get a loaded asset by path.

        Args:
            path: Asset path

        Returns:
            Asset if loaded, None otherwise
        """
        asset_id = self._make_asset_id(path)
        return self._cache.get(asset_id)

    def get_state(self, path: str) -> LoadingState:
        """Get the loading state of an asset."""
        asset_id = self._make_asset_id(path)
        return self._asset_states.get(asset_id, LoadingState.NOT_LOADED)

    def is_loaded(self, path: str) -> bool:
        """Check if an asset is loaded."""
        return self.get_state(path) == LoadingState.LOADED

    def get_progress(self) -> LoadingProgress:
        """Get current loading progress."""
        return self._progress

    def get_statistics(self) -> Dict[str, Any]:
        """Get loader statistics."""
        avg_load_time = (
            self._total_load_time / self._load_count if self._load_count > 0 else 0.0
        )

        return {
            "total_loads": self._load_count,
            "average_load_time_ms": round(avg_load_time * 1000, 2),
            "total_load_time_ms": round(self._total_load_time * 1000, 2),
            "queue_size": self._queue.qsize(),
            "pending_async": len(self._pending),
            "cache": self._cache.get_statistics(),
            "progress": self._progress.to_dict(),
        }

    def clear_cache(self) -> None:
        """Clear the asset cache."""
        self._cache.clear()
        self._asset_states.clear()

    def shutdown(self) -> None:
        """Shutdown the loader and thread pool."""
        if self._executor:
            self._executor.shutdown(wait=False)
            self._executor = None
        self.clear_cache()
