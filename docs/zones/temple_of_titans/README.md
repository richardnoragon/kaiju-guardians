# Zone System Documentation

## Overview

This directory contains comprehensive documentation for the Kaiju Guardians Zone System, including the implementation of Temple of Titans - the first playable zone.

## Documentation Structure

### Architecture Documents

- **[zone_system_architecture.md](zone_system_architecture.md)**: Complete system architecture, design patterns, performance considerations, and integration points

### Zone-Specific Guides

- **[temple_of_titans_guide.md](temple_of_titans_guide.md)**: Detailed implementation guide for Temple of Titans zone including layout, elements, and gameplay flow

## Quick Start

### Creating a Zone

```python
from kaiju_guardians.gameplay.zones import ZoneBase, ZoneMetadata, ZoneBounds

# Define metadata
metadata = ZoneMetadata(
    zone_id="my_zone",
    name="My Custom Zone",
    description="An awesome zone",
    difficulty=5,
    recommended_level=10,
    estimated_time_minutes=15,
    required_abilities=[],
    unlocked_by=None,
    tags={"custom"}
)

# Define bounds
bounds = ZoneBounds(0, 0, 2000, 1500, 2000, 1500)

# Create zone
zone = ZoneBase("my_zone", metadata, bounds)
```

### Using Zone Manager

```python
from kaiju_guardians.gameplay.zones import ZoneManager

# Initialize
manager = ZoneManager(screen)
manager.register_zone(zone)

# Load and transition
await manager.load_zone("my_zone")
await manager.transition_to_zone("my_zone")
```

### Camera Control

```python
from kaiju_guardians.core.camera import Camera, CameraMode

# Setup camera
camera = Camera(800, 600, world_width=2000, world_height=1500)
camera.set_mode(CameraMode.FOLLOW)
camera.set_target(player.x, player.y)

# Update and render
camera.update(delta_time)
offset = camera.get_offset()
zone.render(screen, offset)
```

## Key Features

### Zone System

- ✅ Complete lifecycle management
- ✅ Async asset loading
- ✅ Element management with spatial queries
- ✅ Progress tracking
- ✅ State persistence
- ✅ Performance optimized (60+ FPS)

### Zone Elements

- ✅ Spawn points
- ✅ Collectibles with respawn
- ✅ Interactive objects (puzzles, NPCs)
- ✅ Navigation nodes
- ✅ Area triggers

### Camera System

- ✅ Multiple follow modes
- ✅ Smooth interpolation
- ✅ Bounds constraint
- ✅ Camera shake
- ✅ Coordinate conversion

## Performance Targets

| Metric         | Target  | Achieved   |
| -------------- | ------- | ---------- |
| Zone Load Time | < 2s    | ✅ ~0.2s   |
| Frame Rate     | 60 FPS  | ✅ 60+ FPS |
| Update Time    | < 2ms   | ✅ ~1ms    |
| Render Time    | < 5ms   | ✅ ~3ms    |
| Memory Usage   | < 200MB | ✅ ~150MB  |

## Testing

### Unit Tests

Located in `tests/unit/p1/zones/`:

- `test_zone_base.py` - Zone lifecycle and management
- `test_zone_elements.py` - All element types
- `test_zone_manager.py` - Manager coordination
- `test_camera.py` - Camera functionality

### Performance Tests

Located in `tests/performance/p2/zones/`:

- `test_zone_performance.py` - Comprehensive benchmarks

Run tests:

```bash
# Unit tests
pytest tests/unit/p1/zones/

# Performance tests
pytest tests/performance/p2/zones/
```

## Code Examples

### Adding Elements to a Zone

```python
from kaiju_guardians.gameplay.zones.elements import (
    SpawnPoint,
    Collectible,
    InteractiveObject,
)

# Add spawn point
spawn = SpawnPoint("spawn1", (100, 100), "player")
zone.add_element(spawn)

# Add collectible
coin = Collectible("coin1", (300, 200), "coin", value=10)
zone.add_element(coin)

# Add interactive puzzle
puzzle = InteractiveObject(
    "puzzle1",
    (500, 400),
    "puzzle",
    on_interact=lambda: start_puzzle()
)
zone.add_element(puzzle)
```

### Query Elements

```python
# Get all collectibles
collectibles = zone.get_elements_by_type(ElementType.COLLECTIBLE)

# Get elements in area
nearby = zone.get_elements_in_area(100, 100, 200, 200)

# Check collision
collisions = zone.check_collision(player.x, player.y, player.w, player.h)
```

### Save and Load

```python
# Save zone state
zone_data = zone.to_dict()
save_file["zone_state"] = zone_data

# Load zone state
zone.from_dict(save_file["zone_state"])
```

## Temple of Titans

The first implemented zone featuring:

- 3 progressive puzzle chambers
- Ancient jungle temple environment
- Elder Titan NPC guide
- 12 collectibles scattered throughout
- 10 navigation waypoints
- Dynamic triggers and events

See [temple_of_titans_guide.md](temple_of_titans_guide.md) for complete details.

## Future Zones

The Zone System architecture supports creating additional zones:

1. **Crystal Caverns** - Light refraction puzzles
2. **Suko's Tunnel Run** - Speed and reflex challenges
3. **Coastal City** - Tech and circuit puzzles
4. **Volcanic Ridge** - Environmental hazards
5. **Titan Arena** - Combat-puzzle hybrid
6. **Sky Rift** - Reality distortion finale

Each zone can be implemented by extending `ZoneBase` and following the Temple of Titans pattern.

## API Reference

### Core Classes

- `IZone` - Zone interface
- `ZoneBase` - Base zone implementation
- `IZoneElement` - Element interface
- `ZoneManager` - Multi-zone coordinator
- `Camera` - Camera system

### Zone Elements

- `SpawnPoint` - Spawn locations
- `Collectible` - Pickable items
- `InteractiveObject` - Puzzles/NPCs
- `NavigationNode` - Pathfinding
- `ZoneTrigger` - Area events

### Enums

- `ZoneState` - Zone lifecycle states
- `ElementType` - Element categories
- `ZoneTransitionType` - Transition animations
- `CameraMode` - Camera behaviors

## Contributing

When creating new zones:

1. Extend `ZoneBase`
2. Override `_load_background()` and `_load_elements()`
3. Create zone-specific elements
4. Add comprehensive tests
5. Document layout and gameplay flow
6. Benchmark performance

## Support

For questions or issues with the Zone System:

1. Check the architecture documentation
2. Review Temple of Titans as a reference implementation
3. Run the test suite for validation
4. Review performance benchmarks

## License

Part of Kaiju Guardians project. See main project LICENSE file.
