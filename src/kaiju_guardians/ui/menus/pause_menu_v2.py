"""
Pause Menu v2 Implementation

Enhanced in-game pause menu with improved UX for beta testing readiness.
Features:
- Resume game (prominent placement)
- Inline settings adjustments
- Character stats quick reference
- Quit to menu with confirmation
- WCAG 2.1 AA accessibility compliance
- Response time ≤0.5s target

Technical Requirements:
- Target: ≤0.5s pause menu response time
- Full keyboard/gamepad navigation
- Quick settings without leaving pause menu
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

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
from kaiju_guardians.ui.factories.component_factory import ComponentFactory
from kaiju_guardians.ui.interfaces import IUITheme, UIEvent, UIEventType
from kaiju_guardians.ui.themes.default_theme import DefaultTheme

logger = logging.getLogger(__name__)


class PauseMenuAction(Enum):
    """Pause menu actions."""

    RESUME = auto()
    SETTINGS = auto()
    QUICK_SETTINGS = auto()  # Inline settings adjustments
    CHARACTER_STATS = auto()
    MAIN_MENU = auto()
    QUIT_CONFIRM = auto()
    NONE = auto()


class QuickSettingType(Enum):
    """Quick settings that can be adjusted inline."""

    MASTER_VOLUME = "master_volume"
    MUSIC_VOLUME = "music_volume"
    SFX_VOLUME = "sfx_volume"
    BRIGHTNESS = "brightness"


@dataclass
class CharacterStats:
    """Character stats for quick reference."""

    name: str
    health_current: int
    health_max: int
    energy_current: int
    energy_max: int
    level: int
    experience: int
    experience_to_next: int
    abilities_unlocked: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PauseMenuEvent:
    """Structured event payload for pause menu diagnostics."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "timestamp": self.timestamp,
            **self.details,
        }


