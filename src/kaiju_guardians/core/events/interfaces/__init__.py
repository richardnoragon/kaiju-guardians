#!/usr/bin/env python3
"""
Event System Interfaces
Core interfaces for the event system.
"""

from .i_event import IEvent, EventPriority
from .i_event_dispatcher import IEventDispatcher
from .i_event_handler import IEventHandler

__all__ = [
    "IEvent",
    "EventPriority",
    "IEventDispatcher",
    "IEventHandler",
]
