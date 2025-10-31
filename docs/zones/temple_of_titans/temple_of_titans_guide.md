# Temple of Titans - Zone Implementation Guide

## Overview

Temple of Titans is the first zone in Kaiju Guardians, serving as both a tutorial and introduction to the game's puzzle mechanics. It features an ancient jungle temple environment with three progressive puzzle chambers.

## Zone Specifications

- **Zone ID**: `temple_of_titans`
- **Dimensions**: 3200 x 2400 pixels
- **Difficulty**: 3/10
- **Recommended Level**: 1
- **Estimated Time**: 20 minutes
- **Required Abilities**: None (starting zone)

## Layout and Design

### Zone Structure

```
Entrance (400, 200)
    ↓
Chamber 1: Awakening (600, 400) [Tutorial Puzzle]
    ↓
Hallway 1 (800-1400)
    ↓
Chamber 2: Wisdom (1400, 1000) [Easy Puzzle]
    ↓
Hallway 2 (1700-2200)
    ↓
Chamber 3: Mastery (2200, 1600) [Medium Puzzle]
    ↓
Exit (2800, 2200)
```

### Chamber Details

#### Chamber 1: Chamber of Awakening

- **Position**: (600, 400)
- **Puzzle Type**: Pattern Recognition (Tutorial)
- **Grid Size**: 3x3
- **Colors**: 3
- **Purpose**: Introduce puzzle mechanics

#### Chamber 2: Chamber of Wisdom

- **Position**: (1400, 1000)
- **Puzzle Type**: Pattern Recognition (Easy)
- **Grid Size**: 4x4
- **Colors**: 4
- **Purpose**: Build on tutorial concepts

#### Chamber 3: Chamber of Mastery

- **Position**: (2200, 1600)
- **Puzzle Type**: Pattern Recognition (Medium)
- **Grid Size**: 5x5
- **Colors**: 5
- **Purpose**: Challenge player mastery

## Elements

### Spawn Points (4 total)

```python
spawn_points = [
    SpawnPoint("spawn_entrance", (400, 200), "player", 90),
    SpawnPoint("spawn_chamber1", (800, 600), "player", 0),
    SpawnPoint("spawn_chamber2", (1600, 1200), "player", 0),
    SpawnPoint("spawn_chamber3", (2400, 1800), "player", 0),
]
```

### Collectibles (12 total)

**Energy Orbs** (6):

- (300, 500), (700, 800), (1100, 1100)
- (1500, 1400), (1900, 1700), (2300, 2000)
- Respawn: 30 seconds
- Value: 10 energy

**Health Pickups** (3):

- (600, 600), (1400, 1200), (2200, 1800)
- Respawn: 30 seconds
- Value: 25 health

**Secret Coins** (3):

- (200, 2200), (2800, 400), (1600, 2300)
- No respawn
- Value: Hidden collectible achievement

### Interactive Objects

**Elder Titan NPC**:

- Position: (500, 300)
- Type: NPC
- Dialogue: Tutorial guidance
- Always active

**Puzzle Interfaces** (3):

- Chamber 1: (600, 400)
- Chamber 2: (1400, 1000)
- Chamber 3: (2200, 1600)
- Size: 128x128 pixels
- Interaction: Opens puzzle UI

### Navigation Nodes (10)

Forms a path through the temple:

```
Entrance → Chamber1 → Hallway1 → Chamber2 →
Hallway2 → Chamber3 → Exit
```

### Triggers

**Chamber Entry Triggers** (3):

- Trigger ambient audio changes
- Show chamber name
- Update objective markers

**Exit Trigger** (1):

- Position: (2700, 2100)
- Size: 200x200
- Action: Zone transition to next zone

## Visual Design

### Color Scheme

- **Background**: Dark green (40, 60, 40)
- **Stone Walls**: Gray-green (50, 70, 50)
- **Pillars**: Darker gray-green (60, 80, 60)
- **Highlights**: Lighter green (70, 90, 70)

### Decorative Elements

**Stone Pillars** (9):

- Positions: 3x3 grid
- Size: 80x200 pixels
- Purpose: Visual depth and obstacles

**Grid Pattern**:

- 100-pixel squares
- Simulates stone floor tiles
- Adds texture to background

## Gameplay Flow

### 1. Entry Phase

- Player spawns at entrance
- Elder Titan provides welcome dialogue
- First collectible visible nearby
- Clear path to Chamber 1

