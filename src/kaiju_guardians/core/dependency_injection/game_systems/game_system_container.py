#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Game System Container
Base container for game system dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Type, TypeVar, Optional, Dict, Any, List
from abc import ABC, abstractmethod

from ..master_container import MasterContainer
from ..interfaces.i_container import IContainer
from ..exceptions import (
    CircularDependencyException,
    ContainerException,
)

T = TypeVar("T")
logger = logging.getLogger(__name__)


class GameSystemContainer(MasterContainer):
    """
    Base container for game system dependency injection.

    Provides specialized functionality for game systems including
    component lifecycle management, system initialization ordering,
    and game-specific service patterns.
    """

    def __init__(self, name: str, parent: Optional[IContainer] = None):
        """
        Initialize the game system container.

        Args:
            name: Name of the game system
            parent: Optional parent container
        """
        super().__init__(name)
        self._parent_container = parent
        self._system_name = name
        self._initialization_order: List[str] = []
        self._system_components: Dict[str, Any] = {}
        self._is_initialized = False

        logger.info(f"Created game system container: {name}")

    @property
    def system_name(self) -> str:
        """Get the system name."""
        return self._system_name

    @property
    def is_initialized(self) -> bool:
        """Check if the system is initialized."""
        return self._is_initialized

    def register_system_component(
        self,
        component_name: str,
        component_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        initialization_order: int = 0,
    ) -> "GameSystemContainer":
        """
        Register a system component with initialization ordering.

        Args:
            component_name: Name of the component
            component_type: Type of the component interface
            implementation_type: Implementation type
                (defaults to component_type)
            initialization_order: Order for initialization (lower = earlier)

        Returns:
            Self for method chaining
        """
        # Register with the base container
        builder = self.register(component_type, implementation_type)
        builder.named(component_name)

        # Track for system initialization
        self._system_components[component_name] = {
            "type": component_type,
            "implementation": implementation_type or component_type,
            "order": initialization_order,
            "initialized": False,
        }

        # Insert in order
        insert_pos = 0
        for i, existing_name in enumerate(self._initialization_order):
            existing_order = self._system_components[existing_name]["order"]
            if initialization_order < existing_order:
                insert_pos = i
                break
            insert_pos = i + 1

        self._initialization_order.insert(insert_pos, component_name)

        logger.debug(
            f"Registered system component '{component_name}' "
            f"with order {initialization_order}"
        )

        return self

    def initialize_system(self) -> None:
        """
        Initialize all system components in the correct order.

        Raises:
            ContainerException: If initialization fails
        """
        if self._is_initialized:
            logger.warning(f"System {self._system_name} already initialized")
            return

        logger.info(f"Initializing system: {self._system_name}")

        try:
            for component_name in self._initialization_order:
                self._initialize_component(component_name)

            self._is_initialized = True
            logger.info(f"System {self._system_name} initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize system {self._system_name}: {e}")
            raise ContainerException(f"System initialization failed: {e}") from e

    def _initialize_component(self, component_name: str) -> None:
        """
        Initialize a specific component.

        Args:
            component_name: Name of the component to initialize
        """
        component_info = self._system_components[component_name]

        if component_info["initialized"]:
            return

        logger.debug(f"Initializing component: {component_name}")

        try:
            # Resolve the component to trigger creation
            component = self.resolve(component_info["type"], component_name)

            # Call initialization method if it exists
            if hasattr(component, "initialize"):
                component.initialize()

            component_info["initialized"] = True
            logger.debug(f"Component {component_name} initialized")

        except Exception as e:
            logger.error(f"Failed to initialize component {component_name}: {e}")
            raise

    def shutdown_system(self) -> None:
        """
        Shutdown all system components in reverse order.
        """
        if not self._is_initialized:
            return

        logger.info(f"Shutting down system: {self._system_name}")

        # Shutdown in reverse order
        for component_name in reversed(self._initialization_order):
            self._shutdown_component(component_name)

        self._is_initialized = False
        logger.info(f"System {self._system_name} shut down")

    def _shutdown_component(self, component_name: str) -> None:
        """
        Shutdown a specific component.

        Args:
            component_name: Name of the component to shutdown
        """
        component_info = self._system_components[component_name]

        if not component_info["initialized"]:
            return

        logger.debug(f"Shutting down component: {component_name}")

        try:
            # Get the component instance if it exists
            if self.is_registered(component_info["type"], component_name):
                component = self.resolve(component_info["type"], component_name)

                # Call shutdown method if it exists
                if hasattr(component, "shutdown"):
                    component.shutdown()

            component_info["initialized"] = False
            logger.debug(f"Component {component_name} shut down")

        except Exception as e:
            logger.warning(f"Error shutting down component {component_name}: {e}")

    def get_system_status(self) -> Dict[str, Any]:
        """
        Get the current status of the system and its components.

        Returns:
            Dictionary containing system status information
        """
        component_status = {}
        for name, info in self._system_components.items():
            component_status[name] = {
                "type": info["type"].__name__,
                "implementation": info["implementation"].__name__,
                "order": info["order"],
                "initialized": info["initialized"],
            }

        return {
            "system_name": self._system_name,
            "is_initialized": self._is_initialized,
            "component_count": len(self._system_components),
            "initialization_order": self._initialization_order,
            "components": component_status,
        }

    def validate_system_dependencies(self) -> List[str]:
        """
        Validate that all system dependencies can be resolved.

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        for component_name, info in self._system_components.items():
            try:
                # Try to resolve without creating instance
                if not self.is_registered(info["type"]):
                    errors.append(f"Component '{component_name}' cannot be resolved")
            except CircularDependencyException as e:
                errors.append(
                    f"Circular dependency in component '{component_name}': {e}"
                )
            except Exception as e:
                errors.append(f"Error validating component '{component_name}': {e}")

        return errors

    def __enter__(self):
        """Context manager entry."""
        self.initialize_system()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown_system()


class IGameSystemComponent(ABC):
    """
    Interface for game system components.

    Components that implement this interface will have their
    lifecycle methods called during system initialization/shutdown.
    """

    @abstractmethod
    def initialize(self) -> None:
        """Initialize the component."""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the component."""
        pass

    @property
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if the component is ready for use."""
        pass


class GameSystemComponentBase(IGameSystemComponent):
    """
    Base implementation for game system components.

    Provides common functionality for component lifecycle management.
    """

    def __init__(self):
        """Initialize the base component."""
        self._is_initialized = False
        self._is_ready = False
        self._logger = logging.getLogger(self.__class__.__name__)

    def initialize(self) -> None:
        """Initialize the component."""
        if self._is_initialized:
            return

        self._logger.debug(f"Initializing {self.__class__.__name__}")

        try:
            self._do_initialize()
            self._is_initialized = True
            self._is_ready = True
            self._logger.debug(f"{self.__class__.__name__} initialized")
        except Exception as e:
            self._logger.error(f"Failed to initialize {self.__class__.__name__}: {e}")
            raise

    def shutdown(self) -> None:
        """Shutdown the component."""
        if not self._is_initialized:
            return

        self._logger.debug(f"Shutting down {self.__class__.__name__}")

        try:
            self._do_shutdown()
            self._is_ready = False
            self._is_initialized = False
            self._logger.debug(f"{self.__class__.__name__} shut down")
        except Exception as e:
            self._logger.warning(f"Error shutting down {self.__class__.__name__}: {e}")

    @property
    def is_ready(self) -> bool:
        """Check if the component is ready for use."""
        return self._is_ready

    @property
    def is_initialized(self) -> bool:
        """Check if the component is initialized."""
        return self._is_initialized

    def _do_initialize(self) -> None:
        """Override this method to implement initialization logic."""
        pass

    def _do_shutdown(self) -> None:
        """Override this method to implement shutdown logic."""
        pass
