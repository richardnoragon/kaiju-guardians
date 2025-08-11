#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Lifetime Manager
Implementation of service instance lifecycle management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import logging
from threading import RLock
from typing import Dict, Any, Callable, Optional
from ..interfaces.i_lifetime_manager import ILifetimeManager, ILifetimeScope
from .lifetime_scope import LifetimeScope

logger = logging.getLogger(__name__)


class LifetimeManager(ILifetimeManager):
    """
    Manages service instance lifecycles with support for singleton,
    transient, and scoped lifetimes.

    Provides thread-safe instance management with automatic cleanup
    and performance optimization for game development scenarios.
    """

    def __init__(self):
        """Initialize the lifetime manager."""
        self._singletons: Dict[str, Any] = {}
        self._scopes: Dict[str, ILifetimeScope] = {}
        self._lock = RLock()
        self._singleton_creation_times: Dict[str, float] = {}

        logger.debug("LifetimeManager initialized")

    def get_singleton_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """
        Get or create singleton instance with thread-safe lazy initialization.

        Args:
            key: Unique key for the singleton instance
            factory: Factory function to create the instance if not cached

        Returns:
            The singleton instance
        """
        # Fast path: check if singleton already exists (lock-free read)
        if key in self._singletons:
            return self._singletons[key]

        # Slow path: create singleton with double-checked locking
        with self._lock:
            if key not in self._singletons:
                logger.debug(f"Creating singleton instance: {key}")
                start_time = time.perf_counter()

                instance = factory()
                self._singletons[key] = instance

                creation_time = time.perf_counter() - start_time
                self._singleton_creation_times[key] = creation_time

                logger.debug(f"Singleton '{key}' created in {creation_time*1000:.2f}ms")

            return self._singletons[key]

    def get_scoped_instance(
        self, key: str, factory: Callable[[], Any], scope_id: Optional[str] = None
    ) -> Any:
        """
        Get or create scoped instance within the specified scope.

        Args:
            key: Unique key for the scoped instance
            factory: Factory function to create the instance if not cached
            scope_id: Scope identifier (uses default if None)

        Returns:
            The scoped instance

        Raises:
            RuntimeError: If no scope is available
        """
        if scope_id is None:
            scope_id = "default"

        with self._lock:
            if scope_id not in self._scopes:
                raise RuntimeError(
                    f"Scoped service '{key}' requires an active scope " f"'{scope_id}'"
                )

            scope = self._scopes[scope_id]
            return scope.get_instance(key, factory)

    def get_transient_instance(self, factory: Callable[[], Any]) -> Any:
        """
        Create new transient instance (no caching).

        Args:
            factory: Factory function to create the instance

        Returns:
            A new instance
        """
        return factory()

    def create_scope(self, scope_id: Optional[str] = None) -> ILifetimeScope:
        """
        Create a new lifetime scope for scoped service management.

        Args:
            scope_id: Optional identifier for the scope

        Returns:
            A new LifetimeScope instance
        """
        if scope_id is None:
            scope_id = f"scope_{id(object())}"

        scope = LifetimeScope(scope_id)

        with self._lock:
            self._scopes[scope_id] = scope

        logger.debug(f"Created lifetime scope: {scope_id}")
        return scope

    def dispose_scope(self, scope_id: str) -> None:
        """
        Dispose of a lifetime scope and clean up resources.

        Args:
            scope_id: The scope identifier to dispose
        """
        with self._lock:
            if scope_id in self._scopes:
                scope = self._scopes[scope_id]
                scope.dispose()
                del self._scopes[scope_id]

                logger.debug(f"Disposed lifetime scope: {scope_id}")
            else:
                logger.warning(f"Scope '{scope_id}' not found for disposal")

    def get_active_scopes(self) -> int:
        """
        Get the number of active scopes.

        Returns:
            Number of active scopes
        """
        with self._lock:
            return len(self._scopes)

    def get_singleton_count(self) -> int:
        """
        Get the number of singleton instances.

        Returns:
            Number of singleton instances
        """
        with self._lock:
            return len(self._singletons)

    def get_singleton_keys(self) -> list:
        """
        Get all singleton instance keys.

        Returns:
            List of singleton keys
        """
        with self._lock:
            return list(self._singletons.keys())

    def get_scope_keys(self) -> list:
        """
        Get all active scope identifiers.

        Returns:
            List of scope identifiers
        """
        with self._lock:
            return list(self._scopes.keys())

    def clear_singletons(self) -> None:
        """
        Clear all singleton instances (for testing purposes).

        Warning: This should only be used in test scenarios.
        """
        with self._lock:
            # Dispose singletons that support it
            for key, instance in self._singletons.items():
                try:
                    if hasattr(instance, "dispose") and callable(
                        getattr(instance, "dispose")
                    ):
                        instance.dispose()
                        logger.debug(f"Disposed singleton: {key}")
                except Exception as e:
                    logger.error(f"Error disposing singleton {key}: {e}")

            self._singletons.clear()
            self._singleton_creation_times.clear()
            logger.debug("All singletons cleared")

    def dispose_all_scopes(self) -> None:
        """
        Dispose of all active scopes.

        Warning: This should only be used during shutdown.
        """
        with self._lock:
            scope_ids = list(self._scopes.keys())
            for scope_id in scope_ids:
                self.dispose_scope(scope_id)

            logger.debug("All scopes disposed")

    def get_performance_stats(self) -> dict:
        """
        Get performance statistics for lifetime management.

        Returns:
            Dictionary containing performance metrics
        """
        with self._lock:
            total_creation_time = sum(self._singleton_creation_times.values())
            avg_creation_time = (
                total_creation_time / len(self._singleton_creation_times)
                if self._singleton_creation_times
                else 0.0
            )

            return {
                "singleton_count": len(self._singletons),
                "active_scopes": len(self._scopes),
                "total_singleton_creation_time": total_creation_time,
                "average_singleton_creation_time": avg_creation_time,
                "singleton_keys": list(self._singletons.keys()),
                "scope_keys": list(self._scopes.keys()),
            }

    def __repr__(self) -> str:
        """String representation of the lifetime manager."""
        return (
            f"LifetimeManager(singletons={len(self._singletons)}, "
            f"scopes={len(self._scopes)})"
        )
