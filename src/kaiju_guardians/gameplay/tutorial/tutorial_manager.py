"""
Tutorial System Enhancement - Cognitive Accessibility (Phase 3.3)

Adaptive tutorial system with multi-modal learning support for ages 8-15.
Implements step-by-step progression with visual and text instructions.

Features:
- Step-by-step progression with clear objectives
- Visual + text instructions (multi-modal learning)
- Adjustable difficulty (more/less hand-holding)
- Skip option for experienced players
- Replay option accessible from settings
- Age-appropriate content for target audience (8-15)
- Screen reader and accessibility support
- Telemetry integration for completion tracking

Target: ≥90% tutorial completion rate
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


class TutorialStepType(Enum):
    """Types of tutorial steps for multi-modal learning."""

    INSTRUCTION = auto()  # Basic text/visual instruction
    PRACTICE = auto()  # Player must perform an action
    CHECKPOINT = auto()  # Progress save point
    CHALLENGE = auto()  # Optional skill test
    CELEBRATION = auto()  # Reward/achievement moment
    NARRATIVE = auto()  # Story-driven context
    VIDEO = auto()  # Video demonstration
    INTERACTIVE_HINT = auto()  # Context-sensitive guidance


class TutorialDifficulty(Enum):
    """Tutorial hand-holding levels for cognitive accessibility."""

    GUIDED = "guided"  # Maximum assistance, step-by-step
    STANDARD = "standard"  # Balanced instruction and practice
    MINIMAL = "minimal"  # Brief hints, more player freedom
    EXPERT = "expert"  # Almost no hints, for replay/experienced


class TutorialCategory(Enum):
    """Categories of tutorial content."""

    MOVEMENT = "movement"
    COMBAT_BASIC = "combat_basic"
    COMBAT_ADVANCED = "combat_advanced"
    ABILITIES = "abilities"
    PUZZLES = "puzzles"
    NAVIGATION = "navigation"
    INVENTORY = "inventory"
    CO_OP = "co_op"
    ACCESSIBILITY = "accessibility"


class TutorialState(Enum):
    """Current state of a tutorial step or sequence."""

    NOT_STARTED = auto()
    IN_PROGRESS = auto()
    WAITING_ACTION = auto()  # Waiting for player input
    PAUSED = auto()
    COMPLETED = auto()
    SKIPPED = auto()
    FAILED = auto()  # Player failed but can retry


class InstructionFormat(Enum):
    """Multi-modal instruction delivery formats."""

    TEXT = auto()  # On-screen text
    VISUAL = auto()  # Icons, animations, highlights
    AUDIO = auto()  # Voice-over, sound effects
    HAPTIC = auto()  # Controller vibration cues
    COMBINED = auto()  # All formats together


@dataclass
class TutorialHint:
    """Contextual hint for a tutorial step."""

    hint_id: str
    text: str
    delay_seconds: float = 3.0  # Delay before showing hint
    priority: int = 1  # Higher = more important
    accessibility_text: str = ""  # Screen reader text
    icon: Optional[str] = None
    highlight_element: Optional[str] = None  # UI element to highlight
    show_count: int = 0  # Times this hint was shown
    max_shows: int = 3  # Max times to show before auto-skip


@dataclass
class TutorialAction:
    """An action the player must perform to progress."""

    action_id: str
    description: str
    input_type: str  # "keyboard", "controller", "mouse", "any"
    required_input: str  # e.g., "SPACE", "A_BUTTON", "LEFT_CLICK"
    alternative_inputs: List[str] = field(default_factory=list)
    timeout_seconds: float = 0  # 0 = no timeout
    allow_partial: bool = False  # Accept partial completion
    success_feedback: str = ""
    failure_feedback: str = ""


@dataclass
class TutorialStep:
    """A single step in the tutorial sequence."""

    step_id: str
    step_type: TutorialStepType
    title: str
    description: str

    # Multi-modal content
    visual_content: Optional[str] = None  # Image/animation path
    audio_content: Optional[str] = None  # Audio file path
    video_content: Optional[str] = None  # Video file path

    # Accessibility
    accessibility_description: str = ""
    screen_reader_text: str = ""
    simplified_text: str = ""  # For younger players

    # Actions and progression
    required_actions: List[TutorialAction] = field(default_factory=list)
    hints: List[TutorialHint] = field(default_factory=list)

    # Timing
    min_duration_seconds: float = 0  # Minimum time on step
    max_duration_seconds: float = 0  # Maximum before auto-advance
    auto_advance: bool = False  # Auto-advance when complete

    # State tracking
    state: TutorialState = TutorialState.NOT_STARTED
    started_at: float = 0
    completed_at: float = 0
    attempts: int = 0

    # Difficulty variations
    skip_on_difficulty: Set[TutorialDifficulty] = field(default_factory=set)
    extra_hints_on_difficulty: Set[TutorialDifficulty] = field(default_factory=set)

    # Metrics
    completion_count: int = 0
    average_completion_time: float = 0

    def is_active(self) -> bool:
        """Check if step is currently active."""
        return self.state in (TutorialState.IN_PROGRESS, TutorialState.WAITING_ACTION)

    def get_duration(self) -> float:
        """Get time spent on this step."""
        if self.started_at == 0:
            return 0
        end_time = self.completed_at if self.completed_at > 0 else time.time()
        return end_time - self.started_at


@dataclass
class TutorialSequence:
    """A sequence of related tutorial steps."""

    sequence_id: str
    category: TutorialCategory
    title: str
    description: str

    steps: List[TutorialStep] = field(default_factory=list)

    # Sequence settings
    required: bool = True  # Must complete before gameplay
    skippable: bool = True  # Can be skipped
    replayable: bool = True  # Can replay from settings
    minimum_age: int = 8  # Minimum recommended age

    # Progress tracking
    current_step_index: int = 0
    state: TutorialState = TutorialState.NOT_STARTED
    started_at: float = 0
    completed_at: float = 0
    times_completed: int = 0

    # Dependencies
    prerequisites: List[str] = field(default_factory=list)  # Other sequence IDs

    def get_current_step(self) -> Optional[TutorialStep]:
        """Get the current active step."""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def get_progress_percentage(self) -> float:
        """Get completion percentage."""
        if not self.steps:
            return 0
        completed = sum(
            1
            for s in self.steps
            if s.state in (TutorialState.COMPLETED, TutorialState.SKIPPED)
        )
        return (completed / len(self.steps)) * 100

    def is_complete(self) -> bool:
        """Check if sequence is complete."""
        return self.state in (TutorialState.COMPLETED, TutorialState.SKIPPED)


@dataclass
class TutorialProgress:
    """Player's tutorial progress across all sequences."""

    player_id: str

    # Completed sequences
    completed_sequences: Set[str] = field(default_factory=set)
    skipped_sequences: Set[str] = field(default_factory=set)

    # Step-level tracking
    completed_steps: Dict[str, Set[str]] = field(
        default_factory=dict
    )  # sequence_id -> step_ids

    # Metrics
    total_time_seconds: float = 0
    total_hints_shown: int = 0
    total_retries: int = 0

    # Settings
    preferred_difficulty: TutorialDifficulty = TutorialDifficulty.STANDARD
    preferred_format: InstructionFormat = InstructionFormat.COMBINED

    def has_completed(self, sequence_id: str) -> bool:
        """Check if a sequence was completed."""
        return (
            sequence_id in self.completed_sequences
            or sequence_id in self.skipped_sequences
        )

    def get_completion_rate(self, sequences: List[TutorialSequence]) -> float:
        """Calculate overall tutorial completion rate."""
        if not sequences:
            return 0
        completed = len(self.completed_sequences) + len(self.skipped_sequences)
        return (completed / len(sequences)) * 100


