#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Environmental Interaction System
Interactive environmental elements and destructible combat environments.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from ..interfaces.i_combat_system import (
    CombatAction,
    DamageType,
    ICombatParticipant,
)

logger = logging.getLogger(__name__)


class ElementType(Enum):
    """Types of environmental elements."""

    DESTRUCTIBLE = "destructible"
    THROWABLE = "throwable"
    CLIMBABLE = "climbable"
    HAZARD = "hazard"
    COVER = "cover"
    PLATFORM = "platform"
    TRIGGER = "trigger"
    INTERACTIVE = "interactive"


class ElementState(Enum):
    """States of environmental elements."""

    INTACT = "intact"
    DAMAGED = "damaged"
    DESTROYED = "destroyed"
    ACTIVATED = "activated"
    DEACTIVATED = "deactivated"
    COOLING_DOWN = "cooling_down"


@dataclass
class InteractiveElement:
    """
    An interactive environmental element in combat.
    """

    element_id: str
    name: str
    element_type: ElementType
    position: Dict[str, float]  # x, y, z coordinates
    state: ElementState = ElementState.INTACT
    max_health: float = 100.0
    current_health: float = 100.0
    damage_threshold: float = 10.0  # Minimum damage to affect element
    interaction_range: float = 3.0
    properties: Dict[str, Any] = field(default_factory=dict)

    # Interaction callbacks
    on_damaged: Optional[Callable] = None
    on_destroyed: Optional[Callable] = None
    on_interaction: Optional[Callable] = None

    def take_damage(self, damage: float, damage_type: DamageType, source: str) -> bool:
        """
        Apply damage to environmental element.

        Args:
            damage: Damage amount
            damage_type: Type of damage
            source: Source of damage

        Returns:
            True if element was affected
        """
        if damage < self.damage_threshold:
            return False

        # Apply type-specific damage modifiers
        modifier = self._get_damage_modifier(damage_type)
        actual_damage = damage * modifier

        old_health = self.current_health
        self.current_health = max(0, self.current_health - actual_damage)

        # Update state based on health
        if self.current_health <= 0 and self.state != ElementState.DESTROYED:
            self.state = ElementState.DESTROYED
            if self.on_destroyed:
                self.on_destroyed(self, source)
        elif self.current_health < self.max_health * 0.3:
            self.state = ElementState.DAMAGED
            if self.on_damaged:
                self.on_damaged(self, actual_damage, source)

        logger.debug(
            f"Element {self.name} took {actual_damage:.1f} damage "
            f"({old_health:.1f} -> {self.current_health:.1f})"
        )

        return True

    def interact(self, participant: ICombatParticipant) -> Dict[str, Any]:
        """
        Interact with environmental element.

        Args:
            participant: Participant attempting interaction

        Returns:
            Dictionary with interaction results
        """
        if self.state == ElementState.DESTROYED:
            return {"success": False, "reason": "element_destroyed"}

        result = {
            "success": True,
            "effects": [],
            "items_gained": [],
            "damage_dealt": 0.0,
        }

        # Type-specific interactions
        if self.element_type == ElementType.THROWABLE:
            result.update(self._handle_throwable_interaction(participant))
        elif self.element_type == ElementType.CLIMBABLE:
            result.update(self._handle_climbable_interaction(participant))
        elif self.element_type == ElementType.TRIGGER:
            result.update(self._handle_trigger_interaction(participant))
        elif self.element_type == ElementType.INTERACTIVE:
            result.update(self._handle_interactive_interaction(participant))

        # Call custom interaction callback
        if self.on_interaction:
            self.on_interaction(self, participant, result)

        logger.info(f"{participant.combat_id} interacted with {self.name}")
        return result

    def _get_damage_modifier(self, damage_type: DamageType) -> float:
        """Get damage modifier based on damage type."""
        # Default modifiers - can be overridden in properties
        modifiers = {
            DamageType.PHYSICAL: 1.0,
            DamageType.ATOMIC: 1.5,  # Atomic damage is very effective
            DamageType.THUNDER: 0.8,
            DamageType.HEAT: 1.2,
            DamageType.COLD: 0.9,
        }

        # Check for custom modifiers in properties
        custom_modifiers = self.properties.get("damage_modifiers", {})
        if damage_type.value in custom_modifiers:
            return custom_modifiers[damage_type.value]

        return modifiers.get(damage_type, 1.0)

    def _handle_throwable_interaction(
        self, participant: ICombatParticipant
    ) -> Dict[str, Any]:
        """Handle interaction with throwable object."""
        if self.state != ElementState.INTACT:
            return {"success": False, "reason": "not_throwable"}

        # Add throwable item to participant's inventory (conceptual)
        item_data = {
            "name": self.name,
            "damage": self.properties.get("throw_damage", 50.0),
            "range": self.properties.get("throw_range", 10.0),
            "area_damage": self.properties.get("area_damage", 20.0),
        }

        # Mark element as taken
        self.state = ElementState.DESTROYED

        return {
            "success": True,
            "items_gained": [item_data],
            "effects": ["gained_throwable"],
        }

    def _handle_climbable_interaction(
        self, participant: ICombatParticipant
    ) -> Dict[str, Any]:
        """Handle interaction with climbable object."""
        if self.state == ElementState.DESTROYED:
            return {"success": False, "reason": "not_climbable"}

        # Provide position bonus for climbing
        height_bonus = self.properties.get("climb_height", 5.0)

        return {
            "success": True,
            "effects": ["climbing", "height_advantage"],
            "position_change": {"z": self.position.get("z", 0) + height_bonus},
        }

    def _handle_trigger_interaction(
        self, participant: ICombatParticipant
    ) -> Dict[str, Any]:
        """Handle interaction with trigger object."""
        if self.state == ElementState.COOLING_DOWN:
            return {"success": False, "reason": "cooling_down"}

        # Activate trigger effect
        self.state = ElementState.ACTIVATED

        trigger_type = self.properties.get("trigger_type", "generic")
        effects = []
        damage = 0.0

        if trigger_type == "explosive":
            damage = self.properties.get("explosion_damage", 100.0)
            effects = ["explosion", "knockback"]
        elif trigger_type == "healing":
            effects = ["healing", "regeneration"]
        elif trigger_type == "buff":
            effects = ["stat_boost", "temporary_enhancement"]

        return {"success": True, "effects": effects, "damage_dealt": damage}

    def _handle_interactive_interaction(
        self, participant: ICombatParticipant
    ) -> Dict[str, Any]:
        """Handle interaction with generic interactive object."""
        interaction_type = self.properties.get("interaction_type", "generic")

        if interaction_type == "switch":
            # Toggle state
            if self.state == ElementState.ACTIVATED:
                self.state = ElementState.DEACTIVATED
            else:
                self.state = ElementState.ACTIVATED

            return {"success": True, "effects": [f"switch_{self.state.value}"]}

        return {"success": True, "effects": ["generic_interaction"]}


