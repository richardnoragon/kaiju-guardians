#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Decorators
Decorators for dependency injection configuration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Type, TypeVar, Optional, Callable

T = TypeVar("T")
logger = logging.getLogger(__name__)


def injectable(cls: Type[T]) -> Type[T]:
    """
    Mark a class as injectable for dependency injection.

    This decorator marks a class as available for dependency injection
    and enables automatic dependency resolution for its constructor.

    Args:
        cls: The class to mark as injectable

    Returns:
        The decorated class with injection metadata

    Example:
        @injectable
        class KaijuFactory:
            def __init__(self, ability_factory: IAbilityFactory):
                self._ability_factory = ability_factory
    """
    # Add injection metadata to the class
    cls._injectable = True
    cls._injection_metadata = {
        "constructor_injection": True,
        "property_injection": False,
        "method_injection": False,
    }

    logger.debug(f"Marked {cls.__name__} as injectable")
    return cls


def inject_property(
    property_type: Type, name: Optional[str] = None, optional: bool = False
):
    """
    Decorator for property injection.

    Marks a property for dependency injection. The property will be
    automatically resolved and injected by the container.

    Args:
        property_type: Type of the property to inject
        name: Optional service name for named resolution
        optional: Whether the property is optional

    Returns:
        Property decorator function

    Example:
        @injectable
        class PuzzleManager:
            @inject_property(IPuzzleFactory)
            def puzzle_factory(self) -> IPuzzleFactory:
                pass
    """

    def decorator(func):
        def getter(self):
            attr_name = f"_{func.__name__}"
            if not hasattr(self, attr_name):
                if not optional:
                    raise AttributeError(f"Property {func.__name__} not injected")
                return None
            return getattr(self, attr_name)

        # Add injection metadata
        getter._inject_property = True
        getter._inject_property_type = property_type
        getter._inject_property_name = name
        getter._inject_property_optional = optional

        return property(getter)

    return decorator


def inject_method(func: Callable) -> Callable:
    """
    Decorator for method injection.

    Marks a method for dependency injection. The method parameters
    will be automatically resolved and injected by the container.

    Args:
        func: The method to mark for injection

    Returns:
        The decorated method with injection metadata

    Example:
        @injectable
        class CombatSystem:
            @inject_method
            def initialize(self, enemy_factory: IEnemyFactory):
                self._enemy_factory = enemy_factory
    """
    func._inject_method = True
    logger.debug(f"Marked method {func.__name__} for injection")
    return func


def singleton(cls: Type[T]) -> Type[T]:
    """
    Mark a class to be registered as a singleton.

    This decorator indicates that the class should be registered
    with singleton lifetime in the dependency injection container.

    Args:
        cls: The class to mark as singleton

    Returns:
        The decorated class with singleton metadata

    Example:
        @singleton
        @injectable
        class GameStateManager:
            pass
    """
    cls._di_lifetime = "singleton"
    logger.debug(f"Marked {cls.__name__} as singleton")
    return cls


def transient(cls: Type[T]) -> Type[T]:
    """
    Mark a class to be registered as transient.

    This decorator indicates that the class should be registered
    with transient lifetime in the dependency injection container.

    Args:
        cls: The class to mark as transient

    Returns:
        The decorated class with transient metadata

    Example:
        @transient
        @injectable
        class PuzzleElement:
            pass
    """
    cls._di_lifetime = "transient"
    logger.debug(f"Marked {cls.__name__} as transient")
    return cls


def scoped(cls: Type[T]) -> Type[T]:
    """
    Mark a class to be registered as scoped.

    This decorator indicates that the class should be registered
    with scoped lifetime in the dependency injection container.

    Args:
        cls: The class to mark as scoped

    Returns:
        The decorated class with scoped metadata

    Example:
        @scoped
        @injectable
        class GameSession:
            pass
    """
    cls._di_lifetime = "scoped"
    logger.debug(f"Marked {cls.__name__} as scoped")
    return cls


def named(service_name: str):
    """
    Mark a class with a specific service name.

    This decorator assigns a name to the service registration,
    allowing for named resolution in the container.

    Args:
        service_name: Name for the service

    Returns:
        Class decorator function

    Example:
        @named("primary_factory")
        @injectable
        class PrimaryKaijuFactory:
            pass
    """

    def decorator(cls: Type[T]) -> Type[T]:
        cls._di_service_name = service_name
        logger.debug(f"Named {cls.__name__} as '{service_name}'")
        return cls

    return decorator


