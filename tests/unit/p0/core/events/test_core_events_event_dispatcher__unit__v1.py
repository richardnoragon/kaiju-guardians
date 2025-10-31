#!/usr/bin/env python3
"""
Unit tests for EventDispatcher.

Tests cover:
- Handler registration and subscription management
- Synchronous and asynchronous event dispatch
- Priority-based handler execution
- Event queuing and batch processing
- Error handling and recovery
- Performance monitoring and statistics
- Thread safety and concurrent operations

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import asyncio
import time
import unittest
from typing import List
from unittest.mock import MagicMock, Mock, patch

from kaiju_guardians.core.events.implementations.event_dispatcher import (
    AsyncFunctionEventHandler,
    EventDispatcher,
    SyncFunctionEventHandler,
)
from kaiju_guardians.core.events.interfaces.i_event import (
    EventMetadata,
    EventPriority,
    IEvent,
)
from kaiju_guardians.core.events.interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
)
from kaiju_guardians.core.events.interfaces.i_event_handler import (
    EventHandlerBase,
    IEventHandler,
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
        """Validate the event."""
        return True

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "priority": self.priority.name,
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "data": self.data,
        }

    @classmethod
    def from_dict(cls, data):
        """Create from dictionary."""
        priority = EventPriority[data.get("priority", "NORMAL")]
        event_data = data.get("data", {})
        return cls(
            event_type=data["event_type"],
            priority=priority,
            **event_data,
        )


class TestEventHandler(EventHandlerBase):
    """Test event handler implementation."""

    def __init__(
        self,
        handler_name: str = "test_handler",
        handled_types: List[str] = None,
        should_succeed: bool = True,
        processing_delay: float = 0.0,
    ):
        super().__init__(handler_name, handled_types or ["test_event"])
        self.handled_events: List[IEvent] = []
        self.should_succeed = should_succeed
        self.processing_delay = processing_delay

    def _process_event(self, event: IEvent) -> bool:
        """Process event synchronously."""
        if self.processing_delay > 0:
            time.sleep(self.processing_delay)

        self.handled_events.append(event)
        return self.should_succeed


class AsyncTestEventHandler(EventHandlerBase):
    """Test async event handler implementation."""

    def __init__(
        self,
        handler_name: str = "async_test_handler",
        handled_types: List[str] = None,
        should_succeed: bool = True,
        processing_delay: float = 0.0,
    ):
        super().__init__(handler_name, handled_types or ["test_event"], is_async=True)
        self.handled_events: List[IEvent] = []
        self.should_succeed = should_succeed
        self.processing_delay = processing_delay

    def _process_event(self, event: IEvent) -> bool:
        """Not used for async handlers."""
        raise RuntimeError("Sync processing not supported")

    async def _process_event_async(self, event: IEvent) -> bool:
        """Process event asynchronously."""
        if self.processing_delay > 0:
            await asyncio.sleep(self.processing_delay)

        self.handled_events.append(event)
        return self.should_succeed


class TestEventDispatcher(unittest.TestCase):
    """Test cases for EventDispatcher."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = EventDispatcherConfig(
            max_queue_size=100,
            max_handlers_per_type=10,
            enable_async_processing=True,
            worker_threads=2,
        )
        self.dispatcher = EventDispatcher(self.config)
        self.dispatcher.start()

    def tearDown(self):
        """Clean up after tests."""
        self.dispatcher.stop()

    def test_dispatcher_initialization(self):
        """Test dispatcher initializes correctly."""
        self.assertIsNotNone(self.dispatcher)
        self.assertTrue(self.dispatcher.is_running())
        stats = self.dispatcher.get_statistics()
        self.assertEqual(stats["events_dispatched"], 0)
        self.assertEqual(stats["total_handlers"], 0)

    def test_handler_subscription(self):
        """Test handler subscription and registration."""
        handler = TestEventHandler("handler1")
        sub_id = self.dispatcher.subscribe("test_event", handler, priority=5)

        self.assertIsNotNone(sub_id)
        self.assertTrue(self.dispatcher.has_handlers("test_event"))
        self.assertEqual(len(self.dispatcher.get_handlers("test_event")), 1)

    def test_multiple_handler_subscription(self):
        """Test subscribing multiple handlers to same event type."""
        handler1 = TestEventHandler("handler1")
        handler2 = TestEventHandler("handler2")
        handler3 = TestEventHandler("handler3")

        sub_id1 = self.dispatcher.subscribe("test_event", handler1, priority=1)
        sub_id2 = self.dispatcher.subscribe("test_event", handler2, priority=3)
        sub_id3 = self.dispatcher.subscribe("test_event", handler3, priority=2)

        handlers = self.dispatcher.get_handlers("test_event")
        self.assertEqual(len(handlers), 3)

        # Check priority ordering (higher priority first)
        self.assertEqual(handlers[0].handler_name, "handler2")  # priority 3
        self.assertEqual(handlers[1].handler_name, "handler3")  # priority 2
        self.assertEqual(handlers[2].handler_name, "handler1")  # priority 1

    def test_handler_unsubscription_by_id(self):
        """Test unsubscribing handler by subscription ID."""
        handler = TestEventHandler("handler1")
        sub_id = self.dispatcher.subscribe("test_event", handler)

        self.assertTrue(self.dispatcher.has_handlers("test_event"))

        result = self.dispatcher.unsubscribe(sub_id)
        self.assertTrue(result)
        self.assertFalse(self.dispatcher.has_handlers("test_event"))

    def test_handler_unsubscription_by_handler(self):
        """Test unsubscribing all subscriptions for a handler."""
        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)
        self.dispatcher.subscribe("another_event", handler)

        removed_count = self.dispatcher.unsubscribe_handler(handler)
        self.assertEqual(removed_count, 2)
        self.assertFalse(self.dispatcher.has_handlers("test_event"))
        self.assertFalse(self.dispatcher.has_handlers("another_event"))

    def test_function_handler_subscription(self):
        """Test subscribing a function as event handler."""
        handled_events = []

        def handler_func(event: IEvent) -> bool:
            handled_events.append(event)
            return True

        sub_id = self.dispatcher.subscribe_function(
            "test_event", handler_func, "func_handler"
        )

        self.assertIsNotNone(sub_id)
        self.assertTrue(self.dispatcher.has_handlers("test_event"))

        # Test that function gets called
        event = TestEvent()
        self.dispatcher.dispatch(event)

        self.assertEqual(len(handled_events), 1)
        self.assertEqual(handled_events[0].event_id, event.event_id)

    def test_synchronous_dispatch(self):
        """Test synchronous event dispatch."""
        handler1 = TestEventHandler("handler1")
        handler2 = TestEventHandler("handler2")

        self.dispatcher.subscribe("test_event", handler1)
        self.dispatcher.subscribe("test_event", handler2)

        event = TestEvent()
        result = self.dispatcher.dispatch(event)

        self.assertTrue(result)
        self.assertTrue(event.is_processed)
        self.assertEqual(len(handler1.handled_events), 1)
        self.assertEqual(len(handler2.handled_events), 1)

    def test_dispatch_priority_ordering(self):
        """Test that handlers are called in priority order."""
        execution_order = []

        def make_handler(name: str) -> TestEventHandler:
            handler = TestEventHandler(name)
            original_process = handler._process_event

            def tracked_process(event):
                execution_order.append(name)
                return original_process(event)

            handler._process_event = tracked_process
            return handler

        handler1 = make_handler("low_priority")
        handler2 = make_handler("high_priority")
        handler3 = make_handler("medium_priority")

        self.dispatcher.subscribe("test_event", handler1, priority=1)
        self.dispatcher.subscribe("test_event", handler2, priority=10)
        self.dispatcher.subscribe("test_event", handler3, priority=5)

        event = TestEvent()
        self.dispatcher.dispatch(event)

        self.assertEqual(
            execution_order, ["high_priority", "medium_priority", "low_priority"]
        )

    def test_dispatch_no_handlers(self):
        """Test dispatching event with no handlers."""
        event = TestEvent("unknown_event")
        result = self.dispatcher.dispatch(event)

        self.assertFalse(result)
        self.assertFalse(event.is_processed)

    def test_dispatch_with_handler_error(self):
        """Test dispatch handles handler errors correctly."""
        handler1 = TestEventHandler("handler1", should_succeed=True)
        handler2 = TestEventHandler("handler2", should_succeed=False)
        handler2._process_event = Mock(side_effect=Exception("Handler error"))

        self.dispatcher.subscribe("test_event", handler1)
        self.dispatcher.subscribe("test_event", handler2)

        event = TestEvent()
        result = self.dispatcher.dispatch(event)

        # With error recovery enabled, dispatch should still succeed
        # if at least one handler succeeded
        self.assertTrue(result)
        self.assertEqual(len(handler1.handled_events), 1)
        self.assertGreater(len(event.processing_errors), 0)

    def test_async_dispatch(self):
        """Test asynchronous event dispatch."""

        async def run_test():
            handler1 = AsyncTestEventHandler("async_handler1")
            handler2 = AsyncTestEventHandler("async_handler2")

            self.dispatcher.subscribe("test_event", handler1)
            self.dispatcher.subscribe("test_event", handler2)

            event = TestEvent()
            result = await self.dispatcher.dispatch_async(event)

            self.assertTrue(result)
            self.assertTrue(event.is_processed)
            self.assertEqual(len(handler1.handled_events), 1)
            self.assertEqual(len(handler2.handled_events), 1)

        asyncio.run(run_test())

    def test_async_function_subscription(self):
        """Test subscribing async function as event handler."""

        async def run_test():
            handled_events = []

            async def async_handler_func(event: IEvent) -> bool:
                handled_events.append(event)
                await asyncio.sleep(0.001)
                return True

            sub_id = self.dispatcher.subscribe_async_function(
                "test_event", async_handler_func, "async_func_handler"
            )

            self.assertIsNotNone(sub_id)

            event = TestEvent()
            result = await self.dispatcher.dispatch_async(event)

            self.assertTrue(result)
            self.assertEqual(len(handled_events), 1)

        asyncio.run(run_test())

    def test_event_queuing(self):
        """Test event queuing functionality."""
        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)

        event1 = TestEvent()
        event2 = TestEvent()

        # Queue events
        self.assertTrue(self.dispatcher.queue_event(event1))
        self.assertTrue(self.dispatcher.queue_event(event2))

        # Process queued events
        processed_count = self.dispatcher.process_queued_events()

        self.assertEqual(processed_count, 2)
        self.assertEqual(len(handler.handled_events), 2)

    def test_queue_overflow_protection(self):
        """Test queue overflow protection."""
        # Create dispatcher with small queue
        small_config = EventDispatcherConfig(max_queue_size=2)
        small_dispatcher = EventDispatcher(small_config)
        small_dispatcher.start()

        try:
            event1 = TestEvent()
            event2 = TestEvent()
            event3 = TestEvent()

            self.assertTrue(small_dispatcher.queue_event(event1))
            self.assertTrue(small_dispatcher.queue_event(event2))
            self.assertFalse(small_dispatcher.queue_event(event3))  # Should fail

            stats = small_dispatcher.get_statistics()
            self.assertEqual(stats["events_queued"], 2)
            self.assertEqual(stats["queue"]["total_dropped"], 1)

        finally:
            small_dispatcher.stop()

    def test_async_queue_processing(self):
        """Test asynchronous queue processing."""

        async def run_test():
            handler = AsyncTestEventHandler("async_handler")
            self.dispatcher.subscribe("test_event", handler)

            event1 = TestEvent()
            event2 = TestEvent()

            self.dispatcher.queue_event(event1)
            self.dispatcher.queue_event(event2)

            processed_count = await self.dispatcher.process_queued_events_async()

            self.assertEqual(processed_count, 2)
            self.assertEqual(len(handler.handled_events), 2)

        asyncio.run(run_test())

    def test_batch_processing_limit(self):
        """Test batch processing respects max_events limit."""
        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)

        # Queue 10 events
        for _ in range(10):
            self.dispatcher.queue_event(TestEvent())

        # Process only 5
        processed_count = self.dispatcher.process_queued_events(max_events=5)

        self.assertEqual(processed_count, 5)
        self.assertEqual(len(handler.handled_events), 5)

        # Remaining 5 should still be in queue
        stats = self.dispatcher.get_statistics()
        self.assertEqual(stats["queue"]["current_size"], 5)

    def test_clear_handlers(self):
        """Test clearing handlers for event type."""
        handler1 = TestEventHandler("handler1")
        handler2 = TestEventHandler("handler2")

        self.dispatcher.subscribe("test_event", handler1)
        self.dispatcher.subscribe("test_event", handler2)
        self.dispatcher.subscribe("another_event", handler1)

        # Clear handlers for test_event
        removed_count = self.dispatcher.clear_handlers("test_event")
        self.assertEqual(removed_count, 2)
        self.assertFalse(self.dispatcher.has_handlers("test_event"))
        self.assertTrue(self.dispatcher.has_handlers("another_event"))

    def test_clear_all_handlers(self):
        """Test clearing all handlers."""
        handler1 = TestEventHandler("handler1")
        handler2 = TestEventHandler("handler2")

        self.dispatcher.subscribe("test_event", handler1)
        self.dispatcher.subscribe("another_event", handler2)

        removed_count = self.dispatcher.clear_handlers()
        self.assertEqual(removed_count, 2)
        self.assertFalse(self.dispatcher.has_handlers("test_event"))
        self.assertFalse(self.dispatcher.has_handlers("another_event"))

    def test_get_subscribed_types(self):
        """Test getting all subscribed event types."""
        handler = TestEventHandler("handler1")

        self.dispatcher.subscribe("event1", handler)
        self.dispatcher.subscribe("event2", handler)
        self.dispatcher.subscribe("event3", handler)

        subscribed_types = self.dispatcher.get_subscribed_types()
        self.assertEqual(len(subscribed_types), 3)
        self.assertIn("event1", subscribed_types)
        self.assertIn("event2", subscribed_types)
        self.assertIn("event3", subscribed_types)

    def test_statistics_tracking(self):
        """Test statistics are tracked correctly."""
        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)

        # Dispatch some events
        for _ in range(5):
            event = TestEvent()
            self.dispatcher.dispatch(event)

        stats = self.dispatcher.get_statistics()

        self.assertEqual(stats["events_dispatched"], 5)
        self.assertEqual(stats["events_processed"], 5)
        self.assertEqual(stats["events_failed"], 0)
        self.assertGreater(stats["total_processing_time"], 0)
        self.assertEqual(stats["success_rate"], 1.0)
        self.assertGreater(stats["uptime_seconds"], 0)

    def test_max_handlers_per_type_limit(self):
        """Test max handlers per type limit is enforced."""
        limited_config = EventDispatcherConfig(max_handlers_per_type=2)
        limited_dispatcher = EventDispatcher(limited_config)
        limited_dispatcher.start()

        try:
            handler1 = TestEventHandler("handler1")
            handler2 = TestEventHandler("handler2")
            handler3 = TestEventHandler("handler3")

            limited_dispatcher.subscribe("test_event", handler1)
            limited_dispatcher.subscribe("test_event", handler2)

            with self.assertRaises(ValueError):
                limited_dispatcher.subscribe("test_event", handler3)

        finally:
            limited_dispatcher.stop()

    def test_dispatcher_start_stop(self):
        """Test dispatcher start and stop lifecycle."""
        dispatcher = EventDispatcher()

        self.assertFalse(dispatcher.is_running())

        dispatcher.start()
        self.assertTrue(dispatcher.is_running())

        dispatcher.stop()
        self.assertFalse(dispatcher.is_running())

    def test_dispatch_when_not_running(self):
        """Test dispatch fails when dispatcher not running."""
        dispatcher = EventDispatcher()

        event = TestEvent()
        result = dispatcher.dispatch(event)

        self.assertFalse(result)

    def test_processing_timeout_warning(self):
        """Test warning logged for slow handlers."""
        # Create handler with delay
        slow_handler = TestEventHandler(
            "slow_handler", processing_delay=0.1  # 100ms delay
        )

        # Configure dispatcher with low timeout
        timeout_config = EventDispatcherConfig(max_processing_time_ms=50)
        timeout_dispatcher = EventDispatcher(timeout_config)
        timeout_dispatcher.start()

        try:
            timeout_dispatcher.subscribe("test_event", slow_handler)

            event = TestEvent()
            with self.assertLogs(level="WARNING") as logs:
                timeout_dispatcher.dispatch(event)

            # Check warning was logged
            warning_found = any(
                "exceeded processing time limit" in log for log in logs.output
            )
            self.assertTrue(warning_found)

        finally:
            timeout_dispatcher.stop()

    def test_thread_safety(self):
        """Test thread-safe operations."""
        import threading

        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)

        events_dispatched = []
        errors = []

        def dispatch_events(count: int):
            try:
                for _ in range(count):
                    event = TestEvent()
                    self.dispatcher.dispatch(event)
                    events_dispatched.append(event)
            except Exception as e:
                errors.append(e)

        # Create multiple threads
        threads = [
            threading.Thread(target=dispatch_events, args=(10,)) for _ in range(5)
        ]

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # Verify no errors occurred
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(events_dispatched), 50)
        self.assertEqual(len(handler.handled_events), 50)

    def test_string_representations(self):
        """Test string representations of dispatcher."""
        handler = TestEventHandler("handler1")
        self.dispatcher.subscribe("test_event", handler)

        str_repr = str(self.dispatcher)
        self.assertIn("EventDispatcher", str_repr)
        self.assertIn("running=True", str_repr)

        repr_repr = repr(self.dispatcher)
        self.assertIn("EventDispatcher", repr_repr)
        self.assertIn("handlers=1", repr_repr)