@dataclass
class EnvironmentalHazard:
    """
    Environmental hazard that affects combat participants.
    """

    hazard_id: str
    name: str
    hazard_type: str  # "lava", "electricity", "poison_gas", etc.
    position: Dict[str, float]
    radius: float = 3.0
    damage_per_second: float = 10.0
    damage_type: DamageType = DamageType.PHYSICAL
    duration: Optional[float] = None  # None for permanent hazards
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    @property
    def is_active(self) -> bool:
        """Check if hazard is still active."""
        if self.duration is None:
            return True
        return time.time() - self.created_at < self.duration

    def affects_position(self, position: Dict[str, float]) -> bool:
        """Check if position is affected by this hazard."""
        if not self.is_active:
            return False

        # Calculate distance from hazard center
        dx = position.get("x", 0) - self.position.get("x", 0)
        dy = position.get("y", 0) - self.position.get("y", 0)
        distance = (dx * dx + dy * dy) ** 0.5

        return distance <= self.radius

    def get_damage_for_position(self, position: Dict[str, float]) -> float:
        """Get damage amount for specific position."""
        if not self.affects_position(position):
            return 0.0

        # Calculate distance-based damage reduction
        dx = position.get("x", 0) - self.position.get("x", 0)
        dy = position.get("y", 0) - self.position.get("y", 0)
        distance = (dx * dx + dy * dy) ** 0.5

        if distance >= self.radius:
            return 0.0

        # Linear damage reduction based on distance
        damage_multiplier = 1.0 - (distance / self.radius)
        return self.damage_per_second * damage_multiplier


