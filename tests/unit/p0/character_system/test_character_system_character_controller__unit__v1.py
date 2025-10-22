#!/usr/bin/env python3
"""
Unit Tests for Character Controller
Tests input handling, character control, and state management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

from unittest.mock import MagicMock, Mock, patch

import pygame
import pytest

from kaiju_guardians.characters.base.character_stats import Position
from kaiju_guardians.characters.controller.character_controller import (
    BufferedInput,
    CharacterController,
)
from kaiju_guardians.characters.interfaces.i_character_controller import (
    InputAction,
    InputState,
)


@pytest.fixture
def mock_character():
    """Create a mock character for testing."""
    character = Mock()
    character.character_id = "test_character_1"
    character.name = "Test Character"
    character.position = Position(0.0, 0.0)
    character.is_alive = True
    character.can_act = Mock(return_value=True)
    character.get_stat = Mock(return_value=1.0)
    character.get_all_abilities = Mock(return_value=[])
    return character


@pytest.fixture
def mock_event_dispatcher():
    """Create a mock event dispatcher."""
    dispatcher = Mock()
    dispatcher.dispatch = Mock()
    return dispatcher


@pytest.fixture
def controller(mock_character, mock_event_dispatcher):
    """Create a character controller for testing."""
    return CharacterController(mock_character, mock_event_dispatcher)


class TestCharacterControllerInitialization:
    """Test controller initialization."""

    def test_initialization(self, controller, mock_character):
        """Test controller initializes correctly."""
        assert controller.character == mock_character
        assert controller.is_enabled is True
        assert len(controller.input_bindings) > 0

    def test_custom_bindings(self, mock_character):
        """Test initialization with custom bindings."""
        custom_bindings = {InputAction.MOVE_UP: pygame.K_UP}
        controller = CharacterController(mock_character, None, custom_bindings)

        assert controller.get_input_binding(InputAction.MOVE_UP) == pygame.K_UP


class TestControllerEnableDisable:
    """Test controller enable/disable functionality."""

    def test_enable(self, controller):
        """Test enabling controller."""
        controller.disable()
        assert controller.is_enabled is False

        controller.enable()
        assert controller.is_enabled is True

    def test_disable(self, controller):
        """Test disabling controller."""
        controller.disable()
        assert controller.is_enabled is False
        assert len(controller.get_pressed_actions()) == 0


class TestInputHandling:
    """Test input handling functionality."""

    def test_handle_movement_pressed(self, controller):
        """Test handling movement input."""
        success = controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)

        assert success is True
        assert controller.is_action_pressed(InputAction.MOVE_UP)
        assert controller.is_action_held(InputAction.MOVE_UP)

    def test_handle_movement_released(self, controller):
        """Test releasing movement input."""
        controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)
        controller.handle_input(InputAction.MOVE_UP, InputState.RELEASED)

        assert not controller.is_action_held(InputAction.MOVE_UP)

    def test_disabled_controller_ignores_input(self, controller):
        """Test disabled controller doesn't process input."""
        controller.disable()

        success = controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)

        assert success is False


class TestInputBuffering:
    """Test input buffering functionality."""

    def test_buffer_input(self, controller):
        """Test buffering an input action."""
        controller.buffer_input(InputAction.PRIMARY_ABILITY, 0.5)

        # Should have buffered input
        assert len(controller._buffered_inputs) == 1

    def test_buffered_input_expiry(self, controller):
        """Test buffered inputs expire."""
        buffered = BufferedInput(InputAction.PRIMARY_ABILITY, 0.01)
        controller._buffered_inputs.append(buffered)

        import time

        time.sleep(0.02)

        assert buffered.is_expired()

    def test_clear_input_buffer(self, controller):
        """Test clearing input buffer."""
        controller.buffer_input(InputAction.PRIMARY_ABILITY, 0.5)
        controller.clear_input_buffer()

        assert len(controller._buffered_inputs) == 0


class TestMovementVector:
    """Test movement vector calculation."""

    def test_single_direction_movement(self, controller):
        """Test movement in single direction."""
        controller.handle_input(InputAction.MOVE_RIGHT, InputState.PRESSED)
        controller.update(0.016)  # One frame

        movement = controller.get_movement_vector()
        assert movement.x == 1.0
        assert movement.y == 0.0

    def test_diagonal_movement_normalized(self, controller):
        """Test diagonal movement is normalized."""
        controller.handle_input(InputAction.MOVE_RIGHT, InputState.PRESSED)
        controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)
        controller.update(0.016)

        movement = controller.get_movement_vector()

        # Diagonal should be normalized
        import math

        magnitude = math.sqrt(movement.x**2 + movement.y**2)
        assert abs(magnitude - 1.0) < 0.01  # Approximately 1.0

    def test_no_movement(self, controller):
        """Test no movement when no input."""
        controller.update(0.016)

        movement = controller.get_movement_vector()
        assert movement.x == 0.0
        assert movement.y == 0.0


class TestTargetPosition:
    """Test target position management."""

    def test_set_target_position(self, controller):
        """Test setting target position."""
        target = Position(100.0, 200.0)
        controller.set_target_position(target)

        result = controller.get_target_position()
        assert result is not None
        assert result.x == 100.0
        assert result.y == 200.0

    def test_clear_target_position(self, controller):
        """Test clearing target position."""
        controller.set_target_position(Position(100.0, 200.0))
        controller.clear_target_position()

        assert controller.get_target_position() is None


class TestActionHoldTime:
    """Test action hold time tracking."""

    def test_hold_time_tracking(self, controller):
        """Test tracking how long action is held."""
        controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)

        # Simulate multiple frames
        for _ in range(3):
            controller.update(0.016)

        hold_time = controller.get_action_hold_time(InputAction.MOVE_UP)
        assert hold_time > 0.04  # At least 3 frames

    def test_released_action_no_hold_time(self, controller):
        """Test released action has no hold time."""
        controller.handle_input(InputAction.MOVE_UP, InputState.PRESSED)
        controller.update(0.016)
        controller.handle_input(InputAction.MOVE_UP, InputState.RELEASED)

        hold_time = controller.get_action_hold_time(InputAction.MOVE_UP)
        assert hold_time == 0.0


class TestInputBindings:
    """Test input binding management."""

    def test_set_input_binding(self, controller):
        """Test setting custom input binding."""
        controller.set_input_binding(InputAction.JUMP, pygame.K_SPACE)

        binding = controller.get_input_binding(InputAction.JUMP)
        assert binding == pygame.K_SPACE

    def test_clear_input_binding(self, controller):
        """Test clearing input binding."""
        controller.set_input_binding(InputAction.JUMP, pygame.K_SPACE)
        result = controller.clear_input_binding(InputAction.JUMP)

        assert result is True
        assert controller.get_input_binding(InputAction.JUMP) is None


class TestControllerStatistics:
    """Test controller statistics tracking."""

    def test_get_statistics(self, controller):
        """Test getting controller statistics."""
        stats = controller.get_controller_statistics()

        assert "enabled" in stats
        assert "character_id" in stats
        assert "character_name" in stats
        assert "pressed_actions" in stats
        assert "held_actions" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
