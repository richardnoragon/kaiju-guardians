#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Tactical Positioning System
Strategic positioning mechanics for enhanced combat gameplay.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from ..interfaces.i_combat_system import ICombatParticipant

logger = logging.getLogger(__name__)


class PositionType(Enum):
    """Types of tactical positions."""

    HIGH_GROUND = "high_ground"
    LOW_GROUND = "low_ground"
    FLANKING = "flanking"
    COVER = "cover"
    EXPOSED = "exposed"
    CENTRAL = "central"
    CORNER = "corner"
    CHOKEPOINT = "chokepoint"


class CombatZoneType(Enum):
    """Types of combat zones."""

    OPEN_FIELD = "open_field"
    URBAN = "urban"
    UNDERGROUND = "underground"
    VOLCANIC = "volcanic"
    ARCTIC = "arctic"
    UNDERWATER = "underwater"
    AERIAL = "aerial"


@dataclass
class Position:
    """3D position in combat space."""

    x: float
    y: float
    z: float = 0.0

    def distance_to(self, other: "Position") -> float:
        """Calculate 3D distance to another position."""
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def manhattan_distance_to(self, other: "Position") -> float:
        """Calculate Manhattan distance to another position."""
        return abs(self.x - other.x) + abs(self.y - other.y) + abs(self.z - other.z)

    def angle_to(self, other: "Position") -> float:
        """Calculate angle to another position in radians."""
        dx = other.x - self.x
        dy = other.y - self.y
        return math.atan2(dy, dx)


@dataclass
class PositionalBonus:
    """
    Bonuses applied based on tactical positioning.
    """

    position_type: PositionType
    damage_multiplier: float = 1.0
    defense_multiplier: float = 1.0
    accuracy_bonus: float = 0.0
    critical_chance_bonus: float = 0.0
    movement_speed_multiplier: float = 1.0
    special_effects: List[str] = field(default_factory=list)
    duration: Optional[float] = None  # None for permanent positional bonuses

    def apply_to_stats(self, base_stats: Dict[str, float]) -> Dict[str, float]:
        """Apply positional bonuses to base stats."""
        modified_stats = base_stats.copy()

        if "damage" in modified_stats:
            modified_stats["damage"] *= self.damage_multiplier
        if "defense" in modified_stats:
            modified_stats["defense"] *= self.defense_multiplier
        if "accuracy" in modified_stats:
            modified_stats["accuracy"] += self.accuracy_bonus
        if "critical_chance" in modified_stats:
            modified_stats["critical_chance"] += self.critical_chance_bonus
        if "movement_speed" in modified_stats:
            modified_stats["movement_speed"] *= self.movement_speed_multiplier

        return modified_stats


@dataclass
class CombatZone:
    """
    Defines a combat zone with tactical properties.
    """

    zone_id: str
    name: str
    zone_type: CombatZoneType
    dimensions: Tuple[float, float, float]  # width, height, depth
    terrain_modifiers: Dict[str, float] = field(default_factory=dict)
    cover_positions: List[Position] = field(default_factory=list)
    high_ground_positions: List[Position] = field(default_factory=list)
    chokepoints: List[Position] = field(default_factory=list)
    environmental_hazards: List[Dict[str, Any]] = field(default_factory=list)

    def get_terrain_modifier(self, position: Position, modifier_type: str) -> float:
        """Get terrain modifier at specific position."""
        # Base implementation - can be overridden for complex terrain
        return self.terrain_modifiers.get(modifier_type, 1.0)

    def is_valid_position(self, position: Position) -> bool:
        """Check if position is valid within zone boundaries."""
        width, height, depth = self.dimensions
        return (
            0 <= position.x <= width
            and 0 <= position.y <= height
            and 0 <= position.z <= depth
        )