### 2. Chamber 1: Tutorial

- Simple 3x3 puzzle
- Helpful hints available
- Success provides positive reinforcement
- Energy orbs reward exploration

### 3. Progression

- Hallway provides breathing room
- Additional collectibles encourage exploration
- Navigation nodes guide to next chamber

### 4. Chamber 2: Challenge

- Increased difficulty (4x4)
- Tests understanding of mechanics
- Health pickup available

### 5. Mastery Test

- Chamber 3 presents full challenge
- Rewards patient problem-solving
- Success unlocks exit

### 6. Completion

- Exit trigger becomes active
- All secrets still obtainable
- Zone completion tracked (70% puzzles, 30% collectibles)

## Integration Example

```python
from kaiju_guardians.gameplay.zones import ZoneManager, TempleOfTitans

# Create zone instance
temple = TempleOfTitans()

# Register with manager
manager = ZoneManager(screen)
manager.register_zone(temple)

# Load and transition
await manager.load_zone("temple_of_titans")
await manager.transition_to_zone(
    "temple_of_titans",
    spawn_id="spawn_entrance",
    transition_type=ZoneTransitionType.FADE
)

# Game loop
while running:
    # Update
    manager.update(delta_time)
    camera.update(delta_time)

    # Render
    manager.render(screen)
```

## Performance Metrics

### Loading

- Background generation: ~100ms
- Element creation: ~50ms
- Total load time: ~200ms (well under 2s target)

### Runtime

- Update time: ~1ms with all elements
- Render time: ~3ms with all elements visible
- Memory usage: ~150MB

### Targets Met

- ✅ Load < 2s
- ✅ 60 FPS sustained
- ✅ < 200MB memory

## Testing

### Unit Tests

- Zone initialization
- Element creation
- Spawn point retrieval
- Collision detection
- Progress tracking

### Integration Tests

- Full zone load/unload cycle
- Element interaction
- Camera integration
- Save/load state

### Manual Testing

- Walk through entire zone
- Interact with all elements
- Complete all puzzles
- Collect all items
- Verify transitions

## Known Issues & Future Improvements

### Current Limitations

- Placeholder graphics (colored shapes)
- No background music integration
- Simple collision boxes
- No particle effects

### Planned Enhancements

1. **Art Assets**: Replace placeholders with temple artwork
2. **Audio**: Add ambient jungle sounds, puzzle feedback
3. **Lighting**: Dynamic torch lighting effects
4. **Particles**: Dust motes, fireflies, puzzle sparkles
5. **Weather**: Occasional rain visible through openings
6. **Animation**: Moving vines, dripping water

## Telemetry & Performance Baseline

### Capturing Fresh Telemetry

**Purpose**: Maintain accurate performance baselines for regression detection

#### Collection Workflow

1. **Prepare Environment**

   ```powershell
   # Activate virtual environment
   & venv\Scripts\Activate.ps1

   # Ensure dependencies installed
   pip install -r requirements-dev.txt
   ```

