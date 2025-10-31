#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Controller Implementation
Handles input processing, character control, and system integration.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import logging
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import pygame

from ..base.character_stats import Position
from ..events.character_events import (
    CharacterAbilityUsedEvent,
    CharacterMovedEvent,
    CharacterStateChangedEvent,
)
from ..interfaces.i_character import ICharacter
from ..interfaces.i_character_controller import (
    ICharacterController,
    InputAction,
    InputState,
)

logger = logging.getLogger(__name__)


class BufferedInput:
    """Stores buffered input action with timestamp."""

    def __init__(self, action: InputAction, buffer_time: float):
        self.action = action
        self.timestamp = time.time()
        self.buffer_time = buffer_time

    def is_expired(self) -> bool:
        """Check if buffered input has expired."""
        return (time.time() - self.timestamp) > self.buffer_time


class CharacterController(ICharacterController):
    """
    Character controller implementation with comprehensive input handling.

    Features:
    - Multi-input support (keyboard, mouse, gamepad)
    - Input buffering for precise control
    - Movement vector calculation
    - Ability execution coordination
    - Event system integration
    - Performance monitoring

    Performance Targets:
    - Input processing < 1ms per frame
    - Input latency < 16ms (1 frame)
    - Memory overhead < 5MB per controller
    """

    # Default input bindings (can be customized)
    DEFAULT_KEYBOARD_BINDINGS = {
        InputAction.MOVE_UP: pygame.K_w,
        InputAction.MOVE_DOWN: pygame.K_s,
        InputAction.MOVE_LEFT: pygame.K_a,
        InputAction.MOVE_RIGHT: pygame.K_d,
        InputAction.JUMP: pygame.K_SPACE,
        InputAction.PRIMARY_ABILITY: pygame.K_1,
        InputAction.SECONDARY_ABILITY: pygame.K_2,
        InputAction.SPECIAL_ABILITY: pygame.K_3,
        InputAction.ULTIMATE_ABILITY: pygame.K_4,
        InputAction.INTERACT: pygame.K_e,
        InputAction.PAUSE: pygame.K_ESCAPE,
        InputAction.CANCEL: pygame.K_ESCAPE,
    }

    # Movement speed multiplier
    BASE_MOVEMENT_SPEED: float = 5.0

    def __init__(
        self,
        character: ICharacter,
        event_dispatcher: Optional[Any] = None,
        custom_bindings: Optional[Dict[InputAction, Any]] = None,
    ):
        """
        Initialize character controller.

        Args:
            character: Character to control
            event_dispatcher: Event dispatcher for firing events
            custom_bindings: Custom input bindings (overrides defaults)
        """
        self._character = character
        self._event_dispatcher = event_dispatcher
        self._enabled = True

        # Input bindings
        self._input_bindings: Dict[InputAction, Any] = (
            self.DEFAULT_KEYBOARD_BINDINGS.copy()
        )
        if custom_bindings:
            self._input_bindings.update(custom_bindings)

        # Input state tracking
        self._pressed_actions: Set[InputAction] = set()
        self._held_actions: Set[InputAction] = set()
        self._action_hold_times: Dict[InputAction, float] = {}

        # Input buffering
        self._buffered_inputs: List[BufferedInput] = []

        # Movement state
        self._movement_vector = Position(0.0, 0.0)
        self._last_movement_vector = Position(0.0, 0.0)

        # Targeting
        self._target_position: Optional[Position] = None

        # Performance tracking
        self._input_process_time: float = 0.0
        self._inputs_processed: int = 0

        logger.info(
            f"CharacterController initialized for {character.name} "
            f"(ID: {character.character_id})"
        )

    @property
    def character(self) -> ICharacter:
        """Get the character being controlled."""
        return self._character

    @property
    def is_enabled(self) -> bool:
        """Check if controller is currently enabled for input."""
        return self._enabled

    @property
    def input_bindings(self) -> Dict[InputAction, Any]:
        """Get current input bindings configuration."""
        return self._input_bindings.copy()

    def enable(self) -> None:
        """Enable the controller to accept input."""
        self._enabled = True
        logger.debug(f"Controller enabled for {self._character.name}")

    def disable(self) -> None:
        """Disable the controller from accepting input."""
        self._enabled = False
        self.clear_input_buffer()
        self._pressed_actions.clear()
        self._held_actions.clear()
        logger.debug(f"Controller disabled for {self._character.name}")

    def handle_input(self, action: InputAction, state: InputState, **kwargs) -> bool:
        """
        Handle input action with specified state.

        Args:
            action: Input action that occurred
            state: State of the input (pressed, held, released)
            **kwargs: Additional input parameters

        Returns:
            True if input was handled successfully
        """
        if not self.can_handle_input():
            return False

        start_time = time.perf_counter()

        try:
            # Update input state tracking
            self._update_input_state(action, state)

            # Process based on input state
            success = False
            if state == InputState.PRESSED:
                success = self._handle_pressed(action, **kwargs)
            elif state == InputState.HELD:
                success = self._handle_held(action, **kwargs)
            elif state == InputState.RELEASED:
                success = self._handle_released(action, **kwargs)

            # Update performance metrics
            self._input_process_time = time.perf_counter() - start_time
            self._inputs_processed += 1

            return success

        except Exception as e:
            logger.error(f"Error handling input {action}: {e}")
            return False

    def update(self, delta_time: float) -> None:
        """
        Update controller state and process continuous input.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        if not self.is_enabled:
            return

        # Update hold times for held actions
        for action in self._held_actions:
            self._action_hold_times[action] = (
                self._action_hold_times.get(action, 0.0) + delta_time
            )

        # Process buffered inputs
        self._process_buffered_inputs()

        # Update movement based on held directional inputs
        self._update_movement(delta_time)

        # Clear pressed actions (they only last one frame)
        self._pressed_actions.clear()

    def set_input_binding(self, action: InputAction, binding_config: Any) -> None:
        """Set input binding for a specific action."""
        self._input_bindings[action] = binding_config
        logger.debug(f"Set input binding: {action} -> {binding_config}")

    def get_input_binding(self, action: InputAction) -> Optional[Any]:
        """Get input binding configuration for an action."""
        return self._input_bindings.get(action)

    def clear_input_binding(self, action: InputAction) -> bool:
        """Clear input binding for a specific action."""
        if action in self._input_bindings:
            del self._input_bindings[action]
            logger.debug(f"Cleared input binding for {action}")
            return True
        return False

    def get_pressed_actions(self) -> Set[InputAction]:
        """Get set of currently pressed input actions."""
        return self._pressed_actions.copy()

    def is_action_pressed(self, action: InputAction) -> bool:
        """Check if a specific action is currently pressed."""
        return action in self._pressed_actions

    def is_action_held(self, action: InputAction) -> bool:
        """Check if a specific action is being held down."""
        return action in self._held_actions

    def get_action_hold_time(self, action: InputAction) -> float:
        """Get how long an action has been held down."""
        return self._action_hold_times.get(action, 0.0)

    def buffer_input(self, action: InputAction, buffer_time: float = 0.2) -> None:
        """Buffer an input action for delayed execution."""
        buffered = BufferedInput(action, buffer_time)
        self._buffered_inputs.append(buffered)
        logger.debug(f"Buffered input: {action} for {buffer_time}s")

    def clear_input_buffer(self) -> None:
        """Clear all buffered input actions."""
        self._buffered_inputs.clear()

    def get_movement_vector(self) -> Position:
        """Get current movement vector from input."""
        return Position(self._movement_vector.x, self._movement_vector.y)

    def set_target_position(self, position: Position) -> None:
        """Set target position for movement or ability targeting."""
        self._target_position = position
        logger.debug(f"Target position set: ({position.x}, {position.y})")

    def get_target_position(self) -> Optional[Position]:
        """Get current target position if set."""
        return self._target_position

    def clear_target_position(self) -> None:
        """Clear current target position."""
        self._target_position = None

    def process_pygame_event(self, event: pygame.event.Event) -> bool:
        """
        Process pygame event and convert to controller input.

        Args:
            event: Pygame event to process

        Returns:
            True if event was handled
        """
        if not self.is_enabled:
            return False

        # Handle keyboard events
        if event.type == pygame.KEYDOWN:
            return self._process_key_down(event.key)
        elif event.type == pygame.KEYUP:
            return self._process_key_up(event.key)

        # Handle mouse events
        elif event.type == pygame.MOUSEBUTTONDOWN:
            return self._process_mouse_down(event.button, event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            return self._process_mouse_up(event.button, event.pos)
        elif event.type == pygame.MOUSEMOTION:
            return self._process_mouse_motion(event.pos)

        return False

    def get_controller_statistics(self) -> Dict[str, Any]:
        """Get controller statistics for monitoring."""
        return {
            "enabled": self._enabled,
            "character_id": self._character.character_id,
            "character_name": self._character.name,
            "pressed_actions": len(self._pressed_actions),
            "held_actions": len(self._held_actions),
            "buffered_inputs": len(self._buffered_inputs),
            "has_target": self._target_position is not None,
            "movement_vector": (self._movement_vector.x, self._movement_vector.y),
            "input_process_time_ms": self._input_process_time * 1000,
            "inputs_processed": self._inputs_processed,
        }

    # Private implementation methods

    def _update_input_state(self, action: InputAction, state: InputState) -> None:
        """Update internal input state tracking."""
        if state == InputState.PRESSED:
            self._pressed_actions.add(action)
            self._held_actions.add(action)
            self._action_hold_times[action] = 0.0
        elif state == InputState.RELEASED:
            self._pressed_actions.discard(action)
            self._held_actions.discard(action)
            self._action_hold_times.pop(action, None)

    def _handle_pressed(self, action: InputAction, **kwargs) -> bool:
        """Handle pressed input action."""
        # Movement actions are continuous (handled in update)
        if action in [
            InputAction.MOVE_UP,
            InputAction.MOVE_DOWN,
            InputAction.MOVE_LEFT,
            InputAction.MOVE_RIGHT,
        ]:
            return True

        if action == InputAction.JUMP:
            return self._handle_jump(**kwargs)

        # Ability actions
        if action == InputAction.PRIMARY_ABILITY:
            return self._execute_ability(0, **kwargs)
        elif action == InputAction.SECONDARY_ABILITY:
            return self._execute_ability(1, **kwargs)
        elif action == InputAction.SPECIAL_ABILITY:
            return self._execute_ability(2, **kwargs)
        elif action == InputAction.ULTIMATE_ABILITY:
            return self._execute_ability(3, **kwargs)

        # Interact action
        elif action == InputAction.INTERACT:
            return self._handle_interact(**kwargs)

        return False

    def _handle_held(self, action: InputAction, **kwargs) -> bool:
        """Handle held input action."""
        # Movement is handled in update()
        return action in [
            InputAction.MOVE_UP,
            InputAction.MOVE_DOWN,
            InputAction.MOVE_LEFT,
            InputAction.MOVE_RIGHT,
        ]

    def _handle_released(self, action: InputAction, **kwargs) -> bool:
        """Handle released input action."""
        # Nothing specific to do on release for now
        return True

    def _handle_jump(self, **kwargs) -> bool:
        """Handle jump input with placeholder instrumentation."""
        # Placeholder for future jump integration (physics/animation systems).
        logger.debug("Jump action triggered with context: %s", kwargs)
        return True

    def _execute_ability(self, ability_index: int, **kwargs) -> bool:
        """Execute character ability by index."""
        try:
            abilities = self._character.get_all_abilities()

            if ability_index >= len(abilities):
                logger.warning(
                    f"Ability index {ability_index} out of range for {self._character.name}"
                )
                return False

            ability = abilities[ability_index]

            # Check if ability can be used
            if not ability.can_use():
                logger.debug(f"Ability {ability.name} cannot be used")
                return False

            # Execute ability
            target = kwargs.get("target", self._target_position)
            success = ability.use(target=target, **kwargs)

            # Fire event if event dispatcher is available
            if success and self._event_dispatcher:
                event = CharacterAbilityUsedEvent(
                    character_id=self._character.character_id,
                    ability_id=ability.name,
                    ability_type=str(ability.ability_type),
                    target_position=(
                        (target.x, target.y) if isinstance(target, Position) else None
                    ),
                    ability_power=ability.get_scaled_damage(self._character),
                    energy_consumed=ability.energy_cost,
                    cooldown_applied=ability.cooldown,
                    success=success,
                )
                self._dispatch_event("character_ability_used", event)

            return success

        except Exception as e:
            logger.error(f"Error executing ability {ability_index}: {e}")
            return False

    def _handle_interact(self, **kwargs) -> bool:
        """Handle interact action."""
        # Interact logic would go here (e.g., talk to NPC, open chest)
        logger.debug(f"{self._character.name} attempted to interact")
        return True

    def _update_movement(self, delta_time: float) -> None:
        """Update character movement based on input."""
        # Calculate movement vector from directional inputs
        move_x = 0.0
        move_y = 0.0

        if self.is_action_held(InputAction.MOVE_RIGHT):
            move_x += 1.0
        if self.is_action_held(InputAction.MOVE_LEFT):
            move_x -= 1.0
        if self.is_action_held(InputAction.MOVE_DOWN):
            move_y += 1.0
        if self.is_action_held(InputAction.MOVE_UP):
            move_y -= 1.0

        # Normalize diagonal movement
        if move_x != 0.0 and move_y != 0.0:
            import math

            magnitude = math.sqrt(move_x * move_x + move_y * move_y)
            move_x /= magnitude
            move_y /= magnitude

        # Update movement vector
        self._movement_vector = Position(move_x, move_y)

        # Apply movement to character if there is movement
        if move_x != 0.0 or move_y != 0.0:
            old_position = self._character.position

            # Calculate new position
            movement_speed = self.BASE_MOVEMENT_SPEED * self._character.get_stat(
                "speed"
            )
            new_x = old_position.x + (move_x * movement_speed * delta_time)
            new_y = old_position.y + (move_y * movement_speed * delta_time)

            # Update character position
            new_position = Position(new_x, new_y)
            self._character.position = new_position

            # Fire movement event if position changed significantly
            if self._event_dispatcher and (
                abs(new_x - old_position.x) > 0.01 or abs(new_y - old_position.y) > 0.01
            ):
                event = CharacterMovedEvent(
                    character_id=self._character.character_id,
                    old_position=(old_position.x, old_position.y),
                    new_position=(new_x, new_y),
                    movement_type="walk",
                    movement_speed=movement_speed,
                )
                self._dispatch_event("character_moved", event)

    def _process_buffered_inputs(self) -> None:
        """Process and clean up buffered inputs."""
        # Remove expired buffered inputs
        self._buffered_inputs = [
            bi for bi in self._buffered_inputs if not bi.is_expired()
        ]

        # Try to execute buffered inputs
        for buffered in self._buffered_inputs[:]:
            if self.can_handle_input():
                success = self.handle_input(buffered.action, InputState.PRESSED)
                if success:
                    self._buffered_inputs.remove(buffered)

    def _process_key_down(self, key: int) -> bool:
        """Process keyboard key down event."""
        for action, bound_key in self._input_bindings.items():
            if bound_key == key:
                return self.handle_input(action, InputState.PRESSED)
        return False

    def _process_key_up(self, key: int) -> bool:
        """Process keyboard key up event."""
        for action, bound_key in self._input_bindings.items():
            if bound_key == key:
                return self.handle_input(action, InputState.RELEASED)
        return False

    def _process_mouse_down(self, button: int, pos: Tuple[int, int]) -> bool:
        """Process mouse button down event."""
        # Set target position
        self.set_target_position(Position(float(pos[0]), float(pos[1])))

        # Left click = primary ability
        if button == 1:
            return self.handle_input(
                InputAction.PRIMARY_ABILITY, InputState.PRESSED, mouse_pos=pos
            )
        # Right click = secondary ability
        elif button == 3:
            return self.handle_input(
                InputAction.SECONDARY_ABILITY, InputState.PRESSED, mouse_pos=pos
            )

        return False

    def _process_mouse_up(self, button: int, pos: Tuple[int, int]) -> bool:
        """Process mouse button up event."""
        if button == 1:
            return self.handle_input(
                InputAction.PRIMARY_ABILITY, InputState.RELEASED, mouse_pos=pos
            )
        elif button == 3:
            return self.handle_input(
                InputAction.SECONDARY_ABILITY, InputState.RELEASED, mouse_pos=pos
            )
        return False

    def _process_mouse_motion(self, pos: Tuple[int, int]) -> bool:
        """Process mouse motion event."""
        # Update target position for abilities
        if self.is_action_held(InputAction.PRIMARY_ABILITY) or self.is_action_held(
            InputAction.SECONDARY_ABILITY
        ):
            self.set_target_position(Position(float(pos[0]), float(pos[1])))
            return True
        return False

    def _dispatch_event(self, event_type: str, event_data: Any) -> None:
        """Dispatch event through event dispatcher."""
        if self._event_dispatcher:
            try:
                # Assuming event dispatcher has a dispatch method
                if hasattr(self._event_dispatcher, "dispatch"):
                    self._event_dispatcher.dispatch(event_data)
                elif hasattr(self._event_dispatcher, "fire_event"):
                    self._event_dispatcher.fire_event(event_type, event_data)
                else:
                    logger.warning("Event dispatcher has no dispatch method")
            except Exception as e:
                logger.error(f"Error dispatching event {event_type}: {e}")

    def __repr__(self) -> str:
        """String representation of controller."""
        return (
            f"CharacterController("
            f"character={self._character.name}, "
            f"enabled={self._enabled}, "
            f"pressed_actions={len(self._pressed_actions)}, "
            f"held_actions={len(self._held_actions)})"
        )
