#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Event System
Core event system for inter-system communication.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from .interfaces.i_event import IEvent, EventPriority
from .interfaces.i_event_dispatcher import (
    IEventDispatcher,
    EventDispatcherConfig,
)
from .interfaces.i_event_handler import IEventHandler, EventHandlerBase
from .implementations.event_dispatcher import (
    EventDispatcher,
    SyncFunctionEventHandler,
    AsyncFunctionEventHandler,
)
from .implementations.event_bus import EventBus
from .implementations.event_queue import EventQueue, PriorityEventQueue
from .game_events import (
    GameEvent,
    CharacterEvent,
    PuzzleEvent,
    CombatEvent,
    UIEvent,
    AudioEvent,
    EventTypes,
    create_character_spawned_event,
    create_puzzle_completed_event,
    create_combat_attack_event,
    create_ui_button_clicked_event,
    create_audio_play_event,
)

__all__ = [
    # Interfaces
    "IEvent",
    "IEventDispatcher",
    "IEventHandler",
    "EventPriority",
    "EventDispatcherConfig",
    "EventHandlerBase",
    # Implementations
    "EventDispatcher",
    "SyncFunctionEventHandler",
    "AsyncFunctionEventHandler",
    "EventBus",
    "EventQueue",
    "PriorityEventQueue",
    # Game Events
    "GameEvent",
    "CharacterEvent",
    "PuzzleEvent",
    "CombatEvent",
    "UIEvent",
    "AudioEvent",
    "EventTypes",
    "create_character_spawned_event",
    "create_puzzle_completed_event",
    "create_combat_attack_event",
    "create_ui_button_clicked_event",
    "create_audio_play_event",
]
