#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Container Interface
Core container interface for dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
)

T = TypeVar("T")


class Lifetime(Enum):
    """Service lifetime enumeration."""

    SINGLETON = auto()
    TRANSIENT = auto()
    SCOPED = auto()


class IContainer(ABC):
    """Core container interface for dependency injection."""

    @abstractmethod
    def register(
        self,
        service_type: Union[Type[T], str],
        implementation_type: Optional[Type[T]] = None,
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> "IRegistrationBuilder[T]":
        """Register a service with the container."""
        raise NotImplementedError

    @abstractmethod
    def register_factory(
        self,
        service_type: Union[Type[T], str],
        factory: Callable[[], T],
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> "IRegistrationBuilder[T]":
        """Register a service using a factory function."""
        raise NotImplementedError

    @abstractmethod
    def register_singleton(
        self,
        service_type: Union[Type[T], str],
        implementation: Optional[Union[Type[T], Callable[[], T], T]] = None,
        name: Optional[str] = None,
    ) -> "IRegistrationBuilder[T]":
        """Register a singleton service or factory."""
        raise NotImplementedError

    @abstractmethod
    def resolve(
        self,
        service_type: Union[Type[T], str],
        name: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> T:
        """Resolve a service instance."""
        raise NotImplementedError

    @abstractmethod
    def try_resolve(
        self, service_type: Union[Type[T], str], name: Optional[str] = None
    ) -> Optional[T]:
        """Try to resolve a service, return None if not found."""
        raise NotImplementedError

    @abstractmethod
    def resolve_all(self, service_type: Union[Type[T], str]) -> List[T]:
        """Resolve all registered implementations of a service."""
        raise NotImplementedError

    @abstractmethod
    def is_registered(
        self, service_type: Union[Type[T], str], name: Optional[str] = None
    ) -> bool:
        """Check if a service is registered."""
        raise NotImplementedError

    @abstractmethod
    def create_child_container(self, name: str) -> "IContainer":
        """Create a child container with hierarchical resolution."""
        raise NotImplementedError

    @abstractmethod
    def create_scope(self, scope_id: Optional[str] = None) -> "ILifetimeScope":
        """Create a new lifetime scope."""
        raise NotImplementedError

    @abstractmethod
    def dispose_scope(self, scope_id: str) -> None:
        """Dispose of a lifetime scope."""
        raise NotImplementedError


# Forward declaration to avoid circular imports
if TYPE_CHECKING:
    from .i_lifetime_manager import ILifetimeScope
    from .i_registration_builder import IRegistrationBuilder
