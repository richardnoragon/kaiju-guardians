# 🎧 Event Listeners Implementation
## Kaiju Guardians: Earth's Protectors - Priority-Based Event Handling System

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Complete Implementation Specification  
> **Priority**: Critical - Event System Component

---

## 📋 Table of Contents

- [🎧 Event Listeners Implementation](#-event-listeners-implementation)
  - [Kaiju Guardians: Earth's Protectors - Priority-Based Event Handling System](#kaiju-guardians-earths-protectors---priority-based-event-handling-system)
  - [📋 Table of Contents](#-table-of-contents)
  - [🏗️ Listener Architecture](#️-listener-architecture)
    - [Core Listener Interfaces](#core-listener-interfaces)
  - [🎯 Priority-Based Execution](#-priority-based-execution)
    - [Priority Management System](#priority-management-system)

---

## 🏗️ Listener Architecture

### Core Listener Interfaces

```python
"""
Event Listener System - Priority-based execution with comprehensive error handling
Supports synchronous, asynchronous, and batch processing patterns
"""

import asyncio
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Callable, Any, Union, Type, Set
from dataclasses import dataclass, field
from enum import Enum
import threading
import weakref
from concurrent.futures import ThreadPoolExecutor, Future
import traceback
import uuid

class ListenerState(Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"
    DISPOSED = "disposed"

class RetryPolicy(Enum):
    NONE = "none"
    IMMEDIATE = "immediate"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    FIXED_DELAY = "fixed_delay"

@dataclass
class ListenerMetrics:
    """Performance metrics for event listeners"""
    total_events_handled: int = 0
    successful_events: int = 0
    failed_events: int = 0
    avg_processing_time_ms: float = 0.0
    max_processing_time_ms: float = 0.0
    last_error: Optional[str] = None
    last_error_time: Optional[float] = None
    retry_count: int = 0
    state_changes: int = 0
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)

@dataclass
class ListenerConfiguration:
    """Configuration for event listeners"""
    max_concurrent_events: int = 10
    timeout_seconds: float = 30.0
    retry_policy: RetryPolicy = RetryPolicy.EXPONENTIAL_BACKOFF
    max_retries: int = 3
    retry_delay_ms: int = 100
    enable_metrics: bool = True
    enable_circuit_breaker: bool = True
    circuit_breaker_threshold: int = 5
    circuit_breaker_timeout: float = 60.0
    dead_letter_queue: bool = True

class IEventListener(ABC):
    """Base interface for all event listeners"""
    
    @property
    @abstractmethod
    def listener_id(self) -> str:
        """Unique identifier for the listener"""
        pass
    
    @property
    @abstractmethod
    def priority(self) -> 'EventPriority':
        """Execution priority for the listener"""
        pass
    
    @property
    @abstractmethod
    def event_types(self) -> Set[Type]:
        """Set of event types this listener handles"""
        pass
    
    @property
    @abstractmethod
    def state(self) -> ListenerState:
        """Current state of the listener"""
        pass
    
    @abstractmethod
    async def handle_event(self, event: 'BaseEvent') -> bool:
        """
        Handle an event asynchronously
        
        Args:
            event: The event to handle
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def can_handle(self, event: 'BaseEvent') -> bool:
        """Check if this listener can handle the given event"""
        pass
    
    @abstractmethod
    async def start(self) -> None:
        """Start the listener"""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Stop the listener"""
        pass
    
    @abstractmethod
    def get_metrics(self) -> ListenerMetrics:
        """Get listener performance metrics"""
        pass

class ISyncEventListener(ABC):
    """Interface for synchronous event listeners"""
    
    @abstractmethod
    def handle_event_sync(self, event: 'BaseEvent') -> bool:
        """Handle event synchronously for real-time scenarios"""
        pass

class IBatchEventListener(ABC):
    """Interface for batch event processing listeners"""
    
    @abstractmethod
    async def handle_event_batch(self, events: List['BaseEvent']) -> List[bool]:
        """Handle a batch of events"""
        pass
    
    @property
    @abstractmethod
    def preferred_batch_size(self) -> int:
        """Preferred batch size for optimal processing"""
        pass

class BaseEventListener(IEventListener):
    """
    Base implementation of event listener with comprehensive features:
    - Priority-based execution
    - Error handling and retry logic
    - Circuit breaker pattern
    - Performance monitoring
    - Lifecycle management
    """
    
    def __init__(self, listener_id: str = None, 
                 priority: 'EventPriority' = None,
                 event_types: Set[Type] = None,
                 config: ListenerConfiguration = None):
        self._listener_id = listener_id or f"listener_{uuid.uuid4().hex[:8]}"
        self._priority = priority or EventPriority.NORMAL
        self._event_types = event_types or set()
        self._config = config or ListenerConfiguration()
        
        # State management
        self._state = ListenerState.INACTIVE
        self._state_lock = asyncio.Lock()
        
        # Performance tracking
        self._metrics = ListenerMetrics()
        self._processing_times: List[float] = []
        
        # Error handling
        self._circuit_breaker_failures = 0
        self._circuit_breaker_last_failure = 0
        self._circuit_breaker_open = False
        
        # Concurrency control
        self._semaphore = asyncio.Semaphore(self._config.max_concurrent_events)
        self._active_tasks: Set[asyncio.Task] = set()
        
        # Retry management
        self._retry_queue: List[tuple] = []  # (event, attempt_count, next_retry_time)
        self._retry_task: Optional[asyncio.Task] = None
        
        self.logger = logging.getLogger(f"{__name__}.{self._listener_id}")
    
    @property
    def listener_id(self) -> str:
        return self._listener_id
    
    @property
    def priority(self) -> 'EventPriority':
        return self._priority
    
    @property
    def event_types(self) -> Set[Type]:
        return self._event_types.copy()
    
    @property
    def state(self) -> ListenerState:
        return self._state
    
    def can_handle(self, event: 'BaseEvent') -> bool:
        """Check if listener can handle the event"""
        if self._state not in [ListenerState.ACTIVE]:
            return False
        
        if self._circuit_breaker_open:
            # Check if circuit breaker should be reset
            if time.time() - self._circuit_breaker_last_failure > self._config.circuit_breaker_timeout:
                self._circuit_breaker_open = False
                self._circuit_breaker_failures = 0
                self.logger.info("Circuit breaker reset")
            else:
                return False
        
        # Check event type compatibility
        if self._event_types and type(event) not in self._event_types:
            return False
        
        return True
    
    async def handle_event(self, event: 'BaseEvent') -> bool:
        """Handle event with full error handling and monitoring"""
        if not self.can_handle(event):
            return False
        
        # Acquire semaphore for concurrency control
        async with self._semaphore:
            start_time = time.perf_counter()
            
            try:
                # Create timeout task
                timeout_task = asyncio.create_task(
                    asyncio.sleep(self._config.timeout_seconds)
                )
                
                # Create processing task
                processing_task = asyncio.create_task(
                    self._process_event_internal(event)
                )
                
                self._active_tasks.add(processing_task)
                
                # Wait for either completion or timeout
                done, pending = await asyncio.wait(
                    [processing_task, timeout_task],
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Cancel pending tasks
                for task in pending:
                    task.cancel()
                
                # Check result
                if processing_task in done:
                    success = await processing_task
                    
                    # Update metrics
                    processing_time = (time.perf_counter() - start_time) * 1000
                    await self._update_metrics(success, processing_time)
                    
                    if success:
                        self._reset_circuit_breaker()
                    else:
                        await self._handle_failure(event)
                    
                    return success
                else:
                    # Timeout occurred
                    self.logger.warning(f"Event processing timeout for {event.id}")
                    await self._handle_failure(event)
                    return False
                
            except Exception as e:
                self.logger.error(f"Error handling event {event.id}: {e}")
                await self._handle_failure(event, e)
                return False
            
            finally:
                self._active_tasks.discard(processing_task)
    
    @abstractmethod
    async def _process_event_internal(self, event: 'BaseEvent') -> bool:
        """Internal event processing - to be implemented by subclasses"""
        pass
    
    async def start(self) -> None:
        """Start the listener"""
        async with self._state_lock:
            if self._state != ListenerState.INACTIVE:
                self.logger.warning(f"Listener already started (state: {self._state})")
                return
            
            self._state = ListenerState.ACTIVE
            self._metrics.state_changes += 1
            
            # Start retry processor
            if self._config.retry_policy != RetryPolicy.NONE:
                self._retry_task = asyncio.create_task(self._retry_processor())
            
            self.logger.info(f"Listener {self._listener_id} started")
    
    async def stop(self) -> None:
        """Stop the listener and cleanup"""
        async with self._state_lock:
            if self._state == ListenerState.DISPOSED:
                return
            
            self._state = ListenerState.INACTIVE
            self._metrics.state_changes += 1
            
            # Cancel retry processor
            if self._retry_task:
                self._retry_task.cancel()
                try:
                    await self._retry_task
                except asyncio.CancelledError:
                    pass
            
            # Cancel active tasks
            for task in self._active_tasks.copy():
                task.cancel()
            
            # Wait for tasks to complete
            if self._active_tasks:
                await asyncio.gather(*self._active_tasks, return_exceptions=True)
            
            self.logger.info(f"Listener {self._listener_id} stopped")
    
    async def pause(self) -> None:
        """Pause the listener"""
        async with self._state_lock:
            if self._state == ListenerState.ACTIVE:
                self._state = ListenerState.PAUSED
                self._metrics.state_changes += 1
                self.logger.info(f"Listener {self._listener_id} paused")
    
    async def resume(self) -> None:
        """Resume the listener"""
        async with self._state_lock:
            if self._state == ListenerState.PAUSED:
                self._state = ListenerState.ACTIVE
                self._metrics.state_changes += 1
                self.logger.info(f"Listener {self._listener_id} resumed")
    
    def get_metrics(self) -> ListenerMetrics:
        """Get current listener metrics"""
        self._metrics.last_updated = time.time()
        return self._metrics
    
    # Private helper methods
    
    async def _update_metrics(self, success: bool, processing_time_ms: float) -> None:
        """Update performance metrics"""
        self._metrics.total_events_handled += 1
        
        if success:
            self._metrics.successful_events += 1
        else:
            self._metrics.failed_events += 1
        
        # Update processing time metrics
        self._processing_times.append(processing_time_ms)
        if len(self._processing_times) > 100:  # Keep last 100 measurements
            self._processing_times.pop(0)
        
        self._metrics.avg_processing_time_ms = sum(self._processing_times) / len(self._processing_times)
        self._metrics.max_processing_time_ms = max(
            self._metrics.max_processing_time_ms, processing_time_ms
        )
    
    async def _handle_failure(self, event: 'BaseEvent', error: Exception = None) -> None:
        """Handle event processing failure"""
        self._metrics.failed_events += 1
        
        if error:
            self._metrics.last_error = str(error)
            self._metrics.last_error_time = time.time()
        
        # Update circuit breaker
        if self._config.enable_circuit_breaker:
            self._circuit_breaker_failures += 1
            self._circuit_breaker_last_failure = time.time()
            
            if self._circuit_breaker_failures >= self._config.circuit_breaker_threshold:
                self._circuit_breaker_open = True
                self.logger.warning(f"Circuit breaker opened for listener {self._listener_id}")
        
        # Add to retry queue if retry policy is enabled
        if self._config.retry_policy != RetryPolicy.NONE and event.retry_count < self._config.max_retries:
            next_retry_time = self._calculate_next_retry_time(event.retry_count)
            self._retry_queue.append((event, event.retry_count + 1, next_retry_time))
            self.logger.info(f"Event {event.id} queued for retry (attempt {event.retry_count + 1})")
    
    def _reset_circuit_breaker(self) -> None:
        """Reset circuit breaker on successful processing"""
        if self._circuit_breaker_failures > 0:
            self._circuit_breaker_failures = 0
            if self._circuit_breaker_open:
                self._circuit_breaker_open = False
                self.logger.info(f"Circuit breaker closed for listener {self._listener_id}")
    
    def _calculate_next_retry_time(self, attempt: int) -> float:
        """Calculate next retry time based on retry policy"""
        current_time = time.time()
        
        if self._config.retry_policy == RetryPolicy.IMMEDIATE:
            return current_time
        elif self._config.retry_policy == RetryPolicy.FIXED_DELAY:
            return current_time + (self._config.retry_delay_ms / 1000)
        elif self._config.retry_policy == RetryPolicy.EXPONENTIAL_BACKOFF:
            delay = self._config.retry_delay_ms * (2 ** attempt) / 1000
            return current_time + min(delay, 60.0)  # Cap at 60 seconds
        
        return current_time
    
    async def _retry_processor(self) -> None:
        """Process retry queue"""
        while self._state in [ListenerState.ACTIVE, ListenerState.PAUSED]:
            try:
                current_time = time.time()
                ready_retries = []
                
                # Find events ready for retry
                remaining_retries = []
                for event, attempt, retry_time in self._retry_queue:
                    if retry_time <= current_time:
                        ready_retries.append((event, attempt))
                    else:
                        remaining_retries.append((event, attempt, retry_time))
                
                self._retry_queue = remaining_retries
                
                # Process ready retries
                for event, attempt in ready_retries:
                    if self._state == ListenerState.ACTIVE:
                        event.retry_count = attempt
                        self._metrics.retry_count += 1
                        
                        # Process retry in background
                        asyncio.create_task(self.handle_event(event))
                
                await asyncio.sleep(0.1)  # Check every 100ms
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in retry processor: {e}")
                await asyncio.sleep(1.0)

class PriorityEventListener(BaseEventListener):
    """Event listener with priority-based processing"""
    
    def __init__(self, handler_func: Callable[['BaseEvent'], bool],
                 priority: 'EventPriority' = None,
                 event_types: Set[Type] = None,
                 **kwargs):
        super().__init__(priority=priority, event_types=event_types, **kwargs)
        self._handler_func = handler_func
    
    async def _process_event_internal(self, event: 'BaseEvent') -> bool:
        """Process event using the provided handler function"""
        try:
            if asyncio.iscoroutinefunction(self._handler_func):
                return await self._handler_func(event)
            else:
                # Run sync function in thread pool
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self._handler_func, event)
        except Exception as e:
            self.logger.error(f"Error in handler function: {e}")
            return False

class AsyncEventListener(BaseEventListener):
    """Asynchronous event listener with advanced async patterns"""
    
    def __init__(self, async_handler: Callable[['BaseEvent'], bool],
                 **kwargs):
        super().__init__(**kwargs)
        self._async_handler = async_handler
    
    async def _process_event_internal(self, event: 'BaseEvent') -> bool:
        """Process event asynchronously"""
        try:
            return await self._async_handler(event)
        except Exception as e:
            self.logger.error(f"Error in async handler: {e}")
            return False

class BatchEventListener(BaseEventListener, IBatchEventListener):
    """Listener optimized for batch processing"""
    
    def __init__(self, batch_handler: Callable[[List['BaseEvent']], List[bool]],
                 preferred_batch_size: int = 10,
                 **kwargs):
        super().__init__(**kwargs)
        self._batch_handler = batch_handler
        self._preferred_batch_size = preferred_batch_size
        self._batch_queue: List['BaseEvent'] = []
        self._batch_lock = asyncio.Lock()
        self._batch_processor_task: Optional[asyncio.Task] = None
    
    @property
    def preferred_batch_size(self) -> int:
        return self._preferred_batch_size
    
    async def handle_event(self, event: 'BaseEvent') -> bool:
        """Add event to batch queue"""
        if not self.can_handle(event):
            return False
        
        async with self._batch_lock:
            self._batch_queue.append(event)
            
            # Process batch if it's full
            if len(self._batch_queue) >= self._preferred_batch_size:
                await self._process_batch()
        
        return True
    
    async def handle_event_batch(self, events: List['BaseEvent']) -> List[bool]:
        """Handle a batch of events directly"""
        try:
            if asyncio.iscoroutinefunction(self._batch_handler):
                return await self._batch_handler(events)
            else:
                # Run sync function in thread pool
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self._batch_handler, events)
        except Exception as e:
            self.logger.error(f"Error in batch handler: {e}")
            return [False] * len(events)
    
    async def _process_event_internal(self, event: 'BaseEvent') -> bool:
        """Single event processing - add to batch"""
        return await self.handle_event(event)
    
    async def _process_batch(self) -> None:
        """Process current batch"""
        if not self._batch_queue:
            return
        
        batch = self._batch_queue.copy()
        self._batch_queue.clear()
        
        start_time = time.perf_counter()
        results = await self.handle_event_batch(batch)
        processing_time = (time.perf_counter() - start_time) * 1000
        
        # Update metrics
        for i, success in enumerate(results):
            await self._update_metrics(success, processing_time / len(results))
            
            if not success:
                await self._handle_failure(batch[i])
    
    async def start(self) -> None:
        """Start batch listener with periodic batch processing"""
        await super().start()
        
        # Start batch processor for timeout-based processing
        self._batch_processor_task = asyncio.create_task(self._batch_timeout_processor())
    
    async def stop(self) -> None:
        """Stop batch listener and process remaining events"""
        # Process any remaining events in batch
        async with self._batch_lock:
            if self._batch_queue:
                await self._process_batch()
        
        # Cancel batch processor
        if self._batch_processor_task:
            self._batch_processor_task.cancel()
            try:
                await self._batch_processor_task
            except asyncio.CancelledError:
                pass
        
        await super().stop()
    
    async def _batch_timeout_processor(self) -> None:
        """Process batches based on timeout"""
        while self._state in [ListenerState.ACTIVE, ListenerState.PAUSED]:
            try:
                await asyncio.sleep(self._config.timeout_seconds / 10)  # Check frequently
                
                async with self._batch_lock:
                    if self._batch_queue and self._state == ListenerState.ACTIVE:
                        # Check if oldest event in batch has exceeded timeout
                        oldest_event = self._batch_queue[0]
                        if time.time() - oldest_event.timestamp > self._config.timeout_seconds:
                            await self._process_batch()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in batch timeout processor: {e}")
                await asyncio.sleep(1.0)

class SyncEventListener(BaseEventListener, ISyncEventListener):
    """Synchronous event listener for real-time processing"""
    
    def __init__(self, sync_handler: Callable[['BaseEvent'], bool],
                 **kwargs):
        super().__init__(**kwargs)
        self._sync_handler = sync_handler
        self._thread_pool = ThreadPoolExecutor(max_workers=kwargs.get('max_workers', 4))
    
    def handle_event_sync(self, event: 'BaseEvent') -> bool:
        """Handle event synchronously"""
        if not self.can_handle(event):
            return False
        
        start_time = time.perf_counter()
        
        try:
            success = self._sync_handler(event)
            
            # Update metrics (sync version)
            processing_time = (time.perf_counter() - start_time) * 1000
            self._update_metrics_sync(success, processing_time)
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error in sync handler: {e}")
            self._update_metrics_sync(False, (time.perf_counter() - start_time) * 1000)
            return False
    
    async def _process_event_internal(self, event: 'BaseEvent') -> bool:
        """Process event in thread pool for async compatibility"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._thread_pool, self.handle_event_sync, event)
    
    def _update_metrics_sync(self, success: bool, processing_time_ms: float) -> None:
        """Synchronous version of metrics update"""
        self._metrics.total_events_handled += 1
        
        if success:
            self._metrics.successful_events += 1
        else:
            self._metrics.failed_events += 1
        
        self._processing_times.append(processing_time_ms)
        if len(self._processing_times) > 100:
            self._processing_times.pop(0)
        
        self._metrics.avg_processing_time_ms = sum(self._processing_times) / len(self._processing_times)
        self._metrics.max_processing_time_ms = max(
            self._metrics.max_processing_time_ms, processing_time_ms
        )
    
    async def stop(self) -> None:
        """Stop sync listener and shutdown thread pool"""
        await super().stop()
        self._thread_pool.shutdown(wait=True)

class ListenerRegistry:
    """Registry for managing event listeners with priority ordering"""
    
    def __init__(self):
        self._listeners: Dict[Type, List[IEventListener]] = {}
        self._all_listeners: Dict[str, IEventListener] = {}
        self._listener_lock = asyncio.Lock()
        self.logger = logging.getLogger(__name__)
    
    async def register_listener(self, listener: IEventListener) -> str:
        """Register a listener for its supported event types"""
        async with self._listener_lock:
            listener_id = listener.listener_id
            
            # Add to global registry
            self._all_listeners[listener_id] = listener
            
            # Add to event type registries
            for event_type in listener.event_types:
                if event_type not in self._listeners:
                    self._listeners[event_type] = []
                
                self._listeners[event_type].append(listener)
                
                # Sort by priority
                self._listeners[event_type].sort(key=lambda l: l.priority.value)
            
            self.logger.info(f"Registered listener {listener_id} for {len(listener.event_types)} event types")
            return listener_id
    
    async def unregister_listener(self, listener_id: str) -> bool:
        """Unregister a listener"""
        async with self._listener_lock:
            if listener_id not in self._all_listeners:
                return False
            
            listener = self._all_listeners[listener_id]
            
            # Remove from event type registries
            for event_type in listener.event_types:
                if event_type in self._listeners:
                    self._listeners[event_type] = [
                        l for l in self._listeners[event_type] 
                        if l.listener_id != listener_id
                    ]
                    
                    # Clean up empty lists
                    if not self._listeners[event_type]:
                        del self._listeners[event_type]
            
            # Remove from global registry
            del self._all_listeners[listener_id]
            
            # Stop the listener
            await listener.stop()
            
            self.logger.info(f"Unregistered listener {listener_id}")
            return True
    
    def get_listeners_for_event(self, event: 'BaseEvent') -> List[IEventListener]:
        """Get all listeners that can handle the given event"""
        event_type = type(event)
        listeners = self._listeners.get(event_type, [])
        
        # Filter by can_handle
        return [listener for listener in listeners if listener.can_handle(event)]
    
    def get_listener(self, listener_id: str) -> Optional[IEventListener]:
        """Get a specific listener by ID"""
        return self._all_listeners.get(listener_id)
    
    def get_all_listeners(self) -> Dict[str, IEventListener]:
        """Get all registered listeners"""
        return self._all_listeners.copy()
    
    async def start_all_listeners(self) -> None:
        """Start all registered listeners"""
        for listener in self._all_listeners.values():
            try:
                await listener.start()
            except Exception as e:
                self.logger.error(f"Error starting listener {listener.listener_id}: {e}")
    
    async def stop_all_listeners(self) -> None:
        """Stop all registered listeners"""
        for listener in self._all_listeners.values():
            try:
                await listener.stop()
            except Exception as e:
                self.logger.error(f"Error stopping listener {listener.listener_id}: {e}")
    
    def get_registry_metrics(self) -> Dict[str, Any]:
        """Get metrics for all listeners"""
        metrics = {}
        
        for listener_id, listener in self._all_listeners.items():
            metrics[listener_id] = {
                'metrics': listener.get_metrics(),
                'state': listener.state.value,
                'priority': listener.priority.name,
                'event_types': [et.__name__ for et in listener.event_types]
            }
        
        return {
            'total_listeners': len(self._all_listeners),
            'listeners_by_state': self._get_listeners_by_state(),
            'listeners': metrics
        }
    
    def _get_listeners_by_state(self) -> Dict[str, int]:
        """Get count of listeners by state"""
        state_counts = {}
        
        for listener in self._all_listeners.values():
            state = listener.state.value
            state_counts[state] = state_counts.get(state, 0) + 1
        
        return state_counts
```

---

## 🎯 Priority-Based Execution

### Priority Management System

```python
class PriorityExecutionManager:
    """Manages priority-based execution of event listeners"""
    
    def __init__(self, max_concurrent_per_priority: Dict[EventPriority, int] = None):
        self.max_concurrent_per_priority = max_concurrent_per_priority or {
            EventPriority.CRITICAL: 10,
            EventPriority.HIGH: 8,
            EventPriority.NORMAL: 5,
            EventPriority.LOW: 2
        }
        
        # Semaphores for each priority level
        self._priority_semaphores = {
            priority: asyncio.Semaphore(max_concurrent)
            for priority, max_concurrent in self.max_concurrent_per_priority.items()
        }
        
        # Execution queues for each priority
        self._priority_queues = {
            priority: asyncio.Queue()
            for priority in EventPriority
        }
        
        # Execution statistics
        self._execution_stats = {
            priority: {
                'total_executed': 0,
                'currently_executing': 0,
                'avg_execution_time': 0.0,
                'queue_size': 0
            }
            for priority in EventPriority
        }
        
        self._executor_tasks: List[asyncio.Task] = []
        self._is_running = False
        self.logger = logging.getLogger(__name__)
    
    async def start(self) -> None:
        """Start priority execution managers"""
        if self._is_running:
            return
        
        self._is_running = True
        
        # Start executor for each priority level
        for priority in EventPriority:
            task = asyncio.create_task(self._