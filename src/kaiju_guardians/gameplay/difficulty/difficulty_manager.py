"""
Difficulty Accessibility System - Cognitive Accessibility (Phase 3.3)

Flexible difficulty options enabling game completability for ages 8+:
- Story Mode: Minimal challenge, focus on narrative
- Normal Mode: Balanced experience
- Challenge Mode: For experienced players
- Custom difficulty: Granular adjustments

Parameters include:
- Damage taken multiplier
- Enemy aggression levels
- Puzzle time limits
- Checkpoint frequency
- Hint availability
- Combat timing windows
- Assist features

Target Audience: Ages 8-15
Success Criteria: Game completable by ages 8+ on Story Mode

WCAG Compliance:
- 1.3.1 Info and Relationships (Level A)
- 1.4.1 Use of Color (Level A) - Difficulty not conveyed by color alone
- 3.2.2 On Input (Level A) - Difficulty changes apply predictably
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


# =============================================================================
# Enums and Constants
# =============================================================================


class DifficultyLevel(Enum):
    """Predefined difficulty levels."""

    STORY = "story"  # Minimal challenge, narrative focus (ages 8+)
    EASY = "easy"  # Reduced challenge (ages 10+)
    NORMAL = "normal"  # Balanced experience (ages 12+)
    HARD = "hard"  # Increased challenge
    CHALLENGE = "challenge"  # Maximum difficulty, for experts
    CUSTOM = "custom"  # Player-defined settings


class DifficultyCategory(Enum):
    """Categories of difficulty parameters."""

    COMBAT = "combat"  # Combat-related settings
    PUZZLES = "puzzles"  # Puzzle difficulty
    EXPLORATION = "exploration"  # Exploration/navigation
    TIMING = "timing"  # Time-based challenges
    RESOURCES = "resources"  # Health, items, etc.
    ASSISTANCE = "assistance"  # Help and guidance features


class DifficultyParameter(Enum):
    """Individual difficulty parameters that can be adjusted."""

    # Combat parameters
    DAMAGE_TAKEN_MULTIPLIER = "damage_taken_multiplier"
    DAMAGE_DEALT_MULTIPLIER = "damage_dealt_multiplier"
    ENEMY_HEALTH_MULTIPLIER = "enemy_health_multiplier"
    ENEMY_DAMAGE_MULTIPLIER = "enemy_damage_multiplier"
    ENEMY_AGGRESSION = "enemy_aggression"
    ENEMY_ATTACK_FREQUENCY = "enemy_attack_frequency"
    ENEMY_REACTION_TIME = "enemy_reaction_time"
    PARRY_TIMING_WINDOW = "parry_timing_window"
    DODGE_TIMING_WINDOW = "dodge_timing_window"
    COMBO_TIMING_WINDOW = "combo_timing_window"
    INVINCIBILITY_FRAMES = "invincibility_frames"

    # Puzzle parameters
    PUZZLE_TIME_LIMIT = "puzzle_time_limit"
    PUZZLE_HINT_DELAY = "puzzle_hint_delay"
    PUZZLE_AUTO_SOLVE_TIMER = "puzzle_auto_solve_timer"
    PUZZLE_COMPLEXITY = "puzzle_complexity"

    # Exploration parameters
    MAP_VISIBILITY = "map_visibility"
    WAYPOINT_VISIBILITY = "waypoint_visibility"
    SECRET_AREA_HINTS = "secret_area_hints"
    FALL_DAMAGE = "fall_damage"

    # Resource parameters
    HEALTH_REGENERATION = "health_regeneration"
    STARTING_HEALTH = "starting_health"
    MAX_HEALTH_BONUS = "max_health_bonus"
    RESOURCE_DROP_RATE = "resource_drop_rate"
    CHECKPOINT_FREQUENCY = "checkpoint_frequency"
    DEATH_PENALTY = "death_penalty"
    LIVES_COUNT = "lives_count"

    # Assistance parameters
    AIM_ASSIST = "aim_assist"
    AUTO_TARGET = "auto_target"
    INPUT_BUFFER_WINDOW = "input_buffer_window"
    TUTORIAL_HINTS = "tutorial_hints"
    OBJECTIVE_MARKERS = "objective_markers"
    COMBAT_PROMPTS = "combat_prompts"
    SKIP_DIFFICULT_SECTIONS = "skip_difficult_sections"


class DynamicDifficultyMode(Enum):
    """Dynamic difficulty adjustment modes."""

    DISABLED = "disabled"  # No automatic adjustment
    ASSIST = "assist"  # Only makes game easier when struggling
    FULL = "full"  # Adjusts both ways based on performance
    HIDDEN = "hidden"  # Adjusts silently without notifying player


class PerformanceMetric(Enum):
    """Metrics for dynamic difficulty assessment."""

    DEATHS_RECENT = "deaths_recent"  # Deaths in last N minutes
    RETRY_COUNT = "retry_count"  # Retries on current section
    DAMAGE_TAKEN_RATIO = "damage_taken_ratio"  # Damage taken vs dealt
    COMBAT_GRADE = "combat_grade"  # Combat performance grade
    PUZZLE_TIME_RATIO = "puzzle_time_ratio"  # Time vs expected
    HINT_USAGE = "hint_usage"  # Hints requested
    COMPLETION_TIME = "completion_time"  # Time to complete sections


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class ParameterConfig:
    """Configuration for a single difficulty parameter."""

    parameter: DifficultyParameter
    category: DifficultyCategory
    display_name: str
    description: str

    # Value bounds
    min_value: float
    max_value: float
    default_value: float
    step: float = 0.1

    # Display settings
    display_as_percentage: bool = False
    invert_display: bool = False  # Higher value = easier (show inverted)
    unit: str = ""

    # Preset values for each difficulty level
    story_value: float = 0
    easy_value: float = 0
    normal_value: float = 0
    hard_value: float = 0
    challenge_value: float = 0

    # Accessibility text
    accessibility_description: str = ""

    def get_value_for_level(self, level: DifficultyLevel) -> float:
        """Get the value for a specific difficulty level."""
        values = {
            DifficultyLevel.STORY: self.story_value,
            DifficultyLevel.EASY: self.easy_value,
            DifficultyLevel.NORMAL: self.normal_value,
            DifficultyLevel.HARD: self.hard_value,
            DifficultyLevel.CHALLENGE: self.challenge_value,
        }
        return values.get(level, self.default_value)

    def format_value(self, value: float) -> str:
        """Format value for display."""
        display_value = value
        if self.invert_display:
            display_value = self.max_value - value + self.min_value

        if self.display_as_percentage:
            return f"{display_value * 100:.0f}%"
        elif self.unit:
            return f"{display_value:.1f} {self.unit}"
        else:
            return f"{display_value:.2f}"


@dataclass
class CustomDifficultySettings:
    """Player's custom difficulty settings."""

    settings_id: str
    name: str = "Custom"
    description: str = "Custom difficulty settings"

    # Parameter values
    values: Dict[str, float] = field(default_factory=dict)

    # Metadata
    created_at: float = 0
    modified_at: float = 0
    based_on: Optional[DifficultyLevel] = None

    def __post_init__(self) -> None:
        """Initialize timestamps."""
        if self.created_at == 0:
            self.created_at = time.time()
        if self.modified_at == 0:
            self.modified_at = self.created_at

    def get_value(self, parameter: DifficultyParameter, default: float = 1.0) -> float:
        """Get a parameter value."""
        return self.values.get(parameter.value, default)

    def set_value(self, parameter: DifficultyParameter, value: float) -> None:
        """Set a parameter value."""
        self.values[parameter.value] = value
        self.modified_at = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "settings_id": self.settings_id,
            "name": self.name,
            "description": self.description,
            "values": self.values,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "based_on": self.based_on.value if self.based_on else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CustomDifficultySettings":
        """Deserialize from dictionary."""
        based_on = None
        if data.get("based_on"):
            based_on = DifficultyLevel(data["based_on"])

        return cls(
            settings_id=data["settings_id"],
            name=data.get("name", "Custom"),
            description=data.get("description", ""),
            values=data.get("values", {}),
            created_at=data.get("created_at", 0),
            modified_at=data.get("modified_at", 0),
            based_on=based_on,
        )


