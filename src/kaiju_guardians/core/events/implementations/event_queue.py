#!/usr/bin/env python3
"""
Event Queue Implementation
High-performance event queue with priority support.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import heapq
import threading
from collections import deque
from typing import Any, Dict, Optional

from ..interfaces.i_event import IEvent, EventPriority


class EventQueue:
    """
    Basic FIFO event queue implementation.

    Provides thread-safe event queuing with basic statistics
    and overflow protection.
    """

    def __init__(self, max_size: int = 10000):
        """
        Initialize the event queue.

        Args:
            max_size: Maximum number of events in queue
        """
        self._max_size = max_size
        self._queue = deque()
        self._lock = threading.RLock()

        # Statistics
        self._total_enqueued = 0
        self._total_dequeued = 0
        self._total_dropped = 0
        self._peak_size = 0

        # State
        self._is_running = False

    def enqueue(self, event: IEvent) -> bool:
        """
        Add an event to the queue.

        Args:
            event: Event to add

        Returns:
            True if added successfully, False if queue is full
        """
        with self._lock:
            if len(self._queue) >= self._max_size:
                self._total_dropped += 1
                return False

            self._queue.append(event)
            self._total_enqueued += 1

            # Update peak size
            current_size = len(self._queue)
            if current_size > self._peak_size:
                self._peak_size = current_size

            return True

    def dequeue(self) -> Optional[IEvent]:
        """
        Remove and return the next event from the queue.

        Returns:
            Next event or None if queue is empty
        """
        with self._lock:
            if not self._queue:
                return None

            event = self._queue.popleft()
            self._total_dequeued += 1
            return event

    def peek(self) -> Optional[IEvent]:
        """
        Look at the next event without removing it.

        Returns:
            Next event or None if queue is empty
        """
        with self._lock:
            if not self._queue:
                return None
            return self._queue[0]

    def size(self) -> int:
        """Get the current queue size."""
        with self._lock:
            return len(self._queue)

    def is_empty(self) -> bool:
        """Check if the queue is empty."""
        with self._lock:
            return len(self._queue) == 0

    def is_full(self) -> bool:
        """Check if the queue is full."""
        with self._lock:
            return len(self._queue) >= self._max_size

    def clear(self) -> int:
        """
        Clear all events from the queue.

        Returns:
            Number of events removed
        """
        with self._lock:
            count = len(self._queue)
            self._queue.clear()
            return count

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get queue statistics.

        Returns:
            Dictionary containing queue statistics
        """
        with self._lock:
            return {
                "current_size": len(self._queue),
                "max_size": self._max_size,
                "total_enqueued": self._total_enqueued,
                "total_dequeued": self._total_dequeued,
                "total_dropped": self._total_dropped,
                "peak_size": self._peak_size,
                "is_running": self._is_running,
                "utilization": (
                    len(self._queue) / self._max_size if self._max_size > 0 else 0.0
                ),
                "drop_rate": (
                    self._total_dropped / self._total_enqueued
                    if self._total_enqueued > 0
                    else 0.0
                ),
            }

    def start(self) -> bool:
        """
        Start the queue.

        Returns:
            True if started successfully
        """
        with self._lock:
            self._is_running = True
            return True

    def stop(self) -> bool:
        """
        Stop the queue.

        Returns:
            True if stopped successfully
        """
        with self._lock:
            self._is_running = False
            return True

    def is_running(self) -> bool:
        """Check if the queue is running."""
        with self._lock:
            return self._is_running

    def __len__(self) -> int:
        """Get the queue size."""
        return self.size()

    def __bool__(self) -> bool:
        """Check if queue has events."""
        return not self.is_empty()

    def __str__(self) -> str:
        """String representation of the queue."""
        return f"EventQueue(size={self.size()}, max={self._max_size})"

    def __repr__(self) -> str:
        """Detailed string representation of the queue."""
        stats = self.get_statistics()
        return (
            f"EventQueue("
            f"size={stats['current_size']}, "
            f"max={stats['max_size']}, "
            f"enqueued={stats['total_enqueued']}, "
            f"dequeued={stats['total_dequeued']}, "
            f"dropped={stats['total_dropped']})"
        )


