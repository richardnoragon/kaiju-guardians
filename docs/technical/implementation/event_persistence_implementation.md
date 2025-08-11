# 🗄️ Event Persistence Layer Implementation
## Kaiju Guardians: Earth's Protectors - Event Storage and Replay System

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Complete Implementation Specification  
> **Priority**: Critical - Event System Component

---

## 📋 Table of Contents

- [🗄️ Event Persistence Layer Implementation](#️-event-persistence-layer-implementation)
  - [Kaiju Guardians: Earth's Protectors - Event Storage and Replay System](#kaiju-guardians-earths-protectors---event-storage-and-replay-system)
  - [📋 Table of Contents](#-table-of-contents)
  - [🏗️ Persistence Architecture](#️-persistence-architecture)
    - [Storage Backend Strategy](#storage-backend-strategy)

---

## 🏗️ Persistence Architecture

### Storage Backend Strategy

```python
"""
Event Persistence Layer - Configurable storage backends with replay capabilities
Supports in-memory, database, and file system storage with consistent interface
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, AsyncIterator
from dataclasses import dataclass
import json
import sqlite3
import aiosqlite
import asyncio
import os
import time
from pathlib import Path
import pickle
import gzip
from collections import defaultdict, deque
import threading

@dataclass
class EventQuery:
    """Query parameters for event retrieval"""
    from_timestamp: Optional[float] = None
    to_timestamp: Optional[float] = None
    event_types: Optional[List[str]] = None
    source: Optional[str] = None
    target: Optional[str] = None
    correlation_id: Optional[str] = None
    limit: Optional[int] = None
    offset: Optional[int] = None

@dataclass
class StorageMetrics:
    """Storage performance and usage metrics"""
    total_events: int = 0
    storage_size_bytes: int = 0
    avg_write_time_ms: float = 0.0
    avg_read_time_ms: float = 0.0
    cache_hit_rate: float = 0.0
    last_updated: float = 0.0

class IEventStore(ABC):
    """Interface for event storage backends"""
    
    @abstractmethod
    async def start(self) -> None:
        """Initialize the storage backend"""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Cleanup and close storage backend"""
        pass
    
    @abstractmethod
    async def store_event(self, event: 'BaseEvent') -> bool:
        """Store a single event"""
        pass
    
    @abstractmethod
    async def store_events(self, events: List['BaseEvent']) -> int:
        """Store multiple events, return number stored"""
        pass
    
    @abstractmethod
    async def get_event(self, event_id: str) -> Optional['BaseEvent']:
        """Retrieve a specific event by ID"""
        pass
    
    @abstractmethod
    async def query_events(self, query: EventQuery) -> AsyncIterator['BaseEvent']:
        """Query events based on criteria"""
        pass
    
    @abstractmethod
    async def count_events(self, query: EventQuery) -> int:
        """Count events matching query criteria"""
        pass
    
    @abstractmethod
    async def delete_events(self, query: EventQuery) -> int:
        """Delete events matching criteria, return count deleted"""
        pass
    
    @abstractmethod
    def get_metrics(self) -> StorageMetrics:
        """Get storage performance metrics"""
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check storage backend health"""
        pass

class MemoryEventStore(IEventStore):
    """High-performance in-memory event storage with optional persistence"""
    
    def __init__(self, max_events: int = 100000, enable_persistence: bool = False,
                 persistence_file: str = "events_backup.pkl.gz"):
        self.max_events = max_events
        self.enable_persistence = enable_persistence
        self.persistence_file = persistence_file
        
        # Storage structures
        self._events: Dict[str, 'BaseEvent'] = {}
        self._events_by_timestamp: List[tuple] = []  # (timestamp, event_id)
        self._events_by_type: Dict[str, List[str]] = defaultdict(list)
        self._events_by_source: Dict[str, List[str]] = defaultdict(list)
        self._events_by_correlation: Dict[str, List[str]] = defaultdict(list)
        
        # Performance tracking
        self._metrics = StorageMetrics()
        self._lock = asyncio.Lock()
        
        # Cache for frequent queries
        self._query_cache: Dict[str, List['BaseEvent']] = {}
        self._cache_max_size = 100
        self._cache_ttl = 300  # 5 minutes
        
        self.logger = logging.getLogger(__name__)
    
    async def start(self) -> None:
        """Initialize memory store and load from persistence if enabled"""
        if self.enable_persistence and os.path.exists(self.persistence_file):
            await self._load_from_persistence()
        
        self.logger.info(f"MemoryEventStore started with {len(self._events)} events")
    
    async def stop(self) -> None:
        """Save to persistence if enabled and cleanup"""
        if self.enable_persistence:
            await self._save_to_persistence()
        
        # Clear all data structures
        async with self._lock:
            self._events.clear()
            self._events_by_timestamp.clear()
            self._events_by_type.clear()
            self._events_by_source.clear()
            self._events_by_correlation.clear()
            self._query_cache.clear()
        
        self.logger.info("MemoryEventStore stopped")
    
    async def store_event(self, event: 'BaseEvent') -> bool:
        """Store a single event in memory"""
        start_time = time.perf_counter()
        
        try:
            async with self._lock:
                # Check capacity
                if len(self._events) >= self.max_events:
                    await self._evict_oldest_events(self.max_events // 10)
                
                # Store event
                self._events[event.id] = event
                
                # Update indexes
                self._events_by_timestamp.append((event.timestamp, event.id))
                self._events_by_timestamp.sort(key=lambda x: x[0])
                
                self._events_by_type[event.event_type].append(event.id)
                
                if event.source:
                    self._events_by_source[event.source].append(event.id)
                
                if event.correlation_id:
                    self._events_by_correlation[event.correlation_id].append(event.id)
                
                # Update metrics
                self._metrics.total_events += 1
                
                # Clear relevant cache entries
                self._invalidate_cache()
            
            # Update performance metrics
            write_time = (time.perf_counter() - start_time) * 1000
            self._update_write_metrics(write_time)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing event {event.id}: {e}")
            return False
    
    async def store_events(self, events: List['BaseEvent']) -> int:
        """Store multiple events efficiently"""
        start_time = time.perf_counter()
        stored_count = 0
        
        try:
            async with self._lock:
                # Check capacity
                if len(self._events) + len(events) > self.max_events:
                    evict_count = max(len(events), self.max_events // 10)
                    await self._evict_oldest_events(evict_count)
                
                # Store all events
                for event in events:
                    try:
                        self._events[event.id] = event
                        
                        # Update indexes
                        self._events_by_timestamp.append((event.timestamp, event.id))
                        self._events_by_type[event.event_type].append(event.id)
                        
                        if event.source:
                            self._events_by_source[event.source].append(event.id)
                        
                        if event.correlation_id:
                            self._events_by_correlation[event.correlation_id].append(event.id)
                        
                        stored_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error storing event {event.id}: {e}")
                
                # Sort timestamp index
                self._events_by_timestamp.sort(key=lambda x: x[0])
                
                # Update metrics
                self._metrics.total_events += stored_count
                
                # Clear cache
                self._invalidate_cache()
            
            # Update performance metrics
            write_time = (time.perf_counter() - start_time) * 1000
            self._update_write_metrics(write_time)
            
            return stored_count
            
        except Exception as e:
            self.logger.error(f"Error storing events batch: {e}")
            return stored_count
    
    async def get_event(self, event_id: str) -> Optional['BaseEvent']:
        """Retrieve event by ID"""
        start_time = time.perf_counter()
        
        try:
            async with self._lock:
                event = self._events.get(event_id)
            
            # Update performance metrics
            read_time = (time.perf_counter() - start_time) * 1000
            self._update_read_metrics(read_time)
            
            return event
            
        except Exception as e:
            self.logger.error(f"Error retrieving event {event_id}: {e}")
            return None
    
    async def query_events(self, query: EventQuery) -> AsyncIterator['BaseEvent']:
        """Query events with filtering and pagination"""
        start_time = time.perf_counter()
        
        try:
            # Check cache first
            cache_key = self._get_cache_key(query)
            cached_result = self._query_cache.get(cache_key)
            
            if cached_result:
                self._metrics.cache_hit_rate = (
                    self._metrics.cache_hit_rate * 0.9 + 0.1
                )
                for event in cached_result:
                    yield event
                return
            
            # Execute query
            matching_events = []
            
            async with self._lock:
                candidate_ids = self._get_candidate_event_ids(query)
                
                for event_id in candidate_ids:
                    event = self._events.get(event_id)
                    if event and self._matches_query(event, query):
                        matching_events.append(event)
                        
                        # Apply limit
                        if query.limit and len(matching_events) >= query.limit:
                            break
            
            # Sort by timestamp
            matching_events.sort(key=lambda e: e.timestamp)
            
            # Apply offset
            if query.offset:
                matching_events = matching_events[query.offset:]
            
            # Cache result
            self._cache_query_result(cache_key, matching_events)
            
            # Update performance metrics
            read_time = (time.perf_counter() - start_time) * 1000
            self._update_read_metrics(read_time)
            
            # Yield results
            for event in matching_events:
                yield event
                
        except Exception as e:
            self.logger.error(f"Error querying events: {e}")
    
    async def count_events(self, query: EventQuery) -> int:
        """Count events matching query"""
        count = 0
        async for _ in self.query_events(query):
            count += 1
        return count
    
    async def delete_events(self, query: EventQuery) -> int:
        """Delete events matching criteria"""
        deleted_count = 0
        
        try:
            async with self._lock:
                events_to_delete = []
                async for event in self.query_events(query):
                    events_to_delete.append(event.id)
                
                for event_id in events_to_delete:
                    event = self._events.get(event_id)
                    if event:
                        # Remove from main storage
                        del self._events[event_id]
                        
                        # Remove from indexes
                        self._events_by_timestamp = [
                            (ts, eid) for ts, eid in self._events_by_timestamp
                            if eid != event_id
                        ]
                        
                        self._events_by_type[event.event_type] = [
                            eid for eid in self._events_by_type[event.event_type]
                            if eid != event_id
                        ]
                        
                        if event.source:
                            self._events_by_source[event.source] = [
                                eid for eid in self._events_by_source[event.source]
                                if eid != event_id
                            ]
                        
                        if event.correlation_id:
                            self._events_by_correlation[event.correlation_id] = [
                                eid for eid in self._events_by_correlation[event.correlation_id]
                                if eid != event_id
                            ]
                        
                        deleted_count += 1
                
                # Update metrics
                self._metrics.total_events -= deleted_count
                
                # Clear cache
                self._invalidate_cache()
            
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error deleting events: {e}")
            return deleted_count
    
    def get_metrics(self) -> StorageMetrics:
        """Get current storage metrics"""
        self._metrics.storage_size_bytes = len(pickle.dumps(self._events))
        self._metrics.last_updated = time.time()
        return self._metrics
    
    async def health_check(self) -> Dict[str, Any]:
        """Check memory store health"""
        return {
            'status': 'healthy',
            'total_events': len(self._events),
            'memory_usage_mb': len(pickle.dumps(self._events)) / 1024 / 1024,
            'cache_entries': len(self._query_cache),
            'indexes_healthy': all([
                len(self._events_by_timestamp) == len(self._events),
                sum(len(ids) for ids in self._events_by_type.values()) >= len(self._events)
            ])
        }
    
    # Private helper methods
    
    async def _evict_oldest_events(self, count: int) -> None:
        """Remove oldest events to free space"""
        if count <= 0 or not self._events_by_timestamp:
            return
        
        # Get oldest events
        oldest_events = self._events_by_timestamp[:count]
        
        for timestamp, event_id in oldest_events:
            event = self._events.get(event_id)
            if event:
                # Remove from all indexes
                del self._events[event_id]
                
                self._events_by_type[event.event_type] = [
                    eid for eid in self._events_by_type[event.event_type]
                    if eid != event_id
                ]
                
                if event.source:
                    self._events_by_source[event.source] = [
                        eid for eid in self._events_by_source[event.source]
                        if eid != event_id
                    ]
                
                if event.correlation_id:
                    self._events_by_correlation[event.correlation_id] = [
                        eid for eid in self._events_by_correlation[event.correlation_id]
                        if eid != event_id
                    ]
        
        # Remove from timestamp index
        self._events_by_timestamp = self._events_by_timestamp[count:]
        
        self.logger.info(f"Evicted {count} oldest events")
    
    def _get_candidate_event_ids(self, query: EventQuery) -> List[str]:
        """Get candidate event IDs based on query indexes"""
        candidates = set()
        
        # Use most selective index first
        if query.event_types:
            for event_type in query.event_types:
                candidates.update(self._events_by_type.get(event_type, []))
        elif query.source:
            candidates.update(self._events_by_source.get(query.source, []))
        elif query.correlation_id:
            candidates.update(self._events_by_correlation.get(query.correlation_id, []))
        else:
            # Use timestamp index for range queries
            if query.from_timestamp or query.to_timestamp:
                for timestamp, event_id in self._events_by_timestamp:
                    if query.from_timestamp and timestamp < query.from_timestamp:
                        continue
                    if query.to_timestamp and timestamp > query.to_timestamp:
                        break
                    candidates.add(event_id)
            else:
                # No specific criteria, return all
                candidates.update(self._events.keys())
        
        return list(candidates)
    
    def _matches_query(self, event: 'BaseEvent', query: EventQuery) -> bool:
        """Check if event matches query criteria"""
        if query.from_timestamp and event.timestamp < query.from_timestamp:
            return False
        
        if query.to_timestamp and event.timestamp > query.to_timestamp:
            return False
        
        if query.event_types and event.event_type not in query.event_types:
            return False
        
        if query.source and event.source != query.source:
            return False
        
        if query.target and event.target != query.target:
            return False
        
        if query.correlation_id and event.correlation_id != query.correlation_id:
            return False
        
        return True
    
    def _get_cache_key(self, query: EventQuery) -> str:
        """Generate cache key for query"""
        key_parts = [
            f"from:{query.from_timestamp}",
            f"to:{query.to_timestamp}",
            f"types:{','.join(query.event_types or [])}",
            f"source:{query.source}",
            f"target:{query.target}",
            f"corr:{query.correlation_id}",
            f"limit:{query.limit}",
            f"offset:{query.offset}"
        ]
        return "|".join(key_parts)
    
    def _cache_query_result(self, cache_key: str, events: List['BaseEvent']) -> None:
        """Cache query result with TTL"""
        if len(self._query_cache) >= self._cache_max_size:
            # Remove oldest cache entry
            oldest_key = next(iter(self._query_cache))
            del self._query_cache[oldest_key]
        
        self._query_cache[cache_key] = events.copy()
    
    def _invalidate_cache(self) -> None:
        """Clear query cache when data changes"""
        self._query_cache.clear()
    
    def _update_write_metrics(self, write_time_ms: float) -> None:
        """Update write performance metrics"""
        self._metrics.avg_write_time_ms = (
            self._metrics.avg_write_time_ms * 0.9 + write_time_ms * 0.1
        )
    
    def _update_read_metrics(self, read_time_ms: float) -> None:
        """Update read performance metrics"""
        self._metrics.avg_read_time_ms = (
            self._metrics.avg_read_time_ms * 0.9 + read_time_ms * 0.1
        )
    
    async def _save_to_persistence(self) -> None:
        """Save events to persistent storage"""
        try:
            data = {
                'events': self._events,
                'metadata': {
                    'total_events': self._metrics.total_events,
                    'saved_at': time.time()
                }
            }
            
            with gzip.open(self.persistence_file, 'wb') as f:
                pickle.dump(data, f)
            
            self.logger.info(f"Saved {len(self._events)} events to {self.persistence_file}")
            
        except Exception as e:
            self.logger.error(f"Error saving to persistence: {e}")
    
    async def _load_from_persistence(self) -> None:
        """Load events from persistent storage"""
        try:
            with gzip.open(self.persistence_file, 'rb') as f:
                data = pickle.load(f)
            
            self._events = data['events']
            
            # Rebuild indexes
            self._events_by_timestamp.clear()
            self._events_by_type.clear()
            self._events_by_source.clear()
            self._events_by_correlation.clear()
            
            for event in self._events.values():
                self._events_by_timestamp.append((event.timestamp, event.id))
                self._events_by_type[event.event_type].append(event.id)
                
                if event.source:
                    self._events_by_source[event.source].append(event.id)
                
                if event.correlation_id:
                    self._events_by_correlation[event.correlation_id].append(event.id)
            
            # Sort timestamp index
            self._events_by_timestamp.sort(key=lambda x: x[0])
            
            self._metrics.total_events = len(self._events)
            
            self.logger.info(f"Loaded {len(self._events)} events from {self.persistence_file}")
            
        except Exception as e:
            self.logger.error(f"Error loading from persistence: {e}")

class DatabaseEventStore(IEventStore):
    """SQLite-based event storage with full SQL query capabilities"""
    
    def __init__(self, database_path: str = "events.db", 
                 connection_pool_size: int = 10):
        self.database_path = database_path
        self.connection_pool_size = connection_pool_size
        self._connection_pool: List[aiosqlite.Connection] = []
        self._pool_lock = asyncio.Lock()
        self._metrics = StorageMetrics()
        self.logger = logging.getLogger(__name__)
    
    async def start(self) -> None:
        """Initialize database and connection pool"""
        # Create database schema
        async with aiosqlite.connect(self.database_path) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    source TEXT,
                    target TEXT,
                    timestamp REAL NOT NULL,
                    correlation_id TEXT,
                    retry_count INTEGER DEFAULT 0,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for performance
            await db.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_event_type ON events(event_type)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_source ON events(source)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_correlation ON events(correlation_id)')
            
            await db.commit()
        
        # Initialize connection pool
        for _ in range(self.connection_pool_size):
            conn = await aiosqlite.connect(self.database_path)
            self._connection_pool.append(conn)
        
        self.logger.info(f"DatabaseEventStore started with {self.connection_pool_size} connections")
    
    async def stop(self) -> None:
        """Close all database connections"""
        async with self._pool_lock:
            for conn in self._connection_pool:
                await conn.close()
            self._connection_pool.clear()
        
        self.logger.info("DatabaseEventStore stopped")
    
    async def store_event(self, event: 'BaseEvent') -> bool:
        """Store event in database"""
        start_time = time.perf_counter()
        
        try:
            conn = await self._get_connection()
            
            await conn.execute('''
                INSERT INTO events (
                    id, event_type, data, priority, source, target,
                    timestamp, correlation_id, retry_count, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                event.id,
                event.event_type,
                json.dumps(event.data),
                event.priority.name,
                event.source,
                event.target,
                event.timestamp,
                event.correlation_id,
                event.retry_count,
                json.dumps(event.metadata)
            ))
            
            await conn.commit()
            await self._return_connection(conn)
            
            # Update metrics
            self._metrics.total_events += 1
            write_time = (time.perf_counter() - start_time) * 1000
            self._update_write_metrics(write_time)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing event {event.id}: {e}")
            if 'conn' in locals():
                await self._return_connection(conn)
            return False
    
    async def store_events(self, events: List['BaseEvent']) -> int:
        """Store multiple events in a transaction"""
        start_time = time.perf_counter()
        stored_count = 0
        
        try:
            conn = await self._get_connection()
            
            # Use transaction for batch insert
            await conn.execute('BEGIN TRANSACTION')
            
            for event in events:
                try:
                    await conn.execute('''
                        INSERT INTO events (
                            id, event_type, data, priority, source, target,
                            timestamp, correlation_id, retry_count, metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        event.id,
                        event.event_type,
                        json.dumps(event.data),
                        event.priority.name,
                        event.source,
                        event.target,
                        event.timestamp,
                        event.correlation_id,
                        event.retry_count,
                        json.dumps(event.metadata)
                    ))
                    stored_count += 1
                    
                except Exception as e:
                    self.logger.error(f"Error storing event {event.id}: {e}")
            
            await conn.commit()
            await self._return_connection(conn)
            
            # Update metrics
            self._metrics.total_events += stored_count
            write_time = (time.perf_counter() - start_time) * 1000
            self._update_write_metrics(write_time)
            
            return stored_count
            
        except Exception as e:
            self.logger.error(f"Error storing events batch: {e}")
            if 'conn' in locals():
                await conn.rollback()
                await self._return_connection(conn)
            return stored_count
    
    async def get_event(self, event_id: str) -> Optional['BaseEvent']:
        """Retrieve event by ID"""
        start_time = time.perf_counter()
        
        try:
            conn = await self._get_connection()
            
            cursor = await conn.execute(
                'SELECT * FROM events WHERE id = ?', (event_id,)
            )
            row = await cursor.fetchone()
            await self._return_connection(conn)
            
            if row:
                event = self._row_to_event(row)
                
                # Update metrics
                read_time = (time.perf_counter() - start_time) * 1000
                self._update_read_metrics(read_time)
                
                return event
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error retrieving event {event_id}: {e}")
            if 'conn' in locals():
                await self._return_connection(conn)
            return None
    
    async def query_events(self, query: EventQuery) -> AsyncIterator['BaseEvent']:
        """Query events with SQL"""
        start_time = time.perf_counter()
        
        try:
            conn = await self._get_connection()
            
            # Build SQL query
            sql, params = self._build_query_sql(query)
            
            cursor = await conn.execute(sql, params)
            
            while True:
                rows = await cursor.fetchmany(100)  # Fetch in batches
                if not rows:
                    break
                
                for row in rows:
                    yield self._row_to_event(row)
            
            await self._return_connection(conn)
            
            # Update metrics
            read_time = (time.perf_counter() - start_time) * 1000
            self._update_read_metrics(read_time)
            
        except Exception as e:
            self.logger.error(f"Error querying events: {e}")
            if 'conn' in locals():
                await self._return_connection(conn)
    
    async def count_events(self, query: EventQuery) -> int:
        """Count events matching query"""
        try:
            conn = await self._get_connection()
            
            # Build count query
            sql, params = self._build_count_sql(query)
            
            cursor = await conn.execute(sql, params)
            row = await cursor.fetchone()
            await self._return_connection(conn)
            
            return row[0] if row else 0
            
        except Exception as e:
            self.logger.error(f"Error counting events: {e}")
            if 'conn' in locals():
                await self._return_connection(conn)
            return 0
    
    async def delete_events(self, query: EventQuery) -> int:
        """Delete events matching criteria"""
        try:
            conn = await self._get_connection()
            
            # Build delete query
            sql, params = self._build_delete_sql(query)
            
            cursor = await conn.execute(sql, params)
            deleted_count = cursor.rowcount
            await conn.commit()
            await self._return_connection(conn)
            
            # Update metrics
            self._metrics.total_events -= deleted_count
            
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error deleting events: {e}")
            if 'conn' in locals():
                await self._return_connection(conn)
            return 0
    
    def get_metrics(self) -> StorageMetrics:
        """Get storage metrics"""
        try:
            # Get database file size
            if os.path.exists(self.database_path):
                self._metrics.storage_size_bytes = os.path.getsize(self.database_path)
            
            self._metrics.last_updated = time.time()
            return self._metrics
            
        except Exception as e:
            self.logger.error(f"Error getting metrics: {e}")
            return self._metrics
    
    async def health_check(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            conn = await self._get_connection()
            
            # Test basic query
            cursor = await conn.execute('SELECT COUNT(*) FROM events')
            count = (await cursor.fetchone())[0]
            
            await self._return_connection(conn)
            
            return {
                'status': 'healthy',
                'total_events': count,
                'database_size_mb': os.path.getsize(self.database_path) / 1024 / 1024,
                'connection_pool_size': len(self._connection_pool)
            }
            
        except Exception as e:
            self.logger.error(f"Database