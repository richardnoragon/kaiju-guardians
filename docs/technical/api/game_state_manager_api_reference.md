# GameStateManager API Reference
## Kaiju Guardians: Earth's Protectors - Complete API Documentation

> **Document Version**: 1.0  
> **API Version**: 1.0.0  
> **Documentation Date**: 2025-08-11  
> **Status**: Complete API Reference

---

## 📋 Overview

This document provides comprehensive API reference for the GameStateManager system, including all interfaces, classes, methods, and usage patterns.

### 🎯 Quick Start

```python
from kaiju_guardians.core.state import GameStateContainer, IGameStateManager, GameState

# Setup DI container
container = GameStateContainer()
await container.initialize_system()

# Get state manager
state_manager = container.resolve(IGameStateManager)

# Initialize and use
await state_manager.initialize()
await state_manager.transition_to(GameState.IN_GAME)
await state_manager.save_state("player_save_1")
```

---

## 🔧 Core Interfaces

### IGameStateManager

The primary interface for game state management operations.

#### Methods

##### `async initialize() -> bool`
Initialize the state manager and prepare for operations.

**Returns:**
- `bool`: True if initialization successful, False otherwise

**Example:**
```python
state_manager = container.resolve(IGameStateManager)
success = await state_manager.initialize()
if not success:
    logger.error("Failed to initialize state manager")
```

##### `async shutdown() -> None`
Shutdown the state manager and cleanup resources.

**Example:**
```python
await state_manager.shutdown()
```

##### `async transition_to(new_state: GameState, context: Optional[Dict[str, Any]] = None, force: bool = False) -> bool`
Transition to a new game state.

**Parameters:**
- `new_state` (GameState): Target state to transition to
- `context` (Optional[Dict[str, Any]]): Optional context data for the transition
- `force` (bool): Force transition even if validation fails

**Returns:**
- `bool`: True if transition successful, False otherwise

**Example:**
```python
# Basic transition
success = await state_manager.transition_to(GameState.IN_COMBAT)

# Transition with context
success = await state_manager.transition_to(
    GameState.IN_COMBAT,
    context={
        "enemy_id": "crystal_beast_001",
        "zone_id": "crystal_caverns",
        "reason": "player_initiated_combat"
    }
)

# Force transition (bypasses validation)
success = await state_manager.transition_to(
    GameState.MENU,
    force=True
)
```

##### `get_current_state() -> GameState`
Get the current game state.

**Returns:**
- `GameState`: Current state

**Example:**
```python
current = state_manager.get_current_state()
if current == GameState.IN_GAME:
    # Handle in-game logic
    pass
```

##### `get_previous_state() -> Optional[GameState]`
Get the previous game state.

**Returns:**
- `Optional[GameState]`: Previous state or None if no previous state

**Example:**
```python
previous = state_manager.get_previous_state()
if previous == GameState.PAUSED:
    # Resume from pause
    pass
```

##### `can_transition_to(target_state: GameState) -> bool`
Check if transition to target state is valid.

**Parameters:**
- `target_state` (GameState): State to check transition validity for

**Returns:**
- `bool`: True if transition is valid, False otherwise

**Example:**
```python
if state_manager.can_transition_to(GameState.IN_COMBAT):
    await state_manager.transition_to(GameState.IN_COMBAT)
else:
    logger.warning("Cannot transition to combat from current state")
```

##### `async save_state(slot_name: str, metadata: Optional[Dict[str, Any]] = None) -> bool`
Save current game state to specified slot.

**Parameters:**
- `slot_name` (str): Name of the save slot
- `metadata` (Optional[Dict[str, Any]]): Optional metadata to include with save

**Returns:**
- `bool`: True if save successful, False otherwise

**Example:**
```python
# Basic save
success = await state_manager.save_state("player_save_1")

# Save with metadata
success = await state_manager.save_state(
    "checkpoint_boss_fight",
    metadata={
        "description": "Before final boss battle",
        "difficulty": "hard",
        "play_time": 3600.0
    }
)
```

##### `async load_state(slot_name: str) -> bool`
Load game state from specified slot.

**Parameters:**
- `slot_name` (str): Name of the save slot to load

**Returns:**
- `bool`: True if load successful, False otherwise

**Example:**
```python
success = await state_manager.load_state("player_save_1")
if success:
    logger.info("Game loaded successfully")
else:
    logger.error("Failed to load game")
```

##### `async list_saves() -> List[Dict[str, Any]]`
List all available save slots.

**Returns:**
- `List[Dict[str, Any]]`: List of save slot information dictionaries

**Example:**
```python
saves = await state_manager.list_saves()
for save in saves:
    print(f"Slot: {save['name']}, Date: {save['timestamp']}, Size: {save['size_bytes']}")
```

##### `async validate_current_state() -> ValidationResult`
Validate the integrity of current state.

**Returns:**
- `ValidationResult`: Validation result with details

**Example:**
```python
result = await state_manager.validate_current_state()
if not result.is_valid:
    logger.error(f"State validation failed: {result.errors}")
```

#### Properties

##### `is_initialized: bool`
Check if state manager is initialized.

**Example:**
```python
if state_manager.is_initialized:
    # Perform operations
    pass
```

##### `is_saving: bool`
Check if currently saving state.

**Example:**
```python
if not state_manager.is_saving:
    await state_manager.save_state("auto_save")
```

##### `is_loading: bool`
Check if currently loading state.

**Example:**
```python
if state_manager.is_loading:
    # Show loading indicator
    pass
```

---

## 📊 Data Models

### GameState Enum

Enumeration of all possible game states.

```python
class GameState(Enum):
    MENU = "menu"
    LOADING = "loading"
    IN_GAME = "in_game"
    PAUSED = "paused"
    SAVING = "saving"
    GAME_OVER = "game_over"
    IN_COMBAT = "in_combat"
    IN_PUZZLE = "in_puzzle"
    IN_DIALOGUE = "in_dialogue"
    IN_INVENTORY = "in_inventory"
    IN_SETTINGS = "in_settings"
    ZONE_TRANSITION = "zone_transition"
    CUTSCENE = "cutscene"
```

### GameStateData

Complete game state data structure.

```python
@dataclass
class GameStateData:
    # Core state information
    current_state: GameState = GameState.MENU
    state_context: StateContext = field(default_factory=StateContext)
    
    # Character data
    characters: Dict[str, CharacterStateData] = field(default_factory=dict)
    active_character: Optional[str] = None
    party_members: List[str] = field(default_factory=list)
    
    # Puzzle progress
    puzzles: Dict[str, PuzzleStateData] = field(default_factory=dict)
    completed_puzzles: List[str] = field(default_factory=list)
    
    # Zone progress
    zones: Dict[str, ZoneStateData] = field(default_factory=dict)
    current_zone: Optional[str] = None
    unlocked_zones: List[str] = field(default_factory=list)
    
    # Game settings and preferences
    settings: Dict[str, Any] = field(default_factory=dict)
    
    # Achievement and progression data
    achievements: Dict[str, Any] = field(default_factory=dict)
    
    # Session and metadata
    session_start_time: float = field(default_factory=time.time)
    total_play_time: float = 0.0
    save_count: int = 0
    
    # Version and integrity
    version: str = "1.0.0"
    checksum: str = ""
```

### StateContext

Context information for state transitions.

```python
@dataclass
class StateContext:
    previous_state: Optional[GameState] = None
    transition_reason: str = ""
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
    user_initiated: bool = True
    transition_id: str = field(default_factory=lambda: str(uuid.uuid4()))
```

### ValidationResult

Result of validation operations.

```python
@dataclass
class ValidationResult:
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    validation_time_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def errors(self) -> List[str]:
        """Get error messages."""
        
    @property
    def warnings(self) -> List[str]:
        """Get warning messages."""
```

---

## 🎮 Usage Examples

### Basic State Management

```python
import asyncio
from kaiju_guardians.core.state import GameStateContainer, IGameStateManager, GameState

async def basic_state_management():
    # Setup
    container = GameStateContainer()
    await container.initialize_system()
    
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # State transitions
    print(f"Current state: {state_manager.get_current_state()}")
    
    # Transition to game
    success = await state_manager.transition_to(GameState.IN_GAME)
    if success:
        print("Entered game successfully")
    
    # Transition to combat with context
    await state_manager.transition_to(
        GameState.IN_COMBAT,
        context={
            "enemy_id": "crystal_beast_001",
            "zone_id": "crystal_caverns"
        }
    )
    
    # Save game
    await state_manager.save_state("player_save_1")
    
    # Cleanup
    await state_manager.shutdown()

# Run example
asyncio.run(basic_state_management())
```

### Advanced State Operations

```python
async def advanced_state_operations():
    container = GameStateContainer()
    await container.initialize_system()
    
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # Get current state data
    state_data = state_manager.get_state_data()
    
    # Modify character data
    state_data.characters["godzilla"] = CharacterStateData(
        character_id="godzilla",
        level=5,
        experience=1250,
        health=100.0,
        abilities=["atomic_breath", "tectonic_roar"]
    )
    
    # Update state
    await state_manager.set_state_data(state_data)
    
    # Validate state
    validation_result = await state_manager.validate_current_state()
    if validation_result.is_valid:
        print("State is valid")
    else:
        print(f"Validation errors: {validation_result.errors}")
    
    # Save with metadata
    await state_manager.save_state(
        "advanced_save",
        metadata={
            "description": "Advanced state example",
            "character_level": 5,
            "zone": "crystal_caverns"
        }
    )
    
    await state_manager.shutdown()
```

### Event-Driven State Monitoring

```python
from kaiju_guardians.core.state.events import StateTransitionEvent, StateSaveEvent

@event_handler(StateTransitionEvent)
class StateTransitionLogger:
    def handle(self, event: StateTransitionEvent):
        if event.success:
            print(f"State transition: {event.from_state.value} -> {event.to_state.value}")
            print(f"Transition time: {event.transition_time_ms:.2f}ms")
        else:
            print(f"Failed transition: {event.error_message}")

@event_handler(StateSaveEvent)
class SaveGameNotifier:
    def handle(self, event: StateSaveEvent):
        if event.success:
            print(f"Game saved to '{event.slot_name}' ({event.file_size_bytes} bytes)")
        else:
            print(f"Save failed: {event.error_message}")

async def event_driven_example():
    # Setup with event handlers
    container = GameStateContainer()
    
    # Register event handlers
    event_dispatcher = container.resolve(IEventDispatcher)
    event_dispatcher.register_handler(StateTransitionLogger())
    event_dispatcher.register_handler(SaveGameNotifier())
    
    await container.initialize_system()
    
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # Operations will trigger events
    await state_manager.transition_to(GameState.IN_GAME)
    await state_manager.save_state("event_example")
    
    await state_manager.shutdown()
```

### State Listeners

```python
async def state_listener_example():
    container = GameStateContainer()
    await container.initialize_system()
    
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # Add state change listener
    def on_state_change(from_state: GameState, to_state: GameState):
        print(f"State changed: {from_state.value} -> {to_state.value}")
        
        if to_state == GameState.IN_COMBAT:
            print("Entering combat - prepare battle UI")
        elif to_state == GameState.IN_PUZZLE:
            print("Entering puzzle - prepare puzzle UI")
    
    listener_id = state_manager.add_state_change_listener(on_state_change)
    
    # State changes will trigger the listener
    await state_manager.transition_to(GameState.IN_GAME)
    await state_manager.transition_to(GameState.IN_COMBAT)
    await state_manager.transition_to(GameState.IN_GAME)
    
    # Remove listener when done
    state_manager.remove_state_change_listener(listener_id)
    
    await state_manager.shutdown()
```

### Save Game Management

```python
async def save_game_management():
    container = GameStateContainer()
    await container.initialize_system()
    
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # Create some game progress
    await state_manager.transition_to(GameState.IN_GAME)
    
    # Save multiple slots
    await state_manager.save_state("slot_1", {"description": "Beginning of game"})
    await state_manager.save_state("slot_2", {"description": "After first puzzle"})
    await state_manager.save_state("auto_save", {"description": "Automatic save"})
    
    # List all saves
    saves = await state_manager.list_saves()
    print("Available saves:")
    for save in saves:
        print(f"  {save['name']}: {save.get('description', 'No description')}")
    
    # Load a specific save
    success = await state_manager.load_state("slot_1")
    if success:
        print("Game loaded successfully")
        print(f"Current state: {state_manager.get_current_state()}")
    
    # Delete a save
    await state_manager.delete_save("auto_save")
    
    await state_manager.shutdown()
```

---

## 🔧 Configuration

### State Management Configuration

```yaml
# config/state_management.yaml
state:
  # Auto-save settings
  auto_save_enabled: true
  auto_save_interval: 300  # seconds
  auto_save_on_shutdown: true
  
  # Validation settings
  strict_validation: true
  validate_on_load: true
  validate_transitions: true
  
  # Persistence settings
  default_backend: "filesystem"
  save_directory: "saves/"
  backup_saves: true
  max_save_slots: 10
  
  # Serialization settings
  default_format: "compressed_json"
  compression_level: 6
  
  # Performance settings
  cache_state_data: true
  cache_ttl: 300
  max_history_size: 100
```

### DI Container Configuration

```python
# Setup state management in DI container
def setup_state_management(master_container: MasterContainer) -> GameStateContainer:
    """Setup state management system with DI integration."""
    
    # Create specialized container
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
    
    # Initialize system
    with state_container:
        # System will auto-initialize and shutdown
        pass
    
    return state_container
```

---

## 🚨 Error Handling

### Exception Types

```python
# State management exceptions
try:
    await state_manager.transition_to(GameState.IN_COMBAT)
except StateTransitionException as e:
    print(f"Transition failed: {e.from_state} -> {e.to_state}: {e.reason}")
except StateValidationException as e:
    print(f"Validation failed: {e.validation_errors}")
except StatePersistenceException as e:
    print(f"Persistence failed: {e.operation} on {e.slot_name}: {e.reason}")
except StateManagementException as e:
    print(f"General state error: {e}")
```

### Error Recovery

```python
async def error_recovery_example():
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    try:
        # Attempt risky operation
        await state_manager.load_state("potentially_corrupted_save")
    except StateCorruptionException as e:
        print(f"Save corrupted: {e.corruption_type}")
        
        # Try to recover from backup
        try:
            await state_manager.load_state("auto_backup")
            print("Recovered from backup")
        except:
            # Reset to default state
            state_manager.reset_to_default_state()
            print("Reset to default state")
    
    except StateVersionMismatchException as e:
        print(f"Version mismatch: save={e.state_version}, game={e.game_version}")
        
        # Attempt migration (if implemented)
        # await migrate_save_data(e.state_version, e.game_version)
```

---

## 📈 Performance Monitoring

### Statistics and Metrics

```python
async def performance_monitoring():
    state_manager = container.resolve(IGameStateManager)
    await state_manager.initialize()
    
    # Perform some operations
    await state_manager.transition_to(GameState.IN_GAME)
    await state_manager.save_state("perf_test")
    await state_manager.load_state("perf_test")
    
    # Get performance statistics
    stats = state_manager.get_state_statistics()
    
    print("Performance Statistics:")
    print(f"  Transitions: {stats['transition_count']}")
    print(f"  Saves: {stats['save_count']}")
    print(f"  Loads: {stats['load_count']}")
    print(f"  Average transition time: {stats['avg_transition_time_ms']:.2f}ms")
    print(f"  Average save time: {stats['avg_save_time_ms']:.2f}ms")
    print(f"  Average load time: {stats['avg_load_time_ms']:.2f}ms")
    print(f"  Memory usage: {stats['memory_usage_bytes']} bytes")
```

---

## 🔗 Integration Patterns

### Character System Integration

```python
from kaiju_guardians.characters import ICharacterFactory

async def character_integration():
    # Get both systems
    state_manager = container.resolve(IGameStateManager)
    character_factory = container.resolve(ICharacterFactory)
    
    await state_manager.initialize()
    
    # Create character and update state
    godzilla = character_factory.create_godzilla(level=5)
    
    state_data = state_manager.get_state_data()
    state_data.characters["godzilla"] = CharacterStateData(
        character_id="godzilla",
        level=godzilla.level,
        experience=godzilla.experience,
        health=godzilla.health,
        abilities=godzilla.abilities
    )
    state_data.active_character = "godzilla"
    
    await state_manager.set_state_data(state_data)
```

### Puzzle System Integration

```python
from kaiju_guardians.gameplay.puzzles import IPuzzleManager

async def puzzle_integration():
    state_manager = container.resolve(IGameStateManager)
    puzzle_manager = container.resolve(IPuzzleManager)
    
    # Listen for puzzle completion
    def on_puzzle_completed(puzzle_id: str, completion_time: float):
        state_data = state_manager.get_state_data()
        
        # Update puzzle progress
        state_data.puzzles[puzzle_id] = PuzzleStateData(
            puzzle_id=puzzle_id,
            completed=True,
            best_time=completion_time,
            attempts=state_data.puzzles.get(puzzle_id, PuzzleStateData(puzzle_id)).attempts + 1
        )
        
        if puzzle_id not in state_data.completed_puzzles:
            state_data.completed_puzzles.append(puzzle_id)
        
        # Save progress
        asyncio.create_task(state_manager.set_state_data(state_data))
        asyncio.create_task(state_manager.save_state("auto_save"))
    
    puzzle_manager.add_completion_listener(on_puzzle_completed)
```

---

## 📚 Related Documentation

- **Architecture Overview**: [`game_state_manager_architecture.md`](../architecture/game_state_manager_architecture.md)
- **Implementation Guide**: [`game_state_manager_implementation_specification.md`](../architecture/game_state_manager_implementation_specification.md)
- **Event System API**: [`event_system_api.md`](event_system_api.md)
- **DI Container API**: [`di_container_api_reference.md`](di_container_api_reference.md)
- **Configuration Provider API**: [`configuration_provider_api.md`](configuration_provider_api.md)

---

*API Reference completed on 2025-08-11 | Version 1.0.0 | Next update: As needed*