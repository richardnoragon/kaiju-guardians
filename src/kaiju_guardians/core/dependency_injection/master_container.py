#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Master Container
Main dependency injection container implementation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import inspect
import logging
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, get_type_hints

from .builders.registration_builder import (
    RegistrationBuilder,
    ServiceRegistrationDescriptor,
)
from .exceptions import (
    CircularDependencyException,
    ServiceNotFoundException,
    ServiceResolutionException,
)
from .interfaces.i_container import IContainer, Lifetime
from .interfaces.i_lifetime_manager import ILifetimeScope
from .interfaces.i_registration_builder import IRegistrationBuilder
from .lifetime.lifetime_manager import LifetimeManager

# pylint: disable=line-too-long


T = TypeVar("T")
logger = logging.getLogger(__name__)


class MasterContainer(IContainer):
    """
    Main dependency injection container with comprehensive features.

    Provides comprehensive dependency injection with:
    - Fluent registration API
    - Hierarchical container support
    - Multiple lifetime scopes
    - Circular dependency detection
    - Performance optimization
    """

    def __init__(self, name: str = "master"):
        """
        Initialize the master container.

        Args:
            name: Container name for identification
        """
        self._name = name
        self._lifetime_manager = LifetimeManager()
        self._child_containers: Dict[str, IContainer] = {}
        self._parent_container: Optional[IContainer] = None

        # Circular dependency detection
        self._resolution_stack: Dict[int, List[Type]] = {}
        self._resolution_lock = threading.RLock()

        # Performance monitoring
        self._resolution_count = 0
        self._resolution_times: List[float] = []
        self._stats_lock = threading.RLock()

        # Service descriptors for fluent API
        self._service_descriptors: Dict[str, ServiceRegistrationDescriptor] = {}

        logger.info(f"MasterContainer '{name}' initialized")

        self._register_core_services()

    def register(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> IRegistrationBuilder:
        """
        Register a service with the container using fluent API.

        Args:
            service_type: The interface or base type being registered
            implementation_type: The concrete implementation class
            lifetime: Service lifetime management strategy
            name: Optional string identifier for named registration

        Returns:
            Registration builder for fluent configuration
        """
        if implementation_type is None:
            implementation_type = service_type

        descriptor = ServiceRegistrationDescriptor(
            service_type=service_type, implementation_type=implementation_type
        )
        descriptor.lifetime = lifetime
        descriptor.name = name

        builder = RegistrationBuilder(self, descriptor)

        # Auto-build if no fluent configuration is expected
        self._register_descriptor(descriptor)

        logger.debug(
            f"Registered {service_type.__name__} -> "
            f"{implementation_type.__name__} ({lifetime.name})"
        )

        return builder

    def register_factory(
        self,
        service_type: Type[T],
        factory: Callable[[], T],
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None,
    ) -> IRegistrationBuilder:
        """
        Register a service using a factory function.

        Args:
            service_type: The interface or base type being registered
            factory: Factory function to create service instances
            lifetime: Service lifetime management strategy
            name: Optional string identifier for named registration

        Returns:
            Registration builder for fluent configuration
        """
        descriptor = ServiceRegistrationDescriptor(
            service_type=service_type, implementation_type=None
        )
        descriptor.factory = factory
        descriptor.lifetime = lifetime
        descriptor.name = name

        builder = RegistrationBuilder(self, descriptor)

        # Auto-build factory registration
        self._register_descriptor(descriptor)

        logger.debug(
            f"Registered factory for {service_type.__name__} " f"({lifetime.name})"
        )

        return builder

    def resolve(
        self,
        service_type: Type[T],
        name: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> T:
        """
        Resolve a service instance with circular dependency detection.

        Args:
            service_type: The type of service to resolve
            name: Optional service name for named resolution
            parameters: Optional parameters for service creation

        Returns:
            An instance of the requested service type

        Raises:
            ServiceNotFoundException: If service is not registered
            CircularDependencyException: If circular dependencies detected
        """
        start_time = time.perf_counter_ns()

        try:
            # Get current thread ID for circular dependency detection
            thread_id = threading.get_ident()

            # Check for circular dependencies
            with self._resolution_lock:
                if thread_id not in self._resolution_stack:
                    self._resolution_stack[thread_id] = []

                if service_type in self._resolution_stack[thread_id]:
                    chain = self._resolution_stack[thread_id] + [service_type]
                    raise CircularDependencyException(chain)

                self._resolution_stack[thread_id].append(service_type)

            try:
                # Resolve the service
                instance = self._resolve_internal(service_type, name, parameters)

                # Update performance statistics
                resolution_time = time.perf_counter_ns() - start_time
                with self._stats_lock:
                    self._resolution_count += 1
                    self._resolution_times.append(resolution_time)
                    # Keep only last 1000 resolution times
                    if len(self._resolution_times) > 1000:
                        self._resolution_times.pop(0)

                return instance

            finally:
                # Clean up circular dependency detection stack
                with self._resolution_lock:
                    if (
                        thread_id in self._resolution_stack
                        and self._resolution_stack[thread_id]
                    ):
                        self._resolution_stack[thread_id].pop()
                        if not self._resolution_stack[thread_id]:
                            del self._resolution_stack[thread_id]

        except Exception as e:
            logger.error(f"Failed to resolve {service_type.__name__}: {e}")
            raise

    def try_resolve(
        self, service_type: Type[T], name: Optional[str] = None
    ) -> Optional[T]:
        """
        Try to resolve a service, return None if not found.

        Args:
            service_type: The type of service to resolve
            name: Optional service name for named resolution

        Returns:
            Service instance or None if not found
        """
        try:
            return self.resolve(service_type, name)
        except ServiceNotFoundException:
            return None

    def resolve_all(self, service_type: Type[T]) -> List[T]:
        """
        Resolve all registered implementations of a service.

        Args:
            service_type: The type of service to resolve

        Returns:
            List of all registered implementations
        """
        # This would need to be implemented with multiple registrations
        # For now, return single instance in list
        try:
            instance = self.resolve(service_type)
            return [instance]
        except ServiceNotFoundException:
            return []

    def is_registered(self, service_type: Type[T], name: Optional[str] = None) -> bool:
        """
        Check if a service is registered.

        Args:
            service_type: The type of service to check
            name: Optional service name

        Returns:
            True if service is registered, False otherwise
        """
        key = self._get_service_key(service_type, name)
        return key in self._service_descriptors

    def create_child_container(self, name: str) -> IContainer:
        """
        Create a child container with hierarchical resolution.

        Args:
            name: Name for the child container

        Returns:
            New child container instance
        """
        child = MasterContainer(name)
        child._parent_container = self
        self._child_containers[name] = child

        logger.debug(f"Created child container: {name}")
        return child

    def create_scope(self, scope_id: Optional[str] = None) -> ILifetimeScope:
        """
        Create a new lifetime scope.

        Args:
            scope_id: Optional scope identifier

        Returns:
            New lifetime scope
        """
        return self._lifetime_manager.create_scope(scope_id)

    def dispose_scope(self, scope_id: str) -> None:
        """
        Dispose of a lifetime scope.

        Args:
            scope_id: Scope identifier to dispose
        """
        self._lifetime_manager.dispose_scope(scope_id)

    def _resolve_internal(
        self,
        service_type: Type[T],
        name: Optional[str],
        parameters: Optional[Dict[str, Any]],
    ) -> T:
        """
        Internal resolution logic with fallback to parent container.

        Args:
            service_type: The type of service to resolve
            name: Optional service name
            parameters: Optional parameters

        Returns:
            Service instance
        """
        key = self._get_service_key(service_type, name)

        # Try local resolution first
        if key in self._service_descriptors:
            descriptor = self._service_descriptors[key]
            return self._create_instance(descriptor, parameters)

        # Try parent container
        if self._parent_container:
            return self._parent_container.resolve(service_type, name, parameters)

        # Service not found
        raise ServiceNotFoundException(service_type, self._name)

    def _create_instance(
        self,
        descriptor: ServiceRegistrationDescriptor,
        parameters: Optional[Dict[str, Any]],
    ) -> Any:
        """
        Create service instance based on descriptor configuration.

        Args:
            descriptor: Service registration descriptor
            parameters: Optional parameters

        Returns:
            Service instance
        """
        # Create factory function
        if descriptor.factory:
            factory = descriptor.factory
        else:
            factory = self._create_constructor_factory(descriptor, parameters)

        # Get instance through lifetime manager
        key = self._get_service_key(descriptor.service_type, descriptor.name)

        if descriptor.lifetime == Lifetime.SINGLETON:
            return self._lifetime_manager.get_singleton_instance(key, factory)
        elif descriptor.lifetime == Lifetime.SCOPED:
            return self._lifetime_manager.get_scoped_instance(key, factory)
        else:  # TRANSIENT
            return self._lifetime_manager.get_transient_instance(factory)

    def _create_constructor_factory(
        self,
        descriptor: ServiceRegistrationDescriptor,
        parameters: Optional[Dict[str, Any]],
    ) -> Callable:
        """
        Create factory function for constructor injection.

        Args:
            descriptor: Service registration descriptor
            parameters: Optional parameters

        Returns:
            Factory function
        """
        implementation_type = descriptor.implementation_type
        if not implementation_type:
            raise ServiceResolutionException(
                f"No implementation type for " f"{descriptor.service_type.__name__}"
            )

        def factory():
            # Get constructor signature
            constructor = implementation_type.__init__
            signature = inspect.signature(constructor)
            type_hints = get_type_hints(constructor)

            kwargs = {}

            # Resolve dependencies
            for param_name, param in signature.parameters.items():
                if param_name == "self":
                    continue

                # Check for parameter override
                if parameters and param_name in parameters:
                    kwargs[param_name] = parameters[param_name]
                    continue

                # Check descriptor parameters
                if param_name in descriptor.parameters:
                    kwargs[param_name] = descriptor.parameters[param_name]
                    continue

                # Try to resolve dependency
                param_type = type_hints.get(param_name, param.annotation)
                if param_type != inspect.Parameter.empty:
                    try:
                        dependency = self.resolve(param_type)
                        kwargs[param_name] = dependency
                    except ServiceNotFoundException:
                        if param.default != inspect.Parameter.empty:
                            kwargs[param_name] = param.default
                        else:
                            raise ServiceNotFoundException(
                                param_type,
                                f"dependency of " f"{implementation_type.__name__}",
                            )

            return implementation_type(**kwargs)

        return factory

    def _register_descriptor(self, descriptor: ServiceRegistrationDescriptor) -> None:
        """
        Register service descriptor with the container.

        Args:
            descriptor: Service registration descriptor
        """
        key = self._get_service_key(descriptor.service_type, descriptor.name)
        self._service_descriptors[key] = descriptor

    def _get_service_key(self, service_type: Type, name: Optional[str]) -> str:
        """
        Generate unique key for service registration.

        Args:
            service_type: Service type
            name: Optional service name

        Returns:
            Unique service key
        """
        base_key = f"{service_type.__module__}.{service_type.__name__}"
        if name:
            return f"{base_key}#{name}"
        return base_key

    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics for the container.

        Returns:
            Dictionary containing performance metrics
        """
        with self._stats_lock:
            avg_time = (
                sum(self._resolution_times) / len(self._resolution_times)
                if self._resolution_times
                else 0.0
            )

            return {
                "container_name": self._name,
                "resolution_count": self._resolution_count,
                "average_resolution_time_ns": avg_time,
                "registered_services": len(self._service_descriptors),
                "child_containers": len(self._child_containers),
                "active_scopes": self._lifetime_manager.get_active_scopes(),
                "singleton_count": self._lifetime_manager.get_singleton_count(),
            }

    def get_registered_services(self) -> List[str]:
        """
        Get list of all registered service types.

        Returns:
            List of registered service type names
        """
        return [
            descriptor.service_type.__name__
            for descriptor in self._service_descriptors.values()
        ]

    def __repr__(self) -> str:
        """String representation of the container."""
        return (
            f"MasterContainer(name='{self._name}', "
            f"services={len(self._service_descriptors)}, "
            f"children={len(self._child_containers)})"
        )

    def _register_core_services(self) -> None:
        """Register foundational services that ship with the container."""

        # Local import to avoid circular dependency during module import.
        from ..artifacts import ArtifactHelper

        if not self.is_registered(ArtifactHelper):
            self.register(ArtifactHelper, ArtifactHelper, lifetime=Lifetime.SINGLETON)