@dataclass
class TutorialEvent:
    """Event emitted during tutorial progression."""

    event_type: str
    sequence_id: str
    step_id: Optional[str]
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)


class TutorialManager:
    """
    Central manager for the adaptive tutorial system.

    Handles:
    - Tutorial sequence registration and management
    - Step-by-step progression with clear objectives
    - Multi-modal instruction delivery (visual + text + audio)
    - Adjustable difficulty (more/less hand-holding)
    - Skip and replay functionality
    - Progress persistence and metrics
    - Accessibility integration (screen reader, simplified text)
    - Telemetry collection for completion rate tracking

    Target Audience: Ages 8-15
    Success Criteria: ≥90% tutorial completion rate
    """

    # Timing constants
    HINT_DELAY_GUIDED = 2.0
    HINT_DELAY_STANDARD = 5.0
    HINT_DELAY_MINIMAL = 10.0
    HINT_DELAY_EXPERT = 30.0

    # Step timeouts
    STEP_TIMEOUT_GUIDED = 0  # No timeout
    STEP_TIMEOUT_STANDARD = 120.0  # 2 minutes
    STEP_TIMEOUT_MINIMAL = 60.0  # 1 minute
    STEP_TIMEOUT_EXPERT = 30.0  # 30 seconds

    def __init__(
        self,
        player_id: str = "default",
        on_event: Optional[Callable[[TutorialEvent], None]] = None,
        on_step_complete: Optional[Callable[[TutorialStep], None]] = None,
        on_sequence_complete: Optional[Callable[[TutorialSequence], None]] = None,
    ):
        """Initialize the tutorial manager."""
        self._player_id = player_id
        self._on_event = on_event
        self._on_step_complete = on_step_complete
        self._on_sequence_complete = on_sequence_complete

        # Registered sequences
        self._sequences: Dict[str, TutorialSequence] = {}

        # Player progress
        self._progress = TutorialProgress(player_id=player_id)

        # Current active sequence
        self._active_sequence: Optional[TutorialSequence] = None

        # Settings
        self._difficulty = TutorialDifficulty.STANDARD
        self._instruction_format = InstructionFormat.COMBINED
        self._tutorials_enabled = True
        self._hints_enabled = True
        self._auto_advance_enabled = True

        # Metrics
        self._events: List[TutorialEvent] = []
        self._session_start = time.time()

        # Hint timing
        self._last_hint_time: float = 0
        self._pending_hints: List[TutorialHint] = []

        logger.info(f"TutorialManager initialized for player: {player_id}")

    @property
    def difficulty(self) -> TutorialDifficulty:
        """Get current tutorial difficulty."""
        return self._difficulty

    @difficulty.setter
    def difficulty(self, value: TutorialDifficulty) -> None:
        """Set tutorial difficulty."""
        self._difficulty = value
        self._progress.preferred_difficulty = value
        self._emit_event("difficulty_changed", details={"difficulty": value.value})
        logger.info(f"Tutorial difficulty set to: {value.value}")

    @property
    def tutorials_enabled(self) -> bool:
        """Check if tutorials are enabled."""
        return self._tutorials_enabled

    @tutorials_enabled.setter
    def tutorials_enabled(self, value: bool) -> None:
        """Enable or disable tutorials."""
        self._tutorials_enabled = value
        self._emit_event("tutorials_toggled", details={"enabled": value})

    @property
    def hints_enabled(self) -> bool:
        """Check if hints are enabled."""
        return self._hints_enabled

    @hints_enabled.setter
    def hints_enabled(self, value: bool) -> None:
        """Enable or disable hints."""
        self._hints_enabled = value
        self._emit_event("hints_toggled", details={"enabled": value})

    @property
    def active_sequence(self) -> Optional[TutorialSequence]:
        """Get the currently active tutorial sequence."""
        return self._active_sequence

    @property
    def active_step(self) -> Optional[TutorialStep]:
        """Get the currently active tutorial step."""
        if self._active_sequence:
            return self._active_sequence.get_current_step()
        return None

    @property
    def progress(self) -> TutorialProgress:
        """Get player's tutorial progress."""
        return self._progress

    def register_sequence(self, sequence: TutorialSequence) -> bool:
        """
        Register a tutorial sequence.

        Args:
            sequence: The tutorial sequence to register

        Returns:
            True if registered successfully
        """
        if sequence.sequence_id in self._sequences:
            logger.warning(f"Sequence already registered: {sequence.sequence_id}")
            return False

        self._sequences[sequence.sequence_id] = sequence
        self._emit_event("sequence_registered", sequence_id=sequence.sequence_id)
        logger.info(
            f"Registered tutorial sequence: {sequence.sequence_id} ({len(sequence.steps)} steps)"
        )
        return True

    def unregister_sequence(self, sequence_id: str) -> bool:
        """Unregister a tutorial sequence."""
        if sequence_id not in self._sequences:
            return False

        del self._sequences[sequence_id]
        self._emit_event("sequence_unregistered", sequence_id=sequence_id)
        return True

    def get_sequence(self, sequence_id: str) -> Optional[TutorialSequence]:
        """Get a registered sequence by ID."""
        return self._sequences.get(sequence_id)

    def get_all_sequences(self) -> List[TutorialSequence]:
        """Get all registered sequences."""
        return list(self._sequences.values())

    def get_available_sequences(self) -> List[TutorialSequence]:
        """Get sequences that can be started (prerequisites met)."""
        available = []
        for seq in self._sequences.values():
            if self._check_prerequisites(seq):
                available.append(seq)
        return available

    def get_replayable_sequences(self) -> List[TutorialSequence]:
        """Get sequences that can be replayed."""
        return [
            seq
            for seq in self._sequences.values()
            if seq.replayable and self._progress.has_completed(seq.sequence_id)
        ]

    def start_sequence(self, sequence_id: str, force_restart: bool = False) -> bool:
        """
        Start a tutorial sequence.

        Args:
            sequence_id: ID of the sequence to start
            force_restart: If True, restart even if already completed

        Returns:
            True if sequence started successfully
        """
        sequence = self._sequences.get(sequence_id)
        if not sequence:
            logger.error(f"Sequence not found: {sequence_id}")
            return False

        # Check if already completed
        if self._progress.has_completed(sequence_id) and not force_restart:
            logger.info(f"Sequence already completed: {sequence_id}")
            return False

        # Check prerequisites
        if not self._check_prerequisites(sequence):
            logger.warning(f"Prerequisites not met for: {sequence_id}")
            return False

        # Stop any active sequence
        if self._active_sequence:
            self.pause_sequence()

        # Reset sequence state for restart
        if force_restart:
            sequence.current_step_index = 0
            sequence.state = TutorialState.NOT_STARTED
            for step in sequence.steps:
                step.state = TutorialState.NOT_STARTED
                step.started_at = 0
                step.completed_at = 0

        # Start the sequence
        self._active_sequence = sequence
        sequence.state = TutorialState.IN_PROGRESS
        sequence.started_at = time.time()

        self._emit_event(
            "sequence_started",
            sequence_id=sequence_id,
            details={"is_replay": force_restart},
        )

        # Start first step
        self._start_current_step()

        logger.info(f"Started tutorial sequence: {sequence_id}")
        return True

    def skip_sequence(self, sequence_id: Optional[str] = None) -> bool:
        """
        Skip a tutorial sequence.

        Args:
            sequence_id: ID of sequence to skip, or None for active sequence

        Returns:
            True if skipped successfully
        """
        if sequence_id:
            sequence = self._sequences.get(sequence_id)
        else:
            sequence = self._active_sequence

        if not sequence:
            return False

        if not sequence.skippable:
            logger.warning(f"Sequence is not skippable: {sequence.sequence_id}")
            return False

        sequence.state = TutorialState.SKIPPED
        sequence.completed_at = time.time()
        self._progress.skipped_sequences.add(sequence.sequence_id)

        self._emit_event(
            "sequence_skipped",
            sequence_id=sequence.sequence_id,
            details={"progress": sequence.get_progress_percentage()},
        )

        if self._active_sequence == sequence:
            self._active_sequence = None

        logger.info(f"Skipped tutorial sequence: {sequence.sequence_id}")
        return True

    def pause_sequence(self) -> bool:
        """Pause the active sequence."""
        if not self._active_sequence:
            return False

        self._active_sequence.state = TutorialState.PAUSED
        current_step = self._active_sequence.get_current_step()
        if current_step:
            current_step.state = TutorialState.PAUSED

        self._emit_event(
            "sequence_paused", sequence_id=self._active_sequence.sequence_id
        )
        return True

    def resume_sequence(self) -> bool:
        """Resume a paused sequence."""
        if (
            not self._active_sequence
            or self._active_sequence.state != TutorialState.PAUSED
        ):
            return False

        self._active_sequence.state = TutorialState.IN_PROGRESS
        current_step = self._active_sequence.get_current_step()
        if current_step:
            current_step.state = TutorialState.IN_PROGRESS

        self._emit_event(
            "sequence_resumed", sequence_id=self._active_sequence.sequence_id
        )
        return True

    def advance_step(self) -> bool:
        """
        Advance to the next step in the sequence.

        Returns:
            True if advanced, False if sequence complete or no active sequence
        """
        if not self._active_sequence:
            return False

        current_step = self._active_sequence.get_current_step()
        if current_step:
            self._complete_step(current_step)

        # Move to next step
        self._active_sequence.current_step_index += 1

        # Check if sequence complete
        if self._active_sequence.current_step_index >= len(self._active_sequence.steps):
            self._complete_sequence()
            return False

        # Start next step
        self._start_current_step()
        return True

    def skip_step(self) -> bool:
        """Skip the current step."""
        if not self._active_sequence:
            return False

        current_step = self._active_sequence.get_current_step()
        if current_step:
            current_step.state = TutorialState.SKIPPED
            current_step.completed_at = time.time()

            self._emit_event(
                "step_skipped",
                sequence_id=self._active_sequence.sequence_id,
                step_id=current_step.step_id,
            )

        return self.advance_step()

    def retry_step(self) -> bool:
        """Retry the current step."""
        if not self._active_sequence:
            return False

        current_step = self._active_sequence.get_current_step()
        if not current_step:
            return False

        current_step.state = TutorialState.NOT_STARTED
        current_step.attempts += 1
        self._progress.total_retries += 1

        self._emit_event(
            "step_retry",
            sequence_id=self._active_sequence.sequence_id,
            step_id=current_step.step_id,
            details={"attempt": current_step.attempts},
        )

        self._start_current_step()
        return True

    def handle_action(self, action_id: str, success: bool = True) -> bool:
        """
        Handle a player action during tutorial.

        Args:
            action_id: The action that was performed
            success: Whether the action was successful

        Returns:
            True if action was relevant and processed
        """
        if not self._active_sequence:
            return False

        current_step = self._active_sequence.get_current_step()
        if not current_step or current_step.state != TutorialState.WAITING_ACTION:
            return False

        # Find matching required action
        for action in current_step.required_actions:
            if action.action_id == action_id or action_id in action.alternative_inputs:
                if success:
                    self._emit_event(
                        "action_completed",
                        sequence_id=self._active_sequence.sequence_id,
                        step_id=current_step.step_id,
                        details={
                            "action_id": action_id,
                            "feedback": action.success_feedback,
                        },
                    )

                    # Check if all actions complete
                    if self._check_step_complete(current_step):
                        if current_step.auto_advance:
                            self.advance_step()
                    return True
                else:
                    self._emit_event(
                        "action_failed",
                        sequence_id=self._active_sequence.sequence_id,
                        step_id=current_step.step_id,
                        details={
                            "action_id": action_id,
                            "feedback": action.failure_feedback,
                        },
                    )
                    return True

        return False

    def update(self, delta_time: float) -> None:
        """
        Update the tutorial system.

        Args:
            delta_time: Time since last update in seconds
        """
        if not self._active_sequence or not self._tutorials_enabled:
            return

        current_step = self._active_sequence.get_current_step()
        if not current_step or not current_step.is_active():
            return

        # Check for step timeout
        if current_step.max_duration_seconds > 0:
            duration = current_step.get_duration()
            if duration >= current_step.max_duration_seconds:
                if self._auto_advance_enabled:
                    self.advance_step()
                return

        # Process hints
        if self._hints_enabled:
            self._update_hints(current_step, delta_time)

    def get_current_hint(self) -> Optional[TutorialHint]:
        """Get the current hint to display."""
        if not self._pending_hints:
            return None
        return self._pending_hints[0]

    def dismiss_hint(self) -> None:
        """Dismiss the current hint."""
        if self._pending_hints:
            hint = self._pending_hints.pop(0)
            hint.show_count += 1
            self._progress.total_hints_shown += 1

    def get_step_instructions(
        self,
        step: Optional[TutorialStep] = None,
        format_preference: Optional[InstructionFormat] = None,
    ) -> Dict[str, Any]:
        """
        Get formatted instructions for a step.

        Args:
            step: The step to get instructions for (or current step)
            format_preference: Preferred instruction format

        Returns:
            Dictionary with instruction content for different formats
        """
        if step is None:
            step = self.active_step

        if step is None:
            return {}

        fmt = format_preference or self._instruction_format

        instructions = {
            "title": step.title,
            "description": step.description,
            "step_type": step.step_type.name,
            "format": fmt.name,
        }

        # Add accessibility content
        if step.accessibility_description:
            instructions["accessibility_description"] = step.accessibility_description
        if step.screen_reader_text:
            instructions["screen_reader_text"] = step.screen_reader_text
        if step.simplified_text:
            instructions["simplified_text"] = step.simplified_text

        # Add multi-modal content based on format
        if fmt in (InstructionFormat.VISUAL, InstructionFormat.COMBINED):
            if step.visual_content:
                instructions["visual_content"] = step.visual_content
            if step.video_content:
                instructions["video_content"] = step.video_content

        if fmt in (InstructionFormat.AUDIO, InstructionFormat.COMBINED):
            if step.audio_content:
                instructions["audio_content"] = step.audio_content

        # Add required actions
        if step.required_actions:
            instructions["required_actions"] = [
                {
                    "action_id": a.action_id,
                    "description": a.description,
                    "input_type": a.input_type,
                    "required_input": a.required_input,
                }
                for a in step.required_actions
            ]

        return instructions

    def get_metrics(self) -> Dict[str, Any]:
        """Get tutorial system metrics."""
        total_sequences = len(self._sequences)
        completed = len(self._progress.completed_sequences)
        skipped = len(self._progress.skipped_sequences)

        completion_rate = 0
        if total_sequences > 0:
            completion_rate = ((completed + skipped) / total_sequences) * 100

        return {
            "player_id": self._player_id,
            "total_sequences": total_sequences,
            "completed_sequences": completed,
            "skipped_sequences": skipped,
            "completion_rate": completion_rate,
            "total_time_seconds": self._progress.total_time_seconds,
            "total_hints_shown": self._progress.total_hints_shown,
            "total_retries": self._progress.total_retries,
            "difficulty": self._difficulty.value,
            "tutorials_enabled": self._tutorials_enabled,
            "hints_enabled": self._hints_enabled,
            "session_duration": time.time() - self._session_start,
            "events_count": len(self._events),
        }

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get history of tutorial events."""
        return [
            {
                "event_type": e.event_type,
                "sequence_id": e.sequence_id,
                "step_id": e.step_id,
                "timestamp": e.timestamp,
                "details": e.details,
            }
            for e in self._events
        ]

    def save_progress(self) -> Dict[str, Any]:
        """Serialize progress for persistence."""
        return {
            "player_id": self._progress.player_id,
            "completed_sequences": list(self._progress.completed_sequences),
            "skipped_sequences": list(self._progress.skipped_sequences),
            "completed_steps": {
                k: list(v) for k, v in self._progress.completed_steps.items()
            },
            "total_time_seconds": self._progress.total_time_seconds,
            "total_hints_shown": self._progress.total_hints_shown,
            "total_retries": self._progress.total_retries,
            "preferred_difficulty": self._progress.preferred_difficulty.value,
            "preferred_format": self._progress.preferred_format.name,
        }

    def load_progress(self, data: Dict[str, Any]) -> bool:
        """Load progress from serialized data."""
        try:
            self._progress.completed_sequences = set(
                data.get("completed_sequences", [])
            )
            self._progress.skipped_sequences = set(data.get("skipped_sequences", []))
            self._progress.completed_steps = {
                k: set(v) for k, v in data.get("completed_steps", {}).items()
            }
            self._progress.total_time_seconds = data.get("total_time_seconds", 0)
            self._progress.total_hints_shown = data.get("total_hints_shown", 0)
            self._progress.total_retries = data.get("total_retries", 0)

            difficulty_str = data.get("preferred_difficulty", "standard")
            self._progress.preferred_difficulty = TutorialDifficulty(difficulty_str)
            self._difficulty = self._progress.preferred_difficulty

            format_str = data.get("preferred_format", "COMBINED")
            self._progress.preferred_format = InstructionFormat[format_str]
            self._instruction_format = self._progress.preferred_format

            logger.info(f"Loaded tutorial progress for player: {self._player_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to load tutorial progress: {e}")
            return False

    def reset_progress(self) -> None:
        """Reset all tutorial progress."""
        self._progress = TutorialProgress(player_id=self._player_id)
        self._active_sequence = None
        self._events.clear()

        for sequence in self._sequences.values():
            sequence.state = TutorialState.NOT_STARTED
            sequence.current_step_index = 0
            for step in sequence.steps:
                step.state = TutorialState.NOT_STARTED
                step.started_at = 0
                step.completed_at = 0

        self._emit_event("progress_reset")
        logger.info(f"Reset tutorial progress for player: {self._player_id}")

    # Private methods

    def _check_prerequisites(self, sequence: TutorialSequence) -> bool:
        """Check if prerequisites are met for a sequence."""
        for prereq_id in sequence.prerequisites:
            if not self._progress.has_completed(prereq_id):
                return False
        return True

    def _start_current_step(self) -> None:
        """Start the current step in the active sequence."""
        if not self._active_sequence:
            return

        step = self._active_sequence.get_current_step()
        if not step:
            return

        # Check if step should be skipped on current difficulty
        if self._difficulty in step.skip_on_difficulty:
            self.skip_step()
            return

        step.state = TutorialState.IN_PROGRESS
        step.started_at = time.time()
        step.attempts += 1

        # Queue hints based on difficulty
        self._pending_hints = list(step.hints)
        if self._difficulty in step.extra_hints_on_difficulty:
            # Add extra hints for guided difficulty
            pass

        # Set to waiting if actions required
        if step.required_actions:
            step.state = TutorialState.WAITING_ACTION

        self._emit_event(
            "step_started",
            sequence_id=self._active_sequence.sequence_id,
            step_id=step.step_id,
            details={
                "step_type": step.step_type.name,
                "attempt": step.attempts,
            },
        )

        if self._on_step_complete:
            # Note: This callback is for step start notification
            pass

    def _complete_step(self, step: TutorialStep) -> None:
        """Mark a step as completed."""
        step.state = TutorialState.COMPLETED
        step.completed_at = time.time()
        step.completion_count += 1

        # Update average completion time
        duration = step.get_duration()
        if step.completion_count == 1:
            step.average_completion_time = duration
        else:
            step.average_completion_time = (
                step.average_completion_time * (step.completion_count - 1) + duration
            ) / step.completion_count

        # Track in progress
        if self._active_sequence:
            seq_id = self._active_sequence.sequence_id
            if seq_id not in self._progress.completed_steps:
                self._progress.completed_steps[seq_id] = set()
            self._progress.completed_steps[seq_id].add(step.step_id)

        self._emit_event(
            "step_completed",
            sequence_id=(
                self._active_sequence.sequence_id if self._active_sequence else ""
            ),
            step_id=step.step_id,
            details={"duration_seconds": duration},
        )

        if self._on_step_complete:
            self._on_step_complete(step)

    def _complete_sequence(self) -> None:
        """Mark the active sequence as completed."""
        if not self._active_sequence:
            return

        self._active_sequence.state = TutorialState.COMPLETED
        self._active_sequence.completed_at = time.time()
        self._active_sequence.times_completed += 1

        duration = self._active_sequence.completed_at - self._active_sequence.started_at
        self._progress.total_time_seconds += duration
        self._progress.completed_sequences.add(self._active_sequence.sequence_id)

        self._emit_event(
            "sequence_completed",
            sequence_id=self._active_sequence.sequence_id,
            details={
                "duration_seconds": duration,
                "times_completed": self._active_sequence.times_completed,
            },
        )

        if self._on_sequence_complete:
            self._on_sequence_complete(self._active_sequence)

        logger.info(
            f"Completed tutorial sequence: {self._active_sequence.sequence_id} "
            f"in {duration:.1f}s"
        )

        self._active_sequence = None

    def _check_step_complete(self, step: TutorialStep) -> bool:
        """Check if all required actions for a step are complete."""
        # For now, assume step is complete when any action is performed
        # In a real implementation, track individual action completion
        return True

    def _update_hints(self, step: TutorialStep, delta_time: float) -> None:
        """Update hint timing and queuing."""
        if not self._pending_hints:
            return

        # Get hint delay based on difficulty
        hint_delay = {
            TutorialDifficulty.GUIDED: self.HINT_DELAY_GUIDED,
            TutorialDifficulty.STANDARD: self.HINT_DELAY_STANDARD,
            TutorialDifficulty.MINIMAL: self.HINT_DELAY_MINIMAL,
            TutorialDifficulty.EXPERT: self.HINT_DELAY_EXPERT,
        }.get(self._difficulty, self.HINT_DELAY_STANDARD)

        current_time = time.time()

        # Check if it's time to show next hint
        if current_time - self._last_hint_time >= hint_delay:
            hint = self._pending_hints[0]
            if hint.show_count < hint.max_shows:
                self._emit_event(
                    "hint_shown",
                    sequence_id=(
                        self._active_sequence.sequence_id
                        if self._active_sequence
                        else ""
                    ),
                    step_id=step.step_id,
                    details={"hint_id": hint.hint_id, "hint_text": hint.text},
                )
                self._last_hint_time = current_time

    def _emit_event(
        self,
        event_type: str,
        sequence_id: str = "",
        step_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Emit a tutorial event."""
        event = TutorialEvent(
            event_type=event_type,
            sequence_id=sequence_id,
            step_id=step_id,
            timestamp=time.time(),
            details=details or {},
        )

        self._events.append(event)

        if self._on_event:
            self._on_event(event)

        logger.debug(f"Tutorial event: {event_type} - {details}")