def factory_method(func: Callable) -> Callable:
    """
    Mark a method as a factory method.

    Factory methods are used to create instances of services
    with custom initialization logic.

    Args:
        func: The factory method

    Returns:
        The decorated method with factory metadata

    Example:
        class PuzzleFactory:
            @factory_method
            def create_gravity_puzzle(self, difficulty: int) -> IGravityPuzzle:
                return GravityCollapsePuzzle(difficulty=difficulty)
    """
    func._factory_method = True
    logger.debug(f"Marked {func.__name__} as factory method")
    return func


def conditional(condition: Callable[[], bool]):
    """
    Mark a class for conditional registration.

    The class will only be registered if the condition function
    returns True at registration time.

    Args:
        condition: Function that returns True if service should be registered

    Returns:
        Class decorator function

    Example:
        @conditional(lambda: os.getenv('DEBUG') == 'true')
        @injectable
        class DebugService:
            pass
    """

    def decorator(cls: Type[T]) -> Type[T]:
        cls._di_condition = condition
        logger.debug(f"Added condition to {cls.__name__}")
        return cls

    return decorator


def intercepted_by(*interceptor_types: Type):
    """
    Mark a class to be intercepted by specific interceptors.

    Interceptors can modify the behavior of service creation
    and method calls.

    Args:
        *interceptor_types: Interceptor types to apply

    Returns:
        Class decorator function

    Example:
        @intercepted_by(LoggingInterceptor, CachingInterceptor)
        @injectable
        class ExpensiveService:
            pass
    """

    def decorator(cls: Type[T]) -> Type[T]:
        if not hasattr(cls, "_di_interceptors"):
            cls._di_interceptors = []
        cls._di_interceptors.extend(interceptor_types)
        logger.debug(f"Added {len(interceptor_types)} interceptors to {cls.__name__}")
        return cls

    return decorator


def tagged(*tags: str):
    """
    Mark a class with tags for filtering and grouping.

    Tags can be used to filter services during resolution
    or for grouping related services.

    Args:
        *tags: Tags to associate with the service

    Returns:
        Class decorator function

    Example:
        @tagged("combat", "ai", "enemy")
        @injectable
        class EnemyAI:
            pass
    """

    def decorator(cls: Type[T]) -> Type[T]:
        if not hasattr(cls, "_di_tags"):
            cls._di_tags = []
        cls._di_tags.extend(tags)
        logger.debug(f"Tagged {cls.__name__} with: {', '.join(tags)}")
        return cls

    return decorator


def auto_register(container_name: str = "default"):
    """
    Mark a class for automatic registration.

    Classes marked with this decorator will be automatically
    registered when the container scans assemblies.

    Args:
        container_name: Name of the container to register with

    Returns:
        Class decorator function

    Example:
        @auto_register("character_system")
        @injectable
        class KaijuFactory:
            pass
    """

    def decorator(cls: Type[T]) -> Type[T]:
        cls._di_auto_register = True
        cls._di_container_name = container_name
        logger.debug(
            f"Marked {cls.__name__} for auto-registration " f"in '{container_name}'"
        )
        return cls

    return decorator


class DIMetadata:
    """
    Utility class for working with dependency injection metadata.

    Provides methods to extract and work with metadata added
    by the various DI decorators.
    """

    @staticmethod
    def is_injectable(cls: Type) -> bool:
        """Check if a class is marked as injectable."""
        return hasattr(cls, "_injectable") and cls._injectable

    @staticmethod
    def get_lifetime(cls: Type) -> Optional[str]:
        """Get the lifetime configuration for a class."""
        return getattr(cls, "_di_lifetime", None)

    @staticmethod
    def get_service_name(cls: Type) -> Optional[str]:
        """Get the service name for a class."""
        return getattr(cls, "_di_service_name", None)

    @staticmethod
    def get_condition(cls: Type) -> Optional[Callable[[], bool]]:
        """Get the registration condition for a class."""
        return getattr(cls, "_di_condition", None)

    @staticmethod
    def get_interceptors(cls: Type) -> list:
        """Get the interceptors for a class."""
        return getattr(cls, "_di_interceptors", [])

    @staticmethod
    def get_tags(cls: Type) -> list:
        """Get the tags for a class."""
        return getattr(cls, "_di_tags", [])

    @staticmethod
    def should_auto_register(cls: Type) -> bool:
        """Check if a class should be auto-registered."""
        return getattr(cls, "_di_auto_register", False)

    @staticmethod
    def get_container_name(cls: Type) -> str:
        """Get the container name for auto-registration."""
        return getattr(cls, "_di_container_name", "default")