@dataclass
class DifficultyPreset:
    """A complete difficulty preset configuration."""

    level: DifficultyLevel
    name: str
    description: str
    short_description: str

    # Age recommendation
    min_age: int = 8
    recommended_for: str = ""

    # Player-facing text
    what_changes: List[str] = field(default_factory=list)
    accessibility_text: str = ""

    # Icon/visual
    icon: Optional[str] = None
    color: Tuple[int, int, int] = (255, 255, 255)


@dataclass
class DifficultyEvent:
    """Event emitted by the difficulty system."""

    event_type: str
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize event."""
        return {
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "details": self.details,
        }


@dataclass
class PerformanceSnapshot:
    """Snapshot of player performance for dynamic difficulty."""

    timestamp: float
    deaths: int = 0
    retries: int = 0
    damage_taken: float = 0
    damage_dealt: float = 0
    hints_used: int = 0
    sections_completed: int = 0
    average_section_time: float = 0

    def calculate_struggle_score(self) -> float:
        """Calculate how much player is struggling (0-1)."""
        score = 0.0

        # Deaths contribute heavily
        if self.deaths > 0:
            score += min(0.4, self.deaths * 0.1)

        # Retries indicate difficulty
        if self.retries > 2:
            score += min(0.3, (self.retries - 2) * 0.05)

        # Damage ratio
        if self.damage_dealt > 0:
            ratio = self.damage_taken / max(1, self.damage_dealt)
            if ratio > 1.5:
                score += min(0.2, (ratio - 1.5) * 0.1)

        # Hint usage
        if self.hints_used > 3:
            score += min(0.1, (self.hints_used - 3) * 0.02)

        return min(1.0, score)


# =============================================================================
# Difficulty Manager
# =============================================================================


class DifficultyManager:
    """
    Central manager for the difficulty accessibility system.

    Provides:
    - Preset difficulty levels (Story, Easy, Normal, Hard, Challenge)
    - Custom difficulty with granular parameter control
    - Dynamic difficulty adjustment based on player performance
    - Accessibility-focused features for younger players
    - Persistence for saving/loading difficulty settings
    - Event system for UI integration

    Target Audience: Ages 8-15
    Success Criteria: Game completable by ages 8+ on Story Mode
    """

    # Dynamic difficulty thresholds
    STRUGGLE_THRESHOLD = 0.6  # Above this, consider making easier
    EASE_THRESHOLD = 0.2  # Below this, consider making harder

    # Performance window (seconds)
    PERFORMANCE_WINDOW = 300  # 5 minutes

    def __init__(
        self,
        on_event: Optional[Callable[[DifficultyEvent], None]] = None,
        on_level_change: Optional[
            Callable[[DifficultyLevel, DifficultyLevel], None]
        ] = None,
        on_parameter_change: Optional[
            Callable[[DifficultyParameter, float, float], None]
        ] = None,
    ):
        """Initialize the difficulty manager."""
        self._on_event = on_event
        self._on_level_change = on_level_change
        self._on_parameter_change = on_parameter_change

        # Current settings
        self._current_level = DifficultyLevel.NORMAL
        self._custom_settings: Optional[CustomDifficultySettings] = None

        # Parameter configurations
        self._parameter_configs: Dict[DifficultyParameter, ParameterConfig] = {}
        self._initialize_parameter_configs()

        # Presets
        self._presets: Dict[DifficultyLevel, DifficultyPreset] = {}
        self._initialize_presets()

        # Saved custom settings
        self._saved_custom_settings: Dict[str, CustomDifficultySettings] = {}

        # Dynamic difficulty
        self._dynamic_mode = DynamicDifficultyMode.DISABLED
        self._performance_history: List[PerformanceSnapshot] = []
        self._current_performance = PerformanceSnapshot(timestamp=time.time())

        # Events
        self._events: List[DifficultyEvent] = []

        # Feature toggles
        self._assist_features_enabled = True
        self._accessibility_mode = False

        logger.info("DifficultyManager initialized")

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def current_level(self) -> DifficultyLevel:
        """Get current difficulty level."""
        return self._current_level

    @property
    def current_level_name(self) -> str:
        """Get current difficulty level display name."""
        if self._current_level == DifficultyLevel.CUSTOM:
            if self._custom_settings:
                return self._custom_settings.name
            return "Custom"
        preset = self._presets.get(self._current_level)
        return preset.name if preset else self._current_level.value.title()

    @property
    def is_custom(self) -> bool:
        """Check if using custom settings."""
        return self._current_level == DifficultyLevel.CUSTOM

    @property
    def dynamic_mode(self) -> DynamicDifficultyMode:
        """Get dynamic difficulty mode."""
        return self._dynamic_mode

    @dynamic_mode.setter
    def dynamic_mode(self, mode: DynamicDifficultyMode) -> None:
        """Set dynamic difficulty mode."""
        old_mode = self._dynamic_mode
        self._dynamic_mode = mode
        self._emit_event(
            "dynamic_mode_changed",
            {"old_mode": old_mode.value, "new_mode": mode.value},
        )
        logger.info(f"Dynamic difficulty mode set to: {mode.value}")

    @property
    def assist_features_enabled(self) -> bool:
        """Check if assist features are enabled."""
        return self._assist_features_enabled

    @assist_features_enabled.setter
    def assist_features_enabled(self, enabled: bool) -> None:
        """Enable or disable assist features."""
        self._assist_features_enabled = enabled
        self._emit_event("assist_features_toggled", {"enabled": enabled})

    @property
    def accessibility_mode(self) -> bool:
        """Check if accessibility mode is enabled."""
        return self._accessibility_mode

    @accessibility_mode.setter
    def accessibility_mode(self, enabled: bool) -> None:
        """Enable or disable accessibility mode."""
        self._accessibility_mode = enabled
        if enabled:
            # Enable all assistance features
            self._assist_features_enabled = True
        self._emit_event("accessibility_mode_toggled", {"enabled": enabled})

    # =========================================================================
    # Difficulty Level Management
    # =========================================================================

    def set_difficulty(self, level: DifficultyLevel) -> bool:
        """
        Set the difficulty level.

        Args:
            level: The difficulty level to set

        Returns:
            True if changed successfully
        """
        if level == self._current_level:
            return True

        old_level = self._current_level
        self._current_level = level

        if level != DifficultyLevel.CUSTOM:
            self._custom_settings = None

        self._emit_event(
            "difficulty_changed",
            {"old_level": old_level.value, "new_level": level.value},
        )

        if self._on_level_change:
            self._on_level_change(old_level, level)

        logger.info(f"Difficulty changed from {old_level.value} to {level.value}")
        return True

    def set_custom_difficulty(self, settings: CustomDifficultySettings) -> bool:
        """
        Set custom difficulty settings.

        Args:
            settings: The custom settings to apply

        Returns:
            True if applied successfully
        """
        old_level = self._current_level
        self._current_level = DifficultyLevel.CUSTOM
        self._custom_settings = settings

        self._emit_event(
            "custom_difficulty_applied",
            {
                "settings_id": settings.settings_id,
                "name": settings.name,
                "old_level": old_level.value,
            },
        )

        if self._on_level_change and old_level != DifficultyLevel.CUSTOM:
            self._on_level_change(old_level, DifficultyLevel.CUSTOM)

        logger.info(f"Applied custom difficulty: {settings.name}")
        return True

    def get_preset(self, level: DifficultyLevel) -> Optional[DifficultyPreset]:
        """Get the preset for a difficulty level."""
        return self._presets.get(level)

    def get_all_presets(self) -> List[DifficultyPreset]:
        """Get all difficulty presets."""
        return list(self._presets.values())

    def get_recommended_difficulty(self, player_age: int) -> DifficultyLevel:
        """
        Get recommended difficulty based on player age.

        Args:
            player_age: Player's age

        Returns:
            Recommended difficulty level
        """
        if player_age < 10:
            return DifficultyLevel.STORY
        elif player_age < 12:
            return DifficultyLevel.EASY
        elif player_age < 15:
            return DifficultyLevel.NORMAL
        else:
            return DifficultyLevel.NORMAL

    # =========================================================================
    # Parameter Management
    # =========================================================================

    def get_parameter_value(self, parameter: DifficultyParameter) -> float:
        """
        Get the current value of a difficulty parameter.

        Args:
            parameter: The parameter to get

        Returns:
            Current value of the parameter
        """
        config = self._parameter_configs.get(parameter)
        if not config:
            logger.warning(f"Unknown parameter: {parameter}")
            return 1.0

        if self._current_level == DifficultyLevel.CUSTOM and self._custom_settings:
            return self._custom_settings.get_value(parameter, config.default_value)

        return config.get_value_for_level(self._current_level)

    def set_parameter_value(self, parameter: DifficultyParameter, value: float) -> bool:
        """
        Set a specific parameter value (switches to custom mode).

        Args:
            parameter: The parameter to set
            value: The value to set

        Returns:
            True if set successfully
        """
        config = self._parameter_configs.get(parameter)
        if not config:
            logger.warning(f"Unknown parameter: {parameter}")
            return False

        # Clamp value to valid range
        value = max(config.min_value, min(config.max_value, value))

        # Switch to custom mode if not already
        if self._current_level != DifficultyLevel.CUSTOM:
            # Create custom settings based on current level
            self._custom_settings = self._create_custom_from_level(self._current_level)
            self._current_level = DifficultyLevel.CUSTOM

        old_value = self._custom_settings.get_value(parameter, config.default_value)
        self._custom_settings.set_value(parameter, value)

        self._emit_event(
            "parameter_changed",
            {
                "parameter": parameter.value,
                "old_value": old_value,
                "new_value": value,
            },
        )

        if self._on_parameter_change:
            self._on_parameter_change(parameter, old_value, value)

        return True

    def get_parameter_config(
        self, parameter: DifficultyParameter
    ) -> Optional[ParameterConfig]:
        """Get configuration for a parameter."""
        return self._parameter_configs.get(parameter)

    def get_parameters_by_category(
        self, category: DifficultyCategory
    ) -> List[ParameterConfig]:
        """Get all parameters in a category."""
        return [
            config
            for config in self._parameter_configs.values()
            if config.category == category
        ]

    def get_all_parameter_values(self) -> Dict[str, float]:
        """Get all current parameter values."""
        return {
            param.value: self.get_parameter_value(param)
            for param in DifficultyParameter
        }

    # =========================================================================
    # Custom Settings Management
    # =========================================================================

    def create_custom_settings(
        self,
        name: str = "Custom",
        description: str = "",
        based_on: Optional[DifficultyLevel] = None,
    ) -> CustomDifficultySettings:
        """
        Create new custom difficulty settings.

        Args:
            name: Name for the settings
            description: Description
            based_on: Level to base values on

        Returns:
            New CustomDifficultySettings instance
        """
        settings_id = f"custom_{int(time.time() * 1000)}"

        if based_on and based_on != DifficultyLevel.CUSTOM:
            settings = self._create_custom_from_level(based_on)
            settings.settings_id = settings_id
            settings.name = name
            settings.description = description
        else:
            settings = CustomDifficultySettings(
                settings_id=settings_id,
                name=name,
                description=description,
                based_on=based_on,
            )

        return settings

    def save_custom_settings(self, settings: CustomDifficultySettings) -> bool:
        """Save custom settings to the manager."""
        self._saved_custom_settings[settings.settings_id] = settings
        self._emit_event(
            "custom_settings_saved",
            {"settings_id": settings.settings_id, "name": settings.name},
        )
        return True

    def load_custom_settings(
        self, settings_id: str
    ) -> Optional[CustomDifficultySettings]:
        """Load saved custom settings by ID."""
        return self._saved_custom_settings.get(settings_id)

    def get_saved_custom_settings(self) -> List[CustomDifficultySettings]:
        """Get all saved custom settings."""
        return list(self._saved_custom_settings.values())

    def delete_custom_settings(self, settings_id: str) -> bool:
        """Delete saved custom settings."""
        if settings_id not in self._saved_custom_settings:
            return False
        del self._saved_custom_settings[settings_id]
        self._emit_event("custom_settings_deleted", {"settings_id": settings_id})
        return True

    def _create_custom_from_level(
        self, level: DifficultyLevel
    ) -> CustomDifficultySettings:
        """Create custom settings populated from a preset level."""
        settings = CustomDifficultySettings(
            settings_id=f"custom_{int(time.time() * 1000)}",
            name=f"Custom (from {level.value})",
            based_on=level,
        )

        for param, config in self._parameter_configs.items():
            settings.values[param.value] = config.get_value_for_level(level)

        return settings

    # =========================================================================
    # Dynamic Difficulty
    # =========================================================================

    def update_performance(
        self,
        deaths: int = 0,
        retries: int = 0,
        damage_taken: float = 0,
        damage_dealt: float = 0,
        hints_used: int = 0,
        section_completed: bool = False,
        section_time: float = 0,
    ) -> None:
        """
        Update performance metrics for dynamic difficulty.

        Args:
            deaths: Number of deaths to add
            retries: Number of retries to add
            damage_taken: Damage taken this period
            damage_dealt: Damage dealt this period
            hints_used: Hints used
            section_completed: Whether a section was completed
            section_time: Time to complete section
        """
        self._current_performance.deaths += deaths
        self._current_performance.retries += retries
        self._current_performance.damage_taken += damage_taken
        self._current_performance.damage_dealt += damage_dealt
        self._current_performance.hints_used += hints_used

        if section_completed:
            self._current_performance.sections_completed += 1
            # Update rolling average
            n = self._current_performance.sections_completed
            avg = self._current_performance.average_section_time
            self._current_performance.average_section_time = (
                avg * (n - 1) + section_time
            ) / n

        # Check if we should adjust difficulty
        if self._dynamic_mode != DynamicDifficultyMode.DISABLED:
            self._check_dynamic_adjustment()

    def _check_dynamic_adjustment(self) -> None:
        """Check if dynamic difficulty adjustment is needed."""
        struggle_score = self._current_performance.calculate_struggle_score()

        if self._dynamic_mode == DynamicDifficultyMode.ASSIST:
            # Only assist (make easier)
            if struggle_score > self.STRUGGLE_THRESHOLD:
                self._apply_dynamic_assist()
        elif self._dynamic_mode in (
            DynamicDifficultyMode.FULL,
            DynamicDifficultyMode.HIDDEN,
        ):
            # Full dynamic adjustment
            if struggle_score > self.STRUGGLE_THRESHOLD:
                self._apply_dynamic_assist()
            elif struggle_score < self.EASE_THRESHOLD:
                self._apply_dynamic_challenge()

    def _apply_dynamic_assist(self) -> None:
        """Apply dynamic assistance (make game easier)."""
        # Reduce damage taken
        current = self.get_parameter_value(DifficultyParameter.DAMAGE_TAKEN_MULTIPLIER)
        new_value = max(0.5, current - 0.1)

        if new_value != current:
            if self._dynamic_mode != DynamicDifficultyMode.HIDDEN:
                self._emit_event(
                    "dynamic_assist_applied",
                    {"parameter": "damage_taken_multiplier", "change": -0.1},
                )
            logger.info("Dynamic difficulty: reduced damage taken")

    def _apply_dynamic_challenge(self) -> None:
        """Apply dynamic challenge (make game harder)."""
        # Increase damage taken slightly
        current = self.get_parameter_value(DifficultyParameter.DAMAGE_TAKEN_MULTIPLIER)
        new_value = min(2.0, current + 0.05)

        if new_value != current:
            if self._dynamic_mode != DynamicDifficultyMode.HIDDEN:
                self._emit_event(
                    "dynamic_challenge_applied",
                    {"parameter": "damage_taken_multiplier", "change": 0.05},
                )
            logger.info("Dynamic difficulty: increased damage taken")

    def reset_performance_metrics(self) -> None:
        """Reset performance tracking metrics."""
        self._current_performance = PerformanceSnapshot(timestamp=time.time())
        self._performance_history.clear()

    def get_struggle_score(self) -> float:
        """Get current struggle score (0-1)."""
        return self._current_performance.calculate_struggle_score()

    # =========================================================================
    # Accessibility Features
    # =========================================================================

    def is_skip_enabled(self) -> bool:
        """Check if section skip feature is enabled."""
        if not self._assist_features_enabled:
            return False
        return (
            self.get_parameter_value(DifficultyParameter.SKIP_DIFFICULT_SECTIONS) > 0.5
        )

    def is_combat_prompts_enabled(self) -> bool:
        """Check if combat prompts are enabled."""
        return self.get_parameter_value(DifficultyParameter.COMBAT_PROMPTS) > 0.5

    def is_aim_assist_enabled(self) -> bool:
        """Check if aim assist is enabled."""
        return self.get_parameter_value(DifficultyParameter.AIM_ASSIST) > 0.5

    def is_auto_target_enabled(self) -> bool:
        """Check if auto-target is enabled."""
        return self.get_parameter_value(DifficultyParameter.AUTO_TARGET) > 0.5

    def get_parry_timing_window(self) -> float:
        """Get parry timing window in seconds."""
        return self.get_parameter_value(DifficultyParameter.PARRY_TIMING_WINDOW)

    def get_dodge_timing_window(self) -> float:
        """Get dodge timing window in seconds."""
        return self.get_parameter_value(DifficultyParameter.DODGE_TIMING_WINDOW)

    def get_input_buffer_window(self) -> float:
        """Get input buffer window in seconds."""
        return self.get_parameter_value(DifficultyParameter.INPUT_BUFFER_WINDOW)

    def get_puzzle_time_multiplier(self) -> float:
        """Get puzzle time limit multiplier."""
        return self.get_parameter_value(DifficultyParameter.PUZZLE_TIME_LIMIT)

    def get_checkpoint_frequency(self) -> float:
        """Get checkpoint frequency multiplier."""
        return self.get_parameter_value(DifficultyParameter.CHECKPOINT_FREQUENCY)

    def should_show_hints(self) -> bool:
        """Check if tutorial hints should be shown."""
        return self.get_parameter_value(DifficultyParameter.TUTORIAL_HINTS) > 0.5

    def should_show_waypoints(self) -> bool:
        """Check if objective waypoints should be shown."""
        return self.get_parameter_value(DifficultyParameter.WAYPOINT_VISIBILITY) > 0.5

    # =========================================================================
    # Persistence
    # =========================================================================

    def save_state(self) -> Dict[str, Any]:
        """Serialize difficulty state for persistence."""
        return {
            "current_level": self._current_level.value,
            "custom_settings": (
                self._custom_settings.to_dict() if self._custom_settings else None
            ),
            "saved_custom_settings": {
                k: v.to_dict() for k, v in self._saved_custom_settings.items()
            },
            "dynamic_mode": self._dynamic_mode.value,
            "assist_features_enabled": self._assist_features_enabled,
            "accessibility_mode": self._accessibility_mode,
        }

    def load_state(self, data: Dict[str, Any]) -> bool:
        """Load difficulty state from serialized data."""
        try:
            self._current_level = DifficultyLevel(data.get("current_level", "normal"))

            custom_data = data.get("custom_settings")
            if custom_data:
                self._custom_settings = CustomDifficultySettings.from_dict(custom_data)

            for k, v in data.get("saved_custom_settings", {}).items():
                self._saved_custom_settings[k] = CustomDifficultySettings.from_dict(v)

            self._dynamic_mode = DynamicDifficultyMode(
                data.get("dynamic_mode", "disabled")
            )
            self._assist_features_enabled = data.get("assist_features_enabled", True)
            self._accessibility_mode = data.get("accessibility_mode", False)

            logger.info(f"Loaded difficulty state: {self._current_level.value}")
            return True
        except Exception as e:
            logger.error(f"Failed to load difficulty state: {e}")
            return False

    def export_to_file(self, filepath: Path) -> bool:
        """Export difficulty settings to a file."""
        try:
            data = self.save_state()
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)
            logger.info(f"Exported difficulty settings to: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to export difficulty settings: {e}")
            return False

    def import_from_file(self, filepath: Path) -> bool:
        """Import difficulty settings from a file."""
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
            return self.load_state(data)
        except Exception as e:
            logger.error(f"Failed to import difficulty settings: {e}")
            return False

    # =========================================================================
    # Metrics and Info
    # =========================================================================

    def get_difficulty_info(self) -> Dict[str, Any]:
        """Get comprehensive difficulty information."""
        preset = self._presets.get(self._current_level)

        return {
            "level": self._current_level.value,
            "level_name": self.current_level_name,
            "preset": preset.to_dict() if preset else None,
            "is_custom": self.is_custom,
            "custom_settings": (
                self._custom_settings.to_dict() if self._custom_settings else None
            ),
            "dynamic_mode": self._dynamic_mode.value,
            "struggle_score": self.get_struggle_score(),
            "assist_features_enabled": self._assist_features_enabled,
            "accessibility_mode": self._accessibility_mode,
        }

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get history of difficulty events."""
        return [e.to_dict() for e in self._events]

    # =========================================================================
    # Private Methods
    # =========================================================================

    def _emit_event(
        self, event_type: str, details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Emit a difficulty event."""
        event = DifficultyEvent(
            event_type=event_type,
            timestamp=time.time(),
            details=details or {},
        )
        self._events.append(event)

        if self._on_event:
            self._on_event(event)

        logger.debug(f"Difficulty event: {event_type} - {details}")

    def _initialize_parameter_configs(self) -> None:
        """Initialize all parameter configurations."""
        # Combat parameters
        self._parameter_configs[DifficultyParameter.DAMAGE_TAKEN_MULTIPLIER] = (
            ParameterConfig(
                parameter=DifficultyParameter.DAMAGE_TAKEN_MULTIPLIER,
                category=DifficultyCategory.COMBAT,
                display_name="Damage Taken",
                description="How much damage you take from enemies",
                min_value=0.25,
                max_value=2.0,
                default_value=1.0,
                step=0.25,
                display_as_percentage=True,
                invert_display=True,
                story_value=0.25,
                easy_value=0.5,
                normal_value=1.0,
                hard_value=1.5,
                challenge_value=2.0,
                accessibility_description="Lower values mean less damage from enemies",
            )
        )

        self._parameter_configs[DifficultyParameter.DAMAGE_DEALT_MULTIPLIER] = (
            ParameterConfig(
                parameter=DifficultyParameter.DAMAGE_DEALT_MULTIPLIER,
                category=DifficultyCategory.COMBAT,
                display_name="Damage Dealt",
                description="How much damage you deal to enemies",
                min_value=0.5,
                max_value=3.0,
                default_value=1.0,
                step=0.25,
                display_as_percentage=True,
                story_value=2.5,
                easy_value=1.5,
                normal_value=1.0,
                hard_value=0.75,
                challenge_value=0.5,
                accessibility_description="Higher values mean more damage to enemies",
            )
        )

        self._parameter_configs[DifficultyParameter.ENEMY_HEALTH_MULTIPLIER] = (
            ParameterConfig(
                parameter=DifficultyParameter.ENEMY_HEALTH_MULTIPLIER,
                category=DifficultyCategory.COMBAT,
                display_name="Enemy Health",
                description="How much health enemies have",
                min_value=0.25,
                max_value=2.0,
                default_value=1.0,
                step=0.25,
                display_as_percentage=True,
                invert_display=True,
                story_value=0.5,
                easy_value=0.75,
                normal_value=1.0,
                hard_value=1.25,
                challenge_value=2.0,
                accessibility_description="Lower values mean enemies are defeated faster",
            )
        )

        self._parameter_configs[DifficultyParameter.ENEMY_AGGRESSION] = ParameterConfig(
            parameter=DifficultyParameter.ENEMY_AGGRESSION,
            category=DifficultyCategory.COMBAT,
            display_name="Enemy Aggression",
            description="How aggressively enemies attack",
            min_value=0.0,
            max_value=1.0,
            default_value=0.5,
            step=0.1,
            display_as_percentage=True,
            invert_display=True,
            story_value=0.2,
            easy_value=0.3,
            normal_value=0.5,
            hard_value=0.75,
            challenge_value=1.0,
            accessibility_description="Lower values mean enemies attack less often",
        )

        self._parameter_configs[DifficultyParameter.PARRY_TIMING_WINDOW] = (
            ParameterConfig(
                parameter=DifficultyParameter.PARRY_TIMING_WINDOW,
                category=DifficultyCategory.TIMING,
                display_name="Parry Window",
                description="Time window for successful parries",
                min_value=0.1,
                max_value=0.8,
                default_value=0.3,
                step=0.05,
                unit="sec",
                story_value=0.8,
                easy_value=0.5,
                normal_value=0.3,
                hard_value=0.2,
                challenge_value=0.1,
                accessibility_description="Larger windows make parrying easier",
            )
        )

        self._parameter_configs[DifficultyParameter.DODGE_TIMING_WINDOW] = (
            ParameterConfig(
                parameter=DifficultyParameter.DODGE_TIMING_WINDOW,
                category=DifficultyCategory.TIMING,
                display_name="Dodge Window",
                description="Time window for successful dodges",
                min_value=0.15,
                max_value=1.0,
                default_value=0.4,
                step=0.05,
                unit="sec",
                story_value=1.0,
                easy_value=0.6,
                normal_value=0.4,
                hard_value=0.25,
                challenge_value=0.15,
                accessibility_description="Larger windows make dodging easier",
            )
        )

        self._parameter_configs[DifficultyParameter.INVINCIBILITY_FRAMES] = (
            ParameterConfig(
                parameter=DifficultyParameter.INVINCIBILITY_FRAMES,
                category=DifficultyCategory.TIMING,
                display_name="Invincibility Frames",
                description="Duration of invincibility after being hit",
                min_value=0.0,
                max_value=2.0,
                default_value=0.5,
                step=0.1,
                unit="sec",
                story_value=2.0,
                easy_value=1.0,
                normal_value=0.5,
                hard_value=0.25,
                challenge_value=0.0,
                accessibility_description="Longer duration gives more recovery time",
            )
        )

        # Puzzle parameters
        self._parameter_configs[DifficultyParameter.PUZZLE_TIME_LIMIT] = (
            ParameterConfig(
                parameter=DifficultyParameter.PUZZLE_TIME_LIMIT,
                category=DifficultyCategory.PUZZLES,
                display_name="Puzzle Time",
                description="Time limit multiplier for puzzles",
                min_value=0.0,
                max_value=3.0,
                default_value=1.0,
                step=0.5,
                display_as_percentage=True,
                story_value=0.0,  # No time limit
                easy_value=2.0,
                normal_value=1.0,
                hard_value=0.75,
                challenge_value=0.5,
                accessibility_description="0% removes time limits, higher gives more time",
            )
        )

        self._parameter_configs[DifficultyParameter.PUZZLE_HINT_DELAY] = (
            ParameterConfig(
                parameter=DifficultyParameter.PUZZLE_HINT_DELAY,
                category=DifficultyCategory.PUZZLES,
                display_name="Hint Delay",
                description="Seconds before hints appear",
                min_value=0.0,
                max_value=120.0,
                default_value=30.0,
                step=10.0,
                unit="sec",
                story_value=5.0,
                easy_value=15.0,
                normal_value=30.0,
                hard_value=60.0,
                challenge_value=120.0,
                accessibility_description="Shorter delay shows hints sooner",
            )
        )

        # Resource parameters
        self._parameter_configs[DifficultyParameter.HEALTH_REGENERATION] = (
            ParameterConfig(
                parameter=DifficultyParameter.HEALTH_REGENERATION,
                category=DifficultyCategory.RESOURCES,
                display_name="Health Regen",
                description="Rate of passive health regeneration",
                min_value=0.0,
                max_value=1.0,
                default_value=0.0,
                step=0.1,
                display_as_percentage=True,
                story_value=0.5,
                easy_value=0.2,
                normal_value=0.0,
                hard_value=0.0,
                challenge_value=0.0,
                accessibility_description="Higher values restore health over time",
            )
        )

        self._parameter_configs[DifficultyParameter.CHECKPOINT_FREQUENCY] = (
            ParameterConfig(
                parameter=DifficultyParameter.CHECKPOINT_FREQUENCY,
                category=DifficultyCategory.RESOURCES,
                display_name="Checkpoints",
                description="Frequency of automatic checkpoints",
                min_value=0.5,
                max_value=3.0,
                default_value=1.0,
                step=0.5,
                display_as_percentage=True,
                story_value=3.0,
                easy_value=2.0,
                normal_value=1.0,
                hard_value=0.75,
                challenge_value=0.5,
                accessibility_description="Higher values mean more frequent checkpoints",
            )
        )

        self._parameter_configs[DifficultyParameter.RESOURCE_DROP_RATE] = (
            ParameterConfig(
                parameter=DifficultyParameter.RESOURCE_DROP_RATE,
                category=DifficultyCategory.RESOURCES,
                display_name="Resource Drops",
                description="Rate of health/item drops from enemies",
                min_value=0.25,
                max_value=3.0,
                default_value=1.0,
                step=0.25,
                display_as_percentage=True,
                story_value=2.5,
                easy_value=1.5,
                normal_value=1.0,
                hard_value=0.75,
                challenge_value=0.5,
                accessibility_description="Higher values mean more drops",
            )
        )

        # Assistance parameters
        self._parameter_configs[DifficultyParameter.AIM_ASSIST] = ParameterConfig(
            parameter=DifficultyParameter.AIM_ASSIST,
            category=DifficultyCategory.ASSISTANCE,
            display_name="Aim Assist",
            description="Automatic aiming assistance",
            min_value=0.0,
            max_value=1.0,
            default_value=0.5,
            step=0.25,
            display_as_percentage=True,
            story_value=1.0,
            easy_value=0.75,
            normal_value=0.5,
            hard_value=0.25,
            challenge_value=0.0,
            accessibility_description="Higher values provide more aiming help",
        )

        self._parameter_configs[DifficultyParameter.AUTO_TARGET] = ParameterConfig(
            parameter=DifficultyParameter.AUTO_TARGET,
            category=DifficultyCategory.ASSISTANCE,
            display_name="Auto Target",
            description="Automatically target nearest enemy",
            min_value=0.0,
            max_value=1.0,
            default_value=0.0,
            step=1.0,
            story_value=1.0,
            easy_value=1.0,
            normal_value=0.0,
            hard_value=0.0,
            challenge_value=0.0,
            accessibility_description="When enabled, automatically selects targets",
        )

        self._parameter_configs[DifficultyParameter.TUTORIAL_HINTS] = ParameterConfig(
            parameter=DifficultyParameter.TUTORIAL_HINTS,
            category=DifficultyCategory.ASSISTANCE,
            display_name="Tutorial Hints",
            description="Show tutorial hints and reminders",
            min_value=0.0,
            max_value=1.0,
            default_value=1.0,
            step=1.0,
            story_value=1.0,
            easy_value=1.0,
            normal_value=1.0,
            hard_value=0.0,
            challenge_value=0.0,
            accessibility_description="When enabled, shows helpful hints",
        )

        self._parameter_configs[DifficultyParameter.COMBAT_PROMPTS] = ParameterConfig(
            parameter=DifficultyParameter.COMBAT_PROMPTS,
            category=DifficultyCategory.ASSISTANCE,
            display_name="Combat Prompts",
            description="Show prompts for dodging and parrying",
            min_value=0.0,
            max_value=1.0,
            default_value=0.5,
            step=0.5,
            story_value=1.0,
            easy_value=1.0,
            normal_value=0.5,
            hard_value=0.0,
            challenge_value=0.0,
            accessibility_description="Shows on-screen prompts during combat",
        )

        self._parameter_configs[DifficultyParameter.WAYPOINT_VISIBILITY] = (
            ParameterConfig(
                parameter=DifficultyParameter.WAYPOINT_VISIBILITY,
                category=DifficultyCategory.ASSISTANCE,
                display_name="Waypoints",
                description="Show navigation waypoints",
                min_value=0.0,
                max_value=1.0,
                default_value=1.0,
                step=1.0,
                story_value=1.0,
                easy_value=1.0,
                normal_value=1.0,
                hard_value=0.5,
                challenge_value=0.0,
                accessibility_description="When enabled, shows objective markers",
            )
        )

        self._parameter_configs[DifficultyParameter.SKIP_DIFFICULT_SECTIONS] = (
            ParameterConfig(
                parameter=DifficultyParameter.SKIP_DIFFICULT_SECTIONS,
                category=DifficultyCategory.ASSISTANCE,
                display_name="Skip Option",
                description="Option to skip difficult sections after retries",
                min_value=0.0,
                max_value=1.0,
                default_value=0.0,
                step=1.0,
                story_value=1.0,
                easy_value=1.0,
                normal_value=0.0,
                hard_value=0.0,
                challenge_value=0.0,
                accessibility_description="When enabled, can skip after multiple failures",
            )
        )

        self._parameter_configs[DifficultyParameter.INPUT_BUFFER_WINDOW] = (
            ParameterConfig(
                parameter=DifficultyParameter.INPUT_BUFFER_WINDOW,
                category=DifficultyCategory.TIMING,
                display_name="Input Buffer",
                description="Time window for buffering inputs",
                min_value=0.05,
                max_value=0.5,
                default_value=0.15,
                step=0.05,
                unit="sec",
                story_value=0.5,
                easy_value=0.3,
                normal_value=0.15,
                hard_value=0.1,
                challenge_value=0.05,
                accessibility_description="Larger windows make inputs more forgiving",
            )
        )

    def _initialize_presets(self) -> None:
        """Initialize difficulty presets."""
        self._presets[DifficultyLevel.STORY] = DifficultyPreset(
            level=DifficultyLevel.STORY,
            name="Story Mode",
            description=(
                "Experience the full adventure with minimal challenge. "
                "Perfect for enjoying the story and exploring at your own pace."
            ),
            short_description="Focus on story and exploration",
            min_age=8,
            recommended_for="New players, younger players, story-focused players",
            what_changes=[
                "Enemies deal much less damage",
                "Your attacks are stronger",
                "No time limits on puzzles",
                "More checkpoints and health drops",
                "Skip option for difficult sections",
                "Full aim assist and auto-targeting",
            ],
            accessibility_text=(
                "Story Mode is designed for players who want to focus on the "
                "narrative without worrying about combat difficulty."
            ),
            icon="story_icon",
            color=(100, 200, 255),
        )

        self._presets[DifficultyLevel.EASY] = DifficultyPreset(
            level=DifficultyLevel.EASY,
            name="Easy",
            description=(
                "A gentler challenge that's still engaging. "
                "Good for learning the game mechanics."
            ),
            short_description="Relaxed difficulty with some challenge",
            min_age=10,
            recommended_for="Casual players, those new to action games",
            what_changes=[
                "Reduced damage from enemies",
                "Extended timing windows",
                "More generous puzzle time limits",
                "Frequent checkpoints",
                "Aim assist enabled",
            ],
            accessibility_text=(
                "Easy mode provides a balanced experience with "
                "reduced difficulty for more casual play."
            ),
            icon="easy_icon",
            color=(100, 255, 150),
        )

        self._presets[DifficultyLevel.NORMAL] = DifficultyPreset(
            level=DifficultyLevel.NORMAL,
            name="Normal",
            description=(
                "The intended experience with balanced challenge. "
                "Rewards skill while remaining accessible."
            ),
            short_description="Balanced challenge for most players",
            min_age=12,
            recommended_for="Most players",
            what_changes=[
                "Standard enemy damage and health",
                "Standard timing windows",
                "Regular checkpoint frequency",
                "Moderate aim assist",
            ],
            accessibility_text=(
                "Normal mode provides the standard game experience "
                "as designed by the developers."
            ),
            icon="normal_icon",
            color=(255, 200, 100),
        )

        self._presets[DifficultyLevel.HARD] = DifficultyPreset(
            level=DifficultyLevel.HARD,
            name="Hard",
            description=(
                "A significant challenge for experienced players. "
                "Requires mastery of game mechanics."
            ),
            short_description="Demanding challenge for skilled players",
            min_age=14,
            recommended_for="Experienced action game players",
            what_changes=[
                "Increased enemy damage and aggression",
                "Tighter timing windows",
                "Reduced checkpoints",
                "No aim assist",
                "Limited hint availability",
            ],
            accessibility_text=(
                "Hard mode significantly increases difficulty "
                "and is recommended for experienced players."
            ),
            icon="hard_icon",
            color=(255, 150, 100),
        )

        self._presets[DifficultyLevel.CHALLENGE] = DifficultyPreset(
            level=DifficultyLevel.CHALLENGE,
            name="Challenge",
            description=(
                "Maximum difficulty for players seeking the ultimate test. "
                "Only for those who have mastered the game."
            ),
            short_description="Ultimate challenge for experts",
            min_age=16,
            recommended_for="Expert players seeking maximum challenge",
            what_changes=[
                "Maximum enemy damage and aggression",
                "Minimal timing windows",
                "Very few checkpoints",
                "No assists or hints",
                "Higher enemy health",
            ],
            accessibility_text=(
                "Challenge mode is extremely difficult and "
                "is intended for players who want the maximum challenge."
            ),
            icon="challenge_icon",
            color=(255, 100, 100),
        )

        self._presets[DifficultyLevel.CUSTOM] = DifficultyPreset(
            level=DifficultyLevel.CUSTOM,
            name="Custom",
            description="Create your own difficulty with individual settings.",
            short_description="Customize individual settings",
            min_age=8,
            recommended_for="Players who want fine-grained control",
            what_changes=["All settings adjustable to your preference"],
            accessibility_text="Custom mode allows you to adjust each setting individually.",
            icon="custom_icon",
            color=(200, 200, 200),
        )


# =============================================================================
# Factory Functions
# =============================================================================


def create_default_manager() -> DifficultyManager:
    """Create a DifficultyManager with default settings."""
    return DifficultyManager()


def create_story_mode_manager() -> DifficultyManager:
    """Create a DifficultyManager preset to Story Mode."""
    manager = DifficultyManager()
    manager.set_difficulty(DifficultyLevel.STORY)
    manager.accessibility_mode = True
    return manager


def create_accessibility_focused_settings() -> CustomDifficultySettings:
    """Create custom settings optimized for accessibility."""
    settings = CustomDifficultySettings(
        settings_id="accessibility_preset",
        name="Accessibility Focus",
        description="Maximum accessibility options enabled",
    )

    # Set all assistance options to maximum
    settings.values = {
        DifficultyParameter.DAMAGE_TAKEN_MULTIPLIER.value: 0.25,
        DifficultyParameter.DAMAGE_DEALT_MULTIPLIER.value: 2.5,
        DifficultyParameter.ENEMY_HEALTH_MULTIPLIER.value: 0.5,
        DifficultyParameter.ENEMY_AGGRESSION.value: 0.2,
        DifficultyParameter.PARRY_TIMING_WINDOW.value: 0.8,
        DifficultyParameter.DODGE_TIMING_WINDOW.value: 1.0,
        DifficultyParameter.INVINCIBILITY_FRAMES.value: 2.0,
        DifficultyParameter.PUZZLE_TIME_LIMIT.value: 0.0,  # No time limit
        DifficultyParameter.PUZZLE_HINT_DELAY.value: 5.0,
        DifficultyParameter.HEALTH_REGENERATION.value: 0.5,
        DifficultyParameter.CHECKPOINT_FREQUENCY.value: 3.0,
        DifficultyParameter.RESOURCE_DROP_RATE.value: 2.5,
        DifficultyParameter.AIM_ASSIST.value: 1.0,
        DifficultyParameter.AUTO_TARGET.value: 1.0,
        DifficultyParameter.TUTORIAL_HINTS.value: 1.0,
        DifficultyParameter.COMBAT_PROMPTS.value: 1.0,
        DifficultyParameter.WAYPOINT_VISIBILITY.value: 1.0,
        DifficultyParameter.SKIP_DIFFICULT_SECTIONS.value: 1.0,
        DifficultyParameter.INPUT_BUFFER_WINDOW.value: 0.5,
    }

    return settings