class EnvironmentalInteractionSystem:
    """
    System for managing environmental interactions and hazards.

    Features:
    - Destructible environmental elements
    - Interactive objects and triggers
    - Environmental hazards with area effects
    - Dynamic environment modification
    - Character-environment interactions
    """

    def __init__(self):
        """Initialize the environmental interaction system."""
        self._elements: Dict[str, InteractiveElement] = {}
        self._hazards: Dict[str, EnvironmentalHazard] = {}
        self._interaction_history: List[Dict[str, Any]] = []
        self._destruction_callbacks: List[Callable] = []

        logger.info("EnvironmentalInteractionSystem initialized")

    def register_element(self, element: InteractiveElement) -> bool:
        """
        Register an environmental element.

        Args:
            element: Environmental element to register

        Returns:
            True if registration successful
        """
        if element.element_id in self._elements:
            logger.warning(f"Element {element.element_id} already exists")
            return False

        self._elements[element.element_id] = element
        logger.info(f"Registered environmental element: {element.name}")
        return True

    def register_hazard(self, hazard: EnvironmentalHazard) -> bool:
        """
        Register an environmental hazard.

        Args:
            hazard: Environmental hazard to register

        Returns:
            True if registration successful
        """
        if hazard.hazard_id in self._hazards:
            logger.warning(f"Hazard {hazard.hazard_id} already exists")
            return False

        self._hazards[hazard.hazard_id] = hazard
        logger.info(f"Registered environmental hazard: {hazard.name}")
        return True

    def process_area_damage(
        self,
        position: Dict[str, float],
        damage: float,
        damage_type: DamageType,
        radius: float,
        source: str,
    ) -> List[str]:
        """
        Process area damage to environmental elements.

        Args:
            position: Center of damage area
            damage: Damage amount
            damage_type: Type of damage
            radius: Damage radius
            source: Source of damage

        Returns:
            List of affected element IDs
        """
        affected_elements = []

        for element in self._elements.values():
            if element.state == ElementState.DESTROYED:
                continue

            # Calculate distance to element
            dx = element.position.get("x", 0) - position.get("x", 0)
            dy = element.position.get("y", 0) - position.get("y", 0)
            distance = (dx * dx + dy * dy) ** 0.5

            if distance <= radius:
                # Calculate distance-based damage reduction
                damage_multiplier = max(0.3, 1.0 - (distance / radius))
                actual_damage = damage * damage_multiplier

                if element.take_damage(actual_damage, damage_type, source):
                    affected_elements.append(element.element_id)

        if affected_elements:
            logger.info(f"Area damage affected {len(affected_elements)} elements")

        return affected_elements

    def interact_with_element(
        self, participant: ICombatParticipant, element_id: str
    ) -> Dict[str, Any]:
        """
        Interact with environmental element.

        Args:
            participant: Participant attempting interaction
            element_id: ID of element to interact with

        Returns:
            Dictionary with interaction results
        """
        if element_id not in self._elements:
            return {"success": False, "reason": "element_not_found"}

        element = self._elements[element_id]

        # Check interaction range (simplified - would use actual positions)
        # In real implementation, would check participant position vs element position

        result = element.interact(participant)

        # Record interaction
        interaction_record = {
            "timestamp": time.time(),
            "participant_id": participant.combat_id,
            "element_id": element_id,
            "element_name": element.name,
            "result": result,
        }
        self._interaction_history.append(interaction_record)

        return result

    def get_nearby_elements(
        self,
        position: Dict[str, float],
        radius: float = 5.0,
        element_types: Optional[List[ElementType]] = None,
    ) -> List[InteractiveElement]:
        """
        Get environmental elements near position.

        Args:
            position: Center position
            radius: Search radius
            element_types: Filter by element types (optional)

        Returns:
            List of nearby elements
        """
        nearby_elements = []

        for element in self._elements.values():
            if element.state == ElementState.DESTROYED:
                continue

            # Calculate distance
            dx = element.position.get("x", 0) - position.get("x", 0)
            dy = element.position.get("y", 0) - position.get("y", 0)
            distance = (dx * dx + dy * dy) ** 0.5

            if distance <= radius:
                # Check type filter
                if element_types is None or element.element_type in element_types:
                    nearby_elements.append(element)

        return nearby_elements

    def process_hazard_damage(
        self,
        participant: ICombatParticipant,
        position: Dict[str, float],
        delta_time: float,
    ) -> Dict[str, Any]:
        """
        Process environmental hazard damage for participant.

        Args:
            participant: Combat participant
            position: Participant's position
            delta_time: Time elapsed since last update

        Returns:
            Dictionary with hazard damage results
        """
        total_damage = 0.0
        active_hazards = []
        effects_applied = []

        for hazard in self._hazards.values():
            if not hazard.is_active:
                continue

            if hazard.affects_position(position):
                damage_per_second = hazard.get_damage_for_position(position)
                frame_damage = damage_per_second * delta_time

                if frame_damage > 0:
                    total_damage += frame_damage
                    active_hazards.append(hazard.hazard_type)

                    # Apply hazard-specific effects
                    hazard_effects = self._get_hazard_effects(hazard)
                    effects_applied.extend(hazard_effects)

        result = {
            "total_damage": total_damage,
            "damage_type": DamageType.PHYSICAL,  # Default
            "active_hazards": active_hazards,
            "effects_applied": effects_applied,
        }

        if total_damage > 0:
            logger.debug(
                f"{participant.combat_id} took {total_damage:.1f} "
                f"environmental damage from {len(active_hazards)} hazards"
            )

        return result

    def create_hazard(
        self,
        hazard_type: str,
        position: Dict[str, float],
        radius: float = 3.0,
        damage: float = 10.0,
        duration: Optional[float] = None,
    ) -> str:
        """
        Create a new environmental hazard.

        Args:
            hazard_type: Type of hazard
            position: Hazard position
            radius: Effect radius
            damage: Damage per second
            duration: Hazard duration (None for permanent)

        Returns:
            ID of created hazard
        """
        hazard_id = f"{hazard_type}_{len(self._hazards)}_{int(time.time())}"

        # Determine damage type based on hazard type
        damage_type_map = {
            "lava": DamageType.HEAT,
            "electricity": DamageType.THUNDER,
            "acid": DamageType.POISON,
            "ice": DamageType.COLD,
            "radiation": DamageType.ATOMIC,
        }
        damage_type = damage_type_map.get(hazard_type, DamageType.PHYSICAL)

        hazard = EnvironmentalHazard(
            hazard_id=hazard_id,
            name=f"{hazard_type.replace('_', ' ').title()} Hazard",
            hazard_type=hazard_type,
            position=position.copy(),
            radius=radius,
            damage_per_second=damage,
            damage_type=damage_type,
            duration=duration,
        )

        self.register_hazard(hazard)

        logger.info(
            f"Created {hazard_type} hazard at "
            f"({position.get('x', 0):.1f}, {position.get('y', 0):.1f})"
        )

        return hazard_id

    def _get_hazard_effects(self, hazard: EnvironmentalHazard) -> List[str]:
        """Get additional effects for hazard type."""
        effect_map = {
            "lava": ["burning", "movement_slow"],
            "electricity": ["stunned", "energy_drain"],
            "acid": ["poisoned", "armor_reduction"],
            "ice": ["slowed", "frozen"],
            "radiation": ["poisoned", "stat_reduction"],
        }

        return effect_map.get(hazard.hazard_type, [])

    def cleanup_expired_hazards(self) -> int:
        """Remove expired hazards."""
        expired_hazards = []

        for hazard_id, hazard in self._hazards.items():
            if not hazard.is_active:
                expired_hazards.append(hazard_id)

        for hazard_id in expired_hazards:
            del self._hazards[hazard_id]

        if expired_hazards:
            logger.debug(f"Cleaned up {len(expired_hazards)} expired hazards")

        return len(expired_hazards)

    def get_interaction_statistics(self) -> Dict[str, Any]:
        """Get environmental interaction statistics."""
        total_interactions = len(self._interaction_history)

        if total_interactions == 0:
            return {"total_interactions": 0}

        # Count interactions by type
        interactions_by_type = {}
        successful_interactions = 0

        for interaction in self._interaction_history:
            element_name = interaction["element_name"]
            interactions_by_type[element_name] = (
                interactions_by_type.get(element_name, 0) + 1
            )

            if interaction["result"].get("success", False):
                successful_interactions += 1

        success_rate = successful_interactions / total_interactions

        return {
            "total_interactions": total_interactions,
            "successful_interactions": successful_interactions,
            "success_rate": success_rate,
            "interactions_by_element": interactions_by_type,
            "active_elements": len(
                [
                    e
                    for e in self._elements.values()
                    if e.state != ElementState.DESTROYED
                ]
            ),
            "active_hazards": len([h for h in self._hazards.values() if h.is_active]),
        }