class PriorityEventQueue:
    """
    Priority-based event queue implementation.

    Events are processed based on priority level, with higher
    priority events processed first. Within the same priority,
    events are processed in FIFO order.
    """

    def __init__(self, max_size: int = 10000):
        """
        Initialize the priority event queue.

        Args:
            max_size: Maximum number of events in queue
        """
        self._max_size = max_size
        self._heap = []  # Min-heap for priority ordering
        self._lock = threading.RLock()
        self._sequence = 0  # For FIFO ordering within same priority

        # Statistics
        self._total_enqueued = 0
        self._total_dequeued = 0
        self._total_dropped = 0
        self._peak_size = 0
        self._priority_stats = {priority: 0 for priority in EventPriority}

        # State
        self._is_running = False

    def enqueue(self, event: IEvent) -> bool:
        """
        Add an event to the priority queue.

        Args:
            event: Event to add

        Returns:
            True if added successfully, False if queue is full
        """
        with self._lock:
            if len(self._heap) >= self._max_size:
                self._total_dropped += 1
                return False

            # Create priority tuple: (negative_priority, sequence, event)
            # Negative priority for max-heap behavior (higher priority first)
            # Sequence for FIFO within same priority
            priority_value = -event.priority.value
            sequence = self._sequence
            self._sequence += 1

            heapq.heappush(self._heap, (priority_value, sequence, event))

            self._total_enqueued += 1
            self._priority_stats[event.priority] += 1

            # Update peak size
            current_size = len(self._heap)
            if current_size > self._peak_size:
                self._peak_size = current_size

            return True

    def dequeue(self) -> Optional[IEvent]:
        """
        Remove and return the highest priority event from the queue.

        Returns:
            Highest priority event or None if queue is empty
        """
        with self._lock:
            if not self._heap:
                return None

            _, _, event = heapq.heappop(self._heap)
            self._total_dequeued += 1
            return event

    def peek(self) -> Optional[IEvent]:
        """
        Look at the highest priority event without removing it.

        Returns:
            Highest priority event or None if queue is empty
        """
        with self._lock:
            if not self._heap:
                return None
            return self._heap[0][2]  # Return the event from the tuple

    def peek_priority(self) -> Optional[EventPriority]:
        """
        Get the priority of the next event to be processed.

        Returns:
            Priority of next event or None if queue is empty
        """
        event = self.peek()
        return event.priority if event else None

    def size(self) -> int:
        """Get the current queue size."""
        with self._lock:
            return len(self._heap)

    def size_by_priority(self, priority: EventPriority) -> int:
        """
        Get the number of events with specific priority.

        Args:
            priority: Priority level to count

        Returns:
            Number of events with the specified priority
        """
        with self._lock:
            count = 0
            for _, _, event in self._heap:
                if event.priority == priority:
                    count += 1
            return count

    def is_empty(self) -> bool:
        """Check if the queue is empty."""
        with self._lock:
            return len(self._heap) == 0

    def is_full(self) -> bool:
        """Check if the queue is full."""
        with self._lock:
            return len(self._heap) >= self._max_size

    def clear(self) -> int:
        """
        Clear all events from the queue.

        Returns:
            Number of events removed
        """
        with self._lock:
            count = len(self._heap)
            self._heap.clear()
            self._sequence = 0
            return count

    def clear_priority(self, priority: EventPriority) -> int:
        """
        Clear all events with specific priority.

        Args:
            priority: Priority level to clear

        Returns:
            Number of events removed
        """
        with self._lock:
            original_heap = self._heap.copy()
            self._heap.clear()

            removed_count = 0
            for priority_value, sequence, event in original_heap:
                if event.priority != priority:
                    heapq.heappush(self._heap, (priority_value, sequence, event))
                else:
                    removed_count += 1

            return removed_count

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get queue statistics.

        Returns:
            Dictionary containing queue statistics
        """
        with self._lock:
            priority_distribution = {}
            for priority in EventPriority:
                priority_distribution[priority.name] = self.size_by_priority(priority)

            return {
                "current_size": len(self._heap),
                "max_size": self._max_size,
                "total_enqueued": self._total_enqueued,
                "total_dequeued": self._total_dequeued,
                "total_dropped": self._total_dropped,
                "peak_size": self._peak_size,
                "is_running": self._is_running,
                "utilization": (
                    len(self._heap) / self._max_size if self._max_size > 0 else 0.0
                ),
                "drop_rate": (
                    self._total_dropped / self._total_enqueued
                    if self._total_enqueued > 0
                    else 0.0
                ),
                "priority_distribution": priority_distribution,
                "next_priority": (
                    next_priority.name
                    if (next_priority := self.peek_priority()) is not None
                    else None
                ),
            }

    def start(self) -> bool:
        """
        Start the queue.

        Returns:
            True if started successfully
        """
        with self._lock:
            self._is_running = True
            return True

    def stop(self) -> bool:
        """
        Stop the queue.

        Returns:
            True if stopped successfully
        """
        with self._lock:
            self._is_running = False
            return True

    def is_running(self) -> bool:
        """Check if the queue is running."""
        with self._lock:
            return self._is_running

    def __len__(self) -> int:
        """Get the queue size."""
        return self.size()

    def __bool__(self) -> bool:
        """Check if queue has events."""
        return not self.is_empty()

    def __str__(self) -> str:
        """String representation of the queue."""
        next_priority = self.peek_priority()
        priority_str = next_priority.name if next_priority else "None"
        return f"PriorityEventQueue(size={self.size()}, next={priority_str})"

    def __repr__(self) -> str:
        """Detailed string representation of the queue."""
        stats = self.get_statistics()
        return (
            f"PriorityEventQueue("
            f"size={stats['current_size']}, "
            f"max={stats['max_size']}, "
            f"enqueued={stats['total_enqueued']}, "
            f"dequeued={stats['total_dequeued']}, "
            f"dropped={stats['total_dropped']}, "
            f"next_priority={stats['next_priority']})"
        )
