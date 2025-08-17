#!/usr/bin/env python3
"""
Event Queue Interface
Interface for event queuing systems.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .i_event import IEvent


class IEventQueue(ABC):
    """
    Interface for event queues.

    Event queues manage the storage and retrieval of events for
    asynchronous processing.
    """

    @abstractmethod
    def enqueue(self, event: IEvent) -> bool:
        """
        Add an event to the queue.

        Args:
            event: Event to add to the queue

        Returns:
            True if event was queued successfully
        """
        pass

    @abstractmethod
    def dequeue(self) -> Optional[IEvent]:
        """
        Remove and return the next event from the queue.

        Returns:
            Next event in queue, or None if queue is empty
        """
        pass

    @abstractmethod
    def peek(self) -> Optional[IEvent]:
        """
        Return the next event without removing it.

        Returns:
            Next event in queue, or None if queue is empty
        """
        pass

    @abstractmethod
    def size(self) -> int:
        """
        Get the current queue size.

        Returns:
            Number of events in the queue
        """
        pass

    @abstractmethod
    def is_empty(self) -> bool:
        """
        Check if the queue is empty.

        Returns:
            True if queue is empty
        """
        pass

    @abstractmethod
    def is_full(self) -> bool:
        """
        Check if the queue is full.

        Returns:
            True if queue is at capacity
        """
        pass

    @abstractmethod
    def clear(self) -> int:
        """
        Remove all events from the queue.

        Returns:
            Number of events removed
        """
        pass

    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get queue statistics.

        Returns:
            Dictionary containing queue statistics
        """
        pass

    @abstractmethod
    def start(self) -> bool:
        """
        Start the queue processing.

        Returns:
            True if started successfully
        """
        pass

    @abstractmethod
    def stop(self) -> bool:
        """
        Stop the queue processing.

        Returns:
            True if stopped successfully
        """
        pass

    @abstractmethod
    def is_running(self) -> bool:
        """
        Check if the queue is running.

        Returns:
            True if queue is running
        """
        pass


class IEventQueueConfig(ABC):
    """Interface for event queue configuration."""

    @abstractmethod
    def get_max_size(self) -> int:
        """Get maximum queue size."""
        pass

    @abstractmethod
    def get_overflow_strategy(self) -> str:
        """Get overflow handling strategy."""
        pass

    @abstractmethod
    def is_priority_enabled(self) -> bool:
        """Check if priority queuing is enabled."""
        pass

    @abstractmethod
    def get_persistence_enabled(self) -> bool:
        """Check if queue persistence is enabled."""
        pass


class EventQueueConfig(IEventQueueConfig):
    """Default implementation of event queue configuration."""

    def __init__(
        self,
        max_size: int = 10000,
        overflow_strategy: str = "drop_oldest",  # drop_oldest, newest, block
        enable_priority: bool = True,
        enable_persistence: bool = False,
        persistence_path: Optional[str] = None,
    ):
        """
        Initialize queue configuration.

        Args:
            max_size: Maximum number of events in queue
            overflow_strategy: How to handle queue overflow
            enable_priority: Whether to use priority-based ordering
            enable_persistence: Whether to persist queue to disk
            persistence_path: Path for queue persistence file
        """
        self._max_size = max_size
        self._overflow_strategy = overflow_strategy
        self._enable_priority = enable_priority
        self._enable_persistence = enable_persistence
        self._persistence_path = persistence_path

    def get_max_size(self) -> int:
        """Get maximum queue size."""
        return self._max_size

    def get_overflow_strategy(self) -> str:
        """Get overflow handling strategy."""
        return self._overflow_strategy

    def is_priority_enabled(self) -> bool:
        """Check if priority queuing is enabled."""
        return self._enable_priority

    def get_persistence_enabled(self) -> bool:
        """Check if queue persistence is enabled."""
        return self._enable_persistence

    @property
    def persistence_path(self) -> Optional[str]:
        """Get persistence file path."""
        return self._persistence_path

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "max_size": self._max_size,
            "overflow_strategy": self._overflow_strategy,
            "enable_priority": self._enable_priority,
            "enable_persistence": self._enable_persistence,
            "persistence_path": self._persistence_path,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventQueueConfig":
        """Create configuration from dictionary."""
        return cls(**data)

    def __repr__(self) -> str:
        """String representation of configuration."""
        return f"EventQueueConfig({self.to_dict()})"
