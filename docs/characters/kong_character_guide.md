# Kong Character Implementation Guide

## Overview

Kong - The Primal Guardian is a fully implemented character in the Kaiju Guardians: Earth's Protectors game. This guide provides comprehensive documentation for Kong's mechanics, abilities, integration points, and usage patterns.

## Character Profile

### Basic Information
- **Name**: Kong
- **Title**: The Primal Guardian
- **Role**: Agile Brawler/Mobility Specialist
- **Elemental Affinity**: Thunder/Lightning
- **Combat Style**: Melee Brawler & Environmental Interaction
- **Size Category**: Large (smaller than Godzilla, more agile)

### Base Statistics
```python
# Level 1 Base Stats
max_health: 650.0      # Lower than Godzilla but higher mobility
max_energy: 250.0      # Higher energy pool for abilities
attack_power: 75.0     # Strong melee damage
defense: 55.0          # Moderate defense, relies on mobility
speed: 70.0            # Significantly faster than Godzilla
```

### Movement Types
- **Walk**: Standard ground movement
- **Run**: Faster ground movement with higher energy cost
- **Climb**: Vertical movement on climbable surfaces
- **Jump**: Enhanced jumping with greater distance
- **Swing**: Environmental traversal using objects

## Signature Abilities

### 1. Barrel Throw
**Type**: Active Ranged Attack  
**Cooldown**: 4.0 seconds  
**Energy Cost**: 25  
**Range**: 12.0 units  
**Damage**: 75.0 (physical)

```python
# Usage Example
success = kong.use_ability("barrel_throw", 
    direction=(1.0, 0.0),
    force=1.0,
    targets_hit=[
        {"enemy": target1, "direct_hit": True},
        {"enemy": target2, "direct_hit": False}
    ]
)
```

**Mechanics**:
- Physics-based projectile with bouncing
- Direct hits deal full damage, area hits deal 70% damage
- Can bounce up to 2+ times (increases with upgrade level)
- Applies knockback to direct hit targets
- Area damage radius: 3.0 units

### 2. Thunder Fist
**Type**: Active Melee Attack  
**Cooldown**: 6.0 seconds  
**Energy Cost**: 35  
**Range**: 4.0 units  
**Damage**: 90.0 (thunder)

```python
# Usage Example
success = kong.use_ability("thunder_fist",
    target=primary_enemy,
    chain_targets=[enemy2, enemy3]
)
```

**Mechanics**:
- Lightning-enhanced melee attack
- Chains to nearby enemies (2+ targets with upgrades)
- Chain damage reduces by 30% per jump
- Applies stun effect to primary target
- Stun duration: 1.0 + (upgrade_level * 0.2) seconds

### 3. Climbing Leap
**Type**: Active Mobility  
**Cooldown**: 8.0 seconds  
**Energy Cost**: 20  
**Range**: 15.0 units  
**Duration**: 2.0 seconds

```python
# Usage Example
success = kong.use_ability("climbing_leap",
    target_position=(50.0, 100.0),
    climbable_surfaces=[wall1, cliff2]
)
```

**Mechanics**:
- Enhanced mobility and environmental traversal
- Can climb surfaces during movement
- Immune to ground effects during leap
- Movement speed multiplier: 2.0 + (upgrade_level * 0.3)
- Integrates with physics system for trajectory calculation

### 4. Primal Rage (Ultimate)
**Type**: Ultimate Self-Buff  
**Cooldown**: 50.0 seconds  
**Energy Cost**: 75  
**Duration**: 10.0 seconds

```python
# Usage Example
success = kong.use_ability("primal_rage")
```

**Mechanics**:
- Speed multiplier: 1.8x
- Attack multiplier: 1.4x
- Cooldown reduction: 50%
- Enhanced mobility and thunder infusion
- 20% damage reduction during rage

### 5. Environmental Awareness (Passive)
**Type**: Passive Enhancement  
**Always Active**

```python
# Check interaction capability
can_interact = kong.interact_with_environment("barrel_001")
nearby_objects = kong.get_ability("environmental_awareness").get_nearby_interactables(kong.position)
```

**Mechanics**:
- Interaction range bonus: +2.0 units
- Climbing speed bonus: 1.5x
- Platform detection and interaction
- Enhanced environmental object interaction

## Environmental Interactions

### Climbable Surfaces
Kong can climb various surface types:
```python
climbable_types = ["wall", "cliff", "tree", "building", "ladder"]

# Check if surface is climbable
if kong.can_climb_surface(surface):
    kong.interact_with_environment(surface.id)
```

### Interactive Objects
- **Barrels**: Pick up for throwing ammunition
- **Platforms**: Jump to elevated positions
- **Ladders**: Vertical climbing assistance
- **Swing Points**: Environmental traversal

