#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combo System Implementation
Advanced combo mechanics for chaining abilities and attacks.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from ..interfaces.i_combat_system import (
    ActionType,
    CombatAction,
    DamageType,
    ICombatParticipant,
)

logger = logging.getLogger(__name__)


class ComboType(Enum):
    """Types of combo chains."""

    BASIC = "basic"  # Simple 2-3 hit combos
    ADVANCED = "advanced"  # Complex 4-5 hit combos
    SIGNATURE = "signature"  # Character-specific ultimate combos
    ELEMENTAL = "elemental"  # Element-based combo chains
    SYNERGY = "synergy"  # Multi-character combos


@dataclass
class ComboNode:
    """
    Individual node in a combo chain.

    Represents a single action or ability that can be part of a combo.
    """

    action_name: str
    action_type: ActionType
    timing_window: float  # Maximum time window for next action (seconds)
    damage_multiplier: float = 1.0
    energy_cost_modifier: float = 1.0
    required_conditions: List[str] = field(default_factory=list)
    status_effects: List[str] = field(default_factory=list)
    animation_speed_modifier: float = 1.0

    def can_execute(
        self, participant: ICombatParticipant, context: Dict[str, Any]
    ) -> bool:
        """Check if this combo node can be executed."""
        # Check required conditions
        for condition in self.required_conditions:
            if not self._check_condition(condition, participant, context):
                return False

        # Check if participant can perform the action
        dummy_action = CombatAction(
            action_id=f"combo_{self.action_name}",
            actor_id=participant.combat_id,
            action_type=self.action_type,
            target_ids=[],
            ability_name=(
                self.action_name if self.action_type == ActionType.ABILITY else None
            ),
        )

        return participant.can_perform_action(dummy_action)

    def _check_condition(
        self, condition: str, participant: ICombatParticipant, context: Dict[str, Any]
    ) -> bool:
        """Check a specific condition for combo execution."""
        if condition == "low_health":
            return participant.current_health < participant.max_health * 0.3
        elif condition == "high_energy":
            if hasattr(participant, "stats"):
                stats = participant.stats
                current_energy = getattr(stats, "current_energy", 100)
                max_energy = getattr(stats, "max_energy", 100)
                return current_energy > max_energy * 0.7
        elif condition == "enemy_stunned":
            return context.get("target_stunned", False)
        elif condition == "environmental_element":
            return len(context.get("environmental_objects", [])) > 0

        return True


@dataclass
class ComboChain:
    """
    A complete combo chain definition.

    Represents a sequence of actions that can be chained together
    for enhanced effects.
    """

    chain_id: str
    name: str
    description: str
    combo_type: ComboType
    character_restrictions: List[str] = field(default_factory=list)
    nodes: List[ComboNode] = field(default_factory=list)
    max_timing_window: float = 5.0  # Overall combo timeout
    damage_bonus: float = 0.0  # Bonus damage for completing combo
    energy_bonus: float = 0.0  # Energy refund for completing combo
    special_effects: List[str] = field(default_factory=list)
    unlock_level: int = 1

    def is_available_for(self, participant: ICombatParticipant) -> bool:
        """Check if this combo is available for the participant."""
        # Check character restrictions
        if self.character_restrictions:
            participant_id = participant.combat_id
            character_match = any(
                restriction in participant_id.lower()
                for restriction in self.character_restrictions
            )
            if not character_match:
                return False

        # Check level requirement
        if hasattr(participant, "stats"):
            level = getattr(participant.stats, "level", 1)
            if level < self.unlock_level:
                return False

        return True

    def get_next_actions(self, current_index: int) -> List[ComboNode]:
        """Get possible next actions in the combo chain."""
        if current_index >= len(self.nodes) - 1:
            return []

        return [self.nodes[current_index + 1]]


@dataclass
class ActiveCombo:
    """
    An active combo being executed.

    Tracks the current state of a combo chain in progress.
    """

    combo_chain: ComboChain
    participant_id: str
    current_index: int = 0
    start_time: float = field(default_factory=time.time)
    last_action_time: float = field(default_factory=time.time)
    actions_executed: List[str] = field(default_factory=list)
    total_damage: float = 0.0

    @property
    def is_expired(self) -> bool:
        """Check if the combo has expired."""
        current_time = time.time()

        # Check overall timeout
        if current_time - self.start_time > self.combo_chain.max_timing_window:
            return True

        # Check action timing window
        if self.current_index < len(self.combo_chain.nodes):
            current_node = self.combo_chain.nodes[self.current_index]
            if current_time - self.last_action_time > current_node.timing_window:
                return True

        return False

    @property
    def is_complete(self) -> bool:
        """Check if the combo is complete."""
        return self.current_index >= len(self.combo_chain.nodes)

    def advance(self, action_name: str, damage_dealt: float = 0.0) -> bool:
        """Advance the combo to the next action."""
        if self.is_expired or self.is_complete:
            return False

        current_node = self.combo_chain.nodes[self.current_index]
        if current_node.action_name != action_name:
            return False

        self.actions_executed.append(action_name)
        self.total_damage += damage_dealt
        self.current_index += 1
        self.last_action_time = time.time()

        return True


class ComboSystem:
    """
    Advanced combo system for chaining abilities and attacks.

    Features:
    - Character-specific combo chains
    - Timing-based execution windows
    - Damage and effect bonuses
    - Multi-character synergy combos
    - Environmental interaction combos
    """

    def __init__(self):
        """Initialize the combo system."""
        self._combo_chains: Dict[str, ComboChain] = {}
        self._active_combos: Dict[str, ActiveCombo] = {}
        self._combo_history: List[ActiveCombo] = []
        self._combo_statistics: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"attempts": 0, "completions": 0, "total_damage": 0}
        )

        # Initialize default combo chains
        self._initialize_default_combos()

        logger.info("ComboSystem initialized with default combo chains")

    def register_combo_chain(self, combo_chain: ComboChain) -> bool:
        """
        Register a new combo chain.

        Args:
            combo_chain: Combo chain to register

        Returns:
            True if registration successful
        """
        if combo_chain.chain_id in self._combo_chains:
            logger.warning(f"Combo chain {combo_chain.chain_id} already exists")
            return False

        self._combo_chains[combo_chain.chain_id] = combo_chain
        logger.info(f"Registered combo chain: {combo_chain.name}")
        return True

    def get_available_combos(self, participant: ICombatParticipant) -> List[ComboChain]:
        """
        Get all available combo chains for a participant.

        Args:
            participant: Combat participant

        Returns:
            List of available combo chains
        """
        available = []
        for combo_chain in self._combo_chains.values():
            if combo_chain.is_available_for(participant):
                available.append(combo_chain)

        return available

    def start_combo(self, participant: ICombatParticipant, combo_chain_id: str) -> bool:
        """
        Start a new combo chain.

        Args:
            participant: Combat participant starting the combo
            combo_chain_id: ID of the combo chain to start

        Returns:
            True if combo started successfully
        """
        if combo_chain_id not in self._combo_chains:
            logger.warning(f"Unknown combo chain: {combo_chain_id}")
            return False

        combo_chain = self._combo_chains[combo_chain_id]

        # Check if combo is available for participant
        if not combo_chain.is_available_for(participant):
            logger.warning(
                f"Combo {combo_chain_id} not available for {participant.combat_id}"
            )
            return False

        # End any existing combo for this participant
        participant_id = participant.combat_id
        if participant_id in self._active_combos:
            self._end_combo(participant_id, success=False)

        # Start new combo
        active_combo = ActiveCombo(
            combo_chain=combo_chain, participant_id=participant_id
        )

        self._active_combos[participant_id] = active_combo
        self._combo_statistics[combo_chain_id]["attempts"] += 1

        logger.info(f"Started combo {combo_chain.name} for {participant.combat_id}")
        return True

    def process_action(
        self,
        participant: ICombatParticipant,
        action: CombatAction,
        damage_dealt: float = 0.0,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Process a combat action for combo detection and advancement.

        Args:
            participant: Combat participant performing the action
            action: Combat action being performed
            damage_dealt: Damage dealt by the action
            context: Additional context for combo evaluation

        Returns:
            Dictionary with combo results and bonuses
        """
        participant_id = participant.combat_id
        context = context or {}

        result = {
            "combo_active": False,
            "combo_advanced": False,
            "combo_completed": False,
            "damage_multiplier": 1.0,
            "energy_refund": 0.0,
            "special_effects": [],
            "combo_name": None,
        }

        # Check for active combo
        if participant_id in self._active_combos:
            active_combo = self._active_combos[participant_id]

            # Check if combo expired
            if active_combo.is_expired:
                self._end_combo(participant_id, success=False)
                return result

            # Try to advance combo
            action_name = action.ability_name or action.action_type.value
            if active_combo.advance(action_name, damage_dealt):
                result["combo_active"] = True
                result["combo_advanced"] = True
                result["combo_name"] = active_combo.combo_chain.name

                # Apply current node effects
                current_node_index = active_combo.current_index - 1
                if current_node_index >= 0:
                    current_node = active_combo.combo_chain.nodes[current_node_index]
                    result["damage_multiplier"] = current_node.damage_multiplier
                    result["special_effects"] = current_node.status_effects.copy()

                # Check if combo completed
                if active_combo.is_complete:
                    result["combo_completed"] = True
                    completion_bonus = self._complete_combo(participant_id)
                    result.update(completion_bonus)

                logger.debug(
                    f"Advanced combo {active_combo.combo_chain.name} "
                    f"({active_combo.current_index}/{len(active_combo.combo_chain.nodes)})"
                )
        else:
            # Check for combo initiation
            combo_started = self._check_combo_initiation(participant, action, context)
            if combo_started:
                result["combo_active"] = True
                result["combo_name"] = self._active_combos[
                    participant_id
                ].combo_chain.name

        return result

    def _check_combo_initiation(
        self,
        participant: ICombatParticipant,
        action: CombatAction,
        context: Dict[str, Any],
    ) -> bool:
        """Check if an action can initiate any combo chains."""
        action_name = action.ability_name or action.action_type.value

        # Check all available combos
        for combo_chain in self.get_available_combos(participant):
            if not combo_chain.nodes:
                continue

            first_node = combo_chain.nodes[0]
            if first_node.action_name == action_name and first_node.can_execute(
                participant, context
            ):

                return self.start_combo(participant, combo_chain.chain_id)

        return False

    def _complete_combo(self, participant_id: str) -> Dict[str, Any]:
        """Complete an active combo and apply completion bonuses."""
        if participant_id not in self._active_combos:
            return {}

        active_combo = self._active_combos[participant_id]
        combo_chain = active_combo.combo_chain

        # Calculate completion bonuses
        bonus_result = {
            "damage_multiplier": 1.0 + combo_chain.damage_bonus,
            "energy_refund": combo_chain.energy_bonus,
            "special_effects": combo_chain.special_effects.copy(),
        }

        # Update statistics
        self._combo_statistics[combo_chain.chain_id]["completions"] += 1
        self._combo_statistics[combo_chain.chain_id][
            "total_damage"
        ] += active_combo.total_damage

        # Archive completed combo
        self._combo_history.append(active_combo)

        logger.info(
            f"Completed combo {combo_chain.name} for {participant_id} "
            f"(damage bonus: +{combo_chain.damage_bonus*100:.1f}%)"
        )

        # Clean up active combo
        del self._active_combos[participant_id]

        return bonus_result

    def _end_combo(self, participant_id: str, success: bool = False) -> None:
        """End an active combo."""
        if participant_id not in self._active_combos:
            return

        active_combo = self._active_combos[participant_id]

        if success:
            logger.info(f"Ended combo {active_combo.combo_chain.name} successfully")
        else:
            logger.debug(f"Ended combo {active_combo.combo_chain.name} (incomplete)")

        # Archive combo if it had any progress
        if active_combo.current_index > 0:
            self._combo_history.append(active_combo)

        del self._active_combos[participant_id]

    def get_combo_statistics(self) -> Dict[str, Dict[str, Any]]:
        """Get combo usage statistics."""
        stats = {}
        for combo_id, combo_stats in self._combo_statistics.items():
            if combo_id in self._combo_chains:
                combo_name = self._combo_chains[combo_id].name
                completion_rate = 0.0
                if combo_stats["attempts"] > 0:
                    completion_rate = (
                        combo_stats["completions"] / combo_stats["attempts"]
                    )

                stats[combo_name] = {
                    "attempts": combo_stats["attempts"],
                    "completions": combo_stats["completions"],
                    "completion_rate": completion_rate,
                    "total_damage": combo_stats["total_damage"],
                    "average_damage": (
                        combo_stats["total_damage"] / max(1, combo_stats["completions"])
                    ),
                }

        return stats

    def cleanup_expired_combos(self) -> int:
        """Clean up expired combo chains."""
        expired_count = 0
        expired_participants = []

        for participant_id, active_combo in self._active_combos.items():
            if active_combo.is_expired:
                expired_participants.append(participant_id)
                expired_count += 1

        for participant_id in expired_participants:
            self._end_combo(participant_id, success=False)

        if expired_count > 0:
            logger.debug(f"Cleaned up {expired_count} expired combos")

        return expired_count

    def _initialize_default_combos(self) -> None:
        """Initialize default combo chains for each character."""

        # Godzilla combo chains
        godzilla_basic = ComboChain(
            chain_id="godzilla_basic_combo",
            name="Atomic Devastation",
            description="Basic combo: Tail Whip -> Atomic Breath",
            combo_type=ComboType.BASIC,
            character_restrictions=["godzilla"],
            nodes=[
                ComboNode(
                    action_name="tail_whip",
                    action_type=ActionType.ABILITY,
                    timing_window=3.0,
                    damage_multiplier=1.1,
                ),
                ComboNode(
                    action_name="atomic_breath",
                    action_type=ActionType.ABILITY,
                    timing_window=2.0,
                    damage_multiplier=1.3,
                    energy_cost_modifier=0.8,
                ),
            ],
            damage_bonus=0.25,
            energy_bonus=15.0,
            unlock_level=3,
        )

        # Kong combo chains
        kong_basic = ComboChain(
            chain_id="kong_basic_combo",
            name="Thunder Strike",
            description="Basic combo: Barrel Throw -> Thunder Fist",
            combo_type=ComboType.BASIC,
            character_restrictions=["kong"],
            nodes=[
                ComboNode(
                    action_name="barrel_throw",
                    action_type=ActionType.ABILITY,
                    timing_window=2.5,
                    damage_multiplier=1.0,
                ),
                ComboNode(
                    action_name="thunder_fist",
                    action_type=ActionType.ABILITY,
                    timing_window=3.0,
                    damage_multiplier=1.4,
                    status_effects=["stunned"],
                ),
            ],
            damage_bonus=0.20,
            energy_bonus=10.0,
            special_effects=["chain_lightning"],
            unlock_level=2,
        )

        # Suko combo chains
        suko_basic = ComboChain(
            chain_id="suko_basic_combo",
            name="Heat Rush",
            description="Basic combo: Heat Dash -> Crystal Trap",
            combo_type=ComboType.BASIC,
            character_restrictions=["suko"],
            nodes=[
                ComboNode(
                    action_name="heat_dash",
                    action_type=ActionType.ABILITY,
                    timing_window=2.0,
                    damage_multiplier=1.2,
                ),
                ComboNode(
                    action_name="crystal_trap",
                    action_type=ActionType.ABILITY,
                    timing_window=3.0,
                    damage_multiplier=1.1,
                    required_conditions=["environmental_element"],
                ),
            ],
            damage_bonus=0.15,
            energy_bonus=8.0,
            special_effects=["heat_trail"],
            unlock_level=2,
        )

        # Register default combos
        self.register_combo_chain(godzilla_basic)
        self.register_combo_chain(kong_basic)
        self.register_combo_chain(suko_basic)

        logger.debug("Initialized default combo chains for all characters")
