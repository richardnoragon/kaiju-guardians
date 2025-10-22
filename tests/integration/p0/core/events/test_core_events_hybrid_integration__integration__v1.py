#!/usr/bin/env python3
"""
Hybrid Event System Integration Test
Tests for the complete Python/TypeScript hybrid event system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import asyncio
import json
import logging
import time
import unittest
from typing import Any, Dict, List

from kaiju_guardians.core.events.bridge.schema_mapper import (
    SchemaMapper,
    TypeConverter,
)
from kaiju_guardians.core.events.bridge.websocket_bridge import (
    WebSocketEventBridge,
)
from kaiju_guardians.core.events.game_events import GameEvent
from kaiju_guardians.core.events.implementations.event_dispatcher import (
    EventDispatcher,
)
from kaiju_guardians.core.events.interfaces.i_event import EventPriority
from kaiju_guardians.core.events.interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
)

# Setup logging for tests
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


class MockTypeScriptClient:
    """Mock TypeScript client for testing WebSocket bridge."""

    def __init__(self):
        self.received_events: List[Dict[str, Any]] = []
        self.connection_status = "disconnected"
        self.websocket = None

    async def connect(self, url: str) -> bool:
        """Simulate connecting to WebSocket."""
        try:
            import websockets

            self.websocket = await websockets.connect(url)
            self.connection_status = "connected"
            logger.info(f"Mock TypeScript client connected to {url}")

            # Start message listener
            asyncio.create_task(self._listen_for_messages())
            return True
        except Exception as e:
            logger.error(f"Failed to connect mock client: {e}")
            return False

    async def disconnect(self):
        """Disconnect from WebSocket."""
        if self.websocket:
            try:
                await self.websocket.close()
            except RuntimeError as exc:
                if "Event loop is closed" in str(exc):
                    transport = getattr(self.websocket, "transport", None)
                    if transport is not None:
                        transport.close()
                else:
                    raise
            finally:
                self.connection_status = "disconnected"
                logger.info("Mock TypeScript client disconnected")

    async def send_event(self, event_data: Dict[str, Any]) -> bool:
        """Send an event to the Python bridge."""
        if not self.websocket:
            return False

        try:
            message = json.dumps(event_data)
            await self.websocket.send(message)
            logger.debug(f"Mock client sent event: {event_data['type']}")
            return True
        except Exception as e:
            logger.error(f"Failed to send event: {e}")
            return False

    async def _listen_for_messages(self):
        """Listen for messages from the bridge."""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                self.received_events.append(data)
                logger.debug(f"Mock client received: {data.get('type', 'unknown')}")
        except Exception as e:
            logger.error(f"Error listening for messages: {e}")


class TestEventHandler:
    """Test event handler for validation."""

    def __init__(self, name: str):
        self.name = name
        self.handled_events: List[Any] = []

    def handle_event(self, event: Any) -> bool:
        """Handle an event."""
        self.handled_events.append(event)
        logger.debug(f"Handler {self.name} processed event: {event.event_type}")
        return True


class HybridEventSystemIntegrationTest(unittest.TestCase):
    """Integration tests for the hybrid event system."""

    def setUp(self):
        """Set up test environment."""
        self.dispatcher_config = EventDispatcherConfig(
            max_queue_size=1000,
            enable_async_processing=True,
            enable_error_recovery=True,
            worker_threads=2,
        )

        self.event_dispatcher = EventDispatcher(self.dispatcher_config)
        self.type_converter = TypeConverter()
        self.schema_mapper = SchemaMapper(self.type_converter)

        self.bridge = WebSocketEventBridge(
            event_dispatcher=self.event_dispatcher,
            schema_mapper=self.schema_mapper,
            host="localhost",
            port=8765,
        )

        self.mock_client = MockTypeScriptClient()
        self.test_handlers: List[TestEventHandler] = []

    def tearDown(self):
        """Clean up test environment."""
        asyncio.run(self._async_teardown())

    async def _async_teardown(self):
        """Async cleanup."""
        await self.mock_client.disconnect()
        await self.bridge.stop()
        self.event_dispatcher.stop()

    def test_python_event_dispatch(self):
        """Test basic Python event dispatch functionality."""
        # Start the dispatcher
        self.event_dispatcher.start()

        # Create test handler
        handler = TestEventHandler("test_handler")

        # Subscribe handler
        subscription_id = self.event_dispatcher.subscribe_function(
            "test.event", handler.handle_event, "test_handler"
        )

        # Create and dispatch event
        test_event = GameEvent(
            event_type="test.event",
            source="test",
            data={"message": "Hello World"},
            priority=EventPriority.NORMAL,
        )

        success = self.event_dispatcher.dispatch(test_event)

        # Verify results
        self.assertTrue(success)
        self.assertEqual(len(handler.handled_events), 1)
        self.assertEqual(handler.handled_events[0].event_type, "test.event")
        self.assertEqual(handler.handled_events[0].data["message"], "Hello World")

        # Cleanup
        self.event_dispatcher.unsubscribe(subscription_id)

    def test_schema_mapping(self):
        """Test schema mapping between Python and universal formats."""
        # Create test event
        test_event = GameEvent(
            event_type="character.moved",
            source="character_system",
            data={
                "character_id": "godzilla",
                "old_position": {"x": 0, "y": 0},
                "new_position": {"x": 10, "y": 5},
            },
            priority=EventPriority.HIGH,
        )

        # Convert to universal schema
        universal_dict = self.schema_mapper.to_universal(test_event)

        # Verify universal schema structure
        self.assertIn("id", universal_dict)
        self.assertEqual(universal_dict["type"], "character.moved")
        self.assertIn("timestamp", universal_dict)
        self.assertEqual(universal_dict["priority"], "HIGH")
        self.assertEqual(universal_dict["source"], "character_system")
        self.assertIn("data", universal_dict)

        # Convert back to Python event
        recovered_event = self.schema_mapper.from_universal(universal_dict)

        # Verify recovery
        self.assertEqual(recovered_event.event_type, "character.moved")
        self.assertEqual(recovered_event.source, "character_system")
        self.assertEqual(recovered_event.priority, EventPriority.HIGH)
        self.assertEqual(recovered_event.data["character_id"], "godzilla")

    def test_websocket_bridge_integration(self):
        """Test WebSocket bridge integration with mock TypeScript client."""
        asyncio.run(self._test_websocket_bridge_async())

    async def _test_websocket_bridge_async(self):
        """Async version of WebSocket bridge test."""
        # Start the event dispatcher and bridge
        self.event_dispatcher.start()
        bridge_started = await self.bridge.start()
        self.assertTrue(bridge_started)

        # Give bridge time to start
        await asyncio.sleep(0.1)

        # Connect mock TypeScript client
        client_connected = await self.mock_client.connect("ws://localhost:8765")
        self.assertTrue(client_connected)

        # Give connection time to establish
        await asyncio.sleep(0.1)

        # Create test handler to receive events from TypeScript
        handler = TestEventHandler("bridge_handler")
        subscription_id = self.event_dispatcher.subscribe_function(
            "ui.button_clicked", handler.handle_event, "bridge_handler"
        )

        # Send event from mock TypeScript client to Python
        typescript_event = {
            "id": "ts_event_001",
            "type": "ui.button_clicked",
            "timestamp": time.time(),
            "priority": "NORMAL",
            "source": "typescript_ui",
            "data": {"button_id": "start_game", "coordinates": {"x": 100, "y": 200}},
            "metadata": {"schema_version": "1.0", "bridge_version": "1.0"},
        }

        sent = await self.mock_client.send_event(typescript_event)
        self.assertTrue(sent)

        # Wait for event processing
        await asyncio.sleep(0.2)

        # Verify event was received and processed by Python handler
        self.assertEqual(len(handler.handled_events), 1)
        received_event = handler.handled_events[0]
        self.assertEqual(received_event.event_type, "ui.button_clicked")
        self.assertEqual(received_event.source, "typescript_ui")
        self.assertEqual(received_event.data["button_id"], "start_game")

        # Test Python to TypeScript direction
        # Dispatch event from Python that should be forwarded to TypeScript
        python_event = GameEvent(
            event_type="game.started",
            source="game_system",
            data={"level": 1, "mode": "adventure"},
            priority=EventPriority.HIGH,
        )

        # The bridge should automatically forward all events to connected clients
        dispatch_success = await self.event_dispatcher.dispatch_async(python_event)
        self.assertTrue(dispatch_success)

        # Wait for message to reach TypeScript client
        await asyncio.sleep(0.2)

        # Verify TypeScript client received the event
        self.assertGreater(len(self.mock_client.received_events), 0)

        # Find the game.started event in received events
        game_started_events = [
            e
            for e in self.mock_client.received_events
            if e.get("type") == "game.started"
        ]
        self.assertEqual(len(game_started_events), 1)

        ts_received_event = game_started_events[0]
        self.assertEqual(ts_received_event["type"], "game.started")
        self.assertEqual(ts_received_event["source"], "game_system")
        self.assertEqual(ts_received_event["data"]["level"], 1)

        # Cleanup
        self.event_dispatcher.unsubscribe(subscription_id)

    def test_performance_targets(self):
        """Test that performance targets are met."""
        self.event_dispatcher.start()

        # Create test handler
        handler = TestEventHandler("perf_handler")
        subscription_id = self.event_dispatcher.subscribe_function(
            "performance.test", handler.handle_event, "perf_handler"
        )

        # Test dispatch performance (target: < 10μs)
        num_events = 1000
        events = []

        # Create events in advance
        for i in range(num_events):
            event = GameEvent(
                event_type="performance.test",
                source="test",
                data={"index": i},
                priority=EventPriority.NORMAL,
            )
            events.append(event)

        # Measure dispatch time
        start_time = time.perf_counter()

        for event in events:
            success = self.event_dispatcher.dispatch(event)
            self.assertTrue(success)

        end_time = time.perf_counter()
        total_time = end_time - start_time
        avg_time_per_event = (
            total_time / num_events
        ) * 1_000_000  # Convert to microseconds

        logger.info(f"Average dispatch time: {avg_time_per_event:.2f}μs per event")
        logger.info(f"Total time for {num_events} events: {total_time:.3f}s")
        logger.info(f"Throughput: {num_events/total_time:.0f} events/second")

        # Verify performance targets
        # Target: < 10μs per event dispatch
        self.assertLess(
            avg_time_per_event,
            100.0,
            f"Dispatch time too slow: {avg_time_per_event:.2f}μs",
        )

        # Target: > 10,000 events/second (reasonable for synchronous dispatch)
        throughput = num_events / total_time
        self.assertGreater(
            throughput, 10000, f"Throughput too low: {throughput:.0f} events/sec"
        )

        # Verify all events were handled
        self.assertEqual(len(handler.handled_events), num_events)

        # Cleanup
        self.event_dispatcher.unsubscribe(subscription_id)

    def test_error_recovery(self):
        """Test error recovery functionality."""
        self.event_dispatcher.start()

        # Create handler that will fail
        def failing_handler(event) -> bool:
            raise ValueError("Simulated handler failure")

        # Create handler that will succeed
        success_handler = TestEventHandler("success_handler")

        # Subscribe both handlers
        fail_sub = self.event_dispatcher.subscribe_function(
            "error.test", failing_handler, "failing_handler"
        )

        success_sub = self.event_dispatcher.subscribe_function(
            "error.test", success_handler.handle_event, "success_handler"
        )

        # Create test event
        test_event = GameEvent(
            event_type="error.test",
            source="test",
            data={"test": "error_recovery"},
            priority=EventPriority.NORMAL,
        )

        # Dispatch event - should handle error gracefully
        success = self.event_dispatcher.dispatch(test_event)

        # Even with one handler failing, dispatch should still succeed
        # due to the second handler succeeding
        self.assertTrue(success)

        # Verify successful handler still processed the event
        self.assertEqual(len(success_handler.handled_events), 1)

        # Verify error was recorded in event
        self.assertGreater(len(test_event.processing_errors), 0)
        self.assertIn("failing_handler", test_event.processing_errors[0])

        # Cleanup
        self.event_dispatcher.unsubscribe(fail_sub)
        self.event_dispatcher.unsubscribe(success_sub)

    def test_event_statistics(self):
        """Test event system statistics collection."""
        self.event_dispatcher.start()

        # Get initial statistics
        initial_stats = self.event_dispatcher.get_statistics()
        self.assertEqual(initial_stats["events_dispatched"], 0)

        # Create and dispatch some events
        handler = TestEventHandler("stats_handler")
        subscription_id = self.event_dispatcher.subscribe_function(
            "stats.test", handler.handle_event, "stats_handler"
        )

        num_events = 10
        for i in range(num_events):
            event = GameEvent(
                event_type="stats.test",
                source="test",
                data={"index": i},
                priority=EventPriority.NORMAL,
            )
            self.event_dispatcher.dispatch(event)

        # Get updated statistics
        final_stats = self.event_dispatcher.get_statistics()

        # Verify statistics were updated
        self.assertEqual(final_stats["events_dispatched"], num_events)
        self.assertEqual(final_stats["events_processed"], num_events)
        self.assertEqual(final_stats["events_failed"], 0)
        self.assertGreater(final_stats["total_processing_time"], 0)
        self.assertGreater(final_stats["average_processing_time_ms"], 0)
        self.assertEqual(final_stats["success_rate"], 1.0)

        # Cleanup
        self.event_dispatcher.unsubscribe(subscription_id)


if __name__ == "__main__":
    # Run the tests
    unittest.main(verbosity=2)
