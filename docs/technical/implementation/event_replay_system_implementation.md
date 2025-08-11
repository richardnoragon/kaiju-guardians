# 🔄 Event Replay System Implementation
## Kaiju Guardians: Earth's Protectors - System Recovery and Event Sourcing

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Complete Implementation Specification  
> **Priority**: Critical - Event System Component

---

## 📋 Table of Contents

- [🔄 Event Replay System Implementation](#-event-replay-system-implementation)
  - [Kaiju Guardians: Earth's Protectors - System Recovery and Event Sourcing](#kaiju-guardians-earths-protectors---system-recovery-and-event-sourcing)
  - [📋 Table of Contents](#-table-of-contents)
  - [🏗️ Replay System Architecture](#️-replay-system-architecture)
    - [Core Replay Components](#core-replay-components)
  - [🔄 Recovery Mechanisms](#-recovery-mechanisms)
    - [Disaster Recovery Implementation](#disaster-recovery-implementation)

---

## 🏗️ Replay System Architecture

### Core Replay Components

```python
"""
Event Replay System - Comprehensive event sourcing and system recovery
Provides event replay, state reconstruction, and disaster recovery capabilities
"""

import asyncio
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Callable, Any, Union, Type, AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
import json
import pickle
import gzip
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor
import uuid
from collections import defaultdict, deque

class ReplayMode(Enum):
    FULL_REPLAY = "full_replay"
    INCREMENTAL = "incremental"
    SELECTIVE = "selective"
    FAST_FORWARD = "fast_forward"

class ReplayState(Enum):
    IDLE = "idle"
    PREPARING = "preparing"
    REPLAYING = "replaying"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class SnapshotStrategy(Enum):
    TIME_BASED = "time_based"
    EVENT_COUNT = "event_count"
    SIZE_BASED = "size_based"
    MANUAL = "manual"

@dataclass
class ReplayConfiguration:
    """Configuration for event replay operations"""
    batch_size: int = 1000
    max_concurrent_replays: int = 5
    replay_timeout_seconds: float = 3600.0  # 1 hour
    enable_snapshots: bool = True
    snapshot_strategy: SnapshotStrategy = SnapshotStrategy.EVENT_COUNT
    snapshot_interval: int = 10000  # events
    snapshot_retention: int = 10
    enable_compression: bool = True
    verify_replay: bool = True
    replay_speed_multiplier: float = 1.0
    skip_failed_events: bool = False
    max_retry_attempts: int = 3

@dataclass
class ReplayMetrics:
    """Metrics for replay operations"""
    total_events: int = 0
    replayed_events: int = 0
    skipped_events: int = 0
    failed_events: int = 0
    replay_start_time: float = 0.0
    replay_end_time: float = 0.0
    replay_duration_seconds: float = 0.0
    events_per_second: float = 0.0
    snapshots_used: int = 0
    errors: List[str] = field(default_factory=list)

@dataclass
class ReplayRequest:
    """Request for event replay operation"""
    replay_id: str = field(default_factory=lambda: f"replay_{uuid.uuid4().hex[:8]}")
    mode: ReplayMode = ReplayMode.FULL_REPLAY
    from_timestamp: Optional[float] = None
    to_timestamp: Optional[float] = None
    from_event_id: Optional[str] = None
    to_event_id: Optional[str] = None
    event_types: Optional[List[str]] = None
    source_filters: Optional[List[str]] = None
    target_filters: Optional[List[str]] = None
    correlation_ids: Optional[List[str]] = None
    use_snapshots: bool = True
    target_state_time: Optional[float] = None
    custom_filters: Optional[List[Callable[['BaseEvent'], bool]]] = None
    replay_listeners: Optional[List[str]] = None  # Specific listeners to replay to

@dataclass
class SystemSnapshot:
    """System state snapshot for fast recovery"""
    snapshot_id: str = field(default_factory=lambda: f"snapshot_{uuid.uuid4().hex[:8]}")
    timestamp: float = field(default_factory=time.time)
    event_count: int = 0
    last_event_id: str = ""
    state_data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    compression_enabled: bool = True
    checksum: Optional[str] = None

class IReplayTarget(ABC):
    """Interface for replay targets (listeners, systems, etc.)"""
    
    @abstractmethod
    async def prepare_for_replay(self, replay_request: ReplayRequest) -> bool:
        """Prepare target for replay operation"""
        pass
    
    @abstractmethod
    async def replay_event(self, event: 'BaseEvent', replay_context: Dict[str, Any]) -> bool:
        """Replay a single event"""
        pass
    
    @abstractmethod
    async def complete_replay(self, replay_metrics: ReplayMetrics) -> bool:
        """Complete replay operation"""
        pass
    
    @abstractmethod
    async def handle_replay_error(self, event: 'BaseEvent', error: Exception) -> bool:
        """Handle replay error"""
        pass

class ISnapshotProvider(ABC):
    """Interface for system state snapshot providers"""
    
    @abstractmethod
    async def create_snapshot(self) -> SystemSnapshot:
        """Create a system state snapshot"""
        pass
    
    @abstractmethod
    async def restore_from_snapshot(self, snapshot: SystemSnapshot) -> bool:
        """Restore system state from snapshot"""
        pass
    
    @abstractmethod
    async def validate_snapshot(self, snapshot: SystemSnapshot) -> bool:
        """Validate snapshot integrity"""
        pass

class EventReplayManager:
    """
    Comprehensive event replay manager providing:
    - Event sourcing and state reconstruction
    - Multiple replay strategies and modes
    - Snapshot-based fast recovery
    - Performance optimization
    - Error handling and recovery
    """
    
    def __init__(self, event_store: 'IEventStore', 
                 config: ReplayConfiguration = None):
        self.event_store = event_store
        self.config = config or ReplayConfiguration()
        
        # Replay state management
        self._active_replays: Dict[str, 'ReplaySession'] = {}
        self._replay_lock = asyncio.Lock()
        self._replay_semaphore = asyncio.Semaphore(self.config.max_concurrent_replays)
        
        # Snapshot management
        self._snapshots: Dict[str, SystemSnapshot] = {}
        self._snapshot_providers: List[ISnapshotProvider] = []
        self._snapshot_lock = asyncio.Lock()
        
        # Replay targets
        self._replay_targets: Dict[str, IReplayTarget] = {}
        
        # Performance tracking
        self._replay_metrics: Dict[str, ReplayMetrics] = {}
        
        # Background tasks
        self._snapshot_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        self.logger = logging.getLogger(__name__)
    
    async def start(self) -> None:
        """Start the replay manager"""
        # Start background tasks
        if self.config.enable_snapshots:
            self._snapshot_task = asyncio.create_task(self._snapshot_scheduler())
        
        self._cleanup_task = asyncio.create_task(self._cleanup_scheduler())
        
        self.logger.info("EventReplayManager started")
    
    async def stop(self) -> None:
        """Stop the replay manager and cleanup"""
        # Cancel background tasks
        if self._snapshot_task:
            self._snapshot_task.cancel()
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        # Cancel active replays
        for replay_session in self._active_replays.values():
            await replay_session.cancel()
        
        self.logger.info("EventReplayManager stopped")
    
    # Replay Operations
    
    async def start_replay(self, request: ReplayRequest) -> str:
        """Start an event replay operation"""
        async with self._replay_semaphore:
            async with self._replay_lock:
                if request.replay_id in self._active_replays:
                    raise ValueError(f"Replay {request.replay_id} already active")
                
                # Create replay session
                session = ReplaySession(
                    request=request,
                    event_store=self.event_store,
                    config=self.config,
                    replay_targets=self._replay_targets,
                    snapshots=self._snapshots
                )
                
                self._active_replays[request.replay_id] = session
                
                # Start replay in background
                asyncio.create_task(self._execute_replay(session))
                
                self.logger.info(f"Started replay {request.replay_id}")
                return request.replay_id
    
    async def pause_replay(self, replay_id: str) -> bool:
        """Pause an active replay"""
        session = self._active_replays.get(replay_id)
        if session:
            await session.pause()
            return True
        return False
    
    async def resume_replay(self, replay_id: str) -> bool:
        """Resume a paused replay"""
        session = self._active_replays.get(replay_id)
        if session:
            await session.resume()
            return True
        return False
    
    async def cancel_replay(self, replay_id: str) -> bool:
        """Cancel an active replay"""
        session = self._active_replays.get(replay_id)
        if session:
            await session.cancel()
            async with self._replay_lock:
                del self._active_replays[replay_id]
            return True
        return False
    
    async def get_replay_status(self, replay_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a replay operation"""
        session = self._active_replays.get(replay_id)
        if session:
            return await session.get_status()
        
        # Check completed replays
        if replay_id in self._replay_metrics:
            return {
                'replay_id': replay_id,
                'state': ReplayState.COMPLETED.value,
                'metrics': self._replay_metrics[replay_id]
            }
        
        return None
    
    async def get_all_replay_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all replays"""
        status = {}
        
        for replay_id, session in self._active_replays.items():
            status[replay_id] = await session.get_status()
        
        return status
    
    # Snapshot Management
    
    def register_snapshot_provider(self, provider: ISnapshotProvider) -> None:
        """Register a snapshot provider"""
        self._snapshot_providers.append(provider)
        self.logger.info(f"Registered snapshot provider: {provider.__class__.__name__}")
    
    async def create_snapshot(self, snapshot_id: str = None) -> str:
        """Create a system snapshot"""
        async with self._snapshot_lock:
            snapshot = SystemSnapshot(
                snapshot_id=snapshot_id or f"snapshot_{int(time.time())}"
            )
            
            # Collect state from all providers
            for provider in self._snapshot_providers:
                try:
                    provider_snapshot = await provider.create_snapshot()
                    snapshot.state_data[provider.__class__.__name__] = provider_snapshot.state_data
                    snapshot.event_count = max(snapshot.event_count, provider_snapshot.event_count)
                    
                    if provider_snapshot.last_event_id:
                        snapshot.last_event_id = provider_snapshot.last_event_id
                        
                except Exception as e:
                    self.logger.error(f"Error creating snapshot from {provider.__class__.__name__}: {e}")
            
            # Store snapshot
            self._snapshots[snapshot.snapshot_id] = snapshot
            
            # Cleanup old snapshots
            await self._cleanup_old_snapshots()
            
            self.logger.info(f"Created snapshot {snapshot.snapshot_id}")
            return snapshot.snapshot_id
    
    async def restore_from_snapshot(self, snapshot_id: str) -> bool:
        """Restore system state from snapshot"""
        async with self._snapshot_lock:
            snapshot = self._snapshots.get(snapshot_id)
            if not snapshot:
                self.logger.error(f"Snapshot {snapshot_id} not found")
                return False
            
            # Validate snapshot
            if not await self._validate_snapshot(snapshot):
                self.logger.error(f"Snapshot {snapshot_id} validation failed")
                return False
            
            # Restore state to all providers
            success = True
            for provider in self._snapshot_providers:
                try:
                    provider_data = snapshot.state_data.get(provider.__class__.__name__, {})
                    provider_snapshot = SystemSnapshot(
                        snapshot_id=snapshot.snapshot_id,
                        timestamp=snapshot.timestamp,
                        state_data=provider_data
                    )
                    
                    if not await provider.restore_from_snapshot(provider_snapshot):
                        success = False
                        self.logger.error(f"Failed to restore {provider.__class__.__name__}")
                        
                except Exception as e:
                    self.logger.error(f"Error restoring {provider.__class__.__name__}: {e}")
                    success = False
            
            if success:
                self.logger.info(f"Successfully restored from snapshot {snapshot_id}")
            
            return success
    
    async def list_snapshots(self) -> List[Dict[str, Any]]:
        """List available snapshots"""
        snapshots = []
        
        for snapshot in self._snapshots.values():
            snapshots.append({
                'snapshot_id': snapshot.snapshot_id,
                'timestamp': snapshot.timestamp,
                'event_count': snapshot.event_count,
                'last_event_id': snapshot.last_event_id,
                'size_bytes': len(pickle.dumps(snapshot.state_data)),
                'providers': list(snapshot.state_data.keys())
            })
        
        return sorted(snapshots, key=lambda x: x['timestamp'], reverse=True)
    
    # Replay Target Management
    
    def register_replay_target(self, target_id: str, target: IReplayTarget) -> None:
        """Register a replay target"""
        self._replay_targets[target_id] = target
        self.logger.info(f"Registered replay target: {target_id}")
    
    def unregister_replay_target(self, target_id: str) -> bool:
        """Unregister a replay target"""
        if target_id in self._replay_targets:
            del self._replay_targets[target_id]
            self.logger.info(f"Unregistered replay target: {target_id}")
            return True
        return False
    
    # Convenience Methods
    
    async def replay_to_timestamp(self, target_timestamp: float,
                                 target_ids: List[str] = None) -> str:
        """Replay events to a specific timestamp"""
        request = ReplayRequest(
            mode=ReplayMode.INCREMENTAL,
            to_timestamp=target_timestamp,
            replay_listeners=target_ids
        )
        
        return await self.start_replay(request)
    
    async def replay_from_snapshot(self, snapshot_id: str,
                                  target_timestamp: float = None) -> str:
        """Replay from snapshot to current time or target timestamp"""
        # First restore from snapshot
        if not await self.restore_from_snapshot(snapshot_id):
            raise RuntimeError(f"Failed to restore from snapshot {snapshot_id}")
        
        # Get snapshot info
        snapshot = self._snapshots[snapshot_id]
        
        # Replay events from snapshot timestamp
        request = ReplayRequest(
            mode=ReplayMode.INCREMENTAL,
            from_timestamp=snapshot.timestamp,
            to_timestamp=target_timestamp
        )
        
        return await self.start_replay(request)
    
    async def replay_event_range(self, from_event_id: str, to_event_id: str) -> str:
        """Replay a specific range of events"""
        request = ReplayRequest(
            mode=ReplayMode.SELECTIVE,
            from_event_id=from_event_id,
            to_event_id=to_event_id
        )
        
        return await self.start_replay(request)
    
    # Private Implementation
    
    async def _execute_replay(self, session: 'ReplaySession') -> None:
        """Execute a replay session"""
        try:
            await session.execute()
            
            # Store metrics
            metrics = await session.get_metrics()
            self._replay_metrics[session.request.replay_id] = metrics
            
        except Exception as e:
            self.logger.error(f"Error executing replay {session.request.replay_id}: {e}")
            await session.fail(str(e))
        
        finally:
            # Remove from active replays
            async with self._replay_lock:
                self._active_replays.pop(session.request.replay_id, None)
    
    async def _snapshot_scheduler(self) -> None:
        """Background task for creating snapshots"""
        while True:
            try:
                if self.config.snapshot_strategy == SnapshotStrategy.TIME_BASED:
                    await asyncio.sleep(self.config.snapshot_interval)
                    await self.create_snapshot()
                
                elif self.config.snapshot_strategy == SnapshotStrategy.EVENT_COUNT:
                    # Check event count periodically
                    await asyncio.sleep(60)  # Check every minute
                    
                    # Get latest event count from store
                    latest_snapshot = max(self._snapshots.values(), 
                                        key=lambda s: s.timestamp, default=None)
                    
                    if latest_snapshot:
                        current_count = await self._get_current_event_count()
                        if current_count - latest_snapshot.event_count >= self.config.snapshot_interval:
                            await self.create_snapshot()
                    else:
                        await self.create_snapshot()  # Create first snapshot
                
                else:
                    await asyncio.sleep(300)  # Check every 5 minutes for other strategies
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in snapshot scheduler: {e}")
                await asyncio.sleep(60)
    
    async def _cleanup_scheduler(self) -> None:
        """Background task for cleanup operations"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Cleanup old snapshots
                await self._cleanup_old_snapshots()
                
                # Cleanup old replay metrics
                await self._cleanup_old_metrics()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in cleanup scheduler: {e}")
                await asyncio.sleep(3600)
    
    async def _cleanup_old_snapshots(self) -> None:
        """Remove old snapshots beyond retention limit"""
        if len(self._snapshots) <= self.config.snapshot_retention:
            return
        
        # Sort by timestamp and keep only recent ones
        sorted_snapshots = sorted(
            self._snapshots.items(),
            key=lambda x: x[1].timestamp,
            reverse=True
        )
        
        # Remove old snapshots
        for snapshot_id, _ in sorted_snapshots[self.config.snapshot_retention:]:
            del self._snapshots[snapshot_id]
            self.logger.info(f"Removed old snapshot {snapshot_id}")
    
    async def _cleanup_old_metrics(self) -> None:
        """Remove old replay metrics"""
        cutoff_time = time.time() - (7 * 24 * 3600)  # Keep 7 days
        
        old_metrics = [
            replay_id for replay_id, metrics in self._replay_metrics.items()
            if metrics.replay_end_time < cutoff_time
        ]
        
        for replay_id in old_metrics:
            del self._replay_metrics[replay_id]
            self.logger.info(f"Removed old replay metrics for {replay_id}")
    
    async def _validate_snapshot(self, snapshot: SystemSnapshot) -> bool:
        """Validate snapshot integrity"""
        try:
            # Basic validation
            if not snapshot.snapshot_id or not snapshot.state_data:
                return False
            
            # Validate with providers
            for provider in self._snapshot_providers:
                if not await provider.validate_snapshot(snapshot):
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating snapshot: {e}")
            return False
    
    async def _get_current_event_count(self) -> int:
        """Get current event count from store"""
        try:
            from ..persistence.event_store import EventQuery
            query = EventQuery()
            return await self.event_store.count_events(query)
        except Exception as e:
            self.logger.error(f"Error getting event count: {e}")
            return 0

class ReplaySession:
    """Individual replay session with state management"""
    
    def __init__(self, request: ReplayRequest, event_store: 'IEventStore',
                 config: ReplayConfiguration, replay_targets: Dict[str, IReplayTarget],
                 snapshots: Dict[str, SystemSnapshot]):
        self.request = request
        self.event_store = event_store
        self.config = config
        self.replay_targets = replay_targets
        self.snapshots = snapshots
        
        # Session state
        self.state = ReplayState.IDLE
        self.metrics = ReplayMetrics()
        self.current_event_index = 0
        self.total_events = 0
        
        # Control
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Start unpaused
        self._cancel_event = asyncio.Event()
        
        # Error tracking
        self.errors: List[str] = []
        
        self.logger = logging.getLogger(f"{__name__}.{request.replay_id}")
    
    async def execute(self) -> None:
        """Execute the replay session"""
        try:
            self.state = ReplayState.PREPARING
            self.metrics.replay_start_time = time.time()
            
            # Prepare targets
            await self._prepare_targets()
            
            # Get events to replay
            events = await self._get_events_to_replay()
            self.total_events = len(events)
            self.metrics.total_events = self.total_events
            
            self.state = ReplayState.REPLAYING
            
            # Process events in batches
            batch_size = self.config.batch_size
            for i in range(0, len(events), batch_size):
                # Check for pause/cancel
                await self._pause_event.wait()
                if self._cancel_event.is_set():
                    self.state = ReplayState.CANCELLED
                    return
                
                batch = events[i:i + batch_size]
                await self._process_event_batch(batch)
                
                self.current_event_index = i + len(batch)
                
                # Apply speed control
                if self.config.replay_speed_multiplier < 1.0:
                    delay = (1.0 - self.config.replay_speed_multiplier) * 0.1
                    await asyncio.sleep(delay)
            
            # Complete replay
            await self._complete_targets()
            
            self.state = ReplayState.COMPLETED
            self.metrics.replay_end_time = time.time()
            self.metrics.replay_duration_seconds = (
                self.metrics.replay_end_time - self.metrics.replay_start_time
            )
            
            if self.metrics.replay_duration_seconds > 0:
                self.metrics.events_per_second = (
                    self.metrics.replayed_events / self.metrics.replay_duration_seconds
                )
            
            self.logger.info(f"Replay completed: {self.metrics.replayed_events}/{self.total_events} events")
            
        except Exception as e:
            self.state = ReplayState.FAILED
            error_msg = f"Replay failed: {e}"
            self.errors.append(error_msg)
            self.logger.error(error_msg)
            raise
    
    async def pause(self) -> None:
        """Pause the replay"""
        if self.state == ReplayState.REPLAYING:
            self._pause_event.clear()
            self.state = ReplayState.PAUSED
            self.logger.info("Replay paused")
    
    async def resume(self) -> None:
        """Resume the replay"""
        if self.state == ReplayState.PAUSED:
            self._pause_event.set()
            self.state = ReplayState.REPLAYING
            self.logger.info("Replay resumed")
    
    async def cancel(self) -> None:
        """Cancel the replay"""
        self._cancel_event.set()
        self._pause_event.set()  # Unblock if paused
        self.state = ReplayState.CANCELLED
        self.logger.info("Replay cancelled")
    
    async def fail(self, error_message: str) -> None:
        """Mark replay as failed"""
        self.state = ReplayState.FAILED
        self.errors.append(error_message)
        self.metrics.replay_end_time = time.time()
    
    async def get_status(self) -> Dict[str, Any]:
        """Get current replay status"""
        progress = 0.0
        if self.total_events > 0:
            progress = self.current_event_index / self.total_events
        
        return {
            'replay_id': self.request.replay_id,
            'state': self.state.value,
            'progress': progress,
            'current_event_index': self.current_event_index,
            'total_events': self.total_events,
            'replayed_events': self.metrics.replayed_events,
            'failed_events': self.metrics.failed_events,
            'skipped_events': self.metrics.skipped_events,
            'errors': self.errors[-10:],  # Last 10 errors
            'start_time': self.metrics.replay_start_time,
            'duration': time.time() - self.metrics.replay_start_time if self.metrics.replay_start_time else 0
        }
    
    async def get_metrics(self) -> ReplayMetrics:
        """Get replay metrics"""
        return self.metrics
    
    # Private methods
    
    async def _prepare_targets(self) -> None:
        """Prepare all replay targets"""
        target_ids = self.request.replay_listeners or list(self.replay_targets.keys())
        
        for target_id in target_ids:
            target = self.replay_targets.get(target_id)
            if target:
                try:
                    await target.prepare_for_replay(self.request)
                except Exception as e:
                    self.logger.error(f"Error preparing target {target_id}: {e}")
    
    async def _get_events_to_replay(self) -> List['BaseEvent']:
        """Get events to replay based on request criteria"""
        from ..persistence.event_store import EventQuery
        
        # Build query from request
        query = EventQuery(
            from_timestamp=self.request.from_timestamp,
            to_timestamp=self.request.to_timestamp,
            event_types=self.request.event_types,
            source=self.request.source_filters[0] if self.request.source_filters else None
        )
        
        events = []
        async for event in self.event_store.query_events(query):
            # Apply custom filters
            if self.request.custom_filters:
                if all(filter_func(event) for filter_func in self.request.custom_filters):
                    events.append(event)
            else:
                events.append(event)
        
        return events
    
    async def _process_event_batch(self, events: List['BaseEvent']) -> None:
        """Process a batch of events"""
        target_ids = self.request.replay_listeners or list(self.replay_targets.keys())
        
        for event in events:
            success_count = 0
            
            for target_id in target_ids:
                target = self.replay_targets.get(target_id)
                if target:
                    try:
                        replay_context = {
                            'replay_id': self.request.replay_id,
                            'replay_mode': self.request.mode.value,
                            'event_index': self.current_event_index
                        }
                        
                        success = await target.replay_event(event, replay_context)
                        if success:
                            success_count += 1
                        else:
                            self.metrics.failed_events += 1
                            
                    except Exception as e:
                        self.logger.error(f"Error replaying event {event.id} to {target_id}: {e}")
                        self.metrics.failed_events += 1
                        
                        if not self.config.skip_failed_events:
                            await target.handle_replay_error(event, e)
            
            if success_count > 0:
                self.metrics.replayed_events += 1
            else:
                self.metrics.skipped_events += 1
    
    async def _complete_targets(self) -> None:
        """Complete replay for all targets"""
        target_ids = self.request.replay_listeners or list(self.replay_targets.keys())
        
        for target_id in target_ids:
            target = self.replay_targets.get(target_id)
            if target:
                try:
                    await target.complete_replay(self.metrics)
                except Exception as e:
                    self.logger.error(f"Error completing replay for target {target_id}: {e}")
```

---

## 🔄 Recovery Mechanisms

### Disaster Recovery Implementation

```python
class DisasterRecoveryManager:
    """Comprehensive disaster recovery using event replay"""
    
    def __init__(self, replay_manager: EventReplayManager,
                 event_store: 'IEventStore'):
        self.replay_manager = replay_manager
        self.event_store = event_store
        self.logger = logging.getLogger(__name__)
    
    async def create_recovery_point(self, name: str) -> str:
        """Create a named recovery point"""
        snapshot_id = await self.replay_manager.create_snapshot(f"recovery_{name}")
        
        # Store recovery metadata
        recovery_metadata = {
            'name': name,
            'snapshot_id': snapshot_id,
            'timestamp': time.time(),
            'event_count': await self.event_store.count_events(EventQuery())
        }
        
        self.logger.info(f"Created recovery point '{name}' with snapshot {snapshot_id}")
        return snapshot_id
    
    async def recover_to_point(self, recovery_point: str) -> bool:
        """Recover system to a specific recovery point"""
        try:
            # Find recovery point
            snapshots = await self.replay_manager.list_snapshots()
            recovery_snapshot = None
            
            for snapshot in snapshots:
                if recovery_point in snapshot['snapshot_id']:
                    recovery_snapshot = snapshot
                    break
            
            if not recovery_snapshot: