"""
Subtitle Overlay Component

Accessible subtitle display for voice acting and cutscenes.

Features:
- Multiple subtitle track support
- Configurable positioning and sizing
- Speaker identification with colors
- Font scaling for accessibility
- Background contrast options
- Multi-language support

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 22, 2025
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.core.ui_component_base import UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme
from kaiju_guardians.ui.themes.default_theme import DefaultTheme

# -----------------------------------------------------------------------------
# Enums and Constants
# -----------------------------------------------------------------------------


class SubtitlePosition(Enum):
    """Screen position for subtitles."""

    BOTTOM = auto()
    TOP = auto()
    CENTER = auto()
    CUSTOM = auto()


class SubtitleStyle(Enum):
    """Visual style preset for subtitles."""

    STANDARD = auto()  # Default readable style
    CINEMATIC = auto()  # Film-style centered
    GAME = auto()  # With speaker box
    ACCESSIBILITY = auto()  # High contrast, larger


class BackgroundStyle(Enum):
    """Subtitle background style."""

    NONE = auto()
    BOX = auto()  # Solid box behind text
    SHADOW = auto()  # Drop shadow only
    GRADIENT = auto()  # Gradient fade
    OUTLINE = auto()  # Text outline only


# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------


@dataclass
class SubtitleEntry:
    """A single subtitle entry."""

    text: str
    speaker_name: str = ""
    speaker_id: str = ""
    start_time: float = 0.0  # Seconds from start
    end_time: float = 0.0  # Seconds from start
    speaker_color: Optional[pygame.Color] = None

    # Styling overrides
    font_size: Optional[int] = None
    italic: bool = False

    # Localization
    text_key: str = ""
    localized_text: Dict[str, str] = field(default_factory=dict)


@dataclass
class SubtitleTrack:
    """A track of subtitles (e.g., dialogue, sound effects)."""

    track_id: str
    name: str
    entries: List[SubtitleEntry] = field(default_factory=list)
    enabled: bool = True
    speaker_colors: Dict[str, pygame.Color] = field(default_factory=dict)


@dataclass
class SubtitleConfig:
    """Configuration for subtitle display."""

    # Positioning
    position: SubtitlePosition = SubtitlePosition.BOTTOM
    custom_y: int = 0  # Used when position is CUSTOM
    margin_bottom: int = 50
    margin_top: int = 50
    margin_horizontal: int = 100

    # Sizing
    max_width: int = 800
    max_lines: int = 2

    # Font
    font_size: int = 20  # Typography.H5
    font_family: str = "default"
    line_spacing: float = 1.3

    # Colors - fallback values when theme not available
    # Note: These should be overridden with theme colors for consistency
    text_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(255, 255, 255)  # Fallback: white text
    )
    speaker_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(255, 200, 100)  # Fallback: gold accent
    )

    # Background - uses semi-transparent dark for readability
    background_style: BackgroundStyle = BackgroundStyle.BOX
    background_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(
            0, 0, 0, 180
        )  # Fallback: semi-transparent black
    )
    background_padding: int = 10
    background_radius: int = 6

    # Shadow/outline - for text visibility
    shadow_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(0, 0, 0, 200)  # Fallback: dark shadow
    )
    shadow_offset: int = 2
    outline_width: int = 2

    # Style preset
    style: SubtitleStyle = SubtitleStyle.STANDARD

    # Behavior
    fade_in_duration: float = 0.2
    fade_out_duration: float = 0.2
    show_speaker: bool = True
    speaker_on_new_line: bool = False

    # Accessibility
    scale_factor: float = 1.0  # User font scaling


@dataclass
class SubtitleEvent:
    """Event from subtitle system."""

    name: str
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)


# -----------------------------------------------------------------------------
# Main Subtitle Overlay Component
# -----------------------------------------------------------------------------


class SubtitleOverlay(UIComponentBase):
    """
    Subtitle display overlay for voice acting and cutscenes.

    Features:
    - Multiple concurrent subtitle tracks
    - Time-synced display with fade transitions
    - Speaker identification with customizable colors
    - Configurable positioning and styling
    - Accessibility scaling support
    - Multi-language ready

    Accessibility:
    - User-configurable font size scaling
    - High contrast background options
    - Screen reader announcements for new subtitles
    """

    def __init__(
        self,
        screen_size: Tuple[int, int],
        config: Optional[SubtitleConfig] = None,
        theme: Optional[IUITheme] = None,
        component_id: Optional[str] = None,
    ):
        """
        Initialize subtitle overlay.

        Args:
            screen_size: Screen dimensions
            config: Subtitle configuration
            theme: UI theme
            component_id: Unique identifier
        """
        self._config = config or SubtitleConfig()
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()

        super().__init__(
            component_id=component_id or "subtitle_overlay",
            position=(0, 0),
            size=screen_size,
            focusable=False,
            accessible_name="Subtitles",
            accessible_role="region",
            accessible_description="Subtitle display area",
        )

        # Tracks
        self._tracks: Dict[str, SubtitleTrack] = {}

        # Current display state
        self._active_entries: List[Tuple[SubtitleEntry, str]] = []  # (entry, track_id)
        self._current_time = 0.0
        self._playback_active = False

        # Animation state per entry
        self._entry_alphas: Dict[int, float] = {}  # entry hash -> alpha

        # Cached surfaces
        self._subtitle_surface: Optional[pygame.Surface] = None
        self._needs_redraw = True

        # Fonts
        self._font: Optional[pygame.font.Font] = None
        self._speaker_font: Optional[pygame.font.Font] = None

        # Events
        self._events: List[SubtitleEvent] = []
        self._last_announced_text = ""

        self._init_fonts()
        self._apply_style_preset()

    def _init_fonts(self) -> None:
        """Initialize fonts."""
        pygame.font.init()
        scaled_size = int(self._config.font_size * self._config.scale_factor)
        self._font = self._theme.get_font(
            self._config.font_family,
            scaled_size,
        )
        self._speaker_font = self._theme.get_font(
            self._config.font_family,
            scaled_size,
        )

    def _apply_style_preset(self) -> None:
        """Apply visual style preset."""
        if self._config.style == SubtitleStyle.CINEMATIC:
            self._config.position = SubtitlePosition.BOTTOM
            self._config.background_style = BackgroundStyle.SHADOW
            self._config.margin_bottom = 80

        elif self._config.style == SubtitleStyle.ACCESSIBILITY:
            self._config.background_style = BackgroundStyle.BOX
            # High contrast background for accessibility - darker for better readability
            if self._theme:
                base_bg = self._theme.get_color("background")
                self._config.background_color = pygame.Color(
                    base_bg.r, base_bg.g, base_bg.b, 220
                )
            else:
                self._config.background_color = pygame.Color(0, 0, 0, 220)
            self._config.font_size = 24  # Typography.H4
            self._init_fonts()

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def add_track(self, track: SubtitleTrack) -> None:
        """
        Add a subtitle track.

        Args:
            track: Subtitle track to add
        """
        self._tracks[track.track_id] = track
        self._record_event("track_added", track_id=track.track_id)

    def remove_track(self, track_id: str) -> None:
        """Remove a subtitle track."""
        if track_id in self._tracks:
            del self._tracks[track_id]
            self._record_event("track_removed", track_id=track_id)

    def set_track_enabled(self, track_id: str, enabled: bool) -> None:
        """Enable or disable a track."""
        if track_id in self._tracks:
            self._tracks[track_id].enabled = enabled
            self._needs_redraw = True

    def set_time(self, time_seconds: float) -> None:
        """
        Set the current playback time.

        Args:
            time_seconds: Current time in seconds
        """
        old_time = self._current_time
        self._current_time = time_seconds

        # Update active entries
        self._update_active_entries()

        # Check for new entries to announce
        if time_seconds > old_time:
            self._check_announcements()

    def start_playback(self, start_time: float = 0.0) -> None:
        """Start subtitle playback."""
        self._current_time = start_time
        self._playback_active = True
        self._update_active_entries()

    def stop_playback(self) -> None:
        """Stop subtitle playback."""
        self._playback_active = False
        self._active_entries = []
        self._needs_redraw = True

    def show_subtitle(
        self,
        text: str,
        duration: float = 3.0,
        speaker: str = "",
        track_id: str = "default",
    ) -> None:
        """
        Show a one-off subtitle immediately.

        Args:
            text: Subtitle text
            duration: How long to show
            speaker: Speaker name
            track_id: Track to use
        """
        entry = SubtitleEntry(
            text=text,
            speaker_name=speaker,
            start_time=self._current_time,
            end_time=self._current_time + duration,
        )

        # Add to temporary track
        if track_id not in self._tracks:
            self._tracks[track_id] = SubtitleTrack(
                track_id=track_id,
                name="Dynamic",
            )

        self._tracks[track_id].entries.append(entry)
        self._update_active_entries()

    def clear_all(self) -> None:
        """Clear all subtitles and tracks."""
        self._tracks.clear()
        self._active_entries = []
        self._entry_alphas = {}
        self._needs_redraw = True

    def set_scale_factor(self, scale: float) -> None:
        """Set accessibility font scaling."""
        self._config.scale_factor = max(0.5, min(2.0, scale))
        self._init_fonts()
        self._needs_redraw = True

    @property
    def is_active(self) -> bool:
        """Check if any subtitles are showing."""
        return len(self._active_entries) > 0

    @property
    def current_time(self) -> float:
        """Get current playback time."""
        return self._current_time

    @property
    def tracks(self) -> Dict[str, SubtitleTrack]:
        """Get all tracks."""
        return self._tracks.copy()

    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------

    def _update_active_entries(self) -> None:
        """Update which entries are currently active."""
        new_active = []

        for track_id, track in self._tracks.items():
            if not track.enabled:
                continue

            for entry in track.entries:
                if entry.start_time <= self._current_time < entry.end_time:
                    new_active.append((entry, track_id))

        # Check if changed
        if new_active != self._active_entries:
            self._active_entries = new_active
            self._needs_redraw = True

    def _check_announcements(self) -> None:
        """Check for new subtitles to announce to screen reader."""
        for entry, track_id in self._active_entries:
            text_key = f"{entry.speaker_name}:{entry.text}"
            if text_key != self._last_announced_text:
                self._announce_subtitle(entry)
                self._last_announced_text = text_key
                break

    def _announce_subtitle(self, entry: SubtitleEntry) -> None:
        """Announce subtitle to screen reader."""
        if entry.speaker_name:
            announcement = f"{entry.speaker_name}: {entry.text}"
        else:
            announcement = entry.text

        self.announce_to_screen_reader(announcement, "polite")

    # -------------------------------------------------------------------------
    # Update
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update subtitle display."""
        super().update(delta_time)

        if self._playback_active:
            self._current_time += delta_time
            self._update_active_entries()

        # Update fade animations
        self._update_fades(delta_time)

    def _update_fades(self, delta_time: float) -> None:
        """Update fade in/out animations."""
        for entry, track_id in self._active_entries:
            entry_hash = hash((entry.text, entry.start_time))

            # Calculate target alpha based on time position
            time_in_entry = self._current_time - entry.start_time
            time_to_end = entry.end_time - self._current_time

            if time_in_entry < self._config.fade_in_duration:
                target_alpha = time_in_entry / self._config.fade_in_duration
            elif time_to_end < self._config.fade_out_duration:
                target_alpha = time_to_end / self._config.fade_out_duration
            else:
                target_alpha = 1.0

            current = self._entry_alphas.get(entry_hash, 0.0)
            if abs(current - target_alpha) > 0.01:
                self._entry_alphas[entry_hash] = target_alpha
                self._needs_redraw = True

    # -------------------------------------------------------------------------
    # Rendering
    # -------------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        """Render subtitles."""
        if not self._active_entries:
            return

        self._render_subtitles(surface)

    def _render_subtitles(self, surface: pygame.Surface) -> None:
        """Render all active subtitles."""
        # Group entries by track for stacking
        track_entries: Dict[str, List[SubtitleEntry]] = {}

        for entry, track_id in self._active_entries:
            if track_id not in track_entries:
                track_entries[track_id] = []
            track_entries[track_id].append(entry)

        # Render each entry
        y_offset = 0
        for track_id, entries in track_entries.items():
            track = self._tracks.get(track_id)

            for entry in entries:
                height = self._render_subtitle_entry(
                    surface,
                    entry,
                    track,
                    y_offset,
                )
                y_offset += height + 5

    def _render_subtitle_entry(
        self,
        surface: pygame.Surface,
        entry: SubtitleEntry,
        track: Optional[SubtitleTrack],
        stack_offset: int,
    ) -> int:
        """
        Render a single subtitle entry.

        Returns:
            Height of rendered subtitle
        """
        entry_hash = hash((entry.text, entry.start_time))
        alpha = self._entry_alphas.get(entry_hash, 1.0)

        # Get speaker color
        speaker_color = entry.speaker_color
        if not speaker_color and track and entry.speaker_id in track.speaker_colors:
            speaker_color = track.speaker_colors[entry.speaker_id]
        if not speaker_color:
            speaker_color = self._config.speaker_color

        # Build display text
        if self._config.show_speaker and entry.speaker_name:
            if self._config.speaker_on_new_line:
                display_text = f"{entry.speaker_name}:\n{entry.text}"
            else:
                display_text = f"{entry.speaker_name}: {entry.text}"
        else:
            display_text = entry.text

        # Word wrap
        lines = self._word_wrap(display_text, self._config.max_width)
        lines = lines[: self._config.max_lines]

        # Calculate dimensions
        line_height = int(self._font.get_height() * self._config.line_spacing)
        total_height = line_height * len(lines)

        max_line_width = max(self._font.size(line)[0] for line in lines)

        # Calculate position
        x = (self._screen_size[0] - max_line_width) // 2

        if self._config.position == SubtitlePosition.BOTTOM:
            y = (
                self._screen_size[1]
                - self._config.margin_bottom
                - total_height
                - stack_offset
            )
        elif self._config.position == SubtitlePosition.TOP:
            y = self._config.margin_top + stack_offset
        elif self._config.position == SubtitlePosition.CENTER:
            y = (self._screen_size[1] - total_height) // 2 + stack_offset
        else:
            y = self._config.custom_y + stack_offset

        # Render background
        if self._config.background_style != BackgroundStyle.NONE:
            self._render_background(
                surface,
                x,
                y,
                max_line_width,
                total_height,
                alpha,
            )

        # Render text
        for i, line in enumerate(lines):
            line_y = y + i * line_height
            self._render_text_line(
                surface,
                line,
                x + (max_line_width - self._font.size(line)[0]) // 2,
                line_y,
                alpha,
                entry.speaker_name if i == 0 and self._config.show_speaker else None,
                speaker_color,
            )

        return total_height + self._config.background_padding * 2

    def _render_background(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: float,
    ) -> None:
        """Render subtitle background."""
        padding = self._config.background_padding

        if self._config.background_style == BackgroundStyle.BOX:
            bg_color = self._config.background_color
            bg_color = pygame.Color(
                bg_color.r,
                bg_color.g,
                bg_color.b,
                int(bg_color.a * alpha),
            )

            bg_rect = pygame.Rect(
                x - padding,
                y - padding // 2,
                width + padding * 2,
                height + padding,
            )

            bg_surface = pygame.Surface(
                (bg_rect.width, bg_rect.height),
                pygame.SRCALPHA,
            )
            pygame.draw.rect(
                bg_surface,
                bg_color,
                (0, 0, bg_rect.width, bg_rect.height),
                border_radius=self._config.background_radius,
            )
            surface.blit(bg_surface, bg_rect.topleft)

        elif self._config.background_style == BackgroundStyle.GRADIENT:
            # Gradient from transparent to background color
            grad_height = height + padding * 2
            for i in range(grad_height):
                t = i / grad_height
                alpha_mult = t * t  # Quadratic fade
                color = self._config.background_color
                line_color = pygame.Color(
                    color.r,
                    color.g,
                    color.b,
                    int(color.a * alpha_mult * alpha),
                )
                pygame.draw.line(
                    surface,
                    line_color,
                    (x - padding, y - padding + i),
                    (x + width + padding, y - padding + i),
                )

    def _render_text_line(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        alpha: float,
        speaker: Optional[str],
        speaker_color: pygame.Color,
    ) -> None:
        """Render a single line of text."""
        # Shadow/outline first
        if self._config.background_style in (
            BackgroundStyle.SHADOW,
            BackgroundStyle.NONE,
        ):
            shadow_color = self._config.shadow_color
            shadow_color = pygame.Color(
                shadow_color.r,
                shadow_color.g,
                shadow_color.b,
                int(shadow_color.a * alpha),
            )

            for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 2)]:
                offset = self._config.shadow_offset
                shadow_surf = self._font.render(text, True, shadow_color)
                surface.blit(shadow_surf, (x + dx * offset, y + dy * offset))

        # Main text
        if speaker and text.startswith(speaker):
            # Render speaker name in different color
            speaker_part = f"{speaker}:"
            rest_part = text[len(speaker_part) :].lstrip()

            speaker_surf = self._speaker_font.render(
                speaker_part,
                True,
                pygame.Color(
                    speaker_color.r,
                    speaker_color.g,
                    speaker_color.b,
                    int(255 * alpha),
                ),
            )
            surface.blit(speaker_surf, (x, y))

            if rest_part:
                text_surf = self._font.render(
                    rest_part,
                    True,
                    pygame.Color(
                        self._config.text_color.r,
                        self._config.text_color.g,
                        self._config.text_color.b,
                        int(255 * alpha),
                    ),
                )
                surface.blit(text_surf, (x + speaker_surf.get_width() + 5, y))
        else:
            text_color = pygame.Color(
                self._config.text_color.r,
                self._config.text_color.g,
                self._config.text_color.b,
                int(255 * alpha),
            )
            text_surf = self._font.render(text, True, text_color)
            surface.blit(text_surf, (x, y))

    def _word_wrap(self, text: str, max_width: int) -> List[str]:
        """Word wrap text to fit max width."""
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            if word == "\n":
                if current_line:
                    lines.append(current_line.strip())
                    current_line = ""
                continue

            test_line = current_line + word + " "
            if self._font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line.strip())
                current_line = word + " "

        if current_line.strip():
            lines.append(current_line.strip())

        return lines if lines else [""]

    # -------------------------------------------------------------------------
    # Event Recording
    # -------------------------------------------------------------------------

    def _record_event(self, event_name: str, **details: Any) -> None:
        """Record a subtitle event."""
        event = SubtitleEvent(
            name=event_name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get subtitle event history."""
        return [
            {"name": e.name, "timestamp": e.timestamp, **e.details}
            for e in self._events
        ]


# -----------------------------------------------------------------------------
# Subtitle Language Support
# -----------------------------------------------------------------------------


class SubtitleLanguageManager:
    """
    Manages subtitle localization.

    Provides utilities for loading and switching between
    different language subtitle tracks.
    """

    def __init__(self):
        """Initialize language manager."""
        self._current_language = "en"
        self._available_languages: Dict[str, str] = {"en": "English"}
        self._language_tracks: Dict[str, Dict[str, SubtitleTrack]] = {}

    def set_language(self, language_code: str) -> bool:
        """
        Set current subtitle language.

        Args:
            language_code: ISO 639-1 language code

        Returns:
            True if language was set successfully
        """
        if language_code not in self._available_languages:
            return False

        self._current_language = language_code
        return True

    def add_language(
        self,
        code: str,
        name: str,
        tracks: Dict[str, SubtitleTrack],
    ) -> None:
        """
        Add a language with its subtitle tracks.

        Args:
            code: ISO 639-1 language code
            name: Display name for language
            tracks: Subtitle tracks for this language
        """
        self._available_languages[code] = name
        self._language_tracks[code] = tracks

    def get_track(self, track_id: str) -> Optional[SubtitleTrack]:
        """Get a track in current language."""
        lang_tracks = self._language_tracks.get(self._current_language, {})
        return lang_tracks.get(track_id)

    @property
    def current_language(self) -> str:
        """Get current language code."""
        return self._current_language

    @property
    def available_languages(self) -> Dict[str, str]:
        """Get available languages."""
        return self._available_languages.copy()
