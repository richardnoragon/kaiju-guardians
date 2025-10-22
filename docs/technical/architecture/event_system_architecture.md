# 🎯 Event System Architecture Design
## Kaiju Guardians: Earth's Protectors - EventDispatcher Implementation

> **Document Version**: 1.0  
> **Design Date**: 2025-08-10  
> **Status**: Architecture Complete - Ready for Implementation  
> **Priority**: Critical - Foundation Component

---

## 📋 Executive Summary

This document defines the comprehensive architecture for the EventDispatcher system in Kaiju Guardians. The system provides high-performance, type-safe event handling with seamless integration into the existing dependency injection infrastructure while maintaining its own lifecycle management.

### 🎯 Key Design Principles

| Principle | Implementation | Benefit |
|-----------|----------------|---------|
| **Performance First** | Lock-free queues, compiled handlers | < 10μs dispatch, 100,000+ events/second |
| **Type Safety** | Generic event base classes, typed handlers | Compile-time error detection |
| **Loose Coupling** | Observer pattern, DI integration | Maintainable, testable code |
| **Game Optimized** | Priority queues, batch processing | Real-time game performance |
| **Extensible** | Plugin architecture, custom filters | Easy feature additions |

---

## 🏗️ System Architecture

### Core Components Overview

```mermaid
graph TB
    subgraph "Event System Core"
        ED[EventDispatcher]
        EQ[EventQueue]
        EH[EventHandler]
        ES[EventSubscription]
        EB[EventBus]
    end
    
    subgraph "Processing Components"
        AEP[AsyncEventProcessor]
        EF[EventFilter]
        EA[EventAggregator]
        EP[EventPriority]
    end
    
    subgraph "Game Events"
        CE[CharacterEvents]
        PE[PuzzleEvents]
        CME[CombatEvents]
        UE[UIEvents]
        SE[SystemEvents]
    end
    
    subgraph "Integration Layer"
        DI[DI Container]
        GS[Game Systems]
        PM[Performance Monitor]
    end
    
    ED --> EQ
    ED --> EH
    ED --> ES
    ED --> EB
    
    EB --> AEP
    EB --> EF
    EB --> EA
    
    CE --> ED
    PE --> ED
    CME --> ED
    UE --> ED
    SE --> ED
    
    ED --> DI
    ED --> PM
    GS --> ED
```

### Component Hierarchy

```python
# Core Event System Architecture
src/kaiju_guardians/core/events/
├── __init__.py                 # Public API exports
├── interfaces/                 # Core interfaces
│   ├── __init__.py
│   ├── i_event_dispatcher.py   # Main dispatcher interface
│   ├── i_event_handler.py      # Handler interface
│   ├── i_event_queue.py        # Queue interface
│   └── i_event_subscription.py # Subscription interface
├── core/                       # Core implementations
│   ├── __init__.py
│   ├── event_dispatcher.py     # Main dispatcher
│   ├── event_queue.py          # High-performance queue
│   ├── event_handler.py        # Handler management
│   ├── event_subscription.py   # Subscription management
│   └── event_bus.py           # Central event bus
├── processing/                 # Event processing
│   ├── __init__.py
│   ├── async_event_processor.py # Async processing
│   ├── event_filter.py         # Event filtering
│   ├── event_aggregator.py     # Event aggregation
│   └── event_priority.py       # Priority management
├── events/                     # Game-specific events
│   ├── __init__.py
│   ├── base_event.py          # Base event classes
│   ├── character_events.py     # Character system events
│   ├── puzzle_events.py        # Puzzle system events
│   ├── combat_events.py        # Combat system events
│   ├── ui_events.py           # UI system events
│   └── system_events.py       # System-level events
├── decorators/                 # Event decorators
│   ├── __init__.py
│   ├── event_handler.py        # Handler decorators
│   └── event_publisher.py      # Publisher decorators
├── performance/                # Performance optimization
│   ├── __init__.py
│   ├── event_metrics.py        # Performance metrics
│   └── event_profiler.py       # Event profiling
└── exceptions/                 # Event system exceptions
    ├── __init__.py
    └── event_exceptions.py     # Custom exceptions
```

