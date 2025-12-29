#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Renderer Implementation
Handles character rendering, animations, and visual effects.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-03
"""

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

import pygame

from ...rendering.render_layer import RenderLayer
from ..base.character_stats import Position
from ..interfaces.i_character import ICharacter

logger = logging.getLogger(__name__)


class CharacterAnimation:
    """Represents a character animation with frame management."""

    def __init__(
        self,
        name: str,
        frames: List[pygame.Surface],
        frame_duration: float = 0.1,
        loop: bool = True,
    ):
        """
        Initialize character animation.

        Args:
            name: Animation name
            frames: List of animation frame surfaces
            frame_duration: Duration of each frame in seconds
            loop: Whether animation should loop
        """
        self.name = name
        self.frames = frames
        self.frame_duration = frame_duration
        self.loop = loop
        self.current_frame = 0
        self.elapsed_time = 0.0
        self.finished = False

    def update(self, delta_time: float) -> pygame.Surface:
        """Update animation and return current frame."""
        self.elapsed_time += delta_time

        if self.elapsed_time >= self.frame_duration:
            self.elapsed_time = 0.0
            self.current_frame += 1

            if self.current_frame >= len(self.frames):
                if self.loop:
                    self.current_frame = 0
                else:
                    self.current_frame = len(self.frames) - 1
                    self.finished = True

        return self.frames[self.current_frame]

    def reset(self) -> None:
        """Reset animation to first frame."""
        self.current_frame = 0
        self.elapsed_time = 0.0
        self.finished = False


class CharacterRenderer:
    """
    Character renderer implementation with animation and visual effects.

    Features:
    - Sprite rendering with position and rotation
    - Animation system with frame management
    - Visual effect overlays
    - Health bar rendering
    - Name tag display
    - Layer-based rendering
    - Camera space transformation

    Performance Targets:
    - Render time < 1ms per character
    - Animation frame switching < 0.1ms
    - Memory usage < 20MB per character (including animations)
    """

    # Default character size (will be scaled based on character)
    DEFAULT_CHARACTER_SIZE: Tuple[int, int] = (64, 64)

    # Visual effect colors
    DAMAGE_FLASH_COLOR: Tuple[int, int, int] = (255, 0, 0)
    HEAL_FLASH_COLOR: Tuple[int, int, int] = (0, 255, 0)
    SHIELD_COLOR: Tuple[int, int, int, int] = (100, 100, 255, 128)

    def __init__(
        self,
        character: ICharacter,
        render_layer: Optional[RenderLayer] = None,
        camera: Optional[Any] = None,
    ):
        """
        Initialize character renderer.

        Args:
            character: Character to render
            render_layer: Render layer to draw on
            camera: Camera for coordinate transformation
        """
        self._character = character
        self._render_layer = render_layer
        self._camera = camera

        # Sprite and animation
        self._current_sprite: Optional[pygame.Surface] = None
        self._animations: Dict[str, CharacterAnimation] = {}
        self._current_animation: Optional[CharacterAnimation] = None
        self._default_animation = "idle"

        # Visual state
        self._sprite_offset = Position(0.0, 0.0)
        self._rotation = 0.0
        self._scale = 1.0
        self._alpha = 255
        self._flip_horizontal = False
        self._flip_vertical = False

        # Visual effects
        self._damage_flash_time = 0.0
        self._heal_flash_time = 0.0
        self._shield_active = False

        # Health bar configuration
        self._show_health_bar = True
        self._health_bar_width = 60
        self._health_bar_height = 8
        self._health_bar_offset_y = -10

        # Name tag configuration
        self._show_name_tag = True
        self._name_tag_font: Optional[pygame.font.Font] = None
        self._name_tag_offset_y = -25

        # Performance tracking
        self._render_time = 0.0
        self._frames_rendered = 0

        # Initialize default sprite (placeholder)
        self._initialize_default_sprite()

        logger.info(f"CharacterRenderer initialized for {character.name}")

    def set_render_layer(self, layer: RenderLayer) -> None:
        """Set the render layer to draw on."""
        self._render_layer = layer

    def set_camera(self, camera: Any) -> None:
        """Set the camera for coordinate transformation."""
        self._camera = camera

    def add_animation(
        self,
        name: str,
        frames: List[pygame.Surface],
        frame_duration: float = 0.1,
        loop: bool = True,
    ) -> None:
        """Add an animation to the renderer."""
        animation = CharacterAnimation(name, frames, frame_duration, loop)
        self._animations[name] = animation
        logger.debug(
            f"Added animation '{name}' with {len(frames)} frames "
            f"to {self._character.name}"
        )

    def play_animation(self, name: str, reset: bool = True) -> bool:
        """
        Play a specific animation.

        Args:
            name: Animation name
            reset: Whether to reset animation if it's already playing

        Returns:
            True if animation was set successfully
        """
        if name not in self._animations:
            logger.warning(f"Animation '{name}' not found for {self._character.name}")
            return False

        animation = self._animations[name]

        if self._current_animation != animation or reset:
            self._current_animation = animation
            if reset:
                animation.reset()

        return True

    def set_sprite(self, sprite: pygame.Surface) -> None:
        """Set the current sprite directly."""
        self._current_sprite = sprite

    def set_sprite_offset(self, x: float, y: float) -> None:
        """Set sprite rendering offset from character position."""
        self._sprite_offset = Position(x, y)

    def set_rotation(self, angle: float) -> None:
        """Set sprite rotation angle in degrees."""
        self._rotation = angle

    def set_scale(self, scale: float) -> None:
        """Set sprite scale multiplier."""
        self._scale = max(0.1, min(scale, 10.0))  # Clamp to reasonable range

    def set_alpha(self, alpha: int) -> None:
        """Set sprite alpha transparency (0-255)."""
        self._alpha = max(0, min(alpha, 255))

    def set_flip(self, horizontal: bool = False, vertical: bool = False) -> None:
        """Set sprite flip state."""
        self._flip_horizontal = horizontal
        self._flip_vertical = vertical

    def flash_damage(self, duration: float = 0.2) -> None:
        """Trigger damage flash effect."""
        self._damage_flash_time = duration

    def flash_heal(self, duration: float = 0.2) -> None:
        """Trigger heal flash effect."""
        self._heal_flash_time = duration

    def set_shield_active(self, active: bool) -> None:
        """Set shield visual effect active state."""
        self._shield_active = active

    def set_health_bar_visible(self, visible: bool) -> None:
        """Set health bar visibility."""
        self._show_health_bar = visible

    def set_name_tag_visible(self, visible: bool) -> None:
        """Set name tag visibility."""
        self._show_name_tag = visible

    def update(self, delta_time: float) -> None:
        """
        Update renderer state and animations.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        # Update current animation
        if self._current_animation:
            self._current_sprite = self._current_animation.update(delta_time)
        elif not self._current_sprite:
            # Use default animation if available
            if self._default_animation in self._animations:
                self.play_animation(self._default_animation)

        # Update visual effects timers
        if self._damage_flash_time > 0:
            self._damage_flash_time = max(0, self._damage_flash_time - delta_time)

        if self._heal_flash_time > 0:
            self._heal_flash_time = max(0, self._heal_flash_time - delta_time)

    def render(self) -> None:
        """Render character to the assigned render layer."""
        if not self._render_layer or not self._current_sprite:
            return

        start_time = time.perf_counter()

        try:
            # Get character screen position
            screen_pos = self._get_screen_position()

            # Render sprite
            self._render_sprite(screen_pos)

            # Render health bar
            if self._show_health_bar:
                self._render_health_bar(screen_pos)

            # Render name tag
            if self._show_name_tag:
                self._render_name_tag(screen_pos)

            # Render visual effects
            self._render_visual_effects(screen_pos)

            # Update performance tracking
            self._render_time = time.perf_counter() - start_time
            self._frames_rendered += 1

        except Exception as e:
            logger.error(f"Error rendering {self._character.name}: {e}")

    def get_renderer_statistics(self) -> Dict[str, Any]:
        """Get renderer statistics for monitoring."""
        return {
            "character_id": self._character.character_id,
            "character_name": self._character.name,
            "current_animation": (
                self._current_animation.name if self._current_animation else None
            ),
            "animations_loaded": len(self._animations),
            "render_time_ms": self._render_time * 1000,
            "frames_rendered": self._frames_rendered,
            "has_sprite": self._current_sprite is not None,
            "has_layer": self._render_layer is not None,
            "has_camera": self._camera is not None,
        }

    # Private implementation methods

    def _initialize_default_sprite(self) -> None:
        """Initialize a default placeholder sprite."""
        # Create a simple colored rectangle as placeholder
        sprite = pygame.Surface(self.DEFAULT_CHARACTER_SIZE)

        # Color based on character name or type
        char_name = (
            self._character.name.lower() if hasattr(self._character, "name") else ""
        )
        char_type = ""
        if hasattr(self._character, "character_type"):
            char_type = self._character.character_type.lower()

        # Check both name and type for character identification
        if "godzilla" in char_name or "godzilla" in char_type or "abyssal" in char_type:
            color = (100, 150, 255)  # Blue for Godzilla
        elif "kong" in char_name or "kong" in char_type or "primal" in char_type:
            color = (150, 100, 50)  # Brown for Kong
        elif "suko" in char_name or "suko" in char_type or "tunnel" in char_type:
            color = (255, 150, 50)  # Orange for Suko
        else:
            color = (150, 150, 150)  # Gray default

        sprite.fill(color)
        self._current_sprite = sprite

    def _get_screen_position(self) -> Tuple[float, float]:
        """Get character's screen position (with camera transformation)."""
        char_pos = self._character.position

        # Apply camera transformation if camera is available
        if self._camera and hasattr(self._camera, "world_to_screen"):
            screen_pos = self._camera.world_to_screen(char_pos.x, char_pos.y)
        else:
            # No camera, use world position directly
            screen_pos = (char_pos.x, char_pos.y)

        # Apply sprite offset
        screen_pos = (
            screen_pos[0] + self._sprite_offset.x,
            screen_pos[1] + self._sprite_offset.y,
        )

        return screen_pos

    def _render_sprite(self, screen_pos: Tuple[float, float]) -> None:
        """Render the character sprite."""
        if not self._current_sprite or not self._render_layer:
            return

        sprite = self._current_sprite

        # Apply transformations
        if self._flip_horizontal or self._flip_vertical:
            sprite = pygame.transform.flip(
                sprite, self._flip_horizontal, self._flip_vertical
            )

        if self._scale != 1.0:
            new_size = (
                int(sprite.get_width() * self._scale),
                int(sprite.get_height() * self._scale),
            )
            sprite = pygame.transform.scale(sprite, new_size)

        if self._rotation != 0.0:
            sprite = pygame.transform.rotate(sprite, self._rotation)

        if self._alpha < 255:
            sprite = sprite.copy()
            sprite.set_alpha(self._alpha)

        # Center sprite on position
        sprite_rect = sprite.get_rect()
        sprite_rect.center = screen_pos

        # Blit to render layer
        self._render_layer.surface.blit(sprite, sprite_rect)

    def _render_health_bar(self, screen_pos: Tuple[float, float]) -> None:
        """Render character health bar."""
        if not self._render_layer:
            return

        # Calculate health bar position (above character)
        bar_x = screen_pos[0] - (self._health_bar_width // 2)
        bar_y = screen_pos[1] + self._health_bar_offset_y

        # Calculate health percentage
        health_pct = self._character.health / self._character.max_health

        # Draw background (dark red)
        bg_rect = pygame.Rect(
            bar_x, bar_y, self._health_bar_width, self._health_bar_height
        )
        pygame.draw.rect(self._render_layer.surface, (80, 0, 0), bg_rect)

        # Draw health fill (bright red/yellow/green based on health)
        fill_width = int(self._health_bar_width * health_pct)
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, self._health_bar_height)

            # Color based on health percentage
            if health_pct > 0.6:
                fill_color = (0, 200, 0)  # Green
            elif health_pct > 0.3:
                fill_color = (200, 200, 0)  # Yellow
            else:
                fill_color = (200, 0, 0)  # Red

            pygame.draw.rect(self._render_layer.surface, fill_color, fill_rect)

        # Draw border
        pygame.draw.rect(self._render_layer.surface, (255, 255, 255), bg_rect, 1)

    def _render_name_tag(self, screen_pos: Tuple[float, float]) -> None:
        """Render character name tag."""
        if not self._render_layer:
            return

        # Initialize font if not already
        if not self._name_tag_font:
            try:
                self._name_tag_font = pygame.font.Font(None, 20)
            except Exception as e:
                logger.warning(f"Failed to initialize name tag font: {e}")
                return

        # Render text
        text_surface = self._name_tag_font.render(
            self._character.name, True, (255, 255, 255)
        )

        # Position above health bar
        text_rect = text_surface.get_rect()
        text_rect.centerx = int(screen_pos[0])
        text_rect.bottom = int(screen_pos[1] + self._name_tag_offset_y)

        # Draw shadow for better visibility
        shadow_rect = text_rect.copy()
        shadow_rect.x += 1
        shadow_rect.y += 1
        shadow_surface = self._name_tag_font.render(
            self._character.name, True, (0, 0, 0)
        )
        self._render_layer.surface.blit(shadow_surface, shadow_rect)

        # Draw text
        self._render_layer.surface.blit(text_surface, text_rect)

    def _render_visual_effects(self, screen_pos: Tuple[float, float]) -> None:
        """Render visual effects (damage flash, shield, etc.)."""
        if not self._render_layer or not self._current_sprite:
            return

        sprite_rect = self._current_sprite.get_rect()
        sprite_rect.center = screen_pos

        # Damage flash effect
        if self._damage_flash_time > 0:
            flash_surface = pygame.Surface(sprite_rect.size)
            flash_surface.fill(self.DAMAGE_FLASH_COLOR)
            flash_alpha = int((self._damage_flash_time / 0.2) * 128)
            flash_surface.set_alpha(flash_alpha)
            self._render_layer.surface.blit(flash_surface, sprite_rect)

        # Heal flash effect
        if self._heal_flash_time > 0:
            flash_surface = pygame.Surface(sprite_rect.size)
            flash_surface.fill(self.HEAL_FLASH_COLOR)
            flash_alpha = int((self._heal_flash_time / 0.2) * 128)
            flash_surface.set_alpha(flash_alpha)
            self._render_layer.surface.blit(flash_surface, sprite_rect)

        # Shield effect
        if self._shield_active:
            # Draw circle around character
            pygame.draw.circle(
                self._render_layer.surface,
                self.SHIELD_COLOR[:3],
                (int(screen_pos[0]), int(screen_pos[1])),
                max(sprite_rect.width, sprite_rect.height) // 2 + 5,
                2,
            )

    def __repr__(self) -> str:
        """String representation of renderer."""
        return (
            f"CharacterRenderer("
            f"character={self._character.name}, "
            f"animation={self._current_animation.name if self._current_animation else None}, "
            f"frames_rendered={self._frames_rendered})"
        )
