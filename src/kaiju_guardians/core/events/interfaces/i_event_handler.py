#!/usr/bin/env python3
"""
Event Handler Interface
Interface for handling events in the system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, TypeVar

from .i_event import IEvent

T = TypeVar("T", bound=IEvent)


class IEventHandler(ABC):
    """
    Interface for event handlers.

    Event handlers process specific types of events and perform
    actions based on the event data. Handlers can be synchronous
    or asynchronous.
    """

    @property
    @abstractmethod
    def handled_event_types(self) -> List[str]:
        """
        Get the list of event types this handler can process.

        Returns:
            List of event type identifiers
        """
        pass

    @property
    def handled_types(self) -> List[str]:
        """
        Alias for handled_event_types for backward compatibility.

        Returns:
            List of event type identifiers
        """
        return self.handled_event_types

    @property
    @abstractmethod
    def handler_name(self) -> str:
        """
        Get the name of this handler.

        Returns:
            Handler name for identification
        """
        pass

    @property
    @abstractmethod
    def is_async(self) -> bool:
        """
        Check if this handler processes events asynchronously.

        Returns:
            True if async, False if synchronous
        """
        pass

    @abstractmethod
    def can_handle(self, event: IEvent) -> bool:
        """
        Check if this handler can process the given event.

        Args:
            event: Event to check

        Returns:
            True if handler can process the event
        """
        pass

    @abstractmethod
    def handle(self, event: IEvent) -> bool:
        """
        Handle an event synchronously.

        Args:
            event: Event to process

        Returns:
            True if handled successfully, False otherwise
        """
        pass

    @abstractmethod
    async def handle_async(self, event: IEvent) -> bool:
        """
        Handle an event asynchronously.

        Args:
            event: Event to process

        Returns:
            True if handled successfully, False otherwise
        """
        pass

    def get_handler_info(self) -> Dict[str, Any]:
        """
        Get information about this handler.

        Returns:
            Dictionary containing handler information
        """
        return {
            "name": self.handler_name,
            "handled_types": self.handled_event_types,
            "is_async": self.is_async,
            "class": self.__class__.__name__,
        }


class EventHandlerBase(IEventHandler):
    """
    Base implementation for event handlers.

    Provides common functionality for event handlers including
    error handling, logging, and statistics tracking.
    """

    def __init__(
        self, handler_name: str, handled_types: List[str], is_async: bool = False
    ):
        """
        Initialize the event handler.

        Args:
            handler_name: Name of the handler
            handled_types: List of event types to handle
            is_async: Whether handler is asynchronous
        """
        self._handler_name = handler_name
        self._handled_types = handled_types
        self._is_async = is_async
        self._events_processed = 0
        self._events_failed = 0
        self._total_processing_time = 0.0
        self._enabled = True

    @property
    def handled_event_types(self) -> List[str]:
        """Get the list of handled event types."""
        return self._handled_types.copy()

    @property
    def handler_name(self) -> str:
        """Get the handler name."""
        return self._handler_name

    @property
    def is_async(self) -> bool:
        """Check if handler is asynchronous."""
        return self._is_async

    @property
    def is_enabled(self) -> bool:
        """Check if handler is enabled."""
        return self._enabled

    @property
    def events_processed(self) -> int:
        """Get the number of events processed."""
        return self._events_processed

    @property
    def events_failed(self) -> int:
        """Get the number of events that failed processing."""
        return self._events_failed

    @property
    def average_processing_time(self) -> float:
        """Get the average processing time per event."""
        if self._events_processed == 0:
            return 0.0
        return self._total_processing_time / self._events_processed

    def enable(self) -> None:
        """Enable the handler."""
        self._enabled = True

    def disable(self) -> None:
        """Disable the handler."""
        self._enabled = False

    def can_handle(self, event: IEvent) -> bool:
        """
        Check if this handler can process the given event.

        Args:
            event: Event to check

        Returns:
            True if handler can process the event
        """
        if not self._enabled:
            return False

        if "*" in self._handled_types:
            return True

        return event.event_type in self._handled_types

    def handle(self, event: IEvent) -> bool:
        """
        Handle an event synchronously.

        Args:
            event: Event to process

        Returns:
            True if handled successfully, False otherwise
        """
        if not self.can_handle(event):
            return False

        import time

        start_time = time.perf_counter()

        try:
            success = self._process_event(event)

            # Update statistics
            processing_time = time.perf_counter() - start_time
            self._total_processing_time += processing_time

            if success:
                self._events_processed += 1
            else:
                self._events_failed += 1

            return success

        except Exception as e:
            # Update statistics
            processing_time = time.perf_counter() - start_time
            self._total_processing_time += processing_time
            self._events_failed += 1

            # Add error to event
            event.add_processing_error(f"{self._handler_name}: {str(e)}")

            return False

    async def handle_async(self, event: IEvent) -> bool:
        """
        Handle an event asynchronously.

        Args:
            event: Event to process

        Returns:
            True if handled successfully, False otherwise
        """
        if not self.can_handle(event):
            return False

        import time

        start_time = time.perf_counter()

        try:
            success = await self._process_event_async(event)

            # Update statistics
            processing_time = time.perf_counter() - start_time
            self._total_processing_time += processing_time

            if success:
                self._events_processed += 1
            else:
                self._events_failed += 1

            return success

        except Exception as e:
            # Update statistics
            processing_time = time.perf_counter() - start_time
            self._total_processing_time += processing_time
            self._events_failed += 1

            # Add error to event
            event.add_processing_error(f"{self._handler_name}: {str(e)}")

            return False

    @abstractmethod
    def _process_event(self, event: IEvent) -> bool:
        """
        Process an event synchronously.

        Args:
            event: Event to process

        Returns:
            True if processed successfully
        """
        pass

    async def _process_event_async(self, event: IEvent) -> bool:
        """
        Process an event asynchronously.

        Default implementation calls synchronous version.
        Override for true async processing.

        Args:
            event: Event to process

        Returns:
            True if processed successfully
        """
        return self._process_event(event)

    def get_handler_info(self) -> Dict[str, Any]:
        """Get detailed handler information."""
        base_info = super().get_handler_info()
        base_info.update(
            {
                "enabled": self._enabled,
                "events_processed": self._events_processed,
                "events_failed": self._events_failed,
                "average_processing_time": self.average_processing_time,
                "success_rate": (
                    self._events_processed
                    / (self._events_processed + self._events_failed)
                    if (self._events_processed + self._events_failed) > 0
                    else 0.0
                ),
            }
        )
        return base_info

    def reset_statistics(self) -> None:
        """Reset processing statistics."""
        self._events_processed = 0
        self._events_failed = 0
        self._total_processing_time = 0.0

    def __str__(self) -> str:
        """String representation of the handler."""
        return f"{self._handler_name}({len(self._handled_types)} types)"

    def __repr__(self) -> str:
        """Detailed string representation of the handler."""
        return (
            f"{self.__class__.__name__}("
            f"name='{self._handler_name}', "
            f"types={self._handled_types}, "
            f"async={self._is_async}, "
            f"enabled={self._enabled})"
        )
