#!/usr/bin/env python3
"""
State Utilities
Utility functions for state management operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import uuid
from typing import Dict, Any, List, Optional, Union
from ..models.game_state_data import GameState, GameStateData, StateContext


class StateUtils:
    """Utility class for state management operations."""

    @staticmethod
    def create_default_state() -> GameStateData:
        """
        Create a default game state.

        Returns:
            Default GameStateData instance
        """
        return GameStateData(
            current_state=GameState.MENU,
            state_context=StateContext(
                transition_reason="initialization", user_initiated=False
            ),
        )

    @staticmethod
    def create_state_context(
        previous_state: Optional[GameState] = None,
        reason: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        user_initiated: bool = True,
    ) -> StateContext:
        """
        Create a state context.

        Args:
            previous_state: Previous state
            reason: Transition reason
            metadata: Optional metadata
            user_initiated: Whether transition was user-initiated

        Returns:
            StateContext instance
        """
        return StateContext(
            previous_state=previous_state,
            transition_reason=reason,
            metadata=metadata or {},
            user_initiated=user_initiated,
        )

    @staticmethod
    def validate_state_transition_rules() -> Dict[GameState, List[GameState]]:
        """
        Get valid state transition rules.

        Returns:
            Dictionary mapping states to valid target states
        """
        return {
            GameState.MENU: [
                GameState.LOADING,
                GameState.IN_SETTINGS,
                GameState.IN_GAME,
            ],
            GameState.LOADING: [GameState.IN_GAME, GameState.MENU],
            GameState.IN_GAME: [
                GameState.PAUSED,
                GameState.IN_COMBAT,
                GameState.IN_PUZZLE,
                GameState.IN_DIALOGUE,
                GameState.IN_INVENTORY,
                GameState.SAVING,
                GameState.ZONE_TRANSITION,
                GameState.CUTSCENE,
                GameState.MENU,
                GameState.GAME_OVER,
            ],
            GameState.PAUSED: [
                GameState.IN_GAME,
                GameState.IN_SETTINGS,
                GameState.MENU,
            ],
            GameState.IN_COMBAT: [
                GameState.IN_GAME,
                GameState.PAUSED,
                GameState.GAME_OVER,
            ],
            GameState.IN_PUZZLE: [GameState.IN_GAME, GameState.PAUSED],
            GameState.IN_DIALOGUE: [GameState.IN_GAME, GameState.PAUSED],
            GameState.IN_INVENTORY: [GameState.IN_GAME, GameState.PAUSED],
            GameState.IN_SETTINGS: [
                GameState.MENU,
                GameState.PAUSED,
                GameState.IN_GAME,
            ],
            GameState.SAVING: [GameState.IN_GAME, GameState.MENU],
            GameState.ZONE_TRANSITION: [GameState.IN_GAME, GameState.LOADING],
            GameState.CUTSCENE: [GameState.IN_GAME, GameState.MENU],
            GameState.GAME_OVER: [GameState.MENU, GameState.LOADING],
        }

    @staticmethod
    def is_valid_transition(from_state: GameState, to_state: GameState) -> bool:
        """
        Check if a state transition is valid.

        Args:
            from_state: Current state
            to_state: Target state

        Returns:
            True if transition is valid, False otherwise
        """
        transition_rules = StateUtils.validate_state_transition_rules()
        valid_targets = transition_rules.get(from_state, [])
        return to_state in valid_targets

    @staticmethod
    def get_state_hierarchy() -> Dict[str, List[GameState]]:
        """
        Get state hierarchy for nested states.

        Returns:
            Dictionary mapping categories to states
        """
        return {
            "main_states": [
                GameState.MENU,
                GameState.LOADING,
                GameState.IN_GAME,
                GameState.PAUSED,
                GameState.SAVING,
                GameState.GAME_OVER,
            ],
            "gameplay_states": [
                GameState.IN_COMBAT,
                GameState.IN_PUZZLE,
                GameState.IN_DIALOGUE,
                GameState.IN_INVENTORY,
                GameState.ZONE_TRANSITION,
                GameState.CUTSCENE,
            ],
            "menu_states": [GameState.MENU, GameState.IN_SETTINGS],
            "interactive_states": [
                GameState.IN_GAME,
                GameState.IN_COMBAT,
                GameState.IN_PUZZLE,
                GameState.IN_DIALOGUE,
                GameState.IN_INVENTORY,
            ],
        }

    @staticmethod
    def calculate_state_duration(context: StateContext) -> float:
        """
        Calculate how long the current state has been active.

        Args:
            context: State context with timestamp

        Returns:
            Duration in seconds
        """
        return time.time() - context.timestamp

    @staticmethod
    def merge_state_metadata(
        existing: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Merge state metadata dictionaries.

        Args:
            existing: Existing metadata
            new: New metadata to merge

        Returns:
            Merged metadata dictionary
        """
        merged = existing.copy()
        merged.update(new)
        return merged

    @staticmethod
    def sanitize_state_data(state_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize state data by removing invalid or dangerous values.

        Args:
            state_data: State data to sanitize

        Returns:
            Sanitized state data
        """
        sanitized = {}

        for key, value in state_data.items():
            # Skip private attributes
            if key.startswith("_"):
                continue

            # Handle different value types
            if isinstance(value, dict):
                sanitized[key] = StateUtils.sanitize_state_data(value)
            elif isinstance(value, (list, tuple)):
                sanitized[key] = [
                    (
                        StateUtils.sanitize_state_data(item)
                        if isinstance(item, dict)
                        else item
                    )
                    for item in value
                ]
            elif isinstance(value, (str, int, float, bool)) or value is None:
                sanitized[key] = value
            else:
                # Convert complex objects to string representation
                sanitized[key] = str(value)

        return sanitized

    @staticmethod
    def generate_state_id() -> str:
        """
        Generate a unique state ID.

        Returns:
            Unique state identifier
        """
        return str(uuid.uuid4())

    @staticmethod
    def format_state_summary(state_data: GameStateData) -> str:
        """
        Format a human-readable state summary.

        Args:
            state_data: State data to summarize

        Returns:
            Formatted state summary
        """
        summary_lines = [
            f"Current State: {state_data.current_state.value}",
            f"Characters: {len(state_data.characters)}",
            f"Completed Puzzles: {len(state_data.completed_puzzles)}",
            f"Unlocked Zones: {len(state_data.unlocked_zones)}",
            f"Total Play Time: {state_data.total_play_time:.1f}s",
            f"Save Count: {state_data.save_count}",
            f"Version: {state_data.version}",
        ]

        if state_data.active_character:
            summary_lines.append(f"Active Character: {state_data.active_character}")

        if state_data.current_zone:
            summary_lines.append(f"Current Zone: {state_data.current_zone}")

        return "\n".join(summary_lines)

    @staticmethod
    def compare_state_versions(version1: str, version2: str) -> int:
        """
        Compare two version strings.

        Args:
            version1: First version string
            version2: Second version string

        Returns:
            -1 if version1 < version2, 0 if equal, 1 if version1 > version2
        """

        def parse_version(version: str) -> List[int]:
            return [int(x) for x in version.split(".")]

        try:
            v1_parts = parse_version(version1)
            v2_parts = parse_version(version2)

            # Pad shorter version with zeros
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_len - len(v1_parts)))
            v2_parts.extend([0] * (max_len - len(v2_parts)))

            for v1, v2 in zip(v1_parts, v2_parts):
                if v1 < v2:
                    return -1
                elif v1 > v2:
                    return 1

            return 0

        except ValueError:
            # Fallback to string comparison
            if version1 < version2:
                return -1
            elif version1 > version2:
                return 1
            else:
                return 0

    @staticmethod
    def is_compatible_version(state_version: str, game_version: str) -> bool:
        """
        Check if state version is compatible with game version.

        Args:
            state_version: Version of the state data
            game_version: Current game version

        Returns:
            True if compatible, False otherwise
        """
        # For now, require exact major.minor version match
        try:
            state_parts = state_version.split(".")
            game_parts = game_version.split(".")

            # Compare major and minor versions
            return (
                len(state_parts) >= 2
                and len(game_parts) >= 2
                and state_parts[0] == game_parts[0]
                and state_parts[1] == game_parts[1]
            )
        except (IndexError, ValueError):
            return False

    @staticmethod
    def get_state_size_estimate(state_data: GameStateData) -> int:
        """
        Estimate the size of state data in bytes.

        Args:
            state_data: State data to estimate

        Returns:
            Estimated size in bytes
        """
        import sys

        # Get approximate size using sys.getsizeof recursively
        def get_size(obj: Any) -> int:
            size = sys.getsizeof(obj)

            if isinstance(obj, dict):
                size += sum(get_size(k) + get_size(v) for k, v in obj.items())
            elif isinstance(obj, (list, tuple)):
                size += sum(get_size(item) for item in obj)
            elif hasattr(obj, "__dict__"):
                size += get_size(obj.__dict__)

            return size

        return get_size(state_data)
