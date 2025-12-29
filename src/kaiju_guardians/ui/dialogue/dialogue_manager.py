"""
Dialogue Manager

Central orchestrator for dialogue system components.

Features:
- Dialogue sequence management
- Event-driven flow control
- Branching dialogue support
- Voice acting integration
- State persistence
- Analytics tracking

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 22, 2025
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.dialogue.dialogue_box import (
    DialogueBox,
    DialogueBoxConfig,
    DialogueEntry,
    DialogueState,
    TextSpeed,
    CharacterEmotion,
    PortraitPosition,
)
from kaiju_guardians.ui.dialogue.dialogue_choice import (
    DialogueChoice,
    ChoicePanelConfig,
    Choice,
    ChoiceType,
    ChoicePanelState,
)
from kaiju_guardians.ui.dialogue.subtitle_overlay import (
    SubtitleOverlay,
    SubtitleConfig,
    SubtitleEntry,
    SubtitleTrack,
)
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


# -----------------------------------------------------------------------------
# Enums and Constants
# -----------------------------------------------------------------------------


class DialogueManagerState(Enum):
    """Overall dialogue system state."""
    IDLE = auto()
    LOADING = auto()
    PLAYING = auto()
    WAITING_INPUT = auto()
    WAITING_CHOICE = auto()
    TRANSITIONING = auto()
    PAUSED = auto()


class DialogueNodeType(Enum):
    """Type of dialogue node."""
    TEXT = auto()           # Standard dialogue line
    CHOICE = auto()         # Player choice
    BRANCH = auto()         # Conditional branch
    EVENT = auto()          # Trigger game event
    WAIT = auto()           # Wait for time/condition
    JUMP = auto()           # Jump to another node
    END = auto()            # End dialogue


# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------


@dataclass
class DialogueNode:
    """A node in a dialogue tree."""
    id: str
    node_type: DialogueNodeType
    
    # For TEXT nodes
    entry: Optional[DialogueEntry] = None
    
    # For CHOICE nodes
    choices: List[Choice] = field(default_factory=list)
    choice_results: Dict[str, str] = field(default_factory=dict)  # choice_id -> next_node_id
    timed: bool = False
    time_limit: float = 10.0
    
    # For BRANCH nodes
    condition: str = ""  # Expression to evaluate
    true_node: str = ""
    false_node: str = ""
    
    # For EVENT nodes
    event_name: str = ""
    event_data: Dict[str, Any] = field(default_factory=dict)
    
    # For WAIT nodes
    wait_duration: float = 0.0
    wait_condition: str = ""
    
    # For JUMP nodes
    target_node: str = ""
    
    # Navigation
    next_node: str = ""  # Default next node
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DialogueSequence:
    """A complete dialogue sequence."""
    id: str
    name: str
    nodes: Dict[str, DialogueNode] = field(default_factory=dict)
    start_node: str = ""
    
    # Metadata
    characters: List[str] = field(default_factory=list)
    required_flags: List[str] = field(default_factory=list)
    sets_flags: List[str] = field(default_factory=list)
    
    # Audio
    background_music: Optional[str] = None
    ambient_sound: Optional[str] = None


@dataclass
class DialogueManagerConfig:
    """Configuration for dialogue manager."""
    # Component configs
    dialogue_box_config: DialogueBoxConfig = field(
        default_factory=DialogueBoxConfig
    )
    choice_panel_config: ChoicePanelConfig = field(
        default_factory=ChoicePanelConfig
    )
    subtitle_config: SubtitleConfig = field(
        default_factory=SubtitleConfig
    )
    
    # Behavior
    auto_advance: bool = False
    auto_advance_delay: float = 3.0
    skip_animations: bool = False
    
    # Audio
    enable_voice: bool = True
    voice_volume: float = 1.0
    
    # Persistence
    save_history: bool = True
    max_history: int = 100


@dataclass
class DialogueHistoryEntry:
    """Record of a dialogue interaction."""
    sequence_id: str
    node_id: str
    timestamp: float
    speaker: str
    text: str
    choice_made: Optional[str] = None
    duration: float = 0.0


@dataclass
class DialogueManagerEvent:
    """Event from dialogue manager."""
    name: str
    timestamp: float
    sequence_id: str
    node_id: str
    details: Dict[str, Any] = field(default_factory=dict)


DialogueEventCallback = Callable[[DialogueManagerEvent], None]
ConditionEvaluator = Callable[[str], bool]
EventHandler = Callable[[str, Dict[str, Any]], None]


# -----------------------------------------------------------------------------
# Main Dialogue Manager
# -----------------------------------------------------------------------------


class DialogueManager:
    """
    Central orchestrator for the dialogue system.
    
    Manages:
    - Dialogue box display
    - Choice selection
    - Subtitle overlay
    - Dialogue sequence flow
    - Branching and conditions
    - Event triggering
    - History and analytics
    
    Features:
    - JSON/YAML dialogue loading
    - State persistence
    - Voice acting integration
    - Localization support
    - Event-driven architecture
    """
    
    def __init__(
        self,
        screen_size: Tuple[int, int],
        config: Optional[DialogueManagerConfig] = None,
        theme: Optional[IUITheme] = None,
        on_event: Optional[DialogueEventCallback] = None,
        condition_evaluator: Optional[ConditionEvaluator] = None,
        event_handler: Optional[EventHandler] = None,
    ):
        """
        Initialize dialogue manager.
        
        Args:
            screen_size: Screen dimensions
            config: Manager configuration
            theme: UI theme
            on_event: Callback for dialogue events
            condition_evaluator: Function to evaluate conditions
            event_handler: Function to handle game events
        """
        self._config = config or DialogueManagerConfig()
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._on_event = on_event
        self._condition_evaluator = condition_evaluator or (lambda x: True)
        self._event_handler = event_handler or (lambda n, d: None)
        
        # Create components
        self._dialogue_box = DialogueBox(
            screen_size=screen_size,
            config=self._config.dialogue_box_config,
            theme=theme,
            event_callback=self._on_dialogue_box_event,
        )
        
        self._choice_panel = DialogueChoice(
            screen_size=screen_size,
            config=self._config.choice_panel_config,
            theme=theme,
            on_choice_selected=self._on_choice_made,
        )
        
        self._subtitle_overlay = SubtitleOverlay(
            screen_size=screen_size,
            config=self._config.subtitle_config,
            theme=theme,
        )
        
        # State
        self._state = DialogueManagerState.IDLE
        self._current_sequence: Optional[DialogueSequence] = None
        self._current_node: Optional[DialogueNode] = None
        self._wait_timer = 0.0
        self._node_start_time = 0.0
        
        # Sequences
        self._sequences: Dict[str, DialogueSequence] = {}
        
        # History
        self._history: List[DialogueHistoryEntry] = []
        self._events: List[DialogueManagerEvent] = []
        
        # Flags/variables for conditions
        self._flags: Dict[str, Any] = {}
        
        # Choice tracking
        self._pending_choice: Optional[Choice] = None
        
    # -------------------------------------------------------------------------
    # Public API - Sequence Management
    # -------------------------------------------------------------------------
    
    def load_sequence(self, sequence: DialogueSequence) -> None:
        """
        Load a dialogue sequence.
        
        Args:
            sequence: Sequence to load
        """
        self._sequences[sequence.id] = sequence
        self._record_event("sequence_loaded", sequence.id, "")
        
    def load_sequence_from_json(self, json_path: str) -> Optional[DialogueSequence]:
        """
        Load a dialogue sequence from JSON file.
        
        Args:
            json_path: Path to JSON file
            
        Returns:
            Loaded sequence, or None if failed
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            sequence = self._parse_sequence_data(data)
            self.load_sequence(sequence)
            return sequence
            
        except Exception as e:
            self._record_event(
                "sequence_load_failed",
                "",
                "",
                error=str(e),
                path=json_path,
            )
            return None
            
    def unload_sequence(self, sequence_id: str) -> None:
        """Unload a dialogue sequence."""
        if sequence_id in self._sequences:
            del self._sequences[sequence_id]
            
    def get_sequence(self, sequence_id: str) -> Optional[DialogueSequence]:
        """Get a loaded sequence."""
        return self._sequences.get(sequence_id)
        
    # -------------------------------------------------------------------------
    # Public API - Playback Control
    # -------------------------------------------------------------------------
    
    def start_sequence(
        self,
        sequence_id: str,
        start_node: Optional[str] = None,
    ) -> bool:
        """
        Start playing a dialogue sequence.
        
        Args:
            sequence_id: ID of sequence to play
            start_node: Optional specific node to start at
            
        Returns:
            True if sequence started successfully
        """
        sequence = self._sequences.get(sequence_id)
        if not sequence:
            return False
            
        self._current_sequence = sequence
        self._state = DialogueManagerState.PLAYING
        
        # Find start node
        start = start_node or sequence.start_node
        if start not in sequence.nodes:
            # Try first node
            if sequence.nodes:
                start = list(sequence.nodes.keys())[0]
            else:
                return False
                
        self._record_event(
            "sequence_started",
            sequence_id,
            start,
        )
        
        self._play_node(start)
        return True
        
    def stop(self) -> None:
        """Stop current dialogue."""
        if self._current_sequence:
            self._record_event(
                "sequence_stopped",
                self._current_sequence.id,
                self._current_node.id if self._current_node else "",
            )
            
        self._current_sequence = None
        self._current_node = None
        self._state = DialogueManagerState.IDLE
        
        self._dialogue_box.hide_immediate()
        self._choice_panel.hide_immediate()
        
    def pause(self) -> None:
        """Pause dialogue playback."""
        if self._state in (
            DialogueManagerState.PLAYING,
            DialogueManagerState.WAITING_INPUT,
            DialogueManagerState.WAITING_CHOICE,
        ):
            self._state = DialogueManagerState.PAUSED
            
    def resume(self) -> None:
        """Resume dialogue playback."""
        if self._state == DialogueManagerState.PAUSED:
            # Return to appropriate state based on current node
            if self._current_node:
                if self._current_node.node_type == DialogueNodeType.CHOICE:
                    self._state = DialogueManagerState.WAITING_CHOICE
                elif self._current_node.node_type == DialogueNodeType.TEXT:
                    self._state = DialogueManagerState.WAITING_INPUT
                else:
                    self._state = DialogueManagerState.PLAYING
                    
    def advance(self) -> bool:
        """
        Advance dialogue (complete text or move to next).
        
        Returns:
            True if dialogue was advanced
        """
        if self._state == DialogueManagerState.WAITING_INPUT:
            if self._dialogue_box.advance():
                if self._dialogue_box.state == DialogueState.WAITING:
                    # Text complete, waiting confirmed - go to next
                    self._proceed_to_next_node()
                    return True
                return True
                
        return False
        
    def skip(self) -> None:
        """Skip current dialogue entry."""
        self._dialogue_box.skip()
        
    @property
    def state(self) -> DialogueManagerState:
        """Get current manager state."""
        return self._state
        
    @property
    def is_active(self) -> bool:
        """Check if dialogue is active."""
        return self._state not in (
            DialogueManagerState.IDLE,
            DialogueManagerState.PAUSED,
        )
        
    @property
    def current_sequence_id(self) -> Optional[str]:
        """Get current sequence ID."""
        return self._current_sequence.id if self._current_sequence else None
        
    @property
    def current_node_id(self) -> Optional[str]:
        """Get current node ID."""
        return self._current_node.id if self._current_node else None
        
    # -------------------------------------------------------------------------
    # Public API - Settings
    # -------------------------------------------------------------------------
    
    def set_text_speed(self, speed: TextSpeed) -> None:
        """Set text display speed."""
        self._dialogue_box.set_text_speed(speed)
        
    def set_auto_advance(self, enabled: bool, delay: float = 3.0) -> None:
        """Set auto-advance behavior."""
        self._config.auto_advance = enabled
        self._config.auto_advance_delay = delay
        self._dialogue_box.set_auto_advance(enabled, delay)
        
    def set_voice_enabled(self, enabled: bool) -> None:
        """Enable/disable voice acting."""
        self._config.enable_voice = enabled
        
    def set_subtitle_scale(self, scale: float) -> None:
        """Set subtitle font scale."""
        self._subtitle_overlay.set_scale_factor(scale)
        
    def set_flag(self, flag_name: str, value: Any) -> None:
        """Set a dialogue flag/variable."""
        self._flags[flag_name] = value
        
    def get_flag(self, flag_name: str, default: Any = None) -> Any:
        """Get a dialogue flag/variable."""
        return self._flags.get(flag_name, default)
        
    # -------------------------------------------------------------------------
    # Internal - Node Playback
    # -------------------------------------------------------------------------
    
    def _play_node(self, node_id: str) -> None:
        """Play a specific node."""
        if not self._current_sequence:
            return
            
        node = self._current_sequence.nodes.get(node_id)
        if not node:
            self._end_sequence()
            return
            
        self._current_node = node
        self._node_start_time = time.time()
        
        self._record_event(
            "node_started",
            self._current_sequence.id,
            node_id,
            node_type=node.node_type.name,
        )
        
        # Handle based on type
        if node.node_type == DialogueNodeType.TEXT:
            self._play_text_node(node)
            
        elif node.node_type == DialogueNodeType.CHOICE:
            self._play_choice_node(node)
            
        elif node.node_type == DialogueNodeType.BRANCH:
            self._play_branch_node(node)
            
        elif node.node_type == DialogueNodeType.EVENT:
            self._play_event_node(node)
            
        elif node.node_type == DialogueNodeType.WAIT:
            self._play_wait_node(node)
            
        elif node.node_type == DialogueNodeType.JUMP:
            self._play_jump_node(node)
            
        elif node.node_type == DialogueNodeType.END:
            self._end_sequence()
            
    def _play_text_node(self, node: DialogueNode) -> None:
        """Play a text dialogue node."""
        if node.entry:
            self._dialogue_box.show_dialogue(node.entry)
            self._state = DialogueManagerState.WAITING_INPUT
            
            # Add to history
            if self._config.save_history:
                self._add_history_entry(node)
                
    def _play_choice_node(self, node: DialogueNode) -> None:
        """Play a choice node."""
        self._choice_panel.show_choices(
            choices=node.choices,
            timed=node.timed,
            time_limit=node.time_limit if node.timed else None,
        )
        self._state = DialogueManagerState.WAITING_CHOICE
        
    def _play_branch_node(self, node: DialogueNode) -> None:
        """Evaluate and follow a branch."""
        result = self._condition_evaluator(node.condition)
        next_node = node.true_node if result else node.false_node
        
        self._record_event(
            "branch_evaluated",
            self._current_sequence.id if self._current_sequence else "",
            node.id,
            condition=node.condition,
            result=result,
        )
        
        self._play_node(next_node)
        
    def _play_event_node(self, node: DialogueNode) -> None:
        """Trigger a game event."""
        self._event_handler(node.event_name, node.event_data)
        
        self._record_event(
            "game_event_triggered",
            self._current_sequence.id if self._current_sequence else "",
            node.id,
            event_name=node.event_name,
        )
        
        # Proceed to next
        self._play_node(node.next_node)
        
    def _play_wait_node(self, node: DialogueNode) -> None:
        """Start waiting."""
        self._wait_timer = node.wait_duration
        self._state = DialogueManagerState.PLAYING
        
    def _play_jump_node(self, node: DialogueNode) -> None:
        """Jump to another node."""
        self._play_node(node.target_node)
        
    def _proceed_to_next_node(self) -> None:
        """Move to the next node in sequence."""
        if not self._current_node or not self._current_sequence:
            self._end_sequence()
            return
            
        next_id = self._current_node.next_node
        
        if next_id:
            self._play_node(next_id)
        else:
            self._end_sequence()
            
    def _end_sequence(self) -> None:
        """End the current dialogue sequence."""
        if self._current_sequence:
            # Set flags
            for flag in self._current_sequence.sets_flags:
                self.set_flag(flag, True)
                
            self._record_event(
                "sequence_completed",
                self._current_sequence.id,
                self._current_node.id if self._current_node else "",
            )
            
        self._current_sequence = None
        self._current_node = None
        self._state = DialogueManagerState.IDLE
        
        self._dialogue_box.hide()
        self._choice_panel.hide()
        
    # -------------------------------------------------------------------------
    # Internal - Event Handlers
    # -------------------------------------------------------------------------
    
    def _on_dialogue_box_event(self, event: Any) -> None:
        """Handle events from dialogue box."""
        if hasattr(event, 'name'):
            if event.name == "dialogue_auto_advanced":
                self._proceed_to_next_node()
                
    def _on_choice_made(self, choice: Choice, index: int) -> None:
        """Handle choice selection."""
        self._pending_choice = choice
        
        # Record in history
        if self._config.save_history and self._current_node:
            entry = self._history[-1] if self._history else None
            if entry:
                entry.choice_made = choice.id
                
        self._record_event(
            "choice_made",
            self._current_sequence.id if self._current_sequence else "",
            self._current_node.id if self._current_node else "",
            choice_id=choice.id,
            choice_text=choice.text,
        )
        
        # Find next node from choice
        if self._current_node and self._current_node.node_type == DialogueNodeType.CHOICE:
            next_node = self._current_node.choice_results.get(choice.id)
            if next_node:
                self._dialogue_box.hide_immediate()
                self._play_node(next_node)
            else:
                self._proceed_to_next_node()
                
    # -------------------------------------------------------------------------
    # Update and Render
    # -------------------------------------------------------------------------
    
    def update(self, delta_time: float) -> None:
        """Update dialogue system."""
        # Update components
        self._dialogue_box.update(delta_time)
        self._choice_panel.update(delta_time)
        self._subtitle_overlay.update(delta_time)
        
        # Handle wait timer
        if self._state == DialogueManagerState.PLAYING and self._wait_timer > 0:
            self._wait_timer -= delta_time
            if self._wait_timer <= 0:
                self._proceed_to_next_node()
                
        # Check for dialogue box completion
        if self._state == DialogueManagerState.WAITING_INPUT:
            if self._dialogue_box.state == DialogueState.HIDDEN:
                self._proceed_to_next_node()
                
        # Check for choice panel completion
        if self._state == DialogueManagerState.WAITING_CHOICE:
            if self._choice_panel.state == ChoicePanelState.HIDDEN:
                self._state = DialogueManagerState.PLAYING
                
    def render(self, surface: pygame.Surface) -> None:
        """Render dialogue components."""
        # Render in order: subtitles, dialogue box, choices
        self._subtitle_overlay.render(surface)
        self._dialogue_box.render(surface)
        self._choice_panel.render(surface)
        
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events.
        
        Returns:
            True if event was consumed
        """
        if self._state == DialogueManagerState.IDLE:
            return False
            
        if self._state == DialogueManagerState.PAUSED:
            return False
            
        # Choice panel gets priority
        if self._choice_panel.handle_event(event):
            return True
            
        # Then dialogue box
        if self._dialogue_box.handle_event(event):
            # Check if we should advance
            if self._dialogue_box.state == DialogueState.WAITING:
                if event.type == pygame.KEYDOWN and \
                   event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._proceed_to_next_node()
            return True
            
        return False
        
    # -------------------------------------------------------------------------
    # History and Analytics
    # -------------------------------------------------------------------------
    
    def _add_history_entry(self, node: DialogueNode) -> None:
        """Add entry to dialogue history."""
        if not node.entry:
            return
            
        entry = DialogueHistoryEntry(
            sequence_id=self._current_sequence.id if self._current_sequence else "",
            node_id=node.id,
            timestamp=time.time(),
            speaker=node.entry.speaker_name,
            text=node.entry.text,
        )
        
        self._history.append(entry)
        
        # Trim history
        if len(self._history) > self._config.max_history:
            self._history = self._history[-self._config.max_history:]
            
    def get_history(self) -> List[DialogueHistoryEntry]:
        """Get dialogue history."""
        return self._history.copy()
        
    def clear_history(self) -> None:
        """Clear dialogue history."""
        self._history.clear()
        
    def _record_event(
        self,
        event_name: str,
        sequence_id: str,
        node_id: str,
        **details: Any,
    ) -> None:
        """Record a dialogue event."""
        event = DialogueManagerEvent(
            name=event_name,
            timestamp=time.time(),
            sequence_id=sequence_id,
            node_id=node_id,
            details=details,
        )
        self._events.append(event)
        
        if self._on_event:
            try:
                self._on_event(event)
            except Exception:
                pass
                
    def get_events(self) -> List[DialogueManagerEvent]:
        """Get dialogue events."""
        return self._events.copy()
        
    # -------------------------------------------------------------------------
    # Serialization
    # -------------------------------------------------------------------------
    
    def _parse_sequence_data(self, data: Dict[str, Any]) -> DialogueSequence:
        """Parse sequence from dictionary data."""
        sequence = DialogueSequence(
            id=data.get("id", ""),
            name=data.get("name", ""),
            start_node=data.get("start_node", ""),
            characters=data.get("characters", []),
            required_flags=data.get("required_flags", []),
            sets_flags=data.get("sets_flags", []),
            background_music=data.get("background_music"),
            ambient_sound=data.get("ambient_sound"),
        )
        
        # Parse nodes
        nodes_data = data.get("nodes", {})
        for node_id, node_data in nodes_data.items():
            node = self._parse_node_data(node_id, node_data)
            sequence.nodes[node_id] = node
            
        return sequence
        
    def _parse_node_data(
        self,
        node_id: str,
        data: Dict[str, Any],
    ) -> DialogueNode:
        """Parse a node from dictionary data."""
        node_type = DialogueNodeType[data.get("type", "TEXT").upper()]
        
        node = DialogueNode(
            id=node_id,
            node_type=node_type,
            next_node=data.get("next", ""),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {}),
        )
        
        # Type-specific parsing
        if node_type == DialogueNodeType.TEXT:
            entry_data = data.get("entry", {})
            node.entry = DialogueEntry(
                text=entry_data.get("text", ""),
                speaker_name=entry_data.get("speaker", ""),
                speaker_id=entry_data.get("speaker_id", ""),
                emotion=CharacterEmotion[
                    entry_data.get("emotion", "NEUTRAL").upper()
                ],
                portrait_position=PortraitPosition[
                    entry_data.get("portrait_position", "LEFT").upper()
                ],
                voice_clip=entry_data.get("voice_clip"),
            )
            
        elif node_type == DialogueNodeType.CHOICE:
            node.timed = data.get("timed", False)
            node.time_limit = data.get("time_limit", 10.0)
            node.choice_results = data.get("results", {})
            
            for choice_data in data.get("choices", []):
                choice = Choice(
                    id=choice_data.get("id", ""),
                    text=choice_data.get("text", ""),
                    choice_type=ChoiceType[
                        choice_data.get("type", "NEUTRAL").upper()
                    ],
                    enabled=choice_data.get("enabled", True),
                    locked=choice_data.get("locked", False),
                    lock_reason=choice_data.get("lock_reason", ""),
                    consequence_hint=choice_data.get("hint", ""),
                )
                node.choices.append(choice)
                
        elif node_type == DialogueNodeType.BRANCH:
            node.condition = data.get("condition", "")
            node.true_node = data.get("true", "")
            node.false_node = data.get("false", "")
            
        elif node_type == DialogueNodeType.EVENT:
            node.event_name = data.get("event", "")
            node.event_data = data.get("event_data", {})
            
        elif node_type == DialogueNodeType.WAIT:
            node.wait_duration = data.get("duration", 0.0)
            node.wait_condition = data.get("condition", "")
            
        elif node_type == DialogueNodeType.JUMP:
            node.target_node = data.get("target", "")
            
        return node
        
    def save_state(self) -> Dict[str, Any]:
        """
        Save current dialogue state.
        
        Returns:
            State dictionary for serialization
        """
        return {
            "sequence_id": self._current_sequence.id if self._current_sequence else None,
            "node_id": self._current_node.id if self._current_node else None,
            "flags": self._flags.copy(),
            "history": [
                {
                    "sequence_id": h.sequence_id,
                    "node_id": h.node_id,
                    "speaker": h.speaker,
                    "text": h.text,
                    "choice_made": h.choice_made,
                }
                for h in self._history
            ],
        }
        
    def load_state(self, state: Dict[str, Any]) -> None:
        """
        Load dialogue state.
        
        Args:
            state: State dictionary from save_state
        """
        self._flags = state.get("flags", {})
        
        # Restore history
        self._history = []
        for h in state.get("history", []):
            entry = DialogueHistoryEntry(
                sequence_id=h.get("sequence_id", ""),
                node_id=h.get("node_id", ""),
                timestamp=0.0,
                speaker=h.get("speaker", ""),
                text=h.get("text", ""),
                choice_made=h.get("choice_made"),
            )
            self._history.append(entry)