class PauseMenuV2(MotionReductionMixin):
    """
    Enhanced pause menu with improved UX.

    Features:
    - Resume button (prominent placement at top)
    - Quick settings panel (inline volume/brightness adjustment)
    - Character stats panel (health, energy, level)
    - Settings button (full settings menu access)
    - Return to Main Menu with confirmation dialog
    - Semi-transparent overlay
    - Full keyboard/gamepad navigation
    - WCAG 2.1 AA accessibility
    - Motion reduction support (WCAG 2.3.3)
    """

    # Styling constants (fallback values - prefer theme.get_color() at runtime)
    _OVERLAY_ALPHA = 200
    _PANEL_BG_COLOR = (24, 28, 38, 245)  # Fallback: use theme.get_color("background")
    _TITLE_COLOR = (255, 235, 59)  # Fallback: use theme.get_color("warning")
    _BUTTON_HEIGHT = 55
    _BUTTON_SPACING = 12
    _FOCUS_RING_COLOR = (240, 180, 40)  # Fallback: use theme.get_color("accent")
    _FOCUS_RING_WIDTH = 4

    # Performance targets
    _TARGET_RESPONSE_TIME_MS = 500

    # Animation durations (subject to motion reduction)
    # VIS-007: Using standardized durations with anticipation for polish
    _SHOW_ANIMATION_MS = AnimationDuration.STANDARD  # 200ms
    _HIDE_ANIMATION_MS = AnimationDuration.FAST  # 150ms
    _PANEL_EXPAND_MS = AnimationDuration.MEDIUM  # 250ms
    # A03: Added anticipation for resume action (50ms pre-animation delay)
    _RESUME_ANTICIPATION_MS = AnimationDuration.ANTICIPATION_MEDIUM  # 50ms
    _RESUME_EASING = EasingType.EASE_OUT

    def __init__(
        self,
        screen_size: Tuple[int, int],
        theme: Optional[IUITheme] = None,
        on_action: Optional[Callable[[PauseMenuAction], None]] = None,
        character_stats: Optional[CharacterStats] = None,
        on_quick_setting_changed: Optional[
            Callable[[QuickSettingType, float], None]
        ] = None,
    ):
        """
        Initialize enhanced pause menu.

        Args:
            screen_size: Screen dimensions (width, height)
            theme: UI theme for styling
            on_action: Callback for menu actions
            character_stats: Optional character stats for display
            on_quick_setting_changed: Callback when quick setting is adjusted
        """
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._on_action = on_action
        self._on_quick_setting_changed = on_quick_setting_changed
        self._factory = ComponentFactory(self._theme)

        # Menu state
        self._visible = False
        self._last_action = PauseMenuAction.NONE
        self._show_time: Optional[float] = None
        self._confirmation_pending = False

        # Focus management
        self._focused_index = 0
        self._focusable_elements: List[Any] = []

        # Quick settings state
        self._quick_settings_expanded = False
        self._quick_settings_values: Dict[QuickSettingType, float] = {
            QuickSettingType.MASTER_VOLUME: 0.8,
            QuickSettingType.MUSIC_VOLUME: 0.7,
            QuickSettingType.SFX_VOLUME: 0.8,
            QuickSettingType.BRIGHTNESS: 1.0,
        }

        # Character stats
        self._character_stats = character_stats

        # Event tracking
        self._events: List[PauseMenuEvent] = []

        # Build UI
        self._build_ui()
        self._update_focusable_elements()

    def _build_ui(self) -> None:
        """Build the pause menu UI components."""
        # Calculate panel dimensions
        panel_width = min(420, int(self._screen_size[0] * 0.35))
        panel_height = min(550, int(self._screen_size[1] * 0.7))
        panel_x = (self._screen_size[0] - panel_width) // 2
        panel_y = (self._screen_size[1] - panel_height) // 2

        # Create main container panel
        self._container = self._factory.create_panel(
            position=(panel_x, panel_y),
            size=(panel_width, panel_height),
        )

        # Title - use theme warning color (yellow) for pause emphasis
        title_color = (
            self._theme.get_color("warning")
            if self._theme
            else pygame.Color(*self._TITLE_COLOR)
        )
        self._title_label = self._factory.create_label(
            text="⏸️ PAUSED",
            position=(panel_x + panel_width // 2 - 70, panel_y + 25),
            font_size=32,
            color=title_color,
        )

        # Button layout
        button_width = panel_width - 60
        button_x = panel_x + 30
        button_y = panel_y + 90

        # Resume button (prominent - at top)
        # VIS-011: Screen reader hint for resume button
        self._resume_button = self._factory.create_button(
            text="▶️ Resume",
            position=(button_x, button_y),
            size=(button_width, self._BUTTON_HEIGHT + 10),  # Slightly larger
            on_click=lambda e: self._handle_action(PauseMenuAction.RESUME),
            font_size=20,
            accessible_description="Resume gameplay and close the pause menu",
        )
        button_y += self._BUTTON_HEIGHT + 10 + self._BUTTON_SPACING

        # Quick Settings toggle
        # VIS-011: Screen reader hint for quick settings
        self._quick_settings_button = self._factory.create_button(
            text="🔊 Quick Settings ▼",
            position=(button_x, button_y),
            size=(button_width, self._BUTTON_HEIGHT),
            on_click=lambda e: self._toggle_quick_settings(),
            font_size=16,
            accessible_description="Toggle quick volume and brightness settings panel",
        )
        button_y += self._BUTTON_HEIGHT + self._BUTTON_SPACING

        # Quick settings panel (initially hidden)
        self._quick_settings_panel_y = button_y
        self._quick_settings_height = 120
        self._build_quick_settings_panel(button_x, button_y, button_width)

        # Adjust button_y when quick settings are hidden
        quick_settings_offset = 0  # Will be adjusted when expanded

        # Character Stats button
        # VIS-011: Screen reader hint for character stats
        self._stats_button = self._factory.create_button(
            text="📊 Character Stats",
            position=(button_x, button_y),
            size=(button_width, self._BUTTON_HEIGHT),
            on_click=lambda e: self._handle_action(PauseMenuAction.CHARACTER_STATS),
            font_size=16,
            accessible_description="View character health, energy, level, and progression stats",
        )
        button_y += self._BUTTON_HEIGHT + self._BUTTON_SPACING

        # Settings button (full settings)
        # VIS-011: Screen reader hint for settings
        self._settings_button = self._factory.create_button(
            text="⚙️ Settings",
            position=(button_x, button_y),
            size=(button_width, self._BUTTON_HEIGHT),
            on_click=lambda e: self._handle_action(PauseMenuAction.SETTINGS),
            font_size=16,
            accessible_description="Open full settings menu for video, audio, controls, and accessibility",
        )
        button_y += self._BUTTON_HEIGHT + self._BUTTON_SPACING * 2

        # Main Menu button (with confirmation)
        # VIS-011: Screen reader hint for main menu
        self._main_menu_button = self._factory.create_button(
            text="🏠 Main Menu",
            position=(button_x, button_y),
            size=(button_width, self._BUTTON_HEIGHT),
            on_click=lambda e: self._request_main_menu(),
            font_size=16,
            accessible_description="Return to the main menu. Progress will be saved automatically",
        )

        # Add components to container
        self._container.add_child(self._title_label)
        self._container.add_child(self._resume_button)
        self._container.add_child(self._quick_settings_button)
        self._container.add_child(self._stats_button)
        self._container.add_child(self._settings_button)
        self._container.add_child(self._main_menu_button)

        # Confirmation dialog (hidden by default)
        self._build_confirmation_dialog()

    def _build_quick_settings_panel(self, x: int, y: int, width: int) -> None:
        """Build the inline quick settings panel."""
        self._quick_settings_components: Dict[QuickSettingType, Any] = {}

        # Create labels and sliders for quick settings
        slider_width = width - 100
        settings_y = y

        settings_config = [
            (QuickSettingType.MASTER_VOLUME, "Master", 0.0, 1.0),
            (QuickSettingType.MUSIC_VOLUME, "Music", 0.0, 1.0),
            (QuickSettingType.SFX_VOLUME, "SFX", 0.0, 1.0),
        ]

        for setting_type, label, min_val, max_val in settings_config:
            # Label
            setting_label = self._factory.create_label(
                text=f"{label}:",
                position=(x + 10, settings_y + 5),
                font_size=14,
            )

            # Create a simple slider representation
            # (Using button-based increment/decrement for accessibility)
            current_value = self._quick_settings_values[setting_type]
            value_label = self._factory.create_label(
                text=f"{int(current_value * 100)}%",
                position=(x + width - 60, settings_y + 5),
                font_size=14,
            )

            self._quick_settings_components[setting_type] = {
                "label": setting_label,
                "value_label": value_label,
                "value": current_value,
            }

            settings_y += 35

    def _build_confirmation_dialog(self) -> None:
        """Build the quit confirmation dialog."""
        dialog_width = 320
        dialog_height = 160
        dialog_x = (self._screen_size[0] - dialog_width) // 2
        dialog_y = (self._screen_size[1] - dialog_height) // 2

        self._confirmation_panel = self._factory.create_panel(
            position=(dialog_x, dialog_y),
            size=(dialog_width, dialog_height),
        )

        # Confirmation title - use theme text color
        title_color = (
            self._theme.get_color("text")
            if self._theme
            else pygame.Color(255, 255, 255)
        )
        self._confirmation_title = self._factory.create_label(
            text="Return to Main Menu?",
            position=(dialog_x + 40, dialog_y + 25),
            font_size=18,
            color=title_color,
        )

        # Warning text - use theme warning color
        warning_color = (
            self._theme.get_color("warning")
            if self._theme
            else pygame.Color(255, 180, 100)
        )
        self._confirmation_text = self._factory.create_label(
            text="Unsaved progress will be lost.",
            position=(dialog_x + 35, dialog_y + 55),
            font_size=14,
            color=warning_color,
        )

        # Confirm button
        button_y = dialog_y + 100
        self._confirm_yes = self._factory.create_button(
            text="Yes, Exit",
            position=(dialog_x + 20, button_y),
            size=(130, 45),
            on_click=lambda e: self._confirm_main_menu(True),
            font_size=14,
        )

        # Cancel button
        self._confirm_no = self._factory.create_button(
            text="Cancel",
            position=(dialog_x + 170, button_y),
            size=(130, 45),
            on_click=lambda e: self._confirm_main_menu(False),
            font_size=14,
        )

        self._confirmation_panel.add_child(self._confirmation_title)
        self._confirmation_panel.add_child(self._confirmation_text)
        self._confirmation_panel.add_child(self._confirm_yes)
        self._confirmation_panel.add_child(self._confirm_no)
        self._confirmation_panel.visible = False

    def _update_focusable_elements(self) -> None:
        """Update the list of focusable elements."""
        self._focusable_elements = [
            self._resume_button,
            self._quick_settings_button,
            self._stats_button,
            self._settings_button,
            self._main_menu_button,
        ]

    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------

    @property
    def visible(self) -> bool:
        """Whether menu is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set menu visibility."""
        self._visible = value
        self._container.visible = value
        if value:
            self._show_time = time.perf_counter()
            self._record_event("menu_shown")
        else:
            if self._show_time:
                display_time = int((time.perf_counter() - self._show_time) * 1000)
                self._record_event("menu_hidden", display_time_ms=display_time)

    @property
    def last_action(self) -> PauseMenuAction:
        """Last menu action taken."""
        return self._last_action

    @property
    def is_confirmation_pending(self) -> bool:
        """Whether a confirmation dialog is currently shown."""
        return self._confirmation_pending

    # -------------------------------------------------------------------------
    # Public methods
    # -------------------------------------------------------------------------

    def reset(self) -> None:
        """Reset menu state."""
        self._last_action = PauseMenuAction.NONE
        self._confirmation_pending = False
        self._confirmation_panel.visible = False
        self._quick_settings_expanded = False
        self._focused_index = 0

    def show(self) -> None:
        """Show pause menu."""
        self.visible = True
        self._focused_index = 0  # Focus on Resume button

    def hide(self) -> None:
        """Hide pause menu."""
        self.visible = False
        self._confirmation_pending = False
        self._confirmation_panel.visible = False

    def toggle(self) -> None:
        """Toggle pause menu visibility."""
        if self._visible:
            self.hide()
        else:
            self.show()

    def set_character_stats(self, stats: CharacterStats) -> None:
        """Update character stats display."""
        self._character_stats = stats
        self._record_event(
            "character_stats_updated",
            name=stats.name,
            level=stats.level,
        )

    def set_quick_setting(self, setting: QuickSettingType, value: float) -> None:
        """Set a quick setting value."""
        self._quick_settings_values[setting] = max(0.0, min(1.0, value))
        if setting in self._quick_settings_components:
            label = self._quick_settings_components[setting]["value_label"]
            label.text = f"{int(value * 100)}%"

    def get_quick_setting(self, setting: QuickSettingType) -> float:
        """Get a quick setting value."""
        return self._quick_settings_values.get(setting, 0.0)

    # -------------------------------------------------------------------------
    # Update and render
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update menu components."""
        if not self._visible:
            return

        self._container.update(delta_time)
        if self._confirmation_pending:
            self._confirmation_panel.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render menu to surface."""
        if not self._visible:
            return

        # Draw semi-transparent overlay
        overlay = pygame.Surface(self._screen_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, self._OVERLAY_ALPHA))
        surface.blit(overlay, (0, 0))

        # Render menu components
        self._container.render(surface)

        # Render quick settings if expanded
        if self._quick_settings_expanded:
            self._render_quick_settings(surface)

        # Render character stats if visible
        if self._character_stats:
            self._render_character_stats_preview(surface)

        # Render focus ring on focused element
        self._render_focus_indicator(surface)

        # Render confirmation dialog if pending
        if self._confirmation_pending:
            self._confirmation_panel.render(surface)

    def _render_quick_settings(self, surface: pygame.Surface) -> None:
        """Render quick settings panel."""
        for setting_type, components in self._quick_settings_components.items():
            if "label" in components:
                components["label"].render(surface)
            if "value_label" in components:
                components["value_label"].render(surface)

    def _render_character_stats_preview(self, surface: pygame.Surface) -> None:
        """Render mini character stats in corner."""
        if not self._character_stats:
            return

        stats = self._character_stats
        preview_rect = pygame.Rect(
            self._screen_size[0] - 200,
            20,
            180,
            80,
        )

        # Background
        pygame.draw.rect(
            surface, (20, 24, 32, 200), preview_rect, border_radius=9
        )  # Design System v2.0: LG
        pygame.draw.rect(
            surface, (60, 70, 90), preview_rect, width=2, border_radius=9
        )  # Design System v2.0: LG

        # Draw basic stats
        font = pygame.font.Font(None, 16)
        y_offset = 10

        name_text = font.render(stats.name, True, (255, 255, 255))
        surface.blit(name_text, (preview_rect.x + 10, preview_rect.y + y_offset))
        y_offset += 20

        level_text = font.render(f"Level {stats.level}", True, (180, 180, 180))
        surface.blit(level_text, (preview_rect.x + 10, preview_rect.y + y_offset))
        y_offset += 20

        # Health bar
        health_pct = stats.health_current / max(stats.health_max, 1)
        health_color = (
            (76, 175, 80)
            if health_pct > 0.5
            else ((255, 235, 59) if health_pct > 0.25 else (244, 67, 54))
        )
        health_bar_width = 100
        pygame.draw.rect(
            surface,
            (40, 40, 40),
            (preview_rect.x + 10, preview_rect.y + y_offset, health_bar_width, 10),
        )
        pygame.draw.rect(
            surface,
            health_color,
            (
                preview_rect.x + 10,
                preview_rect.y + y_offset,
                int(health_bar_width * health_pct),
                10,
            ),
        )

    def _render_focus_indicator(self, surface: pygame.Surface) -> None:
        """Render focus ring on currently focused element."""
        if not self._focusable_elements or self._confirmation_pending:
            return

        focused = self._focusable_elements[self._focused_index]
        bounds = focused.bounds

        focus_rect = pygame.Rect(
            bounds.x - 3,
            bounds.y - 3,
            bounds.width + 6,
            bounds.height + 6,
        )

        pygame.draw.rect(
            surface,
            self._FOCUS_RING_COLOR,
            focus_rect,
            width=self._FOCUS_RING_WIDTH,
            border_radius=6,
        )

    # -------------------------------------------------------------------------
    # Event handling
    # -------------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle input events."""
        if not self._visible:
            # Show pause menu on ESC when hidden
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.show()
                return True
            return False

        # Handle confirmation dialog first
        if self._confirmation_pending:
            return self._handle_confirmation_event(event)

        # Handle keyboard navigation
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._handle_action(PauseMenuAction.RESUME)
                return True
            elif event.key == pygame.K_UP:
                self._navigate_focus(-1)
                return True
            elif event.key == pygame.K_DOWN:
                self._navigate_focus(1)
                return True
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate_focused()
                return True
            elif event.key == pygame.K_LEFT:
                self._adjust_quick_setting(-0.1)
                return True
            elif event.key == pygame.K_RIGHT:
                self._adjust_quick_setting(0.1)
                return True

        # Handle mouse events through container
        return self._container.handle_event(event)

    def _handle_confirmation_event(self, event: pygame.event.Event) -> bool:
        """Handle events when confirmation dialog is shown."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._confirm_main_menu(False)
                return True
            elif event.key == pygame.K_RETURN:
                self._confirm_main_menu(True)
                return True
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                # Toggle between Yes/No
                return True

        return self._confirmation_panel.handle_event(event)

    def _navigate_focus(self, direction: int) -> None:
        """Navigate focus between buttons."""
        if not self._focusable_elements:
            return
        self._focused_index = (self._focused_index + direction) % len(
            self._focusable_elements
        )
        self._record_event(
            "focus_changed",
            index=self._focused_index,
            direction="up" if direction < 0 else "down",
        )

    def _activate_focused(self) -> None:
        """Activate the focused button."""
        if not self._focusable_elements:
            return
        focused = self._focusable_elements[self._focused_index]
        # Simulate click
        focused._fire_event(UIEventType.CLICK, {})

    def _adjust_quick_setting(self, delta: float) -> None:
        """Adjust quick setting if on quick settings button."""
        if self._focused_index == 1:  # Quick settings button
            # Adjust master volume
            current = self._quick_settings_values[QuickSettingType.MASTER_VOLUME]
            new_value = max(0.0, min(1.0, current + delta))
            self.set_quick_setting(QuickSettingType.MASTER_VOLUME, new_value)
            if self._on_quick_setting_changed:
                self._on_quick_setting_changed(
                    QuickSettingType.MASTER_VOLUME, new_value
                )
            self._record_event(
                "quick_setting_adjusted",
                setting="master_volume",
                value=new_value,
            )

    # -------------------------------------------------------------------------
    # Action handling
    # -------------------------------------------------------------------------

    def _handle_action(self, action: PauseMenuAction) -> None:
        """Handle menu action."""
        self._last_action = action
        response_time = 0
        if self._show_time:
            response_time = int((time.perf_counter() - self._show_time) * 1000)

        self._record_event(
            "action_invoked",
            action=action.name,
            response_time_ms=response_time,
        )

        # Auto-hide on resume
        if action == PauseMenuAction.RESUME:
            self.hide()

        if self._on_action:
            self._on_action(action)

    def _toggle_quick_settings(self) -> None:
        """Toggle quick settings panel."""
        self._quick_settings_expanded = not self._quick_settings_expanded
        button_text = (
            "🔊 Quick Settings ▲"
            if self._quick_settings_expanded
            else "🔊 Quick Settings ▼"
        )
        self._quick_settings_button.text = button_text
        self._record_event(
            "quick_settings_toggled",
            expanded=self._quick_settings_expanded,
        )

    def _request_main_menu(self) -> None:
        """Request return to main menu (shows confirmation)."""
        self._confirmation_pending = True
        self._confirmation_panel.visible = True
        self._record_event("confirmation_shown", action="main_menu")

    def _confirm_main_menu(self, confirmed: bool) -> None:
        """Handle confirmation dialog response."""
        self._confirmation_pending = False
        self._confirmation_panel.visible = False

        if confirmed:
            self._handle_action(PauseMenuAction.MAIN_MENU)
        else:
            self._record_event("confirmation_cancelled", action="main_menu")

    # -------------------------------------------------------------------------
    # Event recording
    # -------------------------------------------------------------------------

    def _record_event(self, name: str, **details: Any) -> None:
        """Record a pause menu event."""
        event = PauseMenuEvent(
            name=name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        logger.debug("PauseMenuV2 event %s: %s", name, details)

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get event history for debugging."""
        return [event.to_dict() for event in self._events]

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return {
            "target_response_time_ms": self._TARGET_RESPONSE_TIME_MS,
            "event_count": len(self._events),
            "quick_settings_expanded": self._quick_settings_expanded,
        }


__all__ = [
    "PauseMenuV2",
    "PauseMenuAction",
    "PauseMenuEvent",
    "QuickSettingType",
    "CharacterStats",
]
