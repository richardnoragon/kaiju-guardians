#!/usr/bin/env python3
"""
Event Bus Implementation
Centralized event management system for the Kaiju Guardians game.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import asyncio
import logging
import threading
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_dispatcher import EventDispatcherConfig
from ..interfaces.i_event_handler import IEventHandler
from .event_dispatcher import EventDispatcher

logger = logging.getLogger(__name__)


class EventBus:
    """
    Centralized event bus for managing game-wide events.

    Features:
    - Multiple event dispatchers for different domains
    - Event routing and filtering
    - Global event statistics
    - Cross-domain event propagation
    - Performance monitoring
    """

    def __init__(self, config: Optional[EventDispatcherConfig] = None):
        """
        Initialize the event bus.

        Args:
            config: Default configuration for dispatchers
        """
        self._config = config or EventDispatcherConfig()
        self._dispatchers: Dict[str, EventDispatcher] = {}
        self._global_handlers: List[IEventHandler] = []
        self._bus_lock = threading.RLock()
        self._is_running = False

        # Statistics
        self._stats = {
            "total_events": 0,
            "events_by_domain": {},
            "start_time": None,
        }
        self._stats_lock = threading.RLock()

        logger.info("EventBus initialized")

    def create_dispatcher(
        self, domain: str, config: Optional[EventDispatcherConfig] = None
    ) -> EventDispatcher:
        """
        Create a new event dispatcher for a specific domain.

        Args:
            domain: Domain name (e.g., 'game', 'ui', 'audio')
            config: Configuration for this dispatcher

        Returns:
            Created event dispatcher
        """
        with self._bus_lock:
            if domain in self._dispatchers:
                raise ValueError(f"Dispatcher for domain '{domain}' already exists")

            dispatcher_config = config or self._config
            dispatcher = EventDispatcher(dispatcher_config)
            self._dispatchers[domain] = dispatcher

            # Initialize domain statistics
            with self._stats_lock:
                self._stats["events_by_domain"][domain] = 0

            if self._is_running and not dispatcher.is_running():
                try:
                    if not dispatcher.start():
                        raise RuntimeError(
                            f"Failed to start dispatcher for domain '{domain}'"
                        )
                except Exception as exc:
                    # Remove dispatcher to keep state consistent
                    self._dispatchers.pop(domain, None)
                    with self._stats_lock:
                        self._stats["events_by_domain"].pop(domain, None)
                    logger.error(
                        "Failed to activate dispatcher for domain %s: %s",
                        domain,
                        exc,
                    )
                    raise

            logger.info(f"Created dispatcher for domain: {domain}")
            return dispatcher

    def get_dispatcher(self, domain: str) -> Optional[EventDispatcher]:
        """
        Get dispatcher for a specific domain.

        Args:
            domain: Domain name

        Returns:
            Event dispatcher or None if not found
        """
        with self._bus_lock:
            return self._dispatchers.get(domain)

    def remove_dispatcher(self, domain: str) -> bool:
        """
        Remove a dispatcher for a domain.

        Args:
            domain: Domain name

        Returns:
            True if removed successfully
        """
        with self._bus_lock:
            if domain not in self._dispatchers:
                return False

            dispatcher = self._dispatchers[domain]
            dispatcher.stop()
            del self._dispatchers[domain]

            logger.info(f"Removed dispatcher for domain: {domain}")
            return True

    def publish(self, domain: str, event: IEvent) -> bool:
        """
        Publish an event to a specific domain.

        Args:
            domain: Target domain
            event: Event to publish

        Returns:
            True if published successfully
        """
        if not self._is_running:
            logger.warning("Cannot publish event - bus not running")
            return False

        with self._bus_lock:
            dispatcher = self._dispatchers.get(domain)
            if not dispatcher:
                logger.warning(f"No dispatcher found for domain: {domain}")
                return False

            # Update statistics
            with self._stats_lock:
                self._stats["total_events"] += 1
                self._stats["events_by_domain"][domain] += 1

            # Dispatch to domain-specific handlers
            success = dispatcher.dispatch(event)

            # Dispatch to global handlers
            self._dispatch_to_global_handlers(event)

            return success

    async def publish_async(self, domain: str, event: IEvent) -> bool:
        """
        Publish an event asynchronously to a specific domain.

        Args:
            domain: Target domain
            event: Event to publish

        Returns:
            True if published successfully
        """
        if not self._is_running:
            logger.warning("Cannot publish event - bus not running")
            return False

        with self._bus_lock:
            dispatcher = self._dispatchers.get(domain)
            if not dispatcher:
                logger.warning(f"No dispatcher found for domain: {domain}")
                return False

            # Update statistics
            with self._stats_lock:
                self._stats["total_events"] += 1
                self._stats["events_by_domain"][domain] += 1

            # Dispatch to domain-specific handlers
            success = await dispatcher.dispatch_async(event)

            # Dispatch to global handlers
            await self._dispatch_to_global_handlers_async(event)

            return success

    def broadcast(
        self, event: IEvent, exclude_domains: Optional[List[str]] = None
    ) -> int:
        """
        Broadcast an event to all domains.

        Args:
            event: Event to broadcast
            exclude_domains: Domains to exclude from broadcast

        Returns:
            Number of domains that received the event
        """
        if not self._is_running:
            logger.warning("Cannot broadcast event - bus not running")
            return 0

        exclude_domains = exclude_domains or []
        success_count = 0

        with self._bus_lock:
            for domain, dispatcher in self._dispatchers.items():
                if domain in exclude_domains:
                    continue

                try:
                    if dispatcher.dispatch(event):
                        success_count += 1

                    # Update statistics
                    with self._stats_lock:
                        self._stats["total_events"] += 1
                        self._stats["events_by_domain"][domain] += 1

                except Exception as e:
                    logger.error(
                        "Failed to broadcast to domain %s: %s",
                        domain,
                        e,
                    )

        # Dispatch to global handlers
        self._dispatch_to_global_handlers(event)

        logger.debug(f"Broadcasted event to {success_count} domains")
        return success_count

    async def broadcast_async(
        self, event: IEvent, exclude_domains: Optional[List[str]] = None
    ) -> int:
        """
        Broadcast an event asynchronously to all domains.

        Args:
            event: Event to broadcast
            exclude_domains: Domains to exclude from broadcast

        Returns:
            Number of domains that received the event
        """
        if not self._is_running:
            logger.warning("Cannot broadcast event - bus not running")
            return 0

        exclude_domains = exclude_domains or []
        tasks = []

        with self._bus_lock:
            for domain, dispatcher in self._dispatchers.items():
                if domain in exclude_domains:
                    continue

                tasks.append(self._dispatch_to_domain_async(domain, dispatcher, event))

        # Wait for all dispatches
        results = await asyncio.gather(*tasks, return_exceptions=True)
        success_count = sum(1 for result in results if result is True)

        # Dispatch to global handlers
        await self._dispatch_to_global_handlers_async(event)

        logger.debug(f"Async broadcasted event to {success_count} domains")
        return success_count

    async def _dispatch_to_domain_async(
        self, domain: str, dispatcher: EventDispatcher, event: IEvent
    ) -> bool:
        """Helper method for async domain dispatch."""
        try:
            success = await dispatcher.dispatch_async(event)

            # Update statistics
            with self._stats_lock:
                self._stats["total_events"] += 1
                self._stats["events_by_domain"][domain] += 1

            return success

        except Exception as e:
            logger.error(f"Failed to async dispatch to domain {domain}: {e}")
            return False

    def subscribe_global(self, handler: IEventHandler) -> bool:
        """
        Subscribe a handler to receive all events across all domains.

        Args:
            handler: Global event handler

        Returns:
            True if subscribed successfully
        """
        with self._bus_lock:
            if handler in self._global_handlers:
                logger.warning(
                    ("Handler %s already subscribed globally" % handler.handler_name)
                )
                return False

            self._global_handlers.append(handler)
            logger.info(f"Subscribed global handler: {handler.handler_name}")
            return True

    def unsubscribe_global(self, handler: IEventHandler) -> bool:
        """
        Unsubscribe a global handler.

        Args:
            handler: Handler to unsubscribe

        Returns:
            True if unsubscribed successfully
        """
        with self._bus_lock:
            if handler not in self._global_handlers:
                return False

            self._global_handlers.remove(handler)
            logger.info(f"Unsubscribed global handler: {handler.handler_name}")
            return True

    def _dispatch_to_global_handlers(self, event: IEvent) -> None:
        """Dispatch event to all global handlers."""
        for handler in self._global_handlers:
            try:
                if handler.can_handle(event):
                    handler.handle(event)
            except Exception as e:
                logger.error(
                    "Global handler %s failed: %s",
                    handler.handler_name,
                    e,
                )

    async def _dispatch_to_global_handlers_async(self, event: IEvent) -> None:
        """Dispatch event to all global handlers asynchronously."""
        tasks = []

        for handler in self._global_handlers:
            if handler.can_handle(event):
                if handler.is_async:
                    tasks.append(handler.handle_async(event))
                else:
                    # Run sync handlers in executor
                    loop = asyncio.get_event_loop()
                    tasks.append(loop.run_in_executor(None, handler.handle, event))

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    handler_name = self._global_handlers[i].handler_name
                    logger.error(
                        "Global handler %s failed: %s",
                        handler_name,
                        result,
                    )

    def get_domains(self) -> List[str]:
        """
        Get list of all registered domains.

        Returns:
            List of domain names
        """
        with self._bus_lock:
            return list(self._dispatchers.keys())

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive event bus statistics.

        Returns:
            Dictionary containing statistics
        """
        with self._stats_lock:
            stats = self._stats.copy()

        # Add dispatcher statistics
        dispatcher_stats = {}
        with self._bus_lock:
            for domain, dispatcher in self._dispatchers.items():
                dispatcher_stats[domain] = dispatcher.get_statistics()

        stats["dispatchers"] = dispatcher_stats
        stats["total_dispatchers"] = len(self._dispatchers)
        stats["global_handlers"] = len(self._global_handlers)

        # Calculate uptime
        if stats["start_time"]:
            stats["uptime_seconds"] = time.time() - stats["start_time"]
        else:
            stats["uptime_seconds"] = 0.0

        stats["is_running"] = self._is_running

        return stats

    def start(self) -> bool:
        """
        Start the event bus and all dispatchers.

        Returns:
            True if started successfully
        """
        if self._is_running:
            logger.warning("Event bus is already running")
            return True

        try:
            # Start all dispatchers
            with self._bus_lock:
                for domain, dispatcher in self._dispatchers.items():
                    if dispatcher.is_running():
                        continue

                    if not dispatcher.start():
                        logger.error(
                            "Failed to start dispatcher for domain: %s",
                            domain,
                        )
                        return False

            self._is_running = True

            with self._stats_lock:
                self._stats["start_time"] = time.time()

            logger.info("Event bus started successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to start event bus: {e}")
            return False

    def stop(self) -> bool:
        """
        Stop the event bus and all dispatchers.

        Returns:
            True if stopped successfully
        """
        if not self._is_running:
            logger.warning("Event bus is not running")
            return True

        try:
            self._is_running = False

            # Stop all dispatchers
            with self._bus_lock:
                for domain, dispatcher in self._dispatchers.items():
                    if not dispatcher.stop():
                        logger.warning(
                            f"Failed to stop dispatcher for domain: {domain}"
                        )

            logger.info("Event bus stopped successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to stop event bus: {e}")
            return False

    def is_running(self) -> bool:
        """
        Check if the event bus is running.

        Returns:
            True if running, False otherwise
        """
        return self._is_running

    def __str__(self) -> str:
        """String representation of the event bus."""
        domain_count = len(self._dispatchers)
        global_handler_count = len(self._global_handlers)
        return (
            f"EventBus(running={self._is_running}, "
            f"domains={domain_count}, "
            f"global_handlers={global_handler_count})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the event bus."""
        stats = self.get_statistics()
        return (
            f"EventBus("
            f"running={self._is_running}, "
            f"domains={stats['total_dispatchers']}, "
            f"global_handlers={stats['global_handlers']}, "
            f"total_events={stats['total_events']})"
        )
