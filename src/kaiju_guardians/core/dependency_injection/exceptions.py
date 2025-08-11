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

    pass


class ServiceNotFoundException(DIException):
    """Raised when a requested service is not registered in the container."""

    def __init__(self, service_type, container_name="container"):
        self.service_type = service_type
        self.container_name = container_name
        super().__init__(
            f"Service '{service_type.__name__}' not found in " f"'{container_name}'"
        )


class CircularDependencyException(DIException):
    """Raised when circular dependencies are detected during resolution."""

    def __init__(self, dependency_chain):
        self.dependency_chain = dependency_chain
        chain_str = " -> ".join(str(t.__name__) for t in dependency_chain)
        super().__init__(f"Circular dependency detected: {chain_str}")


class InvalidRegistrationException(DIException):
    """Raised when service registration parameters are invalid."""

    pass


class LifetimeException(DIException):
    """Raised when there are issues with service lifetime management."""

    pass


class ServiceResolutionException(DIException):
    """Raised when service resolution fails for any reason."""

    pass


class ContainerException(DIException):
    """Raised when container operations fail."""

    pass
