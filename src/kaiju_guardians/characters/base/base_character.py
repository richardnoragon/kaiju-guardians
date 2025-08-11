#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Base Character
Abstract base character implementation with comprehensive systems.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .character_stats import CharacterStats, Position
from ..interfaces.i_character import ICharacter, CharacterState, MovementType
from ..exceptions.character_exceptions import (
    InvalidCharacterStateException,
    AbilityNotAvailableException,
    InsufficientEnergyException,
)

if TYPE_CHECKING:
    from ..interfaces.i_ability import IAbility

logger = logging.getLogger(__name__)


class BaseCharacter(ICharacter, ABC):
    """
    Abstract base character implementation with comprehensive systems.

    Provides core functionality for character management including:
    - Health and energy systems with regeneration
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
        initial_position: Optional[Position] = None,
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
        self._abilities: Dict[str, "IAbility"] = {}
        self._ability_cooldowns: Dict[str, float] = {}
        self._active_effects: List[Any] = []  # Status effects

        # Timing and lifecycle
        self._created_at = time.time()
        self._last_update = time.time()
        self._state_change_time = time.time()

        # Movement tracking
        self._last_position = Position(self._position.x, self._position.y)
        self._movement_speed = 0.0
        self._facing_direction = 0.0  # Radians

        # System integrations (injected via DI)
        self._event_dispatcher: Optional[Any] = None
        self._physics_system: Optional[Any] = None
        self._collision_system: Optional[Any] = None
        self._animation_system: Optional[Any] = None
        self._sound_system: Optional[Any] = None
        self._visual_effects_system: Optional[Any] = None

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
        return self._stats.copy()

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
    def abilities(self) -> Dict[str, "IAbility"]:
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

    def use_ability(
        self, ability_name: str, target: Optional[Any] = None, **kwargs
    ) -> bool:
        """
        Use a character ability with comprehensive validation and handling.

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

        if not self.can_act():
            raise InvalidCharacterStateException(
                f"Character {self._name} cannot act in state {self._state.name}",
                current_state=self._state.name,
                operation="use_ability",
                character_id=self._character_id,
            )

        if ability_name not in self._abilities:
            raise AbilityNotAvailableException(
                f"Character {self._name} does not have ability: {ability_name}",
                ability_name=ability_name,
                available_abilities=list(self._abilities.keys()),
                character_id=self._character_id,
            )

        ability = self._abilities[ability_name]

        # Check if ability can be used
        if not ability.can_use(target):
            logger.debug(f"Ability {ability_name} cannot be used by {self._name}")
            return False

        # Check energy cost
        if ability.metadata.energy_cost > self._stats.current_energy:
            raise InsufficientEnergyException(
                f"Insufficient energy for {ability_name}: need "
                f"{ability.metadata.energy_cost}, have {self._stats.current_energy}",
                ability_name=ability_name,
                required_energy=ability.metadata.energy_cost,
                current_energy=self._stats.current_energy,
                character_id=self._character_id,
            )

        # Use the ability
        if ability.use(target, **kwargs):
            # Consume energy
            self._stats.current_energy = max(
                0, self._stats.current_energy - ability.metadata.energy_cost
            )

            # Change state if necessary
            if ability.metadata.ability_type.name == "ACTIVE":
                self._change_state(CharacterState.USING_ABILITY)

            # Dispatch event
            self._dispatch_ability_used_event(ability_name, target, **kwargs)

            logger.info(f"Character {self._name} used ability: {ability_name}")
            return True

        return False

    def take_damage(
        self, amount: float, damage_type: str = "physical", source: Optional[str] = None
    ) -> float:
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

        old_health = self._stats.current_health
        actual_damage = self._stats.take_damage(amount, damage_type)

        # Check for death
        if self._stats.current_health <= 0:
            self._change_state(CharacterState.DEAD)

        # Dispatch event
        self._dispatch_health_changed_event(
            old_health, self._stats.current_health, damage_source=source
        )

        logger.info(
            f"Character {self._name} took {actual_damage} {damage_type} "
            f"damage from {source}"
        )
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
        actual_healing = self._stats.heal(amount)

        # Dispatch event
        if actual_healing > 0:
            self._dispatch_health_changed_event(
                old_health, self._stats.current_health, healing_source=source
            )
            logger.info(f"Character {self._name} healed {actual_healing} from {source}")

        return actual_healing

    def move_to(
        self, target_position: Position, movement_type: MovementType = MovementType.WALK
    ) -> bool:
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
            return self._physics_system.move_character(
                self, target_position, movement_type
            )
        else:
            # Simple direct movement
            self._last_position = Position(self._position.x, self._position.y)
            self._position = target_position
            self._change_state(CharacterState.MOVING)

            # Dispatch event
            self._dispatch_movement_event(
                self._last_position, self._position, movement_type
            )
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
        leveled_up = self._stats.add_experience(amount)

        # Dispatch events
        if amount > 0:
            self._dispatch_experience_gained_event(amount)

        if leveled_up:
            self._dispatch_level_up_event(old_level, self._stats.level)
            logger.info(
                f"Character {self._name} leveled up: {old_level} -> {self._stats.level}"
            )

        return leveled_up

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

            logger.debug(
                f"Character {self._name} state changed: "
                f"{old_state.name} -> {new_state.name}"
            )

    def _add_ability(self, ability_name: str, ability: "IAbility") -> None:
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
        if (
            self._stats.health_regen_rate > 0
            and self._stats.current_health < self._stats.max_health
        ):
            old_health = self._stats.current_health
            self._stats.current_health = min(
                self._stats.max_health,
                self._stats.current_health
                + (self._stats.health_regen_rate * delta_time),
            )

            if self._stats.current_health > old_health:
                self._dispatch_health_changed_event(
                    old_health,
                    self._stats.current_health,
                    healing_source="regeneration",
                )

        if (
            self._stats.energy_regen_rate > 0
            and self._stats.current_energy < self._stats.max_energy
        ):
            self._stats.current_energy = min(
                self._stats.max_energy,
                self._stats.current_energy
                + (self._stats.energy_regen_rate * delta_time),
            )

    def _update_abilities(self, delta_time: float) -> None:
        """Update ability cooldowns and states."""
        for ability_name, ability in self._abilities.items():
            ability.update(delta_time)

            # Update cooldown tracking
            if ability_name in self._ability_cooldowns:
                self._ability_cooldowns[ability_name] = max(
                    0, self._ability_cooldowns[ability_name] - delta_time
                )

    def _update_active_effects(self, delta_time: float) -> None:
        """Update active status effects."""
        expired_effects = []

        for effect in self._active_effects:
            if hasattr(effect, "update"):
                effect.update(delta_time)
            if hasattr(effect, "is_expired") and effect.is_expired():
                expired_effects.append(effect)

        # Remove expired effects
        for effect in expired_effects:
            self._active_effects.remove(effect)
            if hasattr(effect, "on_remove"):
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
        if (
            self._state == CharacterState.USING_ABILITY
            and current_time - self._state_change_time > 1.0
        ):
            self._change_state(CharacterState.IDLE)

        # Auto-transition from MOVING to IDLE if not moving
        if (
            self._state == CharacterState.MOVING
            and self._movement_speed < 0.1
            and current_time - self._state_change_time > 0.5
        ):
            self._change_state(CharacterState.IDLE)

    # Event dispatch methods
    def _dispatch_ability_used_event(
        self, ability_name: str, target: Optional[Any], **kwargs
    ) -> None:
        """Dispatch ability used event."""
        if self._event_dispatcher:
            from ..events.character_events import create_ability_used_event

            event = create_ability_used_event(
                character_id=self._character_id,
                ability_id=ability_name,
                ability_type=self._abilities[ability_name].metadata.ability_type.name,
                success=True,
                **kwargs,
            )

            self._event_dispatcher.dispatch(event)

    def _dispatch_health_changed_event(
        self, old_health: float, new_health: float, **kwargs
    ) -> None:
        """Dispatch health changed event."""
        if self._event_dispatcher:
            from ..events.character_events import create_health_changed_event

            event = create_health_changed_event(
                character_id=self._character_id,
                old_health=old_health,
                new_health=new_health,
                max_health=self._stats.max_health,
                **kwargs,
            )

            self._event_dispatcher.dispatch(event)

    def _dispatch_movement_event(
        self,
        old_position: Position,
        new_position: Position,
        movement_type: MovementType,
    ) -> None:
        """Dispatch movement event."""
        if self._event_dispatcher:
            from ..events.character_events import create_character_moved_event

            event = create_character_moved_event(
                character_id=self._character_id,
                old_pos=(old_position.x, old_position.y),
                new_pos=(new_position.x, new_position.y),
                movement_type=movement_type.name.lower(),
            )

            self._event_dispatcher.dispatch(event)

    def _dispatch_state_changed_event(
        self, old_state: CharacterState, new_state: CharacterState
    ) -> None:
        """Dispatch state changed event."""
        if self._event_dispatcher:
            from ..events.character_events import CharacterStateChangedEvent

            event = CharacterStateChangedEvent(
                character_id=self._character_id,
                old_state=old_state.name,
                new_state=new_state.name,
                state_duration=time.time() - self._state_change_time,
            )

            self._event_dispatcher.dispatch(event)

    def _dispatch_level_up_event(self, old_level: int, new_level: int) -> None:
        """Dispatch level up event."""
        if self._event_dispatcher:
            from ..events.character_events import CharacterLevelUpEvent

            event = CharacterLevelUpEvent(
                character_id=self._character_id,
                old_level=old_level,
                new_level=new_level,
                experience_gained=0,  # This would be tracked separately
                total_experience=self._stats.experience,
            )

            self._event_dispatcher.dispatch(event)

    def _dispatch_experience_gained_event(self, amount: int) -> None:
        """Dispatch experience gained event (placeholder for future implementation)."""
        # This would dispatch an experience gained event
        # Implementation depends on the specific event system
        pass

    def __repr__(self) -> str:
        """String representation of the character."""
        return (
            f"{self.__class__.__name__}(id='{self._character_id}', "
            f"name='{self._name}', level={self._stats.level}, "
            f"health={self._stats.current_health:.1f}/{self._stats.max_health:.1f}, "
            f"state={self._state.name})"
        )
