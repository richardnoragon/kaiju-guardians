# 🚀 Character System Implementation Plan
## Kaiju Guardians: Earth's Protectors - Complete Implementation Strategy

> **Document Version**: 1.0  
> **Plan Date**: 2025-08-10  
> **Status**: Ready for Implementation  
> **Priority**: Critical - Foundation Component

---

## 📋 Implementation Overview

This document provides the complete implementation plan for the Character System, including all class stubs, interfaces, and integration points with the existing dependency injection and event systems.

### 🎯 Implementation Phases

| Phase | Components | Duration | Dependencies |
|-------|------------|----------|--------------|
| **Phase 1** | Base Classes & Interfaces | 2 days | DI System, Event System |
| **Phase 2** | Character Implementations | 3 days | Phase 1 |
| **Phase 3** | Ability System | 2 days | Phase 2 |
| **Phase 4** | Controller & Integration | 2 days | Phase 3 |
| **Phase 5** | Testing & Documentation | 1 day | All Phases |

---

## 🔧 Complete Class Stubs

### Character Events Integration

```python
# src/kaiju_guardians/characters/events/character_events.py
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from ...core.events.events.base_event import GameEvent

@dataclass
class CharacterMovedEvent(GameEvent):
    """Character movement event with physics integration."""
    character_id: str
    old_position: Tuple[float, float]
    new_position: Tuple[float, float]
    movement_type: str = "walk"
    movement_speed: float = 0.0
    facing_direction: float = 0.0

@dataclass
class CharacterAbilityUsedEvent(GameEvent):
    """Character ability usage event with detailed tracking."""
    character_id: str
    ability_id: str
    ability_type: str
    target_position: Optional[Tuple[float, float]] = None
    target_character_id: Optional[str] = None
    ability_power: float = 1.0
    energy_consumed: float = 0.0
    cooldown_applied: float = 0.0
    success: bool = True

@dataclass
class CharacterHealthChangedEvent(GameEvent):
    """Character health change event with source tracking."""
    character_id: str
    old_health: float
    new_health: float
    max_health: float
    change_amount: float
    damage_source: Optional[str] = None
    healing_source: Optional[str] = None
    damage_type: str = "physical"

@dataclass
class CharacterEnergyChangedEvent(GameEvent):
    """Character energy change event."""
    character_id: str
    old_energy: float
    new_energy: float
    max_energy: float
    change_amount: float
    change_source: str = "unknown"

@dataclass
class CharacterLevelUpEvent(GameEvent):
    """Character level progression event with detailed bonuses."""
    character_id: str
    old_level: int
    new_level: int
    experience_gained: int
    total_experience: int
    stat_bonuses: Dict[str, float] = field(default_factory=dict)
    new_abilities: List[str] = field(default_factory=list)
    unlocked_features: List[str] = field(default_factory=list)

@dataclass
class CharacterStateChangedEvent(GameEvent):
    """Character state transition event."""
    character_id: str
    old_state: str
    new_state: str
    state_duration: float = 0.0
    trigger_reason: str = "unknown"

@dataclass
class CharacterSynergyActivatedEvent(GameEvent):
    """Character synergy activation event."""
    primary_character_id: str
    synergy_partners: List[str]
    synergy_name: str
    synergy_type: str
    bonus_multiplier: float
    duration: float = 0.0
    effects: List[str] = field(default_factory=list)

@dataclass
class CharacterUpgradeActivatedEvent(GameEvent):
    """Character upgrade activation event."""
    character_id: str
    upgrade_name: str
    upgrade_type: str = "passive"
    upgrade_level: int = 1
    upgrade_effects: List[str] = field(default_factory=list)
    stat_changes: Dict[str, float] = field(default_factory=dict)

@dataclass
class CharacterTrapDeployedEvent(GameEvent):
    """Character trap deployment event (Suko-specific)."""
    character_id: str
    trap_id: str
    trap_type: str
    position: Tuple[float, float]
    active_traps: int
    max_traps: int

@dataclass
class CharacterTrapDetonatedEvent(GameEvent):
    """Character trap detonation event (Suko-specific)."""
    character_id: str
    trap_id: str
    damage_amount: float
    affected_targets: List[str] = field(default_factory=list)
    remaining_traps: int = 0

@dataclass
class CharacterBeaconDetectedEvent(GameEvent):
    """Character beacon detection event (Kong-specific)."""
    character_id: str
    beacon_id: str
    beacon_type: str = "elemental"
    distance: float = 0.0
    total_beacons: int = 1
    strength_bonus: float = 0.0
```

