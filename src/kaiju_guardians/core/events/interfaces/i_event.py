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
from abc import ABC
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

    def _ensure_internal_state(self) -> None:
        """Ensure tracking flags exist even when __init__ is bypassed."""
        if not hasattr(self, "_processed"):
            self._processed = False
        if not hasattr(self, "_processing_errors"):
            self._processing_errors = []

    def _ensure_metadata(self) -> None:
        """Ensure metadata is available for consumers that expect it."""
        if not hasattr(self, "_metadata") or self._metadata is None:
            self._metadata = EventMetadata()

    def _ensure_priority(self) -> None:
        """Ensure an event priority is available."""
        if not hasattr(self, "_priority") or self._priority is None:
            self._priority = EventPriority.NORMAL

    def _ensure_data(self) -> None:
        """Ensure data payload storage exists."""
        if not hasattr(self, "_data") or self._data is None:
            self._data = {}

    @property
    def event_type(self) -> str:
        """Get the event type identifier."""
        return self._event_type

    @property
    def priority(self) -> EventPriority:
        """Get the event priority."""
        self._ensure_priority()
        return self._priority

    @property
    def metadata(self) -> EventMetadata:
        """Get the event metadata."""
        self._ensure_metadata()
        return self._metadata

    @property
    def event_id(self) -> str:
        """Get the unique event identifier."""
        return self._metadata.event_id

    @property
    def timestamp(self) -> float:
        """Get the event timestamp."""
        self._ensure_metadata()
        return self._metadata.timestamp

    @property
    def data(self) -> Dict[str, Any]:
        """Get the event data."""
        self._ensure_data()
        return self._data.copy()

    @property
    def is_processed(self) -> bool:
        """Check if the event has been processed."""
        self._ensure_internal_state()
        return self._processed

    @property
    def processing_errors(self) -> list[str]:
        """Get any processing errors."""
        self._ensure_internal_state()
        return self._processing_errors.copy()

    def mark_processed(self) -> None:
        """Mark the event as processed."""
        self._ensure_internal_state()
        self._processed = True

    def add_processing_error(self, error: str) -> None:
        """Add a processing error."""
        self._ensure_internal_state()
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
        self._ensure_data()
        return key in self._data

    def validate(self) -> bool:
        """Basic validation hook that can be overridden by subclasses."""
        self._ensure_data()
        self._ensure_metadata()
        self._ensure_priority()
        return True

    def to_dict(self) -> Dict[str, Any]:
        """Provide a generic dictionary representation for simple events."""
        metadata_obj = self.metadata
        data_payload = self.data

        metadata_dict: Dict[str, Any] = {
            "event_id": metadata_obj.event_id,
            "timestamp": metadata_obj.timestamp,
            "source": metadata_obj.source,
            "correlation_id": metadata_obj.correlation_id,
            "user_id": metadata_obj.user_id,
            "session_id": metadata_obj.session_id,
            "tags": dict(metadata_obj.tags),
        }

        return {
            "event_type": self.event_type,
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "priority": self.priority.name,
            "data": data_payload,
            "is_processed": self.is_processed,
            "processing_errors": self.processing_errors,
            "metadata": metadata_dict,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IEvent":
        """Fallback factory that must be overridden for structured events."""
        message = (
            f"{cls.__name__} must implement from_dict() to support" " deserialisation"
        )
        raise NotImplementedError(message)

    def __str__(self) -> str:
        """String representation of the event."""
        return f"{self.event_type}({self.event_id})"

    def __repr__(self) -> str:
        """Detailed string representation of the event."""
        metadata_obj = self.metadata
        return (
            f"{self.__class__.__name__}("
            f"event_type='{self.event_type}', "
            f"priority={self.priority.name}, "
            f"event_id='{metadata_obj.event_id}', "
            f"timestamp={metadata_obj.timestamp}, "
            f"processed={self.is_processed})"
        )

    def __eq__(self, other: object) -> bool:
        """Check equality based on event ID."""
        if not isinstance(other, IEvent):
            return False
        return self.event_id == other.event_id

    def __hash__(self) -> int:
        """Hash based on event ID."""
        return hash(self.event_id)

    def __lt__(self, other: object) -> bool:
        """Compare events for priority ordering (higher priority first)."""
        if not isinstance(other, IEvent):
            return NotImplemented

        # Higher priority values come first
        if self.priority.value != other.priority.value:
            return self.priority.value > other.priority.value

        # If same priority, older events come first
        return self.timestamp < other.timestamp
