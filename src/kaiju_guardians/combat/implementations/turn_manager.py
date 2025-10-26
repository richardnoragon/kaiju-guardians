#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Turn Manager Implementation
Turn-based combat management with priority-based action resolution.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import time
import uuid
from collections import deque
from typing import Any, Dict, List, Optional

from ..interfaces.i_combat_system import (
    ActionType,
    CombatAction,
    CombatTurn,
    ICombatParticipant,
    ITurnManager,
)

logger = logging.getLogger(__name__)


class TurnManager(ITurnManager):
    """
    Advanced turn-based combat management system.

    Features:
    - Speed-based turn order calculation
    - Priority-based action resolution
    - Turn time limits with automatic progression
    - Action queuing and validation
    - Turn history tracking
    - Combat state management
    - Simultaneous action support
    """

    def __init__(self, turn_duration: float = 30.0):
        """
        Initialize turn manager.

        Args:
            turn_duration: Maximum time per turn in seconds
        """
        self._participants: List[ICombatParticipant] = []
        self._turn_order: List[str] = []
        self._current_turn: Optional[CombatTurn] = None
        self._turn_history: List[CombatTurn] = []
        self._turn_number = 0
        self._turn_duration = turn_duration
        self._combat_ended = False

        # Action queue for current turn
        self._pending_actions: List[CombatAction] = []

        # Speed cache for turn order calculation
        self._speed_cache: Dict[str, float] = {}

        logger.info(f"TurnManager initialized (turn duration: {turn_duration}s)")

    def initialize_combat(self, participants: List[ICombatParticipant]) -> bool:
        """
        Initialize combat with participants.

        Args:
            participants: List of combat participants

        Returns:
            True if initialization successful
        """
        if not participants or len(participants) < 2:
            logger.error("Need at least 2 participants for combat")
            return False

        self._participants = participants.copy()
        self._calculate_turn_order()
        self._turn_number = 0
        self._combat_ended = False
        self._pending_actions.clear()
        self._turn_history.clear()

        # Start first turn
        self._start_new_turn()

        logger.info(
            f"Combat initialized with {len(participants)} participants. "
            f"Turn order: {self._turn_order}"
        )

        return True

    def get_turn_order(self) -> List[str]:
        """
        Get current turn order.

        Returns:
            List of participant IDs in turn order
        """
        return self._turn_order.copy()

    def get_current_turn(self) -> Optional[CombatTurn]:
        """
        Get current turn information.

        Returns:
            Current turn or None if no active turn
        """
        return self._current_turn

    def advance_turn(self) -> Optional[CombatTurn]:
        """
        Advance to next turn.

        Returns:
            New current turn or None if combat ended
        """
        if self._combat_ended:
            return None

        # Execute pending actions from current turn
        if self._current_turn:
            self._execute_current_turn()

        # Check if combat should end
        if self.is_combat_ended():
            self._combat_ended = True
            logger.info("Combat ended")
            return None

        # Start next turn
        self._start_new_turn()
        return self._current_turn

    def add_action(self, action: CombatAction) -> bool:
        """
        Add action to current turn.

        Args:
            action: Combat action to add

        Returns:
            True if action was added successfully
        """
        if not self._current_turn:
            logger.warning("No active turn to add action to")
            return False

        if self._current_turn.active_character_id != action.actor_id:
            logger.warning(
                f"Action actor {action.actor_id} doesn't match active "
                f"character {self._current_turn.active_character_id}"
            )
            return False

        # Validate action
        actor = self._get_participant_by_id(action.actor_id)
        if not actor or not actor.can_perform_action(action):
            logger.warning(f"Invalid action: {action.action_id}")
            return False

        # Add to pending actions
        self._pending_actions.append(action)
        self._current_turn.actions.append(action)

        logger.debug(f"Added action {action.action_id} to turn {self._turn_number}")

        return True

    def execute_turn(self) -> List[CombatAction]:
        """
        Execute all actions in current turn.

        Returns:
            List of executed actions
        """
        if not self._current_turn:
            return []

        executed_actions = self._execute_current_turn()

        # End current turn
        self._current_turn.end_time = time.time()
        self._turn_history.append(self._current_turn)

        return executed_actions

    def is_combat_ended(self) -> bool:
        """
        Check if combat has ended.

        Returns:
            True if combat should end
        """
        if self._combat_ended:
            return True

        # Count alive participants
        alive_participants = [p for p in self._participants if p.is_alive]

        # Combat ends if 1 or fewer participants remain alive
        if len(alive_participants) <= 1:
            return True

        # Check for team-based victory conditions
        # (This would be expanded based on game rules)

        return False

    def get_active_participant(self) -> Optional[ICombatParticipant]:
        """
        Get currently active participant.

        Returns:
            Active participant or None
        """
        if not self._current_turn:
            return None

        return self._get_participant_by_id(self._current_turn.active_character_id)

    def get_turn_time_remaining(self) -> float:
        """
        Get remaining time for current turn.

        Returns:
            Remaining time in seconds
        """
        if not self._current_turn:
            return 0.0

        elapsed = time.time() - self._current_turn.start_time
        return max(0.0, self._current_turn.duration_limit - elapsed)

    def is_turn_expired(self) -> bool:
        """
        Check if current turn has expired.

        Returns:
            True if turn time limit exceeded
        """
        return self.get_turn_time_remaining() <= 0.0

    def force_turn_advance(self) -> Optional[CombatTurn]:
        """
        Force advance to next turn (for time limits).

        Returns:
            New current turn or None if combat ended
        """
        logger.info(f"Force advancing turn {self._turn_number}")
        return self.advance_turn()

    def get_combat_statistics(self) -> Dict[str, Any]:
        """
        Get combat statistics.

        Returns:
            Dictionary with combat stats
        """
        total_actions = sum(len(turn.actions) for turn in self._turn_history)

        participant_stats = {}
        for participant in self._participants:
            participant_id = participant.combat_id
            participant_actions = sum(
                len([a for a in turn.actions if a.actor_id == participant_id])
                for turn in self._turn_history
            )

            participant_stats[participant_id] = {
                "actions_taken": participant_actions,
                "is_alive": participant.is_alive,
                "current_health": participant.current_health,
                "max_health": participant.max_health,
            }

        return {
            "total_turns": len(self._turn_history),
            "current_turn": self._turn_number,
            "total_actions": total_actions,
            "combat_duration": sum(
                (turn.end_time or time.time()) - turn.start_time
                for turn in self._turn_history
            ),
            "participants": participant_stats,
            "combat_ended": self._combat_ended,
        }

    def _calculate_turn_order(self) -> None:
        """Calculate turn order based on participant speed."""
        # Get speed values for all participants
        speed_values = []

        for participant in self._participants:
            speed = 50  # Default speed

            if hasattr(participant, "stats"):
                speed = getattr(participant.stats, "speed", 50)

            self._speed_cache[participant.combat_id] = speed
            speed_values.append((participant.combat_id, speed))

        # Sort by speed (highest first)
        speed_values.sort(key=lambda x: x[1], reverse=True)

        # Create turn order
        self._turn_order = [participant_id for participant_id, _ in speed_values]

        logger.debug(f"Turn order calculated: {self._turn_order}")

    def _start_new_turn(self) -> None:
        """Start a new turn."""
        self._turn_number += 1

        # Get next active participant
        active_participant_id = self._get_next_active_participant()

        if not active_participant_id:
            self._combat_ended = True
            return

        # Create new turn
        self._current_turn = CombatTurn(
            turn_number=self._turn_number,
            active_character_id=active_participant_id,
            actions=[],
            start_time=time.time(),
            duration_limit=self._turn_duration,
        )

        # Clear pending actions
        self._pending_actions.clear()

        logger.info(f"Started turn {self._turn_number} for {active_participant_id}")

    def _get_next_active_participant(self) -> Optional[str]:
        """Get next participant who can take a turn."""
        if not self._turn_order:
            return None

        # Find current position in turn order
        current_index = -1
        if self._current_turn:
            try:
                current_index = self._turn_order.index(
                    self._current_turn.active_character_id
                )
            except ValueError:
                current_index = -1

        # Find next alive participant
        for i in range(len(self._turn_order)):
            next_index = (current_index + 1 + i) % len(self._turn_order)
            participant_id = self._turn_order[next_index]
            participant = self._get_participant_by_id(participant_id)

            if participant and participant.is_alive:
                return participant_id

        return None

    def _execute_current_turn(self) -> List[CombatAction]:
        """Execute all actions in current turn."""
        if not self._pending_actions:
            return []

        # Sort actions by priority (higher priority first)
        sorted_actions = sorted(
            self._pending_actions, key=lambda a: a.priority, reverse=True
        )

        executed_actions = []

        for action in sorted_actions:
            # Validate action is still possible
            actor = self._get_participant_by_id(action.actor_id)
            if actor and actor.is_alive and actor.can_perform_action(action):
                executed_actions.append(action)
                logger.debug(f"Executed action: {action.action_id}")
            else:
                logger.warning(f"Skipped invalid action: {action.action_id}")

        self._pending_actions.clear()
        return executed_actions

    def _get_participant_by_id(
        self, participant_id: str
    ) -> Optional[ICombatParticipant]:
        """Get participant by ID."""
        for participant in self._participants:
            if participant.combat_id == participant_id:
                return participant
        return None

    def update_turn_order(self) -> None:
        """Recalculate turn order (for speed changes during combat)."""
        self._calculate_turn_order()
        logger.info("Turn order updated")

    def get_turn_history(self) -> List[CombatTurn]:
        """
        Get history of completed turns.

        Returns:
            List of completed turns
        """
        return self._turn_history.copy()

    def can_participant_act(self, participant_id: str) -> bool:
        """
        Check if participant can act in current turn.

        Args:
            participant_id: ID of participant to check

        Returns:
            True if participant can act
        """
        if not self._current_turn:
            return False

        if self._current_turn.active_character_id != participant_id:
            return False

        participant = self._get_participant_by_id(participant_id)
        return participant is not None and participant.is_alive
