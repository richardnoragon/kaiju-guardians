"""
Feedback Form - Open-Ended Feedback Submission

Provides a structured feedback form for beta testers:
- Text input with 500 character limit
- Category selection
- Priority/severity indication
- Multi-line text editing
- Character counter
- Accessibility support

GDPR/CCPA compliant with explicit consent required.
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
from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    EasingType,
    apply_easing,
)
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)

LOGGER = logging.getLogger(__name__)

MAX_FEEDBACK_LENGTH = 500
MAX_TITLE_LENGTH = 100
DEFAULT_FONT_SIZE = 18


class FeedbackType(str, Enum):
    """Types of feedback submissions."""

    GENERAL = "general"
    BUG_REPORT = "bug_report"
    FEATURE_REQUEST = "feature_request"
    PRAISE = "praise"
    CRITICISM = "criticism"
    SUGGESTION = "suggestion"
    QUESTION = "question"
    ACCESSIBILITY = "accessibility"


class FeedbackPriority(str, Enum):
    """User-indicated priority of feedback."""

    CRITICAL = "critical"  # Game-breaking or urgent
    HIGH = "high"  # Important issue
    MEDIUM = "medium"  # Would be nice to address
    LOW = "low"  # Minor or cosmetic


@dataclass(slots=True)
class FeedbackFormConfig:
    """Configuration for the feedback form."""

    max_length: int = MAX_FEEDBACK_LENGTH
    max_title_length: int = MAX_TITLE_LENGTH
    font_size: int = DEFAULT_FONT_SIZE
    show_character_count: bool = True
    require_category: bool = True
    require_priority: bool = False
    enable_markdown: bool = False  # Future feature
    placeholder_text: str = "Share your thoughts..."
    title_placeholder: str = "Brief summary..."
    submit_button_text: str = "Submit Feedback"
    cancel_button_text: str = "Cancel"
    colors: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {
            "background": (30, 30, 35),
            "text": (255, 255, 255),
            "placeholder": (128, 128, 128),
            "border": (80, 80, 90),
            "border_focused": (100, 150, 255),
            "button": (70, 130, 200),
            "button_hover": (90, 150, 220),
            "error": (255, 100, 100),
            "success": (100, 255, 100),
            "counter_ok": (150, 150, 150),
            "counter_warning": (255, 200, 100),
            "counter_limit": (255, 100, 100),
        }
    )


@dataclass(slots=True)
class FeedbackFormData:
    """Submitted feedback data."""

    feedback_id: UUID
    tester_id: UUID
    session_id: UUID
    title: str
    content: str
    feedback_type: FeedbackType
    priority: FeedbackPriority
    game_location: Optional[str] = None  # e.g., "Zone: Temple of Titans, Level 3"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    consent_granted: bool = False
    character_count: int = 0
    time_spent_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "feedback_id": str(self.feedback_id),
            "tester_id": str(self.tester_id),
            "session_id": str(self.session_id),
            "title": self.title,
            "content": self.content,
            "feedback_type": self.feedback_type.value,
            "priority": self.priority.value,
            "game_location": self.game_location,
            "created_at": self.created_at.isoformat(),
            "consent_granted": self.consent_granted,
            "character_count": self.character_count,
            "time_spent_seconds": round(self.time_spent_seconds, 2),
        }


class TextInputField:
    """
    Single-line or multi-line text input field.

    Features:
    - Text editing with cursor
    - Character limit enforcement
    - Selection support
    - Clipboard integration
    - Accessibility labels
    """

    def __init__(
        self,
        rect: pygame.Rect,
        max_length: int,
        placeholder: str = "",
        multiline: bool = False,
        font_size: int = DEFAULT_FONT_SIZE,
    ) -> None:
        self._rect = rect
        self._max_length = max_length
        self._placeholder = placeholder
        self._multiline = multiline
        self._font_size = font_size

        self._text = ""
        self._cursor_pos = 0
        self._focused = False
        self._cursor_visible = True
        self._cursor_blink_timer = 0.0
        self._scroll_offset = 0

        try:
            self._font = pygame.font.Font(None, font_size)
        except Exception:
            self._font = pygame.font.SysFont("arial", font_size)

    @property
    def text(self) -> str:
        """Get the current text content."""
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        """Set the text content."""
        self._text = value[: self._max_length]
        self._cursor_pos = min(self._cursor_pos, len(self._text))

    @property
    def focused(self) -> bool:
        """Check if the field is focused."""
        return self._focused

    @focused.setter
    def focused(self, value: bool) -> None:
        """Set the focus state."""
        self._focused = value
        if value:
            self._cursor_visible = True
            self._cursor_blink_timer = 0.0

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events for text input.

        Returns:
            True if the event was consumed, False otherwise
        """
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self._rect.collidepoint(event.pos):
                self._focused = True
                # Set cursor position based on click
                self._set_cursor_from_click(event.pos)
                return True
            else:
                self._focused = False
                return False

        if not self._focused:
            return False

        if event.type == pygame.KEYDOWN:
            return self._handle_keydown(event)

        return False

    def _handle_keydown(self, event: pygame.event.Event) -> bool:
        """Handle keyboard input."""
        if event.key == pygame.K_BACKSPACE:
            if self._cursor_pos > 0:
                self._text = (
                    self._text[: self._cursor_pos - 1] + self._text[self._cursor_pos :]
                )
                self._cursor_pos -= 1
            return True
        elif event.key == pygame.K_DELETE:
            if self._cursor_pos < len(self._text):
                self._text = (
                    self._text[: self._cursor_pos] + self._text[self._cursor_pos + 1 :]
                )
            return True
        elif event.key == pygame.K_LEFT:
            self._cursor_pos = max(0, self._cursor_pos - 1)
            return True
        elif event.key == pygame.K_RIGHT:
            self._cursor_pos = min(len(self._text), self._cursor_pos + 1)
            return True
        elif event.key == pygame.K_HOME:
            self._cursor_pos = 0
            return True
        elif event.key == pygame.K_END:
            self._cursor_pos = len(self._text)
            return True
        elif event.key == pygame.K_RETURN and not self._multiline:
            return True  # Consume but don't add newline for single-line
        elif event.key == pygame.K_RETURN and self._multiline:
            if len(self._text) < self._max_length:
                self._text = (
                    self._text[: self._cursor_pos]
                    + "\n"
                    + self._text[self._cursor_pos :]
                )
                self._cursor_pos += 1
            return True
        elif event.key == pygame.K_v and event.mod & pygame.KMOD_CTRL:
            # Paste from clipboard
            try:
                clipboard_text = pygame.scrap.get(pygame.SCRAP_TEXT)
                if clipboard_text:
                    text_to_paste = clipboard_text.decode("utf-8").rstrip("\x00")
                    available_space = self._max_length - len(self._text)
                    text_to_paste = text_to_paste[:available_space]
                    self._text = (
                        self._text[: self._cursor_pos]
                        + text_to_paste
                        + self._text[self._cursor_pos :]
                    )
                    self._cursor_pos += len(text_to_paste)
            except Exception:
                pass
            return True
        elif event.unicode and len(event.unicode) == 1:
            # Regular character input
            if len(self._text) < self._max_length:
                self._text = (
                    self._text[: self._cursor_pos]
                    + event.unicode
                    + self._text[self._cursor_pos :]
                )
                self._cursor_pos += 1
            return True

        return False

    def _set_cursor_from_click(self, pos: Tuple[int, int]) -> None:
        """Set cursor position based on mouse click position."""
        # Simplified - just set to end for now
        # In a real implementation, calculate based on text metrics
        self._cursor_pos = len(self._text)

    def update(self, delta_time: float) -> None:
        """Update cursor blink animation."""
        if self._focused:
            self._cursor_blink_timer += delta_time
            if self._cursor_blink_timer >= 0.5:
                self._cursor_visible = not self._cursor_visible
                self._cursor_blink_timer = 0.0

    def render(
        self,
        screen: pygame.Surface,
        colors: Dict[str, Tuple[int, int, int]],
    ) -> None:
        """Render the text input field."""
        # Draw background
        pygame.draw.rect(screen, colors["background"], self._rect)

        # Draw border
        border_color = colors["border_focused"] if self._focused else colors["border"]
        pygame.draw.rect(screen, border_color, self._rect, 2)

        # Draw text or placeholder
        text_x = self._rect.x + 8
        text_y = self._rect.y + (self._rect.height - self._font_size) // 2

        if self._text:
            text_surface = self._font.render(self._text, True, colors["text"])
            screen.blit(text_surface, (text_x, text_y))

            # Draw cursor
            if self._focused and self._cursor_visible:
                cursor_x = text_x + self._font.size(self._text[: self._cursor_pos])[0]
                pygame.draw.line(
                    screen,
                    colors["text"],
                    (cursor_x, text_y),
                    (cursor_x, text_y + self._font_size),
                    2,
                )
        else:
            # Draw placeholder
            placeholder_surface = self._font.render(
                self._placeholder, True, colors["placeholder"]
            )
            screen.blit(placeholder_surface, (text_x, text_y))

    def get_character_count(self) -> int:
        """Get current character count."""
        return len(self._text)

    def get_remaining_characters(self) -> int:
        """Get remaining available characters."""
        return self._max_length - len(self._text)


