# 🔌 EventDispatcher Hybrid System API Reference
## Complete API Documentation for Cross-Language Event Communication

> **Document Version**: 1.0  
> **Created**: 2025-08-17  
> **Status**: API Specification Complete  
> **Purpose**: Comprehensive API reference for developers

---

## 📋 API Overview

The EventDispatcher Hybrid System provides seamless event communication between Python and TypeScript components. This reference documents all public APIs, interfaces, and integration patterns.

### 🎯 API Design Principles

| Principle | Description | Implementation |
|-----------|-------------|----------------|
| **Type Safety** | Strong typing across language boundaries | Generic interfaces, schema validation |
| **Performance** | Sub-10μs dispatch, minimal overhead | Optimized serialization, efficient queues |
| **Reliability** | Graceful error handling, automatic recovery | Circuit breakers, retry mechanisms |
| **Extensibility** | Easy integration with new systems | Plugin architecture, event contracts |

---

## 🐍 Python Core API

### EventDispatcher Core

```python
from kaiju_guardians.core.events import EventDispatcher, EventDispatcherConfig

# Configuration
config = EventDispatcherConfig(
    max_queue_size=10000,
    enable_async_processing=True,
    worker_threads=4,
    enable_statistics=True
)

# Initialization
dispatcher = EventDispatcher(config)
await dispatcher.start()
```

#### EventDispatcher Class

```python
class EventDispatcher(IEventDispatcher):
    """High-performance event dispatcher with cross-language bridge support."""
    
    def __init__(self, config: Optional[EventDispatcherConfig] = None) -> None:
        """Initialize event dispatcher with configuration."""
        
    # Subscription Management
    def subscribe(self, event_type: str, handler: IEventHandler, priority: int = 0) -> str:
        """Subscribe handler to event type with priority."""
        
    def subscribe_function(
        self, 
        event_type: str, 
        handler_func: Callable[[IEvent], bool], 
        handler_name: str, 
        priority: int = 0
    ) -> str:
        """Subscribe function as event handler."""
        
    def subscribe_async_function(
        self, 
        event_type: str, 
        handler_func: Callable[[IEvent], Awaitable[bool]], 
        handler_name: str, 
        priority: int = 0
    ) -> str:
        """Subscribe async function as event handler."""
        
    def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe handler by subscription ID."""
        
    # Event Dispatch
    def dispatch(self, event: IEvent) -> bool:
        """Dispatch event synchronously to all handlers."""
        
    async def dispatch_async(self, event: IEvent) -> bool:
        """Dispatch event asynchronously to all handlers."""
        
    def queue_event(self, event: IEvent) -> bool:
        """Queue event for later processing."""
        
    async def process_queued_events(self, max_events: Optional[int] = None) -> int:
        """Process queued events asynchronously."""
        
    # Management
    def start(self) -> bool:
        """Start the event dispatcher."""
        
    def stop(self) -> bool:
        """Stop the event dispatcher."""
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get dispatcher performance statistics."""
```

### Schema Mapper API

```python
from kaiju_guardians.core.events.bridge import SchemaMapper, UniversalEventSchema

# Schema conversion
schema_mapper = SchemaMapper()

# Python to Universal
universal_event = schema_mapper.python_to_universal(python_event)

# Universal to Python  
python_event = schema_mapper.universal_to_python(universal_event)
```

#### SchemaMapper Class

```python
class SchemaMapper(ISchemaMapper):
    """Convert events between Python objects and universal schemas."""
    
    def python_to_universal(self, event: IEvent) -> UniversalEventSchema:
        """Convert Python IEvent to universal schema for cross-language transmission."""
        
    def universal_to_python(self, schema: UniversalEventSchema) -> IEvent:
        """Convert universal schema back to Python IEvent object."""
        
    def validate_universal_schema(self, schema: UniversalEventSchema) -> bool:
        """Validate universal event schema structure and data types."""
        
    def register_event_type_mapping(
        self, 
        event_type: str, 
        python_class: str, 
        typescript_interface: Optional[str] = None
    ) -> bool:
        """Register mapping between event type and implementation classes."""
        
    def get_supported_event_types(self) -> List[str]:
        """Get list of all supported event types for conversion."""
```

### WebSocket Bridge API

```python
from kaiju_guardians.core.events.bridge import WebSocketEventBridge, BridgeConfig

# Bridge configuration
bridge_config = BridgeConfig(
    protocol=BridgeProtocol.WEBSOCKET,
    host="localhost",
    port=8765,
    heartbeat_interval=30.0,
    auto_reconnect=True
)

# Bridge initialization
bridge = WebSocketEventBridge(schema_mapper)
await bridge.start_bridge(bridge_config)
```

#### WebSocketEventBridge Class

```python
class WebSocketEventBridge(IEventBridge):
    """WebSocket bridge for real-time cross-language event communication."""
    
    def __init__(self, schema_mapper: ISchemaMapper) -> None:
        """Initialize bridge with schema mapper for event conversion."""
        
    async def start_bridge(self, config: BridgeConfig) -> bool:
        """Start WebSocket server for cross-language communication."""
        
    async def stop_bridge(self) -> bool:
        """Stop WebSocket server and close all connections."""
        
    async def send_event(self, event: IEvent, target: str) -> bool:
        """Send event to specific target (e.g., 'typescript')."""
        
    async def broadcast_event(
        self, 
        event: IEvent, 
        exclude_targets: Optional[List[str]] = None
    ) -> int:
        """Broadcast event to all connected targets."""
        
    def subscribe_to_events(
        self, 
        event_types: List[str], 
        handler: Callable[[IEvent, str], Awaitable[bool]]
    ) -> str:
        """Subscribe to events from bridge with handler function."""
        
    def get_connected_targets(self) -> List[str]:
        """Get list of currently connected target identifiers."""
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get bridge performance and connection statistics."""
```

### Game Event Classes

```python
from kaiju_guardians.core.events import (
    CharacterEvent, PuzzleEvent, CombatEvent, UIEvent, EventTypes
)

# Character Events
character_event = CharacterEvent(
    event_type=EventTypes.CHARACTER_SPAWNED,
    character_id="godzilla",
    data={
        "position": {"x": 100, "y": 200},
        "character_type": "godzilla",
        "level": 5
    }
)

# Puzzle Events
puzzle_event = PuzzleEvent(
    event_type=EventTypes.PUZZLE_COMPLETED,
    puzzle_id="gravity_collapse_001",
    data={
        "completion_time": 45.2,
        "score": 1500,
        "perfect": True
    }
)

# Combat Events
combat_event = CombatEvent(
    event_type=EventTypes.COMBAT_ATTACK,
    attacker_id="godzilla",
    target_id="crystal_beast",
    data={
        "ability_id": "atomic_breath",
        "damage": 250,
        "critical_hit": True
    }
)
```

### DI Container Integration

```python
from kaiju_guardians.core.events.integration import EventSystemDIRegistration
from kaiju_guardians.core.dependency_injection import MasterContainer

# Register event system with DI container
container = MasterContainer()
EventSystemDIRegistration.register_event_system(container)

# Resolve components
event_dispatcher = container.resolve(IEventDispatcher)
event_bridge = container.resolve(IEventBridge)
schema_mapper = container.resolve(ISchemaMapper)
```

---

## 🔧 TypeScript Interface API

### EventDispatcher Core

```typescript
import { 
    EventDispatcher, 
    createDefaultConfig, 
    IEventDispatcherConfig 
} from '@kaiju-guardians/event-dispatcher';

// Configuration
const config: IEventDispatcherConfig = createDefaultConfig({
    bridgeEnabled: true,
    enableEventFiltering: true,
    maxQueueSize: 10000
});

// Initialization
const dispatcher = new EventDispatcher(config);
dispatcher.start();
```

#### EventDispatcher Class

```typescript
export class EventDispatcher {
    constructor(config?: Partial<IEventDispatcherConfig>);
    
    // Subscription Management
    subscribe<T extends IEvent = IEvent>(
        eventType: string,
        handler: IEventHandler<T>,
        priority?: number
    ): string;
    
    subscribeFunction<T extends IEvent = IEvent>(
        eventType: string,
        handlerFunc: EventHandler<T>,
        handlerName: string,
        priority?: number
    ): string;
    
    unsubscribe(subscriptionId: string): boolean;
    unsubscribeHandler(handler: IEventHandler): number;
    
    // Event Dispatch
    dispatch<T extends IEvent = IEvent>(event: T): Promise<boolean>;
    queueEvent(event: IEvent): boolean;
    processQueuedEvents(maxEvents?: number): Promise<number>;
    
    // Bridge Communication
    setBridge(bridge: IEventBridge): void;
    
    // Management
    start(): boolean;
    stop(): boolean;
    isRunning(): boolean;
    getStatistics(): IEventDispatcherStatistics;
}
```

### WebSocket Bridge Client

```typescript
import { WebSocketBridge, SchemaMapper } from '@kaiju-guardians/event-dispatcher';

// Bridge setup
const schemaMapper = new SchemaMapper();
const bridge = new WebSocketBridge(schemaMapper);

// Configuration
const bridgeConfig: IBridgeConfig = {
    protocol: BridgeProtocol.WEBSOCKET,
    host: 'localhost',
    port: 8765,
    autoReconnect: true,
    heartbeatInterval: 30
};

// Connection
await bridge.start(bridgeConfig);
```

#### WebSocketBridge Class

```typescript
export class WebSocketBridge implements IEventBridge {
    constructor(schemaMapper: ISchemaMapper);
    
    // Connection Management
    start(config: IBridgeConfig): Promise<boolean>;
    stop(): Promise<boolean>;
    get state(): BridgeState;
    
    // Event Communication
    sendEvent(event: IEvent, target: string): Promise<boolean>;
    broadcastEvent(event: IEvent, excludeTargets?: string[]): Promise<number>;
    
    // Subscription Management
    subscribeToEvents(
        eventTypes: string[],
        handler: (event: IEvent, source: string) => Promise<boolean>
    ): string;
    unsubscribeFromEvents(subscriptionId: string): boolean;
    
    // Monitoring
    getConnectedTargets(): string[];
    getStatistics(): IBridgeStatistics;
    pingTarget(target: string): Promise<boolean>;
    
    // Event Emitter
    on(event: string, listener: Function): void;
    off(event: string, listener: Function): void;
}
```

### Event Types and Interfaces

```typescript
import { 
    IEvent, 
    ICharacterEvent, 
    IPuzzleEvent, 
    EventTypes,
    createCharacterSpawnedEvent,
    createPuzzleCompletedEvent
} from '@kaiju-guardians/event-dispatcher';

// Create character event
const characterEvent = createCharacterSpawnedEvent(
    'godzilla',
    { x: 100, y: 200 },
    'godzilla'
);

// Create puzzle event
const puzzleEvent = createPuzzleCompletedEvent(
    'gravity_collapse_001',
    45200, // completion time in ms
    1500,  // score
    true   // perfect completion
);

// Event type checking
if (isCharacterEvent(event)) {
    console.log(`Character ${event.characterId} event`);
}

if (isPuzzleEvent(event)) {
    console.log(`Puzzle ${event.puzzleId} event`);
}
```

### Container Integration

```typescript
import { 
    setupEventSystem, 
    getEventDispatcher, 
    getBridge,
    IEventSystemConfig 
} from '@kaiju-guardians/event-dispatcher';

// System setup
const config: IEventSystemConfig = {
    bridge: {
        enabled: true,
        pythonBridgeUrl: 'ws://localhost:8765'
    },
    enableMetrics: true
};

await setupEventSystem(config);

// Component access
const dispatcher = getEventDispatcher();
const bridge = getBridge();
```

---

## 🔗 Integration Patterns

### Character System Integration

#### Python Side (Character System)
```python
from kaiju_guardians.core.events.integration import CharacterSystemEventIntegration

class CharacterFactory:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_integration = CharacterSystemEventIntegration(event_dispatcher, self)
        
    def create_character(self, character_type: str, **kwargs) -> Character:
        character = self._create_character_instance(character_type, **kwargs)
        
        # Dispatch character spawned event
        spawn_event = create_character_spawned_event(
            character.character_id,
            character.position,
            character_type
        )
        self.event_integration.dispatch_character_event(spawn_event)
        
        return character
```

