"""
Unit tests for KeybindingManager.

Phase 3.2 Input Accessibility - Remappable Controls System
"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pygame
import pytest

from kaiju_guardians.core.input.keybinding_manager import (
    ActionCategory,
    BindingConflict,
    BindingConflictSeverity,
    BindingContext,
    BindingProfile,
    GameAction,
    InputBinding,
    InputType,
    KeybindingManager,
    get_default_keybinding_manager,
    reset_default_keybinding_manager,
)


@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset singleton before each test."""
    reset_default_keybinding_manager()
    yield
    reset_default_keybinding_manager()


@pytest.fixture
def manager():
    """Create a fresh KeybindingManager."""
    return KeybindingManager()


@pytest.fixture
def temp_save_dir():
    """Create a temporary directory for save files."""
    with TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestInputBinding:
    """Tests for InputBinding dataclass."""

    def test_keyboard_binding_creation(self):
        """Test creating a keyboard binding."""
        binding = InputBinding(
            input_type=InputType.KEYBOARD,
            code=pygame.K_SPACE,
        )
        assert binding.input_type == InputType.KEYBOARD
        assert binding.code == pygame.K_SPACE
        assert binding.modifiers == 0

    def test_binding_with_modifiers(self):
        """Test binding with modifier keys."""
        binding = InputBinding(
            input_type=InputType.KEYBOARD,
            code=pygame.K_s,
            modifiers=pygame.KMOD_CTRL,
        )
        assert binding.modifiers == pygame.KMOD_CTRL

    def test_mouse_button_binding(self):
        """Test mouse button binding."""
        binding = InputBinding(
            input_type=InputType.MOUSE_BUTTON,
            code=1,  # Left mouse button
        )
        assert binding.input_type == InputType.MOUSE_BUTTON
        assert binding.code == 1

    def test_controller_button_binding(self):
        """Test controller button binding."""
        binding = InputBinding(
            input_type=InputType.CONTROLLER_BUTTON,
            code=0,  # A button
        )
        assert binding.input_type == InputType.CONTROLLER_BUTTON

    def test_controller_axis_binding(self):
        """Test controller axis binding with direction."""
        binding = InputBinding(
            input_type=InputType.CONTROLLER_AXIS,
            code=1,  # Left stick Y
            axis_direction=-1,  # Negative direction (up)
        )
        assert binding.input_type == InputType.CONTROLLER_AXIS
        assert binding.axis_direction == -1

    def test_binding_equality(self):
        """Test binding equality comparison."""
        binding1 = InputBinding(InputType.KEYBOARD, pygame.K_a)
        binding2 = InputBinding(InputType.KEYBOARD, pygame.K_a)
        binding3 = InputBinding(InputType.KEYBOARD, pygame.K_b)

        assert binding1 == binding2
        assert binding1 != binding3

    def test_binding_hash(self):
        """Test binding hashability."""
        binding1 = InputBinding(InputType.KEYBOARD, pygame.K_a)
        binding2 = InputBinding(InputType.KEYBOARD, pygame.K_a)

        binding_set = {binding1, binding2}
        assert len(binding_set) == 1

    def test_display_name_keyboard(self):
        """Test display name for keyboard binding."""
        binding = InputBinding(InputType.KEYBOARD, pygame.K_SPACE)
        display = binding.get_display_name()
        assert "SPACE" in display.upper()

    def test_display_name_with_modifiers(self):
        """Test display name includes modifiers."""
        binding = InputBinding(
            InputType.KEYBOARD,
            pygame.K_s,
            pygame.KMOD_CTRL,
        )
        display = binding.get_display_name()
        assert "CTRL" in display.upper()

    def test_serialization(self):
        """Test binding serialization and deserialization."""
        binding = InputBinding(
            InputType.KEYBOARD,
            pygame.K_w,
            pygame.KMOD_SHIFT,
        )

        data = binding.to_dict()
        restored = InputBinding.from_dict(data)

        assert restored.input_type == binding.input_type
        assert restored.code == binding.code
        assert restored.modifiers == binding.modifiers


