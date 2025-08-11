#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Registration Builder Interface
Fluent API interface for service registration configuration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from typing import Type, TypeVar, Optional, Callable, Any, List
from .i_container import Lifetime

T = TypeVar("T")


class IRegistrationBuilder(ABC):
    """Fluent API interface for configuring service registrations."""

    @abstractmethod
    def as_singleton(self) -> "IRegistrationBuilder[T]":
        """Configure service with singleton lifetime."""
        pass

    @abstractmethod
    def as_transient(self) -> "IRegistrationBuilder[T]":
        """Configure service with transient lifetime."""
        pass

    @abstractmethod
    def as_scoped(self) -> "IRegistrationBuilder[T]":
        """Configure service with scoped lifetime."""
        pass

    @abstractmethod
    def named(self, name: str) -> "IRegistrationBuilder[T]":
        """Configure service with a specific name."""
        pass

    @abstractmethod
    def using_factory(self, factory: Callable[[], T]) -> "IRegistrationBuilder[T]":
        """Configure service to use a factory function."""
        pass

    @abstractmethod
    def with_parameter(self, name: str, value: Any) -> "IRegistrationBuilder[T]":
        """Configure service with a specific parameter value."""
        pass

    @abstractmethod
    def with_parameters(self, **parameters) -> "IRegistrationBuilder[T]":
        """Configure service with multiple parameter values."""
        pass

    @abstractmethod
    def when(self, condition: Callable[[], bool]) -> "IRegistrationBuilder[T]":
        """Configure conditional service registration."""
        pass

    @abstractmethod
    def when_injected_into(self, target_type: Type) -> "IRegistrationBuilder[T]":
        """Configure service to be injected only into specific types."""
        pass

    @abstractmethod
    def with_interceptor(self, interceptor_type: Type) -> "IRegistrationBuilder[T]":
        """Configure service with an interceptor."""
        pass

    @abstractmethod
    def with_interceptors(self, *interceptor_types: Type) -> "IRegistrationBuilder[T]":
        """Configure service with multiple interceptors."""
        pass

    @abstractmethod
    def with_tags(self, *tags: str) -> "IRegistrationBuilder[T]":
        """Configure service with tags for filtering."""
        pass

    @abstractmethod
    def build(self) -> None:
        """Build and register the service configuration."""
        pass
