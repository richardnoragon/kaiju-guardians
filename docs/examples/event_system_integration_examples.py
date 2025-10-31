#!/usr/bin/env python3
"""
Event System Integration Examples

Comprehensive examples demonstrating Event System usage patterns,
integration with other systems, and best practices.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import asyncio
from dataclasses import dataclass
from typing import Dict, List, Optional

from kaiju_guardians.core.events.implementations.event_dispatcher import (
    EventDispatcher,
    EventDispatcherConfig,
)
from kaiju_guardians.core.events.interfaces.i_event import (
    EventMetadata,
    EventPriority,
    IEvent,
)
from kaiju_guardians.core.events.interfaces.i_event_handler import (
    EventHandlerBase,
)

# ============================================================================
# Example 1: Custom Game Events
# ============================================================================


class CharacterAbilityUsedEvent(IEvent):
    """Event fired when character uses an ability."""

    def __init__(
        self,
        character_id: str,
        ability_name: str,
        target_id: Optional[str] = None,
        damage: float = 0.0,
        mana_cost: float = 0.0,
    ):
        super().__init__(
            event_type="character_ability_used",
            priority=EventPriority.HIGH,
            character_id=character_id,
            ability_name=ability_name,
            target_id=target_id,
            damage=damage,
            mana_cost=mana_cost,
        )

    @property
    def character_id(self) -> str:
        return self.get_data("character_id")

    @property
    def ability_name(self) -> str:
        return self.get_data("ability_name")

    @property
    def target_id(self) -> Optional[str]:
        return self.get_data("target_id")

    @property
    def damage(self) -> float:
        return self.get_data("damage", 0.0)

    @property
    def mana_cost(self) -> float:
        return self.get_data("mana_cost", 0.0)

    def validate(self) -> bool:
        return (
            bool(self.character_id) and bool(self.ability_name) and self.mana_cost >= 0
        )

    def to_dict(self) -> Dict:
        return {
            "event_type": self.event_type,
            "priority": self.priority.name,
            "character_id": self.character_id,
            "ability_name": self.ability_name,
            "target_id": self.target_id,
            "damage": self.damage,
            "mana_cost": self.mana_cost,
            "event_id": self.event_id,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "CharacterAbilityUsedEvent":
        return cls(
            character_id=data["character_id"],
            ability_name=data["ability_name"],
            target_id=data.get("target_id"),
            damage=data.get("damage", 0.0),
            mana_cost=data.get("mana_cost", 0.0),
        )


class PuzzleSolvedEvent(IEvent):
    """Event fired when player solves a puzzle."""

    def __init__(
        self,
        puzzle_id: str,
        player_id: str,
        time_taken: float,
        moves_used: int,
        perfect_solution: bool = False,
    ):
        super().__init__(
            event_type="puzzle_solved",
            priority=EventPriority.NORMAL,
            puzzle_id=puzzle_id,
            player_id=player_id,
            time_taken=time_taken,
            moves_used=moves_used,
            perfect_solution=perfect_solution,
        )

    @property
    def puzzle_id(self) -> str:
        return self.get_data("puzzle_id")

    @property
    def player_id(self) -> str:
        return self.get_data("player_id")

    @property
    def time_taken(self) -> float:
        return self.get_data("time_taken")

    @property
    def moves_used(self) -> int:
        return self.get_data("moves_used")

    @property
    def perfect_solution(self) -> bool:
        return self.get_data("perfect_solution", False)

    def validate(self) -> bool:
        return bool(self.puzzle_id) and bool(self.player_id) and self.time_taken > 0

    def to_dict(self) -> Dict:
        return {
            "event_type": self.event_type,
            "puzzle_id": self.puzzle_id,
            "player_id": self.player_id,
            "time_taken": self.time_taken,
            "moves_used": self.moves_used,
            "perfect_solution": self.perfect_solution,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "PuzzleSolvedEvent":
        return cls(
            puzzle_id=data["puzzle_id"],
            player_id=data["player_id"],
            time_taken=data["time_taken"],
            moves_used=data["moves_used"],
            perfect_solution=data.get("perfect_solution", False),
        )


# ============================================================================
# Example 2: Game System Event Handlers
# ============================================================================


class CombatEventHandler(EventHandlerBase):
    """Handles combat-related events."""

    def __init__(self, combat_system):
        super().__init__(
            handler_name="combat_handler",
            handled_types=[
                "character_ability_used",
                "character_damaged",
                "character_defeated",
            ],
        )
        self.combat_system = combat_system

    def _process_event(self, event: IEvent) -> bool:
        """Process combat events."""
        if event.event_type == "character_ability_used":
            return self._handle_ability_used(event)
        elif event.event_type == "character_damaged":
            return self._handle_character_damaged(event)
        elif event.event_type == "character_defeated":
            return self._handle_character_defeated(event)
        return False

    def _handle_ability_used(self, event: IEvent) -> bool:
        character_id = event.get_data("character_id")
        ability_name = event.get_data("ability_name")
        print(f"Combat: {character_id} used {ability_name}")

        # Update combat system
        # self.combat_system.process_ability(...)

        return True

    def _handle_character_damaged(self, event: IEvent) -> bool:
        character_id = event.get_data("character_id")
        damage = event.get_data("damage")
        print(f"Combat: {character_id} took {damage} damage")
        return True

    def _handle_character_defeated(self, event: IEvent) -> bool:
        character_id = event.get_data("character_id")
        print(f"Combat: {character_id} was defeated")
        return True


class UIEventHandler(EventHandlerBase):
    """Handles UI updates from game events."""

    def __init__(self, ui_manager):
        super().__init__(
            handler_name="ui_handler",
            handled_types=[
                "character_ability_used",
                "puzzle_solved",
                "score_changed",
            ],
        )
        self.ui_manager = ui_manager

    def _process_event(self, event: IEvent) -> bool:
        """Update UI based on events."""
        if event.event_type == "character_ability_used":
            return self._update_ability_display(event)
        elif event.event_type == "puzzle_solved":
            return self._show_puzzle_completion(event)
        elif event.event_type == "score_changed":
            return self._update_score_display(event)
        return False

    def _update_ability_display(self, event: IEvent) -> bool:
        ability_name = event.get_data("ability_name")
        print(f"UI: Showing ability animation for {ability_name}")
        # self.ui_manager.show_ability_effect(...)
        return True

    def _show_puzzle_completion(self, event: IEvent) -> bool:
        puzzle_id = event.get_data("puzzle_id")
        perfect = event.get_data("perfect_solution", False)

        if perfect:
            print(f"UI: Perfect solution for {puzzle_id}!")
        else:
            print(f"UI: Puzzle {puzzle_id} solved")

        return True

    def _update_score_display(self, event: IEvent) -> bool:
        new_score = event.get_data("score")
        print(f"UI: Score updated to {new_score}")
        return True


class AnalyticsEventHandler(EventHandlerBase):
    """Collects analytics from game events."""

    def __init__(self):
        super().__init__(
            handler_name="analytics_handler",
            handled_types=["*"],  # Handle all events
        )
        self.event_counts: Dict[str, int] = {}

    def can_handle(self, event: IEvent) -> bool:
        """Accept all events for analytics."""
        return True

    def _process_event(self, event: IEvent) -> bool:
        """Track event statistics."""
        event_type = event.event_type

        if event_type not in self.event_counts:
            self.event_counts[event_type] = 0

        self.event_counts[event_type] += 1

        # Log to analytics service
        print(f"Analytics: {event_type} " f"(count: {self.event_counts[event_type]})")

        return True

    def get_statistics(self) -> Dict[str, int]:
        """Get collected analytics."""
        return self.event_counts.copy()


# ============================================================================
# Example 3: Async Event Handlers
# ============================================================================


class SaveGameHandler(EventHandlerBase):
    """Async handler for game save operations."""

    def __init__(self, save_manager):
        super().__init__(
            handler_name="save_handler",
            handled_types=["game_save_requested"],
            is_async=True,
        )
        self.save_manager = save_manager

    def _process_event(self, event: IEvent) -> bool:
        """Not used for async handlers."""
        raise NotImplementedError("Use async processing")

    async def _process_event_async(self, event: IEvent) -> bool:
        """Save game asynchronously."""
        save_slot = event.get_data("save_slot", 1)
        print(f"Starting async save to slot {save_slot}...")

        # Simulate async I/O
        await asyncio.sleep(0.5)

        # Perform actual save
        # await self.save_manager.save_to_file(...)

        print(f"Save to slot {save_slot} complete!")
        return True


class NetworkEventHandler(EventHandlerBase):
    """Async handler for network operations."""

    def __init__(self):
        super().__init__(
            handler_name="network_handler",
            handled_types=["multiplayer_action"],
            is_async=True,
        )

    def _process_event(self, event: IEvent) -> bool:
        raise NotImplementedError("Use async processing")

    async def _process_event_async(self, event: IEvent) -> bool:
        """Send multiplayer action over network."""
        action_type = event.get_data("action_type")
        player_id = event.get_data("player_id")

        print(f"Sending {action_type} from {player_id} to server...")

        # Simulate network request
        await asyncio.sleep(0.1)

        print("Network action sent successfully")
        return True


# ============================================================================
# Example 4: Complete Integration Example
# ============================================================================


def example_basic_integration():
    """Example: Basic event system integration."""
    print("\n" + "=" * 60)
    print("Example 1: Basic Integration")
    print("=" * 60)

    # Create dispatcher
    config = EventDispatcherConfig(
        max_queue_size=1000,
        enable_async_processing=True,
    )
    dispatcher = EventDispatcher(config)
    dispatcher.start()

    # Create mock systems
    class MockCombatSystem:
        pass

    class MockUIManager:
        pass

    combat_system = MockCombatSystem()
    ui_manager = MockUIManager()

    # Register handlers
    combat_handler = CombatEventHandler(combat_system)
    ui_handler = UIEventHandler(ui_manager)
    analytics_handler = AnalyticsEventHandler()

    dispatcher.subscribe("character_ability_used", combat_handler, priority=10)
    dispatcher.subscribe("character_ability_used", ui_handler, priority=5)
    dispatcher.subscribe("character_ability_used", analytics_handler, priority=1)

    # Dispatch event
    event = CharacterAbilityUsedEvent(
        character_id="godzilla",
        ability_name="atomic_breath",
        target_id="enemy_1",
        damage=150.0,
        mana_cost=50.0,
    )

    print("\nDispatching event...")
    result = dispatcher.dispatch(event)

    print(f"\nEvent processed: {result}")
    print(f"Event was handled: {event.is_processed}")

    # Get statistics
    stats = dispatcher.get_statistics()
    print(f"\nDispatcher stats:")
    print(f"  Events dispatched: {stats['events_dispatched']}")
    print(f"  Events processed: {stats['events_processed']}")
    print(f"  Avg latency: {stats['average_processing_time_ms']:.2f}ms")

    # Analytics
    print(f"\nAnalytics:")
    for event_type, count in analytics_handler.get_statistics().items():
        print(f"  {event_type}: {count}")

    dispatcher.stop()


async def example_async_integration():
    """Example: Async event handling."""
    print("\n" + "=" * 60)
    print("Example 2: Async Integration")
    print("=" * 60)

    dispatcher = EventDispatcher()
    dispatcher.start()

    # Create mock save manager
    class MockSaveManager:
        pass

    save_manager = MockSaveManager()

    # Register async handler
    save_handler = SaveGameHandler(save_manager)
    dispatcher.subscribe("game_save_requested", save_handler)

    # Create save event
    @dataclass
    class GameSaveRequestedEvent(IEvent):
        def __init__(self, save_slot: int):
            super().__init__(
                event_type="game_save_requested",
                priority=EventPriority.HIGH,
                save_slot=save_slot,
            )

        def validate(self) -> bool:
            return True

        def to_dict(self):
            return {"save_slot": self.get_data("save_slot")}

        @classmethod
        def from_dict(cls, data):
            return cls(save_slot=data["save_slot"])

    event = GameSaveRequestedEvent(save_slot=1)

    print("\nDispatching async event...")
    result = await dispatcher.dispatch_async(event)

    print(f"Async event processed: {result}")

    dispatcher.stop()


def example_priority_handling():
    """Example: Priority-based event handling."""
    print("\n" + "=" * 60)
    print("Example 3: Priority-Based Handling")
    print("=" * 60)

    dispatcher = EventDispatcher()
    dispatcher.start()

    # Track execution order
    execution_order = []

    def make_tracked_handler(name: str, priority: int):
        def handler(event: IEvent) -> bool:
            execution_order.append(name)
            print(f"  [{priority:2d}] {name} processing")
            return True

        return handler

    # Register handlers with different priorities
    dispatcher.subscribe_function(
        "test_event",
        make_tracked_handler("Critical Handler", 100),
        "critical",
        priority=100,
    )

    dispatcher.subscribe_function(
        "test_event",
        make_tracked_handler("High Priority", 50),
        "high",
        priority=50,
    )

    dispatcher.subscribe_function(
        "test_event",
        make_tracked_handler("Normal Priority", 10),
        "normal",
        priority=10,
    )

    dispatcher.subscribe_function(
        "test_event",
        make_tracked_handler("Low Priority", 1),
        "low",
        priority=1,
    )

    # Dispatch event
    @dataclass
    class TestEvent(IEvent):
        def __init__(self):
            super().__init__("test_event", EventPriority.NORMAL)

        def validate(self):
            return True

        def to_dict(self):
            return {}

        @classmethod
        def from_dict(cls, data):
            return cls()

    event = TestEvent()

    print("\nDispatching to priority handlers:")
    dispatcher.dispatch(event)

    print(f"\nExecution order: {' -> '.join(execution_order)}")

    dispatcher.stop()


def example_event_queuing():
    """Example: Event queuing and batch processing."""
    print("\n" + "=" * 60)
    print("Example 4: Event Queuing")
    print("=" * 60)

    dispatcher = EventDispatcher()
    dispatcher.start()

    # Register handler
    processed_events = []

    def batch_handler(event: IEvent) -> bool:
        processed_events.append(event.event_id)
        return True

    dispatcher.subscribe_function("batch_event", batch_handler, "batch_processor")

    @dataclass
    class BatchEvent(IEvent):
        def __init__(self, item_id: int):
            super().__init__(
                "batch_event",
                EventPriority.LOW,
                item_id=item_id,
            )

        def validate(self):
            return True

        def to_dict(self):
            return {"item_id": self.get_data("item_id")}

        @classmethod
        def from_dict(cls, data):
            return cls(item_id=data["item_id"])

    # Queue multiple events
    print("\nQueueing 20 events...")
    for i in range(20):
        event = BatchEvent(item_id=i)
        dispatcher.queue_event(event)

    stats = dispatcher.get_statistics()
    print(f"Queue size: {stats['queue']['current_size']}")

    # Process in batches
    print("\nProcessing 10 events...")
    processed = dispatcher.process_queued_events(max_events=10)
    print(f"Processed: {processed}")

    stats = dispatcher.get_statistics()
    print(f"Remaining in queue: {stats['queue']['current_size']}")

    print("\nProcessing remaining events...")
    processed = dispatcher.process_queued_events()
    print(f"Processed: {processed}")

    stats = dispatcher.get_statistics()
    print(f"Queue size: {stats['queue']['current_size']}")
    print(f"Total processed: {len(processed_events)}")

    dispatcher.stop()


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Event System Integration Examples")
    print("=" * 60)

    # Run examples
    example_basic_integration()
    asyncio.run(example_async_integration())
    example_priority_handling()
    example_queuing()

    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60 + "\n")