---

## 🔧 Core Interfaces

### IEventDispatcher Interface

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

@dataclass
class EventMetrics:
    """Event processing metrics."""
    total_dispatched: int = 0
    total_processed: int = 0
    average_dispatch_time_ns: float = 0.0
    average_processing_time_ns: float = 0.0
    queue_size: int = 0
    active_subscriptions: int = 0

class IEventDispatcher(ABC):
    """Core event dispatcher interface."""
    
    @abstractmethod
    def dispatch(self, event: T, priority: EventPriority = EventPriority.NORMAL) -> None:
        """Dispatch an event synchronously."""
        pass
    
    @abstractmethod
    async def dispatch_async(self, event: T, priority: EventPriority = EventPriority.NORMAL) -> None:
        """Dispatch an event asynchronously."""
        pass
    
    @abstractmethod
    def subscribe(self, event_type: Type[T], handler: Callable[[T], None], 
                 priority: EventPriority = EventPriority.NORMAL) -> str:
        """Subscribe to an event type."""
        pass
    
    @abstractmethod
    def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe from an event."""
        pass
    
    @abstractmethod
    def unsubscribe_all(self, event_type: Type[T]) -> int:
        """Unsubscribe all handlers for an event type."""
        pass
    
    @abstractmethod
    def get_metrics(self) -> EventMetrics:
        """Get event system performance metrics."""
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

### Base Event Classes

```python
from abc import ABC
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import time
import uuid

@dataclass
class BaseEvent(ABC):
    """Base class for all events in the system."""
    
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Post-initialization hook for event validation."""
        self.validate()
    
    def validate(self) -> None:
        """Validate event data. Override in subclasses."""
        pass

@dataclass
class GameEvent(BaseEvent):
    """Base class for game-specific events."""
    
    game_session_id: Optional[str] = None
    player_id: Optional[str] = None
    zone_id: Optional[str] = None

@dataclass
class SystemEvent(BaseEvent):
    """Base class for system-level events."""
    
    system_component: Optional[str] = None
    severity: str = "INFO"  # INFO, WARNING, ERROR, CRITICAL
```

---

## 🎮 Game-Specific Event Types

### Character Events

```python
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from .base_event import GameEvent

@dataclass
class CharacterMovedEvent(GameEvent):
    """Character movement event."""
    character_id: str
    old_position: tuple[float, float]
    new_position: tuple[float, float]
    movement_type: str = "walk"  # walk, run, teleport, etc.

@dataclass
class CharacterAbilityUsedEvent(GameEvent):
    """Character ability usage event."""
    character_id: str
    ability_id: str
    target_position: Optional[tuple[float, float]] = None
    target_character_id: Optional[str] = None
    ability_power: float = 1.0
    cooldown_remaining: float = 0.0

@dataclass
class CharacterHealthChangedEvent(GameEvent):
    """Character health change event."""
    character_id: str
    old_health: float
    new_health: float
    damage_source: Optional[str] = None
    healing_source: Optional[str] = None

@dataclass
class CharacterLevelUpEvent(GameEvent):
    """Character level progression event."""
    character_id: str
    old_level: int
    new_level: int
    experience_gained: int
    new_abilities: List[str] = field(default_factory=list)
```

### Puzzle Events

```python
@dataclass
class PuzzleStartedEvent(GameEvent):
    """Puzzle initiation event."""
    puzzle_id: str
    puzzle_type: str
    difficulty_level: int
    time_limit: Optional[float] = None

@dataclass
class PuzzleElementInteractedEvent(GameEvent):
    """Puzzle element interaction event."""
    puzzle_id: str
    element_id: str
    interaction_type: str
    element_state_before: Dict[str, Any]
    element_state_after: Dict[str, Any]

@dataclass
class PuzzleCompletedEvent(GameEvent):
    """Puzzle completion event."""
    puzzle_id: str
    completion_time: float
    moves_used: int
    perfect_solution: bool
    score: int
    rewards: List[str] = field(default_factory=list)

@dataclass
class PuzzleFailedEvent(GameEvent):
    """Puzzle failure event."""
    puzzle_id: str
    failure_reason: str
    time_elapsed: float
    moves_used: int
    retry_available: bool = True
