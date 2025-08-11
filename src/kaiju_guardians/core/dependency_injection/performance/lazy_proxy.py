#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Lazy Proxy
Lazy loading implementation for expensive dependencies.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import threading
import logging
from typing import TypeVar, Generic, Callable, Any, Optional

T = TypeVar("T")
logger = logging.getLogger(__name__)


class LazyProxy(Generic[T]):
    """
    Lazy loading proxy for expensive dependencies.

    Provides transparent lazy initialization of expensive services,
    creating the actual instance only when first accessed.
    Thread-safe implementation ensures only one instance is created
    even under high concurrency.
    """

    def __init__(self, factory: Callable[[], T], service_type: type):
        """
        Initialize the lazy proxy.

        Args:
            factory: Factory function to create the service instance
            service_type: Type of the service for debugging
        """
        self._factory = factory
        self._service_type = service_type
        self._instance: Optional[T] = None
        self._created = False
        self._lock = threading.Lock()

        logger.debug(f"Created lazy proxy for {service_type.__name__}")

    @property
    def value(self) -> T:
        """
        Get the actual instance, creating it if necessary.

        Uses double-checked locking pattern for thread-safe
        lazy initialization.

        Returns:
            The actual service instance
        """
        if not self._created:
            with self._lock:
                if not self._created:
                    logger.debug(
                        f"Lazy-creating instance of {self._service_type.__name__}"
                    )
                    self._instance = self._factory()
                    self._created = True

        return self._instance

    @property
    def is_created(self) -> bool:
        """
        Check if the instance has been created.

        Returns:
            True if instance has been created, False otherwise
        """
        return self._created

    def __getattr__(self, name: str) -> Any:
        """
        Proxy attribute access to the actual instance.

        Args:
            name: Attribute name

        Returns:
            Attribute value from the actual instance
        """
        return getattr(self.value, name)

    def __call__(self, *args, **kwargs) -> Any:
        """
        Proxy method calls to the actual instance.

        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Result from calling the actual instance
        """
        return self.value(*args, **kwargs)

    def __str__(self) -> str:
        """String representation of the proxy."""
        if self._created:
            return f"LazyProxy({self._service_type.__name__}, created)"
        else:
            return f"LazyProxy({self._service_type.__name__}, not created)"

    def __repr__(self) -> str:
        """Detailed string representation of the proxy."""
        return self.__str__()


class Lazy(Generic[T]):
    """
    Generic lazy wrapper for dependency injection.

    Provides a clean interface for lazy dependencies in constructors
    and other injection scenarios.

    Example:
        @injectable
        class ExpensiveService:
            def __init__(self, lazy_dependency: Lazy[IExpensiveDependency]):
                self._lazy_dependency = lazy_dependency

            def use_dependency(self):
                # Dependency is created only when accessed
                return self._lazy_dependency.value.do_something()
    """

    def __init__(self, proxy: LazyProxy[T]):
        """
        Initialize the lazy wrapper.

        Args:
            proxy: The lazy proxy instance
        """
        self._proxy = proxy

    @property
    def value(self) -> T:
        """
        Get the actual instance.

        Returns:
            The actual service instance
        """
        return self._proxy.value

    @property
    def is_created(self) -> bool:
        """
        Check if the instance has been created.

        Returns:
            True if instance has been created, False otherwise
        """
        return self._proxy.is_created

    def __str__(self) -> str:
        """String representation of the lazy wrapper."""
        return f"Lazy({self._proxy})"

    def __repr__(self) -> str:
        """Detailed string representation of the lazy wrapper."""
        return self.__str__()


def create_lazy_proxy(factory: Callable[[], T], service_type: type) -> Lazy[T]:
    """
    Create a lazy proxy for a service.

    Args:
        factory: Factory function to create the service
        service_type: Type of the service

    Returns:
        Lazy wrapper for the service
    """
    proxy = LazyProxy(factory, service_type)
    return Lazy(proxy)


class LazyFactory:
    """
    Factory for creating lazy dependencies.

    Provides utilities for creating lazy proxies and integrating
    with dependency injection containers.
    """

    @staticmethod
    def create_lazy(factory: Callable[[], T], service_type: type) -> Lazy[T]:
        """
        Create a lazy dependency.

        Args:
            factory: Factory function to create the service
            service_type: Type of the service

        Returns:
            Lazy wrapper for the service
        """
        return create_lazy_proxy(factory, service_type)

    @staticmethod
    def is_lazy_type(service_type: type) -> bool:
        """
        Check if a type is a lazy type.

        Args:
            service_type: Type to check

        Returns:
            True if the type is Lazy[T], False otherwise
        """
        return hasattr(service_type, "__origin__") and service_type.__origin__ is Lazy

    @staticmethod
    def get_lazy_inner_type(lazy_type: type) -> type:
        """
        Get the inner type from a Lazy[T] type.

        Args:
            lazy_type: Lazy type to extract from

        Returns:
            The inner type T from Lazy[T]
        """
        if LazyFactory.is_lazy_type(lazy_type):
            return lazy_type.__args__[0]
        return lazy_type


class LazyServiceResolver:
    """
    Resolver for lazy services in dependency injection.

    Integrates with containers to provide lazy resolution
    of expensive dependencies.
    """

    def __init__(self, container):
        """
        Initialize the lazy service resolver.

        Args:
            container: The dependency injection container
        """
        self._container = container

    def resolve_lazy(self, service_type: type) -> Lazy:
        """
        Resolve a lazy dependency.

        Args:
            service_type: The service type to resolve lazily

        Returns:
            Lazy wrapper for the service
        """

        def factory():
            return self._container.resolve(service_type)

        return create_lazy_proxy(factory, service_type)

    def can_resolve_lazy(self, service_type: type) -> bool:
        """
        Check if a service can be resolved lazily.

        Args:
            service_type: Service type to check

        Returns:
            True if service can be resolved lazily
        """
        if LazyFactory.is_lazy_type(service_type):
            inner_type = LazyFactory.get_lazy_inner_type(service_type)
            return self._container.is_registered(inner_type)
        return False