## Combat Mechanics

### Damage Resistances
```python
# Thunder Resistance: 70%
thunder_damage = base_damage * 0.3

# Fire/Heat Vulnerability: +20%
fire_damage = base_damage * 1.2

# Primal Rage Damage Reduction: 20%
if primal_rage_active:
    damage = base_damage * 0.8
```

### Synergy System
Kong has special synergies with other characters:

```python
def calculate_synergy_bonus(self, other_characters):
    synergy_bonus = 1.0
    
    for character in other_characters:
        affinity = character.get_elemental_affinity()
        
        # Titan Bond with Godzilla (atomic affinity)
        if affinity == "atomic":
            synergy_bonus += 0.15  # 15% damage bonus
        
        # Thunder synergy
        elif affinity == "thunder":
            synergy_bonus += 0.10  # 10% speed bonus
        
        # Agile character synergy
        if "agile" in character.get_combat_style().lower():
            synergy_bonus += 0.08  # 8% cooldown reduction
    
    return min(synergy_bonus, 1.5)  # Cap at 50% bonus
```

## Integration Points

### Event System Integration
Kong integrates with the event system for all actions:

```python
# Character events dispatched
- character.spawned
- character.moved
- character.ability_used
- character.health_changed
- character.state_changed
- character.level_up

# Kong-specific events
- kong.barrel_thrown
- kong.thunder_fist_activated
- kong.climbing_leap_started
- kong.primal_rage_activated
- kong.environmental_interaction
```

### Physics System Integration
```python
# Movement physics
physics_system.move_character(kong, target_position, MovementType.CLIMB)

# Leap trajectory calculation
physics_system.initiate_leap(kong, start_pos, end_pos, climbable_surfaces)

# Collision detection
collision_system.check_environmental_interactions(kong)
```

### Animation System Integration
```python
# Animation triggers
animation_system.play_animation(kong, "kong_barrel_throw")
animation_system.play_animation(kong, "kong_thunder_fist")
animation_system.play_animation(kong, "kong_climbing_leap")
animation_system.play_animation(kong, "kong_primal_rage")
```

### Audio System Integration
```python
# Sound effects
audio_system.play_sound("barrel_throw_impact")
audio_system.play_sound("thunder_crack_punch")
audio_system.play_sound("kong_roar_leap")
audio_system.play_sound("kong_primal_roar")
```

## Factory Creation

### Using KaijuFactory
```python
from kaiju_guardians.characters.factories.kaiju_factory import KaijuFactory
from kaiju_guardians.characters.base.character_stats import Position

factory = KaijuFactory()

# Create Kong with default settings
kong = factory.create_kong()

# Create Kong with custom configuration
kong = factory.create_kong(
    character_id="kong_player_1",
    level=10,
    position=Position(100.0, 200.0),
    abilities=["barrel_throw", "thunder_fist", "climbing_leap", "primal_rage"],
    name="King Kong"
)
```

### Using CharacterBuilder
```python
from kaiju_guardians.characters.factories.character_builder import CharacterBuilder
from kaiju_guardians.characters.factories.interfaces import CharacterType

builder = CharacterBuilder()

kong = (builder
    .set_character_type(CharacterType.KONG)
    .set_level(5)
    .set_position(Position(50.0, 75.0))
    .add_ability("barrel_throw")
    .add_ability("thunder_fist")
    .build())
```

## Performance Characteristics

### Ability Scaling
All abilities scale with character level and upgrade level:

```python
# Damage scaling formula
scaled_damage = base_damage * (1.0 + (level - 1) * 0.1) * (1.0 + upgrade_level * 0.2)

# Cooldown reduction with upgrades
effective_cooldown = base_cooldown * (1.0 - (upgrade_level - 1) * 0.1)

# Range scaling
effective_range = base_range * (1.0 + upgrade_level * 0.1)
```

### Level Up Bonuses
```python
# Every 3 levels: Ability upgrades
if level % 3 == 0:
    upgrade_all_abilities()

# Every 5 levels: Stat bonuses
if level % 5 == 0:
    speed += 5.0
    attack_power += 8.0

# Every 10 levels: Special abilities
if level % 10 == 0:
    unlock_environmental_abilities()
```

## Usage Examples

### Basic Combat Scenario
```python
# Initialize Kong
kong = Kong("Player Kong", Position(0.0, 0.0))

# Engage enemy with Thunder Fist
if kong.is_ability_ready("thunder_fist"):
    success = kong.use_ability("thunder_fist", target=enemy)

# Follow up with Barrel Throw
if kong.is_ability_ready("barrel_throw"):
    success = kong.use_ability("barrel_throw", 
        direction=(1.0, 0.0),
        targets_hit=[{"enemy": enemy, "direct_hit": True}])

# Activate Primal Rage when health is low
if kong.health_percentage < 0.3 and kong.is_ability_ready("primal_rage"):
    kong.use_ability("primal_rage")
```

