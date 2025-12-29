"""
Unit tests for ControllerManager.

Phase 3.2 Input Accessibility - Controller Support Optimization
"""

from typing import Optional
from unittest.mock import MagicMock, Mock, patch

import pygame
import pytest

from kaiju_guardians.core.input.controller_manager import (
    AxisConfig,
    ControllerAxis,
    ControllerButton,
    ControllerManager,
    ControllerProfile,
    ControllerState,
    ControllerType,
    HapticEffect,
    PromptStyle,
    get_default_controller_manager,
    reset_default_controller_manager,
)


@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset singleton before each test."""
    reset_default_controller_manager()
    yield
    reset_default_controller_manager()


@pytest.fixture
def mock_joystick():
    """Create a mock joystick."""
    joystick = Mock()
    joystick.get_id.return_value = 0
    joystick.get_name.return_value = "Xbox Controller"
    joystick.get_guid.return_value = "mock-guid-12345"
    joystick.get_numbuttons.return_value = 16
    joystick.get_numaxes.return_value = 6
    joystick.get_numhats.return_value = 1
    joystick.get_button.return_value = False
    joystick.get_axis.return_value = 0.0
    joystick.get_hat.return_value = (0, 0)
    joystick.rumble.return_value = True
    joystick.stop_rumble.return_value = None
    joystick.init.return_value = None
    return joystick


@pytest.fixture
def manager():
    """Create a fresh ControllerManager with mocked pygame.joystick."""
    with patch("pygame.joystick") as mock_joystick_module:
        mock_joystick_module.get_count.return_value = 0
        mock_joystick_module.get_init.return_value = True
        mgr = ControllerManager()
        return mgr


class TestAxisConfig:
    """Tests for AxisConfig dataclass."""

    def test_axis_config_creation(self):
        """Test creating an axis config with defaults."""
        config = AxisConfig()
        assert config.deadzone == 0.15
        assert config.outer_deadzone == 0.95
        assert config.sensitivity == 1.0
        assert config.inverted is False
        assert config.curve == 1.0

    def test_axis_config_custom_values(self):
        """Test creating axis config with custom values."""
        config = AxisConfig(
            deadzone=0.2,
            sensitivity=1.5,
            inverted=True,
        )
        assert config.deadzone == 0.2
        assert config.sensitivity == 1.5
        assert config.inverted is True


class TestControllerProfile:
    """Tests for ControllerProfile dataclass."""

    def test_profile_creation(self):
        """Test creating a controller profile."""
        profile = ControllerProfile(
            controller_type=ControllerType.XBOX_ONE,
            display_name="Xbox Controller",
            prompt_style=PromptStyle.XBOX,
        )
        assert profile.controller_type == ControllerType.XBOX_ONE
        assert profile.display_name == "Xbox Controller"
        assert profile.prompt_style == PromptStyle.XBOX

    def test_profile_axis_config(self):
        """Test getting axis config from profile."""
        profile = ControllerProfile(
            controller_type=ControllerType.GENERIC,
            display_name="Generic",
            prompt_style=PromptStyle.GENERIC,
        )

        config = profile.get_axis_config(ControllerAxis.LEFT_STICK_X)
        assert isinstance(config, AxisConfig)


class TestHapticEffect:
    """Tests for HapticEffect enum."""

    def test_haptic_effects(self):
        """Test haptic effect values exist."""
        assert HapticEffect.NONE is not None
        assert HapticEffect.LIGHT is not None
        assert HapticEffect.MEDIUM is not None
        assert HapticEffect.HEAVY is not None
        assert HapticEffect.PULSE is not None
        assert HapticEffect.DOUBLE_PULSE is not None


class TestControllerManager:
    """Tests for ControllerManager core functionality."""

    def test_initialization(self, manager):
        """Test manager initialization."""
        assert manager is not None

    def test_singleton_pattern(self):
        """Test that get_default_controller_manager returns same instance."""
        with patch("pygame.joystick") as mock_joystick:
            mock_joystick.get_count.return_value = 0
            mock_joystick.get_init.return_value = True

            mgr1 = get_default_controller_manager()
            mgr2 = get_default_controller_manager()
            assert mgr1 is mgr2

    def test_initialize(self, manager):
        """Test initializing the controller subsystem."""
        with patch("pygame.joystick") as mock_joystick:
            mock_joystick.get_count.return_value = 0
            mock_joystick.get_init.return_value = True

            count = manager.initialize()
            assert count >= 0

    def test_shutdown(self, manager):
        """Test shutting down the controller subsystem."""
        manager.shutdown()
        # Should not raise

    def test_get_controller_count(self, manager):
        """Test getting connected controller count."""
        count = manager.get_controller_count()
        assert count >= 0


class TestDeadzones:
    """Tests for deadzone handling."""

    def test_set_all_deadzones(self, manager):
        """Test setting deadzones for all controllers."""
        manager.set_all_deadzones(0.2)
        # Should not raise

    def test_set_all_sensitivities(self, manager):
        """Test setting sensitivities for all controllers."""
        manager.set_all_sensitivities(1.5)
        # Should not raise


class TestButtonState:
    """Tests for button state tracking with ControllerState."""

    def test_controller_state_button_pressed(self):
        """Test ControllerState button pressed check."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        assert state.is_button_pressed(ControllerButton.A) is False

    def test_controller_state_button_just_pressed(self):
        """Test ControllerState button just pressed check."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        assert state.is_button_just_pressed(ControllerButton.A) is False


class TestAxisState:
    """Tests for axis state tracking with ControllerState."""

    def test_controller_state_get_axis(self):
        """Test getting axis value from ControllerState."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        result = state.get_axis(ControllerAxis.LEFT_STICK_X)
        assert result == 0.0

    def test_controller_state_get_left_stick(self):
        """Test getting left stick values from ControllerState."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        result = state.get_left_stick()
        assert result == (0.0, 0.0)

    def test_controller_state_get_right_stick(self):
        """Test getting right stick values from ControllerState."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        result = state.get_right_stick()
        assert result == (0.0, 0.0)


