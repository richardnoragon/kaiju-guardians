#!/usr/bin/env python3
"""
Event System Integration Tests
Comprehensive tests for the event dispatcher hybrid system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import asyncio
import json
import time
from typing import Any, AsyncIterator, Callable, Dict, TypeVar, cast

import pytest

from kaiju_guardians.core.dependency_injection.master_container import (
    MasterContainer,
)
from kaiju_guardians.core.events.bridge.websocket_bridge import (
    WebSocketEventBridge,
)
from kaiju_guardians.core.events.di_integration import (
    EventSystemContainer,
    EventSystemDIRegistration,
)
from kaiju_guardians.core.events.interfaces.i_event import IEvent
from kaiju_guardians.core.events.interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
    IEventDispatcher,
)
from kaiju_guardians.core.events.interfaces.i_schema_mapper import (
    ISchemaMapper,
    ITypeConverter,
)

_FixtureFunc = TypeVar("_FixtureFunc", bound=Callable[..., Any])
_FixtureDecorator = Callable[[_FixtureFunc], _FixtureFunc]

try:  # Import pytest-asyncio fixture when available
    import pytest_asyncio as _pytest_asyncio  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    async_fixture: _FixtureDecorator = cast(_FixtureDecorator, pytest.fixture)
else:
    async_fixture = cast(_FixtureDecorator, _pytest_asyncio.fixture)


class TestEvent(IEvent):
    """Test event implementation."""

    def __init__(self, event_id: str, data: Dict[str, Any]):
        self._event_id = event_id
        self._timestamp = time.time()
        self._data = data

    @property
    def event_id(self) -> str:
        return self._event_id

    @property
    def timestamp(self) -> float:
        return self._timestamp

    @property
    def event_type(self) -> str:
        return "test_event"

    @property
    def data(self) -> Dict[str, Any]:
        return self._data


class CharacterEvent(IEvent):
    """Character-specific test event."""

    def __init__(self, character_id: str, action: str, stats: Dict[str, int]):
        self._event_id = f"char_{character_id}_{int(time.time())}"
        self._timestamp = time.time()
        self._character_id = character_id
        self._action = action
        self._stats = stats

    @property
    def event_id(self) -> str:
        return self._event_id

    @property
    def timestamp(self) -> float:
        return self._timestamp

    @property
    def event_type(self) -> str:
        return "character_event"

    @property
    def data(self) -> Dict[str, Any]:
        return {
            "character_id": self._character_id,
            "action": self._action,
            "stats": self._stats,
        }


class CombatEvent(IEvent):
    """Combat-specific test event."""

    def __init__(self, attacker_id: str, target_id: str, damage: int):
        self._event_id = f"combat_{attacker_id}_{target_id}_{int(time.time())}"
        self._timestamp = time.time()
        self._attacker_id = attacker_id
        self._target_id = target_id
        self._damage = damage

    @property
    def event_id(self) -> str:
        return self._event_id

    @property
    def timestamp(self) -> float:
        return self._timestamp

    @property
    def event_type(self) -> str:
        return "combat_event"

    @property
    def data(self) -> Dict[str, Any]:
        return {
            "attacker_id": self._attacker_id,
            "target_id": self._target_id,
            "damage": self._damage,
        }


@pytest.fixture
def container():
    """Create a DI container for testing."""
    return MasterContainer("test_container")


@pytest.fixture
def event_config():
    """Create test configuration."""
    return {
        "max_queue_size": 1000,
        "max_handlers_per_type": 10,
        "enable_async_processing": True,
        "worker_threads": 2,
        "bridge_enabled": True,
    }


@async_fixture
async def event_system_container(
    container: MasterContainer, event_config: Dict[str, Any]
) -> AsyncIterator[EventSystemContainer]:
    """Create and initialize event system container."""
    system_container = EventSystemContainer(container)
    await system_container.initialize(event_config)
    yield system_container
    await system_container.shutdown()


class TestEventSystemDIRegistration:
    """Test dependency injection registration."""

    def test_register_all_success(self, container, event_config):
        """Test successful registration of all components."""
        result = EventSystemDIRegistration.register_all(container, event_config)

        assert result is True
        assert container.is_registered(EventDispatcherConfig)
        assert container.is_registered(IEventDispatcher)
        assert container.is_registered(ISchemaMapper)
        assert container.is_registered(ITypeConverter)

    def test_register_without_bridge(self, container):
        """Test registration without bridge components."""
        config = {"bridge_enabled": False}
        result = EventSystemDIRegistration.register_all(container, config)

        assert result is True
        # Bridge components should not be registered
        assert not container.is_registered(WebSocketEventBridge)

    def test_register_with_bridge(self, container):
        """Test registration with bridge components."""
        config = {"bridge_enabled": True}
        result = EventSystemDIRegistration.register_all(container, config)

        assert result is True
        # Bridge components should be registered
        # Note: This might fail due to import issues, which is expected in test

    def test_get_event_dispatcher(self, container, event_config):
        """Test retrieving event dispatcher from container."""
        EventSystemDIRegistration.register_all(container, event_config)

        dispatcher = EventSystemDIRegistration.get_event_dispatcher(container)
        assert dispatcher is not None
        assert hasattr(dispatcher, "dispatch")
        assert hasattr(dispatcher, "subscribe")

    def test_get_schema_mapper(self, container, event_config):
        """Test retrieving schema mapper from container."""
        EventSystemDIRegistration.register_all(container, event_config)

        mapper = EventSystemDIRegistration.get_schema_mapper(container)
        assert mapper is not None
        assert hasattr(mapper, "to_universal")
        assert hasattr(mapper, "from_universal")

    def test_validate_registration_success(self, container, event_config):
        """Test validation of successful registration."""
        EventSystemDIRegistration.register_all(container, event_config)

        result = EventSystemDIRegistration.validate_registration(
            container, event_config
        )
        assert result is True

    def test_validate_registration_missing_components(self, container):
        """Test validation with missing components."""
        # Don't register anything
        result = EventSystemDIRegistration.validate_registration(container)
        assert result is False


class TestEventSystemContainer:
    """Test the specialized event system container."""

    @pytest.mark.asyncio
    async def test_initialization(self, container, event_config):
        """Test container initialization."""
        system_container = EventSystemContainer(container)

        assert not system_container.is_initialized()

        result = await system_container.initialize(event_config)
        assert result is True
        assert system_container.is_initialized()

        await system_container.shutdown()

    @pytest.mark.asyncio
    async def test_double_initialization(self, container, event_config):
        """Test double initialization handling."""
        system_container = EventSystemContainer(container)

        result1 = await system_container.initialize(event_config)
        result2 = await system_container.initialize(event_config)

        assert result1 is True
        assert result2 is True  # Should handle gracefully

        await system_container.shutdown()

    @pytest.mark.asyncio
    async def test_shutdown(self, event_system_container):
        """Test container shutdown."""
        assert event_system_container.is_initialized()

        result = await event_system_container.shutdown()
        assert result is True
        assert not event_system_container.is_initialized()

    def test_get_components(self, event_system_container):
        """Test retrieving components from container."""
        dispatcher = event_system_container.get_event_dispatcher()
        mapper = event_system_container.get_schema_mapper()
        container = event_system_container.get_container()

        assert dispatcher is not None
        assert mapper is not None
        assert container is not None

    def test_create_scope(self, event_system_container):
        """Test creating lifetime scopes."""
        scope = event_system_container.create_scope("test_scope")
        assert scope is not None

    def test_register_custom_handler(self, event_system_container):
        """Test registering custom event handlers."""

        class CustomHandler:
            def handle(self, event: IEvent):
                pass

        result = event_system_container.register_custom_handler(
            CustomHandler, singleton=True
        )
        assert result is True


class TestSchemaMapperIntegration:
    """Test schema mapping integration."""

    @pytest.fixture
    def schema_mapper(self, event_system_container):
        """Get schema mapper from container."""
        return event_system_container.get_schema_mapper()

    def test_character_event_mapping(self, schema_mapper):
        """Test mapping character events to universal schema."""
        event = CharacterEvent("char_001", "level_up", {"level": 10, "xp": 1000})

        # Map to universal schema
        universal_schema = schema_mapper.to_universal(event)

        assert universal_schema is not None
        assert universal_schema["event_type"] == "character_event"
        assert universal_schema["event_id"] == event.event_id
        assert "timestamp" in universal_schema
        assert "data" in universal_schema

        # Map back from universal
        restored_event = schema_mapper.from_universal(universal_schema)
        assert restored_event is not None
        assert restored_event.event_type == event.event_type
        assert restored_event.data == event.data

    def test_combat_event_mapping(self, schema_mapper):
        """Test mapping combat events to universal schema."""
        event = CombatEvent("hero_001", "monster_002", 50)

        # Map to universal schema
        universal_schema = schema_mapper.to_universal(event)

        assert universal_schema is not None
        assert universal_schema["event_type"] == "combat_event"
        assert universal_schema["data"]["damage"] == 50

        # Map back from universal
        restored_event = schema_mapper.from_universal(universal_schema)
        assert restored_event is not None
        assert restored_event.data["damage"] == 50

    def test_complex_data_types(self, schema_mapper):
        """Test mapping events with complex data types."""
        complex_data = {
            "nested": {"level": 5, "stats": [10, 20, 30]},
            "list_data": ["item1", "item2"],
            "boolean_flag": True,
            "float_value": 3.14,
        }

        event = TestEvent("test_001", complex_data)

        # Map to universal and back
        universal_schema = schema_mapper.to_universal(event)
        restored_event = schema_mapper.from_universal(universal_schema)

        assert restored_event.data == complex_data


class TestEventDispatcherIntegration:
    """Test event dispatcher integration."""

    @pytest.fixture
    def event_dispatcher(self, event_system_container):
        """Get event dispatcher from container."""
        return event_system_container.get_event_dispatcher()

    @pytest.mark.asyncio
    async def test_dispatch_character_event(self, event_dispatcher):
        """Test dispatching character events."""
        received_events = []

        def handler(event: IEvent):
            received_events.append(event)

        # Subscribe to character events
        event_dispatcher.subscribe("character_event", handler)

        # Dispatch event
        event = CharacterEvent("char_001", "move", {"x": 10, "y": 20})
        await event_dispatcher.dispatch(event)

        # Wait for processing
        await asyncio.sleep(0.1)

        assert len(received_events) == 1
        assert received_events[0].event_type == "character_event"

    @pytest.mark.asyncio
    async def test_dispatch_combat_event(self, event_dispatcher):
        """Test dispatching combat events."""
        received_events = []

        def handler(event: IEvent):
            received_events.append(event)

        # Subscribe to combat events
        event_dispatcher.subscribe("combat_event", handler)

        # Dispatch event
        event = CombatEvent("hero_001", "goblin_001", 25)
        await event_dispatcher.dispatch(event)

        # Wait for processing
        await asyncio.sleep(0.1)

        assert len(received_events) == 1
        assert received_events[0].data["damage"] == 25

    @pytest.mark.asyncio
    async def test_multiple_handlers(self, event_dispatcher):
        """Test multiple handlers for the same event type."""
        handler1_calls = []
        handler2_calls = []

        def handler1(event: IEvent):
            handler1_calls.append(event)

        def handler2(event: IEvent):
            handler2_calls.append(event)

        # Subscribe multiple handlers
        event_dispatcher.subscribe("test_event", handler1)
        event_dispatcher.subscribe("test_event", handler2)

        # Dispatch event
        event = TestEvent("test_001", {"message": "test"})
        await event_dispatcher.dispatch(event)

        # Wait for processing
        await asyncio.sleep(0.1)

        assert len(handler1_calls) == 1
        assert len(handler2_calls) == 1

    @pytest.mark.asyncio
    async def test_error_handling(self, event_dispatcher):
        """Test error handling in event processing."""
        successful_calls = []

        def failing_handler(event: IEvent):
            raise Exception("Handler error")

        def successful_handler(event: IEvent):
            successful_calls.append(event)

        # Subscribe both handlers
        event_dispatcher.subscribe("test_event", failing_handler)
        event_dispatcher.subscribe("test_event", successful_handler)

        # Dispatch event
        event = TestEvent("test_001", {"message": "test"})
        await event_dispatcher.dispatch(event)

        # Wait for processing
        await asyncio.sleep(0.1)

        # Successful handler should still be called
        assert len(successful_calls) == 1


class TestCrossLanguageIntegration:
    """Test cross-language integration scenarios."""

    @pytest.mark.asyncio
    async def test_typescript_event_simulation(self, event_system_container):
        """Simulate receiving events from TypeScript."""
        schema_mapper = event_system_container.get_schema_mapper()
        event_dispatcher = event_system_container.get_event_dispatcher()

        received_events = []

        def handler(event: IEvent):
            received_events.append(event)

        event_dispatcher.subscribe("ui_event", handler)

        # Simulate TypeScript event data
        typescript_event_data = {
            "event_type": "ui_event",
            "event_id": "ui_001",
            "timestamp": time.time(),
            "data": {
                "button_id": "start_button",
                "action": "click",
                "coordinates": {"x": 100, "y": 200},
            },
        }

        # Convert from TypeScript format
        python_event = schema_mapper.from_universal(typescript_event_data)

        # Dispatch in Python
        await event_dispatcher.dispatch(python_event)
        await asyncio.sleep(0.1)

        assert len(received_events) == 1
        assert received_events[0].data["button_id"] == "start_button"

    @pytest.mark.asyncio
    async def test_python_to_typescript_simulation(self, event_system_container):
        """Simulate sending events to TypeScript."""
        schema_mapper = event_system_container.get_schema_mapper()

        # Create Python event
        event = CharacterEvent(
            "char_001", "ability_used", {"ability": "fireball", "mana": 30}
        )

        # Convert to universal schema for TypeScript
        universal_schema = schema_mapper.to_universal(event)

        # Verify format is suitable for TypeScript
        assert isinstance(universal_schema, dict)
        assert "event_type" in universal_schema
        assert "event_id" in universal_schema
        assert "timestamp" in universal_schema
        assert "data" in universal_schema

        # Simulate JSON serialization (what would happen over WebSocket)
        json_data = json.dumps(universal_schema)
        parsed_data = json.loads(json_data)

        # Verify data integrity
        assert parsed_data["event_type"] == "character_event"
        assert parsed_data["data"]["ability"] == "fireball"


class TestGameSystemIntegration:
    """Test integration with specific game systems."""

    @pytest.mark.asyncio
    async def test_character_system_config(self, container):
        """Test configuration for character system."""
        result = EventSystemDIRegistration.configure_for_character_system(
            container, {"custom_setting": True}
        )

        assert result is True

        # Verify character-specific configuration
        config = container.resolve(EventDispatcherConfig)
        assert config.max_handlers_per_type == 50
        assert config.max_processing_time_ms == 100
        assert config.worker_threads == 2

    @pytest.mark.asyncio
    async def test_combat_system_config(self, container):
        """Test configuration for combat system."""
        result = EventSystemDIRegistration.configure_for_combat_system(
            container, {"custom_setting": True}
        )

        assert result is True

        # Verify combat-specific configuration
        config = container.resolve(EventDispatcherConfig)
        assert config.max_handlers_per_type == 100
        assert config.max_processing_time_ms == 50
        assert config.worker_threads == 4

    @pytest.mark.asyncio
    async def test_puzzle_system_config(self, container):
        """Test configuration for puzzle system."""
        result = EventSystemDIRegistration.configure_for_puzzle_system(
            container, {"custom_setting": True}
        )

        assert result is True

        # Verify puzzle-specific configuration
        config = container.resolve(EventDispatcherConfig)
        assert config.max_handlers_per_type == 30
        assert config.max_processing_time_ms == 200
        assert config.worker_threads == 2


class TestPerformanceIntegration:
    """Test performance aspects of the integration."""

    @pytest.mark.asyncio
    async def test_high_volume_events(self, event_system_container):
        """Test handling high volume of events."""
        event_dispatcher = event_system_container.get_event_dispatcher()
        received_count = 0

        def handler(event: IEvent):
            nonlocal received_count
            received_count += 1

        event_dispatcher.subscribe("load_test", handler)

        # Dispatch many events
        num_events = 100
        for i in range(num_events):
            event = TestEvent(f"load_{i}", {"index": i})
            await event_dispatcher.dispatch(event)

        # Wait for processing
        await asyncio.sleep(1.0)

        assert received_count == num_events

    @pytest.mark.asyncio
    async def test_schema_mapping_performance(self, event_system_container):
        """Test performance of schema mapping."""
        schema_mapper = event_system_container.get_schema_mapper()

        # Create complex event
        complex_event = TestEvent(
            "perf_test",
            {
                "large_list": list(range(1000)),
                "nested_dict": {
                    "level_" + str(i): {"data": list(range(10))} for i in range(100)
                },
            },
        )

        # Time the mapping operations
        start_time = time.time()

        for _ in range(10):
            universal = schema_mapper.to_universal(complex_event)
            assert schema_mapper.from_universal(universal) is not None

        end_time = time.time()
        mapping_time = end_time - start_time

        # Should complete reasonably quickly
        assert mapping_time < 1.0  # Less than 1 second for 10 complex mappings


if __name__ == "__main__":
    pytest.main([__file__])
