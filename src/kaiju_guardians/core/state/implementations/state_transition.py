#!/usr/bin/env python3
"""
State Transition Implementation
Concrete implementation of state transition operations with state machine logic.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
from typing import Dict, Any, Optional, List, Callable
from ..interfaces.i_state_transition import IStateTransition
from ..models.game_state_data import GameState, StateContext
from ..exceptions.state_exceptions import StateTransitionException
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@injectable
class StateTransition(IStateTransition):
    """
    Concrete implementation of state transitions.

    Provides hierarchical state machine with guards, actions,
    and event-driven transitions.
    """

    def __init__(self):
        """Initialize the state transition manager."""
        self._current_state: Optional[GameState] = None
        self._is_initialized = False
        self._transition_history: List[Dict[str, Any]] = []
        self._max_history_size = 100

        # Transition rules and guards
        self._transition_rules: Dict[GameState, set] = {}
        self._transition_guards: Dict[tuple, Callable] = {}
        self._transition_actions: Dict[tuple, Callable] = {}
        self._transition_conditions: Dict[tuple, Callable] = {}

        # Transition statistics
        self._transition_count = 0
        self._failed_transitions = 0
        self._total_transition_time = 0.0

        logger.debug("StateTransition initialized")

    async def initialize(self, initial_state: GameState) -> None:
        """
        Initialize the transition manager.

        Args:
            initial_state: Initial state to set
        """
        self._current_state = initial_state
        self._is_initialized = True
        self._initialize_default_rules()

        logger.info(f"StateTransition initialized with state: {initial_state.value}")

    async def shutdown(self) -> None:
        """Shutdown the transition manager."""
        self._is_initialized = False
        self._current_state = None
        self._transition_history.clear()

        logger.info("StateTransition shutdown completed")

    async def transition_to(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Perform state transition.

        Args:
            from_state: Current state
            to_state: Target state
            context: Optional transition context

        Returns:
            True if transition successful, False otherwise
        """
        start_time = time.perf_counter()

        try:
            # Validate current state matches from_state
            if self._current_state != from_state:
                logger.warning(
                    f"State mismatch: expected {from_state.value}, "
                    f"current is {self._current_state.value if self._current_state else 'None'}"
                )
                return False

            # Check if transition is allowed
            if not self.can_transition(from_state, to_state):
                self._failed_transitions += 1
                logger.warning(
                    f"Transition blocked: {from_state.value} -> {to_state.value}"
                )
                return False

            # Check transition guard
            if not await self._check_transition_guard(from_state, to_state, context):
                self._failed_transitions += 1
                logger.warning(
                    f"Transition guard failed: {from_state.value} -> {to_state.value}"
                )
                return False

            # Execute transition action
            await self._execute_transition_action(from_state, to_state, context)

            # Update state
            self._current_state = to_state

            # Record transition in history
            transition_time = (time.perf_counter() - start_time) * 1000
            self._record_transition(from_state, to_state, context, transition_time)

            # Update statistics
            self._transition_count += 1
            self._total_transition_time += transition_time

            logger.info(
                f"State transition completed: {from_state.value} -> "
                f"{to_state.value} in {transition_time:.2f}ms"
            )

            return True

        except Exception as e:
            transition_time = (time.perf_counter() - start_time) * 1000
            self._failed_transitions += 1
            logger.error(f"Transition error after {transition_time:.2f}ms: {e}")
            raise StateTransitionException(
                from_state=from_state, to_state=to_state, reason=str(e)
            ) from e

    def can_transition(self, from_state: GameState, to_state: GameState) -> bool:
        """
        Check if transition is allowed.

        Args:
            from_state: Current state
            to_state: Target state

        Returns:
            True if transition is allowed, False otherwise
        """
        # Check if transition rule exists
        if from_state not in self._transition_rules:
            return False

        if to_state not in self._transition_rules[from_state]:
            return False

        # Check transition condition if exists
        transition_key = (from_state, to_state)
        if transition_key in self._transition_conditions:
            try:
                condition_func = self._transition_conditions[transition_key]
                return condition_func()
            except Exception as e:
                logger.error(f"Transition condition failed: {e}")
                return False

        return True

    def get_valid_transitions(self, from_state: GameState) -> List[GameState]:
        """
        Get list of valid transitions from a state.

        Args:
            from_state: State to get transitions for

        Returns:
            List of valid target states
        """
        if from_state not in self._transition_rules:
            return []

        valid_transitions = []
        for to_state in self._transition_rules[from_state]:
            if self.can_transition(from_state, to_state):
                valid_transitions.append(to_state)

        return valid_transitions

    def add_transition_rule(
        self,
        from_state: GameState,
        to_state: GameState,
        condition: Optional[Callable[[], bool]] = None,
    ) -> None:
        """
        Add a transition rule.

        Args:
            from_state: Source state
            to_state: Target state
            condition: Optional condition function
        """
        if from_state not in self._transition_rules:
            self._transition_rules[from_state] = set()

        self._transition_rules[from_state].add(to_state)

        # Add condition if provided
        if condition:
            transition_key = (from_state, to_state)
            self._transition_conditions[transition_key] = condition

        logger.debug(f"Added transition rule: {from_state.value} -> {to_state.value}")

    def remove_transition_rule(
        self, from_state: GameState, to_state: GameState
    ) -> bool:
        """
        Remove a transition rule.

        Args:
            from_state: Source state
            to_state: Target state

        Returns:
            True if rule was removed, False otherwise
        """
        if (
            from_state in self._transition_rules
            and to_state in self._transition_rules[from_state]
        ):
            self._transition_rules[from_state].remove(to_state)

            # Remove associated condition
            transition_key = (from_state, to_state)
            if transition_key in self._transition_conditions:
                del self._transition_conditions[transition_key]

            logger.debug(
                f"Removed transition rule: {from_state.value} -> {to_state.value}"
            )
            return True
        return False

    def add_transition_guard(
        self,
        from_state: GameState,
        to_state: GameState,
        guard: Callable[[Dict[str, Any]], bool],
    ) -> None:
        """
        Add a transition guard.

        Args:
            from_state: Source state
            to_state: Target state
            guard: Guard function that takes context and returns bool
        """
        transition_key = (from_state, to_state)
        self._transition_guards[transition_key] = guard
        logger.debug(
            f"Added guard for transition: {from_state.value} -> {to_state.value}"
        )

    def add_transition_action(
        self,
        from_state: GameState,
        to_state: GameState,
        action: Callable[[Dict[str, Any]], None],
    ) -> None:
        """
        Add a transition action.

        Args:
            from_state: Source state
            to_state: Target state
            action: Action function to execute during transition
        """
        transition_key = (from_state, to_state)
        self._transition_actions[transition_key] = action
        logger.debug(
            f"Added action for transition: {from_state.value} -> {to_state.value}"
        )

    def get_transition_history(self) -> List[Dict[str, Any]]:
        """
        Get transition history.

        Returns:
            List of transition records
        """
        return self._transition_history.copy()

    def clear_transition_history(self) -> None:
        """Clear transition history."""
        self._transition_history.clear()
        logger.debug("Transition history cleared")

    def get_transition_statistics(self) -> Dict[str, Any]:
        """
        Get transition statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_transition_time = (
            self._total_transition_time / self._transition_count
            if self._transition_count > 0
            else 0.0
        )

        success_rate = (
            (self._transition_count - self._failed_transitions) / self._transition_count
            if self._transition_count > 0
            else 0.0
        )

        return {
            "transition_count": self._transition_count,
            "failed_transitions": self._failed_transitions,
            "success_rate": success_rate,
            "total_transition_time_ms": self._total_transition_time,
            "avg_transition_time_ms": avg_transition_time,
            "current_state": (
                self._current_state.value if self._current_state else None
            ),
            "history_size": len(self._transition_history),
            "rules_count": sum(len(rules) for rules in self._transition_rules.values()),
            "guards_count": len(self._transition_guards),
            "actions_count": len(self._transition_actions),
        }

    def validate_state_machine(self) -> List[str]:
        """
        Validate the state machine configuration.

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        # Check for unreachable states
        all_states = set(GameState)
        reachable_states = set()

        if self._current_state:
            reachable_states.add(self._current_state)
            self._find_reachable_states(self._current_state, reachable_states)

        unreachable = all_states - reachable_states
        for state in unreachable:
            if state in self._transition_rules:
                errors.append(f"State {state.value} is unreachable")

        # Check for dead-end states (no outgoing transitions)
        for state in all_states:
            if state not in self._transition_rules or not self._transition_rules[state]:
                if state != GameState.GAME_OVER:  # Game over is expected to be terminal
                    errors.append(f"State {state.value} has no outgoing transitions")

        return errors

    def export_state_machine(self) -> Dict[str, Any]:
        """
        Export state machine configuration.

        Returns:
            State machine configuration dictionary
        """
        # Convert transition rules to serializable format
        rules = {}
        for from_state, to_states in self._transition_rules.items():
            rules[from_state.value] = [state.value for state in to_states]

        # Export guard and action counts (functions can't be serialized)
        guards = {}
        for from_state, to_state in self._transition_guards.keys():
            key = f"{from_state.value}->{to_state.value}"
            guards[key] = "guard_function"

        actions = {}
        for from_state, to_state in self._transition_actions.keys():
            key = f"{from_state.value}->{to_state.value}"
            actions[key] = "action_function"

        return {
            "current_state": (
                self._current_state.value if self._current_state else None
            ),
            "is_initialized": self._is_initialized,
            "transition_rules": rules,
            "guards": guards,
            "actions": actions,
            "statistics": self.get_transition_statistics(),
            "export_timestamp": time.time(),
        }

    def import_state_machine(self, config: Dict[str, Any]) -> bool:
        """
        Import state machine configuration.

        Args:
            config: State machine configuration

        Returns:
            True if import successful, False otherwise
        """
        try:
            # Import transition rules
            if "transition_rules" in config:
                self._transition_rules.clear()
                for from_state_str, to_states_list in config[
                    "transition_rules"
                ].items():
                    try:
                        from_state = GameState(from_state_str)
                        self._transition_rules[from_state] = set()

                        for to_state_str in to_states_list:
                            to_state = GameState(to_state_str)
                            self._transition_rules[from_state].add(to_state)
                    except ValueError as e:
                        logger.warning(f"Invalid state in config: {e}")
                        continue

            # Set current state if provided
            if "current_state" in config and config["current_state"]:
                try:
                    self._current_state = GameState(config["current_state"])
                except ValueError:
                    logger.warning(f"Invalid current state: {config['current_state']}")

            # Set initialization status
            if "is_initialized" in config:
                self._is_initialized = config["is_initialized"]

            logger.info("State machine configuration imported successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to import state machine configuration: {e}")
            return False

    # Properties
    @property
    def current_state(self) -> Optional[GameState]:
        """Get the current state."""
        return self._current_state

    @property
    def is_initialized(self) -> bool:
        """Check if transition manager is initialized."""
        return self._is_initialized

    @property
    def transition_count(self) -> int:
        """Get the total number of transitions performed."""
        return self._transition_count

    # Private helper methods
    async def _check_transition_guard(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]],
    ) -> bool:
        """Check if transition guard allows the transition."""
        transition_key = (from_state, to_state)
        if transition_key in self._transition_guards:
            try:
                guard_func = self._transition_guards[transition_key]
                return guard_func(context or {})
            except Exception as e:
                logger.error(f"Guard function failed: {e}")
                return False
        return True

    async def _execute_transition_action(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]],
    ) -> None:
        """Execute transition action if defined."""
        transition_key = (from_state, to_state)
        if transition_key in self._transition_actions:
            try:
                action_func = self._transition_actions[transition_key]
                action_func(context or {})
            except Exception as e:
                logger.error(
                    f"Transition action failed for "
                    f"{from_state.value} -> {to_state.value}: {e}"
                )

    def _record_transition(
        self,
        from_state: GameState,
        to_state: GameState,
        context: Optional[Dict[str, Any]],
        duration_ms: float,
    ) -> None:
        """Record a transition in the history."""
        transition_record = {
            "from_state": from_state.value,
            "to_state": to_state.value,
            "timestamp": time.time(),
            "duration_ms": duration_ms,
            "context": context or {},
            "success": True,
        }

        self._transition_history.append(transition_record)

        # Limit history size
        if len(self._transition_history) > self._max_history_size:
            self._transition_history.pop(0)

    def _find_reachable_states(self, current: GameState, reachable: set) -> None:
        """Recursively find all reachable states."""
        if current in self._transition_rules:
            for next_state in self._transition_rules[current]:
                if next_state not in reachable:
                    reachable.add(next_state)
                    self._find_reachable_states(next_state, reachable)

    def _initialize_default_rules(self) -> None:
        """Initialize default transition rules."""
        # Menu transitions
        self.add_transition_rule(GameState.MENU, GameState.LOADING)
        self.add_transition_rule(GameState.MENU, GameState.IN_SETTINGS)

        # Loading transitions
        self.add_transition_rule(GameState.LOADING, GameState.IN_GAME)
        self.add_transition_rule(GameState.LOADING, GameState.MENU)

        # In-game transitions
        self.add_transition_rule(GameState.IN_GAME, GameState.PAUSED)
        self.add_transition_rule(GameState.IN_GAME, GameState.IN_COMBAT)
        self.add_transition_rule(GameState.IN_GAME, GameState.IN_PUZZLE)
        self.add_transition_rule(GameState.IN_GAME, GameState.IN_DIALOGUE)
        self.add_transition_rule(GameState.IN_GAME, GameState.IN_INVENTORY)
        self.add_transition_rule(GameState.IN_GAME, GameState.ZONE_TRANSITION)
        self.add_transition_rule(GameState.IN_GAME, GameState.CUTSCENE)
        self.add_transition_rule(GameState.IN_GAME, GameState.SAVING)
        self.add_transition_rule(GameState.IN_GAME, GameState.GAME_OVER)

        # Paused transitions
        self.add_transition_rule(GameState.PAUSED, GameState.IN_GAME)
        self.add_transition_rule(GameState.PAUSED, GameState.MENU)
        self.add_transition_rule(GameState.PAUSED, GameState.IN_SETTINGS)

        # Combat transitions
        self.add_transition_rule(GameState.IN_COMBAT, GameState.IN_GAME)
        self.add_transition_rule(GameState.IN_COMBAT, GameState.GAME_OVER)

        # Puzzle transitions
        self.add_transition_rule(GameState.IN_PUZZLE, GameState.IN_GAME)

        # Dialogue transitions
        self.add_transition_rule(GameState.IN_DIALOGUE, GameState.IN_GAME)

        # Inventory transitions
        self.add_transition_rule(GameState.IN_INVENTORY, GameState.IN_GAME)
        self.add_transition_rule(GameState.IN_INVENTORY, GameState.PAUSED)

        # Settings transitions
        self.add_transition_rule(GameState.IN_SETTINGS, GameState.MENU)
        self.add_transition_rule(GameState.IN_SETTINGS, GameState.PAUSED)

        # Zone transition
        self.add_transition_rule(GameState.ZONE_TRANSITION, GameState.IN_GAME)
        self.add_transition_rule(GameState.ZONE_TRANSITION, GameState.LOADING)

        # Cutscene transitions
        self.add_transition_rule(GameState.CUTSCENE, GameState.IN_GAME)

        # Saving transitions
        self.add_transition_rule(GameState.SAVING, GameState.IN_GAME)
        self.add_transition_rule(GameState.SAVING, GameState.PAUSED)

        # Game over transitions
        self.add_transition_rule(GameState.GAME_OVER, GameState.MENU)
        self.add_transition_rule(GameState.GAME_OVER, GameState.LOADING)

        logger.debug("Default transition rules initialized")
