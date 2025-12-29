#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character HUD Implementation
Displays character information, health, abilities, and status.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

import pygame

from ...rendering.render_layer import RenderLayer
from ..interfaces.i_character import ICharacter

logger = logging.getLogger(__name__)


class CharacterHUD:
    """
    Character HUD implementation for displaying character information.

    Features:
    - Health and energy bars
    - Ability cooldown indicators
    - Character portrait
    - Status effect indicators
    - Level and experience display
    - Quick stats display

    Performance Targets:
    - Render time < 2ms per frame
    - Update time < 0.5ms per frame
    - Memory usage < 10MB
    """

    # HUD layout constants
    HUD_MARGIN: int = 20
    PORTRAIT_SIZE: Tuple[int, int] = (80, 80)
    BAR_WIDTH: int = 200
    BAR_HEIGHT: int = 24
    ABILITY_ICON_SIZE: Tuple[int, int] = (48, 48)
    ABILITY_SPACING: int = 8

    # Colors
    COLOR_BG: Tuple[int, int, int, int] = (0, 0, 0, 180)
    COLOR_BORDER: Tuple[int, int, int] = (255, 255, 255)
    COLOR_HEALTH: Tuple[int, int, int] = (200, 0, 0)
    COLOR_HEALTH_BG: Tuple[int, int, int] = (80, 0, 0)
    COLOR_ENERGY: Tuple[int, int, int] = (0, 150, 255)
    COLOR_ENERGY_BG: Tuple[int, int, int] = (0, 60, 100)
    COLOR_COOLDOWN: Tuple[int, int, int, int] = (0, 0, 0, 160)
    COLOR_TEXT: Tuple[int, int, int] = (255, 255, 255)
    COLOR_TEXT_SHADOW: Tuple[int, int, int] = (0, 0, 0)

    def __init__(
        self,
        character: ICharacter,
        render_layer: Optional[RenderLayer] = None,
        position: Tuple[int, int] = (20, 20),
    ):
        """
        Initialize character HUD.

        Args:
            character: Character to display HUD for
            render_layer: Render layer to draw HUD on
            position: HUD position on screen (top-left corner)
        """
        self._character = character
        self._render_layer = render_layer
        self._position = position

        # HUD visibility
        self._visible = True
        self._show_portrait = True
        self._show_health_bar = True
        self._show_energy_bar = True
        self._show_abilities = True
        self._show_stats = True
        self._show_level = True

        # Fonts
        self._font_large: Optional[pygame.font.Font] = None
        self._font_medium: Optional[pygame.font.Font] = None
        self._font_small: Optional[pygame.font.Font] = None
        self._initialize_fonts()

        # Portrait image
        self._portrait: Optional[pygame.Surface] = None
        self._initialize_portrait()

        # Ability icons (placeholders)
        self._ability_icons: Dict[str, pygame.Surface] = {}

        # Performance tracking
        self._render_time = 0.0
        self._update_time = 0.0
        self._frames_rendered = 0

        logger.info(f"CharacterHUD initialized for {character.name}")

    def set_render_layer(self, layer: RenderLayer) -> None:
        """Set the render layer to draw HUD on."""
        self._render_layer = layer

    def set_position(self, x: int, y: int) -> None:
        """Set HUD position on screen."""
        self._position = (x, y)

    def set_visible(self, visible: bool) -> None:
        """Set HUD visibility."""
        self._visible = visible

    def set_component_visibility(
        self,
        portrait: Optional[bool] = None,
        health_bar: Optional[bool] = None,
        energy_bar: Optional[bool] = None,
        abilities: Optional[bool] = None,
        stats: Optional[bool] = None,
        level: Optional[bool] = None,
    ) -> None:
        """Set visibility of individual HUD components."""
        if portrait is not None:
            self._show_portrait = portrait
        if health_bar is not None:
            self._show_health_bar = health_bar
        if energy_bar is not None:
            self._show_energy_bar = energy_bar
        if abilities is not None:
            self._show_abilities = abilities
        if stats is not None:
            self._show_stats = stats
        if level is not None:
            self._show_level = level

    def update(self, delta_time: float) -> None:
        """
        Update HUD state.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        if not self._visible:
            return

        start_time = time.perf_counter()

        try:
            # Update logic would go here if needed
            # (e.g., animations, fading effects, etc.)
            pass

        except Exception as e:
            logger.error(f"Error updating HUD for {self._character.name}: {e}")

        self._update_time = time.perf_counter() - start_time

    def render(self) -> None:
        """Render HUD to the assigned render layer."""
        if not self._visible or not self._render_layer:
            return

        start_time = time.perf_counter()

        try:
            x, y = self._position

            # Render portrait
            if self._show_portrait:
                self._render_portrait(x, y)
                x += self.PORTRAIT_SIZE[0] + self.HUD_MARGIN

            # Render bars and info
            info_x = x
            info_y = y

            # Render character name and level
            if self._show_level:
                self._render_name_and_level(info_x, info_y)
                info_y += 25

            # Render health bar
            if self._show_health_bar:
                self._render_health_bar(info_x, info_y)
                info_y += self.BAR_HEIGHT + 5

            # Render energy bar
            if self._show_energy_bar:
                self._render_energy_bar(info_x, info_y)
                info_y += self.BAR_HEIGHT + 5

            # Render abilities
            if self._show_abilities:
                self._render_abilities(info_x, info_y + 10)

            # Update performance tracking
            self._render_time = time.perf_counter() - start_time
            self._frames_rendered += 1

        except Exception as e:
            logger.error(f"Error rendering HUD for {self._character.name}: {e}")

    def get_hud_statistics(self) -> Dict[str, Any]:
        """Get HUD statistics for monitoring."""
        return {
            "character_id": self._character.character_id,
            "character_name": self._character.name,
            "visible": self._visible,
            "position": self._position,
            "render_time_ms": self._render_time * 1000,
            "update_time_ms": self._update_time * 1000,
            "frames_rendered": self._frames_rendered,
        }

    # Private implementation methods

    def _initialize_fonts(self) -> None:
        """Initialize fonts for HUD text."""
        try:
            self._font_large = pygame.font.Font(None, 28)
            self._font_medium = pygame.font.Font(None, 20)
            self._font_small = pygame.font.Font(None, 16)
        except Exception as e:
            logger.warning(f"Failed to initialize HUD fonts: {e}")

    def _initialize_portrait(self) -> None:
        """Initialize character portrait image."""
        # Create placeholder portrait
        self._portrait = pygame.Surface(self.PORTRAIT_SIZE)

        # Color based on character name or type
        char_name = (
            self._character.name.lower() if hasattr(self._character, "name") else ""
        )
        char_type = ""
        if hasattr(self._character, "character_type"):
            char_type = self._character.character_type.lower()

        # Check both name and type for character identification
        if "godzilla" in char_name or "godzilla" in char_type or "abyssal" in char_type:
            color = (100, 150, 255)  # Blue
        elif "kong" in char_name or "kong" in char_type or "primal" in char_type:
            color = (150, 100, 50)  # Brown
        elif "suko" in char_name or "suko" in char_type or "tunnel" in char_type:
            color = (255, 150, 50)  # Orange
        else:
            color = (150, 150, 150)  # Gray

        self._portrait.fill(color)

    def _render_portrait(self, x: int, y: int) -> None:
        """Render character portrait."""
        if not self._portrait or not self._render_layer:
            return

        # Draw portrait background
        bg_rect = pygame.Rect(x, y, self.PORTRAIT_SIZE[0], self.PORTRAIT_SIZE[1])
        pygame.draw.rect(self._render_layer.surface, self.COLOR_BG, bg_rect)

        # Draw portrait
        self._render_layer.surface.blit(self._portrait, (x, y))

        # Draw border
        pygame.draw.rect(self._render_layer.surface, self.COLOR_BORDER, bg_rect, 2)

    def _render_name_and_level(self, x: int, y: int) -> None:
        """Render character name and level."""
        if not self._font_large or not self._render_layer:
            return

        # Get character level
        level = getattr(self._character, "level", 1)

        # Render text
        text = f"{self._character.name} - Lv.{level}"
        self._render_text(text, x, y, self._font_large)

    def _render_health_bar(self, x: int, y: int) -> None:
        """Render health bar with current and max health."""
        if not self._render_layer:
            return

        # Get health values
        health = getattr(self._character, "health", 100.0)
        max_health = getattr(self._character, "max_health", 100.0)
        health_pct = health / max_health if max_health > 0 else 0.0

        # Draw background
        bg_rect = pygame.Rect(x, y, self.BAR_WIDTH, self.BAR_HEIGHT)
        pygame.draw.rect(self._render_layer.surface, self.COLOR_HEALTH_BG, bg_rect)

        # Draw health fill
        fill_width = int(self.BAR_WIDTH * health_pct)
        if fill_width > 0:
            fill_rect = pygame.Rect(x, y, fill_width, self.BAR_HEIGHT)
            pygame.draw.rect(self._render_layer.surface, self.COLOR_HEALTH, fill_rect)

        # Draw border
        pygame.draw.rect(self._render_layer.surface, self.COLOR_BORDER, bg_rect, 2)

        # Draw health text
        if self._font_small:
            health_text = f"HP: {int(health)} / {int(max_health)}"
            text_surf = self._font_small.render(health_text, True, self.COLOR_TEXT)
            text_rect = text_surf.get_rect()
            text_rect.center = bg_rect.center
            self._render_layer.surface.blit(text_surf, text_rect)

    def _render_energy_bar(self, x: int, y: int) -> None:
        """Render energy bar with current and max energy."""
        if not self._render_layer:
            return

        # Get energy values
        energy = getattr(self._character, "energy", 100.0)
        max_energy = getattr(self._character, "max_energy", 100.0)
        energy_pct = energy / max_energy if max_energy > 0 else 0.0

        # Draw background
        bg_rect = pygame.Rect(x, y, self.BAR_WIDTH, self.BAR_HEIGHT)
        pygame.draw.rect(self._render_layer.surface, self.COLOR_ENERGY_BG, bg_rect)

        # Draw energy fill
        fill_width = int(self.BAR_WIDTH * energy_pct)
        if fill_width > 0:
            fill_rect = pygame.Rect(x, y, fill_width, self.BAR_HEIGHT)
            pygame.draw.rect(self._render_layer.surface, self.COLOR_ENERGY, fill_rect)

        # Draw border
        pygame.draw.rect(self._render_layer.surface, self.COLOR_BORDER, bg_rect, 2)

        # Draw energy text
        if self._font_small:
            energy_text = f"EN: {int(energy)} / {int(max_energy)}"
            text_surf = self._font_small.render(energy_text, True, self.COLOR_TEXT)
            text_rect = text_surf.get_rect()
            text_rect.center = bg_rect.center
            self._render_layer.surface.blit(text_surf, text_rect)

    def _render_abilities(self, x: int, y: int) -> None:
        """Render ability icons with cooldown indicators."""
        if not self._render_layer:
            return

        # Get abilities
        abilities = []
        if hasattr(self._character, "get_all_abilities"):
            try:
                abilities = self._character.get_all_abilities()
            except Exception as e:
                logger.debug(f"Could not get abilities: {e}")

        # Render each ability
        ability_x = x
        for i, ability in enumerate(abilities[:4]):  # Show first 4 abilities
            self._render_ability_icon(ability, ability_x, y, i + 1)
            ability_x += self.ABILITY_ICON_SIZE[0] + self.ABILITY_SPACING

    def _render_ability_icon(
        self, ability: Any, x: int, y: int, key_number: int
    ) -> None:
        """Render a single ability icon with cooldown."""
        if not self._render_layer:
            return

        # Create icon background
        icon_rect = pygame.Rect(
            x, y, self.ABILITY_ICON_SIZE[0], self.ABILITY_ICON_SIZE[1]
        )

        # Draw background (darker if on cooldown)
        can_use = ability.can_use() if hasattr(ability, "can_use") else True
        bg_color = self.COLOR_BG if can_use else (50, 50, 50, 200)
        pygame.draw.rect(self._render_layer.surface, bg_color, icon_rect)

        # Draw cooldown overlay
        if hasattr(ability, "remaining_cooldown"):
            remaining = ability.remaining_cooldown
            cooldown = ability.cooldown if hasattr(ability, "cooldown") else 1.0

            if remaining > 0 and cooldown > 0:
                cooldown_pct = remaining / cooldown
                cooldown_height = int(icon_rect.height * cooldown_pct)
                cooldown_rect = pygame.Rect(
                    x,
                    y + (icon_rect.height - cooldown_height),
                    icon_rect.width,
                    cooldown_height,
                )
                pygame.draw.rect(
                    self._render_layer.surface,
                    self.COLOR_COOLDOWN,
                    cooldown_rect,
                )

        # Draw border
        border_color = self.COLOR_BORDER if can_use else (100, 100, 100)
        pygame.draw.rect(self._render_layer.surface, border_color, icon_rect, 2)

        # Draw key number
        if self._font_small:
            key_text = str(key_number)
            key_surf = self._font_small.render(key_text, True, self.COLOR_TEXT)
            self._render_layer.surface.blit(key_surf, (x + 4, y + 4))

    def _render_text(self, text: str, x: int, y: int, font: pygame.font.Font) -> None:
        """Render text with shadow for better visibility."""
        if not self._render_layer:
            return

        # Render shadow
        shadow_surf = font.render(text, True, self.COLOR_TEXT_SHADOW)
        self._render_layer.surface.blit(shadow_surf, (x + 1, y + 1))

        # Render text
        text_surf = font.render(text, True, self.COLOR_TEXT)
        self._render_layer.surface.blit(text_surf, (x, y))

    def __repr__(self) -> str:
        """String representation of HUD."""
        return (
            f"CharacterHUD("
            f"character={self._character.name}, "
            f"visible={self._visible}, "
            f"position={self._position})"
        )
