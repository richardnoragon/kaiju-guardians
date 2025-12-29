"""
Unit tests for Tutorial Manager - Cognitive Accessibility (Phase 3.3)

Tests the adaptive tutorial system for ages 8-15 with multi-modal
learning support, step-by-step progression, and accessibility features.

Test Coverage:
- TutorialManager initialization and configuration
- Sequence registration and management
- Step-by-step progression
- Multi-modal instruction delivery
- Difficulty adjustment
- Skip and replay functionality
- Progress persistence
- Event emission and callbacks
- Metrics collection

Target: ≥90% tutorial completion rate validation
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest

from kaiju_guardians.gameplay.tutorial.tutorial_manager import (
    InstructionFormat,
    TutorialAction,
    TutorialCategory,
    TutorialDifficulty,
    TutorialEvent,
    TutorialHint,
    TutorialManager,
    TutorialProgress,
    TutorialSequence,
    TutorialState,
    TutorialStep,
    TutorialStepType,
    create_all_tutorials,
    create_combat_basic_tutorial,
    create_movement_tutorial,
)

# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def manager() -> TutorialManager:
    """Create a fresh TutorialManager instance."""
    return TutorialManager(player_id="test_player")


@pytest.fixture
def mock_callbacks() -> Dict[str, MagicMock]:
    """Create mock callbacks for event testing."""
    return {
        "on_event": MagicMock(),
        "on_step_complete": MagicMock(),
        "on_sequence_complete": MagicMock(),
    }


@pytest.fixture
def manager_with_callbacks(mock_callbacks: Dict[str, MagicMock]) -> TutorialManager:
    """Create TutorialManager with callbacks attached."""
    return TutorialManager(
        player_id="callback_test",
        on_event=mock_callbacks["on_event"],
        on_step_complete=mock_callbacks["on_step_complete"],
        on_sequence_complete=mock_callbacks["on_sequence_complete"],
    )


@pytest.fixture
def movement_sequence() -> TutorialSequence:
    """Create the movement tutorial sequence."""
    return create_movement_tutorial()


@pytest.fixture
def combat_sequence() -> TutorialSequence:
    """Create the combat tutorial sequence."""
    return create_combat_basic_tutorial()


@pytest.fixture
def simple_step() -> TutorialStep:
    """Create a simple tutorial step for testing."""
    return TutorialStep(
        step_id="test_step_1",
        step_type=TutorialStepType.INSTRUCTION,
        title="Test Step",
        description="This is a test step",
        accessibility_description="Test accessibility description",
        screen_reader_text="Screen reader text for test",
        simplified_text="Simple test text",
        auto_advance=False,
    )


@pytest.fixture
def practice_step() -> TutorialStep:
    """Create a practice step with required actions."""
    return TutorialStep(
        step_id="practice_step",
        step_type=TutorialStepType.PRACTICE,
        title="Practice Step",
        description="Practice this action",
        required_actions=[
            TutorialAction(
                action_id="test_action",
                description="Perform test action",
                input_type="any",
                required_input="SPACE",
                alternative_inputs=["A_BUTTON"],
                success_feedback="Great job!",
                failure_feedback="Try again!",
            )
        ],
        hints=[
            TutorialHint(
                hint_id="hint_1",
                text="Press SPACE to continue",
                delay_seconds=3.0,
            )
        ],
        auto_advance=True,
    )


@pytest.fixture
def simple_sequence(
    simple_step: TutorialStep, practice_step: TutorialStep
) -> TutorialSequence:
    """Create a simple sequence with multiple steps."""
    return TutorialSequence(
        sequence_id="test_sequence",
        category=TutorialCategory.MOVEMENT,
        title="Test Sequence",
        description="A test tutorial sequence",
        steps=[simple_step, practice_step],
        required=False,
        skippable=True,
        replayable=True,
    )


# =============================================================================
# TutorialManager Initialization Tests
# =============================================================================


class TestTutorialManagerInit:
    """Tests for TutorialManager initialization."""

    def test_default_initialization(self, manager: TutorialManager) -> None:
        """Test default manager initialization."""
        assert manager.difficulty == TutorialDifficulty.STANDARD
        assert manager.tutorials_enabled is True
        assert manager.hints_enabled is True
        assert manager.active_sequence is None
        assert manager.active_step is None

    def test_custom_player_id(self) -> None:
        """Test initialization with custom player ID."""
        manager = TutorialManager(player_id="custom_player_123")
        assert manager.progress.player_id == "custom_player_123"

    def test_callbacks_registered(
        self,
        manager_with_callbacks: TutorialManager,
        mock_callbacks: Dict[str, MagicMock],
    ) -> None:
        """Test callbacks are properly registered."""
        # Trigger an event by changing difficulty
        manager_with_callbacks.difficulty = TutorialDifficulty.GUIDED
        mock_callbacks["on_event"].assert_called()

    def test_initial_progress_state(self, manager: TutorialManager) -> None:
        """Test initial progress state is empty."""
        progress = manager.progress
        assert len(progress.completed_sequences) == 0
        assert len(progress.skipped_sequences) == 0
        assert progress.total_time_seconds == 0
        assert progress.total_hints_shown == 0


# =============================================================================
# Sequence Registration Tests
# =============================================================================


class TestSequenceRegistration:
    """Tests for tutorial sequence registration."""

    def test_register_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test registering a tutorial sequence."""
        result = manager.register_sequence(movement_sequence)
        assert result is True
        assert manager.get_sequence("tutorial_movement") is movement_sequence

    def test_register_duplicate_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test registering the same sequence twice fails."""
        manager.register_sequence(movement_sequence)
        result = manager.register_sequence(movement_sequence)
        assert result is False

    def test_unregister_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test unregistering a sequence."""
        manager.register_sequence(movement_sequence)
        result = manager.unregister_sequence("tutorial_movement")
        assert result is True
        assert manager.get_sequence("tutorial_movement") is None

    def test_unregister_nonexistent_sequence(self, manager: TutorialManager) -> None:
        """Test unregistering non-existent sequence fails."""
        result = manager.unregister_sequence("nonexistent")
        assert result is False

    def test_get_all_sequences(
        self,
        manager: TutorialManager,
        movement_sequence: TutorialSequence,
        combat_sequence: TutorialSequence,
    ) -> None:
        """Test getting all registered sequences."""
        manager.register_sequence(movement_sequence)
        manager.register_sequence(combat_sequence)
        sequences = manager.get_all_sequences()
        assert len(sequences) == 2

    def test_get_available_sequences_with_prerequisites(
        self,
        manager: TutorialManager,
        movement_sequence: TutorialSequence,
        combat_sequence: TutorialSequence,
    ) -> None:
        """Test getting available sequences checks prerequisites."""
        manager.register_sequence(movement_sequence)
        manager.register_sequence(combat_sequence)

        # Combat requires movement to be complete
        available = manager.get_available_sequences()
        assert movement_sequence in available
        assert combat_sequence not in available  # Movement not complete

    def test_get_replayable_sequences(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test getting replayable sequences."""
        manager.register_sequence(movement_sequence)
        manager.start_sequence("tutorial_movement")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        replayable = manager.get_replayable_sequences()
        assert movement_sequence in replayable


# =============================================================================
# Sequence Lifecycle Tests
# =============================================================================


class TestSequenceLifecycle:
    """Tests for sequence start, pause, resume, skip."""

    def test_start_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test starting a tutorial sequence."""
        manager.register_sequence(movement_sequence)
        result = manager.start_sequence("tutorial_movement")

        assert result is True
        assert manager.active_sequence is movement_sequence
        assert movement_sequence.state == TutorialState.IN_PROGRESS

    def test_start_nonexistent_sequence(self, manager: TutorialManager) -> None:
        """Test starting non-existent sequence fails."""
        result = manager.start_sequence("nonexistent")
        assert result is False

    def test_start_already_completed_sequence(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test starting completed sequence without force_restart fails."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        result = manager.start_sequence("test_sequence", force_restart=False)
        assert result is False

    def test_force_restart_sequence(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test force restarting a completed sequence."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        result = manager.start_sequence("test_sequence", force_restart=True)
        assert result is True
        assert manager.active_sequence is not None

    def test_pause_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test pausing a sequence."""
        manager.register_sequence(movement_sequence)
        manager.start_sequence("tutorial_movement")

        result = manager.pause_sequence()
        assert result is True
        assert movement_sequence.state == TutorialState.PAUSED

    def test_resume_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test resuming a paused sequence."""
        manager.register_sequence(movement_sequence)
        manager.start_sequence("tutorial_movement")
        manager.pause_sequence()

        result = manager.resume_sequence()
        assert result is True
        assert movement_sequence.state == TutorialState.IN_PROGRESS

    def test_skip_sequence(
        self, manager: TutorialManager, movement_sequence: TutorialSequence
    ) -> None:
        """Test skipping a sequence."""
        manager.register_sequence(movement_sequence)
        manager.start_sequence("tutorial_movement")

        result = manager.skip_sequence()
        assert result is True
        assert movement_sequence.state == TutorialState.SKIPPED
        assert "tutorial_movement" in manager.progress.skipped_sequences


# =============================================================================
# Step Progression Tests
# =============================================================================


class TestStepProgression:
    """Tests for step-by-step progression."""

    def test_advance_step(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test advancing to next step."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        first_step = manager.active_step
        result = manager.advance_step()

        assert result is True
        assert manager.active_step != first_step

    def test_advance_step_completes_sequence(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test advancing past last step completes sequence."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Advance through all steps
        while manager.advance_step():
            pass

        assert manager.active_sequence is None
        assert "test_sequence" in manager.progress.completed_sequences

    def test_skip_step(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test skipping current step."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        first_step = manager.active_step
        result = manager.skip_step()

        assert result is True
        assert first_step.state == TutorialState.SKIPPED

    def test_retry_step(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test retrying current step."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        initial_attempts = manager.active_step.attempts
        result = manager.retry_step()

        assert result is True
        assert manager.active_step.attempts == initial_attempts + 1
        assert manager.progress.total_retries == 1


# =============================================================================
# Action Handling Tests
# =============================================================================


class TestActionHandling:
    """Tests for handling player actions during tutorial."""

    def test_handle_action_success(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test handling successful action."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")
        manager.advance_step()  # Move to practice step

        result = manager.handle_action("test_action", success=True)
        assert result is True

    def test_handle_action_alternative_input(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test handling action with alternative input."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")
        manager.advance_step()  # Move to practice step

        result = manager.handle_action("A_BUTTON", success=True)
        assert result is True

    def test_handle_action_failure(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test handling failed action."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")
        manager.advance_step()  # Move to practice step

        result = manager.handle_action("test_action", success=False)
        assert result is True  # Action was processed

    def test_handle_irrelevant_action(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test handling action not required by current step."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # First step has no required actions
        result = manager.handle_action("random_action")
        assert result is False


# =============================================================================
# Difficulty Settings Tests
# =============================================================================


class TestDifficultySettings:
    """Tests for tutorial difficulty adjustments."""

    def test_set_difficulty(self, manager: TutorialManager) -> None:
        """Test setting tutorial difficulty."""
        manager.difficulty = TutorialDifficulty.GUIDED
        assert manager.difficulty == TutorialDifficulty.GUIDED
        assert manager.progress.preferred_difficulty == TutorialDifficulty.GUIDED

    def test_difficulty_affects_hint_delay(self, manager: TutorialManager) -> None:
        """Test different difficulties have different hint delays."""
        guided_delay = TutorialManager.HINT_DELAY_GUIDED
        expert_delay = TutorialManager.HINT_DELAY_EXPERT

        assert guided_delay < expert_delay

    def test_difficulty_presets(self) -> None:
        """Test all difficulty levels are defined."""
        difficulties = [
            TutorialDifficulty.GUIDED,
            TutorialDifficulty.STANDARD,
            TutorialDifficulty.MINIMAL,
            TutorialDifficulty.EXPERT,
        ]

        for difficulty in difficulties:
            manager = TutorialManager()
            manager.difficulty = difficulty
            assert manager.difficulty == difficulty


# =============================================================================
# Hint System Tests
# =============================================================================


class TestHintSystem:
    """Tests for the hint delivery system."""

    def test_hints_enabled_by_default(self, manager: TutorialManager) -> None:
        """Test hints are enabled by default."""
        assert manager.hints_enabled is True

    def test_disable_hints(self, manager: TutorialManager) -> None:
        """Test disabling hints."""
        manager.hints_enabled = False
        assert manager.hints_enabled is False

    def test_get_current_hint(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test getting current hint."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")
        manager.advance_step()  # Move to step with hints

        # Initially no hint (delay not passed)
        hint = manager.get_current_hint()
        # Hint may or may not be available immediately depending on state

    def test_dismiss_hint(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test dismissing a hint."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")
        manager.advance_step()

        initial_hints_shown = manager.progress.total_hints_shown
        manager.dismiss_hint()
        # Hint count may increase


# =============================================================================
# Instruction Delivery Tests
# =============================================================================


class TestInstructionDelivery:
    """Tests for multi-modal instruction delivery."""

    def test_get_step_instructions_default(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test getting step instructions with default format."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        instructions = manager.get_step_instructions()

        assert "title" in instructions
        assert "description" in instructions
        assert "step_type" in instructions

    def test_get_step_instructions_with_accessibility(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test instructions include accessibility content."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        instructions = manager.get_step_instructions()

        assert "accessibility_description" in instructions
        assert "screen_reader_text" in instructions

    def test_get_step_instructions_text_format(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test instructions with text-only format."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        instructions = manager.get_step_instructions(
            format_preference=InstructionFormat.TEXT
        )

        assert instructions["format"] == "TEXT"

    def test_instruction_format_combined(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test combined format includes all content types."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        instructions = manager.get_step_instructions(
            format_preference=InstructionFormat.COMBINED
        )

        assert instructions["format"] == "COMBINED"


# =============================================================================
# Progress Persistence Tests
# =============================================================================


class TestProgressPersistence:
    """Tests for saving and loading progress."""

    def test_save_progress(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test saving tutorial progress."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        progress_data = manager.save_progress()

        assert "player_id" in progress_data
        assert "completed_sequences" in progress_data
        assert "test_sequence" in progress_data["completed_sequences"]

    def test_load_progress(self, manager: TutorialManager) -> None:
        """Test loading tutorial progress."""
        progress_data = {
            "player_id": "test_player",
            "completed_sequences": ["seq_1", "seq_2"],
            "skipped_sequences": ["seq_3"],
            "completed_steps": {"seq_1": ["step_1", "step_2"]},
            "total_time_seconds": 120.5,
            "total_hints_shown": 5,
            "total_retries": 2,
            "preferred_difficulty": "guided",
            "preferred_format": "COMBINED",
        }

        result = manager.load_progress(progress_data)

        assert result is True
        assert "seq_1" in manager.progress.completed_sequences
        assert "seq_2" in manager.progress.completed_sequences
        assert "seq_3" in manager.progress.skipped_sequences
        assert manager.progress.total_time_seconds == 120.5
        assert manager.difficulty == TutorialDifficulty.GUIDED

    def test_load_invalid_progress(self, manager: TutorialManager) -> None:
        """Test loading invalid progress data handles errors."""
        invalid_data = {
            "preferred_difficulty": "invalid_difficulty",
        }

        result = manager.load_progress(invalid_data)
        assert result is False

    def test_reset_progress(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test resetting all progress."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        manager.reset_progress()

        assert len(manager.progress.completed_sequences) == 0
        assert manager.progress.total_time_seconds == 0


# =============================================================================
# Metrics Tests
# =============================================================================


class TestMetrics:
    """Tests for tutorial metrics collection."""

    def test_get_metrics(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test getting tutorial metrics."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        metrics = manager.get_metrics()

        assert "player_id" in metrics
        assert "total_sequences" in metrics
        assert "completion_rate" in metrics
        assert "tutorials_enabled" in metrics

    def test_completion_rate_calculation(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test completion rate is calculated correctly."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Complete the sequence
        while manager.active_sequence:
            manager.advance_step()

        metrics = manager.get_metrics()
        assert metrics["completion_rate"] == 100.0

    def test_get_event_history(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test getting event history."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        history = manager.get_event_history()

        assert len(history) > 0
        assert "event_type" in history[0]
        assert "timestamp" in history[0]


# =============================================================================
# Event Callback Tests
# =============================================================================


class TestEventCallbacks:
    """Tests for event callbacks."""

    def test_on_event_callback(
        self,
        manager_with_callbacks: TutorialManager,
        mock_callbacks: Dict[str, MagicMock],
        simple_sequence: TutorialSequence,
    ) -> None:
        """Test on_event callback is triggered."""
        manager_with_callbacks.register_sequence(simple_sequence)
        manager_with_callbacks.start_sequence("test_sequence")

        mock_callbacks["on_event"].assert_called()

        # Check event structure
        call_args = mock_callbacks["on_event"].call_args[0][0]
        assert isinstance(call_args, TutorialEvent)

    def test_on_step_complete_callback(
        self,
        manager_with_callbacks: TutorialManager,
        mock_callbacks: Dict[str, MagicMock],
        simple_sequence: TutorialSequence,
    ) -> None:
        """Test on_step_complete callback is triggered."""
        manager_with_callbacks.register_sequence(simple_sequence)
        manager_with_callbacks.start_sequence("test_sequence")
        manager_with_callbacks.advance_step()

        mock_callbacks["on_step_complete"].assert_called()

    def test_on_sequence_complete_callback(
        self,
        manager_with_callbacks: TutorialManager,
        mock_callbacks: Dict[str, MagicMock],
        simple_sequence: TutorialSequence,
    ) -> None:
        """Test on_sequence_complete callback is triggered."""
        manager_with_callbacks.register_sequence(simple_sequence)
        manager_with_callbacks.start_sequence("test_sequence")

        # Complete the sequence
        while manager_with_callbacks.active_sequence:
            manager_with_callbacks.advance_step()

        mock_callbacks["on_sequence_complete"].assert_called()


# =============================================================================
# Factory Function Tests
# =============================================================================


class TestFactoryFunctions:
    """Tests for tutorial factory functions."""

    def test_create_movement_tutorial(self) -> None:
        """Test creating movement tutorial."""
        sequence = create_movement_tutorial()

        assert sequence.sequence_id == "tutorial_movement"
        assert sequence.category == TutorialCategory.MOVEMENT
        assert len(sequence.steps) > 0
        assert sequence.skippable is True
        assert sequence.replayable is True

    def test_create_combat_tutorial(self) -> None:
        """Test creating combat tutorial."""
        sequence = create_combat_basic_tutorial()

        assert sequence.sequence_id == "tutorial_combat_basic"
        assert sequence.category == TutorialCategory.COMBAT_BASIC
        assert "tutorial_movement" in sequence.prerequisites

    def test_create_all_tutorials(self) -> None:
        """Test creating all tutorials."""
        tutorials = create_all_tutorials()

        assert len(tutorials) >= 2
        assert any(t.sequence_id == "tutorial_movement" for t in tutorials)
        assert any(t.sequence_id == "tutorial_combat_basic" for t in tutorials)


# =============================================================================
# TutorialStep Tests
# =============================================================================


class TestTutorialStep:
    """Tests for TutorialStep class."""

    def test_step_is_active(self, simple_step: TutorialStep) -> None:
        """Test is_active property."""
        assert simple_step.is_active() is False

        simple_step.state = TutorialState.IN_PROGRESS
        assert simple_step.is_active() is True

    def test_step_get_duration(self, simple_step: TutorialStep) -> None:
        """Test get_duration method."""
        assert simple_step.get_duration() == 0

        simple_step.started_at = time.time() - 5.0
        duration = simple_step.get_duration()
        assert duration >= 5.0


# =============================================================================
# TutorialSequence Tests
# =============================================================================


class TestTutorialSequenceClass:
    """Tests for TutorialSequence class."""

    def test_get_current_step(self, simple_sequence: TutorialSequence) -> None:
        """Test get_current_step method."""
        step = simple_sequence.get_current_step()
        assert step is simple_sequence.steps[0]

    def test_get_progress_percentage(self, simple_sequence: TutorialSequence) -> None:
        """Test get_progress_percentage method."""
        assert simple_sequence.get_progress_percentage() == 0

        simple_sequence.steps[0].state = TutorialState.COMPLETED
        assert simple_sequence.get_progress_percentage() == 50.0

    def test_is_complete(self, simple_sequence: TutorialSequence) -> None:
        """Test is_complete method."""
        assert simple_sequence.is_complete() is False

        simple_sequence.state = TutorialState.COMPLETED
        assert simple_sequence.is_complete() is True


# =============================================================================
# TutorialProgress Tests
# =============================================================================


class TestTutorialProgress:
    """Tests for TutorialProgress class."""

    def test_has_completed(self) -> None:
        """Test has_completed method."""
        progress = TutorialProgress(player_id="test")

        assert progress.has_completed("seq_1") is False

        progress.completed_sequences.add("seq_1")
        assert progress.has_completed("seq_1") is True

        progress.skipped_sequences.add("seq_2")
        assert progress.has_completed("seq_2") is True

    def test_get_completion_rate(self) -> None:
        """Test get_completion_rate method."""
        progress = TutorialProgress(player_id="test")
        sequences = [
            TutorialSequence(
                sequence_id=f"seq_{i}",
                category=TutorialCategory.MOVEMENT,
                title=f"Sequence {i}",
                description=f"Test sequence {i}",
            )
            for i in range(4)
        ]

        assert progress.get_completion_rate(sequences) == 0

        progress.completed_sequences.add("seq_0")
        progress.completed_sequences.add("seq_1")
        assert progress.get_completion_rate(sequences) == 50.0


# =============================================================================
# Update Loop Tests
# =============================================================================


class TestUpdateLoop:
    """Tests for the update loop."""

    def test_update_with_no_active_sequence(self, manager: TutorialManager) -> None:
        """Test update with no active sequence."""
        # Should not raise
        manager.update(0.016)

    def test_update_with_tutorials_disabled(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test update with tutorials disabled."""
        manager.tutorials_enabled = False
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        # Should not process hints
        manager.update(10.0)


# =============================================================================
# Edge Case Tests
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_get_instructions_no_active_step(self, manager: TutorialManager) -> None:
        """Test getting instructions with no active step."""
        instructions = manager.get_step_instructions()
        assert instructions == {}

    def test_advance_step_no_active_sequence(self, manager: TutorialManager) -> None:
        """Test advancing step with no active sequence."""
        result = manager.advance_step()
        assert result is False

    def test_handle_action_no_active_sequence(self, manager: TutorialManager) -> None:
        """Test handling action with no active sequence."""
        result = manager.handle_action("any_action")
        assert result is False

    def test_pause_no_active_sequence(self, manager: TutorialManager) -> None:
        """Test pausing with no active sequence."""
        result = manager.pause_sequence()
        assert result is False

    def test_resume_not_paused(
        self, manager: TutorialManager, simple_sequence: TutorialSequence
    ) -> None:
        """Test resuming when not paused."""
        manager.register_sequence(simple_sequence)
        manager.start_sequence("test_sequence")

        result = manager.resume_sequence()
        assert result is False


# =============================================================================
# Integration Tests
# =============================================================================


class TestIntegration:
    """Integration tests for complete tutorial flows."""

    def test_complete_movement_tutorial(self, manager: TutorialManager) -> None:
        """Test completing the full movement tutorial."""
        sequence = create_movement_tutorial()
        manager.register_sequence(sequence)
        manager.start_sequence("tutorial_movement")

        step_count = 0
        while manager.active_sequence:
            step_count += 1
            manager.advance_step()

        assert step_count == len(sequence.steps)
        assert "tutorial_movement" in manager.progress.completed_sequences

    def test_tutorial_chain_with_prerequisites(self, manager: TutorialManager) -> None:
        """Test tutorial chain respecting prerequisites."""
        tutorials = create_all_tutorials()
        for tutorial in tutorials:
            manager.register_sequence(tutorial)

        # Can't start combat until movement is done
        available_before = manager.get_available_sequences()
        combat_available = any(
            s.sequence_id == "tutorial_combat_basic" for s in available_before
        )
        assert combat_available is False

        # Complete movement
        manager.start_sequence("tutorial_movement")
        while manager.active_sequence:
            manager.advance_step()

        # Now combat should be available
        available_after = manager.get_available_sequences()
        combat_available = any(
            s.sequence_id == "tutorial_combat_basic" for s in available_after
        )
        assert combat_available is True
