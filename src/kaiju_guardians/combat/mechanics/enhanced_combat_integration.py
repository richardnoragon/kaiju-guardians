#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Enhanced Combat Integration
Integration layer for advanced combat mechanics with existing combat system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
import time
from typing import Any, Dict, List, Optional

from ..implementations.combat_system import CombatSystem
from ..interfaces.i_combat_system import (
    CombatAction,
    CombatState,
    DamageResult,
    DamageType,
    ICombatParticipant,
    ICombatSystem,
)
from .combo_system import ComboSystem
from .environmental_interaction import (
    EnvironmentalHazard,
    EnvironmentalInteractionSystem,
    InteractiveElement,
)
from .tactical_positioning import CombatZone, Position, TacticalPositioningSystem

logger = logging.getLogger(__name__)


class EnhancedCombatSystem(ICombatSystem):
    """
    Enhanced combat system integrating advanced mechanics.

    Features:
    - Combo system integration
    - Tactical positioning mechanics
    - Environmental interaction support
    - Enhanced damage calculation
    - Advanced combat analytics
    """

    def __init__(self, base_combat_system: CombatSystem):
        """
        Initialize enhanced combat system.

        Args:
            base_combat_system: Base combat system to enhance
        """
        self._base_combat = base_combat_system
        self._combo_system = ComboSystem()
        self._positioning_system = TacticalPositioningSystem()
        self._environmental_system = EnvironmentalInteractionSystem()

        # Enhanced combat data
        self._combat_zones: Dict[str, str] = {}  # combat_id -> zone_id
        self._combat_analytics: Dict[str, Dict[str, Any]] = {}
        self._enhanced_features_enabled: Dict[str, bool] = {
            "combo_system": True,
            "tactical_positioning": True,
            "environmental_interaction": True,
            "advanced_analytics": True,
        }

        logger.info("EnhancedCombatSystem initialized with all mechanics")

    def start_combat(
        self, participants: List[ICombatParticipant], zone_id: Optional[str] = None
    ) -> str:
        """
        Start enhanced combat encounter.

        Args:
            participants: List of combat participants
            zone_id: Optional combat zone ID for tactical positioning

        Returns:
            Combat ID for the new encounter
        """
        # Start base combat
        combat_id = self._base_combat.start_combat(participants)

        # Store zone association
        if zone_id:
            self._combat_zones[combat_id] = zone_id

            # Set initial positions for participants
            self._initialize_participant_positions(participants, zone_id, combat_id)

        # Initialize combat analytics
        self._combat_analytics[combat_id] = {
            "start_time": time.time(),
            "combos_attempted": 0,
            "combos_completed": 0,
            "environmental_interactions": 0,
            "positioning_bonuses_applied": 0,
            "total_enhanced_damage": 0.0,
        }

        logger.info(f"Started enhanced combat {combat_id} in zone {zone_id}")
        return combat_id

    def end_combat(self, combat_id: str) -> Dict[str, Any]:
        """
        End enhanced combat and return comprehensive results.

        Args:
            combat_id: ID of combat to end

        Returns:
            Enhanced combat results with analytics
        """
        # Get base combat results
        base_results = self._base_combat.end_combat(combat_id)

        # Add enhanced analytics
        if combat_id in self._combat_analytics:
            analytics = self._combat_analytics[combat_id]
            analytics["end_time"] = time.time()
            analytics["duration"] = analytics["end_time"] - analytics["start_time"]

            # Get system statistics
            combo_stats = self._combo_system.get_combo_statistics()
            environmental_stats = (
                self._environmental_system.get_interaction_statistics()
            )

            base_results.update(
                {
                    "enhanced_analytics": analytics,
                    "combo_statistics": combo_stats,
                    "environmental_statistics": environmental_stats,
                }
            )

        # Cleanup
        if combat_id in self._combat_zones:
            del self._combat_zones[combat_id]
        if combat_id in self._combat_analytics:
            del self._combat_analytics[combat_id]

        # Cleanup expired combos and hazards
        self._combo_system.cleanup_expired_combos()
        self._environmental_system.cleanup_expired_hazards()

        logger.info(f"Ended enhanced combat {combat_id}")
        return base_results

    def get_combat_state(self, combat_id: str) -> CombatState:
        """Get current combat state."""
        return self._base_combat.get_combat_state(combat_id)

    def submit_action(self, combat_id: str, action: CombatAction) -> bool:
        """
        Submit enhanced combat action with mechanics processing.

        Args:
            combat_id: ID of combat
            action: Combat action to submit

        Returns:
            True if action was accepted and processed
        """
        # Get participant
        combat_info = self._base_combat.get_combat_info(combat_id)
        participants = combat_info.get("participants", {})

        if action.actor_id not in participants:
            return False

        participant = self._get_participant_from_info(
            participants[action.actor_id], action.actor_id
        )

        if not participant:
            return False

        # Process enhanced mechanics before base action
        enhanced_result = self._process_enhanced_action(combat_id, participant, action)

        # Submit to base combat system
        base_success = self._base_combat.submit_action(combat_id, action)

        if base_success and enhanced_result:
            # Apply enhanced effects
            self._apply_enhanced_effects(combat_id, enhanced_result)

        return base_success

    def get_available_actions(self, combat_id: str, participant_id: str) -> List[str]:
        """Get available actions including enhanced mechanics."""
        base_actions = self._base_combat.get_available_actions(
            combat_id, participant_id
        )

        # Add environmental interaction actions
        combat_info = self._base_combat.get_combat_info(combat_id)
        if participant_id in combat_info.get("participants", {}):
            participant_info = combat_info["participants"][participant_id]
            participant = self._get_participant_from_info(
                participant_info, participant_id
            )

            if participant:
                environmental_actions = self._get_environmental_actions(
                    participant, combat_id
                )
                base_actions.extend(environmental_actions)

        return base_actions

    def get_combat_info(self, combat_id: str) -> Dict[str, Any]:
        """Get enhanced combat information."""
        base_info = self._base_combat.get_combat_info(combat_id)

        # Add enhanced information
        enhanced_info = {
            "enhanced_features": self._enhanced_features_enabled.copy(),
            "active_combos": len(self._combo_system._active_combos),
            "environmental_elements": len(self._environmental_system._elements),
            "active_hazards": len(
                [h for h in self._environmental_system._hazards.values() if h.is_active]
            ),
        }

        # Add zone information
        if combat_id in self._combat_zones:
            zone_id = self._combat_zones[combat_id]
            enhanced_info["combat_zone"] = zone_id

            # Add positioning information for each participant
            positioning_info = {}
            for participant_id in base_info.get("participants", {}):
                participant_info = base_info["participants"][participant_id]
                participant = self._get_participant_from_info(
                    participant_info, participant_id
                )

                if participant:
                    pos_analysis = self._positioning_system.get_positioning_analysis(
                        participant, zone_id
                    )
                    positioning_info[participant_id] = pos_analysis

            enhanced_info["positioning"] = positioning_info

        # Add analytics
        if combat_id in self._combat_analytics:
            enhanced_info["analytics"] = self._combat_analytics[combat_id].copy()

        base_info.update(enhanced_info)
        return base_info

    def update(self, delta_time: float) -> None:
        """Update enhanced combat systems."""
        # Update base combat
        self._base_combat.update(delta_time)

        # Update environmental hazards
        for combat_id in self._combat_zones:
            combat_info = self._base_combat.get_combat_info(combat_id)
            for participant_id, participant_info in combat_info.get(
                "participants", {}
            ).items():
                participant = self._get_participant_from_info(
                    participant_info, participant_id
                )
                if participant:
                    self._process_environmental_hazards(
                        participant, combat_id, delta_time
                    )

        # Cleanup expired systems
        self._combo_system.cleanup_expired_combos()
        self._environmental_system.cleanup_expired_hazards()

    def _process_enhanced_action(
        self, combat_id: str, participant: ICombatParticipant, action: CombatAction
    ) -> Dict[str, Any]:
        """Process action through enhanced mechanics."""
        result = {
            "combo_result": {},
            "positioning_bonuses": {},
            "environmental_effects": {},
            "total_damage_multiplier": 1.0,
            "special_effects": [],
        }

        # Process combo system
        if self._enhanced_features_enabled["combo_system"]:
            combo_result = self._combo_system.process_action(
                participant, action, context={"combat_id": combat_id}
            )
            result["combo_result"] = combo_result

            if combo_result.get("combo_active"):
                result["total_damage_multiplier"] *= combo_result.get(
                    "damage_multiplier", 1.0
                )
                result["special_effects"].extend(
                    combo_result.get("special_effects", [])
                )

                # Update analytics
                if combat_id in self._combat_analytics:
                    analytics = self._combat_analytics[combat_id]
                    if combo_result.get("combo_advanced"):
                        analytics["combos_attempted"] += 1
                    if combo_result.get("combo_completed"):
                        analytics["combos_completed"] += 1

        # Process tactical positioning
        if (
            self._enhanced_features_enabled["tactical_positioning"]
            and combat_id in self._combat_zones
        ):

            zone_id = self._combat_zones[combat_id]

            # Find target for positioning calculation
            target = None
            if action.target_ids:
                target_id = action.target_ids[0]
                combat_info = self._base_combat.get_combat_info(combat_id)
                if target_id in combat_info.get("participants", {}):
                    target_info = combat_info["participants"][target_id]
                    target = self._get_participant_from_info(target_info, target_id)

            if target:
                positioning_bonuses = (
                    self._positioning_system.calculate_positioning_bonuses(
                        participant, target, zone_id
                    )
                )
                result["positioning_bonuses"] = positioning_bonuses

                result["total_damage_multiplier"] *= positioning_bonuses.get(
                    "damage_multiplier", 1.0
                )
                result["special_effects"].extend(
                    positioning_bonuses.get("special_effects", [])
                )

                # Update analytics
                if combat_id in self._combat_analytics and positioning_bonuses.get(
                    "position_advantages"
                ):
                    self._combat_analytics[combat_id][
                        "positioning_bonuses_applied"
                    ] += 1

        # Process environmental interactions
        if self._enhanced_features_enabled["environmental_interaction"]:
            # Check for area damage to environment
            if action.parameters and action.parameters.get("area_damage"):
                participant_pos = self._positioning_system.get_participant_position(
                    participant
                )
                if participant_pos:
                    position_dict = {
                        "x": participant_pos.x,
                        "y": participant_pos.y,
                        "z": participant_pos.z,
                    }
                    damage = action.parameters.get("damage", 0)
                    radius = action.parameters.get("area_radius", 3.0)

                    affected_elements = self._environmental_system.process_area_damage(
                        position_dict,
                        damage,
                        DamageType.PHYSICAL,
                        radius,
                        participant.combat_id,
                    )

                    if affected_elements:
                        result["environmental_effects"][
                            "affected_elements"
                        ] = affected_elements

                        # Update analytics
                        if combat_id in self._combat_analytics:
                            self._combat_analytics[combat_id][
                                "environmental_interactions"
                            ] += len(affected_elements)

        return result

    def _apply_enhanced_effects(
        self, combat_id: str, enhanced_result: Dict[str, Any]
    ) -> None:
        """Apply enhanced effects to combat."""
        # Update analytics with enhanced damage
        if combat_id in self._combat_analytics:
            multiplier = enhanced_result.get("total_damage_multiplier", 1.0)
            if multiplier > 1.0:
                base_damage = enhanced_result.get("base_damage", 0)
                enhanced_damage = base_damage * (multiplier - 1.0)
                self._combat_analytics[combat_id][
                    "total_enhanced_damage"
                ] += enhanced_damage

    def _get_environmental_actions(
        self, participant: ICombatParticipant, combat_id: str
    ) -> List[str]:
        """Get available environmental interaction actions."""
        actions = []

        # Get participant position
        position = self._positioning_system.get_participant_position(participant)
        if not position:
            return actions

        position_dict = {"x": position.x, "y": position.y, "z": position.z}

        # Find nearby interactive elements
        nearby_elements = self._environmental_system.get_nearby_elements(
            position_dict, radius=5.0
        )

        for element in nearby_elements:
            if element.element_type.value in ["throwable", "interactive", "trigger"]:
                action_name = f"interact_{element.element_id}"
                actions.append(action_name)

        return actions

    def _process_environmental_hazards(
        self, participant: ICombatParticipant, combat_id: str, delta_time: float
    ) -> None:
        """Process environmental hazard damage."""
        position = self._positioning_system.get_participant_position(participant)
        if not position:
            return

        position_dict = {"x": position.x, "y": position.y, "z": position.z}
        hazard_result = self._environmental_system.process_hazard_damage(
            participant, position_dict, delta_time
        )

        if hazard_result["total_damage"] > 0:
            # Apply hazard damage to participant
            participant.take_damage(
                hazard_result["total_damage"],
                hazard_result["damage_type"],
                "environmental_hazard",
            )

    def _initialize_participant_positions(
        self, participants: List[ICombatParticipant], zone_id: str, combat_id: str
    ) -> None:
        """Initialize participant positions in combat zone."""
        if zone_id not in self._positioning_system._combat_zones:
            # Create default zone if not exists
            from .tactical_positioning import CombatZone, CombatZoneType

            default_zone = CombatZone(
                zone_id=zone_id,
                name="Default Combat Zone",
                zone_type=CombatZoneType.OPEN_FIELD,
                dimensions=(50.0, 50.0, 10.0),
            )
            self._positioning_system.register_combat_zone(default_zone)

        # Set initial positions (simplified - equal spacing)
        spacing = 10.0
        for i, participant in enumerate(participants):
            position = Position(x=i * spacing, y=0.0, z=0.0)
            self._positioning_system.set_participant_position(
                participant, position, zone_id
            )

    def _get_participant_from_info(
        self, participant_info: Dict[str, Any], participant_id: str
    ) -> Optional[ICombatParticipant]:
        """Create participant interface from combat info."""
        # This is a simplified implementation
        # In real system, would reconstruct participant from info

        class ParticipantProxy:
            def __init__(self, info: Dict[str, Any], pid: str):
                self.info = info
                self.participant_id = pid

            @property
            def combat_id(self) -> str:
                return self.participant_id

            @property
            def current_health(self) -> float:
                return self.info.get("health", 100.0)

            @property
            def max_health(self) -> float:
                return self.info.get("max_health", 100.0)

            @property
            def is_alive(self) -> bool:
                return self.info.get("is_alive", True)

            def take_damage(
                self, damage: float, damage_type: str, source: str
            ) -> float:
                # Simplified damage application
                return damage

            def get_available_actions(self) -> List[str]:
                return self.info.get("available_actions", [])

            def can_perform_action(self, action: CombatAction) -> bool:
                return True

            def get_elemental_affinity(self) -> str:
                return "physical"

        return ParticipantProxy(participant_info, participant_id)

    # Enhanced system accessors

    @property
    def combo_system(self) -> ComboSystem:
        """Get combo system."""
        return self._combo_system

    @property
    def positioning_system(self) -> TacticalPositioningSystem:
        """Get tactical positioning system."""
        return self._positioning_system

    @property
    def environmental_system(self) -> EnvironmentalInteractionSystem:
        """Get environmental interaction system."""
        return self._environmental_system

    def enable_feature(self, feature_name: str, enabled: bool = True) -> None:
        """Enable or disable enhanced combat features."""
        if feature_name in self._enhanced_features_enabled:
            self._enhanced_features_enabled[feature_name] = enabled
            logger.info(
                f"Feature {feature_name} {'enabled' if enabled else 'disabled'}"
            )

    def get_enhanced_statistics(self) -> Dict[str, Any]:
        """Get comprehensive enhanced combat statistics."""
        combo_stats = self._combo_system.get_combo_statistics()
        environmental_stats = self._environmental_system.get_interaction_statistics()

        total_analytics = {
            "total_combats": len(self._combat_analytics),
            "average_combo_completion_rate": 0.0,
            "total_environmental_interactions": environmental_stats.get(
                "total_interactions", 0
            ),
            "active_combat_zones": len(self._combat_zones),
        }

        # Calculate average combo completion rate
        if combo_stats:
            completion_rates = [
                stats.get("completion_rate", 0.0) for stats in combo_stats.values()
            ]
            if completion_rates:
                total_analytics["average_combo_completion_rate"] = sum(
                    completion_rates
                ) / len(completion_rates)

        return {
            "enhanced_statistics": total_analytics,
            "combo_statistics": combo_stats,
            "environmental_statistics": environmental_stats,
            "active_features": {
                name: enabled
                for name, enabled in self._enhanced_features_enabled.items()
                if enabled
            },
        }


