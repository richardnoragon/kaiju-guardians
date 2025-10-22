#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Game Loop Integration
Integrates character system with game loop update/render cycle.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import logging
import time
from typing import Any, Dict, List, Optional

import pygame

from ...core.events.implementations.event_dispatcher import EventDispatcher
from ...core.gameloop.game_loop import GameLoop
from ...rendering.render_layer import RenderLayerType
from ...rendering.renderer import Renderer
from ..controller.character_controller import CharacterController
from ..interfaces.i_character import ICharacter
from ..rendering.character_renderer import CharacterRenderer
from ..ui.character_hud import CharacterHUD

logger = logging.getLogger(__name__)


class CharacterGameLoopIntegration:
    """
    Integration layer for character system with game loop.

    Manages character lifecycle, coordinates updates and rendering,
    handles input processing, and provides unified interface for
    character management in the game loop.

    Features:
    - Character registration and management
    - Update coordination (character logic, controller, renderer, HUD)
    - Render coordination (sprites, HUD elements)
    - Input event routing
    - Event system integration
    - Active character switching
    - Performance monitoring

    Performance Targets:
    - Total update time < 5ms for 3 characters
    - Total render time < 3ms for 3 characters
    - Character switching < 1ms
    - Memory overhead < 50MB
    """

    def __init__(
        self,
        game_loop: GameLoop,
        renderer: Renderer,
        event_dispatcher: Optional[EventDispatcher] = None,
    ):
        """
        Initialize character game loop integration.

        Args:
            game_loop: Game loop to integrate with
            renderer: Renderer for character visuals
            event_dispatcher: Event dispatcher for character events
        """
        self._game_loop = game_loop
        self._renderer = renderer
        self._event_dispatcher = event_dispatcher

        # Character management
        self._characters: Dict[str, ICharacter] = {}
        self._controllers: Dict[str, CharacterController] = {}
        self._renderers: Dict[str, CharacterRenderer] = {}
        self._huds: Dict[str, CharacterHUD] = {}

        # Active character tracking
        self._active_character_id: Optional[str] = None

        # Render layers
        self._character_layer = None
        self._hud_layer = None
        self._initialize_layers()

        # Performance tracking
        self._update_time = 0.0
        self._render_time = 0.0
        self._updates_processed = 0
        self._renders_processed = 0

        # Register with game loop
        self._register_callbacks()

        logger.info("CharacterGameLoopIntegration initialized")

    def register_character(
        self,
        character: ICharacter,
        set_active: bool = False,
    ) -> bool:
        """
        Register a character with the integration system.

        Args:
            character: Character to register
            set_active: Whether to set as active character

        Returns:
            True if character was registered successfully
        """
        try:
            char_id = character.character_id

            if char_id in self._characters:
                logger.warning(f"Character {character.name} already registered")
                return False

            # Store character
            self._characters[char_id] = character

            # Create controller
            controller = CharacterController(character, self._event_dispatcher)
            self._controllers[char_id] = controller

            # Create renderer
            char_renderer = CharacterRenderer(
                character, self._character_layer, None  # Camera set later
            )
            self._renderers[char_id] = char_renderer

            # Create HUD
            hud_position = (20, 20)  # Top-left corner
            hud = CharacterHUD(character, self._hud_layer, hud_position)
            self._huds[char_id] = hud

            # Set as active if requested or if first character
            if set_active or not self._active_character_id:
                self.set_active_character(char_id)

            logger.info(f"Registered character: {character.name} (ID: {char_id})")
            return True

        except Exception as e:
            logger.error(f"Failed to register character {character.name}: {e}")
            return False

    def unregister_character(self, character_id: str) -> bool:
        """
        Unregister a character from the integration system.

        Args:
            character_id: ID of character to unregister

        Returns:
            True if character was unregistered successfully
        """
        if character_id not in self._characters:
            return False

        # Clean up components
        self._controllers.pop(character_id, None)
        self._renderers.pop(character_id, None)
        self._huds.pop(character_id, None)
        character = self._characters.pop(character_id, None)

        # Clear active if this was active character
        if self._active_character_id == character_id:
            self._active_character_id = None
            # Set first available character as active
            if self._characters:
                self.set_active_character(next(iter(self._characters.keys())))

        if character:
            logger.info(f"Unregistered character: {character.name}")

        return True

    def set_active_character(self, character_id: str) -> bool:
        """
        Set the active character for player control.

        Args:
            character_id: ID of character to set as active

        Returns:
            True if character was set as active successfully
        """
        if character_id not in self._characters:
            logger.warning(f"Cannot set active character: ID {character_id} not found")
            return False

        # Disable previous active controller
        if self._active_character_id:
            prev_controller = self._controllers.get(self._active_character_id)
            if prev_controller:
                prev_controller.disable()

        # Set new active character
        self._active_character_id = character_id

        # Enable new active controller
        controller = self._controllers.get(character_id)
        if controller:
            controller.enable()

        character = self._characters[character_id]
        logger.info(f"Set active character: {character.name}")

        return True

    def get_active_character(self) -> Optional[ICharacter]:
        """Get the currently active character."""
        if self._active_character_id:
            return self._characters.get(self._active_character_id)
        return None

    def get_active_controller(self) -> Optional[CharacterController]:
        """Get the controller for the active character."""
        if self._active_character_id:
            return self._controllers.get(self._active_character_id)
        return None

    def get_character(self, character_id: str) -> Optional[ICharacter]:
        """Get a character by ID."""
        return self._characters.get(character_id)

    def get_all_characters(self) -> List[ICharacter]:
        """Get all registered characters."""
        return list(self._characters.values())

    def process_pygame_event(self, event: pygame.event.Event) -> bool:
        """
        Process pygame event and route to active character controller.

        Args:
            event: Pygame event to process

        Returns:
            True if event was handled
        """
        # Route to active character controller
        controller = self.get_active_controller()
        if controller and controller.is_enabled:
            return controller.process_pygame_event(event)

        return False

    def update_characters(self, delta_time: float) -> None:
        """
        Update all character components.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        start_time = time.perf_counter()

        try:
            for char_id in self._characters.keys():
                # Update character
                character = self._characters.get(char_id)
                if character and hasattr(character, "update"):
                    character.update(delta_time)

                # Update controller
                controller = self._controllers.get(char_id)
                if controller:
                    controller.update(delta_time)

                # Update renderer
                renderer = self._renderers.get(char_id)
                if renderer:
                    renderer.update(delta_time)

                # Update HUD
                hud = self._huds.get(char_id)
                if hud:
                    hud.update(delta_time)

            self._update_time = time.perf_counter() - start_time
            self._updates_processed += 1

        except Exception as e:
            logger.error(f"Error updating characters: {e}")

    def render_characters(self) -> None:
        """Render all character components."""
        start_time = time.perf_counter()

        try:
            # Render character sprites
            for char_id in self._characters.keys():
                renderer = self._renderers.get(char_id)
                if renderer:
                    renderer.render()

            # Render HUDs (only for active character)
            if self._active_character_id:
                hud = self._huds.get(self._active_character_id)
                if hud:
                    hud.render()

            self._render_time = time.perf_counter() - start_time
            self._renders_processed += 1

        except Exception as e:
            logger.error(f"Error rendering characters: {e}")

    def get_integration_statistics(self) -> Dict[str, Any]:
        """Get integration statistics for monitoring."""
        return {
            "registered_characters": len(self._characters),
            "active_character": (
                self._characters[self._active_character_id].name
                if self._active_character_id
                else None
            ),
            "update_time_ms": self._update_time * 1000,
            "render_time_ms": self._render_time * 1000,
            "updates_processed": self._updates_processed,
            "renders_processed": self._renders_processed,
            "character_ids": list(self._characters.keys()),
        }

    # Private implementation methods

    def _initialize_layers(self) -> None:
        """Initialize render layers for characters."""
        try:
            # Create character layer
            self._character_layer = self._renderer.create_layer(
                "characters", RenderLayerType.CHARACTERS
            )

            # Create HUD layer
            self._hud_layer = self._renderer.create_layer(
                "character_hud", RenderLayerType.UI
            )

            logger.debug("Character render layers initialized")

        except Exception as e:
            logger.error(f"Failed to initialize character layers: {e}")

    def _register_callbacks(self) -> None:
        """Register callbacks with game loop."""
        try:
            # Register update callback
            if hasattr(self._game_loop, "on_update"):
                self._game_loop.on_update(self.update_characters)

            # Register render callback
            if hasattr(self._game_loop, "on_render"):
                self._game_loop.on_render(lambda _: self.render_characters())

            logger.debug("Character callbacks registered with game loop")

        except Exception as e:
            logger.error(f"Failed to register callbacks: {e}")

    def cleanup(self) -> None:
        """Clean up resources."""
        logger.info("Cleaning up character integration")

        # Unregister all characters
        for char_id in list(self._characters.keys()):
            self.unregister_character(char_id)

    def __repr__(self) -> str:
        """String representation of integration."""
        return (
            f"CharacterGameLoopIntegration("
            f"characters={len(self._characters)}, "
            f"active={self._active_character_id})"
        )
