#!/usr/bin/env python3
"""
Game State Container Implementation
Dependency injection container for state management components.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, Any, Optional, Type, TypeVar
from ..interfaces.i_game_state_manager import IGameStateManager
from ..interfaces.i_state_serializer import IStateSerializer
from ..interfaces.i_state_validator import IStateValidator
from ..interfaces.i_state_persistence import IStatePersistence
from ..interfaces.i_state_transition import IStateTransition
from ..interfaces.i_state_snapshot import IStateSnapshot
from ..interfaces.i_state_history import IStateHistory
from ..interfaces.i_state_compression import IStateCompression
from .game_state_manager import GameStateManager
from .state_serializer import StateSerializer
from .state_validator import StateValidator
from .state_persistence import StatePersistence
from .state_transition import StateTransition
from .state_snapshot import StateSnapshot
from .state_history import StateHistory
from .state_compression import StateCompression
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)

T = TypeVar("T")


@injectable
class GameStateContainer:
    """
    Dependency injection container for game state management components.

    Provides centralized configuration and instantiation of all state
    management components with proper dependency resolution.
    """

    def __init__(self, event_bus=None, config_provider=None):
        """
        Initialize the game state container.

        Args:
            event_bus: Event bus for cross-component communication
            config_provider: Configuration provider for component settings
        """
        self._event_bus = event_bus
        self._config_provider = config_provider
        self._instances: Dict[Type, Any] = {}
        self._singletons: Dict[Type, Any] = {}
        self._is_initialized = False

        logger.debug("GameStateContainer initialized")

    async def initialize(self) -> bool:
        """
        Initialize the container and all components.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing GameStateContainer...")

            # Register default implementations
            self._register_default_implementations()

            # Create and configure all components
            await self._create_components()

            # Initialize the main game state manager
            game_state_manager = self.get_instance(IGameStateManager)
            if game_state_manager:
                success = await game_state_manager.initialize()
                if not success:
                    logger.error("Failed to initialize GameStateManager")
                    return False

            self._is_initialized = True
            logger.info("GameStateContainer initialization completed")
            return True

        except Exception as e:
            logger.error(f"GameStateContainer initialization failed: {e}")
            self._is_initialized = False
            return False

    async def shutdown(self) -> None:
        """Shutdown the container and cleanup all components."""
        try:
            logger.info("Shutting down GameStateContainer...")

            # Shutdown main game state manager first
            game_state_manager = self.get_instance(IGameStateManager)
            if game_state_manager:
                await game_state_manager.shutdown()

            # Clear all instances
            self._instances.clear()
            self._singletons.clear()

            self._is_initialized = False
            logger.info("GameStateContainer shutdown completed")

        except Exception as e:
            logger.error(f"GameStateContainer shutdown failed: {e}")

    def register_singleton(self, interface: Type[T], implementation: Type[T]) -> None:
        """
        Register a singleton implementation for an interface.

        Args:
            interface: Interface type to register
            implementation: Implementation class
        """
        self._singletons[interface] = implementation
        logger.debug(
            f"Registered singleton: {interface.__name__} -> "
            f"{implementation.__name__}"
        )

    def register_transient(self, interface: Type[T], implementation: Type[T]) -> None:
        """
        Register a transient implementation for an interface.

        Args:
            interface: Interface type to register
            implementation: Implementation class
        """
        # For now, treat as singleton since state components should be
        # singletons for consistency
        self.register_singleton(interface, implementation)

    def get_instance(self, interface: Type[T]) -> Optional[T]:
        """
        Get an instance of the specified interface.

        Args:
            interface: Interface type to get instance for

        Returns:
            Instance of the interface implementation, or None if not found
        """
        try:
            # Check if already instantiated
            if interface in self._instances:
                return self._instances[interface]

            # Check if registered as singleton
            if interface in self._singletons:
                implementation_class = self._singletons[interface]
                instance = self._create_instance(implementation_class)
                self._instances[interface] = instance
                return instance

            logger.warning(
                f"No registration found for interface: " f"{interface.__name__}"
            )
            return None

        except Exception as e:
            logger.error(f"Failed to get instance for {interface.__name__}: " f"{e}")
            return None

    def get_game_state_manager(self) -> Optional[IGameStateManager]:
        """
        Get the main game state manager instance.

        Returns:
            GameStateManager instance or None if not available
        """
        return self.get_instance(IGameStateManager)

    def get_serializer(self) -> Optional[IStateSerializer]:
        """
        Get the state serializer instance.

        Returns:
            StateSerializer instance or None if not available
        """
        return self.get_instance(IStateSerializer)

    def get_validator(self) -> Optional[IStateValidator]:
        """
        Get the state validator instance.

        Returns:
            StateValidator instance or None if not available
        """
        return self.get_instance(IStateValidator)

    def get_persistence(self) -> Optional[IStatePersistence]:
        """
        Get the state persistence instance.

        Returns:
            StatePersistence instance or None if not available
        """
        return self.get_instance(IStatePersistence)

    def get_transition_manager(self) -> Optional[IStateTransition]:
        """
        Get the state transition manager instance.

        Returns:
            StateTransition instance or None if not available
        """
        return self.get_instance(IStateTransition)

    def get_snapshot_manager(self) -> Optional[IStateSnapshot]:
        """
        Get the state snapshot manager instance.

        Returns:
            StateSnapshot instance or None if not available
        """
        return self.get_instance(IStateSnapshot)

    def get_history_manager(self) -> Optional[IStateHistory]:
        """
        Get the state history manager instance.

        Returns:
            StateHistory instance or None if not available
        """
        return self.get_instance(IStateHistory)

    def get_compression_manager(self) -> Optional[IStateCompression]:
        """
        Get the state compression manager instance.

        Returns:
            StateCompression instance or None if not available
        """
        return self.get_instance(IStateCompression)

    def configure_component(self, interface: Type[T], config: Dict[str, Any]) -> bool:
        """
        Configure a component with specific settings.

        Args:
            interface: Interface type to configure
            config: Configuration dictionary

        Returns:
            True if configuration successful, False otherwise
        """
        try:
            instance = self.get_instance(interface)
            if not instance:
                logger.error(
                    f"Cannot configure - no instance found for " f"{interface.__name__}"
                )
                return False

            # Apply configuration if the instance supports it
            if hasattr(instance, "configure"):
                instance.configure(config)
                logger.debug(
                    f"Configured {interface.__name__} with " f"{len(config)} settings"
                )
                return True
            else:
                logger.warning(
                    f"{interface.__name__} does not support " f"configuration"
                )
                return False

        except Exception as e:
            logger.error(f"Failed to configure {interface.__name__}: {e}")
            return False

    def get_container_statistics(self) -> Dict[str, Any]:
        """
        Get container statistics and component information.

        Returns:
            Dictionary containing container statistics
        """
        stats = {
            "is_initialized": self._is_initialized,
            "registered_singletons": len(self._singletons),
            "active_instances": len(self._instances),
            "components": {},
        }

        # Add component-specific statistics
        for interface, instance in self._instances.items():
            component_name = interface.__name__
            component_stats = {"type": type(instance).__name__, "initialized": True}

            # Get component-specific stats if available
            if hasattr(instance, "get_statistics"):
                try:
                    component_stats.update(instance.get_statistics())
                except Exception as e:
                    logger.warning(f"Failed to get stats for " f"{component_name}: {e}")

            stats["components"][component_name] = component_stats

        return stats

    @property
    def is_initialized(self) -> bool:
        """Check if container is initialized."""
        return self._is_initialized

    @property
    def version(self) -> str:
        """Get the container version."""
        return "1.0.0"

    # Private methods
    def _register_default_implementations(self) -> None:
        """Register default implementations for all interfaces."""
        # Core state management
        self.register_singleton(IGameStateManager, GameStateManager)
        self.register_singleton(IStateSerializer, StateSerializer)
        self.register_singleton(IStateValidator, StateValidator)
        self.register_singleton(IStatePersistence, StatePersistence)
        self.register_singleton(IStateTransition, StateTransition)
        self.register_singleton(IStateSnapshot, StateSnapshot)
        self.register_singleton(IStateHistory, StateHistory)
        self.register_singleton(IStateCompression, StateCompression)

        logger.debug("Registered default implementations")

    async def _create_components(self) -> None:
        """Create and configure all registered components."""
        # Create components in dependency order

        # 1. Create utility components first
        self.get_instance(IStateSerializer)
        self.get_instance(IStateValidator)
        self.get_instance(IStateCompression)

        # 2. Create storage components
        self.get_instance(IStatePersistence)

        # 3. Create management components
        self.get_instance(IStateTransition)
        self.get_instance(IStateSnapshot)
        self.get_instance(IStateHistory)

        # 4. Create main orchestrator with all dependencies
        self.get_instance(IGameStateManager)

        logger.debug("Created all state management components")

    def _create_instance(self, implementation_class: Type[T]) -> T:
        """
        Create an instance of the implementation class with dependency
        injection.

        Args:
            implementation_class: Class to instantiate

        Returns:
            Instance of the class
        """
        try:
            # Get constructor parameters for dependency injection
            if implementation_class == GameStateManager:
                # GameStateManager needs all other components
                return implementation_class(
                    self.get_instance(IStateSerializer),
                    self.get_instance(IStatePersistence),
                    self.get_instance(IStateValidator),
                    self.get_instance(IStateTransition),
                    self.get_instance(IStateSnapshot),
                    self.get_instance(IStateHistory),
                    self.get_instance(IStateCompression),
                    self._event_bus,
                )
            else:
                # Other components get basic dependencies
                return implementation_class(self._event_bus, self._config_provider)

        except Exception as e:
            logger.error(
                f"Failed to create instance of " f"{implementation_class.__name__}: {e}"
            )
            # Fallback to basic instantiation
            return implementation_class()
