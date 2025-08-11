# GameStateManager System Architecture
## Kaiju Guardians: Earth's Protectors - State Management System

> **Document Version**: 1.0  
> **Architecture Date**: 2025-08-11  
> **Status**: Complete Architecture Design  
> **Priority**: Critical - Foundation Component

---

## 📋 Executive Summary

This document provides the complete architecture design for the GameStateManager system, a critical component for managing game state transitions, persistence, and flow control in Kaiju Guardians. The system is designed to integrate seamlessly with the existing DI Container and Event System infrastructure.

### 🎯 Key Features

| Component | Purpose | Integration | Performance Target |
|-----------|---------|-------------|-------------------|
| **GameStateManager** | Core state management and transitions | DI Container, Event System | < 10ms state transitions |
| **StateSerializer** | State serialization/deserialization | JSON/Binary formats | < 50ms serialization |
| **StateValidator** | State integrity checking | Schema validation | < 100ms validation |
| **StatePersistence** | Save/load functionality | File/Database backends | < 500ms save/load |
| **StateTransition** | State machine logic | Event-driven transitions | < 5ms transition logic |
| **StateSnapshot** | State versioning | Memory/disk snapshots | < 20ms snapshot creation |
| **StateHistory** | State tracking | Circular buffer | < 1ms history append |
| **StateCompression** | Storage optimization | LZ4/GZIP compression | 70%+ compression ratio |

---

## 🏗️ System Architecture

### Core Architecture Pattern

The GameStateManager follows a **Hierarchical State Machine** pattern with **Event-Driven Transitions** and **Dependency Injection** integration:

```
┌─────────────────────────────────────────────────────────────┐
│                    GameStateManager                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐ │
│  │  StateTransition│  │   StateHistory  │  │StateSnapshot │ │
│  └─────────────────┘  └─────────────────┘  └──────────────┘ │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐ │
│  │ StateSerializer │  │ StateValidator  │  │StatePersist. │ │
│  └─────────────────┘  └─────────────────┘  └──────────────┘ │
│  ┌─────────────────┐                                        │
│  │StateCompression │                                        │
│  └─────────────────┘                                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 Integration Layer                           │
│  ┌─────────────────┐              ┌─────────────────────────┐│
│  │   DI Container  │◄────────────►│     Event System        ││
│  │   Integration   │              │     Integration         ││
│  └─────────────────┘              └─────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### Component Hierarchy

```
IGameStateManager (Interface)
├── GameStateManager (Core Implementation)
│   ├── IStateSerializer → StateSerializer
│   ├── IStateValidator → StateValidator  
│   ├── IStatePersistence → StatePersistence
│   ├── IStateTransition → StateTransition
│   ├── IStateSnapshot → StateSnapshot
│   ├── IStateHistory → StateHistory
│   └── IStateCompression → StateCompression
└── GameStateContainer (DI Integration)
```

---

## 🔧 Component Specifications

### 1. Core Interfaces

#### IGameStateManager
```python
from abc import ABC, abstractmethod
from typing import TypeVar, Generic, Optional, Dict, Any, List
from enum import Enum, auto

T = TypeVar('T')

class GameState(Enum):
    """Core game states."""
    MENU = auto()
    LOADING = auto()
    IN_GAME = auto()
    PAUSED = auto()
    IN_COMBAT = auto()
    IN_PUZZLE = auto()
    INVENTORY = auto()
    SETTINGS = auto()
    SAVING = auto()
    GAME_OVER = auto()

class IGameStateManager(ABC, Generic[T]):
    """Core interface for game state management."""
    
    @abstractmethod
    async def transition_to(self, new_state: GameState, context: Optional[Dict[str, Any]] = None) -> bool:
        """Transition to a new game state."""
        pass
    
    @abstractmethod
    async def save_state(self, slot_name: str) -> bool:
        """Save current game state to specified slot."""
        pass
    
    @abstractmethod
    async def load_state(self, slot_name: str) -> bool:
        """Load game state from specified slot."""
        pass
    
    @abstractmethod
    def get_current_state(self) -> GameState:
        """Get the current game state."""
        pass
    
    @abstractmethod
    def can_transition_to(self, target_state: GameState) -> bool:
        """Check if transition to target state is valid."""
        pass
    
    @abstractmethod
    def validate_current_state(self) -> bool:
        """Validate the integrity of current state."""
        pass
```

#### IStateSerializer
```python
class SerializationFormat(Enum):
    """Supported serialization formats."""
    JSON = "json"
    BINARY = "binary"
    COMPRESSED_JSON = "compressed_json"
    COMPRESSED_BINARY = "compressed_binary"

