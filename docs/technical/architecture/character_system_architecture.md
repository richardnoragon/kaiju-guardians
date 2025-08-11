# 🦖 Character System Architecture Design
## Kaiju Guardians: Earth's Protectors - Complete Character Implementation

> **Document Version**: 1.0  
> **Design Date**: 2025-08-10  
> **Status**: Architecture Complete - Ready for Implementation  
> **Priority**: Critical - Foundation Component

---

## 📋 Executive Summary

This document defines the comprehensive architecture for the Character System in Kaiju Guardians. The system provides high-performance, type-safe character management with seamless integration into the existing dependency injection infrastructure and event system while maintaining modular design for extensibility.

### 🎯 Key Design Principles

| Principle | Implementation | Benefit |
|-----------|----------------|---------|
| **Type Safety** | Full type hints with modern Python typing | Compile-time error detection |
| **Modularity** | Abstract base classes and composition | Easy extension and testing |
| **Performance** | Event-driven architecture with caching | Real-time game performance |
| **Integration** | Deep DI container and event system integration | Seamless system communication |
| **Extensibility** | Plugin-based abilities and progression | Future character additions |

---

## 🏗️ System Architecture

### Core Components Overview

```mermaid
graph TB
    subgraph "Character System Core"
        BC[BaseCharacter<br/>Abstract Base]
        KC[KaijuCharacter<br/>Kaiju Base]
        HC[HumanCharacter<br/>Human Base]
        CC[CharacterController<br/>Input & State]
    end
    
    subgraph "Character Implementations"
        G[Godzilla<br/>Abyssal Warden]
        K[Kong<br/>Primal Sentinel]
        S[Suko<br/>Tunnel Runner]
    end
    
    subgraph "Ability System"
        BA[BaseAbility<br/>Abstract Ability]
        GA[GodzillaAbilities<br/>Atomic/Tectonic]
        KA[KongAbilities<br/>Thunder/Grapple]
        SA[SukoAbilities<br/>Heat/Crystal]
        ACM[AbilityCooldownManager]
        AES[AbilityEffectSystem]
    end
    
    subgraph "Supporting Systems"
        HS[HealthSystem]
        ES[EnergySystem]
        PS[ProgressionSystem]
        SS[SynergySystem]
        AMS[AnimationSystem]
        PHS[PhysicsSystem]
        CDS[CollisionSystem]
        SES[SoundEffectSystem]
        VES[VisualEffectSystem]
    end
    
    subgraph "Integration Layer"
        CF[CharacterFactory]
        CM[CharacterManager]
        DI[DI Container]
        EV[Event System]
        PM[Performance Monitor]
    end
    
    BC --> KC
    BC --> HC
    KC --> G
    KC --> K
    HC --> S
    
    CC --> BC
    
    BA --> GA
    BA --> KA
    BA --> SA
    
    BC --> HS
    BC --> ES
    BC --> PS
    BC --> AMS
    BC --> PHS
    BC --> CDS
    
    CF --> DI
    CM --> EV
    CC --> EV
    
    G --> GA
    K --> KA
    S --> SA
```

### Component Hierarchy

