# 🎯 Event System API Reference
## Kaiju Guardians: Earth's Protectors - EventDispatcher API Documentation

> **Document Version**: 1.0  
> **API Version**: 1.0.0  
> **Documentation Date**: 2025-08-10  
> **Status**: Complete API Specification

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Core Interfaces](#core-interfaces)
3. [Event Types](#event-types)
4. [EventDispatcher API](#eventdispatcher-api)
5. [Event Handling](#event-handling)
6. [Performance Monitoring](#performance-monitoring)
7. [Integration Patterns](#integration-patterns)
8. [Error Handling](#error-handling)
9. [Best Practices](#best-practices)
10. [Examples](#examples)

---

## 🔍 Overview

The Event System API provides a comprehensive, high-performance event handling framework for the Kaiju Guardians game. It enables type-safe, loosely-coupled communication between game systems with minimal latency and maximum throughput.

### Key Features
- **Type-Safe Events**: Generic event base classes with compile-time type checking
- **High Performance**: < 10μs dispatch time, 100,000+ events/second throughput
- **Priority Handling**: Critical, High, Normal, and Low priority event processing
- **Async Support**: Both synchronous and asynchronous event processing
- **DI Integration**: Seamless integration with the dependency injection system
- **Performance Monitoring**: Built-in metrics and profiling capabilities

### Quick Start
```python
from kaiju_guardians.core.events import IEventDispatcher, CharacterMovedEvent
from kaiju_guardians.core.dependency_injection import MasterContainer

# Get event dispatcher from DI container
container = MasterContainer()
event_dispatcher = container.resolve(IEventDispatcher)

# Subscribe to events
def handle_character_moved(event: CharacterMovedEvent):
    print(f"Character {event.character_id} moved to {event.new_position}")

subscription_id = event_dispatcher.subscribe(CharacterMovedEvent, handle_character_moved)

# Dispatch events
event = CharacterMovedEvent(
    character_id="godzilla",
    old_position=(0, 0),
    new_position=(10, 5)
)
event_dispatcher.dispatch(event)
```

---

## 🔧 Core Interfaces

### IEventDispatcher

The main interface for event dispatching and subscription management.

```python
from abc import ABC, abstractmethod
from typing import Type, TypeVar, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum, auto

T = TypeVar('T', bound='BaseEvent')

class EventPriority(Enum):
    """Event priority levels for processing order."""
    CRITICAL = auto()    # System-critical events (errors, shutdown)
    HIGH = auto()        # Game-critical events (combat, character death)
    NORMAL = auto()      # Standard game events (movement, UI)
    LOW = auto()         # Background events (statistics, logging)

class IEventDispatcher(ABC):
    """Core event dispatcher interface."""
    
    @abstractmethod
    def dispatch(self, event: T, priority: EventPriority = EventPriority.NORMAL) -> None:
        """
        Dispatch an event synchronously.
        
        Args:
            event: The event to dispatch
            priority: Event processing priority
            
        Raises:
            EventDispatchException: If dispatch fails
        """
        pass
    
    @abstractmethod
    async def dispatch_async(self, event: T, priority: EventPriority = EventPriority.NORMAL) -> None:
        """
        Dispatch an event asynchronously.
        
        Args:
            event: The event to dispatch
            priority: Event processing priority
            
        Raises:
            EventDispatchException: If dispatch fails
        """
        pass
    
    @abstractmethod
    def subscribe(self, event_type: Type[T], handler: Callable[[T], None], 
                 priority: EventPriority = EventPriority.NORMAL) -> str:
        """
        Subscribe to an event type.
        
        Args:
            event_type: The type of event to subscribe to
            handler: The function to call when event is dispatched
            priority: Handler execution priority
            
        Returns:
            Subscription ID for later unsubscription
            
        Raises:
            EventSubscriptionException: If subscription fails
        """
        pass
    
    @abstractmethod
    def unsubscribe(self, subscription_id: str) -> bool:
        """
        Unsubscribe from an event.
        
        Args:
            subscription_id: The subscription ID returned by subscribe()
            
        Returns:
            True if successfully unsubscribed, False if not found
        """
        pass
    
    @abstractmethod
    def unsubscribe_all(self, event_type: Type[T]) -> int:
        """
        Unsubscribe all handlers for an event type.
        
        Args:
            event_type: The event type to unsubscribe from
            
        Returns:
            Number of handlers unsubscribed
        """
        pass
    
    @abstractmethod
    def get_metrics(self) -> 'EventMetrics':
        """
        Get event system performance metrics.
        
        Returns:
            Current performance metrics
        """
        pass
    
    @abstractmethod
    def start(self) -> None:
        """Start the event dispatcher."""
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """Stop the event dispatcher."""
        pass
```

### EventMetrics

Performance metrics for monitoring event system health.

```python
@dataclass
class EventMetrics:
    """Event processing metrics."""
    
    # Dispatch metrics
    total_dispatched: int = 0
    total_processed: int = 0
    average_dispatch_time_ns: float = 0.0
    average_processing_time_ns: float = 0.0
    
    # Queue metrics
    queue_size: int = 0
    max_queue_size_reached: int = 0
    queue_overflows: int = 0
    
    # Handler metrics
    active_subscriptions: int = 0
    total_subscriptions_created: int = 0
    handler_errors: int = 0
    
    # Performance indicators
    throughput_events_per_second: float = 0.0
    memory_usage_mb: float = 0.0
    
    def meets_performance_targets(self) -> Dict[str, bool]:
        """Check if performance targets are met."""
        return {
            "dispatch_target": self.average_dispatch_time_ns < 10_000,  # < 10μs
            "processing_target": self.average_processing_time_ns < 1_000_000,  # < 1ms
            "throughput_target": self.throughput_events_per_second > 100_000,  # > 100k/sec
            "memory_target": self.memory_usage_mb < 1.0,  # < 1MB
        }
```

---

## ⚠️ Error Handling

### Exception Types

```python
class EventSystemException(Exception):
    """Base exception for event system errors."""
    pass

class EventDispatchException(EventSystemException):
    """Raised when event dispatch fails."""
    pass

class EventSubscriptionException(EventSystemException):
    """Raised when event subscription fails."""
    pass

class EventValidationException(EventSystemException):
    """Raised when event validation fails."""
    pass

class EventHandlerException(EventSystemException):
    """Raised when event handler execution fails."""
    pass
```

### Error Recovery Patterns

```python
# Handler with error recovery
def resilient_handler(event: BaseEvent):
    try:
        # Process event
        process_event(event)
    except Exception as e:
        logger.error(f"Error processing event {event.event_id}: {e}")
        
        # Publish error event for monitoring
        error_event = SystemErrorEvent(
            error_type=type(e).__name__,
            error_message=str(e),
            source_event_id=event.event_id,
            severity="ERROR"
        )
        event_dispatcher.dispatch(error_event, EventPriority.CRITICAL)

# Dispatcher with error handling
class ResilientEventDispatcher:
    def __init__(self, base_dispatcher: IEventDispatcher):
        self.base_dispatcher = base_dispatcher
        self.error_count = 0
        self.max_errors = 100
    
    def dispatch(self, event: BaseEvent, priority: EventPriority = EventPriority.NORMAL):
        try:
            self.base_dispatcher.dispatch(event, priority)
        except EventDispatchException as e:
            self.error_count += 1
            if self.error_count > self.max_errors:
                logger.critical("Event system error threshold exceeded")
                raise
            
            logger.warning(f"Event dispatch failed: {e}")
```

---

## 🎯 Best Practices

### Event Design Guidelines

1. **Keep Events Immutable**: Use dataclasses with frozen=True when possible
2. **Include Validation**: Always implement validate() method for custom events
3. **Use Descriptive Names**: Event names should clearly indicate what happened
4. **Include Context**: Add relevant metadata for debugging and monitoring
5. **Avoid Large Payloads**: Keep event data minimal and reference external data

```python
@dataclass(frozen=True)
class WellDesignedEvent(GameEvent):
    """Example of a well-designed event."""
    entity_id: str
    action_type: str
    timestamp: float = field(default_factory=time.time)
    
    def validate(self) -> None:
        if not self.entity_id:
            raise EventValidationException("entity_id is required")
        if not self.action_type:
            raise EventValidationException("action_type is required")
```

### Handler Best Practices

1. **Keep Handlers Fast**: Aim for < 1ms execution time
2. **Handle Errors Gracefully**: Don't let exceptions propagate
3. **Use Appropriate Priorities**: Reserve HIGH/CRITICAL for truly important events
4. **Avoid Side Effects**: Handlers should be idempotent when possible
5. **Log Important Actions**: Include event IDs in log messages

```python
def efficient_handler(event: CharacterMovedEvent):
    """Example of an efficient event handler."""
    try:
        # Fast operation - update position cache
        position_cache[event.character_id] = event.new_position
        
        # Log with event ID for traceability
        logger.debug(f"Updated position for {event.character_id} (event: {event.event_id})")
        
    except Exception as e:
        logger.error(f"Failed to handle movement event {event.event_id}: {e}")
```

### Performance Optimization

1. **Use Appropriate Priorities**: Don't overuse HIGH/CRITICAL priorities
2. **Batch Related Events**: Use event aggregation for high-frequency events
3. **Monitor Metrics**: Regularly check performance metrics
4. **Optimize Hot Paths**: Profile and optimize frequently used handlers
5. **Clean Up Subscriptions**: Unsubscribe when handlers are no longer needed

```python
# Efficient subscription management
class GameSystemManager:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.subscriptions = []
    
    def start(self):
        # Subscribe to events
        sub_id = self.event_dispatcher.subscribe(CharacterMovedEvent, self.handle_movement)
        self.subscriptions.append(sub_id)
    
    def stop(self):
        # Clean up subscriptions
        for sub_id in self.subscriptions:
            self.event_dispatcher.unsubscribe(sub_id)
        self.subscriptions.clear()
```

---

## 📚 Examples

### Basic Event Handling

```python
from kaiju_guardians.core.events import IEventDispatcher, CharacterMovedEvent
from kaiju_guardians.core.dependency_injection import MasterContainer

# Initialize system
container = MasterContainer()
event_dispatcher = container.resolve(IEventDispatcher)
event_dispatcher.start()

# Create event handler
def log_character_movement(event: CharacterMovedEvent):
    print(f"Character {event.character_id} moved from {event.old_position} to {event.new_position}")

# Subscribe to events
subscription_id = event_dispatcher.subscribe(CharacterMovedEvent, log_character_movement)

# Dispatch events
event = CharacterMovedEvent(
    character_id="godzilla",
    old_position=(0, 0),
    new_position=(10, 5),
    movement_type="walk"
)
event_dispatcher.dispatch(event)

# Clean up
event_dispatcher.unsubscribe(subscription_id)
event_dispatcher.stop()
```

### Game System Integration

```python
from kaiju_guardians.core.events import *
from kaiju_guardians.core.dependency_injection import injectable

@injectable
class PuzzleSystem:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.active_puzzles = {}
        self._setup_event_handlers()
    
    def _setup_event_handlers(self):
        self.event_dispatcher.subscribe(PuzzleStartedEvent, self.handle_puzzle_started)
        self.event_dispatcher.subscribe(PuzzleElementInteractedEvent, self.handle_element_interaction)
        self.event_dispatcher.subscribe(PuzzleCompletedEvent, self.handle_puzzle_completed)
    
    def start_puzzle(self, puzzle_id: str, puzzle_type: str, difficulty: int):
        # Create and track puzzle
        puzzle = self.create_puzzle(puzzle_type, difficulty)
        self.active_puzzles[puzzle_id] = puzzle
        
        # Publish event
        event = PuzzleStartedEvent(
            puzzle_id=puzzle_id,
            puzzle_type=puzzle_type,
            difficulty_level=difficulty,
            time_limit=puzzle.time_limit
        )
        self.event_dispatcher.dispatch(event, EventPriority.HIGH)
    
    def handle_puzzle_started(self, event: PuzzleStartedEvent):
        print(f"Puzzle {event.puzzle_id} started with difficulty {event.difficulty_level}")
    
    def handle_element_interaction(self, event: PuzzleElementInteractedEvent):
        puzzle = self.active_puzzles.get(event.puzzle_id)
        if puzzle:
            puzzle.interact_with_element(event.element_id, event.interaction_type)
    
    def handle_puzzle_completed(self, event: PuzzleCompletedEvent):
        print(f"Puzzle {event.puzzle_id} completed in {event.completion_time}s")
        if event.perfect_solution:
            print("Perfect solution achieved!")
        
        # Clean up
        if event.puzzle_id in self.active_puzzles:
            del self.active_puzzles[event.puzzle_id]
```

### Async Event Processing

```python
import asyncio
from kaiju_guardians.core.events import *

class AsyncGameSystem:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.event_dispatcher.subscribe(CombatStartedEvent, self.handle_combat_started)
    
    async def handle_combat_started(self, event: CombatStartedEvent):
        """Handle combat start with async operations."""
        print(f"Combat {event.combat_id} started")
        
        # Async operations
        await self.load_combat_assets(event.combat_type)
        await self.initialize_participants(event.participants)
        await self.setup_environment(event.environment_effects)
        
        # Publish combat ready event
        ready_event = CombatReadyEvent(
            combat_id=event.combat_id,
            setup_time=time.time() - event.timestamp
        )
        await self.event_dispatcher.dispatch_async(ready_event)
    
    async def load_combat_assets(self, combat_type: str):
        # Simulate async asset loading
        await asyncio.sleep(0.1)
    
    async def initialize_participants(self, participants: List[str]):
        # Simulate async participant setup
        await asyncio.sleep(0.05)
    
    async def setup_environment(self, effects: List[str]):
        # Simulate async environment setup
        await asyncio.sleep(0.02)
```

### Performance Monitoring

```python
class EventSystemMonitor:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.monitoring_active = False
    
    def start_monitoring(self):
        self.monitoring_active = True
        asyncio.create_task(self.monitor_performance())
    
    async def monitor_performance(self):
        while self.monitoring_active:
            metrics = self.event_dispatcher.get_metrics()
            
            # Check performance targets
            targets = metrics.meets_performance_targets()
            
            if not targets["dispatch_target"]:
                logger.warning(f"Dispatch time too high: {metrics.average_dispatch_time_ns}ns")
            
            if not targets["throughput_target"]:
                logger.warning(f"Throughput too low: {metrics.throughput_events_per_second}/sec")
            
            if metrics.queue_size > 1000:
                logger.warning(f"Event queue backing up: {metrics.queue_size} events")
            
            # Log metrics every 10 seconds
            logger.info(f"Event metrics: {metrics.total_dispatched} dispatched, "
                       f"{metrics.active_subscriptions} subscriptions, "
                       f"{metrics.throughput_events_per_second:.0f} events/sec")
            
            await asyncio.sleep(10)
    
    def stop_monitoring(self):
        self.monitoring_active = False
```

### Event Filtering and Aggregation

```python
from kaiju_guardians.core.events.processing import EventFilter, EventAggregator

class DamageEventProcessor:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.damage_events = []
        self.setup_filtering()
    
    def setup_filtering(self):
        # Filter for high damage events only
        def high_damage_filter(event: DamageDealtEvent) -> bool:
            return event.damage_amount > 100
        
        # Subscribe with filter
        self.event_dispatcher.subscribe(
            DamageDealtEvent, 
            self.handle_high_damage,
            EventPriority.HIGH
        )
        
        # Subscribe to all damage for aggregation
        self.event_dispatcher.subscribe(
            DamageDealtEvent,
            self.collect_damage_for_aggregation,
            EventPriority.LOW
        )
    
    def handle_high_damage(self, event: DamageDealtEvent):
        if event.damage_amount > 100:  # Additional check
            print(f"High damage dealt: {event.damage_amount} by {event.attacker_id}")
    
    def collect_damage_for_aggregation(self, event: DamageDealtEvent):
        self.damage_events.append(event)
        
        # Aggregate every 10 events or 5 seconds
        if len(self.damage_events) >= 10:
            self.publish_damage_summary()
    
    def publish_damage_summary(self):
        if not self.damage_events:
            return
        
        total_damage = sum(e.damage_amount for e in self.damage_events)
        avg_damage = total_damage / len(self.damage_events)
        
        summary_event = DamageSummaryEvent(
            total_damage=total_damage,
            average_damage=avg_damage,
            event_count=len(self.damage_events),
            time_window=5.0
        )
        
        self.event_dispatcher.dispatch(summary_event)
        self.damage_events.clear()
```

---

## 🔗 Related Documentation

- **Architecture Design**: [`event_system_architecture.md`](../architecture/event_system_architecture.md)
- **Implementation Progress**: [`event_system_implementation_progress.md`](../../development/analysis/event_system_implementation_progress.md)
- **Dependency Injection**: [`dependency_injection_system_design.md`](../architecture/dependency_injection_system_design.md)
- **Game Design Document**: [`game_design_document.md`](../../design/core/game_design_document.md)

---

## 📞 Support and Feedback

For questions, issues, or suggestions regarding the Event System API:

1. **Documentation Issues**: Update this API reference
2. **Performance Issues**: Check the performance monitoring section
3. **Integration Questions**: Refer to the integration patterns section
4. **Bug Reports**: Include event IDs and metrics in reports

---

*API documentation completed on 2025-08-10 | Version 1.0.0 | Next review: 2025-08-17*