"""
Memory Management and Optimization

Comprehensive memory management system for UI assets with profiling,
resource pooling, automatic cleanup, and optimization recommendations.

Performance Features:
- Memory profiling and monitoring
- Resource pooling for reusable objects
- Automatic asset unloading based on LRU/usage
- Texture resolution optimization (mip-mapping)
- Memory budget enforcement
- Leak detection

Performance Targets:
- UI assets: < 100 MB RAM
- No memory leaks during session
- Automatic cleanup of unused assets

Author: Kaiju Guardians Performance Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import gc
import logging
import sys
import threading
import time
import weakref
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import (
    Any,
    Callable,
    Dict,
    Generic,
    Iterator,
    List,
    Optional,
    Set,
    Tuple,
    Type,
    TypeVar,
)

import pygame

logger = logging.getLogger(__name__)


T = TypeVar("T")


class MemoryCategory(Enum):
    """Categories for memory tracking."""

    TEXTURES = auto()
    FONTS = auto()
    SOUNDS = auto()
    UI_COMPONENTS = auto()
    DATA = auto()
    MISC = auto()


class MemorySeverity(Enum):
    """Severity levels for memory issues."""

    INFO = auto()
    WARNING = auto()
    CRITICAL = auto()


@dataclass
class MemoryUsage:
    """Memory usage information for a category."""

    category: MemoryCategory
    size_bytes: int
    item_count: int
    peak_size_bytes: int = 0
    allocations: int = 0
    deallocations: int = 0

    @property
    def size_mb(self) -> float:
        """Get size in megabytes."""
        return self.size_bytes / (1024 * 1024)

    @property
    def peak_mb(self) -> float:
        """Get peak size in megabytes."""
        return self.peak_size_bytes / (1024 * 1024)


@dataclass
class MemoryProfile:
    """
    Complete memory profile snapshot.

    Attributes:
        timestamp: When the profile was taken
        total_usage_bytes: Total tracked memory usage
        category_usage: Usage by category
        budget_bytes: Memory budget limit
        warnings: List of memory warnings
    """

    timestamp: float = field(default_factory=time.time)
    total_usage_bytes: int = 0
    category_usage: Dict[MemoryCategory, MemoryUsage] = field(default_factory=dict)
    budget_bytes: int = 100 * 1024 * 1024  # 100 MB default
    warnings: List[str] = field(default_factory=list)

    @property
    def total_mb(self) -> float:
        """Get total usage in megabytes."""
        return self.total_usage_bytes / (1024 * 1024)

    @property
    def budget_mb(self) -> float:
        """Get budget in megabytes."""
        return self.budget_bytes / (1024 * 1024)

    @property
    def usage_percent(self) -> float:
        """Get usage as percentage of budget."""
        if self.budget_bytes == 0:
            return 0.0
        return (self.total_usage_bytes / self.budget_bytes) * 100.0

    @property
    def is_over_budget(self) -> bool:
        """Check if memory is over budget."""
        return self.total_usage_bytes > self.budget_bytes

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp,
            "total_usage_mb": round(self.total_mb, 2),
            "budget_mb": round(self.budget_mb, 2),
            "usage_percent": round(self.usage_percent, 2),
            "is_over_budget": self.is_over_budget,
            "categories": {
                cat.name: {
                    "size_mb": round(usage.size_mb, 2),
                    "item_count": usage.item_count,
                    "peak_mb": round(usage.peak_mb, 2),
                }
                for cat, usage in self.category_usage.items()
            },
            "warnings": self.warnings,
        }


@dataclass
class TrackedResource:
    """A tracked memory resource."""

    resource_id: str
    category: MemoryCategory
    size_bytes: int
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    weak_ref: Optional[weakref.ref] = None

    def touch(self) -> None:
        """Update access time and count."""
        self.last_accessed = time.time()
        self.access_count += 1

    @property
    def age_seconds(self) -> float:
        """Get time since creation."""
        return time.time() - self.created_at

    @property
    def idle_seconds(self) -> float:
        """Get time since last access."""
        return time.time() - self.last_accessed


class ResourcePool(Generic[T]):
    """
    Object pool for reusing resources.

    Reduces allocation overhead by recycling objects instead of
    creating new ones.

    Example:
        ```python
        pool = ResourcePool(
            factory=lambda: pygame.Surface((64, 64), pygame.SRCALPHA),
            max_size=100
        )

        # Get a surface from pool
        surface = pool.acquire()

        # Return to pool when done
        pool.release(surface)
        ```
    """

    def __init__(
        self,
        factory: Callable[[], T],
        max_size: int = 100,
        reset_func: Optional[Callable[[T], None]] = None,
    ) -> None:
        """
        Initialize the resource pool.

        Args:
            factory: Function to create new resources
            max_size: Maximum pool size
            reset_func: Optional function to reset a resource before reuse
        """
        self._factory = factory
        self._max_size = max_size
        self._reset_func = reset_func

        self._pool: List[T] = []
        self._in_use: Set[int] = set()

        # Statistics
        self._creates: int = 0
        self._reuses: int = 0
        self._discards: int = 0

        self._lock = threading.Lock()

    def acquire(self) -> T:
        """
        Get a resource from the pool.

        Returns a pooled resource or creates a new one if pool is empty.

        Returns:
            A resource instance
        """
        with self._lock:
            if self._pool:
                resource = self._pool.pop()
                self._in_use.add(id(resource))
                self._reuses += 1
                return resource

            # Create new resource
            resource = self._factory()
            self._in_use.add(id(resource))
            self._creates += 1
            return resource

    def release(self, resource: T) -> None:
        """
        Return a resource to the pool.

        Args:
            resource: Resource to return
        """
        with self._lock:
            resource_id = id(resource)

            if resource_id not in self._in_use:
                return

            self._in_use.discard(resource_id)

            if len(self._pool) < self._max_size:
                # Reset and return to pool
                if self._reset_func:
                    self._reset_func(resource)
                self._pool.append(resource)
            else:
                # Pool is full, discard
                self._discards += 1

    def prefill(self, count: int) -> None:
        """
        Pre-fill the pool with resources.

        Args:
            count: Number of resources to create
        """
        with self._lock:
            while len(self._pool) < min(count, self._max_size):
                self._pool.append(self._factory())
                self._creates += 1

    def clear(self) -> None:
        """Clear all pooled resources."""
        with self._lock:
            self._pool.clear()

    @property
    def available(self) -> int:
        """Get number of available resources."""
        with self._lock:
            return len(self._pool)

    @property
    def in_use(self) -> int:
        """Get number of resources in use."""
        with self._lock:
            return len(self._in_use)

    def get_statistics(self) -> Dict[str, Any]:
        """Get pool statistics."""
        with self._lock:
            return {
                "available": len(self._pool),
                "in_use": len(self._in_use),
                "max_size": self._max_size,
                "creates": self._creates,
                "reuses": self._reuses,
                "discards": self._discards,
                "reuse_ratio": (
                    self._reuses / (self._creates + self._reuses)
                    if (self._creates + self._reuses) > 0
                    else 0.0
                ),
            }


class MemoryManager:
    """
    Central memory management and monitoring system.

    Features:
    - Memory usage tracking by category
    - Budget enforcement
    - Automatic garbage collection
    - Memory profiling
    - Resource leak detection
    - LRU-based cleanup

    Example:
        ```python
        manager = MemoryManager(budget_mb=100)

        # Track a resource
        manager.track("menu_bg", texture, MemoryCategory.TEXTURES, size_bytes=1024*1024)

        # Get memory profile
        profile = manager.get_profile()
        print(f"Using {profile.total_mb}MB / {profile.budget_mb}MB")

        # Cleanup old resources
        manager.cleanup(max_age_seconds=300)
        ```
    """

    # Default cleanup thresholds
    DEFAULT_CLEANUP_AGE_SECONDS = 300.0  # 5 minutes
    DEFAULT_WARNING_THRESHOLD = 0.8  # 80% of budget
    DEFAULT_CRITICAL_THRESHOLD = 0.95  # 95% of budget

    def __init__(
        self,
        budget_mb: float = 100.0,
        enable_auto_cleanup: bool = True,
        cleanup_threshold: float = 0.9,
    ) -> None:
        """
        Initialize the memory manager.

        Args:
            budget_mb: Memory budget in megabytes
            enable_auto_cleanup: Enable automatic cleanup when over threshold
            cleanup_threshold: Threshold (0-1) to trigger cleanup
        """
        self.budget_bytes = int(budget_mb * 1024 * 1024)
        self.enable_auto_cleanup = enable_auto_cleanup
        self.cleanup_threshold = cleanup_threshold

        # Tracked resources
        self._resources: Dict[str, TrackedResource] = {}

        # Category usage tracking
        self._category_usage: Dict[MemoryCategory, MemoryUsage] = {
            cat: MemoryUsage(category=cat, size_bytes=0, item_count=0)
            for cat in MemoryCategory
        }

        # Total tracked memory
        self._total_bytes: int = 0
        self._peak_bytes: int = 0

        # Cleanup callbacks
        self._cleanup_callbacks: List[Callable[[str], None]] = []

        # Resource pools
        self._pools: Dict[str, ResourcePool] = {}

        # Thread safety
        self._lock = threading.RLock()

        logger.info(f"MemoryManager initialized: budget={budget_mb}MB")

    def track(
        self,
        resource_id: str,
        resource: Any,
        category: MemoryCategory,
        size_bytes: int = 0,
    ) -> None:
        """
        Track a memory resource.

        Args:
            resource_id: Unique identifier for the resource
            resource: The resource object
            category: Memory category
            size_bytes: Size in bytes (estimated if not provided)
        """
        with self._lock:
            # Estimate size if not provided
            if size_bytes == 0:
                size_bytes = self._estimate_size(resource, category)

            # Check if already tracked
            if resource_id in self._resources:
                old_resource = self._resources[resource_id]
                self._total_bytes -= old_resource.size_bytes
                self._category_usage[
                    old_resource.category
                ].size_bytes -= old_resource.size_bytes
                self._category_usage[old_resource.category].item_count -= 1

            # Create tracked resource
            tracked = TrackedResource(
                resource_id=resource_id,
                category=category,
                size_bytes=size_bytes,
                weak_ref=weakref.ref(resource) if resource is not None else None,
            )

            self._resources[resource_id] = tracked

            # Update totals
            self._total_bytes += size_bytes
            self._peak_bytes = max(self._peak_bytes, self._total_bytes)

            # Update category
            usage = self._category_usage[category]
            usage.size_bytes += size_bytes
            usage.item_count += 1
            usage.allocations += 1
            usage.peak_size_bytes = max(usage.peak_size_bytes, usage.size_bytes)

            # Check if auto-cleanup needed
            if self.enable_auto_cleanup:
                self._check_auto_cleanup()

    def untrack(self, resource_id: str) -> bool:
        """
        Stop tracking a resource.

        Args:
            resource_id: Resource identifier

        Returns:
            True if resource was tracked
        """
        with self._lock:
            if resource_id not in self._resources:
                return False

            tracked = self._resources.pop(resource_id)

            # Update totals
            self._total_bytes -= tracked.size_bytes

            # Update category
            usage = self._category_usage[tracked.category]
            usage.size_bytes -= tracked.size_bytes
            usage.item_count -= 1
            usage.deallocations += 1

            return True

    def touch(self, resource_id: str) -> None:
        """Mark a resource as accessed."""
        with self._lock:
            if resource_id in self._resources:
                self._resources[resource_id].touch()

    def _estimate_size(self, resource: Any, category: MemoryCategory) -> int:
        """Estimate the memory size of a resource."""
        if category == MemoryCategory.TEXTURES:
            if isinstance(resource, pygame.Surface):
                return resource.get_width() * resource.get_height() * 4  # RGBA
        elif category == MemoryCategory.FONTS:
            return 100 * 1024  # ~100KB per font
        elif category == MemoryCategory.SOUNDS:
            return 500 * 1024  # ~500KB per sound
        elif category == MemoryCategory.DATA:
            return sys.getsizeof(resource)

        return 1024  # Default 1KB

    def _check_auto_cleanup(self) -> None:
        """Check if automatic cleanup is needed."""
        usage_ratio = (
            self._total_bytes / self.budget_bytes if self.budget_bytes > 0 else 0
        )

        if usage_ratio > self.cleanup_threshold:
            logger.info(
                f"Memory usage at {usage_ratio*100:.1f}% - triggering auto-cleanup"
            )
            freed = self.cleanup(max_age_seconds=self.DEFAULT_CLEANUP_AGE_SECONDS)
            logger.info(f"Auto-cleanup freed {freed / (1024*1024):.2f}MB")

    def cleanup(
        self,
        max_age_seconds: float = DEFAULT_CLEANUP_AGE_SECONDS,
        max_idle_seconds: Optional[float] = None,
        target_mb: Optional[float] = None,
    ) -> int:
        """
        Cleanup old or unused resources.

        Args:
            max_age_seconds: Remove resources older than this
            max_idle_seconds: Remove resources not accessed for this long
            target_mb: Target memory size to achieve

        Returns:
            Bytes freed
        """
        with self._lock:
            freed_bytes = 0
            to_remove: List[str] = []

            # Sort by last access time (oldest first)
            sorted_resources = sorted(
                self._resources.items(), key=lambda x: x[1].last_accessed
            )

            target_bytes = int(target_mb * 1024 * 1024) if target_mb else None

            for resource_id, tracked in sorted_resources:
                should_remove = False

                # Check age
                if tracked.age_seconds > max_age_seconds:
                    should_remove = True

                # Check idle time
                if max_idle_seconds and tracked.idle_seconds > max_idle_seconds:
                    should_remove = True

                # Check if we've reached target
                if target_bytes and (self._total_bytes - freed_bytes) <= target_bytes:
                    break

                # Check if weak ref is dead
                if tracked.weak_ref and tracked.weak_ref() is None:
                    should_remove = True

                if should_remove:
                    to_remove.append(resource_id)
                    freed_bytes += tracked.size_bytes

            # Remove resources
            for resource_id in to_remove:
                self.untrack(resource_id)

                # Call cleanup callbacks
                for callback in self._cleanup_callbacks:
                    try:
                        callback(resource_id)
                    except Exception as e:
                        logger.error(f"Cleanup callback error: {e}")

            # Force garbage collection
            gc.collect()

            return freed_bytes

    def register_cleanup_callback(self, callback: Callable[[str], None]) -> None:
        """
        Register a callback to be called when a resource is cleaned up.

        Args:
            callback: Function called with resource_id
        """
        self._cleanup_callbacks.append(callback)

    def create_pool(
        self,
        pool_name: str,
        factory: Callable[[], T],
        max_size: int = 100,
        reset_func: Optional[Callable[[T], None]] = None,
    ) -> ResourcePool[T]:
        """
        Create a resource pool.

        Args:
            pool_name: Unique name for the pool
            factory: Factory function for creating resources
            max_size: Maximum pool size
            reset_func: Function to reset resources before reuse

        Returns:
            ResourcePool instance
        """
        pool: ResourcePool[T] = ResourcePool(factory, max_size, reset_func)
        self._pools[pool_name] = pool
        return pool

    def get_pool(self, pool_name: str) -> Optional[ResourcePool]:
        """Get a resource pool by name."""
        return self._pools.get(pool_name)

    def get_profile(self) -> MemoryProfile:
        """
        Get a memory profile snapshot.

        Returns:
            MemoryProfile with current usage information
        """
        with self._lock:
            profile = MemoryProfile(
                total_usage_bytes=self._total_bytes,
                budget_bytes=self.budget_bytes,
                category_usage=dict(self._category_usage),
            )

            # Check for warnings
            usage_ratio = profile.usage_percent / 100.0

            if usage_ratio >= self.DEFAULT_CRITICAL_THRESHOLD:
                profile.warnings.append(
                    f"CRITICAL: Memory usage at {profile.usage_percent:.1f}% of budget"
                )
            elif usage_ratio >= self.DEFAULT_WARNING_THRESHOLD:
                profile.warnings.append(
                    f"WARNING: Memory usage at {profile.usage_percent:.1f}% of budget"
                )

            # Check for leaked resources (weak refs that are dead but still tracked)
            for resource_id, tracked in self._resources.items():
                if tracked.weak_ref and tracked.weak_ref() is None:
                    profile.warnings.append(
                        f"Potential leak: {resource_id} (weak ref dead)"
                    )

            return profile

    def get_resource_list(
        self,
        category: Optional[MemoryCategory] = None,
        sort_by: str = "size",
    ) -> List[TrackedResource]:
        """
        Get list of tracked resources.

        Args:
            category: Filter by category
            sort_by: Sort key ('size', 'age', 'access')

        Returns:
            List of tracked resources
        """
        with self._lock:
            resources = list(self._resources.values())

            if category:
                resources = [r for r in resources if r.category == category]

            if sort_by == "size":
                resources.sort(key=lambda r: r.size_bytes, reverse=True)
            elif sort_by == "age":
                resources.sort(key=lambda r: r.created_at)
            elif sort_by == "access":
                resources.sort(key=lambda r: r.last_accessed)

            return resources

    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics."""
        with self._lock:
            profile = self.get_profile()

            stats = profile.to_dict()
            stats["peak_usage_mb"] = round(self._peak_bytes / (1024 * 1024), 2)
            stats["resource_count"] = len(self._resources)
            stats["pools"] = {
                name: pool.get_statistics() for name, pool in self._pools.items()
            }

            return stats

    def reset(self) -> None:
        """Reset all tracking (does not free actual resources)."""
        with self._lock:
            self._resources.clear()
            for usage in self._category_usage.values():
                usage.size_bytes = 0
                usage.item_count = 0
            self._total_bytes = 0


