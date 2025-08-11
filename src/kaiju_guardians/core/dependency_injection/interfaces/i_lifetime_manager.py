#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Lifetime Manager Interface
Interface for managing service instance lifecycles.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, Callable


class ILifetimeScope(ABC):
    """Interface for lifetime scope management."""

    @abstractmethod
    def get_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """Get or create instance within this scope."""
        pass

    @abstractmethod
    def dispose(self) -> None:
        """Dispose all instances in this scope."""
        pass

    @property
    @abstractmethod
    def scope_id(self) -> str:
        """Get the unique identifier for this scope."""
        pass

    @property
    @abstractmethod
    def is_disposed(self) -> bool:
        """Check if this scope has been disposed."""
        pass


class ILifetimeManager(ABC):
    """Interface for managing service instance lifecycles."""

    @abstractmethod
    def get_singleton_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """Get or create singleton instance."""
        pass

    @abstractmethod
    def get_scoped_instance(
        self, key: str, factory: Callable[[], Any], scope_id: Optional[str] = None
    ) -> Any:
        """Get or create scoped instance."""
        pass

    @abstractmethod
    def get_transient_instance(self, factory: Callable[[], Any]) -> Any:
        """Create new transient instance."""
        pass

    @abstractmethod
    def create_scope(self, scope_id: Optional[str] = None) -> ILifetimeScope:
        """Create a new lifetime scope."""
        pass

    @abstractmethod
    def dispose_scope(self, scope_id: str) -> None:
        """Dispose of a lifetime scope and its instances."""
        pass

    @abstractmethod
    def get_active_scopes(self) -> int:
        """Get the number of active scopes."""
        pass