class TacticalPositioningSystem:
    """
    Strategic positioning system for enhanced combat gameplay.

    Features:
    - High ground advantages and penalties
    - Flanking bonuses and detection
    - Cover mechanics and line of sight
    - Environmental positioning effects
    - Dynamic positioning bonuses
    """

    def __init__(self):
        """Initialize the tactical positioning system."""
        self._combat_zones: Dict[str, CombatZone] = {}
        self._participant_positions: Dict[str, Position] = {}
        self._position_bonuses: Dict[PositionType, PositionalBonus] = {}
        self._active_position_effects: Dict[str, List[PositionalBonus]] = {}

        # Initialize default position bonuses
        self._initialize_default_bonuses()

        logger.info("TacticalPositioningSystem initialized")

    def register_combat_zone(self, zone: CombatZone) -> bool:
        """
        Register a new combat zone.

        Args:
            zone: Combat zone to register

        Returns:
            True if registration successful
        """
        if zone.zone_id in self._combat_zones:
            logger.warning(f"Combat zone {zone.zone_id} already exists")
            return False

        self._combat_zones[zone.zone_id] = zone
        logger.info(f"Registered combat zone: {zone.name}")
        return True

    def set_participant_position(
        self, participant: ICombatParticipant, position: Position, zone_id: str
    ) -> bool:
        """
        Set participant position in combat zone.

        Args:
            participant: Combat participant
            position: New position
            zone_id: ID of combat zone

        Returns:
            True if position set successfully
        """
        if zone_id not in self._combat_zones:
            logger.warning(f"Unknown combat zone: {zone_id}")
            return False

        zone = self._combat_zones[zone_id]
        if not zone.is_valid_position(position):
            logger.warning(f"Invalid position {position} for zone {zone_id}")
            return False

        participant_id = participant.combat_id
        self._participant_positions[participant_id] = position

        # Update positional bonuses
        self._update_positional_bonuses(participant, position, zone)

        logger.debug(
            f"Set position for {participant_id}: "
            f"({position.x:.1f}, {position.y:.1f}, {position.z:.1f})"
        )
        return True

    def get_participant_position(
        self, participant: ICombatParticipant
    ) -> Optional[Position]:
        """Get current position of participant."""
        return self._participant_positions.get(participant.combat_id)

    def calculate_positioning_bonuses(
        self, attacker: ICombatParticipant, target: ICombatParticipant, zone_id: str
    ) -> Dict[str, Any]:
        """
        Calculate positioning bonuses for an attack.

        Args:
            attacker: Attacking participant
            target: Target participant
            zone_id: Combat zone ID

        Returns:
            Dictionary with positioning bonuses and effects
        """
        attacker_pos = self.get_participant_position(attacker)
        target_pos = self.get_participant_position(target)

        if not attacker_pos or not target_pos or zone_id not in self._combat_zones:
            return {"damage_multiplier": 1.0, "accuracy_bonus": 0.0}

        zone = self._combat_zones[zone_id]
        bonuses = {
            "damage_multiplier": 1.0,
            "accuracy_bonus": 0.0,
            "critical_chance_bonus": 0.0,
            "special_effects": [],
            "position_advantages": [],
        }

        # High ground advantage
        height_diff = attacker_pos.z - target_pos.z
        if height_diff > 2.0:  # Significant height advantage
            bonuses["damage_multiplier"] *= 1.15
            bonuses["accuracy_bonus"] += 0.1
            bonuses["position_advantages"].append("high_ground")
        elif height_diff < -2.0:  # Height disadvantage
            bonuses["damage_multiplier"] *= 0.9
            bonuses["accuracy_bonus"] -= 0.05
            bonuses["position_advantages"].append("low_ground")

        # Flanking bonus
        if self._is_flanking(attacker_pos, target_pos, zone):
            bonuses["damage_multiplier"] *= 1.2
            bonuses["critical_chance_bonus"] += 0.15
            bonuses["special_effects"].append("flanking_strike")
            bonuses["position_advantages"].append("flanking")

        # Cover penalties/bonuses
        target_cover = self._get_cover_level(target_pos, zone)
        if target_cover > 0.5:  # Target has significant cover
            bonuses["damage_multiplier"] *= 0.8
            bonuses["accuracy_bonus"] -= 0.1

        attacker_cover = self._get_cover_level(attacker_pos, zone)
        if attacker_cover > 0.3:  # Attacker has some cover
            bonuses["special_effects"].append("protected_position")

        # Distance-based modifiers
        distance = attacker_pos.distance_to(target_pos)
        if distance < 3.0:  # Close range
            bonuses["damage_multiplier"] *= 1.1
            bonuses["position_advantages"].append("close_range")
        elif distance > 15.0:  # Long range
            bonuses["accuracy_bonus"] -= 0.15
            bonuses["position_advantages"].append("long_range")

        # Zone-specific modifiers
        zone_modifiers = self._get_zone_modifiers(attacker_pos, zone)
        for modifier, value in zone_modifiers.items():
            if modifier in bonuses:
                if "multiplier" in modifier:
                    bonuses[modifier] *= value
                else:
                    bonuses[modifier] += value

        return bonuses

    def get_movement_options(
        self, participant: ICombatParticipant, zone_id: str, movement_range: float
    ) -> List[Position]:
        """
        Get valid movement positions for participant.

        Args:
            participant: Combat participant
            zone_id: Combat zone ID
            movement_range: Maximum movement distance

        Returns:
            List of valid movement positions
        """
        current_pos = self.get_participant_position(participant)
        if not current_pos or zone_id not in self._combat_zones:
            return []

        zone = self._combat_zones[zone_id]
        valid_positions = []

        # Sample positions in movement range
        step_size = 1.0
        for dx in range(int(-movement_range), int(movement_range + 1), int(step_size)):
            for dy in range(
                int(-movement_range), int(movement_range + 1), int(step_size)
            ):
                for dz in range(-2, 3):  # Limited vertical movement
                    new_pos = Position(
                        current_pos.x + dx, current_pos.y + dy, current_pos.z + dz
                    )

                    # Check if position is valid and within range
                    if (
                        zone.is_valid_position(new_pos)
                        and current_pos.distance_to(new_pos) <= movement_range
                    ):

                        # Check for obstacles (simplified)
                        if self._is_position_clear(new_pos, zone):
                            valid_positions.append(new_pos)

        return valid_positions

    def _update_positional_bonuses(
        self, participant: ICombatParticipant, position: Position, zone: CombatZone
    ) -> None:
        """Update active positional bonuses for participant."""
        participant_id = participant.combat_id
        active_bonuses = []

        # Check for high ground
        if self._is_high_ground(position, zone):
            if PositionType.HIGH_GROUND in self._position_bonuses:
                active_bonuses.append(self._position_bonuses[PositionType.HIGH_GROUND])

        # Check for cover
        cover_level = self._get_cover_level(position, zone)
        if cover_level > 0.5:
            if PositionType.COVER in self._position_bonuses:
                active_bonuses.append(self._position_bonuses[PositionType.COVER])

        # Check for chokepoint
        if self._is_chokepoint(position, zone):
            if PositionType.CHOKEPOINT in self._position_bonuses:
                active_bonuses.append(self._position_bonuses[PositionType.CHOKEPOINT])

        self._active_position_effects[participant_id] = active_bonuses

        if active_bonuses:
            bonus_names = [bonus.position_type.value for bonus in active_bonuses]
            logger.debug(
                f"Applied positional bonuses to {participant_id}: {bonus_names}"
            )

    def _is_flanking(
        self, attacker_pos: Position, target_pos: Position, zone: CombatZone
    ) -> bool:
        """Check if attacker is in flanking position."""
        # Simplified flanking check - can be enhanced
        distance = attacker_pos.distance_to(target_pos)

        # Must be within flanking range
        if distance > 8.0:
            return False

        # Check if attacker is to the side or behind target
        # This is a simplified version - in real implementation,
        # you'd check target facing direction
        angle_diff = abs(attacker_pos.angle_to(target_pos))
        return angle_diff > math.pi / 3  # 60 degrees

    def _get_cover_level(self, position: Position, zone: CombatZone) -> float:
        """Get cover level at position (0.0 = no cover, 1.0 = full cover)."""
        # Check distance to nearest cover position
        if not zone.cover_positions:
            return 0.0

        min_distance = min(
            position.distance_to(cover_pos) for cover_pos in zone.cover_positions
        )

        # Cover effectiveness decreases with distance
        if min_distance <= 1.0:
            return 1.0
        elif min_distance <= 3.0:
            return 1.0 - (min_distance - 1.0) / 2.0
        else:
            return 0.0

    def _is_high_ground(self, position: Position, zone: CombatZone) -> bool:
        """Check if position is on high ground."""
        return any(
            position.distance_to(high_pos) <= 2.0
            for high_pos in zone.high_ground_positions
        )

    def _is_chokepoint(self, position: Position, zone: CombatZone) -> bool:
        """Check if position is at a chokepoint."""
        return any(
            position.distance_to(choke_pos) <= 1.5 for choke_pos in zone.chokepoints
        )

    def _get_zone_modifiers(
        self, position: Position, zone: CombatZone
    ) -> Dict[str, float]:
        """Get zone-specific modifiers at position."""
        modifiers = {}

        # Apply terrain modifiers based on zone type
        if zone.zone_type == CombatZoneType.UNDERWATER:
            modifiers["movement_speed_multiplier"] = 0.7
            modifiers["accuracy_bonus"] = -0.1
        elif zone.zone_type == CombatZoneType.VOLCANIC:
            modifiers["damage_multiplier"] = 1.1  # Heat enhances some attacks
        elif zone.zone_type == CombatZoneType.ARCTIC:
            modifiers["movement_speed_multiplier"] = 0.8
        elif zone.zone_type == CombatZoneType.AERIAL:
            modifiers["movement_speed_multiplier"] = 1.2
            modifiers["accuracy_bonus"] = 0.05

        return modifiers

    def _is_position_clear(self, position: Position, zone: CombatZone) -> bool:
        """Check if position is clear of obstacles."""
        # Simplified obstacle check
        # In real implementation, would check against obstacle map

        # Check if position conflicts with environmental hazards
        for hazard in zone.environmental_hazards:
            hazard_pos = Position(hazard["x"], hazard["y"], hazard.get("z", 0))
            if position.distance_to(hazard_pos) < hazard.get("radius", 1.0):
                return False

        return True

    def _initialize_default_bonuses(self) -> None:
        """Initialize default positional bonuses."""
        self._position_bonuses = {
            PositionType.HIGH_GROUND: PositionalBonus(
                position_type=PositionType.HIGH_GROUND,
                damage_multiplier=1.15,
                accuracy_bonus=0.1,
                special_effects=["elevated_position"],
            ),
            PositionType.COVER: PositionalBonus(
                position_type=PositionType.COVER,
                defense_multiplier=1.3,
                special_effects=["protected"],
            ),
            PositionType.FLANKING: PositionalBonus(
                position_type=PositionType.FLANKING,
                damage_multiplier=1.25,
                critical_chance_bonus=0.15,
                special_effects=["flanking_strike"],
            ),
            PositionType.CHOKEPOINT: PositionalBonus(
                position_type=PositionType.CHOKEPOINT,
                damage_multiplier=1.1,
                defense_multiplier=1.2,
                special_effects=["defensive_position"],
            ),
        }

        logger.debug("Initialized default positional bonuses")

    def get_positioning_analysis(
        self, participant: ICombatParticipant, zone_id: str
    ) -> Dict[str, Any]:
        """
        Get detailed positioning analysis for participant.

        Args:
            participant: Combat participant
            zone_id: Combat zone ID

        Returns:
            Dictionary with positioning analysis
        """
        position = self.get_participant_position(participant)
        if not position or zone_id not in self._combat_zones:
            return {"error": "Invalid position or zone"}

        zone = self._combat_zones[zone_id]
        participant_id = participant.combat_id

        analysis = {
            "current_position": {"x": position.x, "y": position.y, "z": position.z},
            "position_types": [],
            "active_bonuses": [],
            "tactical_recommendations": [],
            "cover_level": self._get_cover_level(position, zone),
            "elevation_advantage": 0.0,
        }

        # Check position types
        if self._is_high_ground(position, zone):
            analysis["position_types"].append("high_ground")
            analysis["elevation_advantage"] = 1.0

        if analysis["cover_level"] > 0.5:
            analysis["position_types"].append("cover")

        if self._is_chokepoint(position, zone):
            analysis["position_types"].append("chokepoint")

        # Get active bonuses
        active_bonuses = self._active_position_effects.get(participant_id, [])
        for bonus in active_bonuses:
            analysis["active_bonuses"].append(
                {
                    "type": bonus.position_type.value,
                    "damage_multiplier": bonus.damage_multiplier,
                    "defense_multiplier": bonus.defense_multiplier,
                    "special_effects": bonus.special_effects,
                }
            )

        # Generate tactical recommendations
        if analysis["cover_level"] < 0.3:
            analysis["tactical_recommendations"].append("seek_cover")

        if not analysis["position_types"]:
            analysis["tactical_recommendations"].append("find_tactical_position")

        if analysis["elevation_advantage"] < 0.5:
            analysis["tactical_recommendations"].append("gain_high_ground")

        return analysis
