#!/usr/bin/env python3
"""
State Transition Interface
Interface for state transition operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
from ..models.game_state_data import GameState


class IStateTransition(ABC):
    """Interface for state transition operations."""

    @abstractmethod
    async def initialize(self, initial_state: GameState) -> None:
        """
        Initialize the transition manager.

        Args:
            initial_state: Initial state to set
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the transition manager."""
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def can_transition(self, from_state: GameState, to_state: GameState) -> bool:
        """
        Check if transition is allowed.

        Args:
            from_state: Current state
            to_state: Target state

        Returns:
            True if transition is allowed, False otherwise
        """
        pass

    @abstractmethod
    def get_valid_transitions(self, from_state: GameState) -> List[GameState]:
        """
        Get list of valid transitions from a state.

        Args:
            from_state: State to get transitions for

        Returns:
            List of valid target states
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_transition_history(self) -> List[Dict[str, Any]]:
        """
        Get transition history.

        Returns:
            List of transition records
        """
        pass

    @abstractmethod
    def clear_transition_history(self) -> None:
        """Clear transition history."""
        pass

    @abstractmethod
    def get_transition_statistics(self) -> Dict[str, Any]:
        """
        Get transition statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    @abstractmethod
    def validate_state_machine(self) -> List[str]:
        """
        Validate the state machine configuration.

        Returns:
            List of validation errors (empty if valid)
        """
        pass

    @abstractmethod
    def export_state_machine(self) -> Dict[str, Any]:
        """
        Export state machine configuration.

        Returns:
            State machine configuration dictionary
        """
        pass

    @abstractmethod
    def import_state_machine(self, config: Dict[str, Any]) -> bool:
        """
        Import state machine configuration.

        Args:
            config: State machine configuration

        Returns:
            True if import successful, False otherwise
        """
        pass

    # Properties
    @property
    @abstractmethod
    def current_state(self) -> Optional[GameState]:
        """Get the current state."""
        pass

    @property
    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if transition manager is initialized."""
        pass

    @property
    @abstractmethod
    def transition_count(self) -> int:
        """Get the total number of transitions performed."""
        pass
