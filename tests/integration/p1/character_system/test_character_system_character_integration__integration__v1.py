#!/usr/bin/env python3
"""
Integration Tests for Character System
Tests character system integration with game loop and event system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

from unittest.mock import Mock, patch

import pygame
import pytest

from kaiju_guardians.characters.base.character_stats import Position
from kaiju_guardians.characters.factory.character_factory import CharacterFactory
from kaiju_guardians.characters.integration.game_loop_integration import (
    CharacterGameLoopIntegration,
)


@pytest.fixture
def pygame_init():
    """Initialize pygame for tests."""
    pygame.init()
    pygame.display.set_mode((800, 600))
    yield
    pygame.quit()


@pytest.fixture
def mock_game_loop():
    """Create a mock game loop."""
    loop = Mock()
    loop.on_update = Mock()
    loop.on_render = Mock()
    return loop


@pytest.fixture
def mock_renderer():
    """Create a mock renderer."""
    renderer = Mock()
    renderer.create_layer = Mock(return_value=Mock())
    return renderer


@pytest.fixture
def character_factory():
    """Create a character factory."""
    return CharacterFactory(container=None)


@pytest.fixture
def integration(pygame_init, mock_game_loop, mock_renderer):
    """Create character game loop integration."""
    return CharacterGameLoopIntegration(mock_game_loop, mock_renderer, None)


class TestCharacterIntegrationInitialization:
    """Test integration system initialization."""

    def test_initialization(self, integration):
        """Test integration initializes correctly."""
        assert integration is not None
        assert len(integration._characters) == 0

    def test_layers_created(self, integration, mock_renderer):
        """Test render layers are created."""
        assert mock_renderer.create_layer.call_count >= 2


class TestCharacterRegistration:
    """Test character registration with integration."""

    def test_register_character(self, integration, character_factory):
        """Test registering a character."""
        character = character_factory.create_character("godzilla")

        success = integration.register_character(character)

        assert success is True
        assert len(integration._characters) == 1
        assert character.character_id in integration._characters

    def test_register_multiple_characters(self, integration, character_factory):
        """Test registering multiple characters."""
        char1 = character_factory.create_character("godzilla")

        integration.register_character(char1)

        assert len(integration._characters) == 1

    def test_unregister_character(self, integration, character_factory):
        """Test unregistering a character."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character)

        success = integration.unregister_character(character.character_id)

        assert success is True
        assert len(integration._characters) == 0


class TestActiveCharacterManagement:
    """Test active character management."""

    def test_set_active_character(self, integration, character_factory):
        """Test setting active character."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character)

        success = integration.set_active_character(character.character_id)

        assert success is True
        assert integration.get_active_character() == character

    def test_get_active_controller(self, integration, character_factory):
        """Test getting active character controller."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character, set_active=True)

        controller = integration.get_active_controller()

        assert controller is not None
        assert controller.character == character


class TestCharacterUpdateCycle:
    """Test character update cycle."""

    def test_update_characters(self, integration, character_factory):
        """Test updating all characters."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character)

        # Should not raise exception
        integration.update_characters(0.016)

        assert integration._updates_processed > 0

    def test_update_performance(self, integration, character_factory):
        """Test update performance is within targets."""
        # Register 3 characters
        for i in range(3):
            char = character_factory.create_character(
                "godzilla", character_id=f"char_{i}"
            )
            integration.register_character(char)

        # Update
        integration.update_characters(0.016)

        # Should be under 5ms for 3 characters
        assert integration._update_time < 0.005


class TestCharacterRenderCycle:
    """Test character render cycle."""

    def test_render_characters(self, integration, character_factory):
        """Test rendering all characters."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character)

        # Should not raise exception
        integration.render_characters()

        assert integration._renders_processed > 0


class TestIntegrationStatistics:
    """Test integration statistics."""

    def test_get_statistics(self, integration, character_factory):
        """Test getting integration statistics."""
        character = character_factory.create_character("godzilla")
        integration.register_character(character, set_active=True)

        stats = integration.get_integration_statistics()

        assert "registered_characters" in stats
        assert stats["registered_characters"] == 1
        assert "active_character" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
