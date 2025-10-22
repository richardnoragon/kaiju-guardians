# Combat System API Reference

**Version:** 1.0.0  
**Date:** October 4, 2025

---

## Quick Start

```python
from kaiju_guardians.combat.implementations.combat_factory import CombatFactory
from kaiju_guardians.combat.enemies import EnemyType
from kaiju_guardians.combat.interfaces.i_combat_system import (
    CombatAction, ActionType, DamageType
)

# Initialize
factory = CombatFactory()
combat_system = factory.create_combat_system()

# Create enemies
enemies = factory.create_enemy_group(
    [EnemyType.CRYSTAL_BEAST, EnemyType.SHADOW_GUARDIAN],
    level=3
)

# Start combat
combat_id = combat_system.start_combat(enemies + [player])

# Process turn
action = CombatAction(
    action_id="attack_1",
    actor_id=player.combat_id,
    action_type=ActionType.ATTACK,
    target_ids=[enemies[0].combat_id],
)
combat_system.submit_action(combat_id, action)

# End combat
results = combat_system.end_combat(combat_id)
```

---

## Core Classes

### CombatAction

Represents a combat action to be executed.

```python
@dataclass
class CombatAction:
    action_id: str               # Unique action identifier
    actor_id: str                # ID of actor performing action
    action_type: ActionType      # ATTACK, ABILITY, DEFEND, etc.
    target_ids: List[str]        # IDs of targets
    ability_name: Optional[str]  # Name of ability if applicable
    parameters: Dict[str, Any]   # Additional parameters
    priority: int = 0            # Action priority (higher first)
    energy_cost: float = 0.0     # Energy cost
```

### DamageResult

Result of damage calculation.

```python
@dataclass
class DamageResult:
    base_damage: float                      # Initial damage value
    final_damage: float                     # Damage after modifiers
    damage_type: DamageType                 # Type of damage
    is_critical: bool                       # Was critical hit
    resistances_applied: Dict[str, float]   # Resistances applied
    status_effects_applied: List[str]       # Effects applied
    blocked: bool                           # Was damage blocked
    absorbed: bool                          # Was damage absorbed
```

### StatusEffect

Represents a status effect on a character.

```python
@dataclass
class StatusEffect:
    effect_id: str                          # Unique effect ID
    effect_type: StatusEffectType           # Type of effect
    source_id: str                          # Source of effect
    target_id: str                          # Target of effect
    duration: float                         # Duration in seconds
    intensity: float                        # Effect intensity
    tick_damage: float = 0.0                # Damage per second
    stat_modifiers: Dict[str, float] = {}   # Stat modifications
    created_at: float = time.time()         # Creation timestamp
```

---

## Main APIs

### ICombatSystem

Main combat system interface.

#### start_combat()

Start new combat encounter.

```python
def start_combat(
    participants: List[ICombatParticipant]
) -> str:
    """
    Args:
        participants: List of combat participants

    Returns:
        Combat ID string

    Raises:
        ValueError: If less than 2 participants
    """
```

#### submit_action()

Submit action for current turn.

```python
def submit_action(
    combat_id: str,
    action: CombatAction
) -> bool:
    """
    Args:
        combat_id: ID of combat
        action: Combat action to submit

    Returns:
        True if action accepted
    """
```

#### get_combat_info()

Get comprehensive combat information.

```python
def get_combat_info(
    combat_id: str
) -> Dict[str, Any]:
    """
    Returns:
        {
            'combat_id': str,
            'state': str,
            'participants': dict,
            'current_turn': CombatTurn,
            'turn_order': List[str],
            'turn_time_remaining': float,
            'combat_statistics': dict,
        }
    """
```

---

## Examples

### Example 1: Complete Combat Workflow

```python
# Setup
factory = CombatFactory()
combat_system = factory.create_combat_system()
encounter_manager = EncounterManager()

# Get encounter
encounter = encounter_manager.get_encounter("temple_tutorial")
enemies = encounter.spawn_enemies(factory)

# Start combat
combat_id = combat_system.start_combat([player] + enemies)

# Combat loop
while not combat_ended:
    # Get combat info
    info = combat_system.get_combat_info(combat_id)

    # Check whose turn
    current_turn = info['current_turn']
    active_id = current_turn.active_character_id

    if active_id == player.combat_id:
        # Player turn - get action from UI
        action = get_player_action()
        combat_system.submit_action(combat_id, action)
    else:
        # Enemy turn - use AI
        enemy = get_enemy_by_id(active_id)
        action = enemy.decide_action(info)
        combat_system.submit_action(combat_id, action)

    # Update
    combat_system.update(delta_time)

    # Check end condition
    if info['state'] == CombatState.COMBAT_END.value:
        combat_ended = True

# Get results
results = combat_system.end_combat(combat_id)
award_rewards(player, results)
```

### Example 2: Custom Enemy

```python
from kaiju_guardians.combat.enemies.enemy_base import (
    EnemyBase, EnemyStats, EnemyType
)

class CustomBoss(EnemyBase):
    def __init__(self, level: int):
        stats = EnemyStats(
            level=level,
            max_health=500.0,
            attack_power=80.0,
            defense=60.0,
            speed=40.0,
        )

        super().__init__(
            enemy_id=f"custom_boss_{level}",
            name=f"Custom Boss Lv.{level}",
            enemy_type=EnemyType.TITAN_BOSS,
            stats=stats,
            elemental_affinity="atomic",
            ai_behavior="tactical",
        )

    def decide_action(self, combat_state):
        # Custom AI logic
        health_percent = self.current_health / self.max_health

        if health_percent < 0.3:
            return self._create_ability_action(
                targets, "ultimate_attack"
            )
        else:
            return super().decide_action(combat_state)
```

---

## Best Practices

1. **Always validate combat_id** before operations
2. **Check participant.is_alive** before targeting
3. **Handle ValueError** exceptions from combat operations
4. **Update combat system** every frame with delta_time
5. **Clean up** completed combats with end_combat()
6. **Use factory** for consistent object creation
7. **Test AI decisions** with various combat states
8. **Monitor performance** with combat statistics

---

## Error Handling

```python
# Proper error handling example
try:
    combat_id = combat_system.start_combat(participants)
except ValueError as e:
    logger.error(f"Failed to start combat: {e}")
    return

try:
    info = combat_system.get_combat_info(combat_id)
except ValueError:
    logger.error(f"Combat {combat_id} not found")
    return

# Action submission
if not combat_system.submit_action(combat_id, action):
    logger.warning("Action rejected")
```

---

## Performance Tips

1. **Cache combat info** instead of calling get_combat_info() every frame
2. **Batch status effect updates** in single update() call
3. **Reuse CombatAction objects** when possible
4. **Limit active combats** to 3-5 concurrent
5. **Profile AI decision making** if performance issues occur
6. **Use factory singletons** for shared components

---

## Integration Checklist

- [ ] Characters implement ICombatParticipant
- [ ] Combat UI integrated with game loop
- [ ] Event handlers for combat events
- [ ] Save/load system includes combat state
- [ ] Audio triggers for combat actions
- [ ] Particle effects for abilities
- [ ] Victory/defeat screen implementation
- [ ] Experience/loot distribution system
