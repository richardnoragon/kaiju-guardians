#!/usr/bin/env python3
"""
Audio Event Handler
Handles audio-related events and integrates with game systems.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .audio_manager import AudioManager

logger = logging.getLogger(__name__)


class AudioEventHandler:
    """
    Audio event handler.

    Subscribes to game events and triggers appropriate audio responses.
    """

    def __init__(self, audio_manager: "AudioManager"):
        """
        Initialize audio event handler.

        Args:
            audio_manager: AudioManager instance
        """
        self._audio_manager = audio_manager
        self._event_subscriptions = {}
        logger.info("AudioEventHandler initialized")

    def subscribe_to_events(self, event_dispatcher) -> None:
        """
        Subscribe to relevant game events.

        Args:
            event_dispatcher: Event dispatcher instance
        """
        # Character events
        event_dispatcher.subscribe("character.spawned", self._on_character_spawned)
        event_dispatcher.subscribe("character.ability_used", self._on_ability_used)
        event_dispatcher.subscribe("character.damaged", self._on_character_damaged)

        # Combat events
        event_dispatcher.subscribe("combat.attack", self._on_combat_attack)
        event_dispatcher.subscribe("combat.started", self._on_combat_started)
        event_dispatcher.subscribe("combat.ended", self._on_combat_ended)

        # Puzzle events
        event_dispatcher.subscribe("puzzle.started", self._on_puzzle_started)
        event_dispatcher.subscribe("puzzle.completed", self._on_puzzle_completed)
        event_dispatcher.subscribe(
            "puzzle.element_interacted", self._on_puzzle_interaction
        )

        # UI events
        event_dispatcher.subscribe("ui.button_clicked", self._on_button_clicked)
        event_dispatcher.subscribe("ui.menu_opened", self._on_menu_opened)
        event_dispatcher.subscribe("ui.menu_closed", self._on_menu_closed)

        # Zone events
        event_dispatcher.subscribe("zone.entered", self._on_zone_entered)
        event_dispatcher.subscribe("zone.exited", self._on_zone_exited)

        logger.info("Subscribed to game events")

    def _on_character_spawned(self, event) -> None:
        """Handle character spawned event."""
        character_type = event.get("character_type", "unknown")
        sound_id = f"character_{character_type}_spawn"
        self._audio_manager.play_sound(sound_id, volume=0.8)

    def _on_ability_used(self, event) -> None:
        """Handle ability used event."""
        ability_id = event.get("ability_id", "unknown")
        sound_id = f"ability_{ability_id}"
        position = event.get("position")
        self._audio_manager.play_sound(sound_id, volume=0.9, position=position)

    def _on_character_damaged(self, event) -> None:
        """Handle character damaged event."""
        sound_id = "character_damage"
        self._audio_manager.play_sound(sound_id, volume=0.7)

    def _on_combat_attack(self, event) -> None:
        """Handle combat attack event."""
        ability_id = event.get("ability_id", "attack")
        sound_id = f"combat_{ability_id}"
        self._audio_manager.play_sound(sound_id, volume=0.8)

    def _on_combat_started(self, event) -> None:
        """Handle combat started event."""
        self._audio_manager.play_music("combat_theme", loops=-1, fade_ms=1000)

    def _on_combat_ended(self, event) -> None:
        """Handle combat ended event."""
        # Fade out combat music
        self._audio_manager.stop_music(fade_ms=2000)

    def _on_puzzle_started(self, event) -> None:
        """Handle puzzle started event."""
        self._audio_manager.play_sound("puzzle_activate", volume=0.6)

    def _on_puzzle_completed(self, event) -> None:
        """Handle puzzle completed event."""
        self._audio_manager.play_sound("puzzle_complete", volume=0.9)

    def _on_puzzle_interaction(self, event) -> None:
        """Handle puzzle element interaction."""
        element_type = event.get("element_type", "generic")
        sound_id = f"puzzle_{element_type}_interact"
        self._audio_manager.play_sound(sound_id, volume=0.5)

    def _on_button_clicked(self, event) -> None:
        """Handle button click event."""
        self._audio_manager.play_sound("ui_button_click", volume=0.7)

    def _on_menu_opened(self, event) -> None:
        """Handle menu opened event."""
        self._audio_manager.play_sound("ui_menu_open", volume=0.6)

    def _on_menu_closed(self, event) -> None:
        """Handle menu closed event."""
        self._audio_manager.play_sound("ui_menu_close", volume=0.6)

    def _on_zone_entered(self, event) -> None:
        """Handle zone entered event."""
        zone_id = event.get("zone_id", "temple")
        music_id = f"zone_{zone_id}_ambient"
        self._audio_manager.play_music(music_id, loops=-1, fade_ms=2000)

    def _on_zone_exited(self, event) -> None:
        """Handle zone exited event."""
        # Fade out zone music
        self._audio_manager.stop_music(fade_ms=1000)

    def __repr__(self) -> str:
        """String representation."""
        return "AudioEventHandler()"
