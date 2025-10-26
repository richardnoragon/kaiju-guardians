#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Dependency Injection Exceptions
Custom exceptions for the dependency injection system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""


class DIException(Exception):
    """Base exception for dependency injection system."""


def _format_service_identifier(service) -> str:
    """Return a readable representation for service identifiers."""

    if isinstance(service, str):
        return service
    return getattr(
        service,
        "__qualname__",
        getattr(service, "__name__", str(service)),
    )


class ServiceNotFoundException(DIException):
    """Raised when a requested service is not registered in the container."""

    def __init__(self, service_type, container_name="container"):
        self.service_type = service_type
        self.container_name = container_name
        label = _format_service_identifier(service_type)
        super().__init__(f"Service '{label}' not found in '{container_name}'")


class CircularDependencyException(DIException):
    """Raised when circular dependencies are detected during resolution."""

    def __init__(self, dependency_chain):
        self.dependency_chain = dependency_chain
        chain_str = " -> ".join(_format_service_identifier(t) for t in dependency_chain)
        super().__init__(f"Circular dependency detected: {chain_str}")


class InvalidRegistrationException(DIException):
    """Raised when service registration parameters are invalid."""


class LifetimeException(DIException):
    """Raised when there are issues with service lifetime management."""


class ServiceResolutionException(DIException):
    """Raised when service resolution fails for any reason."""


class ContainerException(DIException):
    """Raised when container operations fail."""