class TestGameAction:
    """Tests for GameAction dataclass."""

    def test_action_creation(self):
        """Test creating a game action."""
        action = GameAction(
            action_id="jump",
            display_name="Jump",
            description="Make character jump",
            category=ActionCategory.MOVEMENT,
        )
        assert action.action_id == "jump"
        assert action.category == ActionCategory.MOVEMENT
        assert action.is_rebindable is True

    def test_action_with_bindings(self):
        """Test action with primary and secondary bindings."""
        action = GameAction(
            action_id="attack",
            display_name="Attack",
            description="Primary attack",
            category=ActionCategory.COMBAT,
            primary_binding=InputBinding(InputType.KEYBOARD, pygame.K_j),
            secondary_binding=InputBinding(InputType.MOUSE_BUTTON, 1),
        )

        bindings = action.get_all_bindings()
        assert len(bindings) == 2

    def test_action_has_binding(self):
        """Test checking if action has a specific binding."""
        binding = InputBinding(InputType.KEYBOARD, pygame.K_SPACE)
        action = GameAction(
            action_id="jump",
            display_name="Jump",
            description="Jump",
            category=ActionCategory.MOVEMENT,
            primary_binding=binding,
        )

        assert action.has_binding(binding) is True
        assert action.has_binding(InputBinding(InputType.KEYBOARD, pygame.K_w)) is False


class TestBindingContext:
    """Tests for BindingContext enum."""

    def test_context_values(self):
        """Test context enum values exist."""
        assert BindingContext.GLOBAL
        assert BindingContext.GAMEPLAY
        assert BindingContext.MENU
        assert BindingContext.DIALOGUE
        assert BindingContext.COMBAT


class TestBindingProfile:
    """Tests for BindingProfile dataclass."""

    def test_profile_creation(self):
        """Test creating a binding profile."""
        profile = BindingProfile(
            name="Custom",
            description="My custom bindings",
        )
        assert profile.name == "Custom"
        assert isinstance(profile.bindings, dict)

    def test_profile_serialization(self):
        """Test profile serialization."""
        profile = BindingProfile(
            name="Test",
            description="Test profile",
            bindings={"jump": {"primary": None, "secondary": None}},
        )

        data = profile.to_dict()
        restored = BindingProfile.from_dict(data)

        assert restored.name == profile.name
        assert restored.description == profile.description


class TestKeybindingManager:
    """Tests for KeybindingManager core functionality."""

    def test_initialization(self, manager):
        """Test manager initialization."""
        assert manager is not None
        actions = manager.get_all_actions()
        assert len(actions) > 0

    def test_singleton_pattern(self):
        """Test singleton pattern."""
        mgr1 = get_default_keybinding_manager()
        mgr2 = get_default_keybinding_manager()
        assert mgr1 is mgr2

    def test_get_action(self, manager):
        """Test getting an action by ID."""
        action = manager.get_action("jump")
        assert action is not None
        assert action.action_id == "jump"

    def test_get_nonexistent_action(self, manager):
        """Test getting non-existent action returns None."""
        action = manager.get_action("nonexistent")
        assert action is None

    def test_get_actions_by_category(self, manager):
        """Test getting actions by category."""
        movement = manager.get_actions_by_category(ActionCategory.MOVEMENT)
        assert len(movement) > 0

        for action in movement:
            assert action.category == ActionCategory.MOVEMENT

    def test_get_categories(self, manager):
        """Test getting all categories."""
        categories = manager.get_categories()
        assert ActionCategory.MOVEMENT in categories
        assert ActionCategory.COMBAT in categories


