"""
Dialogue Choice Component

Interactive choice selection UI for branching dialogue.

Features:
- Multiple choice display with hover effects
- Keyboard/controller navigation
- Choice consequence preview (optional)
- Timed choices with visual countdown
- Selection history tracking
- Full accessibility support

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 22, 2025
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme

# -----------------------------------------------------------------------------
# Enums and Constants
# -----------------------------------------------------------------------------


class ChoiceType(Enum):
    """Type of dialogue choice for visual styling."""

    NEUTRAL = auto()  # Standard choice
    POSITIVE = auto()  # Friendly/helpful
    NEGATIVE = auto()  # Hostile/aggressive
    QUESTION = auto()  # Ask for information
    ACTION = auto()  # Physical action
    SPECIAL = auto()  # Unique/story-critical


class ChoiceState(Enum):
    """State of a choice option."""

    NORMAL = auto()
    HOVERED = auto()
    SELECTED = auto()
    DISABLED = auto()
    LOCKED = auto()  # Requires unlock condition


class ChoicePanelState(Enum):
    """State of the choice panel."""

    HIDDEN = auto()
    APPEARING = auto()
    ACTIVE = auto()
    SELECTED = auto()  # Choice made, animating out
    DISAPPEARING = auto()


# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------


@dataclass
class Choice:
    """A single dialogue choice."""

    id: str
    text: str
    choice_type: ChoiceType = ChoiceType.NEUTRAL
    enabled: bool = True
    locked: bool = False
    lock_reason: str = ""

    # Visual hints
    consequence_hint: str = ""  # Brief preview of outcome
    icon: Optional[str] = None  # Icon asset path

    # Requirements
    requires_stat: Optional[str] = None
    stat_value: int = 0

    # Metadata
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Localization
    text_key: str = ""
    localized_text: Dict[str, str] = field(default_factory=dict)


@dataclass
class ChoicePanelConfig:
    """Configuration for choice panel."""

    # Dimensions
    choice_width: int = 500
    choice_height: int = 50
    choice_spacing: int = 10
    padding: int = 20

    # Positioning
    position_x: int = 0  # 0 = centered
    position_y: int = 0  # 0 = above dialogue box
    above_dialogue_margin: int = 20

    # Animation
    appear_duration: float = 0.3
    disappear_duration: float = 0.2
    stagger_delay: float = 0.08  # Delay between each choice appearing
    hover_scale: float = 1.05

    # Timer
    timed: bool = False
    time_limit: float = 10.0
    default_choice_index: int = 0  # Selected if timer expires

    # Visual - colors are fallbacks when theme not available
    # Note: These colors should be overridden when theme is provided
    background_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(
            25, 30, 45, 220
        )  # Fallback: dark semi-transparent
    )
    choice_bg_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(40, 50, 70)  # Fallback: dark blue-gray
    )
    choice_hover_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(60, 80, 120)  # Fallback: medium blue
    )
    choice_selected_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(80, 120, 180)  # Fallback: bright blue
    )
    choice_disabled_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(50, 50, 60)  # Fallback: dark gray
    )
    choice_locked_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(80, 60, 60)  # Fallback: muted red
    )

    text_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(240, 240, 255)  # Fallback: light gray
    )
    disabled_text_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(120, 120, 140)  # Fallback: medium gray
    )

    border_radius: int = 8
    border_width: int = 2

    # Type-specific colors - use semantic colors for consistency
    # These map choice types to semantic meanings for themed display
    type_colors: Dict[ChoiceType, pygame.Color] = field(
        default_factory=lambda: {
            ChoiceType.NEUTRAL: pygame.Color(100, 120, 180),  # Primary-like
            ChoiceType.POSITIVE: pygame.Color(100, 180, 100),  # Success-like
            ChoiceType.NEGATIVE: pygame.Color(180, 80, 80),  # Error-like
            ChoiceType.QUESTION: pygame.Color(180, 180, 100),  # Warning-like
            ChoiceType.ACTION: pygame.Color(180, 120, 60),  # Accent-like
            ChoiceType.SPECIAL: pygame.Color(180, 100, 180),  # Unique purple
        }
    )

    # Font
    font_size: int = 18
    hint_font_size: int = 14

    # Accessibility
    show_number_hints: bool = True  # Show 1, 2, 3... for keyboard selection


@dataclass
class ChoiceEvent:
    """Event from choice panel."""

    name: str
    timestamp: float
    choice_id: Optional[str] = None
    choice_index: int = -1
    details: Dict[str, Any] = field(default_factory=dict)


ChoiceCallback = Callable[[Choice, int], None]


# -----------------------------------------------------------------------------
# Main Choice Panel Component
# -----------------------------------------------------------------------------


class DialogueChoice(UIComponentBase):
    """
    Interactive choice selection panel for branching dialogue.

    Features:
    - Multiple choice display with type-based coloring
    - Smooth hover and selection animations
    - Keyboard navigation (arrow keys, number keys)
    - Controller support (D-pad, buttons)
    - Optional timed choices with countdown
    - Consequence preview hints
    - Locked choice display with reason

    Accessibility:
    - Screen reader announces all choices
    - Keyboard-only navigation
    - Visual focus indicators
    - Number key shortcuts
    """

    TIMER_WARNING_THRESHOLD = 3.0  # Seconds remaining for urgent visual

    def __init__(
        self,
        screen_size: Tuple[int, int],
        config: Optional[ChoicePanelConfig] = None,
        theme: Optional[IUITheme] = None,
        on_choice_selected: Optional[ChoiceCallback] = None,
        component_id: Optional[str] = None,
    ):
        """
        Initialize choice panel.

        Args:
            screen_size: Screen dimensions for positioning
            config: Panel configuration
            theme: UI theme
            on_choice_selected: Callback when choice is made
            component_id: Unique component identifier
        """
        self._config = config or ChoicePanelConfig()
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._on_choice_selected = on_choice_selected

        # Calculate position (will be updated when choices are set)
        panel_x = self._config.position_x or screen_size[0] // 2
        panel_y = self._config.position_y or screen_size[1] // 2

        super().__init__(
            component_id=component_id or "dialogue_choice",
            position=(panel_x, panel_y),
            size=(self._config.choice_width, 100),
            focusable=True,
            accessible_name="Dialogue Choices",
            accessible_role="menu",
            accessible_description="Select a dialogue option",
        )

        # State
        self._state = ChoicePanelState.HIDDEN
        self._choices: List[Choice] = []
        self._selected_index = 0
        self._hovered_index = -1
        self._animation_progress = 0.0
        self._choice_animations: List[float] = []  # Per-choice animation

        # Timer
        self._timer_active = False
        self._time_remaining = 0.0

        # Hover effects
        self._hover_scales: List[float] = []

        # Cached surfaces
        self._panel_surface: Optional[pygame.Surface] = None
        self._needs_redraw = True

        # Fonts
        self._font: Optional[pygame.font.Font] = None
        self._hint_font: Optional[pygame.font.Font] = None
        self._number_font: Optional[pygame.font.Font] = None

        # Event history
        self._events: List[ChoiceEvent] = []

        self._init_fonts()

    def _init_fonts(self) -> None:
        """Initialize fonts."""
        pygame.font.init()
        self._font = self._theme.get_font("default", self._config.font_size)
        self._hint_font = self._theme.get_font("default", self._config.hint_font_size)
        self._number_font = self._theme.get_font("default", 16)

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def show_choices(
        self,
        choices: List[Choice],
        timed: bool = False,
        time_limit: Optional[float] = None,
    ) -> None:
        """
        Display choices for selection.

        Args:
            choices: List of choices to display
            timed: Whether choices are time-limited
            time_limit: Time limit in seconds (uses config default if None)
        """
        self._choices = choices
        self._selected_index = 0
        self._hovered_index = -1

        # Find first enabled choice
        for i, choice in enumerate(choices):
            if choice.enabled and not choice.locked:
                self._selected_index = i
                break

        # Initialize animations
        self._choice_animations = [0.0] * len(choices)
        self._hover_scales = [1.0] * len(choices)
        self._animation_progress = 0.0

        # Setup timer
        self._timer_active = timed or self._config.timed
        self._time_remaining = time_limit or self._config.time_limit

        # Calculate panel size and position
        self._update_panel_geometry()

        # Start appearing
        self._state = ChoicePanelState.APPEARING
        self._needs_redraw = True

        # Announce to screen reader
        self._announce_choices()

        self._record_event("choices_shown", choice_count=len(choices), timed=timed)

    def hide(self) -> None:
        """Hide choice panel with animation."""
        if self._state != ChoicePanelState.HIDDEN:
            self._state = ChoicePanelState.DISAPPEARING
            self._animation_progress = 0.0

    def hide_immediate(self) -> None:
        """Hide choice panel immediately."""
        self._state = ChoicePanelState.HIDDEN
        self._choices = []
        self._timer_active = False

    def select_current(self) -> Optional[Choice]:
        """
        Select the currently focused choice.

        Returns:
            Selected choice, or None if disabled/locked
        """
        if not self._choices or self._selected_index < 0:
            return None

        choice = self._choices[self._selected_index]

        if not choice.enabled or choice.locked:
            return None

        return self._make_selection(self._selected_index)

    def select_by_index(self, index: int) -> Optional[Choice]:
        """
        Select choice by index.

        Args:
            index: Zero-based choice index

        Returns:
            Selected choice, or None if invalid/disabled
        """
        if index < 0 or index >= len(self._choices):
            return None

        choice = self._choices[index]
        if not choice.enabled or choice.locked:
            return None

        self._selected_index = index
        return self._make_selection(index)

    def navigate_up(self) -> None:
        """Move selection up."""
        self._navigate(-1)

    def navigate_down(self) -> None:
        """Move selection down."""
        self._navigate(1)

    @property
    def state(self) -> ChoicePanelState:
        """Get current panel state."""
        return self._state

    @property
    def is_visible(self) -> bool:
        """Check if panel is visible."""
        return self._state != ChoicePanelState.HIDDEN

    @property
    def time_remaining(self) -> float:
        """Get remaining time for timed choices."""
        return self._time_remaining if self._timer_active else 0.0

    @property
    def choices(self) -> List[Choice]:
        """Get current choices."""
        return self._choices.copy()

    @property
    def selected_index(self) -> int:
        """Get currently selected index."""
        return self._selected_index

    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------

    def _update_panel_geometry(self) -> None:
        """Update panel size and position based on choices."""
        if not self._choices:
            return

        # Calculate size
        num_choices = len(self._choices)
        panel_height = (
            self._config.padding * 2
            + num_choices * self._config.choice_height
            + (num_choices - 1) * self._config.choice_spacing
        )

        if self._timer_active:
            panel_height += 30  # Timer bar

        panel_width = self._config.choice_width + self._config.padding * 2

        # Update size
        self._size = (panel_width, panel_height)

        # Calculate position (centered, above bottom)
        pos_x = (self._screen_size[0] - panel_width) // 2
        pos_y = self._screen_size[1] - panel_height - 220  # Above dialogue

        self._position = (pos_x, pos_y)

    def _navigate(self, direction: int) -> None:
        """Navigate selection in direction."""
        if not self._choices:
            return

        original = self._selected_index
        new_index = self._selected_index

        # Find next enabled choice
        for _ in range(len(self._choices)):
            new_index = (new_index + direction) % len(self._choices)
            choice = self._choices[new_index]
            if choice.enabled and not choice.locked:
                break
        else:
            return  # No valid choice found

        if new_index != original:
            self._selected_index = new_index
            self._needs_redraw = True
            self._announce_current_choice()

    def _make_selection(self, index: int) -> Choice:
        """Make a choice selection."""
        choice = self._choices[index]

        self._state = ChoicePanelState.SELECTED
        self._animation_progress = 0.0
        self._timer_active = False

        self._record_event(
            "choice_selected",
            choice_id=choice.id,
            choice_index=index,
            choice_text=choice.text,
        )

        if self._on_choice_selected:
            self._on_choice_selected(choice, index)

        return choice

    # -------------------------------------------------------------------------
    # Update and Animation
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update choice panel state."""
        super().update(delta_time)

        if self._state == ChoicePanelState.HIDDEN:
            return

        if self._state == ChoicePanelState.APPEARING:
            self._update_appear(delta_time)

        elif self._state == ChoicePanelState.ACTIVE:
            self._update_active(delta_time)

        elif self._state == ChoicePanelState.SELECTED:
            self._update_selected(delta_time)

        elif self._state == ChoicePanelState.DISAPPEARING:
            self._update_disappear(delta_time)

        # Update hover scales
        self._update_hover_scales(delta_time)

    def _update_appear(self, delta_time: float) -> None:
        """Update appear animation."""
        self._animation_progress += delta_time / self._config.appear_duration

        # Stagger individual choices
        for i in range(len(self._choices)):
            target_progress = self._animation_progress - i * self._config.stagger_delay
            self._choice_animations[i] = min(1.0, max(0.0, target_progress * 2))

        self._needs_redraw = True

        if self._animation_progress >= 1.0:
            self._state = ChoicePanelState.ACTIVE
            self._choice_animations = [1.0] * len(self._choices)

    def _update_active(self, delta_time: float) -> None:
        """Update active state (timer, etc)."""
        if self._timer_active:
            self._time_remaining -= delta_time
            self._needs_redraw = True

            if self._time_remaining <= 0:
                # Time expired - select default
                default_index = self._config.default_choice_index
                if default_index < len(self._choices):
                    choice = self._choices[default_index]
                    if choice.enabled and not choice.locked:
                        self._make_selection(default_index)
                        self._record_event("choice_timeout")

    def _update_selected(self, delta_time: float) -> None:
        """Update after selection animation."""
        self._animation_progress += delta_time / 0.5  # Selection animation
        self._needs_redraw = True

        if self._animation_progress >= 1.0:
            self._state = ChoicePanelState.DISAPPEARING
            self._animation_progress = 0.0

    def _update_disappear(self, delta_time: float) -> None:
        """Update disappear animation."""
        self._animation_progress += delta_time / self._config.disappear_duration
        self._needs_redraw = True

        if self._animation_progress >= 1.0:
            self._state = ChoicePanelState.HIDDEN
            self._choices = []

    def _update_hover_scales(self, delta_time: float) -> None:
        """Update hover scale animations."""
        for i in range(len(self._hover_scales)):
            target = self._config.hover_scale if i == self._selected_index else 1.0
            current = self._hover_scales[i]

            # Smooth interpolation
            diff = target - current
            self._hover_scales[i] += diff * min(1.0, delta_time * 10)

    # -------------------------------------------------------------------------
    # Rendering
    # -------------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        """Render choice panel."""
        if self._state == ChoicePanelState.HIDDEN:
            return

        self._ensure_surfaces()

        # Calculate animation offset
        alpha = 255

        if self._state == ChoicePanelState.APPEARING:
            alpha = int(min(1.0, self._animation_progress * 2) * 255)
        elif self._state == ChoicePanelState.DISAPPEARING:
            alpha = int((1.0 - self._animation_progress) * 255)

        # Create render surface
        if alpha < 255:
            temp = pygame.Surface(self.size, pygame.SRCALPHA)
            self._render_panel(temp)
            temp.set_alpha(alpha)
            surface.blit(temp, self.position)
        else:
            self._render_panel(surface, self.position)

    def _ensure_surfaces(self) -> None:
        """Ensure cached surfaces exist."""
        if self._panel_surface is None or self._panel_surface.get_size() != self.size:
            self._panel_surface = pygame.Surface(self.size, pygame.SRCALPHA)
            self._needs_redraw = True

    def _render_panel(
        self,
        surface: pygame.Surface,
        offset: Tuple[int, int] = (0, 0),
    ) -> None:
        """Render the choice panel."""
        # Background
        bg_rect = pygame.Rect(
            offset[0],
            offset[1],
            self.size[0],
            self.size[1],
        )
        pygame.draw.rect(
            surface,
            self._config.background_color,
            bg_rect,
            border_radius=12,
        )

        # Timer bar
        content_y = offset[1] + self._config.padding
        if self._timer_active:
            self._render_timer(surface, offset)
            content_y += 30

        # Choices
        for i, choice in enumerate(self._choices):
            self._render_choice(surface, i, choice, offset, content_y)
            content_y += self._config.choice_height + self._config.choice_spacing

    def _render_timer(
        self,
        surface: pygame.Surface,
        offset: Tuple[int, int],
    ) -> None:
        """Render timer bar."""
        bar_width = self.size[0] - self._config.padding * 2
        bar_height = 20
        bar_x = offset[0] + self._config.padding
        bar_y = offset[1] + self._config.padding

        # Background - use theme background color
        bg_color = (
            self._theme.get_color("background")
            if self._theme
            else pygame.Color(40, 40, 50)
        )
        pygame.draw.rect(
            surface,
            bg_color,
            (bar_x, bar_y, bar_width, bar_height),
            border_radius=3,  # Design System v2.0: BorderRadiusScale.SM (progress bars)
        )

        # Progress
        progress = self._time_remaining / self._config.time_limit
        progress_width = int(bar_width * progress)

        # Color based on time remaining - use theme error/primary colors
        if self._time_remaining <= self.TIMER_WARNING_THRESHOLD:
            progress_color = (
                self._theme.get_color("error")
                if self._theme
                else pygame.Color(200, 80, 80)
            )
        else:
            progress_color = (
                self._theme.get_color("primary")
                if self._theme
                else pygame.Color(80, 150, 200)
            )

        pygame.draw.rect(
            surface,
            progress_color,
            (bar_x, bar_y, progress_width, bar_height),
            border_radius=3,  # Design System v2.0: BorderRadiusScale.SM (progress bars)
        )

        # Time text - use theme text color
        time_text = f"{self._time_remaining:.1f}s"
        text_color = (
            self._theme.get_color("text")
            if self._theme
            else pygame.Color(255, 255, 255)
        )
        time_surf = self._hint_font.render(
            time_text,
            True,
            text_color,
        )
        time_x = bar_x + bar_width - time_surf.get_width() - 5
        time_y = bar_y + (bar_height - time_surf.get_height()) // 2
        surface.blit(time_surf, (time_x, time_y))

    def _render_choice(
        self,
        surface: pygame.Surface,
        index: int,
        choice: Choice,
        panel_offset: Tuple[int, int],
        y_position: int,
    ) -> None:
        """Render a single choice."""
        # Get animation state
        anim = (
            self._choice_animations[index]
            if index < len(self._choice_animations)
            else 1.0
        )
        scale = self._hover_scales[index] if index < len(self._hover_scales) else 1.0

        if anim <= 0:
            return

        # Calculate dimensions with scale
        base_width = self._config.choice_width
        base_height = self._config.choice_height

        scaled_width = int(base_width * scale)
        scaled_height = int(base_height * scale)

        x = panel_offset[0] + self._config.padding + (base_width - scaled_width) // 2
        y = y_position + (base_height - scaled_height) // 2

        # Determine colors
        if choice.locked:
            bg_color = self._config.choice_locked_color
            text_color = self._config.disabled_text_color
        elif not choice.enabled:
            bg_color = self._config.choice_disabled_color
            text_color = self._config.disabled_text_color
        elif index == self._selected_index:
            bg_color = self._config.choice_selected_color
            text_color = self._config.text_color
        else:
            bg_color = self._config.choice_bg_color
            text_color = self._config.text_color

        # Type indicator color
        type_color = self._config.type_colors.get(
            choice.choice_type,
            self._config.type_colors[ChoiceType.NEUTRAL],
        )

        # Apply animation alpha
        alpha = int(anim * 255)
        bg_color = pygame.Color(bg_color.r, bg_color.g, bg_color.b, alpha)

        # Draw background
        choice_rect = pygame.Rect(x, y, scaled_width, scaled_height)
        pygame.draw.rect(
            surface,
            bg_color,
            choice_rect,
            border_radius=self._config.border_radius,
        )

        # Draw type indicator strip
        indicator_rect = pygame.Rect(x, y, 4, scaled_height)
        pygame.draw.rect(
            surface,
            type_color,
            indicator_rect,
            border_top_left_radius=self._config.border_radius,
            border_bottom_left_radius=self._config.border_radius,
        )

        # Draw selection border - use theme primary/accent color
        if index == self._selected_index and choice.enabled and not choice.locked:
            selection_border = (
                self._theme.get_color("primary")
                if self._theme
                else pygame.Color(120, 160, 220)
            )
            pygame.draw.rect(
                surface,
                selection_border,
                choice_rect,
                width=2,
                border_radius=self._config.border_radius,
            )

        # Number hint - use theme text color with reduced opacity
        text_x = x + 15
        if self._config.show_number_hints:
            number_text = f"{index + 1}"
            if self._theme:
                base_color = self._theme.get_color("text")
                number_color = pygame.Color(
                    base_color.r, base_color.g, base_color.b, 170
                )
            else:
                number_color = pygame.Color(150, 150, 170)
            number_surf = self._number_font.render(
                number_text,
                True,
                number_color,
            )
            surface.blit(
                number_surf,
                (text_x, y + (scaled_height - number_surf.get_height()) // 2),
            )
            text_x += 25

        # Choice text
        text_surf = self._font.render(choice.text, True, text_color)
        text_y = y + (scaled_height - text_surf.get_height()) // 2
        surface.blit(text_surf, (text_x, text_y))

        # Lock icon
        if choice.locked:
            lock_x = x + scaled_width - 30
            lock_y = y + scaled_height // 2
            self._draw_lock_icon(surface, lock_x, lock_y)

        # Consequence hint - use theme text color with reduced opacity
        if choice.consequence_hint and index == self._selected_index:
            if self._theme:
                base_color = self._theme.get_color("text")
                hint_color = pygame.Color(base_color.r, base_color.g, base_color.b, 180)
            else:
                hint_color = pygame.Color(160, 160, 180)
            hint_surf = self._hint_font.render(
                choice.consequence_hint,
                True,
                hint_color,
            )
            hint_x = x + scaled_width - hint_surf.get_width() - 40
            hint_y = y + (scaled_height - hint_surf.get_height()) // 2
            surface.blit(hint_surf, (hint_x, hint_y))

    def _draw_lock_icon(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
    ) -> None:
        """Draw a lock icon."""
        # Lock icon color - use theme border/text color
        lock_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(120, 100, 100)
        )
        # Lock body
        pygame.draw.rect(
            surface,
            lock_color,
            (x - 6, y - 2, 12, 10),
            border_radius=2,
        )
        # Lock shackle
        pygame.draw.arc(
            surface,
            lock_color,
            (x - 5, y - 10, 10, 12),
            3.14,  # Start angle
            0,  # End angle
            2,  # Width
        )

    # -------------------------------------------------------------------------
    # Event Handling
    # -------------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle pygame events."""
        if self._state not in (ChoicePanelState.ACTIVE, ChoicePanelState.APPEARING):
            return False

        if event.type == pygame.KEYDOWN:
            return self._handle_key(event)

        elif event.type == pygame.MOUSEMOTION:
            return self._handle_mouse_move(event)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            return self._handle_click(event)

        return False

    def _handle_key(self, event: pygame.event.Event) -> bool:
        """Handle keyboard input."""
        if event.key in (pygame.K_UP, pygame.K_w):
            self.navigate_up()
            return True

        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.navigate_down()
            return True

        elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.select_current()
            return True

        # Number keys for direct selection
        elif pygame.K_1 <= event.key <= pygame.K_9:
            index = event.key - pygame.K_1
            if index < len(self._choices):
                self.select_by_index(index)
                return True

        return False

    def _handle_mouse_move(self, event: pygame.event.Event) -> bool:
        """Handle mouse movement for hover."""
        mouse_pos = event.pos

        for i, choice in enumerate(self._choices):
            choice_rect = self._get_choice_rect(i)
            if choice_rect.collidepoint(mouse_pos):
                if choice.enabled and not choice.locked:
                    self._selected_index = i
                    self._needs_redraw = True
                return True

        return False

    def _handle_click(self, event: pygame.event.Event) -> bool:
        """Handle mouse click."""
        for i, choice in enumerate(self._choices):
            choice_rect = self._get_choice_rect(i)
            if choice_rect.collidepoint(event.pos):
                self.select_by_index(i)
                return True

        return False

    def _get_choice_rect(self, index: int) -> pygame.Rect:
        """Get the rect for a choice at index."""
        y = (
            self.position[1]
            + self._config.padding
            + index * (self._config.choice_height + self._config.choice_spacing)
        )
        if self._timer_active:
            y += 30

        return pygame.Rect(
            self.position[0] + self._config.padding,
            y,
            self._config.choice_width,
            self._config.choice_height,
        )

    # -------------------------------------------------------------------------
    # Accessibility
    # -------------------------------------------------------------------------

    def _announce_choices(self) -> None:
        """Announce choices to screen reader."""
        if not self._choices:
            return

        announcement = f"Choose from {len(self._choices)} options: "
        for i, choice in enumerate(self._choices):
            status = ""
            if choice.locked:
                status = " (locked)"
            elif not choice.enabled:
                status = " (unavailable)"
            announcement += f"Option {i + 1}: {choice.text}{status}. "

        self.announce_to_screen_reader(announcement, "assertive")

    def _announce_current_choice(self) -> None:
        """Announce currently selected choice."""
        if not self._choices or self._selected_index < 0:
            return

        choice = self._choices[self._selected_index]
        announcement = f"Option {self._selected_index + 1}: {choice.text}"

        if choice.consequence_hint:
            announcement += f". {choice.consequence_hint}"

        self.announce_to_screen_reader(announcement, "polite")

    # -------------------------------------------------------------------------
    # Event Recording
    # -------------------------------------------------------------------------

    def _record_event(
        self,
        event_name: str,
        choice_id: Optional[str] = None,
        choice_index: int = -1,
        **details: Any,
    ) -> None:
        """Record a choice event."""
        event = ChoiceEvent(
            name=event_name,
            timestamp=time.time(),
            choice_id=choice_id,
            choice_index=choice_index,
            details=details,
        )
        self._events.append(event)

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get choice event history."""
        return [
            {
                "name": e.name,
                "timestamp": e.timestamp,
                "choice_id": e.choice_id,
                "choice_index": e.choice_index,
                **e.details,
            }
            for e in self._events
        ]
