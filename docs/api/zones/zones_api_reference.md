# Zones 2-7 API Reference

## Overview

This document provides a complete API reference for all newly implemented zones (Crystal Caverns, Suko's Tunnel Run, Coastal City, Volcanic Ridge, Titan Arena, and Sky Rift).

## Common Zone Interface

All zones inherit from `ZoneBase` and implement the `IZone` interface.

### Core Methods

#### `__init__(zone_id: str, name: str, difficulty: int)`

Initializes a zone with basic metadata.

**Parameters:**

- `zone_id` (str): Unique zone identifier
- `name` (str): Display name for the zone
- `difficulty` (int): Difficulty rating 1-8

**Example:**

```python
zone = CrystalCaverns("crystal_caverns", "Crystal Caverns", 4)
```

#### `async load() -> None`

Asynchronously loads zone resources including background and elements.

**Raises:**

- `Exception`: If loading fails

**Example:**

```python
await zone.load()
```

#### `is_zone_complete() -> bool`

Checks if zone completion criteria are met.

**Returns:**

- `bool`: True if zone is complete, False otherwise

**Example:**

```python
if zone.is_zone_complete():
    print("Zone completed!")
```

#### `get_completion_percentage() -> float`

Calculates overall zone completion percentage.

**Returns:**

- `float`: Percentage (0.0-100.0)

**Example:**

```python
progress = zone.get_completion_percentage()
print(f"Progress: {progress:.1f}%")
```

#### `to_dict() -> dict`

Serializes zone state to dictionary format.

**Returns:**

- `dict`: Complete zone state

**Example:**

```python
state = zone.to_dict()
save_to_file(state)
```

#### `from_dict(data: dict) -> None`

Restores zone state from dictionary.

**Parameters:**

- `data` (dict): Serialized zone state

**Example:**

```python
state = load_from_file()
zone.from_dict(state)
```

---

## Zone 2: Crystal Caverns

### Class: `CrystalCaverns`

**Module:** `kaiju_guardians.gameplay.zones.crystal_caverns`

**Inheritance:** `ZoneBase` → `CrystalCaverns`

### Properties

```python
zone_id: str = "crystal_caverns"
name: str = "Crystal Caverns"
difficulty: int = 4
width: int = 3600
height: int = 2800
required_abilities: List[str] = ["light_manipulation"]
unlocked_by: str = "temple_of_titans"
```

### Unique Methods

#### `_create_light_puzzle(puzzle_id: str, x: int, y: int, difficulty: str) -> Dict`

Creates a light-based puzzle element.

**Parameters:**

- `puzzle_id` (str): Unique puzzle identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `difficulty` (str): "easy", "medium", "hard", or "expert"

**Returns:**

- `Dict`: Puzzle element data

**Example:**

```python
puzzle = zone._create_light_puzzle("mirror_chamber", 800, 600, "easy")
```

### Progress Tracking

```python
_progress = {
    "puzzles_completed": [],      # List[str]
    "collectibles_found": [],     # List[str]
    "npcs_met": [],               # List[str]
    "secrets_discovered": [],     # List[str]
    "time_spent": 0.0,            # float
    "visits": 0                   # int
}
```

### Completion Logic

**Criteria:**

- Minimum 3 of 4 puzzles completed
- Optional: All collectibles and secrets

**Weights:**

- Puzzles: 60%
- Collectibles: 30%
- Secrets: 10%

---

## Zone 3: Suko's Tunnel Run

### Class: `SukosTunnelRun`

**Module:** `kaiju_guardians.gameplay.zones.sukos_tunnel_run`

**Inheritance:** `ZoneBase` → `SukosTunnelRun`

### Properties

```python
zone_id: str = "sukos_tunnel_run"
name: str = "Suko's Tunnel Run"
difficulty: int = 5
width: int = 4800
height: int = 2400
required_abilities: List[str] = ["speed_boost", "quick_dodge"]
unlocked_by: str = "crystal_caverns"
```

### Unique Methods

#### `_create_time_trial(trial_id: str, x: int, y: int, target_time: float) -> Dict`

Creates a timed challenge element.

**Parameters:**

- `trial_id` (str): Unique trial identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `target_time` (float): Target completion time in seconds

**Returns:**

- `Dict`: Time trial element data

**Example:**

```python
trial = zone._create_time_trial("sprint_trial", 400, 1200, 15.0)
```

#### `_create_obstacle(obstacle_id: str, x: int, y: int) -> Dict`

Creates a moving obstacle element.

**Parameters:**

- `obstacle_id` (str): Unique obstacle identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate

**Returns:**

- `Dict`: Obstacle element data

### Progress Tracking

```python
_progress = {
    "trials_completed": [],       # List[str]
    "collectibles_found": [],     # List[str]
    "best_times": {},             # Dict[str, float]
    "total_distance": 0.0,        # float
    "crashes": 0,                 # int
    "perfect_runs": 0             # int
}
```

### Completion Logic

**Criteria:**

- Minimum 3 of 4 time trials completed
- Optional: Beat target times for medals

---

## Zone 4: Coastal City

### Class: `CoastalCity`

**Module:** `kaiju_guardians.gameplay.zones.coastal_city`

**Inheritance:** `ZoneBase` → `CoastalCity`

### Properties

```python
zone_id: str = "coastal_city"
name: str = "Coastal City"
difficulty: int = 5
width: int = 4000
height: int = 3000
required_abilities: List[str] = ["tech_interface", "circuit_manipulation"]
unlocked_by: str = "sukos_tunnel_run"
```

### Unique Methods

#### `_create_circuit_puzzle(puzzle_id: str, x: int, y: int, difficulty: str) -> Dict`

Creates a circuit-based puzzle element.

**Parameters:**

- `puzzle_id` (str): Unique puzzle identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `difficulty` (str): "easy", "medium", "hard", or "expert"

**Returns:**

- `Dict`: Circuit puzzle element data

**Example:**

```python
puzzle = zone._create_circuit_puzzle("power_grid", 800, 1200, "medium")
```

---

## Zone 5: Volcanic Ridge

### Class: `VolcanicRidge`

**Module:** `kaiju_guardians.gameplay.zones.volcanic_ridge`

**Inheritance:** `ZoneBase` → `VolcanicRidge`

### Properties

```python
zone_id: str = "volcanic_ridge"
name: str = "Volcanic Ridge"
difficulty: int = 6
width: int = 3800
height: int = 3200
required_abilities: List[str] = ["heat_resistance", "lava_navigation"]
unlocked_by: str = "coastal_city"
```

### Unique Methods

#### `_create_heat_puzzle(puzzle_id: str, x: int, y: int, difficulty: str) -> Dict`

Creates a heat-based puzzle element.

**Parameters:**

- `puzzle_id` (str): Unique puzzle identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `difficulty` (str): "easy", "medium", "hard", or "expert"

**Returns:**

- `Dict`: Heat puzzle element data

### Environmental Hazards

```python
# Lava flow areas
lava_zones = [(x, y, width, height), ...]

# Heat damage over time
heat_damage_rate = 5  # HP per second

# Rock fall timers
rock_fall_interval = 3.0  # seconds
```

---

## Zone 6: Titan Arena

### Class: `TitanArena`

**Module:** `kaiju_guardians.gameplay.zones.titan_arena`

**Inheritance:** `ZoneBase` → `TitanArena`

### Properties

```python
zone_id: str = "titan_arena"
name: str = "Titan Arena"
difficulty: int = 7
width: int = 3600
height: int = 3600
required_abilities: List[str] = ["combat_mastery", "tactical_analysis"]
unlocked_by: str = "volcanic_ridge"
```

### Unique Methods

#### `_create_arena_challenge(challenge_id: str, x: int, y: int, challenge_type: str) -> Dict`

Creates an arena combat challenge.

**Parameters:**

- `challenge_id` (str): Unique challenge identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `challenge_type` (str): "tactical", "speed", "endurance", or "mastery"

**Returns:**

- `Dict`: Arena challenge element data

#### `_create_boss_encounter(boss_id: str, x: int, y: int, boss_name: str) -> Dict`

Creates a boss encounter element.

**Parameters:**

- `boss_id` (str): Unique boss identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `boss_name` (str): Display name for boss

**Returns:**

- `Dict`: Boss encounter element data

### Progress Tracking

```python
_progress = {
    "challenges_completed": [],   # List[str]
    "bosses_defeated": [],        # List[str]
    "combat_score": 0,            # int
    "perfect_wins": 0,            # int
    "items_collected": []         # List[str]
}
```

### Completion Logic

**Criteria:**

- Minimum 3 of 4 arena challenges completed
- Minimum 2 of 3 bosses defeated
- Both criteria must be met

---

## Zone 7: Sky Rift

### Class: `SkyRift`

**Module:** `kaiju_guardians.gameplay.zones.sky_rift`

**Inheritance:** `ZoneBase` → `SkyRift`

### Properties

```python
zone_id: str = "sky_rift"
name: str = "Sky Rift"
difficulty: int = 8
width: int = 4400
height: int = 4000
required_abilities: List[str] = ["reality_shift", "dimensional_travel", "all_mastery"]
unlocked_by: str = "titan_arena"
```

### Unique Methods

#### `_create_dimensional_puzzle(puzzle_id: str, x: int, y: int, difficulty: str) -> Dict`

Creates a dimensional/reality puzzle.

**Parameters:**

- `puzzle_id` (str): Unique puzzle identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `difficulty` (str): "easy", "medium", "hard", "expert", or "master"

**Returns:**

- `Dict`: Dimensional puzzle element data

#### `_create_rift_stabilizer(rift_id: str, x: int, y: int, direction: str) -> Dict`

Creates a dimensional rift stabilizer.

**Parameters:**

- `rift_id` (str): Unique rift identifier
- `x` (int): X coordinate
- `y` (int): Y coordinate
- `direction` (str): "north", "east", "south", or "west"

**Returns:**

- `Dict`: Rift stabilizer element data

### Progress Tracking

```python
_progress = {
    "puzzles_completed": [],      # List[str]
    "rifts_stabilized": [],       # List[str]
    "final_boss_defeated": False, # bool
    "collectibles_found": [],     # List[str]
    "reality_shifts": 0,          # int
    "dimensional_jumps": 0        # int
}
```

### Completion Logic

**Criteria:**

- Minimum 4 of 5 dimensional puzzles completed
- Minimum 3 of 4 rifts stabilized
- Final Titan boss defeated
- All three criteria must be met

---

## Usage Examples

### Loading Multiple Zones

```python
from kaiju_guardians.gameplay.zones import (
    CrystalCaverns,
    SukosTunnelRun,
    CoastalCity,
    VolcanicRidge,
    TitanArena,
    SkyRift
)

async def load_all_zones():
    zones = [
        CrystalCaverns(),
        SukosTunnelRun(),
        CoastalCity(),
        VolcanicRidge(),
        TitanArena(),
        SkyRift()
    ]

    for zone in zones:
        await zone.load()
        print(f"Loaded: {zone.name}")
```

### Checking Progression

```python
def check_zone_progress(zone):
    completion = zone.get_completion_percentage()
    is_complete = zone.is_zone_complete()

    print(f"{zone.name}:")
    print(f"  Progress: {completion:.1f}%")
    print(f"  Complete: {'Yes' if is_complete else 'No'}")

    if hasattr(zone, '_progress'):
        progress = zone._progress
        print(f"  Details: {progress}")
```

### Save/Load Zone State

```python
import json

# Save zone state
def save_zone(zone, filename):
    state = zone.to_dict()
    with open(filename, 'w') as f:
        json.dump(state, f, indent=2)

# Load zone state
def load_zone(zone, filename):
    with open(filename, 'r') as f:
        state = json.load(f)
    zone.from_dict(state)
```

### Zone Manager Integration

```python
class ZoneManager:
    def __init__(self):
        self.zones = {}
        self.current_zone = None

    async def register_zone(self, zone):
        await zone.load()
        self.zones[zone.zone_id] = zone

    def transition_to(self, zone_id: str):
        if zone_id in self.zones:
            self.current_zone = self.zones[zone_id]
            return True
        return False

    def get_unlocked_zones(self):
        unlocked = []
        for zone_id, zone in self.zones.items():
            if self._is_unlocked(zone):
                unlocked.append(zone_id)
        return unlocked

    def _is_unlocked(self, zone):
        if not zone.unlocked_by:
            return True
        prerequisite = self.zones.get(zone.unlocked_by)
        return prerequisite and prerequisite.is_zone_complete()
```

---

## Performance Guidelines

### Loading Times

- Target: < 2 seconds per zone
- Async loading recommended
- Preload adjacent zones for seamless transitions

### Memory Management

- Unload inactive zone resources
- Keep only current + adjacent zones in memory
- Target: < 200MB per zone

### Update Loop Optimization

- Zone updates should be < 5ms per frame
- Use spatial partitioning for large zones
- Batch similar operations

---

## Testing Integration

All zones include comprehensive test coverage:

### Unit Tests

- `tests/unit/p1/zones/test_zones_2_7.py`
- 80+ test cases covering all zones

### Integration Tests

- `tests/integration/p1/zones/test_zones_integration.py`
- 40+ scenarios covering transitions, persistence, performance

### Test Categories

1. Initialization tests
2. Loading tests
3. Element creation tests
4. Completion tracking tests
5. Serialization tests
6. Transition tests
7. Performance benchmarks

---

## Error Handling

### Common Exceptions

```python
class ZoneLoadError(Exception):
    """Raised when zone loading fails"""
    pass

class ZoneStateError(Exception):
    """Raised when zone state is invalid"""
    pass

class ZoneTransitionError(Exception):
    """Raised when zone transition fails"""
    pass
```

### Best Practices

```python
# Always use try-except for loading
try:
    await zone.load()
except ZoneLoadError as e:
    logger.error(f"Failed to load {zone.name}: {e}")
    # Fallback logic

# Validate state before transitions
if not zone.is_zone_complete():
    # Handle incomplete zone
    pass
```

---

## Version History

- **v1.0.0** (2025-01-17): Initial release of zones 2-7
  - Crystal Caverns
  - Suko's Tunnel Run
  - Coastal City
  - Volcanic Ridge
  - Titan Arena
  - Sky Rift