class IStateSerializer(ABC):
    """Interface for state serialization operations."""
    
    @abstractmethod
    async def serialize(self, state_data: Dict[str, Any], format: SerializationFormat = SerializationFormat.JSON) -> bytes:
        """Serialize state data to bytes."""
        pass
    
    @abstractmethod
    async def deserialize(self, data: bytes, format: SerializationFormat = SerializationFormat.JSON) -> Dict[str, Any]:
        """Deserialize bytes to state data."""
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> List[SerializationFormat]:
        """Get list of supported serialization formats."""
        pass
```

#### IStateValidator
```python
from dataclasses import dataclass
from typing import List

@dataclass
class ValidationResult:
    """Result of state validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    validation_time_ms: float

class IStateValidator(ABC):
    """Interface for state validation operations."""
    
    @abstractmethod
    async def validate_state(self, state_data: Dict[str, Any]) -> ValidationResult:
        """Validate state data integrity."""
        pass
    
    @abstractmethod
    async def validate_transition(self, from_state: GameState, to_state: GameState, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """Validate state transition."""
        pass
    
    @abstractmethod
    def get_validation_schema(self) -> Dict[str, Any]:
        """Get the validation schema for state data."""
        pass
```

#### IStatePersistence
```python
class StorageBackend(Enum):
    """Supported storage backends."""
    FILE_SYSTEM = "filesystem"
    DATABASE = "database"
    CLOUD = "cloud"
    MEMORY = "memory"

@dataclass
class SaveSlot:
    """Represents a save game slot."""
    name: str
    timestamp: float
    size_bytes: int
    metadata: Dict[str, Any]
    backend: StorageBackend

class IStatePersistence(ABC):
    """Interface for state persistence operations."""
    
    @abstractmethod
    async def save(self, slot_name: str, state_data: bytes, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Save state data to storage."""
        pass
    
    @abstractmethod
    async def load(self, slot_name: str) -> Optional[bytes]:
        """Load state data from storage."""
        pass
    
    @abstractmethod
    async def delete(self, slot_name: str) -> bool:
        """Delete saved state."""
        pass
    
    @abstractmethod
    async def list_saves(self) -> List[SaveSlot]:
        """List all available save slots."""
        pass
    
    @abstractmethod
    async def get_save_metadata(self, slot_name: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a save slot."""
        pass
```

### 2. State Machine Design

#### State Transition Rules
```python
# Valid state transitions (from_state -> [valid_to_states])
STATE_TRANSITIONS = {
    GameState.MENU: [GameState.LOADING, GameState.SETTINGS, GameState.IN_GAME],
    GameState.LOADING: [GameState.IN_GAME, GameState.MENU],
    GameState.IN_GAME: [GameState.PAUSED, GameState.IN_COMBAT, GameState.IN_PUZZLE, 
                        GameState.INVENTORY, GameState.SAVING, GameState.MENU, GameState.GAME_OVER],
    GameState.PAUSED: [GameState.IN_GAME, GameState.SETTINGS, GameState.MENU],
    GameState.IN_COMBAT: [GameState.IN_GAME, GameState.PAUSED, GameState.GAME_OVER],
    GameState.IN_PUZZLE: [GameState.IN_GAME, GameState.PAUSED],
    GameState.INVENTORY: [GameState.IN_GAME, GameState.PAUSED],
    GameState.SETTINGS: [GameState.MENU, GameState.PAUSED, GameState.IN_GAME],
    GameState.SAVING: [GameState.IN_GAME, GameState.MENU],
    GameState.GAME_OVER: [GameState.MENU, GameState.LOADING]
}
```

#### State Context Data
```python
@dataclass
class StateContext:
    """Context data for state transitions."""
    previous_state: Optional[GameState]
    transition_reason: str
    timestamp: float
    metadata: Dict[str, Any]
    user_initiated: bool = True
    
@dataclass
class GameStateData:
    """Complete game state data structure."""
    # Core game state
    current_state: GameState
    state_context: StateContext
    
    # Character data
    characters: Dict[str, Any]
    active_character: Optional[str]
    
    # Puzzle progress
    puzzle_progress: Dict[str, Any]
    completed_puzzles: List[str]
    
    # Zone progress
    zone_progress: Dict[str, Any]
    current_zone: Optional[str]
    unlocked_zones: List[str]
    
    # Game settings
    settings: Dict[str, Any]
    
    # Achievement data
    achievements: Dict[str, Any]
    
    # Session data
    session_start_time: float
    total_play_time: float
    save_count: int
    
    # Metadata
    version: str
    checksum: str
```

---

## 🔄 Event Integration

### State Change Events
```python
@dataclass
class StateTransitionEvent:
    """Event fired when state transitions occur."""
    from_state: GameState
    to_state: GameState
    context: StateContext
    success: bool
    transition_time_ms: float
    
@dataclass
class StateSaveEvent:
    """Event fired when state is saved."""
    slot_name: str
    success: bool
    save_time_ms: float
    file_size_bytes: int
    
@dataclass
class StateLoadEvent:
    """Event fired when state is loaded."""
    slot_name: str
    success: bool
    load_time_ms: float
    state_version: str
    
@dataclass
class StateValidationEvent:
    """Event fired when state validation occurs."""
    validation_result: ValidationResult
    state: GameState
    validation_type: str  # "integrity", "transition", "schema"
```

### Event Handlers
```python
# Event handler registration examples
@event_handler(StateTransitionEvent)
class GameStateLogger:
    def handle(self, event: StateTransitionEvent):
        logger.info(f"State transition: {event.from_state} -> {event.to_state}")

@event_handler(StateSaveEvent)
class SaveGameTracker:
    def handle(self, event: StateSaveEvent):
        if event.success:
            analytics.track_save_game(event.slot_name, event.save_time_ms)
```

---

## 🏭 Dependency Injection Integration

### Service Registration
```python
# GameStateContainer setup
class GameStateContainer(GameSystemContainer):
    """Specialized DI container for state management system."""
    
    def __init__(self, parent: Optional[IContainer] = None):
        super().__init__("state_management", parent)
        self._register_state_services()
    
    def _register_state_services(self):
        """Register all state management services."""
        # Core services
        self.register_system_component(
            "state_serializer", IStateSerializer, StateSerializer, 0
        )
        self.register_system_component(
            "state_validator", IStateValidator, StateValidator, 1
        )
        self.register_system_component(
            "state_persistence", IStatePersistence, StatePersistence, 2
        )
        self.register_system_component(
            "state_transition", IStateTransition, StateTransition, 3
        )
        self.register_system_component(
            "state_snapshot", IStateSnapshot, StateSnapshot, 4
        )
        self.register_system_component(
            "state_history", IStateHistory, StateHistory, 5
        )
        self.register_system_component(
            "state_compression", IStateCompression, StateCompression, 6
        )
        
        # Main state manager (depends on all above)
        self.register_system_component(
            "game_state_manager", IGameStateManager, GameStateManager, 10
        )

# Usage with main DI container
def setup_state_management(master_container: MasterContainer) -> GameStateContainer:
    """Setup state management system with DI integration."""
    state_container = GameStateContainer(master_container)
    
    # Register configuration
    state_container.register_factory(
        IConfigurationProvider,
        lambda: master_container.resolve(IConfigurationProvider),
        Lifetime.SINGLETON
    )
    
    # Register event system
    state_container.register_factory(
        IEventDispatcher,
        lambda: master_container.resolve(IEventDispatcher),
        Lifetime.SINGLETON
    )
    
    return state_container
```

---

## 📊 Performance Specifications

### Performance Targets

| Operation | Target Time | Memory Usage | Throughput |
|-----------|-------------|--------------|------------|
| State Transition | < 10ms | < 1MB | 100+ transitions/sec |
| State Serialization | < 50ms | < 5MB | 20+ saves/sec |
| State Validation | < 100ms | < 2MB | 50+ validations/sec |
| State Persistence (Save) | < 500ms | < 10MB | 10+ saves/sec |
| State Persistence (Load) | < 1000ms | < 15MB | 5+ loads/sec |
| Snapshot Creation | < 20ms | < 3MB | 50+ snapshots/sec |
| History Append | < 1ms | < 100KB | 1000+ appends/sec |
| Compression | < 100ms | < 8MB | 70%+ ratio |

### Memory Management
- **State Data**: Maximum 50MB active state data
- **History Buffer**: Circular buffer with 100 state snapshots
- **Cache**: LRU cache for frequently accessed state data
- **Compression**: Automatic compression for states > 1MB

### Thread Safety
- **Lock-free reads** for current state access
- **Atomic state transitions** with double-checked locking
- **Concurrent save/load** operations with queue management
- **Thread-safe event dispatching** for state changes

---

## 🔒 Error Handling & Validation

### Exception Hierarchy
```python
class StateManagementException(Exception):
    """Base exception for state management errors."""
    pass

class StateTransitionException(StateManagementException):
    """Raised when state transition fails."""
    pass

class StateValidationException(StateManagementException):
    """Raised when state validation fails."""
    pass

class StatePersistenceException(StateManagementException):
    """Raised when save/load operations fail."""
    pass

class StateSerializationException(StateManagementException):
    """Raised when serialization/deserialization fails."""
    pass

class StateCorruptionException(StateManagementException):
    """Raised when state data is corrupted."""
    pass
```

### Validation Rules
1. **State Integrity**: All required fields present and valid
2. **Transition Validity**: Only allowed state transitions
3. **Data Consistency**: Cross-references between state components
4. **Version Compatibility**: State data version matches game version
5. **Checksum Verification**: Data integrity through checksums

### Recovery Mechanisms
1. **Automatic Rollback**: Failed transitions revert to previous state
2. **State Repair**: Attempt to fix minor state corruption
3. **Fallback States**: Safe default states for critical failures
4. **Backup Restoration**: Restore from automatic backups
5. **Emergency Reset**: Complete state reset as last resort

---

## 🧪 Testing Strategy

### Unit Testing Framework
```python
class StateManagementTestBase:
    """Base class for state management tests."""
    
    def setUp(self):
        self.container = GameStateContainer()
        self.state_manager = self.container.resolve(IGameStateManager)
        self.mock_event_dispatcher = Mock(spec=IEventDispatcher)
    
    def create_test_state(self) -> GameStateData:
        """Create a test state for testing."""
        return GameStateData(
            current_state=GameState.IN_GAME,
            state_context=StateContext(
                previous_state=GameState.MENU,
                transition_reason="test",
                timestamp=time.time(),
                metadata={}
            ),
            characters={},
            puzzle_progress={},
            zone_progress={},
            settings={},
            achievements={},
            session_start_time=time.time(),
            total_play_time=0.0,
            save_count=0,
            version="1.0.0",
            checksum=""
        )
```

### Test Categories
1. **Unit Tests**: Individual component testing
2. **Integration Tests**: Cross-component interactions
3. **Performance Tests**: Performance target validation
4. **Stress Tests**: High-load scenario testing
5. **Corruption Tests**: Data corruption recovery
6. **Concurrency Tests**: Thread safety validation

---

## 📚 API Usage Examples

### Basic State Management
```python
# Initialize state management system
container = setup_state_management(master_container)
state_manager = container.resolve(IGameStateManager)

# Transition to new state
success = await state_manager.transition_to(
    GameState.IN_COMBAT,
    context={"enemy_id": "crystal_beast_001", "zone_id": "crystal_caverns"}
)

# Save current state
success = await state_manager.save_state("player_save_slot_1")

# Load saved state
success = await state_manager.load_state("player_save_slot_1")

# Validate current state
is_valid = state_manager.validate_current_state()
```

### Advanced State Operations
```python
# Create state snapshot
snapshot_manager = container.resolve(IStateSnapshot)
snapshot_id = await snapshot_manager.create_snapshot("before_boss_fight")

# Restore from snapshot if needed
await snapshot_manager.restore_snapshot(snapshot_id)

# Query state history
history_manager = container.resolve(IStateHistory)
recent_states = history_manager.get_recent_states(count=10)

# Compress state data
compression_manager = container.resolve(IStateCompression)
compressed_data = await compression_manager.compress(state_data)
```

### Event-Driven State Monitoring
```python
@event_handler(StateTransitionEvent)
class GameplayAnalytics:
    def handle(self, event: StateTransitionEvent):
        # Track state transitions for analytics
        analytics.track_state_transition(
            from_state=event.from_state.name,
            to_state=event.to_state.name,
            duration_ms=event.transition_time_ms
        )

@event_handler(StateSaveEvent)
class SaveGameNotification:
    def handle(self, event: StateSaveEvent):
        if event.success:
            ui_manager.show_notification("Game saved successfully!")
        else:
            ui_manager.show_error("Failed to save game!")
```

---

## 🚀 Implementation Roadmap

### Phase 1: Core Components (Week 1)
- [x] Architecture design and interfaces
- [ ] StateSerializer implementation
- [ ] StateValidator implementation  
- [ ] StatePersistence implementation
- [ ] Basic GameStateManager implementation

### Phase 2: Advanced Features (Week 2)
- [ ] StateTransition state machine
- [ ] StateSnapshot versioning
- [ ] StateHistory tracking
- [ ] StateCompression optimization

### Phase 3: Integration & Testing (Week 3)
- [ ] DI Container integration
- [ ] Event System integration
- [ ] Comprehensive testing
- [ ] Performance optimization

### Phase 4: Documentation & Examples (Week 4)
- [ ] API documentation
- [ ] Usage examples
- [ ] Integration guides
- [ ] Performance benchmarks

---

## 📖 Related Documentation

- **Dependency Injection System**: [`docs/technical/architecture/dependency_injection_system_design.md`](dependency_injection_system_design.md)
- **Event System Architecture**: [`docs/technical/architecture/event_system_architecture.md`](event_system_architecture.md)
- **Configuration Provider**: [`docs/technical/api/configuration_provider_api.md`](../api/configuration_provider_api.md)
- **Game Design Document**: [`docs/design/core/game_design_document.md`](../../design/core/game_design_document.md)

---

*Architecture completed on 2025-08-11 | Next review: 2025-08-18 | Implementation target: Week 2*