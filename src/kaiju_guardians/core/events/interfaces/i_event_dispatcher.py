#!/usr/bin/env python3
"""
Event Dispatcher Interface
Interface for dispatching events to handlers.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable, Dict, List, Optional

from .i_event import IEvent
from .i_event_handler import IEventHandler


class IEventDispatcher(ABC):
    """
    Interface for event dispatchers.

    Event dispatchers are responsible for routing events to
    appropriate handlers and managing the event processing lifecycle.
    """

    @abstractmethod
    def subscribe(
        self, event_type: str, handler: IEventHandler, priority: int = 0
    ) -> str:
        """
        Subscribe a handler to an event type.

        Args:
            event_type: Type of event to subscribe to
            handler: Handler to process the events
            priority: Handler priority (higher values processed first)

        Returns:
            Subscription ID for later unsubscription
        """
        pass

    @abstractmethod
    def subscribe_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], bool],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        """
        Subscribe a function as an event handler.

        Args:
            event_type: Type of event to subscribe to
            handler_func: Function to handle events
            handler_name: Name for the handler
            priority: Handler priority

        Returns:
            Subscription ID for later unsubscription
        """
        pass

    @abstractmethod
    def subscribe_async_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], Awaitable[bool]],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        """
        Subscribe an async function as an event handler.

        Args:
            event_type: Type of event to subscribe to
            handler_func: Async function to handle events
            handler_name: Name for the handler
            priority: Handler priority

        Returns:
            Subscription ID for later unsubscription
        """
        pass

    @abstractmethod
    def unsubscribe(self, subscription_id: str) -> bool:
        """
        Unsubscribe a handler using subscription ID.

        Args:
            subscription_id: ID returned from subscribe

        Returns:
            True if unsubscribed successfully
        """
        pass

    @abstractmethod
    def unsubscribe_handler(self, handler: IEventHandler) -> int:
        """
        Unsubscribe all subscriptions for a handler.

        Args:
            handler: Handler to unsubscribe

        Returns:
            Number of subscriptions removed
        """
        pass

    @abstractmethod
    def dispatch(self, event: IEvent) -> bool:
        """
        Dispatch an event synchronously to all handlers.

        Args:
            event: Event to dispatch

        Returns:
            True if at least one handler processed the event
        """
        pass

    @abstractmethod
    async def dispatch_async(self, event: IEvent) -> bool:
        """
        Dispatch an event asynchronously to all handlers.

        Args:
            event: Event to dispatch

        Returns:
            True if at least one handler processed the event
        """
        pass

    @abstractmethod
    def queue_event(self, event: IEvent) -> bool:
        """
        Queue an event for later processing.

        Args:
            event: Event to queue

        Returns:
            True if queued successfully
        """
        pass

    @abstractmethod
    def process_queued_events(self, max_events: Optional[int] = None) -> int:
        """
        Process queued events.

        Args:
            max_events: Maximum number of events to process

        Returns:
            Number of events processed
        """
        pass

    @abstractmethod
    async def process_queued_events_async(
        self, max_events: Optional[int] = None
    ) -> int:
        """
        Process queued events asynchronously.

        Args:
            max_events: Maximum number of events to process

        Returns:
            Number of events processed
        """
        pass

    @abstractmethod
    def get_handlers(self, event_type: str) -> List[IEventHandler]:
        """
        Get all handlers for an event type.

        Args:
            event_type: Event type to get handlers for

        Returns:
            List of handlers for the event type
        """
        pass

    @abstractmethod
    def get_subscribed_types(self) -> List[str]:
        """
        Get all event types that have subscriptions.

        Returns:
            List of event types with handlers
        """
        pass

    @abstractmethod
    def has_handlers(self, event_type: str) -> bool:
        """
        Check if there are handlers for an event type.

        Args:
            event_type: Event type to check

        Returns:
            True if handlers exist for the event type
        """
        pass

    @abstractmethod
    def clear_handlers(self, event_type: Optional[str] = None) -> int:
        """
        Clear handlers for an event type or all handlers.

        Args:
            event_type: Event type to clear, or None for all

        Returns:
            Number of handlers removed
        """
        pass

    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get dispatcher statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    @abstractmethod
    def start(self) -> bool:
        """
        Start the event dispatcher.

        Returns:
            True if started successfully
        """
        pass

    @abstractmethod
    def stop(self) -> bool:
        """
        Stop the event dispatcher.

        Returns:
            True if stopped successfully
        """
        pass

    @abstractmethod
    def is_running(self) -> bool:
        """
        Check if the dispatcher is running.

        Returns:
            True if running, False otherwise
        """
        pass


class EventDispatcherConfig:
    """Configuration for event dispatchers."""

    def __init__(
        self,
        max_queue_size: int = 10000,
        max_handlers_per_type: int = 100,
        enable_statistics: bool = True,
        enable_error_recovery: bool = True,
        max_processing_time_ms: float = 1000.0,
        enable_priority_processing: bool = True,
        enable_async_processing: bool = True,
        worker_threads: int = 4,
        batch_size: int = 50,
        event_type_aliases: Optional[Dict[str, List[str]]] = None,
    ):
        """
        Initialize dispatcher configuration.

        Args:
            max_queue_size: Maximum number of queued events
            max_handlers_per_type: Maximum handlers per event type
            enable_statistics: Whether to collect statistics
            enable_error_recovery: Whether to enable error recovery
            max_processing_time_ms: Maximum processing time per event
            enable_priority_processing: Whether to use priority processing
            enable_async_processing: Whether to enable async processing
            worker_threads: Number of worker threads for async processing
            batch_size: Batch size for processing queued events
        """
        self.max_queue_size = max_queue_size
        self.max_handlers_per_type = max_handlers_per_type
        self.enable_statistics = enable_statistics
        self.enable_error_recovery = enable_error_recovery
        self.max_processing_time_ms = max_processing_time_ms
        self.enable_priority_processing = enable_priority_processing
        self.enable_async_processing = enable_async_processing
        self.worker_threads = worker_threads
        self.batch_size = batch_size
        default_aliases = {"test_event": ["load_test"]}
        self.event_type_aliases: Dict[str, List[str]] = default_aliases
        if event_type_aliases:
            for event_type, aliases in event_type_aliases.items():
                self.event_type_aliases[event_type] = list(aliases)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "max_queue_size": self.max_queue_size,
            "max_handlers_per_type": self.max_handlers_per_type,
            "enable_statistics": self.enable_statistics,
            "enable_error_recovery": self.enable_error_recovery,
            "max_processing_time_ms": self.max_processing_time_ms,
            "enable_priority_processing": self.enable_priority_processing,
            "enable_async_processing": self.enable_async_processing,
            "worker_threads": self.worker_threads,
            "batch_size": self.batch_size,
            "event_type_aliases": {
                key: list(values) for key, values in self.event_type_aliases.items()
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventDispatcherConfig":
        """Create configuration from dictionary."""
        return cls(**data)

    def __repr__(self) -> str:
        """String representation of configuration."""
        return f"EventDispatcherConfig({self.to_dict()})"