### Environmental Traversal
```python
# Check for climbable surfaces
nearby_objects = kong.get_ability("environmental_awareness").get_nearby_interactables(kong.position)

# Climb to higher ground
if kong.can_climb_surface(wall):
    kong.interact_with_environment(wall.id)

# Use climbing leap for long-distance traversal
target_platform = Position(100.0, 150.0)
kong.use_ability("climbing_leap", target_position=target_platform)
```

### Team Synergy
```python
# Create team with Godzilla for Titan Bond
godzilla = factory.create_godzilla()
team = [kong, godzilla]

# Calculate synergy bonuses
kong_bonus = kong.calculate_synergy_bonus([godzilla])  # 1.15 (15% bonus)
godzilla_bonus = godzilla.calculate_synergy_bonus([kong])  # 1.15 (15% bonus)
```

## Troubleshooting

### Common Issues

1. **Ability Not Available**
   ```python
   if not kong.is_ability_ready("barrel_throw"):
       print(f"Cooldown remaining: {kong.get_ability('barrel_throw').cooldown_remaining}")
   ```

2. **Insufficient Energy**
   ```python
   ability = kong.get_ability("thunder_fist")
   if kong.stats.current_energy < ability.metadata.energy_cost:
       print("Not enough energy for Thunder Fist")
   ```

3. **Environmental Interaction Failed**
   ```python
   if not kong.interact_with_environment("barrel_001"):
       print("Object not in range or not interactable")
   ```

### Performance Optimization

1. **Ability Usage Optimization**
   ```python
   # Check ability readiness before attempting use
   if kong.is_ability_ready("barrel_throw") and kong.can_act():
       kong.use_ability("barrel_throw", target=enemy)
   ```

2. **Environmental Caching**
   ```python
   # Cache nearby interactables to avoid repeated calculations
   nearby_objects = kong.get_ability("environmental_awareness").get_nearby_interactables(kong.position)
   ```

## API Reference

### Core Methods
```python
class Kong(BaseCharacter):
    def get_signature_abilities() -> List[str]
    def get_elemental_affinity() -> str
    def get_combat_style() -> str
    def calculate_synergy_bonus(other_characters: List[Any]) -> float
    def can_climb_surface(surface: Any) -> bool
    def interact_with_environment(object_id: str) -> bool
    def get_character_info() -> Dict[str, Any]
    def level_up() -> bool
    def take_damage(amount: float, damage_type: str, source: str) -> float
```

### Ability-Specific Methods
```python
# Environmental Awareness
def get_nearby_interactables(position: Position) -> List[Dict[str, Any]]
def can_interact_with(object_type: str, distance: float) -> bool

# Climbing Leap
def _execute_ability(target: Any, **kwargs) -> bool
# kwargs: target_position, climbable_surfaces

# Thunder Fist
def _execute_ability(target: Any, **kwargs) -> bool
# kwargs: chain_targets

# Barrel Throw
def _execute_ability(target: Any, **kwargs) -> bool
# kwargs: direction, force, targets_hit
```

## Configuration Parameters

### Ability Configuration
```python
# Barrel Throw
BARREL_THROW_CONFIG = {
    "cooldown": 4.0,
    "energy_cost": 25.0,
    "range": 12.0,
    "damage": 75.0,
    "area_radius": 3.0,
    "max_bounces": 2
}

# Thunder Fist
THUNDER_FIST_CONFIG = {
    "cooldown": 6.0,
    "energy_cost": 35.0,
    "range": 4.0,
    "damage": 90.0,
    "chain_range": 6.0,
    "max_chains": 2
}

# Climbing Leap
CLIMBING_LEAP_CONFIG = {
    "cooldown": 8.0,
    "energy_cost": 20.0,
    "range": 15.0,
    "duration": 2.0,
    "speed_multiplier": 2.0
}

# Primal Rage
PRIMAL_RAGE_CONFIG = {
    "cooldown": 50.0,
    "energy_cost": 75.0,
    "duration": 10.0,
    "speed_multiplier": 1.8,
    "attack_multiplier": 1.4,
    "damage_reduction": 0.2
}
```

## Conclusion

Kong is a fully implemented, production-ready character that brings unique mobility and environmental interaction mechanics to the Kaiju Guardians game. His thunder-enhanced abilities, climbing mechanics, and environmental awareness make him a versatile and engaging character for players who prefer agile, tactical gameplay.

The implementation follows all established patterns in the codebase, integrates seamlessly with existing systems, and provides extensive customization and extension points for future development.