def create_movement_tutorial() -> TutorialSequence:
    """Create the basic movement tutorial sequence."""
    return TutorialSequence(
        sequence_id="tutorial_movement",
        category=TutorialCategory.MOVEMENT,
        title="Basic Movement",
        description="Learn how to move and navigate the world",
        required=True,
        skippable=True,
        replayable=True,
        minimum_age=8,
        steps=[
            TutorialStep(
                step_id="movement_intro",
                step_type=TutorialStepType.INSTRUCTION,
                title="Welcome, Guardian!",
                description="Let's learn how to move around. You can use the arrow keys or WASD to move.",
                accessibility_description="Tutorial introduction for movement controls",
                screen_reader_text="Welcome to the movement tutorial. Use arrow keys or W A S D to move your character.",
                simplified_text="Hi! Press the arrow keys to walk around!",
                auto_advance=False,
                min_duration_seconds=2.0,
            ),
            TutorialStep(
                step_id="movement_practice",
                step_type=TutorialStepType.PRACTICE,
                title="Try Moving!",
                description="Move around using the arrow keys or WASD. Try moving in all four directions!",
                accessibility_description="Practice moving in all directions",
                screen_reader_text="Move in all four directions using arrow keys or W A S D",
                simplified_text="Walk around! Try going up, down, left, and right!",
                required_actions=[
                    TutorialAction(
                        action_id="move_up",
                        description="Move up",
                        input_type="any",
                        required_input="W",
                        alternative_inputs=["UP_ARROW", "LEFT_STICK_UP"],
                        success_feedback="Great! You moved up!",
                    ),
                    TutorialAction(
                        action_id="move_down",
                        description="Move down",
                        input_type="any",
                        required_input="S",
                        alternative_inputs=["DOWN_ARROW", "LEFT_STICK_DOWN"],
                        success_feedback="Perfect! You moved down!",
                    ),
                ],
                hints=[
                    TutorialHint(
                        hint_id="hint_wasd",
                        text="Try pressing W, A, S, or D to move!",
                        delay_seconds=5.0,
                        accessibility_text="Hint: Use W A S D keys or arrow keys to move",
                    ),
                ],
                auto_advance=True,
            ),
            TutorialStep(
                step_id="movement_complete",
                step_type=TutorialStepType.CELEBRATION,
                title="Movement Mastered!",
                description="Excellent! You've learned how to move. You're ready for adventure!",
                accessibility_description="Movement tutorial completion celebration",
                screen_reader_text="Congratulations! You have completed the movement tutorial.",
                simplified_text="Awesome! You did it! Now you can move anywhere!",
                auto_advance=True,
                min_duration_seconds=2.0,
            ),
        ],
    )


