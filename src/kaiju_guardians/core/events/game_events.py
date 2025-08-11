#!/usr/bin/env python3
"""
Game-Specific Event Types
Event definitions for the Kaiju Guardians game.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
from typing import Any, Dict, Optional

from .interfaces.i_event import IEvent, EventPriority, EventMetadata


class GameEvent(IEvent):
    """Base class for all game events."""

    def __init__(
        self,
        event_type: str,
        source: str,
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ):
        """
        Initialize game event.

        Args:
            event_type: Type of the event
            source: Source component that generated the event
            data: Event-specific data
            priority: Event priority
        """
        metadata = EventMetadata(source=source)
        event_data = data or {}
        super().__init__(event_type, priority, metadata, **event_data)

    @property
    def source(self) -> str:
        """Get the event source."""
        return self.metadata.source or "unknown"

    def validate(self) -> bool:
        """
        Validate the event data.

        Returns:
            True if event is valid
        """
        return (
            self.event_type is not None
            and len(self.event_type) > 0
            and self.source is not None
            and len(self.source) > 0
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert event to dictionary representation.

        Returns:
            Dictionary representation of the event
        """
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "source": self.source,
            "timestamp": self.timestamp,
            "priority": self.priority.name,
            "data": self.data.copy(),
            "is_processed": self.is_processed,
            "processing_errors": self.processing_errors.copy(),
            "metadata": {
                "correlation_id": self.metadata.correlation_id,
                "user_id": self.metadata.user_id,
                "session_id": self.metadata.session_id,
                "tags": self.metadata.tags.copy(),
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameEvent":
        """
        Create event from dictionary representation.

        Args:
            data: Dictionary containing event data

        Returns:
            GameEvent instance
        """
        priority = EventPriority.NORMAL
        if "priority" in data:
            priority_name = data["priority"]
            if isinstance(priority_name, str):
                priority = EventPriority[priority_name]
            else:
                priority = EventPriority(priority_name)

        event = cls(
            event_type=data["event_type"],
            source=data.get("source", "unknown"),
            data=data.get("data", {}),
            priority=priority,
        )

        # Restore metadata if present
        if "metadata" in data:
            metadata_dict = data["metadata"]
            event._metadata.correlation_id = metadata_dict.get("correlation_id")
            event._metadata.user_id = metadata_dict.get("user_id")
            event._metadata.session_id = metadata_dict.get("session_id")
            event._metadata.tags.update(metadata_dict.get("tags", {}))

        # Restore processing state
        if data.get("is_processed", False):
            event._processed = True

        for error in data.get("processing_errors", []):
            event._processing_errors.append(error)

        return event


class CharacterEvent(GameEvent):
    """Events related to character actions and state changes."""

    def __init__(
        self,
        event_type: str,
        character_id: str,
        source: str = "character_system",
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ):
        """
        Initialize character event.

        Args:
            event_type: Type of character event
            character_id: ID of the character
            source: Source component
            data: Additional event data
            priority: Event priority
        """
        event_data = data or {}
        event_data["character_id"] = character_id
        super().__init__(event_type, source, event_data, priority)

    @property
    def character_id(self) -> str:
        """Get the character ID."""
        return self.data["character_id"]


class PuzzleEvent(GameEvent):
    """Events related to puzzle interactions and state changes."""

    def __init__(
        self,
        event_type: str,
        puzzle_id: str,
        source: str = "puzzle_system",
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ):
        """
        Initialize puzzle event.

        Args:
            event_type: Type of puzzle event
            puzzle_id: ID of the puzzle
            source: Source component
            data: Additional event data
            priority: Event priority
        """
        event_data = data or {}
        event_data["puzzle_id"] = puzzle_id
        super().__init__(event_type, source, event_data, priority)

    @property
    def puzzle_id(self) -> str:
        """Get the puzzle ID."""
        return self.data["puzzle_id"]


class CombatEvent(GameEvent):
    """Events related to combat actions and outcomes."""

    def __init__(
        self,
        event_type: str,
        attacker_id: str,
        target_id: Optional[str] = None,
        source: str = "combat_system",
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.HIGH,  # Higher priority for combat events
    ):
        """
        Initialize combat event.

        Args:
            event_type: Type of combat event
            attacker_id: ID of the attacking entity
            target_id: ID of the target entity (if applicable)
            source: Source component
            data: Additional event data
            priority: Event priority
        """
        event_data = data or {}
        event_data["attacker_id"] = attacker_id
        if target_id:
            event_data["target_id"] = target_id
        super().__init__(event_type, source, event_data, priority)

    @property
    def attacker_id(self) -> str:
        """Get the attacker ID."""
        return self.data["attacker_id"]

    @property
    def target_id(self) -> Optional[str]:
        """Get the target ID."""
        return self.data.get("target_id")


class UIEvent(GameEvent):
    """Events related to user interface interactions."""

    def __init__(
        self,
        event_type: str,
        ui_element: str,
        source: str = "ui_system",
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.HIGH,  # High priority for UI responsiveness
    ):
        """
        Initialize UI event.

        Args:
            event_type: Type of UI event
            ui_element: UI element that triggered the event
            source: Source component
            data: Additional event data
            priority: Event priority
        """
        event_data = data or {}
        event_data["ui_element"] = ui_element
        super().__init__(event_type, source, event_data, priority)

    @property
    def ui_element(self) -> str:
        """Get the UI element."""
        return self.data["ui_element"]


class AudioEvent(GameEvent):
    """Events related to audio playback and effects."""

    def __init__(
        self,
        event_type: str,
        audio_id: str,
        source: str = "audio_system",
        data: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ):
        """
        Initialize audio event.

        Args:
            event_type: Type of audio event
            audio_id: ID of the audio asset
            source: Source component
            data: Additional event data
            priority: Event priority
        """
        event_data = data or {}
        event_data["audio_id"] = audio_id
        super().__init__(event_type, source, event_data, priority)

    @property
    def audio_id(self) -> str:
        """Get the audio ID."""
        return self.data["audio_id"]


# Event Type Constants
class EventTypes:
    """Constants for common event types."""

    # Character Events
    CHARACTER_SPAWNED = "character.spawned"
    CHARACTER_MOVED = "character.moved"
    CHARACTER_ABILITY_USED = "character.ability_used"
    CHARACTER_HEALTH_CHANGED = "character.health_changed"
    CHARACTER_DEFEATED = "character.defeated"

    # Puzzle Events
    PUZZLE_STARTED = "puzzle.started"
    PUZZLE_PIECE_MOVED = "puzzle.piece_moved"
    PUZZLE_COMPLETED = "puzzle.completed"
    PUZZLE_FAILED = "puzzle.failed"
    PUZZLE_HINT_REQUESTED = "puzzle.hint_requested"

    # Combat Events
    COMBAT_STARTED = "combat.started"
    COMBAT_ATTACK = "combat.attack"
    COMBAT_DAMAGE_DEALT = "combat.damage_dealt"
    COMBAT_ENDED = "combat.ended"
    COMBAT_ABILITY_ACTIVATED = "combat.ability_activated"

    # UI Events
    UI_BUTTON_CLICKED = "ui.button_clicked"
    UI_MENU_OPENED = "ui.menu_opened"
    UI_MENU_CLOSED = "ui.menu_closed"
    UI_DIALOG_SHOWN = "ui.dialog_shown"
    UI_DIALOG_DISMISSED = "ui.dialog_dismissed"

    # Audio Events
    AUDIO_PLAY = "audio.play"
    AUDIO_STOP = "audio.stop"
    AUDIO_VOLUME_CHANGED = "audio.volume_changed"
    AUDIO_EFFECT_TRIGGERED = "audio.effect_triggered"

    # System Events
    GAME_STARTED = "game.started"
    GAME_PAUSED = "game.paused"
    GAME_RESUMED = "game.resumed"
    GAME_ENDED = "game.ended"
    LEVEL_LOADED = "level.loaded"
    LEVEL_COMPLETED = "level.completed"


# Event Factory Functions
def create_character_spawned_event(
    character_id: str, position: Dict[str, float], character_type: str
) -> CharacterEvent:
    """Create a character spawned event."""
    return CharacterEvent(
        EventTypes.CHARACTER_SPAWNED,
        character_id,
        data={
            "position": position,
            "character_type": character_type,
            "timestamp": time.time(),
        },
    )


def create_puzzle_completed_event(
    puzzle_id: str, completion_time: float, score: int
) -> PuzzleEvent:
    """Create a puzzle completed event."""
    return PuzzleEvent(
        EventTypes.PUZZLE_COMPLETED,
        puzzle_id,
        data={
            "completion_time": completion_time,
            "score": score,
            "timestamp": time.time(),
        },
    )


def create_combat_attack_event(
    attacker_id: str, target_id: str, damage: int, ability_id: str
) -> CombatEvent:
    """Create a combat attack event."""
    return CombatEvent(
        EventTypes.COMBAT_ATTACK,
        attacker_id,
        target_id,
        data={
            "damage": damage,
            "ability_id": ability_id,
            "timestamp": time.time(),
        },
    )


def create_ui_button_clicked_event(
    button_id: str, screen: str, user_data: Optional[Dict[str, Any]] = None
) -> UIEvent:
    """Create a UI button clicked event."""
    return UIEvent(
        EventTypes.UI_BUTTON_CLICKED,
        button_id,
        data={
            "screen": screen,
            "user_data": user_data or {},
            "timestamp": time.time(),
        },
    )


def create_audio_play_event(
    audio_id: str, volume: float = 1.0, loop: bool = False
) -> AudioEvent:
    """Create an audio play event."""
    return AudioEvent(
        EventTypes.AUDIO_PLAY,
        audio_id,
        data={
            "volume": volume,
            "loop": loop,
            "timestamp": time.time(),
        },
    )