#### TypeScript Side (UI System)
```typescript
import { getEventDispatcher, EventTypes } from '@kaiju-guardians/event-dispatcher';

class CharacterUI {
    private dispatcher = getEventDispatcher();
    
    constructor() {
        this.setupEventHandlers();
    }
    
    private setupEventHandlers(): void {
        // Subscribe to character events from Python
        this.dispatcher.subscribe(
            EventTypes.CHARACTER_SPAWNED,
            this.handleCharacterSpawned.bind(this)
        );
        
        this.dispatcher.subscribe(
            EventTypes.CHARACTER_ABILITY_USED,
            this.handleAbilityUsed.bind(this)
        );
    }
    
    private async handleCharacterSpawned(event: ICharacterSpawnedEvent): Promise<boolean> {
        // Update UI for new character
        this.createCharacterDisplay(event.characterId, event.position);
        return true;
    }
}
```

### Puzzle System Integration

#### TypeScript Side (Puzzle Factory)
```typescript
import { createPuzzleCompletedEvent, getBridge } from '@kaiju-guardians/event-dispatcher';

class PuzzleManager {
    private bridge = getBridge();
    
    async completePuzzle(puzzleId: string, completionData: any): Promise<void> {
        // Create completion event
        const event = createPuzzleCompletedEvent(
            puzzleId,
            completionData.time,
            completionData.score,
            completionData.perfect
        );
        
        // Send to Python character system
        await this.bridge.sendEvent(event, 'python');
    }
}
```

#### Python Side (Character Progression)
```python
@event_handler(EventTypes.PUZZLE_COMPLETED)
class CharacterProgressionHandler:
    def __init__(self, character_factory: KaijuFactory):
        self.character_factory = character_factory
        
    async def handle(self, event: PuzzleEvent) -> bool:
        # Update character progression based on puzzle completion
        character = self.character_factory.get_character_by_puzzle(event.puzzle_id)
        if character:
            progression_result = character.add_experience(event.data['score'])
            
            # Dispatch progression event back to TypeScript
            if progression_result.level_up:
                level_up_event = create_character_level_up_event(
                    character.character_id,
                    progression_result.new_level
                )
                await self.event_dispatcher.dispatch_async(level_up_event)
        
        return True
```

---

## 📊 Performance and Monitoring APIs

### Performance Metrics

```python
# Python performance monitoring
stats = event_dispatcher.get_statistics()
print(f"Events dispatched: {stats['events_dispatched']}")
print(f"Average processing time: {stats['average_processing_time_ms']:.2f}ms")
print(f"Success rate: {stats['success_rate']:.2%}")

# Bridge performance
bridge_stats = event_bridge.get_statistics()
print(f"Messages sent: {bridge_stats['messages_sent']}")
print(f"Connected targets: {bridge_stats['connected_targets']}")
```

```typescript
// TypeScript performance monitoring
const stats = dispatcher.getStatistics();
console.log(`Events processed: ${stats.eventsProcessed}`);
console.log(`Average processing time: ${stats.averageProcessingTime}ms`);

const bridgeStats = bridge.getStatistics();
console.log(`Bridge latency: ${bridgeStats.performanceMetrics.averageLatency}ms`);
```

### Health Monitoring

```python
# Python health checks
async def check_event_system_health() -> Dict[str, Any]:
    return {
        "dispatcher_running": event_dispatcher.is_running(),
        "bridge_connected": event_bridge.get_state() == BridgeState.CONNECTED,
        "queue_size": event_dispatcher.get_statistics()["queue"]["current_size"],
        "error_rate": calculate_error_rate(),
        "memory_usage": get_memory_usage()
    }
```

```typescript
// TypeScript health checks
import { checkEventSystemHealth } from '@kaiju-guardians/event-dispatcher';

const health = await checkEventSystemHealth();
console.log('Event system health:', health);
```

---

## 🛠️ Configuration Reference

### Python Configuration

```python
from kaiju_guardians.core.events import EventDispatcherConfig

config = EventDispatcherConfig(
    # Queue Configuration
    max_queue_size=10000,                    # Maximum queued events
    batch_size=50,                          # Processing batch size
    
    # Threading Configuration  
    enable_async_processing=True,            # Enable async processing
    worker_threads=4,                       # Worker thread count
    
    # Performance Configuration
    max_processing_time_ms=1000.0,          # Maximum handler processing time
    enable_priority_processing=True,         # Enable priority-based processing
    
    # Error Handling
    enable_error_recovery=True,             # Enable error recovery
    max_handlers_per_type=100,              # Maximum handlers per event type
    
    # Statistics
    enable_statistics=True                   # Enable performance statistics
)
```