```python
# Character System Architecture
src/kaiju_guardians/characters/
├── __init__.py                     # Public API exports
├── interfaces/                     # Core interfaces
│   ├── __init__.py
│   ├── i_character.py              # Character interface
│   ├── i_ability.py                # Ability interface
│   ├── i_character_controller.py   # Controller interface
│   └── i_character_factory.py      # Factory interface
├── base/                           # Base implementations
│   ├── __init__.py
│   ├── base_character.py           # Abstract character base
│   ├── kaiju_character.py          # Kaiju base class
│   ├── human_character.py          # Human base class
│   └── character_stats.py          # Statistics and data classes
├── implementations/                # Character implementations
│   ├── __init__.py
│   ├── godzilla.py                 # Godzilla implementation
│   ├── kong.py                     # Kong implementation
│   └── suko.py                     # Suko implementation
├── abilities/                      # Ability system
│   ├── __init__.py
│   ├── base_ability.py             # Abstract ability base
│   ├── godzilla_abilities.py       # Godzilla's abilities
│   ├── kong_abilities.py           # Kong's abilities
│   ├── suko_abilities.py           # Suko's abilities
│   ├── cooldown_manager.py         # Cooldown management
│   └── effect_system.py            # Effect management
├── controllers/                    # Character controllers
│   ├── __init__.py
│   ├── character_controller.py     # Main controller
│   ├── input_handler.py            # Input processing
│   └── state_manager.py            # State management
├── systems/                        # Supporting systems
│   ├── __init__.py
│   ├── health_system.py            # Health management
│   ├── energy_system.py            # Energy management
│   ├── progression_system.py       # Level/XP system
│   ├── synergy_system.py           # Team synergy
│   ├── animation_system.py         # Animation coordination
│   ├── physics_system.py           # Physics integration
│   ├── collision_system.py         # Collision detection
│   ├── sound_system.py             # Sound effects
│   └── visual_effects_system.py    # Visual effects
├── factories/                      # Factory implementations
│   ├── __init__.py
│   ├── character_factory.py        # Main character factory
│   ├── ability_factory.py          # Ability factory
│   └── controller_factory.py       # Controller factory
├── events/                         # Character-specific events
│   ├── __init__.py
│   ├── character_events.py         # Character events
│   ├── ability_events.py           # Ability events
│   └── progression_events.py       # Progression events
├── exceptions/                     # Character system exceptions
│   ├── __init__.py
│   └── character_exceptions.py     # Custom exceptions
└── utils/                          # Utility functions
    ├── __init__.py
    ├── character_utils.py          # Character utilities
    └── math_utils.py               # Mathematical utilities
```

---

## 🔧 Core Interfaces

### ICharacter Interface

```python
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Protocol
from dataclasses import dataclass
from enum import Enum, auto

class CharacterState(Enum):
    """Character state enumeration."""
    IDLE = auto()
    MOVING = auto()
    ATTACKING = auto()
    USING_ABILITY = auto()
    STUNNED = auto()
    DEAD = auto()

class ICharacter(ABC):
    """Core character interface."""
    
    @property
    @abstractmethod
    def character_id(self) -> str:
        """Get character unique identifier."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Get character display name."""
        pass
    
    @property
    @abstractmethod
    def character_type(self) -> str:
        """Get character type classification."""
        pass
    
    @property
    @abstractmethod
    def state(self) -> CharacterState:
        """Get current character state."""
        pass
    
    @property
    @abstractmethod
    def is_alive(self) -> bool:
        """Check if character is alive."""
        pass
    
    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update character state."""
        pass
    
    @abstractmethod
    def use_ability(self, ability_name: str, **kwargs) -> bool:
        """Use a character ability."""
        pass
    
    @abstractmethod
    def take_damage(self, amount: float, damage_type: str = "physical") -> float:
        """Take damage and return actual damage dealt."""
        pass
    
    @abstractmethod
    def heal(self, amount: float) -> float:
        """Heal character and return actual healing done."""
        pass
    
    @abstractmethod
    def get_signature_abilities(self) -> List[str]:
        """Get list of signature ability names."""
        pass
    
    @abstractmethod
    def get_elemental_affinity(self) -> str:
        """Get character's elemental affinity."""
        pass
    
    @abstractmethod
    def calculate_synergy_bonus(self, other_characters: List['ICharacter']) -> float:
        """Calculate synergy bonus with other characters."""
        pass
```

### IAbility Interface

```python
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum, auto

class AbilityType(Enum):
    """Ability type enumeration."""
    ACTIVE = auto()
    PASSIVE = auto()
    ULTIMATE = auto()
    SYNERGY = auto()

class AbilityTarget(Enum):
    """Ability target enumeration."""
    SELF = auto()
    ENEMY = auto()
    ALLY = auto()
    AREA = auto()
    POSITION = auto()

@dataclass
class AbilityMetadata:
    """Ability metadata container."""
    name: str
    description: str
    ability_type: AbilityType
    target_type: AbilityTarget
    cooldown: float
    energy_cost: float
    range: float
    damage: float = 0.0
    healing: float = 0.0
    duration: float = 0.0

class IAbility(ABC):
    """Core ability interface."""
    
    @property
    @abstractmethod
    def metadata(self) -> AbilityMetadata:
        """Get ability metadata."""
        pass
    
    @property
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if ability is ready to use."""
        pass
    
    @property
    @abstractmethod
    def cooldown_remaining(self) -> float:
        """Get remaining cooldown time."""
        pass
    
    @abstractmethod
    def can_use(self, character: 'ICharacter', target: Optional[Any] = None) -> bool:
        """Check if ability can be used."""
        pass
    
    @abstractmethod
    def use(self, character: 'ICharacter', target: Optional[Any] = None, **kwargs) -> bool:
        """Use the ability."""
        pass
    
    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update ability state (cooldowns, effects)."""
        pass
    
    @abstractmethod
    def get_effect_description(self) -> str:
        """Get human-readable effect description."""
        pass
```

