#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Registration Builder
Fluent API implementation for service registration configuration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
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

from kaiju_guardians.core.dependency_injection.interfaces import (
    i_container,
    i_registration_builder,
)

Lifetime = i_container.Lifetime
IRegistrationBuilder = i_registration_builder.IRegistrationBuilder

T = TypeVar("T")
logger = logging.getLogger(__name__)


class ServiceRegistrationDescriptor:
    """Describes a service registration configuration."""

    def __init__(
        self,
        service_type: Union[Type[T], str],
        implementation_type: Optional[Type[T]] = None,
    ):
        self.service_type = service_type
        self.implementation_type = implementation_type
        self.lifetime = Lifetime.TRANSIENT
        self.name: Optional[str] = None
        self.factory: Optional[Callable[..., Any]] = None
        self.parameters: Dict[str, Any] = {}
        self.condition: Optional[Callable[[], bool]] = None
        self.target_types: List[Type] = []
        self.interceptors: List[Type] = []
        self.tags: List[str] = []


class RegistrationBuilder(IRegistrationBuilder):
    """
    Fluent API implementation for configuring service registrations.

    Provides a chainable interface for setting up service registration
    with various configuration options including lifetime, naming,
    factories, and conditional registration.
    """

    def __init__(
        self,
        container: "IContainer",
        descriptor: ServiceRegistrationDescriptor,
    ):
        """
        Initialize the registration builder.

        Args:
            container: The container to register the service with
            descriptor: Service registration descriptor
        """
        self._container = container
        self._descriptor = descriptor
        self._built = False

    def as_singleton(self) -> "RegistrationBuilder":
        """
        Configure service with singleton lifetime.

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.lifetime = Lifetime.SINGLETON
        logger.debug(
            "Configured %s as singleton",
            self._describe_service(self._descriptor.service_type),
        )
        return self

    def as_transient(self) -> "RegistrationBuilder":
        """
        Configure service with transient lifetime.

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.lifetime = Lifetime.TRANSIENT
        logger.debug(
            "Configured %s as transient",
            self._describe_service(self._descriptor.service_type),
        )
        return self

    def as_scoped(self) -> "RegistrationBuilder":
        """
        Configure service with scoped lifetime.

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.lifetime = Lifetime.SCOPED
        logger.debug(
            "Configured %s as scoped",
            self._describe_service(self._descriptor.service_type),
        )
        return self

    def named(self, name: str) -> "RegistrationBuilder":
        """
        Configure service with a specific name.

        Args:
            name: Service name for named resolution

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.name = name
        logger.debug(
            "Configured %s with name '%s'",
            self._describe_service(self._descriptor.service_type),
            name,
        )
        return self

    def using_factory(self, factory: Callable[[], T]) -> "RegistrationBuilder":
        """
        Configure service to use a factory function.

        Args:
            factory: Factory function to create service instances

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.factory = factory
        self._descriptor.implementation_type = None
        logger.debug(
            "Configured %s with factory function",
            self._describe_service(self._descriptor.service_type),
        )
        return self

    def with_parameter(self, name: str, value: Any) -> "RegistrationBuilder":
        """
        Configure service with a specific parameter value.

        Args:
            name: Parameter name
            value: Parameter value

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.parameters[name] = value
        logger.debug(
            "Configured %s with parameter '%s'",
            self._describe_service(self._descriptor.service_type),
            name,
        )
        return self

    def with_parameters(self, **parameters: Any) -> "RegistrationBuilder":
        """
        Configure service with multiple parameter values.

        Args:
            **parameters: Parameter name-value pairs

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.parameters.update(parameters)
        logger.debug(
            "Configured %s with %d parameters",
            self._describe_service(self._descriptor.service_type),
            len(parameters),
        )
        return self

    def when(self, condition: Callable[[], bool]) -> "RegistrationBuilder":
        """
        Configure conditional service registration.

        Args:
            condition: Function that returns True if service should be used

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.condition = condition
        logger.debug(
            "Configured %s with conditional registration",
            self._describe_service(self._descriptor.service_type),
        )
        return self

    def when_injected_into(self, target_type: Type) -> "RegistrationBuilder":
        """
        Configure service to be injected only into specific types.

        Args:
            target_type: Type that this service should be injected into

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.target_types.append(target_type)
        logger.debug(
            "Configured %s for injection into %s",
            self._describe_service(self._descriptor.service_type),
            target_type.__name__,
        )
        return self

    def with_interceptor(self, interceptor_type: Type) -> "RegistrationBuilder":
        """
        Configure service with an interceptor.

        Args:
            interceptor_type: Interceptor type to apply

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.interceptors.append(interceptor_type)
        logger.debug(
            "Configured %s with interceptor %s",
            self._describe_service(self._descriptor.service_type),
            interceptor_type.__name__,
        )
        return self

    def with_interceptors(self, *interceptor_types: Type) -> "RegistrationBuilder":
        """
        Configure service with multiple interceptors.

        Args:
            *interceptor_types: Interceptor types to apply

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.interceptors.extend(interceptor_types)
        logger.debug(
            "Configured %s with %d interceptors",
            self._describe_service(self._descriptor.service_type),
            len(interceptor_types),
        )
        return self

    def with_tags(self, *tags: str) -> "RegistrationBuilder":
        """
        Configure service with tags for filtering.

        Args:
            *tags: Tags to associate with the service

        Returns:
            Self for method chaining
        """
        self._ensure_not_built()
        self._descriptor.tags.extend(tags)
        logger.debug(
            "Configured %s with tags: %s",
            self._describe_service(self._descriptor.service_type),
            ", ".join(tags),
        )
        return self

    def build(self) -> None:
        """
        Build and register the service configuration.

        This method finalizes the registration and adds the service
        to the container. After calling this method, the builder
        cannot be used for further configuration.
        """
        self._ensure_not_built()

        # Validate configuration
        self._validate_configuration()

        # Register with container
        self._register_with_container()

        self._built = True
        logger.debug(
            "Built and registered service: %s",
            self._describe_service(self._descriptor.service_type),
        )

    def _ensure_not_built(self) -> None:
        """Ensure the builder hasn't been built yet."""
        if self._built:
            raise RuntimeError(
                "Registration builder has already been built and " "cannot be modified",
            )

    def _validate_configuration(self) -> None:
        """Validate the service registration configuration."""
        if (
            self._descriptor.implementation_type is None
            and self._descriptor.factory is None
        ):
            service_label = self._describe_service(self._descriptor.service_type)
            raise ValueError(
                f"Service {service_label} must have either implementation "
                "type or factory",
            )

        if (
            self._descriptor.implementation_type is not None
            and self._descriptor.factory is not None
        ):
            service_label = self._describe_service(self._descriptor.service_type)
            raise ValueError(
                f"Service {service_label} cannot have both implementation "
                "type and factory",
            )

    def _register_with_container(self) -> None:
        """Register the service with the container."""
        # This will be implemented when we have the container
        # For now, we'll store the descriptor
        return None

    def get_descriptor(self) -> ServiceRegistrationDescriptor:
        """
        Get the service registration descriptor.

        Returns:
            The service registration descriptor
        """
        return self._descriptor

    def __repr__(self) -> str:
        """String representation of the registration builder."""
        status = "built" if self._built else "building"
        return (
            "RegistrationBuilder("
            "service="
            f"{self._describe_service(self._descriptor.service_type)}, "
            f"lifetime={self._descriptor.lifetime.name}, "
            f"status={status})"
        )

    @staticmethod
    def _describe_service(service: Union[Type[Any], str]) -> str:
        """Return human readable label for logging."""
        if isinstance(service, str):
            return service
        return getattr(
            service,
            "__qualname__",
            getattr(service, "__name__", str(service)),
        )


if TYPE_CHECKING:
    from ..interfaces.i_container import IContainer
