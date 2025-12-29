"""
Satisfaction Rating Widget - Quick 1-5 Star Rating System

Provides a simple satisfaction rating widget for key gameplay moments:
- Visual star display (1-5 stars)
- Touch/click and keyboard support
- Configurable prompts and timing
- Accessibility support with screen reader labels

Triggers at configurable moments (level complete, boss defeat, etc.)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

import pygame

from kaiju_guardians.telemetry.ux.models import MotionReductionLevel
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_STAR_SIZE = 48
DEFAULT_STAR_SPACING = 8
DEFAULT_ANIMATION_DURATION = 0.2


class RatingTrigger(str, Enum):
    """Moments when satisfaction rating can be triggered."""

    LEVEL_COMPLETE = "level_complete"
    BOSS_DEFEAT = "boss_defeat"
    TUTORIAL_FINISH = "tutorial_finish"
    SESSION_END = "session_end"
    ACHIEVEMENT_UNLOCK = "achievement_unlock"
    CUTSCENE_END = "cutscene_end"
    PUZZLE_COMPLETE = "puzzle_complete"
    MANUAL = "manual"  # User-initiated


class RatingContext(str, Enum):
    """Context categories for satisfaction ratings."""

    GAMEPLAY = "gameplay"
    DIFFICULTY = "difficulty"
    VISUALS = "visuals"
    AUDIO = "audio"
    CONTROLS = "controls"
    OVERALL = "overall"
    STORY = "story"
    UI_UX = "ui_ux"


@dataclass(slots=True)
class SatisfactionRatingConfig:
    """Configuration for the satisfaction rating widget."""

    star_size: int = DEFAULT_STAR_SIZE
    star_spacing: int = DEFAULT_STAR_SPACING
    animation_duration: float = DEFAULT_ANIMATION_DURATION
    show_labels: bool = True
    enable_half_stars: bool = False  # Future feature
    auto_dismiss_delay: float = 3.0  # Seconds after rating selection
    sound_enabled: bool = True
    haptic_feedback: bool = True
    accessibility_labels: Dict[int, str] = field(
        default_factory=lambda: {
            1: "Very Unsatisfied",
            2: "Unsatisfied",
            3: "Neutral",
            4: "Satisfied",
            5: "Very Satisfied",
        }
    )
    star_colors: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {
            "empty": (100, 100, 100),
            "filled": (255, 215, 0),  # Gold
            "hover": (255, 235, 100),
        }
    )
    prompts: Dict[RatingContext, str] = field(
        default_factory=lambda: {
            RatingContext.GAMEPLAY: "How was the gameplay?",
            RatingContext.DIFFICULTY: "How was the difficulty?",
            RatingContext.VISUALS: "How were the visuals?",
            RatingContext.AUDIO: "How was the audio?",
            RatingContext.CONTROLS: "How were the controls?",
            RatingContext.OVERALL: "How was your overall experience?",
            RatingContext.STORY: "How was the story?",
            RatingContext.UI_UX: "How was the user interface?",
        }
    )


@dataclass(slots=True)
class SatisfactionRatingData:
    """Recorded satisfaction rating data."""

    rating_id: UUID
    tester_id: UUID
    session_id: UUID
    rating: int  # 1-5
    context: RatingContext
    trigger: RatingTrigger
    trigger_data: Optional[Dict[str, Any]] = None  # e.g., level_id, boss_id
    time_to_rate_seconds: float = 0.0  # How long user took to rate
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    consent_granted: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "rating_id": str(self.rating_id),
            "tester_id": str(self.tester_id),
            "session_id": str(self.session_id),
            "rating": self.rating,
            "context": self.context.value,
            "trigger": self.trigger.value,
            "trigger_data": self.trigger_data,
            "time_to_rate_seconds": round(self.time_to_rate_seconds, 2),
            "created_at": self.created_at.isoformat(),
            "consent_granted": self.consent_granted,
        }


class SatisfactionRatingWidget(MotionReductionMixin):
    """
    Interactive 1-5 star satisfaction rating widget.

    Features:
    - Visual star display with hover states
    - Keyboard navigation (arrows, enter)
    - Controller support (d-pad, A button)
    - Accessibility labels for screen readers
    - Animation on selection
    - Configurable appearance and behavior
    - Motion reduction support (WCAG 2.3.3)
    """

    # Animation durations (subject to motion reduction)
    _STAR_ANIMATION_MS = 200
    _WIDGET_SHOW_MS = 200
    _WIDGET_HIDE_MS = 150

    def __init__(
        self,
        tester_id: UUID,
        session_id: UUID,
        config: Optional[SatisfactionRatingConfig] = None,
    ) -> None:
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._tester_id = tester_id
        self._session_id = session_id
        self._config = config or SatisfactionRatingConfig()

        # Widget state
        self._visible = False
        self._selected_rating: Optional[int] = None
        self._hover_rating: int = 0
        self._focused_rating: int = 1  # For keyboard navigation
        self._current_context: RatingContext = RatingContext.OVERALL
        self._current_trigger: RatingTrigger = RatingTrigger.MANUAL
        self._trigger_data: Optional[Dict[str, Any]] = None
        self._show_timestamp: Optional[datetime] = None

        # Animation state
        self._animation_progress: float = 0.0
        self._animating: bool = False

        # Recorded ratings
        self._ratings: List[SatisfactionRatingData] = []
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._on_rating_complete: Optional[Callable[[SatisfactionRatingData], None]] = (
            None
        )
        self._consent_granted: bool = False

        # Star geometry (calculated on first render)
        self._star_rects: List[pygame.Rect] = []
        self._widget_rect: Optional[pygame.Rect] = None

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for rating widget events."""
        self._event_callbacks.append(callback)

    def set_on_rating_complete(
        self,
        callback: Callable[[SatisfactionRatingData], None],
    ) -> None:
        """Set callback for when a rating is completed."""
        self._on_rating_complete = callback

    def set_consent(self, granted: bool) -> None:
        """Set consent status for data collection."""
        self._consent_granted = granted

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def show(
        self,
        context: RatingContext = RatingContext.OVERALL,
        trigger: RatingTrigger = RatingTrigger.MANUAL,
        trigger_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Show the rating widget with the specified context."""
        self._visible = True
        self._selected_rating = None
        self._hover_rating = 0
        self._focused_rating = 3  # Start in middle
        self._current_context = context
        self._current_trigger = trigger
        self._trigger_data = trigger_data
        self._show_timestamp = datetime.now(timezone.utc)
        self._animation_progress = 0.0
        self._animating = False

        self._emit_event(
            "satisfaction_rating_shown",
            {
                "context": context.value,
                "trigger": trigger.value,
                "trigger_data": trigger_data,
            },
        )

    def hide(self) -> None:
        """Hide the rating widget."""
        self._visible = False
        self._emit_event("satisfaction_rating_hidden", {})

    def is_visible(self) -> bool:
        """Check if the rating widget is currently visible."""
        return self._visible

    def get_prompt(self) -> str:
        """Get the prompt text for the current context."""
        return self._config.prompts.get(
            self._current_context,
            "Rate your experience:",
        )

    def get_accessibility_label(self, rating: int) -> str:
        """Get the accessibility label for a rating value."""
        return self._config.accessibility_labels.get(rating, f"{rating} stars")

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events for the rating widget.

        Returns:
            True if the event was consumed, False otherwise
        """
        if not self._visible:
            return False

        if event.type == pygame.MOUSEMOTION:
            return self._handle_mouse_motion(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            return self._handle_mouse_click(event)
        elif event.type == pygame.KEYDOWN:
            return self._handle_keydown(event)

        return False

    def _handle_mouse_motion(self, event: pygame.event.Event) -> bool:
        """Handle mouse hover over stars."""
        if not self._star_rects:
            return False

        mouse_pos = event.pos
        self._hover_rating = 0

        for i, rect in enumerate(self._star_rects):
            if rect.collidepoint(mouse_pos):
                self._hover_rating = i + 1
                break

        return self._hover_rating > 0

    def _handle_mouse_click(self, event: pygame.event.Event) -> bool:
        """Handle mouse click on stars."""
        if event.button != 1:  # Left click only
            return False

        if not self._star_rects:
            return False

        mouse_pos = event.pos

        for i, rect in enumerate(self._star_rects):
            if rect.collidepoint(mouse_pos):
                self._select_rating(i + 1)
                return True

        return False

    def _handle_keydown(self, event: pygame.event.Event) -> bool:
        """Handle keyboard navigation."""
        if event.key == pygame.K_LEFT:
            self._focused_rating = max(1, self._focused_rating - 1)
            self._emit_event(
                "satisfaction_rating_focus_changed",
                {
                    "rating": self._focused_rating,
                    "label": self.get_accessibility_label(self._focused_rating),
                },
            )
            return True
        elif event.key == pygame.K_RIGHT:
            self._focused_rating = min(5, self._focused_rating + 1)
            self._emit_event(
                "satisfaction_rating_focus_changed",
                {
                    "rating": self._focused_rating,
                    "label": self.get_accessibility_label(self._focused_rating),
                },
            )
            return True
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._select_rating(self._focused_rating)
            return True
        elif event.key == pygame.K_ESCAPE:
            self.hide()
            return True

        return False

    def _select_rating(self, rating: int) -> None:
        """Record the selected rating."""
        if rating < 1 or rating > 5:
            return

        self._selected_rating = rating
        self._animating = True
        self._animation_progress = 0.0

        # Calculate time to rate
        time_to_rate = 0.0
        if self._show_timestamp:
            time_to_rate = (
                datetime.now(timezone.utc) - self._show_timestamp
            ).total_seconds()

        rating_data = SatisfactionRatingData(
            rating_id=uuid4(),
            tester_id=self._tester_id,
            session_id=self._session_id,
            rating=rating,
            context=self._current_context,
            trigger=self._current_trigger,
            trigger_data=self._trigger_data,
            time_to_rate_seconds=time_to_rate,
            consent_granted=self._consent_granted,
        )

        self._ratings.append(rating_data)

        self._emit_event(
            "satisfaction_rating_selected",
            {
                "rating_id": str(rating_data.rating_id),
                "rating": rating,
                "context": self._current_context.value,
                "time_to_rate_seconds": round(time_to_rate, 2),
            },
        )

        if self._on_rating_complete:
            try:
                self._on_rating_complete(rating_data)
            except Exception as e:
                LOGGER.error("Rating complete callback failed: %s", e)

    def update(self, delta_time: float) -> None:
        """Update widget animation state."""
        if not self._visible:
            return

        if self._animating:
            self._animation_progress += delta_time / self._config.animation_duration
            if self._animation_progress >= 1.0:
                self._animation_progress = 1.0
                self._animating = False

                # Auto-dismiss after delay
                if self._selected_rating and self._config.auto_dismiss_delay > 0:
                    # In a real implementation, this would use a timer
                    # For now, we just set a flag
                    pass

    def render(
        self,
        screen: pygame.Surface,
        position: Tuple[int, int],
    ) -> None:
        """
        Render the rating widget at the specified position.

        Args:
            screen: Pygame surface to render on
            position: Center position (x, y) for the widget
        """
        if not self._visible:
            return

        # Calculate widget dimensions
        star_size = self._config.star_size
        star_spacing = self._config.star_spacing
        total_width = 5 * star_size + 4 * star_spacing

        # Calculate star positions
        start_x = position[0] - total_width // 2
        star_y = position[1]

        self._star_rects = []

        for i in range(5):
            star_x = start_x + i * (star_size + star_spacing)
            rect = pygame.Rect(star_x, star_y - star_size // 2, star_size, star_size)
            self._star_rects.append(rect)

            # Determine star state
            is_filled = False
            color = self._config.star_colors["empty"]

            if self._selected_rating and i < self._selected_rating:
                is_filled = True
                color = self._config.star_colors["filled"]
            elif self._hover_rating and i < self._hover_rating:
                color = self._config.star_colors["hover"]
            elif self._focused_rating and i < self._focused_rating:
                # Show keyboard focus
                color = self._config.star_colors["hover"]

            # Draw star (simplified - in real implementation, use proper star shape)
            self._draw_star(screen, rect, color, is_filled)

            # Draw focus indicator for accessibility
            if i + 1 == self._focused_rating:
                pygame.draw.rect(
                    screen,
                    (255, 255, 255),
                    rect.inflate(4, 4),
                    2,
                )

        # Draw prompt text above stars
        if self._config.show_labels:
            font = pygame.font.Font(None, 24)
            prompt = self.get_prompt()
            text_surface = font.render(prompt, True, (255, 255, 255))
            text_rect = text_surface.get_rect(
                centerx=position[0],
                bottom=star_y - star_size // 2 - 10,
            )
            screen.blit(text_surface, text_rect)

            # Draw current rating label below stars
            if self._hover_rating or self._selected_rating:
                rating = self._selected_rating or self._hover_rating
                label = self.get_accessibility_label(rating)
                label_surface = font.render(label, True, (200, 200, 200))
                label_rect = label_surface.get_rect(
                    centerx=position[0],
                    top=star_y + star_size // 2 + 10,
                )
                screen.blit(label_surface, label_rect)

    def _draw_star(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        color: Tuple[int, int, int],
        filled: bool,
    ) -> None:
        """Draw a star shape at the given rect."""
        import math

        cx, cy = rect.center
        outer_radius = rect.width // 2
        inner_radius = outer_radius * 0.4

        points = []
        for i in range(10):
            angle = math.pi * i / 5 - math.pi / 2
            radius = outer_radius if i % 2 == 0 else inner_radius
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            points.append((x, y))

        if filled:
            pygame.draw.polygon(screen, color, points)
        else:
            pygame.draw.polygon(screen, color, points, 2)

    def get_ratings(self) -> List[SatisfactionRatingData]:
        """Get all ratings recorded in this session."""
        return list(self._ratings)

    def get_rating_count(self) -> int:
        """Get the number of ratings recorded."""
        return len(self._ratings)

    def get_average_rating(self) -> Optional[float]:
        """Get the average rating for this session."""
        if not self._ratings:
            return None
        return sum(r.rating for r in self._ratings) / len(self._ratings)

    def get_ratings_by_context(
        self,
        context: RatingContext,
    ) -> List[SatisfactionRatingData]:
        """Get all ratings for a specific context."""
        return [r for r in self._ratings if r.context == context]


__all__ = [
    "RatingTrigger",
    "RatingContext",
    "SatisfactionRatingConfig",
    "SatisfactionRatingData",
    "SatisfactionRatingWidget",
]