class CombatMechanicsFactory:
    """Factory for creating enhanced combat systems."""

    @staticmethod
    def create_enhanced_combat_system(
        base_combat_system: Optional[CombatSystem] = None,
    ) -> EnhancedCombatSystem:
        """
        Create enhanced combat system.

        Args:
            base_combat_system: Optional base combat system

        Returns:
            Enhanced combat system instance
        """
        if base_combat_system is None:
            from ..implementations.combat_factory import CombatFactory

            factory = CombatFactory()
            base_combat_system = factory.create_combat_system()

        enhanced_system = EnhancedCombatSystem(base_combat_system)

        logger.info("Created enhanced combat system with all mechanics")
        return enhanced_system

    @staticmethod
    def create_test_combat_zone() -> str:
        """Create a test combat zone for development."""
        from .tactical_positioning import CombatZone, CombatZoneType, Position

        zone = CombatZone(
            zone_id="test_arena",
            name="Test Arena",
            zone_type=CombatZoneType.OPEN_FIELD,
            dimensions=(30.0, 30.0, 10.0),
            high_ground_positions=[
                Position(10.0, 10.0, 5.0),
                Position(20.0, 20.0, 5.0),
            ],
            cover_positions=[Position(5.0, 15.0, 0.0), Position(25.0, 15.0, 0.0)],
            chokepoints=[Position(15.0, 10.0, 0.0), Position(15.0, 20.0, 0.0)],
        )

        return zone.zone_id