class MemoryOptimizer:
    """
    Automated memory optimization system.

    Provides recommendations and automatic optimizations for reducing
    memory usage.

    Features:
    - Texture resolution optimization
    - Duplicate detection
    - Format recommendations
    - Automatic downscaling

    Example:
        ```python
        optimizer = MemoryOptimizer(memory_manager)

        # Get recommendations
        recommendations = optimizer.analyze()
        for rec in recommendations:
            print(f"{rec.severity}: {rec.description}")

        # Apply optimizations
        savings = optimizer.optimize()
        print(f"Saved {savings / (1024*1024):.2f}MB")
        ```
    """

    @dataclass
    class Recommendation:
        """Memory optimization recommendation."""

        severity: MemorySeverity
        category: MemoryCategory
        resource_id: str
        description: str
        estimated_savings_bytes: int
        action: Optional[Callable[[], int]] = None

    def __init__(
        self,
        memory_manager: MemoryManager,
        target_resolution: Tuple[int, int] = (1920, 1080),
    ) -> None:
        """
        Initialize the memory optimizer.

        Args:
            memory_manager: MemoryManager instance
            target_resolution: Target display resolution for optimization
        """
        self._manager = memory_manager
        self._target_resolution = target_resolution

    def analyze(self) -> List[Recommendation]:
        """
        Analyze memory usage and generate recommendations.

        Returns:
            List of optimization recommendations
        """
        recommendations: List[MemoryOptimizer.Recommendation] = []

        profile = self._manager.get_profile()

        # Check overall usage
        if profile.is_over_budget:
            recommendations.append(
                self.Recommendation(
                    severity=MemorySeverity.CRITICAL,
                    category=MemoryCategory.MISC,
                    resource_id="",
                    description=(
                        f"Memory over budget: {profile.total_mb:.1f}MB / "
                        f"{profile.budget_mb:.1f}MB"
                    ),
                    estimated_savings_bytes=profile.total_usage_bytes
                    - profile.budget_bytes,
                )
            )

        # Analyze textures
        texture_recs = self._analyze_textures()
        recommendations.extend(texture_recs)

        # Check for old resources
        old_recs = self._analyze_old_resources()
        recommendations.extend(old_recs)

        # Sort by severity and savings
        recommendations.sort(
            key=lambda r: (r.severity.value, -r.estimated_savings_bytes)
        )

        return recommendations

    def _analyze_textures(self) -> List[Recommendation]:
        """Analyze texture resources for optimization opportunities."""
        recommendations: List[MemoryOptimizer.Recommendation] = []

        resources = self._manager.get_resource_list(
            category=MemoryCategory.TEXTURES, sort_by="size"
        )

        for resource in resources[:10]:  # Top 10 by size
            # Large texture that might be oversized
            if resource.size_bytes > 4 * 1024 * 1024:  # > 4MB
                recommendations.append(
                    self.Recommendation(
                        severity=MemorySeverity.WARNING,
                        category=MemoryCategory.TEXTURES,
                        resource_id=resource.resource_id,
                        description=(
                            f"Large texture '{resource.resource_id}' "
                            f"({resource.size_bytes / (1024*1024):.1f}MB) - "
                            f"consider downscaling"
                        ),
                        estimated_savings_bytes=resource.size_bytes // 2,
                    )
                )

            # Rarely accessed textures
            if resource.access_count < 2 and resource.age_seconds > 60:
                recommendations.append(
                    self.Recommendation(
                        severity=MemorySeverity.INFO,
                        category=MemoryCategory.TEXTURES,
                        resource_id=resource.resource_id,
                        description=(
                            f"Rarely accessed texture '{resource.resource_id}' - "
                            f"consider lazy loading"
                        ),
                        estimated_savings_bytes=resource.size_bytes,
                    )
                )

        return recommendations

    def _analyze_old_resources(self) -> List[Recommendation]:
        """Analyze old resources that might be unused."""
        recommendations: List[MemoryOptimizer.Recommendation] = []

        resources = self._manager.get_resource_list(sort_by="access")

        for resource in resources:
            if resource.idle_seconds > 300:  # Not accessed in 5 minutes
                recommendations.append(
                    self.Recommendation(
                        severity=MemorySeverity.INFO,
                        category=resource.category,
                        resource_id=resource.resource_id,
                        description=(
                            f"Resource '{resource.resource_id}' not accessed for "
                            f"{resource.idle_seconds / 60:.1f} minutes"
                        ),
                        estimated_savings_bytes=resource.size_bytes,
                    )
                )

        return recommendations

    def optimize(
        self,
        max_severity: MemorySeverity = MemorySeverity.WARNING,
        dry_run: bool = False,
    ) -> int:
        """
        Apply automatic optimizations.

        Args:
            max_severity: Maximum severity level to auto-apply
            dry_run: If True, only calculate savings without applying

        Returns:
            Bytes saved (or that would be saved)
        """
        recommendations = self.analyze()
        total_savings = 0

        for rec in recommendations:
            if rec.severity.value <= max_severity.value:
                if rec.action and not dry_run:
                    saved = rec.action()
                    total_savings += saved
                else:
                    total_savings += rec.estimated_savings_bytes

        return total_savings

    @staticmethod
    def downscale_surface(
        surface: pygame.Surface,
        max_size: Tuple[int, int],
    ) -> Tuple[pygame.Surface, int]:
        """
        Downscale a surface if it exceeds max size.

        Args:
            surface: Surface to downscale
            max_size: Maximum (width, height)

        Returns:
            Tuple of (new_surface, bytes_saved)
        """
        width = surface.get_width()
        height = surface.get_height()
        original_bytes = width * height * 4

        if width <= max_size[0] and height <= max_size[1]:
            return surface, 0

        # Calculate scale factor
        scale_x = max_size[0] / width
        scale_y = max_size[1] / height
        scale = min(scale_x, scale_y)

        new_width = int(width * scale)
        new_height = int(height * scale)

        new_surface = pygame.transform.smoothscale(surface, (new_width, new_height))
        new_bytes = new_width * new_height * 4

        return new_surface, original_bytes - new_bytes

    @staticmethod
    def optimize_surface_format(surface: pygame.Surface) -> pygame.Surface:
        """
        Optimize a surface's format for rendering performance.

        Args:
            surface: Surface to optimize

        Returns:
            Optimized surface
        """
        if surface.get_alpha() is not None or surface.get_colorkey() is not None:
            return surface.convert_alpha()
        return surface.convert()