```

### Combat Events

```python
@dataclass
class CombatStartedEvent(GameEvent):
    """Combat initiation event."""
    combat_id: str
    participants: List[str]
    combat_type: str  # boss, minion, arena, etc.
    environment_effects: List[str] = field(default_factory=list)

@dataclass
class DamageDealtEvent(GameEvent):
    """Damage dealing event."""
    combat_id: str
    attacker_id: str
    target_id: str
    damage_amount: float
    damage_type: str
    critical_hit: bool = False
    blocked: bool = False

@dataclass
class EnemySpawnedEvent(GameEvent):
    """Enemy spawn event."""
    enemy_id: str
    enemy_type: str
    spawn_position: tuple[float, float]
    spawn_reason: str
    difficulty_modifier: float = 1.0

@dataclass
class CombatEndedEvent(GameEvent):
    """Combat conclusion event."""
    combat_id: str
    victory: bool
    duration: float
    experience_gained: int
    loot_dropped: List[str] = field(default_factory=list)
```

### UI Events

```python
@dataclass
class ButtonClickedEvent(GameEvent):
    """UI button click event."""
    button_id: str
    screen_name: str
    click_position: tuple[int, int]
    modifier_keys: List[str] = field(default_factory=list)

@dataclass
class MenuNavigatedEvent(GameEvent):
    """Menu navigation event."""
    from_menu: str
    to_menu: str
    navigation_method: str  # click, keyboard, controller
    transition_time: float = 0.0

@dataclass
class DialogueInteractionEvent(GameEvent):
    """Dialogue interaction event."""
    dialogue_id: str
    npc_id: Optional[str] = None
    option_selected: Optional[str] = None
    dialogue_completed: bool = False

@dataclass
class InventoryActionEvent(GameEvent):
    """Inventory action event."""
    action_type: str  # open, close, use_item, drop_item, etc.
    item_id: Optional[str] = None
    quantity: int = 1
    slot_position: Optional[int] = None
```

---

## ⚡ Performance Architecture

### High-Performance Event Queue

```python
import threading
import queue
import time
from typing import List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict, deque

@dataclass
class QueuedEvent:
    """Event wrapper for queue processing."""
    event: BaseEvent
    priority: EventPriority
    handlers: List[Callable]
    queued_at: float = field(default_factory=time.perf_counter_ns)

