#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Mock Combat UI Implementation
Mock implementation for testing and development.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Any

from ..interfaces.i_combat_system import ICombatUI, DamageResult, StatusEffect

logger = logging.getLogger(__name__)


class MockCombatUI(ICombatUI):
    """
    Mock combat UI implementation for testing and development.

    This implementation logs all UI interactions instead of displaying them,
    making it useful for automated testing and headless environments.
    """

    def __init__(self):
        """Initialize mock combat UI."""
        self._ui_log: List[Dict[str, Any]] = []
        logger.info("MockCombatUI initialized")

    def display_combat_state(self, combat_info: Dict[str, Any]) -> None:
        """
        Display current combat state.

        Args:
            combat_info: Combat information dictionary
        """
        log_entry = {
            "action": "display_combat_state",
            "combat_id": combat_info.get("combat_id"),
            "state": combat_info.get("state"),
            "participants": len(combat_info.get("participants", {})),
            "current_turn": combat_info.get("current_turn"),
        }

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Displayed combat state - {log_entry}")

    def show_action_menu(self, available_actions: List[str]) -> str:
        """
        Show action selection menu.

        Args:
            available_actions: List of available actions

        Returns:
            Selected action (first available for mock)
        """
        selected_action = available_actions[0] if available_actions else "wait"

        log_entry = {
            "action": "show_action_menu",
            "available_actions": available_actions,
            "selected_action": selected_action,
        }

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Showed action menu - {log_entry}")

        return selected_action

    def show_target_selection(self, valid_targets: List[str]) -> str:
        """
        Show target selection interface.

        Args:
            valid_targets: List of valid target IDs

        Returns:
            Selected target (first valid for mock)
        """
        selected_target = valid_targets[0] if valid_targets else ""

        log_entry = {
            "action": "show_target_selection",
            "valid_targets": valid_targets,
            "selected_target": selected_target,
        }

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Showed target selection - {log_entry}")

        return selected_target

    def display_damage_result(self, result: DamageResult) -> None:
        """
        Display damage calculation result.

        Args:
            result: Damage result to display
        """
        log_entry = {
            "action": "display_damage_result",
            "base_damage": result.base_damage,
            "final_damage": result.final_damage,
            "damage_type": result.damage_type.value,
            "is_critical": result.is_critical,
            "blocked": result.blocked,
            "absorbed": result.absorbed,
        }

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Displayed damage result - {log_entry}")

    def show_status_effects(self, effects: List[StatusEffect]) -> None:
        """
        Display active status effects.

        Args:
            effects: List of status effects to display
        """
        effect_summary = [
            {
                "type": effect.effect_type.value,
                "duration": effect.duration,
                "intensity": effect.intensity,
            }
            for effect in effects
        ]

        log_entry = {
            "action": "show_status_effects",
            "effect_count": len(effects),
            "effects": effect_summary,
        }

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Showed status effects - {log_entry}")

    def show_turn_timer(self, remaining_time: float) -> None:
        """
        Show turn timer.

        Args:
            remaining_time: Remaining time in seconds
        """
        log_entry = {"action": "show_turn_timer", "remaining_time": remaining_time}

        self._ui_log.append(log_entry)
        logger.debug(f"UI: Showed turn timer - {log_entry}")

    def get_ui_log(self) -> List[Dict[str, Any]]:
        """
        Get UI interaction log.

        Returns:
            List of UI interactions
        """
        return self._ui_log.copy()

    def clear_ui_log(self) -> None:
        """Clear UI interaction log."""
        self._ui_log.clear()
        logger.debug("UI: Cleared interaction log")

    def get_last_action(self) -> Dict[str, Any]:
        """
        Get last UI action.

        Returns:
            Last UI action or empty dict
        """
        return self._ui_log[-1] if self._ui_log else {}