class TestSyncFunctionEventHandler(unittest.TestCase):
    """Test cases for SyncFunctionEventHandler wrapper."""

    def test_wrapper_initialization(self):
        """Test wrapper initializes correctly."""

        def handler_func(event: IEvent) -> bool:
            return True

        wrapper = SyncFunctionEventHandler(handler_func, "test_func", ["test_event"])

        self.assertEqual(wrapper.handler_name, "test_func")
        self.assertIn("test_event", wrapper.handled_types)
        self.assertFalse(wrapper.is_async)

    def test_wrapper_handles_event(self):
        """Test wrapper correctly handles events."""
        handled_events = []

        def handler_func(event: IEvent) -> bool:
            handled_events.append(event)
            return True

        wrapper = SyncFunctionEventHandler(handler_func, "test_func", ["test_event"])

        event = TestEvent()
        result = wrapper.handle(event)

        self.assertTrue(result)
        self.assertEqual(len(handled_events), 1)


class TestAsyncFunctionEventHandler(unittest.TestCase):
    """Test cases for AsyncFunctionEventHandler wrapper."""

    def test_async_wrapper_initialization(self):
        """Test async wrapper initializes correctly."""

        async def handler_func(event: IEvent) -> bool:
            return True

        wrapper = AsyncFunctionEventHandler(
            handler_func, "test_async_func", ["test_event"]
        )

        self.assertEqual(wrapper.handler_name, "test_async_func")
        self.assertIn("test_event", wrapper.handled_types)
        self.assertTrue(wrapper.is_async)

    def test_async_wrapper_handles_event(self):
        """Test async wrapper correctly handles events."""

        async def run_test():
            handled_events = []

            async def handler_func(event: IEvent) -> bool:
                handled_events.append(event)
                await asyncio.sleep(0.001)
                return True

            wrapper = AsyncFunctionEventHandler(
                handler_func, "test_async_func", ["test_event"]
            )

            event = TestEvent()
            result = await wrapper.handle_async(event)

            self.assertTrue(result)
            self.assertEqual(len(handled_events), 1)

        asyncio.run(run_test())

    def test_async_wrapper_sync_call_raises_error(self):
        """Test calling async wrapper synchronously raises error."""

        async def handler_func(event: IEvent) -> bool:
            return True

        wrapper = AsyncFunctionEventHandler(
            handler_func, "test_async_func", ["test_event"]
        )

        event = TestEvent()
        with self.assertRaises(RuntimeError):
            wrapper._process_event(event)


if __name__ == "__main__":
    unittest.main()