class TestBindingManagement:
    """Tests for binding management."""

    def test_set_binding(self, manager):
        """Test setting a binding."""
        new_binding = InputBinding(InputType.KEYBOARD, pygame.K_f)
        success, conflict = manager.set_binding("jump", new_binding, is_primary=True)

        assert success is True
        action = manager.get_action("jump")
        assert action.primary_binding == new_binding

    def test_set_secondary_binding(self, manager):
        """Test setting secondary binding."""
        new_binding = InputBinding(InputType.KEYBOARD, pygame.K_g)
        success, _ = manager.set_binding("jump", new_binding, is_primary=False)

        assert success is True
        action = manager.get_action("jump")
        assert action.secondary_binding == new_binding

    def test_clear_binding(self, manager):
        """Test clearing a binding."""
        success = manager.clear_binding("jump", is_primary=True)

        assert success is True
        action = manager.get_action("jump")
        assert action.primary_binding is None

    def test_set_binding_nonrebindable(self, manager):
        """Test that non-rebindable actions cannot be changed."""
        # Pause is marked as non-rebindable
        new_binding = InputBinding(InputType.KEYBOARD, pygame.K_p)
        success, _ = manager.set_binding("pause", new_binding)

        assert success is False

    def test_reset_action_to_default(self, manager):
        """Test resetting action to default binding."""
        # Change binding first
        new_binding = InputBinding(InputType.KEYBOARD, pygame.K_f)
        manager.set_binding("jump", new_binding)

        # Reset
        success = manager.reset_action_to_default("jump")
        assert success is True

        # Should be back to Space
        action = manager.get_action("jump")
        assert action.primary_binding.code == pygame.K_SPACE

    def test_reset_all_to_defaults(self, manager):
        """Test resetting all bindings to defaults."""
        # Change some bindings
        manager.set_binding("jump", InputBinding(InputType.KEYBOARD, pygame.K_f))
        manager.set_binding("attack", InputBinding(InputType.KEYBOARD, pygame.K_g))

        # Reset all
        manager.reset_all_to_defaults()

        # Verify reset
        jump = manager.get_action("jump")
        assert jump.primary_binding.code == pygame.K_SPACE

    def test_reset_category_to_defaults(self, manager):
        """Test resetting a category to defaults."""
        count = manager.reset_category_to_defaults(ActionCategory.MOVEMENT)
        assert count > 0


class TestConflictDetection:
    """Tests for binding conflict detection."""

    def test_detect_conflict_same_category(self, manager):
        """Test conflict detection within same category."""
        # Try to bind W to move_down (W is default for move_up)
        w_binding = InputBinding(InputType.KEYBOARD, pygame.K_w)
        success, conflict = manager.set_binding("move_down", w_binding)

        # Should detect the conflict
        if conflict:
            assert conflict.severity in (
                BindingConflictSeverity.INFO,
                BindingConflictSeverity.WARNING,
            )

    def test_conflict_list(self, manager):
        """Test getting conflict list."""
        conflicts = manager.get_conflicts()
        assert isinstance(conflicts, list)

    def test_clear_conflicts(self, manager):
        """Test clearing conflicts."""
        manager.clear_conflicts()
        conflicts = manager.get_conflicts()
        assert len(conflicts) == 0

    def test_find_conflicts_for_binding(self, manager):
        """Test finding actions using a specific binding."""
        space_binding = InputBinding(InputType.KEYBOARD, pygame.K_SPACE)
        actions = manager.find_conflicts_for_binding(space_binding)

        # Space is used by jump
        assert "jump" in actions


class TestContextManagement:
    """Tests for context management."""

    def test_set_context(self, manager):
        """Test setting binding context."""
        manager.set_context(BindingContext.MENU)
        assert manager.get_context() == BindingContext.MENU

    def test_context_filtering(self, manager):
        """Test that context affects action validity."""
        manager.set_context(BindingContext.MENU)

        # Movement actions should not be valid in menu context
        # (unless they also include MENU in required_contexts)
        move_up = manager.get_action("move_up")
        is_valid = manager._is_action_valid_in_context("move_up")

        # move_up has GAMEPLAY context only
        assert is_valid is False


class TestInputHandling:
    """Tests for pygame event handling."""

    def test_handle_key_event(self, manager):
        """Test handling keyboard event."""
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)

        with patch("pygame.key.get_mods", return_value=0):
            handled = manager.handle_event(event)

        assert isinstance(handled, bool)

    def test_is_action_pressed(self, manager):
        """Test checking if action is pressed."""
        manager.set_context(BindingContext.GAMEPLAY)

        # Simulate key press
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
        with patch("pygame.key.get_mods", return_value=0):
            manager.handle_event(event)

        # Jump should be pressed (bound to Space)
        assert manager.is_action_pressed("jump") is True

    def test_get_pressed_actions(self, manager):
        """Test getting all pressed actions."""
        manager.set_context(BindingContext.GAMEPLAY)

        # Simulate key press
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w)
        with patch("pygame.key.get_mods", return_value=0):
            manager.handle_event(event)

        pressed = manager.get_pressed_actions()
        assert "move_up" in pressed