### Ability System Implementation

```python
# src/kaiju_guardians/characters/abilities/base_ability.py
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass
from enum import Enum, auto
import time
import logging

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter

logger = logging.getLogger(__name__)

class AbilityType(Enum):
    """Ability type enumeration with game-specific categories."""
    ACTIVE = auto()          # Manually activated abilities
    PASSIVE = auto()         # Always-active abilities
    ULTIMATE = auto()        # High-power, long-cooldown abilities
    SYNERGY = auto()         # Multi-character combination abilities
    ENVIRONMENTAL = auto()   # Environment-interaction abilities

class AbilityTarget(Enum):
    """Ability target type enumeration."""
    SELF = auto()           # Targets the caster
    ENEMY = auto()          # Targets enemies
    ALLY = auto()           # Targets allies
    AREA = auto()           # Area of effect
    POSITION = auto()       # Specific position
    DIRECTION = auto()      # Directional attack

@dataclass
class AbilityMetadata:
    """Comprehensive ability metadata container."""
    name: str
    display_name: str
    description: str
    ability_type: AbilityType
    target_type: AbilityTarget
    cooldown: float
    energy_cost: float
    range: float
    damage: float = 0.0
    healing: float = 0.0
    duration: float = 0.0
    area_radius: float = 0.0
    level_requirement: int = 1
    elemental_type: str = "neutral"
    animation_name: str = ""
    sound_effect: str = ""
    visual_effect: str = ""

class BaseAbility(ABC):
    """
    Abstract base class for all character abilities.
    
    Provides comprehensive ability functionality including:
    - Cooldown management with precision timing
    - Energy cost validation and consumption
    - Target validation and range checking
    - Effect application with event integration
    - Animation and sound coordination
    - Level-based scaling and upgrades
    """
    
    def __init__(self, character: 'ICharacter', metadata: AbilityMetadata):
        """
        Initialize base ability with character reference and metadata.
        
        Args:
            character: Character that owns this ability
            metadata: Ability configuration and properties
        """
        self._character = character
        self._metadata = metadata
        self._last_used = 0.0
        self._is_active = False
        self._effect_start_time = 0.0
        self._upgrade_level = 1
        self._usage_count = 0
        
        # Performance tracking
        self._total_damage_dealt = 0.0
        self._total_healing_done = 0.0
        self._successful_uses = 0
        self._failed_uses = 0
        
        logger.debug(f"Ability {self._metadata.name} initialized for character {character.character_id}")
    
    @property
    def metadata(self) -> AbilityMetadata:
        """Get ability metadata."""
        return self._metadata
    
    @property
    def is_ready(self) -> bool:
        """Check if ability is ready to use (not on cooldown)."""
        return self.cooldown_remaining <= 0.0
    
    @property
    def cooldown_remaining(self) -> float:
        """Get remaining cooldown time in seconds."""
        if self._last_used == 0.0:
            return 0.0
        
        elapsed = time.time() - self._last_used
        remaining = self._metadata.cooldown - elapsed
        return max(0.0, remaining)
    
    @property
    def is_active(self) -> bool:
        """Check if ability is currently active (for duration-based abilities)."""
        if not self._is_active or self._metadata.duration <= 0:
            return False
        
        elapsed = time.time() - self._effect_start_time
        return elapsed < self._metadata.duration
    
    @property
    def upgrade_level(self) -> int:
        """Get current upgrade level."""
        return self._upgrade_level
    
    @property
    def usage_statistics(self) -> Dict[str, Any]:
        """Get ability usage statistics."""
        return {
            "total_uses": self._usage_count,
            "successful_uses": self._successful_uses,
            "failed_uses": self._failed_uses,
            "success_rate": self._successful_uses / max(1, self._usage_count),
            "total_damage_dealt": self._total_damage_dealt,
            "total_healing_done": self._total_healing_done,
            "average_damage_per_use": self._total_damage_dealt / max(1, self._successful_uses),
            "average_healing_per_use": self._total_healing_done / max(1, self._successful_uses)
        }
    
    def can_use(self, target: Optional[Any] = None) -> bool:
        """
        Check if ability can be used with comprehensive validation.
        
        Args:
            target: Optional target for the ability
            
        Returns:
            True if ability can be used
        """
        # Check if character is alive
        if not self._character.is_alive:
            return False
        
        # Check cooldown
        if not self.is_ready:
            return False
        
        # Check energy cost
        if self._metadata.energy_cost > self._character.stats.current_energy:
            return False
        
        # Check level requirement
        if self._character.stats.level < self._metadata.level_requirement:
            return False
        
        # Check character state
        if self._character.state in [CharacterState.STUNNED, CharacterState.DEAD]:
            return False
        
        # Validate target
        if not self._validate_target(target):
            return False
        
        # Custom validation (implemented by subclasses)
        return self._can_use_custom(target)
    
    def use(self, target: Optional[Any] = None, **kwargs) -> bool:
        """
        Use the ability with comprehensive effect application.
        
        Args:
            target: Optional target for the ability
            **kwargs: Additional parameters for ability usage
            
        Returns:
            True if ability was used successfully
        """
        if not self.can_use(target):
            self._failed_uses += 1
            return False
        
        try:
            # Record usage
            self._last_used = time.time()
            self._usage_count += 1
            
            # Apply ability effects
            success = self._apply_effects(target, **kwargs)
            
            if success:
                self._successful_uses += 1
                
                # Start duration tracking for persistent effects
                if self._metadata.duration > 0:
                    self._is_active = True
                    self._effect_start_time = time.time()
                
                # Trigger animations and effects
                self._trigger_visual_effects()
                self._trigger_sound_effects()
                
                # Dispatch ability used event
                self._dispatch_ability_used_event(target, **kwargs)
                
                logger.info(f"Ability {self._metadata.name} used successfully by {self._character.character_id}")
            else:
                self._failed_uses += 1
                logger.warning(f"Ability {self._metadata.name} failed to apply effects")
            
            return success
            
        except Exception as e:
            self._failed_uses += 1
            logger.error(f"Error using ability {self._metadata.name}: {e}")
            return False
    
    def update(self, delta_time: float) -> None:
        """
        Update ability state including cooldowns and active effects.
        
        Args:
            delta_time: Time elapsed since last update in seconds
        """
        # Update active effect duration
        if self._is_active and self._metadata.duration > 0:
            elapsed = time.time() - self._effect_start_time
            if elapsed >= self._metadata.duration:
                self._is_active = False
                self._on_effect_end()
        
        # Custom update logic (implemented by subclasses)
        self._update_custom(delta_time)
    
    def upgrade(self, new_level: int) -> bool:
        """
        Upgrade ability to a new level.
        
        Args:
            new_level: New upgrade level
            
        Returns:
            True if upgrade was successful
        """
        if new_level <= self._upgrade_level or new_level > 5:  # Max level 5
            return False
        
        old_level = self._upgrade_level
        self._upgrade_level = new_level
        
        # Apply upgrade bonuses
        self._apply_upgrade_bonuses(old_level, new_level)
        
        logger.info(f"Ability {self._metadata.name} upgraded: {old_level} -> {new_level}")
        return True
    
    def get_effect_description(self) -> str:
        """
        Get human-readable effect description with current stats.
        
        Returns:
            Formatted description string
        """
        base_description = self._metadata.description
        
        # Add current stats
        stats = []
        if self._metadata.damage > 0:
            stats.append(f"Damage: {self._get_scaled_damage():.1f}")
        if self._metadata.healing > 0:
            stats.append(f"Healing: {self._get_scaled_healing():.1f}")
        if self._metadata.energy_cost > 0:
            stats.append(f"Energy: {self._metadata.energy_cost:.1f}")
        if self._metadata.cooldown > 0:
            stats.append(f"Cooldown: {self._metadata.cooldown:.1f}s")
        if self._metadata.range > 0:
            stats.append(f"Range: {self._metadata.range:.1f}")
        
        if stats:
            return f"{base_description}\n\n{' | '.join(stats)}"
        return base_description
    
    # Abstract methods (must be implemented by subclasses)
    @abstractmethod
    def _apply_effects(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Apply the ability's effects. Must be implemented by subclasses."""
        pass
    
    # Protected methods (for subclass use)
    def _can_use_custom(self, target: Optional[Any] = None) -> bool:
        """Custom validation logic. Override in subclasses if needed."""
        return True
    
    def _update_custom(self, delta_time: float) -> None:
        """Custom update logic. Override in subclasses if needed."""
        pass
    
    def _on_effect_end(self) -> None:
        """Called when a duration-based effect ends. Override in subclasses if needed."""
        pass
    
    def _apply_upgrade_bonuses(self, old_level: int, new_level: int) -> None:
        """Apply bonuses when upgrading. Override in subclasses for custom bonuses."""
        # Default upgrade bonuses
        level_diff = new_level - old_level
        self._metadata.damage *= (1.0 + level_diff * 0.2)  # 20% damage increase per level
        self._metadata.healing *= (1.0 + level_diff * 0.2)  # 20% healing increase per level
        self._metadata.cooldown *= (1.0 - level_diff * 0.1)  # 10% cooldown reduction per level
    
    def _get_scaled_damage(self) -> float:
        """Get damage scaled by character level and upgrade level."""
        base_damage = self._metadata.damage
        character_scaling = 1.0 + (self._character.stats.level - 1) * 0.1  # 10% per character level
        upgrade_scaling = 1.0 + (self._upgrade_level - 1) * 0.2  # 20% per upgrade level
        return base_damage * character_scaling * upgrade_scaling
    
    def _get_scaled_healing(self) -> float:
        """Get healing scaled by character level and upgrade level."""
        base_healing = self._metadata.healing
        character_scaling = 1.0 + (self._character.stats.level - 1) * 0.1
        upgrade_scaling = 1.0 + (self._upgrade_level - 1) * 0.2
        return base_healing * character_scaling * upgrade_scaling
    
    def _validate_target(self, target: Optional[Any]) -> bool:
        """Validate ability target based on target type."""
        if self._metadata.target_type == AbilityTarget.SELF:
            return target is None or target == self._character
        elif self._metadata.target_type == AbilityTarget.POSITION:
            return target is not None and hasattr(target, 'x') and hasattr(target, 'y')
        elif self._metadata.target_type in [AbilityTarget.ENEMY, AbilityTarget.ALLY]:
            return target is not None and hasattr(target, 'character_id')
        elif self._metadata.target_type == AbilityTarget.AREA:
            return True  # Area abilities don't need specific targets
        elif self._metadata.target_type == AbilityTarget.DIRECTION:
            return target is not None and isinstance(target, (int, float))  # Direction in radians
        
        return True
    
    def _trigger_visual_effects(self) -> None:
        """Trigger visual effects for the ability."""
        if self._metadata.visual_effect and hasattr(self._character, '_visual_effects_system'):
            visual_system = getattr(self._character, '_visual_effects_system')
            if visual_system:
                visual_system.play_effect(
                    self._metadata.visual_effect,
                    self._character.position,
                    duration=self._metadata.duration
                )
    
    def _trigger_sound_effects(self) -> None:
        """Trigger sound effects for the ability."""
        if self._metadata.sound_effect and hasattr(self._character, '_sound_system'):
            sound_system = getattr(self._character, '_sound_system')
            if sound_system:
                sound_system.play_sound(self._metadata.sound_effect)
    
    def _dispatch_ability_used_event(self, target: Optional[Any] = None, **kwargs) -> None:
        """Dispatch ability used event."""
        if hasattr(self._character, '_event_dispatcher'):
            event_dispatcher = getattr(self._character, '_event_dispatcher')
            if event_dispatcher:
                from ..events.character_events import CharacterAbilityUsedEvent
                
                target_position = None
                target_character_id = None
                
                if target:
                    if hasattr(target, 'x') and hasattr(target, 'y'):
                        target_position = (target.x, target.y)
                    elif hasattr(target, 'character_id'):
                        target_character_id = target.character_id
                
                event = CharacterAbilityUsedEvent(
                    character_id=self._character.character_id,
                    ability_id=self._metadata.name,
                    ability_type=self._metadata.ability_type.name,
                    target_position=target_position,
                    target_character_id=target_character_id,
                    ability_power=self._get_scaled_damage() or self._get_scaled_healing(),
                    energy_consumed=self._metadata.energy_cost,
                    cooldown_applied=self._metadata.cooldown,
                    success=True
                )
                
                event_dispatcher.dispatch(event)
```

