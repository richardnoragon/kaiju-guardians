#!/usr/bin/env python3
"""
Event System Dependency Injection Integration
Integration layer for event system components with the DI container.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
from typing import Any, Dict, Optional, Type

from ..dependency_injection.interfaces.i_container import (
    Lifetime,
)
from ..dependency_injection.interfaces.i_lifetime_manager import (
    ILifetimeScope,
)
from ..dependency_injection.master_container import (
    MasterContainer,
)
from .bridge.schema_mapper import SchemaMapper, TypeConverter
from .bridge.websocket_bridge import WebSocketEventBridge
from .fixtures.handler_doubles import HandlerDoubleRegistry
from .implementations.event_dispatcher import EventDispatcher
from .implementations.event_dispatcher_facade import AsyncEventDispatcherFacade
from .interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
    IEventDispatcher,
)
from .interfaces.i_schema_mapper import ISchemaMapper, ITypeConverter

logger = logging.getLogger(__name__)


class EventSystemDIRegistration:
    """
    Dependency injection registration for event system components.

    Provides centralized registration of all event system services
    with the DI container including configuration and dependencies.
    """

    @staticmethod
    def register_all(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Register all event system components with the DI container.

        Args:
            container: DI container instance
            config: Optional configuration dictionary

        Returns:
            True if registration was successful
        """
        try:
            config = config or {}

            # Register core event system components
            EventSystemDIRegistration._register_core_components(container, config)

            # Register schema mapping components
            EventSystemDIRegistration._register_schema_components(container, config)

            # Register bridge components if enabled
            if config.get("bridge_enabled", False):
                EventSystemDIRegistration._register_bridge_components(container, config)

            logger.info("Event system components registered successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to register event system components: {e}")
            return False

    @staticmethod
    def _register_core_components(
        container: MasterContainer, config: Dict[str, Any]
    ) -> None:
        """Register core event dispatcher components."""

        # Create EventDispatcherConfig instance
        dispatcher_config = EventDispatcherConfig(
            max_queue_size=config.get("max_queue_size", 10000),
            max_handlers_per_type=config.get("max_handlers_per_type", 100),
            enable_async_processing=config.get("enable_async_processing", True),
            enable_error_recovery=config.get("enable_error_recovery", True),
            max_processing_time_ms=config.get("max_processing_time_ms", 1000),
            worker_threads=config.get("worker_threads", 4),
            batch_size=config.get("batch_size", 50),
            event_type_aliases=config.get("event_type_aliases"),
        )

        # Register dispatcher configuration using factory
        def config_factory():
            return dispatcher_config

        container.register_factory(
            EventDispatcherConfig, config_factory, lifetime=Lifetime.SINGLETON
        )

        # Register handler double registry for fixtures
        container.register(
            HandlerDoubleRegistry,
            HandlerDoubleRegistry,
            lifetime=Lifetime.SINGLETON,
        )

        auto_register = config.get("auto_register_handler_doubles", True)

        def dispatcher_factory() -> AsyncEventDispatcherFacade:
            registry = container.resolve(HandlerDoubleRegistry)
            default_handlers = (
                registry.build_default_handlers() if auto_register else {}
            )
            core_dispatcher = EventDispatcher(
                dispatcher_config,
                default_handlers=default_handlers,
            )
            return AsyncEventDispatcherFacade(core_dispatcher)

        container.register_factory(
            IEventDispatcher,
            dispatcher_factory,
            lifetime=Lifetime.SINGLETON,
        )

    @staticmethod
    def _register_schema_components(
        container: MasterContainer, config: Dict[str, Any]
    ) -> None:
        """Register schema mapping components."""

        # Register type converter as singleton
        container.register(ITypeConverter, TypeConverter, lifetime=Lifetime.SINGLETON)

        # Register schema mapper as singleton
        container.register(ISchemaMapper, SchemaMapper, lifetime=Lifetime.SINGLETON)

    @staticmethod
    def _register_bridge_components(
        container: MasterContainer, config: Dict[str, Any]
    ) -> None:
        """Register bridge components if enabled."""

        # Register WebSocket bridge as singleton
        container.register(WebSocketEventBridge, lifetime=Lifetime.SINGLETON)

    @staticmethod
    def create_event_system_scope(
        container: MasterContainer, scope_name: str = "event_system"
    ) -> ILifetimeScope:
        """
        Create a specialized scope for event system components.

        Args:
            container: DI container instance
            scope_name: Name for the scope

        Returns:
            Lifetime scope for event system
        """
        try:
            scope = container.create_scope(scope_name)

            logger.debug(f"Created event system scope: {scope_name}")
            return scope

        except Exception as e:
            logger.error(f"Failed to create event system scope: {e}")
            raise

    @staticmethod
    def get_event_dispatcher(container: MasterContainer) -> IEventDispatcher:
        """
        Get the event dispatcher instance from the container.

        Args:
            container: DI container instance

        Returns:
            Event dispatcher instance
        """
        return container.resolve(IEventDispatcher)

    @staticmethod
    def get_schema_mapper(container: MasterContainer) -> ISchemaMapper:
        """
        Get the schema mapper instance from the container.

        Args:
            container: DI container instance

        Returns:
            Schema mapper instance
        """
        return container.resolve(ISchemaMapper)

    @staticmethod
    def configure_for_character_system(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Configure event system for character system integration.

        Args:
            container: DI container instance
            config: Optional configuration

        Returns:
            True if configuration was successful
        """
        try:
            config = config or {}

            # Enhanced configuration for character events
            character_config = {
                # More handlers for character events
                "max_handlers_per_type": 50,
                "enable_async_processing": True,
                # Fast character event processing
                "max_processing_time_ms": 100,
                "worker_threads": 2,
                **config,
            }

            return EventSystemDIRegistration.register_all(container, character_config)

        except Exception as e:
            logger.error(f"Failed to configure for character system: {e}")
            return False

    @staticmethod
    def configure_for_combat_system(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Configure event system for combat system integration.

        Args:
            container: DI container instance
            config: Optional configuration

        Returns:
            True if configuration was successful
        """
        try:
            config = config or {}

            # Enhanced configuration for combat events
            combat_config = {
                "max_handlers_per_type": 100,  # Many handlers for combat
                "enable_async_processing": True,
                # Very fast combat processing
                "max_processing_time_ms": 50,
                "worker_threads": 4,
                # Enable bridge for combat coordination
                "bridge_enabled": True,
                **config,
            }

            return EventSystemDIRegistration.register_all(container, combat_config)

        except Exception as e:
            logger.error(f"Failed to configure for combat system: {e}")
            return False

    @staticmethod
    def configure_for_puzzle_system(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Configure event system for puzzle system integration.

        Args:
            container: DI container instance
            config: Optional configuration

        Returns:
            True if configuration was successful
        """
        try:
            config = config or {}

            # Enhanced configuration for puzzle events
            puzzle_config = {
                # Moderate handlers for puzzles
                "max_handlers_per_type": 30,
                "enable_async_processing": True,
                # Allow time for puzzle logic
                "max_processing_time_ms": 200,
                "worker_threads": 2,
                # Enable bridge for UI interaction
                "bridge_enabled": True,
                **config,
            }

            return EventSystemDIRegistration.register_all(container, puzzle_config)

        except Exception as e:
            logger.error(f"Failed to configure for puzzle system: {e}")
            return False

    @staticmethod
    def validate_registration(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Validate that all required components are registered.

        Args:
            container: DI container instance
            config: Optional configuration

        Returns:
            True if all components are registered
        """
        try:
            required_services = [
                IEventDispatcher,
                ISchemaMapper,
                ITypeConverter,
                EventDispatcherConfig,
            ]

            for service_type in required_services:
                if not container.is_registered(service_type):
                    logger.error(f"Required service not registered: {service_type}")
                    return False

            # Check bridge components if enabled
            if config and config.get("bridge_enabled", False):
                if not container.is_registered(WebSocketEventBridge):
                    logger.error("Bridge components not registered")
                    return False

            logger.debug("All event system components are registered")
            return True

        except Exception as e:
            logger.error(f"Failed to validate registration: {e}")
            return False

    @staticmethod
    def cleanup(
        container: MasterContainer, config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Cleanup event system components from the container.

        Args:
            container: DI container instance
            config: Optional configuration

        Returns:
            True if cleanup was successful
        """
        try:
            # Stop event dispatcher if running
            try:
                dispatcher = container.try_resolve(IEventDispatcher)
                if dispatcher and hasattr(dispatcher, "stop"):
                    dispatcher.stop()
            except Exception as e:
                logger.warning(f"Could not stop event dispatcher: {e}")

            # Dispose any active scopes
            try:
                container.dispose_scope("event_system")
            except Exception:
                pass  # Scope might not exist

            logger.info("Event system cleanup completed")
            return True

        except Exception as e:
            logger.error(f"Failed to cleanup event system: {e}")
            return False


class EventSystemContainer:
    """
    Specialized container for event system components.

    Provides a high-level interface for creating and managing
    event system components with proper dependency injection.
    """

    def __init__(self, base_container: Optional[MasterContainer] = None):
        """
        Initialize event system container.

        Args:
            base_container: Optional base DI container to extend
        """
        self._container = base_container or MasterContainer("event_system")
        self._initialized = False

    async def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """
        Initialize the event system container.

        Args:
            config: Optional configuration dictionary

        Returns:
            True if initialization was successful
        """
        try:
            if self._initialized:
                logger.warning("Event system container already initialized")
                return True

            # Register event system components
            success = EventSystemDIRegistration.register_all(self._container, config)

            if success:
                # Start the event dispatcher
                dispatcher = self.get_event_dispatcher()
                if hasattr(dispatcher, "start"):
                    dispatcher.start()

                self._initialized = True
                logger.info("Event system container initialized successfully")

            return success

        except Exception as e:
            logger.error(f"Failed to initialize event system container: {e}")
            return False

    async def shutdown(self) -> bool:
        """
        Shutdown the event system container.

        Returns:
            True if shutdown was successful
        """
        try:
            if not self._initialized:
                return True

            # Stop the event dispatcher
            dispatcher = self.get_event_dispatcher()
            if hasattr(dispatcher, "stop"):
                dispatcher.stop()

            self._initialized = False
            logger.info("Event system container shut down successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to shutdown event system container: {e}")
            return False

    def get_event_dispatcher(self) -> IEventDispatcher:
        """Get the event dispatcher instance."""
        return EventSystemDIRegistration.get_event_dispatcher(self._container)

    def get_schema_mapper(self) -> ISchemaMapper:
        """Get the schema mapper instance."""
        return EventSystemDIRegistration.get_schema_mapper(self._container)

    def get_container(self) -> MasterContainer:
        """Get the underlying DI container."""
        return self._container

    def is_initialized(self) -> bool:
        """Check if the container is initialized."""
        return self._initialized

    def create_scope(self, name: str) -> ILifetimeScope:
        """Create a new lifetime scope."""
        return self._container.create_scope(name)

    def register_custom_handler(
        self,
        handler_class: Type,
        interface_type: Optional[Type] = None,
        lifetime: Optional[str] = None,
        *,
        singleton: Optional[bool] = None,
    ) -> bool:
        """
        Register a custom event handler with the container.

        Args:
            handler_class: Handler class to register
            interface_type: Optional interface to register against
            lifetime: Lifetime management ("singleton" or "transient")

        Returns:
            True if registration was successful
        """
        try:
            interface_type = interface_type or handler_class

            resolved_lifetime = lifetime or "singleton"
            if singleton is not None:
                resolved_lifetime = "singleton" if singleton else "transient"

            normalized = resolved_lifetime.lower()

            if normalized == "singleton":
                self._container.register(
                    interface_type, handler_class, lifetime=Lifetime.SINGLETON
                )
            else:
                self._container.register(
                    interface_type, handler_class, lifetime=Lifetime.TRANSIENT
                )

            logger.debug(f"Registered handler: {handler_class.__name__}")
            return True

        except Exception as e:
            logger.error(f"Failed to register custom handler: {e}")
            return False