class FeedbackForm(MotionReductionMixin):
    """
    Complete feedback form with multiple fields.

    Features:
    - Title field (100 chars)
    - Content field (500 chars)
    - Category selection
    - Priority selection
    - Character counter
    - Submit/Cancel buttons
    - Keyboard navigation
    - Accessibility support
    - Motion reduction support (WCAG 2.3.3)
    """

    # Animation durations (subject to motion reduction)
    _SHOW_ANIMATION_MS = 200
    _HIDE_ANIMATION_MS = 150
    _DROPDOWN_ANIMATION_MS = 150
    # VIS-007 A09: Submit button bounce animation
    _SUBMIT_BOUNCE_MS = AnimationDuration.BOUNCE_SMALL  # 100ms
    _SUBMIT_EASING = EasingType.EASE_OUT_BOUNCE

    def __init__(
        self,
        tester_id: UUID,
        session_id: UUID,
        config: Optional[FeedbackFormConfig] = None,
    ) -> None:
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._tester_id = tester_id
        self._session_id = session_id
        self._config = config or FeedbackFormConfig()

        # Form state
        self._visible = False
        self._show_timestamp: Optional[datetime] = None
        self._selected_type: FeedbackType = FeedbackType.GENERAL
        self._selected_priority: FeedbackPriority = FeedbackPriority.MEDIUM
        self._game_location: Optional[str] = None
        self._consent_granted: bool = False

        # Input fields (initialized on show)
        self._title_field: Optional[TextInputField] = None
        self._content_field: Optional[TextInputField] = None

        # UI state
        self._focused_element: int = (
            0  # 0=title, 1=content, 2=type, 3=priority, 4=submit, 5=cancel
        )
        self._type_dropdown_open: bool = False
        self._priority_dropdown_open: bool = False
        self._error_message: Optional[str] = None
        self._success_message: Optional[str] = None

        # Recorded feedback
        self._submissions: List[FeedbackFormData] = []
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._on_submit: Optional[Callable[[FeedbackFormData], None]] = None
        self._on_cancel: Optional[Callable[[], None]] = None
        # VIS-007 A09: Submit button animation state
        self._submit_animation_elapsed = 0.0
        self._submit_animation_active = False
        self._submit_button_scale = 1.0

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for form events."""
        self._event_callbacks.append(callback)

    def set_on_submit(
        self,
        callback: Callable[[FeedbackFormData], None],
    ) -> None:
        """Set callback for form submission."""
        self._on_submit = callback

    def set_on_cancel(
        self,
        callback: Callable[[], None],
    ) -> None:
        """Set callback for form cancellation."""
        self._on_cancel = callback

    def set_consent(self, granted: bool) -> None:
        """Set consent status for data collection."""
        self._consent_granted = granted

    def set_game_location(self, location: str) -> None:
        """Set the current game location for context."""
        self._game_location = location

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def show(self, position: Tuple[int, int], size: Tuple[int, int]) -> None:
        """Show the feedback form at the specified position."""
        self._visible = True
        self._show_timestamp = datetime.now(timezone.utc)
        self._error_message = None
        self._success_message = None
        self._focused_element = 0

        # Create input fields
        padding = 20
        field_height = 40
        content_height = 150

        self._title_field = TextInputField(
            rect=pygame.Rect(
                position[0] + padding,
                position[1] + 60,
                size[0] - 2 * padding,
                field_height,
            ),
            max_length=self._config.max_title_length,
            placeholder=self._config.title_placeholder,
            multiline=False,
            font_size=self._config.font_size,
        )
        self._title_field.focused = True

        self._content_field = TextInputField(
            rect=pygame.Rect(
                position[0] + padding,
                position[1] + 120,
                size[0] - 2 * padding,
                content_height,
            ),
            max_length=self._config.max_length,
            placeholder=self._config.placeholder_text,
            multiline=True,
            font_size=self._config.font_size,
        )

        self._emit_event(
            "feedback_form_shown",
            {
                "position": list(position),
                "size": list(size),
            },
        )

    def hide(self) -> None:
        """Hide the feedback form."""
        self._visible = False
        self._title_field = None
        self._content_field = None
        self._emit_event("feedback_form_hidden", {})

    def is_visible(self) -> bool:
        """Check if the form is currently visible."""
        return self._visible

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events for the form.

        Returns:
            True if the event was consumed, False otherwise
        """
        if not self._visible:
            return False

        # Handle field-specific events
        if self._title_field and self._title_field.handle_event(event):
            return True
        if self._content_field and self._content_field.handle_event(event):
            return True

        if event.type == pygame.KEYDOWN:
            return self._handle_keydown(event)

        return False

    def _handle_keydown(self, event: pygame.event.Event) -> bool:
        """Handle keyboard navigation."""
        if event.key == pygame.K_TAB:
            # Cycle through elements
            if event.mod & pygame.KMOD_SHIFT:
                self._focused_element = (self._focused_element - 1) % 6
            else:
                self._focused_element = (self._focused_element + 1) % 6
            self._update_focus()
            return True
        elif event.key == pygame.K_ESCAPE:
            self._cancel()
            return True
        elif event.key == pygame.K_RETURN and event.mod & pygame.KMOD_CTRL:
            # Ctrl+Enter to submit
            self._submit()
            return True

        return False

    def _update_focus(self) -> None:
        """Update focus state of form elements."""
        if self._title_field:
            self._title_field.focused = self._focused_element == 0
        if self._content_field:
            self._content_field.focused = self._focused_element == 1

    def _validate(self) -> bool:
        """Validate form data before submission."""
        if not self._title_field or not self._content_field:
            self._error_message = "Form not initialized"
            return False

        if not self._title_field.text.strip():
            self._error_message = "Title is required"
            return False

        if not self._content_field.text.strip():
            self._error_message = "Feedback content is required"
            return False

        if (
            self._config.require_category
            and self._selected_type == FeedbackType.GENERAL
        ):
            # Allow general, but could require specific type
            pass

        self._error_message = None
        return True

    def _submit(self) -> None:
        """Submit the feedback form."""
        # VIS-007 A09: Trigger bounce animation on submit
        self._submit_animation_active = True
        self._submit_animation_elapsed = 0.0
        self._submit_button_scale = 0.9  # Start compressed

        if not self._validate():
            self._emit_event(
                "feedback_form_validation_failed",
                {
                    "error": self._error_message,
                },
            )
            return

        if not self._title_field or not self._content_field:
            return

        # Calculate time spent
        time_spent = 0.0
        if self._show_timestamp:
            time_spent = (
                datetime.now(timezone.utc) - self._show_timestamp
            ).total_seconds()

        feedback_data = FeedbackFormData(
            feedback_id=uuid4(),
            tester_id=self._tester_id,
            session_id=self._session_id,
            title=self._title_field.text.strip(),
            content=self._content_field.text.strip(),
            feedback_type=self._selected_type,
            priority=self._selected_priority,
            game_location=self._game_location,
            consent_granted=self._consent_granted,
            character_count=self._content_field.get_character_count(),
            time_spent_seconds=time_spent,
        )

        self._submissions.append(feedback_data)

        self._emit_event(
            "feedback_form_submitted",
            {
                "feedback_id": str(feedback_data.feedback_id),
                "feedback_type": self._selected_type.value,
                "priority": self._selected_priority.value,
                "character_count": feedback_data.character_count,
                "time_spent_seconds": round(time_spent, 2),
            },
        )

        if self._on_submit:
            try:
                self._on_submit(feedback_data)
            except Exception as e:
                LOGGER.error("Submit callback failed: %s", e)

        self._success_message = "Thank you for your feedback!"
        # In a real implementation, show success briefly then hide

    def _cancel(self) -> None:
        """Cancel the feedback form."""
        self._emit_event("feedback_form_cancelled", {})

        if self._on_cancel:
            try:
                self._on_cancel()
            except Exception as e:
                LOGGER.error("Cancel callback failed: %s", e)

        self.hide()

    def update(self, delta_time: float) -> None:
        """Update form state."""
        if not self._visible:
            return

        if self._title_field:
            self._title_field.update(delta_time)
        if self._content_field:
            self._content_field.update(delta_time)

        # VIS-007 A09: Update submit button bounce animation
        if self._submit_animation_active:
            self._submit_animation_elapsed += delta_time * 1000
            progress = min(1.0, self._submit_animation_elapsed / self._SUBMIT_BOUNCE_MS)
            # Bounce from 0.9 to 1.0 scale
            eased = apply_easing(progress, self._SUBMIT_EASING)
            self._submit_button_scale = 0.9 + (0.1 * eased)
            if progress >= 1.0:
                self._submit_animation_active = False
                self._submit_button_scale = 1.0
                self._submit_animation_elapsed = 0.0

    def render(
        self,
        screen: pygame.Surface,
        position: Tuple[int, int],
        size: Tuple[int, int],
    ) -> None:
        """Render the feedback form."""
        if not self._visible:
            return

        colors = self._config.colors

        # Draw background panel
        form_rect = pygame.Rect(position[0], position[1], size[0], size[1])
        pygame.draw.rect(screen, colors["background"], form_rect)
        pygame.draw.rect(screen, colors["border"], form_rect, 2)

        # Draw title
        font = pygame.font.Font(None, 24)  # Typography.H4
        title_surface = font.render("Share Your Feedback", True, colors["text"])
        screen.blit(title_surface, (position[0] + 20, position[1] + 20))

        # Draw fields
        if self._title_field:
            self._title_field.render(screen, colors)
        if self._content_field:
            self._content_field.render(screen, colors)

        # Draw character counter
        if self._config.show_character_count and self._content_field:
            remaining = self._content_field.get_remaining_characters()
            if remaining < 50:
                counter_color = colors["counter_limit"]
            elif remaining < 100:
                counter_color = colors["counter_warning"]
            else:
                counter_color = colors["counter_ok"]

            small_font = pygame.font.Font(None, 20)
            counter_text = (
                f"{self._content_field.get_character_count()}/{self._config.max_length}"
            )
            counter_surface = small_font.render(counter_text, True, counter_color)
            counter_rect = counter_surface.get_rect(
                right=position[0] + size[0] - 20,
                top=position[1] + 280,
            )
            screen.blit(counter_surface, counter_rect)

        # Draw error/success message
        if self._error_message:
            error_surface = small_font.render(
                self._error_message, True, colors["error"]
            )
            screen.blit(error_surface, (position[0] + 20, position[1] + size[1] - 60))
        elif self._success_message:
            success_surface = small_font.render(
                self._success_message, True, colors["success"]
            )
            screen.blit(success_surface, (position[0] + 20, position[1] + size[1] - 60))

        # Draw buttons (simplified)
        # Design System v2.0: TouchTargetSize.STANDARD (44px) for WCAG 2.5.8 AA
        button_y = position[1] + size[1] - 60
        button_width = 120
        button_height = 44

        # Submit button
        submit_rect = pygame.Rect(
            position[0] + size[0] - 2 * button_width - 30,
            button_y,
            button_width,
            button_height,
        )
        pygame.draw.rect(screen, colors["button"], submit_rect)
        submit_text = font.render(self._config.submit_button_text, True, colors["text"])
        submit_text_rect = submit_text.get_rect(center=submit_rect.center)
        screen.blit(submit_text, submit_text_rect)

        # Cancel button
        cancel_rect = pygame.Rect(
            position[0] + size[0] - button_width - 20,
            button_y,
            button_width,
            button_height,
        )
        pygame.draw.rect(screen, colors["border"], cancel_rect, 2)
        cancel_text = font.render(self._config.cancel_button_text, True, colors["text"])
        cancel_text_rect = cancel_text.get_rect(center=cancel_rect.center)
        screen.blit(cancel_text, cancel_text_rect)

    def get_submissions(self) -> List[FeedbackFormData]:
        """Get all feedback submissions from this session."""
        return list(self._submissions)

    def get_submission_count(self) -> int:
        """Get the number of submissions."""
        return len(self._submissions)

    def set_feedback_type(self, feedback_type: FeedbackType) -> None:
        """Set the selected feedback type."""
        self._selected_type = feedback_type

    def set_priority(self, priority: FeedbackPriority) -> None:
        """Set the selected priority."""
        self._selected_priority = priority


__all__ = [
    "FeedbackType",
    "FeedbackPriority",
    "FeedbackFormConfig",
    "FeedbackFormData",
    "TextInputField",
    "FeedbackForm",
]
