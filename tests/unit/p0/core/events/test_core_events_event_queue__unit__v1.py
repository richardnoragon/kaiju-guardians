#!/usr/bin/env python3
"""
Unit tests for Event Queue implementations.

Tests cover:
- EventQueue (FIFO queue)
- PriorityEventQueue (priority-based queue)
- Queue overflow protection
- Statistics tracking
- Thread safety
- Performance characteristics

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import threading
import time
import unittest
from typing import List

from kaiju_guardians.core.events.implementations.event_queue import (
    EventQueue,
    PriorityEventQueue,
)
from kaiju_guardians.core.events.interfaces.i_event import (
    EventPriority,
    IEvent,
)


class TestEvent(IEvent):
    """Test event implementation."""

    def __init__(
        self,
        event_type: str = "test_event",
        priority: EventPriority = EventPriority.NORMAL,
        **kwargs,
    ):
        super().__init__(event_type, priority, **kwargs)

    def validate(self) -> bool:
        return True

    def to_dict(self):
        return {
            "event_type": self.event_type,
            "priority": self.priority.name,
            "event_id": self.event_id,
        }

    @classmethod
    def from_dict(cls, data):
        priority = EventPriority[data.get("priority", "NORMAL")]
        return cls(event_type=data["event_type"], priority=priority)


class TestEventQueue(unittest.TestCase):
    """Test cases for basic EventQueue (FIFO)."""

    def setUp(self):
        """Set up test fixtures."""
        self.queue = EventQueue(max_size=10)
        self.queue.start()

    def tearDown(self):
        """Clean up after tests."""
        self.queue.stop()

    def test_queue_initialization(self):
        """Test queue initializes correctly."""
        self.assertIsNotNone(self.queue)
        self.assertTrue(self.queue.is_empty())
        self.assertEqual(self.queue.size(), 0)
        self.assertTrue(self.queue.is_running())

    def test_enqueue_single_event(self):
        """Test enqueueing a single event."""
        event = TestEvent()
        result = self.queue.enqueue(event)

        self.assertTrue(result)
        self.assertFalse(self.queue.is_empty())
        self.assertEqual(self.queue.size(), 1)

    def test_dequeue_single_event(self):
        """Test dequeueing a single event."""
        event = TestEvent()
        self.queue.enqueue(event)

        dequeued_event = self.queue.dequeue()

        self.assertIsNotNone(dequeued_event)
        self.assertEqual(dequeued_event.event_id, event.event_id)
        self.assertTrue(self.queue.is_empty())

    def test_fifo_ordering(self):
        """Test FIFO ordering is maintained."""
        events = [TestEvent() for _ in range(5)]

        for event in events:
            self.queue.enqueue(event)

        dequeued_events = []
        while not self.queue.is_empty():
            dequeued_events.append(self.queue.dequeue())

        for original, dequeued in zip(events, dequeued_events):
            self.assertEqual(original.event_id, dequeued.event_id)

    def test_dequeue_empty_queue(self):
        """Test dequeueing from empty queue returns None."""
        result = self.queue.dequeue()
        self.assertIsNone(result)

    def test_peek_event(self):
        """Test peeking at next event without removing it."""
        event = TestEvent()
        self.queue.enqueue(event)

        peeked_event = self.queue.peek()

        self.assertIsNotNone(peeked_event)
        self.assertEqual(peeked_event.event_id, event.event_id)
        self.assertEqual(self.queue.size(), 1)  # Event still in queue

    def test_peek_empty_queue(self):
        """Test peeking at empty queue returns None."""
        result = self.queue.peek()
        self.assertIsNone(result)

    def test_queue_overflow_protection(self):
        """Test queue rejects events when full."""
        # Fill queue to capacity
        for _ in range(10):
            self.queue.enqueue(TestEvent())

        self.assertTrue(self.queue.is_full())

        # Try to add one more
        overflow_event = TestEvent()
        result = self.queue.enqueue(overflow_event)

        self.assertFalse(result)
        self.assertEqual(self.queue.size(), 10)

    def test_clear_queue(self):
        """Test clearing all events from queue."""
        for _ in range(5):
            self.queue.enqueue(TestEvent())

        cleared_count = self.queue.clear()

        self.assertEqual(cleared_count, 5)
        self.assertTrue(self.queue.is_empty())
        self.assertEqual(self.queue.size(), 0)

    def test_queue_statistics(self):
        """Test queue statistics tracking."""
        # Enqueue events
        for _ in range(3):
            self.queue.enqueue(TestEvent())

        # Dequeue some
        self.queue.dequeue()
        self.queue.dequeue()

        # Try overflow
        small_queue = EventQueue(max_size=2)
        small_queue.start()
        small_queue.enqueue(TestEvent())
        small_queue.enqueue(TestEvent())
        small_queue.enqueue(TestEvent())  # Should be dropped

        stats = small_queue.get_statistics()

        self.assertEqual(stats["total_enqueued"], 2)
        self.assertEqual(stats["total_dropped"], 1)
        self.assertGreater(stats["drop_rate"], 0)

        small_queue.stop()

    def test_thread_safety(self):
        """Test thread-safe operations."""
        large_queue = EventQueue(max_size=1000)
        large_queue.start()

        enqueued_events = []
        errors = []

        def enqueue_events(count: int):
            try:
                for _ in range(count):
                    event = TestEvent()
                    large_queue.enqueue(event)
                    enqueued_events.append(event)
            except Exception as e:
                errors.append(e)

        # Create multiple threads
        threads = [
            threading.Thread(target=enqueue_events, args=(20,)) for _ in range(5)
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Verify no errors and all events queued
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(enqueued_events), 100)
        self.assertEqual(large_queue.size(), 100)

        large_queue.stop()

    def test_queue_utilization(self):
        """Test utilization calculation."""
        # Queue at 50% capacity
        for _ in range(5):
            self.queue.enqueue(TestEvent())

        stats = self.queue.get_statistics()
        self.assertEqual(stats["utilization"], 0.5)

    def test_string_representations(self):
        """Test string representations."""
        self.queue.enqueue(TestEvent())
        self.queue.enqueue(TestEvent())

        str_repr = str(self.queue)
        self.assertIn("EventQueue", str_repr)
        self.assertIn("size=2", str_repr)

        repr_repr = repr(self.queue)
        self.assertIn("EventQueue", repr_repr)

    def test_length_and_bool(self):
        """Test __len__ and __bool__ magic methods."""
        self.assertEqual(len(self.queue), 0)
        self.assertFalse(bool(self.queue))

        self.queue.enqueue(TestEvent())

        self.assertEqual(len(self.queue), 1)
        self.assertTrue(bool(self.queue))


class TestPriorityEventQueue(unittest.TestCase):
    """Test cases for PriorityEventQueue."""

    def setUp(self):
        """Set up test fixtures."""
        self.queue = PriorityEventQueue(max_size=20)
        self.queue.start()

    def tearDown(self):
        """Clean up after tests."""
        self.queue.stop()

    def test_priority_queue_initialization(self):
        """Test priority queue initializes correctly."""
        self.assertIsNotNone(self.queue)
        self.assertTrue(self.queue.is_empty())
        self.assertEqual(self.queue.size(), 0)

    def test_priority_ordering(self):
        """Test events are dequeued in priority order."""
        low_priority = TestEvent("low", EventPriority.LOW)
        normal_priority = TestEvent("normal", EventPriority.NORMAL)
        high_priority = TestEvent("high", EventPriority.HIGH)
        critical_priority = TestEvent("critical", EventPriority.CRITICAL)

        # Enqueue in random order
        self.queue.enqueue(normal_priority)
        self.queue.enqueue(low_priority)
        self.queue.enqueue(critical_priority)
        self.queue.enqueue(high_priority)

        # Dequeue and verify order: CRITICAL > HIGH > NORMAL > LOW
        self.assertEqual(self.queue.dequeue().event_id, critical_priority.event_id)
        self.assertEqual(self.queue.dequeue().event_id, high_priority.event_id)
        self.assertEqual(self.queue.dequeue().event_id, normal_priority.event_id)
        self.assertEqual(self.queue.dequeue().event_id, low_priority.event_id)

    def test_fifo_within_same_priority(self):
        """Test FIFO ordering within same priority level."""
        events = [TestEvent(f"event{i}", EventPriority.NORMAL) for i in range(5)]

        for event in events:
            self.queue.enqueue(event)

        dequeued_events = []
        while not self.queue.is_empty():
            dequeued_events.append(self.queue.dequeue())

        # Should maintain FIFO order for same priority
        for original, dequeued in zip(events, dequeued_events):
            self.assertEqual(original.event_id, dequeued.event_id)

    def test_peek_highest_priority(self):
        """Test peek returns highest priority event."""
        low_event = TestEvent("low", EventPriority.LOW)
        high_event = TestEvent("high", EventPriority.HIGH)

        self.queue.enqueue(low_event)
        self.queue.enqueue(high_event)

        peeked = self.queue.peek()
        self.assertEqual(peeked.event_id, high_event.event_id)

    def test_peek_priority(self):
        """Test peek_priority returns next priority level."""
        self.assertIsNone(self.queue.peek_priority())

        event = TestEvent("test", EventPriority.HIGH)
        self.queue.enqueue(event)

        self.assertEqual(self.queue.peek_priority(), EventPriority.HIGH)

    def test_size_by_priority(self):
        """Test counting events by priority."""
        self.queue.enqueue(TestEvent("e1", EventPriority.LOW))
        self.queue.enqueue(TestEvent("e2", EventPriority.LOW))
        self.queue.enqueue(TestEvent("e3", EventPriority.HIGH))
        self.queue.enqueue(TestEvent("e4", EventPriority.HIGH))
        self.queue.enqueue(TestEvent("e5", EventPriority.HIGH))

        self.assertEqual(self.queue.size_by_priority(EventPriority.LOW), 2)
        self.assertEqual(self.queue.size_by_priority(EventPriority.HIGH), 3)
        self.assertEqual(self.queue.size_by_priority(EventPriority.NORMAL), 0)

    def test_clear_by_priority(self):
        """Test clearing events of specific priority."""
        self.queue.enqueue(TestEvent("e1", EventPriority.LOW))
        self.queue.enqueue(TestEvent("e2", EventPriority.HIGH))
        self.queue.enqueue(TestEvent("e3", EventPriority.LOW))

        removed_count = self.queue.clear_priority(EventPriority.LOW)

        self.assertEqual(removed_count, 2)
        self.assertEqual(self.queue.size(), 1)
        self.assertEqual(self.queue.peek().priority, EventPriority.HIGH)

    def test_priority_distribution_statistics(self):
        """Test priority distribution in statistics."""
        self.queue.enqueue(TestEvent("e1", EventPriority.LOW))
        self.queue.enqueue(TestEvent("e2", EventPriority.NORMAL))
        self.queue.enqueue(TestEvent("e3", EventPriority.NORMAL))
        self.queue.enqueue(TestEvent("e4", EventPriority.HIGH))

        stats = self.queue.get_statistics()
        distribution = stats["priority_distribution"]

        self.assertEqual(distribution["LOW"], 1)
        self.assertEqual(distribution["NORMAL"], 2)
        self.assertEqual(distribution["HIGH"], 1)
        self.assertEqual(distribution["CRITICAL"], 0)

    def test_next_priority_in_statistics(self):
        """Test next_priority in statistics."""
        stats = self.queue.get_statistics()
        self.assertIsNone(stats["next_priority"])

        self.queue.enqueue(TestEvent("e1", EventPriority.NORMAL))
        self.queue.enqueue(TestEvent("e2", EventPriority.HIGH))

        stats = self.queue.get_statistics()
        self.assertEqual(stats["next_priority"], "HIGH")

    def test_priority_queue_overflow(self):
        """Test priority queue overflow handling."""
        small_queue = PriorityEventQueue(max_size=3)
        small_queue.start()

        # Fill queue
        small_queue.enqueue(TestEvent("e1", EventPriority.LOW))
        small_queue.enqueue(TestEvent("e2", EventPriority.NORMAL))
        small_queue.enqueue(TestEvent("e3", EventPriority.HIGH))

        # Try to add critical priority (should fail)
        result = small_queue.enqueue(TestEvent("e4", EventPriority.CRITICAL))

        self.assertFalse(result)

        stats = small_queue.get_statistics()
        self.assertEqual(stats["total_dropped"], 1)

        small_queue.stop()

    def test_thread_safety_with_priorities(self):
        """Test thread-safe operations with different priorities."""
        large_queue = PriorityEventQueue(max_size=1000)
        large_queue.start()

        def enqueue_priority_events(priority: EventPriority, count: int):
            for _ in range(count):
                large_queue.enqueue(TestEvent("test", priority))

        threads = [
            threading.Thread(
                target=enqueue_priority_events,
                args=(EventPriority.LOW, 20),
            ),
            threading.Thread(
                target=enqueue_priority_events,
                args=(EventPriority.NORMAL, 20),
            ),
            threading.Thread(
                target=enqueue_priority_events,
                args=(EventPriority.HIGH, 20),
            ),
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        self.assertEqual(large_queue.size(), 60)

        # First dequeued should be HIGH priority
        first_event = large_queue.dequeue()
        self.assertEqual(first_event.priority, EventPriority.HIGH)

        large_queue.stop()

    def test_string_representations_with_priority(self):
        """Test string representations show priority info."""
        self.queue.enqueue(TestEvent("test", EventPriority.HIGH))

        str_repr = str(self.queue)
        self.assertIn("PriorityEventQueue", str_repr)
        self.assertIn("HIGH", str_repr)

        repr_repr = repr(self.queue)
        self.assertIn("PriorityEventQueue", repr_repr)
        self.assertIn("next_priority=HIGH", repr_repr)


if __name__ == "__main__":
    unittest.main()
