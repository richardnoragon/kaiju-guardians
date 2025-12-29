"""
Base Settings Panel

Abstract base class for all settings panels providing:
- Consistent layout structure
- Setting change tracking with dirty state
- Apply/Reset/Cancel functionality
- Accessibility focus management
- Telemetry integration
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Optional

import pygame
import pygame_gui
from pygame_gui.elements import UIButton, UILabel, UIPanel

logger = logging.getLogger(__name__)


class SettingType(Enum):
    """Types of settings controls."""

    TOGGLE = auto()  # Boolean on/off
    SLIDER = auto()  # Numeric range with step
    DROPDOWN = auto()  # Selection from list
    KEYBIND = auto()  # Key binding capture
    COLOR = auto()  # Color picker
    TEXT_INPUT = auto()  # Text field


@dataclass
class SettingConfig:
    """Configuration for a single setting."""

    key: str  # Unique setting key
    label: str  # Display label
    setting_type: SettingType  # Type of control
    default_value: Any  # Default value
    description: str = ""  # Help text / tooltip
    category: str = ""  # Sub-category grouping

    # Type-specific options
    min_value: float = 0.0  # For SLIDER
    max_value: float = 100.0  # For SLIDER
    step: float = 1.0  # For SLIDER
    options: list[str] = field(default_factory=list)  # For DROPDOWN

    # Validation
    validator: Optional[Callable[[Any], bool]] = None
    requires_restart: bool = False  # Show restart warning

    # Accessibility
    accessibility_label: str = ""  # Screen reader label
    announcement: str = ""  # Change announcement


@dataclass
class SettingState:
    """Runtime state for a setting."""

    config: SettingConfig
    current_value: Any
    original_value: Any
    is_dirty: bool = False
    is_valid: bool = True
    validation_message: str = ""

    def mark_dirty(self, new_value: Any) -> None:
        """Mark setting as changed."""
        self.current_value = new_value
        self.is_dirty = self.current_value != self.original_value

        # Validate if validator exists
        if self.config.validator:
            self.is_valid = self.config.validator(new_value)
            if not self.is_valid:
                self.validation_message = f"Invalid value for {self.config.label}"
        else:
            self.is_valid = True
            self.validation_message = ""

    def apply(self) -> None:
        """Apply current value as new original."""
        self.original_value = self.current_value
        self.is_dirty = False

    def reset(self) -> None:
        """Reset to original value."""
        self.current_value = self.original_value
        self.is_dirty = False

    def reset_to_default(self) -> None:
        """Reset to default value."""
        self.current_value = self.config.default_value
        self.is_dirty = self.current_value != self.original_value


class BaseSettingsPanel(ABC):
    """
    Abstract base class for settings panels.

    Provides consistent structure for all settings categories with:
    - Setting registration and management
    - Dirty state tracking
    - Apply/Reset functionality
    - Focus navigation support
    - Accessibility integration
    """

    # Design system constants
    PANEL_PADDING = 24
    SECTION_SPACING = 32
    SETTING_HEIGHT = 48
    SETTING_SPACING = 16
    LABEL_WIDTH = 250
    CONTROL_WIDTH = 280
    DESCRIPTION_HEIGHT = 20

    # Colors from design system (fallback values - prefer theme.get_color() at runtime)
    # These are used when theme is unavailable. Map to theme colors:
    # BACKGROUND_COLOR -> theme.get_color("background")
    # SECTION_HEADER_COLOR -> theme.get_color("text")
    # LABEL_COLOR -> theme.get_color("text") with lighter variant
    # DESCRIPTION_COLOR -> theme.get_color("border")
    # FOCUS_COLOR -> theme.get_color("accent")
    # ERROR_COLOR -> theme.get_color("error")
    # WARNING_COLOR -> theme.get_color("warning")
    BACKGROUND_COLOR = pygame.Color("#1A1A2E")
    SECTION_HEADER_COLOR = pygame.Color("#E8E8E8")
    LABEL_COLOR = pygame.Color("#B8B8B8")
    DESCRIPTION_COLOR = pygame.Color("#888888")
    FOCUS_COLOR = pygame.Color("#F0B428")
    ERROR_COLOR = pygame.Color("#FF4D4D")
    WARNING_COLOR = pygame.Color("#FFB84D")

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
    ):
        """
        Initialize base settings panel.

        Args:
            rect: Panel dimensions and position
            manager: pygame_gui UI manager
            container: Parent container panel
            visible: Initial visibility state
        """
        self.rect = rect
        self.manager = manager
        self.container = container

        # Settings state
        self._settings: dict[str, SettingState] = {}
        self._setting_order: list[str] = []
        self._sections: dict[str, list[str]] = {}

        # UI elements
        self._panel: Optional[UIPanel] = None
        self._elements: dict[str, Any] = {}
        self._section_labels: list[UILabel] = []

        # Focus management
        self._focusable_elements: list[str] = []
        self._focus_index = 0
        self._has_focus = False

        # State
        self._is_visible = visible
        self._pending_changes: list[tuple[str, Any, Any]] = []  # (key, old, new)

        # Create panel
        self._create_panel()

        if not visible:
            self.hide()

    @property
    @abstractmethod
    def category_name(self) -> str:
        """Return the category name for this panel."""
        pass

    @property
    @abstractmethod
    def category_icon(self) -> str:
        """Return icon identifier for this category."""
        pass

    @abstractmethod
    def _register_settings(self) -> None:
        """Register all settings for this panel. Override in subclasses."""
        pass

    @abstractmethod
    def _create_setting_controls(self) -> None:
        """Create UI controls for all settings. Override in subclasses."""
        pass

    @abstractmethod
    def _load_current_values(self) -> dict[str, Any]:
        """Load current values from settings manager. Override in subclasses."""
        pass

    @abstractmethod
    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save values to settings manager. Override in subclasses."""
        pass

    def _create_panel(self) -> None:
        """Create the main panel and initialize settings."""
        self._panel = UIPanel(
            relative_rect=self.rect,
            manager=self.manager,
            container=self.container,
        )

        # Register settings first
        self._register_settings()

        # Load current values
        current_values = self._load_current_values()
        for key, state in self._settings.items():
            if key in current_values:
                state.current_value = current_values[key]
                state.original_value = current_values[key]

        # Create controls
        self._create_setting_controls()

        # Set up focus order
        self._setup_focus_order()

    def register_setting(
        self,
        config: SettingConfig,
        section: str = "General",
    ) -> None:
        """
        Register a setting with this panel.

        Args:
            config: Setting configuration
            section: Section to group this setting under
        """
        state = SettingState(
            config=config,
            current_value=config.default_value,
            original_value=config.default_value,
        )
        self._settings[config.key] = state
        self._setting_order.append(config.key)

        # Group by section
        if section not in self._sections:
            self._sections[section] = []
        self._sections[section].append(config.key)

    def get_setting_value(self, key: str) -> Any:
        """Get current value for a setting."""
        if key in self._settings:
            return self._settings[key].current_value
        return None

    def set_setting_value(self, key: str, value: Any) -> None:
        """Set value for a setting."""
        if key in self._settings:
            old_value = self._settings[key].current_value
            self._settings[key].mark_dirty(value)
            self._pending_changes.append((key, old_value, value))
            self._on_setting_changed(key, old_value, value)

    def _on_setting_changed(self, key: str, old_value: Any, new_value: Any) -> None:
        """Called when a setting value changes. Override for custom behavior."""
        logger.debug(f"Setting changed: {key} = {old_value} -> {new_value}")

    @property
    def is_dirty(self) -> bool:
        """Check if any settings have been changed."""
        return any(s.is_dirty for s in self._settings.values())

    @property
    def has_validation_errors(self) -> bool:
        """Check if any settings have validation errors."""
        return any(not s.is_valid for s in self._settings.values())

    @property
    def requires_restart(self) -> bool:
        """Check if any changed settings require restart."""
        return any(
            s.is_dirty and s.config.requires_restart for s in self._settings.values()
        )

    def get_dirty_settings(self) -> dict[str, tuple[Any, Any]]:
        """Get all dirty settings with old and new values."""
        return {
            key: (state.original_value, state.current_value)
            for key, state in self._settings.items()
            if state.is_dirty
        }

    def apply_changes(self) -> bool:
        """
        Apply all pending changes.

        Returns:
            True if changes were applied successfully
        """
        if not self.is_dirty:
            return True

        if self.has_validation_errors:
            logger.warning("Cannot apply changes with validation errors")
            return False

        # Collect values to save
        values_to_save = {
            key: state.current_value
            for key, state in self._settings.items()
            if state.is_dirty
        }

        # Save to settings manager
        if self._save_values(values_to_save):
            # Mark all as applied
            for state in self._settings.values():
                state.apply()
            self._pending_changes.clear()
            logger.info(f"Applied {len(values_to_save)} setting changes")
            return True
        else:
            logger.error("Failed to save settings")
            return False

    def revert_changes(self) -> None:
        """Revert all pending changes to original values."""
        for state in self._settings.values():
            state.reset()
        self._pending_changes.clear()
        self._refresh_controls()

    def reset_to_defaults(self) -> None:
        """Reset all settings to default values."""
        for state in self._settings.values():
            state.reset_to_default()
        self._refresh_controls()

    def _refresh_controls(self) -> None:
        """Refresh UI controls to reflect current values."""
        # Override in subclasses to update specific controls
        pass

    def _setup_focus_order(self) -> None:
        """Set up keyboard focus navigation order."""
        self._focusable_elements = []
        for section_keys in self._sections.values():
            for key in section_keys:
                if key in self._elements:
                    self._focusable_elements.append(key)

    def focus_next(self) -> bool:
        """Move focus to next element. Returns True if wrapped."""
        if not self._focusable_elements:
            return False

        self._focus_index = (self._focus_index + 1) % len(self._focusable_elements)
        self._update_focus()
        return self._focus_index == 0

    def focus_previous(self) -> bool:
        """Move focus to previous element. Returns True if wrapped."""
        if not self._focusable_elements:
            return False

        self._focus_index = (self._focus_index - 1) % len(self._focusable_elements)
        self._update_focus()
        return self._focus_index == len(self._focusable_elements) - 1

    def _update_focus(self) -> None:
        """Update visual focus state."""
        # Override in subclasses to update focus visuals
        pass

    def set_focus(self, has_focus: bool) -> None:
        """Set whether this panel has keyboard focus."""
        self._has_focus = has_focus
        if has_focus and self._focusable_elements:
            self._focus_index = 0
            self._update_focus()

    def show(self) -> None:
        """Show the panel."""
        if self._panel:
            self._panel.show()
        self._is_visible = True

    def hide(self) -> None:
        """Hide the panel."""
        if self._panel:
            self._panel.hide()
        self._is_visible = False

    @property
    def is_visible(self) -> bool:
        """Check if panel is visible."""
        return self._is_visible

    def process_event(self, event: pygame.event.Event) -> bool:
        """
        Process input events.

        Args:
            event: pygame event to process

        Returns:
            True if event was consumed
        """
        if not self._is_visible or not self._has_focus:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN:
                self.focus_next()
                return True
            elif event.key == pygame.K_UP:
                self.focus_previous()
                return True

        return False

    def update(self, time_delta: float) -> None:
        """Update panel state."""
        pass

    def cleanup(self) -> None:
        """Clean up resources."""
        if self._panel:
            self._panel.kill()
        self._elements.clear()
        self._settings.clear()

    def create_section_header(
        self,
        text: str,
        y_position: int,
    ) -> tuple[UILabel, int]:
        """
        Create a section header label.

        Args:
            text: Section header text
            y_position: Y position for header

        Returns:
            Tuple of (label element, new y position after header)
        """
        header = UILabel(
            relative_rect=pygame.Rect(
                self.PANEL_PADDING,
                y_position,
                self.rect.width - self.PANEL_PADDING * 2,
                32,
            ),
            text=text.upper(),
            manager=self.manager,
            container=self._panel,
        )
        self._section_labels.append(header)

        return header, y_position + 32 + self.SETTING_SPACING

    def create_setting_row(
        self,
        key: str,
        y_position: int,
        include_description: bool = True,
    ) -> tuple[UILabel, int]:
        """
        Create a label for a setting row.

        Args:
            key: Setting key
            y_position: Y position for row
            include_description: Whether to include description text

        Returns:
            Tuple of (label element, new y position after row)
        """
        state = self._settings.get(key)
        if not state:
            return None, y_position

        config = state.config

        # Create label
        label = UILabel(
            relative_rect=pygame.Rect(
                self.PANEL_PADDING,
                y_position,
                self.LABEL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            text=config.label,
            manager=self.manager,
            container=self._panel,
        )

        new_y = y_position + self.SETTING_HEIGHT

        # Add description if present
        if include_description and config.description:
            desc = UILabel(
                relative_rect=pygame.Rect(
                    self.PANEL_PADDING,
                    new_y,
                    self.LABEL_WIDTH + self.CONTROL_WIDTH,
                    self.DESCRIPTION_HEIGHT,
                ),
                text=config.description,
                manager=self.manager,
                container=self._panel,
            )
            new_y += self.DESCRIPTION_HEIGHT

        new_y += self.SETTING_SPACING

        return label, new_y
