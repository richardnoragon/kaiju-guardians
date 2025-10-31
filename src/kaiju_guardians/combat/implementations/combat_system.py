#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat System Implementation
Main combat system orchestrating damage, status effects, and turns.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from ..interfaces.i_combat_system import (
    CombatAction,
    CombatState,
    DamageType,
    ICombatParticipant,
    ICombatSystem,
    IDamageCalculator,
    IStatusEffectManager,
    ITurnManager,
    StatusEffect,
    StatusEffectType,
)
from .damage_calculator import DamageCalculator
from .status_effect_manager import StatusEffectManager
from .turn_manager import TurnManager

logger = logging.getLogger(__name__)


class CombatSystem(ICombatSystem):
    """
    Main combat system implementation.

    Features:
    - Complete combat encounter management
    - Integration of damage, status effects, and turns
    - Multiple concurrent combat support
    - Real-time combat state tracking
    - Event-driven combat resolution
    - Comprehensive combat logging
    """

    def __init__(
        self,
        damage_calculator: Optional[IDamageCalculator] = None,
        status_manager: Optional[IStatusEffectManager] = None,
        turn_manager: Optional[ITurnManager] = None,
    ):
        """
        Initialize combat system with optional component injection.

        Args:
            damage_calculator: Custom damage calculator
            status_manager: Custom status effect manager
            turn_manager: Custom turn manager
        """
        # Initialize components
        self._damage_calculator = damage_calculator or DamageCalculator()
        self._status_manager = status_manager or StatusEffectManager()
        self._turn_manager = turn_manager or TurnManager()

        # Active combats
        self._active_combats: Dict[str, Dict[str, Any]] = {}

        # Combat state tracking
        self._combat_states: Dict[str, CombatState] = {}

        logger.info("CombatSystem initialized with all components")

    def start_combat(self, participants: List[ICombatParticipant]) -> str:
        """
        Start new combat encounter.

        Args:
            participants: List of combat participants

        Returns:
            Combat ID for the new encounter
        """
        if len(participants) < 2:
            raise ValueError("Need at least 2 participants for combat")

        # Generate unique combat ID
        combat_id = str(uuid.uuid4())

        # Initialize turn manager for this combat
        turn_manager = TurnManager()
        if not turn_manager.initialize_combat(participants):
            raise RuntimeError("Failed to initialize combat")

        # Create combat data
        combat_data = {
            "id": combat_id,
            "participants": {p.combat_id: p for p in participants},
            "turn_manager": turn_manager,
            "start_time": time.time(),
            "total_damage_dealt": 0.0,
            "total_actions": 0,
            "combat_log": [],
        }

        # Store combat
        self._active_combats[combat_id] = combat_data
        self._combat_states[combat_id] = CombatState.TURN_SELECTION

        # Log combat start
        participant_names = [p.combat_id for p in participants]
        self._log_combat_event(
            combat_id,
            "combat_started",
            f"Combat started with participants: {participant_names}",
        )

        logger.info(f"Started combat {combat_id} with {len(participants)} participants")

        return combat_id

    def end_combat(self, combat_id: str) -> Dict[str, Any]:
        """
        End combat and return results.

        Args:
            combat_id: ID of combat to end

        Returns:
            Combat results dictionary
        """
        if combat_id not in self._active_combats:
            raise ValueError(f"Combat {combat_id} not found")

        combat_data = self._active_combats[combat_id]

        # Calculate results
        results = self._calculate_combat_results(combat_id)

        # Clean up
        del self._active_combats[combat_id]
        del self._combat_states[combat_id]

        # Log combat end
        self._log_combat_event(
            combat_id,
            "combat_ended",
            f"Combat ended. Duration: {results['duration']:.1f}s",
        )

        logger.info(f"Ended combat {combat_id}")

        return results

    def get_combat_state(self, combat_id: str) -> CombatState:
        """
        Get current combat state.

        Args:
            combat_id: ID of combat

        Returns:
            Current combat state
        """
        if combat_id not in self._combat_states:
            raise ValueError(f"Combat {combat_id} not found")

        return self._combat_states[combat_id]

    def submit_action(self, combat_id: str, action: CombatAction) -> bool:
        """
        Submit action for current turn.

        Args:
            combat_id: ID of combat
            action: Combat action to submit

        Returns:
            True if action was accepted
        """
        if combat_id not in self._active_combats:
            logger.warning(f"Combat {combat_id} not found")
            return False

        combat_data = self._active_combats[combat_id]
        turn_manager = combat_data["turn_manager"]

        # Validate participant
        if action.actor_id not in combat_data["participants"]:
            logger.warning(f"Unknown participant: {action.actor_id}")
            return False

        # Submit action to turn manager
        if not turn_manager.add_action(action):
            aligned = self._align_turn_to_actor(turn_manager, action.actor_id)
            if not aligned or not turn_manager.add_action(action):
                return False

        self._combat_states[combat_id] = CombatState.ACTION_EXECUTION

        # Log action
        self._log_combat_event(
            combat_id,
            "action_submitted",
            f"{action.actor_id} submitted {action.action_type.value}",
        )

        # Process action immediately
        self._process_action(combat_id, action)

        return True

    def get_available_actions(self, combat_id: str, participant_id: str) -> List[str]:
        """
        Get available actions for participant.

        Args:
            combat_id: ID of combat
            participant_id: ID of participant

        Returns:
            List of available action names
        """
        if combat_id not in self._active_combats:
            return []

        combat_data = self._active_combats[combat_id]
        participant = combat_data["participants"].get(participant_id)

        if not participant:
            return []

        return participant.get_available_actions()

    def get_combat_info(self, combat_id: str) -> Dict[str, Any]:
        """
        Get comprehensive combat information.

        Args:
            combat_id: ID of combat

        Returns:
            Dictionary with combat information
        """
        if combat_id not in self._active_combats:
            raise ValueError(f"Combat {combat_id} not found")

        combat_data = self._active_combats[combat_id]
        turn_manager = combat_data["turn_manager"]

        # Get participant info
        participant_info = {}
        for participant_id, participant in combat_data["participants"].items():
            participant_info[participant_id] = {
                "health": participant.current_health,
                "max_health": participant.max_health,
                "is_alive": participant.is_alive,
                "status_effects": self._status_manager.get_active_effects(
                    participant_id
                ),
                "available_actions": participant.get_available_actions(),
            }

        return {
            "combat_id": combat_id,
            "state": self._combat_states[combat_id].value,
            "participants": participant_info,
            "current_turn": turn_manager.get_current_turn(),
            "turn_order": turn_manager.get_turn_order(),
            "turn_time_remaining": turn_manager.get_turn_time_remaining(),
            "combat_statistics": turn_manager.get_combat_statistics(),
            "total_damage_dealt": combat_data["total_damage_dealt"],
            "total_actions": combat_data["total_actions"],
            "duration": time.time() - combat_data["start_time"],
        }

    def update(self, delta_time: float) -> None:
        """
        Update all active combats.

        Args:
            delta_time: Time elapsed since last update
        """
        # Update status effects
        expired_effects = self._status_manager.update_effects(delta_time)

        # Process expired effects
        for effect in expired_effects:
            self._process_effect_expiration(effect)

        # Update turn timers and advance if needed
        for combat_id in list(self._active_combats.keys()):
            self._update_combat_turn(combat_id, delta_time)

    def _process_action(self, combat_id: str, action: CombatAction) -> None:
        """Process a combat action."""
        combat_data = self._active_combats[combat_id]
        actor = combat_data["participants"][action.actor_id]

        self._combat_states[combat_id] = CombatState.ACTION_EXECUTION

        if action.action_type.value == "attack":
            self._process_attack_action(combat_id, action, actor)
        elif action.action_type.value == "ability":
            self._process_ability_action(combat_id, action, actor)
        elif action.action_type.value == "defend":
            self._process_defend_action(combat_id, action, actor)

        # Increment action counter
        combat_data["total_actions"] += 1

        # Check for combat end
        if combat_data["turn_manager"].is_combat_ended():
            self._combat_states[combat_id] = CombatState.COMBAT_END
        else:
            self._combat_states[combat_id] = CombatState.TURN_END

    def _process_attack_action(
        self, combat_id: str, action: CombatAction, actor: ICombatParticipant
    ) -> None:
        """Process attack action."""
        combat_data = self._active_combats[combat_id]

        for target_id in action.target_ids:
            target = combat_data["participants"].get(target_id)
            if not target or not target.is_alive:
                continue

            # Calculate damage
            base_damage = action.parameters.get("damage", 50.0)
            damage_type = DamageType(action.parameters.get("damage_type", "physical"))

            damage_result = self._damage_calculator.calculate_damage(
                actor, target, base_damage, damage_type, action
            )

            # Apply damage
            target.take_damage(damage_result.final_damage, damage_type, actor.combat_id)

            # Track total damage
            combat_data["total_damage_dealt"] += damage_result.final_damage

            # Log damage
            self._log_combat_event(
                combat_id,
                "damage_dealt",
                f"{actor.combat_id} dealt {damage_result.final_damage:.1f} "
                f"{damage_type.value} damage to {target_id}",
            )

    def _process_ability_action(
        self, combat_id: str, action: CombatAction, actor: ICombatParticipant
    ) -> None:
        """Process ability action."""
        if not action.ability_name:
            return

        ability = actor.get_ability(action.ability_name)
        if not ability:
            logger.warning(f"Ability {action.ability_name} not found")
            return

        # Execute ability (this would call the ability's execute method)
        # For now, we'll simulate basic ability effects

        combat_data = self._active_combats[combat_id]

        # Apply ability effects to targets
        for target_id in action.target_ids:
            target = combat_data["participants"].get(target_id)
            if not target:
                continue

            # Example: Apply status effect from ability
            if hasattr(ability, "status_effect_type"):
                effect = self._status_manager.create_effect(
                    effect_type=ability.status_effect_type,
                    source_id=actor.combat_id,
                    target_id=target_id,
                    duration=5.0,
                    intensity=1.0,
                )
                self._status_manager.apply_effect(effect)

        # Log ability use
        self._log_combat_event(
            combat_id, "ability_used", f"{actor.combat_id} used {action.ability_name}"
        )

    def _process_defend_action(
        self, combat_id: str, action: CombatAction, actor: ICombatParticipant
    ) -> None:
        """Process defend action."""
        # Apply defensive status effect
        shield_effect = self._status_manager.create_effect(
            effect_type=StatusEffectType.SHIELDED,
            source_id=actor.combat_id,
            target_id=actor.combat_id,
            duration=3.0,
            intensity=1.0,
            stat_modifiers={"defense": 0.5},  # +50% defense
        )

        self._status_manager.apply_effect(shield_effect)

        # Log defend action
        self._log_combat_event(
            combat_id, "defend_action", f"{actor.combat_id} is defending"
        )

    def _process_effect_expiration(self, effect: StatusEffect) -> None:
        """Process status effect expiration."""
        logger.debug(
            f"Status effect {effect.effect_type.value} expired on "
            f"{effect.target_id}"
        )

    def _update_combat_turn(self, combat_id: str, delta_time: float) -> None:
        """Update combat turn timing."""
        combat_data = self._active_combats[combat_id]
        turn_manager = combat_data["turn_manager"]

        # Check for turn timeout
        if turn_manager.is_turn_expired():
            turn_manager.force_turn_advance()
            self._combat_states[combat_id] = CombatState.TURN_SELECTION

    def _align_turn_to_actor(self, turn_manager: ITurnManager, actor_id: str) -> bool:
        """Advance turns until the requested actor is active.

        Returns True if the actor becomes active, False otherwise.
        """

        current_turn = turn_manager.get_current_turn()
        if current_turn and current_turn.active_character_id == actor_id:
            return True

        turn_order = turn_manager.get_turn_order()
        if actor_id not in turn_order:
            return False

        for _ in range(len(turn_order)):
            next_turn = turn_manager.advance_turn()
            if next_turn and next_turn.active_character_id == actor_id:
                return True

        return False

    def _calculate_combat_results(self, combat_id: str) -> Dict[str, Any]:
        """Calculate final combat results."""
        combat_data = self._active_combats[combat_id]

        # Determine winners and losers
        alive_participants = [
            p for p in combat_data["participants"].values() if p.is_alive
        ]

        dead_participants = [
            p for p in combat_data["participants"].values() if not p.is_alive
        ]

        return {
            "combat_id": combat_id,
            "duration": time.time() - combat_data["start_time"],
            "total_damage_dealt": combat_data["total_damage_dealt"],
            "total_actions": combat_data["total_actions"],
            "winners": [p.combat_id for p in alive_participants],
            "losers": [p.combat_id for p in dead_participants],
            "combat_log": combat_data["combat_log"],
            "statistics": combat_data["turn_manager"].get_combat_statistics(),
        }

    def _log_combat_event(self, combat_id: str, event_type: str, message: str) -> None:
        """Log combat event."""
        if combat_id in self._active_combats:
            event = {
                "timestamp": time.time(),
                "type": event_type,
                "message": message,
            }
            self._active_combats[combat_id]["combat_log"].append(event)