class TestHapticFeedback:
    """Tests for haptic feedback."""

    def test_play_haptic(self, manager):
        """Test playing haptic effect."""
        # Without controllers, should return False
        result = manager.play_haptic(
            controller_id=0,
            effect=HapticEffect.LIGHT,
            duration=0.1,
        )
        assert result is False  # No controller connected

    def test_stop_haptic(self, manager):
        """Test stopping haptic effect."""
        # Should not raise even without controller
        manager.stop_haptic(0)

    def test_set_rumble_enabled(self, manager):
        """Test enabling/disabling rumble."""
        manager.set_rumble_enabled(False)
        # Should not raise

        manager.set_rumble_enabled(True)
        # Should not raise


class TestEventHandling:
    """Tests for pygame event handling."""

    def test_handle_button_down(self, manager, mock_joystick):
        """Test handling button down event."""
        event = pygame.event.Event(
            pygame.JOYBUTTONDOWN,
            button=0,
            joy=0,
        )

        handled = manager.handle_event(event)
        assert isinstance(handled, bool)

    def test_handle_button_up(self, manager):
        """Test handling button up event."""
        event = pygame.event.Event(
            pygame.JOYBUTTONUP,
            button=0,
            joy=0,
        )

        handled = manager.handle_event(event)
        assert isinstance(handled, bool)

    def test_handle_axis_motion(self, manager):
        """Test handling axis motion event."""
        event = pygame.event.Event(
            pygame.JOYAXISMOTION,
            axis=0,
            value=0.5,
            joy=0,
        )

        handled = manager.handle_event(event)
        assert isinstance(handled, bool)

    def test_handle_controller_added(self, manager, mock_joystick):
        """Test handling controller added event."""
        with patch("pygame.joystick.Joystick", return_value=mock_joystick):
            event = pygame.event.Event(
                pygame.JOYDEVICEADDED,
                device_index=0,
            )
            manager.handle_event(event)
            # Should process without error