---

## 🎮 Character Implementations

### BaseCharacter Implementation

```python
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass, field
import uuid
import time
import logging

if TYPE_CHECKING:
    from ..interfaces.i_ability import IAbility
    from ...core.events.interfaces.i_event_dispatcher import IEventDispatcher

logger = logging.getLogger(__name__)

@dataclass
class CharacterStats:
    """Character statistics container with validation."""
    max_health: float = 100.0
    current_health: float = 100.0
    max_energy: float = 100.0
    current_energy: float = 100.0
    attack_power: float = 10.0
    defense: float = 5.0
    speed: float = 1.0
    level: int = 1
    experience: int = 0
    
    def __post_init__(self):
        """Validate stats after initialization."""
        self.current_health = min(self.current_health, self.max_health)
        self.current_energy = min(self.current_energy, self.max_energy)
        if self.level < 1:
            self.level = 1

@dataclass
class Position:
    """2D position with utility methods."""
    x: float = 0.0
    y: float = 0.0
    
    def distance_to(self, other: 'Position') -> float:
        """Calculate distance to another position."""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5
    
    def move_towards(self, target: 'Position', distance: float) -> 'Position':
        """Move towards target position by specified distance."""
        current_distance = self.distance_to(target)
        if current_distance <= distance:
            return Position(target.x, target.y)
        
        ratio = distance / current_distance
        new_x = self.x + (target.x - self.x) * ratio
        new_y = self.y + (target.y - self.y) * ratio
        return Position(new_x, new_y)

class BaseCharacter(ABC):
    """
    Abstract base class for all characters in Kaiju Guardians.
    
    Provides comprehensive character functionality including:
    - Health and energy management with regeneration
    - Position and movement tracking with physics integration
    - Ability management with cooldown tracking
    - State management with event notifications
    - Experience and progression tracking
    - Status effect management
    - Event system integration for all character actions
    """
    
    def __init__(
        self,
        character_id: str,
        name: str,
        character_type: str,
        initial_stats: Optional[CharacterStats] = None,
        initial_position: Optional[Position] = None
    ) -> None:
        """
        Initialize base character with comprehensive systems.
        
        Args:
            character_id: Unique character identifier
            name: Display name for the character
            character_type: Type classification (kaiju, human, etc.)
            initial_stats: Starting character statistics
            initial_position: Starting position in game world
        """
        self._character_id = character_id
        self._name = name
        self._character_type = character_type
        self._stats = initial_stats or CharacterStats()
        self._position = initial_position or Position()
        self._state = CharacterState.IDLE
        self._previous_state = CharacterState.IDLE
        
        # Ability and effect management
        self._abilities: Dict[str, 'IAbility'] = {}
        self._ability_cooldowns: Dict[str, float] = {}
        self._active_effects: List['StatusEffect'] = []
        
        # Timing and lifecycle
        self._created_at = time.time()
        self._last_update = time.time()
        self._state_change_time = time.time()
        
        # Regeneration rates (per second)
        self._health_regen_rate = 0.5
        self._energy_regen_rate = 2.0
        
        # Movement tracking
        self._last_position = Position(self._position.x, self._position.y)
        self._movement_speed = 0.0
        self._facing_direction = 0.0  # Radians
        
        # System integrations (injected via DI)
        self._event_dispatcher: Optional['IEventDispatcher'] = None
        self._physics_system: Optional['IPhysicsSystem'] = None
        self._collision_system: Optional['ICollisionSystem'] = None
        self._animation_system: Optional['IAnimationSystem'] = None
        self._sound_system: Optional['ISoundSystem'] = None
        self._visual_effects_system: Optional['IVisualEffectsSystem'] = None
        
        logger.info(f"Character created: {self._name} ({self._character_id})")
    
    # Core Properties
    @property
    def character_id(self) -> str:
        """Get character unique identifier."""
        return self._character_id
    
    @property
    def name(self) -> str:
        """Get character display name."""
        return self._name
    
    @property
    def character_type(self) -> str:
        """Get character type classification."""
        return self._character_type
    
    @property
    def stats(self) -> CharacterStats:
        """Get character statistics (read-only copy)."""
        return CharacterStats(
            max_health=self._stats.max_health,
            current_health=self._stats.current_health,
            max_energy=self._stats.max_energy,
            current_energy=self._stats.current_energy,
            attack_power=self._stats.attack_power,
            defense=self._stats.defense,
            speed=self._stats.speed,
            level=self._stats.level,
            experience=self._stats.experience
        )
    
    @property
    def position(self) -> Position:
        """Get current character position (read-only copy)."""
        return Position(self._position.x, self._position.y)
    
    @property
    def state(self) -> CharacterState:
        """Get current character state."""
        return self._state
    
    @property
    def is_alive(self) -> bool:
        """Check if character is alive."""
        return self._stats.current_health > 0 and self._state != CharacterState.DEAD
    
    @property
    def abilities(self) -> Dict[str, 'IAbility']:
        """Get character abilities (read-only copy)."""
        return self._abilities.copy()
    
    @property
    def health_percentage(self) -> float:
        """Get health as percentage (0.0 to 1.0)."""
        if self._stats.max_health <= 0:
            return 0.0
        return self._stats.current_health / self._stats.max_health
    
    @property
    def energy_percentage(self) -> float:
        """Get energy as percentage (0.0 to 1.0)."""
        if self._stats.max_energy <= 0:
            return 0.0
        return self._stats.current_energy / self._stats.max_energy
    
    # Core Methods
    def update(self, delta_time: float) -> None:
        """
        Update character state including regeneration, abilities, and effects.
        
        Args:
            delta_time: Time elapsed since last update in seconds
        """
        if not self.is_alive:
            return
        
        current_time = time.time()
        self._last_update = current_time
        
        # Update regeneration
        self._update_regeneration(delta_time)
        
        # Update abilities
        self._update_abilities(delta_time)
        
        # Update active effects
        self._update_active_effects(delta_time)
        
        # Update movement tracking
        self._update_movement_tracking()
        
        # Check for state transitions
        self._check_state_transitions()
    
    def use_ability(self, ability_name: str, target: Optional[Any] = None, **kwargs) -> bool:
        """
        Use a character ability with comprehensive validation and event handling.
        
        Args:
            ability_name: Name of the ability to use
            target: Optional target for the ability
            **kwargs: Additional parameters for ability usage
            
        Returns:
            True if ability was used successfully
        """
        if not self.is_alive:
            logger.warning(f"Dead character {self._name} cannot use abilities")
            return False
        
        if ability_name not in self._abilities:
            logger.warning(f"Character {self._name} does not have ability: {ability_name}")
            return False
        
        ability = self._abilities[ability_name]
        
        # Check if ability can be used
        if not ability.can_use(self, target):
            logger.debug(f"Ability {ability_name} cannot be used by {self._name}")
            return False
        
        # Check energy cost
        if ability.metadata.energy_cost > self._stats.current_energy:
            logger.debug(f"Insufficient energy for {ability_name}: need {ability.metadata.energy_cost}, have {self._stats.current_energy}")
            return False
        
        # Use the ability
        if ability.use(self, target, **kwargs):
            # Consume energy
            self._stats.current_energy = max(0, self._stats.current_energy - ability.metadata.energy_cost)
            
            # Change state if necessary
            if ability.metadata.ability_type == AbilityType.ACTIVE:
                self._change_state(CharacterState.USING_ABILITY)
            
            # Dispatch event
            self._dispatch_ability_used_event(ability_name, target, **kwargs)
            
            logger.info(f"Character {self._name} used ability: {ability_name}")
            return True
        
        return False
    
    def take_damage(self, amount: float, damage_type: str = "physical", source: Optional[str] = None) -> float:
        """
        Take damage with defense calculation and event handling.
        
        Args:
            amount: Base damage amount
            damage_type: Type of damage (physical, elemental, etc.)
            source: Optional source of damage
            
        Returns:
            Actual damage dealt after defense
        """
        if not self.is_alive:
            return 0.0
        
        # Calculate actual damage after defense
        defense_reduction = self._calculate_defense_reduction(damage_type)
        actual_damage = max(0, amount - defense_reduction)
        
        # Apply damage
        old_health = self._stats.current_health
        self._stats.current_health = max(0, self._stats.current_health - actual_damage)
        
        # Check for death
        if self._stats.current_health <= 0:
            self._change_state(CharacterState.DEAD)
        
        # Dispatch event
        self._dispatch_health_changed_event(old_health, self._stats.current_health, damage_source=source)
        
        logger.info(f"Character {self._name} took {actual_damage} {damage_type} damage from {source}")
        return actual_damage
    
    def heal(self, amount: float, source: Optional[str] = None) -> float:
        """
        Heal character with event handling.
        
        Args:
            amount: Healing amount
            source: Optional source of healing
            
        Returns:
            Actual healing done
        """
        if not self.is_alive:
            return 0.0
        
        old_health = self._stats.current_health
        self._stats.current_health = min(self._stats.max_health, self._stats.current_health + amount)
        actual_healing = self._stats.current_health - old_health
        
        # Dispatch event
        if actual_healing > 0:
            self._dispatch_health_changed_event(old_health, self._stats.current_health, healing_source=source)
            logger.info(f"Character {self._name} healed {actual_healing} from {source}")
        
        return actual_healing
    
    def move_to(self, target_position: Position, movement_type: MovementType = MovementType.WALK) -> bool:
        """
        Move character to target position with physics integration.
        
        Args:
            target_position: Target position to move to
            movement_type: Type of movement
            
        Returns:
            True if movement was initiated successfully
        """
        if not self.is_alive or self._state == CharacterState.STUNNED:
            return False
        
        # Check if physics system is available
        if self._physics_system:
            return self._physics_system.move_character(self, target_position, movement_type)
        else:
            # Simple direct movement
            self._last_position = Position(self._position.x, self._position.y)
            self._position = target_position
            self._change_state(CharacterState.MOVING)
            
            # Dispatch event
            self._dispatch_movement_event(self._last_position, self._position, movement_type)
            return True
    
    def add_experience(self, amount: int) -> bool:
        """
        Add experience and check for level up.
        
        Args:
            amount: Experience points to add
            
        Returns:
            True if character leveled up
        """
        old_level = self._stats.level
        old_experience = self._stats.experience
        
        self._stats.experience += amount
        
        # Check for level up
        experience_needed = self._calculate_experience_needed(self._stats.level)
        leveled_up = False
        
        while self._stats.experience >= experience_needed:
            self._stats.experience -= experience_needed
            self._stats.level += 1
            leveled_up = True
            
            # Apply level up bonuses
            self._apply_level_up_bonuses()
            
            # Calculate next level requirement
            experience_needed = self._calculate_experience_needed(self._stats.level)
        
        # Dispatch events
        if amount > 0:
            self._dispatch_experience_gained_event(amount)
        
        if leveled_up:
            self._dispatch_level_up_event(old_level, self._stats.level)
            logger.info(f"Character {self._name} leveled up: {old_level} -> {self._stats.level}")
        
        return leveled_up
    
    # Abstract Methods (must be implemented by subclasses)
    @abstractmethod
    def get_signature_abilities(self) -> List[str]:
        """Get list of signature ability names for this character."""
        pass
    
    @abstractmethod
    def get_elemental_affinity(self) -> str:
        """Get character's elemental affinity."""
        pass
    
    @abstractmethod
    def get_combat_style(self) -> str:
        """Get character's combat style classification."""
        pass
    
    @abstractmethod
    def calculate_synergy_bonus(self, other_characters: List['BaseCharacter']) -> float:
        """Calculate synergy bonus with other characters."""
        pass
    
    # Protected Methods (for subclass use)
    def _change_state(self, new_state: CharacterState) -> None:
        """Change character state with event notification."""
        if self._state != new_state:
            old_state = self._state
            self._previous_state = self._state
            self._state = new_state
            self._state_change_time = time.time()
            
            # Dispatch event
            self._dispatch_state_changed_event(old_state, new_state)
            
            logger.debug(f"Character {self._name} state changed: {old_state.name} -> {new_state.name}")
    
    def _add_ability(self, ability_name: str, ability: 'IAbility') -> None:
        """Add an ability to the character."""
        self._abilities[ability_name] = ability
        self._ability_cooldowns[ability_name] = 0.0
        logger.debug(f"Added ability {ability_name} to character {self._name}")
    
    def _remove_ability(self, ability_name: str) -> bool:
        """Remove an ability from the character."""
        if ability_name in self._abilities:
            del self._abilities[ability_name]
            del self._ability_cooldowns[ability_name]
            logger.debug(f"Removed ability {ability_name} from character {self._name}")
            return True
        return False
    
    # Private Methods
    def _update_regeneration(self, delta_time: float) -> None:
        """Update health and energy regeneration."""
        if self._health_regen_rate > 0 and self._stats.current_health < self._stats.max_health:
            old_health = self._stats.current_health
            self._stats.current_health = min(
                self._stats.max_health,
                self._stats.current_health + (self._health_regen_rate * delta_time)
            )
            
            if self._stats.current_health > old_health:
                self._dispatch_health_changed_event(old_health, self._stats.current_health, healing_source="regeneration")
        
        if self._energy_regen_rate > 0 and self._stats.current_energy < self._stats.max_energy:
            self._stats.current_energy = min(
                self._stats.max_energy,
                self._stats.current_energy + (self._energy_regen_rate * delta_time)
            )
    
    def _update_abilities(self, delta_time: float) -> None:
        """Update ability cooldowns and states."""
        for ability_name, ability in self._abilities.items():
            ability.update(delta_time)
            
            # Update cooldown tracking
            if ability_name in self._ability_cooldowns:
                self._ability_cooldowns[ability_name] = max(0, self._ability_cooldowns[ability_name] - delta_time)
    
    def _update_active_effects(self, delta_time: float) -> None:
        """Update active status effects."""
        expired_effects = []
        
        for effect in self._active_effects:
            effect.update(delta_time)
            if effect.is_expired():
                expired_effects.append(effect)
        
        # Remove expired effects
        for effect in expired_effects:
            self._active_effects.remove(effect)
            effect.on_remove(self)
    
    def _update_movement_tracking(self) -> None:
        """Update movement speed and direction tracking."""
        if self._last_position:
            distance = self._last_position.distance_to(self._position)
            time_diff = time.time() - self._last_update
            
            if time_diff > 0:
                self._movement_speed = distance / time_diff
            
            # Calculate facing direction
            if distance > 0.1:  # Minimum movement threshold
                import math
                dx = self._position.x - self._last_position.x
                dy = self._position.y - self._last_position.y
                self._facing_direction = math.atan2(dy, dx)
    
    def _check_state_transitions(self) -> None:
        """Check for automatic state transitions."""
        current_time = time.time()
        
        # Auto-transition from USING_ABILITY to IDLE after a short delay
        if (self._state == CharacterState.USING_ABILITY and 
            current_time - self._state_change_time > 1.0):
            self._change_state(CharacterState.IDLE)
        
        # Auto-transition from MOVING to IDLE if not moving
        if (self._state == CharacterState.MOVING and 
            self._movement_speed < 0.1 and 
            current_time - self._state_change_time > 0.5):
            self._change_state(CharacterState.IDLE)
    
    def _calculate_defense_reduction(self, damage_type: str) -> float:
        """Calculate damage reduction based on defense and damage type."""
        base_reduction = self._stats.defense * 0.5
        
        # Type-specific modifiers can be added here
        type_modifier = 1.0
        if damage_type == "elemental" and hasattr(self, '_elemental_resistance'):
            type_modifier = getattr(self, '_elemental_resistance', 1.0)
        
        return base_reduction * type_modifier
    
    def _calculate_experience_needed(self, level: int) -> int:
        """Calculate experience needed for the next level."""
        return 100 + (level * 50)  # Simple progression formula
    
    def _apply_level_up_bonuses(self) -> None:
        """Apply stat bonuses when leveling up."""
        # Base stat increases per level
        self._stats.max_health += 10.0
        self._stats.max_energy += 5.0
        self._stats.attack_power += 1.0
        self._stats.defense += 0.5
        
        # Heal to full on level up
        self._stats.current_health = self._stats.max_health
        self._stats.current_energy = self._stats.max_energy