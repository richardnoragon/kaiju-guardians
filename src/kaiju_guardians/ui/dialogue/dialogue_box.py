"""
Dialogue Box Component

Core dialogue display component with character portraits, text animation,
and full accessibility support.

Features:
- Character portrait display with emotion states
- Text speed control (slow/medium/fast/instant)
- Typewriter text animation
- Skip and auto-advance options
- Keyboard/controller navigation
- Screen reader support
- Multi-language subtitle readiness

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

from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    AnimationPresets,
    EasingType,
    apply_easing,
)
from kaiju_guardians.ui.core.ui_component_base import AccessibilityInfo, UIComponentBase
from kaiju_guardians.ui.interfaces import IUITheme, UIEventType
from kaiju_guardians.ui.themes.default_theme import DefaultTheme

# -----------------------------------------------------------------------------
# Enums and Constants
# -----------------------------------------------------------------------------


class TextSpeed(Enum):
    """Text reveal speed options."""

    # VIS-007 A06: Standardized timing - 30ms per character base
    SLOW = 20  # Characters per second (50ms per char)
    MEDIUM = 33  # Characters per second (30ms per char - standard)
    FAST = 66  # Characters per second (15ms per char)
    INSTANT = 9999  # Effectively instant


class DialogueState(Enum):
    """Current state of the dialogue box."""

    HIDDEN = auto()
    APPEARING = auto()
    TYPING = auto()
    WAITING = auto()  # Text complete, waiting for input
    CHOICE = auto()  # Showing choices
    DISAPPEARING = auto()


class CharacterEmotion(Enum):
    """Character portrait emotion states."""

    NEUTRAL = auto()
    HAPPY = auto()
    SAD = auto()
    ANGRY = auto()
    SURPRISED = auto()
    THINKING = auto()
    DETERMINED = auto()


class PortraitPosition(Enum):
    """Position of character portrait relative to dialogue box."""

    LEFT = auto()
    RIGHT = auto()
    CENTER = auto()
    NONE = auto()


# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------


@dataclass
class DialogueEntry:
    """A single dialogue entry to display."""

    text: str
    speaker_name: str
    speaker_id: str = ""
    emotion: CharacterEmotion = CharacterEmotion.NEUTRAL
    portrait_position: PortraitPosition = PortraitPosition.LEFT
    voice_clip: Optional[str] = None  # Audio file path
    lip_sync_data: Optional[Dict[float, str]] = None  # Timestamp -> phoneme
    auto_advance_delay: Optional[float] = None  # Auto-advance after N seconds
    text_color: Optional[pygame.Color] = None
    speaker_color: Optional[pygame.Color] = None

    # Localization support
    text_key: str = ""  # Localization key for text
    localized_text: Dict[str, str] = field(default_factory=dict)


@dataclass
class DialogueBoxConfig:
    """Configuration for dialogue box appearance and behavior."""

    # Dimensions
    width: int = 800
    height: int = 180
    portrait_size: int = 120
    padding: int = 20

    # Positioning
    position_x: int = 0  # 0 = centered
    position_y: int = 0  # 0 = bottom of screen with margin
    bottom_margin: int = 40

    # Animation
    appear_duration: float = 0.25  # VIS-007 A07: Slightly faster appear
    disappear_duration: float = 0.2
    text_speed: TextSpeed = TextSpeed.MEDIUM
    # VIS-007 A07: Portrait-specific animation timing
    portrait_appear_duration: float = 0.3  # Slightly behind box
    portrait_easing: str = "ease_out"  # Smooth deceleration

    # Behavior
    auto_advance: bool = False
    auto_advance_delay: float = 3.0
    skip_enabled: bool = True
    click_to_advance: bool = True

    # Visual - colors use theme defaults as fallback
    # Note: These defaults provide fallback when no theme is available
    # Prefer passing theme to DialogueBox for consistent styling
    background_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(
            20, 25, 35, 230
        )  # Fallback: dark semi-transparent
    )
    border_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(80, 100, 140)  # Fallback: muted blue
    )
    border_width: int = 2
    border_radius: int = 12

    # Text - colors use theme defaults as fallback
    text_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(240, 240, 255)  # Fallback: light gray
    )
    speaker_color: pygame.Color = field(
        default_factory=lambda: pygame.Color(255, 200, 100)  # Fallback: gold accent
    )
    font_size: int = 20  # Typography.H5
    speaker_font_size: int = 20  # Typography.H5
    line_spacing: float = 1.4

    # Accessibility
    show_continue_hint: bool = True
    continue_hint_text: str = "Press SPACE or ENTER to continue"

    # Audio
    typing_sound: Optional[str] = None
    advance_sound: Optional[str] = None


@dataclass
class DialogueEvent:
    """Event emitted by dialogue system."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        result = {"name": self.name, "timestamp": self.timestamp}
        result.update(self.details)
        return result