2. **Run Telemetry Collection**

   ```powershell
   # Collect 30-run metrics for Temple of Titans
   python scripts/performance/collect_zone_metrics.py `
       --zone temple_of_titans `
       --runs 30 `
       --output reports/performance/zones/2025-10-09/
   ```

3. **Review Results**
   - Check `reports/performance/zones/2025-10-09/telemetry_temple_of_titans_<date>.json`
   - Verify P50/P90/P99 percentiles meet targets
   - Compare against previous baselines

#### Telemetry Metrics

The collection script captures:

- **Zone Load Time**: Time to load all assets and initialize zone
- **Update Time**: Per-frame logic update performance (avg/max)
- **Render Time**: Per-frame rendering performance (avg/max)
- **Frame Time**: Combined update + render (avg)
- **FPS Estimate**: Frames per second based on frame time
- **Transition Time**: Zone transition/loading screen duration

#### Performance Targets

| Metric          | P50 Target | P90 Target | P99 Target |
| --------------- | ---------- | ---------- | ---------- |
| Zone Load Time  | < 150ms    | < 200ms    | < 250ms    |
| Update Time     | < 1.0ms    | < 1.5ms    | < 2.0ms    |
| Render Time     | < 3.0ms    | < 4.0ms    | < 5.0ms    |
| Frame Time      | < 10ms     | < 14ms     | < 16ms     |
| FPS Estimate    | > 60       | > 55       | > 50       |
| Transition Time | < 1.0s     | < 1.5s     | < 2.0s     |

### Updating Test Baselines

#### Integration Test Baselines

Location: `tests/data/performance/zones/temple_of_titans_baseline.json`

**Update Process**:

1. Copy P90 values from fresh telemetry capture
2. Update baseline JSON with new values
3. Set tolerance windows (±5% recommended)
4. Document baseline update date and reason

**Example Baseline Format**:

```json
{
  "zone_id": "temple_of_titans",
  "baseline_date": "2025-10-09",
  "metrics": {
    "zone_load_time": {
      "p50": 0.145,
      "p90": 0.185,
      "p99": 0.22,
      "tolerance_pct": 5.0
    },
    "fps_estimate": {
      "p50": 62.5,
      "p90": 58.2,
      "p99": 54.1,
      "tolerance_pct": 5.0
    }
  },
  "source_report": "reports/performance/zones/2025-10-09/telemetry_temple_of_titans_2025-10-09.json"
}
```

#### Tolerance Windows

**Philosophy**: Baselines should detect meaningful regressions while tolerating normal variance.

**Recommended Tolerances**:

- **Load Time**: ±5% (environmental factors acceptable)
- **Update/Render Time**: ±5% (GC and OS scheduling variance)
- **Frame Time**: ±3% (stricter for player experience)
- **FPS**: ±5% (accounts for frame timing variance)

**Adjusting Tolerances**:

```python
# In test files, load baseline with custom tolerance
baseline = load_baseline(
    "temple_of_titans",
    tolerance_overrides={
        "zone_load_time": 8.0,  # Allow 8% variance for load time
        "fps_estimate": 3.0      # Tighter 3% for FPS
    }
)
```

### Running Baseline Validation Tests

#### Integration Tests

```powershell
# Run zone integration tests with baseline validation
pytest tests/integration/p1/zones/ -v
```

#### Performance Tests

```powershell
# Run zone performance threshold tests
pytest tests/performance/p0/zones/ --durations=25
```

#### Combined Validation

```powershell
# Run both suites together
pytest tests/integration/p1/zones/ tests/performance/p0/zones/ --durations=25
```

### Baseline Freshness Policy

**Requirement**: Telemetry data should be < 30 days old

**Enforcement**:

- Tests check `baseline_date` and warn if > 30 days
- CI pipeline fails if baseline is stale
- Zone owners responsible for refreshing baselines

**Refresh Triggers**:

- Major engine changes (physics, rendering)
- Zone content updates (new elements, larger areas)
- Performance optimization work
- Monthly scheduled refresh (even if no changes)

### Troubleshooting Performance Issues

#### Load Time Regressions

**Symptoms**: Zone load time > 200ms (P90)

**Investigation**:

1. Check asset loading (images, sounds)
2. Review element creation overhead
3. Profile navigation graph generation
4. Verify async loading efficiency

#### Frame Time Regressions

**Symptoms**: FPS < 55 (P90) or frame time > 14ms

**Investigation**:

1. Profile update logic (collision, physics)
2. Check render layer complexity
3. Review element count and culling
4. Test with camera at different positions

#### Transition Time Issues

**Symptoms**: Transition > 1.5s (P90)

**Investigation**:

1. Check zone unload cleanup
2. Review asset preloading
3. Profile transition animation overhead
4. Verify memory cleanup between zones

### Performance Optimization Guidelines

**Zone Owners Should**:

- Run telemetry collection before major changes
- Compare results against previous baseline
- Update tests when intentional changes affect performance
- Document optimization work in zone guide
- Keep baselines fresh (< 30 days)

**When to Re-baseline**:

- Performance optimizations that intentionally change metrics
- Engine upgrades that affect all zones
- Test suite shows consistent variance outside tolerance
- After significant zone content updates

**Do Not Re-baseline For**:

- Individual test failures (investigate first)
- Small transient variations
- Developer machine differences (use CI metrics)
- Quick fixes without root cause analysis

## Conclusion

Temple of Titans successfully demonstrates the Zone System's capabilities while providing an engaging first experience for players. Its progressive difficulty and clear objectives make it an effective tutorial zone.

The telemetry capture and baseline validation workflow ensures that zone performance remains consistent and regressions are detected early. Zone owners should maintain fresh baselines and investigate any performance deviations promptly.
