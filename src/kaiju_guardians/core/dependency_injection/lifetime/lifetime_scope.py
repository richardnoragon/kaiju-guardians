#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Lifetime Scope
Implementation of service lifetime scope management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import logging
from threading import RLock
from typing import Dict, Any, Callable
from ..interfaces.i_lifetime_manager import ILifetimeScope

logger = logging.getLogger(__name__)


class LifetimeScope(ILifetimeScope):
    """
    Manages scoped service instances with automatic cleanup.

    Provides isolated service instances that are shared within a specific
    scope (e.g., per game session, per level, per thread) and automatically
    disposed when the scope ends.
    """

    def __init__(self, scope_id: str):
        """
        Initialize a new lifetime scope.

        Args:
            scope_id: Unique identifier for this scope
        """
        self._scope_id = scope_id
        self._instances: Dict[str, Any] = {}
        self._disposed = False
        self._lock = RLock()
        self._creation_time = time.time()

        logger.debug(f"Created lifetime scope: {self._scope_id}")

    def get_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """
        Get or create a scoped service instance.

        Args:
            key: Unique key for the service instance
            factory: Factory function to create the service if not cached

        Returns:
            The scoped service instance

        Raises:
            RuntimeError: If the scope has been disposed
        """
        if self._disposed:
            raise RuntimeError(f"Cannot access disposed scope: {self._scope_id}")

        with self._lock:
            if key not in self._instances:
                logger.debug(
                    f"Creating scoped instance '{key}' in scope {self._scope_id}"
                )
                self._instances[key] = factory()

            return self._instances[key]

    def dispose(self) -> None:
        """
        Dispose of all scoped services and clean up resources.

        Calls dispose() method on any services that implement it.
        Marks the scope as disposed to prevent further use.
        """
        if self._disposed:
            return

        with self._lock:
            logger.debug(f"Disposing lifetime scope: {self._scope_id}")

            # Dispose services in reverse creation order
            for key, instance in reversed(list(self._instances.items())):
                try:
                    if hasattr(instance, "dispose") and callable(
                        getattr(instance, "dispose")
                    ):
                        instance.dispose()
                        logger.debug(f"Disposed scoped service: {key}")
                except Exception as e:
                    logger.error(f"Error disposing scoped service {key}: {e}")

            self._instances.clear()
            self._disposed = True

            scope_lifetime = time.time() - self._creation_time
            logger.debug(
                f"Scope {self._scope_id} disposed after "
                f"{scope_lifetime:.2f} seconds"
            )

    @property
    def scope_id(self) -> str:
        """Get the unique identifier for this scope."""
        return self._scope_id

    @property
    def is_disposed(self) -> bool:
        """Check if this scope has been disposed."""
        return self._disposed

    def get_instance_count(self) -> int:
        """Get the number of instances in this scope."""
        with self._lock:
            return len(self._instances)

    def get_instance_keys(self) -> list:
        """Get all instance keys in this scope."""
        with self._lock:
            return list(self._instances.keys())

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit with automatic disposal."""
        self.dispose()

    def __repr__(self) -> str:
        """String representation of the scope."""
        status = "disposed" if self._disposed else "active"
        instance_count = len(self._instances) if not self._disposed else 0
        return (
            f"LifetimeScope(id='{self._scope_id}', "
            f"status={status}, instances={instance_count})"
        )