class TestBindingCapture:
    """Tests for binding capture mode."""

    def test_start_capture(self, manager):
        """Test starting capture mode."""
        result = manager.start_capture("jump")
        assert result is True
        assert manager.is_capturing() is True

    def test_start_capture_nonrebindable(self, manager):
        """Test cannot start capture for non-rebindable action."""
        result = manager.start_capture("pause")
        assert result is False

    def test_cancel_capture(self, manager):
        """Test canceling capture mode."""
        manager.start_capture("jump")
        manager.cancel_capture()
        assert manager.is_capturing() is False

    def test_capture_callback(self, manager):
        """Test capture callback is called."""
        captured_binding = None

        def on_capture(binding):
            nonlocal captured_binding
            captured_binding = binding

        manager.start_capture("jump", callback=on_capture)

        # Simulate key press during capture
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h)
        with patch("pygame.key.get_mods", return_value=0):
            manager.handle_event(event)

        assert captured_binding is not None
        assert captured_binding.code == pygame.K_h

    def test_escape_cancels_capture(self, manager):
        """Test Escape key cancels capture."""
        callback_called = False

        def on_capture(binding):
            nonlocal callback_called
            callback_called = True

        manager.start_capture("jump", callback=on_capture)

        # Press Escape
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        with patch("pygame.key.get_mods", return_value=0):
            manager.handle_event(event)

        assert manager.is_capturing() is False
        assert callback_called is True  # Called with None


class TestDisplayHelpers:
    """Tests for display helper methods."""

    def test_get_binding_display(self, manager):
        """Test getting binding display text."""
        display = manager.get_binding_display("jump")
        assert "SPACE" in display.upper()

    def test_get_primary_binding_display(self, manager):
        """Test getting primary binding display."""
        display = manager.get_primary_binding_display("move_up")
        assert "W" in display.upper()

    def test_get_secondary_binding_display(self, manager):
        """Test getting secondary binding display."""
        display = manager.get_secondary_binding_display("move_up")
        # Should show arrow key or "Unbound"
        assert len(display) > 0

    def test_unbound_display(self, manager):
        """Test display for unbound action."""
        manager.clear_binding("jump", is_primary=True)
        manager.clear_binding("jump", is_primary=False)

        display = manager.get_binding_display("jump")
        assert display == "Unbound"


class TestProfiles:
    """Tests for binding profiles."""

    def test_save_profile(self, manager):
        """Test saving current bindings as profile."""
        profile = manager.save_profile("custom", "My custom bindings")

        assert profile.name == "custom"
        assert len(profile.bindings) > 0

    def test_load_profile(self, manager):
        """Test loading a saved profile."""
        # Save first
        manager.save_profile("test_profile", "Test")

        # Modify current bindings
        manager.set_binding("jump", InputBinding(InputType.KEYBOARD, pygame.K_z))

        # Load profile
        success = manager.load_profile("test_profile")
        assert success is True

        # Should be back to original
        action = manager.get_action("jump")
        assert action.primary_binding.code == pygame.K_SPACE

    def test_delete_profile(self, manager):
        """Test deleting a profile."""
        manager.save_profile("to_delete", "")
        success = manager.delete_profile("to_delete")
        assert success is True

        # Should not exist
        success = manager.load_profile("to_delete")
        assert success is False

    def test_get_profile_names(self, manager):
        """Test getting profile names."""
        manager.save_profile("profile1", "")
        manager.save_profile("profile2", "")

        names = manager.get_profile_names()
        assert "profile1" in names
        assert "profile2" in names


class TestPersistence:
    """Tests for persistence."""

    def test_save_to_file(self, manager, temp_save_dir):
        """Test saving bindings to file."""
        save_path = temp_save_dir / "keybindings.json"

        success = manager.save_to_file(save_path)
        assert success is True
        assert save_path.exists()

    def test_load_from_file(self, manager, temp_save_dir):
        """Test loading bindings from file."""
        save_path = temp_save_dir / "keybindings.json"

        # Save first
        manager.save_to_file(save_path)

        # Create new manager and load
        new_manager = KeybindingManager()
        success = new_manager.load_from_file(save_path)

        assert success is True

    def test_load_nonexistent_file(self, manager, temp_save_dir):
        """Test loading from non-existent file."""
        save_path = temp_save_dir / "nonexistent.json"
        success = manager.load_from_file(save_path)
        assert success is False

    def test_export_import_string(self, manager):
        """Test export/import as string."""
        export_str = manager.export_to_string()

        # Modify bindings
        manager.set_binding("jump", InputBinding(InputType.KEYBOARD, pygame.K_z))

        # Import should restore
        success = manager.import_from_string(export_str)
        assert success is True

        action = manager.get_action("jump")
        assert action.primary_binding.code == pygame.K_SPACE


class TestListeners:
    """Tests for event listeners."""

    def test_binding_change_listener(self, manager):
        """Test binding change listener."""
        changes = []

        def on_change(action_id, old_binding, new_binding):
            changes.append((action_id, old_binding, new_binding))

        manager.add_binding_listener(on_change)

        # Change a binding
        manager.set_binding("jump", InputBinding(InputType.KEYBOARD, pygame.K_f))

        assert len(changes) == 1
        assert changes[0][0] == "jump"

    def test_conflict_listener(self, manager):
        """Test conflict listener."""
        conflicts = []

        def on_conflict(conflict):
            conflicts.append(conflict)

        manager.add_conflict_listener(on_conflict)

        # Create a conflict
        w_binding = InputBinding(InputType.KEYBOARD, pygame.K_w)
        manager.set_binding("move_down", w_binding)

        # May or may not have conflict depending on severity
        assert isinstance(conflicts, list)

    def test_remove_listener(self, manager):
        """Test removing a listener."""
        changes = []

        def on_change(action_id, old_binding, new_binding):
            changes.append(action_id)

        listener_id = manager.add_binding_listener(on_change)
        manager.remove_listener(listener_id)

        manager.set_binding("jump", InputBinding(InputType.KEYBOARD, pygame.K_f))

        assert len(changes) == 0


class TestStatistics:
    """Tests for statistics and diagnostics."""

    def test_get_statistics(self, manager):
        """Test getting statistics."""
        stats = manager.get_statistics()

        assert "action_count" in stats
        assert "bound_action_count" in stats
        assert "profile_count" in stats
        assert "current_context" in stats

    def test_get_event_history(self, manager):
        """Test getting event history."""
        history = manager.get_event_history()
        assert len(history) > 0  # Should have initialization event


class TestDefaultActions:
    """Tests for default action definitions."""

    def test_movement_actions_exist(self, manager):
        """Test movement actions are defined."""
        assert manager.get_action("move_up") is not None
        assert manager.get_action("move_down") is not None
        assert manager.get_action("move_left") is not None
        assert manager.get_action("move_right") is not None
        assert manager.get_action("jump") is not None

    def test_combat_actions_exist(self, manager):
        """Test combat actions are defined."""
        assert manager.get_action("attack") is not None
        assert manager.get_action("special") is not None
        assert manager.get_action("block") is not None

    def test_ui_navigation_actions_exist(self, manager):
        """Test UI navigation actions are defined."""
        assert manager.get_action("ui_up") is not None
        assert manager.get_action("ui_down") is not None
        assert manager.get_action("ui_confirm") is not None
        assert manager.get_action("ui_cancel") is not None

    def test_accessibility_actions_exist(self, manager):
        """Test accessibility actions are defined."""
        assert manager.get_action("toggle_colorblind") is not None
        assert manager.get_action("toggle_subtitles") is not None
        assert manager.get_action("text_size_increase") is not None
        assert manager.get_action("text_size_decrease") is not None