### TypeScript Configuration

```typescript
import { createDefaultConfig } from '@kaiju-guardians/event-dispatcher';

const config = createDefaultConfig({
    // Queue Configuration
    maxQueueSize: 10000,
    batchSize: 50,
    
    // Performance Configuration
    enablePriorityProcessing: true,
    maxProcessingTimeMs: 1000,
    
    // Bridge Configuration
    bridgeEnabled: true,
    bridgeConfig: {
        pythonBridgeUrl: 'ws://localhost:8765',
        autoReconnect: true,
        heartbeatInterval: 30
    },
    
    // Filtering Configuration
    enableEventFiltering: true,
    defaultFilters: [
        {
            name: 'performance_filter',
            condition: (event) => event.priority !== 'LOW',
            enabled: true
        }
    ],
    
    // Statistics
    enableStatistics: true
});
```

---

## 🐛 Error Handling and Debugging

### Error Types and Recovery

```python
from kaiju_guardians.core.events.exceptions import (
    EventDispatchError,
    SchemaConversionError,
    BridgeConnectionError
)

try:
    await event_dispatcher.dispatch_async(event)
except EventDispatchError as e:
    logger.error(f"Event dispatch failed: {e}")
    # Implement retry logic or fallback
except SchemaConversionError as e:
    logger.error(f"Schema conversion failed: {e}")
    # Handle invalid event data
except BridgeConnectionError as e:
    logger.error(f"Bridge connection failed: {e}")
    # Implement reconnection logic
```

```typescript
import { BridgeError, BridgeErrorCode } from '@kaiju-guardians/event-dispatcher';

try {
    await bridge.sendEvent(event, 'python');
} catch (error) {
    if (error instanceof BridgeError) {
        switch (error.code) {
            case BridgeErrorCode.CONNECTION_FAILED:
                // Handle connection failure
                break;
            case BridgeErrorCode.SERIALIZATION_ERROR:
                // Handle serialization error
                break;
            case BridgeErrorCode.TIMEOUT_ERROR:
                // Handle timeout
                break;
        }
    }
}
```

### Debugging Tools

```python
# Enable debug logging
import logging
logging.getLogger('kaiju_guardians.core.events').setLevel(logging.DEBUG)

# Event tracing
event.add_trace_point("processing_start")
# ... processing ...
event.add_trace_point("processing_end")
print(f"Processing time: {event.get_trace_duration()}")
```

```typescript
// Debug mode
const dispatcher = new EventDispatcher({
    ...config,
    debugMode: true,  // Enable verbose logging
    traceEvents: true // Enable event tracing
});

// Event inspection
console.log('Event details:', event.toUniversal());
```

---

## 🎯 Best Practices

### Performance Optimization

1. **Event Handler Design**:
   - Keep handlers lightweight and fast
   - Use async handlers for I/O operations
   - Avoid blocking operations in handlers

2. **Event Design**:
   - Use appropriate event priorities
   - Keep event data minimal and focused
   - Implement proper validation

3. **Bridge Usage**:
   - Batch related events when possible
   - Use appropriate event filtering
   - Monitor bridge connection health

### Error Handling

1. **Graceful Degradation**:
   - Implement fallback mechanisms
   - Handle partial system failures
   - Maintain core functionality during errors

2. **Monitoring and Alerting**:
   - Monitor key performance metrics
   - Set up alerts for error conditions
   - Implement health checks

### Security Considerations

1. **Event Validation**:
   - Validate all incoming events
   - Sanitize event data
   - Implement proper authentication

2. **Bridge Security**:
   - Use secure WebSocket connections
   - Implement proper authentication
   - Validate bridge connections

---

This comprehensive API reference provides complete documentation for implementing and integrating with the EventDispatcher hybrid system. The APIs are designed for type safety, performance, and reliability across both Python and TypeScript environments.

---

*API Reference created on 2025-08-17 | Complete documentation for hybrid event system | Ready for implementation*