### Character Factory System

```python
# src/kaiju_guardians/characters/factories/character_factory.py
from typing import Type, Dict, List, Optional, Any, Callable
from abc import ABC, abstractmethod
import logging

from ..interfaces.i_character import ICharacter
from ..interfaces.i_character_factory import ICharacterFactory
from ..implementations.godzilla import Godzilla
from ..implementations.kong import Kong
from ..implementations.suko import Suko
from ..base.character_stats import CharacterStats, Position
from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)

class CharacterFactory(ICharacterFactory):
    """
    Main character factory with dependency injection integration.
    
    Provides centralized character creation with:
    - Type-safe character instantiation
    - Dependency injection for character systems
    - Configuration-based character setup
    - Performance monitoring and caching
    - Event integration for character lifecycle
    """
    
    def __init__(self, container: IContainer):
        """
        Initialize character factory with DI container.
        
        Args:
            container: Dependency injection container
        """
        self._container = container
        self._character_types: Dict[str, Type[ICharacter]] = {}
        self._character_configs: Dict[str, Dict[str, Any]] = {}
        self._created_characters: Dict[str, ICharacter] = {}
        self._creation_count = 0
        
        # Register default character types
        self._register_default_types()
        
        logger.info("CharacterFactory initialized with DI container")
    
    def create_character(
        self,
        character_type: str,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        custom_stats: Optional[CharacterStats] = None,
        **kwargs
    ) -> ICharacter:
        """
        Create a character instance with full system integration.
        
        Args:
            character_type: Type of character to create (godzilla, kong, suko)
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position in game world
            custom_stats: Optional custom statistics
            **kwargs: Additional character-specific parameters
            
        Returns:
            Fully initialized character instance
            
        Raises:
            ValueError: If character type is not supported
            RuntimeError: If character creation fails
        """
        if character_type not in self._character_types:
            raise ValueError(f"Unsupported character type: {character_type}")
        
        try:
            # Generate ID if not provided
            if character_id is None:
                character_id = f"{character_type}_{self._creation_count:04d}"
                self._creation_count += 1
            
            # Get character class
            character_class = self._character_types[character_type]
            
            # Create character instance
            character = character_class(
                character_id=character_id,
                level=level,
                initial_position=position,
                initial_stats=custom_stats,
                **kwargs
            )
            
            # Inject dependencies
            self._inject_dependencies(character)
            
            # Apply configuration
            self._apply_configuration(character, character_type)
            
            # Register with container for management
            self._created_characters[character_id] = character
            
            # Dispatch creation event
            self._dispatch_character_created_event(character)
            
            logger.info(f"Created character: {character_type} ({character_id}) at level {level}")
            return character
            
        except Exception as e:
            logger.error(f"Failed to create character {character_type}: {e}")
            raise RuntimeError(f"Character creation failed: {e}")
    
    def create_godzilla(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None
    ) -> Godzilla:
        """
        Create Godzilla character with specific configuration.
        
        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            
        Returns:
            Godzilla character instance
        """
        character = self.create_character(
            character_type="godzilla",
            character_id=character_id,
            level=level,
            position=position,
            abilities=abilities or []
        )
        return character
    
    def create_kong(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None
    ) -> Kong:
        """
        Create Kong character with specific configuration.
        
        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            
        Returns:
            Kong character instance
        """
        character = self.create_character(
            character_type="kong",
            character_id=character_id,
            level=level,
            position=position,
            abilities=abilities or []
        )
        return character
    
    def create_suko(
        self,
        character_id: Optional[str] = None,
        level: int = 1,
        position: Optional[Position] = None,
        abilities: Optional[List[str]] = None
    ) -> Suko:
        """
        Create Suko character with specific configuration.
        
        Args:
            character_id: Optional unique identifier
            level: Starting character level
            position: Starting position
            abilities: Optional list of abilities to unlock
            
        Returns:
            Suko character instance
        """
        character = self.create_character(
            character_type="suko",
            character_id=character_id,
            level=level,
            position=position,
            abilities=abilities or []
        )
        return character
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported character types."""
        return list(self._character_types.keys())
    
    def get_character_config(self, character_type: str) -> Dict[str, Any]:
        """Get configuration for a character type."""
        return self._character_configs.get(character_type, {}).copy()
    
    def register_character_type(
        self,
        character_type: str,
        character_class: Type[ICharacter],
        config: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Register a new character type with the factory.
        
        Args:
            character_type: Type identifier string
            character_class: Character class to instantiate
            config: Optional configuration for the character type
        """
        self._character_types[character_type] = character_class
        self._character_configs[character_type] = config or {}
        logger.info(f"Registered character type: {character_type}")
    
    def get_created_characters(self) -> Dict[str, ICharacter]:
        """Get all characters created by this factory."""
        return self._created_characters.copy()
    
    def get_creation_statistics(self) -> Dict[str, Any]:
        """Get factory creation statistics."""
        type_counts = {}
        for character in self._created_characters.values():
            char_type = character.character_type
            type_counts[char_type] = type_counts.get(char_type, 0) + 1
        
        return {
            "total_created": len(self._created_characters),
            "creation_count": self._creation_count,
            "supported_types": len(self._character_types),
            "type_distribution": type_counts,
            "active_characters": len([c for c in self._created_characters.values() if c.is_alive])
        }
    
    # Private methods
    def _register_default_types(self) -> None:
        """Register default character types."""
        self.register_character_type("godzilla", Godzilla, {
            "default_abilities": ["atomic_breath", "tectonic_roar", "radiation_pulse"],
            "elemental_affinity": "radiation_oceanic",
            "combat_style": "area_control_elemental_burst",
            "base_health_multiplier": 2.0,
            "base_energy_multiplier": 1.5
        })
        
        self.register_character_type("kong", Kong, {
            "default_abilities": ["thunder_slam", "titan_grapple", "trial_echo"],
            "elemental_affinity": "earth_thunder",
            "combat_style": "melee_brawler_tactical_grappler",
            "base_health_multiplier": 1.8,
            "base_energy_multiplier": 1.2
        })
        
        self.register_character_type("suko", Suko, {
            "default_abilities": ["heat_dash", "crystal_trap", "tunnel_instinct"],
            "elemental_affinity": "heat_kinetic",
            "combat_style": "speed_skirmisher_environmental_manipulator",
            "base_health_multiplier": 1.2,
            "base_energy_multiplier": 1.8
        })
    
    def _inject_dependencies(self, character: ICharacter) -> None:
        """Inject dependencies into character instance."""
        try:
            # Inject event dispatcher
            if self._container.is_registered('IEventDispatcher'):
                event_dispatcher = self._container.resolve('IEventDispatcher')
                setattr(character, '_event_dispatcher', event_dispatcher)
            
            # Inject physics system
            if self._container.is_registered('IPhysicsSystem'):
                physics_system = self._container.resolve('IPhysicsSystem')
                setattr(character, '_physics_system', physics_system)
            
            # Inject collision system
            if self._container.is_registered('ICollisionSystem'):
                collision_system = self._container.resolve('ICollisionSystem')
                setattr(character, '_collision_system', collision_system)
            
            # Inject animation system
            if self._container.is_registered('IAnimationSystem'):
                animation_system = self._container.resolve('IAnimationSystem')
                setattr(character, '_animation_system', animation_system)
            
            # Inject sound system
            if self._container.is_registered('ISoundSystem'):
                sound_system = self._container.resolve('ISoundSystem')
                setattr(character, '_sound_system', sound_system)
            
            # Inject visual effects system
            if self._container.is_registered('IVisualEffectsSystem'):
                visual_effects_system = self._container.resolve('IVisualEffectsSystem')
                setattr(character, '_visual_effects_system', visual_effects_system)
            
            logger.debug(f"Dependencies injected for character: {character.character_id}")
            
        except Exception as e:
            logger.warning(f"Failed to inject some dependencies: {e}")
    
    def _apply_configuration(self, character: ICharacter, character_type: str) -> None:
        """Apply type