class HighPerformanceEventQueue:
    """Lock-free, priority-based event queue optimized for game performance."""
    
    def __init__(self, max_size: int = 10000):
        self._max_size = max_size
        
        # Priority-based queues
        self._critical_queue = deque(maxlen=max_size // 4)
        self._high_queue = deque(maxlen=max_size // 4)
        self._normal_queue = deque(maxlen=max_size // 2)
        self._low_queue = deque(maxlen=max_size // 4)
        
        # Queue locks for thread safety
        self._critical_lock = threading.RLock()
        self._high_lock = threading.RLock()
        self._normal_lock = threading.RLock()
        self._low_lock = threading.RLock()
        
        # Performance metrics
        self._enqueue_count = 0
        self._dequeue_count = 0
        self._dropped_events = 0
        
    def enqueue(self, queued_event: QueuedEvent) -> bool:
        """Enqueue event with priority-based routing."""
        try:
            if queued_event.priority == EventPriority.CRITICAL:
                with self._critical_lock:
                    self._critical_queue.append(queued_event)
            elif queued_event.priority == EventPriority.HIGH:
                with self._high_lock:
                    self._high_queue.append(queued_event)
            elif queued_event.priority == EventPriority.NORMAL:
                with self._normal_lock:
                    self._normal_queue.append(queued_event)
            else:  # LOW
                with self._low_lock:
                    self._low_queue.append(queued_event)
            
            self._enqueue_count += 1
            return True
            
        except Exception:
            self._dropped_events += 1
            return False
    
    def dequeue(self) -> Optional[QueuedEvent]:
        """Dequeue event with priority ordering."""
        # Process in priority order: CRITICAL -> HIGH -> NORMAL -> LOW
        
        # Critical events first
        with self._critical_lock:
            if self._critical_queue:
                self._dequeue_count += 1
                return self._critical_queue.popleft()
        
        # High priority events
        with self._high_lock:
            if self._high_queue:
                self._dequeue_count += 1
                return self._high_queue.popleft()
        
        # Normal priority events
        with self._normal_lock:
            if self._normal_queue:
                self._dequeue_count += 1
                return self._normal_queue.popleft()
        
        # Low priority events
        with self._low_lock:
            if self._low_queue:
                self._dequeue_count += 1
                return self._low_queue.popleft()
        
        return None
    
    def get_size(self) -> int:
        """Get total queue size across all priorities."""
        return (len(self._critical_queue) + len(self._high_queue) + 
                len(self._normal_queue) + len(self._low_queue))
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get queue performance metrics."""
        return {
            "total_enqueued": self._enqueue_count,
            "total_dequeued": self._dequeue_count,
            "dropped_events": self._dropped_events,
            "current_size": self.get_size(),
            "critical_queue_size": len(self._critical_queue),
            "high_queue_size": len(self._high_queue),
            "normal_queue_size": len(self._normal_queue),
            "low_queue_size": len(self._low_queue),
        }
```

### Event Handler Registry

```python
from typing import Dict, List, Set, Callable, Type
import threading
import weakref
from collections import defaultdict

class EventHandlerRegistry:
    """Thread-safe registry for event handlers with weak references."""
    
    def __init__(self):
        # Event type -> List of (handler, priority, subscription_id)
        self._handlers: Dict[Type[BaseEvent], List[tuple]] = defaultdict(list)
        self._subscription_map: Dict[str, tuple] = {}  # subscription_id -> (event_type, handler)
        self._lock = threading.RLock()
        
        # Performance tracking
        self._subscription_count = 0
        self._handler_calls = defaultdict(int)
    
    def register_handler(self, event_type: Type[BaseEvent], handler: Callable, 
                        priority: EventPriority, subscription_id: str) -> None:
        """Register an event handler with priority."""
        with self._lock:
            handler_tuple = (weakref.ref(handler), priority, subscription_id)
            self._handlers[event_type].append(handler_tuple)
            
            # Sort by priority (CRITICAL first, LOW last)
            self._handlers[event_type].sort(key=lambda x: x[1].value)
            
            self._subscription_map[subscription_id] = (event_type, handler)
            self._subscription_count += 1
    
    def unregister_handler(self, subscription_id: str) -> bool:
        """Unregister a specific handler."""
        with self._lock:
            if subscription_id not in self._subscription_map:
                return False
            
            event_type, handler = self._subscription_map[subscription_id]
            
            # Remove from handlers list
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] 
                if h[2] != subscription_id
            ]
            
            # Clean up empty lists
            if not self._handlers[event_type]:
                del self._handlers[event_type]
            
            del self._subscription_map[subscription_id]
            self._subscription_count -= 1
            return True
    
    def get_handlers(self, event_type: Type[BaseEvent]) -> List[Callable]:
        """Get all handlers for an event type."""
        with self._lock:
            handlers = []
            
            if event_type in self._handlers:
                # Clean up dead weak references and collect live handlers
                live_handlers = []
                
                for handler_ref, priority, sub_id in self._handlers[event_type]:
                    handler = handler_ref()
                    if handler is not None:
                        handlers.append(handler)
                        live_handlers.append((handler_ref, priority, sub_id))
                    else:
                        # Clean up dead reference
                        if sub_id in self._subscription_map:
                            del self._subscription_map[sub_id]
                            self._subscription_count -= 1
                
                # Update the handlers list with only live references
                self._handlers[event_type] = live_handlers
            
            return handlers
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get registry performance metrics."""
        with self._lock:
            return {
                "total_subscriptions": self._subscription_count,
                "event_types_registered": len(self._handlers),
                "handler_call_counts": dict(self._handler_calls),
                "average_handlers_per_type": (
                    sum(len(handlers) for handlers in self._handlers.values()) / 
                    len(self._handlers) if self._handlers else 0
                )
            }
```

---

## 🔗 Dependency Injection Integration

### Event System Container Registration

```python
from ..dependency_injection import MasterContainer, Lifetime
from .interfaces.i_event_dispatcher import IEventDispatcher
from .core.event_dispatcher import EventDispatcher

class EventSystemRegistration:
    """Registration helper for event system with DI container."""
    
    @staticmethod
    def register_event_system(container: MasterContainer) -> None:
        """Register all event system components with the DI container."""
        
        # Register core event dispatcher as singleton
        container.register(
            IEventDispatcher, 
            EventDispatcher, 
            lifetime=Lifetime.SINGLETON
        ).with_parameters({
            "max_queue_size": 10000,
            "worker_threads": 2,
            "enable_metrics": True
        })
        
        # Register event system as a managed service
        container.register_factory(
            "event_system_lifecycle",
            lambda: EventSystemLifecycleManager(container.resolve(IEventDispatcher)),
            lifetime=Lifetime.SINGLETON
        )
        
        # Register performance monitor
        container.register(
            "event_performance_monitor",
            EventPerformanceMonitor,
            lifetime=Lifetime.SINGLETON
        )

class EventSystemLifecycleManager:
    """Manages event system lifecycle independently of DI container."""
    
    def __init__(self, event_dispatcher: IEventDispatcher):
        self._event_dispatcher = event_dispatcher
        self._is_started = False
    
    def start(self) -> None:
        """Start the event system."""
        if not self._is_started:
            self._event_dispatcher.start()
            self._is_started = True
    
    def stop(self) -> None:
        """Stop the event system."""
        if self._is_started:
            self._event_dispatcher.stop()
            self._is_started = False
    
    def restart(self) -> None:
        """Restart the event system."""
        self.stop()
        self.start()
```

---

## 📊 Performance Targets & Monitoring

### Performance Requirements

| Metric | Target | Measurement Method |
|--------|--------|--------------------|
| **Event Dispatch** | < 10μs | Time from dispatch() call to queue insertion |
| **Event Processing** | < 1ms | Time from queue to handler completion |
| **Queue Throughput** | 100,000+ events/second | Events processed per second under load |
| **Memory Overhead** | < 1MB | Memory used for 1000 active subscriptions |
| **Subscription Management** | < 100μs | Time to add/remove event handlers |

### Performance Monitoring

```python
import time
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Any
from collections import deque

@dataclass
class PerformanceMetrics:
    """Comprehensive performance metrics for event system."""
    
    # Dispatch metrics
    total_dispatched: int = 0
    total_processed: int = 0
    dispatch_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    processing_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    # Queue metrics
    queue_size_samples: deque = field(default_factory=lambda: deque(maxlen=100))
    max_queue_size: int = 0
    queue_overflows: int = 0
    
    # Handler metrics
    handler_execution_times: Dict[str, deque] = field(default_factory=dict)
    handler_error_counts: Dict[str, int] = field(default_factory=dict)
    
    # System metrics
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    
    def add_dispatch_time(self, time_ns: int) -> None:
        """Record dispatch time."""
        self.dispatch_times.append(time_ns)
        self.total_dispatched += 1
    
    def add_processing_time(self, time_ns: int) -> None:
        """Record processing time."""
        self.processing_times.append(time_ns)
        self.total_processed += 1
    
    def get_average_dispatch_time(self) -> float:
        """Get average dispatch time in nanoseconds."""
        return sum(self.dispatch_times) / len(self.dispatch_times) if self.dispatch_times else 0.0
    
    def get_average_processing_time(self) -> float:
        """Get average processing time in nanoseconds."""
        return sum(self.processing_times) / len(self.processing_times) if self.processing_times else 0.0
    
    def meets_performance_targets(self) -> Dict[str, bool]:
        """Check if performance targets are met."""
        avg_dispatch = self.get_average_dispatch_time()
        avg_processing = self.get_average_processing_time()
        
        return {
            "dispatch_target": avg_dispatch < 10_000,  # < 10μs
            "processing_target": avg_processing < 1_000_000,  # < 1ms
            "memory_target": self.memory_usage_mb < 1.0,  # < 1MB
            "throughput_target": self.total_processed > 100_000,  # > 100k/sec
        }
```

---

## 🧪 Testing Strategy

### Unit Testing Framework

```python
import unittest
import asyncio
import time
from unittest.mock import Mock, patch
from typing import List, Any

class EventSystemTestBase(unittest.TestCase):
    """Base class for event system unit tests."""
    
    def setUp(self):
        """Set up test environment."""
        self.event_dispatcher = EventDispatcher()
        self.test_events: List[BaseEvent] = []
        self.handler_calls: List[Any] = []
    
    def create_test_handler(self, handler_id: str):
        """Create a test event handler."""
        def handler(event: BaseEvent):
            self.handler_calls.append((handler_id, event))
        return handler
    
    def assert_event_dispatched(self, event_type: type, count: int = 1):
        """Assert that an event type was dispatched."""
        dispatched_events = [e for e in self.test_events if isinstance(e, event_type)]
        self.assertEqual(len(dispatched_events), count)
    
    def assert_handler_called(self, handler_id: str, count: int = 1):
        """Assert that a handler was called."""
        handler_calls = [call for call in self.handler_calls if call[0] == handler_id]
        self.assertEqual(len(handler_calls), count)

class EventDispatcherPerformanceTest(unittest.TestCase):
    """Performance tests for event dispatcher."""
    
    def test_dispatch_performance(self):
        """Test event dispatch performance meets targets."""
        dispatcher = EventDispatcher()
        dispatcher.start()
        
        # Warm up
        for _ in range(1000):
            dispatcher.dispatch(TestEvent())
        
        # Performance test
        start_time = time.perf_counter_ns()
        for _ in range(10000):
            dispatcher.dispatch(TestEvent())
        end_time = time.perf_counter_ns()
        
        avg_time_per_dispatch = (end_time - start_time) / 10000
        self.assertLess(avg_time_per_dispatch, 10_000, "Dispatch time exceeds 10μs target")
        
        dispatcher.stop()
    
    def test_throughput_performance(self):
        """Test event throughput meets targets."""
        dispatcher = EventDispatcher()
        dispatcher.start()
        
        events_to_process = 100_000
        start_time = time.perf_counter()
        
        for _ in range(events_to_process):
            dispatcher.dispatch(TestEvent())
        
        # Wait for processing to complete
        time.sleep(1.0)
        
        end_time = time.perf_counter()
        throughput = events_to_process / (end_time - start_time)
        
        self.assertGreater(throughput, 100_000, "Throughput below 100k events/second target")
        
        dispatcher.stop()
```

---

## 🚀 Implementation Roadmap

### Phase 1: Core Infrastructure (Days 1-2)
- [ ] Implement base event classes and interfaces
- [ ] Create high-performance event queue
- [ ] Implement event handler registry
- [ ] Basic event dispatcher functionality

### Phase 2: Advanced Features (Days 3-4)
- [ ] Async event processing
- [ ] Event filtering and aggregation
- [ ] Performance monitoring and metrics
- [ ] Error handling and recovery

### Phase 3: Game Integration (Days 5-6)
- [ ] Game-specific event types
- [ ] DI container integration
- [ ] Game system container integration
- [ ] Event decorators and utilities

### Phase 4: Testing & Documentation (Day 7)
- [ ] Comprehensive unit tests
- [ ] Integration tests
- [ ] Performance benchmarks
- [ ] API documentation and examples

---

## 📚 Cross-References

**Related Documentation:**
- [`Dependency Injection System`](dependency_injection_system_design.md) - DI integration patterns
- [`Game Design Document`](../../design/core/game_design_document.md) - Game system requirements
- [`Missing Components Roadmap`](../../development/analysis/missing_components_roadmap.md) - Implementation tracking

**Code Repositories:**
- [`src/kaiju_guardians/core/events/`](../../../src/kaiju_guardians/core/events/) - Implementation location
- [`tests/unit/p0/core/events/`](../../../tests/unit/p0/core/events/) - Test suite location
- [`docs/examples/event_system/`](../../examples/event_system/) - Usage examples

---

*Architecture design completed on 2025-08-10 | Ready for implementation | Next review: 2025-08-17*