class TestControllerProfiles:
    """Tests for controller profile management."""

    def test_get_controller_profile_none(self, manager):
        """Test getting profile for non-existent controller."""
        profile = manager.get_controller_profile(99)
        assert profile is None

    def test_get_controller_type_none(self, manager):
        """Test getting type for non-existent controller."""
        ctype = manager.get_controller_type(99)
        assert ctype is None


class TestListeners:
    """Tests for controller event listeners."""

    def test_add_connected_listener(self, manager):
        """Test adding connected listener."""
        listener_calls = []

        def on_connect(controller_id):
            listener_calls.append(controller_id)

        listener_id = manager.add_connected_listener(on_connect)
        assert listener_id is not None

    def test_add_disconnected_listener(self, manager):
        """Test adding disconnected listener."""

        def on_disconnect(controller_id):
            pass

        listener_id = manager.add_disconnected_listener(on_disconnect)
        assert listener_id is not None

    def test_add_button_listener(self, manager):
        """Test adding button event listener."""

        def on_button(controller_id, button, pressed):
            pass

        listener_id = manager.add_button_listener(on_button)
        assert listener_id is not None

    def test_add_axis_listener(self, manager):
        """Test adding axis event listener."""

        def on_axis(controller_id, axis, value):
            pass

        listener_id = manager.add_axis_listener(on_axis)
        assert listener_id is not None

    def test_remove_listener(self, manager):
        """Test removing a listener."""

        def on_connect(controller_id):
            pass

        listener_id = manager.add_connected_listener(on_connect)
        result = manager.remove_listener(listener_id)
        assert result is True


class TestPromptStyles:
    """Tests for button prompt styles."""

    def test_get_active_prompt_style(self, manager):
        """Test getting active prompt style."""
        style = manager.get_active_prompt_style()
        assert isinstance(style, PromptStyle)

    def test_get_prompt_style_no_controller(self, manager):
        """Test getting prompt style for non-existent controller."""
        style = manager.get_prompt_style(99)
        # Should return default (GENERIC)
        assert isinstance(style, PromptStyle)


class TestStatistics:
    """Tests for statistics and diagnostics."""

    def test_get_statistics(self, manager):
        """Test getting controller statistics."""
        stats = manager.get_statistics()

        assert "controller_count" in stats
        assert "rumble_enabled" in stats

    def test_get_event_history(self, manager):
        """Test getting event history."""
        history = manager.get_event_history()
        assert history is not None


class TestMultipleControllers:
    """Tests for multi-controller support."""

    def test_get_controller_ids(self, manager):
        """Test getting list of controller IDs."""
        ids = manager.get_controller_ids()
        assert isinstance(ids, list)

    def test_set_primary_controller_invalid(self, manager):
        """Test setting primary controller with invalid ID."""
        result = manager.set_primary_controller(99)
        assert result is False

    def test_get_primary_controller_id_none(self, manager):
        """Test getting primary controller when none set."""
        result = manager.get_primary_controller_id()
        # May be None if no controllers


class TestControllerState:
    """Tests for ControllerState dataclass."""

    def test_state_creation(self):
        """Test creating controller state."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        assert state is not None
        assert state.controller_id == 0
        assert state.name == "Test Controller"

    def test_state_button_tracking(self):
        """Test that state tracks buttons correctly."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        # All buttons should be unpressed initially
        for button in ControllerButton:
            assert state.is_button_pressed(button) is False

    def test_state_axis_tracking(self):
        """Test that state tracks axes correctly."""
        state = ControllerState(
            controller_id=0,
            controller_type=ControllerType.GENERIC,
            name="Test Controller",
        )
        # All axes should be zero initially
        for axis in ControllerAxis:
            assert state.get_axis(axis) == 0.0