def create_combat_basic_tutorial() -> TutorialSequence:
    """Create the basic combat tutorial sequence."""
    return TutorialSequence(
        sequence_id="tutorial_combat_basic",
        category=TutorialCategory.COMBAT_BASIC,
        title="Basic Combat",
        description="Learn the basics of combat and defeating enemies",
        required=True,
        skippable=True,
        replayable=True,
        minimum_age=8,
        prerequisites=["tutorial_movement"],
        steps=[
            TutorialStep(
                step_id="combat_intro",
                step_type=TutorialStepType.INSTRUCTION,
                title="Time to Fight!",
                description="Now let's learn how to attack enemies. Press SPACE or the A button to attack.",
                accessibility_description="Combat tutorial introduction",
                screen_reader_text="Combat tutorial. Press Space bar or A button on controller to attack.",
                simplified_text="Let's fight! Press SPACE to attack!",
                auto_advance=False,
            ),
            TutorialStep(
                step_id="combat_attack",
                step_type=TutorialStepType.PRACTICE,
                title="Attack!",
                description="Try attacking! Press SPACE to perform a basic attack.",
                accessibility_description="Practice basic attack",
                screen_reader_text="Press Space to perform a basic attack",
                simplified_text="Press SPACE to attack!",
                required_actions=[
                    TutorialAction(
                        action_id="basic_attack",
                        description="Perform a basic attack",
                        input_type="any",
                        required_input="SPACE",
                        alternative_inputs=["A_BUTTON", "LEFT_CLICK"],
                        success_feedback="Nice attack!",
                    ),
                ],
                hints=[
                    TutorialHint(
                        hint_id="hint_attack",
                        text="Press SPACE to attack!",
                        delay_seconds=3.0,
                    ),
                ],
                auto_advance=True,
            ),
            TutorialStep(
                step_id="combat_dodge",
                step_type=TutorialStepType.PRACTICE,
                title="Dodge!",
                description="Dodging helps you avoid enemy attacks. Press SHIFT to dodge.",
                accessibility_description="Practice dodge mechanic",
                screen_reader_text="Press Shift to dodge and avoid enemy attacks",
                simplified_text="Press SHIFT to dodge away!",
                required_actions=[
                    TutorialAction(
                        action_id="dodge",
                        description="Perform a dodge",
                        input_type="any",
                        required_input="SHIFT",
                        alternative_inputs=["B_BUTTON", "RIGHT_CLICK"],
                        success_feedback="Great dodge!",
                    ),
                ],
                auto_advance=True,
            ),
            TutorialStep(
                step_id="combat_complete",
                step_type=TutorialStepType.CELEBRATION,
                title="Combat Ready!",
                description="You've learned the basics of combat. You're ready to protect the Earth!",
                accessibility_description="Combat tutorial completion",
                screen_reader_text="Congratulations! You have completed the basic combat tutorial.",
                simplified_text="You're a fighter now! Great job!",
                auto_advance=True,
            ),
        ],
    )


def create_all_tutorials() -> List[TutorialSequence]:
    """Create all tutorial sequences."""
    return [
        create_movement_tutorial(),
        create_combat_basic_tutorial(),
    ]
