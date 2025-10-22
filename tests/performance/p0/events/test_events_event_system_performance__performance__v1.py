#!/usr/bin/env python3
"""
Performance benchmarks for Event System.

Validates performance targets:
- Event dispatch < 10μs (99th percentile)
- Throughput > 100,000 events/second
- Queue operations < 1μs
- Memory usage < 100MB for 10,000 events
- Zero memory leaks over extended operation

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import asyncio
import gc
import os
import statistics
import time
import unittest
from typing import List

import psutil

from kaiju_guardians.core.events.implementations.event_dispatcher import (
    EventDispatcher,
)
from kaiju_guardians.core.events.implementations.event_queue import (
    EventQueue,
    PriorityEventQueue,
)
from kaiju_guardians.core.events.interfaces.i_event import (
    EventPriority,
    IEvent,
)
from kaiju_guardians.core.events.interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
)
from kaiju_guardians.core.events.interfaces.i_event_handler import (
    EventHandlerBase,
)


class TestEvent(IEvent):
    """Lightweight test event for benchmarking."""

    def __init__(
        self,
        event_type: str = "perf_test",
        priority: EventPriority = EventPriority.NORMAL,
    ):
        super().__init__(event_type, priority)

    def validate(self) -> bool:
        return True

    def to_dict(self):
        return {"event_type": self.event_type}

    @classmethod
    def from_dict(cls, data):
        return cls(event_type=data["event_type"])


class NoOpHandler(EventHandlerBase):
    """Minimal handler for performance testing."""

    def __init__(self):
        super().__init__("noop_handler", ["perf_test"])
        self.count = 0

    def _process_event(self, event: IEvent) -> bool:
        self.count += 1
        return True


class PerformanceBenchmarks(unittest.TestCase):
    """Performance benchmark tests for Event System."""

    @classmethod
    def setUpClass(cls):
        """Set up for all benchmark tests."""
        cls.process = psutil.Process(os.getpid())

    def setUp(self):
        """Set up for each test."""
        # Force garbage collection before each test
        gc.collect()
        self.initial_memory = self.get_memory_usage()

    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        return self.process.memory_info().rss / 1024 / 1024

    def measure_latency(self, operations: List[float], percentile: float = 99) -> dict:
        """Measure latency statistics."""
        if not operations:
            return {}

        sorted_ops = sorted(operations)
        percentile_idx = int(len(sorted_ops) * (percentile / 100.0))

        return {
            "min_us": min(operations),
            "max_us": max(operations),
            "mean_us": statistics.mean(operations),
            "median_us": statistics.median(operations),
            f"p{int(percentile)}_us": sorted_ops[percentile_idx],
            "stddev_us": (statistics.stdev(operations) if len(operations) > 1 else 0),
        }

    def test_event_dispatch_latency(self):
        """Benchmark event dispatch latency (TARGET: <10μs p99)."""
        config = EventDispatcherConfig()
        dispatcher = EventDispatcher(config)
        dispatcher.start()

        handler = NoOpHandler()
        dispatcher.subscribe("perf_test", handler)

        # Warm up
        for _ in range(1000):
            dispatcher.dispatch(TestEvent())

        # Measure dispatch latency
        latencies = []
        num_events = 10000

        for _ in range(num_events):
            event = TestEvent()

            start = time.perf_counter()
            dispatcher.dispatch(event)
            end = time.perf_counter()

            latency_us = (end - start) * 1_000_000
            latencies.append(latency_us)

        dispatcher.stop()

        stats = self.measure_latency(latencies, percentile=99)

        print(f"\n{'=' * 60}")
        print("Event Dispatch Latency Benchmark")
        print(f"{'=' * 60}")
        print(f"Events processed: {num_events:,}")
        print(f"Min latency: {stats['min_us']:.2f}μs")
        print(f"Mean latency: {stats['mean_us']:.2f}μs")
        print(f"Median latency: {stats['median_us']:.2f}μs")
        print(f"P99 latency: {stats['p99_us']:.2f}μs")
        print(f"Max latency: {stats['max_us']:.2f}μs")
        print(f"Std dev: {stats['stddev_us']:.2f}μs")
        print(f"{'=' * 60}\n")

        # Validate target: P99 < 10μs
        self.assertLess(
            stats["p99_us"],
            10.0,
            f"P99 latency {stats['p99_us']:.2f}μs exceeds 10μs target",
        )

    def test_event_throughput(self):
        """Benchmark event throughput (TARGET: >100k events/sec)."""
        config = EventDispatcherConfig()
        dispatcher = EventDispatcher(config)
        dispatcher.start()

        handler = NoOpHandler()
        dispatcher.subscribe("perf_test", handler)

        # Measure throughput over 1 second
        num_events = 150000
        events = [TestEvent() for _ in range(num_events)]

        start_time = time.perf_counter()

        for event in events:
            dispatcher.dispatch(event)

        end_time = time.perf_counter()
        duration = end_time - start_time

        dispatcher.stop()

        throughput = num_events / duration

        print(f"\n{'=' * 60}")
        print("Event Throughput Benchmark")
        print(f"{'=' * 60}")
        print(f"Events: {num_events:,}")
        print(f"Duration: {duration:.3f}s")
        print(f"Throughput: {throughput:,.0f} events/sec")
        print(f"{'=' * 60}\n")

        # Validate target: > 100k events/sec
        self.assertGreater(
            throughput,
            100000,
            f"Throughput {throughput:,.0f} below 100k events/sec target",
        )

    def test_queue_enqueue_latency(self):
        """Benchmark queue enqueue latency (TARGET: <1μs)."""
        queue = EventQueue(max_size=100000)
        queue.start()

        # Warm up
        for _ in range(1000):
            queue.enqueue(TestEvent())
        queue.clear()

        # Measure enqueue latency
        latencies = []
        num_operations = 10000

        for _ in range(num_operations):
            event = TestEvent()

            start = time.perf_counter()
            queue.enqueue(event)
            end = time.perf_counter()

            latency_us = (end - start) * 1_000_000
            latencies.append(latency_us)

        queue.stop()

        stats = self.measure_latency(latencies, percentile=99)

        print(f"\n{'=' * 60}")
        print("Queue Enqueue Latency Benchmark")
        print(f"{'=' * 60}")
        print(f"Operations: {num_operations:,}")
        print(f"Min latency: {stats['min_us']:.2f}μs")
        print(f"Mean latency: {stats['mean_us']:.2f}μs")
        print(f"Median latency: {stats['median_us']:.2f}μs")
        print(f"P99 latency: {stats['p99_us']:.2f}μs")
        print(f"{'=' * 60}\n")

        # Validate target: P99 < 1μs
        self.assertLess(
            stats["p99_us"],
            1.0,
            f"P99 enqueue latency {stats['p99_us']:.2f}μs exceeds 1μs",
        )

    def test_priority_queue_ordering_performance(self):
        """Benchmark priority queue with mixed priorities."""
        queue = PriorityEventQueue(max_size=100000)
        queue.start()

        num_events = 10000

        # Enqueue events with random priorities
        start_time = time.perf_counter()

        for i in range(num_events):
            priority = [
                EventPriority.LOW,
                EventPriority.NORMAL,
                EventPriority.HIGH,
                EventPriority.CRITICAL,
            ][i % 4]
            queue.enqueue(TestEvent(priority=priority))

        enqueue_time = time.perf_counter() - start_time

        # Dequeue all events (should maintain priority order)
        start_time = time.perf_counter()
        prev_priority = EventPriority.CRITICAL

        dequeued_count = 0
        while not queue.is_empty():
            event = queue.dequeue()
            if event:
                # Verify priority ordering
                self.assertLessEqual(
                    event.priority.value,
                    prev_priority.value,
                )
                prev_priority = event.priority
                dequeued_count += 1

        dequeue_time = time.perf_counter() - start_time

        queue.stop()

        print(f"\n{'=' * 60}")
        print("Priority Queue Performance Benchmark")
        print(f"{'=' * 60}")
        print(f"Events: {num_events:,}")
        print(f"Enqueue time: {enqueue_time:.3f}s")
        print(f"Dequeue time: {dequeue_time:.3f}s")
        print(f"Enqueue throughput: {num_events / enqueue_time:,.0f} ops/sec")
        print(f"Dequeue throughput: {num_events / dequeue_time:,.0f} ops/sec")
        print(f"{'=' * 60}\n")

        self.assertEqual(dequeued_count, num_events)

    def test_async_dispatch_performance(self):
        """Benchmark async event dispatch performance."""

        async def run_benchmark():
            config = EventDispatcherConfig(enable_async_processing=True)
            dispatcher = EventDispatcher(config)
            dispatcher.start()

            handler = NoOpHandler()
            dispatcher.subscribe("perf_test", handler)

            num_events = 10000
            events = [TestEvent() for _ in range(num_events)]

            start_time = time.perf_counter()

            for event in events:
                await dispatcher.dispatch_async(event)

            end_time = time.perf_counter()
            duration = end_time - start_time

            dispatcher.stop()

            throughput = num_events / duration

            print(f"\n{'=' * 60}")
            print("Async Event Dispatch Benchmark")
            print(f"{'=' * 60}")
            print(f"Events: {num_events:,}")
            print(f"Duration: {duration:.3f}s")
            print(f"Throughput: {throughput:,.0f} events/sec")
            print(f"{'=' * 60}\n")

            return throughput

        throughput = asyncio.run(run_benchmark())

        # Async should still be reasonably fast
        self.assertGreater(throughput, 10000, "Async throughput too low")

    def test_memory_usage(self):
        """Benchmark memory usage (TARGET: <100MB for 10k events)."""
        initial_memory = self.get_memory_usage()

        queue = PriorityEventQueue(max_size=20000)
        queue.start()

        # Create and enqueue events
        num_events = 10000
        for _ in range(num_events):
            queue.enqueue(TestEvent())

        memory_with_events = self.get_memory_usage()
        memory_used = memory_with_events - initial_memory

        # Get queue statistics
        stats = queue.get_statistics()

        queue.stop()

        print(f"\n{'=' * 60}")
        print("Memory Usage Benchmark")
        print(f"{'=' * 60}")
        print(f"Events stored: {num_events:,}")
        print(f"Initial memory: {initial_memory:.2f} MB")
        print(f"Memory with events: {memory_with_events:.2f} MB")
        print(f"Memory used: {memory_used:.2f} MB")
        print(f"Memory per event: {(memory_used * 1024) / num_events:.2f} KB")
        print(f"{'=' * 60}\n")

        # Validate target: < 100MB for 10k events
        self.assertLess(
            memory_used,
            100.0,
            f"Memory usage {memory_used:.2f}MB exceeds 100MB target",
        )

    def test_memory_leak_detection(self):
        """Test for memory leaks over extended operation."""
        config = EventDispatcherConfig()
        dispatcher = EventDispatcher(config)
        dispatcher.start()

        handler = NoOpHandler()
        dispatcher.subscribe("perf_test", handler)

        # Measure memory at start
        gc.collect()
        start_memory = self.get_memory_usage()

        # Run multiple cycles
        num_cycles = 10
        events_per_cycle = 1000

        for cycle in range(num_cycles):
            for _ in range(events_per_cycle):
                event = TestEvent()
                dispatcher.dispatch(event)

            # Force garbage collection after each cycle
            gc.collect()

        # Measure memory at end
        end_memory = self.get_memory_usage()
        memory_growth = end_memory - start_memory

        dispatcher.stop()

        print(f"\n{'=' * 60}")
        print("Memory Leak Detection")
        print(f"{'=' * 60}")
        print(f"Cycles: {num_cycles}")
        print(f"Events per cycle: {events_per_cycle:,}")
        print(f"Total events: {num_cycles * events_per_cycle:,}")
        print(f"Start memory: {start_memory:.2f} MB")
        print(f"End memory: {end_memory:.2f} MB")
        print(f"Memory growth: {memory_growth:.2f} MB")
        print(f"{'=' * 60}\n")

        # Allow small growth but detect significant leaks
        # (< 10MB growth for 10k events is acceptable)
        self.assertLess(
            memory_growth,
            10.0,
            f"Potential memory leak: {memory_growth:.2f}MB growth",
        )

    def test_handler_execution_overhead(self):
        """Benchmark handler execution overhead."""
        config = EventDispatcherConfig()
        dispatcher = EventDispatcher(config)
        dispatcher.start()

        # Test with 1, 5, and 10 handlers
        handler_counts = [1, 5, 10]
        results = {}

        for handler_count in handler_counts:
            # Register handlers
            for i in range(handler_count):
                handler = NoOpHandler()
                dispatcher.subscribe("perf_test", handler)

            # Measure dispatch time
            num_events = 5000
            start_time = time.perf_counter()

            for _ in range(num_events):
                dispatcher.dispatch(TestEvent())

            duration = time.perf_counter() - start_time
            avg_latency_us = (duration / num_events) * 1_000_000

            results[handler_count] = {
                "duration": duration,
                "avg_latency_us": avg_latency_us,
                "throughput": num_events / duration,
            }

            # Clear for next test
            dispatcher.clear_handlers()

        dispatcher.stop()

        print(f"\n{'=' * 60}")
        print("Handler Execution Overhead Benchmark")
        print(f"{'=' * 60}")
        for handler_count, stats in results.items():
            print(f"\nHandlers: {handler_count}")
            print(f"  Avg latency: {stats['avg_latency_us']:.2f}μs")
            print(f"  Throughput: {stats['throughput']:,.0f} events/sec")
        print(f"{'=' * 60}\n")

        # Overhead should scale linearly
        overhead_1 = results[1]["avg_latency_us"]
        overhead_10 = results[10]["avg_latency_us"]

        # 10 handlers shouldn't be more than 15x slower than 1
        # (allows some overhead beyond linear)
        self.assertLess(
            overhead_10 / overhead_1,
            15.0,
            "Handler execution overhead scales poorly",
        )


if __name__ == "__main__":
    # Run benchmarks
    unittest.main(verbosity=2)
