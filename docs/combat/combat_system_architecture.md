# Combat System Architecture

## Kaiju Guardians: Earth's Protectors - Combat System Documentation

**Version:** 1.0.0  
**Date:** 2025-08-11  
**Author:** Kaiju Guardians Development Team

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture Design](#architecture-design)
3. [Core Components](#core-components)
4. [Combat Flow](#combat-flow)
5. [Damage Calculation](#damage-calculation)
6. [Status Effects](#status-effects)
7. [Turn Management](#turn-management)
8. [Integration Points](#integration-points)
9. [API Reference](#api-reference)
10. [Testing Strategy](#testing-strategy)
11. [Performance Considerations](#performance-considerations)
12. [Future Enhancements](#future-enhancements)

---

## Overview

The Combat System is a comprehensive turn-based combat engine designed for the Kaiju Guardians game. It provides sophisticated damage calculation, status effect management, and turn-based mechanics that support both single-player and multiplayer scenarios.

### Key Features

- **Turn-based Combat**: Priority-based action resolution with time limits
- **Advanced Damage Calculation**: Elemental effectiveness, critical hits, resistances
- **Status Effect Management**: Duration tracking, stacking, and stat modifiers
- **Flexible Architecture**: Dependency injection and component-based design
- **Real-time Updates**: Live combat state tracking and event-driven updates
- **Comprehensive Testing**: Full test coverage with mock implementations

### Design Principles

1. **Modularity**: Each component has a single responsibility
2. **Extensibility**: Easy to add new damage types, status effects, and mechanics
3. **Performance**: Optimized for real-time combat scenarios
4. **Testability**: Comprehensive test coverage with dependency injection
5. **Maintainability**: Clear interfaces and well-documented code

---

## Architecture Design

### Component Hierarchy

```
ICombatSystem (Main Interface)
├── IDamageCalculator
├── IStatusEffectManager
├── ITurnManager
└── ICombatUI

ICombatFactory (Factory Interface)
├── Creates all combat components
└── Manages dependency injection
```

### Class Diagram

```mermaid
classDiagram
    class ICombatSystem {
        +start_combat(participants)
        +end_combat(combat_id)
        +submit_action(combat_id, action)
        +get_combat_info(combat_id)
        +update(delta_time)
    }
    
    class IDamageCalculator {
        +calculate_damage(attacker, target, base_damage, damage_type, action)
        +calculate_critical_hit(attacker, target, action)
        +apply_resistances(target, damage, damage_type)
        +calculate_elemental_effectiveness(attacker_element, target_element)
    }
    
    class IStatusEffectManager {
        +apply_effect(effect)
        +remove_effect(target_id, effect_id)
        +update_effects(delta_time)
        +get_active_effects(target_id)
        +create_effect(effect_type, source_id, target_id, duration)
    }
    
    class ITurnManager {
        +initialize_combat(participants)
        +get_turn_order()
        +advance_turn()
        +add_action(action)
        +execute_turn()
        +is_combat_ended()
    }
    
    ICombatSystem --> IDamageCalculator
    ICombatSystem --> IStatusEffectManager
    ICombatSystem --> ITurnManager
```

### Data Flow

```mermaid
sequenceDiagram
    participant Client
    participant CombatSystem
    participant TurnManager
    participant DamageCalculator
    participant StatusManager
    
    Client->>CombatSystem: start_combat(participants)
    CombatSystem->>TurnManager: initialize_combat(participants)
    TurnManager-->>CombatSystem: combat_id
    
    Client->>CombatSystem: submit_action(combat_id, action)
    CombatSystem->>TurnManager: add_action(action)
    CombatSystem->>DamageCalculator: calculate_damage(...)
    DamageCalculator-->>CombatSystem: damage_result
    CombatSystem->>StatusManager: apply_effect(effect)
    
    CombatSystem->>Client: action_result
```

---

## Core Components

### 1. Combat System (`CombatSystem`)

The main orchestrator that manages combat encounters and coordinates all subsystems.

**Key Responsibilities:**
- Combat lifecycle management (start/end)
- Action processing and validation
- Component coordination
- State tracking and updates

**Implementation Highlights:**
```python
class CombatSystem(ICombatSystem):
    def __init__(self, damage_calculator=None, status_manager=None, turn_manager=None):
        self._damage_calculator = damage_calculator or DamageCalculator()
        self._status_manager = status_manager or StatusEffectManager()
        self._turn_manager = turn_manager or TurnManager()
        self._active_combats = {}
        self._combat_states = {}
```

### 2. Damage Calculator (`DamageCalculator`)

Handles all damage-related calculations with sophisticated mechanics.

**Key Features:**
- Elemental effectiveness matrix
- Critical hit calculations
- Defense and resistance application
- Random variance for natural feel

**Damage Formula:**
```
Final Damage = Base Damage 
             × Attacker Scaling 
             × Critical Multiplier 
             × Elemental Effectiveness 
             × (1 - Target Resistances) 
             × Status Modifiers 
             × Random Variance
```

**Elemental Effectiveness Matrix:**
| Attacker → Target | Atomic | Thunder | Heat | Physical |
|-------------------|--------|---------|------|----------|
| **Atomic**        | 0.5    | 1.2     | 0.8  | 1.1      |
| **Thunder**       | 0.9    | 0.5     | 1.3  | 1.0      |
| **Heat**          | 1.1    | 0.7     | 0.5  | 0.9      |
| **Physical**      | 1.0    | 1.0     | 1.0  | 1.0      |

### 3. Status Effect Manager (`StatusEffectManager`)

Manages all status effects with duration tracking and stacking rules.

**Status Effect Types:**
- **Damage Over Time**: Burning, Poisoned
- **Control Effects**: Stunned, Frozen, Confused
- **Stat Modifiers**: Slowed, Hasted, Enraged
- **Defensive Effects**: Shielded, Regenerating

**Stacking Rules:**
- **Stackable**: Burning, Poisoned, Regenerating (intensity stacks)
- **Non-Stackable**: Stunned, Frozen, Shielded (duration refreshes)

### 4. Turn Manager (`TurnManager`)

Handles turn-based combat mechanics with priority-based action resolution.

**Turn Order Calculation:**
```python
def _calculate_turn_order(self):
    # Sort participants by speed (highest first)
    speed_values = [(p.combat_id, p.stats.speed) for p in participants]
    speed_values.sort(key=lambda x: x[1], reverse=True)
    self._turn_order = [participant_id for participant_id, _ in speed_values]
```

**Action Priority System:**
- Actions are sorted by priority value (higher = first)
- Same priority actions execute simultaneously
- Turn time limits prevent stalling

---

## Combat Flow

### 1. Combat Initialization

```mermaid
flowchart TD
    A[Start Combat] --> B[Validate Participants]
    B --> C[Generate Combat ID]
    C --> D[Initialize Turn Manager]
    D --> E[Calculate Turn Order]
    E --> F[Start First Turn]
    F --> G[Combat Ready]
```

### 2. Action Processing

```mermaid
flowchart TD
    A[Submit Action] --> B[Validate Action]
    B --> C{Action Type}
    C -->|Attack| D[Calculate Damage]
    C -->|Ability| E[Execute Ability]
    C -->|Defend| F[Apply Defense Buff]
    D --> G[Apply Damage]
    E --> H[Apply Effects]
    F --> I[Add Status Effect]
    G --> J[Check Combat End]
    H --> J
    I --> J
    J --> K{Combat Ended?}
    K -->|No| L[Advance Turn]
    K -->|Yes| M[End Combat]
```

### 3. Turn Advancement

```mermaid
flowchart TD
    A[Current Turn] --> B[Execute Pending Actions]
    B --> C[Apply Status Effects]
    C --> D[Check Combat End]
    D --> E{Combat Ended?}
    E -->|Yes| F[End Combat]
    E -->|No| G[Get Next Participant]
    G --> H[Start New Turn]
    H --> I[Reset Turn Timer]
```

---

## Damage Calculation

### Base Damage Scaling

```python
def _apply_attacker_scaling(self, attacker, base_damage, action):
    attack_power = getattr(attacker.stats, 'attack_power', 50)
    level = getattr(attacker.stats, 'level', 1)
    
    # Scale damage based on attack power (50 is baseline)
    attack_scaling = attack_power / 50.0
    
    # Level provides minor scaling (2% per level)
    level_scaling = 1.0 + (level - 1) * 0.02
    
    return base_damage * attack_scaling * level_scaling
```

### Critical Hit Mechanics

**Base Critical Rate**: 5%  
**Speed Bonus**: +0.1% per speed point above 50  
**Level Bonus**: +0.1% per level  
**Ability Bonuses**: Varies by ability  

**Critical Multiplier**: 2.0x base, enhanced for high-level characters

### Resistance Application

```python
def apply_resistances(self, target, damage, damage_type):
    resistance_multiplier = 1.0
    
    # Elemental resistance (50% for same element)
    if damage_type.value == target.get_elemental_affinity():
        resistance_multiplier *= 0.5
    
    # Defense-based resistance (up to 50% reduction)
    defense = getattr(target.stats, 'defense', 0)
    defense_reduction = min(0.5, defense / 200.0)
    resistance_multiplier *= (1.0 - defense_reduction)
    
    return damage * resistance_multiplier
```

---

## Status Effects

### Effect Categories

#### 1. Damage Over Time (DoT)
- **Burning**: Fire damage per turn, stackable intensity
- **Poisoned**: Poison damage per turn, stackable intensity

#### 2. Control Effects
- **Stunned**: Cannot act for duration
- **Frozen**: Cannot act, takes extra damage
- **Confused**: Random action selection

#### 3. Stat Modifiers
- **Slowed**: -50% speed
- **Hasted**: +50% speed
- **Enraged**: +50% damage dealt

#### 4. Defensive Effects
- **Shielded**: +50% defense
- **Regenerating**: Heal over time

### Effect Processing

```python
def update_effects(self, delta_time):
    expired_effects = []
    
    for target_id, effects in self._active_effects.items():
        for effect in effects[:]:
            # Update duration
            effect.duration -= delta_time
            
            # Process tick damage
            if effect.tick_damage > 0:
                self._process_tick_damage(effect, delta_time)
            
            # Check for expiration
            if effect.duration <= 0:
                effects.remove(effect)
                expired_effects.append(effect)
    
    return expired_effects
```

---

## Turn Management

### Speed-Based Turn Order

Participants act in order of their speed stat (highest first). Turn order is recalculated if speed changes during combat.

### Action Priority System

Actions within a turn are resolved by priority:
1. **Priority 10**: Emergency actions (items, escapes)
2. **Priority 5**: Standard actions (attacks, abilities)
3. **Priority 1**: Defensive actions (defend, wait)

### Turn Time Limits

Each turn has a configurable time limit (default: 30 seconds). If exceeded, the turn automatically advances with a default "wait" action.

---

## Integration Points

### Character System Integration

Combat participants must implement `ICombatParticipant`:

```python
class CharacterCombatAdapter(ICombatParticipant):
    def __init__(self, character):
        self._character = character
    
    @property
    def combat_id(self) -> str:
        return self._character.character_id
    
    @property
    def stats(self):
        return self._character.stats
    
    def get_elemental_affinity(self) -> str:
        return self._character.elemental_affinity
```

### Event System Integration

Combat events are published to the event system:

```python
# Combat start event
event_manager.publish(CombatStartedEvent(
    combat_id=combat_id,
    participants=[p.combat_id for p in participants]
))

# Damage dealt event
event_manager.publish(DamageDealtEvent(
    combat_id=combat_id,
    attacker_id=attacker.combat_id,
    target_id=target.combat_id,
    damage=damage_result.final_damage,
    damage_type=damage_result.damage_type
))
```

### UI Integration

The `ICombatUI` interface provides hooks for UI updates:

```python
class GameCombatUI(ICombatUI):
    def display_combat_state(self, combat_info):
        # Update health bars, turn indicators, etc.
        pass
    
    def display_damage_result(self, result):
        # Show damage numbers, critical hit effects
        pass
```

---

## API Reference

### Core Interfaces

#### `ICombatSystem`

```python
def start_combat(self, participants: List[ICombatParticipant]) -> str:
    """Start new combat encounter."""

def end_combat(self, combat_id: str) -> Dict[str, Any]:
    """End combat and return results."""

def submit_action(self, combat_id: str, action: CombatAction) -> bool:
    """Submit action for current turn."""

def get_combat_info(self, combat_id: str) -> Dict[str, Any]:
    """Get comprehensive combat information."""
```

#### `IDamageCalculator`

```python
def calculate_damage(self, attacker: ICombatParticipant, 
                    target: ICombatParticipant, base_damage: float,
                    damage_type: DamageType, action: CombatAction) -> DamageResult:
    """Calculate final damage after all modifiers."""

def calculate_critical_hit(self, attacker: ICombatParticipant,
                          target: ICombatParticipant, 
                          action: CombatAction) -> Tuple[bool, float]:
    """Calculate if attack is critical and multiplier."""
```

#### `IStatusEffectManager`

```python
def apply_effect(self, effect: StatusEffect) -> bool:
    """Apply status effect to target."""

def update_effects(self, delta_time: float) -> List[StatusEffect]:
    """Update all effects and return expired ones."""

def get_active_effects(self, target_id: str) -> List[StatusEffect]:
    """Get all active effects on target."""
```

### Data Structures

#### `CombatAction`

```python
@dataclass
class CombatAction:
    action_id: str
    actor_id: str
    action_type: ActionType
    target_ids: List[str]
    ability_name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    priority: int = 0
    energy_cost: float = 0.0
```

#### `DamageResult`

```python
@dataclass
class DamageResult:
    base_damage: float
    final_damage: float
    damage_type: DamageType
    is_critical: bool
    resistances_applied: Dict[str, float]
    status_effects_applied: List[str]
    blocked: bool
    absorbed: bool
```

#### `StatusEffect`

```python
@dataclass
class StatusEffect:
    effect_id: str
    effect_type: StatusEffectType
    source_id: str
    target_id: str
    duration: float
    intensity: float
    tick_damage: float = 0.0
    stat_modifiers: Optional[Dict[str, float]] = None
```

---

## Testing Strategy

### Unit Tests

Each component has comprehensive unit tests:

- **DamageCalculator**: Damage formulas, critical hits, resistances
- **StatusEffectManager**: Effect application, stacking, expiration
- **TurnManager**: Turn order, action processing, combat end conditions
- **CombatSystem**: Integration scenarios, state management

### Integration Tests

Full combat scenarios with multiple participants:

```python
def test_three_way_combat(self):
    participants = [godzilla, kong, suko]
    combat_id = self.combat_system.start_combat(participants)
    
    # Test complete combat flow
    while not self.combat_system.is_combat_ended(combat_id):
        # Submit actions, advance turns, check state
        pass
```

### Mock Implementations

- **MockCombatParticipant**: Configurable test participant
- **MockCombatUI**: Logs UI interactions for testing
- **MockAbility**: Simulates ability effects

### Performance Tests

- **Concurrent Combats**: Multiple simultaneous combat instances
- **Large Participant Count**: Stress testing with many participants
- **Long Combat Duration**: Extended combat scenarios

---

## Performance Considerations

### Optimization Strategies

1. **Component Reuse**: Singleton pattern for shared components
2. **Efficient Data Structures**: Optimized collections for frequent operations
3. **Lazy Evaluation**: Calculate values only when needed
4. **Event Batching**: Group related events for efficient processing

### Memory Management

- **Effect Cleanup**: Automatic removal of expired effects
- **Combat Cleanup**: Proper cleanup when combat ends
- **Weak References**: Prevent circular references in event handlers

### Scalability

- **Concurrent Combats**: Support for multiple simultaneous combats
- **Participant Limits**: Configurable limits based on performance requirements
- **Update Frequency**: Adjustable update rates for different scenarios

---

## Future Enhancements

### Planned Features

1. **Advanced AI**: Sophisticated AI decision-making for NPCs
2. **Team Combat**: Support for team-based combat scenarios
3. **Environmental Effects**: Weather, terrain, and environmental hazards
4. **Combo System**: Chained abilities with enhanced effects
5. **Replay System**: Record and replay combat encounters

### Extensibility Points

1. **Custom Damage Types**: Easy addition of new damage types
2. **New Status Effects**: Pluggable status effect system
3. **Alternative Turn Systems**: Support for real-time or hybrid systems
4. **Custom UI Implementations**: Flexible UI integration points

### Technical Improvements

1. **Performance Profiling**: Detailed performance monitoring
2. **Network Support**: Multiplayer combat synchronization
3. **Save/Load**: Combat state serialization
4. **Analytics**: Combat balance and player behavior analysis

---

## Conclusion

The Combat System provides a robust, extensible foundation for turn-based combat in Kaiju Guardians. Its modular architecture, comprehensive feature set, and thorough testing make it suitable for both current gameplay needs and future enhancements.

The system successfully balances complexity with usability, providing sophisticated mechanics while maintaining clear interfaces and good performance characteristics.

---

**Document Version**: 1.0.0  
**Last Updated**: 2025-08-11  
**Next Review**: 2025-09-11