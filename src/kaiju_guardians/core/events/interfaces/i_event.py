#!/usr/bin/env python3
"""
Core Event Interface
Base interface for all events in the system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EventPriority(Enum):
    """Event priority levels for processing order."""

    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@dataclass
class EventMetadata:
    """Metadata for event tracking and debugging."""

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    source: Optional[str] = None
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)


class IEvent(ABC):
    """
    Base interface for all events in the system.

    Events are immutable data structures that represent something
    that has happened in the system. They carry information about
    the occurrence and can be processed by multiple handlers.
    """

    def __init__(
        self,
        event_type: str,
        priority: EventPriority = EventPriority.NORMAL,
        metadata: Optional[EventMetadata] = None,
        **kwargs,
    ):
        """
        Initialize the event.

        Args:
            event_type: Type identifier for the event
            priority: Processing priority level
            metadata: Optional metadata for tracking
            **kwargs: Additional event data
        """
        self._event_type = event_type
        self._priority = priority
        self._metadata = metadata or EventMetadata()
        self._data = kwargs
        self._processed = False
        self._processing_errors: list[str] = []

    @property
    def event_type(self) -> str:
        """Get the event type identifier."""
        return self._event_type

    @property
    def priority(self) -> EventPriority:
        """Get the event priority."""
        return self._priority

    @property
    def metadata(self) -> EventMetadata:
        """Get the event metadata."""
        return self._metadata

    @property
    def event_id(self) -> str:
        """Get the unique event identifier."""
        return self._metadata.event_id

    @property
    def timestamp(self) -> float:
        """Get the event timestamp."""
        return self._metadata.timestamp

    @property
    def data(self) -> Dict[str, Any]:
        """Get the event data."""
        return self._data.copy()

    @property
    def is_processed(self) -> bool:
        """Check if the event has been processed."""
        return self._processed

    @property
    def processing_errors(self) -> list[str]:
        """Get any processing errors."""
        return self._processing_errors.copy()

    def mark_processed(self) -> None:
        """Mark the event as processed."""
        self._processed = True

    def add_processing_error(self, error: str) -> None:
        """Add a processing error."""
        self._processing_errors.append(error)

    def get_data(self, key: str, default: Any = None) -> Any:
        """
        Get a specific data value.

        Args:
            key: Data key to retrieve
            default: Default value if key not found

        Returns:
            The data value or default
        """
        return self._data.get(key, default)

    def has_data(self, key: str) -> bool:
        """
        Check if event has specific data key.

        Args:
            key: Data key to check

        Returns:
            True if key exists, False otherwise
        """
        return key in self._data

    @abstractmethod
    def validate(self) -> bool:
        """
        Validate the event data.

        Returns:
            True if event is valid, False otherwise
        """
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert event to dictionary representation.

        Returns:
            Dictionary representation of the event
        """
        pass

    @classmethod
    @abstractmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IEvent":
        """
        Create event from dictionary representation.

        Args:
            data: Dictionary containing event data

        Returns:
            Event instance
        """
        pass

    def __str__(self) -> str:
        """String representation of the event."""
        return f"{self._event_type}({self._metadata.event_id})"

    def __repr__(self) -> str:
        """Detailed string representation of the event."""
        return (
            f"{self.__class__.__name__}("
            f"event_type='{self._event_type}', "
            f"priority={self._priority.name}, "
            f"event_id='{self._metadata.event_id}', "
            f"timestamp={self._metadata.timestamp}, "
            f"processed={self._processed})"
        )

    def __eq__(self, other) -> bool:
        """Check equality based on event ID."""
        if not isinstance(other, IEvent):
            return False
        return self._metadata.event_id == other._metadata.event_id

    def __hash__(self) -> int:
        """Hash based on event ID."""
        return hash(self._metadata.event_id)

    def __lt__(self, other) -> bool:
        """Compare events for priority ordering (higher priority first)."""
        if not isinstance(other, IEvent):
            return NotImplemented

        # Higher priority values come first
        if self._priority.value != other._priority.value:
            return self._priority.value > other._priority.value

        # If same priority, older events come first
        return self._metadata.timestamp < other._metadata.timestamp
