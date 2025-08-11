#!/usr/bin/env python3
"""
Game State Manager Interface
Core interface for game state management operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
from ..models.game_state_data import GameState, GameStateData
from ..models.validation_result import ValidationResult


class IGameStateManager(ABC):
    """
    Core interface for game state management.

    Provides comprehensive state management including transitions,
    persistence, validation, and event integration.
    """

    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialize the state manager.

        Returns:
            True if initialization successful, False otherwise
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the state manager and cleanup resources."""
        pass

    @abstractmethod
    async def transition_to(
        self,
        new_state: GameState,
        context: Optional[Dict[str, Any]] = None,
        force: bool = False,
    ) -> bool:
        """
        Transition to a new game state.

        Args:
            new_state: Target state to transition to
            context: Optional context data for the transition
            force: Force transition even if validation fails

        Returns:
            True if transition successful, False otherwise
        """
        pass

    @abstractmethod
    def get_current_state(self) -> GameState:
        """Get the current game state."""
        pass

    @abstractmethod
    def get_previous_state(self) -> Optional[GameState]:
        """Get the previous game state."""
        pass

    @abstractmethod
    def can_transition_to(self, target_state: GameState) -> bool:
        """
        Check if transition to target state is valid.

        Args:
            target_state: State to check transition validity for

        Returns:
            True if transition is valid, False otherwise
        """
        pass

    @abstractmethod
    def get_state_data(self) -> GameStateData:
        """Get the complete current state data."""
        pass

    @abstractmethod
    async def set_state_data(self, state_data: GameStateData) -> bool:
        """
        Set the complete state data.

        Args:
            state_data: New state data to set

        Returns:
            True if successful, False otherwise
        """
        pass

    @abstractmethod
    async def save_state(
        self, slot_name: str, metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save current game state to specified slot.

        Args:
            slot_name: Name of the save slot
            metadata: Optional metadata to include with save

        Returns:
            True if save successful, False otherwise
        """
        pass

    @abstractmethod
    async def load_state(self, slot_name: str) -> bool:
        """
        Load game state from specified slot.

        Args:
            slot_name: Name of the save slot to load

        Returns:
            True if load successful, False otherwise
        """
        pass

    @abstractmethod
    async def delete_save(self, slot_name: str) -> bool:
        """
        Delete a saved state.

        Args:
            slot_name: Name of the save slot to delete

        Returns:
            True if deletion successful, False otherwise
        """
        pass

    @abstractmethod
    async def list_saves(self) -> List[Dict[str, Any]]:
        """
        List all available save slots.

        Returns:
            List of save slot information dictionaries
        """
        pass

    @abstractmethod
    async def validate_current_state(self) -> ValidationResult:
        """
        Validate the integrity of current state.

        Returns:
            ValidationResult with details
        """
        pass

    @abstractmethod
    def add_state_change_listener(
        self, listener: Callable[[GameState, GameState], None]
    ) -> str:
        """
        Add a state change listener.

        Args:
            listener: Function to call when state changes

        Returns:
            Listener ID for removal
        """
        pass

    @abstractmethod
    def remove_state_change_listener(self, listener_id: str) -> bool:
        """
        Remove a state change listener.

        Args:
            listener_id: ID of the listener to remove

        Returns:
            True if listener was removed, False otherwise
        """
        pass

    @abstractmethod
    def reset_to_default_state(self) -> None:
        """Reset the state manager to default state."""
        pass

    @abstractmethod
    def get_state_statistics(self) -> Dict[str, Any]:
        """
        Get performance and usage statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    # Properties
    @property
    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if state manager is initialized."""
        pass

    @property
    @abstractmethod
    def is_saving(self) -> bool:
        """Check if currently saving state."""
        pass

    @property
    @abstractmethod
    def is_loading(self) -> bool:
        """Check if currently loading state."""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Get the state manager version."""
        pass
