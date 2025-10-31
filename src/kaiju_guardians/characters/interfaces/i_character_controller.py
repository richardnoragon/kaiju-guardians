#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Controller Interface
Interface for character controller implementations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set

if TYPE_CHECKING:
    from ..base.character_stats import Position
    from .i_character import ICharacter


class InputAction(Enum):
    """Input action enumeration for character controls."""

    MOVE_UP = auto()
    MOVE_DOWN = auto()
    MOVE_LEFT = auto()
    MOVE_RIGHT = auto()
    JUMP = auto()
    PRIMARY_ABILITY = auto()
    SECONDARY_ABILITY = auto()
    SPECIAL_ABILITY = auto()
    ULTIMATE_ABILITY = auto()
    INTERACT = auto()
    PAUSE = auto()
    CANCEL = auto()


class InputState(Enum):
    """Input state enumeration for input processing."""

    PRESSED = auto()
    HELD = auto()
    RELEASED = auto()


class ICharacterController(ABC):
    """
    Interface for character controller implementations.

    Defines the contract for handling input processing, character
    state management, and coordination between user input and
    character actions.
    """

    @property
    @abstractmethod
    def character(self) -> "ICharacter":
        """
        Get the character being controlled.

        Returns:
            ICharacter instance under control
        """
        pass

    @property
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Check if controller is currently enabled for input.

        Returns:
            True if controller accepts input
        """
        pass

    @property
    @abstractmethod
    def input_bindings(self) -> Dict[InputAction, Any]:
        """
        Get current input bindings configuration.

        Returns:
            Dictionary mapping InputAction to input configuration
        """
        pass

    @abstractmethod
    def enable(self) -> None:
        """
        Enable the controller to accept input.

        Activates input processing and allows the controller
        to respond to user input events.
        """
        pass

    @abstractmethod
    def disable(self) -> None:
        """
        Disable the controller from accepting input.

        Deactivates input processing and prevents the controller
        from responding to user input events.
        """
        pass

    @abstractmethod
    def handle_input(
        self,
        action: InputAction,
        state: InputState,
        **kwargs,
    ) -> bool:
        """
        Handle input action with specified state.

        Processes input events and translates them into appropriate
        character actions based on current state and configuration.

        Args:
            action: Input action that occurred
            state: State of the input (pressed, held, released)
            **kwargs: Additional input parameters (position, modifiers, etc.)

        Returns:
            True if input was handled successfully
        """
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update controller state and process continuous input.

        Called every frame to update input state, process held inputs,
        handle input buffering, and coordinate with character systems.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        pass

    @abstractmethod
    def set_input_binding(
        self,
        action: InputAction,
        binding_config: Any,
    ) -> None:
        """
        Set input binding for a specific action.

        Args:
            action: Input action to bind
            binding_config: Configuration for the input binding
        """
        pass

    @abstractmethod
    def get_input_binding(self, action: InputAction) -> Optional[Any]:
        """
        Get input binding configuration for an action.

        Args:
            action: Input action to get binding for

        Returns:
            Binding configuration or None if not bound
        """
        pass

    @abstractmethod
    def clear_input_binding(self, action: InputAction) -> bool:
        """
        Clear input binding for a specific action.

        Args:
            action: Input action to clear binding for

        Returns:
            True if binding was cleared successfully
        """
        pass

    @abstractmethod
    def get_pressed_actions(self) -> Set[InputAction]:
        """
        Get set of currently pressed input actions.

        Returns:
            Set of InputAction values currently being pressed
        """
        pass

    @abstractmethod
    def is_action_pressed(self, action: InputAction) -> bool:
        """
        Check if a specific action is currently pressed.

        Args:
            action: Input action to check

        Returns:
            True if action is currently pressed
        """
        pass

    @abstractmethod
    def is_action_held(self, action: InputAction) -> bool:
        """
        Check if a specific action is being held down.

        Args:
            action: Input action to check

        Returns:
            True if action is being held down
        """
        pass

    @abstractmethod
    def get_action_hold_time(self, action: InputAction) -> float:
        """
        Get how long an action has been held down.

        Args:
            action: Input action to check

        Returns:
            Time in seconds the action has been held, 0 if not held
        """
        pass

    @abstractmethod
    def buffer_input(
        self,
        action: InputAction,
        buffer_time: float = 0.2,
    ) -> None:
        """
        Buffer an input action for delayed execution.

        Useful for handling input that occurs slightly before
        it can be executed (e.g., ability input during animation).

        Args:
            action: Input action to buffer
            buffer_time: How long to keep the input buffered
        """
        pass

    @abstractmethod
    def clear_input_buffer(self) -> None:
        """
        Clear all buffered input actions.

        Removes all pending buffered inputs, typically called
        when character state changes significantly.
        """
        pass

    @abstractmethod
    def get_movement_vector(self) -> "Position":
        """
        Get current movement vector from input.

        Combines directional inputs into a normalized movement
        vector for character movement processing.

        Returns:
            Position object representing movement direction and magnitude
        """
        pass

    @abstractmethod
    def set_target_position(self, position: "Position") -> None:
        """
        Set target position for movement or ability targeting.

        Args:
            position: Target position in world coordinates
        """
        pass

    @abstractmethod
    def get_target_position(self) -> Optional["Position"]:
        """
        Get current target position if set.

        Returns:
            Target position or None if no target is set
        """
        pass

    @abstractmethod
    def clear_target_position(self) -> None:
        """
        Clear current target position.

        Removes any active targeting, typically called when
        an action is completed or cancelled.
        """
        pass

    # Utility Methods
    def can_handle_input(self) -> bool:
        """
        Check if controller can currently handle input.

        Returns:
            True if controller is enabled and character can act
        """
        return self.is_enabled and self.character.is_alive and self.character.can_act()

    def get_input_statistics(self) -> Dict[str, Any]:
        """
        Get input processing statistics for debugging.

        Returns:
            Dictionary containing input metrics and statistics
        """
        return {
            "enabled": self.is_enabled,
            "character_alive": self.character.is_alive,
            "character_can_act": self.character.can_act(),
            "pressed_actions": len(self.get_pressed_actions()),
            "has_target": self.get_target_position() is not None,
        }
