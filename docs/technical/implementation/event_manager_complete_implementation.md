# 🎯 EventManager Complete Implementation Specification
## Kaiju Guardians: Earth's Protectors - Comprehensive Event System Implementation

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Complete Implementation Specification  
> **Priority**: Critical - Foundation Component Implementation

---

## 📋 Table of Contents

- [🎯 EventManager Complete Implementation Specification](#-eventmanager-complete-implementation-specification)
  - [Kaiju Guardians: Earth's Protectors - Comprehensive Event System Implementation](#kaiju-guardians-earths-protectors---comprehensive-event-system-implementation)
  - [📋 Table of Contents](#-table-of-contents)
  - [🎯 Implementation Overview](#-implementation-overview)
    - [Architecture Summary](#architecture-summary)
    - [Key Components](#key-components)
  - [🏗️ Core EventManager Class](#️-core-eventmanager-class)
    - [EventManager Implementation](#eventmanager-implementation)
  - [🔄 Event Queuing and Processing](#-event-queuing-and-processing)
    - [Priority Event Queue Implementation](#priority-event-queue-implementation)

---

## 🎯 Implementation Overview

### Architecture Summary

The EventManager serves as the central orchestrator for the hybrid event system, providing:

- **Real-time Event Processing**: Sub-10μs synchronous event dispatch
- **Batch Event Processing**: High-throughput asynchronous processing
- **Cross-Language Bridge**: Seamless Python ↔ TypeScript communication
- **Event Persistence**: Configurable storage with replay capabilities
- **Performance Monitoring**: Comprehensive metrics and diagnostics

### Key Components

```python
# Core EventManager Implementation Structure
src/kaiju_guardians/core/events/
├── core/
│   ├── event_manager.py              # Main EventManager class
│   ├── event_dispatcher.py           # High-performance dispatcher
│   ├── event_queue.py                # Priority-based queuing
│   ├── event_processor.py            # Batch and real-time processing
│   └── event_router.py               # Event routing and filtering
├── listeners/
│   ├── event_listener.py             # Base listener interface
│   ├── priority_listener.py          # Priority-based execution
│   ├── async_listener.py             # Asynchronous event handling
│   └── batch_listener.py             # Batch processing listeners
├── persistence/
│   ├── event_store.py                # Event storage interface
│   ├── memory_store.py               # In-memory storage
│   ├── database_store.py             # Database persistence
│   ├── file_store.py                 # File system storage
│   └── replay_manager.py             # Event replay system
├── schema/
│   ├── event_schema.py               # Schema validation
│   ├── version_manager.py            # Schema versioning
│   └── compatibility_checker.py     # Backward compatibility
├── monitoring/
│   ├── performance_monitor.py        # Performance metrics
│   ├── metrics_collector.py          # Metrics aggregation
│   └── health_checker.py             # System health monitoring
└── configuration/
    ├── event_config.py               # Configuration management
    ├── queue_config.py               # Queue configuration
    └── bridge_config.py              # Bridge configuration
```

---

## 🏗️ Core EventManager Class

### EventManager Implementation

```python
"""
EventManager - Comprehensive event system orchestrator
Provides real-time and batch event processing with cross-language support
"""

import asyncio
import threading
import time
from typing import Dict, List, Optional, Callable, Any, Union, Type
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import logging
from concurrent.futures import ThreadPoolExecutor
import weakref
import uuid

# Core interfaces and types
class EventPriority(Enum):
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3

class ProcessingMode(Enum):
    REAL_TIME = "real_time"
    BATCH = "batch"
    HYBRID = "hybrid"

@dataclass
class EventMetrics:
    """Event processing metrics"""
    total_events: int = 0
    processed_events: int = 0
    failed_events: int = 0
    avg_processing_time_ms: float = 0.0
    peak_queue_size: int = 0
    throughput_events_per_sec: float = 0.0
    last_updated: float = field(default_factory=time.time)

@dataclass
class EventConfiguration:
    """Event system configuration"""
    max_queue_size: int = 10000
    worker_threads: int = 4
    batch_size: int = 100
    batch_timeout_ms: int = 1000
    enable_persistence: bool = True
    enable_metrics: bool = True
    enable_bridge: bool = True
    bridge_port: int = 8765
    storage_backend: str = "memory"  # memory, database, file
    retry_attempts: int = 3
    retry_delay_ms: int = 100
    dead_letter_queue_size: int = 1000

class IEventListener(ABC):
    """Base interface for event listeners"""
    
    @abstractmethod
    async def handle_event(self, event: 'BaseEvent') -> bool:
        """Handle an event, return True if successful"""
        pass
    
    @property
    @abstractmethod
    def priority(self) -> EventPriority:
        """Get listener priority"""
        pass
    
    @property
    @abstractmethod
    def event_types(self) -> List[Type]:
        """Get supported event types"""
        pass

class BaseEvent:
    """Base event class with comprehensive metadata"""
    
    def __init__(self, event_type: str, data: Dict[str, Any] = None, 
                 priority: EventPriority = EventPriority.NORMAL,
                 source: str = None, target: str = None):
        self.id = str(uuid.uuid4())
        self.event_type = event_type
        self.data = data or {}
        self.priority = priority
        self.source = source
        self.target = target
        self.timestamp = time.time()
        self.correlation_id = None
        self.retry_count = 0
        self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for serialization"""
        return {
            'id': self.id,
            'event_type': self.event_type,
            'data': self.data,
            'priority': self.priority.name,
            'source': self.source,
            'target': self.target,
            'timestamp': self.timestamp,
            'correlation_id': self.correlation_id,
            'retry_count': self.retry_count,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseEvent':
        """Create event from dictionary"""
        event = cls(
            event_type=data['event_type'],
            data=data.get('data', {}),
            priority=EventPriority[data.get('priority', 'NORMAL')],
            source=data.get('source'),
            target=data.get('target')
        )
        event.id = data.get('id', event.id)
        event.timestamp = data.get('timestamp', event.timestamp)
        event.correlation_id = data.get('correlation_id')
        event.retry_count = data.get('retry_count', 0)
        event.metadata = data.get('metadata', {})
        return event

class EventManager:
    """
    Comprehensive EventManager implementation providing:
    - Real-time and batch event processing
    - Priority-based event queuing
    - Event filtering and transformation
    - Cross-language bridge communication
    - Event persistence and replay
    - Performance monitoring and metrics
    """
    
    def __init__(self, config: EventConfiguration = None):
        self.config = config or EventConfiguration()
        self.logger = logging.getLogger(__name__)
        
        # Core components
        self._event_queue = PriorityEventQueue(self.config.max_queue_size)
        self._batch_queue = BatchEventQueue(self.config.batch_size, self.config.batch_timeout_ms)
        self._dead_letter_queue = DeadLetterQueue(self.config.dead_letter_queue_size)
        
        # Listener management
        self._listeners: Dict[Type, List[IEventListener]] = {}
        self._listener_priorities: Dict[IEventListener, EventPriority] = {}
        
        # Processing components
        self._executor = ThreadPoolExecutor(max_workers=self.config.worker_threads)
        self._processing_tasks: List[asyncio.Task] = []
        self._is_running = False
        self._shutdown_event = asyncio.Event()
        
        # Filtering and transformation
        self._filters: List[Callable[[BaseEvent], bool]] = []
        self._transformers: List[Callable[[BaseEvent], BaseEvent]] = []
        self._routers: List[Callable[[BaseEvent], Optional[str]]] = []
        
        # Persistence and replay
        self._event_store = self._create_event_store()
        self._replay_manager = EventReplayManager(self._event_store)
        
        # Performance monitoring
        self._metrics = EventMetrics()
        self._performance_monitor = PerformanceMonitor()
        self._health_checker = HealthChecker()
        
        # Bridge communication
        self._bridge = None
        if self.config.enable_bridge:
            self._bridge = EventBridge(self.config.bridge_port)
        
        # Error handling
        self._error_handlers: List[Callable[[Exception, BaseEvent], None]] = []
        
        self.logger.info(f"EventManager initialized with config: {self.config}")
    
    async def start(self) -> None:
        """Start the event manager and all processing components"""
        if self._is_running:
            self.logger.warning("EventManager is already running")
            return
        
        self.logger.info("Starting EventManager...")
        
        try:
            # Start core components
            await self._event_queue.start()
            await self._batch_queue.start()
            
            # Start persistence layer
            if self.config.enable_persistence:
                await self._event_store.start()
            
            # Start bridge communication
            if self._bridge:
                await self._bridge.start()
            
            # Start processing tasks
            self._processing_tasks = [
                asyncio.create_task(self._real_time_processor()),
                asyncio.create_task(self._batch_processor()),
                asyncio.create_task(self._metrics_updater()),
                asyncio.create_task(self._health_monitor())
            ]
            
            self._is_running = True
            self.logger.info("EventManager started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to start EventManager: {e}")
            await self.stop()
            raise
    
    async def stop(self) -> None:
        """Stop the event manager and cleanup resources"""
        if not self._is_running:
            return
        
        self.logger.info("Stopping EventManager...")
        
        # Signal shutdown
        self._shutdown_event.set()
        self._is_running = False
        
        # Cancel processing tasks
        for task in self._processing_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self._processing_tasks:
            await asyncio.gather(*self._processing_tasks, return_exceptions=True)
        
        # Stop components
        await self._event_queue.stop()
        await self._batch_queue.stop()
        
        if self._bridge:
            await self._bridge.stop()
        
        if self.config.enable_persistence:
            await self._event_store.stop()
        
        # Shutdown executor
        self._executor.shutdown(wait=True)
        
        self.logger.info("EventManager stopped")
    
    # Event Publishing Methods
    
    async def publish(self, event: BaseEvent, mode: ProcessingMode = ProcessingMode.REAL_TIME) -> bool:
        """
        Publish an event for processing
        
        Args:
            event: The event to publish
            mode: Processing mode (real_time, batch, hybrid)
            
        Returns:
            True if event was successfully queued
        """
        if not self._is_running:
            self.logger.error("Cannot publish event - EventManager not running")
            return False
        
        try:
            # Apply filters
            if not self._apply_filters(event):
                self.logger.debug(f"Event {event.id} filtered out")
                return True
            
            # Apply transformations
            event = self._apply_transformations(event)
            
            # Apply routing
            route = self._apply_routing(event)
            if route:
                event.target = route
            
            # Persist event if enabled
            if self.config.enable_persistence:
                await self._event_store.store_event(event)
            
            # Queue for processing
            if mode == ProcessingMode.REAL_TIME:
                success = await self._event_queue.enqueue(event)
            elif mode == ProcessingMode.BATCH:
                success = await self._batch_queue.enqueue(event)
            else:  # HYBRID
                # Use priority to determine processing mode
                if event.priority in [EventPriority.CRITICAL, EventPriority.HIGH]:
                    success = await self._event_queue.enqueue(event)
                else:
                    success = await self._batch_queue.enqueue(event)
            
            if success:
                self._metrics.total_events += 1
                self.logger.debug(f"Event {event.id} queued for {mode.value} processing")
            else:
                self.logger.warning(f"Failed to queue event {event.id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error publishing event {event.id}: {e}")
            await self._handle_error(e, event)
            return False
    
    def publish_sync(self, event: BaseEvent) -> bool:
        """Synchronous event publishing for real-time scenarios"""
        try:
            # Apply filters and transformations synchronously
            if not self._apply_filters(event):
                return True
            
            event = self._apply_transformations(event)
            
            # Process immediately with listeners
            return self._process_event_sync(event)
            
        except Exception as e:
            self.logger.error(f"Error in sync publish: {e}")
            return False
    
    # Event Subscription Methods
    
    def subscribe(self, event_type: Type, listener: IEventListener) -> str:
        """
        Subscribe a listener to specific event types
        
        Args:
            event_type: The event type to listen for
            listener: The listener instance
            
        Returns:
            Subscription ID for unsubscribing
        """
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        
        self._listeners[event_type].append(listener)
        self._listener_priorities[listener] = listener.priority
        
        # Sort listeners by priority
        self._listeners[event_type].sort(key=lambda l: l.priority.value)
        
        subscription_id = f"{event_type.__name__}_{id(listener)}"
        self.logger.info(f"Listener subscribed to {event_type.__name__} with priority {listener.priority.name}")
        
        return subscription_id
    
    def unsubscribe(self, event_type: Type, listener: IEventListener) -> bool:
        """Unsubscribe a listener from event type"""
        if event_type in self._listeners and listener in self._listeners[event_type]:
            self._listeners[event_type].remove(listener)
            if listener in self._listener_priorities:
                del self._listener_priorities[listener]
            
            self.logger.info(f"Listener unsubscribed from {event_type.__name__}")
            return True
        
        return False
    
    # Event Filtering and Transformation
    
    def add_filter(self, filter_func: Callable[[BaseEvent], bool]) -> None:
        """Add an event filter function"""
        self._filters.append(filter_func)
        self.logger.info("Event filter added")
    
    def add_transformer(self, transformer_func: Callable[[BaseEvent], BaseEvent]) -> None:
        """Add an event transformer function"""
        self._transformers.append(transformer_func)
        self.logger.info("Event transformer added")
    
    def add_router(self, router_func: Callable[[BaseEvent], Optional[str]]) -> None:
        """Add an event router function"""
        self._routers.append(router_func)
        self.logger.info("Event router added")
    
    # Event Replay and Recovery
    
    async def replay_events(self, from_timestamp: float = None, 
                          to_timestamp: float = None,
                          event_types: List[str] = None) -> int:
        """
        Replay events from persistence store
        
        Args:
            from_timestamp: Start timestamp for replay
            to_timestamp: End timestamp for replay
            event_types: Specific event types to replay
            
        Returns:
            Number of events replayed
        """
        if not self.config.enable_persistence:
            self.logger.error("Cannot replay events - persistence not enabled")
            return 0
        
        return await self._replay_manager.replay_events(
            from_timestamp, to_timestamp, event_types
        )
    
    # Performance and Monitoring
    
    def get_metrics(self) -> EventMetrics:
        """Get current event processing metrics"""
        return self._metrics
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get system health status"""
        return self._health_checker.get_status()
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get queue status information"""
        return {
            'real_time_queue_size': self._event_queue.size(),
            'batch_queue_size': self._batch_queue.size(),
            'dead_letter_queue_size': self._dead_letter_queue.size(),
            'max_queue_size': self.config.max_queue_size,
            'queue_utilization': self._event_queue.size() / self.config.max_queue_size
        }
    
    # Error Handling
    
    def add_error_handler(self, handler: Callable[[Exception, BaseEvent], None]) -> None:
        """Add an error handler for event processing failures"""
        self._error_handlers.append(handler)
        self.logger.info("Error handler added")
    
    # Private Implementation Methods
    
    async def _real_time_processor(self) -> None:
        """Real-time event processing loop"""
        self.logger.info("Real-time processor started")
        
        while not self._shutdown_event.is_set():
            try:
                event = await self._event_queue.dequeue(timeout=0.1)
                if event:
                    start_time = time.perf_counter()
                    success = await self._process_event(event)
                    processing_time = (time.perf_counter() - start_time) * 1000
                    
                    if success:
                        self._metrics.processed_events += 1
                    else:
                        self._metrics.failed_events += 1
                        await self._dead_letter_queue.enqueue(event)
                    
                    # Update performance metrics
                    self._performance_monitor.record_processing_time(processing_time)
                    
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Error in real-time processor: {e}")
                await asyncio.sleep(0.1)
        
        self.logger.info("Real-time processor stopped")
    
    async def _batch_processor(self) -> None:
        """Batch event processing loop"""
        self.logger.info("Batch processor started")
        
        while not self._shutdown_event.is_set():
            try:
                events = await self._batch_queue.dequeue_batch()
                if events:
                    start_time = time.perf_counter()
                    results = await self._process_event_batch(events)
                    processing_time = (time.perf_counter() - start_time) * 1000
                    
                    successful = sum(1 for r in results if r)
                    failed = len(results) - successful
                    
                    self._metrics.processed_events += successful
                    self._metrics.failed_events += failed
                    
                    # Handle failed events
                    for i, success in enumerate(results):
                        if not success:
                            await self._dead_letter_queue.enqueue(events[i])
                    
                    # Update performance metrics
                    self._performance_monitor.record_batch_processing_time(
                        processing_time, len(events)
                    )
                
                await asyncio.sleep(0.01)  # Small delay to prevent busy waiting
                
            except Exception as e:
                self.logger.error(f"Error in batch processor: {e}")
                await asyncio.sleep(0.1)
        
        self.logger.info("Batch processor stopped")
    
    async def _process_event(self, event: BaseEvent) -> bool:
        """Process a single event with all registered listeners"""
        try:
            event_type = type(event)
            listeners = self._listeners.get(event_type, [])
            
            if not listeners:
                self.logger.debug(f"No listeners for event type {event_type.__name__}")
                return True
            
            # Process with priority-ordered listeners
            for listener in listeners:
                try:
                    success = await listener.handle_event(event)
                    if not success:
                        self.logger.warning(f"Listener {listener.__class__.__name__} failed to process event {event.id}")
                        return False
                        
                except Exception as e:
                    self.logger.error(f"Error in listener {listener.__class__.__name__}: {e}")
                    await self._handle_error(e, event)
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error processing event {event.id}: {e}")
            await self._handle_error(e, event)
            return False
    
    def _process_event_sync(self, event: BaseEvent) -> bool:
        """Synchronous event processing for real-time scenarios"""
        try:
            event_type = type(event)
            listeners = self._listeners.get(event_type, [])
            
            for listener in listeners:
                # For sync processing, we need sync-compatible listeners
                if hasattr(listener, 'handle_event_sync'):
                    success = listener.handle_event_sync(event)
                    if not success:
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error in sync event processing: {e}")
            return False
    
    async def _process_event_batch(self, events: List[BaseEvent]) -> List[bool]:
        """Process a batch of events concurrently"""
        tasks = [self._process_event(event) for event in events]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Convert exceptions to False
        return [result if isinstance(result, bool) else False for result in results]
    
    def _apply_filters(self, event: BaseEvent) -> bool:
        """Apply all registered filters to an event"""
        for filter_func in self._filters:
            try:
                if not filter_func(event):
                    return False
            except Exception as e:
                self.logger.error(f"Error in event filter: {e}")
                return False
        return True
    
    def _apply_transformations(self, event: BaseEvent) -> BaseEvent:
        """Apply all registered transformations to an event"""
        for transformer in self._transformers:
            try:
                event = transformer(event)
            except Exception as e:
                self.logger.error(f"Error in event transformer: {e}")
        return event
    
    def _apply_routing(self, event: BaseEvent) -> Optional[str]:
        """Apply routing logic to determine event target"""
        for router in self._routers:
            try:
                route = router(event)
                if route:
                    return route
            except Exception as e:
                self.logger.error(f"Error in event router: {e}")
        return None
    
    async def _handle_error(self, error: Exception, event: BaseEvent) -> None:
        """Handle event processing errors"""
        for handler in self._error_handlers:
            try:
                handler(error, event)
            except Exception as e:
                self.logger.error(f"Error in error handler: {e}")
    
    def _create_event_store(self) -> 'IEventStore':
        """Create appropriate event store based on configuration"""
        if self.config.storage_backend == "memory":
            return MemoryEventStore()
        elif self.config.storage_backend == "database":
            return DatabaseEventStore()
        elif self.config.storage_backend == "file":
            return FileEventStore()
        else:
            self.logger.warning(f"Unknown storage backend: {self.config.storage_backend}, using memory")
            return MemoryEventStore()
    
    async def _metrics_updater(self) -> None:
        """Update performance metrics periodically"""
        while not self._shutdown_event.is_set():
            try:
                # Update queue metrics
                self._metrics.peak_queue_size = max(
                    self._metrics.peak_queue_size,
                    self._event_queue.size()
                )
                
                # Update throughput
                current_time = time.time()
                time_diff = current_time - self._metrics.last_updated
                if time_diff > 0:
                    self._metrics.throughput_events_per_sec = (
                        self._metrics.processed_events / time_diff
                    )
                
                # Update average processing time
                self._metrics.avg_processing_time_ms = (
                    self._performance_monitor.get_average_processing_time()
                )
                
                self._metrics.last_updated = current_time
                
                await asyncio.sleep(1.0)  # Update every second
                
            except Exception as e:
                self.logger.error(f"Error updating metrics: {e}")
                await asyncio.sleep(1.0)
    
    async def _health_monitor(self) -> None:
        """Monitor system health and performance"""
        while not self._shutdown_event.is_set():
            try:
                # Check queue health
                queue_utilization = self._event_queue.size() / self.config.max_queue_size
                if queue_utilization > 0.9:
                    self.logger.warning(f"High queue utilization: {queue_utilization:.2%}")
                
                # Check processing performance
                avg_time = self._performance_monitor.get_average_processing_time()
                if avg_time > 100:  # 100ms threshold
                    self.logger.warning(f"High average processing time: {avg_time:.2f}ms")
                
                # Check error rate
                total_events = self._metrics.total_events
                if total_events > 0:
                    error_rate = self._metrics.failed_events / total_events
                    if error_rate > 0.05:  # 5% error rate threshold
                        self.logger.warning(f"High error rate: {error_rate:.2%}")
                
                await asyncio.sleep(5.0)  # Check every 5 seconds
                
            except Exception as e:
                self.logger.error(f"Error in health monitor: {e}")
                await asyncio.sleep(5.0)
```

---

## 🔄 Event Queuing and Processing

### Priority Event Queue Implementation

```python
class PriorityEventQueue:
    """High-performance priority-based event queue"""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._queues = {
            EventPriority.CRITICAL: asyncio.Queue(maxsize=max_size // 4),
            EventPriority.HIGH: asyncio.Queue(maxsize=max_size // 4),
            EventPriority.NORMAL: asyncio.Queue(maxsize=max_size // 2),
            EventPriority.LOW: asyncio.Queue(maxsize=max_size // 4)
        }
        self._total_size = 0
        self._lock = asyncio.Lock()
    
    async def enqueue(self, event: BaseEvent) -> bool:
        """Enqueue event with priority handling"""
        async with self._lock:
            if self._total_size >= self.max_size:
                return False
            
            try:
                queue = self._queues[event.priority]
                queue.put_nowait(event)
                self._total_size += 1
                return True
            except asyncio.QueueFull:
                return False
    
    async def dequeue(self, timeout: float = None) -> Optional[BaseEvent]:
        """Dequeue event with priority ordering"""
        # Check queues in priority order
        for priority in [EventPriority.CRITICAL, EventPriority.HIGH, 
                        EventPriority.NORMAL, EventPriority.LOW]:
            queue = self._queues[priority]
            try:
                event = queue.get_nowait()
                async with self._lock:
                    self._total_size -= 1
                return event
            except asyncio.QueueEmpty:
                continue
        
        # If no events available and timeout specified, wait
        if timeout:
            try:
                # Wait for any queue to have an event
                done, pending = await asyncio.wait(
                    [queue.get() for queue in self._queues.values()],
                    timeout=timeout,
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                if done:
                    event = done.pop().result()
                    async with self._lock:
                        self._total_size -= 1
                    
                    # Cancel pending tasks
                    for task in pending:
                        task.cancel()
                    
                    return event
                    
            except asyncio.TimeoutError:
                pass
        
        return None
    
    def size(self) -> int:
        """Get total queue size"""
        return self._total_size
    
    async def start(self) -> None:
        """Start queue operations"""
        pass
    
    async def stop(self) -> None:
        """Stop queue operations and cleanup"""
        async with self._lock:
            for queue in self._queues.values():
                while not queue.empty():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break
            self._total_size = 0

class BatchEventQueue:
    """Batch processing queue with timeout-based flushing"""
    
    def __init__(self, batch_size: int = 100, timeout_ms: int = 1000):
        self.batch_size = batch_size
        self.timeout_ms = timeout_ms
        self._events: List[BaseEvent] = []
        self._last_flush = time.time()
        self._lock = asyncio.Lock()
        self._condition = asyncio.Condition(self._lock)
    
    async def enqueue(self, event: BaseEvent) -> bool:
        """Add event to batch queue"""
        async with self._condition:
            self._events.append(event)
            
            # Notify if batch is ready
            if len(self._events) >= self.batch_size:
                self._condition.notify()
            
            return True
    
    async def dequeue_batch(self) -> List[BaseEvent]:
        """Get a batch of events"""
        async with self