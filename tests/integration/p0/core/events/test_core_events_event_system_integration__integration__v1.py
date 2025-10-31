#!/usr/bin/env python3
"""
Event System Integration Tests
Tests for the complete event system integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import asyncio
from typing import List

import pytest

from kaiju_guardians.core.events.game_events import (
    CharacterEvent,
    EventTypes,
    create_character_spawned_event,
    create_puzzle_completed_event,
)
from kaiju_guardians.core.events.implementations.event_bus import EventBus
from kaiju_guardians.core.events.implementations.event_dispatcher import (
    EventDispatcher,
)
from kaiju_guardians.core.events.interfaces.i_event import IEvent
from kaiju_guardians.core.events.interfaces.i_event_handler import (
    EventHandlerBase,
)


class TestEventHandler(EventHandlerBase):
    """Test event handler for integration tests."""

    def __init__(self, handler_name: str):
        super().__init__(handler_name, [], is_async=False)
        self.received_events: List[IEvent] = []

    def can_handle(self, event: IEvent) -> bool:
        """Accept all events for testing."""
        return True

    def _process_event(self, event: IEvent) -> bool:
        """Process and record the event."""
        self.received_events.append(event)
        return True


class AsyncTestEventHandler(EventHandlerBase):
    """Async test event handler for integration tests."""

    def __init__(self, handler_name: str):
        super().__init__(handler_name, [], is_async=True)
        self.received_events: List[IEvent] = []

    def can_handle(self, event: IEvent) -> bool:
        """Accept all events for testing."""
        return True

    def _process_event(self, event: IEvent) -> bool:
        """Should not be called for async handlers."""
        raise RuntimeError("Sync method called on async handler")

    async def _process_event_async(self, event: IEvent) -> bool:
        """Process and record the event asynchronously."""
        await asyncio.sleep(0.01)  # Simulate async work
        self.received_events.append(event)
        return True


class TestEventSystemIntegration:
    """Integration tests for the event system."""

    def test_basic_event_dispatch(self):
        """Test basic event dispatching."""
        # Create dispatcher
        dispatcher = EventDispatcher()
        dispatcher.start()

        # Create handler
        handler = TestEventHandler("test_handler")

        # Subscribe handler
        sub_id = dispatcher.subscribe("test.event", handler)
        assert sub_id is not None

        # Create and dispatch event
        event = CharacterEvent("test.event", "char_1")
        success = dispatcher.dispatch(event)

        assert success
        assert len(handler.received_events) == 1
        assert handler.received_events[0].event_type == "test.event"
        assert handler.received_events[0].data["character_id"] == "char_1"

        # Cleanup
        dispatcher.stop()

    @pytest.mark.asyncio
    async def test_async_event_dispatch(self):
        """Test asynchronous event dispatching."""
        # Create dispatcher
        dispatcher = EventDispatcher()
        dispatcher.start()

        # Create async handler
        handler = AsyncTestEventHandler("async_test_handler")

        # Subscribe handler
        sub_id = dispatcher.subscribe("test.async", handler)
        assert sub_id is not None

        # Create and dispatch event
        event = CharacterEvent("test.async", "char_2")
        success = await dispatcher.dispatch_async(event)

        assert success
        assert len(handler.received_events) == 1
        assert handler.received_events[0].event_type == "test.async"

        # Cleanup
        dispatcher.stop()

    def test_event_bus_integration(self):
        """Test event bus with multiple domains."""
        # Create event bus
        bus = EventBus()
        bus.start()

        # Create dispatchers for different domains
        game_dispatcher = bus.create_dispatcher("game")
        ui_dispatcher = bus.create_dispatcher("ui")

        # Create handlers
        game_handler = TestEventHandler("game_handler")
        ui_handler = TestEventHandler("ui_handler")

        # Subscribe handlers to their domains
        game_dispatcher.subscribe(EventTypes.CHARACTER_SPAWNED, game_handler)
        ui_dispatcher.subscribe(EventTypes.UI_BUTTON_CLICKED, ui_handler)

        # Create events
        char_event = create_character_spawned_event(
            "godzilla", {"x": 100, "y": 200}, "kaiju"
        )
        ui_event = CharacterEvent(EventTypes.UI_BUTTON_CLICKED, "start_button")

        # Publish events to specific domains
        bus.publish("game", char_event)
        bus.publish("ui", ui_event)

        # Verify handlers received appropriate events
        assert len(game_handler.received_events) == 1
        assert (
            game_handler.received_events[0].event_type == EventTypes.CHARACTER_SPAWNED
        )

        assert len(ui_handler.received_events) == 1
        assert ui_handler.received_events[0].event_type == EventTypes.UI_BUTTON_CLICKED

        # Cleanup
        bus.stop()

    def test_event_broadcasting(self):
        """Test event broadcasting across domains."""
        # Create event bus
        bus = EventBus()
        bus.start()

        # Create multiple dispatchers
        game_dispatcher = bus.create_dispatcher("game")
        audio_dispatcher = bus.create_dispatcher("audio")
        ui_dispatcher = bus.create_dispatcher("ui")

        # Create handlers
        game_handler = TestEventHandler("game_handler")
        audio_handler = TestEventHandler("audio_handler")
        ui_handler = TestEventHandler("ui_handler")

        # Subscribe all handlers to the same event type
        event_type = "global.notification"
        game_dispatcher.subscribe(event_type, game_handler)
        audio_dispatcher.subscribe(event_type, audio_handler)
        ui_dispatcher.subscribe(event_type, ui_handler)

        # Create and broadcast event
        event = CharacterEvent(event_type, "system")
        domains_reached = bus.broadcast(event)

        # Verify all domains received the event
        assert domains_reached == 3
        assert len(game_handler.received_events) == 1
        assert len(audio_handler.received_events) == 1
        assert len(ui_handler.received_events) == 1

        # Test broadcasting with exclusions
        game_handler.received_events.clear()
        audio_handler.received_events.clear()
        ui_handler.received_events.clear()

        event2 = CharacterEvent(event_type, "system")
        domains_reached = bus.broadcast(event2, exclude_domains=["audio"])

        # Verify only non-excluded domains received the event
        assert domains_reached == 2
        assert len(game_handler.received_events) == 1
        assert len(audio_handler.received_events) == 0
        assert len(ui_handler.received_events) == 1

        # Cleanup
        bus.stop()

    def test_global_handlers(self):
        """Test global event handlers."""
        # Create event bus
        bus = EventBus()
        bus.start()

        # Create dispatcher and handler
        _ = bus.create_dispatcher("game")
        global_handler = TestEventHandler("global_handler")

        # Subscribe global handler
        bus.subscribe_global(global_handler)

        # Create and publish event
        event = create_puzzle_completed_event("puzzle_1", 45.5, 1000)
        bus.publish("game", event)

        # Verify global handler received the event
        assert len(global_handler.received_events) == 1
        assert (
            global_handler.received_events[0].event_type == EventTypes.PUZZLE_COMPLETED
        )

        # Cleanup
        bus.stop()

    def test_function_handlers(self):
        """Test function-based event handlers."""
        # Create dispatcher
        dispatcher = EventDispatcher()
        dispatcher.start()

        # Track received events
        received_events = []

        def sync_handler(event: IEvent) -> bool:
            received_events.append(event)
            return True

        async def async_handler(event: IEvent) -> bool:
            await asyncio.sleep(0.01)
            received_events.append(event)
            return True

        # Subscribe function handlers
        dispatcher.subscribe_function("test.sync", sync_handler, "sync_func")
        dispatcher.subscribe_async_function("test.async", async_handler, "async_func")

        # Test sync function handler
        sync_event = CharacterEvent("test.sync", "char_sync")
        dispatcher.dispatch(sync_event)

        assert len(received_events) == 1
        assert received_events[0].event_type == "test.sync"

        # Test async function handler
        async def test_async():
            async_event = CharacterEvent("test.async", "char_async")
            await dispatcher.dispatch_async(async_event)

        asyncio.run(test_async())

        assert len(received_events) == 2
        assert received_events[1].event_type == "test.async"

        # Cleanup
        dispatcher.stop()

    def test_event_statistics(self):
        """Test event system statistics."""
        # Create event bus
        bus = EventBus()
        bus.start()

        # Create dispatcher and handler
        dispatcher = bus.create_dispatcher("test")
        handler = TestEventHandler("stats_handler")
        dispatcher.subscribe("test.stats", handler)

        # Publish some events
        for i in range(5):
            event = CharacterEvent("test.stats", f"char_{i}")
            bus.publish("test", event)

        # Get statistics
        bus_stats = bus.get_statistics()
        dispatcher_stats = dispatcher.get_statistics()

        # Verify statistics
        assert bus_stats["total_events"] == 5
        assert bus_stats["events_by_domain"]["test"] == 5
        assert dispatcher_stats["events_dispatched"] == 5
        assert dispatcher_stats["events_processed"] == 5

        # Cleanup
        bus.stop()


if __name__ == "__main__":
    # Run basic tests
    test_suite = TestEventSystemIntegration()

    print("Running Event System Integration Tests...")

    try:
        test_suite.test_basic_event_dispatch()
        print("✓ Basic event dispatch test passed")

        test_suite.test_event_bus_integration()
        print("✓ Event bus integration test passed")

        test_suite.test_event_broadcasting()
        print("✓ Event broadcasting test passed")

        test_suite.test_global_handlers()
        print("✓ Global handlers test passed")

        test_suite.test_function_handlers()
        print("✓ Function handlers test passed")

        test_suite.test_event_statistics()
        print("✓ Event statistics test passed")

        print("\n🎉 All Event System Integration Tests Passed!")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise
