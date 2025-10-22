# Save/Load System - API Reference & Usage Examples

## Quick Start

### Basic Usage

```python
from kaiju_guardians.save_system import SaveManager, SaveConfig, GameSaveData, CharacterSaveData

# 1. Initialize save manager
manager = SaveManager(SaveConfig(
    save_directory="./saves",
    max_slots=10,
))

# 2. Create save data
character = CharacterSaveData(
    character_id="godzilla",
    name="Godzilla",
    level=10,
    experience=5000,
    health=800.0,
    max_health=1000.0,
    energy=150.0,
    max_energy=200.0,
    position_x=100.0,
    position_y=200.0,
    zone_id="temple_of_titans",
)

game_state = GameSaveData(
    version="1.0.0",
    character=character,
    playtime_seconds=3600.0,
)

# 3. Save game
result = await manager.save_game(
    slot_id=1,
    data=game_state,
    description="Temple entrance",
)

if result.success:
    print(f"Saved to {result.file_path}")
else:
    print(f"Save failed: {result.error}")

# 4. Load game
result = await manager.load_game(slot_id=1)
if result.success:
    loaded_state = result.data
    print(f"Loaded character: {loaded_state.character.name}")
```

## Complete API Reference

### SaveManager

#### Constructor

```python
SaveManager(config: Optional[SaveConfig] = None)
```

Creates a new save manager with the given configuration.

**Parameters**:

- `config` (optional): SaveConfig instance. Uses defaults if None.

**Example**:

```python
# Use default configuration
manager = SaveManager()

# Custom configuration
config = SaveConfig(
    save_directory=Path("./my_saves"),
    max_slots=5,
    default_format=SaveFormat.COMPRESSED,
)
manager = SaveManager(config)
```

#### save_game()

```python
async def save_game(
    slot_id: int,
    data: ISaveData,
    description: str = "",
    progress_callback: Optional[ProgressCallback] = None,
) -> SaveResult
```

Saves game data to a specific slot.

**Parameters**:

- `slot_id`: Save slot ID (1 to max_slots)
- `data`: Game save data implementing ISaveData
- `description`: Optional save description
- `progress_callback`: Optional callback for progress updates

**Returns**: `SaveResult` with operation status

**Example**:

```python
def show_progress(progress: float, message: str):
    print(f"[{progress*100:.0f}%] {message}")

result = await manager.save_game(
    slot_id=1,
    data=game_state,
    description="Before boss fight",
    progress_callback=show_progress,
)

if result.success:
    print(f"Save completed in {result.duration_ms:.2f}ms")
    print(f"File size: {result.file_path.stat().st_size} bytes")
else:
    print(f"Error: {result.error}")
```

#### load_game()

```python
async def load_game(
    slot_id: int,
    progress_callback: Optional[ProgressCallback] = None,
) -> LoadResult
```

Loads game data from a specific slot.

**Parameters**:

- `slot_id`: Save slot ID to load from
- `progress_callback`: Optional callback for progress updates

**Returns**: `LoadResult` with loaded data or error

**Example**:

```python
result = await manager.load_game(slot_id=1)

if result.success:
    game_state = result.data
    print(f"Loaded: {game_state.character.name} Level {game_state.character.level}")
    print(f"Load completed in {result.duration_ms:.2f}ms")

    # Apply loaded state to game
    game.apply_state(game_state)
else:
    print(f"Failed to load: {result.error}")
```

#### auto_save()

```python
async def auto_save(
    data: ISaveData,
    checkpoint_name: str = "",
) -> SaveResult
```

Performs an auto-save operation.

**Parameters**:

- `data`: Game save data
- `checkpoint_name`: Optional checkpoint identifier

**Returns**: `SaveResult` with operation status

**Example**:

```python
# Periodic auto-save
if manager.should_auto_save():
    result = await manager.auto_save(game_state)
    if result.success:
        print("Auto-saved")

# Checkpoint auto-save
result = await manager.auto_save(
    game_state,
    checkpoint_name="boss_defeated",
)
```

#### delete_save()

```python
async def delete_save(slot_id: int) -> bool
```

Deletes a save file.

**Parameters**:

- `slot_id`: Save slot ID to delete

**Returns**: `True` if deletion successful

**Example**:

```python
if await manager.delete_save(slot_id=3):
    print("Save deleted successfully")
else:
    print("Failed to delete save")
```

#### get_slot_metadata()

```python
def get_slot_metadata(slot_id: int) -> Optional[SaveMetadata]
```

Gets metadata for a save slot.

**Parameters**:

- `slot_id`: Save slot ID

**Returns**: `SaveMetadata` if slot exists, `None` otherwise

**Example**:

```python
metadata = manager.get_slot_metadata(1)
if metadata:
    print(f"Character: {metadata.character_name}")
    print(f"Level: {metadata.character_level}")
    print(f"Playtime: {metadata.playtime_seconds / 3600:.1f} hours")
    print(f"Completion: {metadata.completion_percentage:.1f}%")
```

#### list_saves()

```python
def list_saves() -> List[SaveMetadata]
```

Lists all available saves, sorted by timestamp (newest first).

**Returns**: List of save metadata

**Example**:

```python
saves = manager.list_saves()
print(f"Found {len(saves)} save(s):")
for save in saves:
    print(f"  Slot {save.slot_id}: {save.character_name} - {save.description}")
```

#### get_available_slots()

```python
def get_available_slots() -> List[int]
```

Gets list of available (empty) save slots.

**Returns**: List of empty slot IDs

**Example**:

```python
available = manager.get_available_slots()
if available:
    print(f"Empty slots: {available}")
    # Use first available slot
    slot_id = available[0]
else:
    print("No empty slots available")
```

#### should_auto_save()

```python
def should_auto_save() -> bool
```

Checks if enough time has passed for an auto-save.

**Returns**: `True` if auto-save should trigger

**Example**:

```python
# In game update loop
def update(delta_time: float):
    if manager.should_auto_save():
        asyncio.create_task(manager.auto_save(get_game_state()))
```

### Data Models

#### GameSaveData

Complete game state.

```python
@dataclass
class GameSaveData:
    version: str
    character: CharacterSaveData
    zones: Dict[str, ZoneSaveData] = field(default_factory=dict)
    inventory: InventorySaveData = field(default_factory=InventorySaveData)
    settings: SettingsSaveData = field(default_factory=SettingsSaveData)
    playtime_seconds: float = 0.0
    achievements: List[str] = field(default_factory=list)
    flags: Dict[str, bool] = field(default_factory=dict)
    custom_data: Dict[str, Any] = field(default_factory=dict)
```

**Example**:

```python
game_state = GameSaveData(
    version="1.0.0",
    character=character_data,
    zones={
        "temple": ZoneSaveData(zone_id="temple", visited=True),
        "caverns": ZoneSaveData(zone_id="caverns", visited=False),
    },
    inventory=InventorySaveData(
        items={"potion": 5, "key": 1},
        currency=1000,
    ),
    playtime_seconds=7200.0,
    achievements=["first_blood", "explorer"],
    flags={"tutorial_complete": True},
)
```

#### CharacterSaveData

Player character state.

```python
@dataclass
class CharacterSaveData:
    character_id: str
    name: str
    level: int
    experience: int
    health: float
    max_health: float
    energy: float
    max_energy: float
    position_x: float
    position_y: float
    zone_id: str
    abilities: List[str] = field(default_factory=list)
    equipment: Dict[str, str] = field(default_factory=dict)
    stats: Dict[str, float] = field(default_factory=dict)
```

**Example**:

```python
character = CharacterSaveData(
    character_id="godzilla",
    name="Godzilla",
    level=25,
    experience=125000,
    health=2500.0,
    max_health=5000.0,
    energy=400.0,
    max_energy=500.0,
    position_x=1600.0,
    position_y=1200.0,
    zone_id="temple_of_titans",
    abilities=["atomic_breath", "tail_swipe", "roar"],
    equipment={
        "armor": "titan_scales",
        "accessory": "nuclear_core",
    },
    stats={
        "strength": 150.0,
        "defense": 120.0,
        "speed": 80.0,
    },
)
```

## Usage Examples

### Example 1: Basic Save/Load

```python
import asyncio
from kaiju_guardians.save_system import SaveManager, GameSaveData, CharacterSaveData

async def main():
    manager = SaveManager()

    # Create character
    character = CharacterSaveData(
        character_id="godzilla",
        name="Godzilla",
        level=1,
        experience=0,
        health=1000.0,
        max_health=1000.0,
        energy=200.0,
        max_energy=200.0,
        position_x=0.0,
        position_y=0.0,
        zone_id="start",
    )

    # Create game state
    game_state = GameSaveData(
        version="1.0.0",
        character=character,
    )

    # Save
    print("Saving game...")
    result = await manager.save_game(1, game_state, "New game")
    print(f"Save result: {'Success' if result.success else result.error}")

    # Load
    print("\nLoading game...")
    result = await manager.load_game(1)
    if result.success:
        loaded = result.data
        print(f"Loaded: {loaded.character.name} Level {loaded.character.level}")

if __name__ == "__main__":
    asyncio.run(main())
```

### Example 2: Save Menu UI

```python
class SaveMenu:
    def __init__(self, save_manager: SaveManager):
        self.manager = save_manager

    def render(self):
        """Render save slot menu."""
        saves = self.manager.list_saves()
        available = self.manager.get_available_slots()

        print("\n=== Save Game ===")

        # Show existing saves
        for save in saves:
            hours = save.playtime_seconds / 3600
            print(f"[{save.slot_id}] {save.character_name} Lv.{save.character_level}")
            print(f"    {save.zone_name} - {hours:.1f}h - {save.completion_percentage:.0f}%")
            print(f"    {save.description}")

        # Show empty slots
        for slot_id in available:
            print(f"[{slot_id}] <Empty>")

    async def save_to_slot(self, slot_id: int, game_state: GameSaveData):
        """Save game to selected slot."""
        # Check if overwriting
        existing = self.manager.get_slot_metadata(slot_id)
        if existing:
            if not self.confirm_overwrite(existing):
                return False

        # Get save description from user
        description = self.get_save_description()

        # Save with progress
        result = await self.manager.save_game(
            slot_id,
            game_state,
            description,
            progress_callback=self.show_progress,
        )

        if result.success:
            print(f"\nSaved successfully to slot {slot_id}!")
            return True
        else:
            print(f"\nSave failed: {result.error}")
            return False

    def show_progress(self, progress: float, message: str):
        """Display save progress."""
        bar_length = 30
        filled = int(bar_length * progress)
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"\r[{bar}] {message}", end="", flush=True)
```

### Example 3: Auto-Save System

```python
class AutoSaveManager:
    def __init__(self, save_manager: SaveManager):
        self.manager = save_manager
        self.enabled = True

    async def try_auto_save(self, game_state: GameSaveData) -> bool:
        """Attempt auto-save if conditions are met."""
        if not self.enabled:
            return False

        if not self.manager.should_auto_save():
            return False

        # Don't auto-save during combat or cutscenes
        if game_state.flags.get("in_combat") or game_state.flags.get("in_cutscene"):
            return False

        print("Auto-saving...")
        result = await self.manager.auto_save(game_state)

        if result.success:
            print("Auto-save complete")
            return True
        else:
            print(f"Auto-save failed: {result.error}")
            return False

    async def checkpoint_save(self, game_state: GameSaveData, checkpoint_name: str):
        """Save at a named checkpoint."""
        print(f"Checkpoint: {checkpoint_name}")
        result = await self.manager.auto_save(game_state, checkpoint_name)

        if result.success:
            print(f"Progress saved at {checkpoint_name}")
```

### Example 4: Multi-Format Comparison

```python
async def compare_formats():
    """Compare different save formats."""
    import tempfile
    from pathlib import Path

    temp_dir = Path(tempfile.mkdtemp())

    # Create test data
    character = CharacterSaveData(
        character_id="godzilla",
        name="Godzilla",
        level=50,
        experience=500000,
        health=5000.0,
        max_health=10000.0,
        energy=800.0,
        max_energy=1000.0,
        position_x=1600.0,
        position_y=1200.0,
        zone_id="temple",
    )

    game_state = GameSaveData(
        version="1.0.0",
        character=character,
        playtime_seconds=36000.0,
    )

    formats = [
        (SaveFormat.JSON, "JSON"),
        (SaveFormat.BINARY, "Binary"),
        (SaveFormat.COMPRESSED, "Compressed"),
    ]

    print("\nFormat Comparison:")
    print("-" * 60)
    print(f"{'Format':<12} {'Size (bytes)':<15} {'Save Time (ms)':<15}")
    print("-" * 60)

    for format_type, name in formats:
        config = SaveConfig(
            save_directory=temp_dir / format_type.value,
            default_format=format_type,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, game_state)

        if result.success:
            size = result.file_path.stat().st_size
            print(f"{name:<12} {size:<15} {result.duration_ms:<15.2f}")

    # Cleanup
    import shutil
    shutil.rmtree(temp_dir)

if __name__ == "__main__":
    asyncio.run(compare_formats())
```

### Example 5: Save Data Validation

