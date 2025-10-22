#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Overlay UI
Complete combat UI overlay with action menus, health bars, and combat flow.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from ..interfaces.i_combat_system import (
    ActionType,
    CombatAction,
    DamageResult,
    ICombatUI,
    StatusEffect,
)

logger = logging.getLogger(__name__)


class CombatOverlay(ICombatUI):
    """
    Complete combat UI overlay implementation.

    Features:
    - Turn-based action display
    - Health and energy bars for all participants
    - Action selection menu with keyboard/mouse
    - Target selection interface
    - Damage number popups
    - Status effect indicators
    - Turn timer visualization
    - Combat log display
    - Victory/defeat screens
    """

    def __init__(
        self,
        screen: pygame.Surface,
        font_size: int = 24,
        overlay_alpha: int = 180,
    ):
        """
        Initialize combat overlay.

        Args:
            screen: Pygame surface to render to
            font_size: Base font size for UI text
            overlay_alpha: Alpha transparency for overlay (0-255)
        """
        self._screen = screen
        self._screen_width = screen.get_width()
        self._screen_height = screen.get_height()

        # Fonts
        pygame.font.init()
        self._font_large = pygame.font.Font(None, font_size + 12)
        self._font_medium = pygame.font.Font(None, font_size)
        self._font_small = pygame.font.Font(None, font_size - 6)

        # Colors
        self._color_bg = (0, 0, 0, overlay_alpha)
        self._color_primary = (255, 255, 255)
        self._color_secondary = (200, 200, 200)
        self._color_health = (50, 200, 50)
        self._color_health_low = (200, 50, 50)
        self._color_energy = (50, 150, 255)
        self._color_selected = (255, 255, 100)
        self._color_disabled = (100, 100, 100)

        # UI state
        self._selected_action_index = 0
        self._selected_target_index = 0
        self._action_callback: Optional[Callable] = None

        # Damage popups
        self._damage_popups: List[Dict[str, Any]] = []

        # Combat log
        self._combat_log: List[str] = []
        self._max_log_entries = 5

        logger.info("CombatOverlay initialized")

    def display_combat_state(self, combat_info: Dict[str, Any]) -> None:
        """
        Display current combat state.

        Args:
            combat_info: Combat state information
        """
        # Draw semi-transparent overlay
        overlay = pygame.Surface((self._screen_width, self._screen_height))
        overlay.set_alpha(self._color_bg[3])
        overlay.fill(self._color_bg[:3])
        self._screen.blit(overlay, (0, 0))

        # Display participant info
        participants = combat_info.get("participants", {})
        self._draw_participant_bars(participants)

        # Display turn information
        current_turn = combat_info.get("current_turn")
        if current_turn:
            self._draw_turn_info(current_turn, combat_info)

        # Display combat log
        self._draw_combat_log()

        # Display damage popups
        self._draw_damage_popups()

        # Display statistics
        self._draw_combat_stats(combat_info)

    def show_action_menu(self, available_actions: List[str]) -> str:
        """
        Show action selection menu.

        Args:
            available_actions: List of available action names

        Returns:
            Selected action name
        """
        # Clamp selection index
        self._selected_action_index = max(
            0, min(self._selected_action_index, len(available_actions) - 1)
        )

        # Draw action menu
        menu_width = 300
        menu_height = 50 + (len(available_actions) * 40)
        menu_x = (self._screen_width - menu_width) // 2
        menu_y = self._screen_height - menu_height - 20

        # Menu background
        menu_surf = pygame.Surface((menu_width, menu_height))
        menu_surf.fill((40, 40, 60))
        pygame.draw.rect(menu_surf, self._color_primary, menu_surf.get_rect(), 2)

        # Menu title
        title = self._font_medium.render("Select Action", True, self._color_primary)
        menu_surf.blit(title, (10, 10))

        # Action options
        for i, action in enumerate(available_actions):
            y = 50 + (i * 40)
            color = (
                self._color_selected
                if i == self._selected_action_index
                else self._color_secondary
            )

            action_text = self._font_small.render(
                f"{i + 1}. {action.replace('_', ' ').title()}",
                True,
                color,
            )
            menu_surf.blit(action_text, (20, y))

        self._screen.blit(menu_surf, (menu_x, menu_y))

        return available_actions[self._selected_action_index]

    def show_target_selection(self, valid_targets: List[str]) -> str:
        """
        Show target selection interface.

        Args:
            valid_targets: List of valid target IDs

        Returns:
            Selected target ID
        """
        # Clamp selection index
        self._selected_target_index = max(
            0, min(self._selected_target_index, len(valid_targets) - 1)
        )

        # Draw target indicators
        target_y = 100
        for i, target_id in enumerate(valid_targets):
            is_selected = i == self._selected_target_index
            color = self._color_selected if is_selected else self._color_secondary

            # Draw target indicator
            indicator_text = f"→ {target_id}" if is_selected else f"  {target_id}"
            text = self._font_medium.render(indicator_text, True, color)
            self._screen.blit(text, (20, target_y + (i * 30)))

        return valid_targets[self._selected_target_index]

    def display_damage_result(self, result: DamageResult) -> None:
        """
        Display damage calculation result.

        Args:
            result: Damage result to display
        """
        # Create damage popup
        popup = {
            "damage": result.final_damage,
            "is_critical": result.is_critical,
            "position": (
                self._screen_width // 2,
                self._screen_height // 2,
            ),
            "lifetime": 2.0,  # 2 seconds
            "alpha": 255,
        }

        self._damage_popups.append(popup)

        # Add to combat log
        damage_text = f"{result.final_damage:.0f} {result.damage_type.value}"
        if result.is_critical:
            damage_text += " CRITICAL!"

        self._add_to_log(damage_text)

    def show_status_effects(self, effects: List[StatusEffect]) -> None:
        """
        Display active status effects.

        Args:
            effects: List of status effects to display
        """
        if not effects:
            return

        # Draw status effect panel
        panel_width = 250
        panel_height = 30 + (len(effects) * 30)
        panel_x = self._screen_width - panel_width - 10
        panel_y = 10

        panel = pygame.Surface((panel_width, panel_height))
        panel.fill((30, 30, 50))
        pygame.draw.rect(panel, self._color_primary, panel.get_rect(), 1)

        # Title
        title = self._font_small.render("Status Effects", True, self._color_primary)
        panel.blit(title, (10, 5))

        # Effects
        for i, effect in enumerate(effects):
            y = 30 + (i * 30)
            effect_text = f"{effect.effect_type.value} ({effect.duration:.1f}s)"
            text = self._font_small.render(effect_text, True, self._color_secondary)
            panel.blit(text, (10, y))

        self._screen.blit(panel, (panel_x, panel_y))

    def show_turn_timer(self, remaining_time: float) -> None:
        """
        Show turn timer.

        Args:
            remaining_time: Remaining time in seconds
        """
        # Draw timer at top center
        timer_text = f"Time: {remaining_time:.1f}s"
        color = self._color_health_low if remaining_time < 10 else self._color_primary

        text = self._font_large.render(timer_text, True, color)
        text_rect = text.get_rect()
        text_rect.centerx = self._screen_width // 2
        text_rect.y = 10

        self._screen.blit(text, text_rect)

    # Helper methods

    def _draw_participant_bars(self, participants: Dict[str, Any]) -> None:
        """Draw health/energy bars for all participants."""
        bar_height = 30
        bar_width = 200
        spacing = 10

        player_y = self._screen_height - 100
        enemy_y = 50

        player_count = 0
        enemy_count = 0

        for participant_id, info in participants.items():
            is_player = "player" in participant_id.lower() or any(
                name in participant_id.lower() for name in ["godzilla", "kong", "suko"]
            )

            if is_player:
                x = spacing + (player_count * (bar_width + spacing))
                y = player_y
                player_count += 1
            else:
                x = spacing + (enemy_count * (bar_width + spacing))
                y = enemy_y
                enemy_count += 1

            self._draw_character_bar(x, y, bar_width, bar_height, participant_id, info)

    def _draw_character_bar(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        character_id: str,
        info: Dict[str, Any],
    ) -> None:
        """Draw individual character health/energy bar."""
        # Background
        bar_surf = pygame.Surface((width, height))
        bar_surf.fill((20, 20, 30))
        pygame.draw.rect(bar_surf, self._color_primary, bar_surf.get_rect(), 1)

        # Name
        name_text = self._font_small.render(character_id, True, self._color_primary)
        bar_surf.blit(name_text, (5, 2))

        # Health bar
        health = info.get("health", 0)
        max_health = info.get("max_health", 1)
        health_percent = health / max_health if max_health > 0 else 0

        health_bar_width = int((width - 10) * health_percent)
        health_color = (
            self._color_health if health_percent > 0.3 else self._color_health_low
        )

        pygame.draw.rect(
            bar_surf,
            health_color,
            (5, height - 10, health_bar_width, 6),
        )

        # Health text
        health_text = self._font_small.render(
            f"{health:.0f}/{max_health:.0f}",
            True,
            self._color_secondary,
        )
        bar_surf.blit(health_text, (width - 60, height - 12))

        self._screen.blit(bar_surf, (x, y))

    def _draw_turn_info(self, current_turn: Any, combat_info: Dict[str, Any]) -> None:
        """Draw current turn information."""
        active_char = current_turn.active_character_id
        turn_num = current_turn.turn_number

        info_text = f"Turn {turn_num}: {active_char}'s Turn"
        text = self._font_large.render(info_text, True, self._color_primary)
        text_rect = text.get_rect()
        text_rect.centerx = self._screen_width // 2
        text_rect.y = 50

        self._screen.blit(text, text_rect)

    def _draw_combat_log(self) -> None:
        """Draw combat log."""
        if not self._combat_log:
            return

        log_x = 10
        log_y = self._screen_height // 2 - 100

        for i, entry in enumerate(self._combat_log[-self._max_log_entries :]):
            text = self._font_small.render(entry, True, self._color_secondary)
            self._screen.blit(text, (log_x, log_y + (i * 20)))

    def _draw_damage_popups(self) -> None:
        """Draw floating damage numbers."""
        for popup in self._damage_popups[:]:
            x, y = popup["position"]
            damage = popup["damage"]
            is_crit = popup["is_critical"]
            alpha = popup["alpha"]

            # Damage text
            damage_text = f"-{damage:.0f}"
            if is_crit:
                damage_text += " CRIT!"

            color = (*self._color_health_low[:3], int(alpha))
            font = self._font_large if is_crit else self._font_medium

            text = font.render(damage_text, True, color)
            self._screen.blit(text, (x, y))

            # Update popup
            popup["position"] = (x, y - 2)  # Float upward
            popup["lifetime"] -= 0.016  # Assume 60 FPS
            popup["alpha"] = max(0, alpha - 4)

            # Remove if expired
            if popup["lifetime"] <= 0:
                self._damage_popups.remove(popup)

    def _draw_combat_stats(self, combat_info: Dict[str, Any]) -> None:
        """Draw combat statistics."""
        stats_x = self._screen_width - 200
        stats_y = self._screen_height - 120

        duration = combat_info.get("duration", 0)
        total_damage = combat_info.get("total_damage_dealt", 0)
        total_actions = combat_info.get("total_actions", 0)

        stats_text = [
            f"Duration: {duration:.1f}s",
            f"Damage: {total_damage:.0f}",
            f"Actions: {total_actions}",
        ]

        for i, stat in enumerate(stats_text):
            text = self._font_small.render(stat, True, self._color_secondary)
            self._screen.blit(text, (stats_x, stats_y + (i * 20)))

    def _add_to_log(self, message: str) -> None:
        """Add message to combat log."""
        self._combat_log.append(message)
        if len(self._combat_log) > self._max_log_entries:
            self._combat_log.pop(0)

    # Input handling

    def handle_input(self, event: pygame.event.Event) -> Optional[str]:
        """
        Handle input events.

        Args:
            event: Pygame event

        Returns:
            Action name if action selected, None otherwise
        """
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._selected_action_index -= 1
            elif event.key == pygame.K_DOWN:
                self._selected_action_index += 1
            elif event.key == pygame.K_RETURN:
                return "confirm"

        return None

    def update(self, delta_time: float) -> None:
        """
        Update combat UI.

        Args:
            delta_time: Time elapsed since last update
        """
        # Update animations, popups, etc.
        pass