DialogueCallback = Callable[[DialogueEvent], None]


# -----------------------------------------------------------------------------
# Main Dialogue Box Component
# -----------------------------------------------------------------------------


class DialogueBox(UIComponentBase):
    """
    Main dialogue display component.

    Features:
    - Character portrait display with emotion states
    - Typewriter text animation with configurable speed
    - Speaker name display with custom colors
    - Continue prompt with accessibility hints
    - Auto-advance and skip options
    - Full keyboard/controller navigation
    - Screen reader announcements
    - Multi-language support

    Accessibility:
    - WCAG 2.1 AA compliant
    - Screen reader live region announcements
    - Keyboard navigation (Space/Enter to advance, Escape to skip)
    - Configurable text speed including instant
    - High contrast support
    """

    TYPING_SOUND_INTERVAL = 0.05  # Seconds between typing sounds
    CONTINUE_HINT_BLINK_RATE = 1.5  # Blinks per second

    def __init__(
        self,
        screen_size: Tuple[int, int],
        config: Optional[DialogueBoxConfig] = None,
        theme: Optional[IUITheme] = None,
        event_callback: Optional[DialogueCallback] = None,
        component_id: Optional[str] = None,
    ):
        """
        Initialize dialogue box.

        Args:
            screen_size: Screen dimensions for positioning
            config: Dialogue box configuration
            theme: UI theme for styling
            event_callback: Callback for dialogue events
            component_id: Unique component identifier
        """
        self._config = config or DialogueBoxConfig()
        self._screen_size = screen_size
        self._theme = theme or DefaultTheme()
        self._event_callback = event_callback

        # Calculate position
        box_x = self._config.position_x or (screen_size[0] - self._config.width) // 2
        box_y = self._config.position_y or (
            screen_size[1] - self._config.height - self._config.bottom_margin
        )

        super().__init__(
            component_id=component_id or "dialogue_box",
            position=(box_x, box_y),
            size=(self._config.width, self._config.height),
            focusable=True,
            accessible_name="Dialogue",
            accessible_role="dialog",
            accessible_description="Game dialogue display",
        )

        # State
        self._state = DialogueState.HIDDEN
        self._current_entry: Optional[DialogueEntry] = None
        self._text_progress = 0.0  # Characters revealed (float for smooth)
        self._waiting_timer = 0.0
        self._animation_progress = 0.0
        self._continue_hint_timer = 0.0
        self._last_typing_sound_time = 0.0

        # Portrait
        self._portrait_surface: Optional[pygame.Surface] = None
        self._portrait_cache: Dict[str, pygame.Surface] = {}

        # Cached surfaces
        self._box_surface: Optional[pygame.Surface] = None
        self._text_surface: Optional[pygame.Surface] = None
        self._needs_redraw = True

        # Font caching
        self._font: Optional[pygame.font.Font] = None
        self._speaker_font: Optional[pygame.font.Font] = None
        self._hint_font: Optional[pygame.font.Font] = None

        # Event history
        self._events: List[DialogueEvent] = []
        self._max_events = 50

        self._init_fonts()

    def _init_fonts(self) -> None:
        """Initialize fonts."""
        pygame.font.init()
        self._font = self._theme.get_font("default", self._config.font_size)
        self._speaker_font = self._theme.get_font(
            "default", self._config.speaker_font_size
        )
        self._hint_font = self._theme.get_font("default", 14)

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def show_dialogue(self, entry: DialogueEntry) -> None:
        """
        Show a dialogue entry with animation.

        Args:
            entry: Dialogue entry to display
        """
        self._current_entry = entry
        self._text_progress = 0.0
        self._waiting_timer = 0.0
        self._animation_progress = 0.0
        self._needs_redraw = True

        # Load portrait if specified
        self._load_portrait(entry)

        # Start appear animation or go straight to typing
        if self._state == DialogueState.HIDDEN:
            self._state = DialogueState.APPEARING
        else:
            self._state = DialogueState.TYPING

        # Announce to screen readers
        self._announce_dialogue(entry)

        self._record_event(
            "dialogue_shown",
            speaker=entry.speaker_name,
            text_length=len(entry.text),
        )

    def advance(self) -> bool:
        """
        Advance dialogue (complete text or move to next).

        Returns:
            True if dialogue was advanced, False if already complete
        """
        if self._state == DialogueState.TYPING:
            # Skip to end of text
            if self._current_entry:
                self._text_progress = len(self._current_entry.text)
                self._state = DialogueState.WAITING
                self._needs_redraw = True
                self._record_event("dialogue_text_completed", skipped=True)
                return True

        elif self._state == DialogueState.WAITING:
            # Signal that dialogue is complete
            self._record_event("dialogue_advanced")
            return True

        return False

    def skip(self) -> None:
        """Skip current dialogue immediately."""
        if not self._config.skip_enabled:
            return

        self._state = DialogueState.DISAPPEARING
        self._animation_progress = 0.0
        self._record_event("dialogue_skipped")

    def hide(self) -> None:
        """Hide dialogue box with animation."""
        if self._state != DialogueState.HIDDEN:
            self._state = DialogueState.DISAPPEARING
            self._animation_progress = 0.0

    def hide_immediate(self) -> None:
        """Hide dialogue box immediately."""
        self._state = DialogueState.HIDDEN
        self._current_entry = None
        self._needs_redraw = True

    def set_text_speed(self, speed: TextSpeed) -> None:
        """Set text reveal speed."""
        self._config.text_speed = speed
        self._record_event("text_speed_changed", speed=speed.name)

    def set_auto_advance(self, enabled: bool, delay: float = 3.0) -> None:
        """Configure auto-advance behavior."""
        self._config.auto_advance = enabled
        self._config.auto_advance_delay = delay

    @property
    def state(self) -> DialogueState:
        """Get current dialogue state."""
        return self._state

    @property
    def is_visible(self) -> bool:
        """Check if dialogue box is visible."""
        return self._state != DialogueState.HIDDEN

    @property
    def is_waiting(self) -> bool:
        """Check if waiting for input to advance."""
        return self._state == DialogueState.WAITING

    @property
    def text_complete(self) -> bool:
        """Check if all text has been revealed."""
        if not self._current_entry:
            return True
        return int(self._text_progress) >= len(self._current_entry.text)

    # -------------------------------------------------------------------------
    # Portrait Management
    # -------------------------------------------------------------------------

    def _load_portrait(self, entry: DialogueEntry) -> None:
        """Load character portrait for the entry."""
        if entry.portrait_position == PortraitPosition.NONE:
            self._portrait_surface = None
            return

        # Generate cache key
        cache_key = f"{entry.speaker_id}_{entry.emotion.name}"

        if cache_key in self._portrait_cache:
            self._portrait_surface = self._portrait_cache[cache_key]
            return

        # Create placeholder portrait
        # In full implementation, would load from assets
        portrait = self._create_placeholder_portrait(entry)
        self._portrait_cache[cache_key] = portrait
        self._portrait_surface = portrait

    def _create_placeholder_portrait(
        self,
        entry: DialogueEntry,
    ) -> pygame.Surface:
        """Create placeholder portrait surface."""
        size = self._config.portrait_size
        surface = pygame.Surface((size, size), pygame.SRCALPHA)

        # Background circle
        center = size // 2
        # Use theme color with fallback
        bg_circle_color = (
            self._theme.get_color("background")
            if self._theme
            else pygame.Color(60, 70, 90)
        )
        pygame.draw.circle(
            surface,
            bg_circle_color,
            (center, center),
            center - 4,
        )

        # Initial letter
        font = self._theme.get_font("default", 48)
        initial = entry.speaker_name[0].upper() if entry.speaker_name else "?"

        # Color based on emotion - use theme semantic colors where applicable
        if self._theme:
            emotion_colors = {
                CharacterEmotion.NEUTRAL: self._theme.get_color("text"),
                CharacterEmotion.HAPPY: self._theme.get_color(
                    "warning"
                ),  # Gold/yellow for happy
                CharacterEmotion.SAD: self._theme.get_color("primary"),
                CharacterEmotion.ANGRY: self._theme.get_color("error"),
                CharacterEmotion.SURPRISED: self._theme.get_color("accent"),
                CharacterEmotion.THINKING: self._theme.get_color("primary"),
                CharacterEmotion.DETERMINED: self._theme.get_color("accent"),
            }
        else:
            emotion_colors = {
                CharacterEmotion.NEUTRAL: pygame.Color(200, 200, 220),
                CharacterEmotion.HAPPY: pygame.Color(255, 230, 100),
                CharacterEmotion.SAD: pygame.Color(100, 150, 200),
                CharacterEmotion.ANGRY: pygame.Color(255, 100, 100),
                CharacterEmotion.SURPRISED: pygame.Color(255, 200, 150),
                CharacterEmotion.THINKING: pygame.Color(150, 200, 255),
                CharacterEmotion.DETERMINED: pygame.Color(255, 180, 100),
            }
        default_color = (
            self._theme.get_color("text")
            if self._theme
            else pygame.Color(200, 200, 220)
        )
        text_color = emotion_colors.get(
            entry.emotion,
            default_color,
        )

        text_surf = font.render(initial, True, text_color)
        text_rect = text_surf.get_rect(center=(center, center))
        surface.blit(text_surf, text_rect)

        # Border - use theme border color
        border_color = (
            self._theme.get_color("border")
            if self._theme
            else pygame.Color(100, 120, 160)
        )
        pygame.draw.circle(
            surface,
            border_color,
            (center, center),
            center - 4,
            width=3,
        )

        return surface

    def load_portrait_image(
        self,
        speaker_id: str,
        emotion: CharacterEmotion,
        image_path: str,
    ) -> None:
        """
        Pre-load a portrait image.

        Args:
            speaker_id: Character identifier
            emotion: Emotion state for this portrait
            image_path: Path to portrait image file
        """
        try:
            image = pygame.image.load(image_path)
            image = pygame.transform.scale(
                image,
                (self._config.portrait_size, self._config.portrait_size),
            )
            cache_key = f"{speaker_id}_{emotion.name}"
            self._portrait_cache[cache_key] = image
        except pygame.error as e:
            self._record_event(
                "portrait_load_failed",
                speaker_id=speaker_id,
                error=str(e),
            )

    # -------------------------------------------------------------------------
    # Update and Animation
    # -------------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update dialogue box state and animations."""
        super().update(delta_time)

        if self._state == DialogueState.HIDDEN:
            return

        self._continue_hint_timer += delta_time

        if self._state == DialogueState.APPEARING:
            self._update_appear_animation(delta_time)

        elif self._state == DialogueState.TYPING:
            self._update_typing(delta_time)

        elif self._state == DialogueState.WAITING:
            self._update_waiting(delta_time)

        elif self._state == DialogueState.DISAPPEARING:
            self._update_disappear_animation(delta_time)

    def _update_appear_animation(self, delta_time: float) -> None:
        """Update appear animation with easing."""
        self._animation_progress += delta_time / self._config.appear_duration
        self._needs_redraw = True

        if self._animation_progress >= 1.0:
            self._animation_progress = 1.0
            self._state = DialogueState.TYPING

    def _get_eased_animation_progress(self) -> float:
        """Get eased animation progress for smooth transitions."""
        # VIS-007 A07: Apply ease-out for smooth deceleration
        return apply_easing(self._animation_progress, EasingType.EASE_OUT)

    def _update_typing(self, delta_time: float) -> None:
        """Update text typing animation."""
        if not self._current_entry:
            return

        chars_per_second = self._config.text_speed.value
        self._text_progress += chars_per_second * delta_time
        self._needs_redraw = True

        # Play typing sound
        current_time = time.time()
        if current_time - self._last_typing_sound_time >= self.TYPING_SOUND_INTERVAL:
            self._last_typing_sound_time = current_time
            # Would trigger sound here

        # Check if complete
        if int(self._text_progress) >= len(self._current_entry.text):
            self._text_progress = len(self._current_entry.text)
            self._state = DialogueState.WAITING
            self._waiting_timer = 0.0
            self._record_event("dialogue_text_completed", skipped=False)

    def _update_waiting(self, delta_time: float) -> None:
        """Update waiting state for auto-advance."""
        if not self._config.auto_advance:
            return

        self._waiting_timer += delta_time

        # Check entry-specific auto-advance
        entry_delay = (
            self._current_entry.auto_advance_delay if self._current_entry else None
        )
        delay = entry_delay or self._config.auto_advance_delay

        if self._waiting_timer >= delay:
            self._record_event("dialogue_auto_advanced")
            self._fire_event(UIEventType.VALUE_CHANGED, {"action": "auto_advance"})

    def _update_disappear_animation(self, delta_time: float) -> None:
        """Update disappear animation."""
        self._animation_progress += delta_time / self._config.disappear_duration
        self._needs_redraw = True

        if self._animation_progress >= 1.0:
            self._state = DialogueState.HIDDEN
            self._current_entry = None
            self._record_event("dialogue_hidden")

    # -------------------------------------------------------------------------
    # Rendering
    # -------------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        """Render dialogue box."""
        if self._state == DialogueState.HIDDEN:
            return

        self._ensure_surfaces()

        # Calculate animation offset
        offset_y = 0
        alpha = 255

        if self._state == DialogueState.APPEARING:
            # VIS-007 A07: Slide up animation with easing
            eased = self._get_eased_animation_progress()
            offset_y = int((1.0 - eased) * 30)
            alpha = int(eased * 255)

        elif self._state == DialogueState.DISAPPEARING:
            # VIS-007 A07: Fade out with easing
            eased = apply_easing(self._animation_progress, EasingType.EASE_IN)
            offset_y = int(eased * 30)
            alpha = int((1.0 - eased) * 255)

        # Render with offset and alpha
        render_pos = (self.position[0], self.position[1] + offset_y)

        if alpha < 255:
            # Create temporary surface with alpha
            temp = pygame.Surface(self.size, pygame.SRCALPHA)
            self._render_to_surface(temp)
            temp.set_alpha(alpha)
            surface.blit(temp, render_pos)
        else:
            # Direct render
            self._render_to_surface(surface, render_pos)

    def _ensure_surfaces(self) -> None:
        """Create or update cached surfaces."""
        if self._box_surface is None:
            self._box_surface = pygame.Surface(self.size, pygame.SRCALPHA)
            self._needs_redraw = True

        if not self._needs_redraw:
            return

        self._render_box()
        self._needs_redraw = False

    def _render_to_surface(
        self,
        surface: pygame.Surface,
        offset: Tuple[int, int] = (0, 0),
    ) -> None:
        """Render all dialogue elements to surface."""
        if self._box_surface:
            surface.blit(self._box_surface, offset)

    def _render_box(self) -> None:
        """Render the dialogue box contents."""
        self._box_surface.fill((0, 0, 0, 0))

        # Draw background
        box_rect = pygame.Rect(0, 0, self._config.width, self._config.height)
        pygame.draw.rect(
            self._box_surface,
            self._config.background_color,
            box_rect,
            border_radius=self._config.border_radius,
        )
        pygame.draw.rect(
            self._box_surface,
            self._config.border_color,
            box_rect,
            width=self._config.border_width,
            border_radius=self._config.border_radius,
        )

        if not self._current_entry:
            return

        # Calculate text area
        text_x = self._config.padding
        text_y = self._config.padding
        text_width = self._config.width - (self._config.padding * 2)

        # Adjust for portrait
        if (
            self._portrait_surface
            and self._current_entry.portrait_position != PortraitPosition.NONE
        ):
            portrait_margin = 16  # Design System v2.0: SpacingScale.LG
            portrait_x = self._config.padding
            portrait_y = (self._config.height - self._config.portrait_size) // 2

            if self._current_entry.portrait_position == PortraitPosition.LEFT:
                self._box_surface.blit(
                    self._portrait_surface,
                    (portrait_x, portrait_y),
                )
                text_x = portrait_x + self._config.portrait_size + portrait_margin
                text_width -= self._config.portrait_size + portrait_margin

            elif self._current_entry.portrait_position == PortraitPosition.RIGHT:
                portrait_x = (
                    self._config.width
                    - self._config.portrait_size
                    - self._config.padding
                )
                self._box_surface.blit(
                    self._portrait_surface,
                    (portrait_x, portrait_y),
                )
                text_width -= self._config.portrait_size + portrait_margin

        # Draw speaker name
        speaker_color = self._current_entry.speaker_color or self._config.speaker_color
        speaker_text = self._speaker_font.render(
            self._current_entry.speaker_name,
            True,
            speaker_color,
        )
        self._box_surface.blit(speaker_text, (text_x, text_y))
        text_y += speaker_text.get_height() + 8

        # Draw dialogue text with typewriter effect
        self._render_text(text_x, text_y, text_width)

        # Draw continue hint
        if self._state == DialogueState.WAITING and self._config.show_continue_hint:
            self._render_continue_hint()

    def _render_text(self, x: int, y: int, max_width: int) -> None:
        """Render dialogue text with typewriter effect."""
        if not self._current_entry:
            return

        text_color = self._current_entry.text_color or self._config.text_color

        # Get visible text
        visible_chars = int(self._text_progress)
        full_text = self._current_entry.text
        visible_text = full_text[:visible_chars]

        # Word wrap
        words = visible_text.split(" ")
        lines = []
        current_line = ""

        for word in words:
            test_line = current_line + word + " "
            test_width = self._font.size(test_line)[0]

            if test_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line.rstrip())
                current_line = word + " "

        if current_line:
            lines.append(current_line.rstrip())

        # Render lines
        line_height = int(self._font.get_height() * self._config.line_spacing)

        for i, line in enumerate(lines):
            line_surf = self._font.render(line, True, text_color)
            self._box_surface.blit(line_surf, (x, y + i * line_height))

    def _render_continue_hint(self) -> None:
        """Render blinking continue hint."""
        # Calculate blink
        blink = (self._continue_hint_timer * self.CONTINUE_HINT_BLINK_RATE) % 1.0
        if blink > 0.5:
            return  # Hidden during blink

        # Use theme text color with alpha for hint
        if self._theme:
            base_color = self._theme.get_color("text")
            hint_color = pygame.Color(base_color.r, base_color.g, base_color.b, 180)
        else:
            hint_color = pygame.Color(180, 180, 200, 180)
        hint_text = self._hint_font.render(
            self._config.continue_hint_text,
            True,
            hint_color,
        )

        hint_x = self._config.width - hint_text.get_width() - self._config.padding
        hint_y = self._config.height - hint_text.get_height() - 10

        self._box_surface.blit(hint_text, (hint_x, hint_y))

        # Draw small arrow indicator
        arrow_x = hint_x - 20
        arrow_y = hint_y + hint_text.get_height() // 2
        pygame.draw.polygon(
            self._box_surface,
            hint_color,
            [
                (arrow_x, arrow_y - 5),
                (arrow_x + 8, arrow_y),
                (arrow_x, arrow_y + 5),
            ],
        )

    # -------------------------------------------------------------------------
    # Event Handling
    # -------------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle pygame events."""
        if self._state == DialogueState.HIDDEN:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                return self.advance()
            elif event.key == pygame.K_ESCAPE and self._config.skip_enabled:
                self.skip()
                return True

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self._config.click_to_advance and self.contains_point(event.pos):
                return self.advance()

        return False

    # -------------------------------------------------------------------------
    # Accessibility
    # -------------------------------------------------------------------------

    def _announce_dialogue(self, entry: DialogueEntry) -> None:
        """Announce dialogue to screen readers."""
        announcement = f"{entry.speaker_name} says: {entry.text}"
        self.announce_to_screen_reader(announcement, "polite")

        # Update accessibility info
        self._accessibility.name = f"Dialogue from {entry.speaker_name}"
        self._accessibility.description = entry.text

    # -------------------------------------------------------------------------
    # Event Recording
    # -------------------------------------------------------------------------

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get dialogue event history."""
        return [e.to_dict() for e in self._events]

    def _record_event(self, event_name: str, **details: Any) -> None:
        """Record a dialogue event."""
        event = DialogueEvent(
            name=event_name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        if len(self._events) > self._max_events:
            self._events.pop(0)

        if self._event_callback:
            try:
                self._event_callback(event)
            except Exception:
                pass