```python
def validate_before_save(game_state: GameSaveData) -> bool:
    """Validate game state before saving."""
    issues = []

    # Check character
    if not game_state.character.validate():
        issues.append("Invalid character state")

    # Check playtime
    if game_state.playtime_seconds < 0:
        issues.append("Negative playtime")

    # Check zones
    for zone_id, zone in game_state.zones.items():
        if not zone.validate():
            issues.append(f"Invalid zone: {zone_id}")

    # Check inventory
    if not game_state.inventory.validate():
        issues.append("Invalid inventory")

    if issues:
        print("Validation errors:")
        for issue in issues:
            print(f"  - {issue}")
        return False

    return True

async def safe_save(manager: SaveManager, slot_id: int, game_state: GameSaveData):
    """Save with validation."""
    if not validate_before_save(game_state):
        print("Cannot save: validation failed")
        return False

    result = await manager.save_game(slot_id, game_state)
    return result.success
```

### Example 6: Save Slot Management

```python
class SaveSlotManager:
    def __init__(self, save_manager: SaveManager):
        self.manager = save_manager

    def get_next_available_slot(self) -> Optional[int]:
        """Get next available save slot."""
        available = self.manager.get_available_slots()
        return available[0] if available else None

    async def quick_save(self, game_state: GameSaveData) -> bool:
        """Quick save to next available slot or most recent."""
        saves = self.manager.list_saves()

        if saves:
            # Use most recent save slot
            slot_id = saves[0].slot_id
        else:
            # Use first slot
            slot_id = 1

        result = await self.manager.save_game(
            slot_id,
            game_state,
            description="Quick save",
        )
        return result.success

    async def rotate_auto_saves(self, game_state: GameSaveData):
        """Maintain rotating auto-saves."""
        # Auto-save system handles rotation automatically
        result = await self.manager.auto_save(game_state)
        return result.success

    def get_save_statistics(self) -> dict:
        """Get statistics about saves."""
        saves = self.manager.list_saves()
        available = self.manager.get_available_slots()

        total_playtime = sum(s.playtime_seconds for s in saves)
        avg_completion = sum(s.completion_percentage for s in saves) / len(saves) if saves else 0

        return {
            "total_saves": len(saves),
            "empty_slots": len(available),
            "total_playtime_hours": total_playtime / 3600,
            "average_completion": avg_completion,
        }
```

## Error Handling Examples

### Handle Save Errors

```python
async def robust_save(manager: SaveManager, slot_id: int, game_state: GameSaveData):
    """Save with comprehensive error handling."""
    try:
        result = await manager.save_game(slot_id, game_state)

        if result.success:
            print(f"Save successful ({result.duration_ms:.0f}ms)")
            return True
        else:
            # Handle specific errors
            if "Invalid slot" in result.error:
                print("Please choose a valid slot number")
            elif "No space" in result.error:
                print("Disk full - please free up space")
            elif "validation failed" in result.error:
                print("Game state is invalid - please report this bug")
            else:
                print(f"Save failed: {result.error}")

            # Try auto-save as fallback
            print("Attempting auto-save as backup...")
            backup_result = await manager.auto_save(game_state)
            if backup_result.success:
                print("Backup auto-save successful")

            return False

    except Exception as e:
        print(f"Unexpected error: {e}")
        return False
```

### Handle Load Errors

```python
async def robust_load(manager: SaveManager, slot_id: int) -> Optional[GameSaveData]:
    """Load with error handling."""
    try:
        result = await manager.load_game(slot_id)

        if result.success:
            return result.data
        else:
            if "empty" in result.error.lower():
                print("Save slot is empty")
            elif "corrupted" in result.error.lower() or "deserialize" in result.error.lower():
                print("Save file is corrupted")
                # Try to restore from backup
                # (implementation would check backup directory)
            else:
                print(f"Load failed: {result.error}")

            return None

    except Exception as e:
        print(f"Unexpected error: {e}")
        return None
```

## Best Practices

1. **Always validate data before saving**
2. **Handle errors gracefully and provide user feedback**
3. **Use auto-save for important progress**
4. **Don't block the game loop - use async operations**
5. **Provide progress feedback for large saves**
6. **Test save/load in different scenarios**
7. **Keep save data version up to date**
8. **Use compressed format for production**
9. **Clean up old saves periodically**
10. **Backup important saves**

## See Also

- [Architecture Documentation](architecture.md)
- [Migration Guide](migration_guide.md)
- [Performance Benchmarks](../../../tests/performance/p1/save_system/)
