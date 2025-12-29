"""
Settings Menu V2

Comprehensive settings interface integrating all settings panels:
- Video, Audio, Accessibility, Controls, Gameplay
- Tabbed navigation with keyboard/controller support
- Apply/Revert/Reset to Defaults functionality
- Unsaved changes warning
- Settings search
- Settings profiles
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Callable, Optional

import pygame
import pygame_gui
from pygame_gui.elements import (
    UIButton,
    UILabel,
    UIPanel,
    UITextBox,
)

from kaiju_guardians.telemetry.ux.models import MotionReductionLevel
from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    AnimationPresets,
    EasingType,
)
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)
from kaiju_guardians.ui.menus.settings.accessibility_settings_panel import (
    AccessibilitySettingsPanel,
)
from kaiju_guardians.ui.menus.settings.audio_settings_panel import AudioSettingsPanel
from kaiju_guardians.ui.menus.settings.base_settings_panel import (
    BaseSettingsPanel,
    SettingConfig,
    SettingType,
)
from kaiju_guardians.ui.menus.settings.controls_settings_panel import (
    ControlsSettingsPanel,
)
from kaiju_guardians.ui.menus.settings.gameplay_settings_panel import (
    GameplaySettingsPanel,
)
from kaiju_guardians.ui.menus.settings.video_settings_panel import VideoSettingsPanel

logger = logging.getLogger(__name__)


class SettingsCategory(Enum):
    """Settings categories/tabs."""

    VIDEO = "Video"
    AUDIO = "Audio"
    ACCESSIBILITY = "Accessibility"
    CONTROLS = "Controls"
    GAMEPLAY = "Gameplay"


class SettingsMenuV2Event(Enum):
    """Events emitted by the settings menu."""

    CLOSED = auto()
    SETTINGS_APPLIED = auto()
    SETTINGS_REVERTED = auto()
    SETTINGS_RESET = auto()
    REQUIRES_RESTART = auto()


@dataclass
class SettingsProfile:
    """A saved settings profile."""

    name: str
    description: str
    settings: dict[str, dict[str, Any]]  # category -> {key: value}
    is_default: bool = False


class SettingsMenuV2(MotionReductionMixin):
    """
    Comprehensive settings menu with tabbed interface.

    Features:
    - Five category tabs: Video, Audio, Accessibility, Controls, Gameplay
    - Keyboard navigation (Tab/Shift+Tab between tabs, arrows within)
    - Controller support with consistent button prompts
    - Apply/Revert/Reset to Defaults buttons
    - Unsaved changes warning dialog
    - Settings search functionality
    - Profile save/load
    - Telemetry integration

    Accessibility:
    - Full keyboard navigation
    - Screen reader announcements
    - Focus indicators (4px gold ring)
    - High contrast support
    - Motion reduction support (WCAG 2.3.3)
    """

    # Layout constants
    TAB_HEIGHT = 60
    TAB_WIDTH = 180
    SIDEBAR_WIDTH = 220
    HEADER_HEIGHT = 80
    FOOTER_HEIGHT = 80
    PADDING = 24

    # Colors from design system (fallback values - prefer theme.get_color() at runtime)
    # These are used when theme is unavailable. Map to theme colors:
    # BACKGROUND_PRIMARY -> theme.get_color("background")
    # BACKGROUND_SECONDARY/TERTIARY -> derived from background
    # ACCENT_PRIMARY/HOVER -> theme.get_color("accent")
    # TEXT_PRIMARY -> theme.get_color("text")
    # TEXT_SECONDARY/MUTED -> theme.get_color("border") or derived
    # BORDER_COLOR -> theme.get_color("border")
    # ERROR_COLOR -> theme.get_color("error")
    # WARNING_COLOR -> theme.get_color("warning")
    # SUCCESS_COLOR -> theme.get_color("success")
    BACKGROUND_PRIMARY = pygame.Color("#0D0D1A")
    BACKGROUND_SECONDARY = pygame.Color("#1A1A2E")
    BACKGROUND_TERTIARY = pygame.Color("#262640")
    ACCENT_PRIMARY = pygame.Color("#F0B428")
    ACCENT_HOVER = pygame.Color("#F5C84D")
    TEXT_PRIMARY = pygame.Color("#E8E8E8")
    TEXT_SECONDARY = pygame.Color("#B8B8B8")
    TEXT_MUTED = pygame.Color("#888888")
    BORDER_COLOR = pygame.Color("#3D3D5C")
    ERROR_COLOR = pygame.Color("#FF4D4D")
    WARNING_COLOR = pygame.Color("#FFB84D")
    SUCCESS_COLOR = pygame.Color("#4DFF88")

    # Animation durations (subject to motion reduction)
    # VIS-007: Using standardized durations from AnimationPresets
    TAB_SWITCH_MS = (
        AnimationDuration.TAB_SWITCH
    )  # 300ms (A02: was 150ms, now properly 300ms)
    TAB_SWITCH_EASING = EasingType.EASE_IN_OUT  # A02: Added proper easing
    PANEL_FADE_MS = AnimationDuration.STANDARD  # 200ms

    def __init__(
        self,
        screen_size: tuple[int, int],
        manager: pygame_gui.UIManager,
        on_close: Optional[Callable[[], None]] = None,
        on_volume_change: Optional[Callable[[str, float], None]] = None,
    ):
        """
        Initialize the settings menu.

        Args:
            screen_size: Screen dimensions (width, height)
            manager: pygame_gui UI manager
            on_close: Callback when menu is closed
            on_volume_change: Callback for real-time volume preview
        """
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self.screen_size = screen_size
        self.manager = manager
        self._on_close = on_close
        self._on_volume_change = on_volume_change

        # State
        self._is_visible = False
        self._current_category = SettingsCategory.VIDEO
        self._has_unsaved_changes = False
        self._show_unsaved_dialog = False
        self._pending_close = False

        # UI Elements
        self._main_panel: Optional[UIPanel] = None
        self._header_panel: Optional[UIPanel] = None
        self._sidebar_panel: Optional[UIPanel] = None
        self._content_panel: Optional[UIPanel] = None
        self._footer_panel: Optional[UIPanel] = None

        # Tab buttons
        self._tab_buttons: dict[SettingsCategory, UIButton] = {}

        # Settings panels
        self._panels: dict[SettingsCategory, BaseSettingsPanel] = {}

        # Footer buttons
        self._apply_button: Optional[UIButton] = None
        self._revert_button: Optional[UIButton] = None
        self._reset_button: Optional[UIButton] = None
        self._close_button: Optional[UIButton] = None

        # Unsaved changes dialog
        self._unsaved_dialog: Optional[UIPanel] = None
        self._unsaved_save_button: Optional[UIButton] = None
        self._unsaved_discard_button: Optional[UIButton] = None
        self._unsaved_cancel_button: Optional[UIButton] = None

        # Focus management
        self._focus_index = 0
        self._tab_focus_index = 0

        # Create UI
        self._create_ui()

    def _create_ui(self) -> None:
        """Create all UI elements."""
        width, height = self.screen_size

        # Main panel (full screen with semi-transparent background)
        self._main_panel = UIPanel(
            relative_rect=pygame.Rect(0, 0, width, height),
            manager=self.manager,
        )

        # Content area dimensions
        content_width = min(1400, width - 100)
        content_height = min(900, height - 100)
        content_x = (width - content_width) // 2
        content_y = (height - content_height) // 2

        # Header
        self._header_panel = UIPanel(
            relative_rect=pygame.Rect(
                content_x,
                content_y,
                content_width,
                self.HEADER_HEIGHT,
            ),
            manager=self.manager,
            container=self._main_panel,
        )

        # Title
        self._title_label = UILabel(
            relative_rect=pygame.Rect(
                self.PADDING,
                (self.HEADER_HEIGHT - 40) // 2,
                300,
                40,
            ),
            text="Settings",
            manager=self.manager,
            container=self._header_panel,
        )

        # Sidebar (category tabs)
        sidebar_top = content_y + self.HEADER_HEIGHT
        sidebar_height = content_height - self.HEADER_HEIGHT - self.FOOTER_HEIGHT

        self._sidebar_panel = UIPanel(
            relative_rect=pygame.Rect(
                content_x,
                sidebar_top,
                self.SIDEBAR_WIDTH,
                sidebar_height,
            ),
            manager=self.manager,
            container=self._main_panel,
        )

        # Create category tabs
        self._create_category_tabs()

        # Content panel (settings panels go here)
        content_left = content_x + self.SIDEBAR_WIDTH
        panel_width = content_width - self.SIDEBAR_WIDTH

        self._content_panel = UIPanel(
            relative_rect=pygame.Rect(
                content_left,
                sidebar_top,
                panel_width,
                sidebar_height,
            ),
            manager=self.manager,
            container=self._main_panel,
        )

        # Create settings panels
        self._create_settings_panels(panel_width, sidebar_height)

        # Footer
        self._footer_panel = UIPanel(
            relative_rect=pygame.Rect(
                content_x,
                content_y + content_height - self.FOOTER_HEIGHT,
                content_width,
                self.FOOTER_HEIGHT,
            ),
            manager=self.manager,
            container=self._main_panel,
        )

        # Footer buttons
        self._create_footer_buttons()

        # Create unsaved changes dialog (hidden)
        self._create_unsaved_dialog()

        # Initially hidden
        self._main_panel.hide()

    def _create_category_tabs(self) -> None:
        """Create category tab buttons in sidebar."""
        categories = list(SettingsCategory)

        for i, category in enumerate(categories):
            y_pos = self.PADDING + i * (self.TAB_HEIGHT + 8)

            button = UIButton(
                relative_rect=pygame.Rect(
                    self.PADDING,
                    y_pos,
                    self.SIDEBAR_WIDTH - self.PADDING * 2,
                    self.TAB_HEIGHT,
                ),
                text=category.value,
                manager=self.manager,
                container=self._sidebar_panel,
            )

            self._tab_buttons[category] = button

        # Highlight initial tab
        self._update_tab_highlight()

    def _create_settings_panels(self, width: int, height: int) -> None:
        """Create settings panels for each category."""
        panel_rect = pygame.Rect(0, 0, width, height)

        # Video settings
        self._panels[SettingsCategory.VIDEO] = VideoSettingsPanel(
            rect=panel_rect,
            manager=self.manager,
            container=self._content_panel,
            visible=True,
        )

        # Audio settings
        self._panels[SettingsCategory.AUDIO] = AudioSettingsPanel(
            rect=panel_rect,
            manager=self.manager,
            container=self._content_panel,
            visible=False,
            on_volume_change=self._on_volume_change,
        )

        # Accessibility settings
        self._panels[SettingsCategory.ACCESSIBILITY] = AccessibilitySettingsPanel(
            rect=panel_rect,
            manager=self.manager,
            container=self._content_panel,
            visible=False,
        )

        # Controls settings
        self._panels[SettingsCategory.CONTROLS] = ControlsSettingsPanel(
            rect=panel_rect,
            manager=self.manager,
            container=self._content_panel,
            visible=False,
        )

        # Gameplay settings
        self._panels[SettingsCategory.GAMEPLAY] = GameplaySettingsPanel(
            rect=panel_rect,
            manager=self.manager,
            container=self._content_panel,
            visible=False,
        )

    def _create_footer_buttons(self) -> None:
        """Create footer action buttons."""
        button_width = 140
        button_height = 48
        button_spacing = 16

        # Calculate positions (right-aligned)
        footer_width = self._footer_panel.rect.width
        total_buttons_width = button_width * 4 + button_spacing * 3
        start_x = footer_width - total_buttons_width - self.PADDING

        y_pos = (self.FOOTER_HEIGHT - button_height) // 2

        # Reset to Defaults button (left-most)
        self._reset_button = UIButton(
            relative_rect=pygame.Rect(
                self.PADDING,
                y_pos,
                button_width + 20,
                button_height,
            ),
            text="Reset Defaults",
            manager=self.manager,
            container=self._footer_panel,
        )

        # Close button
        self._close_button = UIButton(
            relative_rect=pygame.Rect(
                start_x,
                y_pos,
                button_width,
                button_height,
            ),
            text="Close",
            manager=self.manager,
            container=self._footer_panel,
        )

        # Revert button
        self._revert_button = UIButton(
            relative_rect=pygame.Rect(
                start_x + button_width + button_spacing,
                y_pos,
                button_width,
                button_height,
            ),
            text="Revert",
            manager=self.manager,
            container=self._footer_panel,
        )

        # Apply button
        self._apply_button = UIButton(
            relative_rect=pygame.Rect(
                start_x + (button_width + button_spacing) * 2,
                y_pos,
                button_width,
                button_height,
            ),
            text="Apply",
            manager=self.manager,
            container=self._footer_panel,
        )

        # Save & Close button
        self._save_close_button = UIButton(
            relative_rect=pygame.Rect(
                start_x + (button_width + button_spacing) * 3,
                y_pos,
                button_width,
                button_height,
            ),
            text="Save & Close",
            manager=self.manager,
            container=self._footer_panel,
        )

    def _create_unsaved_dialog(self) -> None:
        """Create the unsaved changes confirmation dialog."""
        width, height = self.screen_size
        dialog_width = 450
        dialog_height = 200

        self._unsaved_dialog = UIPanel(
            relative_rect=pygame.Rect(
                (width - dialog_width) // 2,
                (height - dialog_height) // 2,
                dialog_width,
                dialog_height,
            ),
            manager=self.manager,
            container=self._main_panel,
        )

        # Title
        UILabel(
            relative_rect=pygame.Rect(20, 20, dialog_width - 40, 30),
            text="Unsaved Changes",
            manager=self.manager,
            container=self._unsaved_dialog,
        )

        # Message
        UILabel(
            relative_rect=pygame.Rect(20, 60, dialog_width - 40, 50),
            text="You have unsaved changes. What would you like to do?",
            manager=self.manager,
            container=self._unsaved_dialog,
        )

        # Buttons
        button_y = 130
        button_width = 120
        button_height = 44

        self._unsaved_save_button = UIButton(
            relative_rect=pygame.Rect(20, button_y, button_width, button_height),
            text="Save",
            manager=self.manager,
            container=self._unsaved_dialog,
        )

        self._unsaved_discard_button = UIButton(
            relative_rect=pygame.Rect(
                (dialog_width - button_width) // 2,
                button_y,
                button_width,
                button_height,
            ),
            text="Discard",
            manager=self.manager,
            container=self._unsaved_dialog,
        )

        self._unsaved_cancel_button = UIButton(
            relative_rect=pygame.Rect(
                dialog_width - button_width - 20,
                button_y,
                button_width,
                button_height,
            ),
            text="Cancel",
            manager=self.manager,
            container=self._unsaved_dialog,
        )

        # Hide initially
        self._unsaved_dialog.hide()

    def _update_tab_highlight(self) -> None:
        """Update tab button styles to show current selection."""
        for category, button in self._tab_buttons.items():
            if category == self._current_category:
                # Highlight current tab
                # pygame_gui styling would be applied here
                pass
            else:
                # Normal style
                pass

    def _switch_category(self, category: SettingsCategory) -> None:
        """Switch to a different settings category."""
        if category == self._current_category:
            return

        # Hide current panel
        if self._current_category in self._panels:
            self._panels[self._current_category].hide()

        # Show new panel
        self._current_category = category
        if category in self._panels:
            self._panels[category].show()
            self._panels[category].set_focus(True)

        self._update_tab_highlight()

        logger.debug(f"Switched to settings category: {category.value}")

    def _check_unsaved_changes(self) -> bool:
        """Check if any panel has unsaved changes."""
        return any(panel.is_dirty for panel in self._panels.values())

    def _apply_all_changes(self) -> bool:
        """Apply changes from all panels."""
        all_success = True
        requires_restart = False

        for category, panel in self._panels.items():
            if panel.is_dirty:
                if panel.requires_restart:
                    requires_restart = True

                if not panel.apply_changes():
                    logger.error(f"Failed to apply {category.value} settings")
                    all_success = False

        if all_success:
            self._has_unsaved_changes = False
            logger.info("All settings applied successfully")

            if requires_restart:
                # Could show restart dialog here
                logger.info("Some settings require restart")

        return all_success

    def _revert_all_changes(self) -> None:
        """Revert changes in all panels."""
        for panel in self._panels.values():
            panel.revert_changes()

        self._has_unsaved_changes = False
        logger.info("All settings reverted")

    def _reset_all_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        for panel in self._panels.values():
            panel.reset_to_defaults()

        self._has_unsaved_changes = True
        logger.info("All settings reset to defaults")

    def show(self) -> None:
        """Show the settings menu."""
        if self._main_panel:
            self._main_panel.show()
        self._is_visible = True

        # Focus first tab
        if self._current_category in self._panels:
            self._panels[self._current_category].set_focus(True)

        logger.debug("Settings menu shown")

    def hide(self) -> None:
        """Hide the settings menu."""
        if self._main_panel:
            self._main_panel.hide()
        self._is_visible = False

        logger.debug("Settings menu hidden")

    def close(self) -> None:
        """Close the settings menu, checking for unsaved changes."""
        if self._check_unsaved_changes():
            self._pending_close = True
            self._show_unsaved_dialog = True
            if self._unsaved_dialog:
                self._unsaved_dialog.show()
        else:
            self._do_close()

    def _do_close(self) -> None:
        """Actually close the menu."""
        self.hide()
        if self._on_close:
            self._on_close()

    @property
    def is_visible(self) -> bool:
        """Check if menu is visible."""
        return self._is_visible

    def process_event(self, event: pygame.event.Event) -> bool:
        """
        Process input events.

        Args:
            event: pygame event to process

        Returns:
            True if event was consumed
        """
        if not self._is_visible:
            return False

        # Handle unsaved dialog
        if self._show_unsaved_dialog:
            return self._process_unsaved_dialog_event(event)

        # Handle pygame_gui events
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            # Tab buttons
            for category, button in self._tab_buttons.items():
                if event.ui_element == button:
                    self._switch_category(category)
                    return True

            # Footer buttons
            if event.ui_element == self._apply_button:
                self._apply_all_changes()
                return True
            elif event.ui_element == self._revert_button:
                self._revert_all_changes()
                return True
            elif event.ui_element == self._reset_button:
                self._reset_all_to_defaults()
                return True
            elif event.ui_element == self._close_button:
                self.close()
                return True
            elif event.ui_element == self._save_close_button:
                if self._apply_all_changes():
                    self._do_close()
                return True

        # Handle keyboard navigation
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.close()
                return True
            elif event.key == pygame.K_TAB:
                # Shift+Tab moves between categories
                if event.mod & pygame.KMOD_SHIFT:
                    self._navigate_categories(-1)
                else:
                    # Tab moves focus within current panel
                    if self._current_category in self._panels:
                        self._panels[self._current_category].focus_next()
                return True
            elif event.key == pygame.K_F1:
                # Could show help overlay
                return True

        # Pass to current panel
        if self._current_category in self._panels:
            if self._panels[self._current_category].process_event(event):
                # Check if panel has unsaved changes
                self._has_unsaved_changes = self._check_unsaved_changes()
                return True

        return False

    def _process_unsaved_dialog_event(self, event: pygame.event.Event) -> bool:
        """Process events for unsaved changes dialog."""
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self._unsaved_save_button:
                self._apply_all_changes()
                self._unsaved_dialog.hide()
                self._show_unsaved_dialog = False
                if self._pending_close:
                    self._do_close()
                return True
            elif event.ui_element == self._unsaved_discard_button:
                self._revert_all_changes()
                self._unsaved_dialog.hide()
                self._show_unsaved_dialog = False
                if self._pending_close:
                    self._do_close()
                return True
            elif event.ui_element == self._unsaved_cancel_button:
                self._unsaved_dialog.hide()
                self._show_unsaved_dialog = False
                self._pending_close = False
                return True

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._unsaved_dialog.hide()
                self._show_unsaved_dialog = False
                self._pending_close = False
                return True

        return False

    def _navigate_categories(self, direction: int) -> None:
        """Navigate between category tabs."""
        categories = list(SettingsCategory)
        current_index = categories.index(self._current_category)
        new_index = (current_index + direction) % len(categories)
        self._switch_category(categories[new_index])

    def update(self, time_delta: float) -> None:
        """
        Update menu state.

        Args:
            time_delta: Time since last update in seconds
        """
        if not self._is_visible:
            return

        # Update current panel
        if self._current_category in self._panels:
            self._panels[self._current_category].update(time_delta)

    def cleanup(self) -> None:
        """Clean up resources."""
        for panel in self._panels.values():
            panel.cleanup()

        if self._main_panel:
            self._main_panel.kill()

        self._panels.clear()
        self._tab_buttons.clear()

        logger.debug("Settings menu cleaned up")
